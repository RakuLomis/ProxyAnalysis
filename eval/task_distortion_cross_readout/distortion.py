"""TD1 A: immutable source-score CE, tail and block/oracle diagnostics.

Only the run_a() orchestrator reads files.  Mathematical helpers are pure;
there are no fit, generator, native-table, target-U or H-read interfaces.
"""
from pathlib import Path
import hashlib
import math
import numpy as np
import pandas as pd
import torch
from oracle import (BLOCKS, _labels, _tensor, _require, scaled_equal,
                    block_margins, oracle_eight)

METHODS = ['CC-P-C', 'CC-G-C', 'CC-P-I', 'CC-P-V', 'CC-P-SHUF',
           'CC-G-I', 'CC-G-V', 'Legacy-P0', 'Legacy-G0']
RANDOM = {'CC-P-I', 'CC-P-V', 'CC-P-SHUF', 'CC-G-I', 'CC-G-V'}
FEATURES = [f'Z167-POS_x{i:03d}' for i in range(167)]
LOGITS = [f'logit{i}' for i in range(6)]
TABLES = ['ce-decomposition-visits', 'draw-task-scores', 'tail-contributions',
          'block-margin-contributions', 'block-cross-terms',
          'oracle-eight-combinations', 'oracle-eight-draws']


def _runtime():
    import common
    return common


def ce_decomposition(real_logits, generated_logits, labels):
    z = _tensor(generated_logits)
    r = _tensor(real_logits, z.device)
    _require(z.ndim == 3 and z.shape[1] > 0 and z.shape[2] == 6
             and r.shape == (z.shape[0], 6), 'Expected [N,M,6] and [N,6] logits')
    _require(torch.isfinite(z).all() and torch.isfinite(r).all(), 'Nonfinite CE logits')
    y = _labels(labels, len(z), z.device)
    lp = z.log_softmax(-1)
    real_lp = r.log_softmax(-1)
    bar = z.mean(1)
    bar_lp = bar.log_softmax(-1)
    draw_ce = -lp.gather(-1, y[:, None, None].expand(-1, z.shape[1], 1)).squeeze(-1)
    real_ce = -real_lp.gather(-1, y[:, None]).squeeze(-1)
    bar_ce = -bar_lp.gather(-1, y[:, None]).squeeze(-1)
    mean_ce = draw_ce.mean(1)
    B, J = bar_ce-real_ce, mean_ce-bar_ce
    delta = mean_ce-real_ce
    mean_lse, bar_lse = z.logsumexp(-1).mean(1), bar.logsumexp(-1)
    jlse = mean_lse-bar_lse
    kl_terms = bar_lp.exp()[:, None, :]*(bar_lp[:, None, :]-lp)
    jkl = kl_terms.sum(-1).mean(1)
    audits = dict(
        decomposition=scaled_equal(delta, B+J, mean_ce, real_ce, B, J,
                                   message='CE B+J identity'),
        logsumexp=scaled_equal(J, jlse, mean_ce, bar_ce, mean_lse, bar_lse,
                               message='CE/logsumexp Jensen identity'),
        reverse_KL=scaled_equal(J, jkl, mean_ce, bar_ce, kl_terms.abs().sum(-1).mean(1),
                               message='Reverse output-KL Jensen identity'))
    tolerance = 1e-10*(1+mean_ce.abs()+bar_ce.abs()+mean_lse.abs()+bar_lse.abs())
    _require((J >= -tolerance).all(), 'Negative Jensen cost exceeds floating tolerance')
    real_prediction, draw_prediction = r.argmax(-1), z.argmax(-1)
    return dict(draw_CE=draw_ce, real_CE=real_ce, expected_CE=mean_ce,
                mean_logit_CE=bar_ce, B=B, J=J, J_lse=jlse, J_reverse_KL=jkl,
                signed_CE_gap=delta, absolute_expected_CE_gap=delta.abs(),
                expected_absolute_CE_gap=(draw_ce-real_ce[:, None]).abs().mean(1),
                true_probability=(-draw_ce).exp(), draw_prediction=draw_prediction,
                real_prediction=real_prediction, draw_correct=draw_prediction.eq(y[:, None]),
                real_correct=real_prediction.eq(y), mean_logits=bar, audits=audits,
                min_J=float(J.min()), J_tolerance=tolerance)


