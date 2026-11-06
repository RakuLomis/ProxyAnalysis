"""Analyze authorized DPA1 prediction aliases without opening any payload."""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from . import common as c, metrics
except ImportError:
    import common as c
    import metrics


GATE = 'Gate-K11'
K00 = 'Always-K00'
K11 = 'Always-K11'
PERM = 'Gate-PERM'
OUTCOME = ('F1_U', 'F1_C', 'F1_all', 'CE_U', 'CE_C', 'CE_all', 'Brier_U', 'Brier_C', 'Brier_all')
DIRECTION = ['excluded_deployment', 'query_deployment']


def _average(cells, dimensions, legacy):
    return cells.groupby(['arm', *dimensions], observed=True, sort=True)[list(legacy.METRICS)].mean().reset_index()


def _differences(table, dimensions, references, columns=OUTCOME):
    left = table.loc[table.arm.eq(GATE), [*dimensions, *columns]].set_index(dimensions) if dimensions else None
    records = []
    for ref in references:
        if dimensions:
            right = table.loc[table.arm.eq(ref), [*dimensions, *columns]].set_index(dimensions)
            c.require(left.index.is_unique and right.index.is_unique and set(left.index) == set(right.index),
                      'equal policy metric support for every reported comparison')
            delta = left - right
            for values in delta.reset_index().to_dict('records'):
                records.append(dict(candidate=GATE, reference=ref,
                    **{name: values[name] for name in dimensions},
                    **{f'delta_{name}': float(values[name]) for name in columns}))
        else:
            index = table.set_index('arm')
            c.require(index.index.is_unique and {GATE, ref} <= set(index.index), 'one overall metric row per arm')
            records.append(dict(candidate=GATE, reference=ref,
                **{f'delta_{name}': float(index.at[GATE, name] - index.at[ref, name]) for name in columns}))
    return pd.DataFrame(records)


def _costs(overall, deployments):
    delta = float(overall.set_index('arm').at[GATE, 'F1_C'] - overall.set_index('arm').at[K00, 'F1_C'])
    rows = [dict(candidate=GATE, reference=K00, level='overall', query_deployment=None,
                 delta_F1_C=delta, allowed_loss=.01, passed=delta >= -.01)]
    for dep, part in deployments.groupby('query_deployment', observed=True, sort=True):
        indexed = part.set_index('arm')
        delta = float(indexed.at[GATE, 'F1_C'] - indexed.at[K00, 'F1_C'])
        rows.append(dict(candidate=GATE, reference=K00, level='query_deployment', query_deployment=dep,
                         delta_F1_C=delta, allowed_loss=.02, passed=delta >= -.02))
    return pd.DataFrame(rows)


def development(aliases, masks, legacy):
    """Select one fixed rule on one deployment's already cropped feedback."""
    c.require(len(set(aliases.excluded_deployment)) == 1, 'strict development has one meta-held deployment')
    held = str(aliases.excluded_deployment.iloc[0])
    c.require(held not in set(aliases.query_deployment), 'meta-held deployment excluded from development feedback')
    anchor = aliases.loc[aliases.arm.eq(K00)]
    class_counts = anchor.groupby([*metrics.CELL, 'true_class'], observed=True).size()
    n_cells = len(anchor[metrics.CELL].drop_duplicates())
    c.require(n_cells in (6, 9) and len(class_counts) == 6 * n_cells and class_counts.eq(4).all()
              and anchor.scope_id.nunique() == 3 * n_cells and anchor.content_id.nunique() == 6,
              'three cropped roles per development cell with one content and four visits per class')
    cells, performance = metrics.pool(aliases, masks, legacy)
    deployments = _average(cells, ['query_deployment'], legacy)
    costs = _costs(performance, deployments)
    difference = float(performance.set_index('arm').at[GATE, 'F1_U'] - performance.set_index('arm').at[K00, 'F1_U'])
    utility_pass = difference >= .005
    cost_pass = bool(costs.passed.all())
    return dict(selected_policy=GATE if utility_pass and cost_pass else K00,
                meta_holdout_deployment=held, delta_F1_U=difference, utility_threshold=.005,
                passes_utility_gate=utility_pass, F1_C_cost_pass=cost_pass,
                cells=cells, performance=performance, costs=costs, deployments=deployments)


