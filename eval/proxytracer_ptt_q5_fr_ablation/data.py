"""Certified cache loader, strict read audit, and pre-compacted GPU microbatches."""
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
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS, FIELDS
from eval.proxytracer_ptt_full.full_model import EXPERT_NAMES, upstream_modules
from eval.proxytracer_ptt_full.schedules import ReadCapability, require_read
from eval.proxytracer_ptt_q4.reader import EVENT_INVENTORY, EVENT_ROOT, raw_sources
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches
from eval.proxytracer_ptt_q4_f1_nr2.pooling import SegmentPlan
from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_stage1 import post_data

from .features_fr import (
    extract_fr_representation_inputs,
    fit_fr_scaler,
    fit_robust_stat_scaler,
    transform_fr_records,
    transform_robust_stat,
)

ROOT = c.ROOT
INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/run-01/p0/inventory.json'
STAT_EVENT_INVENTORY_PATH = ROOT / EVENT_INVENTORY['path']
VLESS_SCOPES = ('S1-DOM-vless-1', 'S1-URL-vless-1')
EXPERT_NODE_FIELDS = None


def _require(ok, message):
    if not bool(ok):
        raise ValueError('Q5 data: ' + message)


def load_vless_rosters():
    """Load certified VLESS inventories and verify DOM5/URL30 alignment."""
    book = json.loads(INVENTORY_PATH.read_text(encoding='utf-8'))
    ev_book = json.loads(STAT_EVENT_INVENTORY_PATH.read_text(encoding='utf-8'))
    _require(ev_book['passed'] and len(ev_book['by_id']) == 480, 'valid W-event inventory')
    scopes = {s['id']: s for s in book['scopes'] if s['id'] in VLESS_SCOPES}
    _require(set(scopes) == set(VLESS_SCOPES), 'missing VLESS scopes')
    dom_s, url_s = scopes['S1-DOM-vless-1'], scopes['S1-URL-vless-1']
    _require(dom_s['train'] == url_s['train'] and dom_s['test'] == url_s['test']
             and dom_s['inner_repeats'] == url_s['inner_repeats'],
             'DOM5 and URL30 VLESS splits must align')
    byid = {r['session_id']: r for r in book['visits']}
    vless_rows = [byid[sid] for sid in (*dom_s['train'], *dom_s['test'])]
    _require(len(vless_rows) == 120 and all(r['protocol'] == 'vless' for r in vless_rows),
             'exact 120 VLESS visits')
    return dict(book=book, ev_book=ev_book, scopes=scopes, byid=byid)


class AuditedRawStore:
    """In-memory certified packet & W-event store with strict side/split read auditing."""

    def __init__(self, rosters=None):
        self.rosters = rosters or load_vless_rosters()
        self.sources = raw_sources()
        self.byid = self.rosters['byid']
        self.ev_book = self.rosters['ev_book']
        self._ptt_cache = {}
        self._w_cache = {}
        self.read_log = []
        self.counts = defaultdict(int)

    def reset_audit(self):
        self.read_log.clear()
        self.counts.clear()

    def audit_summary(self):
        return dict(
            counts={f'{side}.{split}.{kind}': v for (side, split, kind), v in sorted(self.counts.items())},
            pre_reads_val=sum(v for (side, split, _), v in self.counts.items() if side == 'pre' and split == 'validation'),
            pre_reads_test=sum(v for (side, split, _), v in self.counts.items() if side == 'pre' and split == 'test'),
            pre_reads_total=sum(v for (side, _, _), v in self.counts.items() if side == 'pre'),
            post_reads_total=sum(v for (side, _, _), v in self.counts.items() if side == 'post'),
        )

    def _check_auth(self, capability, phase, sid, side, split):
        require_read(capability, arm=capability.arm, side=side, session_id=sid, split=split)
        if side == 'pre':
            _require(split == 'train' and phase == 'A' and capability.arm in ('Full-P', 'Full-G'),
                     f'forbidden pre read: arm={capability.arm}, phase={phase}, split={split}')
        if split == 'test':
            _require(side == 'post' and capability.models_sealed, 'test post requires models_sealed')

    def get_ptt(self, sid, side, capability, phase, split):
        self._check_auth(capability, phase, sid, side, split)
        self.counts[(side, split, 'ptt')] += 1
        key = (sid, side)
        if key not in self._ptt_cache:
            src = self.sources.get(key)
            _require(src is not None, f'missing certified PTT source for {sid}/{side}')
            cert = src['certificate']
            sel_ref = cert['files']['selected']
            path = ROOT / sel_ref['path']
            payload = path.read_bytes()
            _require(sha256(payload).hexdigest() == sel_ref['sha256'], f'PTT sha256 mismatch: {sid}/{side}')
            pkg = json.loads(payload.decode('utf-8'))
            _require(pkg['session_id'] == sid and pkg['side'] == side, 'PTT pkg identity mismatch')
            self._ptt_cache[key] = pkg
        return self._ptt_cache[key]

    def get_w_features(self, sid, side, capability, phase, split):
        self._check_auth(capability, phase, sid, side, split)
        self.counts[(side, split, 'w')] += 1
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