def inverse_quantile(values, levels=(.5, .9, .99)):
    x = _tensor(values)
    _require(x.ndim == 2 and x.shape[1] > 0 and torch.isfinite(x).all(),
             'Quantile requires finite [N,M]')
    q = _tensor(levels, x.device)
    _require(((q >= 0)&(q <= 1)).all(), 'Invalid quantile levels')
    cdf = torch.arange(1, x.shape[1]+1, device=x.device, dtype=x.dtype)/x.shape[1]
    ix = torch.searchsorted(cdf, q).clamp_max(x.shape[1]-1)
    return x.sort(1).values.index_select(1, ix)


def visit_tail(loss, alpha=None, count=None):
    """Finite empirical upper tail; fractional boundary mass, no trimming."""
    x = _tensor(loss)
    _require(x.ndim == 2 and x.shape[1] > 0 and torch.isfinite(x).all()
             and (x >= 0).all(), 'Tail requires nonnegative finite [N,M]')
    _require((alpha is None) != (count is None), 'Specify alpha or exact top count')
    m = x.shape[1]
    if alpha is not None:
        _require(0 < alpha <= 1, 'Invalid empirical tail mass')
        wanted = float(alpha)*m
        q = min(int(math.floor(wanted)), m)
        fraction = wanted-q if q < m else 0.
    else:
        _require(isinstance(count, int) and 1 <= count <= m, 'Invalid top-draw count')
        q, fraction, wanted = count, 0., float(count)
    ordered = x.sort(1, descending=True).values
    numerator = ordered[:, :q].sum(1)
    if fraction:
        numerator = numerator+fraction*ordered[:, q]
    denominator = x.sum(1)
    share = torch.where(denominator > 0, numerator/denominator,
                        torch.full_like(denominator, torch.nan))
    return dict(contribution=share, tail_mean=numerator/wanted,
                total_loss=denominator, numerator=numerator,
                total_loss_zero=denominator.eq(0), empirical_mass=wanted/m,
                full_draws=q, fractional_boundary_draw=fraction)


def _np(t):
    return t.detach().cpu().numpy() if torch.is_tensor(t) else np.asarray(t)


def _rel(c, p):
    return Path(p).resolve().relative_to(c.ROOT).as_posix()


def _task_key(r):
    return hashlib.sha256(r['id'].encode()).hexdigest()[:20]


def _paths(c, r):
    result = {'real': c.OLD/'source-probe-predictions'/r['id']/'real.parquet',
              'real_features': c.OLD/'packages'/r['id']/'source-query-post.parquet',
              'labels': c.OLD/'packages'/r['id']/'source-query-label.parquet',
              'probe': c.OLD/'models/probe'/r['id']/'S.pt'}
    for method in METHODS:
        result['features:'+method] = c.OLD/'source-predictions'/r['id']/(method+'.parquet')
        result['logits:'+method] = c.OLD/'source-probe-predictions'/r['id']/(method+'.parquet')
    return result


