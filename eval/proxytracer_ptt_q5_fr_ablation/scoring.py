"""Scoring, paired comparisons, bootstrap intervals, and diagnostic metrics for Q5."""
from __future__ import annotations

import math
import numpy as np


def _log_softmax(logits):
    arr = np.asarray(logits, dtype=np.float64)
    m = arr.max(axis=-1, keepdims=True)
    return (arr - m) - np.log(np.exp(arr - m).sum(axis=-1, keepdims=True))


def score_predictions(records, classes, label_key, *, include_url_diag=False):
    """Compute Macro-F1, Accuracy, Balanced Acc, CE (nats), Brier, and per-class metrics."""
    k = len(classes)
    class_to_idx = {c: i for i, c in enumerate(classes)}
    cm = np.zeros((k, k), dtype=np.int64)
    ce_sum = 0.0
    brier_sum = 0.0
    n = len(records)
    top3_hits = 0
    within_domain_err = 0
    total_err = 0
    max_ce = 0.0
    max_ce_item = None

    class_to_dom = {rec['content_id']: rec['domain'] for rec in records} if label_key == 'url' else {c: c for c in classes}

    for rec in records:
        true_label = rec['domain'] if label_key == 'domain' else rec['content_id']
        ti = class_to_idx[true_label]
        logits = np.asarray(rec['logits'], dtype=np.float64)
        lsm = _log_softmax(logits)
        probs = np.exp(lsm)
        pi = int(np.argmax(logits))
        cm[ti, pi] += 1

        ce_i = float(-lsm[ti])
        ce_sum += ce_i
        if ce_i > max_ce:
            max_ce = ce_i
            max_ce_item = dict(
                url=rec['content_id'],
                domain=rec['domain'],
                pred=classes[pi],
                ce=ce_i,
                true_prob=float(probs[ti]),
                pred_prob=float(probs[pi]),
            )
        one_hot = np.zeros(k, dtype=np.float64)
        one_hot[ti] = 1.0
        brier_sum += float(np.sum((probs - one_hot) ** 2))

        if include_url_diag:
            top3 = np.argsort(-logits)[:3]
            if ti in top3:
                top3_hits += 1
            if pi != ti:
                total_err += 1
                pred_dom = class_to_dom.get(classes[pi], '')
                if pred_dom == rec['domain']:
                    within_domain_err += 1

    per_class = {}
    f1s, recalls = [], []
    for i, cname in enumerate(classes):
        tp = int(cm[i, i])
        fn = int(cm[i, :].sum() - tp)
        fp = int(cm[:, i].sum() - tp)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1s.append(f1)
        recalls.append(rec)
        per_class[cname] = dict(support=int(cm[i, :].sum()), correct=tp, precision=prec, recall=rec, f1=f1)

    acc = float(np.trace(cm) / max(1, n))
    out = dict(
        n=n,
        correct=int(np.trace(cm)),
        macro_f1=float(np.mean(f1s)),
        accuracy=acc,
        balanced_accuracy=float(np.mean(recalls)),
        ce=float(ce_sum / max(1, n)),
        brier=float(brier_sum / max(1, n)),
        max_ce=max_ce,
        max_ce_item=max_ce_item,
        confusion_matrix=cm.tolist(),
        per_class=per_class,
    )
    if include_url_diag:
        out['top3_accuracy'] = float(top3_hits / max(1, n))
        out['within_domain_error_share'] = float(within_domain_err / max(1, total_err))
    return out


def paired_bootstrap_ci(records_a, records_b, classes, label_key, *, n_boot=10000, seed=20261203):
    """Stratified by domain, cluster-bootstrap by content_id (URL) over pooled visits."""
    by_id_a = {r['session_id']: r for r in records_a}
    by_id_b = {r['session_id']: r for r in records_b}
    sids = sorted(by_id_a)
    assert set(sids) == set(by_id_b)

    class_to_idx = {c: i for i, c in enumerate(classes)}
    k = len(classes)

    # Group by (domain -> list of content_ids -> list of sample indices)
    dom_contents = {}
    content_items = {}
    for idx, sid in enumerate(sids):
        ra = by_id_a[sid]
        rb = by_id_b[sid]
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
    # Precompute per-content confusion matrices and CE sums for super-fast bootstrap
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

    point_f1_a = _macro_f1(cm_a_cid.sum(axis=0))
    point_f1_b = _macro_f1(cm_b_cid.sum(axis=0))
    point_diff_f1 = point_f1_a - point_f1_b
    point_diff_ce = float(ce_a_cid.sum() / n_cid.sum() - ce_b_cid.sum() / n_cid.sum())

    rng = np.random.default_rng(seed)
    diffs_f1 = np.empty(n_boot, dtype=np.float64)
    diffs_ce = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        chosen = np.concatenate([st[rng.integers(0, len(st), size=len(st))] for st in strata])
        cma = cm_a_cid[chosen].sum(axis=0)
        cmb = cm_b_cid[chosen].sum(axis=0)
        diffs_f1[b] = _macro_f1(cma) - _macro_f1(cmb)
        tot_n = float(n_cid[chosen].sum())
        diffs_ce[b] = float((ce_a_cid[chosen].sum() - ce_b_cid[chosen].sum()) / tot_n)

    return dict(
        point_diff_f1=point_diff_f1,
        ci95_f1=[float(np.quantile(diffs_f1, 0.025)), float(np.quantile(diffs_f1, 0.975))],
        point_diff_ce=point_diff_ce,
        ci95_ce=[float(np.quantile(diffs_ce, 0.025)), float(np.quantile(diffs_ce, 0.975))],
        frac_pos_f1=float(np.mean(diffs_f1 > 0)),
        frac_zero_f1=float(np.mean(diffs_f1 == 0)),
        frac_neg_f1=float(np.mean(diffs_f1 < 0)),
    )
