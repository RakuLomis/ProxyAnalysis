"""Wire-only pseudo-subflow demultiplexer and multi-resolution burst-spectrum extractor."""
from __future__ import annotations

import numpy as np

from eval.proxytracer_decoupled_calib.features_calib import rebuild_clean_waterfall
from eval.proxytracer_waterfall_pilot.features_waterfall import extract_waterfall_from_grouped_events

from . import D_BURST_SPEC, MAX_CONNS

TAU_GRID_MS = (3.0, 10.0, 30.0, 100.0, 300.0)
_ZERO_STAT178 = np.zeros(178, dtype=np.float32)


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Mux features: ' + message)


def pack_grouped_events(
    conn_events: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]],
) -> tuple[dict[str, np.ndarray], list[str]]:
    """Canonicalize and relative-time-normalize per-carrier events into compact pack arrays.

    Every timestamp is shifted relative to the visit's first positive packet (`t_visit0 = 0`),
    structurally eliminating any carrier-age or cross-visit wall-clock history on shared QUIC tunnels.
    """
    _require(bool(conn_events), 'empty conn_events dict')
    carriers = []
    min_t0 = None
    for cid, arrays in conn_events.items():
        t, o, d, b = (np.asarray(x, dtype=np.int64) for x in arrays)
        sel = b > 0
        if not np.any(sel):
            continue
        t_s, o_s, d_s, b_s = t[sel], o[sel], d[sel], b[sel]
        order = np.lexsort((o_s, t_s))
        t_s, o_s, d_s, b_s = t_s[order], o_s[order], d_s[order], b_s[order]
        _require(np.all((d_s == 1) | (d_s == -1)) and np.all((b_s > 0) & (b_s <= 65527)),
                 f'invalid dir/payload for {cid}')
        tot_b = int(b_s.sum(dtype=np.int64))
        t0 = int(t_s[0])
        if min_t0 is None or t0 < min_t0:
            min_t0 = t0
        carriers.append((t0, -tot_b, str(cid), t_s, o_s, d_s, b_s))

    _require(bool(carriers) and min_t0 is not None, 'no positive-payload carriers')
    carriers.sort(key=lambda item: (item[0], item[1]))

    ptrs = [0]
    t_list, o_list, d_list, b_list, cids = [], [], [], [], []
    for _, _, cid, t_s, o_s, d_s, b_s in carriers:
        cids.append(cid)
        t_list.append((t_s - min_t0).astype(np.int64))
        o_list.append(o_s.astype(np.int32))
        d_list.append(d_s.astype(np.int8))
        b_list.append(b_s.astype(np.uint16))
        ptrs.append(ptrs[-1] + len(t_s))

    packed = dict(
        conn_ptr=np.asarray(ptrs, dtype=np.int32),
        t_rel_ns=np.concatenate(t_list).astype(np.int64),
        ord_arr=np.concatenate(o_list).astype(np.int32),
        dir_arr=np.concatenate(d_list).astype(np.int8),
        bytes_arr=np.concatenate(b_list).astype(np.uint16),
    )
    return packed, cids


def _split_subflow_indices(
    conn_ptr: np.ndarray,
    t_rel_ns: np.ndarray,
    dir_arr: np.ndarray,
    bytes_arr: np.ndarray,
    gap_thr_ms: float | None,
) -> list[tuple[int, int, int, int, int, int]]:
    """Split each raw carrier into pseudo-subflows: (t0, -tot_b, raw_slot, seg_rank, start_idx, end_idx)."""
    n_carr = len(conn_ptr) - 1
    segs: list[tuple[int, int, int, int, int, int]] = []
    if gap_thr_ms is None:
        for c in range(n_carr):
            s0, s1 = int(conn_ptr[c]), int(conn_ptr[c + 1])
            tot_b = int(bytes_arr[s0:s1].sum(dtype=np.int64))
            segs.append((int(t_rel_ns[s0]), -tot_b, c, 0, s0, s1))
        segs.sort(key=lambda z: (z[0], z[1], z[2], z[3]))
        return segs

    thr_ns = int(float(gap_thr_ms) * 1_000_000.0)
    hard_ns = thr_ns * 4
    for c in range(n_carr):
        s0, s1 = int(conn_ptr[c]), int(conn_ptr[c + 1])
        cur_start = s0
        seg_rank = 0
        seen_dn = bool(dir_arr[s0] < 0)
        for i in range(s0 + 1, s1):
            dt_ns = int(t_rel_ns[i] - t_rel_ns[i - 1])
            d_i = int(dir_arr[i])
            if (dt_ns > thr_ns and d_i > 0 and seen_dn) or (dt_ns > hard_ns):
                tot_b = int(bytes_arr[cur_start:i].sum(dtype=np.int64))
                segs.append((int(t_rel_ns[cur_start]), -tot_b, c, seg_rank, cur_start, i))
                cur_start = i
                seg_rank += 1
                seen_dn = bool(d_i < 0)
            else:
                if d_i < 0:
                    seen_dn = True
        tot_b = int(bytes_arr[cur_start:s1].sum(dtype=np.int64))
        segs.append((int(t_rel_ns[cur_start]), -tot_b, c, seg_rank, cur_start, s1))
    segs.sort(key=lambda z: (z[0], z[1], z[2], z[3]))
    return segs


