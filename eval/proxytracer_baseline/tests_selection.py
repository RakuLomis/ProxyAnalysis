"""Synthetic independent tests of B1's complete-inner classification selection."""

from copy import deepcopy
import math

import numpy as np

from . import common as c, selection


def _refused(call):
    try:
        call()
    except (RuntimeError, ValueError):
        return True
    return False


def _book(pooled=False):
    classes = [f'd{i}' for i in range(5)]
    protocols = ('shadowsocks', 'vless', 'trojan', 'vmess') if pooled else ('shadowsocks',)
    by_id, ids = {}, []
    for protocol in protocols:
        for repeat in (2, 3, 4):
            for label in range(5):
                # Unequal class counts mirror the domain task's YouTube support.
                for content in range(2 if label == 4 else 1):
                    sid = f'{protocol}-r{repeat}-d{label}-u{content}'
                    ids.append(sid)
                    by_id[sid] = dict(protocol=protocol, repetition=repeat,
                                     domain=classes[label], content_id=f'd{label}-u{content}')
    role = dict(id='r', train=ids, test=['external-held-repeat1'],
                classes=classes, inner_repeats=[2, 3, 4],
                label='domain', deployment='pooled' if pooled else 'shadowsocks')
    return dict(scopes={'r': role}, by_id=by_id)


def _rows(book, vary=False):
    classes = book['scopes']['r']['classes']
    protocols = ('shadowsocks', 'vless', 'trojan', 'vmess')
    result = []
    for sid in book['scopes']['r']['train']:
        visit = book['by_id'][sid]
        truth = classes.index(visit['domain'])
        scores = np.full(5, -1., dtype=float)
        scores[truth] = 2.
        if vary:
            scores[truth] -= .4*protocols.index(visit['protocol'])+.2*truth
            # Vary errors across folds and domains, keeping all five classes.
            if (visit['repetition'] == 2 and truth in (0, 1)) or (
                    visit['repetition'] == 4 and truth == 4):
                scores[(truth+1) % 5] = scores[truth]+.3
        probabilities = np.exp(scores-scores.max())
        probabilities /= probabilities.sum()
        result.append(dict(session_id=sid, inner_repeat=visit['repetition'],
                           logits=scores.tolist(), probabilities=probabilities.tolist()))
    return result


def _candidate(rows, index=0, *, gamma=.001, updates=1320, lr=.0003):
    return dict(rows=deepcopy(rows), recipe_id=f'C{index}', gamma=gamma, updates=updates, lr=lr)


def _independent(book, rows):
    """Compute per-deployment confusion and per-class risk without selection.metrics."""
    labels = book['scopes']['r']['classes']
    by_protocol = {}
    for row in rows:
        visit = book['by_id'][row['session_id']]
        by_protocol.setdefault(visit['protocol'], []).append((visit, row))
    f1_values, ce_values, fold_values = [], [], []
    for items in by_protocol.values():
        matrix = np.zeros((5, 5), dtype=float)
        risks = [[] for _ in range(5)]
        folds = {r: np.zeros((5, 5), dtype=float) for r in (2, 3, 4)}
        for visit, row in items:
            y = labels.index(visit['domain'])
            guess = int(np.asarray(row['probabilities']).argmax())
            matrix[y, guess] += 1
            folds[visit['repetition']][y, guess] += 1
            scores = np.asarray(row['logits'])
            risks[y].append(float(np.log(np.exp(scores-scores.max()).sum())+scores.max()-scores[y]))
        f1 = 0.
        for k in range(5):
            den = matrix[k].sum()+matrix[:, k].sum()
            f1 += (2*matrix[k, k]/den if den else 0.)/5
        f1_values.append(f1)
        ce_values.append(sum(sum(r)/len(r) for r in risks)/5)
        fold_f1 = []
        for cm in folds.values():
            fold_f1.append(sum(2*cm[k, k]/(cm[k].sum()+cm[:, k].sum())
                               if cm[k].sum()+cm[:, k].sum() else 0.
                               for k in range(5))/5)
        fold_values.append(sum(fold_f1)/len(fold_f1))
    return float(np.mean(f1_values)), float(np.mean(ce_values)), float(np.mean(fold_values))


