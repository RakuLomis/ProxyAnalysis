"""Anti-aliased FR+ multi-scale sequence extraction and channel-partitioned distribution features."""
from __future__ import annotations

import numpy as np

from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_ptt_q5_fr_ablation.features_fr import (
    ASINH_TAU,
    apply_robust_scaler,
    fit_robust_scaler,
    fit_robust_stat_scaler,
    transform_robust_stat,
)

HEAD_LEN = 256
HEAD_CHANNELS = 8
POOL_LEN = 256
POOL_CHANNELS = 10
MACRO_BINS = 64
MACRO_CHANNELS = 12
DIST_DIM = 178

HEAD_CONSISTENT_CH = (1, 2, 3, 4, 5)
HEAD_SENSITIVE_CH = (6, 7)
POOL_CONSISTENT_CH = (0, 1, 2, 3, 4, 5, 6, 7)
POOL_SENSITIVE_CH = (8, 9)
MACRO_CONSISTENT_CH = (0, 1, 2, 3, 4, 10, 11)
MACRO_SENSITIVE_CH = (5, 6, 7, 8, 9)


def _require(ok, message):
    if not bool(ok):
        raise ValueError('V2Plus features: ' + message)


def _partition_stat178_indices():
    """Partition STAT178 into cross-proxy invariant channels vs packetization-sensitive channels."""
    inv, sens = [], []
    for row in stat_features.schema():
        idx, name = row['index'], row['name']
        is_inv = (
            name.startswith('bytes.')
            or name.startswith('duration.')
            or name.startswith('runs.')
            or name in ('up_byte_ratio', 'direction_entropy')
            or name.startswith('run_bytes.')
            or (name.startswith('cumulative.') and (name.endswith('.up_bytes') or name.endswith('.down_bytes')))
            or (name.startswith('IAT.') and name.rsplit('.', 1)[-1] in ('p50', 'p75', 'p90', 'p99'))
            or (name.startswith('IAT_hist.') and name.rsplit('.', 1)[-1] in ('bin3', 'bin4', 'bin5', 'bin6', 'bin7'))
        )
        if is_inv:
            inv.append(idx)
        else:
            sens.append(idx)
    _require(len(inv) + len(sens) == DIST_DIM and not (set(inv) & set(sens)),
             'exact disjoint partition of 178 distribution indices')
    return tuple(inv), tuple(sens)


INV_DIST_INDICES, SENS_DIST_INDICES = _partition_stat178_indices()


