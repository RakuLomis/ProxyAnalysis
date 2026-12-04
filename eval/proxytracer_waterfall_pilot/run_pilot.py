"""Two-phase sealed pilot evaluation for Connection-Waterfall + Multi-Source LOPO transfer."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

import pandas as pd  # noqa: F401 -- preserve native load order
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
import torch

from . import PROTOCOLS, SEED, assert_disk_budget
from .data import (
    AuditedWaterfallStore,
    build_w1_detailed_lopo_suite,
    build_w2_w3_unified_and_broad_suite,
    prepare_lopo_source_bundle,
    project_target_rows,
)
from .trainer import eval_frozen_state, fit_stage_b_state, run_stage_a_waterfall

ROOT = Path(__file__).resolve().parents[2]
PILOT_ROOT = ROOT / 'outputs/proxytracer-ptt-full/waterfall-pilot'
RUN_DIR = PILOT_ROOT / 'run-01'

NEURAL_ARMS = ('A-SUP', 'PT-SupCon', 'Visit-PG-SupCon', 'Dual-PG-SupCon')
SEEDS = (SEED, SEED + 1)


def _score_probs(y_true: np.ndarray, probs: np.ndarray, class_names: list[str]) -> dict:
    preds = np.argmax(probs, axis=1)
    n_cls = len(class_names)
    ce_arr = -np.log(np.clip(probs[np.arange(len(y_true)), y_true], 1e-15, 1.0))
    f1 = float(f1_score(y_true, preds, labels=list(range(n_cls)), average='macro', zero_division=0))
    acc = float(accuracy_score(y_true, preds))
    top3_idx = np.argsort(-probs, axis=1)[:, :min(3, n_cls)]
    top3 = float(np.mean([y_true[i] in top3_idx[i] for i in range(len(y_true))]))
    per_cls_f1 = f1_score(y_true, preds, labels=list(range(n_cls)), average=None, zero_division=0)
    per_class = {
        class_names[c]: dict(f1=float(per_cls_f1[c]), support=int(np.sum(y_true == c)))
        for c in range(n_cls)
    }
    return dict(
        n=int(len(y_true)),
        macro_f1=f1,
        accuracy=acc,
        top3_accuracy=top3,
        ce=float(np.mean(ce_arr)),
        per_class=per_class,
    )


def _bootstrap_diff(y_true: np.ndarray, p_ref: np.ndarray, p_cmp: np.ndarray, n_cls: int, *,
                    n_boot: int = 1000, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    pred_a = np.argmax(p_ref, axis=1)
    pred_b = np.argmax(p_cmp, axis=1)
    ce_a = -np.log(np.clip(p_ref[np.arange(n), y_true], 1e-15, 1.0))
    ce_b = -np.log(np.clip(p_cmp[np.arange(n), y_true], 1e-15, 1.0))

    pt_a = float(f1_score(y_true, pred_a, labels=list(range(n_cls)), average='macro', zero_division=0))
    pt_b = float(f1_score(y_true, pred_b, labels=list(range(n_cls)), average='macro', zero_division=0))
    diffs_f1, diffs_ce = np.empty(n_boot), np.empty(n_boot)
    labels = list(range(n_cls))
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yt = y_true[idx]
        fa = f1_score(yt, pred_a[idx], labels=labels, average='macro', zero_division=0)
        fb = f1_score(yt, pred_b[idx], labels=labels, average='macro', zero_division=0)
        diffs_f1[i] = fa - fb
        diffs_ce[i] = float(np.mean(ce_a[idx] - ce_b[idx]))
    return dict(
        point_diff_f1=pt_a - pt_b,
        ci95_f1=[float(np.quantile(diffs_f1, 0.025)), float(np.quantile(diffs_f1, 0.975))],
        point_diff_ce=float(np.mean(ce_a - ce_b)),
        ci95_ce=[float(np.quantile(diffs_ce, 0.025)), float(np.quantile(diffs_ce, 0.975))],
    )


def _fit_sklearn_tabular(src_x: np.ndarray, src_y: np.ndarray, tgt_x: np.ndarray | None, tgt_y: np.ndarray | None,
                         num_classes: int, seed: int) -> dict:
    if tgt_x is not None and tgt_y is not None and len(tgt_y) > 0:
        x = np.concatenate([src_x, tgt_x], axis=0)
        y = np.concatenate([src_y, tgt_y], axis=0)
        # Upweight scarce target samples so 378 source visits do not overwhelm K=14..30 target samples
        tgt_w = max(2.0, 0.35 * len(src_y) / float(len(tgt_y)))
        sw = np.concatenate([np.ones(len(src_y)), np.full(len(tgt_y), tgt_w)], axis=0)
    else:
        x, y, sw = src_x, src_y, np.ones(len(src_y))

    lr = LogisticRegression(C=0.35, max_iter=1500, class_weight='balanced', random_state=seed)
    lr.fit(x, y, sample_weight=sw)
    et = ExtraTreesClassifier(n_estimators=400, random_state=seed, class_weight='balanced', n_jobs=4)
    et.fit(x, y, sample_weight=sw)
    return dict(lr=lr, et=et, num_classes=num_classes)


def _predict_sklearn_full_probs(clf, x: np.ndarray, num_classes: int) -> np.ndarray:
    p = clf.predict_proba(x)
    if p.shape[1] == num_classes:
        return p
    full = np.full((len(x), num_classes), 1e-6, dtype=np.float64)
    for j, c in enumerate(clf.classes_):
        full[:, int(c)] = p[:, j]
    full /= full.sum(axis=1, keepdims=True)
    return full


def _eval_and_summarize_bucket(
    probs_by_arm_proto: dict[str, dict[str, list[tuple[np.ndarray, np.ndarray]]]],
    class_names: list[str],
    *,
    rollup_idx: list[int] | None = None,
    rollup_names: list[str] | None = None,
) -> dict:
    """Aggregate subset-level (y_true, probs) lists across protocols and run bootstrap vs Dual-PG-SupCon."""
    use_names = rollup_names if rollup_names is not None else class_names
    n_cls = len(use_names)
    out_scores: dict[str, dict] = {}
    all_y_by_arm: dict[str, np.ndarray] = {}
    all_p_by_arm: dict[str, np.ndarray] = {}

    for arm, by_proto in probs_by_arm_proto.items():
        per_proto_f1 = {}
        ys, ps = [], []
        for proto, pairs in sorted(by_proto.items()):
            # Average probabilities across repeated subsets/seeds if same test rows aligned per subset;
            # here concatenate all (subset x seed) evaluations honestly for paired bootstrap.
            yp = np.concatenate([y for y, _ in pairs], axis=0)
            pp = np.concatenate([p for _, p in pairs], axis=0)
            if rollup_idx is not None:
                p_dom = np.zeros((len(pp), n_cls), dtype=np.float64)
                for c_old, c_new in enumerate(rollup_idx):
                    p_dom[:, c_new] += pp[:, c_old]
                yp_dom = np.asarray([rollup_idx[int(yc)] for yc in yp], dtype=np.int64)
                yp, pp = yp_dom, p_dom
            sc = _score_probs(yp, pp, use_names)
            per_proto_f1[proto] = sc['macro_f1']
            ys.append(yp)
            ps.append(pp)
        y_all = np.concatenate(ys, axis=0)
        p_all = np.concatenate(ps, axis=0)
        agg_sc = _score_probs(y_all, p_all, use_names)
        agg_sc['proto_mean_macro_f1'] = float(np.mean(list(per_proto_f1.values())))
        agg_sc['per_proto_macro_f1'] = per_proto_f1
        out_scores[arm] = agg_sc
        all_y_by_arm[arm] = y_all
        all_p_by_arm[arm] = p_all

    boot = {}
    ref_arm = 'Dual-PG-SupCon' if 'Dual-PG-SupCon' in all_y_by_arm else next(iter(all_y_by_arm))
    for cmp_arm in sorted(all_y_by_arm):
        if cmp_arm == ref_arm or len(all_y_by_arm[cmp_arm]) != len(all_y_by_arm[ref_arm]):
            continue
        boot[f'{ref_arm}_vs_{cmp_arm}'] = _bootstrap_diff(
            all_y_by_arm[ref_arm], all_p_by_arm[ref_arm], all_p_by_arm[cmp_arm], n_cls
        )
    return dict(scores=out_scores, bootstrap=boot)


def run_pilot(device: str = 'cuda:0') -> dict:
    t0 = perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    store = AuditedWaterfallStore()
    w1 = build_w1_detailed_lopo_suite(store)
    w23 = build_w2_w3_unified_and_broad_suite(store)

    # ==================== PHASE 1: TRAIN & SEAL ALL MODELS (ZERO TARGET_TEST ACCESS) ====================
    print('[Pilot Phase 1] Preparing Source LOPO & 1-Src bundles and fitting all neural + tabular models...', flush=True)

    # 1) Suite W1 (1-Src control + 3-Src LOPO across K={0, 14, 28, 56})
    w1_bundles, w1_single_bundles = {}, {}
    w1_sealed_models = defaultdict(list)  # bucket -> list of dict(proto, arm, kind, model_obj, subset_id)

    for tgt in PROTOCOLS:
        pt = w1['per_target'][tgt]
        n_cls = len(w1['classes'])
        src_b = prepare_lopo_source_bundle(store, tgt, pt['source_train'], w1['classes'], label_key='domain', device=device)
        w1_bundles[tgt] = src_b

        # Single-source control for W1 (K=0 and K=14 Proto-CoFT)
        src1_b = prepare_lopo_source_bundle(store, tgt, pt['single_source_train'], w1['classes'], label_key='domain', device=device)
        w1_single_bundles[tgt] = src1_b
        for seed in SEEDS:
            ck_s1 = run_stage_a_waterfall(src1_b, arm='Dual-PG-SupCon', num_classes=n_cls, seed=seed, steps=140, device=device)
            st0 = fit_stage_b_state(ck_s1, src1_b, None, arm='Dual-PG-SupCon', mode='ZeroShot', seed=seed, device=device)
            w1_sealed_models['W1__1Src__k0'].append(dict(proto=tgt, arm='1Src-Dual-PG-SupCon', kind='neural', obj=st0))

        # Train 3-Src Stage A per arm & seed
        stage_a_lopo = {}
        for arm in NEURAL_ARMS:
            for seed in SEEDS:
                stage_a_lopo[(arm, seed)] = run_stage_a_waterfall(
                    src_b, arm=arm, num_classes=n_cls, seed=seed, steps=160, device=device,
                )
                st0 = fit_stage_b_state(stage_a_lopo[(arm, seed)], src_b, None, arm=arm, mode='ZeroShot', seed=seed, device=device)
                w1_sealed_models['W1__Proto-CoFT__k0'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st0))

        # Tabular / Linear Zero-Shot
        src_flat = src_b['train_post']['raw178_scaled'].cpu().numpy()
        src_wf_tab = np.concatenate([src_b['train_post']['agg_scaled'].cpu().numpy(), src_flat], axis=1)
        src_y_np = src_b['y'].cpu().numpy()
        fit_flat_0 = _fit_sklearn_tabular(src_flat, src_y_np, None, None, n_cls, SEED)['lr']
        fit_tab_0 = _fit_sklearn_tabular(src_wf_tab, src_y_np, None, None, n_cls, SEED)
        w1_sealed_models['W1__Proto-CoFT__k0'].append(dict(proto=tgt, arm='Flat-STAT178-LR', kind='flat_lr', obj=fit_flat_0))
        w1_sealed_models['W1__Proto-CoFT__k0'].append(dict(proto=tgt, arm='WF-Tabular-LR', kind='tab_lr', obj=fit_tab_0['lr']))
        w1_sealed_models['W1__Proto-CoFT__k0'].append(dict(proto=tgt, arm='WF-ExtraTrees', kind='tab_et', obj=fit_tab_0['et']))

        # Target-train subsets
        for k_budget, sub_list in pt['subsets'].items():
            for sub in sub_list:
                tb_lopo = project_target_rows(store, tgt, sub['rows'], src_b, role='target_train', split='train', device=device)
                tgt_flat = tb_lopo['post']['raw178_scaled'].cpu().numpy()
                tgt_wf_tab = np.concatenate([tb_lopo['post']['agg_scaled'].cpu().numpy(), tgt_flat], axis=1)
                tgt_y_np = tb_lopo['y'].cpu().numpy()

                f_flat = _fit_sklearn_tabular(src_flat, src_y_np, tgt_flat, tgt_y_np, n_cls, SEED)['lr']
                f_tab = _fit_sklearn_tabular(src_wf_tab, src_y_np, tgt_wf_tab, tgt_y_np, n_cls, SEED)
                for mode_b in (('Proto-CoFT',) if k_budget == 14 else ('Proto-CoFT', 'Target-FT')):
                    bkey = f'W1__{mode_b}__k{k_budget}'
                    w1_sealed_models[bkey].append(dict(proto=tgt, arm='Flat-STAT178-LR', kind='flat_lr', obj=f_flat))
                    w1_sealed_models[bkey].append(dict(proto=tgt, arm='WF-Tabular-LR', kind='tab_lr', obj=f_tab['lr']))
                    w1_sealed_models[bkey].append(dict(proto=tgt, arm='WF-ExtraTrees', kind='tab_et', obj=f_tab['et']))

                # 1-Src K=14 Proto-CoFT control
                if k_budget == 14:
                    tb_s1 = project_target_rows(store, tgt, sub['rows'], src1_b, role='target_train', split='train', device=device)
                    for seed in SEEDS:
                        ck_s1 = run_stage_a_waterfall(src1_b, arm='Dual-PG-SupCon', num_classes=n_cls, seed=seed, steps=140, device=device)
                        st_s1 = fit_stage_b_state(ck_s1, src1_b, tb_s1, arm='Dual-PG-SupCon', mode='Proto-CoFT', seed=seed, device=device)
                        w1_sealed_models['W1__1Src__k14'].append(dict(proto=tgt, arm='1Src-Dual-PG-SupCon', kind='neural', obj=st_s1))

                for seed in SEEDS:
                    # B-SUP target scratch
                    st_b = fit_stage_b_state(None, src_b, tb_lopo, arm='B-SUP', mode='Target-FT', seed=seed, ft_steps=90, device=device)
                    w1_sealed_models[f'W1__Proto-CoFT__k{k_budget}'].append(dict(proto=tgt, arm='B-SUP', kind='neural', obj=st_b))
                    if k_budget in (28, 56):
                        w1_sealed_models[f'W1__Target-FT__k{k_budget}'].append(dict(proto=tgt, arm='B-SUP', kind='neural', obj=st_b))
                    for arm in NEURAL_ARMS:
                        st_co = fit_stage_b_state(stage_a_lopo[(arm, seed)], src_b, tb_lopo, arm=arm, mode='Proto-CoFT', seed=seed, ft_steps=80, device=device)
                        w1_sealed_models[f'W1__Proto-CoFT__k{k_budget}'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st_co))
                        if k_budget in (28, 56):
                            st_ft = fit_stage_b_state(stage_a_lopo[(arm, seed)], src_b, tb_lopo, arm=arm, mode='Target-FT', seed=seed, ft_steps=90, device=device)
                            w1_sealed_models[f'W1__Target-FT__k{k_budget}'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st_ft))

    print(f'[Pilot Phase 1] Suite W1 models sealed ({perf_counter() - t0:.1f}s). Training Suite W2 (for W2 & W3)...', flush=True)

    # 2) Suite W2 & W3 (Unified-15Act -> rep2 + Cross-Day Broad-Shared14)
    w2_bundles = {}
    w2_sealed_models = defaultdict(list)
    n_act = len(w23['act_classes'])

    for tgt in PROTOCOLS:
        pt = w23['per_target'][tgt]
        src_b = prepare_lopo_source_bundle(store, tgt, pt['source_train'], w23['act_classes'], label_key='activity', device=device)
        w2_bundles[tgt] = src_b

        stage_a_w2 = {}
        for arm in NEURAL_ARMS:
            for seed in SEEDS:
                stage_a_w2[(arm, seed)] = run_stage_a_waterfall(
                    src_b, arm=arm, num_classes=n_act, seed=seed, steps=200, batch_size=64, device=device,
                )
                st0 = fit_stage_b_state(stage_a_w2[(arm, seed)], src_b, None, arm=arm, mode='ZeroShot', seed=seed, device=device)
                w2_sealed_models['W2__Proto-CoFT__k0'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st0))

        src_flat = src_b['train_post']['raw178_scaled'].cpu().numpy()
        src_wf_tab = np.concatenate([src_b['train_post']['agg_scaled'].cpu().numpy(), src_flat], axis=1)
        src_y_np = src_b['y'].cpu().numpy()
        f_flat0 = _fit_sklearn_tabular(src_flat, src_y_np, None, None, n_act, SEED)['lr']
        f_tab0 = _fit_sklearn_tabular(src_wf_tab, src_y_np, None, None, n_act, SEED)
        w2_sealed_models['W2__Proto-CoFT__k0'].append(dict(proto=tgt, arm='Flat-STAT178-LR', kind='flat_lr', obj=f_flat0))
        w2_sealed_models['W2__Proto-CoFT__k0'].append(dict(proto=tgt, arm='WF-Tabular-LR', kind='tab_lr', obj=f_tab0['lr']))
        w2_sealed_models['W2__Proto-CoFT__k0'].append(dict(proto=tgt, arm='WF-ExtraTrees', kind='tab_et', obj=f_tab0['et']))

        for k_budget, sub_list in pt['subsets'].items():
            for sub in sub_list:
                tb_lopo = project_target_rows(store, tgt, sub['rows'], src_b, role='target_train', split='train', device=device)
                tgt_flat = tb_lopo['post']['raw178_scaled'].cpu().numpy()
                tgt_wf_tab = np.concatenate([tb_lopo['post']['agg_scaled'].cpu().numpy(), tgt_flat], axis=1)
                tgt_y_np = tb_lopo['y'].cpu().numpy()

                f_flat = _fit_sklearn_tabular(src_flat, src_y_np, tgt_flat, tgt_y_np, n_act, SEED)['lr']
                f_tab = _fit_sklearn_tabular(src_wf_tab, src_y_np, tgt_wf_tab, tgt_y_np, n_act, SEED)
                for mode_b in (('Proto-CoFT',) if k_budget == 15 else ('Proto-CoFT', 'Target-FT')):
                    bkey = f'W2__{mode_b}__k{k_budget}'
                    w2_sealed_models[bkey].append(dict(proto=tgt, arm='Flat-STAT178-LR', kind='flat_lr', obj=f_flat))
                    w2_sealed_models[bkey].append(dict(proto=tgt, arm='WF-Tabular-LR', kind='tab_lr', obj=f_tab['lr']))
                    w2_sealed_models[bkey].append(dict(proto=tgt, arm='WF-ExtraTrees', kind='tab_et', obj=f_tab['et']))

                for seed in SEEDS:
                    st_b = fit_stage_b_state(None, src_b, tb_lopo, arm='B-SUP', mode='Target-FT', seed=seed, ft_steps=100, device=device)
                    w2_sealed_models[f'W2__Proto-CoFT__k{k_budget}'].append(dict(proto=tgt, arm='B-SUP', kind='neural', obj=st_b))
                    if k_budget == 30:
                        w2_sealed_models[f'W2__Target-FT__k{k_budget}'].append(dict(proto=tgt, arm='B-SUP', kind='neural', obj=st_b))
                    for arm in NEURAL_ARMS:
                        st_co = fit_stage_b_state(stage_a_w2[(arm, seed)], src_b, tb_lopo, arm=arm, mode='Proto-CoFT', seed=seed, ft_steps=90, device=device)
                        w2_sealed_models[f'W2__Proto-CoFT__k{k_budget}'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st_co))
                        if k_budget == 30:
                            st_ft = fit_stage_b_state(stage_a_w2[(arm, seed)], src_b, tb_lopo, arm=arm, mode='Target-FT', seed=seed, ft_steps=100, device=device)
                            w2_sealed_models[f'W2__Target-FT__k{k_budget}'].append(dict(proto=tgt, arm=arm, kind='neural', obj=st_ft))

    pre_seal_audit = store.audit_summary()
    assert pre_seal_audit['target_pre_reads'] == 0
    assert pre_seal_audit['target_test_post_reads'] == 0
    assert pre_seal_audit['models_sealed'] is False

    # ==================== PHASE 2: SEAL MODELS & SINGLE-PASS HELD-OUT TEST INFERENCE ====================
    store.seal_models()
    print(f'[Pilot Phase 2] Models sealed ({perf_counter() - t0:.1f}s). Running held-out evaluation...', flush=True)

    w1_test, w1_s1_test, w2_test, w3_test = {}, {}, {}, {}
    for tgt in PROTOCOLS:
        w1_test[tgt] = project_target_rows(store, tgt, w1['per_target'][tgt]['target_test'], w1_bundles[tgt], role='target_test', split='test', device=device)
        w1_s1_test[tgt] = project_target_rows(store, tgt, w1['per_target'][tgt]['target_test'], w1_single_bundles[tgt], role='target_test', split='test', device=device)
        w2_test[tgt] = project_target_rows(store, tgt, w23['per_target'][tgt]['target_test'], w2_bundles[tgt], role='target_test', split='test', device=device)
        # Note Broad-Shared14 uses label_key='domain', so temporarily swap/use activity mapping on Broad rows for projection
        b_rows = [dict(r, activity=f'detailed::{r["domain"]}' if f'detailed::{r["domain"]}' in set(w23['act_classes']) else 'youtube.com::video_playback')
                  for r in w23['broad_test'][tgt]]
        w3_test[tgt] = project_target_rows(store, tgt, b_rows, w2_bundles[tgt], role='target_test', split='test', device=device)
        # Override ground-truth domain index directly for W3
        dom_idx_arr = np.asarray([w23['dom_classes'].index(r['domain']) for r in w23['broad_test'][tgt]], dtype=np.int64)
        w3_test[tgt]['y_dom14'] = dom_idx_arr

    def run_bucket_eval(sealed_map: dict, test_map: dict, *, s1_test_map: dict | None = None,
                        n_cls: int, is_w3: bool = False) -> dict:
        out = {}
        for bkey, records in sorted(sealed_map.items()):
            by_arm_proto: dict[str, dict[str, list[tuple[np.ndarray, np.ndarray]]]] = defaultdict(lambda: defaultdict(list))
            for item in records:
                tgt, arm, kind, obj = item['proto'], item['arm'], item['kind'], item['obj']
                tb = s1_test_map[tgt] if (s1_test_map is not None and '1Src' in bkey) else test_map[tgt]
                yt = tb['y_dom14'] if is_w3 else tb['y'].cpu().numpy()
                if kind == 'neural':
                    p_raw = eval_frozen_state(obj, [tb], device=device)[0]
                elif kind == 'flat_lr':
                    x_te = tb['post']['raw178_scaled'].cpu().numpy()
                    p_raw = _predict_sklearn_full_probs(obj, x_te, n_cls)
                else:
                    x_te = np.concatenate([tb['post']['agg_scaled'].cpu().numpy(), tb['post']['raw178_scaled'].cpu().numpy()], axis=1)
                    p_raw = _predict_sklearn_full_probs(obj, x_te, n_cls)
                if is_w3:
                    p_dom = np.zeros((len(p_raw), len(w23['dom_classes'])), dtype=np.float64)
                    for c_old, c_new in enumerate(w23['act_to_dom_idx']):
                        p_dom[:, c_new] += p_raw[:, c_old]
                    p_raw = p_dom
                by_arm_proto[arm][tgt].append((yt, p_raw))
            if is_w3:
                out[bkey] = _eval_and_summarize_bucket(by_arm_proto, w23['dom_classes'])
            else:
                out[bkey] = by_arm_proto
        return out

    w1_raw = run_bucket_eval(w1_sealed_models, w1_test, s1_test_map=w1_s1_test, n_cls=len(w1['classes']))
    w1_summary = {bkey: _eval_and_summarize_bucket(by_ap, w1['classes']) for bkey, by_ap in w1_raw.items()}

    w2_raw = run_bucket_eval(w2_sealed_models, w2_test, n_cls=n_act)
    w2_summary_15act = {bkey: _eval_and_summarize_bucket(by_ap, w23['act_classes']) for bkey, by_ap in w2_raw.items()}
    w2_summary_dom14 = {
        bkey: _eval_and_summarize_bucket(by_ap, w23['act_classes'], rollup_idx=w23['act_to_dom_idx'], rollup_names=w23['dom_classes'])
        for bkey, by_ap in w2_raw.items()
    }
    w3_summary_broad14 = run_bucket_eval(w2_sealed_models, w3_test, n_cls=n_act, is_w3=True)

    final_audit = store.audit_summary()
    assert final_audit['target_pre_reads'] == 0
    assert final_audit['models_sealed'] is True
    free_gb, used_mb = assert_disk_budget(PILOT_ROOT)
    peak_vram_mb = (torch.cuda.max_memory_allocated() / (1024.0 ** 2)) if torch.cuda.is_available() else 0.0

    summary = dict(
        experiment='ProxyTracer-Waterfall-LOPO-Pilot',
        seed=SEED,
        total_seconds=round(perf_counter() - t0, 2),
        peak_vram_mb=round(peak_vram_mb, 2),
        disk_audit=dict(pilot_dir_mb=round(used_mb, 2), workspace_free_gb=round(free_gb, 2)),
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        mean_paired_conns=dict(
            w1=round(float(np.mean([w1_bundles[p]['mean_paired_conns'] for p in PROTOCOLS])), 2),
            w2=round(float(np.mean([w2_bundles[p]['mean_paired_conns'] for p in PROTOCOLS])), 2),
        ),
        suites=dict(
            w1_detailed_dom14=w1_summary,
            w2_unified_15act=w2_summary_15act,
            w2_unified_dom14=w2_summary_dom14,
            w3_crossday_broad14=w3_summary_broad14,
        ),
    )
    out_path = RUN_DIR / 'summary.json'
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Pilot Done] {summary["total_seconds"]}s | disk={used_mb:.2f} MB | F: free={free_gb:.2f} GB', flush=True)
    for sname, sdict in summary['suites'].items():
        print(f'=== {sname} ===', flush=True)
        for bkey, bval in sdict.items():
            line = ' | '.join(f'{a}:{d["macro_f1"]*100:.2f}%' for a, d in bval['scores'].items())
            print(f'  {bkey:22s}: {line}', flush=True)
    return summary


def main() -> None:
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    run_pilot(device=device)


if __name__ == '__main__':
    main()
