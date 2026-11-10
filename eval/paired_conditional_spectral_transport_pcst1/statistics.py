"""PCST1 six-class source evaluation with paired, stratified content bootstrap."""
import io
import time

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import torch

from . import common as c
from .pilot import ARMS


LEGACY_SHA = '84648912f5b7e0685d4af0fb9cf15a8a8bcbc559cf9dcacf6d8240a65360e85f'
PRIMARY = (
    ('C1', 'PCST-P-167', 'K00-167'),
    ('C2', 'PCST-P-215', 'K00-215'),
    ('C3', 'PCST-P-215', 'S-215'),
    ('C4', 'PCST-P-215', 'PCST-Perm-215'),
)
SECONDARY = (
    ('D1', 'S-215', 'S-167'),
    ('D2', 'K00-215', 'K00-167'),
    ('D3', 'PCST-P-215', 'PCST-P-167'),
    ('D4', 'PCST-P-167', 'PCST-Perm-167'),
)
TAIL = .05 / (2 * len(PRIMARY))
DRAWS = 10000
LOGITS = [f'logit_{j}' for j in range(6)]
RAW = ['scope_id', 'arm', 'visit_id', *LOGITS, 'content_id', 'label_id', 'protocol', 'is_U']


def _prior():
    path = c.ROOT / 'eval/pseudo_target_rotation_ptv1/statistics.py'
    with c.private_common():
        prior = c.load_module('_pcst1_reference_statistics', path, LEGACY_SHA)
    # The inherited bootstrap reads ARMS only for its reshape. Other inherited
    # helpers used below are independent of the number of model arms.
    prior.ARMS = ARMS
    return prior


def _score(frame, registry, prior):
    n = len(registry) * len(ARMS) * 24
    c.require(set(frame) == set(RAW) and len(frame) == n
              and set(frame.arm) == set(ARMS) and set(frame.scope_id) == set(registry)
              and not frame.isna().any().any()
              and not frame.duplicated(['scope_id', 'arm', 'visit_id']).any(),
              'complete 8-arm × 360-role held-out score inputs')
    out = frame.copy()
    mapped = out.label_id.map(dict(zip(prior.LABELS, range(6))))
    c.require(mapped.notna().all() and pd.api.types.is_bool_dtype(out.is_U),
              'canonical six labels and explicit boolean U mask')
    out['true_class'] = mapped.astype(np.int64)
    for key in ('excluded_deployment', 'query_deployment', 'group', 'is_historical_direction'):
        out[key] = out.scope_id.map({sid: role[key] for sid, role in registry.items()})
    for sid, part in out.groupby('scope_id', observed=True, sort=False):
        c.guard()
        role = registry[sid]
        visits = part[['visit_id', 'content_id', 'label_id', 'is_U']].drop_duplicates()
        c.require(len(visits) == 24 and visits.visit_id.is_unique
                  and set(visits.content_id) == set(role['validation_contents'])
                  and visits.groupby('content_id', observed=True).size().eq(4).all()
                  and visits.groupby('label_id', observed=True).size().eq(4).all()
                  and part.groupby('arm', observed=True).size().eq(24).all()
                  and set(part.protocol) == {role['query_deployment']}
                  and np.array_equal(part.is_U, np.isin(part.true_class, role['missing'])),
                  'same 24 physical query visits, six labels and legal deployment per role')
    identity = out[['visit_id', 'content_id', 'protocol', 'true_class']].drop_duplicates()
    c.require(len(identity) == 288 and identity.visit_id.is_unique and identity.content_id.nunique() == 18
              and identity.groupby(['protocol', 'content_id'], observed=True).size().eq(4).all()
              and identity.groupby('protocol', observed=True).size().eq(72).all(),
              '18 independent contents and 288 physical visits')
    for flag in (True, False):
        same = out.loc[out.is_historical_direction.eq(flag), 'visit_id']
        c.require(same.nunique() == len(identity), 'same physical support for both direction sets')
    z = out[LOGITS].to_numpy(dtype=np.float64)
    c.require(np.isfinite(z).all() and torch.cuda.is_available(), 'finite CUDA64 logits')
    zz = torch.as_tensor(z, device='cuda', dtype=torch.float64)
    yy = torch.as_tensor(out.true_class.to_numpy(), device='cuda', dtype=torch.long)
    rows = torch.arange(len(out), device='cuda')
    logp = zz.log_softmax(1)
    p = logp.exp()
    c.require(torch.isfinite(logp).all() and torch.isfinite(p).all(), 'finite probabilities without clipping')
    competitor = zz.clone()
    competitor[rows, yy] = float('-inf')
    out['prediction'] = zz.argmax(1).cpu().numpy()
    out['correct'] = out.prediction.eq(out.true_class)
    out['CE'] = (-logp[rows, yy]).cpu().numpy()
    out['Brier'] = (p - torch.nn.functional.one_hot(yy, 6)).square().sum(1).cpu().numpy()
    out['confidence'] = p.max(1).values.cpu().numpy()
    out['true_probability'] = p[rows, yy].cpu().numpy()
    out['true_margin'] = (zz[rows, yy] - competitor.max(1).values).cpu().numpy()
    out['competitor'] = competitor.argmax(1).cpu().numpy()
    out[prior.PROBS] = p.cpu().numpy()
    return out


