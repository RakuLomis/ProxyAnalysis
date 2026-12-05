"""Two-phase sealed execution for Direction B (Unified Topology-Matched Homomorphic Calibration)."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

import pandas as pd  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_decoupled_calib.run_experiment import _bootstrap_diff, _score_bucket
from eval.proxytracer_mux_calib.calibrators_mux import MuxPostToPreCalibrator, _select_unlabeled_tau
from eval.proxytracer_mux_calib.models_mux import ExtraTreesWFClassifier, LinearLRClassifier, MuxDeepWaterfallClassifier

from . import ALL_PROTOCOLS, MUX_PROTOCOLS, SEED, STREAM_PROTOCOLS, assert_disk_budget
from .calibrators_dirb import ForwardWaveEqualizer
from .data import AuditedDirBCalibStore
from .models_dirb import DeepWaveTransformerClassifier, WaveExtraTreesClassifier, WaveLinearLRClassifier

ROOT = Path(__file__).resolve().parents[2]
DIRB_ROOT = ROOT / 'outputs/proxytracer-ptt-full/dirb-calib'
RUN_DIR = DIRB_ROOT / 'run-01'
DEEP_SEEDS = (SEED, SEED + 1)

ALL_DIRB_ARMS = (
    'Direct-ConnWaterfall',
    'Backward-Demux-v1',
    'ForwardMux-Direct',
    'ForwardMux-UnpairedMarginal',
    'ForwardMux-Shuffled',
    'ForwardMux-PairedEq',
    'Unified-Homomorphic-Paired',
)


def _fit_dual_canonical_models(items: list[dict], y: np.ndarray, num_classes: int, device: str, *, deep_steps: int = 160) -> dict:
    v1_models = {
        'Linear-LR': LinearLRClassifier(num_classes, seed=SEED).fit(items, y),
        'ExtraTrees': ExtraTreesWFClassifier(num_classes, seed=SEED).fit(items, y),
        'Deep-Transformer': [MuxDeepWaterfallClassifier(num_classes, seed=sd, device=device).fit(items, y, steps=deep_steps) for sd in DEEP_SEEDS],
    }
    v2_models = {
        'Linear-LR': WaveLinearLRClassifier(num_classes, seed=SEED).fit(items, y),
        'ExtraTrees': WaveExtraTreesClassifier(num_classes, seed=SEED).fit(items, y),
        'Deep-Transformer': [DeepWaveTransformerClassifier(num_classes, seed=sd, device=device).fit(items, y, steps=deep_steps) for sd in DEEP_SEEDS],
    }
    return dict(v1=v1_models, v2=v2_models, r_pre=items)


def _adapt_v1(base_v1: dict, cal: MuxPostToPreCalibrator, cal_pairs: list[dict]) -> dict:
    pre_items = [dict(conn_feat=p['conn_feat_pre'], conn_mask=p['conn_mask_pre'], visit_vec=p['visit_vec_pre']) for p in cal_pairs]
    post_items = cal.transform_batch(cal_pairs, side_prefix='_post')
    deeps = [
        d.clone_with_mux_adapter(pre_items, post_items, mode=cal.mode, use_burst=(cal.rho_p <= 0.85), steps=75)
        for d in base_v1['Deep-Transformer']
    ]
    return {'Linear-LR': base_v1['Linear-LR'], 'ExtraTrees': base_v1['ExtraTrees'], 'Deep-Transformer': deeps}


def _adapt_v2(base_v2: dict, eq: ForwardWaveEqualizer, cal_pairs: list[dict]) -> dict:
    pre_items = [dict(wave_vec=p['wave_vec_pre'], wave_seq=p['wave_seq_pre'], wave_mask=p['wave_mask_pre']) for p in cal_pairs]
    post_items = eq.transform_batch(cal_pairs, side_prefix='_post')
    deeps = [
        d.clone_with_wave_adapter(pre_items, post_items, mode=eq.mode, steps=60)
        for d in base_v2['Deep-Transformer']
    ]
    return {'Linear-LR': base_v2['Linear-LR'], 'ExtraTrees': base_v2['ExtraTrees'], 'Deep-Transformer': deeps}


def _build_arm_spec(base_bundle: dict, cal_pairs: list[dict], arm: str) -> dict:
    if arm == 'Direct-ConnWaterfall':
        cal = MuxPostToPreCalibrator('Direct-Pre2Post', seed=SEED).fit(cal_pairs)
        return dict(kind='v1', cal=cal, models=base_bundle['v1'])
    if arm == 'Backward-Demux-v1':
        cal = MuxPostToPreCalibrator('Demux-Dual-Paired', seed=SEED).fit(cal_pairs)
        return dict(kind='v1', cal=cal, models=_adapt_v1(base_bundle['v1'], cal, cal_pairs))
    if arm.startswith('ForwardMux-'):
        eq = ForwardWaveEqualizer(arm, seed=SEED).fit(cal_pairs, r_pre_ref=base_bundle['r_pre'])
        return dict(kind='v2', eq=eq, models=_adapt_v2(base_bundle['v2'], eq, cal_pairs))
    assert arm == 'Unified-Homomorphic-Paired'
    _, rho_p = _select_unlabeled_tau(cal_pairs)
    if rho_p > 0.85:
        cal = MuxPostToPreCalibrator('Conn1to1-Dual-Paired', seed=SEED).fit(cal_pairs)
        return dict(kind='v1', rho_p=rho_p, route='view1_1to1', cal=cal, models=_adapt_v1(base_bundle['v1'], cal, cal_pairs))
    eq = ForwardWaveEqualizer('ForwardMux-PairedEq', seed=SEED).fit(cal_pairs, r_pre_ref=base_bundle['r_pre'])
    v2_m = _adapt_v2(base_bundle['v2'], eq, cal_pairs)
    if rho_p <= 0.15:
        return dict(kind='v2', rho_p=rho_p, route='view2_n1', eq=eq, models=v2_m)
    cal_sub = MuxPostToPreCalibrator('SubflowSplit-Paired', seed=SEED).fit(cal_pairs)
    v1_m = _adapt_v1(base_bundle['v1'], cal_sub, cal_pairs)
    return dict(kind='blend', rho_p=rho_p, route='blend_km_080_020', eq=eq, models_v2=v2_m, cal=cal_sub, models_v1=v1_m)


def _predict_spec(spec: dict, te_raw: list[dict]) -> dict[str, np.ndarray]:
    out = {}
    kind = spec['kind']
    if kind == 'v1':
        te_c = spec['cal'].transform_batch(te_raw, side_prefix='')
        out['Linear-LR'] = spec['models']['Linear-LR'].predict_proba(te_c)
        out['ExtraTrees'] = spec['models']['ExtraTrees'].predict_proba(te_c)
        out['Deep-Transformer'] = np.mean([d.predict_proba(te_c) for d in spec['models']['Deep-Transformer']], axis=0)
        return out
    if kind == 'v2':
        te_w = spec['eq'].transform_batch(te_raw, side_prefix='')
        out['Linear-LR'] = spec['models']['Linear-LR'].predict_proba(te_w)
        out['ExtraTrees'] = spec['models']['ExtraTrees'].predict_proba(te_w)
        out['Deep-Transformer'] = np.mean([d.predict_proba(te_w) for d in spec['models']['Deep-Transformer']], axis=0)
        return out
    # Hybrid blend (AnyTLS K:M): 0.80 * ForwardMux-PairedEq + 0.20 * SubflowSplit-Paired
    te_w = spec['eq'].transform_batch(te_raw, side_prefix='')
    te_c = spec['cal'].transform_batch(te_raw, side_prefix='')
    for clf in ('Linear-LR', 'ExtraTrees'):
        p2 = spec['models_v2'][clf].predict_proba(te_w)
        p1 = spec['models_v1'][clf].predict_proba(te_c)
        out[clf] = 0.80 * p2 + 0.20 * p1
    p2d = np.mean([d.predict_proba(te_w) for d in spec['models_v2']['Deep-Transformer']], axis=0)
    p1d = np.mean([d.predict_proba(te_c) for d in spec['models_v1']['Deep-Transformer']], axis=0)
    out['Deep-Transformer'] = 0.80 * p2d + 0.20 * p1d
    return out


def _eval_suite_sealed(
    specs: list[tuple[str, str, dict]],
    test_x: dict[str, list[dict]],
    test_y: dict[str, np.ndarray],
    class_names: list[str],
    arms_order: tuple[str, ...],
) -> dict:
    preds: dict[tuple[str, str], dict[str, tuple[np.ndarray, np.ndarray]]] = defaultdict(dict)
    for proto, arm, spec in specs:
        pr = _predict_spec(spec, test_x[proto])
        yt = test_y[proto]
        for clf, probs in pr.items():
            preds[(arm, clf)][proto] = (yt, probs)

    out = {}
    n_cls = len(class_names)
    for clf in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
        scores = {}
        y_grp, p_grp = defaultdict(dict), defaultdict(dict)
        arms_here = [a for a in arms_order if (a, clf) in preds]
        for arm in arms_here:
            per_proto, per_top3 = {}, {}
            for proto in ALL_PROTOCOLS:
                yp, pp = preds[(arm, clf)][proto]
                scp = _score_bucket(yp, pp, class_names)
                per_proto[proto] = scp['macro_f1']
                per_top3[proto] = scp['top3_accuracy']
            for gname, plist in (('all6', ALL_PROTOCOLS), ('stream4', STREAM_PROTOCOLS), ('mux2', MUX_PROTOCOLS)):
                y_grp[gname][arm] = np.concatenate([preds[(arm, clf)][p][0] for p in plist], axis=0)
                p_grp[gname][arm] = np.concatenate([preds[(arm, clf)][p][1] for p in plist], axis=0)
            sc_all = _score_bucket(y_grp['all6'][arm], p_grp['all6'][arm], class_names)
            sc_s4 = _score_bucket(y_grp['stream4'][arm], p_grp['stream4'][arm], class_names)
            sc_m2 = _score_bucket(y_grp['mux2'][arm], p_grp['mux2'][arm], class_names)
            sc_all['stream4_macro_f1'] = sc_s4['macro_f1']
            sc_all['mux2_macro_f1'] = sc_m2['macro_f1']
            sc_all['mux2_top3_accuracy'] = sc_m2['top3_accuracy']
            sc_all['per_proto_macro_f1'] = per_proto
            sc_all['per_proto_top3'] = per_top3
            scores[arm] = sc_all

        boot = {}
        if 'Unified-Homomorphic-Paired' in scores:
            for gname in ('all6', 'mux2'):
                boot[gname] = {}
                for arm in arms_here:
                    if arm == 'Unified-Homomorphic-Paired':
                        continue
                    boot[gname][f'Unified_vs_{arm}'] = _bootstrap_diff(
                        y_grp[gname]['Unified-Homomorphic-Paired'],
                        p_grp[gname]['Unified-Homomorphic-Paired'],
                        p_grp[gname][arm],
                        n_cls,
                    )
        out[clf] = dict(scores=scores, bootstrap=boot)
    return out


def run_experiment(device: str = 'cuda:0') -> dict:
    t0 = perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    store = AuditedDirBCalibStore()

    det_visits = [v for v in store.visits if v['cohort'] == 'detailed']
    brd15_visits = [v for v in store.visits if v['cohort'] == 'broad_disjoint15']
    dom14 = sorted({v['domain'] for v in det_visits})
    brd15_doms = sorted({v['domain'] for v in brd15_visits})
    assert len(dom14) == 14 and len(brd15_doms) == 15
    c2i = {d: i for i, d in enumerate(dom14)}

    det_train_pre = [v for v in det_visits if v['repetition'] in (1, 3, 4, 5)]
    det_small_pre = [v for v in det_train_pre if v['protocol'] == 'shadowsocks']
    det_rep2 = {
        p: sorted([v for v in det_visits if v['protocol'] == p and v['repetition'] == 2],
                  key=lambda x: (x['domain'], x['session_id']))
        for p in ALL_PROTOCOLS
    }

    print('[DirB Phase 1] Fitting Dual Canonical Pre models & Unlabeled Equalizers...', flush=True)
    r_pre_full = [store.get_registry_pre(v['session_id']) for v in det_train_pre]
    y_pre_full = np.asarray([c2i[v['domain']] for v in det_train_pre], dtype=np.int64)
    bundle_b1 = _fit_dual_canonical_models(r_pre_full, y_pre_full, len(dom14), device, deep_steps=160)

    r_pre_small = [store.get_registry_pre(v['session_id']) for v in det_small_pre]
    y_pre_small = np.asarray([c2i[v['domain']] for v in det_small_pre], dtype=np.int64)
    bundle_b2 = _fit_dual_canonical_models(r_pre_small, y_pre_small, len(dom14), device, deep_steps=160)

    cal_brd15 = {
        p: [store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14))
            for v in brd15_visits if v['protocol'] == p]
        for p in ALL_PROTOCOLS
    }

    specs_b1, specs_b2 = [], []
    unified_routes = {}
    mmse_alphas_by_proto = {}
    for p in ALL_PROTOCOLS:
        for arm in ALL_DIRB_ARMS:
            sp1 = _build_arm_spec(bundle_b1, cal_brd15[p], arm)
            specs_b1.append((p, arm, sp1))
            if arm == 'Unified-Homomorphic-Paired':
                unified_routes[p] = dict(rho_p=round(sp1['rho_p'], 4), route=sp1['route'])
            if arm == 'ForwardMux-PairedEq':
                als = sp1['eq']._state['alphas_mmse']
                mmse_alphas_by_proto[p] = dict(mean=round(float(np.mean(als)), 3), min=round(float(np.min(als)), 3), max=round(float(np.max(als)), 3))
            if arm in ('Direct-ConnWaterfall', 'Backward-Demux-v1', 'ForwardMux-Direct', 'ForwardMux-PairedEq', 'Unified-Homomorphic-Paired'):
                specs_b2.append((p, arm, _build_arm_spec(bundle_b2, cal_brd15[p], arm)))

    # Suite B3: Cost curve M_cal in {0, 1, 2, 3, 5, 10, 15}
    m_budgets = (0, 1, 2, 3, 5, 10, 15)
    rng_m = np.random.default_rng(SEED)
    cal_by_pd = {p: [v for v in brd15_visits if v['protocol'] == p] for p in ALL_PROTOCOLS}
    b3_specs: dict[int, list] = defaultdict(list)
    for m in m_budgets:
        if m == 0:
            for p in ALL_PROTOCOLS:
                b3_specs[0].append((p, 'ForwardMux-Direct', _build_arm_spec(bundle_b1, [], 'ForwardMux-Direct')))
                b3_specs[0].append((p, 'Direct-ConnWaterfall', _build_arm_spec(bundle_b1, [], 'Direct-ConnWaterfall')))
            continue
        n_draws = 1 if m == 15 else 3
        for draw_i in range(n_draws):
            chosen = set(brd15_doms) if m == 15 else set(rng_m.choice(brd15_doms, size=m, replace=False).tolist())
            for p in ALL_PROTOCOLS:
                sub_pairs = [
                    store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14))
                    for v in cal_by_pd[p] if v['domain'] in chosen
                ]
                for arm in ('ForwardMux-UnpairedMarginal', 'ForwardMux-PairedEq', 'Unified-Homomorphic-Paired'):
                    b3_specs[m].append((p, arm, _build_arm_spec(bundle_b1, sub_pairs, arm)))

    pre_seal_audit = store.audit_summary()
    assert pre_seal_audit['zero_post_class_post_train_reads'] == 0
    assert pre_seal_audit['cal_label_reads'] == 0
    assert pre_seal_audit['pre_test_reads'] == 0
    assert pre_seal_audit['test_post_reads'] == 0

    # ==================== PHASE 2: SEAL & SINGLE-PASS BLIND TEST ====================
    store.seal_models()
    print(f'[DirB Phase 2] Sealed ({perf_counter() - t0:.1f}s). Routes: {unified_routes}', flush=True)

    te_x = {p: [store.get_sealed_test_post(v['session_id']) for v in det_rep2[p]] for p in ALL_PROTOCOLS}
    te_y = {p: np.asarray([c2i[v['domain']] for v in det_rep2[p]], dtype=np.int64) for p in ALL_PROTOCOLS}

    res_b1 = _eval_suite_sealed(specs_b1, te_x, te_y, dom14, ALL_DIRB_ARMS)
    b2_arms = ('Direct-ConnWaterfall', 'Backward-Demux-v1', 'ForwardMux-Direct', 'ForwardMux-PairedEq', 'Unified-Homomorphic-Paired')
    res_b2 = _eval_suite_sealed(specs_b2, te_x, te_y, dom14, b2_arms)

    res_b3 = {}
    for m, sp_list in sorted(b3_specs.items()):
        per_acp = defaultdict(list)
        for proto, arm, spec in sp_list:
            pr = _predict_spec(spec, te_x[proto])
            yt = te_y[proto]
            for clf, probs in pr.items():
                per_acp[(arm, clf, proto)].append((yt, probs))
        out_m = {}
        for clf in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
            arms_m = sorted({a for (a, c, _) in per_acp if c == clf})
            out_m[clf] = {}
            for arm in arms_m:
                per_p = {}
                for p in ALL_PROTOCOLS:
                    yp = np.concatenate([y for (y, _) in per_acp[(arm, clf, p)]], axis=0)
                    pp = np.concatenate([pr for (_, pr) in per_acp[(arm, clf, p)]], axis=0)
                    per_p[p] = _score_bucket(yp, pp, dom14)['macro_f1']
                y_all = np.concatenate([y for p in ALL_PROTOCOLS for (y, _) in per_acp[(arm, clf, p)]], axis=0)
                p_all = np.concatenate([pr for p in ALL_PROTOCOLS for (_, pr) in per_acp[(arm, clf, p)]], axis=0)
                y_mux = np.concatenate([y for p in MUX_PROTOCOLS for (y, _) in per_acp[(arm, clf, p)]], axis=0)
                p_mux = np.concatenate([pr for p in MUX_PROTOCOLS for (_, pr) in per_acp[(arm, clf, p)]], axis=0)
                sc = _score_bucket(y_all, p_all, dom14)
                sc['mux2_macro_f1'] = _score_bucket(y_mux, p_mux, dom14)['macro_f1']
                sc['per_proto_macro_f1'] = per_p
                out_m[clf][arm] = sc
        res_b3[f'M_{m}'] = out_m

    final_audit = store.audit_summary()
    assert final_audit['zero_post_class_post_train_reads'] == 0
    assert final_audit['cal_label_reads'] == 0
    assert final_audit['pre_test_reads'] == 0
    assert final_audit['models_sealed'] is True
    free_gb, used_mb = assert_disk_budget(DIRB_ROOT)
    peak_vram_mb = (torch.cuda.max_memory_allocated() / (1024.0 ** 2)) if torch.cuda.is_available() else 0.0

    summary = dict(
        experiment='ProxyTracer-DirectionB-HomomorphicWaveEqualization',
        seed=SEED,
        total_seconds=round(perf_counter() - t0, 2),
        peak_vram_mb=round(peak_vram_mb, 2),
        disk_audit=dict(dirb_dir_mb=round(used_mb, 2), workspace_free_gb=round(free_gb, 2)),
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        unified_routes=unified_routes,
        mmse_alphas_by_proto=mmse_alphas_by_proto,
        cohorts=dict(dom14_classes=dom14, broad15_calibration_domains=brd15_doms),
        suites=dict(
            b1_broad15_to_6proto_dom14=res_b1,
            b2_smallpre_ss4_to_6proto_dom14=res_b2,
            b3_cost_curve_dom14=res_b3,
        ),
    )
    out_path = RUN_DIR / 'summary.json'
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[DirB Done] {summary["total_seconds"]}s | disk={used_mb:.2f} MB | F: free={free_gb:.2f} GB', flush=True)
    for clf in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
        print(f'=== B1 [{clf}] ===', flush=True)
        for arm, sc in res_b1[clf]['scores'].items():
            pp = sc['per_proto_macro_f1']
            print(f'  {arm:27s}: All6={sc["macro_f1"]*100:5.1f}% | Str4={sc["stream4_macro_f1"]*100:5.1f}% | '
                  f'Mux2={sc["mux2_macro_f1"]*100:5.1f}% (AnyTLS={pp["anytls"]*100:5.1f}%, Hy2={pp["hysteria2"]*100:5.1f}%)',
                  flush=True)
    return summary


def main() -> None:
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    run_experiment(device=device)


if __name__ == '__main__':
    main()