def count_subflows_fast(
    conn_ptr: np.ndarray,
    t_rel_ns: np.ndarray,
    dir_arr: np.ndarray,
    bytes_arr: np.ndarray,
    gap_thr_ms: float | None,
) -> tuple[int, np.ndarray]:
    """Lightweight subflow segmentation returning (n_subflows, log1p_dn_bytes_per_subflow)."""
    segs = _split_subflow_indices(conn_ptr, t_rel_ns, dir_arr, bytes_arr, gap_thr_ms)
    dn_log = np.empty(len(segs), dtype=np.float64)
    for k, (_, _, _, _, a, b) in enumerate(segs):
        ds = dir_arr[a:b] < 0
        dn_b = float(bytes_arr[a:b][ds].sum(dtype=np.int64)) if np.any(ds) else 0.0
        dn_log[k] = np.log1p(dn_b)
    return len(segs), dn_log


def build_subflow_waterfall(
    conn_ptr: np.ndarray,
    t_rel_ns: np.ndarray,
    ord_arr: np.ndarray,
    dir_arr: np.ndarray,
    bytes_arr: np.ndarray,
    gap_thr_ms: float | None,
) -> dict:
    """Build [96, 28] Connection-Waterfall + 86-d visit_vec + carrier-age tags from packed events."""
    segs = _split_subflow_indices(conn_ptr, t_rel_ns, dir_arr, bytes_arr, gap_thr_ms)
    grouped: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
    ck_meta: dict[str, tuple[int, int]] = {}
    for idx, (_, _, raw_slot, seg_rank, a, b) in enumerate(segs[:MAX_CONNS]):
        key = f'{raw_slot}:{seg_rank}:{idx}'
        grouped[key] = (
            t_rel_ns[a:b].astype(np.int64),
            ord_arr[a:b].astype(np.int64),
            dir_arr[a:b].astype(np.int64),
            bytes_arr[a:b].astype(np.int64),
        )
        ck_meta[key] = (raw_slot, seg_rank)

    wf = extract_waterfall_from_grouped_events(grouped, raw178=_ZERO_STAT178)
    cf, visit_vec = rebuild_clean_waterfall(wf['conn_feat'], wf['conn_mask'])

    is_head = np.zeros(MAX_CONNS, dtype=np.float32)
    parent_raw_slot = np.full(MAX_CONNS, -1, dtype=np.int16)
    seg_rank_arr = np.full(MAX_CONNS, -1, dtype=np.int16)
    for slot, ck in enumerate(wf['kept_conn_ids']):
        raw_slot, s_rank = ck_meta[ck]
        parent_raw_slot[slot] = int(raw_slot)
        seg_rank_arr[slot] = int(s_rank)
        is_head[slot] = 1.0 if s_rank == 0 else 0.0

    return dict(
        conn_feat=cf,
        conn_mask=np.asarray(wf['conn_mask'], dtype=bool),
        visit_vec=visit_vec,
        is_head=is_head,
        parent_raw_slot=parent_raw_slot,
        seg_rank=seg_rank_arr,
        n_total_subflows=int(len(segs)),
    )


