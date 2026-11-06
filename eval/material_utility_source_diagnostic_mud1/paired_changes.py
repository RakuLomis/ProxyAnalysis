"""Pure, source-only joins of already sealed MUR1 META predictions.

No files, model evaluation, policy selection, or training are performed here.
The caller authenticates and projects the input table before calling ``build``.
"""
from __future__ import annotations

import re
import numpy as np
import pandas as pd

FAMILIES = ('P', 'G', 'D')
PSIS = (-1, 0, 1)
STATES = ('CC', 'RC', 'NE', 'WW')
IDENTITY = ('level', 'role_id', 'outer', 'inner_index', 'excluded_deployment',
            'role_target', 'query_deployment', 'group', 'content_id', 'label_id',
            'protocol', 'is_U', 'true_class')
VALUES = ('arm', 'prediction', 'correct', 'predicted_U', 'CE', 'Brier',
          'confidence', 'true_probability', 'true_margin', 'top_two_margin') + tuple(
              prefix + str(k) for prefix in ('score', 'logp', 'p') for k in range(6))


def _require(condition, message):
    if not bool(condition):
        raise ValueError('MUD1 pairing: ' + message)


def _task_map(cfg):
    tasks = {str(s['id']): s for s in cfg['source_tasks']}
    _require(len(tasks) == len(cfg['source_tasks']), 'unique registered source scopes')
    return tasks


def _choice(selection, group, family):
    value = selection['choices'][group][family]
    _require(type(value) is int and value in PSIS, 'frozen direction in {-1,0,1}')
    return value


def _pair(base, candidate, scope, family, psi, chosen, view):
    keys = ['scope_id', 'visit_id']
    merged = base[list(keys) + list(IDENTITY) + list(VALUES)].merge(
        candidate[list(keys) + list(IDENTITY) + list(VALUES)],
        on=keys, how='outer', suffixes=('_before', '_after'),
        validate='one_to_one', indicator=True, sort=False)
    _require(len(merged) == 24 and merged['_merge'].eq('both').all(), 'exact24 aligned query visits')
    out = merged[keys].copy()
    for column in IDENTITY:
        a, b = merged[column + '_before'], merged[column + '_after']
        _require(a.eq(b).all(), 'unchanged candidate query identity: ' + column)
        out[column] = a
    for column in VALUES:
        out[column + '_before'] = merged[column + '_before']
        out[column + '_after'] = merged[column + '_after']
    out['family'] = family
    out['candidate_psi'] = int(psi)
    out['psi'] = int(psi)  # Explicit convenience alias, not an extra direction.
    out['baseline_psi'] = 0
    out['selected_psi'] = chosen
    out['is_selected'] = int(psi) == chosen
    out['policy_group'] = str(scope['outer']) + '/' + scope['excluded_deployment']
    out['comparison_view'] = view
    out['row_mass'] = 1. / 24.
    before = out.correct_before.to_numpy(bool)
    after = out.correct_after.to_numpy(bool)
    out['decision_state'] = np.select(
        [before & after, ~before & after, before & ~after], ['CC', 'RC', 'NE'], default='WW')
    out['prediction_changed'] = out.prediction_before.ne(out.prediction_after)
    for loss in ('CE', 'Brier'):
        out['delta_' + loss] = out[loss + '_after'] - out[loss + '_before']
        _require(np.isfinite(out['delta_' + loss].to_numpy(float)).all(), 'finite derived ' + loss)
    if psi == 0:
        _require(out.delta_CE.eq(0.).all() and out.delta_Brier.eq(0.).all()
                 and ~out.prediction_changed.any(), 'uniform selection is exact self-comparison')
    return out


