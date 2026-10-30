"""CC1 sealed source-only probability and frozen-probe diagnostics.

This module has no query-pre reader and never fits/selects any model.  The
controller may produce post-only truth only after all generated and real
predictions for the registered scope have sealed.  Diagnostic failures or
scientific scores do not modify the registered generation/classification arms.
"""
from common import *
from capabilities import require_barrier, assert_task_scope
from representation import columns
from learning import METHODS, RANDOM_METHODS, predict
from prepare import prepare_query_post, prepare_query_truth, query_labels
from probability_scores import (score_representation, task_distortion,
                                variance_covariance)

DIAGNOSTIC_METHODS = METHODS+['Legacy-P0', 'Legacy-G0']
LOGITS = [f'logit{i}' for i in range(6)]
PROBS = [f'p{i}' for i in range(6)]
ZERO_INDICES = np.cumsum([0]+[9 if j < 4 else 10 for j in range(9)])


def _marker(name, pilot):
    return OUT/('pilot' if pilot else '')/name


def _check_tasks(tasks, pilot):
    require(len(tasks) > 0 and len({r['id'] for r in tasks}) == len(tasks),
            'Repeated/empty source diagnostic tasks')
    for r in tasks:
        assert_task_scope(r)
        require(r['kind'] == 'source', 'Actual target entered source diagnostics')
    if pilot:
        require({r['id'] for r in tasks} == set(contract()['pilot_source_ids']),
                'Source diagnostic pilot scope changed')


def _seal_existing(path, tasks):
    if not path.exists():
        return None
    info = read(path)
    require(info.get('passed') is True and set(info['task_ids']) == {r['id'] for r in tasks},
            'Source diagnostic seal scope changed')
    for p, expected in info.get('files', {}).items():
        checked(ROOT/p, expected, 'accepted-source-diagnostic-seal')
    return info


def _save_once(path, d, metadata):
    sidecar = path.with_suffix('.json')
    if path.exists():
        require(sidecar.exists(), 'Source prediction sidecar missing')
        old = read(sidecar)
        for k, v in metadata.items():
            require(old.get(k) == v, 'Source prediction provenance changed: '+k)
        checked(path, old['sha256'], 'accepted-source-diagnostic-output')
        previous = pd.read_parquet(path)
        pd.testing.assert_frame_equal(previous, d, check_exact=True)
        return old
    require(not sidecar.exists(), 'Source prediction payload missing')
    save(d, path)
    info = dict(passed=True, sha256=sha(path), rows=len(d), columns=list(d), **metadata)
    write(sidecar, info)
    return info


def _generated(r, method):
    require(method in DIAGNOSTIC_METHODS, 'Unregistered source diagnostic method')
    path = OUT/'source-predictions'/r['id']/(method+'.parquet')
    info = read(path.with_suffix('.json'))
    m = M_SCORE if method in RANDOM_METHODS else 1
    require(info.get('task_id') == r['id'] and info.get('method') == method
            and info.get('M') == m, 'Source generated prediction identity/M changed')
    checked(path, info['sha256'], 'sealed-source-generated-prediction')
    d = pd.read_parquet(path)
    require(len(d) == info['rows'] == 24*m, 'Source generated prediction row count')
    require(all(c in d for c in ['visit_id', 'view', *columns('Z167-POS')]),
            'Source generated prediction schema')
    require(not d.duplicated(['visit_id', 'view']).any() and d.visit_id.nunique() == 24,
            'Source generated visit/view coverage')
    require(np.array_equal(np.sort(d.view.unique()), np.arange(m)) and
            d.groupby('visit_id').size().eq(m).all(), 'Source generated view membership')
    require(np.isfinite(d[columns('Z167-POS')].to_numpy(float)).all(),
            'Nonfinite source generated representation')
    return d.sort_values(['visit_id', 'view']).reset_index(drop=True), path, info


def _probe(r):
    path = OUT/'models/probe'/r['id']/'S.pt'
    meta = read(path.with_suffix('.json'))
    require(meta.get('role_id') == r['id'] and meta['optimizer']['accepted']
            and float(meta['t']) == 4., 'Source probe source/acceptance changed')
    model = artifact(path)
    require(tuple(model['weight'].shape) == (6, 167)
            and tuple(model['bias'].shape) == (6,)
            and tuple(model['scale'].shape) == (167,)
            and (model['scale'] > 0).all(), 'Source probe dimensions/scale changed')
    return model, path, meta


