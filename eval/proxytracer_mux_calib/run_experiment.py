"""Two-phase sealed execution for 6-Protocol Unified Mux/Demux Pre<->Post Calibration Feasibility."""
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

from . import ALL_PROTOCOLS, MUX_PROTOCOLS, SEED, STREAM_PROTOCOLS, assert_disk_budget
from .calibrators_mux import MUX_CALIB_MODES, MuxPostToPreCalibrator
from .data import AuditedMuxCalibStore
from .models_mux import ExtraTreesWFClassifier, LinearLRClassifier, MuxDeepWaterfallClassifier

ROOT = Path(__file__).resolve().parents[2]
MUX_ROOT = ROOT / 'outputs/proxytracer-ptt-full/mux-calib'
RUN_DIR = MUX_ROOT / 'run-01'
DEEP_SEEDS = (SEED, SEED + 1)


def _fit_three_classifiers(items: list[dict], y: np.ndarray, num_classes: int, device: str, *, deep_steps: int = 160) -> dict:
    lr = LinearLRClassifier(num_classes, seed=SEED).fit(items, y)
    et = ExtraTreesWFClassifier(num_classes, seed=SEED).fit(items, y)
    deeps = [MuxDeepWaterfallClassifier(num_classes, seed=sd, device=device).fit(items, y, steps=deep_steps) for sd in DEEP_SEEDS]
    return {'Linear-LR': lr, 'ExtraTrees': et, 'Deep-Transformer': deeps}


def _adapt_models_for_protocol(base_models: dict, cal: MuxPostToPreCalibrator, cal_pairs: list[dict]) -> dict:
    pre_items = [dict(conn_feat=p['conn_feat_pre'], conn_mask=p['conn_mask_pre'], visit_vec=p['visit_vec_pre']) for p in cal_pairs]
    post_cal_items = cal.transform_batch(cal_pairs, side_prefix='_post')
    deeps_adapted = [
        d.clone_with_mux_adapter(pre_items, post_cal_items, mode=cal.mode, use_burst=(cal.rho_p <= 0.85), steps=75)
        for d in base_models['Deep-Transformer']
    ]
    return {'Linear-LR': base_models['Linear-LR'], 'ExtraTrees': base_models['ExtraTrees'], 'Deep-Transformer': deeps_adapted}


