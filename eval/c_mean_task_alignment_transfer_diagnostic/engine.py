"""DI1 per-role frozen forward/risk orchestration, never fitting or scoring H."""
from __future__ import annotations

import time
import numpy as np
import pandas as pd
import torch

import common as c


VERSION = 'DI1-frozen-source-and-risk-engine-v1'
M = 64
LOGITS = ['logit'+str(j) for j in range(6)]


def _task_path(section, r):
    return c.OUT/section/'tasks'/r['id']


def _saved_receipt(path, r):
    if not path.exists():
        return None
    start = time.perf_counter()
    receipt = c.read_json(path)
    c.require(receipt.get('passed') is True and receipt['role_id'] == r['id'] and
              receipt['version'] == VERSION, 'Existing DI1 task receipt identity changed')
    for name, expected in receipt['files'].items():
        c.checked(c.ROOT/name, expected, 'DI1-task-receipt-reuse')
    return dict(receipt, reused=True, reuse_seconds=time.perf_counter()-start,
                receipt_path=c.rel(path), receipt_sha256=c.sha(path))


def _identity(models):
    reference = models['S']
    pairs = [('S', 'P'), ('S', 'P-Align'), ('P', 'P-Align')]
    result = dict(mu_exact=True, scale_exact=True, models=['S', 'P', 'P-Align'],
                  coordinate_reference='frozen CC1 S teacher', fitted=False)
    for name, model in models.items():
        mu_equal = torch.equal(model['mu'], reference['mu'])
        scale_equal = torch.equal(model['scale'], reference['scale'])
        c.require(mu_equal and scale_equal, 'Frozen three-head coordinates differ: '+name)
        result[name+'_mu_exact'] = bool(mu_equal)
        result[name+'_scale_exact'] = bool(scale_equal)
    for first, second in pairs:
        key = first+'_vs_'+second
        result[key+'_weight_Frobenius'] = float((models[first]['weight']-models[second]['weight']).norm())
        result[key+'_bias_L2'] = float((models[first]['bias']-models[second]['bias']).norm())
        result[key+'_weight_equal'] = bool(torch.equal(models[first]['weight'], models[second]['weight']))
        result[key+'_bias_equal'] = bool(torch.equal(models[first]['bias'], models[second]['bias']))
    return result


def _logits(model, features):
    c.require(features.is_cuda and features.dtype == torch.float64 and
              features.ndim == 2 and features.shape[1] == 167 and torch.isfinite(features).all(),
              'Frozen source forward must consume finite CUDA64 POS167')
    with torch.no_grad():
        result = ((features-model['mu'])/model['scale'])@model['weight'].T+model['bias']
    c.require(result.shape == (len(features), 6) and torch.isfinite(result).all(),
              'Nonfinite or malformed frozen logits')
    return result


def _compare_logits(logits, keys, saved, name):
    c.require(len(saved) == len(keys) == 1536 and not saved.duplicated(['visit_id', 'view']).any(),
              'Original frozen replay cell has wrong row count/keys: '+name)
    expected = pd.MultiIndex.from_frame(keys[['visit_id', 'view']])
    actual = pd.MultiIndex.from_frame(saved[['visit_id', 'view']])
    c.require(expected.is_unique and set(expected) == set(actual),
              'Original frozen replay cell changed visit/view membership: '+name)
    ordered = saved.set_index(['visit_id', 'view']).loc[expected]
    reference = c.tensor(ordered[LOGITS].to_numpy(float))
    error = float((logits-reference).abs().max())
    c.require(error <= 1e-10, 'Frozen full1536-row logit replay exceeds1e-10: '+name)
    return dict(rows=1536, maximum_logit_error=error, tolerance=1e-10,
                key_alignment='visit_id,view; original M64 membership',
                argmax_disagreements=int((logits.argmax(1) != reference.argmax(1)).sum()),
                passed=True)