def _prediction_frame(model, d):
    with torch.no_grad():
        z = predict(model, tensor(d[columns('Z167-POS')]))
        p = z.softmax(1)
    require(torch.isfinite(z).all() and torch.isfinite(p).all(), 'Nonfinite frozen-probe prediction')
    result = d[['visit_id', 'view']].copy()
    result[LOGITS] = z.detach().cpu().numpy()
    result[PROBS] = p.detach().cpu().numpy()
    require(float(np.abs(result[PROBS].sum(axis=1).to_numpy()-1).max()) < 1e-12,
            'Source probe probability mass')
    return result


def predict_real(tasks, pilot=False):
    """After generation seal, predict real/post and generated inputs with h0.

    Called by the trusted controller.  No labels or query pre are read here.
    Pilot predictions and immutable per-task endpoints can be reused by the
    full run, but the pilot global seal authorizes exactly four pilot tasks.
    """
    _check_tasks(tasks, pilot)
    marker = _marker('source-real-predictions-complete.json', pilot)
    previous = _seal_existing(marker, tasks)
    if previous is not None:
        return previous
    files = {}
    for index, r in enumerate(tasks):
        guard()
        require_barrier('source_generated', r)
        model, probe_path, probe_meta = _probe(r)
        # prepare_query_post projects only post numeric fields after barriers.
        real = prepare_query_post(r).copy()
        require(len(real) == 24 and real.visit_id.is_unique, 'Source real query coverage')
        real['view'] = 0
        real = real.sort_values(['visit_id', 'view']).reset_index(drop=True)
        real_path = rolepath(r)/'source-query-post.parquet'
        real_meta = read(real_path.with_suffix('.package.json'))
        sources = [('real', real, real_path, real_meta)]
        for method in DIAGNOSTIC_METHODS:
            d, path, info = _generated(r, method)
            require(set(d.visit_id) == set(real.visit_id),
                    'Generated and real source query identities differ')
            sources.append((method, d, path, info))
        for method, d, source_path, source_meta in sources:
            guard()
            result = _prediction_frame(model, d)
            path = OUT/'source-probe-predictions'/r['id']/(method+'.parquet')
            _save_once(path, result, dict(task_id=r['id'], method=method,
                       input_path=rel(source_path), input_sha256=source_meta['sha256'],
                       probe_path=rel(probe_path), probe_sha256=probe_meta['sha256'],
                       source_only=True, labels_read=False, query_pre_read=False))
            files[rel(path)] = sha(path)
            files[rel(path.with_suffix('.json'))] = sha(path.with_suffix('.json'))
        progress('source-real-prediction', task_id=r['id'], tasks_done=index+1,
                 tasks_total=len(tasks), labels_read=False, actual_H_reads=0,
                 actual_U_reads=0)
    info = dict(passed=True, task_ids=[r['id'] for r in tasks], files=files,
                methods=['real', *DIAGNOSTIC_METHODS],
                predictions=len(tasks)*(24+24*(4+5*M_SCORE)), source_only=True,
                actual_H_reads=0, actual_U_reads=0, query_pre_read=False,
                labels_read=False, pilot=bool(pilot))
    write(marker, info)
    return info


def _read_probe_predictions(r, method, feature_info=None):
    path = OUT/'source-probe-predictions'/r['id']/(method+'.parquet')
    info = read(path.with_suffix('.json'))
    require(info.get('passed') is True and info['task_id'] == r['id']
            and info['method'] == method and info['labels_read'] is False,
            'Source probe output identity changed')
    if feature_info is not None:
        require(info['input_sha256'] == feature_info['sha256'],
                'Source probe/generated feature hash differs')
    checked(path, info['sha256'], 'sealed-source-probe-output')
    d = pd.read_parquet(path)
    require(list(d) == info['columns'] and len(d) == info['rows'],
            'Source probe output schema/rows changed')
    require(np.isfinite(d[LOGITS+PROBS].to_numpy(float)).all(),
            'Nonfinite source probe scoring input')
    return d.sort_values(['visit_id', 'view']).reset_index(drop=True)


