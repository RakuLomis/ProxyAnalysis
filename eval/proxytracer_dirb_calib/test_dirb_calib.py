"""Unit and security-audit tests for Direction B ForwardMuxWave & Homomorphic Equalization."""
from __future__ import annotations

import pandas as pd  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
import pytest

from eval.proxytracer_mux_calib.features_mux import pack_grouped_events
from eval.proxytracer_mux_calib.test_mux_calib import _synthetic_mux_visit

from . import D_WAVE_TOK, D_WAVE_VEC, MAX_WAVES
from .calibrators_dirb import DIRB_CALIB_MODES, ForwardWaveEqualizer
from .data import AuditedDirBCalibStore, DIRB_PRE_INV_PATH
from .features_wave import extract_forward_mux_wave


def test_forward_wave_time_shift_and_packet_split_invariance() -> None:
    rng = np.random.default_rng(101)
    ev1 = _synthetic_mux_visit(rng, n_raw=4, n_bursts=5)
    # 1) Shift absolute timestamps by +9e14 ns (persistent QUIC session age)
    ev_shifted = {k: (v[0] + 900_000_000_000_000, v[1], v[2], v[3]) for k, v in ev1.items()}
    # 2) Forward-merge all 4 logical connections into 1 single carrier with extra dummy uplink ACKs
    ts, os_, ds, bs = [], [], [], []
    for k, v in ev1.items():
        ts.append(v[0])
        os_.append(v[1])
        ds.append(v[2])
        bs.append(v[3])
    ts_m = np.concatenate(ts)
    os_m = np.concatenate(os_)
    ds_m = np.concatenate(ds)
    bs_m = np.concatenate(bs)
    ev_merged = {'single_quic': (ts_m, os_m, ds_m, bs_m)}

    p1, _ = pack_grouped_events(ev1)
    p2, _ = pack_grouped_events(ev_shifted)
    p3, _ = pack_grouped_events(ev_merged)

    w1 = extract_forward_mux_wave(p1['conn_ptr'], p1['t_rel_ns'], p1['ord_arr'], p1['dir_arr'], p1['bytes_arr'])
    w2 = extract_forward_mux_wave(p2['conn_ptr'], p2['t_rel_ns'], p2['ord_arr'], p2['dir_arr'], p2['bytes_arr'])
    w3 = extract_forward_mux_wave(p3['conn_ptr'], p3['t_rel_ns'], p3['ord_arr'], p3['dir_arr'], p3['bytes_arr'])

    assert w1['wave_vec'].shape == (D_WAVE_VEC,)
    assert w1['wave_seq'].shape == (MAX_WAVES, D_WAVE_TOK)
    assert np.allclose(w1['wave_vec'], w2['wave_vec'], atol=1e-6), 'Must be strictly invariant to wall-clock age!'
    assert np.allclose(w1['wave_vec'], w3['wave_vec'], atol=1e-6), 'Must be strictly invariant to connection-to-carrier merge!'


def test_forward_wave_equalizer_all_modes_smoke() -> None:
    rng = np.random.default_rng(11)
    refs, pairs = [], []
    for _ in range(8):
        ev = _synthetic_mux_visit(rng, n_raw=2, n_bursts=6)
        pk, _ = pack_grouped_events(ev)
        w = extract_forward_mux_wave(pk['conn_ptr'], pk['t_rel_ns'], pk['ord_arr'], pk['dir_arr'], pk['bytes_arr'])
        refs.append(w)
        # Simulate padded Post (+20% bytes, slightly noisier timing)
        ev_q = {k: (v[0] + 1_000_000, v[1], v[2], np.clip(v[3] + 150, 1, 65000)) for k, v in ev.items()}
        pkq, _ = pack_grouped_events(ev_q)
        wq = extract_forward_mux_wave(pkq['conn_ptr'], pkq['t_rel_ns'], pkq['ord_arr'], pkq['dir_arr'], pkq['bytes_arr'])
        pairs.append(dict(
            wave_vec_pre=w['wave_vec'], wave_seq_pre=w['wave_seq'], wave_mask_pre=w['wave_mask'],
            wave_vec_post=wq['wave_vec'], wave_seq_post=wq['wave_seq'], wave_mask_post=wq['wave_mask'],
        ))
    for mode in DIRB_CALIB_MODES:
        eq = ForwardWaveEqualizer(mode, seed=2026).fit(pairs, r_pre_ref=refs)
        out = eq.transform_batch(pairs[:3], side_prefix='_post')
        assert len(out) == 3 and out[0]['wave_vec'].shape == (D_WAVE_VEC,)
        assert np.all(np.isfinite(out[0]['wave_vec'])) and np.all(np.isfinite(out[0]['wave_seq']))


def test_audited_dirb_store_if_cache_exists() -> None:
    if not DIRB_PRE_INV_PATH.exists():
        pytest.skip('DirB pre-wave cache not extracted yet')
    st = AuditedDirBCalibStore()
    det = [v for v in st.visits if v['cohort'] == 'detailed']
    det_doms = {v['domain'] for v in det}
    rep2_v = next(v for v in det if v['repetition'] == 2)
    with pytest.raises(ValueError, match='SECURITY'):
        st.get_registry_pre(rep2_v['session_id'])
    with pytest.raises(ValueError, match='SECURITY'):
        st.get_calibration_pair(det[0]['session_id'], forbidden_domains=det_doms)
    with pytest.raises(ValueError, match='SECURITY'):
        st.get_sealed_test_post(rep2_v['session_id'])