def run_source(r):
    """Replay frozen P/PA features, fill only P->PA, and save label-free D2."""
    c.guard()
    c.require(r['kind'] == 'source', 'DI1 new forward only allows source tasks')
    destination = _task_path('D1', r)
    projection_destination = _task_path('D2', r)
    marker = destination/'complete.json'
    reused = _saved_receipt(marker, r)
    if reused is not None:
        return reused
    predictions_path = destination/'predictions.parquet'
    projections_path = projection_destination/'projections.parquet'
    identity_path = destination/'identity.json'
    c.require(not predictions_path.exists() and not projections_path.exists() and not identity_path.exists(),
              'Uncommitted source diagnostic artifacts exist; no silent overwrite/restart')
    began = time.perf_counter()
    import frozen
    import analysis
    pre = c.query(r, 'pre')
    real = c.query(r, 'post')
    c.require(len(real) == 24 and real.visit_id.is_unique and
              pre.visit_id.nunique() == 24 and set(pre.visit_id) == set(real.visit_id),
              'Original source query pre/post membership changed')
    c.require(not any(v in pre or v in real for v in ['label_id', 'truth', 'is_U']),
              'Labels entered frozen forward replay')
    c.require(pre.groupby('local_visit').visit_id.nunique().eq(1).all() and
              pre.groupby('visit_id').local_visit.nunique().eq(1).all(),
              'Side-local visit and parent visit_id association changed')
    original_features = c.existing_frame(r, 'P-features',
        columns=['visit_id', 'view', *c.POS])
    c.require(len(original_features) == 1536 and
              not original_features.duplicated(['visit_id', 'view']).any() and
              set(original_features.visit_id) == set(real.visit_id),
              'Original P cloud cache lacks complete source M64 coverage')
    models = {'S':c.load_model(r, 'S'), 'P':c.load_model(r, 'P'),
              'P-Align':c.load_model(r, 'P-Align')}
    identity = _identity(models)
    pool, delta = c.pool(r), c.delta(r)
    raw_by_visit = real.set_index('visit_id')
    keys, tensors, projections = [], [], []
    exact_visits = 0
    torch.cuda.synchronize(c.device())
    forward_start = time.perf_counter()
    with torch.no_grad():
        for _, frame in pre.groupby('local_visit', sort=True):
            c.guard()
            frame = frame.reset_index(drop=True)
            visit = frame.visit_id.iloc[0]
            cloud = frozen.make_visit(pool, frame, M, 'offline-score', r['id'])
            reference = original_features[original_features.visit_id.eq(visit)].sort_values('view')
            c.require(len(reference) == M and
                      np.array_equal(reference.view.to_numpy(), np.arange(M)) and
                      torch.equal(cloud['features0'], c.tensor(reference[c.POS].to_numpy(float))),
                      'Original P draw does not replay bit-exactly for '+str(visit))
            c.require(cloud.get('zero_replay', {}).get('passed') is True,
                      'Frozen original sampler zero-replay not accepted')
            exact_visits += 1
            generated_p = cloud['features0']
            generated_pa = frozen.summarize(cloud, delta)
            c.require(generated_pa.is_cuda and generated_pa.dtype == torch.float64 and
                      generated_pa.shape == (64, 167) and torch.isfinite(generated_pa).all(),
                      'Frozen PA replay shape/precision changed')
            keys.append(pd.DataFrame(dict(visit_id=[visit]*M, view=np.arange(M))))
            tensors.append(generated_pa)
            true_post = c.tensor(raw_by_visit.loc[visit, c.POS].to_numpy(float))
            projection = analysis.analyze_visit(r, visit, generated_p, generated_pa,
                true_post, models['S'], models['P'], models['P-Align'])
            c.require(len(projection) == 9 and projection.label_free.eq(True).all() and
                      not {'truth', 'is_U', 'label_id'} & set(projection),
                      'D2 must contain exactly nine label-free projection rows per visit')
            projections.append(projection)
            del cloud, generated_p
    torch.cuda.synchronize(c.device())
    feature_seconds = time.perf_counter()-forward_start
    c.require(exact_visits == 24, 'Source query replay did not cover all24 visits')
    key_frame = pd.concat(keys, ignore_index=True)
    batch = torch.cat(tensors, 0)
    c.require(batch.shape == (1536, 167), 'Full source replay batch lost M64 rows')
    # Use one original-size1536-row forward per replay head. Microbatching or
    # per-visit logits are not substituted for the registered arithmetic check.
    teacher_logits = _logits(models['S'], batch)
    pa_logits = _logits(models['P-Align'], batch)
    old_teacher = c.existing_frame(r, 'teacher', columns=['visit_id', 'view', 'domain', *LOGITS])
    old_predictions = c.existing_frame(r, 'prediction',
        columns=['visit_id', 'view', 'material', 'domain', *LOGITS])
    replay = dict(teacher=_compare_logits(teacher_logits, key_frame,
        old_teacher[old_teacher.domain.eq('P-Align')], 'S->P-Align'),
        aligned_head=_compare_logits(pa_logits, key_frame,
        old_predictions[old_predictions.material.eq('P-Align') &
                        old_predictions.domain.eq('P-Align')], 'P-Align->P-Align'))
    # The sole new classification cell. No labels or fitting are used here.
    logits = _logits(models['P'], batch)
    with torch.no_grad():
        logp = logits.log_softmax(1)
        probabilities = logp.exp()
    cpu = torch.cat([logits, logp, probabilities], 1).cpu().numpy()
    prediction = key_frame.copy()
    prediction['prediction'] = probabilities.argmax(1).cpu().numpy()
    for index in range(6):
        prediction['logit'+str(index)] = cpu[:, index]
        prediction['logp'+str(index)] = cpu[:, 6+index]
        prediction['p'+str(index)] = cpu[:, 12+index]
    prediction['material'], prediction['domain'] = 'P', 'P-Align'
    prediction['role_id'] = r['id']
    prediction['role_target'] = r.get('role_target', r['target'])
    prediction['query_deployment'] = r.get('query_deployment', r['target'])
    prediction['group'] = r['group']
    projection_frame = pd.concat(projections, ignore_index=True)
    c.require(len(prediction) == 1536 and len(projection_frame) == 216 and
              not prediction.duplicated(['visit_id', 'view']).any() and
              not projection_frame.duplicated(['visit_id', 'domain', 'projection_model']).any(),
              'D1/D2 forward coverage has duplicate or missing keys')
    c.require(not {'truth', 'is_U', 'label_id'} & set(prediction),
              'New prediction artifact must remain label-free')
    c.save(prediction, predictions_path)
    c.save(projection_frame, projections_path)
    c.write(identity_path, dict(identity, role_id=r['id'], target=r['target'],
        role_target=r.get('role_target', r['target']),
        query_deployment=r.get('query_deployment', r['target']), group=r['group']))
    files = {c.rel(path):c.sha(path) for path in [predictions_path, projections_path, identity_path]}
    receipt = dict(version=VERSION, passed=True, role_id=r['id'], kind='source', reused=False,
        seconds=time.perf_counter()-began, feature_and_projection_seconds=feature_seconds,
        query_visits=24, M=64, prediction_rows=1536, new_prediction_rows=1536,
        projection_rows=216, original_P_bit_exact_visits=exact_visits,
        replay=replay, maximum_logit_replay_error=max(v['maximum_logit_error'] for v in replay.values()),
        identity=identity, files=files, labels_read=False, actual_H_reads=0,
        new_fits=0, parameter_updates=0, original_pool_delta_seed_key_purpose_preserved=True,
        D2_arithmetic_checks=dict(passed=True, visits=24, rows=216,
            teacher_rowspace_SVD_only=True, no_new_projection_fit=True,
            checked_by='analysis.analyze_visit frozen mean/variance/rowspace/Gram identities',
            arithmetic_tolerance=analysis.ARITHMETIC_TOLERANCE))
    c.write(marker, receipt)
    return dict(receipt, receipt_path=c.rel(marker), receipt_sha256=c.sha(marker))