def build_group_donor(rows, seed=0):
    """Deterministic no-self permutation within identical content_id (URL) visits."""
    by_url = defaultdict(list)
    for i, r in enumerate(rows):
        by_url[r['content_id']].append(i)
    donor = list(range(len(rows)))
    for url, idxs in sorted(by_url.items()):
        _require(len(idxs) >= 2, f'need >=2 visits per URL for Group donor: {url}')
        for pos, src_i in enumerate(idxs):
            donor[src_i] = idxs[(pos + 1) % len(idxs)]
    for i, j in enumerate(donor):
        _require(i != j and rows[i]['content_id'] == rows[j]['content_id'], 'valid deranged donor')
    return donor


def _directional_visit_weights(connection_index, connection_to_visit, direction_idx, n_visits):
    """Return (w_all, w_up, w_down) per packet where up/down normalize over present directional packets per conn."""
    device = connection_index.device
    w_all, _, _ = packet_visit_weights(connection_index, connection_to_visit, n_visits)
    n_conn = int(connection_to_visit.numel())
    out = [w_all]
    for target_dir in (0, 1):  # 0 => up (+1), 1 => down (-1)
        mask = (direction_idx == target_dir)
        if not mask.any():
            out.append(torch.zeros_like(w_all))
            continue
        conn_counts = torch.bincount(connection_index[mask], minlength=n_conn)
        has_conn = conn_counts > 0
        visit_conn_counts = torch.bincount(connection_to_visit[has_conn], minlength=n_visits)
        denom = conn_counts[connection_index].to(torch.float32) * visit_conn_counts[connection_to_visit[connection_index]].to(torch.float32)
        w_dir = torch.where(mask & (denom > 0), denom.reciprocal(), torch.zeros_like(w_all))
        out.append(w_dir)
    return out[0], out[1], out[2]


def _encode_side_packets_to_gpu(pkgs, codec, device):
    """Transform cached selected.json packages into concatenated CUDA tensors + directional weights."""
    values_out = defaultdict(list)
    presences, observations, dir_indices, connections, parents = [], [], [], [], []
    for parent, pkg in enumerate(pkgs):
        records = pkg['records']
        values, presence, observed = field_codec.transform(records, codec, device=str(device))
        mapping = {v: i for i, v in enumerate(sorted({r['conn_key'] for r in records}))}
        local_conn = torch.tensor([mapping[r['conn_key']] for r in records], device=device, dtype=torch.long)
        d_idx = torch.tensor([0 if r['direction'] > 0 else 1 for r in records], device=device, dtype=torch.long)
        for name, val in values.items():
            values_out[name].append(val)
        presences.append(presence)
        observations.append(observed)
        dir_indices.append(d_idx)
        connections.append(local_conn + len(parents))
        parents.extend([parent] * len(mapping))

    n_visits = len(pkgs)
    ci = torch.cat(connections, dim=0)
    cv = torch.tensor(parents, dtype=torch.long, device=device)
    d_cat = torch.cat(dir_indices, dim=0)
    w_all, w_up, w_down = _directional_visit_weights(ci, cv, d_cat, n_visits)
    return dict(
        field_values={name: torch.cat(vs, dim=0) for name, vs in values_out.items()},
        presence=torch.cat(presences, dim=0),
        observed=torch.cat(observations, dim=0),
        direction_idx=d_cat,
        connection_index=ci,
        connection_to_visit=cv,
        visit_of_packet=cv[ci],
        w_all=w_all,
        w_up=w_up,
        w_down=w_down,
        n_visits=n_visits,
    )


