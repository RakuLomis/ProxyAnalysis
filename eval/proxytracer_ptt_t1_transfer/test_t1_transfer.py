"""Unit tests for T1 multi-protocol verified cache loading, zero-target-pre hygiene, and two-pass steps."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import pytest
import torch

from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_t1_transfer import PROTOCOLS
from eval.proxytracer_ptt_t1_transfer.data import (
    AuditedT1Store,
    build_fewshot_subsets,
    load_t1_rosters,
    materialize_subset_rows,
    prepare_source_bundle,
    prepare_target_scratch_train,
    project_target_rows,
)
from eval.proxytracer_ptt_t1_transfer.scoring import regime_of_pair, summarize_by_regime
from eval.proxytracer_ptt_t1_transfer.trainer import (
    TemplateModelPool,
    fit_lr_weights_fp64,
    run_source_stage_a,
    run_t1_stage_b,
    predict_from_checkpoint,
)


def test_t1_rosters_cover_all_600_ptt_caches_and_disjoint_subsets():
    rosters = load_t1_rosters()
    assert len(rosters['ptt_sources']) == 600
    assert len(rosters['s3_scopes']) == 25
    subsets = build_fewshot_subsets(rosters['rows_by_proto'])
    assert len(subsets[5]) == 3 and len(subsets[10]) == 3 and len(subsets[30]) == 2
    for proto in PROTOCOLS:
        test_ids = {r['session_id'] for r in rosters['rows_by_proto'][proto][2]}
        assert len(test_ids) == 30
        for k, sub_list in subsets.items():
            for sub in sub_list:
                rows = materialize_subset_rows(rosters['rows_by_proto'], proto, sub['selectors'])
                assert len(rows) == k
                assert {r['repetition'] for r in rows} <= {3, 4}
                assert not ({r['session_id'] for r in rows} & test_ids)
                if k in (5, 10):
                    assert len({r['domain'] for r in rows}) == 5


def test_t1_strict_target_pre_zero_and_test_seal_barrier():
    rosters = load_t1_rosters()
    store = AuditedT1Store(rosters)
    vless_r3 = rosters['rows_by_proto']['vless'][3][:3]
    vless_r2 = rosters['rows_by_proto']['vless'][2][:3]
    tr_ids = tuple(r['session_id'] for r in vless_r3)
    te_ids = tuple(r['session_id'] for r in vless_r2)

    cap_tr = ReadCapability('Full-P', tr_ids, (), (), models_sealed=False)
    with pytest.raises(ValueError, match='FORBIDDEN target pre read'):
        store.get_ptt(tr_ids[0], 'pre', cap_tr, 'A', 'train', 'target_train')
    with pytest.raises(ValueError, match='FORBIDDEN target pre read'):
        store.get_w_features(tr_ids[0], 'pre', cap_tr, 'A', 'train', 'target_test')

    cap_te_unsealed = ReadCapability('Full-SUP', (), (), te_ids, models_sealed=False)
    with pytest.raises(ValueError, match='all models sealed'):
        store.get_ptt(te_ids[0], 'post', cap_te_unsealed, 'B', 'test', 'target_test')

    cap_te_sealed_only_cap = ReadCapability('Full-SUP', (), (), te_ids, models_sealed=True)
    with pytest.raises(ValueError, match='models_sealed=True'):
        store.get_ptt(te_ids[0], 'post', cap_te_sealed_only_cap, 'B', 'test', 'target_test')


def test_t1_cross_transport_ss_vless_two_pass_and_l2sp_adaptation():
    rosters = load_t1_rosters()
    store = AuditedT1Store(rosters)
    ss_bundle = prepare_source_bundle(store, 'shadowsocks', include_pre=True, device='cuda:0')
    subsets = build_fewshot_subsets(rosters['rows_by_proto'])
    vl_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], 'vless', subsets[5][0]['selectors'])

    with tempfile.TemporaryDirectory() as tmp:
        pool = TemplateModelPool(Path(tmp), device='cuda:0')
        # 1. Stage A on Shadowsocks (SS_pre has TLS while SS_post has 0 TLS!)
        a_p = run_source_stage_a(pool, ss_bundle, 'V2_ptt_fr', 'Full-P', seed=20261112, steps=1)
        assert a_p['first_loss'] > 0.0

        # 2. Few-shot 5-shot Stage B on VLESS post (requires L2-SP + FixedBN stability)
        vl_adapt = project_target_rows(
            store, 'vless', vl_sub_rows, ss_bundle, role='target_train', split='train', device='cuda:0'
        )
        b_res = run_t1_stage_b(
            pool, vl_adapt['rows'], vl_adapt['post'], ss_bundle['codec'], ss_bundle['bn_stats'],
            rosters['dom_classes'], 'domain', variant='V2_ptt_fr', init_asset=a_p,
            seed=20261112, warmup_epochs=1, joint_epochs=1, l2sp_alpha=0.05,
        )
        assert b_res['final_loss'] > 0.0

        # 3. Verify sealed test prediction works cleanly and target_pre_reads == 0
        pre_audit = store.audit_summary()
        assert pre_audit['target_pre_reads'] == 0
        assert pre_audit['target_test_post_reads'] == 0

        store.seal_models()
        vl_test = project_target_rows(
            store, 'vless', rosters['rows_by_proto']['vless'][2][:5], ss_bundle,
            role='target_test', split='test', device='cuda:0'
        )
        preds = predict_from_checkpoint(
            pool, b_res['full_state'], ss_bundle['codec'], ss_bundle['bn_stats'],
            rosters['dom_classes'], vl_test['rows'], vl_test['post'], variant='V2_ptt_fr',
        )
        assert len(preds) == 5
        assert store.audit_summary()['target_pre_reads'] == 0


def test_t1_regime_matching_with_target_only_baseline():
    assert regime_of_pair('vless', 'trojan') == 'intra_tls'
    assert regime_of_pair('shadowsocks', 'vless') == 'ss_to_tls'
    assert regime_of_pair('vless', 'shadowsocks') == 'tls_to_ss'

    # Minimal 5-domain toy check verifying target-only (source_protocol=='') expands cleanly across regimes
    doms = ['bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com']
    p_recs = []
    b_recs = []
    for sp, tp in [('vless', 'trojan'), ('shadowsocks', 'vless'), ('vless', 'shadowsocks')]:
        for i, d in enumerate(doms):
            logits = [-1.0] * 5
            logits[i] = 2.0
            p_recs.append(dict(
                session_id=f'{tp}_{i}', content_id=f'u_{i}', domain=d,
                source_protocol=sp, target_protocol=tp, subset_id='s0', logits=logits,
            ))
    for tp in ('trojan', 'vless', 'shadowsocks'):
        for i, d in enumerate(doms):
            logits = [-1.0] * 5
            logits[i] = 2.0
            b_recs.append(dict(
                session_id=f'{tp}_{i}', content_id=f'u_{i}', domain=d,
                source_protocol='', target_protocol=tp, subset_id='s0', logits=logits,
            ))
    res = summarize_by_regime({'P': p_recs, 'B-SUP': b_recs}, doms, 'domain', n_boot=50)
    assert res['scores']['intra_tls_6']['B-SUP']['macro_f1'] == pytest.approx(1.0)
    assert 'P_vs_B-SUP' in res['bootstrap']['intra_tls_6']


def test_t1_fp64_lr_matches_cuda64_b1_linear():
    from eval.proxytracer_baseline import linear as b1_linear
    from eval.proxytracer_stage1.splits import weights as class_weights

    rosters = load_t1_rosters()
    store = AuditedT1Store(rosters)
    sb = prepare_source_bundle(store, 'shadowsocks', include_pre=False, device='cuda:0')
    x64 = sb['train_post']['robust_stat'].cpu().numpy().astype('float64')
    rows = sb['train_rows']
    classes = rosters['dom_classes']
    sol = fit_lr_weights_fp64(rows, x64, classes, 'domain', 1e-2)
    y_raw, ce_raw = class_weights(rows, classes, 'domain')
    state_gpu, audit_gpu = b1_linear.fit(
        torch.as_tensor(x64, device='cuda:0', dtype=torch.float64),
        torch.tensor(y_raw, device='cuda:0', dtype=torch.long),
        torch.tensor(ce_raw, device='cuda:0', dtype=torch.float64),
        len(classes), 1e-2,
    )
    assert abs(sol['objective'] - audit_gpu['objective']) < 1e-7
    assert sol['max_gradient'] <= 1e-5


def test_t1_s3_stratified_stage_b_schedule_preserves_batch_mass():
    from eval.proxytracer_ptt_t1_transfer.data import prepare_s3_fr_fold_data
    from eval.proxytracer_ptt_t1_transfer.trainer import _t1_stage_b_schedule
    from eval.proxytracer_stage1.splits import weights as class_weights

    rosters = load_t1_rosters()
    store = AuditedT1Store(rosters)
    _, tr_rows, _, _, _ = prepare_s3_fr_fold_data(store, 'shadowsocks', 0)
    assert len(tr_rows) == 96
    _, ce_raw = class_weights(tr_rows, rosters['dom_classes'], 'domain')
    sched = _t1_stage_b_schedule(tr_rows, 123, 2)
    assert len(sched) == 8  # 2 epochs x 4 reps
    for b in sched:
        assert len(b['indices']) == 24
        batch_mass = sum(ce_raw[i] * b['mass_multiplier'] for i in b['indices'])
        assert batch_mass == pytest.approx(1.0, abs=1e-9)
