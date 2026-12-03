"""Scoring, regime breakdown (All / Intra-TLS / Cross-Transport), and cluster bootstrap for T1."""
from __future__ import annotations

import math
import numpy as np

from eval.proxytracer_ptt_q5_fr_ablation.scoring import _log_softmax, score_predictions

from . import INTRA_TLS_PROTOCOLS


def regime_of_pair(source_proto, target_proto):
    """Classify directed pair into 'intra_tls', 'ss_to_tls', or 'tls_to_ss'."""
    if source_proto in INTRA_TLS_PROTOCOLS and target_proto in INTRA_TLS_PROTOCOLS:
        return 'intra_tls'
    if source_proto == 'shadowsocks':
        return 'ss_to_tls'
    return 'tls_to_ss'


def aggregate_prediction_records(records, classes, label_key, *, include_url_diag=False):
    """Compute overall macro/acc/CE/Brier on a collection of T1 prediction rows."""
    if not records:
        return dict(n=0, macro_f1=float('nan'), accuracy=float('nan'), balanced_accuracy=float('nan'),
                    ce=float('nan'), brier=float('nan'))
    return score_predictions(records, classes, label_key, include_url_diag=include_url_diag)


def paired_bootstrap_t1(records_a, records_b, classes, label_key, *, n_boot=10000, seed=20261203):
    """Domain-stratified URL-cluster bootstrap matching records by (pair, subset_id, session_id)."""
    def _key(r):
        return (r.get('source_protocol', ''), r.get('target_protocol', ''), r.get('subset_id', ''), r['session_id'])

    by_a = {_key(r): r for r in records_a}
    by_b = {_key(r): r for r in records_b}
    keys = sorted(by_a)
    if set(keys) != set(by_b) or not keys:
        raise ValueError('T1 bootstrap: prediction keys must match and be nonempty')

    class_to_idx = {c: i for i, c in enumerate(classes)}
    k = len(classes)

    dom_contents = {}
    content_items = {}
    for key in keys:
        ra = by_a[key]
        rb = by_b[key]
        dom = ra['domain']
        cid = ra['content_id']
        dom_contents.setdefault(dom, set()).add(cid)
        ti = class_to_idx[ra['domain'] if label_key == 'domain' else ra['content_id']]
        pa = int(np.argmax(ra['logits']))
        pb = int(np.argmax(rb['logits']))
        cea = float(-_log_softmax(ra['logits'])[ti])
        ceb = float(-_log_softmax(rb['logits'])[ti])
        content_items.setdefault(cid, []).append((ti, pa, pb, cea, ceb))

    dom_list = [(dom, sorted(cids)) for dom, cids in sorted(dom_contents.items())]
    cids_all = sorted(content_items)
    cid_to_idx = {cid: i for i, cid in enumerate(cids_all)}
    cm_a_cid = np.zeros((len(cids_all), k, k), dtype=np.int64)
    cm_b_cid = np.zeros((len(cids_all), k, k), dtype=np.int64)
    ce_a_cid = np.zeros(len(cids_all), dtype=np.float64)
    ce_b_cid = np.zeros(len(cids_all), dtype=np.float64)
    n_cid = np.zeros(len(cids_all), dtype=np.int64)
    for cid, items in content_items.items():
        ci = cid_to_idx[cid]
        for ti, pa, pb, cea, ceb in items:
            cm_a_cid[ci, ti, pa] += 1
            cm_b_cid[ci, ti, pb] += 1
            ce_a_cid[ci] += cea
            ce_b_cid[ci] += ceb
            n_cid[ci] += 1

    strata = [np.asarray([cid_to_idx[c] for c in cids], dtype=np.int64) for _, cids in dom_list]

    def _macro_f1(cm):
        tp = np.diag(cm).astype(np.float64)
        fp = cm.sum(axis=0) - tp
        fn = cm.sum(axis=1) - tp
        denom = 2 * tp + fp + fn
        f1 = np.where(denom > 0, 2 * tp / np.maximum(denom, 1.0), 0.0)
        return float(f1.mean())

    point_diff_f1 = _macro_f1(cm_a_cid.sum(axis=0)) - _macro_f1(cm_b_cid.sum(axis=0))
    point_diff_ce = float(ce_a_cid.sum() / n_cid.sum() - ce_b_cid.sum() / n_cid.sum())

    rng = np.random.default_rng(seed)
    diffs_f1 = np.empty(n_boot, dtype=np.float64)
    diffs_ce = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        chosen = np.concatenate([st[rng.integers(0, len(st), size=len(st))] for st in strata])
        diffs_f1[b] = _macro_f1(cm_a_cid[chosen].sum(axis=0)) - _macro_f1(cm_b_cid[chosen].sum(axis=0))
        tot_n = float(n_cid[chosen].sum())
        diffs_ce[b] = float((ce_a_cid[chosen].sum() - ce_b_cid[chosen].sum()) / tot_n)

    return dict(
        point_diff_f1=point_diff_f1,
        ci95_f1=[float(np.quantile(diffs_f1, 0.025)), float(np.quantile(diffs_f1, 0.975))],
        point_diff_ce=point_diff_ce,
        ci95_ce=[float(np.quantile(diffs_ce, 0.025)), float(np.quantile(diffs_ce, 0.975))],
        frac_pos_f1=float(np.mean(diffs_f1 > 0)),
        frac_neg_f1=float(np.mean(diffs_f1 < 0)),
    )