def _content_metrics(aliases):
    """Report additive scores per content. A single content supplies one class."""
    keys = ['arm', 'query_deployment', 'content_id', 'true_class', 'is_U']
    # Equal repeat/role observations are retained only within a content. The
    # result does not purport to estimate a six-class F1 for one true class.
    return aliases.groupby(keys, observed=True, sort=True).agg(
        CE=('CE', 'mean'), Brier=('Brier', 'mean'), accuracy=('correct', 'mean'),
        events=('visit_id', 'size'), physical_visits=('visit_id', 'nunique'),
        roles=('scope_id', 'nunique')).reset_index()


def confirmation(aliases, masks, legacy):
    """Describe six held contents after each meta-deployment's policy is frozen."""
    anchor = aliases.loc[aliases.arm.eq(K00)]
    c.require(anchor.content_id.nunique() == 6 and set(anchor.true_class) == set(range(6))
              and anchor[['content_id', 'true_class']].drop_duplicates().true_class.is_unique
              and anchor.groupby([*metrics.CELL, 'scope_id'], observed=True).size().eq(24).all(),
              'exact six-content strict support with four visits per class and per role')
    c.require(anchor.groupby(metrics.CELL, observed=True).scope_id.nunique().eq(2).all(),
              'both registered outer folds occur in every confirmation cell')
    cells, performance = metrics.pool(aliases, masks, legacy)
    deployments = _average(cells, ['query_deployment'], legacy)
    directions = _average(cells, DIRECTION, legacy)
    contents = _content_metrics(aliases)
    references = (K00, K11)
    choices = aliases.loc[aliases.arm.eq(GATE), ['scope_id', 'query_deployment', 'endpoint_arm']].drop_duplicates()
    c.require(choices.scope_id.is_unique and choices.endpoint_arm.isin(('K00P', 'K11P')).all(),
              'one fixed eligible endpoint for each confirmation role')
    return dict(cells=cells, performance=performance, deployments=deployments, directions=directions,
                contents=contents, comparisons=_differences(performance, [], references),
                deployment_comparisons=_differences(deployments, ['query_deployment'], references),
                content_comparisons=_differences(contents, ['query_deployment', 'content_id', 'true_class', 'is_U'],
                                                 references, ('CE', 'Brier', 'accuracy')),
                choices=choices, summary=dict(descriptive_only=True, independent_contents=6,
                    physical_visits=int(anchor.visit_id.nunique()), roles=int(anchor.scope_id.nunique()),
                    events_per_arm=len(anchor), enabled_roles=int(choices.endpoint_arm.eq('K11P').sum())))


def _signal(aliases, choices, masks, legacy):
    """Compare fixed K11 with K00 within the registered range-support strata."""
    fixed = aliases.loc[aliases.arm.isin((K00, K11))].copy()
    fixed['enabled'] = fixed.scope_id.map(choices)
    records = []
    for key, part in fixed.groupby([*metrics.CELL, 'enabled'], observed=True, sort=True):
        c.guard()
        ref = part.loc[part.arm.eq(K00)]
        candidate = part.loc[part.arm.eq(K11)]
        c.require(len(ref) == len(candidate) and set(ref.true_class) == set(range(6))
                  and set(candidate.true_class) == set(range(6)), 'matched stratum and six-class competition')
        mask = masks[key[2]]
        rf, _, _ = legacy._cell(ref, mask)
        cf, _, _ = legacy._cell(candidate, mask)
        ce = part.loc[part.is_U].groupby(['content_id', 'arm'], observed=True).CE.mean().unstack('arm')
        c.require(len(ce) > 0 and ce.notna().all().all(), 'paired per-content U CE')
        records.append(dict(**dict(zip([*metrics.CELL, 'enabled'], key)), roles=int(ref.scope_id.nunique()),
                            events_per_arm=len(ref), U_events=int(ref.is_U.sum()),
                            contents=int(ref.content_id.nunique()), U_contents=len(ce),
                            visits=int(ref.visit_id.nunique()), CE_U_benefit=float((ce[K00] - ce[K11]).mean()),
                            delta_F1_U=cf['F1_U'] - rf['F1_U'], delta_F1_C=cf['F1_C'] - rf['F1_C']))
    cells = pd.DataFrame(records)
    enabled = cells.loc[cells.enabled].set_index(metrics.CELL)
    disabled = cells.loc[~cells.enabled].set_index(metrics.CELL)
    common = enabled.index.intersection(disabled.index)
    matched = (enabled.loc[common, ['CE_U_benefit', 'delta_F1_U']]
               - disabled.loc[common, ['CE_U_benefit', 'delta_F1_U']]).reset_index()
    strata = {}
    for name, part in (('enabled', enabled), ('disabled', disabled)):
        strata[name] = dict(cells=len(part), roles=int(part.roles.sum()),
                            CE_U_benefit=float(part.CE_U_benefit.mean()) if len(part) else None,
                            delta_F1_U=float(part.delta_F1_U.mean()) if len(part) else None)
    summary = dict(strata=strata, matched_cells=len(common), discrimination_evaluable=bool(len(common)),
                   matched_CE_U_benefit_difference=float(matched.CE_U_benefit.mean()) if len(common) else None,
                   matched_delta_F1_U_difference=float(matched.delta_F1_U.mean()) if len(common) else None,
                   orientation='CE(K00)-CE(K11); positive favors K11',
                   aggregation='within-cell content-equal CE, equal nonempty cells; F1 from each full-six CM')
    return cells, matched, summary