def precompact_microbatches(encoded_side, model_template, *, microbatch=4096):
    """Pre-build static PyG Data topologies (including active expert sub-selections) per microbatch."""
    _, pyg = upstream_modules()
    device = encoded_side['presence'].device
    n_pkts = int(encoded_side['presence'].shape[0])
    presence = encoded_side['presence']
    visit_of_pkt = encoded_side['visit_of_packet']
    n_visits = encoded_side['n_visits']

    chunks = []
    for start in range(0, n_pkts, microbatch):
        stop = min(start + microbatch, n_pkts)
        bs = stop - start
        pres_chunk = presence[start:stop]
        expert_data = {}
        expert_physical = {}
        for idx, name in enumerate(model_template.gnn_expert_names):
            expert = model_template.experts[name]
            nodes = len(expert.node_fields)
            physical = [f for f in expert.node_fields if f in model_template.shared_field_embedder.embedding_slices]
            active = torch.nonzero(pres_chunk[:, idx] > 0.0, as_tuple=False).view(-1)
            n_act = int(active.numel())
            expert_physical[name] = (physical, active)
            if n_act > 0:
                from torch_geometric.data import Data
                data = Data(
                    edge_index=pyg.repeat_edge_index_for_graphs(expert.edge_index, nodes, n_act),
                    batch=torch.arange(n_act, device=device).repeat_interleave(nodes),
                    y=torch.zeros(n_act, dtype=torch.long, device=device),
                    num_nodes=nodes * n_act,
                    original_graph_indices=active,
                )
                for field in physical:
                    val = encoded_side['field_values'][field][start:stop][active]
                    layer_key = model_template.shared_field_embedder.field_to_key_map[field]
                    layer = model_template.shared_field_embedder.embedding_layers[layer_key]
                    if isinstance(layer, torch.nn.Embedding):
                        val = val.reshape(n_act)
                    data[field] = val
                expert_data[name] = data
            else:
                expert_data[name] = None
        chunks.append(dict(
            start=start,
            stop=stop,
            batch_size=bs,
            presence=pres_chunk,
            observed=encoded_side['observed'][start:stop],
            direction_idx=encoded_side['direction_idx'][start:stop],
            visit_of_packet=visit_of_pkt[start:stop],
            w_all=encoded_side['w_all'][start:stop],
            w_up=encoded_side['w_up'][start:stop],
            w_down=encoded_side['w_down'][start:stop],
            expert_data=expert_data,
            expert_physical=expert_physical,
        ))
    return dict(
        chunks=chunks,
        n_visits=n_visits,
        plan=SegmentPlan(visit_of_pkt, n_visits),
        n_packets=n_pkts,
    )


