"""Audited multi-cohort store & deterministic rosters for Detailed-14, Unified-14/39, and Broad-31/41."""
from __future__ import annotations

from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path

import pandas  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c, field_codec
from eval.proxytracer_ptt_full.schedules import PRE_ARMS, ReadCapability
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches
from eval.proxytracer_ptt_q5_fr_ablation.data import _encode_side_packets_to_gpu
from eval.proxytracer_ptt_v2plus.data import V2PlusT1Store, slice_v2plus_side
from eval.proxytracer_ptt_v2plus.features_v2plus import (
    DIST_DIM,
    fit_v2plus_scaler,
    transform_v2plus_records,
)

from . import PROTOCOLS

ROOT = c.ROOT
EXPAND_CACHE_INV = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand/cache/inventory.json'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('V2Plus-Expand data: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def build_flexible_donor(rows: list[dict], *, mode: str = 'url') -> list[int]:
    """Deterministic cross-visit donor mapping for Group term L_G."""
    _require(mode in ('url', 'domain', 'domain_or_self'), f'invalid donor mode: {mode}')
    groups: dict[str, list[int]] = defaultdict(list)
    key_name = 'content_id' if mode == 'url' else 'domain'
    for idx, r in enumerate(rows):
        groups[r[key_name]].append(idx)
    donor = list(range(len(rows)))
    for grp, idxs in sorted(groups.items()):
        if len(idxs) >= 2:
            for pos, src_i in enumerate(idxs):
                donor[src_i] = idxs[(pos + 1) % len(idxs)]
        else:
            _require(mode == 'domain_or_self', f'need >=2 visits in {mode} group {grp}')
            donor[idxs[0]] = idxs[0]
    return donor


