"""TRC1 registered finite selection, without data readers or model inputs.

The Mean selector has a deliberately separate scalar-only interface.  It does
not receive held labels, nonzero students, their CE, or a Risk winner.
"""
from __future__ import annotations

import math

import common as c


def _library():
    items = c.contract()['candidates']
    c.require(len(items) == 25 and [v['id'] for v in items] == list(range(25)),
              'TRC1 full fixed25 candidate order changed')
    expected = [[0.] * 12]
    for j in range(12):
        for sign in [-1., 1.]:
            value = [0.] * 12
            value[j] = sign * .125
            expected.append(value)
    c.require([v['delta'] for v in items] == expected,
              'TRC1 full candidate magnitudes or signs changed')
    return items


def _select(folds, metric):
    """Only one allowed scalar field crosses this selection boundary."""
    c.require(metric in {'M_raw', 'Q_raw'} and len(folds) == 4,
              'TRC1 selection needs exactly four C folds')
    required = {'fold', 'held_contents', 'values', 'available'}
    c.require(all(set(v) == required for v in folds),
              'TRC1 scalar selector received foreign model/risk information')
    c.require(sorted(v['fold'] for v in folds) == list(range(4)),
              'TRC1 selection fold coverage changed')
    candidates = _library()
    c.require(all(len(v['values']) == len(v['available']) == 25 and
                  isinstance(v['held_contents'], int) and v['held_contents'] > 0
                  for v in folds), 'TRC1 selector scalar/weight schema')
    available = [all(bool(v['available'][i]) for v in folds) for i in range(25)]
    c.require(available[0], 'TRC1 zero cannot be an unavailable selection candidate')
    total = sum(v['held_contents'] for v in folds)
    raw = []
    for i in range(25):
        if not available[i]:
            raw.append(None)
            continue
        values = [v['values'][i] for v in folds]
        c.require(all(isinstance(x, (int, float)) and not isinstance(x, bool) and
                      math.isfinite(x) and x >= 0 for x in values),
                  'TRC1 available selection metric must be finite nonnegative')
        raw.append(sum(v['held_contents'] * v['values'][i] for v in folds) / total)
    denominator = max(raw[0], 1e-12)
    scores = []
    for i, item in enumerate(candidates):
        penalty = sum(x*x for x in item['delta']) / 12
        scores.append(None if not available[i] else raw[i]/denominator + penalty)
    minimum = min(x for x in scores if x is not None)
    tied = [i for i, value in enumerate(scores) if value is not None and
            value <= minimum + 1e-4]
    winner = min(tied, key=lambda i: (sum(x*x for x in candidates[i]['delta']), i))
    return dict(candidate_id=winner, delta=candidates[winner]['delta'],
        metric=metric, raw_values=raw, normalized_scores=scores,
        available=available, denominator=denominator,
        denominator_floor_triggered=raw[0] < 1e-12,
        normalization_floor=1e-12, rho=1., tie=1e-4,
        selected_score=scores[winner], minimum_score=minimum,
        tie_candidate_ids=tied, held_contents=total,
        aggregate_four_folds_before_normalization=True,
        selection_uses_query=False, selection_uses_H=False)


def select_mean(mean_folds):
    """Only MSE vectors, availability and content counts; no Risk arguments."""
    result = _select(mean_folds, 'M_raw')
    result.update(nonzero_students_consumed=False, real_C_CE_consumed=False,
                  fixed_zero_teacher=True,
                  anonymous_within_post_constant_in_selection=False,
                  anonymous_within_post_constant_in_normalizer=False)
    return result


def select_risk(risk_folds):
    """Real held-C CE of fully fitted candidate students; no generated CE."""
    result = _select(risk_folds, 'Q_raw')
    result.update(real_post_CE=True, probabilities_restricted_to_C_classes=False)
    return result


def select_role(r, receipts):
    """Strip disallowed information before calling independent selectors."""
    output = {}
    for K in ['P', 'G']:
        subset = sorted([v for v in receipts if v['role_id'] == r['id'] and v['K'] == K],
                        key=lambda v: v['fold'])
        c.require(len(subset) == 4 and [v['fold'] for v in subset] == list(range(4)) and
                  all(v['passed'] for v in subset), 'TRC1 four full fold receipts missing')
        mean_rows, risk_rows = [], []
        for receipt in subset:
            scores = receipt['scores']
            c.require([v['candidate_id'] for v in scores] == list(range(25)),
                      'TRC1 score vector candidate order changed')
            shared = dict(fold=receipt['fold'], held_contents=receipt['held_contents'],
                          available=[v['available'] for v in scores])
            mean_rows.append(dict(shared, values=[v.get('M_raw') for v in scores]))
            risk_rows.append(dict(shared, values=[v.get('Q_raw') for v in scores]))
        output['M-'+K] = select_mean(mean_rows)
        output['R-'+K] = select_risk(risk_rows)
        output['Z-'+K] = dict(candidate_id=0, delta=[0.]*12, metric='fixed-zero',
                             selected_by_C=False)
    result = dict(passed=True, role_id=r['id'], kind=r['kind'], choices=output,
        t=4., M=8, beta=.1, scope='all four C folds only',
        role_target=r.get('role_target', r['target']), query_deployment=r['target'],
        Mean_interface='only four M vectors, availability, fold ids and content counts',
        query_used_for_selection=False, H_used_for_selection=False,
        target_U_training_numeric_reads=0)
    c.write(c.OUT/'P3/selection'/r['id']/'choices.json', result)
    return result