def _contrasts(overall, boot):
    def difference(weights):
        sample = np.zeros(len(boot['samples']))
        point = 0.
        for arm, coefficient in weights.items():
            sample += coefficient * boot['samples'][:, ARMS.index(arm)]
            point += coefficient * overall.loc[arm, 'F1_U']
        return float(point), sample

    def record(name, weights, tail, primary, candidate=None, reference=None):
        delta, sample = difference(weights)
        lower, upper = np.quantile(sample, (tail, 1-tail), method='linear')
        row = dict(comparison=name, candidate=candidate, reference=reference, contrast=weights,
                   delta_F1_U=delta, lower=float(lower), upper=float(upper),
                   interval_coverage=1-2*tail, lower_quantile=tail, upper_quantile=1-tail,
                   primary=primary, conditional_on_fixed_models=True)
        if primary:
            row.update(supported_positive=bool(lower > 0), family_nominal_coverage=.95, family_comparisons=4)
        if candidate is not None:
            row.update({f'delta_{key}': float(overall.loc[candidate, key]-overall.loc[reference, key])
                        for key in ('F1_C', 'F1_all', 'CE_U', 'CE_C', 'Brier_U', 'Brier_C')})
        return row, sample

    primary = [record(k, {a: 1, b: -1}, TAIL, True, a, b) for k, a, b in PRIMARY]
    secondary = [record(k, {a: 1, b: -1}, .025, False, a, b) for k, a, b in SECONDARY]
    secondary.append(record('D5', {'PCST-P-215': 1, 'K00-215': -1, 'PCST-P-167': -1, 'K00-167': 1},
                            .025, False))
    return ([r for r, _ in primary], [r for r, _ in secondary],
            np.column_stack([d for _, d in [*primary, *secondary]]))


def _costs(overall, deployments):
    result = []
    for dim in (167, 215):
        candidate = f'PCST-P-{dim}'
        for reference in (f'K00-{dim}', f'S-{dim}'):
            for level, subset, allowed_loss in [('overall', overall, .01), *[
                (dep, part.set_index('arm'), .02)
                for dep, part in deployments.groupby('query_deployment', observed=True)
            ]]:
                delta = float(subset.loc[candidate, 'F1_C'] - subset.loc[reference, 'F1_C'])
                result.append(dict(candidate=candidate, reference=reference, level=level,
                                   delta_F1_C=delta, allowed_loss=allowed_loss, passed=delta >= -allowed_loss))
    return result


def _errors(scored, prior):
    flips, flow, breakdown = [], [], []
    for name, candidate, reference in (*PRIMARY, *SECONDARY):
        c.guard()
        part = prior._ledger(scored, candidate, reference, name)
        c.require(len(part) == 8640, 'all held-out role events in each paired error ledger')
        for subset, p in (('all', part), ('U', part[part.is_U]), ('C', part[~part.is_U])):
            flips.append(dict(comparison=name, candidate=candidate, reference=reference,
                              subset=subset, **prior._flips(p)))
        for key, rows in part.groupby(['query_deployment', 'true_class', 'is_U'], observed=True):
            breakdown.append(dict(comparison=name, candidate=candidate, reference=reference,
                                  query_deployment=key[0], true_class=int(key[1]), is_U=bool(key[2]),
                                  **prior._flips(rows)))
        grouped = part.groupby(['is_U', 'true_class', 'prediction_ref', 'prediction'], observed=True).size()
        for key, n in grouped.items():
            flow.append(dict(comparison=name, is_U=bool(key[0]), true_class=int(key[1]),
                             reference_prediction=int(key[2]), candidate_prediction=int(key[3]), count=int(n)))
    return pd.DataFrame(flips), pd.DataFrame(flow), pd.DataFrame(breakdown)