def _flatten_scores(probability, task):
    result = {}
    for block in ['ALL167', 'H96', 'T11', 'Q60']:
        z = probability[block]
        for name in ['crps_mean_raw', 'crps_mean_standardized', 'energy',
                     'mean_error_standardized']:
            result[block+'_'+name] = z[name]
        for level, coverage in z['coverage'].items():
            result[block+'_coverage'+level] = coverage['coverage']
            result[block+'_width'+level+'_standardized'] = coverage['width_standardized']
    for name in ['centered_logit_MSE', 'margin_MSE', 'expected_CE', 'real_CE',
                 'signed_CE_gap', 'absolute_expected_CE_gap', 'expected_absolute_CE_gap']:
        result[name] = task[name]
    return result


def _population_cloud(draws, truth):
    """Across query exposures, not identifiable conditional process variance."""
    arrays = [np.asarray(a, float) for a in draws]
    require(len(arrays) == len(truth) and len(arrays) > 0, 'Empty total-moment cloud')
    means = np.asarray([a.mean(0) for a in arrays])
    mean = means.mean(0)
    within = np.mean([np.cov(a.T, bias=True) if len(a) > 1 else
                      np.zeros((a.shape[1], a.shape[1])) for a in arrays], axis=0)
    centered_means = means-mean
    covariance = within+centered_means.T@centered_means/len(means)
    observed = np.asarray(truth, float)
    actual = observed-observed.mean(0)
    return dict(query_exposures=len(arrays), generated_mean=mean.tolist(),
                generated_mixture_covariance=covariance.tolist(),
                mean_within_forecast_covariance=within.tolist(),
                observed_post_mean=observed.mean(0).tolist(),
                observed_post_covariance=(actual.T@actual/len(actual)).tolist(),
                coordinates=FEATURES, denominator='population',
                interpretation='Descriptive query mixture, not an estimate of conditional noise alone')