def build(frame, cfg, selection):
    """Return candidate +/-1 and complete selected-policy comparison tables.

    Supports the full120-task table or any union of complete six-task policy
    groups, including the fixed f0 24-task pilot. No input object is modified.
    """
    _require(isinstance(frame, pd.DataFrame), 'DataFrame input')
    required = set(('scope_id', 'family', 'psi', 'visit_id')) | set(IDENTITY) | set(VALUES)
    _require(required <= set(frame), 'registered columns present')
    _require(not frame[list(required)].isna().any().any(), 'no missing registered identity or score')
    _require(not frame.duplicated(['scope_id', 'family', 'psi', 'visit_id']).any(), 'unique candidate visit key')
    tasks = _task_map(cfg)
    active = set(frame.scope_id.astype(str))
    _require(active and active <= set(tasks), 'source registration subset')
    _require(set(frame.level) == {'source'}, 'source-level only, not a stage-name filter')
    for group, ids in cfg['policy_groups'].items():
        present = active.intersection(ids)
        _require(not present or present == set(ids), 'do not use partial policy groups')
        if present:
            _require(len(ids) == len(set(ids)) == 6, 'six distinct tasks in each active group')
            definitions = [tasks[sid] for sid in ids]
            _require(all(str(s['outer']) + '/' + s['excluded_deployment'] == group for s in definitions),
                     'group excludes one actual target and outer fold')
            masks = {s['group'] for s in definitions}
            _require(len(masks) == 3 and all(
                {int(s['inner_index']) for s in definitions if s['group'] == mask} == {0, 1}
                for mask in masks), 'three masks with both inner scopes')
    _require(sum(len(set(ids) & active) for ids in cfg['policy_groups'].values()) == len(active),
             'one policy-group membership per active scope')
    candidate_parts, selected_parts = [], []
    for sid, part in frame.groupby('scope_id', sort=True):
        scope = tasks[str(sid)]
        _require(len(part) == 216 and part.role_id.eq(sid).all(), '216 rows and matching role id per scope')
        for field in ('outer', 'inner_index', 'excluded_deployment', 'group'):
            _require(part[field].eq(scope[field]).all(), 'scope metadata: ' + field)
        if 'query_deployment' in scope:
            _require(part.query_deployment.eq(scope['query_deployment']).all(), 'registered pseudo query deployment')
        _require(part.protocol.eq(part.query_deployment).all(), 'query deployment is physical protocol')
        _require(np.array_equal(part.is_U.to_numpy(bool), np.isin(part.true_class.to_numpy(int), scope['missing'])),
                 'registered U class membership')
        group = str(scope['outer']) + '/' + scope['excluded_deployment']
        _require(set(part.family) == set(FAMILIES), 'all three families')
        for family in FAMILIES:
            f = part[part.family.eq(family)]
            _require(set(f.psi) == set(PSIS), 'all three directions')
            chosen = _choice(selection, group, family)
            sub = {}
            for psi in PSIS:
                p = f[f.psi.eq(psi)]
                _require(len(p) == 24 and p.true_class.value_counts().reindex(range(6), fill_value=0).eq(4).all(),
                         '24 rows, four queries for each of six classes')
                expected_arm = 'META-' + family + '-psi' + str(psi)
                _require(p.arm.eq(expected_arm).all() and re.fullmatch(r'META-([PGD])-psi(-1|0|1)', expected_arm),
                         'arm grammar agrees with family and direction')
                _require(np.array_equal(p.correct.to_numpy(bool), p.prediction.to_numpy(int) == p.true_class.to_numpy(int)),
                         'correct flag agrees with truth')
                sub[psi] = p
            for psi in (-1, 1):
                candidate_parts.append(_pair(sub[0], sub[psi], scope, family, psi, chosen, 'candidate'))
            selected_parts.append(_pair(sub[0], sub[chosen], scope, family, chosen, chosen, 'selected'))
    candidates = pd.concat(candidate_parts, ignore_index=True)
    selected = pd.concat(selected_parts, ignore_index=True)
    for table in (candidates, selected):
        _require(not table.duplicated(['scope_id', 'family', 'candidate_psi', 'visit_id']).any(), 'unique output comparison keys')
    _require(len(candidates) == len(active) * 3 * 2 * 24
             and len(selected) == len(active) * 3 * 24, 'candidate and selected denominators')
    return dict(candidates=candidates, selected=selected, audit=dict(
        passed=True, scopes=len(active), input_rows=len(frame),
        candidate_endpoint_comparisons=len(active) * 6, candidate_comparison_rows=len(candidates),
        selected_endpoint_comparisons=len(active) * 3, selected_comparison_rows=len(selected),
        selected_uniform_scope_family_units=int(selected[selected.candidate_psi.eq(0)][['scope_id', 'family']].drop_duplicates().shape[0]),
        selected_uniform_zero_rows=int(selected.candidate_psi.eq(0).sum()),
        independent_sample_count_inferred_from_comparison_rows=False,
        new_training=0, new_generation=0, new_inference=0))