def _load_task(c, r):
    c.require(r.get('kind') == 'source', 'A may only read registered source tasks')
    paths = _paths(c, r)
    source_hashes = {}
    for name, path in paths.items():
        sidecar = path.with_suffix('.package.json' if name in {'real_features', 'labels'} else '.json')
        info = c.old_read(sidecar, 'A-score')
        source_hashes[_rel(c, path)] = info['sha256']
        source_hashes[_rel(c, sidecar)] = c.sha(sidecar)
    labels = c.old_frame(paths['labels'], 'A-score').sort_values('visit_id').reset_index(drop=True)
    c.require(len(labels) == 24 and labels.visit_id.is_unique, 'A query label scope')
    c.require(set(labels.protocol) == {r['target']}, 'A source query deployment changed')
    target = c.old_frame(paths['real_features'], 'A-score').set_index('visit_id').loc[labels.visit_id]
    real = c.old_frame(paths['real'], 'A-score').set_index('visit_id').loc[labels.visit_id]
    c.require(len(real) == len(target) == 24, 'A real query scope')
    c.require(np.array_equal(real.view, np.zeros(24)), 'A real view ID changed')
    model = c.old_artifact(paths['probe'], 'A-score')
    c.require(set(['weight', 'bias', 'mu', 'scale']) <= set(model), 'A frozen probe schema')
    meta = labels[['visit_id', 'content_id', 'label_id']].copy()
    meta['truth'] = [c.LABELS.index(v) for v in meta.label_id]
    meta['subset'] = np.where(meta.truth.isin(r['missing']), 'U', 'C')
    c.require(int(meta.subset.eq('U').sum()) == 8, 'A C/U coverage')
    for key, value in [('task_id', r['id']), ('role_target', r['role_target']),
                       ('query_deployment', r['target']), ('outer', r['outer']),
                       ('group', r['group']), ('inner_index', r['inner_index'])]:
        meta[key] = value
    return paths, source_hashes, meta, target.reset_index(), real.reset_index(), model


def _draw_frame(c, path, visits, m, features=False):
    wanted = FEATURES if features else LOGITS
    d = c.old_frame(path, 'A-score')
    c.require(len(d) == len(visits)*m and not d.duplicated(['visit_id', 'view']).any(),
              'A draw cardinality/collision')
    index = pd.MultiIndex.from_arrays([np.repeat(visits, m), np.tile(np.arange(m), len(visits))],
                                     names=['visit_id', 'view'])
    d = d.set_index(['visit_id', 'view']).loc[index].reset_index()
    c.require(np.isfinite(d[wanted].to_numpy(float)).all(), 'A nonfinite frozen draw')
    return d


def _repeat_meta(meta, repeat):
    return meta.iloc[np.repeat(np.arange(len(meta)), repeat)].reset_index(drop=True).copy()


