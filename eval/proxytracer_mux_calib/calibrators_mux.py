"""Demultiplexing + Carrier-Age De-Padding + Multi-Scale Burst-Spectrum Deconvolution Calibrators."""
from __future__ import annotations

import numpy as np
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import Ridge
from sklearn.preprocessing import RobustScaler

from eval.proxytracer_decoupled_calib.calibrators import _visit_marginal_align
from eval.proxytracer_decoupled_calib.features_calib import rebuild_clean_waterfall

from .features_mux import build_subflow_waterfall, count_subflows_fast

MUX_CALIB_MODES = (
    'Direct-Pre2Post',
    'Unpaired-CalibMarginal',
    'Unpaired-Shuffled',
    'Visit-Paired-Carrier',
    'Conn1to1-Dual-Paired',
    'SubflowSplit-Paired',
    'Demux-Dual-Paired',
)

CANDIDATE_TAUS_MS = (5.0, 10.0, 16.0, 25.0, 40.0, 70.0, 110.0, 160.0, 240.0, 360.0)


def _select_unlabeled_tau(cal_pairs: list[dict]) -> tuple[float | None, float]:
    """Choose gap_thr_ms strictly from unlabeled C_p subflow vs pre connection counts."""
    ratios = [float(p['n_raw_carriers_post']) / float(max(1, p['n_total_conns_pre'])) for p in cal_pairs]
    rho_p = float(np.median(ratios))
    if rho_p > 0.85:
        return None, rho_p

    pre_logs = np.asarray([np.log1p(p['n_total_conns_pre']) for p in cal_pairs], dtype=np.float64)
    best_tau = 40.0
    best_err = float('inf')
    for tau in CANDIDATE_TAUS_MS:
        sub_logs = np.asarray([
            np.log1p(count_subflows_fast(
                p['conn_ptr_post'], p['t_rel_ns_post'], p['dir_arr_post'], p['bytes_arr_post'], tau,
            )[0])
            for p in cal_pairs
        ], dtype=np.float64)
        err = float(np.median(np.abs(sub_logs - pre_logs)) + 0.15 * np.mean((sub_logs - pre_logs) ** 2))
        if err < best_err:
            best_err = err
            best_tau = tau
    return float(best_tau), rho_p


def _pair_subflows_to_pre(p: dict, wf_sub: dict) -> tuple[np.ndarray, np.ndarray]:
    """Pair segmented Post subflows to Pre connections sharing the same physical outer carrier."""
    pre_to_raw = p['pre_to_post_raw']
    cm_pre = p['conn_mask_pre']
    pre_by_raw: dict[int, list[int]] = {}
    for pre_slot in range(len(pre_to_raw)):
        if not cm_pre[pre_slot]:
            continue
        rslot = int(pre_to_raw[pre_slot])
        if rslot >= 0:
            pre_by_raw.setdefault(rslot, []).append(pre_slot)

    cm_sub = wf_sub['conn_mask']
    parent_raw = wf_sub['parent_raw_slot']
    sub_by_raw: dict[int, list[int]] = {}
    for s_slot in range(len(cm_sub)):
        if not cm_sub[s_slot]:
            continue
        rslot = int(parent_raw[s_slot])
        if rslot >= 0:
            sub_by_raw.setdefault(rslot, []).append(s_slot)

    cp_list, cq_list = [], []
    is_head = wf_sub['is_head']
    cf_sub = wf_sub['conn_feat']
    cf_pre = p['conn_feat_pre']

    for rslot, sub_slots in sub_by_raw.items():
        pre_slots = pre_by_raw.get(rslot)
        if not pre_slots:
            continue
        k_pre = len(pre_slots)
        s_len = len(sub_slots)
        if k_pre == 1 and s_len == 1:
            cp_list.append(cf_pre[pre_slots[0]])
            cq_list.append(np.append(cf_sub[sub_slots[0]], is_head[sub_slots[0]]))
        else:
            # Order-preserving rank alignment within the shared carrier
            for j, ss in enumerate(sub_slots):
                p_rank = int(round(j * (k_pre - 1) / max(1, s_len - 1)))
                cp_list.append(cf_pre[pre_slots[p_rank]])
                cq_list.append(np.append(cf_sub[ss], is_head[ss]))

    if not cp_list:
        c_pre_valid = cf_pre[cm_pre]
        c_sub_valid = np.concatenate([cf_sub[cm_sub], is_head[cm_sub, None]], axis=1)
        m = min(len(c_pre_valid), len(c_sub_valid))
        return c_pre_valid[:m].astype(np.float32), c_sub_valid[:m].astype(np.float32)
    return np.asarray(cp_list, dtype=np.float32), np.asarray(cq_list, dtype=np.float32)