def evaluate(frame, cfg, *, draws=DRAWS):
    """Compute fixed estimands from caller-supplied sealed prediction and truth rows."""
    started = time.perf_counter()
    prior = _prior()
    registry = prior._scopes(cfg)
    scored = _score(frame, registry, prior)
    masks = {role['group']: tuple(role['missing']) for role in registry.values()}
    c.require(len(masks) == 3 and all(masks[role['group']] == tuple(role['missing'])
                                     for role in registry.values()), 'three fixed class masks')
    metrics, business = [], []
    cell_keys = sorted(set(zip(scored.excluded_deployment, scored.query_deployment, scored.group)))
    c.require(len(cell_keys) == 36, 'twelve directions × three masks')
    cell_index = {key: j for j, key in enumerate(cell_keys)}
    identity = scored[['content_id', 'true_class']].drop_duplicates().set_index('content_id').sort_index()
    c.require(identity.index.is_unique and len(identity) == 18, 'one class per global content')
    contents = identity.index.to_list()
    content_index = {key: j for j, key in enumerate(contents)}
    arm_index = {name: j for j, name in enumerate(ARMS)}
    cube = np.zeros((len(ARMS), 36, 18, 6, 6), dtype=np.int64)
    for (arm, ex, q, mask), rows in scored.groupby(
            ['arm', 'excluded_deployment', 'query_deployment', 'group'], observed=True, sort=True):
        c.guard()
        c.require(len(rows) == 240 and rows.scope_id.nunique() == 10
                  and rows.true_class.value_counts().reindex(range(6)).eq(40).all()
                  and rows.is_historical_direction.nunique() == 1,
                  'ten roles and all six classes per pooling cell')
        cell = (ex, q, mask)
        ai, ci = arm_index[arm], cell_index[cell]
        base = dict(arm=arm, excluded_deployment=ex, query_deployment=q, mask=mask,
                    historical=bool(rows.is_historical_direction.iloc[0]))
        met, cm, f1 = prior._cell(rows, masks[mask])
        metrics.append(dict(base, **met))
        for true_class, section in rows.groupby('true_class', observed=True):
            business.append(dict(base, true_class=int(true_class), business=prior.LABELS[true_class],
                                 subset='U' if true_class in masks[mask] else 'C',
                                 F1=float(f1[true_class]), CE=float(section.CE.mean()),
                                 Brier=float(section.Brier.mean()), correct=int(section.correct.sum()),
                                 events=len(section)))
        code = rows.content_id.map(content_index).to_numpy() * 36
        code += rows.true_class.to_numpy() * 6 + rows.prediction.to_numpy()
        cube[ai, ci] = np.bincount(code, minlength=18*36).reshape(18, 6, 6)
        c.require(np.array_equal(cube[ai, ci].sum(0), cm), 'content confusion cube exact replay')
    cells = pd.DataFrame(metrics)
    c.require(len(cells) == len(ARMS)*36 and int(cells.historical.sum()) == len(ARMS)*12,
              'complete pooling cells, historical ring preserved')
    columns = list(prior.METRICS)
    overall = cells.groupby('arm', observed=True)[columns].mean()
    directions = cells.groupby(['arm', 'excluded_deployment', 'query_deployment'], observed=True)[columns].mean().reset_index()
    deployments = cells.groupby(['arm', 'query_deployment'], observed=True)[columns].mean().reset_index()
    by_mask = cells.groupby(['arm', 'mask'], observed=True)[columns].mean().reset_index()
    historical = cells[cells.historical].groupby('arm', observed=True)[columns].mean()
    rotated = cells[~cells.historical].groupby('arm', observed=True)[columns].mean()
    c.require(np.max(np.abs(overall.to_numpy() - (historical/3 + 2*rotated/3).to_numpy())) < 1e-12,
              'fixed historical/rotation weighted replay')
    overall['worst_deployment_F1_U'] = deployments.groupby('arm', observed=True).F1_U.min()
    overall['worst_direction_F1_U'] = directions.groupby('arm', observed=True).F1_U.min()
    boot = prior.bootstrap(cube, identity.true_class.to_numpy(), [masks[m] for _, _, m in cell_keys],
                           guard=c.guard, draws=draws)
    c.require(np.max(np.abs(overall.loc[list(ARMS), 'F1_U'] - boot['point'])) < 1e-12,
              'fixed bootstrap and grouped point agree')
    primary, secondary, contrast_draws = _contrasts(overall, boot)
    costs = _costs(overall, deployments)
    flips, transitions, breakdown = _errors(scored, prior)
    by_business = pd.DataFrame(business)
    overall_business = by_business.groupby(['arm', 'business', 'subset'], observed=True)[
        ['F1', 'CE', 'Brier']].mean().reset_index()
    confusion = pd.DataFrame([
        dict(arm=arm, excluded_deployment=ex, query_deployment=q, mask=mask,
             true_class=y, prediction=p, count=int(cube[ai, ci, :, y, p].sum()))
        for ai, arm in enumerate(ARMS) for ci, (ex, q, mask) in enumerate(cell_keys)
        for y in range(6) for p in range(6)
    ])
    tables = dict(overall=overall.reset_index(), deployment_metrics=deployments, direction_metrics=directions,
                  mask_metrics=by_mask, cell_metrics=cells, historical=historical.reset_index(),
                  rotated=rotated.reset_index(), business_metrics=by_business, overall_business=overall_business,
                  confusion_by_cell=confusion, confusion_overall=confusion.groupby(
                      ['arm', 'true_class', 'prediction'], observed=True)['count'].sum().reset_index(),
                  primary_comparisons=pd.DataFrame(primary), secondary_comparisons=pd.DataFrame(secondary),
                  C_cost=pd.DataFrame(costs), error_flips=flips, error_flows=transitions,
                  error_flips_by_deployment_business=breakdown)
    summary = dict(passed=True, experiment='PCST1', matrix='source-only', roles=len(registry),
                   historical_roles=120, rotated_roles=240, arms=list(ARMS),
                   logical_endpoints=len(registry)*len(ARMS), prediction_rows=len(scored),
                   events_per_arm=8640, independent_contents=len(contents),
                   distinct_physical_visits=int(scored.visit_id.nunique()), primary_cells=36,
                   performance=tables['overall'].to_dict('records'),
                   deployment_performance=deployments.to_dict('records'),
                   historical_performance=tables['historical'].to_dict('records'),
                   rotated_performance=tables['rotated'].to_dict('records'),
                   primary_comparisons=primary, secondary_comparisons=secondary, C_cost=costs,
                   error_flips=flips.to_dict('records'), bootstrap=boot['acceptance'],
                   estimand='full six-class confusion within each 10-role direction-mask cell; equal 36 cells',
                   actual_H_evaluated=False, seconds=time.perf_counter()-started)
    arrays = dict(confusion_content_cube=cube, content_ids=np.asarray(contents),
                  cell_keys=np.asarray(cell_keys), arms=np.asarray(ARMS),
                  shared_content_multiplicities=boot['multiplicities'], bootstrap_F1_U=boot['samples'],
                  contrast_draws=contrast_draws, contrast_names=np.asarray([r['comparison'] for r in primary+secondary]))
    return summary, tables, arrays