def _method_tables(c, r, method, paths, meta, real_features, real_logits, model):
    n, m = len(meta), 64 if method in RANDOM else 1
    feature_frame = _draw_frame(c, paths['features:'+method], meta.visit_id, m, True)
    logit_frame = _draw_frame(c, paths['logits:'+method], meta.visit_id, m)
    generated = c.tensor(feature_frame[FEATURES].to_numpy(float).reshape(n, m, 167))
    z = c.tensor(logit_frame[LOGITS].to_numpy(float).reshape(n, m, 6))
    raw = c.tensor(real_features[FEATURES])
    real = c.tensor(real_logits[LOGITS])
    y = torch.as_tensor(meta.truth.to_numpy(), device=z.device, dtype=torch.long)
    decomp = ce_decomposition(real, z, y)
    block = block_margins(raw, generated, model['weight'], model['scale'], y, real, z)
    oracle = oracle_eight(raw, generated, model['weight'], model['bias'], model['mu'],
                          model['scale'], y, real, z)
    mean_input_logits = ((generated.mean(1)-model['mu'])/model['scale'])@model['weight'].T+model['bias']
    mean_audit = scaled_equal(mean_input_logits, decomp['mean_logits'],
                              message='Linear mean-feature/mean-logit replay')
    visit = meta.copy()
    visit['method'], visit['M'] = method, m
    for name in ['real_CE', 'expected_CE', 'mean_logit_CE', 'B', 'J', 'J_lse',
                 'J_reverse_KL', 'signed_CE_gap', 'absolute_expected_CE_gap',
                 'expected_absolute_CE_gap', 'real_prediction', 'real_correct']:
        visit[name] = _np(decomp[name])
    visit['generated_view_accuracy'] = _np(decomp['draw_correct'].to(torch.float64).mean(1))
    qq = _np(inverse_quantile(decomp['draw_CE']))
    for j, name in enumerate(['P50', 'P90', 'P99']):
        visit['draw_CE_'+name] = qq[:, j]
    visit['draw_CE_max'] = _np(decomp['draw_CE'].max(1).values)
    visit['degenerate_single_draw'] = m == 1

    draw = _repeat_meta(meta, m)
    draw['method'], draw['M'] = method, m
    draw['view'] = np.tile(np.arange(m), n)
    for key, name in [('draw_CE', 'CE'), ('true_probability', 'true_probability'),
                      ('draw_prediction', 'prediction'), ('draw_correct', 'correct')]:
        draw[name] = _np(decomp[key]).reshape(-1)
    draw['real_prediction'] = np.repeat(_np(decomp['real_prediction']), m)
    draw['real_correct'] = np.repeat(_np(decomp['real_correct']), m)
    draw['repaired_vs_real'] = draw.correct & ~draw.real_correct
    draw['added_error_vs_real'] = ~draw.correct & draw.real_correct
    draw['parent_draw_mass'] = 1/m
    margins = z.gather(2, y[:, None, None].expand(-1, m, 1))-z
    for k in range(6):
        draw[f'margin_vs_class{k}'] = _np(margins[:, :, k]).reshape(-1)

    tails = []
    specifications = [('top-1', None, 1), ('top-3', None, 3), ('top-4', None, 4),
                      ('fractional-1pct', .01, None), ('fractional-5pct', .05, None)] if m == 64 else [
                          ('degenerate-single-point', None, 1)]
    for name, alpha, count in specifications:
        result = visit_tail(decomp['draw_CE'], alpha, count)
        frame = meta.copy()
        frame['method'], frame['M'], frame['tail'] = method, m, name
        for key in ['contribution', 'tail_mean', 'total_loss', 'numerator', 'total_loss_zero']:
            frame[key] = _np(result[key])
        for key in ['empirical_mass', 'full_draws', 'fractional_boundary_draw']:
            frame[key] = result[key]
        tails.append(frame)

    contribution = _repeat_meta(meta, m*5)
    contribution['method'], contribution['M'] = method, m
    contribution['view'] = np.tile(np.repeat(np.arange(m), 5), n)
    contribution['competitor'] = np.repeat(_np(block['competitors'])[:, None, :], m, axis=1).reshape(-1)
    effects = _np(block['effects'])
    for j, name in enumerate(BLOCKS):
        contribution[name+'_signed'] = effects[:, :, :, j].reshape(-1)
        contribution[name+'_square'] = (effects[:, :, :, j]**2).reshape(-1)
    contribution['margin_delta'] = _np(block['total']).reshape(-1)
    contribution['real_margin'] = np.repeat(_np(block['real_margin'])[:, None, :], m, axis=1).reshape(-1)
    contribution['generated_margin'] = contribution.real_margin+contribution.margin_delta
    cross = _repeat_meta(meta, 5)
    cross['method'], cross['M'] = method, m
    cross['competitor'] = _np(block['competitors']).reshape(-1)
    for j, name in enumerate(BLOCKS):
        cross[name+'_mean'] = _np(block['mean_effect'])[:, :, j].reshape(-1)
        cross[name+'_E_square'] = _np(block['diagonal_moments'])[:, :, j].reshape(-1)
    for j, name in enumerate(['H96_T11', 'H96_Q60', 'T11_Q60']):
        v = _np(block['cross_moments'])[:, :, j].reshape(-1)
        cross[name+'_E_product'], cross[name+'_twice_E_product'] = v, 2*v
    cross['margin_MSE'] = _np(block['square_error']).reshape(-1)

    oracle_draw = _repeat_meta(meta, m*8)
    oracle_draw['method'], oracle_draw['M'] = method, m
    oracle_draw['view'] = np.tile(np.repeat(np.arange(m), 8), n)
    oracle_draw['mask'] = np.tile(np.arange(8), n*m)
    oracle_draw['parent_draw_mass'] = 1/m
    for key in ['CE', 'true_probability', 'prediction', 'correct']:
        oracle_draw[key] = _np(oracle[key]).reshape(-1)
    oz = _np(oracle['logits'])
    for k in range(6):
        oracle_draw[f'logit{k}'] = oz[:, :, :, k].reshape(-1)
    oracle_draw['real_correct'] = np.repeat(_np(decomp['real_correct']), m*8)
    oracle_draw['full_generated_correct'] = np.repeat(_np(decomp['draw_correct'])[:, :, None], 8, axis=2).reshape(-1)
    oracle_draw['repaired_vs_real'] = oracle_draw.correct & ~oracle_draw.real_correct
    oracle_draw['added_error_vs_real'] = ~oracle_draw.correct & oracle_draw.real_correct
    oracle_draw['repaired_vs_generated'] = oracle_draw.correct & ~oracle_draw.full_generated_correct
    oracle_draw['added_error_vs_generated'] = ~oracle_draw.correct & oracle_draw.full_generated_correct
    oracle_visit = _repeat_meta(meta, 8)
    oracle_visit['method'], oracle_visit['M'] = method, m
    oracle_visit['mask'] = np.tile(np.arange(8), n)
    oracle_visit['expected_CE'] = _np(oracle['CE'].mean(1)).reshape(-1)
    oracle_visit['expected_true_probability'] = _np(oracle['true_probability'].mean(1)).reshape(-1)
    oracle_visit['draw_accuracy'] = _np(oracle['correct'].to(torch.float64).mean(1)).reshape(-1)
    for table in [oracle_draw, oracle_visit]:
        for bit, name in enumerate(BLOCKS):
            table['generated_'+name] = (table['mask'].to_numpy() & (1 << bit)) != 0
        for key, value in oracle['flags'].items():
            table[key] = value
    audits = dict(CE=decomp['audits'], min_J=decomp['min_J'],
                  block_margin=block['margin_audit'], block_square=block['square_audit'],
                  linear_mean=mean_audit, oracle=oracle['audits'])
    return dict(zip(TABLES, [visit, draw, pd.concat(tails, ignore_index=True),
                            contribution, cross, oracle_visit, oracle_draw])), audits


