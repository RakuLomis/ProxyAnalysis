"""Full V2Plus validation runner: Part I (K=90 ceiling) + Part II (M0->M1->M2->M3 T1 transfer)."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_q5_fr_ablation.data import build_group_donor, load_vless_rosters
from eval.proxytracer_ptt_q5_fr_ablation.scoring import paired_bootstrap_ci, score_predictions
from eval.proxytracer_ptt_t1_transfer.data import (
    build_fewshot_subsets,
    load_t1_rosters,
    materialize_subset_rows,
    prepare_s3_fr_fold_data,
)
from eval.proxytracer_ptt_t1_transfer.run_experiment import (
    _fit_lr_probe_weights,
    _make_pred_meta,
    _score_lr_probe_weights,
)
from eval.proxytracer_ptt_t1_transfer.scoring import regime_of_pair, summarize_by_regime

from . import PROTOCOLS, SEED
from .data import (
    V2PlusT1Store,
    V2PlusVlessRawStore,
    prepare_t1_scratch_train,
    prepare_t1_source_bundle,
    prepare_vless_k90_split_bundle,
    project_t1_target_rows,
    project_vless_k90_eval,
    slice_v2plus_side,
)
from .features_v2plus import fit_v2plus_scaler, transform_v2plus_records
from .trainer import (
    STAGE_A_STEPS,
    V2PlusModelPool,
    extract_v2plus_frozen_embeddings,
    precompute_coft_source_batches,
    predict_v2plus_from_checkpoint,
    run_v2plus_proto_coft,
    run_v2plus_stage_a,
    run_v2plus_target_ft,
)

OUT_ROOT = c.ROOT / 'outputs/proxytracer-ptt-full/v2plus/run-01'
M0_SUMMARY_PATH = c.ROOT / 'outputs/proxytracer-ptt-full/t1-transfer/run-01/summary.json'

ARM_SHORT = {
    'Full-SUP': 'S',
    'Full-PostSSL': 'PT',
    'Full-G': 'G',
    'Full-P': 'P',
    'Hybrid-PG-SupCon': 'PG-SupCon',
    'Post-PT-SupCon': 'PT-SupCon',
}

ALPHA_BY_K = {5: 0.50, 10: 0.60, 30: 0.75}


def _require(ok, message):
    if not bool(ok):
        raise ValueError('V2Plus runner: ' + message)


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')


def _save_pt(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(obj, path)


def _target_ft_hparams(k_budget, *, smoke=False):
    if smoke:
        return dict(warmup_epochs=1, joint_epochs=2, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2e-5, lr_head=1e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=2)
    if k_budget in (0, 90):
        return dict(warmup_epochs=15, joint_epochs=25, lr_warmup=3e-4, wd_warmup=1e-3,
                    lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.01, scratch_epochs=35)
    if k_budget == 5:
        return dict(warmup_epochs=25, joint_epochs=12, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2e-5, lr_head=1e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=30)
    if k_budget == 10:
        return dict(warmup_epochs=25, joint_epochs=16, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=3e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=30)
    if k_budget == 30:
        return dict(warmup_epochs=25, joint_epochs=20, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=35)
    raise ValueError(f'unexpected k_budget: {k_budget}')


def run_part1_single_protocol_ceiling(t1_store, pool, ckpt_dir, *, smoke=False):
    """Part I: K=90 single-protocol ceiling on VLESS (V2Plus) and all 4 protocols (FRPlus_only)."""
    print('[V2+] Part I: Single-protocol K=90 ceiling (VLESS V2Plus + 4-proto FRPlus_only)...', flush=True)
    t0 = perf_counter()
    vless_rosters = load_vless_rosters()
    raw_store = V2PlusVlessRawStore(vless_rosters)
    hp90 = _target_ft_hparams(90, smoke=smoke)
    steps_a = 2 if smoke else STAGE_A_STEPS

    inner_splits = (2,) if smoke else (2, 3, 4)
    vless_splits = list(inner_splits) + [None]
    # Outer gets all 5 arms; Inner gets key S + PT-SupCon + PG-SupCon (plus P/PT on Outer)
    arms_by_split = {
        sp: (('Full-SUP', 'Hybrid-PG-SupCon') if smoke else ('Full-SUP', 'Post-PT-SupCon', 'Hybrid-PG-SupCon'))
        for sp in inner_splits
    }
    arms_by_split[None] = (
        ('Full-SUP', 'Post-PT-SupCon', 'Hybrid-PG-SupCon') if smoke
        else ('Full-SUP', 'Full-PostSSL', 'Post-PT-SupCon', 'Full-P', 'Hybrid-PG-SupCon')
    )

    bundles = {
        sp: prepare_vless_k90_split_bundle(raw_store, sp, include_eval=(sp is not None), device='cuda:0')
        for sp in vless_splits
    }

    # Train all VLESS K=90 Stage A + Stage B models before reading Outer test rep 1
    trained_b = {}  # (sp, arm_short, task_key) -> state_dict
    for sp in vless_splits:
        sp_tag = 'outer' if sp is None else f'i{sp}'
        b = bundles[sp]
        for arm_full in arms_by_split[sp]:
            arm_s = ARM_SHORT[arm_full]
            init_asset = None
            if arm_full != 'Full-SUP':
                pa = ckpt_dir / f'p1_vless_{sp_tag}_{arm_s}_stage_a.pt'
                if pa.exists():
                    init_asset = torch.load(pa, map_location='cpu', weights_only=True)
                else:
                    init_asset = run_v2plus_stage_a(pool, b, 'V2Plus', arm_full, seed=SEED, steps=steps_a)
                    _save_pt(pa, init_asset)
                    print(f'[V2+] Part I VLESS Stage A done: {sp_tag} {arm_s} ({init_asset["seconds"]:.1f}s)', flush=True)
            for task_key in ('DOM', 'URL'):
                classes = b['dom_classes'] if task_key == 'DOM' else b['url_classes']
                label_key = 'domain' if task_key == 'DOM' else 'url'
                pb = ckpt_dir / f'p1_vless_{sp_tag}_{arm_s}_{task_key}.pt'
                if pb.exists():
                    res_b = torch.load(pb, map_location='cpu', weights_only=True)
                else:
                    res_b = run_v2plus_target_ft(
                        pool, b['train_rows'], b['train_post'], b['codec'], b['bn_stats'],
                        classes, label_key, variant='V2Plus', init_asset=init_asset,
                        use_proto_init=(init_asset is not None), seed=SEED,
                        warmup_epochs=hp90['warmup_epochs'],
                        joint_epochs=hp90['joint_epochs'] if init_asset is not None else hp90['scratch_epochs'],
                        lr_warmup=hp90['lr_warmup'], wd_warmup=hp90['wd_warmup'],
                        lr_backbone=hp90['lr_backbone'], lr_head=hp90['lr_head'],
                        wd_joint=hp90['wd_joint'], l2sp_alpha=hp90['l2sp_alpha'],
                    )
                    _save_pt(pb, res_b)
                trained_b[(sp, arm_s, task_key)] = res_b['full_state']

    # Verify Outer rep 1 (test) was never read during VLESS K=90 training!
    vless_pre_seal = raw_store.audit_summary()
    _require(vless_pre_seal['pre_reads_test'] == 0 and vless_pre_seal['pre_reads_val'] == 0,
             f'VLESS K=90 pre leak: {vless_pre_seal}')

    # Seal / project Outer rep 1 eval_post and score Inner & Outer VLESS K=90
    bundles[None]['eval_post'] = project_vless_k90_eval(raw_store, bundles[None], device='cuda:0')
    vless_preds_inner = defaultdict(list)  # (arm_s, task_key) -> list[dict]
    vless_preds_outer = defaultdict(list)
    for sp in vless_splits:
        b = bundles[sp]
        for arm_full in arms_by_split[sp]:
            arm_s = ARM_SHORT[arm_full]
            for task_key in ('DOM', 'URL'):
                classes = b['dom_classes'] if task_key == 'DOM' else b['url_classes']
                preds = predict_v2plus_from_checkpoint(
                    pool, trained_b[(sp, arm_s, task_key)], b['codec'], b['bn_stats'],
                    classes, b['eval_rows'], b['eval_post'], variant='V2Plus',
                )
                if sp is None:
                    vless_preds_outer[(arm_s, task_key)].extend(preds)
                else:
                    vless_preds_inner[(arm_s, task_key)].extend(preds)

    vless_scores = {}
    for split_name, pdict in (('inner', vless_preds_inner), ('outer', vless_preds_outer)):
        vless_scores[split_name] = {}
        for (arm_s, task_key), recs in pdict.items():
            classes = bundles[None]['dom_classes'] if task_key == 'DOM' else bundles[None]['url_classes']
            label_key = 'domain' if task_key == 'DOM' else 'url'
            sc = score_predictions(recs, classes, label_key, include_url_diag=(task_key == 'URL'))
            vless_scores[split_name][f'{arm_s}__{task_key}'] = sc

    # Paired bootstrap on VLESS K=90 Outer & Inner
    vless_boot = {}
    for split_name, pdict in (('inner', vless_preds_inner), ('outer', vless_preds_outer)):
        vless_boot[split_name] = {}
        for task_key in ('DOM', 'URL'):
            classes = bundles[None]['dom_classes'] if task_key == 'DOM' else bundles[None]['url_classes']
            label_key = 'domain' if task_key == 'DOM' else 'url'
            if ('PG-SupCon', task_key) in pdict:
                for base in ('PT-SupCon', 'S', 'PT', 'P'):
                    if (base, task_key) in pdict:
                        vless_boot[split_name][f'{task_key}__PG-SupCon_vs_{base}'] = paired_bootstrap_ci(
                            pdict[('PG-SupCon', task_key)], pdict[(base, task_key)], classes, label_key,
                            n_boot=200 if smoke else 5000,
                        )

    # All-4-Protocols x 4-Folds FRPlus_only (480 visits = exact B1/Stage2 denominator!)
    proto_eval_folds = (1,) if smoke else (1, 2, 3, 4)
    proto_list = ('shadowsocks', 'vless') if smoke else PROTOCOLS
    four_proto_arms = ('Full-SUP', 'Post-PT-SupCon', 'Hybrid-PG-SupCon')
    four_proto_preds = defaultdict(lambda: defaultdict(list))  # proto -> arm_s -> recs
    dom_classes = t1_store.rosters['dom_classes']
    for proto in proto_list:
        all_rows = [r for rep in (1, 2, 3, 4) for r in t1_store.rosters['rows_by_proto'][proto][rep]]
        all_ids = tuple(r['session_id'] for r in all_rows)
        # Note: in single-protocol K=90 diagnostic, each fold holds out test_rep (post only); training reps use source_train
        for test_rep in proto_eval_folds:
            tr_rows = [r for r in all_rows if r['repetition'] != test_rep]
            te_rows = [r for r in all_rows if r['repetition'] == test_rep]
            tr_ids = tuple(r['session_id'] for r in tr_rows)
            te_ids = tuple(r['session_id'] for r in te_rows)
            cap_tr = ReadCapability('Full-P', tr_ids, (), (), models_sealed=False)
            tr_post_v2p = [t1_store.get_v2plus_features(r['session_id'], 'post', cap_tr, 'B', 'train', 'source_train') for r in tr_rows]
            tr_pre_v2p = [t1_store.get_v2plus_features(r['session_id'], 'pre', cap_tr, 'A', 'train', 'source_train') for r in tr_rows]
            v2p_sc = fit_v2plus_scaler(tr_post_v2p)
            tr_post_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(tr_post_v2p, v2p_sc).items()})
            tr_pre_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(tr_pre_v2p, v2p_sc).items()})
            b_4p = dict(
                protocol=proto, train_rows=tr_rows, dom_classes=dom_classes, codec=None, bn_stats=None,
                train_post=tr_post_d, train_pre=tr_pre_d, group_donor=build_group_donor(tr_rows), microbatch=4096,
            )

            ckpts_fold = {}
            for arm_full in four_proto_arms:
                arm_s = ARM_SHORT[arm_full]
                init_a = None
                if arm_full != 'Full-SUP':
                    init_a = run_v2plus_stage_a(
                        pool, b_4p, 'FRPlus_only', arm_full, seed=SEED + test_rep, steps=2 if smoke else 40
                    )
                res_b = run_v2plus_target_ft(
                    pool, tr_rows, tr_post_d, None, None, dom_classes, 'domain',
                    variant='FRPlus_only', init_asset=init_a, use_proto_init=(init_a is not None),
                    seed=SEED + test_rep, warmup_epochs=1 if smoke else 12,
                    joint_epochs=2 if smoke else 30, l2sp_alpha=0.01,
                )
                ckpts_fold[arm_s] = res_b['full_state']

            # Project test fold post only cleanly via test capability (authorized for diagnostic seal)
            cap_te = ReadCapability('Full-SUP', (), (), te_ids, models_sealed=True)
            was_sealed = t1_store.models_sealed
            t1_store.seal_models()
            try:
                te_post_v2p = [t1_store.get_v2plus_features(r['session_id'], 'post', cap_te, 'B', 'test', 'target_test') for r in te_rows]
            finally:
                if not was_sealed:
                    t1_store.unseal_for_test_reset()
            te_post_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(te_post_v2p, v2p_sc).items()})
            for arm_full in four_proto_arms:
                arm_s = ARM_SHORT[arm_full]
                preds = predict_v2plus_from_checkpoint(
                    pool, ckpts_fold[arm_s], None, None, dom_classes, te_rows, te_post_d, variant='FRPlus_only'
                )
                four_proto_preds[proto][arm_s].extend(preds)

    four_proto_scores = {}
    for proto, adict in four_proto_preds.items():
        four_proto_scores[proto] = {
            arm_s: score_predictions(recs, dom_classes, 'domain')
            for arm_s, recs in adict.items()
        }
    return dict(
        seconds=perf_counter() - t0,
        vless_audit=vless_pre_seal,
        vless_k90_scores=vless_scores,
        vless_k90_boot=vless_boot,
        four_proto_frplus_k90=four_proto_scores,
    )


def run_v2plus_suite(*, out_dir=OUT_ROOT, smoke=False):
    started = perf_counter()
    torch.backends.cuda.matmul.allow_tf32 = False
    out_dir = Path(out_dir)
    ckpt_dir = out_dir / 'checkpoints'
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    rosters = load_t1_rosters()
    t1_store = V2PlusT1Store(rosters)
    pool = V2PlusModelPool(out_dir / 'tmp_templates', device='cuda:0')

    # Part I: K=90 single-protocol ceiling
    part1 = run_part1_single_protocol_ceiling(t1_store, pool, ckpt_dir, smoke=smoke)
    # Reset Part II T1 audit cleanly after Part I
    t1_store.reset_audit()

    # =========================================================================
    # PART II: T1 12-PAIR CROSS-PROTOCOL PROGRESSIVE ABLATION (M1 -> M2 -> M3)
    # =========================================================================
    subsets = build_fewshot_subsets(rosters['rows_by_proto'])
    dom_classes = rosters['dom_classes']
    url_classes = rosters['url_classes']

    if smoke:
        active_pairs = [('shadowsocks', 'vless'), ('vless', 'shadowsocks')]
        active_sources = sorted({a for a, _ in active_pairs})
        active_targets = sorted({b for _, b in active_pairs})
        stage_a_steps = 2
        dom_subsets = {5: subsets[5][:1], 30: subsets[30][:1]}
        url_subsets = {30: subsets[30][:1]}
        s3_folds = (0,)
    else:
        active_pairs = [(a, b) for a in PROTOCOLS for b in PROTOCOLS if a != b]
        active_sources = list(PROTOCOLS)
        active_targets = list(PROTOCOLS)
        stage_a_steps = STAGE_A_STEPS
        dom_subsets = {5: subsets[5], 10: subsets[10], 30: subsets[30]}
        url_subsets = {30: subsets[30]}
        s3_folds = (0, 1, 2, 3, 4)

    t2_phase1_start = perf_counter()
    source_bundles = {}
    target_adapt_proj = {}
    for sp in active_sources:
        sb = prepare_t1_source_bundle(t1_store, sp, include_pre=True, device='cuda:0')
        source_bundles[sp] = sb
        for tp in [b for a, b in active_pairs if a == sp]:
            b_adapt_rows = rosters['rows_by_proto'][tp][3] + rosters['rows_by_proto'][tp][4]
            target_adapt_proj[(sp, tp)] = project_t1_target_rows(
                t1_store, tp, b_adapt_rows, sb, role='target_train', split='train', device='cuda:0'
            )

    # 2A. V2Plus Stage A across 5 arms (M1: P, PT, G; M2/M3: PG-SupCon, PT-SupCon)
    stage_a_arms = ('Full-P', 'Full-PostSSL', 'Full-G', 'Hybrid-PG-SupCon', 'Post-PT-SupCon')
    print(f'[V2+] Part II Phase 1A: Stage A ({len(active_sources)} sources x {len(stage_a_arms)} arms)...', flush=True)
    stage_a_assets = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        for arm_full in stage_a_arms:
            arm_s = ARM_SHORT[arm_full]
            pa = ckpt_dir / f't1_stage_a_{sp}_{arm_s}.pt'
            if pa.exists():
                asset = torch.load(pa, map_location='cpu', weights_only=True)
            else:
                asset = run_v2plus_stage_a(pool, sb, 'V2Plus', arm_full, seed=SEED, steps=stage_a_steps)
                _save_pt(pa, asset)
                print(f'[V2+] Part II Stage A done: {sp} {arm_s} ({asset["seconds"]:.1f}s, loss={asset["final_loss"]:.3f})', flush=True)
            stage_a_assets[(sp, arm_s)] = asset

    # 2B. K=0 Source Stage B (DOM & URL) + A-SUP backbone
    print('[V2+] Part II Phase 1B: Source Stage B (K=0)...', flush=True)
    hp0 = _target_ft_hparams(0, smoke=smoke)
    k0_ckpts = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        for task_key in ('DOM', 'URL'):
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'

            p_sup = ckpt_dir / f't1_k0_{sp}_A-SUP_{task_key}.pt'
            if p_sup.exists():
                sup_res = torch.load(p_sup, map_location='cpu', weights_only=True)
            else:
                sup_res = run_v2plus_target_ft(
                    pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                    classes, label_key, variant='V2Plus', init_asset=None, use_proto_init=False,
                    seed=SEED, joint_epochs=hp0['scratch_epochs'], lr_head=hp0['lr_head'], wd_joint=hp0['wd_joint'],
                )
                _save_pt(p_sup, sup_res)
            k0_ckpts[(sp, 'A-SUP', task_key)] = sup_res['full_state']
            if task_key == 'DOM':
                stage_a_assets[(sp, 'A-SUP')] = dict(backbone_state=sup_res['backbone_state'])

            for arm_full in stage_a_arms:
                arm_s = ARM_SHORT[arm_full]
                pb = ckpt_dir / f't1_k0_{sp}_{arm_s}_{task_key}.pt'
                if pb.exists():
                    bres = torch.load(pb, map_location='cpu', weights_only=True)
                else:
                    bres = run_v2plus_target_ft(
                        pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                        classes, label_key, variant='V2Plus', init_asset=stage_a_assets[(sp, arm_s)],
                        use_proto_init=True, seed=SEED,
                        warmup_epochs=hp0['warmup_epochs'], joint_epochs=hp0['joint_epochs'],
                        lr_warmup=hp0['lr_warmup'], wd_warmup=hp0['wd_warmup'],
                        lr_backbone=hp0['lr_backbone'], lr_head=hp0['lr_head'],
                        wd_joint=hp0['wd_joint'], l2sp_alpha=hp0['l2sp_alpha'],
                    )
                    _save_pt(pb, bres)
                k0_ckpts[(sp, arm_s, task_key)] = bres['full_state']

    # 2C. Frozen Embeddings & Linear Probes (Src+Tgt-LP for K in {0, 5, 10, 30})
    all_transfer_arms = ('P', 'PT', 'G', 'PG-SupCon', 'PT-SupCon', 'A-SUP')
    emb_src = {}
    emb_tgt = {}
    lp_probes = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        for arm_s in all_transfer_arms:
            emb_src[(sp, arm_s)] = extract_v2plus_frozen_embeddings(
                pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'],
                sb['train_post'], variant='V2Plus',
            )
            for _, tp in [pair for pair in active_pairs if pair[0] == sp]:
                emb_tgt[(sp, tp, arm_s)] = extract_v2plus_frozen_embeddings(
                    pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'],
                    target_adapt_proj[(sp, tp)]['post'], variant='V2Plus',
                )
        for task_key in ('DOM', 'URL'):
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'
            for _, tp in [pair for pair in active_pairs if pair[0] == sp]:
                for arm_s in all_transfer_arms:
                    lp_probes[('Src+Tgt-LP', task_key, 0, 'k0', sp, tp, arm_s)] = _fit_lr_probe_weights(
                        sb['train_rows'], emb_src[(sp, arm_s)], classes, label_key, 1e-2
                    )

    # 2D. M1 / M2 (Target-only FT) + M3 (Proto-CoFT) across K in {5, 10, 30}
    print(f'[V2+] Part II Phase 1D: M1 / M2 Target-FT & M3 Proto-CoFT ({len(active_pairs)} pairs)...', flush=True)
    m12_arms = ('P', 'PT', 'PG-SupCon', 'PT-SupCon')
    m3_arms = ('PG-SupCon', 'PT-SupCon', 'P', 'A-SUP')
    coft_src_cache = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        m_tmpl = pool.acquire('V2Plus', 5, sb['codec'], sb['bn_stats'], reuse_cached=True)
        coft_src_cache[sp] = precompute_coft_source_batches(
            sb['train_rows'], sb['train_post'], m_tmpl.ptt_backbone, microbatch=sb['microbatch'], device='cuda:0'
        )
    ft_ckpts = {}   # (mode_tag, task_key, k_budget, sid_tag, sp, tp, arm_s) -> full_state

    for sp, tp in active_pairs:
        sb = source_bundles[sp]
        tproj = target_adapt_proj[(sp, tp)]
        task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
        for task_key, k_budget, sub_list in task_configs:
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'
            hp = _target_ft_hparams(k_budget, smoke=smoke)
            alpha_t = ALPHA_BY_K[k_budget]
            for sub_idx, sub in enumerate(sub_list):
                sid_tag = sub['subset_id']
                b_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], tp, sub['selectors'])
                row_indices = [tproj['row_index'][r['session_id']] for r in b_sub_rows]

                # Frozen LP probes
                for arm_s in all_transfer_arms:
                    zb = emb_tgt[(sp, tp, arm_s)][row_indices]
                    za = emb_src[(sp, arm_s)]
                    lp_probes[('Src+Tgt-LP', task_key, k_budget, sid_tag, sp, tp, arm_s)] = _fit_lr_probe_weights(
                        sb['train_rows'] + b_sub_rows, np.concatenate([za, zb], axis=0), classes, label_key, 1e-2
                    )

                if k_budget == 30 and sub_idx > 0:
                    continue

                b_sub_post = None
                # M1 / M2 Target-FT
                for arm_s in m12_arms:
                    p_ft = ckpt_dir / f't1_tft_{task_key}_k{k_budget}_{sid_tag}_{sp}_to_{tp}_{arm_s}.pt'
                    if p_ft.exists():
                        res_ft = torch.load(p_ft, map_location='cpu', weights_only=True)
                    else:
                        if b_sub_post is None:
                            b_sub_post = slice_v2plus_side(tproj['post'], row_indices, device='cuda:0')
                        res_ft = run_v2plus_target_ft(
                            pool, b_sub_rows, b_sub_post, sb['codec'], sb['bn_stats'],
                            classes, label_key, variant='V2Plus', init_asset=stage_a_assets[(sp, arm_s)],
                            use_proto_init=True, seed=SEED + 100 * sub_idx + k_budget,
                            warmup_epochs=hp['warmup_epochs'], joint_epochs=hp['joint_epochs'],
                            lr_warmup=hp['lr_warmup'], wd_warmup=hp['wd_warmup'],
                            lr_backbone=hp['lr_backbone'], lr_head=hp['lr_head'],
                            wd_joint=hp['wd_joint'], l2sp_alpha=hp['l2sp_alpha'],
                        )
                        _save_pt(p_ft, res_ft)
                    ft_ckpts[('Target-FT', task_key, k_budget, sid_tag, sp, tp, arm_s)] = res_ft['full_state']

                # M3 Proto-CoFT
                for arm_s in m3_arms:
                    p_co = ckpt_dir / f't1_coft_{task_key}_k{k_budget}_{sid_tag}_{sp}_to_{tp}_{arm_s}.pt'
                    if p_co.exists():
                        res_co = torch.load(p_co, map_location='cpu', weights_only=True)
                    else:
                        if b_sub_post is None:
                            b_sub_post = slice_v2plus_side(tproj['post'], row_indices, device='cuda:0')
                        res_co = run_v2plus_proto_coft(
                            pool, sb['train_rows'], sb['train_post'], b_sub_rows, b_sub_post,
                            sb['codec'], sb['bn_stats'], classes, label_key, variant='V2Plus',
                            init_asset=stage_a_assets[(sp, arm_s)], alpha_target=alpha_t,
                            seed=SEED + 200 * sub_idx + k_budget,
                            warmup_steps=1 if smoke else 20,
                            joint_steps=2 if smoke else 8,
                            lr_backbone=(3.5e-5 if k_budget <= 10 else 5e-5),
                            lr_head=hp['lr_head'], l2sp_alpha=0.05,
                            cached_src_batches=coft_src_cache[sp],
                        )
                        _save_pt(p_co, res_co)
                    ft_ckpts[('Proto-CoFT', task_key, k_budget, sid_tag, sp, tp, arm_s)] = res_co['full_state']

    # 2E. V2Plus Target-Only Scratch (B-SUP)
    print('[V2+] Part II Phase 1E: V2Plus B-SUP target scratch...', flush=True)
    scratch_bundles = {}
    scratch_ckpts = {}
    for tp in active_targets:
        task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
        for task_key, k_budget, sub_list in task_configs:
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'
            hp = _target_ft_hparams(k_budget, smoke=smoke)
            for sub_idx, sub in enumerate(sub_list):
                if k_budget == 30 and sub_idx > 0:
                    continue
                sid_tag = sub['subset_id']
                b_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], tp, sub['selectors'])
                sc_key = (tp, k_budget, sid_tag)
                if sc_key not in scratch_bundles:
                    scratch_bundles[sc_key] = prepare_t1_scratch_train(t1_store, tp, b_sub_rows, device='cuda:0')
                tsb = scratch_bundles[sc_key]
                p_sc = ckpt_dir / f't1_scratch_{task_key}_k{k_budget}_{sid_tag}_{tp}.pt'
                if p_sc.exists():
                    res_sc = torch.load(p_sc, map_location='cpu', weights_only=True)
                else:
                    res_sc = run_v2plus_target_ft(
                        pool, tsb['train_rows'], tsb['train_post'], tsb['codec'], tsb['bn_stats'],
                        classes, label_key, variant='V2Plus', init_asset=None, use_proto_init=False,
                        seed=SEED + 500 + 100 * sub_idx + k_budget,
                        joint_epochs=hp['scratch_epochs'], lr_head=hp['lr_head'], wd_joint=hp['wd_joint'],
                    )
                    _save_pt(p_sc, res_sc)
                scratch_ckpts[(tp, task_key, k_budget, sid_tag)] = res_sc['full_state']

    # 2F. T1-S3 Unseen-URL + Cross-Protocol Zero-Shot on FRPlus_only (5 folds x 12 pairs)
    print('[V2+] Part II Phase 1F: T1-S3 FRPlus_only training...', flush=True)
    s3_assets = {}
    s3_meta = {}
    for fold in s3_folds:
        for proto in (active_sources if len(active_sources) == 4 else list(set(active_sources) | set(active_targets))):
            _, tr_rows, te_rows, tr_ids, te_ids = prepare_s3_fr_fold_data(t1_store, proto, fold, device='cuda:0')
            s3_meta[(fold, proto)] = (tr_rows, te_rows, tr_ids, te_ids)
        for sp in active_sources:
            tr_rows, _, tr_ids, _ = s3_meta[(fold, sp)]
            cap_p = ReadCapability('Full-P', tr_ids, (), (), models_sealed=False)
            v2p_post = [t1_store.get_v2plus_features(r['session_id'], 'post', cap_p, 'B', 'train', 'source_train') for r in tr_rows]
            v2p_pre = [t1_store.get_v2plus_features(r['session_id'], 'pre', cap_p, 'A', 'train', 'source_train') for r in tr_rows]
            v2p_sc = fit_v2plus_scaler(v2p_post)
            tr_post_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(v2p_post, v2p_sc).items()})
            tr_pre_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(v2p_pre, v2p_sc).items()})
            s3_b = dict(
                protocol=sp, train_rows=tr_rows, dom_classes=dom_classes, codec=None, bn_stats=None,
                train_post=tr_post_d, train_pre=tr_pre_d, group_donor=build_group_donor(tr_rows), microbatch=4096,
            )
            for arm_full in ('Full-P', 'Full-PostSSL', 'Hybrid-PG-SupCon', 'Post-PT-SupCon'):
                arm_s = ARM_SHORT[arm_full]
                sa = run_v2plus_stage_a(pool, s3_b, 'FRPlus_only', arm_full, seed=SEED + fold, steps=2 if smoke else 40)
                sb_r = run_v2plus_target_ft(
                    pool, tr_rows, tr_post_d, None, None, dom_classes, 'domain',
                    variant='FRPlus_only', init_asset=sa, use_proto_init=True, seed=SEED + fold,
                    warmup_epochs=1 if smoke else 10, joint_epochs=2 if smoke else 30, l2sp_alpha=0.01,
                )
                s3_assets[(fold, sp, arm_s)] = (v2p_sc, sb_r['full_state'])
            sup_r = run_v2plus_target_ft(
                pool, tr_rows, tr_post_d, None, None, dom_classes, 'domain',
                variant='FRPlus_only', init_asset=None, use_proto_init=False, seed=SEED + fold,
                joint_epochs=2 if smoke else 40,
            )
            s3_assets[(fold, sp, 'A-SUP')] = (v2p_sc, sup_r['full_state'])

    # GLOBAL SEAL CHECK BEFORE PART II TARGET_TEST READS
    pre_seal_audit = t1_store.audit_summary()
    _require(pre_seal_audit['target_test_post_reads'] == 0,
             f'Part II violated test seal barrier: {pre_seal_audit["target_test_post_reads"]}')
    _require(pre_seal_audit['target_pre_reads'] == 0,
             f'Part II violated target pre=0: {pre_seal_audit["target_pre_reads"]}')
    t1_store.seal_models()
    print(f'[V2+] Part II Phase 2: Sealed! Evaluating rep2 held-out test_post ({perf_counter()-started:.1f}s)...', flush=True)

    # Project held-out rep 2 test_post
    target_test_proj = {}
    for sp, tp in active_pairs:
        target_test_proj[(sp, tp)] = project_t1_target_rows(
            t1_store, tp, rosters['rows_by_proto'][tp][2], source_bundles[sp],
            role='target_test', split='test', device='cuda:0',
        )
    scratch_test_proj = {}
    for (tp, k_budget, sid_tag), tsb in scratch_bundles.items():
        scratch_test_proj[(tp, k_budget, sid_tag)] = project_t1_target_rows(
            t1_store, tp, rosters['rows_by_proto'][tp][2], tsb,
            role='target_test', split='test', device='cuda:0',
        )

    collected = defaultdict(lambda: defaultdict(list))
    for sp, tp in active_pairs:
        sb = source_bundles[sp]
        t_proj = target_test_proj[(sp, tp)]
        t_rows, t_post = t_proj['rows'], t_proj['post']

        test_embs = {
            arm_s: extract_v2plus_frozen_embeddings(
                pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'], t_post, variant='V2Plus'
            )
            for arm_s in all_transfer_arms
        }

        for task_key in ('DOM', 'URL'):
            classes = dom_classes if task_key == 'DOM' else url_classes
            for arm_s in all_transfer_arms:
                preds_k0 = predict_v2plus_from_checkpoint(
                    pool, k0_ckpts[(sp, arm_s, task_key)], sb['codec'], sb['bn_stats'],
                    classes, t_rows, t_post, variant='V2Plus',
                )
                collected[('Target-FT', task_key, 0)][arm_s].extend(_make_pred_meta(preds_k0, sp, tp, 'k0', 0))
                collected[('Proto-CoFT', task_key, 0)][arm_s].extend(_make_pred_meta(preds_k0, sp, tp, 'k0', 0))
                w_lp = lp_probes[('Src+Tgt-LP', task_key, 0, 'k0', sp, tp, arm_s)]
                preds_lp = _score_lr_probe_weights(w_lp, t_rows, test_embs[arm_s])
                collected[('Src+Tgt-LP', task_key, 0)][arm_s].extend(_make_pred_meta(preds_lp, sp, tp, 'k0', 0))

        task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
        for task_key, k_budget, sub_list in task_configs:
            classes = dom_classes if task_key == 'DOM' else url_classes
            for sub_idx, sub in enumerate(sub_list):
                sid_tag = sub['subset_id']
                for arm_s in all_transfer_arms:
                    w_lp = lp_probes[('Src+Tgt-LP', task_key, k_budget, sid_tag, sp, tp, arm_s)]
                    preds_lp = _score_lr_probe_weights(w_lp, t_rows, test_embs[arm_s])
                    collected[('Src+Tgt-LP', task_key, k_budget)][arm_s].extend(
                        _make_pred_meta(preds_lp, sp, tp, sid_tag, k_budget)
                    )
                if k_budget == 30 and sub_idx > 0:
                    continue
                for arm_s in m12_arms:
                    preds_tft = predict_v2plus_from_checkpoint(
                        pool, ft_ckpts[('Target-FT', task_key, k_budget, sid_tag, sp, tp, arm_s)],
                        sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant='V2Plus',
                    )
                    collected[('Target-FT', task_key, k_budget)][arm_s].extend(
                        _make_pred_meta(preds_tft, sp, tp, sid_tag, k_budget)
                    )
                for arm_s in m3_arms:
                    preds_co = predict_v2plus_from_checkpoint(
                        pool, ft_ckpts[('Proto-CoFT', task_key, k_budget, sid_tag, sp, tp, arm_s)],
                        sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant='V2Plus',
                    )
                    collected[('Proto-CoFT', task_key, k_budget)][arm_s].extend(
                        _make_pred_meta(preds_co, sp, tp, sid_tag, k_budget)
                    )

    for (tp, task_key, k_budget, sid_tag), ckpt in scratch_ckpts.items():
        classes = dom_classes if task_key == 'DOM' else url_classes
        tsb = scratch_bundles[(tp, k_budget, sid_tag)]
        t_proj = scratch_test_proj[(tp, k_budget, sid_tag)]
        preds_sc = predict_v2plus_from_checkpoint(
            pool, ckpt, tsb['codec'], tsb['bn_stats'], classes, t_proj['rows'], t_proj['post'], variant='V2Plus'
        )
        for mode_tag in ('Target-FT', 'Proto-CoFT'):
            collected[(mode_tag, task_key, k_budget)]['B-SUP'].extend(
                _make_pred_meta(preds_sc, '', tp, sid_tag, k_budget)
            )

    # Evaluate T1-S3 FRPlus_only
    s3_collected = defaultdict(list)
    for fold in s3_folds:
        te_v2p_by_tp = {}
        for tp in active_targets:
            _, te_rows, _, te_ids = s3_meta[(fold, tp)]
            cap_te = ReadCapability('Full-SUP', (), (), te_ids, models_sealed=t1_store.models_sealed)
            v2p_te = [t1_store.get_v2plus_features(r['session_id'], 'post', cap_te, 'B', 'test', 'target_test') for r in te_rows]
            te_v2p_by_tp[tp] = (te_rows, v2p_te)
        for sp, tp in active_pairs:
            te_rows, v2p_te = te_v2p_by_tp[tp]
            v2p_sc, _ = s3_assets[(fold, sp, 'PG-SupCon')]
            te_post_d = dict(ptt=None, v2plus={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_v2plus_records(v2p_te, v2p_sc).items()})
            for arm_s in ('P', 'PT', 'PG-SupCon', 'PT-SupCon', 'A-SUP'):
                _, ckpt = s3_assets[(fold, sp, arm_s)]
                preds = predict_v2plus_from_checkpoint(pool, ckpt, None, None, dom_classes, te_rows, te_post_d, variant='FRPlus_only')
                s3_collected[arm_s].extend(_make_pred_meta(preds, sp, tp, f's3_f{fold}', 0))

    final_audit = t1_store.audit_summary()
    _require(final_audit['target_pre_reads'] == 0, 'FINAL AUDIT FAILURE: target_pre_reads != 0')

    # Summarize scores + bootstrap comparisons (including PG-SupCon vs PT-SupCon, PG-SupCon vs A-SUP, P vs PT)
    n_boot = 200 if smoke else 5000
    summarized = {}
    pairwise_tables = {}
    for (mode_tag, task_key, k_budget), arm_dict in sorted(collected.items()):
        classes = dom_classes if task_key == 'DOM' else url_classes
        label_key = 'domain' if task_key == 'DOM' else 'url'
        key_str = f'{mode_tag}__{task_key}__k{k_budget}'
        base_sum = summarize_by_regime(arm_dict, classes, label_key, include_url_diag=(task_key == 'URL'), n_boot=n_boot)
        # Add PG-SupCon paired bootstrap contrasts explicitly
        from eval.proxytracer_ptt_t1_transfer.scoring import paired_bootstrap_t1, _match_to_regime_pairs
        pg_boot = {}
        regimes_fn = {
            'all_12': lambda r: True,
            'intra_tls_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'intra_tls',
            'cross_transport_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) != 'intra_tls',
        }
        active_p = sorted({(r['source_protocol'], r['target_protocol']) for recs in arm_dict.values() for r in recs if r.get('source_protocol', '')})
        if 'PG-SupCon' in arm_dict and arm_dict['PG-SupCon']:
            for rname, pfn in regimes_fn.items():
                pg_recs = _match_to_regime_pairs(arm_dict['PG-SupCon'], pfn, active_p)
                pg_boot[rname] = {}
                for comp in ('PT-SupCon', 'P', 'PT', 'A-SUP', 'B-SUP'):
                    if comp in arm_dict and arm_dict[comp]:
                        c_recs = _match_to_regime_pairs(arm_dict[comp], pfn, active_p)
                        if len(c_recs) == len(pg_recs) and pg_recs:
                            pg_boot[rname][f'PG-SupCon_vs_{comp}'] = paired_bootstrap_ci_t1_safe(
                                pg_recs, c_recs, classes, label_key, n_boot=n_boot
                            )
        base_sum['pg_supcon_bootstrap'] = pg_boot
        summarized[key_str] = base_sum

        pmap = {}
        for sp, tp in active_pairs:
            p_key = f'{sp}->{tp}'
            pmap[p_key] = {}
            for arm_name, recs in arm_dict.items():
                sub = [r for r in recs if (r['source_protocol'] == sp and r['target_protocol'] == tp) or (r['source_protocol'] == '' and r['target_protocol'] == tp)]
                if sub:
                    sc = score_predictions(sub, classes, label_key, include_url_diag=(task_key == 'URL'))
                    pmap[p_key][arm_name] = dict(
                        macro_f1=sc['macro_f1'], accuracy=sc['accuracy'], ce=sc['ce'],
                        top3_accuracy=sc.get('top3_accuracy'),
                    )
        pairwise_tables[key_str] = pmap

    s3_summary = summarize_by_regime(s3_collected, dom_classes, 'domain', n_boot=n_boot)
    s3_pg_boot = {}
    if 'PG-SupCon' in s3_collected and s3_collected['PG-SupCon']:
        for rname, pfn in {
            'all_12': lambda r: True,
            'intra_tls_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'intra_tls',
            'cross_transport_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) != 'intra_tls',
        }.items():
            pg_r = [r for r in s3_collected['PG-SupCon'] if pfn(r)]
            s3_pg_boot[rname] = {}
            for comp in ('PT-SupCon', 'P', 'PT', 'A-SUP'):
                c_r = [r for r in s3_collected[comp] if pfn(r)]
                if len(c_r) == len(pg_r) and pg_r:
                    s3_pg_boot[rname][f'PG-SupCon_vs_{comp}'] = paired_bootstrap_ci_t1_safe(
                        pg_r, c_r, dom_classes, 'domain', n_boot=n_boot
                    )
    s3_summary['pg_supcon_bootstrap'] = s3_pg_boot

    peak_vram_mb = torch.cuda.max_memory_allocated() / (1024 ** 2)
    total_sec = perf_counter() - started
    out_payload = dict(
        experiment='ProxyTracer-V2Plus-Three-Improvements',
        smoke=smoke,
        seed=SEED,
        total_seconds=total_sec,
        part1_seconds=part1['seconds'],
        part2_seconds=total_sec - part1['seconds'],
        peak_vram_mb=peak_vram_mb,
        active_pairs=[f'{a}->{b}' for a, b in active_pairs],
        part1_single_protocol=part1,
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        summarized=summarized,
        pairwise_tables=pairwise_tables,
        s3_unseen_url_frplus=s3_summary,
    )
    _write_json(out_dir / 'summary.json', out_payload)
    _write_json(out_dir / 'audit.json', dict(part1_vless=part1['vless_audit'], pre_seal=pre_seal_audit, final=final_audit))
    print(f'[V2+] Completed smoke={smoke} in {total_sec:.1f}s (Part1={part1["seconds"]:.1f}s) | peak_vram={peak_vram_mb:.1f} MiB | target_pre_reads={final_audit["target_pre_reads"]}', flush=True)
    return out_payload


def paired_bootstrap_ci_t1_safe(recs_a, recs_b, classes, label_key, n_boot=5000):
    from eval.proxytracer_ptt_t1_transfer.scoring import paired_bootstrap_t1
    return paired_bootstrap_t1(recs_a, recs_b, classes, label_key, n_boot=n_boot)


def main():
    parser = argparse.ArgumentParser(description='Run V2Plus three-improvements validation suite.')
    parser.add_argument('--smoke', action='store_true', help='Run fast 2-pair verification smoke test.')
    parser.add_argument('--out-dir', type=Path, default=None)
    args = parser.parse_args()
    default_out = (c.ROOT / 'outputs/proxytracer-ptt-full/v2plus/smoke-01') if args.smoke else OUT_ROOT
    run_v2plus_suite(out_dir=args.out_dir or default_out, smoke=args.smoke)


if __name__ == '__main__':
    main()