def run(attempt, inventory, evaluation):
    """Decode only the sealed P4 scoring product, then bind every statistics table."""
    started = time.perf_counter()
    seal_desc, desc = evaluation['scored_complete'], evaluation['scored']
    seal_path = c.ROOT / c.canonical(seal_desc['path'])
    path = c.ROOT / c.canonical(desc['path'])
    c.require(seal_path.parent == path.parent and seal_path.is_relative_to(attempt)
              and seal_path.name == 'scored-inputs-complete.json'
              and path.name == 'merged-scoring-inputs.parquet', 'only current attempt sealed scoring product')
    source = c.auth_json(seal_path, seal_desc['sha256'], 'PCST1 scored-inputs producer')
    c.require(source['passed'] and source['files'].get(desc['path']) == desc['sha256']
              and source['files'].get(evaluation['predictions_complete']['path'])
                  == evaluation['predictions_complete']['sha256'], 'frozen score and prediction identity')
    verified = c.checked(path, desc['sha256'], 'statistics score product only')
    frame = ds.dataset(str(verified), format='parquet').to_table(columns=RAW).to_pandas()
    c.event(operation='PCST1_statistics_score_projection', path=desc['path'], rows=len(frame), columns=RAW,
            scored_complete=seal_desc, original_query_package_reads=0)
    prior = _prior()
    summary, tables, arrays = evaluate(frame, dict(roles=inventory['roles'], labels=list(prior.LABELS)))
    directory = attempt / 'statistics'
    c.ensure_directory(directory)
    files = [seal_path]
    for name, table in tables.items():
        c.guard()
        out = directory / f'{name}.csv'
        c.atomic(out, table.to_csv(index=False, lineterminator='\n').encode('utf-8'))
        files.append(out)
    stream = io.BytesIO()
    np.savez_compressed(stream, **arrays)
    cube_path = directory / 'bootstrap.npz'
    c.atomic(cube_path, stream.getvalue())
    summary_path = directory / 'summary.json'
    c.immutable(summary_path, summary)
    complete = directory / 'complete.json'
    c.seal(complete, [*files, cube_path, summary_path], experiment='PCST1', phase='P4-statistics',
           role_count=360, prediction_rows=summary['prediction_rows'], statistics_seed=summary['bootstrap']['seed'],
           no_original_query_reads=True)
    c.verify_receipt(complete)
    return dict(summary=c.descriptor(summary_path), complete=c.descriptor(complete),
                seconds=time.perf_counter()-started)