def _verify_marker(c, marker, task_ids=None):
    info = c.read(marker)
    c.require(info.get('passed') is True, 'Unaccepted TD1 A cache marker')
    if task_ids is not None:
        c.require(set(info['task_ids']) == set(task_ids), 'TD1 A cache scope changed')
    for path, expected in info.get('files', {}).items():
        c.checked(c.ROOT/path, expected, 'accepted-TD1-A-cache')
    return info


def _task_run(c, r):
    key = _task_key(r)
    marker = c.OUT/'A/tasks'/key/'complete.json'
    if marker.exists():
        info = _verify_marker(c, marker, [r['id']])
        allowed = set()
        for name, path in _paths(c, r).items():
            allowed.add(_rel(c, path))
            allowed.add(_rel(c, path.with_suffix('.package.json' if name in {'real_features', 'labels'} else '.json')))
        c.require(set(info['sources']) == allowed, 'A cached source capability set changed')
        for path, expected in info['sources'].items():
            c.checked(c.ROOT/path, expected, 'TD1-A-source-resume')
        return info
    paths, sources, meta, target, real, model = _load_task(c, r)
    partitions = {name: [] for name in TABLES}
    audit = {}
    for method in METHODS:
        c.guard()
        tables, audit[method] = _method_tables(c, r, method, paths, meta, target, real, model)
        for name, frame in tables.items():
            partitions[name].append(frame)
    files, row_counts = {}, {}
    for name, frames in partitions.items():
        path = c.OUT/'A'/(name+'.parquet')/('task='+key)/'part.parquet'
        c.require(not path.exists(), 'Unsealed A output exists; inspect before resume')
        d = pd.concat(frames, ignore_index=True)
        c.save(d, path)
        files[_rel(c, path)] = c.sha(path)
        row_counts[name] = len(d)
    result = dict(passed=True, task_ids=[r['id']], sources=sources, files=files,
                  rows=row_counts, audits=audit, actual_H_reads=0,
                  actual_U_training_reads=0, query_pre_reads=0, new_fits=0,
                  new_generator_draws=0, score_only=True)
    c.write(marker, result)
    return result