class ExpandedV2PlusStore:
    """Unified audited store spanning Content-480 (zero copy), Detailed-280, and Broad-164."""

    def __init__(self, inv_path: Path = EXPAND_CACHE_INV):
        _require(inv_path.exists(), f'missing expand cache inventory: {inv_path}; run prepare_cache.py first')
        inv = json.loads(inv_path.read_text(encoding='utf-8'))
        _require(inv.get('passed') is True, 'expand cache inventory not passed')
        self.inv = inv
        self.content_store = V2PlusT1Store()

        self.expand_visits = list(inv['visits'])
        self.expand_entries = dict(inv['entries'])
        self.expand_byid = {v['session_id']: v for v in self.expand_visits}

        # Combined visit registry (never colliding across cohorts)
        _require(not (set(self.expand_byid) & set(self.content_store.byid)), 'session_id collision across cohorts')
        self.byid = dict(self.content_store.byid)
        for sid, v in self.expand_byid.items():
            self.byid[sid] = v

        self._ptt_cache: dict[tuple[str, str], dict] = {}
        self._v2p_cache: dict[tuple[str, str], dict] = {}
        self.models_sealed = False
        self.counts: dict[tuple[str, str, str, str], int] = defaultdict(int)

    def seal_models(self) -> None:
        self.models_sealed = True
        self.content_store.seal_models()

    def _check_auth(self, capability: ReadCapability, phase: str, sid: str, side: str, split: str, role: str) -> None:
        _require(sid in self.byid, f'unknown session {sid}')
        _require(role in ('source_train', 'target_train', 'target_test'), f'invalid role: {role}')
        _require(side in ('pre', 'post'), f'invalid side: {side}')
        _require(phase in ('A', 'B'), f'invalid phase: {phase}')
        _require(split in ('train', 'test'), f'invalid split: {split}')

        if role == 'source_train':
            _require(split == 'train', 'source_train must use train split')
            _require(sid in capability.train_ids, f'session {sid} not in source train_ids')
            if side == 'pre':
                _require(phase == 'A' and capability.arm in PRE_ARMS,
                         f'pre read denied for role={role}, phase={phase}, arm={capability.arm}')
        elif role == 'target_train':
            _require(split == 'train' and side == 'post', 'target_train strictly allows post-only')
            _require(sid in capability.train_ids, f'session {sid} not in target train_ids')
        else:
            _require(split == 'test' and side == 'post', 'target_test strictly allows post-only')
            _require(self.models_sealed and capability.models_sealed,
                     f'blocked unsealed target_test read for {sid}')
            _require(sid in capability.test_ids, f'session {sid} not in capability test_ids')

    def _load_expand_entry(self, sid: str, side: str) -> dict:
        key = f'{sid}:{side}'
        _require(key in self.expand_entries, f'missing expand side entry {key}')
        return self.expand_entries[key]

    def get_ptt(self, sid: str, side: str, capability: ReadCapability, phase: str, split: str, role: str) -> dict:
        self._check_auth(capability, phase, sid, side, split, role)
        if sid in self.content_store.byid:
            proto = self.content_store.byid[sid]['protocol']
            self.counts[(proto, role, side, 'ptt')] += 1
            return self.content_store.get_ptt(sid, side, capability, phase, split, role)
        proto = self.expand_byid[sid]['protocol']
        self.counts[(proto, role, side, 'ptt')] += 1
        key = (sid, side)
        if key not in self._ptt_cache:
            entry = self._load_expand_entry(sid, side)
            p = ROOT / entry['ptt']['path']
            _require(_sha256_file(p) == entry['ptt']['sha256'], f'PTT gzip sha256 mismatch: {sid}/{side}')
            with gzip.open(p, 'rt', encoding='utf-8') as gz:
                self._ptt_cache[key] = json.load(gz)
        return self._ptt_cache[key]

    def get_v2plus_features(self, sid: str, side: str, capability: ReadCapability, phase: str, split: str, role: str) -> dict:
        self._check_auth(capability, phase, sid, side, split, role)
        if sid in self.content_store.byid:
            proto = self.content_store.byid[sid]['protocol']
            self.counts[(proto, role, side, 'v2plus_w')] += 1
            return self.content_store.get_v2plus_features(sid, side, capability, phase, split, role)
        proto = self.expand_byid[sid]['protocol']
        self.counts[(proto, role, side, 'v2plus_w')] += 1
        key = (sid, side)
        if key not in self._v2p_cache:
            entry = self._load_expand_entry(sid, side)
            p = ROOT / entry['v2p']['path']
            _require(_sha256_file(p) == entry['v2p']['sha256'], f'V2+ npz sha256 mismatch: {sid}/{side}')
            with np.load(p) as data:
                self._v2p_cache[key] = dict(
                    head_seq=np.asarray(data['head_seq'], dtype=np.float64),
                    head_mask=np.asarray(data['head_mask'], dtype=bool),
                    pool_seq=np.asarray(data['pool_seq'], dtype=np.float64),
                    pool_mask=np.asarray(data['pool_mask'], dtype=bool),
                    macro_seq=np.asarray(data['macro_seq'], dtype=np.float64),
                    raw178=np.asarray(data['raw178'], dtype=np.float64),
                    n_runs=int(data['n_runs']),
                )
        return self._v2p_cache[key]

    def audit_summary(self) -> dict:
        pre_target = sum(v for (_, role, side, _), v in self.counts.items() if role != 'source_train' and side == 'pre')
        test_reads = sum(v for (_, role, _, _), v in self.counts.items() if role == 'target_test')
        return dict(
            target_pre_reads=int(pre_target),
            target_test_post_reads=int(test_reads),
            models_sealed=bool(self.models_sealed),
            counts={f'{p}.{r}.{s}.{k}': int(v) for (p, r, s, k), v in sorted(self.counts.items())},
        )


def _encode_side(pkgs: list[dict], v2p_recs: list[dict], codec: dict, scaler: dict, device: torch.device) -> dict:
    transformed = transform_v2plus_records(v2p_recs, scaler)
    return dict(
        ptt=_encode_side_packets_to_gpu(pkgs, codec, device),
        v2plus={k: torch.as_tensor(v, device=device) for k, v in transformed.items()},
    )


