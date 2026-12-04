"""Per-connection waterfall sequence & visit aggregate extractor (pure wire/W observations)."""
from __future__ import annotations

import numpy as np

from eval.proxytracer_baseline import features as stat_features
from eval.proxytracer_ptt_v2plus.features_v2plus import INV_DIST_INDICES, SENS_DIST_INDICES

from . import D_AGG, D_CONN, D_CONN_INV, MAX_CONNS


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Waterfall features: ' + message)


def extract_waterfall_from_grouped_events(
    conn_events: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]],
    raw178: np.ndarray | None = None,
) -> dict:
    """Extract deterministic connection-waterfall tensor [MAX_CONNS, 28], mask, 48-d agg, and 178-d STAT.

    Connections are sorted strictly by observed (first_pos_timestamp_ns, -total_bytes),
    never by conn_id string order, ensuring identical indexing across wire observations.
    """
    _require(bool(conn_events), 'empty conn_events dict')

    all_t, all_o, all_d, all_b = [], [], [], []
    per_conn_clean = []
    for cid, arrays in conn_events.items():
        t, o, d, b = (np.asarray(x, dtype=np.int64) for x in arrays)
        _require(t.ndim == o.ndim == d.ndim == b.ndim == 1 and len({len(t), len(o), len(d), len(b)}) == 1,
                 f'bad array shapes for {cid}')
        sel = b > 0
        if not np.any(sel):
            continue
        t_s, o_s, d_s, b_s = t[sel], o[sel], d[sel], b[sel]
        order = np.lexsort((o_s, t_s))
        t_s, o_s, d_s, b_s = t_s[order], o_s[order], d_s[order], b_s[order]
        _require(np.all((d_s == 1) | (d_s == -1)) and np.all((b_s > 0) & (b_s <= 65527)),
                 f'invalid direction/payload for {cid}')
        all_t.append(t_s)
        all_o.append(o_s)
        all_d.append(d_s)
        all_b.append(b_s)
        tot_b = int(b_s.sum(dtype=np.int64))
        per_conn_clean.append((int(t_s[0]), -tot_b, str(cid), t_s, d_s, b_s))

    _require(bool(per_conn_clean), 'no positive-payload connections')
    per_conn_clean.sort(key=lambda item: (item[0], item[1]))
    total_conns = len(per_conn_clean)

    gt = np.concatenate(all_t)
    go = np.concatenate(all_o)
    gd = np.concatenate(all_d)
    gb = np.concatenate(all_b)
    if raw178 is None:
        raw178_vec = stat_features.from_arrays(gt, go, gd, gb).astype(np.float32)
    else:
        raw178_vec = np.asarray(raw178, dtype=np.float32)
        _require(raw178_vec.shape == (178,), 'expected 178-d raw178')

    t_visit0 = int(gt.min())
    t_visit1 = int(gt.max())
    visit_dur_ns = max(1.0, float(t_visit1 - t_visit0))
    visit_up_bytes = float(gb[gd > 0].sum(dtype=np.int64))
    visit_dn_bytes = float(gb[gd < 0].sum(dtype=np.int64))
    visit_tot_bytes = max(1.0, visit_up_bytes + visit_dn_bytes)

    # Full-visit connection-level distribution vectors (across all positive connections, even if > MAX_CONNS)
    all_up_b = np.empty(total_conns, dtype=np.float64)
    all_dn_b = np.empty(total_conns, dtype=np.float64)
    all_start_ms = np.empty(total_conns, dtype=np.float64)
    all_dur_ms = np.empty(total_conns, dtype=np.float64)
    total_runs_all = 0
    for idx, (tc0, _, _, tc, dc, bc) in enumerate(per_conn_clean):
        up_m = dc > 0
        dn_m = dc < 0
        all_up_b[idx] = float(bc[up_m].sum(dtype=np.int64)) if np.any(up_m) else 0.0
        all_dn_b[idx] = float(bc[dn_m].sum(dtype=np.int64)) if np.any(dn_m) else 0.0
        all_start_ms[idx] = max(0.0, float(tc0 - t_visit0) / 1e6)
        all_dur_ms[idx] = max(0.0, float(tc[-1] - tc0) / 1e6)
        total_runs_all += 1 if len(dc) == 1 else int(1 + np.sum(dc[1:] != dc[:-1]))

    q_pts = (0.10, 0.25, 0.50, 0.75, 0.90, 1.00)
    log_dn_all = np.log1p(all_dn_b)
    log_up_all = np.log1p(all_up_b)
    log_st_all = np.log1p(all_start_ms)
    log_du_all = np.log1p(all_dur_ms)
    dn_hist = np.histogram(log_dn_all, bins=12, range=(0.0, 16.0))[0].astype(np.float64) / float(total_conns)
    up_hist = np.histogram(log_up_all, bins=6, range=(0.0, 13.0))[0].astype(np.float64) / float(total_conns)

    agg_feat = np.concatenate([
        np.array([
            np.log1p(total_conns),
            np.log1p(visit_up_bytes),
            np.log1p(visit_dn_bytes),
            visit_up_bytes / visit_tot_bytes,
            np.log1p(visit_dur_ns / 1e6),
            np.log1p(total_runs_all),
        ], dtype=np.float64),
        np.quantile(log_dn_all, q_pts),
        np.quantile(log_up_all, q_pts),
        np.quantile(log_st_all, q_pts),
        np.quantile(log_du_all, q_pts),
        dn_hist,
        up_hist,
    ]).astype(np.float32)
    _require(agg_feat.shape == (D_AGG,), f'expected agg_feat ({D_AGG},), got {agg_feat.shape}')

    # Per-connection sequence tensor [MAX_CONNS, D_CONN]
    kept = per_conn_clean[:MAX_CONNS]
    n_kept = len(kept)
    conn_feat = np.zeros((MAX_CONNS, D_CONN), dtype=np.float32)
    conn_mask = np.zeros(MAX_CONNS, dtype=bool)
    kept_conn_ids: list[str] = []

    prev_t0 = t_visit0
    for c_idx, (tc0, _, cid, tc, dc, bc) in enumerate(kept):
        kept_conn_ids.append(cid)
        conn_mask[c_idx] = True

        up_m = dc > 0
        dn_m = dc < 0
        up_b = float(bc[up_m].sum(dtype=np.int64)) if np.any(up_m) else 0.0
        dn_b = float(bc[dn_m].sum(dtype=np.int64)) if np.any(dn_m) else 0.0
        tot_b = max(1.0, up_b + dn_b)
        start_ms = max(0.0, float(tc0 - t_visit0) / 1e6)
        dur_ms = max(0.0, float(tc[-1] - tc0) / 1e6)
        inter_conn_ms = 0.0 if c_idx == 0 else max(0.0, float(tc0 - prev_t0) / 1e6)
        prev_t0 = tc0

        starts = np.flatnonzero(np.r_[True, dc[1:] != dc[:-1]])
        ends = np.r_[starts[1:] - 1, len(dc) - 1]
        n_runs_c = len(starts)
        r_dir = dc[starts].astype(np.float64)
        r_bytes = np.add.reduceat(bc, starts).astype(np.float64)

        row = conn_feat[c_idx]
        # 20 Invariant channels (0..19)
        row[0] = np.log1p(up_b)
        row[1] = np.log1p(dn_b)
        row[2] = np.log1p(up_b + dn_b)
        row[3] = up_b / tot_b
        row[4] = dn_b / max(1.0, visit_dn_bytes)
        row[5] = up_b / max(1.0, visit_up_bytes)
        row[6] = np.log1p(start_ms)
        row[7] = float(np.clip((tc0 - t_visit0) / visit_dur_ns, 0.0, 1.0))
        row[8] = np.log1p(dur_ms)
        row[9] = np.log1p(inter_conn_ms)
        row[10] = np.log1p(n_runs_c)
        for r_i in range(min(6, n_runs_c)):
            row[11 + r_i] = float(r_dir[r_i] * np.log1p(r_bytes[r_i]))
        dn_runs = r_bytes[r_dir < 0]
        if len(dn_runs) > 0:
            row[17] = np.log1p(float(dn_runs.max()))
            row[18] = np.log1p(float(dn_runs.mean()))
        if n_runs_c > 1:
            gaps_ms = np.maximum(0.0, (tc[starts[1:]] - tc[ends[:-1]]).astype(np.float64) / 1e6)
            row[19] = np.log1p(float(np.median(gaps_ms)))

        # 8 Sensitive channels (20..27)
        bf = bc.astype(np.float64)
        up_pk = int(np.count_nonzero(up_m))
        dn_pk = int(np.count_nonzero(dn_m))
        row[20] = np.log1p(up_pk)
        row[21] = np.log1p(dn_pk)
        row[22] = np.log1p(float(bf[0]))
        row[23] = np.log1p(float(bf[1])) if len(bf) > 1 else 0.0
        row[24] = float(np.mean(bf <= 256.0))
        row[25] = float(np.mean((bf > 256.0) & (bf <= 1200.0)))
        row[26] = float(np.mean(bf > 1200.0))
        row[27] = float(c_idx + 1) / float(max(1, n_kept))

    return dict(
        conn_feat=conn_feat,
        conn_mask=conn_mask,
        agg_feat=agg_feat,
        raw178=raw178_vec,
        n_total_conns=int(total_conns),
        n_kept_conns=int(n_kept),
        kept_conn_ids=kept_conn_ids,
    )


