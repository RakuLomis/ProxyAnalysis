"""Unit tests for V2Plus anti-aliased features, prototype head, Hybrid PG-SupCon, Proto-CoFT, and hygiene."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch

from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_t1_transfer.data import build_fewshot_subsets, load_t1_rosters, materialize_subset_rows
from eval.proxytracer_ptt_v2plus.data import (
    V2PlusT1Store,
    prepare_t1_source_bundle,
    project_t1_target_rows,
)
from eval.proxytracer_ptt_v2plus.features_v2plus import (
    DIST_DIM,
    INV_DIST_INDICES,
    SENS_DIST_INDICES,
    extract_v2plus_inputs,
    fit_v2plus_scaler,
    transform_v2plus_records,
)
from eval.proxytracer_ptt_v2plus.model import (
    FRPlusSequenceEncoder,
    PrototypeResidualHead,
    build_v2plus_model,
)
from eval.proxytracer_ptt_v2plus.trainer import (
    V2PlusModelPool,
    predict_v2plus_from_checkpoint,
    run_v2plus_proto_coft,
    run_v2plus_stage_a,
    supcon_loss,
)


def test_v2plus_partition_and_masked_sequence_invariance():
    assert len(INV_DIST_INDICES) + len(SENS_DIST_INDICES) == DIST_DIM == 178
    assert not (set(INV_DIST_INDICES) & set(SENS_DIST_INDICES))
    assert set(INV_DIST_INDICES) | set(SENS_DIST_INDICES) == set(range(178))

    # Build synthetic packet trace (4000 events across 300 runs -> pool_seq covers ALL 300, head_seq covers 256)
    rng = np.random.default_rng(42)
    n_pkts = 1200
    ts = np.cumsum(rng.integers(100_000, 2_000_000, size=n_pkts, dtype=np.int64))
    ords = np.arange(n_pkts, dtype=np.int64)
    dirs = np.where((np.arange(n_pkts) // 4) % 2 == 0, 1, -1).astype(np.int64)
    plen = rng.integers(64, 1400, size=n_pkts, dtype=np.int64)
    rec = extract_v2plus_inputs(ts, ords, dirs, plen)
    assert rec['n_runs'] == 300
    assert int(rec['head_mask'].sum()) == 256
    assert int(rec['pool_mask'].sum()) == 256

    # Short trace: only 5 runs -> rest of head_mask & pool_mask must be padding-invariant!
    rec_short = extract_v2plus_inputs(ts[:12], ords[:12], dirs[:12], plen[:12])
    assert int(rec_short['head_mask'].sum()) == 3
    assert int(rec_short['pool_mask'].sum()) == 3

    scaler = fit_v2plus_scaler([rec, rec_short])
    scaled = transform_v2plus_records([rec_short], scaler)
    enc = FRPlusSequenceEncoder(64).cuda().eval()
    hs = torch.tensor(scaled['head_seq']).cuda()
    hm = torch.tensor(scaled['head_mask']).cuda()
    ps = torch.tensor(scaled['pool_seq']).cuda()
    pm = torch.tensor(scaled['pool_mask']).cuda()
    ms = torch.tensor(scaled['macro_seq']).cuda()

    hs_noisy = hs.clone()
    ps_noisy = ps.clone()
    hs_noisy[~hm] = 88.0
    ps_noisy[~pm] = -77.0
    with torch.no_grad():
        y1 = enc(hs, hm, ps, pm, ms)
        y2 = enc(hs_noisy, hm, ps_noisy, pm, ms)
    assert float((y1 - y2).abs().max().item()) < 1e-6


def test_prototype_head_exact_cosine_initialization():
    torch.manual_seed(7)
    head = PrototypeResidualHead(16, 3, scale_init=8.0).cuda().eval()
    z = torch.randn(9, 16, device='cuda:0')
    y = torch.tensor([0, 0, 0, 1, 1, 1, 2, 2, 2], device='cuda:0')
    mass = torch.full((9,), 1.0 / 9.0, device='cuda:0')
    head.init_from_prototypes(z, y, mass, scale_init=8.0)

    with torch.no_grad():
        u = torch.nn.functional.normalize(head.in_norm(z), dim=-1)
        out = head(z)
        # Step 0 adapter weights are zero -> logits == 8.0 * u @ classifier.weight.T!
        expected = 8.0 * (u @ head.classifier.weight.T)
        assert float((out - expected).abs().max().item()) < 1e-5
        assert float(head.classifier.bias.abs().max().item()) == 0.0


def test_supcon_and_hybrid_pg_coft_no_shortcut_and_strict_hygiene():
    # SupCon finite check including singleton tolerance
    proj = torch.randn(6, 16, device='cuda:0', requires_grad=True)
    labels = torch.tensor([0, 0, 1, 1, 1, 2], device='cuda:0')
    mass = torch.full((6,), 1.0 / 6.0, device='cuda:0')
    l_sc = supcon_loss(proj, labels, mass)
    assert torch.isfinite(l_sc) and float(l_sc.item()) > 0.0
    l_sc.backward()
    assert torch.isfinite(proj.grad).all()

    rosters = load_t1_rosters()
    store = V2PlusT1Store(rosters)
    ss_bundle = prepare_t1_source_bundle(store, 'shadowsocks', include_pre=True, device='cuda:0')
    subsets = build_fewshot_subsets(rosters['rows_by_proto'])
    vl_r5 = materialize_subset_rows(rosters['rows_by_proto'], 'vless', subsets[5][0]['selectors'])

    # Strict target pre read rejection
    cap_tr = ReadCapability('Full-P', tuple(r['session_id'] for r in vl_r5), (), (), models_sealed=False)
    with pytest.raises(ValueError, match='FORBIDDEN target pre read'):
        store.get_v2plus_features(vl_r5[0]['session_id'], 'pre', cap_tr, 'A', 'train', 'target_train')

    with tempfile.TemporaryDirectory() as tmp:
        pool = V2PlusModelPool(Path(tmp), device='cuda:0')
        m_chk = pool.acquire('V2Plus', 5, ss_bundle['codec'], ss_bundle['bn_stats'])
        assert not hasattr(m_chk, 'stat_direct')
        assert not any('stat_direct' in n for n, _ in m_chk.named_parameters())

        # Stage A Hybrid-PG-SupCon (1 step) + Proto-CoFT (1+1 steps) on SS -> VLESS 5-shot
        sa = run_v2plus_stage_a(pool, ss_bundle, 'V2Plus', 'Hybrid-PG-SupCon', seed=20261112, steps=1)
        assert np.isfinite(sa['final_loss'])
        vl_adapt = project_t1_target_rows(
            store, 'vless', vl_r5, ss_bundle, role='target_train', split='train', device='cuda:0'
        )
        co = run_v2plus_proto_coft(
            pool, ss_bundle['train_rows'], ss_bundle['train_post'],
            vl_adapt['rows'], vl_adapt['post'], ss_bundle['codec'], ss_bundle['bn_stats'],
            rosters['dom_classes'], 'domain', variant='V2Plus', init_asset=sa,
            alpha_target=0.5, warmup_steps=1, joint_steps=1,
        )
        assert np.isfinite(co['final_loss'])

        pre_a = store.audit_summary()
        assert pre_a['target_pre_reads'] == 0
        assert pre_a['target_test_post_reads'] == 0

        store.seal_models()
        vl_test = project_t1_target_rows(
            store, 'vless', rosters['rows_by_proto']['vless'][2][:5], ss_bundle,
            role='target_test', split='test', device='cuda:0',
        )
        preds = predict_v2plus_from_checkpoint(
            pool, co['full_state'], ss_bundle['codec'], ss_bundle['bn_stats'],
            rosters['dom_classes'], vl_test['rows'], vl_test['post'], variant='V2Plus',
        )
        assert len(preds) == 5
        assert store.audit_summary()['target_pre_reads'] == 0