def extract_v2plus_inputs(timestamp_ns, ordinals, direction, payload, raw178=None):
    """Extract Head-256x8, anti-aliased Pool-256x10, Macro-64x12, and raw178 from positive-payload events."""
    t = np.asarray(timestamp_ns, dtype=np.int64)
    o = np.asarray(ordinals, dtype=np.int64)
    d = np.asarray(direction, dtype=np.int64)
    b = np.asarray(payload, dtype=np.int64)
    _require(t.ndim == o.ndim == d.ndim == b.ndim == 1 and len({len(t), len(o), len(d), len(b)}) == 1,
             'equal-length 1D event arrays')
    _require(len(t) > 0 and np.all((d == 1) | (d == -1)) and np.all((b >= 0) & (b <= 65527)),
             'valid direction and payload bounds')

    if raw178 is None:
        raw178_vec = stat_features.from_arrays(t, o, d, b)
    else:
        raw178_vec = np.asarray(raw178, dtype=np.float64)
        _require(raw178_vec.shape == (DIST_DIM,), 'expected 178-d STAT array')

    selected = b > 0
    _require(np.any(selected), 'nonempty positive-payload events')
    order = np.lexsort((o[selected], t[selected]))
    t = t[selected][order]
    d = d[selected][order]
    b = b[selected][order]
    n_pkts = len(b)

    starts = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
    ends = np.r_[starts[1:] - 1, n_pkts - 1]
    n_runs = int(len(starts))

    run_dir = d[starts].astype(np.float64)
    run_bytes = np.add.reduceat(b, starts).astype(np.float64)
    run_pkts = (ends - starts + 1).astype(np.float64)
    run_start_ns = t[starts]
    run_end_ns = t[ends]
    run_dur_ms = np.maximum(0.0, (run_end_ns - run_start_ns).astype(np.float64) / 1e6)

    inter_gap_ms = np.zeros(n_runs, dtype=np.float64)
    if n_runs > 1:
        inter_gap_ms[1:] = np.maximum(0.0, (run_start_ns[1:] - run_end_ns[:-1]).astype(np.float64) / 1e6)

    visit_dur_ns = max(1.0, float(t[-1] - t[0]))
    rel_time = np.clip((run_start_ns - t[0]).astype(np.float64) / visit_dur_ns, 0.0, 1.0)
    total_bytes = max(1.0, float(run_bytes.sum()))
    cum_bytes_ratio = np.clip(np.cumsum(run_bytes) / total_bytes, 0.0, 1.0)

    log_run_b = np.log1p(run_bytes)
    log_inter_g = np.log1p(inter_gap_ms)
    log_run_p = np.log1p(run_pkts)
    log_run_d = np.log1p(run_dur_ms)

    # Part A: Head-256x8 exact prefix runs
    head_seq = np.zeros((HEAD_LEN, HEAD_CHANNELS), dtype=np.float64)
    head_mask = np.zeros(HEAD_LEN, dtype=bool)
    n_head = min(n_runs, HEAD_LEN)
    head_seq[:n_head, 0] = run_dir[:n_head]
    head_seq[:n_head, 1] = run_dir[:n_head] * log_run_b[:n_head]
    head_seq[:n_head, 2] = log_run_b[:n_head]
    head_seq[:n_head, 3] = log_inter_g[:n_head]
    head_seq[:n_head, 4] = rel_time[:n_head]
    head_seq[:n_head, 5] = cum_bytes_ratio[:n_head]
    head_seq[:n_head, 6] = log_run_p[:n_head]
    head_seq[:n_head, 7] = log_run_d[:n_head]
    head_mask[:n_head] = True

    # Part B: Full-visit anti-aliased Pool-256x10 across ALL direction runs
    pool_seq = np.zeros((POOL_LEN, POOL_CHANNELS), dtype=np.float64)
    pool_mask = np.zeros(POOL_LEN, dtype=bool)
    run_edges = np.linspace(0, n_runs, POOL_LEN + 1, dtype=np.int64)
    for w in range(POOL_LEN):
        lo, hi = int(run_edges[w]), int(run_edges[w + 1])
        if hi <= lo:
            continue
        pool_mask[w] = True
        rd = run_dir[lo:hi]
        rb = run_bytes[lo:hi]
        lrb = log_run_b[lo:hi]
        lig = log_inter_g[lo:hi]
        up_m = rd > 0
        dn_m = rd < 0
        up_b = float(rb[up_m].sum()) if np.any(up_m) else 0.0
        dn_b = float(rb[dn_m].sum()) if np.any(dn_m) else 0.0
        pool_seq[w, 0] = float(np.mean(up_m))
        pool_seq[w, 1] = np.log1p(up_b)
        pool_seq[w, 2] = np.log1p(dn_b)
        pool_seq[w, 3] = float(np.mean(lrb))
        pool_seq[w, 4] = float(np.std(lrb, ddof=0))
        pool_seq[w, 5] = float(np.max(lrb))
        pool_seq[w, 6] = float(np.mean(lig))
        pool_seq[w, 7] = float(np.quantile(lig, 0.90))
        if np.any(up_m):
            up_pk = run_pkts[lo:hi][up_m]
            pool_seq[w, 8] = np.log1p(float(np.mean(up_pk)))
            pool_seq[w, 9] = np.log1p(float(np.std(up_pk, ddof=0))) if len(up_pk) >= 2 else 0.0

    # Part C: Packet-level progress Macro-64x12 (packet length bins + IAT distribution per segment)
    macro_seq = np.zeros((MACRO_BINS, MACRO_CHANNELS), dtype=np.float64)
    pkt_edges = np.linspace(0, n_pkts, MACRO_BINS + 1, dtype=np.int64)
    bf = b.astype(np.float64)
    for m in range(MACRO_BINS):
        lo, hi = int(pkt_edges[m]), int(pkt_edges[m + 1])
        if hi <= lo:
            continue
        b_seg = bf[lo:hi]
        d_seg = d[lo:hi]
        t_seg = t[lo:hi]
        up_b = float(b_seg[d_seg > 0].sum())
        dn_b = float(b_seg[d_seg < 0].sum())
        tot_b = max(1.0, up_b + dn_b)
        n_seg_runs = 1 if (hi - lo) == 1 else int(1 + np.sum(d_seg[1:] != d_seg[:-1]))
        seg_dur_ms = max(0.0, float(t_seg[-1] - t_seg[0]) / 1e6)
        macro_seq[m, 0] = np.log1p(up_b)
        macro_seq[m, 1] = np.log1p(dn_b)
        macro_seq[m, 2] = up_b / tot_b
        macro_seq[m, 3] = np.log1p(n_seg_runs)
        macro_seq[m, 4] = np.log1p(seg_dur_ms)
        macro_seq[m, 5] = float(np.mean(b_seg <= 128.0))
        macro_seq[m, 6] = float(np.mean((b_seg > 128.0) & (b_seg <= 512.0)))
        macro_seq[m, 7] = float(np.mean((b_seg > 512.0) & (b_seg <= 1200.0)))
        macro_seq[m, 8] = float(np.mean(b_seg > 1200.0))
        if hi - lo >= 2:
            iat_seg_ms = np.maximum(0.0, np.diff(t_seg).astype(np.float64) / 1e6)
            liat_seg = np.log1p(iat_seg_ms)
            macro_seq[m, 9] = float(np.mean(iat_seg_ms <= 0.1))
            macro_seq[m, 10] = float(np.median(liat_seg))
            macro_seq[m, 11] = float(np.quantile(liat_seg, 0.90))

    for arr in (head_seq, pool_seq, macro_seq, raw178_vec):
        _require(np.isfinite(arr).all(), 'finite extracted V2Plus arrays')
    return dict(
        head_seq=head_seq,
        head_mask=head_mask,
        pool_seq=pool_seq,
        pool_mask=pool_mask,
        macro_seq=macro_seq,
        raw178=raw178_vec,
        n_runs=n_runs,
    )


