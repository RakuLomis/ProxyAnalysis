"""MUD1 artificial-only competition checks; no files, models or Torch."""
from __future__ import annotations

import numpy as np
import pandas as pd
import competition as m


LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')


def _vector(true, probability, rival=None, rival_probability=None):
    value = np.empty(6, dtype=np.float64)
    if rival is None:
        value.fill((1-probability)/5)
    else:
        value.fill((1-probability-rival_probability)/4)
        value[rival] = rival_probability
    value[true] = probability
    m.require(np.all(value > 0) and abs(value.sum()-1) < 1e-14, 'artificial probabilities')
    return value


def _fields(probability, true, missing):
    score = np.log(probability); prediction = int(score.argmax())
    other = score.copy(); other[true] = -np.inf
    row = dict(prediction=prediction, correct=prediction == true,
               predicted_U=prediction in missing, CE=-float(score[true]),
               Brier=float(((probability-np.eye(6)[true])**2).sum()),
               confidence=float(probability.max()), true_probability=float(probability[true]),
               true_margin=float(score[true]-other.max()),
               top_two_margin=float(np.sort(score)[-1]-np.sort(score)[-2]))
    for j in range(6):
        row.update({'score'+str(j):float(score[j]), 'logp'+str(j):float(score[j]),
                    'p'+str(j):float(probability[j])})
    return row


def _pair(scope, family, psi, index, choices):
    true = index // 4; missing = scope['missing']; rival = (true+1) % 6
    before = _vector(true, .6); after = before.copy()
    if index == 0:
        # The strongest nontruth class changes: fixed and dynamic margins differ.
        before = np.asarray([.5, .3, .05, .05, .05, .05])
        after = np.asarray([.45, .03, .4, .04, .04, .04])
    elif index == 1:
        # Repair while true-class probability decreases, so CE increases.
        before = _vector(true, .35, rival, .4); after = _vector(true, .3)
    elif index == 2:
        # New wrong prediction while true-class probability increases: CE decreases.
        before = _vector(true, .3); after = _vector(true, .35, rival, .4)
    elif index == 3:
        # Both remain wrong but predicted membership changes.
        if true in missing:
            old = next(j for j in range(6) if j not in missing)
            new = next(j for j in missing if j != true)
        else:
            old = next(j for j in range(6) if j not in missing and j != true)
            new = missing[0]
        before = _vector(true, .1, old, .7); after = _vector(true, .1, new, .7)
    elif index == 4:
        # Exact zero true margin: argmax tie uses first index, not margin > 0.
        before = _vector(true, .4, 0 if true else 1, .4); after = before.copy()
    elif index == 5:
        before = _vector(true, .5); after = _vector(true, .6)
    elif index == 6:
        before = _vector(true, .5); after = _vector(true, 5/12)
    if psi <= 0:
        after = before.copy()
        if psi == -1 and index == 7:
            after = _vector(true, .7)
    a, b = _fields(before, true, missing), _fields(after, true, missing)
    state = 'CC' if a['correct'] and b['correct'] else 'RC' if b['correct'] else 'NE' if a['correct'] else 'WW'
    content = scope['validation_contents'][true]
    row = dict(scope_id=scope['id'], family=family, candidate_psi=psi,
        visit_id='vless/'+content+'/r'+str(index % 4), policy_group='0/shadowsocks',
        outer=0, group=scope['group'], inner_index=scope['inner_index'],
        role_target='shadowsocks', excluded_deployment='shadowsocks', query_deployment='vless',
        content_id=content, label_id=LABELS[true], true_class=true, is_U=true in missing,
        decision_state=state, prediction_changed=a['prediction'] != b['prediction'],
        is_selected=psi == choices[family], row_mass=1/24,
        delta_CE=b['CE']-a['CE'], delta_Brier=b['Brier']-a['Brier'])
    row.update({key+'_before':value for key,value in a.items()})
    row.update({key+'_after':value for key,value in b.items()})
    return row


def fixture():
    scopes = []
    choices = dict(P=1, G=0, D=-1)
    candidates, selected = [], []
    for mask, missing in m.MASKS.items():
        for inner in (0, 1):
            scope = dict(id='synthetic/f0/shadowsocks/'+mask+'/i'+str(inner)+'/vless',
                         level='source', kind='source', outer=0, group=mask,
                         inner_index=inner, excluded_deployment='shadowsocks',
                         query_deployment='vless', missing=list(missing),
                         validation_contents=['synthetic-content-'+str(j)+'-i'+str(inner) for j in range(6)])
            scopes.append(scope)
            for family in ('P', 'G', 'D'):
                for psi in (-1, 1):
                    candidates.extend(_pair(scope, family, psi, i, choices) for i in range(24))
                selected.extend(_pair(scope, family, choices[family], i, choices) for i in range(24))
    cfg = dict(source_tasks=scopes, labels=list(LABELS),
               policy_groups={'0/shadowsocks':[s['id'] for s in scopes]})
    selection = dict(choices={'0/shadowsocks':choices}, audits=[])
    for family in ('P', 'G', 'D'):
        details = []
        for psi in (-1, 0, 1):
            for mask, missing in m.MASKS.items():
                records = [_pair(s, family, psi, i, choices) for s in scopes if s['group'] == mask for i in range(24)]
                y = np.asarray([r['true_class'] for r in records])
                pred = np.asarray([r['prediction_after'] for r in records])
                cm = np.bincount(y*6+pred, minlength=36).reshape(6, 6)
                tp = np.diag(cm); den = cm.sum(0)+cm.sum(1)
                ff = np.divide(2*tp, den, out=np.zeros(6), where=den > 0)
                details.append(dict(policy_group='0/shadowsocks', family=family, psi=psi, mask=mask,
                    F1_U=float(ff[list(missing)].mean()),
                    F1_C=float(ff[[j for j in range(6) if j not in missing]].mean()),
                    CE_six=float(np.mean([r['CE_after'] for r in records])), confusion=cm.tolist()))
        selection['audits'].append(dict(policy_group='0/shadowsocks', family=family,
                                       selected_psi=choices[family], mask_details=details))
    return pd.DataFrame(candidates), pd.DataFrame(selected), cfg, selection