def _match_to_regime_pairs(recs, pred_fn, active_pairs):
    """Filter records by regime; expand target-only rows (source_protocol=='') over active_pairs so B-SUP matches regime weights."""
    out = []
    for r in recs:
        if r.get('source_protocol', ''):
            if pred_fn(r):
                out.append(r)
        else:
            tp = r['target_protocol']
            for sp, pair_tp in active_pairs:
                if pair_tp == tp:
                    cand = dict(r)
                    cand['source_protocol'] = sp
                    if pred_fn(cand):
                        out.append(cand)
    return out


def summarize_by_regime(records_by_arm, classes, label_key, *, include_url_diag=False, n_boot=5000):
    """Aggregate scores across All 12 pairs, Intra-TLS (6), Cross-Transport (6), SS->TLS (3), TLS->SS (3)."""
    active_pairs = sorted({
        (r['source_protocol'], r['target_protocol'])
        for recs in records_by_arm.values()
        for r in recs
        if r.get('source_protocol', '')
    })
    if not active_pairs:
        protos = ('shadowsocks', 'vless', 'trojan', 'vmess')
        active_pairs = [(a, b) for a in protos for b in protos if a != b]

    regimes = {
        'all_12': lambda r: True,
        'intra_tls_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'intra_tls',
        'cross_transport_6': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) != 'intra_tls',
        'ss_to_tls_3': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'ss_to_tls',
        'tls_to_ss_3': lambda r: regime_of_pair(r['source_protocol'], r['target_protocol']) == 'tls_to_ss',
    }
    summary = {}
    filtered_by_regime = {}
    for rname, pred_fn in regimes.items():
        r_scores = {}
        filtered = {}
        for arm, recs in records_by_arm.items():
            sub = _match_to_regime_pairs(recs, pred_fn, active_pairs)
            filtered[arm] = sub
            if sub:
                r_scores[arm] = aggregate_prediction_records(
                    sub, classes, label_key, include_url_diag=include_url_diag
                )
        summary[rname] = r_scores
        filtered_by_regime[rname] = filtered

    # Pairwise paired bootstrap for P vs {PT, G, A-SUP, B-SUP, Robust-LR} on All-12, Intra-TLS, Cross-Transport
    boot = {}
    if 'P' in records_by_arm and records_by_arm['P']:
        for rname in ('all_12', 'intra_tls_6', 'cross_transport_6'):
            p_recs = filtered_by_regime[rname].get('P', [])
            if not p_recs:
                continue
            boot[rname] = {}
            for base_arm in ('PT', 'G', 'A-SUP', 'B-SUP', 'Robust-LR'):
                b_recs = filtered_by_regime[rname].get(base_arm, [])
                if len(b_recs) == len(p_recs) and p_recs:
                    boot[rname][f'P_vs_{base_arm}'] = paired_bootstrap_t1(
                        p_recs, b_recs, classes, label_key, n_boot=n_boot
                    )
    return dict(scores=summary, bootstrap=boot)