def _class_tables(aliases, masks, legacy):
    metrics_rows, confusion_rows = [], []
    for key, part in aliases.groupby(['arm', *metrics.CELL], observed=True, sort=True):
        c.guard()
        context = dict(zip(['arm', *metrics.CELL], key))
        _, matrix, f1 = legacy._cell(part, masks[key[-1]])
        for y in range(6):
            true = part.loc[part.true_class.eq(y)]
            metrics_rows.append(dict(**context, true_class=y, is_U=y in masks[key[-1]], F1=float(f1[y]),
                CE=float(true.CE.mean()), Brier=float(true.Brier.mean()), accuracy=float(true.correct.mean()),
                events=len(true), independent_contents=int(true.content_id.nunique())))
            confusion_rows.extend(dict(**context, true_class=y, prediction=prediction,
                                       count=int(matrix[y, prediction])) for prediction in range(6))
    class_cells = pd.DataFrame(metrics_rows)
    business = class_cells.groupby(['arm', 'true_class', 'is_U'], observed=True, sort=True).agg(
        F1=('F1', 'mean'), CE=('CE', 'mean'), Brier=('Brier', 'mean'), accuracy=('accuracy', 'mean'),
        cells=('F1', 'size'), events=('events', 'sum')).reset_index()
    return class_cells, business, pd.DataFrame(confusion_rows)


def _error_tables(aliases, legacy):
    rows, ledgers, by_direction, by_business = [], [], [], []
    for reference in (K00, K11, PERM):
        c.guard()
        name = f'{GATE}−{reference}'
        ledger = legacy._ledger(aliases, GATE, reference, name)
        c.require(len(ledger) == int(aliases.arm.eq(GATE).sum()), 'one error transition for every matched endpoint row')
        context = dict(comparison=name, candidate=GATE, reference=reference)
        for subset, part in (('all', ledger), ('U', ledger.loc[ledger.is_U]), ('C', ledger.loc[~ledger.is_U])):
            rows.append(dict(**context, subset=subset, **legacy._flips(part)))
        for key, part in ledger.groupby([*DIRECTION, 'is_U'], observed=True, sort=True):
            by_direction.append(dict(**context, **dict(zip([*DIRECTION, 'is_U'], key)), **legacy._flips(part)))
        for key, part in ledger.groupby(['true_class', 'is_U'], observed=True, sort=True):
            by_business.append(dict(**context, true_class=int(key[0]), is_U=bool(key[1]), **legacy._flips(part)))
        ledgers.append(ledger)
    return pd.DataFrame(rows), pd.concat(ledgers, ignore_index=True), pd.DataFrame(by_direction), pd.DataFrame(by_business)


