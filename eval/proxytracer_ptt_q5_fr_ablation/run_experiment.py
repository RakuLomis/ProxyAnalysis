"""Full VLESS Q5 ablation runner with checkpointed resume, strict audit, and reporting."""
from __future__ import annotations

import argparse
from collections import defaultdict
import gc
import json
from pathlib import Path
import shutil
from time import perf_counter

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c

from .data import AuditedRawStore, prepare_split_bundle
from .scoring import paired_bootstrap_ci, score_predictions
from .trainer import (
    LR_LAMBDAS,
    fit_eval_lr_fold,
    orig_stat_scale_transform,
    predict_post_model,
    run_stage_a,
    run_stage_b,
)

OUT_ROOT = c.ROOT / 'outputs/proxytracer-ptt-full/q5-fr-ablation/run-01'
SEED = 20261112

MATRIX_SPECS = [
    ('V0_fr', ('Full-SUP', 'Full-PostSSL', 'Full-G', 'Full-P')),
    ('V1_ptt_stat', ('Full-SUP', 'Full-P')),
    ('V2_ptt_fr', ('Full-SUP', 'Full-PostSSL', 'Full-G', 'Full-P')),
    ('V3_ptt_fr_stat', ('Full-SUP', 'Full-P')),
]
INNER_SPLITS = (2, 3, 4)
ALL_SPLITS = (2, 3, 4, None)  # None => Outer-Rep1
TASKS = ('DOM', 'URL')
ARM_ALIAS = {
    'Full-SUP': 'S',
    'Full-PostSSL': 'PT',
    'Full-G': 'G',
    'Full-P': 'P',
}


def _split_tag(inner_repeat):
    return 'outer' if inner_repeat is None else f'i{inner_repeat}'


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')


def _read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def run_lr_baselines(store, bundles, out_dir):
    """Run Orig-STAT178-LR and Robust-STAT178-LR across Inner-CV (3-fold OOF) and Outer-Rep1."""
    lr_path = out_dir / 'lr_baselines.json'
    if lr_path.exists():
        return _read_json(lr_path)

    results = {}
    for lr_name in ('Orig-LR', 'Robust-LR'):
        results[lr_name] = {}
        for task_key in TASKS:
            classes = bundles[2]['dom_classes'] if task_key == 'DOM' else bundles[2]['url_classes']
            label_key = 'domain' if task_key == 'DOM' else 'url'

            # Inner 3-fold OOF for lambda selection
            by_lam_oof = {}
            by_lam_scores = {}
            for lam in LR_LAMBDAS:
                oof_recs = []
                for rep in INNER_SPLITS:
                    b = bundles[rep]
                    if lr_name == 'Orig-LR':
                        x_tr, x_ev = orig_stat_scale_transform(b['train_post']['raw178'], b['eval_post']['raw178'])
                    else:
                        x_tr = b['train_post']['robust_stat'].cpu().numpy().astype(np.float64)
                        x_ev = b['eval_post']['robust_stat'].cpu().numpy().astype(np.float64)
                    preds, _ = fit_eval_lr_fold(b['train_rows'], x_tr, b['eval_rows'], x_ev, classes, label_key, lam)
                    oof_recs.extend(preds)
                sc = score_predictions(oof_recs, classes, label_key, include_url_diag=(task_key == 'URL'))
                by_lam_oof[str(lam)] = oof_recs
                by_lam_scores[str(lam)] = sc

            # Select lambda by Inner-CV Macro-F1 (tie-break: lower CE, larger lambda)
            best_lam = max(
                LR_LAMBDAS,
                key=lambda l: (by_lam_scores[str(l)]['macro_f1'], -by_lam_scores[str(l)]['ce'], l),
            )
            inner_oof = by_lam_oof[str(best_lam)]
            inner_score = by_lam_scores[str(best_lam)]

            # Outer-Rep1 using best_lam selected strictly from Inner-CV
            bo = bundles[None]
            if lr_name == 'Orig-LR':
                x_tr_o, x_ev_o = orig_stat_scale_transform(bo['train_post']['raw178'], bo['eval_post']['raw178'])
            else:
                x_tr_o = bo['train_post']['robust_stat'].cpu().numpy().astype(np.float64)
                x_ev_o = bo['eval_post']['robust_stat'].cpu().numpy().astype(np.float64)
            outer_preds, outer_audit = fit_eval_lr_fold(
                bo['train_rows'], x_tr_o, bo['eval_rows'], x_ev_o, classes, label_key, best_lam
            )
            outer_score = score_predictions(outer_preds, classes, label_key, include_url_diag=(task_key == 'URL'))

            results[lr_name][task_key] = dict(
                selected_lambda=best_lam,
                inner_cv_by_lambda={k: dict(macro_f1=v['macro_f1'], ce=v['ce']) for k, v in by_lam_scores.items()},
                inner_score=inner_score,
                inner_predictions=inner_oof,
                outer_score=outer_score,
                outer_predictions=outer_preds,
                outer_audit=dict(max_gradient=outer_audit['max_gradient'], objective=outer_audit['objective']),
            )
    _write_json(lr_path, results)
    return results


