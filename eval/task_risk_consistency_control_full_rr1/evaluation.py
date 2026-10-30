"""TRC1 P5--P6 frozen real-post prediction and six-comparison evaluation.

No fitting, candidate selection, legacy runtime import, query-pre access, or
target-U training access is performed here.  The new common module owns every
read capability.  Query labels (including content membership) are unavailable
until BOTH source and outer predictions have been sealed globally.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch

import common as c
import student


NEW_ARMS = ['Z-P', 'Z-G', 'M-P', 'M-G', 'R-P', 'R-G']
OUTER_ARMS = NEW_ARMS + ['L-P', 'L-G', 'S', 'Raw']
PRIMARY = [('R-P', a) for a in ['L-P', 'Z-P', 'S', 'Raw', 'M-P', 'R-G']]
EXPLANATORY = [('R-G', 'M-G'), ('M-P', 'Z-P'), ('M-G', 'Z-G')]
QUANTILES = [0.004166666666666667, 0.9958333333333333]
LOGITS = [f'logit{j}' for j in range(6)]
LOGP = [f'logp{j}' for j in range(6)]
PROBS = [f'p{j}' for j in range(6)]


def f1(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    return np.divide(2 * diagonal, denominator,
                     out=np.zeros_like(diagonal, dtype=np.float64),
                     where=denominator > 0)


def statistic(cms):
    """[draw, deployment, mask, arm, truth, predicted] -> equal-cell F1_U."""
    fs = f1(cms)
    values = [fs[:, :, group, :, :][..., missing].mean(-1)
              for group, missing in enumerate(c.MASKS.values())]
    return np.stack(values, axis=2).mean((1, 2))


def _all_models():
    marker = c.verify_seal(c.OUT / 'manifests/all-models-seal.json')
    c.require(marker.get('passed') is True, 'All endpoints must seal before ANY query read')
    return marker


def _arms(kind):
    c.require(kind in {'source', 'outer'}, 'Unregistered evaluation scope')
    return NEW_ARMS if kind == 'source' else OUTER_ARMS


def _roles(kind):
    cfg = c.contract()
    rows = cfg['source_tasks'] if kind == 'source' else cfg['roles']
    c.require(len(rows) == (12 if kind == 'source' else 60) and
              all(r['kind'] == kind for r in rows), 'Fixed evaluation role inventory changed')
    return rows


def _predicted(model, frame):
    c.require(list(frame.columns) == ['visit_id', *c.POS] and len(frame) == 24 and
              frame.visit_id.is_unique, 'Post query must contain ONLY visit ID and POS167')
    with torch.no_grad():
        logits = student.predict(model, c.tensor(frame[c.POS].to_numpy(dtype=np.float64)))
        logp = logits.log_softmax(1)
        prob = logp.exp()
        c.require(logits.is_cuda and logits.dtype == torch.float64 and
                  bool(torch.isfinite(logits).all()) and bool(torch.isfinite(logp).all()) and
                  float((prob.sum(1) - 1).abs().max()) <= 1e-12,
                  'Frozen CUDA64 inference returned invalid probabilities')
        values = torch.cat([logits, logp, prob], dim=1).cpu().numpy()
    result = pd.DataFrame(values, columns=LOGITS + LOGP + PROBS)
    result.insert(0, 'visit_id', frame.visit_id.to_numpy())
    result['prediction'] = values[:, 12:].argmax(1)
    return result


def _seal_existing(path):
    c.require(path.exists(), 'Expected frozen prediction barrier missing: ' + c.rel(path))
    value = c.verify_seal(path)
    c.require(value.get('passed') is True, 'Unqualified prediction barrier')
    return value


def _predict_scope(kind, load_endpoint):
    done = c.OUT / kind / 'predictions/complete.json'
    if done.exists():
        return _seal_existing(done)
    _all_models()
    rows = []
    for role in _roles(kind):
        c.guard()
        # Resolve/authenticate endpoint identities BEFORE opening this query.
        models = {}
        for arm in _arms(kind):
            model, meta = load_endpoint(role, arm)
            c.require(isinstance(meta, dict) and isinstance(meta.get('path'), str) and
                      isinstance(meta.get('sha256'), str) and len(meta['sha256']) == 64,
                      'Inference endpoint lacks an authenticated payload identity')
            models[arm] = model, meta
        query = c.read_query_post(role)
        for arm, (model, meta) in models.items():
            frame = _predicted(model, query)
            frame['role_id'], frame['target'], frame['group'], frame['arm'] = (
                role['id'], role['target'], role['group'], arm)
            frame['outer_fold'], frame['kind'] = int(role['outer']), kind
            frame['endpoint_path'], frame['endpoint_sha256'] = meta['path'], meta['sha256']
            frame['endpoint_metadata_sha256'] = meta.get('endpoint_metadata_sha256', '')
            if kind == 'source':
                frame['role_target'], frame['query_deployment'] = (
                    role['role_target'], role['query_deployment'])
            rows.append(frame)
        c.progress('P5_' + kind + '_real_post_predicted', role_id=role['id'],
                   arms=len(_arms(kind)), labels_read=False)
    data = pd.concat(rows, ignore_index=True)
    expected = len(_roles(kind)) * len(_arms(kind)) * 24
    c.require(len(data) == expected and
              not data.duplicated(['role_id', 'arm', 'visit_id']).any() and
              not {'label_id', 'truth', 'content_id', 'is_U'} & set(data),
              'Prediction completeness or labels-before-seal failure')
    path = c.OUT / kind / 'predictions/visits.parquet'
    c.save(data, path)
    return c.seal(done, [path], rows=expected, roles=len(_roles(kind)),
        arms=_arms(kind), labels_read=False, real_post_only=True,
        H_pre_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0,
        content_metadata_deferred_until_label_release=True)


def predict_all(load_endpoint):
    """Callback(role, arm) -> (authenticated frozen model, payload metadata)."""
    _all_models()
    paths = []
    for kind in ['source', 'outer']:
        _predict_scope(kind, load_endpoint)
        paths.append(c.OUT / kind / 'predictions/complete.json')
    done = c.OUT / 'manifests/all-predictions-seal.json'
    if done.exists():
        return _seal_existing(done)
    return c.seal(done, paths, source_prediction_rows=1728, outer_prediction_rows=14400,
        labels_read=False, source_query_pre_reads=0, H_pre_reads=0,
        target_U_training_numeric_reads=0, all_models_sealed_before_predictions=True)


def diagnose_C(load_endpoint):
    """Final-model probabilities on LEGAL training C; never a fresh test score.

    This can run only through common's P5 all-models-sealed C capability.  Its
    labels were already permitted for calibration, unlike query/H labels.  The
    table cannot select a delta, an endpoint, or a replacement model.
    """
    done = c.OUT / 'calibration/complete.json'
    if done.exists():
        return _seal_existing(done)
    _all_models()
    records, visits = [], []
    for kind in ['source', 'outer']:
        for role in _roles(kind):
            c.guard()
            frame = c.read_C_evaluation(role)
            c.require(list(frame.columns) == [*c.META, *c.POS] and
                      len(frame) == (48 if kind == 'source' else 64) and
                      frame.visit_token.is_unique and set(frame.protocol) == {role['target']} and
                      set(frame.content_id) == set(role['C_contents']) and
                      frame.groupby('content_id').size().eq(4).all(),
                      'Legal training-C diagnostic membership changed')
            y = c.truths(frame)
            c.require(not set(y).intersection(role['missing']),
                      'Training-C diagnostic cannot contain target-U numeric data')
            raw = c.tensor(frame[c.POS].to_numpy(dtype=np.float64))
            for arm in _arms(kind):
                model, metadata = load_endpoint(role, arm)
                with torch.no_grad():
                    logits = student.predict(model, raw)
                    logp = logits.log_softmax(1)
                    prob = logp.exp().cpu().numpy()
                    lp = logp.cpu().numpy()
                c.require(np.isfinite(lp).all() and np.isfinite(prob).all() and
                          abs(prob.sum(1) - 1).max() <= 1e-12,
                          'C diagnostic probabilities invalid')
                pred = prob.argmax(1)
                umass = prob[:, role['missing']].sum(1)
                correct = pred == y
                ce = -lp[np.arange(len(y)), y]
                brier = ((prob - np.eye(6)[y]) ** 2).sum(1)
                to_u = np.isin(pred, role['missing'])
                cm = np.bincount(6 * y + pred, minlength=36).reshape(6, 6)
                covered = [j for j in range(6) if j not in role['missing']]
                identity = dict(kind=kind, role_id=role['id'], target=role['target'],
                    group=role['group'], arm=arm,
                    role_target=role.get('role_target', role['target']),
                    query_deployment=role.get('query_deployment', role['target']))
                records.append(dict(identity, visits=len(frame),
                    CE_C=float(ce.mean()), Brier_C=float(brier.mean()),
                    accuracy_C=float(correct.mean()), F1_C=float(f1(cm)[covered].mean()),
                    U_probability_mass_C=float(umass.mean()),
                    C_to_U_errors=int(to_u.sum()), C_to_U_error_rate=float(to_u.mean()),
                    training_calibration_diagnostic=True, independent_evaluation=False))
                a = frame[c.META].copy()
                for name, value in identity.items():
                    a[name] = value
                a['truth'], a['prediction'], a['correct'] = y, pred, correct
                a['CE'], a['Brier'], a['confidence'] = ce, brier, prob.max(1)
                a['U_probability_mass'], a['C_to_U_error'] = umass, to_u
                a['endpoint_path'], a['endpoint_sha256'] = metadata['path'], metadata['sha256']
                visits.append(a)
    root = c.OUT / 'calibration'
    c.save(pd.DataFrame(records), root / 'task-metrics.parquet')
    c.save(pd.concat(visits, ignore_index=True), root / 'visits.parquet')
    metrics = pd.DataFrame(records)
    fields = ['CE_C', 'Brier_C', 'accuracy_C', 'F1_C', 'U_probability_mass_C', 'C_to_U_error_rate']
    c.save(metrics.groupby(['kind', 'arm'], sort=True)[fields].mean().reset_index(),
           root / 'overall.parquet')
    c.write(root / 'interpretation.json', dict(training_calibration_diagnostic=True,
        independent_test=False, used_for_selection=False, endpoints_frozen=True,
        target_U_training_numeric_reads=0, query_labels_read=False,
        compare_with_H_probability_flow_only_after_H_predictions_sealed=True))
    return c.seal(done, [p for p in root.iterdir() if p.is_file() and p.name != 'complete.json'],
        scopes=72, target_U_training_numeric_reads=0, H_pre_reads=0,
        training_calibration_diagnostic=True, used_for_selection=False)


def _sealed_predictions(kind):
    _seal_existing(c.OUT / 'manifests/all-predictions-seal.json')
    marker = _seal_existing(c.OUT / kind / 'predictions/complete.json')
    path = c.OUT / kind / 'predictions/visits.parquet'
    name = c.rel(path)
    c.require(name in marker['files'], 'Predictions absent from their exact seal')
    c.checked(path, marker['files'][name], 'TRC1-sealed-new-predictions')
    return pd.read_parquet(path)


def _scored(data, roles):
    labels = []
    for role in roles:
        c.guard()
        lab = c.read_query_labels(role).copy()
        c.require(list(lab.columns) == ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U'] and
                  len(lab) == 24 and lab.visit_id.is_unique,
                  'Frozen six-business query label schema changed')
        y = c.truths(lab)
        c.require(np.array_equal(lab.is_U.to_numpy(bool), np.isin(y, role['missing'])) and
                  set(lab.protocol) == {role['target']} and lab.content_id.nunique() == 6 and
                  lab.groupby('content_id').size().eq(4).all(), 'Query label routing mismatch')
        lab['role_id'] = role['id']
        labels.append(lab)
    lab = pd.concat(labels, ignore_index=True)
    data = data.merge(lab, on=['role_id', 'visit_id'], how='left',
                      validate='many_to_one', indicator=True)
    c.require(data['_merge'].eq('both').all() and data.protocol.eq(data.target).all(),
              'Sealed predictions lost query labels or changed deployment')
    data.drop(columns=['_merge'], inplace=True)
    data['truth'] = c.truths(data)
    probability = data[PROBS].to_numpy(dtype=np.float64)
    logp = data[LOGP].to_numpy(dtype=np.float64)
    c.require(np.isfinite(probability).all() and np.isfinite(logp).all() and
              abs(probability.sum(1) - 1).max() <= 1e-12 and (probability >= 0).all() and
              np.array_equal(probability.argmax(1), data.prediction.to_numpy(int)),
              'Invalid sealed probability replay')
    y = data.truth.to_numpy(int)
    data['CE'] = -logp[np.arange(len(data)), y]
    data['Brier'] = ((probability - np.eye(6)[y]) ** 2).sum(1)
    data['correct'] = data.prediction.eq(data.truth)
    data['confidence'] = probability.max(1)
    masks = {r['id']: set(r['missing']) for r in roles}
    data['U_probability_mass'] = [float(p[list(masks[r])].sum())
                                  for r, p in zip(data.role_id, probability)]
    data['C_probability_mass'] = 1 - data.U_probability_mass
    data['prediction_is_U'] = [int(k) in masks[r] for r, k in
                                zip(data.role_id, data.prediction)]
    data['C_to_U_error'] = ~data.is_U.astype(bool) & data.prediction_is_U
    data['U_to_C_error'] = data.is_U.astype(bool) & ~data.prediction_is_U
    return data


def _metrics(frame, missing):
    y, p = frame.truth.to_numpy(int), frame.prediction.to_numpy(int)
    cm = np.bincount(6 * y + p, minlength=36).reshape(6, 6)
    fs = f1(cm)
    covered = [j for j in range(6) if j not in missing]
    result = dict(visits=len(frame), F1_all=float(fs.mean()),
        F1_U=float(fs[missing].mean()), F1_C=float(fs[covered].mean()),
        CE=float(frame.CE.mean()), Brier=float(frame.Brier.mean()),
        accuracy=float(frame.correct.mean()))
    for is_u, suffix in [(False, 'C'), (True, 'U')]:
        a = frame[frame.is_U.astype(bool) == is_u]
        c.require(len(a) > 0, 'Missing C/U support in six-class confusion matrix')
        wrong = a[~a.correct]
        result.update({
            'visits_' + suffix: len(a), 'CE_' + suffix: float(a.CE.mean()),
            'Brier_' + suffix: float(a.Brier.mean()),
            'accuracy_' + suffix: float(a.correct.mean()),
            'errors_' + suffix: int((~a.correct).sum()),
            'wrong_confidence_' + suffix: float(wrong.confidence.mean()) if len(wrong) else 0.,
            'wrong_count_' + suffix: len(wrong), 'CE_max_' + suffix: float(a.CE.max()),
            'U_probability_mass_' + suffix: float(a.U_probability_mass.mean()),
            'C_probability_mass_' + suffix: float(a.C_probability_mass.mean()),
            'overconfident_errors_' + suffix: int(((~a.correct) & (a.confidence >= .9)).sum()),
        })
    result['C_to_U_errors'] = int(frame.C_to_U_error.sum())
    result['U_to_C_errors'] = int(frame.U_to_C_error.sum())
    return result, cm


def _flips(data, comparisons):
    rows = []
    for left, right in comparisons:
        a = data[data.arm == left].merge(data[data.arm == right],
            on=['role_id', 'visit_id'], suffixes=('_candidate', '_reference'), validate='one_to_one')
        c.require(len(a) == len(data[data.arm == left]), 'Error flip support differs by arm')
        keys = ['target', 'group', 'content_id', 'label_id', 'is_U', 'truth']
        if 'role_target_candidate' in a:
            keys += ['role_target', 'query_deployment']
        out = pd.DataFrame({key: a[key + '_candidate'] for key in keys})
        out['role_id'], out['visit_id'], out['candidate'], out['reference'] = (
            a.role_id, a.visit_id, left, right)
        out['prediction_candidate'], out['prediction_reference'] = (
            a.prediction_candidate, a.prediction_reference)
        out['repaired'] = a.correct_candidate & ~a.correct_reference
        out['added_error'] = ~a.correct_candidate & a.correct_reference
        out['changed'] = a.prediction_candidate != a.prediction_reference
        for key in ['CE', 'Brier', 'confidence', 'U_probability_mass', 'C_probability_mass']:
            out[key + '_delta'] = a[key + '_candidate'] - a[key + '_reference']
        out['C_to_U_error_candidate'], out['C_to_U_error_reference'] = (
            a.C_to_U_error_candidate, a.C_to_U_error_reference)
        out['U_to_C_error_candidate'], out['U_to_C_error_reference'] = (
            a.U_to_C_error_candidate, a.U_to_C_error_reference)
        rows.append(out)
    return pd.concat(rows, ignore_index=True)


def _write_common_tables(data, scope, summaries, classes, cms):
    root = c.OUT / scope / 'scores'
    summary = pd.DataFrame(summaries)
    identifiers = ['role_id', 'role_target', 'query_deployment', 'target', 'group', 'arm']
    numeric = [name for name in summary if name not in identifiers]
    overall = summary.groupby('arm', sort=True)[numeric].mean().reset_index()
    dep = 'query_deployment' if scope == 'source' else 'target'
    deployments = summary.groupby([dep, 'arm'], sort=True)[numeric].mean().reset_index()
    for name, frame in [('deployment-mask' if scope == 'outer' else 'tasks', summary),
                        ('overall', overall), ('deployments', deployments),
                        ('classes', pd.DataFrame(classes)), ('confusion-cells', pd.DataFrame(cms))]:
        c.save(frame, root / (name + '.parquet'))
    contents = data.groupby(['target', 'group', 'arm', 'content_id', 'label_id', 'is_U'],
                            sort=True).agg(visits=('visit_id', 'size'),
        correct=('correct', 'sum'), CE=('CE', 'mean'), Brier=('Brier', 'mean'),
        confidence=('confidence', 'mean'), U_probability_mass=('U_probability_mass', 'mean'),
        C_probability_mass=('C_probability_mass', 'mean')).reset_index()
    c.require(contents.visits.eq(4).all(), 'Scored content must retain exactly four repetitions')
    c.save(contents, root / 'contents.parquet')
    c.save(deployments.loc[deployments.groupby('arm').F1_U.idxmin()], root / 'worst-deployment.parquet')
    return summary, overall, deployments


def _cells(frame, identity, missing):
    metrics, cm = _metrics(frame, missing)
    summary = dict(identity, **metrics)
    classes, cms = [], []
    fs = f1(cm)
    for j in range(6):
        a = frame[frame.truth == j]
        c.require(len(a) > 0, 'Class absent from registered six-class evaluation')
        classes.append(dict(identity, business=c.LABELS[j], class_id=j,
            F1=float(fs[j]), recall=float(cm[j, j] / cm[j].sum()) if cm[j].sum() else 0.,
            precision=float(cm[j, j] / cm[:, j].sum()) if cm[:, j].sum() else 0.,
            scope='U' if j in missing else 'C', CE=float(a.CE.mean()),
            Brier=float(a.Brier.mean()), accuracy=float(a.correct.mean())))
        for k in range(6):
            cms.append(dict(identity, truth=j, prediction=k, count=int(cm[j, k])))
    return summary, classes, cms, cm


def score_source():
    done = c.OUT / 'source/scores/complete.json'
    if done.exists():
        return _seal_existing(done)
    data = _scored(_sealed_predictions('source'), _roles('source'))
    c.require(len(data) == 1728 and data.content_id.nunique() == 6 and data.visit_id.nunique() == 96,
              'Source descriptive independent units changed')
    c.save(data, c.OUT / 'source/scores/scored-visits.parquet')
    summaries, classes, cms = [], [], []
    for role in _roles('source'):
        for arm in NEW_ARMS:
            a = data[(data.role_id == role['id']) & (data.arm == arm)]
            c.require(len(a) == 24, 'Source arm/role coverage incomplete')
            identity = dict(role_id=role['id'], role_target=role['role_target'],
                query_deployment=role['query_deployment'], target=role['target'],
                group=role['group'], arm=arm)
            row, cls, cells, _ = _cells(a, identity, role['missing'])
            summaries.append(row); classes.extend(cls); cms.extend(cells)
    _write_common_tables(data, 'source', summaries, classes, cms)
    c.save(_flips(data, [('R-P', x) for x in ['Z-P', 'M-P', 'R-G']]),
           c.OUT / 'source/scores/error-flips.parquet')
    c.write(c.OUT / 'source/scores/interpretation.json', dict(descriptive_only=True,
        used_for_selection=False, old_generated_two_thirds_baselines_not_mixed=True,
        role_target_is_not_query_deployment=True, independent_contents=6, independent_visits=96,
        labels_released_after_all_new_predictions_sealed=True))
    files = [p for p in (c.OUT / 'source/scores').iterdir() if p.is_file() and p.name != 'complete.json']
    return c.seal(done, files, roles=12, rows=1728, independent_contents=6,
        unique_visits=96, descriptive_only=True, source_query_pre_reads=0, H_pre_reads=0)


def score_outer():
    done = c.OUT / 'outer/scores/complete.json'
    if done.exists():
        return _seal_existing(done)
    data = _scored(_sealed_predictions('outer'), _roles('outer'))
    c.require(len(data) == 14400 and data.content_id.nunique() == 30 and data.visit_id.nunique() == 480,
              'Full H independent sampling units changed')
    c.save(data, c.OUT / 'outer/scores/scored-visits.parquet')
    contents = sorted(data.content_id.unique())
    cube = np.zeros((4, 3, len(OUTER_ARMS), 30, 6, 6), dtype=np.float64)
    summaries, classes, cms = [], [], []
    for ip, deployment in enumerate(c.PROTOCOLS):
        for ig, (group, missing) in enumerate(c.MASKS.items()):
            for ia, arm in enumerate(OUTER_ARMS):
                a = data[(data.target == deployment) & (data.group == group) & (data.arm == arm)]
                c.require(len(a) == 120 and a.visit_id.is_unique, 'Five-fold H pooling incomplete')
                identity = dict(target=deployment, group=group, arm=arm)
                row, cls, cells, _ = _cells(a, identity, missing)
                summaries.append(row); classes.extend(cls); cms.extend(cells)
                for ic, content in enumerate(contents):
                    x = a[a.content_id == content]
                    c.require(len(x) == 4, 'Shared H content missing one of its four repetitions')
                    cube[ip, ig, ia, ic] = np.bincount(6 * x.truth.to_numpy(int) +
                        x.prediction.to_numpy(int), minlength=36).reshape(6, 6)
    _, overall, deployments = _write_common_tables(data, 'outer', summaries, classes, cms)
    point = statistic(cube.sum(3)[None])[0]
    lookup = overall.set_index('arm').F1_U
    c.require(max(abs(point[i] - lookup[arm]) for i, arm in enumerate(OUTER_ARMS)) <= 1e-12,
              'Equal deployment/mask six-class F1_U point replay failed')
    weights = c.read_bootstrap_weights(contents)
    if isinstance(weights, pd.DataFrame):
        c.require(list(weights.columns) == contents,
                  'Original shared bootstrap content column order changed')
        w = weights.to_numpy(dtype=np.float64)
    else:
        # The capability has already authenticated original column names and
        # their order against ``contents`` before returning this numeric array.
        w = np.asarray(weights, dtype=np.float64)
    c.require(w.shape == (10000, 30),
              'Original shared 30-content 10000-draw bootstrap shape changed')
    c.require(np.isfinite(w).all() and (w >= 0).all() and np.equal(w, np.floor(w)).all() and
              np.equal(w.sum(1), 30).all(), 'Invalid sealed shared content bootstrap weights')
    content_labels = data.groupby('content_id').label_id
    c.require(content_labels.nunique().eq(1).all(), 'One content acquired multiple business labels')
    mapping = content_labels.first().to_dict()
    for label in c.LABELS:
        positions = [i for i, content in enumerate(contents) if mapping[content] == label]
        c.require(len(positions) == 5 and np.equal(w[:, positions].sum(1), 5).all(),
                  'Original bootstrap must retain five shared content draws per business')
    boot = []
    for start in range(0, len(w), 250):
        c.guard()
        cm = np.einsum('bc,pgacij->bpgaij', w[start:start + 250], cube, optimize=True)
        boot.append(statistic(cm))
    boot = np.concatenate(boot)
    contrasts, results = [], []
    for left, right in PRIMARY:
        delta = boot[:, OUTER_ARMS.index(left)] - boot[:, OUTER_ARMS.index(right)]
        lower, upper = np.quantile(delta, QUANTILES)
        value = point[OUTER_ARMS.index(left)] - point[OUTER_ARMS.index(right)]
        contrasts.append(delta)
        results.append(dict(comparison=left + ' minus ' + right, point=float(value),
            lower=float(lower), upper=float(upper), positive=bool(lower > 0),
            negative=bool(upper < 0)))
    root = c.OUT / 'outer/scores'
    c.write(root / 'primary.json', dict(family=6, coverage=1 - .05 / 6,
        nominal_family_coverage=.95, quantiles=QUANTILES, comparisons=results,
        bootstrap_draws=10000, shared_contents=30, deployment_and_mask_equal=True,
        cluster='shared global content, business stratified; five draws per business',
        six_class_confusion_then_U_macro=True, conditional_on_fixed_models=True,
        model_retraining_uncertainty_included=False, external_blind_validation=False,
        finite_sample_exact_coverage_not_guaranteed=True))
    explanatory = []
    for left, right in EXPLANATORY:
        explanatory.append(dict(comparison=left + ' minus ' + right,
            point=float(point[OUTER_ARMS.index(left)] - point[OUTER_ARMS.index(right)]),
            descriptive_only=True, not_in_confirmatory_family=True))
    c.write(root / 'explanatory.json', dict(comparisons=explanatory))
    c.save(pd.DataFrame(boot, columns=OUTER_ARMS), root / 'bootstrap-endpoints.parquet')
    c.save(pd.DataFrame(np.stack(contrasts, 1), columns=[a + ' minus ' + b for a, b in PRIMARY]),
           root / 'bootstrap-comparisons.parquet')
    c.save(_flips(data, PRIMARY + [('R-P', 'L-G')]), root / 'error-flips.parquet')
    selected = deployments[deployments.arm == 'R-P'].set_index('target')
    costs = {}
    for reference in ['S', 'L-P']:
        ref = deployments[deployments.arm == reference].set_index('target')
        value = (ref.F1_C - selected.F1_C).to_dict()
        average = float(np.mean(list(value.values())))
        costs[reference] = dict(overall=average, deployments=value,
            overall_limit=.01, deployment_limit=.02,
            passed=bool(average <= .01 and max(value.values()) <= .02))
    c.write(root / 'C-cost.json', dict(primary_reference='S', references=costs,
        passed=costs['S']['passed'], overall=costs['S']['overall'],
        deployments=costs['S']['deployments'], point_practice_screen=True,
        statistical_noninferiority=False, no_role_substitution_or_refit=True))
    flow = data.groupby(['target', 'group', 'arm', 'is_U'], sort=True).agg(
        visits=('visit_id', 'size'), U_probability_mass=('U_probability_mass', 'mean'),
        C_probability_mass=('C_probability_mass', 'mean'), C_to_U_errors=('C_to_U_error', 'sum'),
        U_to_C_errors=('U_to_C_error', 'sum'), CE=('CE', 'mean'), Brier=('Brier', 'mean')).reset_index()
    c.save(flow, root / 'C-U-probability-flow.parquet')
    files = [p for p in root.iterdir() if p.is_file() and p.name != 'complete.json']
    return c.seal(done, files, rows=14400, roles=60, arms=OUTER_ARMS,
        independent_contents=30, unique_visits=480, main_family=6,
        H_pre_reads=0, target_U_training_numeric_reads=0,
        source_query_pre_reads=0, all_predictions_sealed_before_labels=True)


def score_all():
    _seal_existing(c.OUT / 'manifests/all-predictions-seal.json')
    source = score_source()
    outer = score_outer()
    done = c.OUT / 'manifests/all-scores-seal.json'
    paths = [c.OUT / 'source/scores/complete.json', c.OUT / 'outer/scores/complete.json']
    if done.exists():
        return _seal_existing(done)
    return c.seal(done, paths, source_descriptive_roles=12, outer_formal_roles=60,
        source_rows=source['rows'], outer_rows=outer['rows'], main_family=6,
        H_pre_reads=0, target_U_training_numeric_reads=0, new_training_performed=False)