def run():
    candidates, selected, cfg, selection = fixture()
    result = m.run(candidates, selected, cfg, selection)
    tables = result['tables']
    m.require(result['audit']['passed'] and len(candidates) == 864 and len(selected) == 432,
              'artificial six-scope complete candidate/selected grid')
    m.require(len(tables['group_F1']) == 9 and len(tables['mask_F1']) == 27,
              'two inner pooled before all three masks')
    m.require(set(candidates.decision_state) == set(m.STATES), 'all four decision states observed')
    m.require(bool((candidates.decision_state.eq('RC') & candidates.delta_CE.gt(0)).any())
              and bool((candidates.decision_state.eq('NE') & candidates.delta_CE.lt(0)).any()),
              'CE sign is not implied by repair or new-error state')
    member = tables['membership_transition_counts']
    cross = member.decision_state.eq('WW') & member.predicted_U_before.ne(member.predicted_U_after)
    m.require(int(member.loc[cross, 'count'].sum()) > 0, 'wrong-to-wrong CU membership changes retained')
    margin = tables['margin_visit_changes']
    m.require(bool((margin.delta_fixed_margin-margin.delta_dynamic_margin).abs().gt(.1).any()),
              'fixed baseline competitor and dynamic margin are separate observations')
    m.require(bool(margin.competitor_changed.any()) and
              np.array_equal(margin.competitor_changed.to_numpy(bool),
                             margin.dynamic_competitor_class_before.ne(margin.dynamic_competitor_class_after)),
              'saved strongest-nontruth competitor switch agrees with original scores')
    zero = selected[selected.candidate_psi.eq(0)]
    m.require(len(zero) == 144 and not zero.prediction_changed.any() and zero.delta_CE.eq(0).all(),
              'uniform selected family retained with exact zero change')
    empty = tables['margin_summary'][tables['margin_summary']['count'].eq(0)]
    m.require(len(empty) > 0 and empty.delta_CE.isna().all(), 'empty conditional state remains NA')
    tied = _fields(np.asarray([.4, .4, .05, .05, .05, .05]), 0, [0, 3])
    m.require(tied['correct'] and tied['true_margin'] == 0., 'zero-margin first-index tie can be correct')
    y = np.asarray([0, 0, 1, 1, 2, 2, 3, 4, 5])
    before = np.asarray([0, 2, 1, 1, 0, 2, 3, 4, 5])
    after = np.asarray([0, 1, 1, 1, 0, 2, 3, 4, 5])
    cm0 = np.bincount(y*6+before, minlength=36).reshape(6, 6)
    cm1 = np.bincount(y*6+after, minlength=36).reshape(6, 6)
    m.require(np.trace(cm0) == np.trace(cm1)
              and abs(m.f1(cm0)[[0, 1]].mean()-.75) < 1e-15
              and abs(m.f1(cm1)[[0, 1]].mean()-.65) < 1e-15,
              'same correct count can give a different full-six-class U F1')
    refused = []
    bad_cases = dict(
        duplicate=pd.concat([candidates, candidates.iloc[:1]], ignore_index=True),
        missing_inner=candidates[~candidates.inner_index.eq(1)].copy(),
        missing_direction=candidates[~(candidates.family.eq('P') & candidates.candidate_psi.eq(1))].copy(),
    )
    changed = candidates.copy(); changed.loc[changed.index[0], 'decision_state'] = 'not-a-state'
    bad_cases['changed_state'] = changed
    changed = candidates.copy(); changed.loc[changed.index[0], 'true_class'] = 5
    bad_cases['changed_truth'] = changed
    for name, broken in bad_cases.items():
        try:
            m.run(broken, selected, cfg, selection)
        except RuntimeError:
            refused.append(name)
        else:
            raise RuntimeError('MUD1 synthetic competition accepted '+name)
    return dict(passed=True, synthetic_only=True, file_reads=0, H_reads=0,
        model_reads=0, new_fits=0, new_inference=0,
        original_selection_endpoint_replays=result['audit']['original_selection_endpoint_replays'],
        selection_replay_max_error=result['audit']['original_selection_F1_CE_max_error'],
        all_four_states=True, repair_can_increase_CE=True, new_error_can_decrease_CE=True,
        wrong_to_wrong_CU_preserved=True, same_accuracy_F1_can_differ=True,
        fixed_dynamic_margins_separate=True, empty_group_NA=True,
        uniform_zero_selected_preserved=True, zero_margin_argmax_tie=True,
        rejected_mutations=refused)