def _task_score(r):
    require_barrier('source_real', r)
    truth, bridge = prepare_query_truth(r)
    labels = query_labels(r)
    require(len(truth) == len(labels) == 24 and truth.visit_id.is_unique
            and labels.visit_id.is_unique and set(truth.visit_id) == set(labels.visit_id),
            'Common source truth/label coverage differs')
    require(set(bridge.visit_id) == set(truth.visit_id), 'Source score bridge coverage differs')
    truth = truth.set_index('visit_id').sort_index()
    labels = labels.set_index('visit_id').loc[truth.index]
    truth_info = read((rolepath(r)/'source-query-paired-truth.parquet').with_suffix('.package.json'))
    label_info = read((rolepath(r)/'source-query-label.parquet').with_suffix('.package.json'))
    bridge_info = read((rolepath(r)/'source-query-connection-bridge.parquet').with_suffix('.package.json'))
    model, probe_path, probe_info = _probe(r)
    scale = model['scale'].detach().cpu().numpy()
    real_prediction = _read_probe_predictions(r, 'real').set_index('visit_id')
    require(set(real_prediction.index) == set(truth.index), 'Real probe/truth membership differs')
    source_draws = {method: _generated(r, method) for method in DIAGNOSTIC_METHODS}
    output_rows, files = [], {}
    for method in DIAGNOSTIC_METHODS:
        guard()
        generated, input_path, input_info = source_draws[method]
        probe = _read_probe_predictions(r, method, input_info)
        require(np.array_equal(generated[['visit_id', 'view']].to_numpy(),
                               probe[['visit_id', 'view']].to_numpy()),
                'Frozen-probe/generated row alignment differs')
        features = generated.groupby('visit_id', sort=True)
        probe_groups = probe.groupby('visit_id', sort=True)
        coordinate_crps, coverages = [], {'80': [], '90': []}
        total_cloud = {'ALL': ([], []), 'C': ([], []), 'U': ([], [])}
        for visit_id, feature_frame in features:
            guard()
            target = truth.loc[visit_id]
            metadata = labels.loc[visit_id]
            draws = feature_frame[columns('Z167-POS')].to_numpy(float)
            y = target[columns('Z167-POS')].to_numpy(float)
            pp = probe_groups.get_group(visit_id)
            predicted_logits = pp[LOGITS].to_numpy(float)
            real_logits = real_prediction.loc[visit_id, LOGITS].to_numpy(float)
            label = LABELS.index(metadata.label_id)
            stats = score_representation(draws, y, scale)
            task = task_distortion(real_logits, predicted_logits, label)
            coordinate_crps.append(stats['ALL167']['crps_by_coordinate'])
            for level in coverages:
                coverages[level].append(stats['ALL167']['coverage'][level]['coverage_by_coordinate'])
            raw_totals = np.expm1(draws[:, 96:106])
            true_totals = np.expm1(y[96:106])
            require(np.isfinite(raw_totals).all() and np.isfinite(true_totals).all(),
                    'Nonfinite source total-moment diagnostic')
            sub = 'U' if bool(metadata.is_U) else 'C'
            for key in ['ALL', sub]:
                total_cloud[key][0].append(raw_totals)
                total_cloud[key][1].append(true_totals)
            moment = variance_covariance(raw_totals)
            row = dict(task_id=r['id'], parent_role_id=r['parent_role_id'],
                       role_target=r['role_target'], query_deployment=r['target'],
                       outer=r['outer'], group=r['group'], inner_index=r['inner_index'],
                       method=method, visit_id=visit_id, content_id=metadata.content_id,
                       label_id=metadata.label_id, subset=sub, M=len(draws),
                       real_probe_prediction=int(np.argmax(real_logits)),
                       generated_mean_probability_prediction=int(np.argmax(task['mean_probability'])),
                       generated_view_accuracy=float((predicted_logits.argmax(1) == label).mean()),
                       real_probe_correct=bool(np.argmax(real_logits) == label),
                       mean_vs_center_MSE_standardized=0.,
                       **_flatten_scores(stats, task))
            for j in range(6):
                row[f'centered_logit_error_class{j}'] = task['expected_centered_logit_error'][j]
                row[f'margin_error_vs_class{j}'] = (0. if j == label else
                    task['expected_margin_error'][task['competitors'].index(j)])
            row['zero_mass_expected_MAE'] = float(np.abs(draws[:, ZERO_INDICES]-y[ZERO_INDICES]).mean())
            row['zero_mass_mean_prediction_MAE'] = float(np.abs(draws[:, ZERO_INDICES].mean(0)-y[ZERO_INDICES]).mean())
            # F is fixed by the query common-connection set, not fitted or read
            # from a test-side generator condition in this scoring function.
            row['F'] = int(target.F)
            require(np.allclose(draws[:, 106], np.log1p(float(target.F)), rtol=0, atol=1e-14),
                    'Generated common connection count differs from truth')
            center_method = 'CC-G-C' if method in {'CC-G-I', 'CC-G-V'} else 'CC-P-C'
            if method in RANDOM_METHODS:
                center = source_draws[center_method][0]
                center_value = center[center.visit_id.eq(visit_id)][columns('Z167-POS')].to_numpy(float)
                require(len(center_value) == 1, 'Center comparison query coverage')
                row['mean_vs_center_MSE_standardized'] = float(np.mean(((draws.mean(0)-center_value[0])/scale)**2))
            for j, name in enumerate(FEATURES):
                row['total_mean_'+name] = moment['mean'][j]
                row['total_variance_'+name] = moment['variance'][j]
                row['true_total_'+name] = float(true_totals[j])
            output_rows.append(row)
        part = pd.DataFrame([a for a in output_rows if a['method'] == method])
        root = OUT/'source-diagnostics'/r['id']
        path = root/(method+'.parquet')
        _save_once(path, part, dict(task_id=r['id'], method=method,
                   generated_sha256=input_info['sha256'], probe_sha256=probe_info['sha256'],
                   truth_sha256=truth_info['sha256'], label_sha256=label_info['sha256'],
                   bridge_sha256=bridge_info['sha256'],
                   score_definition='finite-empirical-V-M-squared', source_only=True,
                   no_method_selection=True))
        files[rel(path)] = sha(path)
        files[rel(path.with_suffix('.json'))] = sha(path.with_suffix('.json'))
        summary = dict(task_id=r['id'], method=method, role_target=r['role_target'],
                       query_deployment=r['target'], query_visits=len(part),
                       query_C_visits=int(part.subset.eq('C').sum()),
                       query_U_visits=int(part.subset.eq('U').sum()),
                       probability_object='finite empirical forecast', pair_denominator='M^2',
                       training_scale_probe_sha256=probe_info['sha256'],
                       mean_CRPS_by_coordinate=np.mean(coordinate_crps, axis=0).tolist(),
                       empirical_coverage_by_coordinate={k: np.mean(v, axis=0).tolist()
                                                        for k, v in coverages.items()},
                       total_moments={k: _population_cloud(*v) for k, v in total_cloud.items()},
                       actual_H_reads=0, actual_U_reads=0, query_pre_read=False,
                       local_scientific_scores_are_not_promotion_gates=True)
        summary_path = root/(method+'-summary.json')
        if summary_path.exists():
            require(read(summary_path) == summary, 'Accepted diagnostic summary changed')
        else:
            write(summary_path, summary)
        files[rel(summary_path)] = sha(summary_path)
    return output_rows, files


