"""Additive proper-loss decomposition of frozen META prediction changes."""
from __future__ import annotations

import numpy as np
import pandas as pd

STATES = ('CC', 'RC', 'NE', 'WW')
ABS_TOL = 1.e-12
REL_TOL = 1.e-10


def _require(condition, message):
    if not bool(condition):
        raise ValueError('MUD1 loss decomposition: ' + message)


def _limit(before, after):
    return ABS_TOL + REL_TOL * max(abs(before), abs(after))


def _selection_audits(selection):
    result = {}
    for item in selection['audits']:
        key = (item['policy_group'], item['family'])
        _require(key not in result, 'unique frozen selection audit')
        result[key] = item
    return result


def _unit(part, identity, scopes_count, state_rows, conditional_rows, max_errors):
    n = len(part)
    _require(n == 24 * scopes_count, 'complete24 query rows per contributing scope')
    weight = 1. / n
    _require(set(part.decision_state) <= set(STATES), 'four-state alphabet')
    _require(part.true_class.value_counts().reindex(range(6), fill_value=0).eq(n // 6).all(),
             'all-six-class balanced original query support')
    _require(np.isclose(part.row_mass.to_numpy(float), 1./24., atol=0., rtol=0.).all(), 'unmodified scope row mass')
    base = dict(identity, rows=n, scopes=scopes_count, query_mass_per_row=weight,
                repaired=int(part.decision_state.eq('RC').sum()),
                new_error=int(part.decision_state.eq('NE').sum()),
                correct_before=int(part.correct_before.sum()), correct_after=int(part.correct_after.sum()))
    _require(base['correct_after'] - base['correct_before'] == base['repaired'] - base['new_error'],
             'integer accuracy repair/new-error identity')
    base['accuracy_change'] = (base['correct_after'] - base['correct_before']) / n
    subset_masks = {'all': np.ones(n, dtype=bool), 'U': part.is_U.to_numpy(bool), 'C': ~part.is_U.to_numpy(bool)}
    _require(subset_masks['U'].sum() == n // 3 and subset_masks['C'].sum() == n * 2 // 3,
             'fixed U/C original support')
    for loss in ('CE', 'Brier'):
        before = part[loss + '_before'].to_numpy(float)
        after = part[loss + '_after'].to_numpy(float)
        delta = part['delta_' + loss].to_numpy(float)
        _require(np.isfinite(before).all() and np.isfinite(after).all() and np.isfinite(delta).all(), 'finite original proper losses')
        rb, ra = float(before.mean()), float(after.mean())
        expected, direct = ra - rb, float(delta.mean())
        err = abs(expected - direct)
        _require(err <= _limit(rb, ra), 'direct loss differences add back')
        max_errors['delta_definition'] = max(max_errors['delta_definition'], err)
        base.update({loss + '_before': rb, loss + '_after': ra, 'delta_' + loss: direct,
                     loss + '_gross_gain': float(np.maximum(-delta, 0.).mean()),
                     loss + '_gross_harm': float(np.maximum(delta, 0.).mean()),
                     loss + '_absolute_change': float(np.abs(delta).mean())})
        state_total = 0.
        for subset, mask in subset_masks.items():
            count = int(mask.sum())
            cond_before, cond_after = float(before[mask].mean()), float(after[mask].mean())
            cond_delta = float(delta[mask].mean())
            conditional_rows.append(dict(identity, subset=subset, loss=loss, rows=count,
                original_mass=count * weight, loss_before=cond_before, loss_after=cond_after,
                loss_change=cond_delta, weighted_contribution=float(delta[mask].sum() * weight)))
            subtotal = 0.
            for state in STATES:
                take = mask & part.decision_state.eq(state).to_numpy(bool)
                k = int(take.sum())
                dd = delta[take]
                contribution = float(dd.sum() * weight)
                gain = float(np.maximum(-dd, 0.).sum() * weight)
                harm = float(np.maximum(dd, 0.).sum() * weight)
                absolute = float(np.abs(dd).sum() * weight)
                arithmetic_error = max(abs(contribution - (harm - gain)), abs(absolute - harm - gain))
                _require(arithmetic_error <= _limit(rb, ra), 'gross gain/harm identity')
                max_errors['gross_net'] = max(max_errors['gross_net'], arithmetic_error)
                state_rows.append(dict(identity, subset=subset, loss=loss, decision_state=state,
                    count=k, original_mass=k * weight,
                    conditional_loss_change=float(dd.mean()) if k else None,
                    weighted_contribution=contribution, gross_gain=gain, gross_harm=harm,
                    absolute_change=absolute,
                    gross_gain_share=None, gross_harm_share=None, absolute_change_share=None,
                    exact_zero_changes=int(np.equal(dd, 0.).sum()),
                    tolerance_near_zero_changes=int(((np.abs(dd) <= _limit(rb, ra)) & (dd != 0.)).sum()),
                    distinct_contents=int(part.loc[take, 'content_id'].nunique()),
                    distinct_visits=int(part.loc[take, 'visit_id'].nunique())))
                subtotal += contribution
            target = float(delta[mask].sum() * weight)
            err = abs(subtotal - target)
            _require(err <= _limit(rb, ra), 'state contribution sum, retaining original six-class mass')
            max_errors['state_addback'] = max(max_errors['state_addback'], err)
            if subset == 'all':
                state_total = subtotal
        u = float(delta[subset_masks['U']].mean())
        c = float(delta[subset_masks['C']].mean())
        err = abs(direct - (u/3. + 2.*c/3.))
        _require(err <= _limit(rb, ra), 'six-class loss=U/3+2C/3')
        max_errors['C_U_addback'] = max(max_errors['C_U_addback'], err)
        _require(abs(state_total - direct) <= _limit(rb, ra), 'four-state complete risk addback')
        base['delta_' + loss + '_U'], base['delta_' + loss + '_C'] = u, c
    return base


def run(changes, cfg, selection):
    """Build scope/mask/group additive loss tables, without scoring a model.

    ``changes`` is the dictionary returned by ``paired_changes.build``. All
    policy groups present in either view must have all six original scopes.
    """
    tasks = {s['id']: s for s in cfg['source_tasks']}
    frozen = _selection_audits(selection)
    state_rows, conditional_rows = [], []
    scope_rows, mask_rows, group_rows = [], [], []
    max_errors = dict(delta_definition=0., gross_net=0., state_addback=0., C_U_addback=0.,
                      frozen_selection_CE=0., group_aggregation=0.)
    for view, key in (('candidate', 'candidates'), ('selected', 'selected')):
        frame = changes[key]
        _require(isinstance(frame, pd.DataFrame) and not frame.empty, 'nonempty comparison DataFrame')
        _require(set(frame.comparison_view) == {view}, 'separate candidate and selected denominators')
        for (sid, family, psi), part in frame.groupby(['scope_id', 'family', 'candidate_psi'], sort=True):
            _require(sid in tasks, 'registered source scope')
            identity = dict(comparison_view=view, aggregation='scope', scope_id=sid,
                policy_group=part.policy_group.iloc[0], family=family, candidate_psi=int(psi),
                outer=int(part.outer.iloc[0]), role_target=part.role_target.iloc[0],
                excluded_deployment=part.excluded_deployment.iloc[0],
                query_deployment=part.query_deployment.iloc[0], group=part.group.iloc[0],
                inner_index=int(part.inner_index.iloc[0]), selected_psi=int(part.selected_psi.iloc[0]))
            scope_rows.append(_unit(part, identity, 1, state_rows, conditional_rows, max_errors))
        for (policy_group, family, psi), part in frame.groupby(['policy_group', 'family', 'candidate_psi'], sort=True):
            ids = cfg['policy_groups'][policy_group]
            _require(set(part.scope_id) == set(ids) and part.scope_id.nunique() == 6,
                     'six scopes per policy-group candidate')
            identity = dict(comparison_view=view, aggregation='policy_group', scope_id=None,
                policy_group=policy_group, family=family, candidate_psi=int(psi),
                outer=int(part.outer.iloc[0]), role_target=part.role_target.iloc[0],
                excluded_deployment=part.excluded_deployment.iloc[0],
                query_deployment=part.query_deployment.iloc[0], group=None, inner_index=None,
                selected_psi=int(part.selected_psi.iloc[0]))
            _require(part.query_deployment.nunique() == 1, 'fixed pseudo query deployment per policy group')
            masks = []
            for mask, mp in part.groupby('group', sort=True):
                _require(mp.scope_id.nunique() == 2 and set(mp.inner_index) == {0, 1}, 'pool both inner queries within mask')
                mi = dict(identity, aggregation='mask', group=mask)
                value = _unit(mp, mi, 2, state_rows, conditional_rows, max_errors)
                mask_rows.append(value)
                masks.append(value)
            _require(len(masks) == 3, 'three masks with equal outer weight')
            value = _unit(part, identity, 6, state_rows, conditional_rows, max_errors)
            for loss in ('CE', 'Brier'):
                for suffix in ('_before', '_after'):
                    mean = float(np.mean([m[loss + suffix] for m in masks]))
                    err = abs(mean - value[loss + suffix])
                    _require(err <= _limit(value[loss + '_before'], value[loss + '_after']), 'inner-then-mask risk aggregation')
                    max_errors['group_aggregation'] = max(max_errors['group_aggregation'], err)
            audit = frozen[(policy_group, family)]
            expected_before = float(audit['candidate_scores']['0'])
            expected_after = float(audit['candidate_scores'][str(int(psi))])
            err = max(abs(value['CE_before'] - expected_before), abs(value['CE_after'] - expected_after))
            _require(err <= _limit(expected_before, expected_after), 'frozen candidate CE, without reselecting policy')
            max_errors['frozen_selection_CE'] = max(max_errors['frozen_selection_CE'], err)
            value.update(frozen_CE_before=expected_before, frozen_CE_after=expected_after,
                         frozen_CE_improvement=expected_before - expected_after,
                         frozen_selection_replay_error=err,
                         META_is_development_only=True, H_efficacy=False)
            group_rows.append(value)
    state = pd.DataFrame(state_rows)
    # Shares use gross/absolute denominators only, independently within each
    # original-risk subset. Never divide a state contribution by net delta.
    share_keys = ['comparison_view', 'aggregation', 'scope_id', 'policy_group', 'family',
                  'candidate_psi', 'group', 'subset', 'loss']
    for _, indices in state.groupby(share_keys, dropna=False, sort=False).groups.items():
        idx = list(indices)
        for name in ('gross_gain', 'gross_harm', 'absolute_change'):
            total = float(state.loc[idx, name].sum())
            state.loc[idx, name + '_share'] = state.loc[idx, name] / total if total > 0. else None
    tables = dict(state_contributions=state, conditional_loss=pd.DataFrame(conditional_rows),
                  scope_loss=pd.DataFrame(scope_rows), mask_loss=pd.DataFrame(mask_rows),
                  group_loss=pd.DataFrame(group_rows))
    return dict(tables=tables, audit=dict(passed=True, max_errors=max_errors,
        absolute_tolerance=ABS_TOL, relative_tolerance=REL_TOL,
        relative_scale='max(abs(R_before),abs(R_after))',
        candidate_comparison_rows=len(changes['candidates']), selected_comparison_rows=len(changes['selected']),
        state_F1_contribution_computed=False, new_training=0, new_generation=0, new_inference=0,
        policy_reselection=False, H_efficacy=False))
