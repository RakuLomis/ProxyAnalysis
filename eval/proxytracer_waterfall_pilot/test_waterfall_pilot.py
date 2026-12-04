"""Unit tests for Connection-Waterfall extractor, leakage guards, and dual alignment loss."""
from __future__ import annotations

import pandas  # noqa: F401
import pyarrow.parquet  # noqa: F401
import numpy as np
import pytest
import torch

from eval.proxytracer_ptt_full.schedules import ReadCapability

from .data import AuditedWaterfallStore
from .features_waterfall import (
    D_AGG,
    D_CONN,
    INV_DIST_INDICES,
    SENS_DIST_INDICES,
    extract_waterfall_from_grouped_events,
    fit_waterfall_scaler,
    transform_waterfall_records,
)
from .model import WaterfallTransferModel
from .trainer import connection_token_infonce


def test_waterfall_extraction_deterministic_and_id_invariant():
    rng = np.random.default_rng(123)
    ev1, ev2 = {}, {}
    base_t = 1_700_000_000_000_000_000
    for c_i in range(6):
        n_pkts = 10 + c_i
        t = base_t + c_i * 50_000_000 + np.cumsum(rng.integers(100_000, 2_000_000, size=n_pkts))
        o = np.arange(1, n_pkts + 1) + c_i * 100
        d = np.where(np.arange(n_pkts) % 3 == 0, 1, -1)
        b = rng.integers(64, 1400, size=n_pkts)
        ev1[f'id_orig_{c_i}'] = (t, o, d, b)
        ev2[f'zzz_renamed_{9 - c_i}'] = (t.copy(), o.copy(), d.copy(), b.copy())

    wf1 = extract_waterfall_from_grouped_events(ev1)
    wf2 = extract_waterfall_from_grouped_events(ev2)
    assert wf1['conn_feat'].shape == (96, D_CONN)
    assert wf1['agg_feat'].shape == (D_AGG,)
    assert wf1['raw178'].shape == (178,)
    assert np.allclose(wf1['conn_feat'], wf2['conn_feat'])
    assert np.allclose(wf1['agg_feat'], wf2['agg_feat'])
    assert np.allclose(wf1['raw178'], wf2['raw178'])
    assert wf1['n_kept_conns'] == 6 and int(wf1['conn_mask'].sum()) == 6

    scaler = fit_waterfall_scaler([wf1, wf2])
    wf1['pair_idx'] = np.array([[0, 0], [1, 1]], dtype=np.int16)
    tr = transform_waterfall_records([wf1], scaler, include_pairs=True)
    assert tr['conn_feat'].shape == (1, 96, D_CONN)
    assert np.all(tr['conn_feat'][0, 6:] == 0.0)
    assert int(tr['pair_mask'].sum()) == 2


def test_model_and_connection_infonce_backward():
    B, C = 4, 96
    model = WaterfallTransferModel(num_classes=14)
    post = dict(
        conn_feat=torch.randn(B, C, D_CONN),
        conn_mask=torch.arange(C).unsqueeze(0).expand(B, C) < 12,
        agg_inv=torch.randn(B, D_AGG + len(INV_DIST_INDICES)),
        dist_sens=torch.randn(B, len(SENS_DIST_INDICES)),
    )
    pre = dict(
        conn_feat=torch.randn(B, C, D_CONN),
        conn_mask=torch.arange(C).unsqueeze(0).expand(B, C) < 12,
        agg_inv=torch.randn(B, D_AGG + len(INV_DIST_INDICES)),
        dist_sens=torch.randn(B, len(SENS_DIST_INDICES)),
    )
    logits, z_post, tok_post = model.forward_post(post)
    z_pre, tok_pre = model.encode_pre_for_align(pre)
    pair_idx = torch.stack([torch.arange(8), torch.arange(8)], dim=-1).unsqueeze(0).expand(B, 8, 2)
    pair_mask = torch.ones(B, 8, dtype=torch.bool)
    l_conn = connection_token_infonce(tok_pre, tok_post, pair_idx, pair_mask)
    loss = logits.sum() + z_post.sum() + z_pre.sum() + l_conn
    loss.backward()
    assert torch.isfinite(loss)
    assert all(p.grad is None or torch.all(torch.isfinite(p.grad)) for p in model.parameters())


def test_store_leakage_guards_when_inventory_present():
    from .data import PILOT_INVENTORY_PATH
    if not PILOT_INVENTORY_PATH.exists():
        pytest.skip('pilot inventory not yet generated')
    store = AuditedWaterfallStore()
    rep2_det = next(v for v in store.expand_visits if v['cohort'] == 'detailed' and v['repetition'] == 2)
    sid = rep2_det['session_id']
    cap_pre_bad = ReadCapability('Full-P', (sid,), (), (), models_sealed=False)
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_waterfall(sid, 'pre', cap_pre_bad, 'A', 'train', 'source_train')

    rep3_det = next(v for v in store.expand_visits if v['cohort'] == 'detailed' and v['repetition'] == 3)
    sid3 = rep3_det['session_id']
    cap_tgt_pre = ReadCapability('Full-P', (sid3,), (), (), models_sealed=False)
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_waterfall(sid3, 'pre', cap_tgt_pre, 'A', 'train', 'target_train')

    cap_unsealed_test = ReadCapability('Full-SUP', (), (), (sid,), models_sealed=False)
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_waterfall(sid, 'post', cap_unsealed_test, 'B', 'test', 'target_test')
