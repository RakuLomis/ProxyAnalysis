"""Independent readback of MUD1-owned, already sealed diagnostic tables.

This module does not import pairing, competition or decomposition code. It
opens only artifacts.load_frame descriptors restricted to this new namespace.
No old score/input package, model, feature, training or H reader is available.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd
import artifacts
import common as c


STATES = ('CC', 'RC', 'NE', 'WW')
UNIT_KEYS = ('comparison_view', 'aggregation', 'scope_id', 'policy_group',
             'family', 'candidate_psi', 'group')
GROUP_KEYS = ('comparison_view', 'policy_group', 'family', 'candidate_psi')


def require(value, message):
    if not bool(value):
        raise RuntimeError('MUD1 independent replay: ' + message)


def _norm(value):
    if value is None or pd.isna(value):
        return None
    return value.item() if isinstance(value, np.generic) else value


def _key(row, fields):
    return tuple(_norm(row.get(name)) for name in fields)


def _lookup(frame, fields):
    result = {}
    for row in frame.to_dict('records'):
        key = _key(row, fields)
        require(key not in result, 'unique derived table record ' + str(key))
        result[key] = row
    return result


def _close(observed, expected, limit, errors, name):
    if expected is None:
        require(pd.isna(observed), 'empty state conditional mean remains NA')
        return
    error = abs(float(observed) - float(expected))
    require(math.isfinite(error) and error <= limit, name + ' numerical addback')
    errors[name] = max(errors.get(name, 0.), error)


def _confusion(frame, suffix):
    # Independent crosstab implementation, rather than the producer bincount.
    return pd.crosstab(frame.true_class.astype(int), frame['prediction_' + suffix].astype(int))\
        .reindex(index=range(6), columns=range(6), fill_value=0).to_numpy(dtype=np.int64)


def _f1(matrix):
    values = []
    for label in range(6):
        denominator = int(matrix[label, :].sum() + matrix[:, label].sum())
        values.append(0. if denominator == 0 else 2. * int(matrix[label, label]) / denominator)
    return np.asarray(values)


def _identity(view, aggregation, part, sid=None, mask=None):
    return dict(comparison_view=view, aggregation=aggregation, scope_id=sid,
                policy_group=str(part.policy_group.iloc[0]), family=str(part.family.iloc[0]),
                candidate_psi=int(part.candidate_psi.iloc[0]), group=mask)


def _units(frame, view):
    for (sid, family, psi), part in frame.groupby(['scope_id', 'family', 'candidate_psi'], sort=False):
        yield _identity(view, 'scope', part, sid=sid, mask=str(part.group.iloc[0])), part
    for (policy_group, family, psi), part in frame.groupby(['policy_group', 'family', 'candidate_psi'], sort=False):
        for mask, sub in part.groupby('group', sort=False):
            yield _identity(view, 'mask', sub, mask=mask), sub
        yield _identity(view, 'policy_group', part), part


def run(index, cfg, selection):
    """Return independent JSON audit; do not modify any producer artifact."""
    c.guard()
    candidates = artifacts.load_frame(index['candidates'])
    selected = artifacts.load_frame(index['selected'])
    require(len(candidates) == 17280 and len(selected) == 8640, 'complete paired row counts')
    require(candidates.scope_id.nunique() == selected.scope_id.nunique() == 120,
            'all120 source scopes retained')
    require(not candidates.duplicated(['scope_id', 'family', 'candidate_psi', 'visit_id']).any()
            and not selected.duplicated(['scope_id', 'family', 'visit_id']).any(),
            'unique paired logical keys')
    choices = selection.get('choices', selection)
    zero_groups = sum(int(direction) == 0 for value in choices.values() for direction in value.values())
    require(int(selected.candidate_psi.eq(0).sum()) == zero_groups * 144,
            'all uniform-selected groups have complete self-comparisons')
    source = {scope['id']: scope for scope in cfg['source_tasks']}
    require(set(candidates.scope_id) == set(selected.scope_id) == set(source)
            and len(source) == 120 and len(cfg['policy_groups']) == 20,
            'complete registered source-only universe')
    states = artifacts.load_frame(index['tables']['loss-state_contributions'])
    conditional = artifacts.load_frame(index['tables']['loss-conditional_loss'])
    loss_tables = {name: artifacts.load_frame(index['tables']['loss-' + name + '_loss'])
                   for name in ('scope', 'mask', 'group')}
    mask_f1 = artifacts.load_frame(index['tables']['competition-mask_F1'])
    group_f1 = artifacts.load_frame(index['tables']['competition-group_F1'])
    state_lookup = _lookup(states, UNIT_KEYS + ('subset', 'loss', 'decision_state'))
    conditional_lookup = _lookup(conditional, UNIT_KEYS + ('subset', 'loss'))
    loss_lookup = {name: _lookup(value, UNIT_KEYS) for name, value in loss_tables.items()}
    mf = _lookup(mask_f1, GROUP_KEYS + ('group',))
    gf = _lookup(group_f1, GROUP_KEYS)
    errors = {}; units = 0; checked_states = 0; f1_masks = 0; f1_groups = 0
    exact_count_checks = 0; total_repaired = total_new = 0
    for view, frame in (('candidate', candidates), ('selected', selected)):
        before = frame.prediction_before.to_numpy(int)
        after = frame.prediction_after.to_numpy(int)
        truth = frame.true_class.to_numpy(int)
        expected_state = np.asarray(['CC' if a == y and b == y else 'RC' if b == y
                                    else 'NE' if a == y else 'WW'
                                    for y, a, b in zip(truth, before, after)])
        require(np.array_equal(expected_state, frame.decision_state.to_numpy(str))
                and np.array_equal(truth == before, frame.correct_before.to_numpy(bool))
                and np.array_equal(truth == after, frame.correct_after.to_numpy(bool)),
                'four states independently derived from truth and both argmaxes')
        for identity, part in _units(frame, view):
            c.guard(); units += 1
            n = len(part); unit_key = _key(identity, UNIT_KEYS)
            agg = identity['aggregation']; table_name = 'group' if agg == 'policy_group' else agg
            require(unit_key in loss_lookup[table_name], 'loss unit exists in sealed table')
            row = loss_lookup[table_name][unit_key]
            require(n == {'scope':24, 'mask':48, 'policy_group':144}[agg],
                    'original query quality per aggregation unit')
            repaired = int(part.decision_state.eq('RC').sum())
            new = int(part.decision_state.eq('NE').sum())
            correct0 = int(part.correct_before.sum()); correct1 = int(part.correct_after.sum())
            require(correct1-correct0 == repaired-new
                    and row['repaired'] == repaired and row['new_error'] == new
                    and row['correct_before'] == correct0 and row['correct_after'] == correct1,
                    'integer repair-minus-new accuracy identity')
            exact_count_checks += 1
            if agg == 'policy_group':
                total_repaired += repaired; total_new += new
            masks = {'all':np.ones(n, dtype=bool), 'U':part.is_U.to_numpy(bool),
                     'C':~part.is_U.to_numpy(bool)}
            for loss in ('CE', 'Brier'):
                before_loss = part[loss+'_before'].to_numpy(float)
                after_loss = part[loss+'_after'].to_numpy(float)
                delta = after_loss-before_loss
                require(np.isfinite(delta).all(), 'finite saved proper-loss change')
                r0, r1 = float(before_loss.mean()), float(after_loss.mean())
                limit = 1e-12+1e-10*max(abs(r0), abs(r1))
                _close(part['delta_'+loss].to_numpy(float).max(), delta.max(),
                       limit, errors, 'saved_delta_max')
                require(float(np.max(np.abs(delta-part['delta_'+loss].to_numpy(float)))) <= limit,
                        'every paired raw loss difference')
                _close(row[loss+'_before'], r0, limit, errors, 'loss_before')
                _close(row[loss+'_after'], r1, limit, errors, 'loss_after')
                _close(row['delta_'+loss], float(delta.mean()), limit, errors, 'loss_delta')
                for subset, mask in masks.items():
                    contribution_sum = 0.; gross = {'gross_gain':0., 'gross_harm':0., 'absolute_change':0.}
                    records = []
                    for state in STATES:
                        key = unit_key+(subset, loss, state)
                        require(key in state_lookup, 'all four states including empty states stored')
                        stored = state_lookup[key]
                        take = mask & (expected_state[frame.index.get_indexer(part.index)] == state)
                        # part retains the producer frame index, but state masks
                        # are also checked directly to avoid positional assumptions.
                        require(np.array_equal(take, mask & part.decision_state.eq(state).to_numpy(bool)),
                                'independent state subset alignment')
                        values = delta[take]; count = len(values)
                        contribution = float(sum(float(v) for v in values)/n)
                        gain = float(sum(max(-float(v), 0.) for v in values)/n)
                        harm = float(sum(max(float(v), 0.) for v in values)/n)
                        absolute = float(sum(abs(float(v)) for v in values)/n)
                        require(int(stored['count']) == count, 'exact state subset count')
                        _close(stored['original_mass'], count/n, limit, errors, 'state_quality')
                        _close(stored['weighted_contribution'], contribution, limit, errors, 'state_contribution')
                        _close(stored['conditional_loss_change'], float(values.mean()) if count else None,
                               limit, errors, 'state_conditional')
                        for name, value in [('gross_gain', gain), ('gross_harm', harm), ('absolute_change', absolute)]:
                            _close(stored[name], value, limit, errors, name); gross[name] += value
                        contribution_sum += contribution; records.append((stored, gain, harm, absolute))
                        checked_states += 1
                    target = float(sum(float(v) for v in delta[mask])/n)
                    _close(contribution_sum, target, limit, errors, 'state_addback')
                    cond = conditional_lookup[unit_key+(subset, loss)]
                    _close(cond['weighted_contribution'], target, limit, errors, 'conditional_contribution')
                    _close(cond['loss_change'], float(delta[mask].mean()), limit, errors, 'conditional_change')
                    for stored, gain, harm, absolute in records:
                        for name, value in [('gross_gain', gain), ('gross_harm', harm), ('absolute_change', absolute)]:
                            expected = value/gross[name] if gross[name] > 0. else None
                            _close(stored[name+'_share'], expected, limit, errors, 'gross_share')
                u = float(delta[masks['U']].mean()); cc = float(delta[masks['C']].mean())
                _close(float(delta.mean()), u/3+2*cc/3, limit, errors, 'CU_quality_addback')

        for group_key, part in frame.groupby(['policy_group', 'family', 'candidate_psi'], sort=False):
            c.guard(); policy_group, family, psi = group_key
            identity = dict(comparison_view=view, policy_group=policy_group, family=family,
                            candidate_psi=int(psi))
            values = []
            for mask, sub in part.groupby('group', sort=False):
                require(len(sub) == 48 and sub.scope_id.nunique() == 2 and set(sub.inner_index) == {0, 1},
                        'two full inner scopes pooled before F1')
                scope = source[sub.scope_id.iloc[0]]; u = scope['missing']; cc = [j for j in range(6) if j not in u]
                cm0, cm1 = _confusion(sub, 'before'), _confusion(sub, 'after')
                ff0, ff1 = _f1(cm0), _f1(cm1)
                expected = dict(F1_U_before=float(ff0[u].mean()), F1_U_after=float(ff1[u].mean()),
                    F1_C_before=float(ff0[cc].mean()), F1_C_after=float(ff1[cc].mean()),
                    F1_all_before=float(ff0.mean()), F1_all_after=float(ff1.mean()))
                for name in ('U', 'C', 'all'):
                    expected['delta_F1_'+name] = expected['F1_'+name+'_after']-expected['F1_'+name+'_before']
                observed = mf[_key(dict(identity, group=mask), GROUP_KEYS+('group',))]
                for key, value in expected.items():
                    _close(observed[key], value, 1e-12, errors, 'mask_F1')
                repaired = int(sub.decision_state.eq('RC').sum()); new = int(sub.decision_state.eq('NE').sum())
                require(int(np.trace(cm1)-np.trace(cm0)) == repaired-new
                        and observed['delta_correct'] == repaired-new,
                        'independent full confusion accuracy change')
                values.append(expected); f1_masks += 1
            require(len(values) == 3, 'all three mask F1 values retained')
            observed = gf[_key(identity, GROUP_KEYS)]
            for key in values[0]:
                _close(observed[key], sum(value[key] for value in values)/3,
                       1e-12, errors, 'group_F1')
            f1_groups += 1

    require(units == 1800 and checked_states == len(states) == 43200,
            'all scope/mask/group four-state proper-loss rows independently replayed')
    require(f1_masks == len(mask_f1) == 540 and f1_groups == len(group_f1) == 180,
            'all source candidate/selected F1 table rows independently replayed')
    return dict(passed=True, schema='MUD1-independent-owned-table-replay-v1',
        candidate_rows=17280, selected_rows=8640, source_scopes=120, policy_groups=20,
        selected_uniform_rows=zero_groups*144, checked_loss_units=units,
        checked_four_state_rows=checked_states, exact_accuracy_count_checks=exact_count_checks,
        checked_mask_F1_rows=f1_masks, checked_group_F1_rows=f1_groups,
        repaired_role_events_in_candidate_and_selected=total_repaired,
        new_error_role_events_in_candidate_and_selected=total_new,
        max_errors=errors, full_six_class_CM_used=True, mask_F1_before_group_average=True,
        independent_implementation=True, producer_math_modules_imported=False,
        owns_only_sealed_derived_tables=True, old_input_package_reads=0,
        raw_feature_reads=0, model_reads=0, new_training=0, new_inference=0,
        new_H_scoring=0, H_reads=0, forbidden_target_U_reads=0)