def extract_burst_spectrum(
    conn_ptr: np.ndarray,
    t_rel_ns: np.ndarray,
    ord_arr: np.ndarray,
    dir_arr: np.ndarray,
    bytes_arr: np.ndarray,
) -> np.ndarray:
    """Extract deterministic 72-d visit-relative temporal burst & turn-wave spectrum."""
    order = np.lexsort((ord_arr, t_rel_ns))
    gt = t_rel_ns[order].astype(np.int64)
    gd = dir_arr[order].astype(np.int8)
    gb = bytes_arr[order].astype(np.int64)

    n_raw = max(1, len(conn_ptr) - 1)
    up_m = gd > 0
    dn_m = gd < 0
    up_b_tot = float(gb[up_m].sum(dtype=np.int64)) if np.any(up_m) else 0.0
    dn_b_tot = float(gb[dn_m].sum(dtype=np.int64)) if np.any(dn_m) else 0.0
    tot_b = max(1.0, up_b_tot + dn_b_tot)
    n_up_pk = int(np.count_nonzero(up_m))
    n_dn_pk = int(np.count_nonzero(dn_m))
    tot_pk = max(1, n_up_pk + n_dn_pk)
    dur_ms = max(0.0, float(gt[-1] - gt[0]) / 1e6)

    # [0..7] 8-d global carrier / byte / packet volume
    g_stats = np.array([
        np.log1p(n_raw),
        np.log1p(up_b_tot),
        np.log1p(dn_b_tot),
        up_b_tot / tot_b,
        np.log1p(dur_ms),
        np.log1p(n_up_pk),
        np.log1p(n_dn_pk),
        float(n_up_pk) / float(tot_pk),
    ], dtype=np.float64)

    # [8..27] 20-d multi-scale turn-wave subflow spectrum (5 scales x 4 stats)
    ms_feats = []
    for tau_ms in TAU_GRID_MS:
        n_sub, dn_log = count_subflows_fast(conn_ptr, t_rel_ns, dir_arr, bytes_arr, tau_ms)
        ms_feats.extend([
            np.log1p(n_sub),
            float(np.mean(dn_log)),
            float(np.std(dn_log, ddof=0)),
            float(np.quantile(dn_log, 0.90)),
        ])
    ms_arr = np.asarray(ms_feats, dtype=np.float64)

    # [28..45] 18-d visit-wide contiguous directional burst-runs
    starts = np.flatnonzero(np.r_[True, gd[1:] != gd[:-1]])
    ends = np.r_[starts[1:] - 1, len(gd) - 1]
    r_dir = gd[starts]
    r_bytes = np.add.reduceat(gb, starts).astype(np.float64)
    up_runs = np.log1p(r_bytes[r_dir > 0]) if np.any(r_dir > 0) else np.zeros(1, dtype=np.float64)
    dn_runs = np.log1p(r_bytes[r_dir < 0]) if np.any(r_dir < 0) else np.zeros(1, dtype=np.float64)
    q6 = (0.10, 0.25, 0.50, 0.75, 0.90, 0.98)
    if len(starts) > 1:
        gaps_ms = np.maximum(0.0, (gt[starts[1:]] - gt[ends[:-1]]).astype(np.float64) / 1e6)
        gap_q = np.quantile(np.log1p(gaps_ms), (0.25, 0.50, 0.75, 0.95))
    else:
        gap_q = np.zeros(4, dtype=np.float64)
    run_arr = np.concatenate([
        np.array([np.log1p(np.count_nonzero(r_dir > 0)), np.log1p(np.count_nonzero(r_dir < 0))], dtype=np.float64),
        np.quantile(up_runs, q6),
        np.quantile(dn_runs, q6),
        gap_q,
    ])

    # [46..61] 16-d temporal waterfall profile (8 relative slices + 4 causal dn windows + 4 causal up windows)
    t_ms = (gt - gt[0]).astype(np.float64) / 1e6
    rel_pos = np.clip(t_ms / max(1e-3, dur_ms), 0.0, 0.999999) if dur_ms > 0 else np.zeros_like(t_ms)
    slice_idx = (rel_pos * 8.0).astype(np.int64)
    slice_dn = np.bincount(slice_idx[dn_m], weights=gb[dn_m].astype(np.float64), minlength=8) if np.any(dn_m) else np.zeros(8)
    slice_dn_frac = slice_dn / max(1.0, dn_b_tot)
    edges = (0.0, 200.0, 600.0, 1500.0, 1e12)
    win_dn = np.empty(4, dtype=np.float64)
    win_up = np.empty(4, dtype=np.float64)
    for j in range(4):
        in_w = (t_ms >= edges[j]) & (t_ms < edges[j + 1])
        win_dn[j] = np.log1p(float(gb[in_w & dn_m].sum(dtype=np.int64))) if np.any(in_w & dn_m) else 0.0
        win_up[j] = np.log1p(float(gb[in_w & up_m].sum(dtype=np.int64))) if np.any(in_w & up_m) else 0.0
    temp_arr = np.concatenate([slice_dn_frac, win_dn, win_up])

    # [62..71] 10-d directional packet length dispersion
    bf = gb.astype(np.float64)
    if np.any(up_m):
        ub = bf[up_m]
        ul = np.log1p(ub)
        up_pkt_stats = np.array([
            float(np.mean(ub <= 128.0)),
            float(np.mean((ub > 128.0) & (ub <= 600.0))),
            float(np.mean(ub > 600.0)),
            float(np.mean(ul)),
            float(np.std(ul, ddof=0)),
        ], dtype=np.float64)
    else:
        up_pkt_stats = np.zeros(5, dtype=np.float64)
    if np.any(dn_m):
        db = bf[dn_m]
        dl = np.log1p(db)
        dn_pkt_stats = np.array([
            float(np.mean(db <= 256.0)),
            float(np.mean((db > 256.0) & (db <= 1150.0))),
            float(np.mean(db > 1150.0)),
            float(np.mean(dl)),
            float(np.std(dl, ddof=0)),
        ], dtype=np.float64)
    else:
        dn_pkt_stats = np.zeros(5, dtype=np.float64)

    spec = np.concatenate([g_stats, ms_arr, run_arr, temp_arr, up_pkt_stats, dn_pkt_stats]).astype(np.float32)
    _require(spec.shape == (D_BURST_SPEC,), f'expected {D_BURST_SPEC}-d burst_spec, got {spec.shape}')
    return spec
