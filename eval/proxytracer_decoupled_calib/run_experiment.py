"""Two-phase sealed execution for Model-Agnostic Decoupled Pre<->Post Calibration Suites (D1a/D1b/D2/D3)."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

import pandas as pd  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
from sklearn.metrics import accuracy_score, f1_score
import torch

from . import PROTOCOLS, SEED, assert_disk_budget
from .calibrators import CALIB_MODES, PostToPreCalibrator
from .data import AuditedCalibStore
from .models import DeepWaterfallClassifier, ExtraTreesWFClassifier, LinearLRClassifier

ROOT = Path(__file__).resolve().parents[2]
CALIB_ROOT = ROOT / 'outputs/proxytracer-ptt-full/decoupled-calib'
RUN_DIR = CALIB_ROOT / 'run-01'

DEEP_SEEDS = (SEED, SEED + 1)


def _score_bucket(y_true: np.ndarray, probs: np.ndarray, class_names: list[str], *,
                  old_mask_cls: np.ndarray | None = None, new_mask_cls: np.ndarray | None = None) -> dict:
    preds = np.argmax(probs, axis=1)
    n_cls = len(class_names)
    ce_arr = -np.log(np.clip(probs[np.arange(len(y_true)), y_true], 1e-15, 1.0))
    f1_per = f1_score(y_true, preds, labels=list(range(n_cls)), average=None, zero_division=0)
    top3_idx = np.argsort(-probs, axis=1)[:, :min(3, n_cls)]
    top3 = float(np.mean([y_true[i] in top3_idx[i] for i in range(len(y_true))]))
    out = dict(
        n=int(len(y_true)),
        macro_f1=float(np.mean(f1_per)),
        accuracy=float(accuracy_score(y_true, preds)),
        top3_accuracy=top3,
        ce=float(np.mean(ce_arr)),
        per_class={class_names[c]: float(f1_per[c]) for c in range(n_cls)},
    )
    if old_mask_cls is not None and new_mask_cls is not None:
        out['old_macro_f1'] = float(np.mean(f1_per[old_mask_cls]))
        out['new_macro_f1'] = float(np.mean(f1_per[new_mask_cls]))
    return out


def _bootstrap_diff(y_true: np.ndarray, p_ref: np.ndarray, p_cmp: np.ndarray, n_cls: int, *,
                    n_boot: int = 1000, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    pa = np.argmax(p_ref, axis=1)
    pb = np.argmax(p_cmp, axis=1)
    labels = list(range(n_cls))
    pt = float(f1_score(y_true, pa, labels=labels, average='macro', zero_division=0)
               - f1_score(y_true, pb, labels=labels, average='macro', zero_division=0))
    diffs = np.empty(n_boot, dtype=np.float64)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yt = y_true[idx]
        diffs[i] = f1_score(yt, pa[idx], labels=labels, average='macro', zero_division=0) - f1_score(
            yt, pb[idx], labels=labels, average='macro', zero_division=0
        )
    return dict(point_diff_f1=pt, ci95_f1=[float(np.quantile(diffs, 0.025)), float(np.quantile(diffs, 0.975))])


def _fit_three_classifiers(items: list[dict], y: np.ndarray, num_classes: int, device: str, *, deep_steps: int = 150) -> dict:
    lr = LinearLRClassifier(num_classes, seed=SEED).fit(items, y)
    et = ExtraTreesWFClassifier(num_classes, seed=SEED).fit(items, y)
    deeps = [DeepWaterfallClassifier(num_classes, seed=sd, device=device).fit(items, y, steps=deep_steps) for sd in DEEP_SEEDS]
    return {'Linear-LR': lr, 'ExtraTrees': et, 'Deep-Transformer': deeps}


def _adapt_models_for_protocol(base_models: dict, cal: PostToPreCalibrator, cal_pairs: list[dict]) -> dict:
    pre_items = [dict(conn_feat=p['conn_feat_pre'], conn_mask=p['conn_mask_pre'], visit_vec=p['visit_vec_pre']) for p in cal_pairs]
    post_cal_items = cal.transform_batch(cal_pairs, side_prefix='_post')
    deeps_adapted = [
        d.clone_with_latent_adapter(pre_items, post_cal_items, mode=cal.mode, steps=60)
        for d in base_models['Deep-Transformer']
    ]
    return {'Linear-LR': base_models['Linear-LR'], 'ExtraTrees': base_models['ExtraTrees'], 'Deep-Transformer': deeps_adapted}


def _eval_suite_sealed(
    sealed_specs: list[tuple[str, str, PostToPreCalibrator, dict]],
    test_items_by_proto: dict[str, list[dict]],
    y_by_proto: dict[str, np.ndarray],
    class_names: list[str],
    *,
    old_mask_cls: np.ndarray | None = None,
    new_mask_cls: np.ndarray | None = None,
) -> dict:
    """Evaluate all sealed (proto, arm, calibrator, models_dict) entries and compute bootstrap CIs."""
    # Map (arm, clf_name) -> {proto: (y, probs)}
    preds: dict[tuple[str, str], dict[str, tuple[np.ndarray, np.ndarray]]] = defaultdict(dict)
    for proto, arm, cal, models in sealed_specs:
        te_raw = test_items_by_proto[proto]
        te_cal = cal.transform_batch(te_raw, side_prefix='') if cal is not None else te_raw
        yt = y_by_proto[proto]
        preds[(arm, 'Linear-LR')][proto] = (yt, models['Linear-LR'].predict_proba(te_cal))
        preds[(arm, 'ExtraTrees')][proto] = (yt, models['ExtraTrees'].predict_proba(te_cal))
        p_deep = np.mean([d.predict_proba(te_cal) for d in models['Deep-Transformer']], axis=0)
        preds[(arm, 'Deep-Transformer')][proto] = (yt, p_deep)

    out = {}
    for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
        scores, y_all_map, p_all_map = {}, {}, {}
        arms_here = sorted({a for (a, c) in preds if c == clf_name})
        for arm in arms_here:
            per_proto = {}
            ys, ps = [], []
            for proto in PROTOCOLS:
                yp, pp = preds[(arm, clf_name)][proto]
                sc_p = _score_bucket(yp, pp, class_names, old_mask_cls=old_mask_cls, new_mask_cls=new_mask_cls)
                per_proto[proto] = sc_p['macro_f1']
                ys.append(yp)
                ps.append(pp)
            y_all = np.concatenate(ys, axis=0)
            p_all = np.concatenate(ps, axis=0)
            sc_all = _score_bucket(y_all, p_all, class_names, old_mask_cls=old_mask_cls, new_mask_cls=new_mask_cls)
            sc_all['per_proto_macro_f1'] = per_proto
            scores[arm] = sc_all
            y_all_map[arm] = y_all
            p_all_map[arm] = p_all

        boot = {}
        if 'Dual-Paired' in y_all_map:
            for arm in arms_here:
                if arm == 'Dual-Paired':
                    continue
                boot[f'Dual-Paired_vs_{arm}'] = _bootstrap_diff(
                    y_all_map['Dual-Paired'], p_all_map['Dual-Paired'], p_all_map[arm], len(class_names)
                )
        out[clf_name] = dict(scores=scores, bootstrap=boot)
    return out


def run_experiment(device: str = 'cuda:0') -> dict:
    t0 = perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    store = AuditedCalibStore()

    det_visits = [v for v in store.pilot_inv['visits'] if v['cohort'] == 'detailed']
    brd15_visits = list(store.calib_inv['visits'])
    cnt_visits = list(store.content_visits)

    dom14 = sorted({v['domain'] for v in det_visits})
    old5_doms = sorted({v['domain'] for v in cnt_visits})
    new9_doms = sorted(set(dom14) - set(old5_doms))
    assert len(dom14) == 14 and len(old5_doms) == 5 and len(new9_doms) == 9

    det_new9_train_pre = [v for v in det_visits if v['domain'] in new9_doms and v['repetition'] in (1, 3, 4, 5)]
    det_new9_rep2 = {p: sorted([v for v in det_visits if v['domain'] in new9_doms and v['protocol'] == p and v['repetition'] == 2],
                               key=lambda x: (x['domain'], x['session_id'])) for p in PROTOCOLS}
    det14_train_pre = [v for v in det_visits if v['repetition'] in (1, 3, 4, 5)]
    det14_rep2 = {p: sorted([v for v in det_visits if v['protocol'] == p and v['repetition'] == 2],
                            key=lambda x: (x['domain'], x['session_id'])) for p in PROTOCOLS}

    # Content-480 + Detailed-New9 Unified (15 activities / 14 domains)
    uni_rows = [dict(v, activity=str(v['label_id'])) for v in cnt_visits] + [
        dict(v, activity=f'detailed::{v["domain"]}') for v in det_visits if v['domain'] in new9_doms
    ]
    act15 = sorted({r['activity'] for r in uni_rows})
    old6_acts = sorted({str(v['label_id']) for v in cnt_visits})
    act_to_dom_idx = [dom14.index(next(r['domain'] for r in uni_rows if r['activity'] == a)) for a in act15]

    uni_train_pre = [
        r for r in uni_rows
        if (r['cohort'] == 'content' and r['repetition'] in (1, 3, 4))
        or (r['cohort'] == 'detailed' and r['repetition'] in (1, 3, 4, 5))
    ]
    uni_rep2 = {
        p: sorted([r for r in uni_rows if r['protocol'] == p and r['repetition'] == 2],
                  key=lambda x: (x['activity'], x['content_id'], x['session_id']))
        for p in PROTOCOLS
    }

    # ==================== PHASE 1: TRAIN & SEAL ALL REGISTRIES, CLASSIFIERS, AND CALIBRATORS ====================
    print('[Decoupled Calib Phase 1] Building Pre registries, classifiers & disjoint calibrators...', flush=True)

    # --- Suite D1a: Content-5 unlabeled cal -> Detailed-New9 (0-post) ---
    c2i_new9 = {d: i for i, d in enumerate(new9_doms)}
    r_pre_new9_full = [store.get_registry_pre(v['session_id']) for v in det_new9_train_pre]
    y_pre_new9_full = np.asarray([c2i_new9[v['domain']] for v in det_new9_train_pre], dtype=np.int64)
    base_d1a_full = _fit_three_classifiers(r_pre_new9_full, y_pre_new9_full, len(new9_doms), device)

    # Small Pre-Registry ablation (only 4 Pre captures/class from shadowsocks TUN)
    det_new9_small = [v for v in det_new9_train_pre if v['protocol'] == 'shadowsocks']
    r_pre_new9_small = [store.get_registry_pre(v['session_id']) for v in det_new9_small]
    y_pre_new9_small = np.asarray([c2i_new9[v['domain']] for v in det_new9_small], dtype=np.int64)
    base_d1a_small = _fit_three_classifiers(r_pre_new9_small, y_pre_new9_small, len(new9_doms), device)

    cal_cnt5_by_p = {
        p: [store.get_calibration_pair(v['session_id'], forbidden_domains=set(new9_doms))
            for v in cnt_visits if v['protocol'] == p and v['repetition'] in (1, 3, 4)]
        for p in PROTOCOLS
    }
    specs_d1a_full, specs_d1a_small = [], []
    for p in PROTOCOLS:
        for mode in CALIB_MODES:
            cal_f = PostToPreCalibrator(mode, seed=SEED).fit(cal_cnt5_by_p[p], r_pre_sample=r_pre_new9_full)
            specs_d1a_full.append((p, mode, cal_f, _adapt_models_for_protocol(base_d1a_full, cal_f, cal_cnt5_by_p[p])))
            cal_s = PostToPreCalibrator(mode, seed=SEED).fit(cal_cnt5_by_p[p], r_pre_sample=r_pre_new9_small)
            specs_d1a_small.append((p, mode, cal_s, _adapt_models_for_protocol(base_d1a_small, cal_s, cal_cnt5_by_p[p])))

    # --- Suite D1b: Broad-Disjoint-15 (09-26, 0 apex overlap) -> Detailed-14 (0-post) & Unified-15Act (0-post) ---
    c2i_dom14 = {d: i for i, d in enumerate(dom14)}
    r_pre_dom14 = [store.get_registry_pre(v['session_id']) for v in det14_train_pre]
    y_pre_dom14 = np.asarray([c2i_dom14[v['domain']] for v in det14_train_pre], dtype=np.int64)
    base_d1b_dom14 = _fit_three_classifiers(r_pre_dom14, y_pre_dom14, len(dom14), device)

    c2i_act15 = {a: i for i, a in enumerate(act15)}
    r_pre_act15 = [store.get_registry_pre(v['session_id']) for v in uni_train_pre]
    y_pre_act15 = np.asarray([c2i_act15[v['activity']] for v in uni_train_pre], dtype=np.int64)
    base_d1b_act15 = _fit_three_classifiers(r_pre_act15, y_pre_act15, len(act15), device, deep_steps=180)

    cal_brd15_by_p = {
        p: [store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14))
            for v in brd15_visits if v['protocol'] == p]
        for p in PROTOCOLS
    }
    brd15_domains = sorted({v['domain'] for v in brd15_visits})
    assert len(brd15_domains) == 15

    specs_d1b_dom14, specs_d1b_act15 = [], []
    for p in PROTOCOLS:
        for mode in CALIB_MODES:
            cal_14 = PostToPreCalibrator(mode, seed=SEED).fit(cal_brd15_by_p[p], r_pre_sample=r_pre_dom14)
            specs_d1b_dom14.append((p, mode, cal_14, _adapt_models_for_protocol(base_d1b_dom14, cal_14, cal_brd15_by_p[p])))
            cal_15 = PostToPreCalibrator(mode, seed=SEED).fit(cal_brd15_by_p[p], r_pre_sample=r_pre_act15)
            specs_d1b_act15.append((p, mode, cal_15, _adapt_models_for_protocol(base_d1b_act15, cal_15, cal_brd15_by_p[p])))

    # --- Suite D2: Incremental Open Expansion (Old5 Seen-Post + New9 Pre-Only -> Joint DOM14 & 15-Act) ---
    # 1) Pure-Post baseline (only Old classes have Post training; New9 = 0%)
    specs_d2_dom14, specs_d2_act15 = [], []
    old_mask_14 = np.asarray([d in set(old5_doms) for d in dom14], dtype=bool)
    new_mask_14 = ~old_mask_14
    old_mask_15 = np.asarray([a in set(old6_acts) for a in act15], dtype=bool)
    new_mask_15 = ~old_mask_15

    d2_dom14_pre_items = [store.get_registry_pre(v['session_id']) for v in uni_train_pre]
    d2_dom14_pre_y = np.asarray([c2i_dom14[v['domain']] for v in uni_train_pre], dtype=np.int64)
    base_d2_14 = _fit_three_classifiers(d2_dom14_pre_items, d2_dom14_pre_y, len(dom14), device, deep_steps=180)

    for p in PROTOCOLS:
        old_cnt_p = [v for v in cnt_visits if v['protocol'] == p and v['repetition'] in (1, 3, 4)]
        seen_post_items = [store.get_seen_post_train(v['session_id'], seen_domains=set(old5_doms)) for v in old_cnt_p]
        y_seen_14 = np.asarray([c2i_dom14[v['domain']] for v in old_cnt_p], dtype=np.int64)
        y_seen_15 = np.asarray([c2i_act15[v['activity']] for v in old_cnt_p], dtype=np.int64)

        pure_post_14 = _fit_three_classifiers(seen_post_items, y_seen_14, len(dom14), device, deep_steps=120)
        pure_post_15 = _fit_three_classifiers(seen_post_items, y_seen_15, len(act15), device, deep_steps=120)
        specs_d2_dom14.append((p, 'Pure-Post', None, pure_post_14))
        specs_d2_act15.append((p, 'Pure-Post', None, pure_post_15))

        # 2) Naive Direct-Concat (Old Post + New9 Pre mixed with zero calibration)
        naive_14_items = seen_post_items + r_pre_new9_full
        naive_14_y = np.concatenate([y_seen_14, np.asarray([c2i_dom14[v['domain']] for v in det_new9_train_pre], dtype=np.int64)])
        specs_d2_dom14.append((p, 'Direct-Concat', None, _fit_three_classifiers(naive_14_items, naive_14_y, len(dom14), device)))

        new9_act_y = np.asarray([c2i_act15[f'detailed::{v["domain"]}'] for v in det_new9_train_pre], dtype=np.int64)
        naive_15_items = seen_post_items + r_pre_new9_full
        naive_15_y = np.concatenate([y_seen_15, new9_act_y])
        specs_d2_act15.append((p, 'Direct-Concat', None, _fit_three_classifiers(naive_15_items, naive_15_y, len(act15), device, deep_steps=180)))

        # 3) Unified Pre-Registry calibrated with Old5 (Pre, Post) channel pairs (Content reps 1,3,4)
        for mode in ('Direct-Pre2Post', 'Unpaired-CalibMarginal', 'Visit-Paired', 'Dual-Paired'):
            c14 = PostToPreCalibrator(mode, seed=SEED).fit(cal_cnt5_by_p[p], r_pre_sample=d2_dom14_pre_items)
            specs_d2_dom14.append((p, mode, c14, _adapt_models_for_protocol(base_d2_14, c14, cal_cnt5_by_p[p])))
            c15 = PostToPreCalibrator(mode, seed=SEED).fit(cal_cnt5_by_p[p], r_pre_sample=r_pre_act15)
            specs_d2_act15.append((p, mode, c15, _adapt_models_for_protocol(base_d1b_act15, c15, cal_cnt5_by_p[p])))

    # --- Suite D3: Unlabeled Calibration Cost Curve M_cal in {0, 1, 2, 3, 5, 10, 15} on Detailed-14 ---
    m_budgets = (0, 1, 2, 3, 5, 10, 15)
    rng_m = np.random.default_rng(SEED)
    # 3 deterministic domain subsets per M (except M=0 -> 1 draw, M=15 -> 1 full draw)
    cal_by_pd = {p: [v for v in brd15_visits if v['protocol'] == p] for p in PROTOCOLS}
    d3_specs_by_m: dict[int, list] = defaultdict(list)
    for m in m_budgets:
        if m == 0:
            for p in PROTOCOLS:
                cal0 = PostToPreCalibrator('Direct-Pre2Post', seed=SEED)
                d3_specs_by_m[0].append((p, 'Direct-Pre2Post', cal0, base_d1b_dom14))
            continue
        n_draws = 1 if m == 15 else 3
        for draw_i in range(n_draws):
            chosen_doms = set(brd15_domains) if m == 15 else set(rng_m.choice(brd15_domains, size=m, replace=False).tolist())
            for p in PROTOCOLS:
                sub_vs = [v for v in cal_by_pd[p] if v['domain'] in chosen_doms]
                sub_pairs = [store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14)) for v in sub_vs]
                for mode in ('Unpaired-CalibMarginal', 'Unpaired-Shuffled', 'Visit-Paired', 'Dual-Paired'):
                    cm = PostToPreCalibrator(mode, seed=SEED + draw_i).fit(sub_pairs, r_pre_sample=r_pre_dom14)
                    d3_specs_by_m[m].append((p, mode, cm, _adapt_models_for_protocol(base_d1b_dom14, cm, sub_pairs)))

    pre_seal_audit = store.audit_summary()
    assert pre_seal_audit['zero_post_class_post_train_reads'] == 0
    assert pre_seal_audit['cal_label_reads'] == 0
    assert pre_seal_audit['test_post_reads'] == 0
    assert pre_seal_audit['models_sealed'] is False

    # ==================== PHASE 2: SEAL & SINGLE-PASS TEST INFERENCE ====================
    store.seal_models()
    print(f'[Decoupled Calib Phase 2] Models sealed ({perf_counter() - t0:.1f}s). Evaluating held-out rep2 test...', flush=True)

    te_new9_x = {p: [store.get_sealed_test_post(v['session_id']) for v in det_new9_rep2[p]] for p in PROTOCOLS}
    te_new9_y = {p: np.asarray([c2i_new9[v['domain']] for v in det_new9_rep2[p]], dtype=np.int64) for p in PROTOCOLS}

    te_dom14_x = {p: [store.get_sealed_test_post(v['session_id']) for v in det14_rep2[p]] for p in PROTOCOLS}
    te_dom14_y = {p: np.asarray([c2i_dom14[v['domain']] for v in det14_rep2[p]], dtype=np.int64) for p in PROTOCOLS}

    te_uni_x = {p: [store.get_sealed_test_post(v['session_id']) for v in uni_rep2[p]] for p in PROTOCOLS}
    te_uni_y15 = {p: np.asarray([c2i_act15[v['activity']] for v in uni_rep2[p]], dtype=np.int64) for p in PROTOCOLS}
    te_uni_y14 = {p: np.asarray([c2i_dom14[v['domain']] for v in uni_rep2[p]], dtype=np.int64) for p in PROTOCOLS}

    res_d1a_full = _eval_suite_sealed(specs_d1a_full, te_new9_x, te_new9_y, new9_doms)
    res_d1a_small = _eval_suite_sealed(specs_d1a_small, te_new9_x, te_new9_y, new9_doms)
    res_d1b_dom14 = _eval_suite_sealed(specs_d1b_dom14, te_dom14_x, te_dom14_y, dom14)
    res_d1b_act15 = _eval_suite_sealed(specs_d1b_act15, te_uni_x, te_uni_y15, act15)

    res_d2_dom14 = _eval_suite_sealed(specs_d2_dom14, te_uni_x, te_uni_y14, dom14, old_mask_cls=old_mask_14, new_mask_cls=new_mask_14)
    res_d2_act15 = _eval_suite_sealed(specs_d2_act15, te_uni_x, te_uni_y15, act15, old_mask_cls=old_mask_15, new_mask_cls=new_mask_15)

    # Suite D3 cost curve (average macro_f1 across draws for each M)
    res_d3 = {}
    for m, specs_m in sorted(d3_specs_by_m.items()):
        # Group multiple draws into concatenated test preds via _eval_suite_sealed cleanly!
        # Since _eval_suite_sealed stores one (y, p) per proto key, collect list per (arm, clf, proto)
        per_acp = defaultdict(list)
        for proto, arm, cal, models in specs_m:
            te_cal = cal.transform_batch(te_dom14_x[proto], side_prefix='')
            yt = te_dom14_y[proto]
            per_acp[(arm, 'Linear-LR', proto)].append((yt, models['Linear-LR'].predict_proba(te_cal)))
            per_acp[(arm, 'ExtraTrees', proto)].append((yt, models['ExtraTrees'].predict_proba(te_cal)))
            per_acp[(arm, 'Deep-Transformer', proto)].append((yt, np.mean([d.predict_proba(te_cal) for d in models['Deep-Transformer']], axis=0)))
        out_m = {}
        for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
            arms_m = sorted({a for (a, c, _) in per_acp if c == clf_name})
            out_m[clf_name] = {}
            for arm in arms_m:
                ys = np.concatenate([y for p in PROTOCOLS for (y, _) in per_acp[(arm, clf_name, p)]], axis=0)
                ps = np.concatenate([pr for p in PROTOCOLS for (_, pr) in per_acp[(arm, clf_name, p)]], axis=0)
                out_m[clf_name][arm] = _score_bucket(ys, ps, dom14)
        res_d3[f'M_{m}'] = out_m

    final_audit = store.audit_summary()
    assert final_audit['zero_post_class_post_train_reads'] == 0
    assert final_audit['cal_label_reads'] == 0
    assert final_audit['models_sealed'] is True
    free_gb, used_mb = assert_disk_budget(CALIB_ROOT)
    peak_vram_mb = (torch.cuda.max_memory_allocated() / (1024.0 ** 2)) if torch.cuda.is_available() else 0.0

    summary = dict(
        experiment='ProxyTracer-Decoupled-PrePost-Calibration',
        seed=SEED,
        total_seconds=round(perf_counter() - t0, 2),
        peak_vram_mb=round(peak_vram_mb, 2),
        disk_audit=dict(calib_dir_mb=round(used_mb, 2), workspace_free_gb=round(free_gb, 2)),
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        cohorts=dict(
            old5_domains=old5_doms,
            new9_domains=new9_doms,
            dom14_classes=dom14,
            act15_classes=act15,
            broad15_calibration_domains=brd15_domains,
        ),
        suites=dict(
            d1a_cnt5_to_new9_fullpre=res_d1a_full,
            d1a_cnt5_to_new9_smallpre=res_d1a_small,
            d1b_broad15_to_dom14=res_d1b_dom14,
            d1b_broad15_to_act15=res_d1b_act15,
            d2_incremental_dom14=res_d2_dom14,
            d2_incremental_act15=res_d2_act15,
            d3_calibration_cost_curve=res_d3,
        ),
    )
    out_path = RUN_DIR / 'summary.json'
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Decoupled Calib Done] {summary["total_seconds"]}s | disk={used_mb:.2f} MB | F: free={free_gb:.2f} GB', flush=True)
    for sname in ('d1a_cnt5_to_new9_fullpre', 'd1b_broad15_to_dom14', 'd1b_broad15_to_act15', 'd2_incremental_dom14'):
        print(f'=== {sname} ===', flush=True)
        for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
            sc = summary['suites'][sname][clf_name]['scores']
            line = ' | '.join(f'{a}:{d["macro_f1"]*100:.1f}%' for a, d in sc.items())
            print(f'  [{clf_name:16s}] {line}', flush=True)
    return summary


def main() -> None:
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    run_experiment(device=device)


if __name__ == '__main__':
    main()