def fit_v2plus_scaler(records_train_post):
    """Fit RobustScaler across Head-256, Pool-256, Macro-64, and STAT178 strictly on training post."""
    _require(len(records_train_post) > 0, 'nonempty train post V2Plus records')
    head_rows = np.concatenate([rec['head_seq'][rec['head_mask'], 1:] for rec in records_train_post], axis=0)
    head_floors = np.asarray([0.05, 0.05, 0.05, 0.01, 0.01, 0.05, 0.05], dtype=np.float64)
    head_scaler = fit_robust_scaler(head_rows, head_floors, tau=ASINH_TAU)

    pool_rows = np.concatenate([rec['pool_seq'][rec['pool_mask']] for rec in records_train_post], axis=0)
    pool_floors = np.asarray([0.01, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05], dtype=np.float64)
    pool_scaler = fit_robust_scaler(pool_rows, pool_floors, tau=ASINH_TAU)

    macro_rows = np.concatenate([rec['macro_seq'] for rec in records_train_post], axis=0)
    macro_floors = np.asarray(
        [0.05, 0.05, 0.01, 0.05, 0.05, 0.01, 0.01, 0.01, 0.01, 0.01, 0.05, 0.05],
        dtype=np.float64,
    )
    macro_scaler = fit_robust_scaler(macro_rows, macro_floors, tau=ASINH_TAU)

    raw178_mat = np.stack([rec['raw178'] for rec in records_train_post], axis=0)
    dist_scaler = fit_robust_stat_scaler(raw178_mat)
    return dict(
        schema='V2Plus-Scaler-v1',
        head=head_scaler,
        pool=pool_scaler,
        macro=macro_scaler,
        dist=dist_scaler,
    )


def transform_v2plus_records(records, scaler):
    """Transform extracted V2Plus dicts into zero-masked FP32 sequence/distribution tensors."""
    n = len(records)
    head_seq = np.zeros((n, HEAD_LEN, HEAD_CHANNELS), dtype=np.float32)
    head_mask = np.zeros((n, HEAD_LEN), dtype=bool)
    pool_seq = np.zeros((n, POOL_LEN, POOL_CHANNELS), dtype=np.float32)
    pool_mask = np.zeros((n, POOL_LEN), dtype=bool)
    macro_seq = np.zeros((n, MACRO_BINS, MACRO_CHANNELS), dtype=np.float32)

    raw178_mat = np.stack([rec['raw178'] for rec in records], axis=0)
    dist_vec = transform_robust_stat(raw178_mat, scaler['dist']).astype(np.float32)

    for idx, rec in enumerate(records):
        hm = rec['head_mask']
        head_mask[idx] = hm
        if np.any(hm):
            head_seq[idx, hm, 0] = rec['head_seq'][hm, 0].astype(np.float32)
            head_seq[idx, hm, 1:] = apply_robust_scaler(rec['head_seq'][hm, 1:], scaler['head']).astype(np.float32)

        pm = rec['pool_mask']
        pool_mask[idx] = pm
        if np.any(pm):
            pool_seq[idx, pm] = apply_robust_scaler(rec['pool_seq'][pm], scaler['pool']).astype(np.float32)

        macro_seq[idx] = apply_robust_scaler(rec['macro_seq'], scaler['macro']).astype(np.float32)

    return dict(
        head_seq=head_seq,
        head_mask=head_mask,
        pool_seq=pool_seq,
        pool_mask=pool_mask,
        macro_seq=macro_seq,
        dist_vec=dist_vec,
    )
