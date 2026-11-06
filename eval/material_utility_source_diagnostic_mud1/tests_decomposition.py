"""Artificial-only MUD1 join and proper-loss decomposition checks.

No old experiment files, model tensors, query values, or CUDA are opened.
"""
from __future__ import annotations

import copy
import numpy as np
import pandas as pd

try:
    from . import paired_changes, decomposition
except ImportError:
    import paired_changes
    import decomposition


def _probabilities(truth, repetition, changed):
    j, k = (truth + 1) % 6, (truth + 2) % 6
    p = np.zeros(6, dtype=float)
    if repetition == 0:  # Stays correct.
        p[:] = .06 if changed else .08
        p[truth] = .70 if changed else .60
    elif repetition == 1:  # Repair with an *increase* in true-class CE.
        p[:] = .1075 if changed else .0975
        p[truth], p[j] = (.29, .28) if changed else (.30, .31)
    elif repetition == 2:  # New error with a *decrease* in true-class CE.
        p[:] = .0975 if changed else .1075
        p[truth], p[j] = (.30, .31) if changed else (.29, .28)
    else:  # Remains wrong; strongest wrong competitor changes.
        p[:] = .095 if changed else .10
        p[truth] = .12 if changed else .10
        p[k if changed else j] = .50
    assert abs(p.sum() - 1.) < 1.e-12
    return p


def fixture(folds=1):
    """Return a wholly artificial registered120-task environment and f0 rows."""
    deployments = ('ss', 'vl', 'tr', 'vm')
    labels = ['class_' + str(k) for k in range(6)]
    tasks, groups, choices, rows = [], {}, {}, []
    for outer in range(5):
        for target_index, excluded in enumerate(deployments):
            key = str(outer) + '/' + excluded
            groups[key] = []
            choices[key] = dict(P=1, G=0, D=-1)
            query = deployments[(target_index + 1) % 4]
            for mask_index in range(3):
                mask = 'G' + str(mask_index)
                for inner in range(2):
                    sid = 'source/' + key + '/' + mask + '/i' + str(inner)
                    missing = [2 * mask_index, 2 * mask_index + 1]
                    task = dict(id=sid, level='source', outer=outer,
                        excluded_deployment=excluded, target=excluded,
                        query_deployment=query, group=mask, inner_index=inner,
                        missing=missing)
                    tasks.append(task)
                    groups[key].append(sid)
                    if outer >= folds:
                        continue
                    for family in ('P', 'G', 'D'):
                        for psi in (-1, 0, 1):
                            for truth in range(6):
                                for repetition in range(4):
                                    p = _probabilities(truth, repetition, psi != 0)
                                    logp = np.log(p)
                                    prediction = int(p.argmax())
                                    wrong = logp.copy()
                                    wrong[truth] = -np.inf
                                    row = dict(level='source', scope_id=sid, role_id=sid,
                                        arm='META-' + family + '-psi' + str(psi), family=family, psi=psi,
                                        visit_id=f'{query}/c{inner}_{truth}/r{repetition}',
                                        outer=outer, inner_index=inner, excluded_deployment=excluded,
                                        role_target=excluded, query_deployment=query, group=mask,
                                        content_id=f'c{inner}_{truth}', label_id=labels[truth],
                                        protocol=query, is_U=truth in missing, true_class=truth,
                                        prediction=prediction, correct=prediction == truth,
                                        predicted_U=prediction in missing, CE=float(-logp[truth]),
                                        Brier=float(((p - np.eye(6)[truth]) ** 2).sum()),
                                        confidence=float(p.max()), true_probability=float(p[truth]),
                                        true_margin=float(logp[truth] - wrong.max()),
                                        top_two_margin=float(np.sort(logp)[-1] - np.sort(logp)[-2]))
                                    for k in range(6):
                                        row['score' + str(k)] = float(logp[k])
                                        row['logp' + str(k)] = float(logp[k])
                                        row['p' + str(k)] = float(p[k])
                                    rows.append(row)
    cfg = dict(labels=labels, source_tasks=tasks, policy_groups=groups)
    frame = pd.DataFrame(rows)
    audits = []
    for key, ids in groups.items():
        if not set(ids) <= set(frame.scope_id):
            continue
        for family in ('P', 'G', 'D'):
            part = frame[frame.scope_id.isin(ids) & frame.family.eq(family)]
            scores = {str(psi): float(part[part.psi.eq(psi)].CE.mean()) for psi in (-1, 0, 1)}
            audits.append(dict(policy_group=key, family=family, selected_psi=choices[key][family],
                               candidate_scores=scores, source_task_ids=ids))
    return frame, cfg, dict(choices=choices, audits=audits)


