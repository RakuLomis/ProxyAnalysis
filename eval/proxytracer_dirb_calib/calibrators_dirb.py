"""Low-DOF Coordinate-Wise Homomorphic Wave Equalizer with Hat-Matrix LOO MMSE Reliability Gating."""
from __future__ import annotations

import numpy as np

from . import D_WAVE_TOK, D_WAVE_VEC

DIRB_CALIB_MODES = (
    'ForwardMux-Direct',
    'ForwardMux-UnpairedMarginal',
    'ForwardMux-Shuffled',
    'ForwardMux-PairedEq',
)


def _robust_stats(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    med = np.median(arr, axis=0).astype(np.float64)
    iqr = (np.quantile(arr, 0.75, axis=0) - np.quantile(arr, 0.25, axis=0)).astype(np.float64)
    std = np.std(arr, axis=0).astype(np.float64)
    scale = np.where(iqr > 1e-6, iqr, np.where(std > 1e-6, std, 1.0)).astype(np.float64)
    return med, scale


def _fit_ridge_hat_loo(x_cov: np.ndarray, y: np.ndarray, alpha: float = 8.0, shrink: float = 1.0) -> tuple[np.ndarray, float, np.ndarray]:
    """Closed-form Ridge with intercept + exact O(N) hat-matrix LOO correlation."""
    n, d = x_cov.shape
    x_des = np.concatenate([np.ones((n, 1), dtype=np.float64), x_cov], axis=1)
    pen = np.diag([0.0] + [float(alpha)] * d) + 1e-8 * np.eye(d + 1)
    gram_inv = np.linalg.inv(x_des.T @ x_des + pen)
    beta = gram_inv @ (x_des.T @ y)
    y_hat = x_des @ beta
    err = y - y_hat
    h = np.einsum('ij,jk,ik->i', x_des, gram_inv, x_des)
    err_loo = err / np.maximum(1e-3, 1.0 - h)
    y_hat_loo = y - err_loo
    return beta, float(shrink), y_hat_loo


class ForwardWaveEqualizer:
    """Calibrates Post ForwardMuxWave features (84-d + [32, 12]) to Pre ForwardMuxWave space strictly on C_p."""

    def __init__(self, mode: str, *, seed: int = 20261112):
        if mode not in DIRB_CALIB_MODES:
            raise ValueError(f'Unknown DirB equalizer mode: {mode}')
        self.mode = mode
        self.seed = seed
        self.med_w: np.ndarray | None = None
        self.scale_w: np.ndarray | None = None
        self.med_t: np.ndarray | None = None
        self.scale_t: np.ndarray | None = None
        self._state: dict = {}

    def fit(self, cal_pairs: list[dict], *, r_pre_ref: list[dict]) -> 'ForwardWaveEqualizer':
        w_ref = np.stack([r['wave_vec'] for r in r_pre_ref], axis=0).astype(np.float64)
        t_ref = np.concatenate([r['wave_seq'][r['wave_mask']] for r in r_pre_ref], axis=0).astype(np.float64)
        self.med_w, self.scale_w = _robust_stats(w_ref)
        self.med_t, self.scale_t = _robust_stats(t_ref)

        if self.mode == 'ForwardMux-Direct' or not cal_pairs:
            return self

        n_cal = len(cal_pairs)
        wp = np.stack([p['wave_vec_pre'] for p in cal_pairs], axis=0).astype(np.float64)
        wq = np.stack([p['wave_vec_post'] for p in cal_pairs], axis=0).astype(np.float64)
        wp_z = np.clip((wp - self.med_w) / self.scale_w, -10.0, 10.0)
        wq_z = np.clip((wq - self.med_w) / self.scale_w, -10.0, 10.0)

        # Pair [32, 12] macro-wave tokens by nearest active normalized timestamp within each paired visit
        tp_rows, tq_rows = [], []
        for p in cal_pairs:
            tp_v = p['wave_seq_pre'][p['wave_mask_pre']]
            tq_v = p['wave_seq_post'][p['wave_mask_post']]
            if len(tp_v) == 0 or len(tq_v) == 0:
                continue
            for row_q in tq_v:
                best_j = int(np.argmin(np.abs(tp_v[:, 5] - row_q[5])))
                tp_rows.append(tp_v[best_j])
                tq_rows.append(row_q)
        tp_all = np.asarray(tp_rows, dtype=np.float64)
        tq_all = np.asarray(tq_rows, dtype=np.float64)

        if self.mode == 'ForwardMux-UnpairedMarginal':
            mu_q, std_q = wq_z.mean(0), np.maximum(wq_z.std(0), 1e-4)
            mu_p, std_p = wp_z.mean(0), np.maximum(wp_z.std(0), 1e-4)
            t_mu_q = tq_all.mean(0)
            t_std_q = np.maximum(tq_all.std(0), 1e-4)
            t_mu_p = tp_all.mean(0)
            t_std_p = np.maximum(tp_all.std(0), 1e-4)
            self._state = dict(
                mu_q=mu_q, std_q=std_q, mu_p=mu_p, std_p=std_p,
                t_mu_q=t_mu_q, t_std_q=t_std_q, t_mu_p=t_mu_p, t_std_p=t_std_p,
                shrink=float(n_cal) / float(n_cal + 3.0),
            )
            return self

        if self.mode == 'ForwardMux-Shuffled':
            rng = np.random.default_rng(self.seed)
            wp_z = wp_z[rng.permutation(n_cal)]
            tp_all = tp_all[rng.permutation(len(tp_all))]

        # Coordinate-wise 4-DOF Ridge + Hat-Matrix LOO Bayesian MMSE Reliability Gating
        betas = np.zeros((D_WAVE_VEC, 5), dtype=np.float64)
        alphas_mmse = np.ones(D_WAVE_VEC, dtype=np.float64)
        loo_corrs = np.ones(D_WAVE_VEC, dtype=np.float64)
        shrink_w = float(n_cal) / float(n_cal + 3.0)

        for k in range(D_WAVE_VEC):
            y_k = wp_z[:, k] - wq_z[:, k]
            if n_cal <= 3:
                betas[k, 0] = shrink_w * float(np.mean(y_k))
                alphas_mmse[k] = 1.0
                continue
            cov_k = np.stack([wq_z[:, k], wq_z[:, 0], wq_z[:, 1], wq_z[:, 4]], axis=1)
            beta_k, _, y_hat_loo = _fit_ridge_hat_loo(cov_k, y_k, alpha=8.0, shrink=shrink_w)
            betas[k] = beta_k
            if n_cal >= 5:
                w_loo = wq_z[:, k] + shrink_w * y_hat_loo
                if np.std(wp_z[:, k]) > 1e-6 and np.std(w_loo) > 1e-6:
                    r_loo = float(np.corrcoef(wp_z[:, k], w_loo)[0, 1])
                    if not np.isfinite(r_loo):
                        r_loo = 0.2
                else:
                    r_loo = 0.5
                loo_corrs[k] = r_loo
                alphas_mmse[k] = float(np.clip(r_loo, 0.15, 1.0))

        # Per-channel 3-DOF Ridge for macro-wave tokens [32, 12]
        tp_z = np.clip((tp_all - self.med_t) / self.scale_t, -10.0, 10.0)
        tq_z = np.clip((tq_all - self.med_t) / self.scale_t, -10.0, 10.0)
        tok_betas = np.zeros((D_WAVE_TOK, 4), dtype=np.float64)
        tok_shrink = float(len(tq_z)) / float(len(tq_z) + 50.0)
        for c in range(D_WAVE_TOK):
            y_c = tp_z[:, c] - tq_z[:, c]
            cov_c = np.stack([tq_z[:, c], tq_z[:, 0], tq_z[:, 4]], axis=1)
            b_c, _, _ = _fit_ridge_hat_loo(cov_c, y_c, alpha=10.0, shrink=tok_shrink)
            tok_betas[c] = b_c

        self._state = dict(
            betas=betas,
            shrink_w=shrink_w,
            alphas_mmse=alphas_mmse,
            loo_corrs=loo_corrs,
            tok_betas=tok_betas,
            tok_shrink=tok_shrink,
        )
        return self

    def transform_item(self, item: dict, *, side_prefix: str = '') -> dict:
        wv = np.asarray(item[f'wave_vec{side_prefix}'], dtype=np.float64)
        ws = np.asarray(item[f'wave_seq{side_prefix}'], dtype=np.float64).copy()
        wm = np.asarray(item[f'wave_mask{side_prefix}'], dtype=bool).copy()

        if not self._state or self.mode == 'ForwardMux-Direct':
            return dict(wave_vec=wv.astype(np.float32), wave_seq=ws.astype(np.float32), wave_mask=wm)

        assert self.med_w is not None and self.scale_w is not None and self.med_t is not None and self.scale_t is not None
        st = self._state
        wz = np.clip((wv - self.med_w) / self.scale_w, -10.0, 10.0)

        if self.mode == 'ForwardMux-UnpairedMarginal':
            sc_w = np.clip(st['std_p'] / st['std_q'], 0.5, 2.0)
            wz_al = (wz - st['mu_q']) * sc_w + st['mu_p']
            wz_out = st['shrink'] * wz_al + (1.0 - st['shrink']) * wz
            wv_out = (wz_out * self.scale_w + self.med_w).astype(np.float32)

            if np.any(wm):
                sc_t = np.clip(st['t_std_p'] / st['t_std_q'], 0.5, 2.0)
                t_al = (ws[wm] - st['t_mu_q']) * sc_t + st['t_mu_p']
                ws[wm] = (st['shrink'] * t_al + (1.0 - st['shrink']) * ws[wm]).astype(np.float32)
            return dict(wave_vec=wv_out, wave_seq=ws.astype(np.float32), wave_mask=wm)

        wz_eq = np.empty(D_WAVE_VEC, dtype=np.float64)
        betas = st['betas']
        sh = st['shrink_w']
        alphas = st['alphas_mmse']
        for k in range(D_WAVE_VEC):
            cov = np.array([1.0, wz[k], wz[0], wz[1], wz[4]], dtype=np.float64)
            delta_k = float(np.dot(betas[k], cov))
            wz_eq[k] = alphas[k] * (wz[k] + sh * delta_k)
        wv_out = (wz_eq * self.scale_w + self.med_w).astype(np.float32)

        if np.any(wm):
            tv = ws[wm]
            tz = np.clip((tv - self.med_t) / self.scale_t, -10.0, 10.0)
            tz_eq = tz.copy()
            t_betas = st['tok_betas']
            t_sh = st['tok_shrink']
            ones = np.ones(len(tz), dtype=np.float64)
            for c in range(D_WAVE_TOK):
                cov_t = np.stack([ones, tz[:, c], tz[:, 0], tz[:, 4]], axis=1)
                tz_eq[:, c] = tz[:, c] + t_sh * (cov_t @ t_betas[c])
            ws[wm] = (tz_eq * self.scale_t + self.med_t).astype(np.float32)
        return dict(wave_vec=wv_out, wave_seq=ws.astype(np.float32), wave_mask=wm)

    def transform_batch(self, items: list[dict], *, side_prefix: str = '') -> list[dict]:
        return [self.transform_item(it, side_prefix=side_prefix) for it in items]
