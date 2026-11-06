"""MFP1 pure source-development scoring, finite selection, and diagnostics.

No file readers, tensor imports, training, query-pre, or actual-H capabilities.
The caller supplies the fully sealed source logits joined with authorized
labels only after the global model/prediction barriers have been verified.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd

VERSION = 'MFP1-complete-source-development-evaluation-v1'
ARMS = ('S', 'P0', 'PW', 'GW')
KAPPAS = (0, 1, 10, 100)
SEEDS = (2026110101, 2026110102, 2026110103)
TIES = (0, 100, 10, 1)
LOGITS = tuple(f'logit_{j}' for j in range(6))
PROBS = tuple(f'prob_{j}' for j in range(6))
KEY = ['scope_id', 'arm', 'kappa', 'seed', 'visit_id']
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 full source evaluation: '+message)


def _tasks(cfg):
    require(isinstance(cfg, dict) and len(cfg.get('source_tasks', [])) == 120,
            'registered120 source tasks required')
    scopes = {s['id']: s for s in cfg['source_tasks']}
    require(len(scopes) == 120, 'unique120 source scope identities')
    groups = cfg.get('policy_groups')
    if groups is None:
        groups = {}
        for sid, s in scopes.items():
            groups.setdefault(str(s['outer'])+'/'+s['excluded_deployment'], []).append(sid)
    require(len(groups) == 20 and set(sid for ids in groups.values() for sid in ids) == set(scopes)
            and sum(len(ids) for ids in groups.values()) == 120,
            '20 policy groups partition120 source tasks')
    for key, ids in groups.items():
        require(len(ids) == len(set(ids)) == 6, 'six META tasks per policy group')
        definitions = [scopes[sid] for sid in ids]
        require(all(str(s['outer'])+'/'+s['excluded_deployment'] == key for s in definitions),
                'policy group respects outer/excluded-deployment scope')
        masks = {s['group'] for s in definitions}
        require(len(masks) == 3 and all(sum(s['group'] == g for s in definitions) == 2 for g in masks),
                'three masks with two inner tasks each')
    return scopes, groups


def score(frame, cfg):
    """Validate115200 sealed logical predictions and return scored long rows.

    Required input: scope_id,arm,kappa,seed,visit_id,content_key,true_class,
    logit_0..5. OFF has kappa=0/seed=0; LOCAL has three registered seed values.
    Optional scope identity columns are checked against the cfg authority.
    """
    require(isinstance(frame, pd.DataFrame), 'pandas source prediction frame')
    needed = set(KEY+['content_key', 'true_class']+list(LOGITS))
    require(needed <= set(frame) and len(frame) == 115200, 'complete115200 labeled logical prediction rows')
    require(not frame[list(needed)].isna().any().any(), 'no missing prediction identity or numerical values')
    out = frame.copy()
    for name in ('kappa', 'seed', 'true_class'):
        raw = pd.to_numeric(out[name], errors='raise')
        require(np.equal(raw.to_numpy(), np.floor(raw.to_numpy())).all(), 'integer '+name)
        out[name] = raw.astype(np.int64)
    require(set(out.arm) == set(ARMS) and set(out.kappa) == set(KAPPAS)
            and not out.duplicated(KEY).any(), 'unique registered arm/candidate prediction identities')
    require(out.true_class.between(0, 5).all(), 'six-class integer label range')
    off = out.kappa.eq(0)
    require(out.loc[off, 'seed'].eq(0).all() and set(out.loc[~off, 'seed']) == set(SEEDS),
            'OFF seed0 and all three registered LOCAL seeds')
    scopes, groups = _tasks(cfg)
    require(set(out.scope_id) == set(scopes), 'source task coverage only; no outer/H scopes')
    fields = dict(role_target='excluded_deployment', query_deployment='query_deployment',
                  outer='outer', group='group', inner_index='inner_index')
    for target, source in fields.items():
        expected = out.scope_id.map({sid: s[source] for sid, s in scopes.items()})
        if target in out:
            require(out[target].astype(str).eq(expected.astype(str)).all(),
                    'independent authoritative '+target+' identity')
        out[target] = expected
    if 'excluded_deployment' in out:
        require(out.excluded_deployment.astype(str).eq(out.role_target.astype(str)).all(),
                'role_target is the actual excluded deployment, not query deployment')
    out['excluded_deployment'] = out.role_target
    out['policy_group'] = out.scope_id.map(
        {sid: str(s['outer'])+'/'+s['excluded_deployment'] for sid, s in scopes.items()})
    expected_u = np.asarray([int(y) in scopes[sid]['missing']
                             for sid, y in zip(out.scope_id, out.true_class)], dtype=bool)
    if 'is_U' in out:
        require(np.array_equal(out.is_U.to_numpy(bool), expected_u), 'original mask labels unchanged')
    out['is_U'] = expected_u
    endpoints = out.groupby(['scope_id', 'arm', 'kappa', 'seed'], sort=False, observed=True)
    require(len(endpoints) == 4800 and endpoints.size().eq(24).all(), '4800 endpoints each24 source-query visits')
    counts = out.groupby(['scope_id', 'arm', 'kappa', 'seed', 'true_class'], sort=False, observed=True).size()
    require(len(counts) == 4800*6 and counts.eq(4).all(), 'each endpoint has four visits for each of six classes')
    require(endpoints.content_key.nunique().eq(6).all(), 'each endpoint has six query contents')
    per_content = out.groupby(['scope_id', 'arm', 'kappa', 'seed', 'content_key'], sort=False, observed=True)
    require(per_content.true_class.nunique().eq(1).all() and per_content.size().eq(4).all(),
            'four repeats per query content with unique business')
    canonical = out[(out.arm == 'S') & out.kappa.eq(0)][
        ['scope_id', 'visit_id', 'content_key', 'true_class']]
    require(len(canonical) == 2880 and not canonical.duplicated(['scope_id', 'visit_id']).any(),
            'canonical120scope24visit query identity')
    identity = out.groupby(['scope_id', 'visit_id'], observed=True)[['true_class', 'content_key']].nunique()
    require(identity.eq(1).all().all(), 'all candidates evaluate identical source query visits and labels')
    require(canonical.content_key.nunique() == 18 and canonical.visit_id.nunique() == 288,
            'source development support is18contents/288 distinct visits')
    logits = out[list(LOGITS)].to_numpy(dtype=np.float64)
    require(np.isfinite(logits).all(), 'finite frozen logits')
    shifted = logits-logits.max(axis=1, keepdims=True)
    require(np.isfinite(shifted).all(), 'finite stable logit differences')
    weights = np.exp(shifted)
    lognorm = np.log(weights.sum(axis=1))
    p = weights/weights.sum(axis=1, keepdims=True)
    y = out.true_class.to_numpy(np.int64)
    index = np.arange(len(out))
    out['prediction'] = logits.argmax(axis=1)
    out['CE'] = lognorm-shifted[index, y]
    one_hot = np.eye(6, dtype=np.float64)[y]
    out['Brier'] = np.square(p-one_hot).sum(axis=1)
    out['correct'] = out.prediction.eq(out.true_class)
    out['confidence'] = p.max(axis=1)
    out['true_probability'] = p[index, y]
    other = logits.copy()
    other[index, y] = -np.inf
    out['true_margin'] = logits[index, y]-other.max(axis=1)
    for j, name in enumerate(PROBS):
        out[name] = p[:, j]
    require(np.isfinite(out[['CE', 'Brier', 'confidence', 'true_probability', 'true_margin']].to_numpy()).all(),
            'finite source-only scored output')
    out.attrs.update(version=VERSION, development_only=True, actual_H_reads=0,
                     logical_endpoints=4800, logical_predictions=115200,
                     independent_query_contents=18, independent_query_visits=288,
                     seed_probability_ensemble=False)
    return out


def selection(scored, cfg):
    """20 independent development groups; full-six CE, never U-F1 selection."""
    scopes, groups = _tasks(cfg)
    require({'CE', 'policy_group', 'kappa', 'seed', 'true_class'} <= set(scored), 'scored source frame')
    choices, audits = {}, []
    for group_key, ids in groups.items():
        block = scored[scored.scope_id.isin(ids)]
        choices[group_key] = {}
        for arm in ARMS:
            arm_rows = block[block.arm.eq(arm)]
            scores, mask_details = {}, []
            for kappa in KAPPAS:
                candidate = arm_rows[arm_rows.kappa.eq(kappa)]
                seeds = (0,) if kappa == 0 else SEEDS
                seed_mask_scores = []
                for mask in sorted({scopes[sid]['group'] for sid in ids}):
                    part = candidate[candidate.group.eq(mask)]
                    per_seed = []
                    for seed in seeds:
                        p = part[part.seed.eq(seed)]
                        require(len(p) == 48 and p.groupby('true_class', observed=True).size().eq(8).all(),
                                'pool two inner queries before class-balanced selection')
                        risk = float(p.groupby('true_class', observed=True).CE.mean().reindex(range(6)).mean())
                        per_seed.append(risk)
                    risk = sum(per_seed)/len(per_seed)
                    seed_mask_scores.append(risk)
                    mask_details.append(dict(policy_group=group_key, arm=arm, kappa=kappa,
                        mask=mask, seed_CE_values=per_seed, full_six_class_CE=risk,
                        query_events_per_seed=48, metric_is_development_only=True))
                scores[kappa] = sum(seed_mask_scores)/3
            minimum = min(scores.values())
            chosen = next(k for k in TIES if scores[k]-minimum <= 1e-12)
            require(scores[chosen] <= scores[0]+1e-12, 'OFF available in finite CE candidate library')
            choices[group_key][arm] = chosen
            audits.append(dict(policy_group=group_key, arm=arm, selected_kappa=chosen,
                candidate_scores={str(k): scores[k] for k in KAPPAS},
                selected_CE=scores[chosen], OFF_CE=scores[0],
                development_CE_change=scores[chosen]-scores[0],
                tie_tolerance=1e-12, tie_preference=list(TIES), scope_ids=list(ids),
                mask_details=mask_details, independent_success_evidence=False))
    return dict(passed=True, version=VERSION, choices=choices, audits=audits,
                policy_groups=20, metric='three-seed mean full-six CE;pool2inner;equal3mask',
                independent_success_evidence=False, actual_H_reads=0, new_training=0,
                seed_selection=False, OFF_in_library=True)


def _pipeline(scored, arm, rule, selected):
    base = scored[scored.arm.eq(arm)]
    selected_rows = []
    for seed in SEEDS:
        if rule == 'OFF':
            part = base[base.kappa.eq(0)].copy()
        elif rule == 'SELECTED':
            keep = np.zeros(len(base), dtype=bool)
            for group_key, choices in selected['choices'].items():
                kappa = int(choices[arm])
                keep |= (base.policy_group.eq(group_key) & base.kappa.eq(kappa)
                         & base.seed.eq(0 if kappa == 0 else seed)).to_numpy(bool)
            part = base.loc[keep].copy()
        else:
            kappa = int(rule[1:])
            part = base[base.kappa.eq(kappa) & base.seed.eq(seed)].copy()
        part['evaluation_seed'] = seed
        part['OFF_seed_alias'] = part.kappa.eq(0)
        selected_rows.append(part)
    result = pd.concat(selected_rows, ignore_index=True)
    require(len(result) == 8640 and not result.duplicated(['evaluation_seed', 'scope_id', 'visit_id']).any(),
            'each pipeline has3 metric seeds each2880 query role events')
    result['method'] = arm+'-'+rule
    return result


def _cm(part):
    return np.bincount(part.true_class.to_numpy(np.int64)*6 +
                       part.prediction.to_numpy(np.int64), minlength=36).reshape(6, 6)


def _f1(cm):
    denom = cm.sum(0)+cm.sum(1)
    return np.divide(2*np.diag(cm), denom, out=np.zeros(6, dtype=np.float64), where=denom > 0)


def _cell(part, missing):
    matrix = _cm(part)
    f1 = _f1(matrix)
    c = [j for j in range(6) if j not in missing]
    u = part.is_U.to_numpy(bool)
    require(u.any() and (~u).any(), 'U and C both remain in full-six competition')
    return dict(F1_U=float(f1[missing].mean()), F1_C=float(f1[c].mean()),
        F1_full=float(f1.mean()), CE_U=float(part.loc[u, 'CE'].mean()),
        CE_C=float(part.loc[~u, 'CE'].mean()), CE_full=float(part.CE.mean()),
        Brier_U=float(part.loc[u, 'Brier'].mean()), Brier_C=float(part.loc[~u, 'Brier'].mean()),
        Brier_full=float(part.Brier.mean()), accuracy_U=float(part.loc[u, 'correct'].mean()),
        accuracy_C=float(part.loc[~u, 'correct'].mean()), accuracy_full=float(part.correct.mean()),
        U_to_C=int((u & part.prediction.isin(c).to_numpy(bool)).sum()),
        C_to_U=int((~u & part.prediction.isin(missing).to_numpy(bool)).sum()),
        U_correct=int(part.loc[u, 'correct'].sum()), C_correct=int(part.loc[~u, 'correct'].sum()),
        U_events=int(u.sum()), C_events=int((~u).sum())), matrix, f1


METRICS = ('F1_U', 'F1_C', 'F1_full', 'CE_U', 'CE_C', 'CE_full',
           'Brier_U', 'Brier_C', 'Brier_full', 'accuracy_U', 'accuracy_C', 'accuracy_full')
COUNTS = ('U_to_C', 'C_to_U', 'U_correct', 'C_correct', 'U_events', 'C_events')


def _mean_metrics(frame):
    return {name: float(frame[name].mean()) for name in METRICS}


def evaluate(scored, cfg, selected):
    """All fixed/selected controls; descriptive source results without CIs."""
    scopes, groups = _tasks(cfg)
    require(len(scored) == 115200 and selected.get('passed') is True,
            'complete scored source library and frozen finite selection')
    missing_by_mask = {}
    for s in scopes.values():
        missing = tuple(int(j) for j in s['missing'])
        require(s['group'] not in missing_by_mask or missing_by_mask[s['group']] == missing,
                'one unchanged missing-business pair per mask')
        missing_by_mask[s['group']] = missing
    pipelines = {}
    cell_rows, business_rows, confusion_rows = [], [], []
    pooled_rows, pooled_confusion_rows = [], []
    for arm in ARMS:
        for rule in ('OFF', 'K1', 'K10', 'K100', 'SELECTED'):
            data = _pipeline(scored, arm, rule, selected)
            method = arm+'-'+rule
            pipelines[method] = data
            for (seed, policy_group, mask), part in data.groupby(
                    ['evaluation_seed', 'policy_group', 'group'], sort=False, observed=True):
                require(len(part) == 48 and part.scope_id.nunique() == 2 and
                        part.true_class.value_counts().reindex(range(6), fill_value=0).eq(8).all(),
                        'primary cell pools exactly two inner full-six query confusion matrices')
                require(part.query_deployment.nunique() == part.role_target.nunique() ==
                        part.outer.nunique() == 1, 'one independently identified policy group')
                deployment = part.query_deployment.iloc[0]
                missing = list(missing_by_mask[mask])
                metrics, matrix, per_class = _cell(part, missing)
                common = dict(method=method, arm=arm, rule=rule, evaluation_seed=int(seed),
                              policy_group=policy_group, outer=int(part.outer.iloc[0]),
                              role_target=part.role_target.iloc[0],
                              query_deployment=deployment, mask=mask)
                cell_rows.append(dict(common, **metrics))
                for label in range(6):
                    bp = part[part.true_class.eq(label)]
                    business_rows.append(dict(common, class_id=label, business=LABELS[label],
                        subset='U' if label in missing else 'C', F1=float(per_class[label]),
                        CE=float(bp.CE.mean()), Brier=float(bp.Brier.mean()),
                        correct=int(bp.correct.sum()), events=len(bp)))
                for truth in range(6):
                    for pred in range(6):
                        confusion_rows.append(dict(common, true_class=truth, prediction=pred,
                                                   count=int(matrix[truth, pred])))
            # Historical alternate summaries pooled five outer policy groups
            # before forming F1.  Keep that useful descriptive view, explicitly
            # separate from the inherited MUR/GDA primary equal-group metric.
            for (seed, deployment, mask), part in data.groupby(
                    ['evaluation_seed', 'query_deployment', 'group'], sort=False, observed=True):
                metrics, matrix, _ = _cell(part, list(missing_by_mask[mask]))
                common = dict(method=method, arm=arm, rule=rule, evaluation_seed=int(seed),
                              query_deployment=deployment, mask=mask,
                              aggregation='secondary_pool_policy_groups_before_F1')
                pooled_rows.append(dict(common, **metrics))
                for truth in range(6):
                    for pred in range(6):
                        pooled_confusion_rows.append(dict(common, true_class=truth, prediction=pred,
                                                         count=int(matrix[truth, pred])))
    cells = pd.DataFrame(cell_rows)
    require(len(cells) == 20*3*60,
            '20 pipelines three seeds sixty equal policy-group/mask primary cells')
    policy_group_rows = []
    for (method, arm, rule, seed, policy_group), part in cells.groupby(
            ['method', 'arm', 'rule', 'evaluation_seed', 'policy_group'], sort=False, observed=True):
        require(len(part) == 3, 'three masks equally averaged within each primary policy group')
        policy_group_rows.append(dict(method=method, arm=arm, rule=rule, evaluation_seed=int(seed),
            policy_group=policy_group, outer=int(part.outer.iloc[0]), role_target=part.role_target.iloc[0],
            query_deployment=part.query_deployment.iloc[0], **_mean_metrics(part),
            **{k: int(part[k].sum()) for k in COUNTS}))
    policy_metrics = pd.DataFrame(policy_group_rows)
    require(len(policy_metrics) == 20*3*20, '1200 method/seed/policy-group primary metric rows')
    seed_rows = []
    for (method, arm, rule, seed), part in policy_metrics.groupby(
            ['method', 'arm', 'rule', 'evaluation_seed'], sort=False, observed=True):
        require(len(part) == 20, 'each metric seed equally averages twenty primary policy groups')
        seed_rows.append(dict(method=method, arm=arm, rule=rule, evaluation_seed=int(seed),
            **_mean_metrics(part), **{k: int(part[k].sum()) for k in COUNTS}))
    seed_metrics = pd.DataFrame(seed_rows)
    overall_rows = []
    for (method, arm, rule), part in seed_metrics.groupby(['method', 'arm', 'rule'], sort=False, observed=True):
        row = dict(method=method, arm=arm, rule=rule, **_mean_metrics(part),
                   seed_count=3, seed_probabilities_ensembled=False, development_only=True)
        for key in ('F1_U', 'F1_C', 'F1_full', 'CE_full', 'Brier_full'):
            row[key+'_seed_min'] = float(part[key].min())
            row[key+'_seed_max'] = float(part[key].max())
        for key in COUNTS:
            row[key+'_seed_mean'] = float(part[key].mean())
        overall_rows.append(row)
    overall = pd.DataFrame(overall_rows)
    def marginal(keys):
        rows = []
        for values, part in cells.groupby(['method', 'arm', 'rule']+keys, sort=False, observed=True):
            values = values if isinstance(values, tuple) else (values,)
            row = dict(zip(['method', 'arm', 'rule']+keys, values))
            row.update(_mean_metrics(part))
            rows.append(row)
        return pd.DataFrame(rows)
    deployment = marginal(['query_deployment'])
    mask = marginal(['mask'])
    worst = deployment.groupby('method', sort=False, observed=True).F1_U.min()
    overall['worst_deployment_F1_U'] = overall.method.map(worst)
    business = pd.DataFrame(business_rows).groupby(
        ['method', 'arm', 'rule', 'class_id', 'business', 'subset'], sort=False,
        observed=True)[['F1', 'CE', 'Brier']].mean().reset_index()
    pooled_cells = pd.DataFrame(pooled_rows)
    pooled_seed_rows = []
    for (method, arm, rule, seed), part in pooled_cells.groupby(
            ['method', 'arm', 'rule', 'evaluation_seed'], sort=False, observed=True):
        require(len(part) == 12, 'secondary pooled view has twelve deployment/mask cells')
        pooled_seed_rows.append(dict(method=method, arm=arm, rule=rule, evaluation_seed=int(seed),
            aggregation='secondary_pool_policy_groups_before_F1', **_mean_metrics(part)))
    pooled_seed = pd.DataFrame(pooled_seed_rows)
    pooled_overall = pooled_seed.groupby(['method', 'arm', 'rule'], sort=False, observed=True)[
        list(METRICS)].mean().reset_index()
    pooled_overall['aggregation'] = 'secondary_pool_policy_groups_before_F1'
    selected_audit_rows, selection_counts = [], []
    for a in selected['audits']:
        row = {k: a[k] for k in ('policy_group', 'arm', 'selected_kappa', 'selected_CE',
                                'OFF_CE', 'development_CE_change')}
        row.update({f'CE_k{k}': float(a['candidate_scores'][str(k)]) for k in KAPPAS})
        selected_audit_rows.append(row)
    for arm in ARMS:
        for kappa in KAPPAS:
            selection_counts.append(dict(arm=arm, kappa=kappa,
                policy_groups=sum(int(choices[arm]) == kappa for choices in selected['choices'].values())))
    comparisons = [
        ('PW-SELECTED', 'PW-OFF', 'same_material_readout'),
        ('PW-SELECTED', 'P0-OFF', 'versus_old_LP'),
        ('PW-SELECTED', 'P0-SELECTED', 'material_policy_with_local_readout'),
        ('PW-SELECTED', 'S-SELECTED', 'same_capacity_strong_post'),
        ('PW-SELECTED', 'GW-SELECTED', 'same_capacity_Group_pipeline'),
        ('PW-K10', 'PW-OFF', 'fixed_k10_same_material_readout'),
        ('PW-K10', 'P0-K10', 'fixed_k10_material_policy'),
        ('PW-K10', 'S-K10', 'fixed_k10_strong_post'),
        ('PW-K10', 'GW-K10', 'fixed_k10_Group_pipeline'),
    ]
    compare_rows, flip_rows, changed_rows = [], [], []
    for candidate, reference, question in comparisons:
        c_metric = overall[overall.method.eq(candidate)].iloc[0]
        r_metric = overall[overall.method.eq(reference)].iloc[0]
        compare_rows.append(dict(candidate=candidate, reference=reference, question=question,
            **{'delta_'+k: float(c_metric[k]-r_metric[k]) for k in METRICS},
            development_only=True, confirmatory_interval_computed=False))
        keys = ['evaluation_seed', 'scope_id', 'visit_id']
        cc, rr = pipelines[candidate], pipelines[reference]
        merged = cc.merge(rr[keys+['prediction', 'correct', 'CE', 'Brier', 'confidence', 'true_margin']],
                          on=keys, suffixes=('', '_ref'), validate='one_to_one')
        require(len(merged) == 8640, 'paired same-query same-metric-seed error comparison')
        merged['repair'] = ~merged.correct_ref & merged.correct
        merged['new_error'] = merged.correct_ref & ~merged.correct
        merged['both_wrong'] = ~merged.correct_ref & ~merged.correct
        merged['changed_class'] = merged.prediction.ne(merged.prediction_ref)
        for seed, part in merged.groupby('evaluation_seed', sort=False, observed=True):
            for name, subset in [('all', part), ('U', part[part.is_U]), ('C', part[~part.is_U])]:
                flip_rows.append(dict(candidate=candidate, reference=reference, question=question,
                    evaluation_seed=int(seed), subset=name, events=len(subset),
                    repairs=int(subset.repair.sum()), new_errors=int(subset.new_error.sum()),
                    both_correct=int((subset.correct & subset.correct_ref).sum()),
                    both_wrong=int(subset.both_wrong.sum()),
                    wrong_class_changed=int((subset.both_wrong & subset.changed_class).sum()),
                    CE_change=float((subset.CE-subset.CE_ref).mean()),
                    Brier_change=float((subset.Brier-subset.Brier_ref).mean())))
        changed = merged[merged.changed_class].copy()
        changed['candidate'], changed['reference'], changed['question'] = candidate, reference, question
        fields = ['candidate', 'reference', 'question']+keys+[
            'content_key', 'role_target', 'query_deployment', 'group', 'true_class', 'is_U',
            'prediction', 'prediction_ref', 'repair', 'new_error', 'both_wrong',
            'CE', 'CE_ref', 'Brier', 'Brier_ref', 'confidence', 'confidence_ref',
            'true_margin', 'true_margin_ref']
        changed_rows.append(changed[fields])
    compare_table = pd.DataFrame(compare_rows)
    error_flips = pd.DataFrame(flip_rows)
    changed = pd.concat(changed_rows, ignore_index=True)
    def changed_summary(keys):
        if not len(changed):
            return pd.DataFrame(columns=['candidate', 'reference']+keys+['repairs', 'new_errors', 'changed_events'])
        groupkeys = ['candidate', 'reference', 'evaluation_seed']+keys
        return changed.groupby(groupkeys, sort=False, observed=True).agg(
            repairs=('repair', 'sum'), new_errors=('new_error', 'sum'),
            changed_events=('changed_class' if 'changed_class' in changed else 'prediction', 'size')).reset_index()
    interaction_rows = []
    indexed = overall.set_index('method')
    for rule in ('K10', 'SELECTED'):
        for metric in METRICS:
            effect = (indexed.loc['PW-'+rule, metric]-indexed.loc['P0-'+rule, metric]) - (
                indexed.loc['PW-OFF', metric]-indexed.loc['P0-OFF', metric])
            interaction_rows.append(dict(rule=rule, metric=metric, difference_in_differences=float(effect),
                interpretation='fixed_same_kappa_structure_interaction' if rule == 'K10' else
                               'independently_selected_learning_program_interaction',
                development_only=True, confirmatory_interval_computed=False))
    cost_rows = []
    for reference in ('PW-OFF', 'P0-OFF', 'S-SELECTED'):
        candidate = 'PW-SELECTED'
        diff = float(indexed.loc[candidate, 'F1_C']-indexed.loc[reference, 'F1_C'])
        cost_rows.append(dict(candidate=candidate, reference=reference, deployment='all',
            delta_C_F1=diff, allowed_loss_pp=1., passed=diff >= -.01, equivalence_claim=False))
        for dep in sorted(deployment.query_deployment.unique()):
            part = deployment[deployment.query_deployment.eq(dep)].set_index('method')
            diff = float(part.loc[candidate, 'F1_C']-part.loc[reference, 'F1_C'])
            cost_rows.append(dict(candidate=candidate, reference=reference, deployment=dep,
                delta_C_F1=diff, allowed_loss_pp=2., passed=diff >= -.02, equivalence_claim=False))
    physical = scored[(scored.arm == 'S') & scored.kappa.eq(0)]
    confidence_rows = []
    for method, data in pipelines.items():
        for seed, seed_part in data.groupby('evaluation_seed', sort=False, observed=True):
            for subset, subset_part in [('all', seed_part), ('U', seed_part[seed_part.is_U]),
                                         ('C', seed_part[~seed_part.is_U])]:
                for status, part in [('all', subset_part), ('correct', subset_part[subset_part.correct]),
                                     ('wrong', subset_part[~subset_part.correct])]:
                    confidence_rows.append(dict(method=method, evaluation_seed=int(seed),
                        subset=subset, status=status, events=len(part),
                        CE=None if not len(part) else float(part.CE.mean()),
                        Brier=None if not len(part) else float(part.Brier.mean()),
                        confidence=None if not len(part) else float(part.confidence.mean()),
                        true_probability=None if not len(part) else float(part.true_probability.mean()),
                        true_margin=None if not len(part) else float(part.true_margin.mean()),
                        overconfident_wrong_ge09=int(((~part.correct) & part.confidence.ge(.9)).sum())))
    summary = dict(passed=True, version=VERSION, evaluation_level='complete_source_development',
        actual_H_reads=0, query_pre_reads=0, new_training=0,
        source_tasks=120, policy_groups=20, logical_endpoints=4800,
        logical_predictions=115200, source_query_contents=physical.content_key.nunique(),
        source_query_distinct_visits=physical.visit_id.nunique(),
        source_query_role_events_per_metric_seed=2880, metric_seeds=list(SEEDS),
        original_OFF_seed0_aliased_for_metric_alignment=True,
        seed_metrics_averaged=True, seed_probabilities_ensembled=False,
        independent_sample_unit='global content;18 registered query contents',
        primary_aggregation='pool two-inner full-six confusion per policy-group/mask;equal3masks;equal20policygroups;mean3seed metrics',
        primary_policy_group_mask_cells_per_seed=60,
        secondary_aggregation='pool five policy groups per actual-query-deployment/mask before F1;descriptive only',
        source_selection_is_development=True, confirmatory_intervals_computed=False,
        main_candidate='PW-SELECTED', main_fixed_regularization='PW-K10',
        performance=overall.to_dict('records'), comparisons=compare_table.to_dict('records'),
        secondary_pooled_performance=pooled_overall.to_dict('records'),
        interaction=pd.DataFrame(interaction_rows).to_dict('records'),
        C_practice_cost=pd.DataFrame(cost_rows).to_dict('records'),
        old_results_unchanged=True)
    tables = dict(overall_metrics=overall, seed_metrics=seed_metrics,
        deployment_metrics=deployment, mask_metrics=mask, business_metrics=business,
        policy_group_mask_seed_metrics=cells, policy_group_seed_metrics=policy_metrics,
        confusion_by_seed_policy_group_mask=pd.DataFrame(confusion_rows),
        deployment_mask_seed_metrics=pooled_cells,
        confusion_by_seed_deployment_mask=pd.DataFrame(pooled_confusion_rows),
        secondary_pooled_overall_metrics=pooled_overall,
        secondary_pooled_seed_metrics=pooled_seed,
        regularization_selection=pd.DataFrame(selected_audit_rows),
        regularization_selection_counts=pd.DataFrame(selection_counts),
        comparisons=compare_table, interaction=pd.DataFrame(interaction_rows),
        C_cost=pd.DataFrame(cost_rows), error_flip_summary=error_flips,
        confidence_by_correctness=pd.DataFrame(confidence_rows),
        error_changed_events=changed,
        error_flips_deployment=changed_summary(['query_deployment', 'is_U']),
        error_flips_business=changed_summary(['true_class', 'is_U']),
        error_flips_content=changed_summary(['content_key', 'query_deployment', 'is_U']))
    return dict(summary=summary, tables=tables)


def synthetic():
    """Tiny formula and finite-selection fixture; no source or asset reads."""
    definitions, groups, rows = [], {}, []
    for outer in range(5):
        for role in ('shadowsocks', 'trojan', 'vless', 'vmess'):
            groupkey = str(outer)+'/'+role
            groups[groupkey] = []
            for mask in range(3):
                for inner in (1, 2):
                    sid = f'source/f{outer}/{role}/G{mask}/i{inner}/fixture'
                    definitions.append(dict(id=sid, outer=outer, excluded_deployment=role,
                        query_deployment='fixture', group='G'+str(mask), inner_index=inner,
                        missing=[2*mask, 2*mask+1]))
                    groups[groupkey].append(sid)
                    for arm in ARMS:
                        for kappa in KAPPAS:
                            seeds = (0,) if kappa == 0 else SEEDS
                            for seed in seeds:
                                # S ties exactly (OFF required); others prefer1.
                                loss = 1. if arm == 'S' else {0: 1., 1: .7, 10: .8, 100: .9}[kappa]
                                for truth in range(6):
                                    for repetition in range(4):
                                        rows.append(dict(scope_id=sid, arm=arm, kappa=kappa, seed=seed,
                                            visit_id=f'{inner}/{truth}/{repetition}', true_class=truth,
                                            policy_group=groupkey, group='G'+str(mask), CE=loss))
    cfg = dict(source_tasks=definitions, policy_groups=groups)
    selected = selection(pd.DataFrame(rows), cfg)
    require(len(selected['choices']) == 20 and all(value == dict(S=0, P0=1, PW=1, GW=1)
            for value in selected['choices'].values()), 'synthetic selection and OFF tie preference')
    cm = np.array([[3, 1, 0, 0, 0, 0], [0, 4, 0, 0, 0, 0], [0, 0, 4, 0, 0, 0],
                   [0, 0, 0, 4, 0, 0], [0, 0, 0, 0, 4, 0], [0, 0, 0, 0, 0, 4]])
    f1 = _f1(cm)
    require(abs(f1[0]-6/7) < 1e-15 and abs(f1[1]-8/9) < 1e-15,
            'synthetic full confusion precision/recall denominator')
    return dict(passed=True, policies=80, source_tasks=120, synthetic_rows=len(rows),
                OFF_tie_preference=True, seed_probabilities_ensembled=False,
                source_data_reads=0, actual_H_reads=0, new_training=0)


def synthetic_end_to_end():
    """Full shape fixture for scoring/selection/tables/report, with zero I/O."""
    import time
    started = time.perf_counter()
    tasks, groups, rows = [], {}, []
    roles = ['shadowsocks', 'trojan', 'vless', 'vmess']
    for outer in range(5):
        for index, role in enumerate(roles):
            groupkey, query = str(outer)+'/'+role, roles[(index+1) % 4]
            groups[groupkey] = []
            for mask in range(3):
                for inner in (1, 2):
                    sid = f'source/f{outer}/{role}/G{mask}/i{inner}/{query}'
                    tasks.append(dict(id=sid, outer=outer, excluded_deployment=role,
                        query_deployment=query, group='G'+str(mask), inner_index=inner,
                        missing=[2*mask, 2*mask+1]))
                    groups[groupkey].append(sid)
                    for arm in ARMS:
                        for kappa in KAPPAS:
                            for seed in ((0,) if kappa == 0 else SEEDS):
                                for truth in range(6):
                                    content = f'content{((outer+inner) % 3)*6+truth}'
                                    for repetition in range(4):
                                        z = np.zeros(6)
                                        z[truth] = {0: 2., 1: 3.5, 10: 3., 100: 1.5}[kappa]
                                        if (truth+repetition+outer) % 7 == 0:
                                            z[(truth+1) % 6] = 3.2
                                        row = dict(scope_id=sid, arm=arm, kappa=kappa, seed=seed,
                                            visit_id=f'{query}/{content}/{repetition}', content_key=content,
                                            true_class=truth)
                                        row.update({name: z[j] for j, name in enumerate(LOGITS)})
                                        rows.append(row)
    cfg = dict(source_tasks=tasks, policy_groups=groups)
    scored = score(pd.DataFrame(rows), cfg)
    chosen = selection(scored, cfg)
    output = evaluate(scored, cfg, chosen)
    require(len(output['tables']['overall_metrics']) == 20 and
            len(output['tables']['seed_metrics']) == 60 and
            len(output['tables']['interaction']) == 24 and
            len(output['tables']['policy_group_mask_seed_metrics']) == 3600 and
            len(output['tables']['policy_group_seed_metrics']) == 1200 and
            len(output['tables']['deployment_mask_seed_metrics']) == 720,
            'full synthetic primary and secondary aggregation coverage')
    primary = output['tables']['overall_metrics'].set_index('method')
    secondary = output['tables']['secondary_pooled_overall_metrics'].set_index('method')
    aggregation_difference = float((primary.F1_U-secondary.F1_U).abs().max())
    require(aggregation_difference > 1e-8,
            'synthetic fixture distinguishes nonlinear equal-policy primary from pooled secondary F1')
    direct = output['tables']['policy_group_mask_seed_metrics'].groupby(
        ['method', 'evaluation_seed', 'policy_group'], observed=True).F1_U.mean().groupby(
        ['method', 'evaluation_seed'], observed=True).mean().groupby('method', observed=True).mean()
    require(float((primary.F1_U-direct).abs().max()) < 1e-15,
            'primary exactly follows pool2inner/mean3mask/mean20groups/mean3seeds')
    broken = scored.copy()
    broken['role_target'] = broken.query_deployment
    try:
        score(broken, cfg)
    except RuntimeError:
        pass
    else:
        raise AssertionError('role_target/query_deployment substitution was accepted')
    try:
        from . import full_report
    except ImportError:
        import full_report
    markdown = full_report.build(output['summary'], output['tables'], chosen)
    require('完整源内实验报告' in markdown and '实际H' in markdown,
            'standalone source report rendering')
    return dict(passed=True, seconds=time.perf_counter()-started, synthetic_rows=len(scored),
                table_rows={k: len(v) for k, v in output['tables'].items()},
                primary_secondary_F1_max_difference=aggregation_difference,
                primary_equal_policy_aggregation_verified=True,
                report_characters=len(markdown), role_query_substitution_rejected=True,
                source_data_reads=0, actual_H_reads=0, new_training=0)