def run_pilot(out_dir):
    """Run a 2-step timing and sanity pilot on V2_ptt_fr Stage A (P) and Stage B (DOM)."""
    store = AuditedRawStore()
    bundle = prepare_split_bundle(store, 2, include_train_pre=True, device='cuda:0')
    tmp_dir = out_dir / 'tmp_codec_pilot'
    t0 = perf_counter()
    a_res = run_stage_a(bundle, 'V2_ptt_fr', 'Full-P', tmp_dir, seed=SEED, steps=2)
    torch.cuda.synchronize()
    t_a = perf_counter() - t0

    t1 = perf_counter()
    model_b, b_res = run_stage_b(bundle, 'V2_ptt_fr', 'Full-P', 'DOM', tmp_dir,
                                 init_asset=a_res, seed=SEED, epochs=2, warmup_epochs=1)
    torch.cuda.synchronize()
    t_b = perf_counter() - t1

    preds = predict_post_model(model_b, bundle, 'eval')
    audit = store.audit_summary()
    peak_mb = torch.cuda.max_memory_allocated() / (1024 ** 2)
    info = dict(
        passed=True,
        stage_a_2steps_sec=t_a,
        stage_a_est_100steps_sec=t_a * 50.0,
        stage_b_2epochs_sec=t_b,
        stage_b_est_80epochs_sec=t_b * 40.0,
        eval_count=len(preds),
        peak_vram_mb=peak_mb,
        audit=audit,
    )
    _write_json(out_dir / 'pilot_timing.json', info)
    print(json.dumps(info, indent=2))
    return info