def retrospective(aliases, choices, masks, legacy, *, pooled=None):
    """Analyze the full fixed selection and matching alternatives after sealing."""
    actual = aliases.loc[aliases.arm.eq(GATE), ['scope_id', 'endpoint_arm']].drop_duplicates()
    c.require(actual.scope_id.is_unique and set(actual.scope_id) == set(choices)
              and all(type(value) is bool for value in choices.values())
              and np.array_equal(actual.endpoint_arm.eq('K11P').to_numpy(), actual.scope_id.map(choices).to_numpy())
              and actual.endpoint_arm.isin(('K00P', 'K11P')).all(), 'aliases agree with the sealed gate choices')
    c.require(len(actual) in (240, 360) and len(aliases) == 4 * len(actual) * 24,
              'all four policies cover the registered retrospective role population')
    cells, performance = metrics.pool(aliases, masks, legacy) if pooled is None else pooled
    c.require(len(cells) == 4 * (len(actual) // 10) and len(performance) == 4,
              'complete retrospective pooling on the chosen scope')
    directions = _average(cells, DIRECTION, legacy)
    deployments = _average(cells, ['query_deployment'], legacy)
    masks_table = _average(cells, ['group'], legacy)
    costs = _costs(performance, deployments)
    signal_cells, signal_matched, signal_summary = _signal(aliases, choices, masks, legacy)
    class_cells, business, confusion = _class_tables(aliases, masks, legacy)
    flips, flip_rows, flip_directions, flip_business = _error_tables(aliases, legacy)
    enabled = sum(choices.values())
    actual = actual.merge(aliases.loc[aliases.arm.eq(GATE), ['scope_id', *metrics.CELL]].drop_duplicates(),
                          on='scope_id', validate='one_to_one')
    activations = actual.assign(enabled=actual.endpoint_arm.eq('K11P')).groupby(
        metrics.CELL, observed=True, sort=True).enabled.agg(['size', 'sum', 'mean']).reset_index()
    activations = activations.rename(columns={'size': 'roles', 'sum': 'enabled_roles', 'mean': 'enabled_fraction'})
    worst_target = deployments.loc[deployments.arm.eq(GATE)].nsmallest(1, 'F1_U').iloc[0]
    worst_dir = directions.loc[directions.arm.eq(GATE)].nsmallest(1, 'F1_U').iloc[0]
    summary = dict(roles=len(actual), events_per_arm=len(aliases)//4, enabled_roles=enabled,
                   disabled_roles=len(actual)-enabled, enabled_fraction=enabled/len(actual),
                   exact_fixed_policy=K00 if enabled == 0 else K11 if enabled == len(actual) else None,
                   C_cost_pass=bool(costs.passed.all()),
                   worst_query_deployment=dict(query_deployment=str(worst_target.query_deployment),
                                               F1_U=float(worst_target.F1_U)),
                   worst_direction=dict(excluded_deployment=str(worst_dir.excluded_deployment),
                                        query_deployment=str(worst_dir.query_deployment), F1_U=float(worst_dir.F1_U)))
    return dict(cells=cells, performance=performance, signal_cells=signal_cells, signal_matched=signal_matched,
                signal_summary=signal_summary, costs=costs, directions=directions, deployments=deployments,
                masks=masks_table, activations=activations, class_cells=class_cells, by_business=business,
                confusion=confusion, flips=flips, flip_rows=flip_rows, flip_directions=flip_directions,
                flip_business=flip_business, direction_comparisons=_differences(directions, DIRECTION, (K00, K11, PERM)),
                deployment_comparisons=_differences(deployments, ['query_deployment'], (K00, K11, PERM)),
                summary=summary)


def engineering(legacy=None):
    """Synthetic decision, C-cost and matched-strata tests with no inference."""
    legacy = metrics.reference_statistics() if legacy is None else legacy
    masks = {f'G{i}': (2*i, 2*i+1) for i in range(3)}
    deployments = ('D0', 'D1', 'D2', 'D3')

    def fixture(mode):
        rows, choices = [], {}
        for ex in deployments:
            for target in deployments:
                if ex == target or (mode == 'development' and ex != 'D0'):
                    continue
                for group, mask in masks.items():
                    blocks = (((0, 1), (2, 3), (4, 5)) if mode == 'development' else
                              [range(6)] * (2 if mode == 'confirmation' else 10))
                    for block, businesses in enumerate(blocks):
                        sid = f'{ex}/{target}/{group}/{block}'
                        enable = mode != 'retrospective' or block % 2 == 0
                        choices[sid] = enable
                        for y in businesses:
                            content = f'fixture-{y}'
                            for repetition in range(4):
                                visit = f'{target}/{content}/{repetition}'
                                in_u = y in mask
                                p0 = (y + 1) % 6 if in_u and repetition == 0 else y
                                p1 = y if enable else (y + 1) % 6 if in_u and repetition < 2 else y
                                for arm, pred, endpoint in ((K00, p0, 'K00P'), (K11, p1, 'K11P'),
                                                            (GATE, p1 if enable else p0, 'K11P' if enable else 'K00P'),
                                                            (PERM, p0, 'K11Pperm' if enable else 'K00P')):
                                    values = np.full(6, -2., np.float64)
                                    values[pred] = 1.
                                    probs = np.exp(values) / np.exp(values).sum()
                                    competitor = int(np.argmax(np.where(np.arange(6) == y, -np.inf, values)))
                                    rows.append(dict(arm=arm, endpoint_arm=endpoint, scope_id=sid, visit_id=visit,
                                        content_id=content, true_class=y, is_U=in_u, prediction=pred, correct=pred == y,
                                        CE=-np.log(probs[y]), Brier=np.square(probs - (np.arange(6) == y)).sum(),
                                        true_probability=probs[y], confidence=probs[pred], competitor=competitor,
                                        true_margin=values[y]-values[competitor], excluded_deployment=ex,
                                        query_deployment=target, group=group,
                                        **dict(zip(legacy.LOGITS, values)), **dict(zip(legacy.PROBS, probs))))
        return pd.DataFrame(rows), choices

    fake, _ = fixture('development')
    dev = development(fake, masks, legacy)
    c.require(dev['selected_policy'] == GATE and dev['F1_C_cost_pass'], 'strict gain and acceptable C cost enables')
    bad = fake.copy()
    is_c = bad.arm.eq(GATE) & ~bad.is_U
    bad.loc[is_c, 'prediction'] = (bad.loc[is_c, 'true_class'] + 1) % 6
    bad.loc[is_c, 'correct'] = False
    c.require(development(bad, masks, legacy)['selected_policy'] == K00, 'strict C loss forces fixed fallback')
    fake, _ = fixture('confirmation')
    conf = confirmation(fake, masks, legacy)
    c.require(conf['summary']['descriptive_only'] and conf['summary']['independent_contents'] == 6
              and conf['summary']['physical_visits'] == 96 and len(conf['deployment_comparisons']) == 8,
              'strict descriptive six-content confirmation across four deployments')
    fake, choices = fixture('retrospective')
    full = retrospective(fake, choices, masks, legacy)
    c.require(full['summary']['enabled_roles'] == 180 and full['signal_summary']['matched_cells'] == 36
              and full['signal_summary']['matched_CE_U_benefit_difference'] > 0
              and len(full['flip_rows']) == 360*24*3 and full['costs'].passed.all(),
              '36-cell strata, exact per-event flips and matched CE orientation')
    choose_none = dict.fromkeys(choices, False)
    fake = fake.loc[~fake.arm.isin((GATE, PERM))].copy()
    base = fake.loc[fake.arm.eq(K00)]
    fake = pd.concat([fake, base.assign(arm=GATE), base.assign(arm=PERM)], ignore_index=True)
    same = retrospective(fake, choose_none, masks, legacy)
    c.require(same['summary']['exact_fixed_policy'] == K00 and not same['signal_summary']['discrimination_evaluable']
              and same['signal_summary']['strata']['enabled']['CE_U_benefit'] is None,
              'all fallback is an exact policy alias, with unavailable discrimination')
    return dict(passed=True, synthetic_only=True, decision_and_cost_gate=True,
                strict_descriptive_confirmation=True, all_fallback_alias_exact=True,
                matched_cell_signal_and_flip_replay=True, new_fits=0, outcome_payloads_read=0)