def _weighted_global_tail(frame, alpha):
    """Parent-visit equal mass; deterministic tie order never selects a model."""
    f = frame.sort_values(['CE', 'task_id', 'visit_id', 'view'],
                          ascending=[False, True, True, True], kind='stable')
    loss, mass = f.CE.to_numpy(float), 1/f.M.to_numpy(float)
    total = float(np.sum(mass))
    before = np.r_[0., np.cumsum(mass)[:-1]]
    selected_mass = np.minimum(mass, np.maximum(alpha*total-before, 0.))
    numerator, denominator = float(selected_mass@loss), float(mass@loss)
    selected = f[selected_mass > 0]
    return dict(tail_mass=alpha, parent_visit_mass=total,
                loss_contribution=numerator/denominator if denominator > 0 else np.nan,
                tail_mean=numerator/(alpha*total), total_loss_zero=denominator == 0,
                selected_draw_exposures=len(selected),
                selected_role_visit_exposures=len(selected[['task_id', 'visit_id']].drop_duplicates()),
                selected_unique_visits=selected.visit_id.nunique(),
                selected_unique_contents=selected.content_id.nunique(),
                selected_query_deployments=selected.query_deployment.nunique(),
                selected_role_targets=selected.role_target.nunique(),
                fractional_boundary_rows=int(((selected_mass > 0)&(selected_mass < mass)).sum()),
                tie_order='CE descending, task_id/visit_id/view ascending')


def _summaries(c, visits, thin_draws, prefix):
    metric_names = ['real_CE', 'expected_CE', 'mean_logit_CE', 'B', 'J',
                    'signed_CE_gap', 'absolute_expected_CE_gap', 'generated_view_accuracy',
                    'real_correct', 'draw_CE_P50', 'draw_CE_P90', 'draw_CE_P99', 'draw_CE_max']
    rows, tails = [], []
    scopes = [(['method'], 'ALL'), (['method', 'subset'], 'C-U'),
              (['method', 'subset', 'query_deployment'], 'query-deployment'),
              (['method', 'subset', 'role_target'], 'role-target'),
              (['method', 'subset', 'label_id'], 'business'),
              (['method', 'subset', 'content_id'], 'content')]
    for keys, name in scopes:
        for key, frame in visits.groupby(keys, sort=True):
            c.guard()
            key = key if isinstance(key, tuple) else (key,)
            row = dict(zip(keys, key))
            row.update(summary_level=name, role_visit_exposures=len(frame),
                       unique_visits=frame.visit_id.nunique(), unique_contents=frame.content_id.nunique(),
                       **{column: float(frame[column].mean()) for column in metric_names})
            rows.append(row)
        for key, frame in thin_draws.groupby(keys, sort=True):
            c.guard()
            key = key if isinstance(key, tuple) else (key,)
            base = dict(zip(keys, key), summary_level=name)
            for alpha in [.01, .05]:
                tails.append(dict(base, **_weighted_global_tail(frame, alpha)))
    paths = []
    for name, d in [('summary', pd.DataFrame(rows)), ('global-tail-contributions', pd.DataFrame(tails))]:
        path = prefix/(name+'.parquet')
        c.require(not path.exists(), 'Unsealed aggregate A artifact exists')
        c.save(d, path)
        paths.append(path)
    return paths


def _original_replay(c, visits, full):
    cols = ['task_id', 'method', 'visit_id', 'subset', 'expected_CE', 'real_CE',
            'signed_CE_gap', 'absolute_expected_CE_gap', 'generated_view_accuracy', 'real_probe_correct']
    previous = c.old_frame(c.OLD/'source-diagnostics/visits.parquet', 'A-score', columns=cols)
    previous = previous[previous.task_id.isin(visits.task_id.unique())]
    joined = visits.merge(previous, on=['task_id', 'method', 'visit_id'], suffixes=('', '_old'),
                          validate='one_to_one')
    c.require(len(joined) == len(visits) == len(previous), 'A original diagnostic coverage replay')
    c.require(joined.subset.equals(joined.subset_old), 'A original C/U split replay')
    metrics = ['expected_CE', 'real_CE', 'signed_CE_gap', 'absolute_expected_CE_gap',
               'generated_view_accuracy']
    errors = {}
    for name in metrics:
        errors[name] = scaled_equal(joined[name].to_numpy(float), joined[name+'_old'].to_numpy(float),
                                     message='A original score replay: '+name)
    errors['real_probe_correct'] = scaled_equal(joined.real_correct.to_numpy(float),
                                                joined.real_probe_correct.to_numpy(float),
                                                message='A real correctness replay')
    result = dict(passed=True, full_scope=full, rows=len(visits), errors=errors,
                  distinct_query_visits=visits.visit_id.nunique(),
                  distinct_query_contents=visits.content_id.nunique(),
                  signed_not_absolute=True, source_only=True)
    if full:
        c.require(result['distinct_query_visits'] == 288 and result['distinct_query_contents'] == 18,
                  'A original source cohort changed')
    return result