def run():
    checks = []
    for pooled in (False, True):
        book = _book(pooled)
        rows = _rows(book, vary=True)
        actual = selection.choose(book, 'r', [_candidate(rows)])
        f1, ce, folded_f1 = _independent(book, rows)
        c.require(abs(actual['macro_F1']-f1) < 1e-12 and abs(actual['CE']-ce) < 1e-12,
                  'independent concatenated confusion and class/deployment weighted risk')
        c.require(abs(f1-folded_f1) > 1e-4, 'fixture distinguishes concatenate-then-F1 from fold-F1 average')
        checks.append(dict(pooled=pooled, rows=len(rows), macro_F1=f1, class_equal_CE=ce,
                           incorrect_average_fold_F1=folded_f1))
        bad = deepcopy(rows[:-1])
        c.require(_refused(lambda: selection.choose(book, 'r', [_candidate(bad)])), 'missing OOF rejected')
        bad = deepcopy(rows)
        bad[-1] = deepcopy(bad[0])
        c.require(_refused(lambda: selection.choose(book, 'r', [_candidate(bad)])), 'duplicate OOF rejected')
        bad = deepcopy(rows)
        bad[0]['session_id'] = 'external-held-repeat1'
        c.require(_refused(lambda: selection.choose(book, 'r', [_candidate(bad)])), 'wrong/outer member rejected')
        bad = deepcopy(rows)
        bad[0]['inner_repeat'] = 4
        c.require(_refused(lambda: selection.choose(book, 'r', [_candidate(bad)])), 'wrong held repetition rejected')

    book = _book()
    rows = _rows(book)
    library = [_candidate(rows, index=i, gamma=recipe['gamma'], updates=1200+step, lr=recipe['lr'])
               for i, recipe in enumerate(c.RECIPES) for step in (120, 360, 1200)]
    c.require(len(library) == 18, 'six recipes and three matching checkpoints')
    best = selection.choose(book, 'r', library)
    c.require(best['gamma'] == .01 and best['updates'] == 1320 and best['lr'] == .0003
              and best['recipe_id'] == 'C2', 'gamma, steps and learning-rate tie policy')
    identical = [_candidate(rows, index=7), _candidate(rows, index=3)]
    c.require(selection.choose(book, 'r', identical)['recipe_id'] == 'C3', 'final recipe-id tie policy')

    # Better F1 wins even if its calibrated risk is poorer; CE is only a tie.
    full_accuracy = deepcopy(rows)
    for row in full_accuracy:
        truth = book['scopes']['r']['classes'].index(book['by_id'][row['session_id']]['domain'])
        probability = np.full(5, .1875)
        probability[truth] = .25
        row.update(probabilities=probability.tolist(), logits=np.log(probability).tolist())
    one_error = deepcopy(rows)
    truth = book['scopes']['r']['classes'].index(book['by_id'][one_error[0]['session_id']]['domain'])
    p = np.full(5, .01)
    p[truth] = .46
    p[(truth+1) % 5] = .51
    one_error[0].update(probabilities=p.tolist(), logits=np.log(p).tolist())
    first = selection.choose(book, 'r', [_candidate(full_accuracy, index=0), _candidate(one_error, index=1)])
    c.require(first['recipe_id'] == 'C0' and first['macro_F1'] == 1., 'classification main estimand takes priority')

    # Stable stored scores allow exact finite CE even when exp underflows.
    scores = np.asarray([[0., -1000., -1001., -1002., -1003.],
                         [-1000., 0., -1001., -1002., -1003.]])
    probabilities = np.exp(scores-scores.max(1, keepdims=True))
    probabilities /= probabilities.sum(1, keepdims=True)
    result = selection.metrics(probabilities, np.asarray([1, 0]), 5,
                               np.asarray([.25, .75]), scores)
    c.require(math.isfinite(result['CE']) and result['CE'] == 1000., 'stable finite logit CE under probability underflow')
    c.require(_refused(lambda: selection.metrics(probabilities, np.asarray([1, 0]), 5)),
              'underflowed probabilities alone cannot fabricate finite CE')
    wrong_scores = scores.copy()
    wrong_scores[0, 2] = 0.
    c.require(_refused(lambda: selection.metrics(probabilities, np.asarray([1, 0]), 5, logits=wrong_scores)),
              'stored score/probability disagreement rejected')
    return dict(passed=True, synthetic_only=True, real_numeric_reads=0, model_fits=0,
                inner_OOF_checks=checks, complete_library_candidates=18,
                classification_first=True, CE_tie=True, gamma_steps_lr_id_ties=True,
                malformed_identity_rejections=8, score_probability_check=True,
                stable_CE_underflow=True)


if __name__ == '__main__':
    print(run())
