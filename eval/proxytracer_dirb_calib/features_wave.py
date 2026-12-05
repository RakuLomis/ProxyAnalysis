"""Forward Homomorphic Multiplexed Wave Spectrum (84-d) & Chronological Macro-Wave Tokens [32, 12]."""
from __future__ import annotations

import numpy as np

from . import D_WAVE_TOK, D_WAVE_VEC, MAX_WAVES

WAVE_GAPS_MS = (15.0, 45.0, 120.0, 300.0)


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('DirB wave features: ' + message)


def _cluster_waves(t_ms: np.ndarray, b_arr: np.ndarray, gap_ms: float) -> list[tuple[int, int, float]]:
    """Cluster sorted single-direction packets into contiguous burst waves: (start_i, end_i, total_bytes)."""
    if len(t_ms) == 0:
        return []
    cuts = np.r_[0, np.flatnonzero(np.diff(t_ms) > gap_ms) + 1, len(t_ms)]
    waves = []
    for k in range(len(cuts) - 1):
        a, b = int(cuts[k]), int(cuts[k + 1])
        waves.append((a, b, float(b_arr[a:b].sum())))
    return waves


def extract_forward_mux_wave(
    conn_ptr: np.ndarray,
    t_rel_ns: np.ndarray,
    ord_arr: np.ndarray,
    dir_arr: np.ndarray,
    bytes_arr: np.ndarray,
) -> dict:
    """Forward-merge all connections into one chronologically sorted packet stream (protocol/mux invariant)."""
    _require(len(t_rel_ns) > 0, 'empty packet arrays')
    order = np.lexsort((ord_arr, t_rel_ns))
    gt = t_rel_ns[order].astype(np.int64)
    gd = dir_arr[order].astype(np.int8)
    gb = bytes_arr[order].astype(np.float64)

    # Strictly shift relative to visit's very first positive packet (0 wall-clock / carrier-age leakage)
    t_ms_all = (gt - gt[0]).astype(np.float64) / 1e6

    dn_mask = gd < 0
    up_mask = gd > 0
    td_ms = t_ms_all[dn_mask]
    bd = gb[dn_mask]
    tu_ms = t_ms_all[up_mask]
    bu = gb[up_mask]

    tot_dn = float(bd.sum()) if len(bd) > 0 else 0.0
    tot_up = float(bu.sum()) if len(bu) > 0 else 0.0
    tot_b = max(1.0, tot_dn + tot_up)

    if len(td_ms) > 0 and tot_dn > 0.0:
        cs_dn = np.cumsum(bd) / tot_dn
        t_dn_02 = float(td_ms[min(len(td_ms) - 1, int(np.searchsorted(cs_dn, 0.02)))])
        t_dn_50 = float(td_ms[min(len(td_ms) - 1, int(np.searchsorted(cs_dn, 0.50)))])
        t_dn_98 = float(td_ms[min(len(td_ms) - 1, int(np.searchsorted(cs_dn, 0.98)))])
    else:
        t_dn_02 = 0.0
        t_dn_50 = float(t_ms_all[-1]) * 0.5
        t_dn_98 = float(t_ms_all[-1])
    t_eff_ms = max(10.0, t_dn_98 - t_dn_02)

    # [0..7] 8-d macro conserved totals & active payload span
    f_macro = np.array([
        np.log1p(tot_dn),
        np.log1p(tot_up),
        np.log1p(tot_dn + tot_up),
        tot_up / tot_b,
        np.log1p(t_eff_ms),
        np.log1p(max(0.0, t_dn_50 - t_dn_02)),
        np.log1p(t_dn_98),
        np.log1p(tot_dn / t_eff_ms),
    ], dtype=np.float64)

    # [8..31] 24-d downlink silence-clustered waves across 4 gaps
    f_dn_waves = []
    waves_45_bytes = np.zeros(1, dtype=np.float64)
    for gap in WAVE_GAPS_MS:
        ws = _cluster_waves(td_ms, bd, gap)
        if ws:
            wb_raw = np.asarray([z[2] for z in ws], dtype=np.float64)
            wb = np.log1p(wb_raw)
            f_dn_waves.extend([
                np.log1p(len(wb)),
                float(np.mean(wb)),
                float(np.std(wb, ddof=0)),
                float(np.quantile(wb, 0.50)),
                float(np.quantile(wb, 0.90)),
                float(np.max(wb)),
            ])
            if gap == 45.0:
                waves_45_bytes = wb_raw
        else:
            f_dn_waves.extend([0.0] * 6)
    f_dn_waves_arr = np.asarray(f_dn_waves, dtype=np.float64)

    # [32..47] 16-d cumulative downlink arrival trajectory (log1p dt & fractional position)
    q_pts = (0.05, 0.10, 0.20, 0.35, 0.50, 0.70, 0.85, 0.95)
    if len(td_ms) > 0 and tot_dn > 0.0:
        q_dt = np.empty(len(q_pts), dtype=np.float64)
        for j, qv in enumerate(q_pts):
            idx = min(len(td_ms) - 1, int(np.searchsorted(cs_dn, qv)))
            q_dt[j] = max(0.0, float(td_ms[idx]) - t_dn_02)
        f_traj = np.concatenate([np.log1p(q_dt), np.clip(q_dt / t_eff_ms, 0.0, 1.0)])
    else:
        f_traj = np.zeros(16, dtype=np.float64)

    # [48..63] 16-d causal time-window downlink energy (log1p + share) relative to t_dn_02
    dn_rel = td_ms - t_dn_02
    c_edges = (-1e9, 40.0, 100.0, 220.0, 450.0, 900.0, 1800.0, 3600.0, 1e12)
    # bin 0 combines <= 40 ms after active start
    c_dn_log = np.empty(8, dtype=np.float64)
    c_dn_shr = np.empty(8, dtype=np.float64)
    for j in range(8):
        m = (dn_rel >= c_edges[j]) & (dn_rel < c_edges[j + 1])
        vb = float(bd[m].sum()) if np.any(m) else 0.0
        c_dn_log[j] = np.log1p(vb)
        c_dn_shr[j] = vb / max(1.0, tot_dn)
    f_causal_dn = np.concatenate([c_dn_log, c_dn_shr])

    # [64..75] 12-d uplink macro surges (4 causal intervals log+share + 80ms gap cluster stats)
    up_rel = tu_ms - t_dn_02
    u_edges = (-1e9, 100.0, 450.0, 1800.0, 1e12)
    u_log = np.empty(4, dtype=np.float64)
    u_shr = np.empty(4, dtype=np.float64)
    for j in range(4):
        m = (up_rel >= u_edges[j]) & (up_rel < u_edges[j + 1])
        vb = float(bu[m].sum()) if np.any(m) else 0.0
        u_log[j] = np.log1p(vb)
        u_shr[j] = vb / max(1.0, tot_up)
    up_ws = _cluster_waves(tu_ms, bu, 80.0)
    if up_ws:
        uw = np.log1p(np.asarray([z[2] for z in up_ws], dtype=np.float64))
        u_wstats = np.array([np.log1p(len(uw)), float(np.mean(uw)), float(np.quantile(uw, 0.90)), float(np.max(uw))], dtype=np.float64)
    else:
        u_wstats = np.zeros(4, dtype=np.float64)
    f_up_surge = np.concatenate([u_log, u_shr, u_wstats])

    # [76..83] 8-d active-span 6-slice log downlink profile + top-1 & top-3 wave concentration shares
    slice_pos = np.clip((td_ms - t_dn_02) / t_eff_ms, 0.0, 0.999999)
    slice_idx = (slice_pos * 6.0).astype(np.int64)
    slice_dn = np.bincount(slice_idx, weights=bd, minlength=6) if len(bd) > 0 else np.zeros(6, dtype=np.float64)
    w45_sorted = np.sort(waves_45_bytes)[::-1]
    top1_shr = float(w45_sorted[0] / max(1.0, tot_dn)) if len(w45_sorted) > 0 else 0.0
    top3_shr = float(w45_sorted[:3].sum() / max(1.0, tot_dn)) if len(w45_sorted) > 0 else 0.0
    f_tail = np.concatenate([np.log1p(slice_dn), np.array([top1_shr, top3_shr], dtype=np.float64)])

    wave_vec = np.concatenate([f_macro, f_dn_waves_arr, f_traj, f_causal_dn, f_up_surge, f_tail]).astype(np.float32)
    _require(wave_vec.shape == (D_WAVE_VEC,), f'expected {D_WAVE_VEC}-d wave_vec, got {wave_vec.shape}')

    # [32, 12] chronological downlink macro-waves (25 ms gap; if > 32, keep top-32 by byte size then re-sort in time)
    raw_ws = _cluster_waves(td_ms, bd, 25.0)
    if len(raw_ws) > MAX_WAVES:
        raw_ws_ranked = sorted(raw_ws, key=lambda z: -z[2])[:MAX_WAVES]
        kept_ws = sorted(raw_ws_ranked, key=lambda z: z[0])
    else:
        kept_ws = raw_ws

    wave_seq = np.zeros((MAX_WAVES, D_WAVE_TOK), dtype=np.float32)
    wave_mask = np.zeros(MAX_WAVES, dtype=bool)
    n_kept = len(kept_ws)
    cum_dn = 0.0
    prev_end_ms = t_dn_02
    for m, (a, b, w_dn_b) in enumerate(kept_ws):
        wave_mask[m] = True
        tw = td_ms[a:b]
        bw = bd[a:b]
        t_w0 = float(tw[0])
        t_w1 = float(tw[-1])
        # Coalesced uplink energy triggered shortly before or during this wave
        u_lo = int(np.searchsorted(tu_ms, t_w0 - 15.0, side='left'))
        u_hi = int(np.searchsorted(tu_ms, t_w1, side='right'))
        w_up_b = float(bu[u_lo:u_hi].sum()) if u_hi > u_lo else 0.0
        # Peak 10ms downlink burst energy within wave
        hi_10 = np.searchsorted(tw, tw + 10.0, side='right')
        pref = np.r_[0.0, np.cumsum(bw)]
        peak_10 = float(np.max(pref[hi_10] - pref[:-1]))
        cum_dn += w_dn_b
        gap_prev = 0.0 if m == 0 else max(0.0, t_w0 - prev_end_ms)
        prev_end_ms = max(prev_end_ms, t_w1)

        row = wave_seq[m]
        row[0] = np.log1p(w_dn_b)
        row[1] = np.log1p(w_up_b)
        row[2] = np.log1p(w_dn_b + w_up_b)
        row[3] = w_dn_b / max(1.0, tot_dn)
        row[4] = np.log1p(max(0.0, t_w0 - t_dn_02))
        row[5] = float(np.clip((t_w0 - t_dn_02) / t_eff_ms, 0.0, 1.0))
        row[6] = np.log1p(max(0.0, t_w1 - t_w0))
        row[7] = np.log1p(gap_prev)
        row[8] = np.log1p(peak_10)
        row[9] = 1.0 if w_dn_b >= 0.05 * tot_dn else 0.0
        row[10] = float(np.clip(cum_dn / max(1.0, tot_dn), 0.0, 1.0))
        row[11] = float(m + 1) / float(max(1, n_kept))

    return dict(wave_vec=wave_vec, wave_seq=wave_seq, wave_mask=wave_mask)
