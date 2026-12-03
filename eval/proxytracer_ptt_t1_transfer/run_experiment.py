"""Full T1 Cross-Protocol Transfer runner: Phase 1 (sealed-free training) -> Seal -> Phase 2 (test eval)."""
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
from eval.proxytracer_ptt_q5_fr_ablation.features_fr import (
    fit_fr_scaler,
    fit_robust_stat_scaler,
    transform_fr_records,
    transform_robust_stat,
)
from eval.proxytracer_ptt_q5_fr_ablation.data import build_group_donor
from eval.proxytracer_stage1 import splits

from . import PROTOCOLS, SEED
from .data import (
    AuditedT1Store,
    build_fewshot_subsets,
    load_t1_rosters,
    materialize_subset_rows,
    prepare_s3_fr_fold_data,
    prepare_source_bundle,
    prepare_target_scratch_train,
    project_target_rows,
    slice_projected_side,
)
from .scoring import regime_of_pair, summarize_by_regime
from .trainer import (
    STAGE_A_STEPS,
    TemplateModelPool,
    extract_frozen_embeddings,
    fit_lr_weights_fp64,
    predict_from_checkpoint,
    run_source_stage_a,
    run_t1_stage_b,
    select_lr_lambda_cv,
)

OUT_ROOT = c.ROOT / 'outputs/proxytracer-ptt-full/t1-transfer/run-01'
ARM_ALIAS = {
    'Full-P': 'P',
    'Full-PostSSL': 'PT',
    'Full-G': 'G',
}


def _require(ok, message):
    if not bool(ok):
        raise ValueError('T1 runner: ' + message)


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')