def _eval_suite_sealed(
    sealed_specs: list[tuple[str, str, MuxPostToPreCalibrator, dict]],
    test_items_by_proto: dict[str, list[dict]],
    y_by_proto: dict[str, np.ndarray],
    class_names: list[str],
) -> dict:
    preds: dict[tuple[str, str], dict[str, tuple[np.ndarray, np.ndarray]]] = defaultdict(dict)
    for proto, arm, cal, models in sealed_specs:
        te_raw = test_items_by_proto[proto]
        te_cal = cal.transform_batch(te_raw, side_prefix='')
        yt = y_by_proto[proto]
        preds[(arm, 'Linear-LR')][proto] = (yt, models['Linear-LR'].predict_proba(te_cal))
        preds[(arm, 'ExtraTrees')][proto] = (yt, models['ExtraTrees'].predict_proba(te_cal))
        p_deep = np.mean([d.predict_proba(te_cal) for d in models['Deep-Transformer']], axis=0)
        preds[(arm, 'Deep-Transformer')][proto] = (yt, p_deep)

    out = {}
    n_cls = len(class_names)
    for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
        scores = {}
        y_grp, p_grp = defaultdict(dict), defaultdict(dict)
        arms_here = [a for a in MUX_CALIB_MODES if (a, clf_name) in preds]
        for arm in arms_here:
            per_proto = {}
            per_proto_top3 = {}
            for proto in ALL_PROTOCOLS:
                yp, pp = preds[(arm, clf_name)][proto]
                sc_p = _score_bucket(yp, pp, class_names)
                per_proto[proto] = sc_p['macro_f1']
                per_proto_top3[proto] = sc_p['top3_accuracy']

            for gname, plist in (('all6', ALL_PROTOCOLS), ('stream4', STREAM_PROTOCOLS), ('mux2', MUX_PROTOCOLS)):
                yg = np.concatenate([preds[(arm, clf_name)][p][0] for p in plist], axis=0)
                pg = np.concatenate([preds[(arm, clf_name)][p][1] for p in plist], axis=0)
                y_grp[gname][arm] = yg
                p_grp[gname][arm] = pg

            sc_all = _score_bucket(y_grp['all6'][arm], p_grp['all6'][arm], class_names)
            sc_s4 = _score_bucket(y_grp['stream4'][arm], p_grp['stream4'][arm], class_names)
            sc_m2 = _score_bucket(y_grp['mux2'][arm], p_grp['mux2'][arm], class_names)
            sc_all['stream4_macro_f1'] = sc_s4['macro_f1']
            sc_all['mux2_macro_f1'] = sc_m2['macro_f1']
            sc_all['mux2_top3_accuracy'] = sc_m2['top3_accuracy']
            sc_all['per_proto_macro_f1'] = per_proto
            sc_all['per_proto_top3'] = per_proto_top3
            scores[arm] = sc_all

        boot = {}
        if 'Demux-Dual-Paired' in scores:
            for gname in ('all6', 'mux2', 'stream4'):
                boot[gname] = {}
                for arm in arms_here:
                    if arm == 'Demux-Dual-Paired':
                        continue
                    boot[gname][f'Demux_vs_{arm}'] = _bootstrap_diff(
                        y_grp[gname]['Demux-Dual-Paired'],
                        p_grp[gname]['Demux-Dual-Paired'],
                        p_grp[gname][arm],
                        n_cls,
                    )
        out[clf_name] = dict(scores=scores, bootstrap=boot)
    return out


