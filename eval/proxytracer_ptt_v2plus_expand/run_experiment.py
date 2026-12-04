"""Full expanded cross-protocol experiment runner (Detailed-14, Unified-14/39, Broad-41/31)."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import shutil
from time import perf_counter

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_q5_fr_ablation.features_fr import transform_robust_stat
from eval.proxytracer_ptt_q5_fr_ablation.scoring import _log_softmax, score_predictions
from eval.proxytracer_ptt_t1_transfer.run_experiment import _fit_lr_probe_weights, _make_pred_meta, _score_lr_probe_weights
from eval.proxytracer_ptt_t1_transfer.scoring import _match_to_regime_pairs, regime_of_pair
from eval.proxytracer_ptt_v2plus.data import slice_v2plus_side
from eval.proxytracer_ptt_v2plus.trainer import (
    STAGE_A_STEPS,
    V2PlusModelPool,
    extract_v2plus_frozen_embeddings,
    predict_v2plus_from_checkpoint,
)

from . import PROTOCOLS, SEED, assert_disk_budget, dir_size_mb
from .data import (
    ExpandedV2PlusStore,
    build_x1_detailed_suite,
    build_x2_unified_suite,
    build_x3_broad_suites,
    prepare_expand_raw178_and_probs,
    prepare_expand_scratch_train,
    prepare_expand_source_bundle,
    project_expand_target_rows,
)
from .trainer_expand import (
    load_ckpt_gz,
    precompute_expand_coft_source,
    run_expand_proto_coft,
    run_expand_stage_a,
    run_expand_target_ft,
    save_ckpt_gz,
)

OUT_ROOT = Path(__file__).resolve().parents[2] / 'outputs/proxytracer-ptt-full/v2plus-expand/run-01'

ARM_SHORT = {
    'Full-SUP': 'S',
    'Full-PostSSL': 'PT',
    'Full-P': 'P',
    'Hybrid-PG-SupCon': 'PG-SupCon',
    'Post-PT-SupCon': 'PT-SupCon',
}


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('V2Plus-Expand runner: ' + message)


def _to_fp32_state(sd: dict) -> dict:
    return {
        k: (v.float() if torch.is_tensor(v) and torch.is_floating_point(v) else v)
        for k, v in sd.items()
    }


def _expand_ft_hparams(shots_per_class: float, *, smoke: bool = False) -> dict:
    if smoke:
        return dict(warmup_epochs=1, joint_epochs=2, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2e-5, lr_head=1e-4, wd_joint=1e-3, l2sp_alpha=0.05,
                    scratch_epochs=2, coft_alpha=0.50, coft_warmup=2, coft_joint=1)
    if shots_per_class == 0.0:
        return dict(warmup_epochs=15, joint_epochs=25, lr_warmup=3e-4, wd_warmup=1e-3,
                    lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.01,
                    scratch_epochs=45, coft_alpha=0.0, coft_warmup=0, coft_joint=0)
    if shots_per_class <= 1.2:
        return dict(warmup_epochs=25, joint_epochs=10, lr_warmup=1e-3, wd_warmup=1e-2,
                    lr_backbone=2.5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.08,
                    scratch_epochs=45, coft_alpha=0.50, coft_warmup=20, coft_joint=8)
    if shots_per_class <= 2.2:
        return dict(warmup_epochs=20, joint_epochs=14, lr_warmup=8e-4, wd_warmup=1e-2,
                    lr_backbone=3.5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.05,
                    scratch_epochs=45, coft_alpha=0.60, coft_warmup=20, coft_joint=8)
    return dict(warmup_epochs=15, joint_epochs=25, lr_warmup=5e-4, wd_warmup=1e-3,
                lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.01,
                scratch_epochs=50, coft_alpha=0.75, coft_warmup=20, coft_joint=8)


def paired_bootstrap_expand(records_a: list[dict], records_b: list[dict], classes: list[str],
                            label_key: str, *, n_boot: int = 5000, seed: int = 20261203) -> dict:
    """Within-class stratified paired bootstrap across (pair, subset_id, session_id) for arbitrary C>=2."""
    def _key(r):
        return (r.get('source_protocol', ''), r.get('target_protocol', ''), r.get('subset_id', ''), r['session_id'])

    by_a = {_key(r): r for r in records_a}
    by_b = {_key(r): r for r in records_b}
    keys = sorted(by_a)
    if set(keys) != set(by_b) or not keys:
        raise ValueError('Expand bootstrap: prediction keys must match and be nonempty')

    class_to_idx = {c: i for i, c in enumerate(classes)}
    k = len(classes)
    n = len(keys)
    ti_arr = np.empty(n, dtype=np.int64)
    pa_arr = np.empty(n, dtype=np.int64)
    pb_arr = np.empty(n, dtype=np.int64)
    cea_arr = np.empty(n, dtype=np.float64)
    ceb_arr = np.empty(n, dtype=np.float64)
    strata_map = defaultdict(list)

    for i, key in enumerate(keys):
        ra = by_a[key]
        rb = by_b[key]
        true_lbl = ra['domain'] if label_key == 'domain' else ra['content_id']
        ti = class_to_idx[true_lbl]
        ti_arr[i] = ti
        la = np.asarray(ra['logits'], dtype=np.float64)
        lb = np.asarray(rb['logits'], dtype=np.float64)
        pa_arr[i] = int(np.argmax(la))
        pb_arr[i] = int(np.argmax(lb))
        cea_arr[i] = float(-_log_softmax(la)[ti])
        ceb_arr[i] = float(-_log_softmax(lb)[ti])
        strata_map[ti].append(i)

    strata = [np.asarray(idxs, dtype=np.int64) for _, idxs in sorted(strata_map.items())]

    def _f1_from_pairs(t_idx, p_idx):
        cm = np.bincount(t_idx * k + p_idx, minlength=k * k).reshape(k, k)
        tp = np.diag(cm).astype(np.float64)
        fp = cm.sum(axis=0) - tp
        fn = cm.sum(axis=1) - tp
        denom = 2 * tp + fp + fn
        f1 = np.where(denom > 0, 2 * tp / np.maximum(denom, 1.0), 0.0)
        return float(f1.mean())

    point_diff_f1 = _f1_from_pairs(ti_arr, pa_arr) - _f1_from_pairs(ti_arr, pb_arr)
    point_diff_ce = float(cea_arr.mean() - ceb_arr.mean())

    rng = np.random.default_rng(seed)
    diffs_f1 = np.empty(n_boot, dtype=np.float64)
    diffs_ce = np.empty(n_boot, dtype=np.float64)
    for b_i in range(n_boot):
        chosen = np.concatenate([st[rng.integers(0, len(st), size=len(st))] for st in strata])
        t_b = ti_arr[chosen]
        diffs_f1[b_i] = _f1_from_pairs(t_b, pa_arr[chosen]) - _f1_from_pairs(t_b, pb_arr[chosen])
        diffs_ce[b_i] = float(cea_arr[chosen].mean() - ceb_arr[chosen].mean())

    return dict(
        point_diff_f1=point_diff_f1,
        ci95_f1=[float(np.quantile(diffs_f1, 0.025)), float(np.quantile(diffs_f1, 0.975))],
        point_diff_ce=point_diff_ce,
        ci95_ce=[float(np.quantile(diffs_ce, 0.025)), float(np.quantile(diffs_ce, 0.975))],
        frac_pos_f1=float(np.mean(diffs_f1 > 0)),
        frac_neg_f1=float(np.mean(diffs_f1 < 0)),
    )


def summarize_expand_arm_dict(arm_dict: dict, classes: list[str], label_key: str, active_pairs: list[tuple[str, str]],
                              *, include_url_diag: bool = False, n_boot: int = 5000) -> dict:
    regimes = {
        'all_12': lambda r: True,
        'intra_tls_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'intra_tls',
        'cross_transport_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) != 'intra_tls',
        'ss_to_tls_3': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'ss_to_tls',
        'tls_to_ss_3': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'tls_to_ss',
    }
    scores, filtered = {}, {}
    for rname, pfn in regimes.items():
        scores[rname], filtered[rname] = {}, {}
        for arm, recs in arm_dict.items():
            sub = _match_to_regime_pairs(recs, pfn, active_pairs)
            filtered[rname][arm] = sub
            if sub:
                scores[rname][arm] = score_predictions(sub, classes, label_key, include_url_diag=include_url_diag)

    pg_boot = {}
    for rname in ('all_12', 'intra_tls_6', 'cross_transport_6'):
        pg_boot[rname] = {}
        fmap = filtered[rname]
        if 'PG-SupCon' in fmap and fmap['PG-SupCon']:
            for comp in ('PT-SupCon', 'P', 'PT', 'A-SUP', 'B-SUP', 'Robust-LR'):
                if comp in fmap and fmap[comp] and len(fmap[comp]) == len(fmap['PG-SupCon']):
                    pg_boot[rname][f'PG-SupCon_vs_{comp}'] = paired_bootstrap_expand(
                        fmap['PG-SupCon'], fmap[comp], classes, label_key, n_boot=n_boot,
                    )

    pairwise = {}
    for sp, tp in active_pairs:
        pkey = f'{sp}->{tp}'
        pairwise[pkey] = {}
        for arm, recs in arm_dict.items():
            sub = [
                r for r in recs
                if (r['source_protocol'] == sp and r['target_protocol'] == tp)
                or (r['source_protocol'] == '' and r['target_protocol'] == tp)
            ]
            if sub:
                sc = score_predictions(sub, classes, label_key, include_url_diag=include_url_diag)
                pairwise[pkey][arm] = dict(
                    macro_f1=sc['macro_f1'], accuracy=sc['accuracy'], ce=sc['ce'],
                    top3_accuracy=sc.get('top3_accuracy'),
                )
    return dict(scores=scores, pg_supcon_bootstrap=pg_boot, pairwise=pairwise)


def run_suite_family(*, suite_tag: str, store: ExpandedV2PlusStore, pool: V2PlusModelPool,
                     source_train_by_proto: dict, target_adapt_pool_by_proto: dict,
                     classes_by_task: dict, subsets_by_task: dict, donor_mode: str,
                     active_pairs: list[tuple[str, str]], stage_a_dir: Path, stage_b_dir: Path,
                     alpha_by_k: dict[int, float], smoke: bool = False) -> dict:
    """Train Stage A, Stage B (K=0, Target-FT, Proto-CoFT, Src+Tgt-LP, B-SUP, Robust-LR) for one suite."""
    active_sources = sorted({a for a, _ in active_pairs})
    active_targets = sorted({b for _, b in active_pairs})
    stage_a_arms = ('Full-P', 'Full-PostSSL', 'Hybrid-PG-SupCon', 'Post-PT-SupCon')
    stage_a_steps = 2 if smoke else STAGE_A_STEPS
    dom_classes = classes_by_task['DOM']

    source_bundles = {}
    target_pool_proj = {}
    for sp in active_sources:
        sb = prepare_expand_source_bundle(
            store, sp, source_train_by_proto[sp], dom_classes, donor_mode=donor_mode, include_pre=True, device='cuda:0'
        )
        source_bundles[sp] = sb
        for tp in sorted({b for a, b in active_pairs if a == sp}):
            target_pool_proj[(sp, tp)] = project_expand_target_rows(
                store, tp, target_adapt_pool_by_proto[tp], sb, role='target_train', split='train', device='cuda:0'
            )

    # 1. Stage A pretraining
    stage_a_assets = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        for arm_full in stage_a_arms:
            arm_s = ARM_SHORT[arm_full]
            pa = stage_a_dir / f'{suite_tag}_stage_a_{sp}_{arm_s}.pt.gz'
            if pa.exists():
                asset = load_ckpt_gz(pa)
            else:
                asset = run_expand_stage_a(pool, sb, 'V2Plus', arm_full, seed=SEED, steps=stage_a_steps)
                save_ckpt_gz(pa, asset, fp16_keys=('backbone_state',))
                print(f'[{suite_tag}] Stage A {sp} {arm_s}: {asset["seconds"]:.1f}s, loss={asset["final_loss"]:.3f}', flush=True)
            stage_a_assets[(sp, arm_s)] = asset

    # 2. K=0 Source Stage B across tasks + A-SUP backbone extraction
    hp0 = _expand_ft_hparams(0.0, smoke=smoke)
    k0_paths = {}
    for sp in active_sources:
        sb = source_bundles[sp]
        for task_key, classes in classes_by_task.items():
            label_key = 'domain' if task_key == 'DOM' else 'url'
            p_sup = stage_b_dir / f'{suite_tag}_k0_{sp}_A-SUP_{task_key}.pt.gz'
            if p_sup.exists() and task_key == 'DOM' and (sp, 'A-SUP') not in stage_a_assets:
                pass
            if not p_sup.exists():
                sup_res = run_expand_target_ft(
                    pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                    classes, label_key, variant='V2Plus', init_asset=None, use_proto_init=False,
                    seed=SEED, joint_epochs=hp0['scratch_epochs'], lr_head=hp0['lr_head'], wd_joint=hp0['wd_joint'],
                )
                if task_key == 'DOM':
                    bb_only = {k: v for k, v in sup_res['full_state'].items() if not k.startswith(('head.', 'ptt_backbone.aggregator.'))}
                    pa_sup = stage_a_dir / f'{suite_tag}_stage_a_{sp}_A-SUP.pt.gz'
                    if not pa_sup.exists():
                        save_ckpt_gz(pa_sup, dict(backbone_state=bb_only), fp16_keys=('backbone_state',))
                save_ckpt_gz(p_sup, dict(full_state=sup_res['full_state']), fp16_keys=('full_state',))
            elif task_key == 'DOM':
                pa_sup = stage_a_dir / f'{suite_tag}_stage_a_{sp}_A-SUP.pt.gz'
                if not pa_sup.exists():
                    loaded = load_ckpt_gz(p_sup)
                    bb_only = {k: v for k, v in loaded['full_state'].items() if not k.startswith(('head.', 'ptt_backbone.aggregator.'))}
                    save_ckpt_gz(pa_sup, dict(backbone_state=bb_only), fp16_keys=('backbone_state',))
            if task_key == 'DOM':
                stage_a_assets[(sp, 'A-SUP')] = load_ckpt_gz(stage_a_dir / f'{suite_tag}_stage_a_{sp}_A-SUP.pt.gz')
            k0_paths[(sp, 'A-SUP', task_key)] = p_sup

            for arm_full in stage_a_arms:
                arm_s = ARM_SHORT[arm_full]
                pb = stage_b_dir / f'{suite_tag}_k0_{sp}_{arm_s}_{task_key}.pt.gz'
                if not pb.exists():
                    bres = run_expand_target_ft(
                        pool, sb['train_rows'], sb['train_post'], sb['codec'], sb['bn_stats'],
                        classes, label_key, variant='V2Plus', init_asset=stage_a_assets[(sp, arm_s)],
                        use_proto_init=True, seed=SEED,
                        warmup_epochs=hp0['warmup_epochs'], joint_epochs=hp0['joint_epochs'],
                        lr_warmup=hp0['lr_warmup'], wd_warmup=hp0['wd_warmup'],
                        lr_backbone=hp0['lr_backbone'], lr_head=hp0['lr_head'],
                        wd_joint=hp0['wd_joint'], l2sp_alpha=hp0['l2sp_alpha'],
                    )
                    save_ckpt_gz(pb, dict(full_state=bres['full_state']), fp16_keys=('full_state',))
                k0_paths[(sp, arm_s, task_key)] = pb

    # 3. Frozen embeddings + Src+Tgt-LP probes + Robust-178-LR
    all_transfer_arms = ('P', 'PT', 'PG-SupCon', 'PT-SupCon', 'A-SUP')
    emb_src = {}
    emb_tgt = {}
    lp_probes = {}
    lr178_probes = {}

    raw178_src = {
        sp: np.stack([
            store.get_v2plus_features(
                r['session_id'], 'post',
                ReadCapability('Full-SUP', tuple(r['session_id'] for r in source_bundles[sp]['train_rows']), (), ()),
                'B', 'train', 'source_train'
            )['raw178']
            for r in source_bundles[sp]['train_rows']
        ], axis=0)
        for sp in active_sources
    }
    raw178_tgt_pool = {
        tp: np.stack([
            store.get_v2plus_features(
                r['session_id'], 'post',
                ReadCapability('Full-SUP', tuple(r['session_id'] for r in target_adapt_pool_by_proto[tp]), (), ()),
                'B', 'train', 'target_train'
            )['raw178']
            for r in target_adapt_pool_by_proto[tp]
        ], axis=0)
        for tp in active_targets
    }
    tgt_pool_idx = {tp: {r['session_id']: i for i, r in enumerate(target_adapt_pool_by_proto[tp])} for tp in active_targets}

    for sp in active_sources:
        sb = source_bundles[sp]
        for arm_s in all_transfer_arms:
            emb_src[(sp, arm_s)] = extract_v2plus_frozen_embeddings(
                pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'],
                sb['train_post'], variant='V2Plus',
            )
            for _, tp in [p for p in active_pairs if p[0] == sp]:
                emb_tgt[(sp, tp, arm_s)] = extract_v2plus_frozen_embeddings(
                    pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'],
                    target_pool_proj[(sp, tp)]['post'], variant='V2Plus',
                )
        for task_key, classes in classes_by_task.items():
            label_key = 'domain' if task_key == 'DOM' else 'url'
            for arm_s in all_transfer_arms:
                w0 = _fit_lr_probe_weights(sb['train_rows'], emb_src[(sp, arm_s)], classes, label_key, 1e-2)
                for _, tp in [p for p in active_pairs if p[0] == sp]:
                    lp_probes[(task_key, 0, 'k0', sp, tp, arm_s)] = w0
            lr178_probes[(task_key, 0, 'k0', sp)] = _fit_lr_probe_weights(
                sb['train_rows'], transform_robust_stat(raw178_src[sp], sb['v2p_scaler']['dist']),
                classes, label_key, 1e-1,
            )

    # 4. Few-shot Target-FT & Proto-CoFT & B-SUP
    coft_src_cache = {
        sp: precompute_expand_coft_source(
            source_bundles[sp]['train_rows'], source_bundles[sp]['train_post'],
            pool.acquire('V2Plus', len(dom_classes), source_bundles[sp]['codec'], source_bundles[sp]['bn_stats']).ptt_backbone,
            microbatch=4096, device='cuda:0',
        )
        for sp in active_sources
    }

    ft_paths = {}
    scratch_meta = {}
    for task_key, k_dict in subsets_by_task.items():
        classes = classes_by_task[task_key]
        label_key = 'domain' if task_key == 'DOM' else 'url'
        for k_budget, sub_list in k_dict.items():
            shots_per_cls = float(k_budget) / float(len(classes))
            hp = _expand_ft_hparams(shots_per_cls, smoke=smoke)
            alpha_tgt = float(hp['coft_alpha'])
            for sub_idx, sub in enumerate(sub_list):
                sid_tag = sub['subset_id']
                for sp, tp in active_pairs:
                    sb = source_bundles[sp]
                    sub_rows = sub['selector'](tp)
                    idx_map = target_pool_proj[(sp, tp)]['row_index']
                    idx_sub = [idx_map[r['session_id']] for r in sub_rows]

                    # LP probes & Robust-LR on combined Src + Tgt(K)
                    sub_tgt_idx = [tgt_pool_idx[tp][r['session_id']] for r in sub_rows]
                    comb_rows = sb['train_rows'] + sub_rows
                    x178_comb = np.concatenate([
                        transform_robust_stat(raw178_src[sp], sb['v2p_scaler']['dist']),
                        transform_robust_stat(raw178_tgt_pool[tp][sub_tgt_idx], sb['v2p_scaler']['dist']),
                    ], axis=0)
                    lr178_probes[(task_key, k_budget, sid_tag, sp, tp)] = _fit_lr_probe_weights(
                        comb_rows, x178_comb, classes, label_key, 1e-1,
                    )
                    for arm_s in all_transfer_arms:
                        x_comb = np.concatenate([emb_src[(sp, arm_s)], emb_tgt[(sp, tp, arm_s)][idx_sub]], axis=0)
                        lp_probes[(task_key, k_budget, sid_tag, sp, tp, arm_s)] = _fit_lr_probe_weights(
                            comb_rows, x_comb, classes, label_key, 1e-2,
                        )

                    # Neural FT/CoFT (subset 0 only for large K>=39 URL/DOM budgets to keep runtime bounded)
                    if k_budget >= 39 and sub_idx > 0:
                        continue
                    sub_post = slice_v2plus_side(target_pool_proj[(sp, tp)]['post'], idx_sub, device='cuda:0')

                    for arm_s in ('PG-SupCon', 'PT-SupCon', 'P', 'PT'):
                        pf = stage_b_dir / f'{suite_tag}_tft_{task_key}_k{k_budget}_{sid_tag}_{sp}_to_{tp}_{arm_s}.pt.gz'
                        if not pf.exists():
                            res_f = run_expand_target_ft(
                                pool, sub_rows, sub_post, sb['codec'], sb['bn_stats'],
                                classes, label_key, variant='V2Plus', init_asset=stage_a_assets[(sp, arm_s)],
                                use_proto_init=True, seed=SEED,
                                warmup_epochs=hp['warmup_epochs'], joint_epochs=hp['joint_epochs'],
                                lr_warmup=hp['lr_warmup'], wd_warmup=hp['wd_warmup'],
                                lr_backbone=hp['lr_backbone'], lr_head=hp['lr_head'],
                                wd_joint=hp['wd_joint'], l2sp_alpha=hp['l2sp_alpha'],
                            )
                            save_ckpt_gz(pf, dict(full_state=res_f['full_state']), fp16_keys=('full_state',))
                        ft_paths[('Target-FT', task_key, k_budget, sid_tag, sp, tp, arm_s)] = pf

                    for arm_s in ('PG-SupCon', 'PT-SupCon', 'P', 'A-SUP'):
                        pc = stage_b_dir / f'{suite_tag}_coft_{task_key}_k{k_budget}_{sid_tag}_{sp}_to_{tp}_{arm_s}.pt.gz'
                        if not pc.exists():
                            res_c = run_expand_proto_coft(
                                pool, sb['train_rows'], sb['train_post'], sub_rows, sub_post,
                                sb['codec'], sb['bn_stats'], classes, label_key, variant='V2Plus',
                                init_asset=stage_a_assets[(sp, arm_s)], alpha_target=alpha_tgt,
                                seed=SEED, warmup_steps=hp['coft_warmup'], joint_steps=hp['coft_joint'],
                                lr_warmup=hp['lr_warmup'], wd_warmup=hp['wd_warmup'],
                                lr_backbone=hp['lr_backbone'], lr_head=hp['lr_head'],
                                wd_joint=hp['wd_joint'], l2sp_alpha=hp['l2sp_alpha'],
                                cached_src_batches=coft_src_cache[sp],
                            )
                            save_ckpt_gz(pc, dict(full_state=res_c['full_state']), fp16_keys=('full_state',))
                        ft_paths[('Proto-CoFT', task_key, k_budget, sid_tag, sp, tp, arm_s)] = pc

                # B-SUP scratch per target protocol
                if k_budget >= 39 and sub_idx > 0:
                    continue
                for tp in active_targets:
                    sub_rows = sub['selector'](tp)
                    ps = stage_b_dir / f'{suite_tag}_scratch_{task_key}_k{k_budget}_{sid_tag}_{tp}.pt.gz'
                    tsb = prepare_expand_scratch_train(store, tp, sub_rows, device='cuda:0')
                    if not ps.exists():
                        res_s = run_expand_target_ft(
                            pool, sub_rows, tsb['post'], tsb['codec'], tsb['bn_stats'],
                            classes, label_key, variant='V2Plus', init_asset=None, use_proto_init=False,
                            seed=SEED, joint_epochs=hp['scratch_epochs'], lr_head=hp['lr_head'], wd_joint=hp['wd_joint'],
                        )
                        save_ckpt_gz(ps, dict(full_state=res_s['full_state']), fp16_keys=('full_state',))
                    scratch_meta[(tp, task_key, k_budget, sid_tag)] = (tsb, ps, sub_rows)

    return dict(
        suite_tag=suite_tag,
        source_bundles=source_bundles,
        stage_a_assets=stage_a_assets,
        k0_paths=k0_paths,
        ft_paths=ft_paths,
        scratch_meta=scratch_meta,
        lp_probes=lp_probes,
        lr178_probes=lr178_probes,
        all_transfer_arms=all_transfer_arms,
        classes_by_task=classes_by_task,
        subsets_by_task=subsets_by_task,
    )


def evaluate_suite_sealed(trained: dict, *, store: ExpandedV2PlusStore, pool: V2PlusModelPool,
                          test_rows_by_proto: dict, active_pairs: list[tuple[str, str]],
                          eval_tag: str = '', smoke: bool = False) -> dict:
    """Evaluate sealed target_test rows on a trained suite and summarize with bootstrap CIs."""
    _require(store.models_sealed is True, 'store must be sealed before evaluate_suite_sealed')
    classes_by_task = trained['classes_by_task']
    subsets_by_task = trained['subsets_by_task']
    source_bundles = trained['source_bundles']
    stage_a_assets = trained['stage_a_assets']
    all_transfer_arms = trained['all_transfer_arms']

    target_test_proj = {}
    for sp, tp in active_pairs:
        target_test_proj[(sp, tp)] = project_expand_target_rows(
            store, tp, test_rows_by_proto[tp], source_bundles[sp], role='target_test', split='test', device='cuda:0'
        )
    raw178_test = {
        tp: prepare_expand_raw178_and_probs(test_rows_by_proto[tp], store, 'test', 'target_test')
        for tp in sorted({b for _, b in active_pairs})
    }

    collected = defaultdict(lambda: defaultdict(list))
    k0_sid = f'{eval_tag or trained["suite_tag"]}_k0'
    for sp, tp in active_pairs:
        sb = source_bundles[sp]
        t_proj = target_test_proj[(sp, tp)]
        t_rows, t_post = t_proj['rows'], t_proj['post']
        x178_test = transform_robust_stat(raw178_test[tp], sb['v2p_scaler']['dist'])
        test_embs = {
            arm_s: extract_v2plus_frozen_embeddings(
                pool, stage_a_assets[(sp, arm_s)]['backbone_state'], sb['codec'], sb['bn_stats'], t_post, variant='V2Plus'
            )
            for arm_s in all_transfer_arms
        }

        for task_key, classes in classes_by_task.items():
            # K=0
            preds_lr0 = _score_lr_probe_weights(trained['lr178_probes'][(task_key, 0, 'k0', sp)], t_rows, x178_test)
            for mode in ('Target-FT', 'Proto-CoFT', 'Src+Tgt-LP'):
                collected[(mode, task_key, 0)]['Robust-LR'].extend(_make_pred_meta(preds_lr0, sp, tp, k0_sid, 0))

            for arm_s in all_transfer_arms:
                ckpt0 = _to_fp32_state(load_ckpt_gz(trained['k0_paths'][(sp, arm_s, task_key)])['full_state'])
                preds_k0 = predict_v2plus_from_checkpoint(
                    pool, ckpt0, sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant='V2Plus'
                )
                collected[('Target-FT', task_key, 0)][arm_s].extend(_make_pred_meta(preds_k0, sp, tp, k0_sid, 0))
                collected[('Proto-CoFT', task_key, 0)][arm_s].extend(_make_pred_meta(preds_k0, sp, tp, k0_sid, 0))
                preds_lp0 = _score_lr_probe_weights(trained['lp_probes'][(task_key, 0, 'k0', sp, tp, arm_s)], t_rows, test_embs[arm_s])
                collected[('Src+Tgt-LP', task_key, 0)][arm_s].extend(_make_pred_meta(preds_lp0, sp, tp, k0_sid, 0))

            # Few-shot K>0
            for k_budget, sub_list in subsets_by_task.get(task_key, {}).items():
                for sub_idx, sub in enumerate(sub_list):
                    sid_tag = sub['subset_id']
                    preds_lr = _score_lr_probe_weights(trained['lr178_probes'][(task_key, k_budget, sid_tag, sp, tp)], t_rows, x178_test)
                    for mode in ('Target-FT', 'Proto-CoFT', 'Src+Tgt-LP'):
                        if k_budget >= 39 and sub_idx > 0 and mode != 'Src+Tgt-LP':
                            continue
                        collected[(mode, task_key, k_budget)]['Robust-LR'].extend(_make_pred_meta(preds_lr, sp, tp, sid_tag, k_budget))

                    for arm_s in all_transfer_arms:
                        preds_lp = _score_lr_probe_weights(trained['lp_probes'][(task_key, k_budget, sid_tag, sp, tp, arm_s)], t_rows, test_embs[arm_s])
                        collected[('Src+Tgt-LP', task_key, k_budget)][arm_s].extend(_make_pred_meta(preds_lp, sp, tp, sid_tag, k_budget))

                    if k_budget >= 39 and sub_idx > 0:
                        continue
                    for arm_s in ('PG-SupCon', 'PT-SupCon', 'P', 'PT'):
                        ckpt_f = _to_fp32_state(load_ckpt_gz(trained['ft_paths'][('Target-FT', task_key, k_budget, sid_tag, sp, tp, arm_s)])['full_state'])
                        preds_f = predict_v2plus_from_checkpoint(pool, ckpt_f, sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant='V2Plus')
                        collected[('Target-FT', task_key, k_budget)][arm_s].extend(_make_pred_meta(preds_f, sp, tp, sid_tag, k_budget))
                    for arm_s in ('PG-SupCon', 'PT-SupCon', 'P', 'A-SUP'):
                        ckpt_c = _to_fp32_state(load_ckpt_gz(trained['ft_paths'][('Proto-CoFT', task_key, k_budget, sid_tag, sp, tp, arm_s)])['full_state'])
                        preds_c = predict_v2plus_from_checkpoint(pool, ckpt_c, sb['codec'], sb['bn_stats'], classes, t_rows, t_post, variant='V2Plus')
                        collected[('Proto-CoFT', task_key, k_budget)][arm_s].extend(_make_pred_meta(preds_c, sp, tp, sid_tag, k_budget))

    # Scratch B-SUP evaluation
    for (tp, task_key, k_budget, sid_tag), (tsb, ps_path, _) in trained['scratch_meta'].items():
        classes = classes_by_task[task_key]
        t_proj = project_expand_target_rows(store, tp, test_rows_by_proto[tp], tsb, role='target_test', split='test', device='cuda:0')
        ckpt_s = _to_fp32_state(load_ckpt_gz(ps_path)['full_state'])
        preds_s = predict_v2plus_from_checkpoint(pool, ckpt_s, tsb['codec'], tsb['bn_stats'], classes, t_proj['rows'], t_proj['post'], variant='V2Plus')
        for mode in ('Target-FT', 'Proto-CoFT'):
            collected[(mode, task_key, k_budget)]['B-SUP'].extend(_make_pred_meta(preds_s, '', tp, sid_tag, k_budget))

    n_boot = 200 if smoke else 5000
    summarized, pairwise_tables = {}, {}
    for (mode_tag, task_key, k_budget), arm_dict in sorted(collected.items()):
        classes = classes_by_task[task_key]
        label_key = 'domain' if task_key == 'DOM' else 'url'
        res = summarize_expand_arm_dict(
            arm_dict, classes, label_key, active_pairs, include_url_diag=(task_key == 'URL'), n_boot=n_boot,
        )
        key_str = f'{mode_tag}__{task_key}__k{k_budget}'
        summarized[key_str] = dict(scores=res['scores'], pg_supcon_bootstrap=res['pg_supcon_bootstrap'])
        pairwise_tables[key_str] = res['pairwise']

    return dict(
        suite_tag=eval_tag or trained['suite_tag'],
        summarized=summarized,
        pairwise_tables=pairwise_tables,
        raw_predictions=collected,
    )


def run_expand_suite(*, out_dir: Path = OUT_ROOT, smoke: bool = False, keep_stage_b: bool = False) -> dict:
    started = perf_counter()
    torch.backends.cuda.matmul.allow_tf32 = False
    out_dir = Path(out_dir)
    stage_a_dir = out_dir / 'ckpt_stage_a'
    stage_b_dir = out_dir / 'stage_b_tmp'
    stage_a_dir.mkdir(parents=True, exist_ok=True)
    stage_b_dir.mkdir(parents=True, exist_ok=True)

    expand_root = out_dir.parent
    assert_disk_budget(expand_root)

    store = ExpandedV2PlusStore()
    pool = V2PlusModelPool(out_dir / 'tmp_templates', device='cuda:0')

    x1 = build_x1_detailed_suite(store)
    x2 = build_x2_unified_suite(store)
    x3 = build_x3_broad_suites(store, x2['dom_classes'])

    if smoke:
        active_pairs = [('shadowsocks', 'vless'), ('vless', 'shadowsocks')]
        x1_subs = {'DOM': {14: x1['subsets'][14][:1]}}
        x2_subs = {'DOM': {14: x2['subsets_dom'][14][:1]}, 'URL': {39: x2['subsets_url'][39][:1]}}
        x3b_fold_names = ('fold0',)
    else:
        active_pairs = [(a, b) for a in PROTOCOLS for b in PROTOCOLS if a != b]
        x1_subs = {'DOM': {14: x1['subsets'][14][:2], 28: x1['subsets'][28][:1], 56: x1['subsets'][56]}}
        x2_subs = {'DOM': {14: x2['subsets_dom'][14][:2], 28: x2['subsets_dom'][28][:1], 39: x2['subsets_dom'][39][:1]}, 'URL': {39: x2['subsets_url'][39][:1]}}
        x3b_fold_names = ('fold0', 'fold1')

    print(f'[V2+ Expand] Phase 1 Training (smoke={smoke}, pairs={len(active_pairs)})...', flush=True)
    tr_x1 = run_suite_family(
        suite_tag='x1_dom14', store=store, pool=pool,
        source_train_by_proto=x1['source_train'], target_adapt_pool_by_proto=x1['target_pool'],
        classes_by_task={'DOM': x1['classes']}, subsets_by_task=x1_subs, donor_mode=x1['donor_mode'],
        active_pairs=active_pairs, stage_a_dir=stage_a_dir, stage_b_dir=stage_b_dir,
        alpha_by_k={14: 0.50, 28: 0.60, 56: 0.75}, smoke=smoke,
    )

    tr_x2 = run_suite_family(
        suite_tag='x2_unified', store=store, pool=pool,
        source_train_by_proto=x2['source_train'], target_adapt_pool_by_proto=x2['target_pool'],
        classes_by_task={'DOM': x2['dom_classes'], 'URL': x2['url_classes']}, subsets_by_task=x2_subs,
        donor_mode=x2['donor_mode'], active_pairs=active_pairs, stage_a_dir=stage_a_dir, stage_b_dir=stage_b_dir,
        alpha_by_k={14: 0.50, 28: 0.60, 39: 0.75}, smoke=smoke,
    )

    tr_x3b = {}
    for fname in x3b_fold_names:
        fd = x3['x3b_multi9'][fname]
        x3b_sub = {'DOM': {9: [dict(subset_id=f'{fname}_k9', selector=(lambda rows: lambda tp: rows[tp])(fd['target_train']))]}}
        tr_x3b[fname] = run_suite_family(
            suite_tag=f'x3b_{fname}', store=store, pool=pool,
            source_train_by_proto=fd['source_train'], target_adapt_pool_by_proto=fd['target_train'],
            classes_by_task={'DOM': fd['classes']}, subsets_by_task=x3b_sub, donor_mode=fd['donor_mode'],
            active_pairs=active_pairs, stage_a_dir=stage_a_dir, stage_b_dir=stage_b_dir,
            alpha_by_k={9: 0.50}, smoke=smoke,
        )

    tr_x3c = run_suite_family(
        suite_tag='x3c_broad31', store=store, pool=pool,
        source_train_by_proto=x3['x3c_broad31']['source_train'], target_adapt_pool_by_proto=x3['x3c_broad31']['source_train'],
        classes_by_task={'DOM': x3['x3c_broad31']['dom_classes'], 'URL': x3['x3c_broad31']['url_classes']},
        subsets_by_task={}, donor_mode=x3['x3c_broad31']['donor_mode'],
        active_pairs=active_pairs, stage_a_dir=stage_a_dir, stage_b_dir=stage_b_dir,
        alpha_by_k={}, smoke=smoke,
    )

    pre_seal_audit = store.audit_summary()
    _require(pre_seal_audit['target_pre_reads'] == 0, f'pre-seal leak: {pre_seal_audit}')
    _require(pre_seal_audit['target_test_post_reads'] == 0, f'test leak before seal: {pre_seal_audit}')
    store.seal_models()
    print(f'[V2+ Expand] Phase 2 Sealed Eval ({perf_counter() - started:.1f}s)...', flush=True)

    ev_x1 = evaluate_suite_sealed(tr_x1, store=store, pool=pool, test_rows_by_proto=x1['test_rows'], active_pairs=active_pairs, smoke=smoke)
    ev_x2 = evaluate_suite_sealed(tr_x2, store=store, pool=pool, test_rows_by_proto=x2['test_rows'], active_pairs=active_pairs, smoke=smoke)

    # X3a: evaluate X2 DOM14 models directly on Broad-Shared14 cross-day unseen-homepage test rows
    tr_x2_dom_only = dict(tr_x2)
    tr_x2_dom_only['classes_by_task'] = {'DOM': x2['dom_classes']}
    tr_x2_dom_only['subsets_by_task'] = {'DOM': {k: x2_subs['DOM'][k] for k in x2_subs['DOM'] if k in (14, 39)}}
    tr_x2_dom_only['scratch_meta'] = {k: v for k, v in tr_x2['scratch_meta'].items() if k[1] == 'DOM' and k[2] in (14, 39)}
    ev_x3a = evaluate_suite_sealed(
        tr_x2_dom_only, store=store, pool=pool, test_rows_by_proto=x3['x3a_shared14']['test_rows'],
        active_pairs=active_pairs, eval_tag='x3a_broad_shared14', smoke=smoke,
    )

    # X3b: combine fold0 + fold1 predictions on unseen URLs
    x3b_merged = defaultdict(lambda: defaultdict(list))
    x3b_classes = x3['x3b_multi9']['fold0']['classes']
    for fname in x3b_fold_names:
        evf = evaluate_suite_sealed(
            tr_x3b[fname], store=store, pool=pool, test_rows_by_proto=x3['x3b_multi9'][fname]['target_test'],
            active_pairs=active_pairs, smoke=smoke,
        )
        for key_tuple, adict in evf['raw_predictions'].items():
            for arm_s, recs in adict.items():
                x3b_merged[key_tuple][arm_s].extend(recs)
    ev_x3b_sum, ev_x3b_pw = {}, {}
    for (mode_tag, task_key, k_budget), arm_dict in sorted(x3b_merged.items()):
        res = summarize_expand_arm_dict(arm_dict, x3b_classes, 'domain', active_pairs, n_boot=200 if smoke else 5000)
        kstr = f'{mode_tag}__{task_key}__k{k_budget}'
        ev_x3b_sum[kstr] = dict(scores=res['scores'], pg_supcon_bootstrap=res['pg_supcon_bootstrap'])
        ev_x3b_pw[kstr] = res['pairwise']

    ev_x3c = evaluate_suite_sealed(
        tr_x3c, store=store, pool=pool, test_rows_by_proto=x3['x3c_broad31']['test_rows'],
        active_pairs=active_pairs, smoke=smoke,
    )

    final_audit = store.audit_summary()
    _require(final_audit['target_pre_reads'] == 0, 'FINAL AUDIT FAILURE: target_pre_reads != 0')

    peak_dir_mb = dir_size_mb(expand_root)
    if not keep_stage_b and stage_b_dir.exists():
        shutil.rmtree(stage_b_dir)
    final_free_gb, final_dir_mb = assert_disk_budget(expand_root)
    peak_vram = float(torch.cuda.max_memory_allocated() / (1024.0 ** 2)) if torch.cuda.is_available() else 0.0

    summary = dict(
        experiment='ProxyTracer-V2Plus-Expanded-DOM14-URL39-Broad41',
        smoke=bool(smoke),
        seed=SEED,
        total_seconds=perf_counter() - started,
        peak_vram_mb=peak_vram,
        disk_audit=dict(
            peak_expand_dir_mb=round(peak_dir_mb, 2),
            final_expand_dir_mb=round(final_dir_mb, 2),
            workspace_free_gb=round(final_free_gb, 2),
            stage_b_cleaned=not keep_stage_b,
        ),
        active_pairs=[f'{a}->{b}' for a, b in active_pairs],
        pre_seal_audit=pre_seal_audit,
        final_audit=final_audit,
        cohorts=dict(
            x1_dom14_classes=x1['classes'],
            x2_dom14_classes=x2['dom_classes'],
            x2_url39_classes=x2['url_classes'],
            x3a_shared14_classes=x3['x3a_shared14']['classes'],
            x3b_multi9_classes=x3b_classes,
            x3c_dom31_classes=x3['x3c_broad31']['dom_classes'],
            x3c_url41_classes=x3['x3c_broad31']['url_classes'],
        ),
        suites=dict(
            x1_detailed_dom14=dict(summarized=ev_x1['summarized'], pairwise_tables=ev_x1['pairwise_tables']),
            x2_unified=dict(summarized=ev_x2['summarized'], pairwise_tables=ev_x2['pairwise_tables']),
            x3a_broad_shared14=dict(summarized=ev_x3a['summarized'], pairwise_tables=ev_x3a['pairwise_tables']),
            x3b_broad_multi9=dict(summarized=ev_x3b_sum, pairwise_tables=ev_x3b_pw),
            x3c_broad31=dict(summarized=ev_x3c['summarized'], pairwise_tables=ev_x3c['pairwise_tables']),
        ),
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[V2+ Expand] Done in {summary["total_seconds"]:.1f}s | peak_vram={peak_vram:.1f} MiB | '
          f'peak_disk={peak_dir_mb:.1f} MB -> final_disk={final_dir_mb:.1f} MB | F: free={final_free_gb:.2f} GB', flush=True)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--out-dir', type=str, default='')
    parser.add_argument('--keep-stage-b', action='store_true')
    args = parser.parse_args()
    out_dir = Path(args.out_dir) if args.out_dir else (OUT_ROOT.parent / ('smoke-01' if args.smoke else 'run-01'))
    run_expand_suite(out_dir=out_dir, smoke=args.smoke, keep_stage_b=args.keep_stage_b)


if __name__ == '__main__':
    main()