def prepare_split_bundle(store, inner_repeat, *, include_train_pre=True, device='cuda:0', microbatch=4096):
    """Prepare one split (inner_repeat in {2,3,4} or None for outer rep1) with train-post-only scalers."""
    device = torch.device(device)
    dom_scope = store.rosters['scopes']['S1-DOM-vless-1']
    url_scope = store.rosters['scopes']['S1-URL-vless-1']
    byid = store.byid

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
        'Full-SUP',
        train_ids,
        eval_ids if eval_split == 'validation' else (),
        eval_ids if eval_split == 'test' else (),
        models_sealed=(eval_split == 'test'),
    )
    cap_paired = ReadCapability(
        'Full-P',
        train_ids,
        eval_ids if eval_split == 'validation' else (),
        eval_ids if eval_split == 'test' else (),
        models_sealed=(eval_split == 'test'),
    )

    train_post_pkgs = [store.get_ptt(r['session_id'], 'post', cap_post, 'B', 'train') for r in train_rows]
    codec = field_codec.fit({r['session_id']: pkg for r, pkg in zip(train_rows, train_post_pkgs)}, list(train_ids))

    # Fit FixedPopulationBatchNorm1d statistics strictly on train post once per parent
    per_parent_batches = []
    for r, pkg in zip(train_rows, train_post_pkgs):
        vals, pres, obs = field_codec.transform(pkg['records'], codec, device=str(device))
        per_parent_batches.append((r['session_id'], dict(field_values=vals, presence=pres, observed=obs)))
    bn_stats = statistics_from_encoded_batches(per_parent_batches, codec, list(train_ids))

    # Extract W-event features (STAT178 + FR sequences) on train post
    train_post_w = [store.get_w_features(r['session_id'], 'post', cap_post, 'B', 'train') for r in train_rows]
    train_post_raw178 = np.stack([w['raw178'] for w in train_post_w], axis=0)
    robust_stat_scaler = fit_robust_stat_scaler(train_post_raw178)
    fr_scaler = fit_fr_scaler([w['fr'] for w in train_post_w])

    # Eval post (val or outer test): strictly post-only
    eval_post_pkgs = [store.get_ptt(r['session_id'], 'post', cap_post, 'B', eval_split) for r in eval_rows]
    eval_post_w = [store.get_w_features(r['session_id'], 'post', cap_post, 'B', eval_split) for r in eval_rows]
    eval_post_raw178 = np.stack([w['raw178'] for w in eval_post_w], axis=0)

    train_post_ptt = _encode_side_packets_to_gpu(train_post_pkgs, codec, device)
    eval_post_ptt = _encode_side_packets_to_gpu(eval_post_pkgs, codec, device)

    train_post_data = dict(
        ptt=train_post_ptt,
        raw178=train_post_raw178,
        robust_stat=torch.as_tensor(transform_robust_stat(train_post_raw178, robust_stat_scaler), device=device, dtype=torch.float32),
        fr={k: torch.as_tensor(v, device=device) for k, v in transform_fr_records([w['fr'] for w in train_post_w], fr_scaler).items()},
    )
    eval_post_data = dict(
        ptt=eval_post_ptt,
        raw178=eval_post_raw178,
        robust_stat=torch.as_tensor(transform_robust_stat(eval_post_raw178, robust_stat_scaler), device=device, dtype=torch.float32),
        fr={k: torch.as_tensor(v, device=device) for k, v in transform_fr_records([w['fr'] for w in eval_post_w], fr_scaler).items()},
    )

    train_pre_data = None
    if include_train_pre:
        train_pre_pkgs = [store.get_ptt(r['session_id'], 'pre', cap_paired, 'A', 'train') for r in train_rows]
        train_pre_w = [store.get_w_features(r['session_id'], 'pre', cap_paired, 'A', 'train') for r in train_rows]
        train_pre_raw178 = np.stack([w['raw178'] for w in train_pre_w], axis=0)
        train_pre_ptt = _encode_side_packets_to_gpu(train_pre_pkgs, codec, device)
        train_pre_data = dict(
            ptt=train_pre_ptt,
            raw178=train_pre_raw178,
            robust_stat=torch.as_tensor(transform_robust_stat(train_pre_raw178, robust_stat_scaler), device=device, dtype=torch.float32),
            fr={k: torch.as_tensor(v, device=device) for k, v in transform_fr_records([w['fr'] for w in train_pre_w], fr_scaler).items()},
        )

    return dict(
        inner_repeat=inner_repeat,
        eval_split=eval_split,
        train_rows=train_rows,
        eval_rows=eval_rows,
        dom_classes=list(dom_scope['classes']),
        url_classes=list(url_scope['classes']),
        codec=codec,
        bn_stats=bn_stats,
        robust_stat_scaler=robust_stat_scaler,
        fr_scaler=fr_scaler,
        train_post=train_post_data,
        train_pre=train_pre_data,
        eval_post=eval_post_data,
        group_donor=build_group_donor(train_rows),
        microbatch=microbatch,
    )