def run_a(tasks=None):
    c = _runtime()
    registered = c.contract()['source_tasks']
    if tasks is None:
        tasks = registered
    ids = [r['id'] for r in tasks]
    c.require(len(ids) > 0 and len(ids) == len(set(ids))
              and set(ids) <= {r['id'] for r in registered}, 'A unregistered/duplicate task')
    for r in tasks:
        source = next(s for s in registered if s['id'] == r['id'])
        c.require(r == source, 'A source task metadata differs from contract')
    full = set(ids) == {r['id'] for r in registered}
    scope = hashlib.sha256('|'.join(sorted(ids)).encode()).hexdigest()[:20]
    prefix = c.OUT/'A' if full else c.OUT/'A/scopes'/scope
    marker = prefix/'complete.json'
    if marker.exists():
        return _verify_marker(c, marker, ids)
    from tests_distortion import run_tests
    algebra = run_tests()
    algebra_path = c.OUT/'A/algebra-tests.json'
    if algebra_path.exists():
        previous = c.read(algebra_path)
        c.require(previous.get('passed') is True and previous['tests'] == algebra['tests']
                  and previous['device'] == algebra['device'] and previous['dtype'] == algebra['dtype'],
                  'Accepted A algebra audit changed')
    else:
        c.write(algebra_path, algebra)
    files = {_rel(c, algebra_path): c.sha(algebra_path)}
    visit_frames, draw_frames, audits = [], [], []
    for index, r in enumerate(tasks):
        c.guard()
        info = _task_run(c, r)
        files.update(info['files'])
        task_marker = c.OUT/'A/tasks'/_task_key(r)/'complete.json'
        files[_rel(c, task_marker)] = c.sha(task_marker)
        key = _task_key(r)
        visit_path = c.OUT/'A/ce-decomposition-visits.parquet'/('task='+key)/'part.parquet'
        draw_path = c.OUT/'A/draw-task-scores.parquet'/('task='+key)/'part.parquet'
        visit_frames.append(pd.read_parquet(visit_path))
        draw_frames.append(pd.read_parquet(draw_path, columns=[
            'task_id', 'method', 'visit_id', 'view', 'M', 'CE', 'content_id',
            'label_id', 'subset', 'query_deployment', 'role_target']))
        audits.append(dict(task_id=r['id'], rows=info['rows'], audits=info['audits']))
        c.progress('TD1_A_task_complete', tasks_done=index+1, tasks_total=len(tasks), task_id=r['id'])
    visits = pd.concat(visit_frames, ignore_index=True)
    draws = pd.concat(draw_frames, ignore_index=True)
    replay = _original_replay(c, visits, full)
    for path in _summaries(c, visits, draws, prefix):
        files[_rel(c, path)] = c.sha(path)
    for name, payload in [('original-score-replay', replay),
                          ('replay-audit', dict(passed=True, tasks=audits, new_fits=0,
                                              query_pre_reads=0, actual_H_reads=0,
                                              actual_U_training_reads=0))]:
        path = prefix/(name+'.json')
        c.require(not path.exists(), 'Unsealed aggregate A audit exists')
        c.write(path, payload)
        files[_rel(c, path)] = c.sha(path)
    result = dict(passed=True, task_ids=ids, files=files, full_scope=full,
                  role_visit_method_exposures=len(visits), draw_exposures=len(draws),
                  distinct_query_visits=visits.visit_id.nunique(),
                  distinct_query_contents=visits.content_id.nunique(),
                  source_score_only=True, not_training_material=True,
                  new_fits=0, new_generator_draws=0, actual_H_reads=0,
                  actual_U_training_reads=0, query_pre_reads=0)
    c.write(marker, result)
    return result