def run_experiment(device: str = 'cuda:0') -> dict:
    t0 = perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    store = AuditedMuxCalibStore()

    det_visits = [v for v in store.visits if v['cohort'] == 'detailed']
    brd15_visits = [v for v in store.visits if v['cohort'] == 'broad_disjoint15']
    dom14 = sorted({v['domain'] for v in det_visits})
    brd15_domains = sorted({v['domain'] for v in brd15_visits})
    assert len(dom14) == 14 and len(brd15_domains) == 15
    c2i = {d: i for i, d in enumerate(dom14)}

    det_train_pre = [v for v in det_visits if v['repetition'] in (1, 3, 4, 5)]
    det_small_pre = [v for v in det_train_pre if v['protocol'] == 'shadowsocks']
    det_rep2 = {
        p: sorted([v for v in det_visits if v['protocol'] == p and v['repetition'] == 2],
                  key=lambda x: (x['domain'], x['session_id']))
        for p in ALL_PROTOCOLS
    }

    # ==================== PHASE 1: TRAIN PRE REGISTRIES & UNLABELED MUX CALIBRATORS ====================
    print('[Mux Calib Phase 1] Building Pre registries & 6-protocol unlabeled calibrators...', flush=True)
    r_pre_full = [store.get_registry_pre(v['session_id']) for v in det_train_pre]
    y_pre_full = np.asarray([c2i[v['domain']] for v in det_train_pre], dtype=np.int64)
    base_m1 = _fit_three_classifiers(r_pre_full, y_pre_full, len(dom14), device, deep_steps=160)

    r_pre_small = [store.get_registry_pre(v['session_id']) for v in det_small_pre]
    y_pre_small = np.asarray([c2i[v['domain']] for v in det_small_pre], dtype=np.int64)
    base_m2 = _fit_three_classifiers(r_pre_small, y_pre_small, len(dom14), device, deep_steps=160)

    cal_brd15_by_p = {
        p: [store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14))
            for v in brd15_visits if v['protocol'] == p]
        for p in ALL_PROTOCOLS
    }

    specs_m1, specs_m2 = [], []
    calibrated_proto_params = {}
    for p in ALL_PROTOCOLS:
        for mode in MUX_CALIB_MODES:
            cal = MuxPostToPreCalibrator(mode, seed=SEED).fit(cal_brd15_by_p[p])
            if mode == 'Demux-Dual-Paired':
                calibrated_proto_params[p] = dict(rho_p=round(cal.rho_p, 4), tau_ms=cal.tau_ms)
            specs_m1.append((p, mode, cal, _adapt_models_for_protocol(base_m1, cal, cal_brd15_by_p[p])))
            if mode in ('Direct-Pre2Post', 'Unpaired-CalibMarginal', 'Visit-Paired-Carrier', 'Conn1to1-Dual-Paired', 'Demux-Dual-Paired'):
                specs_m2.append((p, mode, cal, _adapt_models_for_protocol(base_m2, cal, cal_brd15_by_p[p])))

    # Suite M3: Cost curve M_cal in {0, 1, 2, 3, 5, 10, 15}
    m_budgets = (0, 1, 2, 3, 5, 10, 15)
    rng_m = np.random.default_rng(SEED)
    cal_by_pd = {p: [v for v in brd15_visits if v['protocol'] == p] for p in ALL_PROTOCOLS}
    m3_specs_by_m: dict[int, list] = defaultdict(list)
    for m in m_budgets:
        if m == 0:
            for p in ALL_PROTOCOLS:
                cal0 = MuxPostToPreCalibrator('Direct-Pre2Post', seed=SEED)
                m3_specs_by_m[0].append((p, 'Direct-Pre2Post', cal0, base_m1))
            continue
        n_draws = 1 if m == 15 else 3
        for draw_i in range(n_draws):
            chosen = set(brd15_domains) if m == 15 else set(rng_m.choice(brd15_domains, size=m, replace=False).tolist())
            for p in ALL_PROTOCOLS:
                sub_vs = [v for v in cal_by_pd[p] if v['domain'] in chosen]
                sub_pairs = [store.get_calibration_pair(v['session_id'], forbidden_domains=set(dom14)) for v in sub_vs]
                for mode in ('Conn1to1-Dual-Paired', 'SubflowSplit-Paired', 'Demux-Dual-Paired'):
                    cm = MuxPostToPreCalibrator(mode, seed=SEED + draw_i).fit(sub_pairs)
                    m3_specs_by_m[m].append((p, mode, cm, _adapt_models_for_protocol(base_m1, cm, sub_pairs)))

    pre_seal_audit = store.audit_summary()
    assert pre_seal_audit['zero_post_class_post_train_reads'] == 0
    assert pre_seal_audit['cal_label_reads'] == 0
    assert pre_seal_audit['pre_test_reads'] == 0
    assert pre_seal_audit['test_post_reads'] == 0
    assert pre_seal_audit['models_sealed'] is False

    # ==================== PHASE 2: SEAL & SINGLE-PASS BLIND TEST ====================
    store.seal_models()
    print(f'[Mux Calib Phase 2] Sealed ({perf_counter() - t0:.1f}s). Calibrated params: {calibrated_proto_params}', flush=True)

    te_x = {p: [store.get_sealed_test_post(v['session_id']) for v in det_rep2[p]] for p in ALL_PROTOCOLS}
    te_y = {p: np.asarray([c2i[v['domain']] for v in det_rep2[p]], dtype=np.int64) for p in ALL_PROTOCOLS}

    res_m1 = _eval_suite_sealed(specs_m1, te_x, te_y, dom14)
    res_m2 = _eval_suite_sealed(specs_m2, te_x, te_y, dom14)

    res_m3 = {}
    for m, specs_m in sorted(m3_specs_by_m.items()):
        per_acp = defaultdict(list)
        for proto, arm, cal, models in specs_m:
            te_cal = cal.transform_batch(te_x[proto], side_prefix='')
            yt = te_y[proto]
            per_acp[(arm, 'Linear-LR', proto)].append((yt, models['Linear-LR'].predict_proba(te_cal)))
            per_acp[(arm, 'ExtraTrees', proto)].append((yt, models['ExtraTrees'].predict_proba(te_cal)))
            per_acp[(arm, 'Deep-Transformer', proto)].append((yt, np.mean([d.predict_proba(te_cal) for d in models['Deep-Transformer']], axis=0)))
        out_m = {}
        for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
            arms_m = sorted({a for (a, c, _) in per_acp if c == clf_name})
            out_m[clf_name] = {}
            for arm in arms_m:
                per_p = {}
                for p in ALL_PROTOCOLS:
                    yp = np.concatenate([y for (y, _) in per_acp[(arm, clf_name, p)]], axis=0)
                    pp = np.concatenate([pr for (_, pr) in per_acp[(arm, clf_name, p)]], axis=0)
                    per_p[p] = _score_bucket(yp, pp, dom14)['macro_f1']
                y_all = np.concatenate([y for p in ALL_PROTOCOLS for (y, _) in per_acp[(arm, clf_name, p)]], axis=0)
                p_all = np.concatenate([pr for p in ALL_PROTOCOLS for (_, pr) in per_acp[(arm, clf_name, p)]], axis=0)
                y_mux = np.concatenate([y for p in MUX_PROTOCOLS for (y, _) in per_acp[(arm, clf_name, p)]], axis=0)
                p_mux = np.concatenate([pr for p in MUX_PROTOCOLS for (_, pr) in per_acp[(arm, clf_name, p)]], axis=0)
                sc_all = _score_bucket(y_all, p_all, dom14)
                sc_all['mux2_macro_f1'] = _score_bucket(y_mux, p_mux, dom14)['macro_f1']
                sc_all['per_proto_macro_f1'] = per_p
                out_m[clf_name][arm] = sc_all
        res_m3[f'M_{m}'] = out_m

    final_audit = store.audit_summary()
    assert final_audit['zero_post_class_post_train_reads'] == 0
    assert final_audit['cal_label_reads'] == 0
    assert final_audit['pre_test_reads'] == 0
    assert final_audit['models_sealed'] is True
    free_gb, used_mb = assert_disk_budget(MUX_ROOT)
    peak_vram_mb = (torch.cuda.max_memory_allocated() / (1024.0 ** 2)) if torch.cuda.is_available() else 0.0

    summary = dict(
        experiment='ProxyTracer-SixProtocol-MuxDemux-Calib',
        seed=SEED,
        total_seconds=round(perf_counter() - t0, 2),
        peak_vram_mb=round(peak_vram_mb, 2),
        disk_audit=dict(mux_dir_mb=round(used_mb, 2), workspace_free_gb=round(free_gb, 2)),
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        calibrated_proto_params=calibrated_proto_params,
        cohorts=dict(dom14_classes=dom14, broad15_calibration_domains=brd15_domains),
        suites=dict(
            m1_broad15_to_6proto_dom14=res_m1,
            m2_smallpre_ss4_to_6proto_dom14=res_m2,
            m3_cost_curve_dom14=res_m3,
        ),
    )
    out_path = RUN_DIR / 'summary.json'
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Mux Calib Done] {summary["total_seconds"]}s | disk={used_mb:.2f} MB | F: free={free_gb:.2f} GB', flush=True)
    for clf_name in ('Linear-LR', 'ExtraTrees', 'Deep-Transformer'):
        print(f'=== M1 [{clf_name}] ===', flush=True)
        for arm, sc in res_m1[clf_name]['scores'].items():
            pp = sc['per_proto_macro_f1']
            print(f'  {arm:22s}: All6={sc["macro_f1"]*100:5.1f}% | Str4={sc["stream4_macro_f1"]*100:5.1f}% | '
                  f'Mux2={sc["mux2_macro_f1"]*100:5.1f}% (AnyTLS={pp["anytls"]*100:5.1f}%, Hy2={pp["hysteria2"]*100:5.1f}%)',
                  flush=True)
    return summary


def main() -> None:
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    run_experiment(device=device)


if __name__ == '__main__':
    main()