class MuxPostToPreCalibrator:
    """Unified 6-protocol inverse mapper handling both 1:1 streams and K:M / N:1 muxed carriers."""

    def __init__(self, mode: str, *, seed: int = 20261112):
        if mode not in MUX_CALIB_MODES:
            raise ValueError(f'Unknown mux calibrator mode: {mode}')
        self.mode = mode
        self.seed = seed
        self.tau_ms: float | None = None
        self.rho_p: float = 1.0
        self._state: dict = {}

    def _build_post_subflows(self, item: dict, tau_ms: float | None, *, side_prefix: str = '') -> dict:
        return build_subflow_waterfall(
            item[f'conn_ptr{side_prefix}'],
            item[f't_rel_ns{side_prefix}'],
            item[f'ord_arr{side_prefix}'],
            item[f'dir_arr{side_prefix}'],
            item[f'bytes_arr{side_prefix}'],
            tau_ms,
        )

    def fit(self, cal_pairs: list[dict]) -> 'MuxPostToPreCalibrator':
        if self.mode == 'Direct-Pre2Post' or not cal_pairs:
            return self

        n_cal = len(cal_pairs)
        v_pre = np.stack([p['visit_vec_pre'] for p in cal_pairs], axis=0)
        b_post = np.stack([p['burst_spec_post'] for p in cal_pairs], axis=0)

        if self.mode in ('SubflowSplit-Paired', 'Demux-Dual-Paired', 'Unpaired-Shuffled'):
            self.tau_ms, self.rho_p = _select_unlabeled_tau(cal_pairs)
        else:
            ratios = [float(p['n_raw_carriers_post']) / float(max(1, p['n_total_conns_pre'])) for p in cal_pairs]
            self.tau_ms, self.rho_p = None, float(np.median(ratios))

        wfs_sub = [self._build_post_subflows(p, self.tau_ms, side_prefix='_post') for p in cal_pairs]
        v_post_raw = np.stack([w['visit_vec'] for w in wfs_sub], axis=0)
        c_pre_all = np.concatenate([p['conn_feat_pre'][p['conn_mask_pre']] for p in cal_pairs], axis=0)
        c_post_all = np.concatenate([w['conn_feat'][w['conn_mask']] for w in wfs_sub], axis=0)

        if self.mode == 'Unpaired-CalibMarginal':
            self._state = dict(
                c_mu_q=c_post_all.mean(0),
                c_std_q=c_post_all.std(0),
                c_mu_p=c_pre_all.mean(0),
                c_std_p=c_pre_all.std(0),
                c_shrink=float(n_cal) / float(n_cal + 2.0),
                v_mu_q=v_post_raw.mean(0),
                v_std_q=v_post_raw.std(0),
                v_mu_p=v_pre.mean(0),
                v_std_p=v_pre.std(0),
                v_shrink=float(n_cal) / float(n_cal + 4.0),
            )
            return self

        if self.mode == 'Visit-Paired-Carrier':
            v_sc = RobustScaler().fit(v_post_raw)
            q_s = np.clip(v_sc.transform(v_post_raw), -10.0, 10.0)
            p_s = np.clip(v_sc.transform(v_pre), -10.0, 10.0)
            kr = KernelRidge(alpha=2.0, kernel='rbf', gamma=0.02).fit(q_s, p_s - q_s)
            rd = Ridge(alpha=10.0).fit(q_s, p_s - q_s)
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

        # Connection / Subflow-level paired regression (Conn1to1, SubflowSplit, Demux-Dual-Paired, Unpaired-Shuffled)
        cp_list, cq_list = [], []
        for p, wf_sub in zip(cal_pairs, wfs_sub):
            cp_i, cq_i = _pair_subflows_to_pre(p, wf_sub)
            cp_list.append(cp_i)
            cq_list.append(cq_i)
        cp = np.concatenate(cp_list, axis=0)
        cq = np.concatenate(cq_list, axis=0)
        v_pre_fit = v_pre

        if self.mode == 'Unpaired-Shuffled':
            rng = np.random.default_rng(self.seed)
            cp = cp[rng.permutation(len(cp))]
            v_pre_fit = v_pre[rng.permutation(len(v_pre))]

        c_sc = RobustScaler().fit(cq)
        cq_s = np.clip(c_sc.transform(cq), -10.0, 10.0)
        kr_c = KernelRidge(alpha=1.0, kernel='rbf', gamma=0.04).fit(cq_s, cp - cq[:, :28])
        rd_c = Ridge(alpha=5.0).fit(cq_s, cp - cq[:, :28])
        conn_shrink = float(len(cq)) / float(len(cq) + 40.0)

        # Intermediate subflow-calibrated visit summaries
        vq_mid = []
        for wf_sub in wfs_sub:
            cf_q = wf_sub['conn_feat'].copy()
            cm_q = wf_sub['conn_mask']
            x_q = np.concatenate([cf_q[cm_q], wf_sub['is_head'][cm_q, None]], axis=1)
            xs = np.clip(c_sc.transform(x_q), -10.0, 10.0)
            delta = conn_shrink * (0.65 * kr_c.predict(xs) + 0.35 * rd_c.predict(xs))
            cf_q[cm_q] += delta.astype(np.float32)
            _, vv = rebuild_clean_waterfall(cf_q, cm_q)
            vq_mid.append(vv)
        vq_mid_arr = np.stack(vq_mid, axis=0)

        v_sc = RobustScaler().fit(v_pre_fit)
        vm_s = np.clip(v_sc.transform(vq_mid_arr), -10.0, 10.0)
        vp_s = np.clip(v_sc.transform(v_pre_fit), -10.0, 10.0)

        use_burst_deconv = (self.mode in ('Demux-Dual-Paired', 'Unpaired-Shuffled')) and (self.rho_p <= 0.85)
        b_sc = None
        kr_v = None
        if use_burst_deconv:
            b_sc = RobustScaler().fit(b_post)
            bs = np.clip(b_sc.transform(b_post), -10.0, 10.0)
            u = np.concatenate([vm_s, bs], axis=1)
            rd_v = Ridge(alpha=25.0).fit(u, vp_s - vm_s)
            kr_v = KernelRidge(alpha=3.0, kernel='rbf', gamma=0.008).fit(u, vp_s - vm_s)
            v_res_shrink = 0.85 * float(n_cal) / float(n_cal + 4.0)
        else:
            rd_v = Ridge(alpha=15.0).fit(vm_s, vp_s - vm_s)
            if self.rho_p <= 0.85:
                v_res_shrink = 0.70 * float(n_cal) / float(n_cal + 5.0)
            else:
                v_res_shrink = 0.50 * float(n_cal) / float(n_cal + 6.0)

        self._state = dict(
            c_sc=c_sc,
            kr_c=kr_c,
            rd_c=rd_c,
            conn_shrink=conn_shrink,
            v_sc=v_sc,
            b_sc=b_sc,
            rd_v=rd_v,
            kr_v=kr_v,
            use_burst_deconv=use_burst_deconv,
            v_res_shrink=v_res_shrink,
        )
        return self

    def transform_visit(self, item: dict, *, side_prefix: str = '') -> dict:
        wf_sub = self._build_post_subflows(item, self.tau_ms, side_prefix=side_prefix)
        cf = wf_sub['conn_feat'].copy()
        cm = wf_sub['conn_mask']
        burst_spec = item[f'burst_spec{side_prefix}']

        if not self._state or self.mode == 'Direct-Pre2Post':
            cf_clean, v_raw = rebuild_clean_waterfall(cf, cm)
            return dict(conn_feat=cf_clean, conn_mask=cm, visit_vec=v_raw, burst_spec=burst_spec)

        st = self._state
        if self.mode == 'Unpaired-CalibMarginal':
            c_scale = np.clip(st['c_std_p'] / np.maximum(st['c_std_q'], 1e-4), 0.5, 2.0)
            aligned_c = (cf[cm] - st['c_mu_q']) * c_scale + st['c_mu_p']
            cf[cm] = (st['c_shrink'] * aligned_c + (1.0 - st['c_shrink']) * cf[cm]).astype(np.float32)
            cf_clean, v_raw = rebuild_clean_waterfall(cf, cm)
            v_cal = _visit_marginal_align(
                v_raw, st['v_mu_q'], st['v_std_q'], st['v_mu_p'], st['v_std_p'], st['v_shrink']
            ).astype(np.float32)
            return dict(conn_feat=cf_clean, conn_mask=cm, visit_vec=v_cal, burst_spec=burst_spec)

        if self.mode == 'Visit-Paired-Carrier':
            _, v_raw = rebuild_clean_waterfall(cf, cm)
            q_s = np.clip(st['v_sc'].transform(v_raw[None]), -10.0, 10.0)
            p_hat_s = q_s + st['v_shrink'] * (0.5 * st['kr'].predict(q_s) + 0.5 * st['rd'].predict(q_s))
            v_cal = st['v_sc'].inverse_transform(p_hat_s)[0].astype(np.float32)
            cf[cm] += (st['v_shrink'] * st['conn_global_shift']).astype(np.float32)
            cf_clean, _ = rebuild_clean_waterfall(cf, cm)
            return dict(conn_feat=cf_clean, conn_mask=cm, visit_vec=v_cal, burst_spec=burst_spec)

        x_q = np.concatenate([cf[cm], wf_sub['is_head'][cm, None]], axis=1)
        xs = np.clip(st['c_sc'].transform(x_q), -10.0, 10.0)
        delta = st['conn_shrink'] * (0.65 * st['kr_c'].predict(xs) + 0.35 * st['rd_c'].predict(xs))
        cf[cm] += delta.astype(np.float32)
        cf_clean, v_mid = rebuild_clean_waterfall(cf, cm)

        vs = np.clip(st['v_sc'].transform(v_mid[None]), -10.0, 10.0)
        if st['use_burst_deconv']:
            bs = np.clip(st['b_sc'].transform(burst_spec[None]), -10.0, 10.0)
            u = np.concatenate([vs, bs], axis=1)
            v_delta = 0.55 * st['kr_v'].predict(u) + 0.45 * st['rd_v'].predict(u)
            vs_hat = vs + st['v_res_shrink'] * v_delta
        else:
            vs_hat = vs + st['v_res_shrink'] * st['rd_v'].predict(vs)
        v_cal = st['v_sc'].inverse_transform(vs_hat)[0].astype(np.float32)
        return dict(conn_feat=cf_clean, conn_mask=cm, visit_vec=v_cal, burst_spec=burst_spec)

    def transform_batch(self, items: list[dict], *, side_prefix: str = '') -> list[dict]:
        return [self.transform_visit(it, side_prefix=side_prefix) for it in items]
