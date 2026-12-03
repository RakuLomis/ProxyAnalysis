"""Zero-PCAP SHA256-verified multi-protocol cache loader, target hygiene guards, and few-shot splits."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow.parquet as pq
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c, field_codec
from eval.proxytracer_ptt_full.schedules import PRE_ARMS, ReadCapability, require_read
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches
from eval.proxytracer_ptt_q4.reader import EVENT_INVENTORY, EVENT_ROOT, raw_sources
from eval.proxytracer_ptt_q5_fr_ablation.data import (
    _directional_visit_weights,
    _encode_side_packets_to_gpu,
    build_group_donor,
)
from eval.proxytracer_ptt_q5_fr_ablation.features_fr import (
    extract_fr_representation_inputs,
    fit_fr_scaler,
    fit_robust_stat_scaler,
    transform_fr_records,
    transform_robust_stat,
)
from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_stage1 import post_data, splits

from . import PROTOCOLS

ROOT = c.ROOT
P0_INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/run-01/p0/inventory.json'
STAT_EVENT_INVENTORY_PATH = ROOT / EVENT_INVENTORY['path']

POOLED_FIELDS_MANIFEST = dict(
    path='outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/pooled-fields-complete.json',
    sha256='ae9213bf4d17e411ddbc3efe301fb7c398756b794347fc18241b1658d52aca7b',
)
VAL_POST_FIELDS_MANIFEST = dict(
    path='outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/validation-post-fields-complete.json',
    sha256='9f3b599237ea7cb98ff8b8e87bff4a34d3726f8b6c1a5e50a7e1984a2d8d34d0',
)


def _require(ok, message):
    if not bool(ok):
        raise ValueError('T1 data: ' + message)


def _read_verified_json(path, expected_sha256=None):
    payload = Path(path).read_bytes()
    if expected_sha256 is not None:
        actual = sha256(payload).hexdigest()
        _require(actual == expected_sha256, f'sha256 mismatch for {path}: {actual} != {expected_sha256}')
    return json.loads(payload.decode('utf-8'))


def load_t1_rosters():
    """Load and SHA256-verify multi-protocol PTT caches (600 sides) and W-events (960 sides)."""
    book = _read_verified_json(P0_INVENTORY_PATH)
    ev_book = _read_verified_json(STAT_EVENT_INVENTORY_PATH, EVENT_INVENTORY['sha256'])
    _require(ev_book['passed'] and len(ev_book['by_id']) == 480 and len(ev_book['scopes']) == 40,
             'invalid W-event inventory')

    visits = book['visits']
    _require(len(visits) == 480, 'expected 480 visits in p0 inventory')
    byid = {r['session_id']: r for r in visits}
    s3_scopes = {s['id']: s for s in splits.build(visits) if s['stage'] == 'S3'}
    _require(len(s3_scopes) == 25, 'expected 25 S3 scopes')

    dom_classes = list(splits.DOMAINS)
    url_classes = sorted({r['content_id'] for r in visits})
    _require(len(dom_classes) == 5 and len(url_classes) == 30, 'exact 5 domains and 30 URLs')

    # Canonical compatibility authority from Q4 sealed raw_sources (no PCAP/src extraction needed)
    q4_srcs = raw_sources()
    compat = next(iter(q4_srcs.values()))['certificate']['compatibility']

    pooled_doc = _read_verified_json(ROOT / POOLED_FIELDS_MANIFEST['path'], POOLED_FIELDS_MANIFEST['sha256'])
    val_doc = _read_verified_json(ROOT / VAL_POST_FIELDS_MANIFEST['path'], VAL_POST_FIELDS_MANIFEST['sha256'])
    _require(pooled_doc['passed'] is True and len(pooled_doc['results']) == 480, 'expected 480 pooled results')
    _require(val_doc['passed'] is True and len(val_doc['results']) == 120, 'expected 120 val-post results')

    ptt_sources = {}
    for doc_name, doc in (('pooled_fields', pooled_doc), ('validation_post_fields', val_doc)):
        for cert in doc['results']:
            sid, side = cert['session_id'], cert['side']
            _require(cert.get('passed') is True and sid in byid, f'invalid cert in {doc_name}: {sid}/{side}')
            row = byid[sid]
            _require(cert.get('compatibility') == compat, f'compatibility mismatch: {sid}/{side}')
            _require(cert.get('input') == book['captures'][sid][side], f'capture mismatch: {sid}/{side}')
            _require(cert.get('window') == [row['start_ns'], row['end_ns']], f'window mismatch: {sid}/{side}')
            key = (sid, side)
            if key in ptt_sources:
                _require(ptt_sources[key]['files']['selected']['sha256'] == cert['files']['selected']['sha256'],
                         f'conflicting selected sha256 for {key}')
            else:
                ptt_sources[key] = cert

    # Verify exact 600 rectangle coverage across all 4 protocols x reps {2(post), 3(pre+post), 4(pre+post)}
    _require(len(ptt_sources) == 600, f'expected 600 certified parse-r1 PTT entries, got {len(ptt_sources)}')
    rows_by_proto = {p: defaultdict(list) for p in PROTOCOLS}
    for r in visits:
        p, rep, sid = r['protocol'], r['repetition'], r['session_id']
        rows_by_proto[p][rep].append(r)
        if rep in (3, 4):
            _require((sid, 'pre') in ptt_sources and (sid, 'post') in ptt_sources,
                     f'missing pre/post PTT for {p} rep{rep} {sid}')
        elif rep == 2:
            _require((sid, 'post') in ptt_sources, f'missing post PTT for {p} rep2 {sid}')
    for p in PROTOCOLS:
        for rep in (1, 2, 3, 4):
            rows_by_proto[p][rep].sort(key=lambda x: (x['content_id'], x['session_id']))
            _require(len(rows_by_proto[p][rep]) == 30, f'expected 30 URLs for {p} rep{rep}')

    return dict(
        book=book,
        ev_book=ev_book,
        byid=byid,
        rows_by_proto=rows_by_proto,
        s3_scopes=s3_scopes,
        dom_classes=dom_classes,
        url_classes=url_classes,
        ptt_sources=ptt_sources,
        compat=compat,
    )


def build_fewshot_subsets(rows_by_proto):
    """Build deterministic domain-balanced few-shot target adaptation subsets shared across protocols."""
    subsets = {5: [], 10: [], 30: []}
    # Inspect canonical URL roster from shadowsocks (identical URL/domain structure across all 4 protocols)
    ref_r3 = {r['content_id']: r for r in rows_by_proto['shadowsocks'][3]}
    by_dom = defaultdict(list)
    for cid, r in sorted(ref_r3.items()):
        by_dom[r['domain']].append(cid)
    domains = sorted(by_dom)
    _require(len(domains) == 5 and all(len(by_dom[d]) >= 5 for d in domains), '5 domains with >=5 URLs each')
    for dom in domains:
        by_dom[dom].sort()

    # Selectors are lists of (content_id, repetition) pairs
    # K=5: 1 visit per domain across 3 disjoint URL subsets
    subsets[5].append(dict(subset_id='k5_s0', selectors=[(by_dom[d][0], 3) for d in domains]))
    subsets[5].append(dict(subset_id='k5_s1', selectors=[(by_dom[d][1], 4) for d in domains]))
    subsets[5].append(dict(subset_id='k5_s2', selectors=[(by_dom[d][2], 3) for d in domains]))

    # K=10: 2 visits per domain across 3 deterministic subsets
    subsets[10].append(dict(
        subset_id='k10_s0',
        selectors=[pair for d in domains for pair in ((by_dom[d][0], 3), (by_dom[d][1], 4))],
    ))
    subsets[10].append(dict(
        subset_id='k10_s1',
        selectors=[pair for d in domains for pair in ((by_dom[d][2], 3), (by_dom[d][3], 4))],
    ))
    subsets[10].append(dict(
        subset_id='k10_s2',
        selectors=[pair for d in domains for pair in ((by_dom[d][4], 3), (by_dom[d][0], 4))],
    ))

    # K=30: 1 visit per URL (rep 3 primary + rep 4 LP replication)
    all_cids = sorted(ref_r3)
    subsets[30].append(dict(subset_id='k30_r3', selectors=[(cid, 3) for cid in all_cids]))
    subsets[30].append(dict(subset_id='k30_r4', selectors=[(cid, 4) for cid in all_cids]))
    return subsets


def materialize_subset_rows(rows_by_proto, protocol, selectors):
    """Resolve [(content_id, rep), ...] into visit metadata rows for a given protocol."""
    lookup = {}
    for rep in (3, 4):
        for r in rows_by_proto[protocol][rep]:
            lookup[(r['content_id'], rep)] = r
    return [lookup[sel] for sel in selectors]


class AuditedT1Store:
    """In-memory certified multi-protocol PTT + W store with strict target pre=0 and test seal audit."""

    def __init__(self, rosters=None):
        self.rosters = rosters or load_t1_rosters()
        self.byid = self.rosters['byid']
        self.ev_book = self.rosters['ev_book']
        self.ptt_sources = self.rosters['ptt_sources']
        self._ptt_cache = {}
        self._w_cache = {}
        self.counts = defaultdict(int)
        self.models_sealed = False

    def reset_audit(self):
        self.counts.clear()

    def seal_models(self):
        self.models_sealed = True

    def unseal_for_test_reset(self):
        """Only for isolated unit tests resetting state."""
        self.models_sealed = False

    def audit_summary(self):
        by_key = {
            f'{proto}.{role}.{side}.{kind}': v
            for (proto, role, side, kind), v in sorted(self.counts.items())
        }
        target_pre_reads = sum(
            v for (_, role, side, _), v in self.counts.items()
            if role in ('target_train', 'target_test') and side == 'pre'
        )
        source_val_test_pre = sum(
            v for (_, role, side, _), v in self.counts.items()
            if role != 'source_train' and side == 'pre'
        )
        test_reads_unsealed_note = 'target_test reads require models_sealed=True at read time'
        return dict(
            target_pre_reads=target_pre_reads,
            non_source_train_pre_reads=source_val_test_pre,
            source_train_pre_reads=sum(
                v for (_, role, side, _), v in self.counts.items()
                if role == 'source_train' and side == 'pre'
            ),
            total_post_reads=sum(v for (_, _, side, _), v in self.counts.items() if side == 'post'),
            target_test_post_reads=sum(
                v for (_, role, side, _), v in self.counts.items()
                if role == 'target_test' and side == 'post'
            ),
            models_sealed=self.models_sealed,
            policy_note=test_reads_unsealed_note,
            counts=by_key,
        )

    def _check_auth(self, capability, phase, sid, side, split, role):
        _require(role in ('source_train', 'target_train', 'target_test'), f'invalid role: {role}')
        require_read(capability, arm=capability.arm, side=side, session_id=sid, split=split)
        if role in ('target_train', 'target_test'):
            _require(side == 'post', f'FORBIDDEN target pre read: role={role}, sid={sid}')
        if side == 'pre':
            _require(role == 'source_train' and split == 'train' and phase == 'A' and capability.arm in PRE_ARMS,
                     f'forbidden pre read: role={role}, arm={capability.arm}, phase={phase}, split={split}')
        if role == 'target_test' or split == 'test':
            _require(side == 'post' and self.models_sealed and capability.models_sealed,
                     f'test post requires models_sealed=True (store={self.models_sealed}, cap={capability.models_sealed})')

    def get_ptt(self, sid, side, capability, phase, split, role):
        self._check_auth(capability, phase, sid, side, split, role)
        proto = self.byid[sid]['protocol']
        self.counts[(proto, role, side, 'ptt')] += 1
        key = (sid, side)
        if key not in self._ptt_cache:
            cert = self.ptt_sources.get(key)
            _require(cert is not None, f'missing certified PTT source for {sid}/{side}')
            sel_ref = cert['files']['selected']
            payload = (ROOT / sel_ref['path']).read_bytes()
            _require(sha256(payload).hexdigest() == sel_ref['sha256'], f'PTT selected sha256 mismatch: {sid}/{side}')
            pkg = json.loads(payload.decode('utf-8'))
            _require(pkg['session_id'] == sid and pkg['side'] == side, 'PTT pkg identity mismatch')
            self._ptt_cache[key] = pkg
        return self._ptt_cache[key]

    def get_w_features(self, sid, side, capability, phase, split, role):
        self._check_auth(capability, phase, sid, side, split, role)
        proto = self.byid[sid]['protocol']
        self.counts[(proto, role, side, 'w')] += 1
        key = (sid, side)
        if key not in self._w_cache:
            row = self.byid[sid]
            ev_ref = self.ev_book['event_refs'][sid][side]
            expected = (EVENT_ROOT / sid / f'{side}-W-events.parquet').as_posix()
            _require(ev_ref['path'] == expected, f'unexpected W path: {ev_ref["path"]}')
            payload = (ROOT / ev_ref['path']).read_bytes()
            _require(sha256(payload).hexdigest() == ev_ref['sha256'], f'W parquet sha256 mismatch: {sid}/{side}')
            stream = pq.ParquetFile(BytesIO(payload))
            _require(stream.schema_arrow.names == list(post_data.EVENT_SCHEMA)
                     and stream.metadata.num_rows == ev_ref['rows'], f'W schema/rows mismatch: {sid}/{side}')
            table = stream.read(columns=list(post_data.EVENT_COLUMNS))
            _require(all(col.null_count == 0 for col in table.columns), f'null W columns: {sid}/{side}')
            arrays = tuple(col.to_numpy() for col in table.columns)
            t = arrays[0]
            _require(np.all((t >= row['start_ns']) & (t < row['end_ns'])), f'W window violation: {sid}/{side}')
            raw178 = stat_features.from_arrays(*arrays)
            fr = extract_fr_representation_inputs(*arrays)
            self._w_cache[key] = dict(raw178=raw178, fr=fr)
        return self._w_cache[key]


def _encode_side_bundle(pkgs, w_feats, codec, fr_scaler, robust_stat_scaler, device):
    raw178 = np.stack([w['raw178'] for w in w_feats], axis=0)
    ptt = _encode_side_packets_to_gpu(pkgs, codec, device)
    return dict(
        ptt=ptt,
        raw178=raw178,
        robust_stat=torch.as_tensor(transform_robust_stat(raw178, robust_stat_scaler), device=device, dtype=torch.float32),
        fr={k: torch.as_tensor(v, device=device) for k, v in transform_fr_records([w['fr'] for w in w_feats], fr_scaler).items()},
    )


def prepare_source_bundle(store, source_proto, *, include_pre=True, device='cuda:0'):
    """Fit post-only codec, FixedBN stats, and FR/STAT scalers strictly on Source A reps {3,4} post."""
    device = torch.device(device)
    rows_by_rep = store.rosters['rows_by_proto'][source_proto]
    train_rows = rows_by_rep[3] + rows_by_rep[4]
    train_ids = tuple(r['session_id'] for r in train_rows)

    cap_post = ReadCapability('Full-SUP', train_ids, (), (), models_sealed=False)
    cap_paired = ReadCapability('Full-P', train_ids, (), (), models_sealed=False)

    post_pkgs = [store.get_ptt(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in train_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(train_rows, post_pkgs)}, list(train_ids))

    per_parent_batches = []
    for r, pkg in zip(train_rows, post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(device))
        per_parent_batches.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent_batches, codec, list(train_ids))

    post_w = [store.get_w_features(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in train_rows]
    post_raw178 = np.stack([w['raw178'] for w in post_w], axis=0)
    robust_stat_scaler = fit_robust_stat_scaler(post_raw178)
    fr_scaler = fit_fr_scaler([w['fr'] for w in post_w])

    train_post = _encode_side_bundle(post_pkgs, post_w, codec, fr_scaler, robust_stat_scaler, device)
    train_pre = None
    if include_pre:
        pre_pkgs = [store.get_ptt(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        pre_w = [store.get_w_features(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        train_pre = _encode_side_bundle(pre_pkgs, pre_w, codec, fr_scaler, robust_stat_scaler, device)

    return dict(
        protocol=source_proto,
        train_rows=train_rows,
        train_ids=train_ids,
        dom_classes=list(store.rosters['dom_classes']),
        url_classes=list(store.rosters['url_classes']),
        codec=codec,
        bn_stats=bn_stats,
        robust_stat_scaler=robust_stat_scaler,
        fr_scaler=fr_scaler,
        train_post=train_post,
        train_pre=train_pre,
        group_donor=build_group_donor(train_rows),
        microbatch=4096,
    )


def project_target_rows(store, target_proto, rows, source_bundle, *, role, split, device='cuda:0'):
    """Project target protocol B post-only visits using strictly source A's locked codec/scalers."""
    _require(role in ('target_train', 'target_test') and split in ('train', 'test'), 'invalid target role/split')
    device = torch.device(device)
    ids = tuple(r['session_id'] for r in rows)
    if split == 'train':
        cap = ReadCapability('Full-SUP', ids, (), (), models_sealed=False)
    else:
        cap = ReadCapability('Full-SUP', (), (), ids, models_sealed=store.models_sealed)
    pkgs = [store.get_ptt(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    w_feats = [store.get_w_features(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    side_data = _encode_side_bundle(
        pkgs,
        w_feats,
        source_bundle['codec'],
        source_bundle['fr_scaler'],
        source_bundle['robust_stat_scaler'],
        device,
    )
    row_index = {r['session_id']: i for i, r in enumerate(rows)}
    return dict(protocol=target_proto, rows=rows, row_index=row_index, post=side_data, microbatch=4096)


def slice_projected_side(side_data, indices, device='cuda:0'):
    """Slice pre-encoded GPU packet/FR tensors along exact row indices without re-reading disk."""
    device = torch.device(device)
    ptt = side_data['ptt']
    vop = ptt['visit_of_packet'].cpu().numpy()
    cv = ptt['connection_to_visit'].cpu().numpy()
    ci = ptt['connection_index']
    d_idx = ptt['direction_idx']
    presence = ptt['presence']
    observed = ptt['observed']
    fvals = ptt['field_values']

    pkt_idx_parts, sub_ci_parts, sub_cv_list = [], [], []
    conn_offset = 0
    for new_v, old_v in enumerate(indices):
        pm = np.flatnonzero(vop == old_v)
        cm = np.flatnonzero(cv == old_v)
        p_lo, p_hi = int(pm[0]), int(pm[-1]) + 1
        c_lo, c_hi = int(cm[0]), int(cm[-1]) + 1
        pkt_idx_parts.append(torch.arange(p_lo, p_hi, device=device, dtype=torch.long))
        sub_ci_parts.append((ci[p_lo:p_hi] - c_lo) + conn_offset)
        n_c = c_hi - c_lo
        sub_cv_list.extend([new_v] * n_c)
        conn_offset += n_c

    pkt_idx = torch.cat(pkt_idx_parts, dim=0)
    sub_ci = torch.cat(sub_ci_parts, dim=0)
    sub_cv = torch.tensor(sub_cv_list, dtype=torch.long, device=device)
    sub_d = d_idx[pkt_idx]
    n_sub = len(indices)
    w_all, w_up, w_down = _directional_visit_weights(sub_ci, sub_cv, sub_d, n_sub)
    sub_ptt = dict(
        field_values={k: v[pkt_idx] for k, v in fvals.items()},
        presence=presence[pkt_idx],
        observed=observed[pkt_idx],
        direction_idx=sub_d,
        connection_index=sub_ci,
        connection_to_visit=sub_cv,
        visit_of_packet=sub_cv[sub_ci],
        w_all=w_all,
        w_up=w_up,
        w_down=w_down,
        n_visits=n_sub,
    )
    sel = torch.tensor(indices, device=device, dtype=torch.long)
    return dict(
        ptt=sub_ptt,
        raw178=side_data['raw178'][indices],
        robust_stat=side_data['robust_stat'][sel],
        fr={k: v[sel] for k, v in side_data['fr'].items()},
    )


def prepare_target_scratch_train(store, target_proto, subset_rows, *, device='cuda:0'):
    """Fit codec, FixedBN, FR/STAT scalers strictly on Target B's few-shot post subset (zero A, zero test)."""
    device = torch.device(device)
    train_ids = tuple(r['session_id'] for r in subset_rows)
    cap = ReadCapability('Full-SUP', train_ids, (), (), models_sealed=False)
    post_pkgs = [store.get_ptt(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in subset_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(subset_rows, post_pkgs)}, list(train_ids))

    per_parent_batches = []
    for r, pkg in zip(subset_rows, post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(device))
        per_parent_batches.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent_batches, codec, list(train_ids))

    post_w = [store.get_w_features(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in subset_rows]
    post_raw178 = np.stack([w['raw178'] for w in post_w], axis=0)
    robust_stat_scaler = fit_robust_stat_scaler(post_raw178)
    fr_scaler = fit_fr_scaler([w['fr'] for w in post_w])

    train_post = _encode_side_bundle(post_pkgs, post_w, codec, fr_scaler, robust_stat_scaler, device)
    return dict(
        protocol=target_proto,
        train_rows=subset_rows,
        train_ids=train_ids,
        dom_classes=list(store.rosters['dom_classes']),
        url_classes=list(store.rosters['url_classes']),
        codec=codec,
        bn_stats=bn_stats,
        robust_stat_scaler=robust_stat_scaler,
        fr_scaler=fr_scaler,
        train_post=train_post,
        microbatch=4096,
    )


def prepare_s3_fr_fold_data(store, proto, fold, *, role_prefix='s3', device='cuda:0'):
    """Load strictly post-side W-event FR+STAT178 arrays for canonical S3 unseen-URL fold (0..4)."""
    device = torch.device(device)
    scope = store.rosters['s3_scopes'][f'S3-DOM-{proto}-{fold}']
    byid = store.byid
    train_rows = [byid[s] for s in scope['train']]
    test_rows = [byid[s] for s in scope['test']]
    train_ids = tuple(r['session_id'] for r in train_rows)
    test_ids = tuple(r['session_id'] for r in test_rows)
    _require(not ({r['content_id'] for r in train_rows} & {r['content_id'] for r in test_rows}),
             'S3 train and test content_ids must be strictly disjoint')
    return scope, train_rows, test_rows, train_ids, test_ids