def prepare_expand_source_bundle(store: ExpandedV2PlusStore, source_proto: str, train_rows: list[dict],
                                 classes: list[str], *, donor_mode: str = 'url', include_pre: bool = True,
                                 device: str = 'cuda:0') -> dict:
    """Fit post-only codec, FixedBN, and V2+ scaler strictly on Source A post training visits."""
    dev = torch.device(device)
    train_ids = tuple(r['session_id'] for r in train_rows)
    cap_post = ReadCapability('Full-SUP', train_ids, (), (), models_sealed=False)
    cap_paired = ReadCapability('Full-P', train_ids, (), (), models_sealed=False)

    post_pkgs = [store.get_ptt(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in train_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(train_rows, post_pkgs)}, list(train_ids))

    per_parent = []
    for r, pkg in zip(train_rows, post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(dev))
        per_parent.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent, codec, list(train_ids))

    post_v2p = [store.get_v2plus_features(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in train_rows]
    v2p_scaler = fit_v2plus_scaler(post_v2p)
    train_post = _encode_side(post_pkgs, post_v2p, codec, v2p_scaler, dev)

    train_pre = None
    if include_pre:
        pre_pkgs = [store.get_ptt(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        pre_v2p = [store.get_v2plus_features(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        train_pre = _encode_side(pre_pkgs, pre_v2p, codec, v2p_scaler, dev)

    return dict(
        protocol=source_proto,
        train_rows=list(train_rows),
        train_ids=train_ids,
        classes=list(classes),
        codec=codec,
        bn_stats=bn_stats,
        v2p_scaler=v2p_scaler,
        train_post=train_post,
        train_pre=train_pre,
        donor_mode=donor_mode,
        group_donor=build_flexible_donor(train_rows, mode=donor_mode),
        microbatch=4096,
    )


def project_expand_target_rows(store: ExpandedV2PlusStore, target_proto: str, rows: list[dict],
                               ref_bundle: dict, *, role: str, split: str, device: str = 'cuda:0') -> dict:
    """Project post-only target visits through locked source (or scratch) ref_bundle coordinates."""
    _require(role in ('target_train', 'target_test') and split in ('train', 'test'), 'invalid role/split')
    dev = torch.device(device)
    ids = tuple(r['session_id'] for r in rows)
    cap = ReadCapability(
        'Full-SUP',
        ids if split == 'train' else (),
        (),
        ids if split == 'test' else (),
        models_sealed=store.models_sealed if split == 'test' else False,
    )
    pkgs = [store.get_ptt(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    v2p_recs = [store.get_v2plus_features(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    side_data = _encode_side(pkgs, v2p_recs, ref_bundle['codec'], ref_bundle['v2p_scaler'], dev)
    return dict(
        protocol=target_proto,
        rows=list(rows),
        row_index={r['session_id']: i for i, r in enumerate(rows)},
        post=side_data,
        microbatch=4096,
    )


def prepare_expand_scratch_train(store: ExpandedV2PlusStore, target_proto: str, subset_rows: list[dict],
                                 *, device: str = 'cuda:0') -> dict:
    """Fit codec, FixedBN, and V2+ scaler strictly on Target B few-shot post subset."""
    dev = torch.device(device)
    train_ids = tuple(r['session_id'] for r in subset_rows)
    cap = ReadCapability('Full-SUP', train_ids, (), (), models_sealed=False)
    post_pkgs = [store.get_ptt(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in subset_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(subset_rows, post_pkgs)}, list(train_ids))

    per_parent = []
    for r, pkg in zip(subset_rows, post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(dev))
        per_parent.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent, codec, list(train_ids))

    post_v2p = [store.get_v2plus_features(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in subset_rows]
    v2p_scaler = fit_v2plus_scaler(post_v2p)
    train_post = _encode_side(post_pkgs, post_v2p, codec, v2p_scaler, dev)
    return dict(
        protocol=target_proto,
        train_rows=list(subset_rows),
        train_ids=train_ids,
        codec=codec,
        bn_stats=bn_stats,
        v2p_scaler=v2p_scaler,
        post=train_post,
        microbatch=4096,
    )


def build_x1_detailed_suite(store: ExpandedV2PlusStore) -> dict:
    """Suite X1: Detailed-DOM14 balanced across 14 domains (56 src train, 14 rep2 test)."""
    det = [v for v in store.expand_visits if v['cohort'] == 'detailed']
    dom_classes = sorted({v['domain'] for v in det})
    _require(len(dom_classes) == 14, f'expected 14 detailed domains, got {len(dom_classes)}')

    by_proto_rep: dict[str, dict[int, list[dict]]] = {p: defaultdict(list) for p in PROTOCOLS}
    for v in det:
        by_proto_rep[v['protocol']][v['repetition']].append(v)

    source_train, target_pool, test_rows = {}, {}, {}
    for p in PROTOCOLS:
        for rep in (1, 2, 3, 4, 5):
            by_proto_rep[p][rep].sort(key=lambda r: (r['domain'], r['session_id']))
            _require(len(by_proto_rep[p][rep]) == 14, f'X1 {p} rep{rep} != 14')
        pool = by_proto_rep[p][1] + by_proto_rep[p][3] + by_proto_rep[p][4] + by_proto_rep[p][5]
        source_train[p] = pool
        target_pool[p] = pool
        test_rows[p] = by_proto_rep[p][2]

    subsets = {
        14: [
            dict(subset_id='x1_k14_r3', reps=(3,), selector=lambda p: by_proto_rep[p][3]),
            dict(subset_id='x1_k14_r4', reps=(4,), selector=lambda p: by_proto_rep[p][4]),
            dict(subset_id='x1_k14_r5', reps=(5,), selector=lambda p: by_proto_rep[p][5]),
        ],
        28: [
            dict(subset_id='x1_k28_r34', reps=(3, 4), selector=lambda p: by_proto_rep[p][3] + by_proto_rep[p][4]),
            dict(subset_id='x1_k28_r45', reps=(4, 5), selector=lambda p: by_proto_rep[p][4] + by_proto_rep[p][5]),
            dict(subset_id='x1_k28_r13', reps=(1, 3), selector=lambda p: by_proto_rep[p][1] + by_proto_rep[p][3]),
        ],
        56: [
            dict(subset_id='x1_k56_all', reps=(1, 3, 4, 5), selector=lambda p: source_train[p]),
        ],
    }
    return dict(
        name='X1_Detailed_DOM14',
        classes=dom_classes,
        label_key='domain',
        donor_mode='domain',
        source_train=source_train,
        target_pool=target_pool,
        test_rows=test_rows,
        subsets=subsets,
    )


def build_x2_unified_suite(store: ExpandedV2PlusStore) -> dict:
    """Suite X2: Unified-DOM14 & Unified-URL39 merging Content-30 and Detailed-New9 (78 train, 39 test)."""
    content_rows = store.content_store.rosters['rows_by_proto']
    content_doms = set(store.content_store.rosters['dom_classes'])
    det_new9 = [v for v in store.expand_visits if v['cohort'] == 'detailed' and v['domain'] not in content_doms]
    new9_doms = sorted({v['domain'] for v in det_new9})
    _require(len(new9_doms) == 9, f'expected 9 new domains, got {len(new9_doms)}')

    det_by_pr = {p: defaultdict(list) for p in PROTOCOLS}
    for v in det_new9:
        det_by_pr[v['protocol']][v['repetition']].append(v)

    dom_classes = sorted(content_doms | set(new9_doms))
    _require(len(dom_classes) == 14, 'expected 14 unified domains')
    url_classes = sorted(list(store.content_store.rosters['url_classes']) + [f'detailed::{d}' for d in new9_doms])
    _require(len(url_classes) == 39, f'expected 39 unified URLs, got {len(url_classes)}')

    source_train, target_pool, test_rows = {}, {}, {}
    for p in PROTOCOLS:
        tr = sorted(list(content_rows[p][3]) + list(content_rows[p][4]) + list(det_by_pr[p][3]) + list(det_by_pr[p][4]),
                    key=lambda r: (r['domain'], r['content_id'], r['repetition'], r['session_id']))
        te = sorted(list(content_rows[p][2]) + list(det_by_pr[p][2]),
                    key=lambda r: (r['domain'], r['content_id'], r['session_id']))
        _require(len(tr) == 78 and len(te) == 39, f'X2 {p} expected 78/39 got {len(tr)}/{len(te)}')
        source_train[p] = tr
        target_pool[p] = tr
        test_rows[p] = te

    # Build deterministic domain-balanced selectors referencing (content_id, repetition) pairs
    ref_r3 = {r['content_id']: r for r in source_train['shadowsocks'] if r['repetition'] == 3}
    by_dom = defaultdict(list)
    for cid in sorted(ref_r3):
        by_dom[ref_r3[cid]['domain']].append(cid)
    for d in dom_classes:
        by_dom[d].sort()

    def _pick(sel_pairs):
        want = set(sel_pairs)
        def fn(proto):
            rows = [r for r in target_pool[proto] if (r['content_id'], r['repetition']) in want]
            _require(len(rows) == len(sel_pairs), f'expected {len(sel_pairs)} rows, got {len(rows)}')
            return rows
        return fn

    sel_k14_s0 = [(by_dom[d][0], 3) for d in dom_classes]
    sel_k14_s1 = [(by_dom[d][min(1, len(by_dom[d]) - 1)], 4) for d in dom_classes]
    sel_k14_s2 = [(by_dom[d][min(2, len(by_dom[d]) - 1)], 3) for d in dom_classes]

    sel_k28_s0 = [pair for d in dom_classes for pair in ((by_dom[d][0], 3), (by_dom[d][min(1, len(by_dom[d]) - 1)], 4))]
    sel_k28_s1 = [pair for d in dom_classes for pair in ((by_dom[d][min(2, len(by_dom[d]) - 1)], 3), (by_dom[d][min(3, len(by_dom[d]) - 1)], 4))]

    all_cids = sorted(ref_r3)
    sel_k39_r3 = [(cid, 3) for cid in all_cids]
    sel_k39_r4 = [(cid, 4) for cid in all_cids]

    return dict(
        name='X2_Unified',
        dom_classes=dom_classes,
        url_classes=url_classes,
        donor_mode='url',
        source_train=source_train,
        target_pool=target_pool,
        test_rows=test_rows,
        subsets_dom={
            14: [
                dict(subset_id='x2_k14_s0', selector=_pick(sel_k14_s0)),
                dict(subset_id='x2_k14_s1', selector=_pick(sel_k14_s1)),
                dict(subset_id='x2_k14_s2', selector=_pick(sel_k14_s2)),
            ],
            28: [
                dict(subset_id='x2_k28_s0', selector=_pick(sel_k28_s0)),
                dict(subset_id='x2_k28_s1', selector=_pick(sel_k28_s1)),
            ],
            39: [
                dict(subset_id='x2_k39_r3', selector=_pick(sel_k39_r3)),
                dict(subset_id='x2_k39_r4', selector=_pick(sel_k39_r4)),
            ],
        },
        subsets_url={
            39: [
                dict(subset_id='x2_url_k39_r3', selector=_pick(sel_k39_r3)),
                dict(subset_id='x2_url_k39_r4', selector=_pick(sel_k39_r4)),
            ],
        },
    )


def build_x3_broad_suites(store: ExpandedV2PlusStore, unified_dom14: list[str]) -> dict:
    """Suites X3a (Broad-Shared14), X3b (Broad-Multi9Dom), and X3c (Broad-DOM31 / URL41)."""
    brd = [v for v in store.expand_visits if v['cohort'] == 'broad']
    by_proto = {p: sorted([v for v in brd if v['protocol'] == p], key=lambda r: (r['domain'], r['url'], r['session_id']))
                for p in PROTOCOLS}

    # X3a: 24 visits/proto falling inside Unified 14 domains (pure held-out cross-day test!)
    shared_set = set(unified_dom14)
    x3a_test = {p: [v for v in by_proto[p] if v['domain'] in shared_set] for p in PROTOCOLS}
    for p in PROTOCOLS:
        _require({v['domain'] for v in x3a_test[p]} == shared_set, f'X3a {p} missing shared domains')

    # X3b: 9 domains with >=2 URLs in Broad -> 2 URL-disjoint folds (9 target_train / 10 unseen-URL target_test)
    ref_dom_urls = defaultdict(list)
    for v in by_proto['shadowsocks']:
        ref_dom_urls[v['domain']].append(v['url'])
    multi9_doms = sorted(d for d, us in ref_dom_urls.items() if len(us) >= 2)
    _require(len(multi9_doms) == 9, f'expected 9 multi-URL domains in Broad, got {len(multi9_doms)}')
    x3b_folds = {}
    for fold_idx, pick_pos in enumerate((0, -1)):
        adapt_urls = {ref_dom_urls[d][pick_pos] for d in multi9_doms}
        tr, ad, te = {}, {}, {}
        for p in PROTOCOLS:
            pool_p = [v for v in by_proto[p] if v['domain'] in multi9_doms]
            tr[p] = pool_p
            ad[p] = [v for v in pool_p if v['url'] in adapt_urls]
            te[p] = [v for v in pool_p if v['url'] not in adapt_urls]
            _require(len(ad[p]) == 9 and len(te[p]) == len(pool_p) - 9, f'X3b {p} fold{fold_idx} bad sizes')
        x3b_folds[f'fold{fold_idx}'] = dict(
            source_train=tr, target_train=ad, target_test=te,
            classes=multi9_doms, label_key='domain', donor_mode='domain',
        )

    # X3c: All 41 proxy URLs across 31 domains -> Zero-Shot DOM31 + URL41
    dom31_classes = sorted({v['domain'] for v in by_proto['shadowsocks']})
    url41_classes = sorted({v['content_id'] for v in by_proto['shadowsocks']})
    _require(len(dom31_classes) == 31 and len(url41_classes) == 41, 'expected 31 domains and 41 URLs in Broad')

    return dict(
        x3a_shared14=dict(classes=list(unified_dom14), test_rows=x3a_test),
        x3b_multi9=x3b_folds,
        x3c_broad31=dict(
            dom_classes=dom31_classes,
            url_classes=url41_classes,
            source_train=by_proto,
            test_rows=by_proto,
            donor_mode='domain_or_self',
        ),
    )


def prepare_expand_raw178_and_probs(rows: list[dict], store: ExpandedV2PlusStore, split: str, role: str) -> np.ndarray:
    """Extract raw178 matrix via audited store without touching PTT."""
    ids = tuple(r['session_id'] for r in rows)
    cap = ReadCapability(
        'Full-SUP',
        ids if split == 'train' else (),
        (),
        ids if split == 'test' else (),
        models_sealed=store.models_sealed if split == 'test' else False,
    )
    return np.stack([
        store.get_v2plus_features(r['session_id'], 'post', cap, 'B', split, role)['raw178']
        for r in rows
    ], axis=0)