def _reject(call):
    try:
        call()
    except ValueError:
        return True
    raise AssertionError('Expected a strict artificial input rejection')


def run():
    frame, cfg, selection = fixture()
    original = frame.copy(deep=True)
    changes = paired_changes.build(frame, cfg, selection)
    pd.testing.assert_frame_equal(frame, original)
    assert len(changes['candidates']) == 3456 and len(changes['selected']) == 1728
    assert len(changes['selected'][changes['selected'].candidate_psi.eq(0)]) == 576
    zero = changes['selected'][changes['selected'].candidate_psi.eq(0)]
    assert zero.delta_CE.eq(0).all() and zero.delta_Brier.eq(0).all()
    candidates = changes['candidates']
    assert set(candidates.decision_state) == {'CC', 'RC', 'NE', 'WW'}
    assert (candidates.loc[candidates.decision_state.eq('RC'), 'delta_CE'] > 0).all()
    assert (candidates.loc[candidates.decision_state.eq('NE'), 'delta_CE'] < 0).all()
    result = decomposition.run(changes, cfg, selection)
    assert result['audit']['passed']
    states = result['tables']['state_contributions']
    assert not any('F1' in field for field in states.columns)
    empty = states[states['count'].eq(0)]
    assert len(empty) > 0 and empty.weighted_contribution.eq(0.).all()
    assert empty.conditional_loss_change.isna().all()
    assert not np.isinf(states[['gross_gain_share', 'gross_harm_share', 'absolute_change_share']].to_numpy(float)).any()
    group = result['tables']['group_loss']
    assert len(group[group.comparison_view.eq('candidate')]) == 24
    assert len(group[group.comparison_view.eq('selected')]) == 12
    assert group.frozen_selection_replay_error.max() < 1.e-12
    # A mathematically zero net change with positive gross gain and harm.
    p = candidates.iloc[:24].copy()
    alternating = np.tile(np.array([.1, -.1, .2, -.2]), 6)
    p['delta_CE'] = alternating
    p['CE_after'] = p.CE_before + alternating
    p['delta_Brier'] = alternating
    p['Brier_after'] = p.Brier_before + alternating
    st, co = [], []
    errs = dict(delta_definition=0., gross_net=0., state_addback=0., C_U_addback=0.)
    z = decomposition._unit(p, dict(comparison_view='artificial', aggregation='scope'), 1, st, co, errs)
    assert abs(z['delta_CE']) < 1.e-15 and z['CE_gross_gain'] > 0 and z['CE_gross_harm'] > 0
    # All malformed cases are synthetic, with no file or model capabilities.
    negatives = 0
    _reject(lambda: paired_changes.build(frame.iloc[:-1], cfg, selection)); negatives += 1
    _reject(lambda: paired_changes.build(pd.concat([frame, frame.iloc[:1]]), cfg, selection)); negatives += 1
    bad = frame.copy(); bad.loc[0, 'label_id'] = 'wrong-class-label'
    _reject(lambda: paired_changes.build(bad, cfg, selection)); negatives += 1
    bad = frame.copy(); bad.loc[0, 'protocol'] = 'excluded'
    _reject(lambda: paired_changes.build(bad, cfg, selection)); negatives += 1
    bad = frame.copy(); bad.loc[0, 'is_U'] = not bool(bad.loc[0, 'is_U'])
    _reject(lambda: paired_changes.build(bad, cfg, selection)); negatives += 1
    bad = frame[frame.scope_id.ne(frame.scope_id.iloc[0])]
    _reject(lambda: paired_changes.build(bad, cfg, selection)); negatives += 1
    bad = frame.copy(); bad.loc[0, 'arm'] = 'META-P-psi0'
    _reject(lambda: paired_changes.build(bad, cfg, selection)); negatives += 1
    wrong_selection = copy.deepcopy(selection)
    wrong_selection['choices']['0/ss']['P'] = 2
    _reject(lambda: paired_changes.build(frame, cfg, wrong_selection)); negatives += 1
    wrong_selection = copy.deepcopy(selection)
    wrong_selection['audits'][0]['candidate_scores']['1'] += .01
    _reject(lambda: decomposition.run(changes, cfg, wrong_selection)); negatives += 1
    return dict(passed=True, artificial_only=True, registered_tasks=120, pilot_tasks=24,
                input_rows=len(frame), candidate_rows=len(candidates), selected_rows=len(changes['selected']),
                artificial_uniform_selected_rows=len(zero), negative_cases=negatives,
                max_errors=result['audit']['max_errors'], input_unchanged=True,
                file_reads=0, model_loads=0, new_training=0, new_generation=0, new_inference=0,
                CUDA_initializations=0)


synthetic = run
