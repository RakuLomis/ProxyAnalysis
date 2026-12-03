"""Multi-resolution FR direction-run sequence extraction and robust scalers."""
from __future__ import annotations

import numpy as np

from eval.proxytracer_baseline import features as stat_features

FINE_LEN = 512
FINE_CHANNELS = 8
MACRO_BINS = 64
MACRO_CHANNELS = 6
GLOBAL_DIM = 6
ASINH_TAU = 5.0
IQR_NORMAL_FACTOR = 1.3489795003921634  # 2 * Phi^{-1}(0.75)

# Channel names for provenance and masking policies.
FINE_CHANNEL_NAMES = (
    'run_dir',              # 0: consistent (+1 / -1)
    'signed_log_bytes',     # 1: consistent core
    'log_bytes',            # 2: consistent core
    'log_inter_gap_ms',     # 3: consistent core
    'rel_time',             # 4: consistent core
    'cum_bytes_ratio',      # 5: consistent core
    'log_run_pkts',         # 6: proxy-sensitive packetization
    'log_run_dur_ms',       # 7: proxy-sensitive packetization
)
SENSITIVE_FINE_CHANNELS = (6, 7)
CONSISTENT_FINE_CHANNELS = (1, 2, 3, 4, 5)


def _require(ok, message):
    if not bool(ok):
        raise ValueError('Q5 FR features: ' + message)


