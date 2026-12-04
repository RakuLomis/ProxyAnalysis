"""Self-consistent Connection-Waterfall rebuilding and 86-d visit summary construction."""
from __future__ import annotations

import numpy as np

from . import D_CONN, D_CONN_INV, D_VISIT_VEC, MAX_CONNS


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Decoupled calib features: ' + message)


def rebuild_clean_waterfall(conn_feat: np.ndarray, conn_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Clamp calibrated connection bytes/timing to valid physical bounds & recompute 86-d visit summary."""
    cf = np.asarray(conn_feat, dtype=np.float32).copy()
    cm = np.asarray(conn_mask, dtype=bool)
    _require(cf.shape == (MAX_CONNS, D_CONN) and cm.shape == (MAX_CONNS,),
             f'bad waterfall shape: {cf.shape} / {cm.shape}')
    _require(bool(np.any(cm)), 'empty connection mask')

    cf[~cm] = 0.0
    v = cf[cm].astype(np.float64)
    v[:, 0] = np.clip(v[:, 0], 0.0, 20.0)
    v[:, 1] = np.clip(v[:, 1], 0.0, 20.0)
    v[:, 6] = np.maximum(0.0, v[:, 6])
    v[:, 7] = np.clip(v[:, 7], 0.0, 1.0)
    v[:, 8] = np.maximum(0.0, v[:, 8])
    v[:, 9] = np.maximum(0.0, v[:, 9])
    v[:, 10] = np.maximum(0.0, v[:, 10])
    v[:, 17] = np.maximum(0.0, v[:, 17])
    v[:, 18] = np.maximum(0.0, v[:, 18])
    v[:, 19] = np.maximum(0.0, v[:, 19])
    v[:, 20] = np.maximum(0.0, v[:, 20])
    v[:, 21] = np.maximum(0.0, v[:, 21])
    v[:, 24:27] = np.clip(v[:, 24:27], 0.0, 1.0)

    up_b = np.expm1(v[:, 0])
    dn_b = np.expm1(v[:, 1])
    tot_b = up_b + dn_b
    sum_up = max(1.0, float(up_b.sum()))
    sum_dn = max(1.0, float(dn_b.sum()))

    v[:, 2] = np.log1p(tot_b)
    v[:, 3] = up_b / np.maximum(1.0, tot_b)
    v[:, 4] = dn_b / sum_dn
    v[:, 5] = up_b / sum_up
    cf[cm] = v.astype(np.float32)

    n_c = len(v)
    inv20 = v[:, :D_CONN_INV]
    q = (0.10, 0.25, 0.50, 0.75, 0.90, 1.00)
    dn_hist = np.histogram(np.clip(v[:, 1], 0.0, 16.0), bins=12, range=(0.0, 16.0))[0].astype(np.float64) / float(n_c)
    up_hist = np.histogram(np.clip(v[:, 0], 0.0, 13.0), bins=6, range=(0.0, 13.0))[0].astype(np.float64) / float(n_c)

    visit_vec = np.concatenate([
        np.array([
            np.log1p(n_c),
            np.log1p(sum_up),
            np.log1p(sum_dn),
            sum_up / max(1.0, sum_up + sum_dn),
        ], dtype=np.float64),
        inv20.mean(axis=0),
        inv20.std(axis=0, ddof=0),
        np.quantile(v[:, 1], q),
        np.quantile(v[:, 0], q),
        np.quantile(v[:, 6], q),
        np.quantile(v[:, 8], q),
        dn_hist,
        up_hist,
    ]).astype(np.float32)
    _require(visit_vec.shape == (D_VISIT_VEC,), f'expected {D_VISIT_VEC}-d visit_vec, got {visit_vec.shape}')
    return cf, visit_vec
