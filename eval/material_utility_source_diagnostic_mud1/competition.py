"""MUD1 pure source-score competition and margin decomposition.

The caller supplies authenticated paired score tables. This module has no file,
model, training or held-H reader. F1 is always computed from a full six-class
confusion matrix after pooling two inner scopes, then averaged over masks.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


STATES = ('CC', 'RC', 'NE', 'WW')
MASKS = {'G0': (2, 4), 'G1': (0, 3), 'G2': (1, 5)}
KEYS = ['comparison_view', 'policy_group', 'family', 'candidate_psi']


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MUD1 competition: ' + message)


def _guard():
    # The owner supplies the budget runtime; no historical controller imported.
    import common
    common.guard()


def f1(cm):
    value = np.asarray(cm, dtype=np.float64)
    require(value.shape == (6, 6), 'complete six-class confusion matrix')
    tp = np.diag(value); den = value.sum(0) + value.sum(1)
    return np.divide(2 * tp, den, out=np.zeros(6), where=den > 0)


def _cm(y, prediction):
    return np.bincount(np.asarray(y, int) * 6 + np.asarray(prediction, int),
                       minlength=36).reshape(6, 6)


def _state(correct0, correct1):
    return np.select([correct0 & correct1, ~correct0 & correct1,
                      correct0 & ~correct1], ['CC', 'RC', 'NE'], default='WW')


def _choices(selection):
    return selection.get('choices', selection)


def _audit_lookup(selection):
    lookup = {}
    for row in selection.get('audits', []):
        for detail in row['mask_details']:
            key = (str(detail['policy_group']), str(detail['family']),
                   int(detail['psi']), str(detail['mask']))
            require(key not in lookup, 'unique original policy mask audit')
            lookup[key] = detail
    return lookup


def _paired(frame, cfg, selection, view):
    require(isinstance(frame, pd.DataFrame), 'supplied paired DataFrame only')
    needed = {'scope_id', 'family', 'candidate_psi', 'visit_id', 'policy_group',
              'group', 'inner_index', 'content_id', 'true_class', 'is_U',
              'decision_state', 'delta_CE', 'delta_Brier', 'prediction_changed',
              'row_mass', 'query_deployment'}
    for suffix in ('before', 'after'):
        needed |= {name + '_' + suffix for name in
                   ('prediction', 'correct', 'predicted_U', 'CE', 'Brier',
                    'true_margin', 'top_two_margin', 'confidence', 'true_probability')}
        needed |= {'score' + str(j) + '_' + suffix for j in range(6)}
    require(needed <= set(frame) and not frame[list(needed)].isna().any().any(),
            'complete paired score schema')
    data = frame.copy(); data['comparison_view'] = view
    scopes = {s['id']: s for s in cfg['source_tasks']}
    require(set(data.scope_id) <= set(scopes)
            and not data.duplicated(['scope_id', 'family', 'candidate_psi', 'visit_id']).any()
            and set(data.family) == {'P', 'G', 'D'}, 'closed unique source pairs')
    require(set(data.candidate_psi) <= ({-1, 1} if view == 'candidate' else {-1, 0, 1})
            and np.array_equal(data.row_mass.to_numpy(float), np.full(len(data), 1 / 24)),
            'registered direction and original per-scope query mass')
    y = data.true_class.to_numpy(int)
    require(np.isin(y, np.arange(6)).all()
            and np.array_equal(data.true_class.to_numpy(), y), 'canonical integer six-class truth')
    z0 = data[['score' + str(j) + '_before' for j in range(6)]].to_numpy(float)
    z1 = data[['score' + str(j) + '_after' for j in range(6)]].to_numpy(float)
    require(np.isfinite(z0).all() and np.isfinite(z1).all(), 'finite saved raw logits')
    ix = np.arange(len(data)); competing0 = z0.copy(); competing0[ix, y] = -np.inf
    competing1 = z1.copy(); competing1[ix, y] = -np.inf
    j0 = competing0.argmax(1)
    j1 = competing1.argmax(1)
    dynamic0 = z0[ix, y] - competing0.max(1)
    dynamic1 = z1[ix, y] - competing1.max(1)
    fixed1 = z1[ix, y] - z1[ix, j0]
    require(np.max(np.abs(dynamic0 - data.true_margin_before)) < 1e-10
            and np.max(np.abs(dynamic1 - data.true_margin_after)) < 1e-10,
            'saved dynamic true margins match full raw scores')
    p0, p1 = data.prediction_before.to_numpy(int), data.prediction_after.to_numpy(int)
    require(np.array_equal(z0.argmax(1), p0) and np.array_equal(z1.argmax(1), p1),
            'original argmax including first-index tie rule')
    c0, c1 = p0 == y, p1 == y
    require(np.array_equal(c0, data.correct_before.to_numpy(bool))
            and np.array_equal(c1, data.correct_after.to_numpy(bool))
            and np.array_equal(_state(c0, c1), data.decision_state.to_numpy(str))
            and np.array_equal(p0 != p1, data.prediction_changed.to_numpy(bool)),
            'four mutually exclusive states and prediction transitions')
    for sid, part in data.groupby('scope_id', sort=False):
        s = scopes[sid]
        require(s['level'] == 'source' and set(part.group) == {s['group']}
                and set(part.inner_index) == {s['inner_index']}
                and set(part.query_deployment) == {s['query_deployment']}
                and set(part.policy_group) == {str(s['outer']) + '/' + s['excluded_deployment']}
                and set(part.content_id) == set(s['validation_contents']),
                'source role, pseudo-query deployment and exact held contents')
        require(tuple(s['missing']) == MASKS[s['group']], 'fixed original six-class mask vocabulary')
        require(np.array_equal(part.is_U.to_numpy(bool), np.isin(part.true_class, s['missing']))
                and np.array_equal(part.predicted_U_before.to_numpy(bool), np.isin(part.prediction_before, s['missing']))
                and np.array_equal(part.predicted_U_after.to_numpy(bool), np.isin(part.prediction_after, s['missing'])),
                'truth/predicted U membership uses the exact original mask')
        for _, sub in part.groupby(['family', 'candidate_psi'], sort=False):
            require(len(sub) == 24 and sub.visit_id.nunique() == 24
                    and sub.groupby('true_class').size().reindex(range(6), fill_value=0).eq(4).all(),
                    'complete balanced24 visits in each source candidate')
    choices = _choices(selection)
    for (policy_group, family, psi), part in data.groupby(['policy_group', 'family', 'candidate_psi'], sort=False):
        expected = set(cfg['policy_groups'][policy_group])
        require(len(part) == 144 and set(part.scope_id) == expected
                and part.groupby('group').size().eq(48).all(),
                'all six original scopes; both inner folds in every mask')
        if view == 'selected':
            require(int(psi) == int(choices[policy_group][family]), 'unchanged original selected direction')
            if int(psi) == 0:
                require(np.array_equal(part[['score' + str(j) + '_before' for j in range(6)]].to_numpy(),
                                       part[['score' + str(j) + '_after' for j in range(6)]].to_numpy()),
                        'uniform selection is an exact original-score alias')
    for policy_group, part in data.groupby('policy_group', sort=False):
        observed = set(part[['family', 'candidate_psi']].itertuples(index=False, name=None))
        expected = ({(family, psi) for family in ('P', 'G', 'D') for psi in (-1, 1)}
                    if view == 'candidate' else
                    {(family, int(choices[policy_group][family])) for family in ('P', 'G', 'D')})
        require(observed == expected, 'complete registered family/direction grid per policy group')
    data['fixed_competitor_class'] = j0
    data['dynamic_competitor_class_before'] = j0
    data['dynamic_competitor_class_after'] = j1
    data['competitor_changed'] = j0 != j1
    data['fixed_margin_before'] = dynamic0
    data['fixed_margin_after'] = fixed1
    data['delta_fixed_margin'] = fixed1 - dynamic0
    data['dynamic_margin_before'] = dynamic0
    data['dynamic_margin_after'] = dynamic1
    data['delta_dynamic_margin'] = dynamic1 - dynamic0
    return data.reset_index(drop=True)


def _mask_metrics(part, identity, audit_lookup):
    y = part.true_class.to_numpy(int)
    before, after = part.prediction_before.to_numpy(int), part.prediction_after.to_numpy(int)
    b = _cm(y, before); a = _cm(y, after)
    mask = identity['group']; missing = list(MASKS[mask]); present = [j for j in range(6) if j not in missing]
    fb, fa = f1(b), f1(a)
    repaired = int(part.decision_state.eq('RC').sum()); added = int(part.decision_state.eq('NE').sum())
    correct0, correct1 = int(np.trace(b)), int(np.trace(a))
    require(correct1 - correct0 == repaired - added, 'accuracy delta equals repaired minus new errors')
    transition = np.bincount(y * 36 + before * 6 + after, minlength=216).reshape(6, 6, 6)
    require(np.array_equal(transition.sum(2), b) and np.array_equal(transition.sum(1), a),
            'complete six-class transitions exactly reconstruct before/after confusion')
    counts = part.decision_state.value_counts()
    require(sum(int(counts.get(state, 0)) for state in STATES) == len(part), 'four-grid row count addback')
    replay_error = 0.; replays = 0
    if audit_lookup:
        for psi, matrix, ff, ce in [(0, b, fb, part.CE_before),
                                    (int(identity['candidate_psi']), a, fa, part.CE_after)]:
            key = (identity['policy_group'], identity['family'], psi, mask)
            require(key in audit_lookup, 'original selection mask audit exists for both endpoints')
            old = audit_lookup[key]
            require(np.array_equal(matrix, np.asarray(old['confusion'], dtype=int)),
                    'same finite candidate confusion as original selection audit')
            errors = [abs(float(ff[missing].mean()) - old['F1_U']),
                      abs(float(ff[present].mean()) - old['F1_C']),
                      abs(float(ce.mean()) - old['CE_six'])]
            replay_error = max(replay_error, *errors)
            require(replay_error < 1e-12, 'same full-six-class F1/CE as original selection audit')
            replays += 1
    row = dict(identity, rows=len(part), correct_before=correct0, correct_after=correct1,
               delta_correct=correct1-correct0, repaired=repaired, new_error=added,
               WW_changed=int((part.decision_state.eq('WW') & part.prediction_changed).sum()),
               F1_U_before=float(fb[missing].mean()), F1_U_after=float(fa[missing].mean()),
               F1_C_before=float(fb[present].mean()), F1_C_after=float(fa[present].mean()),
               F1_all_before=float(fb.mean()), F1_all_after=float(fa.mean()),
               CE_before=float(part.CE_before.mean()), CE_after=float(part.CE_after.mean()),
               original_selection_replay_error=replay_error)
    for name in ('U', 'C', 'all'):
        row['delta_F1_' + name] = row['F1_' + name + '_after'] - row['F1_' + name + '_before']
    transitions = []
    for true in range(6):
        for old in range(6):
            for new in range(6):
                state = 'CC' if old == true and new == true else 'RC' if new == true else 'NE' if old == true else 'WW'
                transitions.append(dict(identity, true_class=true, prediction_before=old,
                    prediction_after=new, decision_state=state, is_U=true in missing,
                    predicted_U_before=old in missing, predicted_U_after=new in missing,
                    count=int(transition[true, old, new])))
    matrices = [dict(identity, true_class=true, predicted_class=pred,
                     count_before=int(b[true, pred]), count_after=int(a[true, pred]),
                     delta_count=int(a[true, pred] - b[true, pred]))
                for true in range(6) for pred in range(6)]
    return row, transitions, matrices, replays, replay_error


def _cu(part, identity):
    row = dict(identity, rows=len(part), distinct_visits=int(part.visit_id.nunique()),
               distinct_contents=int(part.content_id.nunique()))
    truth = part.is_U.to_numpy(bool)
    for suffix in ('before', 'after'):
        pu = part['predicted_U_' + suffix].to_numpy(bool)
        correct = part['correct_' + suffix].to_numpy(bool)
        row.update({
            'C_to_U_' + suffix: int((~truth & pu).sum()),
            'U_to_C_' + suffix: int((truth & ~pu).sum()),
            'U_internal_wrong_' + suffix: int((truth & pu & ~correct).sum()),
            'C_internal_wrong_' + suffix: int((~truth & ~pu & ~correct).sum()),
            'U_correct_' + suffix: int((truth & correct).sum()),
            'C_correct_' + suffix: int((~truth & correct).sum()),
        })
    for key in ('C_to_U', 'U_to_C', 'U_internal_wrong', 'C_internal_wrong', 'U_correct', 'C_correct'):
        row['delta_' + key] = row[key + '_after'] - row[key + '_before']
    membership, margins = [], []
    for true_u in (False, True):
        for pred0 in (False, True):
            for pred1 in (False, True):
                for state in STATES:
                    take = part[part.is_U.eq(true_u) & part.predicted_U_before.eq(pred0)
                                & part.predicted_U_after.eq(pred1) & part.decision_state.eq(state)]
                    membership.append(dict(identity, is_U=true_u, predicted_U_before=pred0,
                        predicted_U_after=pred1, decision_state=state, count=len(take),
                        WW_changed=int(take.prediction_changed.sum()) if state == 'WW' else 0))
        for state in STATES:
            take = part[part.is_U.eq(true_u) & part.decision_state.eq(state)]
            value = dict(identity, is_U=true_u, decision_state=state, count=len(take),
                         row_quality=len(take)/144., empty=len(take) == 0,
                         competitor_changed_count=int(take.competitor_changed.sum()))
            for name in ('dynamic_margin_before', 'dynamic_margin_after', 'delta_dynamic_margin',
                         'fixed_margin_before', 'fixed_margin_after', 'delta_fixed_margin',
                         'CE_before', 'CE_after', 'delta_CE', 'delta_Brier'):
                value[name] = None if not len(take) else float(take[name].mean())
            margins.append(value)
    require(sum(x['count'] for x in membership) == len(part), 'complete CU/state transition partition')
    return row, membership, margins


def run(candidates_df, selected_df, cfg, selection):
    """Return pure derived DataFrames and addback audit, without file access."""
    frames = [_paired(candidates_df, cfg, selection, 'candidate'),
              _paired(selected_df, cfg, selection, 'selected')]
    require(set(frames[0].policy_group) == set(frames[1].policy_group)
            and set(frames[0].scope_id) == set(frames[1].scope_id),
            'candidate and selected summaries cover the identical closed source scopes')
    lookup = _audit_lookup(selection)
    require(bool(lookup), 'original selection mask details required for independent replay')
    all_rows = pd.concat(frames, ignore_index=True)
    masks, transitions, matrices, groups, cu, membership, margins = [], [], [], [], [], [], []
    replay_count = 0; replay_max = 0.
    for keys, part in all_rows.groupby(KEYS, sort=True):
        _guard(); identity = dict(zip(KEYS, keys)); mask_rows = []
        for mask, sub in part.groupby('group', sort=True):
            require(len(sub) == 48 and sub.scope_id.nunique() == 2
                    and set(sub.inner_index) == {0, 1}
                    and sub.groupby('true_class').size().reindex(range(6), fill_value=0).eq(8).all(),
                    'pool exactly two balanced inner queries before any F1')
            row, tr, cm, count, error = _mask_metrics(sub, dict(identity, group=mask), lookup)
            masks.append(row); mask_rows.append(row); transitions.extend(tr); matrices.extend(cm)
            replay_count += count; replay_max = max(replay_max, error)
        require({row['group'] for row in mask_rows} == set(MASKS), 'three masks before group F1')
        metrics = {name: float(np.mean([r[name] for r in mask_rows]))
                   for name in ('F1_U_before', 'F1_U_after', 'delta_F1_U',
                                'F1_C_before', 'F1_C_after', 'delta_F1_C',
                                'F1_all_before', 'F1_all_after', 'delta_F1_all',
                                'CE_before', 'CE_after')}
        counts = {name: sum(r[name] for r in mask_rows)
                  for name in ('correct_before', 'correct_after', 'delta_correct',
                               'repaired', 'new_error', 'WW_changed')}
        require(counts['delta_correct'] == counts['repaired'] - counts['new_error'],
                'group accuracy count delta addback')
        groups.append(dict(identity, rows=144, masks=3, distinct_visits=int(part.visit_id.nunique()),
                           **metrics, **counts, F1_state_additivity_claimed=False))
        row, mt, ms = _cu(part, identity); cu.append(row); membership.extend(mt); margins.extend(ms)
    visit_columns = ['comparison_view', 'policy_group', 'scope_id', 'family', 'candidate_psi',
                     'visit_id', 'content_id', 'true_class', 'is_U', 'decision_state',
                     'fixed_competitor_class', 'fixed_margin_before', 'fixed_margin_after',
                     'dynamic_competitor_class_before', 'dynamic_competitor_class_after', 'competitor_changed',
                     'delta_fixed_margin', 'dynamic_margin_before', 'dynamic_margin_after',
                     'delta_dynamic_margin']
    tables = dict(CU_competition=pd.DataFrame(cu), membership_transition_counts=pd.DataFrame(membership),
                  transition_counts=pd.DataFrame(transitions), confusion_changes=pd.DataFrame(matrices),
                  margin_summary=pd.DataFrame(margins), margin_visit_changes=all_rows[visit_columns],
                  mask_F1=pd.DataFrame(masks), group_F1=pd.DataFrame(groups))
    return dict(tables=tables, audit=dict(passed=True, version='MUD1-source-competition-v1',
        candidate_rows=len(frames[0]), selected_rows=len(frames[1]),
        policy_groups=int(all_rows.policy_group.nunique()), families=['P', 'G', 'D'],
        mask_comparisons=len(masks), group_comparisons=len(groups),
        original_selection_endpoint_replays=replay_count,
        original_selection_F1_CE_max_error=replay_max,
        full_six_class_transition_addback_exact=True, four_state_count_addback_exact=True,
        accuracy_repair_minus_new_exact=True, F1_computed_after_pooling_two_inner=True,
        masks_averaged_equally=True, F1_state_additivity_claimed=False,
        fixed_competitor_uses_baseline_only=True, no_new_threshold=True,
        original_inputs_mutated=False, file_reads=0, model_reads=0, new_fits=0,
        new_inference=0, H_reads=0, source_feature_reads=0))
