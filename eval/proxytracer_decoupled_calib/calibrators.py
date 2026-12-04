"""Model-agnostic Post-to-Pre channel calibrators (Direct, Unpaired controls, Visit-Paired, Dual-Paired)."""
from __future__ import annotations

import numpy as np
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import Ridge
from sklearn.preprocessing import RobustScaler

from .features_calib import rebuild_clean_waterfall

CALIB_MODES = (
    'Direct-Pre2Post',
    'Unpaired-TargetStat',
    'Unpaired-CalibMarginal',
    'Unpaired-Shuffled',
    'Visit-Paired',
    'Dual-Paired',
)


def _visit_marginal_align(z: np.ndarray, src_mu: np.ndarray, src_std: np.ndarray,
                          tgt_mu: np.ndarray, tgt_std: np.ndarray, shrink: float) -> np.ndarray:
    scale = np.clip(tgt_std / np.maximum(src_std, 1e-4), 0.5, 2.0)
    aligned = (z - src_mu) * scale + tgt_mu
    return shrink * aligned + (1.0 - shrink) * z


class PostToPreCalibrator:
    """Unified channel inverse mapper f_p(Post) -> Pre-like (conn_feat, visit_vec) fitted strictly on unlabeled C_p."""

    def __init__(self, mode: str, *, seed: int = 20261112):
        if mode not in CALIB_MODES:
            raise ValueError(f'Unknown calibrator mode: {mode}')
        self.mode = mode
        self.seed = seed
        self._state: dict = {}

    def fit(self, cal_pairs: list[dict], *, r_pre_sample: list[dict] | None = None) -> 'PostToPreCalibrator':
        if self.mode == 'Direct-Pre2Post':
            return self
        if not cal_pairs:
            return self

        n_cal = len(cal_pairs)
        v_pre = np.stack([p['visit_vec_pre'] for p in cal_pairs], axis=0)
        v_post = np.stack([p['visit_vec_post'] for p in cal_pairs], axis=0)
        c_pre_all = np.concatenate([p['conn_feat_pre'][p['conn_mask_pre']] for p in cal_pairs], axis=0)
        c_post_all = np.concatenate([p['conn_feat_post'][p['conn_mask_post']] for p in cal_pairs], axis=0)

        if self.mode == 'Unpaired-TargetStat':
            assert r_pre_sample is not None and len(r_pre_sample) > 0
            r_v = np.stack([r['visit_vec'] for r in r_pre_sample], axis=0)
            r_c = np.concatenate([r['conn_feat'][r['conn_mask']] for r in r_pre_sample], axis=0)
            self._state = dict(
                c_shift=r_c.mean(0) - c_post_all.mean(0),
                v_src_mu=v_post.mean(0),
                v_src_std=v_post.std(0),
                v_tgt_mu=r_v.mean(0),
                v_tgt_std=r_v.std(0),
                shrink=float(n_cal) / float(n_cal + 5.0),
            )
            return self

        if self.mode == 'Unpaired-CalibMarginal':
            # Unpaired marginal moments of C_post and C_pre (zero 1:1 visit or connection pairing)
            self._state = dict(
                c_mu_q=c_post_all.mean(0),
                c_std_q=c_post_all.std(0),
                c_mu_p=c_pre_all.mean(0),
                c_std_p=c_pre_all.std(0),
                c_shrink=float(n_cal) / float(n_cal + 2.0),
                v_mu_q=v_post.mean(0),
                v_std_q=v_post.std(0),
                v_mu_p=v_pre.mean(0),
                v_std_p=v_pre.std(0),
                v_shrink=float(n_cal) / float(n_cal + 4.0),
            )
            return self

        if self.mode == 'Visit-Paired':
            v_sc = RobustScaler().fit(v_post)
            q_s = np.clip(v_sc.transform(v_post), -10.0, 10.0)
            p_s = np.clip(v_sc.transform(v_pre), -10.0, 10.0)
            kr = KernelRidge(alpha=2.0, kernel='rbf', gamma=0.02).fit(q_s, p_s - q_s)
            rd = Ridge(alpha=10.0).fit(q_s, p_s - q_s)
            # Global per-visit connection byte shift estimated strictly from paired visit means
            conn_global_shift = np.zeros(c_post_all.shape[1], dtype=np.float32)
            conn_global_shift[:10] = (c_pre_all.mean(0) - c_post_all.mean(0))[:10]
            self._state = dict(
                v_sc=v_sc,
                kr=kr,
                rd=rd,
                v_shrink=float(n_cal) / float(n_cal + 4.0),
                conn_global_shift=conn_global_shift,
            )
            return self

        # Both Dual-Paired & Unpaired-Shuffled extract paired connection tensors,
        # but Unpaired-Shuffled randomly breaks both connection & visit correspondences!
        cp_list, cq_list = [], []
        for p in cal_pairs:
            pi_arr = p['pair_idx']
            if len(pi_arr) > 0:
                cp_list.append(p['conn_feat_pre'][pi_arr[:, 0]])
                cq_list.append(p['conn_feat_post'][pi_arr[:, 1]])
        if not cp_list:
            cp_list.append(c_pre_all[:min(len(c_pre_all), len(c_post_all))])
            cq_list.append(c_post_all[:min(len(c_pre_all), len(c_post_all))])
        cp = np.concatenate(cp_list, axis=0)
        cq = np.concatenate(cq_list, axis=0)

        v_pre_fit = v_pre
        if self.mode == 'Unpaired-Shuffled':
            rng = np.random.default_rng(self.seed)
            cp = cp[rng.permutation(len(cp))]
            v_pre_fit = v_pre[rng.permutation(len(v_pre))]

        c_sc = RobustScaler().fit(cq)
        cq_s = np.clip(c_sc.transform(cq), -10.0, 10.0)
        kr = KernelRidge(alpha=1.0, kernel='rbf', gamma=0.05).fit(cq_s, cp - cq)
        rd = Ridge(alpha=5.0).fit(cq_s, cp - cq)
        conn_shrink = float(len(cq)) / float(len(cq) + 40.0)

        # Pass calibration post through connection de-proxy to fit residual visit refinement
        v_sc = RobustScaler().fit(v_pre_fit)
        vq_cd = []
        for p in cal_pairs:
            cf_q = p['conn_feat_post'].copy()
            cm_q = p['conn_mask_post']
            qs = np.clip(c_sc.transform(cf_q[cm_q]), -10.0, 10.0)
            delta = conn_shrink * (0.65 * kr.predict(qs) + 0.35 * rd.predict(qs))
            cf_q[cm_q] += delta.astype(np.float32)
            _, vv = rebuild_clean_waterfall(cf_q, cm_q)
            vq_cd.append(vv)
        vq_cd_arr = np.stack(vq_cd, axis=0)
        vq_s = np.clip(v_sc.transform(vq_cd_arr), -10.0, 10.0)
        vp_s = np.clip(v_sc.transform(v_pre_fit), -10.0, 10.0)
        dual_v_ridge = Ridge(alpha=15.0).fit(vq_s, vp_s - vq_s)
        v_res_shrink = 0.50 * float(n_cal) / float(n_cal + 6.0)

        self._state = dict(
            c_sc=c_sc,
            kr=kr,
            rd=rd,
            conn_shrink=conn_shrink,
            v_sc=v_sc,
            dual_v_ridge=dual_v_ridge,
            v_res_shrink=v_res_shrink,
        )
        return self

    def transform_visit(self, conn_feat: np.ndarray, conn_mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cf = np.asarray(conn_feat, dtype=np.float32).copy()
        cm = np.asarray(conn_mask, dtype=bool)
        if not self._state or self.mode == 'Direct-Pre2Post':
            return rebuild_clean_waterfall(cf, cm)

        st = self._state
        if self.mode == 'Unpaired-TargetStat':
            cf[cm] += st['c_shift'].astype(np.float32)
            cf_clean, v_raw = rebuild_clean_waterfall(cf, cm)
            v_cal = _visit_marginal_align(
                v_raw, st['v_src_mu'], st['v_src_std'], st['v_tgt_mu'], st['v_tgt_std'], st['shrink']
            ).astype(np.float32)
            return cf_clean, v_cal

        if self.mode == 'Unpaired-CalibMarginal':
            c_scale = np.clip(st['c_std_p'] / np.maximum(st['c_std_q'], 1e-4), 0.5, 2.0)
            aligned_c = (cf[cm] - st['c_mu_q']) * c_scale + st['c_mu_p']
            cf[cm] = (st['c_shrink'] * aligned_c + (1.0 - st['c_shrink']) * cf[cm]).astype(np.float32)
            cf_clean, v_raw = rebuild_clean_waterfall(cf, cm)
            v_cal = _visit_marginal_align(
                v_raw, st['v_mu_q'], st['v_std_q'], st['v_mu_p'], st['v_std_p'], st['v_shrink']
            ).astype(np.float32)
            return cf_clean, v_cal

        if self.mode == 'Visit-Paired':
            _, v_raw = rebuild_clean_waterfall(cf, cm)
            q_s = np.clip(st['v_sc'].transform(v_raw[None]), -10.0, 10.0)
            p_hat_s = q_s + st['v_shrink'] * (0.5 * st['kr'].predict(q_s) + 0.5 * st['rd'].predict(q_s))
            v_cal = st['v_sc'].inverse_transform(p_hat_s)[0].astype(np.float32)
            cf[cm] += (st['v_shrink'] * st['conn_global_shift']).astype(np.float32)
            cf_clean, _ = rebuild_clean_waterfall(cf, cm)
            return cf_clean, v_cal

        # Dual-Paired or Unpaired-Shuffled
        qs = np.clip(st['c_sc'].transform(cf[cm]), -10.0, 10.0)
        delta = st['conn_shrink'] * (0.65 * st['kr'].predict(qs) + 0.35 * st['rd'].predict(qs))
        cf[cm] += delta.astype(np.float32)
        cf_clean, v_mid = rebuild_clean_waterfall(cf, cm)
        vs = np.clip(st['v_sc'].transform(v_mid[None]), -10.0, 10.0)
        vs_hat = vs + st['v_res_shrink'] * st['dual_v_ridge'].predict(vs)
        v_cal = st['v_sc'].inverse_transform(vs_hat)[0].astype(np.float32)
        return cf_clean, v_cal

    def transform_batch(self, items: list[dict], *, side_prefix: str = '') -> list[dict]:
        ck = f'conn_feat{side_prefix}'
        mk = f'conn_mask{side_prefix}'
        out = []
        for it in items:
            cf_cal, v_cal = self.transform_visit(it[ck], it[mk])
            rec = dict(conn_feat=cf_cal, conn_mask=it[mk].copy(), visit_vec=v_cal)
            if 'pair_idx' in it:
                rec['pair_idx'] = it['pair_idx']
            out.append(rec)
        return out