def _summaries(d):
    nonmetrics = {'outer', 'inner_index', 'M', 'F', 'real_probe_prediction',
                  'generated_mean_probability_prediction'}
    metrics = [c for c in d if pd.api.types.is_numeric_dtype(d[c]) and c not in nonmetrics]
    group_sets = [(['method', 'subset'], 'overall'),
                  (['method', 'subset', 'query_deployment'], 'query-deployment'),
                  (['method', 'subset', 'role_target'], 'role-target'),
                  (['method', 'subset', 'query_deployment', 'role_target'], 'deployment-cross'),
                  (['method', 'subset', 'label_id'], 'business')]
    result = []
    for keys, name in group_sets:
        for key, frame in d.groupby(keys, sort=True, dropna=False):
            key = key if isinstance(key, tuple) else (key,)
            row = dict(zip(keys, key))
            row.update(summary_level=name, query_exposures=len(frame),
                       tasks=frame.task_id.nunique(), visits=frame.visit_id.nunique(),
                       contents=frame.content_id.nunique(),
                       **{c: float(frame[c].mean()) for c in metrics})
            result.append(row)
    return pd.DataFrame(result)


def score(tasks, pilot=False):
    """Post-seal common-truth diagnostics; no query-pre or parameter updates."""
    _check_tasks(tasks, pilot)
    marker = _marker('source-diagnostics-complete.json', pilot)
    previous = _seal_existing(marker, tasks)
    if previous is not None:
        return previous
    rows, files = [], {}
    for index, r in enumerate(tasks):
        guard()
        part, part_files = _task_score(r)
        rows.extend(part)
        files.update(part_files)
        progress('source-diagnostic-score', task_id=r['id'], tasks_done=index+1,
                 tasks_total=len(tasks), actual_H_reads=0, actual_U_reads=0)
    detail = pd.DataFrame(rows)
    summary = _summaries(detail)
    folder = OUT/('pilot/source-diagnostics' if pilot else 'source-diagnostics')
    for name, table in [('visits', detail), ('summary', summary)]:
        path = folder/(name+'.parquet')
        _save_once(path, table, dict(task_ids=[r['id'] for r in tasks],
                   kind='source-'+name, source_only=True, pilot=bool(pilot)))
        files[rel(path)] = sha(path)
        files[rel(path.with_suffix('.json'))] = sha(path.with_suffix('.json'))
    info = dict(passed=True, task_ids=[r['id'] for r in tasks], files=files,
                task_count=len(tasks), methods=DIAGNOSTIC_METHODS,
                visit_method_exposures=len(detail), distinct_query_visits=detail.visit_id.nunique(),
                distinct_contents=detail.content_id.nunique(), source_only=True,
                actual_H_reads=0, actual_U_reads=0, query_pre_read=False,
                hypothesis_selection_from_diagnostics=False, pilot=bool(pilot),
                note='Repeated task/visit exposures and forecast draws are not independent contents')
    write(marker, info)
    return info