def engineering():
    """Exercise the full shape and paired controls with fabricated score inputs."""
    labels = _prior().LABELS
    deployments = ('p0', 'p1', 'p2', 'p3')
    classes = [[f'c-{y}-{j}' for j in range(5)] for y in range(6)]
    roles, rows = [], []
    for outer in range(5):
        for ex in deployments:
            for q in deployments:
                if q == ex:
                    continue
                for group in range(3):
                    for inner in range(2):
                        sid = f'f{outer}/{ex}/{q}/G{group}/i{inner}'
                        held = [v[(outer+inner) % 3] for v in classes]
                        train = [v for values in classes for v in [k for k in values if k not in held][:3]]
                        missing = (2*group, 2*group+1)
                        historical = q == deployments[(deployments.index(ex)+1) % 4]
                        roles.append(dict(id=sid, kind='source', level='source', outer=outer,
                                          inner_index=inner, excluded_deployment=ex, query_deployment=q,
                                          sources=[p for p in deployments if p not in (ex, q)],
                                          group=f'G{group}', missing=missing, validation_contents=held,
                                          train_contents=train, is_historical_direction=historical))
                        for arm in ARMS:
                            for y, content in enumerate(held):
                                for rep in range(4):
                                    cutoff = (outer+inner+int(q[-1])+y) % 4
                                    cutoff = min(4, cutoff + int(arm.startswith('PCST-P-')))
                                    prediction = y if rep < cutoff else (y+1) % 6
                                    z = {k: 2. if j == prediction else -.5 for j, k in enumerate(LOGITS)}
                                    rows.append(dict(scope_id=sid, arm=arm, visit_id=f'{q}/{content}/{rep}',
                                                     content_id=content, label_id=labels[y], protocol=q,
                                                     is_U=y in missing, **z))
    summary, tables, arrays = evaluate(pd.DataFrame(rows), dict(roles=roles, labels=labels), draws=128)
    c.require(summary['prediction_rows'] == 69120 and summary['logical_endpoints'] == 2880
              and len(summary['primary_comparisons']) == 4 and len(summary['secondary_comparisons']) == 5
              and all(v['supported_positive'] and abs(v['interval_coverage']-.9875) < 1e-15
                      for v in summary['primary_comparisons'])
              and len(tables['C_cost']) == 20 and tables['C_cost'].passed.all()
              and arrays['contrast_draws'].shape == (128, 9), 'fixture paired positive cases and full matrix')
    return dict(passed=True, synthetic_only=True, prediction_rows=summary['prediction_rows'],
                physical_visits=summary['distinct_physical_visits'], roles=summary['roles'],
                primary_family_comparisons=4, secondary_comparisons=5, costs=20,
                bootstrap=summary['bootstrap'])
