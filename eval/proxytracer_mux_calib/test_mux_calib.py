"""Unit and security-audit tests for 6-Protocol Mux/Demux & Burst-Deconvolution Calibration."""
from __future__ import annotations

import pandas as pd  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
import pytest

from eval.proxytracer_mux_calib import ALL_PROTOCOLS, COUSIN_DOMAINS, D_BURST_SPEC, MAX_CONNS, MUX_PROTOCOLS
from eval.proxytracer_mux_calib.calibrators_mux import MUX_CALIB_MODES, MuxPostToPreCalibrator
from eval.proxytracer_mux_calib.data import AuditedMuxCalibStore, MUX_INVENTORY_PATH
from eval.proxytracer_mux_calib.features_mux import build_subflow_waterfall, extract_burst_spectrum, pack_grouped_events
from eval.proxytracer_mux_calib.models_mux import _byte_weighted_set_ot_loss


def _synthetic_mux_visit(rng: np.random.Generator, n_raw: int = 2, n_bursts: int = 6) -> dict[str, tuple]:
    out = {}
    t_cur = 10_000_000_000
    for c in range(n_raw):
        ts, os_, ds, bs = [], [], [], []
        for b in range(n_bursts):
            ts.append(t_cur)
            os_.append(b * 20)
            ds.append(1)
            bs.append(int(rng.integers(120, 400)))
            n_dn = int(rng.integers(2, 5))
            for j in range(n_dn):
                ts.append(t_cur + (j + 1) * 3_000_000)
                os_.append(b * 20 + j + 1)
                ds.append(-1)
                bs.append(int(rng.integers(800, 1450)))
            t_cur += 90_000_000  # 90 ms idle gap between bursts
        out[f'carrier_{c}'] = (np.asarray(ts), np.asarray(os_), np.asarray(ds), np.asarray(bs))
    return out


def test_subflow_splitter_and_time_shift_invariance() -> None:
    rng = np.random.default_rng(2026)
    ev1 = _synthetic_mux_visit(rng, n_raw=2, n_bursts=5)
    # Shift all absolute timestamps by +5e14 ns (simulate reuse on an old persistent QUIC carrier)
    ev2 = {k: (v[0] + 500_000_000_000_000, v[1], v[2], v[3]) for k, v in ev1.items()}

    p1, _ = pack_grouped_events(ev1)
    p2, _ = pack_grouped_events(ev2)
    b1 = extract_burst_spectrum(p1['conn_ptr'], p1['t_rel_ns'], p1['ord_arr'], p1['dir_arr'], p1['bytes_arr'])
    b2 = extract_burst_spectrum(p2['conn_ptr'], p2['t_rel_ns'], p2['ord_arr'], p2['dir_arr'], p2['bytes_arr'])
    assert b1.shape == (D_BURST_SPEC,)
    assert np.allclose(b1, b2, atol=1e-6), 'Burst spectrum must be strictly invariant to carrier wall-clock age!'

    wf_raw = build_subflow_waterfall(p1['conn_ptr'], p1['t_rel_ns'], p1['ord_arr'], p1['dir_arr'], p1['bytes_arr'], None)
    wf_split = build_subflow_waterfall(p1['conn_ptr'], p1['t_rel_ns'], p1['ord_arr'], p1['dir_arr'], p1['bytes_arr'], 30.0)
    assert wf_raw['n_total_subflows'] == 2
    assert int(wf_raw['is_head'][wf_raw['conn_mask']].sum()) == 2
    assert wf_split['n_total_subflows'] >= 8
    # Carrier-head count equals raw carrier count when raw carriers > 0
    assert int(wf_split['is_head'][wf_split['conn_mask']].sum()) == 2


def test_sinkhorn_set_ot_loss_handles_mismatched_cardinalities() -> None:
    import torch

    tok_p = torch.nn.functional.normalize(torch.randn(3, MAX_CONNS, 64), dim=-1)
    tok_q = torch.nn.functional.normalize(torch.randn(3, MAX_CONNS, 64), dim=-1)
    cm_p = torch.zeros(3, MAX_CONNS, dtype=torch.bool)
    cm_q = torch.zeros(3, MAX_CONNS, dtype=torch.bool)
    cm_p[:, :25] = True
    cm_q[:, :11] = True  # M != N
    cf_p = torch.rand(3, MAX_CONNS, 28) * 5.0
    cf_q = torch.rand(3, MAX_CONNS, 28) * 5.0
    loss = _byte_weighted_set_ot_loss(tok_p, cm_p, cf_p, tok_q, cm_q, cf_q)
    assert torch.isfinite(loss) and float(loss) > 0.0


def test_mux_calibrator_all_modes_smoke() -> None:
    rng = np.random.default_rng(7)
    pairs = []
    for _ in range(6):
        ev_post = _synthetic_mux_visit(rng, n_raw=1, n_bursts=8)
        pk, _ = pack_grouped_events(ev_post)
        spec = extract_burst_spectrum(pk['conn_ptr'], pk['t_rel_ns'], pk['ord_arr'], pk['dir_arr'], pk['bytes_arr'])
        wf_pre = build_subflow_waterfall(pk['conn_ptr'], pk['t_rel_ns'], pk['ord_arr'], pk['dir_arr'], pk['bytes_arr'], 30.0)
        n_pre = int(wf_pre['conn_mask'].sum())
        pre_map = np.full(MAX_CONNS, -1, dtype=np.int16)
        pre_map[:n_pre] = 0
        pairs.append(dict(
            conn_feat_pre=wf_pre['conn_feat'],
            conn_mask_pre=wf_pre['conn_mask'],
            visit_vec_pre=wf_pre['visit_vec'],
            pre_to_post_raw=pre_map,
            n_total_conns_pre=n_pre,
            conn_ptr_post=pk['conn_ptr'],
            t_rel_ns_post=pk['t_rel_ns'],
            ord_arr_post=pk['ord_arr'],
            dir_arr_post=pk['dir_arr'],
            bytes_arr_post=pk['bytes_arr'],
            burst_spec_post=spec,
            n_raw_carriers_post=1,
        ))
    for mode in MUX_CALIB_MODES:
        cal = MuxPostToPreCalibrator(mode, seed=2026).fit(pairs)
        out = cal.transform_batch(pairs[:2], side_prefix='_post')
        assert len(out) == 2 and out[0]['visit_vec'].shape == (86,) and out[0]['burst_spec'].shape == (D_BURST_SPEC,)


def test_audited_mux_store_if_cache_exists() -> None:
    if not MUX_INVENTORY_PATH.exists():
        pytest.skip('Mux cache not extracted yet')
    store = AuditedMuxCalibStore()
    protos = {v['protocol'] for v in store.visits}
    assert set(ALL_PROTOCOLS) <= protos and set(MUX_PROTOCOLS) <= protos

    brd = [v for v in store.visits if v['cohort'] == 'broad_disjoint15']
    det = [v for v in store.visits if v['cohort'] == 'detailed']
    det_doms = {v['domain'] for v in det}
    brd_doms = {v['domain'] for v in brd}
    assert len(det_doms) == 14 and len(brd_doms) == 15
    assert (det_doms & brd_doms) == set() and (brd_doms & COUSIN_DOMAINS) == set()

    # rep2 Pre MUST be blocked
    rep2_v = next(v for v in det if v['repetition'] == 2)
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_registry_pre(rep2_v['session_id'])
    # Zero-post target domain in calibration MUST raise SECURITY error
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_calibration_pair(det[0]['session_id'], forbidden_domains=det_doms)
    # test_post before seal_models() MUST raise SECURITY error
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_sealed_test_post(rep2_v['session_id'])