def _uniform_indices(start_idx, total_len, count):
    """Deterministic stratified midpoints from [start_idx, total_len)."""
    length = total_len - start_idx
    _require(0 <= count <= length, 'invalid stratified selection count')
    if count == 0:
        return np.empty(0, dtype=np.int64)
    positions = sorted({((2 * j + 1) * length) // (2 * count) for j in range(count)})
    if len(positions) < count:
        seen = set(positions)
        positions = sorted(positions + [i for i in range(length) if i not in seen][:count - len(positions)])
    return start_idx + np.asarray(positions, dtype=np.int64)


def extract_fr_representation_inputs(timestamp_ns, ordinals, direction, payload):
    """Compute fine FR sequence, macro FR trajectory, and global FR summary from W events."""
    t = np.asarray(timestamp_ns, dtype=np.int64)
    o = np.asarray(ordinals, dtype=np.int64)
    d = np.asarray(direction, dtype=np.int64)
    b = np.asarray(payload, dtype=np.int64)
    _require(t.ndim == o.ndim == d.ndim == b.ndim == 1 and len({len(t), len(o), len(d), len(b)}) == 1,
             'equal-length 1D event arrays')
    _require(len(t) > 0 and np.all((d == 1) | (d == -1)) and np.all((b >= 0) & (b <= 65527)),
             'valid direction and payload bounds')
    selected = b > 0
    _require(np.any(selected), 'nonempty positive-payload events')
    order = np.lexsort((o[selected], t[selected]))
    t = t[selected][order]
    d = d[selected][order]
    b = b[selected][order]

    starts = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
    ends = np.r_[starts[1:] - 1, len(d) - 1]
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

    # Part A: Fine-Grained FR Run Sequence (512, 8)
    fine_seq = np.zeros((FINE_LEN, FINE_CHANNELS), dtype=np.float64)
    fine_mask = np.zeros(FINE_LEN, dtype=bool)
    if n_runs <= FINE_LEN:
        sel = np.arange(n_runs, dtype=np.int64)
    else:
        head = np.arange(256, dtype=np.int64)
        tail = _uniform_indices(256, n_runs, FINE_LEN - 256)
        sel = np.concatenate([head, tail])
    n_sel = len(sel)
    log_b = np.log1p(run_bytes[sel])
    fine_seq[:n_sel, 0] = run_dir[sel]
    fine_seq[:n_sel, 1] = run_dir[sel] * log_b
    fine_seq[:n_sel, 2] = log_b
    fine_seq[:n_sel, 3] = np.log1p(inter_gap_ms[sel])
    fine_seq[:n_sel, 4] = rel_time[sel]
    fine_seq[:n_sel, 5] = cum_bytes_ratio[sel]
    fine_seq[:n_sel, 6] = np.log1p(run_pkts[sel])
    fine_seq[:n_sel, 7] = np.log1p(run_dur_ms[sel])
    fine_mask[:n_sel] = True

    # Part B: Macro FR-Segment Trajectory across entire visit (64, 6)
    macro_seq = np.zeros((MACRO_BINS, MACRO_CHANNELS), dtype=np.float64)
    edges = np.linspace(0, n_runs, MACRO_BINS + 1, dtype=np.int64)
    for idx in range(MACRO_BINS):
        lo, hi = int(edges[idx]), int(edges[idx + 1])
        if hi <= lo:
            continue
        rb = run_bytes[lo:hi]
        rd = run_dir[lo:hi]
        up_b = float(rb[rd > 0].sum())
        dn_b = float(rb[rd < 0].sum())
        tot_b = max(1.0, up_b + dn_b)
        seg_dur_ms = max(0.0, float(run_end_ns[hi - 1] - run_start_ns[lo]) / 1e6)
        macro_seq[idx, 0] = np.log1p(up_b)
        macro_seq[idx, 1] = np.log1p(dn_b)
        macro_seq[idx, 2] = np.log1p(hi - lo)
        macro_seq[idx, 3] = up_b / tot_b
        macro_seq[idx, 4] = np.log1p(float(inter_gap_ms[lo:hi].mean()))
        macro_seq[idx, 5] = np.log1p(seg_dur_ms)

    # Part C: Global FR Summary Header (6,)
    w_up = float(run_bytes[run_dir > 0].sum())
    w_down = float(run_bytes[run_dir < 0].sum())
    tot_w = max(1.0, w_up + w_down)
    global_fr = np.asarray([
        np.log1p(n_runs),
        np.log1p(w_up),
        np.log1p(w_down),
        w_up / tot_w,
        np.log1p(visit_dur_ns / 1e6),
        np.log1p(n_runs / max(1e-3, tot_w / 1024.0)),
    ], dtype=np.float64)

    for arr in (fine_seq, macro_seq, global_fr):
        _require(np.isfinite(arr).all(), 'finite extracted FR representations')
    return dict(
        fine_seq=fine_seq,
        fine_mask=fine_mask,
        macro_seq=macro_seq,
        global_fr=global_fr,
        n_runs=n_runs,
    )


def fit_robust_scaler(x, floors, *, tau=ASINH_TAU):
    """Fit median / max(IQR/1.349, std, floor) + smooth asinh scale strictly on training post."""
    arr = np.asarray(x, dtype=np.float64)
    fl = np.asarray(floors, dtype=np.float64)
    _require(arr.ndim == 2 and arr.shape[0] > 0 and fl.shape == (arr.shape[1],), 'valid robust scaler input')
    _require(np.isfinite(arr).all() and np.all(fl > 0), 'finite inputs and positive floors')
    med = np.median(arr, axis=0)
    iqr = np.quantile(arr, 0.75, axis=0) - np.quantile(arr, 0.25, axis=0)
    std = np.std(arr, axis=0, ddof=0)
    span = np.max(arr, axis=0) - np.min(arr, axis=0)
    is_const = span <= 1e-12
    scale = np.where(is_const, 1.0, np.maximum.reduce([iqr / IQR_NORMAL_FACTOR, std, fl]))
    return dict(
        med=med.astype(np.float64),
        scale=scale.astype(np.float64),
        tau=float(tau),
        is_const=is_const.tolist(),
    )


def apply_robust_scaler(x, scaler):
    """Apply fitted RobustScaler + smooth asinh compression."""
    arr = np.asarray(x, dtype=np.float64)
    med = np.asarray(scaler['med'], dtype=np.float64)
    scale = np.asarray(scaler['scale'], dtype=np.float64)
    tau = float(scaler['tau'])
    _require(arr.shape[-1] == len(med) == len(scale) and np.all(scale > 0), 'matching robust scaler dims')
    z = (arr - med) / scale
    out = tau * np.arcsinh(z / tau)
    _require(np.isfinite(out).all(), 'finite robust-scaled output')
    return out


def stat178_floors():
    return np.where(stat_features.LOG_MASK, 0.05, 0.01).astype(np.float64)


def fit_robust_stat_scaler(raw178_train_post):
    """Fit RobustScaler on semantically transformed training-post STAT178."""
    transformed = stat_features.transforms(np.asarray(raw178_train_post, dtype=np.float64))
    scaler = fit_robust_scaler(transformed, stat178_floors())
    scaler['schema'] = 'Q5-Robust-STAT178-v1'
    scaler['schema_sha256'] = stat_features.SCHEMA_SHA256
    return scaler


def transform_robust_stat(raw178, scaler):
    transformed = stat_features.transforms(np.asarray(raw178, dtype=np.float64))
    return apply_robust_scaler(transformed, scaler).astype(np.float32)


def fit_fr_scaler(fr_records_train_post):
    """Fit RobustScaler across fine_seq (valid rows, ch 1..7), macro_seq (all bins), and global_fr."""
    _require(len(fr_records_train_post) > 0, 'nonempty train post FR records')
    fine_rows = np.concatenate(
        [rec['fine_seq'][rec['fine_mask'], 1:] for rec in fr_records_train_post], axis=0
    )
    fine_floors = np.asarray([0.05, 0.05, 0.05, 0.01, 0.01, 0.05, 0.05], dtype=np.float64)
    fine_scaler = fit_robust_scaler(fine_rows, fine_floors)

    macro_rows = np.concatenate([rec['macro_seq'] for rec in fr_records_train_post], axis=0)
    macro_floors = np.asarray([0.05, 0.05, 0.05, 0.01, 0.05, 0.05], dtype=np.float64)
    macro_scaler = fit_robust_scaler(macro_rows, macro_floors)

    global_rows = np.stack([rec['global_fr'] for rec in fr_records_train_post], axis=0)
    global_floors = np.asarray([0.05, 0.05, 0.05, 0.01, 0.05, 0.05], dtype=np.float64)
    global_scaler = fit_robust_scaler(global_rows, global_floors)
    return dict(
        schema='Q5-FR-Sequence-Scaler-v1',
        fine=fine_scaler,
        macro=macro_scaler,
        global_fr=global_scaler,
    )


def transform_fr_records(fr_records, fr_scaler):
    """Scale a list of extracted FR dicts into contiguous FP32 arrays."""
    n = len(fr_records)
    fine_seq = np.zeros((n, FINE_LEN, FINE_CHANNELS), dtype=np.float32)
    fine_mask = np.zeros((n, FINE_LEN), dtype=bool)
    macro_seq = np.zeros((n, MACRO_BINS, MACRO_CHANNELS), dtype=np.float32)
    global_fr = np.zeros((n, GLOBAL_DIM), dtype=np.float32)

    for idx, rec in enumerate(fr_records):
        mask = rec['fine_mask']
        fine_mask[idx] = mask
        fine_seq[idx, mask, 0] = rec['fine_seq'][mask, 0].astype(np.float32)
        fine_seq[idx, mask, 1:] = apply_robust_scaler(rec['fine_seq'][mask, 1:], fr_scaler['fine']).astype(np.float32)
        macro_seq[idx] = apply_robust_scaler(rec['macro_seq'], fr_scaler['macro']).astype(np.float32)
        global_fr[idx] = apply_robust_scaler(rec['global_fr'][None, :], fr_scaler['global_fr'])[0].astype(np.float32)

    return dict(
        fine_seq=fine_seq,
        fine_mask=fine_mask,
        macro_seq=macro_seq,
        global_fr=global_fr,
    )