def run_risk(r):
    """Persist the frozen D3 replay tables and exact-material qualification."""
    c.guard()
    destination = _task_path('D3', r)
    marker = destination/'complete.json'
    reused = _saved_receipt(marker, r)
    if reused is not None:
        return reused
    c.require(not destination.exists() or not any(destination.iterdir()),
              'Uncommitted D3 task artifacts exist; no silent overwrite/restart')
    start = time.perf_counter()
    import risk
    result = risk.evaluate(r)
    c.require(result.get('checks', {}).get('passed') is True, 'Frozen risk replay did not qualify')
    c.confirm_material(r, result['materials'])
    files, counts = {}, {}
    for name, frame in result.items():
        if isinstance(frame, pd.DataFrame):
            path = destination/(name+'.parquet')
            c.save(frame, path)
            files[c.rel(path)] = c.sha(path)
            counts[name] = len(frame)
    checks_path = destination/'checks.json'
    c.write(checks_path, result['checks'])
    files[c.rel(checks_path)] = c.sha(checks_path)
    receipt = dict(version=VERSION, passed=True, role_id=r['id'], kind=r['kind'],
        seconds=time.perf_counter()-start, reused=False, counts=counts, files=files,
        checks=result['checks'], original_diagonal_risk_replays=2,
        material_head_cells=4, new_fits=0, parameter_updates=0, actual_H_reads=0,
        derived_view_authentication='original sealed training fingerprint; historical individual sidecar SHA status retained',
        original_material_fingerprint_confirmed=True)
    c.write(marker, receipt)
    return dict(receipt, receipt_path=c.rel(marker), receipt_sha256=c.sha(marker))