def _robust_center_iqr(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    med = np.median(x, axis=0)
    q75 = np.quantile(x, 0.75, axis=0)
    q25 = np.quantile(x, 0.25, axis=0)
    iqr = q75 - q25
    std = np.std(x, axis=0)
    scale = np.where(iqr > 1e-6, iqr, np.where(std > 1e-6, std, 1.0))
    return med.astype(np.float32), scale.astype(np.float32)


def fit_waterfall_scaler(records: list[dict]) -> dict:
    """Fit RobustScaler parameters strictly on authorized post training visits."""
    _require(bool(records), 'cannot fit scaler on empty records')
    valid_rows = np.concatenate([r['conn_feat'][r['conn_mask']] for r in records], axis=0)
    conn_med, conn_scale = _robust_center_iqr(valid_rows)
    agg_mat = np.stack([r['agg_feat'] for r in records], axis=0)
    agg_med, agg_scale = _robust_center_iqr(agg_mat)
    # Transform raw178 with log1p on index < 108 matching STAT178 Robust-LR convention
    r178 = np.stack([r['raw178'] for r in records], axis=0).copy()
    r178[:, :108] = np.log1p(np.maximum(0.0, r178[:, :108]))
    d_med, d_scale = _robust_center_iqr(r178)
    return dict(
        conn_med=conn_med, conn_scale=conn_scale,
        agg_med=agg_med, agg_scale=agg_scale,
        dist_med=d_med, dist_scale=d_scale,
    )


def transform_waterfall_records(records: list[dict], scaler: dict, *, include_pairs: bool = False) -> dict:
    n = len(records)
    conn = np.zeros((n, MAX_CONNS, D_CONN), dtype=np.float32)
    mask = np.zeros((n, MAX_CONNS), dtype=bool)
    agg = np.zeros((n, D_AGG), dtype=np.float32)
    dist = np.zeros((n, 178), dtype=np.float32)

    cm, cs = scaler['conn_med'], scaler['conn_scale']
    am, as_ = scaler['agg_med'], scaler['agg_scale']
    dm, ds = scaler['dist_med'], scaler['dist_scale']

    for i, r in enumerate(records):
        m = np.asarray(r['conn_mask'], dtype=bool)
        mask[i] = m
        cf = np.asarray(r['conn_feat'], dtype=np.float32)
        scaled_cf = np.clip((cf - cm) / cs, -10.0, 10.0)
        scaled_cf[~m] = 0.0
        conn[i] = scaled_cf

        af = np.asarray(r['agg_feat'], dtype=np.float32)
        agg[i] = np.clip((af - am) / as_, -10.0, 10.0)

        rv = np.asarray(r['raw178'], dtype=np.float32).copy()
        rv[:108] = np.log1p(np.maximum(0.0, rv[:108]))
        dist[i] = np.clip((rv - dm) / ds, -10.0, 10.0)

    out = dict(
        conn_feat=conn,
        conn_mask=mask,
        agg_inv=np.concatenate([agg, dist[:, list(INV_DIST_INDICES)]], axis=1),
        dist_sens=dist[:, list(SENS_DIST_INDICES)],
        raw178_scaled=dist,
        agg_scaled=agg,
    )
    if include_pairs:
        pair_mat = np.full((n, MAX_CONNS, 2), -1, dtype=np.int64)
        pair_mask = np.zeros((n, MAX_CONNS), dtype=bool)
        for i, r in enumerate(records):
            pi = np.asarray(r.get('pair_idx', np.zeros((0, 2), dtype=np.int16)), dtype=np.int64)
            k = min(len(pi), MAX_CONNS)
            if k > 0:
                pair_mat[i, :k] = pi[:k]
                pair_mask[i, :k] = True
        out['pair_idx'] = pair_mat
        out['pair_mask'] = pair_mask
    return out


__all__ = [
    'D_AGG',
    'D_CONN',
    'D_CONN_INV',
    'INV_DIST_INDICES',
    'SENS_DIST_INDICES',
    'extract_waterfall_from_grouped_events',
    'fit_waterfall_scaler',
    'transform_waterfall_records',
]