def run_full_matrix(out_dir):
    started = perf_counter()
    torch.backends.cuda.matmul.allow_tf32 = False
    store = AuditedRawStore()
    tmp_dir = out_dir / 'tmp_codec'

    # Prepare all 4 split bundles once (i2, i3, i4, outer)
    bundles = {
        rep: prepare_split_bundle(store, rep, include_train_pre=True, device='cuda:0')
        for rep in ALL_SPLITS
    }
    lr_results = run_lr_baselines(store, bundles, out_dir)

    # Track detailed read audit across execution
    store.reset_audit()

    all_preds = {}  # (variant, arm_short, task, 'inner'/'outer') -> list[dict]
    all_scores = {}
    timings = []

    for variant, arms in MATRIX_SPECS:
        for arm in arms:
            arm_short = ARM_ALIAS[arm]
            for rep in ALL_SPLITS:
                stag = _split_tag(rep)
                b = bundles[rep]

                # Stage A (shared across DOM & URL)
                init_asset = None
                if arm != 'Full-SUP':
                    a_dir = out_dir / 'stage_a' / variant / arm_short / stag
                    a_meta = a_dir / 'meta.json'
                    a_pt = a_dir / 'backbone.pt'
                    if a_meta.exists() and a_pt.exists():
                        meta = _read_json(a_meta)
                        init_asset = dict(meta, backbone_state=torch.load(a_pt, map_location='cpu', weights_only=True))
                    else:
                        print(f'[Q5 +{perf_counter()-started:.0f}s] Stage A start: {variant} {arm_short} {stag}', flush=True)
                        res_a = run_stage_a(b, variant, arm, tmp_dir, seed=SEED)
                        a_dir.mkdir(parents=True, exist_ok=True)
                        torch.save(res_a['backbone_state'], a_pt)
                        meta = {k: v for k, v in res_a.items() if k != 'backbone_state'}
                        _write_json(a_meta, meta)
                        timings.append(dict(phase='A', variant=variant, arm=arm_short, split=stag, seconds=meta['seconds']))
                        print(f'[Q5 +{perf_counter()-started:.0f}s] Stage A done ({meta["seconds"]:.1f}s): {variant} {arm_short} {stag} loss {meta["first_loss"]:.3f}->{meta["final_loss"]:.3f}', flush=True)
                        init_asset = res_a

                # Stage B for DOM5 and URL30
                for task_key in TASKS:
                    b_dir = out_dir / 'stage_b' / variant / arm_short / stag / task_key
                    pred_path = b_dir / 'eval_preds.json'
                    train_pred_path = b_dir / 'train_preds.json'
                    meta_path = b_dir / 'meta.json'
                    if pred_path.exists() and meta_path.exists():
                        continue
                    print(f'[Q5 +{perf_counter()-started:.0f}s] Stage B start: {variant} {arm_short} {stag} {task_key}', flush=True)
                    model_b, res_b = run_stage_b(b, variant, arm, task_key, tmp_dir, init_asset=init_asset, seed=SEED)
                    eval_preds = predict_post_model(model_b, b, 'eval')
                    train_preds = predict_post_model(model_b, b, 'train')
                    b_dir.mkdir(parents=True, exist_ok=True)
                    _write_json(pred_path, eval_preds)
                    _write_json(train_pred_path, train_preds)
                    _write_json(meta_path, res_b)
                    timings.append(dict(phase='B', variant=variant, arm=arm_short, split=stag, task=task_key, seconds=res_b['seconds']))
                    print(f'[Q5 +{perf_counter()-started:.0f}s] Stage B done ({res_b["seconds"]:.1f}s): {variant} {arm_short} {stag} {task_key} loss {res_b["first_loss"]:.3f}->{res_b["final_loss"]:.3f}', flush=True)
                    del model_b
                    gc.collect()
                    torch.cuda.empty_cache()

                del init_asset
                gc.collect()

            # Aggregate Inner-CV (i2+i3+i4 = 90 OOF) and Outer-Rep1 (30 test)
            for task_key in TASKS:
                classes = bundles[2]['dom_classes'] if task_key == 'DOM' else bundles[2]['url_classes']
                label_key = 'domain' if task_key == 'DOM' else 'url'

                inner_oof = []
                for rep in INNER_SPLITS:
                    p = out_dir / 'stage_b' / variant / arm_short / _split_tag(rep) / task_key / 'eval_preds.json'
                    inner_oof.extend(_read_json(p))
                outer_preds = _read_json(
                    out_dir / 'stage_b' / variant / arm_short / 'outer' / task_key / 'eval_preds.json'
                )
                outer_train_preds = _read_json(
                    out_dir / 'stage_b' / variant / arm_short / 'outer' / task_key / 'train_preds.json'
                )

                key_in = f'{variant}:{arm_short}:{task_key}:inner'
                key_out = f'{variant}:{arm_short}:{task_key}:outer'
                all_preds[key_in] = inner_oof
                all_preds[key_out] = outer_preds
                all_scores[key_in] = score_predictions(inner_oof, classes, label_key, include_url_diag=(task_key == 'URL'))
                all_scores[key_out] = score_predictions(outer_preds, classes, label_key, include_url_diag=(task_key == 'URL'))
                all_scores[f'{variant}:{arm_short}:{task_key}:outer_train'] = score_predictions(
                    outer_train_preds, classes, label_key, include_url_diag=(task_key == 'URL')
                )

    # Register LR predictions into all_preds / all_scores for unified bootstrap comparisons
    for lr_name in ('Orig-LR', 'Robust-LR'):
        for task_key in TASKS:
            all_preds[f'{lr_name}:LR:{task_key}:inner'] = lr_results[lr_name][task_key]['inner_predictions']
            all_preds[f'{lr_name}:LR:{task_key}:outer'] = lr_results[lr_name][task_key]['outer_predictions']
            all_scores[f'{lr_name}:LR:{task_key}:inner'] = lr_results[lr_name][task_key]['inner_score']
            all_scores[f'{lr_name}:LR:{task_key}:outer'] = lr_results[lr_name][task_key]['outer_score']

    # Key paired bootstrap comparisons (10,000 stratified URL-cluster replicates)
    comparisons = {}
    pair_specs = [
        # Pre/post consistency vs controls on V2 (STAT178-free), V0 (FR-only), V1, V3
        ('V2-P vs V2-S', 'V2_ptt_fr:P', 'V2_ptt_fr:S'),
        ('V2-P vs V2-PT', 'V2_ptt_fr:P', 'V2_ptt_fr:PT'),
        ('V2-P vs V2-G', 'V2_ptt_fr:P', 'V2_ptt_fr:G'),
        ('V3-P vs V3-S', 'V3_ptt_fr_stat:P', 'V3_ptt_fr_stat:S'),
        ('V0-P vs V0-S', 'V0_fr:P', 'V0_fr:S'),
        ('V0-P vs V0-PT', 'V0_fr:P', 'V0_fr:PT'),
        ('V0-P vs V0-G', 'V0_fr:P', 'V0_fr:G'),
        ('V1-P vs V1-S', 'V1_ptt_stat:P', 'V1_ptt_stat:S'),
        # Architecture / STAT178 replacement comparisons
        ('V2-S vs V1-S (FR replaces STAT, S)', 'V2_ptt_fr:S', 'V1_ptt_stat:S'),
        ('V2-P vs V1-P (FR replaces STAT, P)', 'V2_ptt_fr:P', 'V1_ptt_stat:P'),
        ('V3-S vs V2-S (STAT on top of FR, S)', 'V3_ptt_fr_stat:S', 'V2_ptt_fr:S'),
        ('V3-P vs V2-P (STAT on top of FR, P)', 'V3_ptt_fr_stat:P', 'V2_ptt_fr:P'),
        ('V2-P vs Robust-LR', 'V2_ptt_fr:P', 'Robust-LR:LR'),
        ('V3-P vs Robust-LR', 'V3_ptt_fr_stat:P', 'Robust-LR:LR'),
        ('Robust-LR vs Orig-LR', 'Robust-LR:LR', 'Orig-LR:LR'),
    ]
    for label, lhs, rhs in pair_specs:
        comparisons[label] = {}
        for split_mode in ('inner', 'outer'):
            comparisons[label][split_mode] = {}
            for task_key in TASKS:
                classes = bundles[2]['dom_classes'] if task_key == 'DOM' else bundles[2]['url_classes']
                label_key = 'domain' if task_key == 'DOM' else 'url'
                comparisons[label][split_mode][task_key] = paired_bootstrap_ci(
                    all_preds[f'{lhs}:{task_key}:{split_mode}'],
                    all_preds[f'{rhs}:{task_key}:{split_mode}'],
                    classes,
                    label_key,
                    n_boot=10000,
                    seed=20261203,
                )

    summary = dict(
        passed=True,
        elapsed_seconds=perf_counter() - started,
        peak_vram_mb=torch.cuda.max_memory_allocated() / (1024 ** 2),
        scores=all_scores,
        lr_selected={k: {t: lr_results[k][t]['selected_lambda'] for t in TASKS} for k in ('Orig-LR', 'Robust-LR')},
        comparisons=comparisons,
        timings=timings,
        read_audit=store.audit_summary(),
    )
    _write_json(out_dir / 'summary.json', summary)
    print(f'[Q5] Complete in {summary["elapsed_seconds"]:.1f}s | Peak VRAM {summary["peak_vram_mb"]:.1f} MiB')
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('pilot', 'full'), default='full')
    parser.add_argument('--out', default=str(OUT_ROOT))
    args = parser.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.mode == 'pilot':
        run_pilot(out_dir)
    else:
        run_full_matrix(out_dir)


if __name__ == '__main__':
    main()