def _save_pt(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(obj, path)


def _fold_assignments_for_robust_lr(rows, task_key, k_budget):
    """Deterministic stratified internal CV fold assignment within allowed train_rows (never test)."""
    if k_budget == 0:
        # 2-fold by repetition (rep 3 vs rep 4)
        return [r['repetition'] for r in rows]
    if task_key == 'DOM' and k_budget in (10, 30):
        # 2-fold alternating within each domain sorted by content_id, repetition
        by_dom = defaultdict(list)
        for i, r in enumerate(rows):
            by_dom[r['domain']].append((r['content_id'], r['repetition'], i))
        folds = [0] * len(rows)
        for dom, items in by_dom.items():
            items.sort()
            for pos, (_, _, orig_idx) in enumerate(items):
                folds[orig_idx] = pos % 2
        return folds
    # K=5 DOM5 or K=30 URL30 (1-shot/class) cannot split within class -> single fold triggers fixed lam=1e-1
    return [0] * len(rows)


def _fit_lr_probe_weights(train_rows, train_x64, classes, label_key, lam):
    """Fit exact FP64 multinomial LR probe in Phase 1 (zero test access) and return CPU weight/bias."""
    return fit_lr_weights_fp64(train_rows, train_x64, classes, label_key, lam)


def _score_lr_probe_weights(state_cpu, eval_rows, eval_x64):
    device = torch.device('cuda:0')
    w = state_cpu['weight'].to(device=device, dtype=torch.float64)
    b = state_cpu['bias'].to(device=device, dtype=torch.float64)
    z_ev = torch.as_tensor(eval_x64, device=device, dtype=torch.float64)
    logits = (z_ev @ w.T + b).cpu()
    probs = logits.softmax(dim=-1)
    return [
        dict(
            session_id=r['session_id'],
            content_id=r['content_id'],
            repetition=r['repetition'],
            domain=r['domain'],
            url=r['url'],
            logits=lg,
            probabilities=pr,
        )
        for r, lg, pr in zip(eval_rows, logits.tolist(), probs.tolist())
    ]


def _make_pred_meta(preds, source_proto, target_proto, subset_id, k_budget):
    return [
        dict(
            **p,
            source_protocol=source_proto,
            target_protocol=target_proto,
            subset_id=subset_id,
            k_budget=k_budget,
            regime=regime_of_pair(source_proto, target_proto) if source_proto else 'target_only',
        )
        for p in preds
    ]


def _stage_b_budget_hparams(k_budget, *, smoke=False):
    if smoke:
        return dict(warmup_epochs=1, joint_epochs=2, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2e-5, lr_head=1e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=2)
    if k_budget == 0:
        return dict(warmup_epochs=15, joint_epochs=35, lr_warmup=3e-4, wd_warmup=1e-3,
                    lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.01, scratch_epochs=45)
    if k_budget == 5:
        return dict(warmup_epochs=25, joint_epochs=15, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2e-5, lr_head=1e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=35)
    if k_budget == 10:
        return dict(warmup_epochs=25, joint_epochs=20, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=3e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=35)
    if k_budget == 30:
        return dict(warmup_epochs=25, joint_epochs=25, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.05, scratch_epochs=45)
    raise ValueError(f'unexpected k_budget: {k_budget}')


def run_t1_suite(*, out_dir=OUT_ROOT, smoke=False):
    started = perf_counter()
    torch.backends.cuda.matmul.allow_tf32 = False
    out_dir = Path(out_dir)
    ckpt_dir = out_dir / 'checkpoints'
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    rosters = load_t1_rosters()
    store = AuditedT1Store(rosters)
    subsets = build_fewshot_subsets(rosters['rows_by_proto'])
    dom_classes = rosters['dom_classes']
    url_classes = rosters['url_classes']

    pool = TemplateModelPool(out_dir / 'tmp_templates', device='cuda:0')

    if smoke:
        active_pairs = [('shadowsocks', 'vless'), ('vless', 'shadowsocks')]
        active_sources = sorted({a for a, _ in active_pairs})
        active_targets = sorted({b for _, b in active_pairs})
        variants = ('V2_ptt_fr', 'V0_fr')
        stage_a_steps = 2
        dom_subsets = {5: subsets[5][:1], 30: subsets[30][:1]}
        url_subsets = {30: subsets[30][:1]}
        s3_folds = (0,)
    else:
        active_pairs = [(a, b) for a in PROTOCOLS for b in PROTOCOLS if a != b]
        active_sources = list(PROTOCOLS)
        active_targets = list(PROTOCOLS)
        variants = ('V2_ptt_fr', 'V0_fr')
        stage_a_steps = STAGE_A_STEPS
        dom_subsets = {5: subsets[5], 10: subsets[10], 30: subsets[30]}
        url_subsets = {30: subsets[30]}
        s3_folds = (0, 1, 2, 3, 4)

    # =========================================================================
    # PHASE 1: SEALED-FREE TRAINING & CHECKPOINTING (ZERO target_test reads!)
    # =========================================================================
    timings = []
    source_bundles = {}
    target_adapt_proj = {}  # (source_proto, target_proto) -> projected B reps{3,4} post
    for sp in active_sources:
        sb = prepare_source_bundle(store, sp, include_pre=True, device='cuda:0')
        source_bundles[sp] = sb
        for tp in [b for a, b in active_pairs if a == sp]:
            b_adapt_rows = rosters['rows_by_proto'][tp][3] + rosters['rows_by_proto'][tp][4]
            target_adapt_proj[(sp, tp)] = project_target_rows(
                store, tp, b_adapt_rows, sb, role='target_train', split='train', device='cuda:0'
            )

    # 1A. Stage A pretraining (4 sources x 3 arms x 2 variants)
    print(f'[T1] Phase 1A: Stage A ({len(variants)} variants x {len(active_sources)} sources x 3 arms)...', flush=True)
    stage_a_assets = {}  # (variant, sp, arm_short) -> asset
    for variant in variants:
        for sp in active_sources:
            sb = source_bundles[sp]
            for arm_full, arm_short in ARM_ALIAS.items():
                p = ckpt_dir / f'stage_a_{variant}_{sp}_{arm_short}.pt'
                if p.exists():
                    asset = torch.load(p, map_location='cpu', weights_only=True)
                else:
                    asset = run_source_stage_a(pool, sb, variant, arm_full, seed=SEED, steps=stage_a_steps)
                    _save_pt(p, asset)
                    print(f'[T1] Phase 1A done: {variant} {sp} {arm_short} ({asset["seconds"]:.1f}s, loss={asset["final_loss"]:.3f})', flush=True)
                    timings.append(dict(phase='stage_a', variant=variant, source=sp, arm=arm_short,
                                        seconds=asset['seconds'], first_loss=asset['first_loss'],
                                        final_loss=asset['final_loss']))
                stage_a_assets[(variant, sp, arm_short)] = asset

    # 1B. Source Stage B (K=0 on A_post) for DOM & URL + A-SUP backbone checkpoint
    print(f'[T1] Phase 1B: Source Stage B K=0 ({len(variants)} variants x {len(active_sources)} sources)...', flush=True)
    k0_checkpoints = {}  # (variant, sp, arm_short, task_key) -> state_dict
    hp_k0 = _stage_b_budget_hparams(0, smoke=smoke)
    for variant in variants:
        for sp in active_sources:
            sb = source_bundles[sp]
            for task_key in ('DOM', 'URL'):
                classes = dom_classes if task_key == 'DOM' else url_classes
                label_key = 'domain' if task_key == 'DOM' else 'url'

                # A-SUP on source A
                p_sup = ckpt_dir / f'k0_{variant}_{sp}_A-SUP_{task_key}.pt'
                if p_sup.exists():
                    sup_res = torch.load(p_sup, map_location='cpu', weights_only=True)
                else:
                    sup_res = run_t1_stage_b(
                        pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                        classes, label_key, variant=variant, init_asset=None, seed=SEED,
                        joint_epochs=hp_k0['scratch_epochs'], lr_head=hp_k0['lr_head'], wd_joint=hp_k0['wd_joint'],
                    )
                    _save_pt(p_sup, sup_res)
                    timings.append(dict(phase='k0_sup', variant=variant, source=sp, arm='A-SUP',
                                        task=task_key, seconds=sup_res['seconds']))
                k0_checkpoints[(variant, sp, 'A-SUP', task_key)] = sup_res['full_state']
                if task_key == 'DOM':
                    # Store DOM5 A-SUP backbone for downstream K>0 cross-protocol transfer comparison
                    stage_a_assets[(variant, sp, 'A-SUP')] = dict(backbone_state=sup_res['backbone_state'])

                # P, PT, G Stage B on source A
                for arm_short in ('P', 'PT', 'G'):
                    p_b = ckpt_dir / f'k0_{variant}_{sp}_{arm_short}_{task_key}.pt'
                    if p_b.exists():
                        b_res = torch.load(p_b, map_location='cpu', weights_only=True)
                    else:
                        b_res = run_t1_stage_b(
                            pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                            classes, label_key, variant=variant,
                            init_asset=stage_a_assets[(variant, sp, arm_short)], seed=SEED,
                            warmup_epochs=hp_k0['warmup_epochs'], joint_epochs=hp_k0['joint_epochs'],
                            lr_warmup=hp_k0['lr_warmup'], wd_warmup=hp_k0['wd_warmup'],
                            lr_backbone=hp_k0['lr_backbone'], lr_head=hp_k0['lr_head'],
                            wd_joint=hp_k0['wd_joint'], l2sp_alpha=hp_k0['l2sp_alpha'],
                        )
                        _save_pt(p_b, b_res)
                        timings.append(dict(phase='k0_ft', variant=variant, source=sp, arm=arm_short,
                                            task=task_key, seconds=b_res['seconds']))
                    k0_checkpoints[(variant, sp, arm_short, task_key)] = b_res['full_state']

    # 1C. Precompute frozen Phase-1 embeddings & Linear Probes (Target-LP & Source+Target-LP)
    emb_source_train = {}  # (variant, sp, arm_short) -> np.ndarray(60, D)
    emb_target_adapt = {}  # (variant, sp, tp, arm_short) -> np.ndarray(60, D)
    lp_probes = {}         # (variant, mode, task_key, k_budget, subset_id, sp, tp, arm_short) -> weights
    for variant in variants:
        for sp in active_sources:
            sb = source_bundles[sp]
            for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                asset = stage_a_assets[(variant, sp, arm_short)]
                emb_source_train[(variant, sp, arm_short)] = extract_frozen_embeddings(
                    pool, asset['backbone_state'], sb['codec'], sb['bn_stats'], sb['train_post'], variant=variant
                )
                for _, tp in [pair for pair in active_pairs if pair[0] == sp]:
                    tproj = target_adapt_proj[(sp, tp)]
                    emb_target_adapt[(variant, sp, tp, arm_short)] = extract_frozen_embeddings(
                        pool, asset['backbone_state'], sb['codec'], sb['bn_stats'], tproj['post'], variant=variant
                    )

        # Fit K=0 Source+Target-LP (Source A only, on both DOM5 and URL30)
        for task_key in ('DOM', 'URL'):
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'
            for sp, tp in active_pairs:
                sb = source_bundles[sp]
                for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                    z_a = emb_source_train[(variant, sp, arm_short)]
                    lp_probes[(variant, 'Src+Tgt-LP', task_key, 0, 'k0', sp, tp, arm_short)] = _fit_lr_probe_weights(
                        sb['train_rows'], z_a, classes, label_key, 1e-2
                    )

    # 1D. Few-shot FT (DOM5: K=5,10,30; URL30: K=30 subset 0) + LP probes across all subsets
    print(f'[T1] Phase 1D: Few-shot FT + LP ({len(active_pairs)} pairs)...', flush=True)
    ft_checkpoints = {}  # (variant, task_key, k_budget, subset_id, sp, tp, arm_short) -> state_dict
    for variant in variants:
        for sp, tp in active_pairs:
            sb = source_bundles[sp]
            tproj = target_adapt_proj[(sp, tp)]
            task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
            for task_key, k_budget, sub_list in task_configs:
                classes = dom_classes if task_key == 'DOM' else url_classes
                label_key = 'domain' if task_key == 'DOM' else 'url'
                hp = _stage_b_budget_hparams(k_budget, smoke=smoke)
                for sub_idx, sub in enumerate(sub_list):
                    sid_tag = sub['subset_id']
                    b_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], tp, sub['selectors'])
                    row_indices = [tproj['row_index'][r['session_id']] for r in b_sub_rows]
                    b_sub_post = None

                    # LP probes for all subsets (including rep4 for K=30)
                    for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                        z_b = emb_target_adapt[(variant, sp, tp, arm_short)][row_indices]
                        z_a = emb_source_train[(variant, sp, arm_short)]
                        lp_probes[(variant, 'Target-LP', task_key, k_budget, sid_tag, sp, tp, arm_short)] = _fit_lr_probe_weights(
                            b_sub_rows, z_b, classes, label_key, 1e-1
                        )
                        lp_probes[(variant, 'Src+Tgt-LP', task_key, k_budget, sid_tag, sp, tp, arm_short)] = _fit_lr_probe_weights(
                            sb['train_rows'] + b_sub_rows, np.concatenate([z_a, z_b], axis=0), classes, label_key, 1e-2
                        )

                    # Full FT checkpoints (all subsets for K=5,10; primary rep3 subset for K=30)
                    if k_budget == 30 and sub_idx > 0:
                        continue
                    for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                        p_ft = ckpt_dir / f'ft_{variant}_{task_key}_k{k_budget}_{sid_tag}_{sp}_to_{tp}_{arm_short}.pt'
                        if p_ft.exists():
                            res_ft = torch.load(p_ft, map_location='cpu', weights_only=True)
                        else:
                            if b_sub_post is None:
                                b_sub_post = slice_projected_side(tproj['post'], row_indices, device='cuda:0')
                            res_ft = run_t1_stage_b(
                                pool, b_sub_rows, b_sub_post, sb['codec'], sb['bn_stats'],
                                classes, label_key, variant=variant,
                                init_asset=stage_a_assets[(variant, sp, arm_short)],
                                seed=SEED + 100 * sub_idx + k_budget,
                                warmup_epochs=hp['warmup_epochs'], joint_epochs=hp['joint_epochs'],
                                lr_warmup=hp['lr_warmup'], wd_warmup=hp['wd_warmup'],
                                lr_backbone=hp['lr_backbone'], lr_head=hp['lr_head'],
                                wd_joint=hp['wd_joint'], l2sp_alpha=hp['l2sp_alpha'],
                            )
                            _save_pt(p_ft, res_ft)
                            timings.append(dict(phase='fewshot_ft', variant=variant, task=task_key,
                                                k=k_budget, subset=sid_tag, source=sp, target=tp,
                                                arm=arm_short, seconds=res_ft['seconds']))
                        ft_checkpoints[(variant, task_key, k_budget, sid_tag, sp, tp, arm_short)] = res_ft['full_state']

    # 1E. Target-only Neural Scratch (B-SUP) for K in {5,10,30}
    scratch_bundles = {}  # (tp, task_key, k_budget, subset_id) -> train_bundle
    scratch_ckpts = {}    # (variant, tp, task_key, k_budget, subset_id) -> state_dict
    for tp in active_targets:
        task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
        for task_key, k_budget, sub_list in task_configs:
            classes = dom_classes if task_key == 'DOM' else url_classes
            label_key = 'domain' if task_key == 'DOM' else 'url'
            hp = _stage_b_budget_hparams(k_budget, smoke=smoke)
            for sub_idx, sub in enumerate(sub_list):
                if k_budget == 30 and sub_idx > 0:
                    continue
                sid_tag = sub['subset_id']
                b_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], tp, sub['selectors'])
                sc_key = (tp, k_budget, sid_tag)
                if sc_key not in scratch_bundles:
                    scratch_bundles[sc_key] = prepare_target_scratch_train(store, tp, b_sub_rows, device='cuda:0')
                tsb = scratch_bundles[sc_key]
                for variant in variants:
                    p_sc = ckpt_dir / f'scratch_{variant}_{task_key}_k{k_budget}_{sid_tag}_{tp}.pt'
                    if p_sc.exists():
                        res_sc = torch.load(p_sc, map_location='cpu', weights_only=True)
                    else:
                        res_sc = run_t1_stage_b(
                            pool, tsb['train_rows'], tsb['train_post'], tsb['codec'], tsb['bn_stats'],
                            classes, label_key, variant=variant, init_asset=None,
                            seed=SEED + 500 + 100 * sub_idx + k_budget,
                            joint_epochs=hp['scratch_epochs'], lr_head=hp['lr_head'], wd_joint=hp['wd_joint'],
                        )
                        _save_pt(p_sc, res_sc)
                        timings.append(dict(phase='scratch_sup', variant=variant, task=task_key,
                                            k=k_budget, subset=sid_tag, target=tp, seconds=res_sc['seconds']))
                    scratch_ckpts[(variant, tp, task_key, k_budget, sid_tag)] = res_sc['full_state']

    # 1F. Robust-STAT178-LR baselines (A-Robust-LR for K=0; B-Robust-LR for K in {5,10,30})
    lr_k0_weights = {}   # (sp, task_key) -> (robust_stat_scaler, lr_weights)
    lr_few_weights = {}  # (tp, task_key, k_budget, subset_id) -> (robust_stat_scaler, lr_weights)
    for task_key in ('DOM', 'URL'):
        classes = dom_classes if task_key == 'DOM' else url_classes
        label_key = 'domain' if task_key == 'DOM' else 'url'
        for sp in active_sources:
            sb = source_bundles[sp]
            x_tr = sb['train_post']['robust_stat'].cpu().numpy().astype(np.float64)
            folds = _fold_assignments_for_robust_lr(sb['train_rows'], task_key, 0)
            lam, _ = select_lr_lambda_cv(sb['train_rows'], x_tr, classes, label_key, folds)
            w_lr = _fit_lr_probe_weights(sb['train_rows'], x_tr, classes, label_key, lam)
            lr_k0_weights[(sp, task_key)] = (sb['robust_stat_scaler'], w_lr)

        for tp in active_targets:
            k_list = dom_subsets.items() if task_key == 'DOM' else url_subsets.items()
            for k_budget, sub_list in k_list:
                for sub in sub_list:
                    sid_tag = sub['subset_id']
                    b_sub_rows = materialize_subset_rows(rosters['rows_by_proto'], tp, sub['selectors'])
                    sc_key = (tp, k_budget, sid_tag)
                    if sc_key in scratch_bundles:
                        tsb = scratch_bundles[sc_key]
                        st_scaler = tsb['robust_stat_scaler']
                        x_tr = tsb['train_post']['robust_stat'].cpu().numpy().astype(np.float64)
                    else:
                        # K=30 rep4 subset (scratch NN didn't run on rep4, read B_post W-events only)
                        b_ids = tuple(r['session_id'] for r in b_sub_rows)
                        cap = ReadCapability('Full-SUP', b_ids, (), (), models_sealed=False)
                        w_sub = [store.get_w_features(r['session_id'], 'post', cap, 'B', 'train', 'target_train') for r in b_sub_rows]
                        raw178 = np.stack([w['raw178'] for w in w_sub], axis=0)
                        st_scaler = fit_robust_stat_scaler(raw178)
                        x_tr = transform_robust_stat(raw178, st_scaler).astype(np.float64)
                    folds = _fold_assignments_for_robust_lr(b_sub_rows, task_key, k_budget)
                    lam, _ = select_lr_lambda_cv(b_sub_rows, x_tr, classes, label_key, folds)
                    w_lr = _fit_lr_probe_weights(b_sub_rows, x_tr, classes, label_key, lam)
                    lr_few_weights[(tp, task_key, k_budget, sid_tag)] = (st_scaler, w_lr)

    # 1G. T1-S3 (Unseen-URL + Cross-Protocol Zero-Shot Domain Generalization on V0_fr + Robust-LR)
    s3_assets = {}     # (fold, sp, arm_short) -> (fr_scaler, st_scaler, ckpt_or_lr)
    s3_meta = {}       # (fold, proto) -> (train_rows, test_rows, train_ids, test_ids)
    for fold in s3_folds:
        for proto in active_sources if len(active_sources) == 4 else list(set(active_sources) | set(active_targets)):
            _, tr_rows, te_rows, tr_ids, te_ids = prepare_s3_fr_fold_data(store, proto, fold, device='cuda:0')
            s3_meta[(fold, proto)] = (tr_rows, te_rows, tr_ids, te_ids)
        for sp in active_sources:
            tr_rows, _, tr_ids, _ = s3_meta[(fold, sp)]
            cap_p = ReadCapability('Full-P', tr_ids, (), (), models_sealed=False)
            w_post = [store.get_w_features(r['session_id'], 'post', cap_p, 'B', 'train', 'source_train') for r in tr_rows]
            w_pre = [store.get_w_features(r['session_id'], 'pre', cap_p, 'A', 'train', 'source_train') for r in tr_rows]
            raw178_post = np.stack([w['raw178'] for w in w_post], axis=0)
            raw178_pre = np.stack([w['raw178'] for w in w_pre], axis=0)
            st_scaler = fit_robust_stat_scaler(raw178_post)
            fr_scaler = fit_fr_scaler([w['fr'] for w in w_post])

            tr_post_d = dict(
                raw178=raw178_post,
                robust_stat=torch.as_tensor(transform_robust_stat(raw178_post, st_scaler), device='cuda:0', dtype=torch.float32),
                fr={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_fr_records([w['fr'] for w in w_post], fr_scaler).items()},
            )
            tr_pre_d = dict(
                raw178=raw178_pre,
                robust_stat=torch.as_tensor(transform_robust_stat(raw178_pre, st_scaler), device='cuda:0', dtype=torch.float32),
                fr={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_fr_records([w['fr'] for w in w_pre], fr_scaler).items()},
            )
            s3_bundle = dict(
                protocol=sp, train_rows=tr_rows, dom_classes=dom_classes, codec=None, bn_stats=None,
                train_post=tr_post_d, train_pre=tr_pre_d, group_donor=build_group_donor(tr_rows), microbatch=4096,
            )
            for arm_full, arm_short in ARM_ALIAS.items():
                sa = run_source_stage_a(
                    pool, s3_bundle, 'V0_fr', arm_full, seed=SEED + fold,
                    steps=2 if smoke else 40,
                )
                sb_res = run_t1_stage_b(
                    pool, tr_rows, tr_post_d, None, None, dom_classes, 'domain',
                    variant='V0_fr', init_asset=sa, seed=SEED + fold,
                    warmup_epochs=1 if smoke else 10, joint_epochs=2 if smoke else 30,
                    lr_warmup=3e-4, wd_warmup=1e-3, lr_backbone=5e-5, lr_head=1.5e-4, l2sp_alpha=0.01,
                )
                s3_assets[(fold, sp, arm_short)] = (fr_scaler, st_scaler, sb_res['full_state'])
            sup_res = run_t1_stage_b(
                pool, tr_rows, tr_post_d, None, None, dom_classes, 'domain',
                variant='V0_fr', init_asset=None, seed=SEED + fold,
                joint_epochs=2 if smoke else 40, lr_head=1.5e-4, wd_joint=1e-3,
            )
            s3_assets[(fold, sp, 'A-SUP')] = (fr_scaler, st_scaler, sup_res['full_state'])

            # S3 Robust-LR
            x_s3 = tr_post_d['robust_stat'].cpu().numpy().astype(np.float64)
            folds_s3 = [r['repetition'] for r in tr_rows]
            lam_s3, _ = select_lr_lambda_cv(tr_rows, x_s3, dom_classes, 'domain', folds_s3)
            lr_s3 = _fit_lr_probe_weights(tr_rows, x_s3, dom_classes, 'domain', lam_s3)
            s3_assets[(fold, sp, 'Robust-LR')] = (fr_scaler, st_scaler, lr_s3)

    # CRITICAL SEAL BARRIER CHECK before reading ANY target_test post visit!
    pre_seal_audit = store.audit_summary()
    _require(pre_seal_audit['target_test_post_reads'] == 0,
             f"Phase 1 violated test barrier: {pre_seal_audit['target_test_post_reads']}")
    _require(pre_seal_audit['target_pre_reads'] == 0,
             f"Phase 1 violated target pre=0 invariant: {pre_seal_audit['target_pre_reads']}")
    store.seal_models()
    print(f'[T1] Phase 2: Sealed! Evaluating all models on held-out rep2 test_post + T1-S3 ({perf_counter()-started:.1f}s elapsed)...', flush=True)

    # =========================================================================
    # PHASE 2: SEALED EVALUATION ON TARGET B HELD-OUT TEST (rep 2 post ONLY!)
    # =========================================================================
    # Project target rep2 test_post under each source A's coordinates AND each scratch subset's coordinates
    target_test_proj = {}  # (sp, tp) -> bundle
    for sp, tp in active_pairs:
        test_rows = rosters['rows_by_proto'][tp][2]
        target_test_proj[(sp, tp)] = project_target_rows(
            store, tp, test_rows, source_bundles[sp], role='target_test', split='test', device='cuda:0'
        )

    scratch_test_proj = {}  # (tp, k_budget, subset_id) -> (test_rows, post_dict)
    for (tp, k_budget, sid_tag), tsb in scratch_bundles.items():
        test_rows = rosters['rows_by_proto'][tp][2]
        scratch_test_proj[(tp, k_budget, sid_tag)] = project_target_rows(
            store, tp, test_rows, tsb, role='target_test', split='test', device='cuda:0'
        )

    # Collect prediction records grouped by (suite, variant, task_key, k_budget, arm)
    collected = defaultdict(lambda: defaultdict(list))

    # 2A. Evaluate K=0 (Zero-Shot) & Few-Shot FT (P, PT, G, A-SUP) + LP probes
    for variant in variants:
        for sp, tp in active_pairs:
            sb = source_bundles[sp]
            t_proj = target_test_proj[(sp, tp)]
            t_rows, t_post = t_proj['rows'], t_proj['post']

            # Test frozen embeddings for LP probes
            test_embs = {}
            for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                asset = stage_a_assets[(variant, sp, arm_short)]
                test_embs[arm_short] = extract_frozen_embeddings(
                    pool, asset['backbone_state'], sb['codec'], sb['bn_stats'], t_post, variant=variant
                )

            # K=0 NN + Src+Tgt-LP (DOM & URL)
            for task_key in ('DOM', 'URL'):
                classes = dom_classes if task_key == 'DOM' else url_classes
                for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                    preds_ft = predict_from_checkpoint(
                        pool, k0_checkpoints[(variant, sp, arm_short, task_key)],
                        sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant=variant,
                    )
                    collected[(variant, 'FT', task_key, 0)][arm_short].extend(
                        _make_pred_meta(preds_ft, sp, tp, 'k0', 0)
                    )
                    w_lp = lp_probes[(variant, 'Src+Tgt-LP', task_key, 0, 'k0', sp, tp, arm_short)]
                    preds_lp = _score_lr_probe_weights(w_lp, t_rows, test_embs[arm_short])
                    collected[(variant, 'Src+Tgt-LP', task_key, 0)][arm_short].extend(
                        _make_pred_meta(preds_lp, sp, tp, 'k0', 0)
                    )

            # K in {5, 10, 30} FT + Target-LP + Src+Tgt-LP
            task_configs = [('DOM', k, subs) for k, subs in dom_subsets.items()] + [('URL', k, subs) for k, subs in url_subsets.items()]
            for task_key, k_budget, sub_list in task_configs:
                classes = dom_classes if task_key == 'DOM' else url_classes
                for sub_idx, sub in enumerate(sub_list):
                    sid_tag = sub['subset_id']
                    for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                        for mode in ('Target-LP', 'Src+Tgt-LP'):
                            w_lp = lp_probes[(variant, mode, task_key, k_budget, sid_tag, sp, tp, arm_short)]
                            preds_lp = _score_lr_probe_weights(w_lp, t_rows, test_embs[arm_short])
                            collected[(variant, mode, task_key, k_budget)][arm_short].extend(
                                _make_pred_meta(preds_lp, sp, tp, sid_tag, k_budget)
                            )
                        if not (k_budget == 30 and sub_idx > 0):
                            ckpt = ft_checkpoints[(variant, task_key, k_budget, sid_tag, sp, tp, arm_short)]
                            preds_ft = predict_from_checkpoint(
                                pool, ckpt, sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant=variant
                            )
                            collected[(variant, 'FT', task_key, k_budget)][arm_short].extend(
                                _make_pred_meta(preds_ft, sp, tp, sid_tag, k_budget)
                            )

    # 2B. Evaluate B-SUP scratch controls across variants
    for (variant, tp, task_key, k_budget, sid_tag), ckpt in scratch_ckpts.items():
        classes = dom_classes if task_key == 'DOM' else url_classes
        tsb = scratch_bundles[(tp, k_budget, sid_tag)]
        t_proj = scratch_test_proj[(tp, k_budget, sid_tag)]
        preds_sc = predict_from_checkpoint(
            pool, ckpt, tsb['codec'], tsb['bn_stats'], classes, t_proj['rows'], t_proj['post'], variant=variant
        )
        # B-SUP is target-only baseline (source_protocol='' -> scoring matches across valid pairs cleanly)
        collected[(variant, 'FT', task_key, k_budget)]['B-SUP'].extend(
            _make_pred_meta(preds_sc, '', tp, sid_tag, k_budget)
        )

    # 2C. Evaluate Robust-LR controls (K=0 A-Robust-LR -> B; K>0 B-Robust-LR)
    raw_test_w_by_proto = {}
    for tp in active_targets:
        t_rows = rosters['rows_by_proto'][tp][2]
        t_ids = tuple(r['session_id'] for r in t_rows)
        cap_t = ReadCapability('Full-SUP', (), (), t_ids, models_sealed=store.models_sealed)
        w_te = [store.get_w_features(r['session_id'], 'post', cap_t, 'B', 'test', 'target_test') for r in t_rows]
        raw_test_w_by_proto[tp] = (t_rows, np.stack([w['raw178'] for w in w_te], axis=0))

    for task_key in ('DOM', 'URL'):
        for sp, tp in active_pairs:
            st_scaler, w_lr = lr_k0_weights[(sp, task_key)]
            t_rows, raw178_te = raw_test_w_by_proto[tp]
            x_te = transform_robust_stat(raw178_te, st_scaler).astype(np.float64)
            preds_lr = _score_lr_probe_weights(w_lr, t_rows, x_te)
            for variant in variants:
                for mode in ('FT', 'Src+Tgt-LP'):
                    collected[(variant, mode, task_key, 0)]['Robust-LR'].extend(
                        _make_pred_meta(preds_lr, sp, tp, 'k0', 0)
                    )
        for tp in active_targets:
            t_rows, raw178_te = raw_test_w_by_proto[tp]
            k_list = dom_subsets.items() if task_key == 'DOM' else url_subsets.items()
            for k_budget, sub_list in k_list:
                for sub_idx, sub in enumerate(sub_list):
                    sid_tag = sub['subset_id']
                    st_scaler, w_lr = lr_few_weights[(tp, task_key, k_budget, sid_tag)]
                    x_te = transform_robust_stat(raw178_te, st_scaler).astype(np.float64)
                    preds_lr = _score_lr_probe_weights(w_lr, t_rows, x_te)
                    for variant in variants:
                        for mode in ('FT', 'Target-LP', 'Src+Tgt-LP'):
                            if mode == 'FT' and k_budget == 30 and sub_idx > 0:
                                continue
                            collected[(variant, mode, task_key, k_budget)]['Robust-LR'].extend(
                                _make_pred_meta(preds_lr, '', tp, sid_tag, k_budget)
                            )

    # 2D. Evaluate T1-S3 (Unseen-URL + Cross-Protocol Zero-Shot Domain Transfer)
    s3_collected = defaultdict(list)
    for fold in s3_folds:
        # Read each target protocol's held-out test W-events ONCE per fold
        te_w_by_tp = {}
        for tp in active_targets:
            _, te_rows, _, te_ids = s3_meta[(fold, tp)]
            cap_te = ReadCapability('Full-SUP', (), (), te_ids, models_sealed=store.models_sealed)
            w_te = [store.get_w_features(r['session_id'], 'post', cap_te, 'B', 'test', 'target_test') for r in te_rows]
            te_w_by_tp[tp] = (te_rows, w_te, np.stack([w['raw178'] for w in w_te], axis=0))

        for sp, tp in active_pairs:
            te_rows, w_te, raw_te = te_w_by_tp[tp]
            fr_scaler, st_scaler, _ = s3_assets[(fold, sp, 'P')]
            te_post_d = dict(
                raw178=raw_te,
                robust_stat=torch.as_tensor(transform_robust_stat(raw_te, st_scaler), device='cuda:0', dtype=torch.float32),
                fr={k: torch.as_tensor(v, device='cuda:0') for k, v in transform_fr_records([w['fr'] for w in w_te], fr_scaler).items()},
            )
            for arm_short in ('P', 'PT', 'G', 'A-SUP'):
                _, _, ckpt = s3_assets[(fold, sp, arm_short)]
                preds = predict_from_checkpoint(pool, ckpt, None, None, dom_classes, te_rows, te_post_d, variant='V0_fr')
                s3_collected[arm_short].extend(_make_pred_meta(preds, sp, tp, f's3_f{fold}', 0))
            _, _, lr_s3 = s3_assets[(fold, sp, 'Robust-LR')]
            x_te_lr = te_post_d['robust_stat'].cpu().numpy().astype(np.float64)
            preds_lr = _score_lr_probe_weights(lr_s3, te_rows, x_te_lr)
            s3_collected['Robust-LR'].extend(_make_pred_meta(preds_lr, sp, tp, f's3_f{fold}', 0))

    # =========================================================================
    # SUMMARIZE SCORES, BOOTSTRAPS, & PER-PAIR MATRICES
    # =========================================================================
    final_audit = store.audit_summary()
    _require(final_audit['target_pre_reads'] == 0, 'FINAL AUDIT FAILURE: target_pre_reads != 0')
    _require(final_audit['non_source_train_pre_reads'] == 0, 'FINAL AUDIT FAILURE: non_source_train_pre_reads != 0')

    n_boot = 200 if smoke else 5000
    summarized = {}
    pairwise_tables = {}
    for (variant, mode, task_key, k_budget), arm_dict in sorted(collected.items()):
        classes = dom_classes if task_key == 'DOM' else url_classes
        label_key = 'domain' if task_key == 'DOM' else 'url'
        key_str = f'{variant}__{mode}__{task_key}__k{k_budget}'
        summarized[key_str] = summarize_by_regime(
            arm_dict, classes, label_key, include_url_diag=(task_key == 'URL'), n_boot=n_boot
        )
        # Store compact per-(sp, tp) macro_f1 / acc / ce breakdown for heatmaps
        pair_map = {}
        from eval.proxytracer_ptt_q5_fr_ablation.scoring import score_predictions
        for sp, tp in active_pairs:
            p_key = f'{sp}->{tp}'
            pair_map[p_key] = {}
            for arm_name, recs in arm_dict.items():
                sub = [r for r in recs if (r['source_protocol'] == sp and r['target_protocol'] == tp) or (r['source_protocol'] == '' and r['target_protocol'] == tp)]
                if sub:
                    sc = score_predictions(sub, classes, label_key, include_url_diag=(task_key == 'URL'))
                    pair_map[p_key][arm_name] = dict(
                        macro_f1=sc['macro_f1'], accuracy=sc['accuracy'], ce=sc['ce'], brier=sc['brier'],
                        top3_accuracy=sc.get('top3_accuracy'),
                    )
        pairwise_tables[key_str] = pair_map

    s3_summary = summarize_by_regime(s3_collected, dom_classes, 'domain', n_boot=n_boot)

    peak_vram_mb = torch.cuda.max_memory_allocated() / (1024 ** 2)
    total_sec = perf_counter() - started
    out_payload = dict(
        experiment='ProxyTracer-T1-Cross-Protocol-Transfer',
        smoke=smoke,
        seed=SEED,
        total_seconds=total_sec,
        peak_vram_mb=peak_vram_mb,
        active_pairs=[f'{a}->{b}' for a, b in active_pairs],
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        summarized=summarized,
        pairwise_tables=pairwise_tables,
        s3_unseen_url_v0_fr=s3_summary,
        timings=timings,
    )
    _write_json(out_dir / 'summary.json', out_payload)
    _write_json(out_dir / 'audit.json', dict(pre_seal=pre_seal_audit, final=final_audit))
    print(f'[T1] Completed smoke={smoke} in {total_sec:.1f}s | peak_vram={peak_vram_mb:.1f} MiB | target_pre_reads={final_audit["target_pre_reads"]}')
    return out_payload


def main():
    parser = argparse.ArgumentParser(description='Run T1 Cross-Protocol Transfer suite.')
    parser.add_argument('--smoke', action='store_true', help='Run fast 2-pair 2-step verification smoke test.')
    parser.add_argument('--out-dir', type=Path, default=None)
    args = parser.parse_args()
    default_out = (c.ROOT / 'outputs/proxytracer-ptt-full/t1-transfer/smoke-01') if args.smoke else OUT_ROOT
    run_t1_suite(out_dir=args.out_dir or default_out, smoke=args.smoke)


if __name__ == '__main__':
    main()
