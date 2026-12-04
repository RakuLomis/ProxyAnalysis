"""Zero-leakage SHA256-verified Waterfall Store and Multi-Source LOPO suite builders (W1/W2/W3)."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import numpy as np
import torch

from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_ptt_full.schedules import ReadCapability, require_read
from eval.proxytracer_ptt_v2plus_expand.prepare_cache import ENTITY_GRAPH_PATH

from . import PROTOCOLS
from .features_waterfall import (
    extract_waterfall_from_grouped_events,
    fit_waterfall_scaler,
    transform_waterfall_records,
)

ROOT = Path(__file__).resolve().parents[2]
PILOT_INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/waterfall-pilot/cache/inventory.json'
P0_INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/run-01/p0/inventory.json'
EVENT_ROOT = ROOT / 'outputs/extend-calibration-20260930/run-01/extraction-03/sessions'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Waterfall data: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _extract_content_side_from_parquet(sid: str, side: str, row_meta: dict) -> tuple[dict, np.ndarray]:
    """Read extraction-03 W-events parquet (preserving pre/post role separation) -> waterfall dict."""
    if side == 'post' and 'post_events' in row_meta:
        path = ROOT / row_meta['post_events']['path']
        _require(_sha256_file(path) == row_meta['post_events']['sha256'], f'post parquet sha256 mismatch: {sid}')
    else:
        path = EVENT_ROOT / sid / f'{side}-W-events.parquet'
    _require(path.exists(), f'missing W-events parquet: {path}')
    table = pq.read_table(path, columns=['timestamp_ns', 'raw_packet_ordinal', 'direction', 'payload_bytes', 'entity_id'])
    t = table['timestamp_ns'].to_numpy()
    o = table['raw_packet_ordinal'].to_numpy()
    d = table['direction'].to_numpy()
    b = table['payload_bytes'].to_numpy()
    eids = table['entity_id'].to_pylist()
    _require(np.all((t >= int(row_meta['start_ns'])) & (t < int(row_meta['end_ns']))),
             f'window violation in Content parquet: {sid}/{side}')

    pos_idx = np.flatnonzero(b > 0)
    _require(len(pos_idx) > 0, f'empty positive events in Content parquet: {sid}/{side}')
    raw178 = stat_features.from_arrays(t, o, d, b)

    by_eid: dict[str, list[int]] = defaultdict(list)
    for idx in pos_idx.tolist():
        by_eid[eids[idx]].append(idx)
    conn_events = {
        eid: (t[idxs], o[idxs], d[idxs], b[idxs])
        for eid, idxs in by_eid.items()
    }
    wf = extract_waterfall_from_grouped_events(conn_events, raw178=raw178)
    slot_map = {eid: slot_i for slot_i, eid in enumerate(wf['kept_conn_ids'])}
    return wf, slot_map


class AuditedWaterfallStore:
    """Audit-guarded dual-source Waterfall store:

    - Hard refuses any `side == 'pre'` read outside `role == 'source_train'` (and never on rep2 / broad).
    - Hard refuses any `role == 'target_test'` read until `self.models_sealed is True`.
    """

    def __init__(self, inventory_path: Path = PILOT_INVENTORY_PATH, p0_path: Path = P0_INVENTORY_PATH):
        self.inv = json.loads(inventory_path.read_text(encoding='utf-8'))
        self.p0 = json.loads(p0_path.read_text(encoding='utf-8'))
        self.expand_visits = list(self.inv['visits'])
        self.expand_byid = {v['session_id']: v for v in self.expand_visits}
        self.expand_entries = self.inv['entries']

        self.content_visits = []
        for v in self.p0['visits']:
            rec = dict(v)
            rec['cohort'] = 'content'
            rec['activity'] = str(v['label_id'])
            self.content_visits.append(rec)
        self.content_byid = {v['session_id']: v for v in self.content_visits}

        # Entity-graph conn pairing strictly for source_train pre/post slot correspondence
        eg = pq.read_table(
            ENTITY_GRAPH_PATH,
            columns=['session_id', 'protocol', 'logical_conn_id', 'carrier_id'],
        ).to_pandas()
        eg = eg[eg['session_id'].isin(set(self.content_byid))].dropna(subset=['logical_conn_id', 'carrier_id'])
        self._content_l2c: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for r in eg.itertuples(index=False):
            self._content_l2c[str(r.session_id)].append((str(r.logical_conn_id), str(r.carrier_id)))

        self._wf_cache: dict[tuple[str, str], dict] = {}
        self._content_slots: dict[tuple[str, str], dict[str, int]] = {}
        self.models_sealed = False
        self.counts: dict[tuple[str, str, str, str], int] = defaultdict(int)

    def _meta(self, sid: str) -> tuple[str, dict]:
        if sid in self.content_byid:
            return 'content', self.content_byid[sid]
        if sid in self.expand_byid:
            return 'expand', self.expand_byid[sid]
        raise KeyError(f'Unknown session_id: {sid}')

    def seal_models(self) -> None:
        self.models_sealed = True

    def _check_auth(self, capability: ReadCapability, phase: str, sid: str, side: str, split: str, role: str) -> None:
        cohort, meta = self._meta(sid)
        _require(side in ('pre', 'post'), f'invalid side: {side}')
        _require(split in ('train', 'test'), f'invalid split: {split}')
        _require(role in ('source_train', 'target_train', 'target_test'), f'invalid role: {role}')
        if side == 'pre':
            _require(role == 'source_train', f'SECURITY: forbidden {side} read under role={role}')
            _require(meta['cohort'] != 'broad_shared14' and int(meta['repetition']) != 2,
                     f'SECURITY: {sid} has no authorized pre (cohort={meta["cohort"]}, rep={meta["repetition"]})')
        if role == 'target_test':
            _require(split == 'test' and self.models_sealed and capability.models_sealed,
                     f'SECURITY: target_test read blocked before model sealing: {sid}')
        require_read(capability, arm=capability.arm, side=side, session_id=sid, split=split)

    def get_waterfall(self, sid: str, side: str, capability: ReadCapability, phase: str, split: str, role: str) -> dict:
        self._check_auth(capability, phase, sid, side, split, role)
        cohort, meta = self._meta(sid)
        self.counts[(str(meta['protocol']), role, side, cohort)] += 1
        key = (sid, side)
        if key not in self._wf_cache:
            if cohort == 'content':
                wf, slot_map = _extract_content_side_from_parquet(sid, side, meta)
                # Remove non-feature kept_conn_ids from cached dict, keep slot_map separately for source pairing
                clean_wf = {k: v for k, v in wf.items() if k != 'kept_conn_ids'}
                clean_wf['pair_idx'] = np.zeros((0, 2), dtype=np.int16)
                self._wf_cache[key] = clean_wf
                self._content_slots[key] = slot_map
                # Populate pair_idx ONLY if authorized both sides for this session already exist (source_train)
                other = 'pre' if side == 'post' else 'post'
                if (sid, other) in self._content_slots:
                    _require(role == 'source_train', 'dual-side slots only exist for source_train')
                    pre_slots = self._content_slots[(sid, 'pre')]
                    post_slots = self._content_slots[(sid, 'post')]
                    pairs = [
                        (pre_slots[lid], post_slots[cid])
                        for lid, cid in self._content_l2c.get(sid, ())
                        if lid in pre_slots and cid in post_slots
                    ]
                    if pairs:
                        p_arr = np.asarray(pairs, dtype=np.int16)
                        self._wf_cache[(sid, 'pre')]['pair_idx'] = p_arr
                        self._wf_cache[(sid, 'post')]['pair_idx'] = p_arr
            else:
                ekey = f'{sid}:{side}'
                _require(ekey in self.expand_entries, f'missing expand entry {ekey}')
                entry = self.expand_entries[ekey]
                p = ROOT / entry['wf']['path']
                _require(_sha256_file(p) == entry['wf']['sha256'], f'wf npz sha256 mismatch: {ekey}')
                with np.load(p) as d:
                    self._wf_cache[key] = dict(
                        conn_feat=np.asarray(d['conn_feat'], dtype=np.float32),
                        conn_mask=np.asarray(d['conn_mask'], dtype=bool),
                        agg_feat=np.asarray(d['agg_feat'], dtype=np.float32),
                        raw178=np.asarray(d['raw178'], dtype=np.float32),
                        pair_idx=np.asarray(d['pair_idx'], dtype=np.int16) if role == 'source_train' else np.zeros((0, 2), dtype=np.int16),
                        n_total_conns=int(d['n_total_conns']),
                        n_kept_conns=int(d['n_kept_conns']),
                    )
        return self._wf_cache[key]

    def audit_summary(self) -> dict:
        pre_target = sum(v for (_, role, side, _), v in self.counts.items() if role != 'source_train' and side == 'pre')
        test_reads = sum(v for (_, role, _, _), v in self.counts.items() if role == 'target_test')
        return dict(
            target_pre_reads=int(pre_target),
            target_test_post_reads=int(test_reads),
            models_sealed=bool(self.models_sealed),
            counts={f'{p}.{r}.{s}.{c}': int(v) for (p, r, s, c), v in sorted(self.counts.items())},
        )


def _encode_side(recs: list[dict], scaler: dict, device: torch.device, *, include_pairs: bool = False) -> dict[str, torch.Tensor]:
    tr = transform_waterfall_records(recs, scaler, include_pairs=include_pairs)
    return {k: torch.as_tensor(v, device=device) for k, v in tr.items()}


def slice_wf_side(side_data: dict[str, torch.Tensor], indices: np.ndarray) -> dict[str, torch.Tensor]:
    idx = torch.as_tensor(indices, dtype=torch.long, device=side_data['conn_feat'].device)
    return {k: v.index_select(0, idx) for k, v in side_data.items()}


def prepare_lopo_source_bundle(
    store: AuditedWaterfallStore,
    target_proto: str,
    source_rows: list[dict],
    classes: list[str],
    *,
    label_key: str,
    device: str = 'cuda:0',
) -> dict:
    """Load Multi-Source paired pre+post visits and fit RobustScaler strictly on source post."""
    dev = torch.device(device)
    sids = tuple(r['session_id'] for r in source_rows)
    cap_post = ReadCapability('Full-SUP', sids, (), (), models_sealed=False)
    cap_paired = ReadCapability('Full-P', sids, (), (), models_sealed=False)

    post_recs = [store.get_waterfall(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in source_rows]
    # Load pre strictly AFTER post for paired content slot resolution
    pre_recs = [store.get_waterfall(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in source_rows]

    scaler = fit_waterfall_scaler(post_recs)
    train_post = _encode_side(post_recs, scaler, dev, include_pairs=True)
    train_pre = _encode_side(pre_recs, scaler, dev, include_pairs=True)
    mean_pairs = float((train_post['pair_mask'].sum(dim=1).float()).mean().item())

    cls_to_idx = {c: i for i, c in enumerate(classes)}
    y = np.asarray([cls_to_idx[str(r[label_key])] for r in source_rows], dtype=np.int64)
    proto_names = sorted({str(r['protocol']) for r in source_rows})
    p2i = {p: i for i, p in enumerate(proto_names)}
    proto_id = np.asarray([p2i[str(r['protocol'])] for r in source_rows], dtype=np.int64)

    return dict(
        target_proto=target_proto,
        source_rows=list(source_rows),
        source_ids=sids,
        classes=list(classes),
        label_key=label_key,
        scaler=scaler,
        train_post=train_post,
        train_pre=train_pre,
        y=torch.as_tensor(y, dtype=torch.long, device=dev),
        proto_id=torch.as_tensor(proto_id, dtype=torch.long, device=dev),
        post_raw178=np.stack([r['raw178'] for r in post_recs], axis=0),
        post_agg=np.stack([r['agg_feat'] for r in post_recs], axis=0),
        mean_paired_conns=mean_pairs,
    )


def project_target_rows(
    store: AuditedWaterfallStore,
    target_proto: str,
    rows: list[dict],
    ref_bundle: dict,
    *,
    role: str,
    split: str,
    device: str = 'cuda:0',
) -> dict:
    """Project post-only target visits through source-locked scaler."""
    _require(role in ('target_train', 'target_test') and split in ('train', 'test'), 'invalid role/split')
    dev = torch.device(device)
    sids = tuple(r['session_id'] for r in rows)
    cap = ReadCapability(
        'Full-SUP',
        sids if split == 'train' else (),
        (),
        sids if split == 'test' else (),
        models_sealed=store.models_sealed if split == 'test' else False,
    )
    recs = [store.get_waterfall(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    cls_to_idx = {c: i for i, c in enumerate(ref_bundle['classes'])}
    lkey = ref_bundle['label_key']
    y = np.asarray([cls_to_idx[str(r[lkey])] for r in rows], dtype=np.int64)
    return dict(
        target_proto=target_proto,
        rows=list(rows),
        row_index={r['session_id']: i for i, r in enumerate(rows)},
        post=_encode_side(recs, ref_bundle['scaler'], dev, include_pairs=False),
        y=torch.as_tensor(y, dtype=torch.long, device=dev),
        raw178=np.stack([r['raw178'] for r in recs], axis=0),
        agg=np.stack([r['agg_feat'] for r in recs], axis=0),
    )


def build_w1_detailed_lopo_suite(store: AuditedWaterfallStore) -> dict:
    """Suite W1: Multi-Source LOPO on Detailed-14 (3x56=168 paired src visits -> rep2 14 test visits)."""
    det = [v for v in store.expand_visits if v['cohort'] == 'detailed']
    dom_classes = sorted({v['domain'] for v in det})
    _require(len(dom_classes) == 14, f'expected 14 detailed domains, got {len(dom_classes)}')

    by_pr = {p: defaultdict(list) for p in PROTOCOLS}
    for v in det:
        by_pr[v['protocol']][v['repetition']].append(v)
    for p in PROTOCOLS:
        for r in (1, 2, 3, 4, 5):
            by_pr[p][r].sort(key=lambda x: (x['domain'], x['session_id']))
            _require(len(by_pr[p][r]) == 14, f'W1 bad count {p} r{r}')

    per_target = {}
    for tgt in PROTOCOLS:
        src_rows = []
        for sp in PROTOCOLS:
            if sp != tgt:
                for rep in (1, 3, 4, 5):
                    src_rows.extend(by_pr[sp][rep])
        tgt_pool = by_pr[tgt][1] + by_pr[tgt][3] + by_pr[tgt][4] + by_pr[tgt][5]
        subsets = {
            14: [
                dict(subset_id='w1_k14_r3', rows=list(by_pr[tgt][3])),
                dict(subset_id='w1_k14_r4', rows=list(by_pr[tgt][4])),
                dict(subset_id='w1_k14_r5', rows=list(by_pr[tgt][5])),
            ],
            28: [
                dict(subset_id='w1_k28_r34', rows=list(by_pr[tgt][3] + by_pr[tgt][4])),
                dict(subset_id='w1_k28_r45', rows=list(by_pr[tgt][4] + by_pr[tgt][5])),
                dict(subset_id='w1_k28_r13', rows=list(by_pr[tgt][1] + by_pr[tgt][3])),
            ],
            56: [
                dict(subset_id='w1_k56_all', rows=list(tgt_pool)),
            ],
        }
        # Single-source reference slices (SS/VLESS/Trojan/VMess cyclical 1-src donor)
        single_src_proto = PROTOCOLS[(PROTOCOLS.index(tgt) - 1) % len(PROTOCOLS)]
        single_src_rows = by_pr[single_src_proto][1] + by_pr[single_src_proto][3] + by_pr[single_src_proto][4] + by_pr[single_src_proto][5]
        per_target[tgt] = dict(
            source_train=src_rows,
            single_source_proto=single_src_proto,
            single_source_train=single_src_rows,
            target_pool=tgt_pool,
            target_test=list(by_pr[tgt][2]),
            subsets=subsets,
        )
    return dict(name='W1_Detailed_DOM14', classes=dom_classes, label_key='domain', per_target=per_target)


def build_w2_w3_unified_and_broad_suite(store: AuditedWaterfallStore) -> dict:
    """Suite W2 (Unified-15Act -> DOM14, 378 paired src visits/target) & W3 (Broad-Shared14 cross-day test)."""
    content_doms = {v['domain'] for v in store.content_visits}
    det_new9 = [v for v in store.expand_visits if v['cohort'] == 'detailed' and v['domain'] not in content_doms]
    for v in det_new9:
        v = v  # unified schema already has domain; attach activity below
    unified_rows = []
    for v in store.content_visits:
        rec = dict(v)
        rec['activity'] = str(v['label_id'])
        unified_rows.append(rec)
    for v in det_new9:
        rec = dict(v)
        rec['activity'] = f'detailed::{v["domain"]}'
        unified_rows.append(rec)

    act_classes = sorted({r['activity'] for r in unified_rows})
    dom_classes = sorted({r['domain'] for r in unified_rows})
    _require(len(act_classes) == 15 and len(dom_classes) == 14,
             f'expected 15 activities and 14 domains, got {len(act_classes)} / {len(dom_classes)}')

    by_pr = {p: defaultdict(list) for p in PROTOCOLS}
    for r in unified_rows:
        by_pr[r['protocol']][int(r['repetition'])].append(r)

    per_target = {}
    for tgt in PROTOCOLS:
        def train_rows_for(proto: str) -> list[dict]:
            c_rows = [r for rep in (1, 3, 4) for r in by_pr[proto][rep] if r['cohort'] == 'content']
            d_rows = [r for rep in (1, 3, 4, 5) for r in by_pr[proto][rep] if r['cohort'] != 'content']
            all_tr = c_rows + d_rows
            all_tr.sort(key=lambda x: (x['activity'], x['content_id'], x['repetition'], x['session_id']))
            return all_tr

        src_rows = []
        for sp in PROTOCOLS:
            if sp != tgt:
                src_rows.extend(train_rows_for(sp))
        tgt_pool = train_rows_for(tgt)
        tgt_test = sorted(by_pr[tgt][2], key=lambda x: (x['activity'], x['content_id'], x['session_id']))
        _require(len(src_rows) == 378 and len(tgt_pool) == 126 and len(tgt_test) == 39,
                 f'W2 {tgt} bad sizes: src={len(src_rows)}, pool={len(tgt_pool)}, te={len(tgt_test)}')

        # Build 3 deterministic 15-shot (1/activity) and 2 deterministic 30-shot (2/activity) target subsets
        by_act = defaultdict(list)
        for r in tgt_pool:
            by_act[r['activity']].append(r)
        for a in act_classes:
            by_act[a].sort(key=lambda x: (x['repetition'], x['content_id'], x['session_id']))

        s15_0 = [by_act[a][0] for a in act_classes]
        s15_1 = [by_act[a][len(by_act[a]) // 3] for a in act_classes]
        s15_2 = [by_act[a][(2 * len(by_act[a])) // 3] for a in act_classes]
        s30_0 = s15_0 + s15_1
        s30_1 = s15_1 + s15_2

        per_target[tgt] = dict(
            source_train=src_rows,
            target_pool=tgt_pool,
            target_test=tgt_test,
            subsets={
                15: [
                    dict(subset_id='w2_k15_s0', rows=s15_0),
                    dict(subset_id='w2_k15_s1', rows=s15_1),
                    dict(subset_id='w2_k15_s2', rows=s15_2),
                ],
                30: [
                    dict(subset_id='w2_k30_s0', rows=s30_0),
                    dict(subset_id='w2_k30_s1', rows=s30_1),
                ],
            },
        )

    # Suite W3: Cross-day Broad-Shared14 (24 visits/proto) using W2 act->dom rollup
    broad_by_p = {
        p: sorted([v for v in store.expand_visits if v['cohort'] == 'broad_shared14' and v['protocol'] == p],
                  key=lambda x: (x['domain'], x['url'], x['session_id']))
        for p in PROTOCOLS
    }
    act_to_dom = {r['activity']: r['domain'] for r in unified_rows}
    act_to_dom_idx = [dom_classes.index(act_to_dom[a]) for a in act_classes]

    return dict(
        name='W2_Unified_15Act_And_W3_Broad14',
        act_classes=act_classes,
        dom_classes=dom_classes,
        act_to_dom_idx=act_to_dom_idx,
        per_target=per_target,
        broad_test=broad_by_p,
    )
