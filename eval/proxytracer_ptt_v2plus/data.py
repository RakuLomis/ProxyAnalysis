"""Data store wrapper for V2Plus covering Part I (K=90 VLESS + 4-proto FR+) and Part II (T1 12-pair)."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow.parquet as pq
import numpy as np
import torch

from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches
from eval.proxytracer_ptt_full import common as c, field_codec
from eval.proxytracer_ptt_full.schedules import PRE_ARMS, ReadCapability, require_read
from eval.proxytracer_ptt_q4.reader import EVENT_ROOT
from eval.proxytracer_ptt_q5_fr_ablation.data import (
    AuditedRawStore,
    _directional_visit_weights,
    _encode_side_packets_to_gpu,
    build_group_donor,
    load_vless_rosters,
)
from eval.proxytracer_ptt_t1_transfer.data import (
    AuditedT1Store,
    build_fewshot_subsets,
    load_t1_rosters,
    materialize_subset_rows,
    prepare_s3_fr_fold_data,
)
from eval.proxytracer_stage1 import post_data

from .features_v2plus import (
    extract_v2plus_inputs,
    fit_v2plus_scaler,
    transform_v2plus_records,
)

ROOT = c.ROOT


def _require(ok, message):
    if not bool(ok):
        raise ValueError('V2Plus data: ' + message)


def _read_w_arrays(byid, ev_book, sid, side):
    row = byid[sid]
    ev_ref = ev_book['event_refs'][sid][side]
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
    return arrays


class V2PlusT1Store(AuditedT1Store):
    """AuditedT1Store extended with V2Plus multi-scale + partitioned distribution feature extraction."""

    def __init__(self, rosters=None):
        super().__init__(rosters)
        self._v2p_cache = {}

    def get_v2plus_features(self, sid, side, capability, phase, split, role):
        self._check_auth(capability, phase, sid, side, split, role)
        proto = self.byid[sid]['protocol']
        self.counts[(proto, role, side, 'v2plus_w')] += 1
        key = (sid, side)
        if key not in self._v2p_cache:
            arrays = _read_w_arrays(self.byid, self.ev_book, sid, side)
            # Reuse cached raw178 if already computed
            raw178 = self._w_cache[key]['raw178'] if key in self._w_cache else stat_features.from_arrays(*arrays)
            self._v2p_cache[key] = extract_v2plus_inputs(*arrays, raw178=raw178)
        return self._v2p_cache[key]


class V2PlusVlessRawStore(AuditedRawStore):
    """AuditedRawStore (210 VLESS PTT sides across reps 1..4) with V2Plus feature extraction."""

    def __init__(self, rosters=None):
        super().__init__(rosters)
        self._v2p_cache = {}

    def get_v2plus_features(self, sid, side, capability, phase, split):
        self._check_auth(capability, phase, sid, side, split)
        self.counts[(side, split, 'v2plus_w')] += 1
        key = (sid, side)
        if key not in self._v2p_cache:
            arrays = _read_w_arrays(self.byid, self.ev_book, sid, side)
            raw178 = self._w_cache[key]['raw178'] if key in self._w_cache else stat_features.from_arrays(*arrays)
            self._v2p_cache[key] = extract_v2plus_inputs(*arrays, raw178=raw178)
        return self._v2p_cache[key]


def _encode_v2plus_side_bundle(pkgs, v2p_recs, codec, v2p_scaler, device):
    transformed = transform_v2plus_records(v2p_recs, v2p_scaler)
    ptt = _encode_side_packets_to_gpu(pkgs, codec, device) if pkgs is not None else None
    return dict(
        ptt=ptt,
        v2plus={k: torch.as_tensor(v, device=device) for k, v in transformed.items()},
    )


def prepare_t1_source_bundle(store, source_proto, *, include_pre=True, device='cuda:0'):
    """Fit post-only codec, FixedBN, and V2Plus scaler strictly on Source A reps {3,4} post."""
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

    post_v2p = [store.get_v2plus_features(r['session_id'], 'post', cap_post, 'B', 'train', 'source_train') for r in train_rows]
    v2p_scaler = fit_v2plus_scaler(post_v2p)
    train_post = _encode_v2plus_side_bundle(post_pkgs, post_v2p, codec, v2p_scaler, device)

    train_pre = None
    if include_pre:
        pre_pkgs = [store.get_ptt(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        pre_v2p = [store.get_v2plus_features(r['session_id'], 'pre', cap_paired, 'A', 'train', 'source_train') for r in train_rows]
        train_pre = _encode_v2plus_side_bundle(pre_pkgs, pre_v2p, codec, v2p_scaler, device)

    return dict(
        protocol=source_proto,
        train_rows=train_rows,
        train_ids=train_ids,
        dom_classes=list(store.rosters['dom_classes']),
        url_classes=list(store.rosters['url_classes']),
        codec=codec,
        bn_stats=bn_stats,
        v2p_scaler=v2p_scaler,
        train_post=train_post,
        train_pre=train_pre,
        group_donor=build_group_donor(train_rows),
        microbatch=4096,
    )


def project_t1_target_rows(store, target_proto, rows, ref_bundle, *, role, split, device='cuda:0'):
    """Project target protocol B post-only visits through locked ref_bundle coordinates."""
    _require(role in ('target_train', 'target_test') and split in ('train', 'test'), 'invalid role/split')
    device = torch.device(device)
    ids = tuple(r['session_id'] for r in rows)
    cap = ReadCapability('Full-SUP', ids if split == 'train' else (), (), ids if split == 'test' else (),
                         models_sealed=store.models_sealed if split == 'test' else False)
    pkgs = [store.get_ptt(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    v2p_recs = [store.get_v2plus_features(r['session_id'], 'post', cap, 'B', split, role) for r in rows]
    side_data = _encode_v2plus_side_bundle(pkgs, v2p_recs, ref_bundle['codec'], ref_bundle['v2p_scaler'], device)
    row_index = {r['session_id']: i for i, r in enumerate(rows)}
    return dict(protocol=target_proto, rows=rows, row_index=row_index, post=side_data, microbatch=4096)


def prepare_t1_scratch_train(store, target_proto, subset_rows, *, device='cuda:0'):
    """Fit codec, FixedBN, and V2Plus scaler strictly on Target B few-shot post subset."""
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
    post_v2p = [store.get_v2plus_features(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in subset_rows]
    v2p_scaler = fit_v2plus_scaler(post_v2p)
    train_post = _encode_v2plus_side_bundle(post_pkgs, post_v2p, codec, v2p_scaler, device)
    return dict(
        protocol=target_proto,
        train_rows=subset_rows,
        train_ids=train_ids,
        dom_classes=list(store.rosters['dom_classes']),
        url_classes=list(store.rosters['url_classes']),
        codec=codec,
        bn_stats=bn_stats,
        v2p_scaler=v2p_scaler,
        train_post=train_post,
        microbatch=4096,
    )


def slice_v2plus_side(side_data, indices, device='cuda:0'):
    """Slice pre-encoded V2Plus GPU bundle along exact row indices."""
    device = torch.device(device)
    sub_ptt = None
    if side_data['ptt'] is not None:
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
        v2plus={k: v[sel] for k, v in side_data['v2plus'].items()},
    )


def prepare_vless_k90_split_bundle(raw_store, inner_repeat, *, include_eval=True, device='cuda:0'):
    """Prepare Q5-compatible K=90 VLESS split (inner i2/i3/i4 or outer rep1) with V2Plus inputs."""
    device = torch.device(device)
    dom_scope = raw_store.rosters['scopes']['S1-DOM-vless-1']
    url_scope = raw_store.rosters['scopes']['S1-URL-vless-1']
    byid = raw_store.byid
    all_train = [byid[s] for s in dom_scope['train']]
    if inner_repeat is not None:
        train_rows = [r for r in all_train if r['repetition'] != inner_repeat]
        eval_rows = [r for r in all_train if r['repetition'] == inner_repeat]
        eval_split = 'validation'
    else:
        train_rows = all_train
        eval_rows = [byid[s] for s in dom_scope['test']]
        eval_split = 'test'

    train_ids = tuple(r['session_id'] for r in train_rows)
    eval_ids = tuple(r['session_id'] for r in eval_rows)
    cap_post = ReadCapability(
        'Full-SUP', train_ids,
        eval_ids if eval_split == 'validation' else (),
        eval_ids if eval_split == 'test' else (),
        models_sealed=(eval_split == 'test'),
    )
    cap_paired = ReadCapability(
        'Full-P', train_ids,
        eval_ids if eval_split == 'validation' else (),
        eval_ids if eval_split == 'test' else (),
        models_sealed=(eval_split == 'test'),
    )

    train_post_pkgs = [raw_store.get_ptt(r['session_id'], 'post', cap_post, 'B', 'train') for r in train_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(train_rows, train_post_pkgs)}, list(train_ids))
    per_parent_batches = []
    for r, pkg in zip(train_rows, train_post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(device))
        per_parent_batches.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent_batches, codec, list(train_ids))

    train_post_v2p = [raw_store.get_v2plus_features(r['session_id'], 'post', cap_post, 'B', 'train') for r in train_rows]
    v2p_scaler = fit_v2plus_scaler(train_post_v2p)
    train_post = _encode_v2plus_side_bundle(train_post_pkgs, train_post_v2p, codec, v2p_scaler, device)

    train_pre_pkgs = [raw_store.get_ptt(r['session_id'], 'pre', cap_paired, 'A', 'train') for r in train_rows]
    train_pre_v2p = [raw_store.get_v2plus_features(r['session_id'], 'pre', cap_paired, 'A', 'train') for r in train_rows]
    train_pre = _encode_v2plus_side_bundle(train_pre_pkgs, train_pre_v2p, codec, v2p_scaler, device)

    eval_post = None
    if include_eval:
        eval_post_pkgs = [raw_store.get_ptt(r['session_id'], 'post', cap_post, 'B', eval_split) for r in eval_rows]
        eval_post_v2p = [raw_store.get_v2plus_features(r['session_id'], 'post', cap_post, 'B', eval_split) for r in eval_rows]
        eval_post = _encode_v2plus_side_bundle(eval_post_pkgs, eval_post_v2p, codec, v2p_scaler, device)

    return dict(
        protocol='vless',
        inner_repeat=inner_repeat,
        eval_split=eval_split,
        train_rows=train_rows,
        eval_rows=eval_rows,
        dom_classes=list(dom_scope['classes']),
        url_classes=list(url_scope['classes']),
        codec=codec,
        bn_stats=bn_stats,
        v2p_scaler=v2p_scaler,
        train_post=train_post,
        train_pre=train_pre,
        eval_post=eval_post,
        group_donor=build_group_donor(train_rows),
        microbatch=4096,
    )


def project_vless_k90_eval(raw_store, bundle, *, device='cuda:0'):
    """Sealed evaluation-time projection of VLESS K=90 eval_rows (used for Outer-Rep1 after training)."""
    device = torch.device(device)
    train_ids = tuple(r['session_id'] for r in bundle['train_rows'])
    eval_ids = tuple(r['session_id'] for r in bundle['eval_rows'])
    eval_split = bundle['eval_split']
    cap_post = ReadCapability(
        'Full-SUP', train_ids,
        eval_ids if eval_split == 'validation' else (),
        eval_ids if eval_split == 'test' else (),
        models_sealed=(eval_split == 'test'),
    )
    eval_post_pkgs = [raw_store.get_ptt(r['session_id'], 'post', cap_post, 'B', eval_split) for r in bundle['eval_rows']]
    eval_post_v2p = [raw_store.get_v2plus_features(r['session_id'], 'post', cap_post, 'B', eval_split) for r in bundle['eval_rows']]
    return _encode_v2plus_side_bundle(eval_post_pkgs, eval_post_v2p, bundle['codec'], bundle['v2p_scaler'], device)
