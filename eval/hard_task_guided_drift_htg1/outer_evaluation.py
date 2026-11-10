"""Sealed HTG1 H-post inference and shared-content six-class evaluation."""

from collections import Counter
from io import BytesIO
from pathlib import Path
import time

from . import inventory as inv


c = inv.c
ARMS = ('Phys-P', 'Task-P', 'Phys-Perm', 'Task-Perm', 'K00-M24', 'L-P-4', 'S4')
NEW_ARMS = ARMS[:5]
OLD_ARMS = {'P00': 'L-P-4', 'S4': 'S4'}
PRIMARY = (
    ('H1', {'Task-P': 1., 'Phys-P': -1.}),
    ('H2', {'Task-P': 1., 'L-P-4': -1.}),
    ('H3', {'Task-P': 1., 'K00-M24': -1.}),
    ('H4', {'Task-P': 1., 'Phys-P': -1., 'Task-Perm': -1., 'Phys-Perm': 1.}),
)
MODELS, ROWS = 60*len(ARMS), 60*len(ARMS)*24
KEYS = ['scope_id', 'visit_id']
SCORES = [f'{key}{j}' for key in ('score', 'logp', 'p') for j in range(6)]
OLD_STATS = c.ROOT/'eval/material_utility_reference_mur1/full_statistics.py'
OLD_STATS_SHA = '2d37dec1f7279de8da7ecbcabefa072bb7d95e7f2be14a02a706852329fc4881'


def _require(condition, why):
    c.require(condition, 'HTG1 outer evaluation: '+why)


def _bound(seal, desc):
    _require(seal['files'].get(desc['path']) == desc['sha256'], 'exact certified member')


def reference_entries(book):
    """Recover only certified model metadata and scales for the two references."""
    desc = book['receipts']['mur']
    _require(desc == inv._desc(inv.MUR/'complete.json', inv.MUR_SHA), 'pinned MUR1 original authority')
    parent = inv._read(desc, 'MUR1 complete authority for references')
    science = inv._bound(parent, inv.MUR/'science-complete.json', 'MUR1 sealed science')
    source = inv.reg.member(science, inv.MUR/'outer/models-complete.json')
    seal = inv._read(source, 'MUR1 complete outer model barrier only')
    registry = inv._bound(seal, inv.MUR/'outer/endpoint-registry.json', 'MUR1 frozen endpoint metadata')
    coordinates = inv._bound(seal, inv.MUR/'outer/coordinates-registry.json', 'MUR1 frozen coordinate metadata')
    roles = book['outer_roles']
    _require(parent['status'] == 'complete' and science['passed'] and seal['passed'] and
             seal['level'] == 'outer' and seal['models'] == len(registry['endpoints']) == 540 and
             seal['evaluation_payload_reads_before_level_model_seal'] == 0 and
             set(coordinates['coordinates']) == set(roles) and len(roles) == 60,
             'original pre-H MUR1 model and coordinate coverage')
    _bound(seal, seal['endpoint_registry'])
    entries = {}
    for row in registry['endpoints']:
        name = row['arm']
        if name not in OLD_ARMS:
            continue
        rid = row['scope_id']
        model = dict(path=row['path'], sha256=row['sha256'])
        meta = dict(path=row['metadata_path'], sha256=row['metadata_sha256'])
        coordinate = dict(path=row['coordinates_path'], sha256=row['coordinates_sha256'])
        _bound(seal, model)
        _bound(seal, meta)
        rc = coordinates['coordinates'][rid]
        _require(coordinate == {k: rc[k] for k in ('path', 'sha256')}, 'exact original same-scope coordinates')
        cc_desc = dict(path=rc['complete'], sha256=rc['complete_sha256'])
        _bound(seal, cc_desc)
        cc = inv._read(cc_desc, 'MUR1 exact outer coordinate producer')
        _bound(cc, coordinate)
        side = inv._read(meta, 'MUR1 exact original accepted model metadata')
        audit = row['risk_audit']
        _require(rid in roles and row['level'] == side['level'] == 'outer' and
                 row['accepted'] is audit['accepted'] is side['optimizer']['accepted'] is True and
                 side['scope_id'] == rid and side['arm'] == name and
                 side['parameter_path'] == model['path'] and side['sha256'] == model['sha256'] and
                 side['coordinates_path'] == coordinate['path'] and
                 side['coordinates_sha256'] == coordinate['sha256'] and side['risk_audit'] == audit and
                 audit['row_count'] == (2944 if name == 'P00' else 640) and
                 audit['dimensions'] == 167 and audit['lambda_x'] == .0025 and
                 audit['bias_regularized'] is False and 0 <= audit['max_gradient'] <= 1e-5,
                 'certified original Z167 CE reference and replay')
        key = rid, OLD_ARMS[name]
        _require(key not in entries, 'unique original reference endpoint')
        entries[key] = dict(role_id=rid, arm=OLD_ARMS[name], model=model, complete=source,
                            metadata=meta, coordinates=coordinate)
    _require(set(entries) == {(rid, name) for rid in roles for name in OLD_ARMS.values()},
             'all sixty roles carry both exact references')
    return [entries[key] for key in sorted(entries)]


def _model_gate(attempt, book, models):
    path = attempt/'models-complete.json'
    _require(inv.reg.path(models) == path and path.is_relative_to(c.OUT), 'same attempt model barrier')
    seal = inv._read(models, 'HTG1 all-model barrier')
    roles = book['outer_roles']
    _require(seal['passed'] and seal['experiment'] == 'HTG1' and
             seal['stage'] == 'HTG1-outer-models-complete' and seal['roles'] == len(roles) == 60 and
             seal['endpoints'] == MODELS and seal['actual_H_reads'] == seal['prediction_label_reads'] == 0,
             'complete fitted model barrier before any H')
    registry = inv._bound(seal, path.with_name('model-registry.json'), 'HTG1 exact endpoint registry')
    accepted = {}
    old = {(e['role_id'], e['arm']): e for e in reference_entries(book)}
    for row in registry['entries']:
        c.guard()
        rid, arm = row['role_id'], row['arm']
        key = rid, arm
        _require(rid in roles and arm in ARMS and key not in accepted, 'unique registered endpoint')
        if arm in NEW_ARMS:
            desc = row['complete']
            _bound(seal, desc)
            _require(inv.reg.path(desc).is_relative_to(c.OUT), 'new fitted endpoint in current experiment')
            endpoint = inv._read(desc, 'new accepted endpoint')
            _bound(endpoint, row['model'])
            side = inv._bound(endpoint, inv.reg.path(row['model']).with_suffix('.json'), 'new fit quality replay')
            audit = side['audit']
            _require(endpoint['passed'] and side['passed'] and side['accepted'] and
                     endpoint['role_id'] == side['role_id'] == rid and endpoint['arm'] == side['arm'] == arm and
                     side['model'] == row['model'] and side['optimization']['accepted'] and
                     audit['accepted'] and audit['dimensions'] == 167 and audit['local_dimensions'] == 0 and
                     audit['lambda_x'] == .0025 and audit['bias_regularized'] is False and
                     audit['row_count'] == 7552 and 0 <= audit['max_gradient'] <= 1e-5 and
                     0 <= audit['objective_replay_error'] < 1e-10 and 0 <= audit['gradient_replay_error'] < 1e-10,
                     'qualified ordinary CE Z167 M24 fit')
        else:
            _require(all(row[k] == v for k, v in old[key].items()), 'exact frozen same-scope reference')
            c.checked(inv.reg.path(row['coordinates']), row['coordinates']['sha256'],
                      'original scale bytes before opening H-post')
        c.checked(inv.reg.path(row['model']), row['model']['sha256'], 'model bytes before opening H-post')
        accepted[key] = row
    _require(set(accepted) == {(rid, arm) for rid in roles for arm in ARMS},
             'full model set before any H-post')
    c.event(operation='HTG1_outer_model_barrier_verified', barrier=models, endpoints=len(accepted), actual_H_reads=0)
    return accepted


def _project(role, entries, kind, proof):
    import pyarrow.dataset as ds

    item = entries[kind]
    _require(role['level'] == role['kind'] == 'outer' and item['kind'] == 'H-'+kind and
             not any(word in item['path'].lower() for word in ('/h-pre', '/query-pre', '/target-u', '/kernels/')),
             'typed H-post or H-label path only')
    want = [item['source_id'], *(inv.POS if kind == 'post' else ('content_id', 'label_id'))]
    meta = inv._read(dict(path=item['metadata_path'], sha256=item['metadata_sha256']), 'HTG1 typed H sidecar')
    _require(meta['role_id'] == role['id'] and meta['kind'] == item['kind'] and meta['rows'] == 24 and
             item['sha256'] == meta['sha256'] and item['columns'] == want and set(want) <= set(meta['columns']),
             'exact scope and narrow schema')
    path = c.checked(c.ROOT/c.canonical(item['path']), item['sha256'], 'legal held payload after global barrier')
    ds_path = ds.dataset(str(path), format='parquet')
    _require(ds_path.count_rows() == 24 and set(want) <= set(ds_path.schema.names), 'exact original H partition')
    if kind == 'post':
        _require(not inv.FORBIDDEN_POST.intersection(ds_path.schema.names), 'physical post schema excludes truth')
        predicate = ds.field(item['source_id']).is_valid()
    else:
        predicate = ds.field('content_id').isin(role['validation_contents'])
    c.guard()
    frame = ds_path.to_table(columns=want, filter=predicate).to_pandas()
    frame = frame.rename(columns={item['source_id']: 'visit_id'})
    _require(len(frame) == 24 and frame.visit_id.is_unique and not frame.isna().any().any(),
             'exact 24 distinct role visits')
    frame['visit_id'] = frame.visit_id.astype(str)
    c.event(operation='HTG1_H_'+kind, role_id=role['id'], barrier=proof, rows=24, path=item['path'],
            columns=want, filtered_before_numeric_materialization=True, query_pre_reads=0,
            H_pre_reads=0, target_U_training_numeric_reads=0)
    return frame


def _validate_predictions(logits, members, roles):
    import numpy as np

    _require(set(logits) == {*KEYS, 'arm', 'prediction', *SCORES} and set(members) == set(KEYS)
             and len(members) == 1440 and len(logits) == ROWS and set(members.scope_id) == set(roles) and
             not members.duplicated(KEYS).any() and not logits.duplicated([*KEYS, 'arm']).any() and
             members.groupby('scope_id').size().eq(24).all() and set(logits.arm) == set(ARMS) and
             not logits[[*KEYS, 'arm']].isna().any().any() and np.isfinite(logits[SCORES].to_numpy(float)).all(),
             'complete finite label-free prediction schema')
    for arm in ARMS:
        common = members.merge(logits.loc[logits.arm.eq(arm), KEYS], on=KEYS,
                               how='outer', indicator=True, validate='one_to_one')
        _require(common['_merge'].eq('both').all(), 'all arms use identical role visits')


def _prediction_gate(attempt, prediction, models):
    path = attempt/'evaluation/predictions-complete.json'
    _require(inv.reg.path(prediction) == path, 'same attempt prediction barrier')
    seal = inv._read(prediction, 'HTG1 prediction barrier before H labels')
    _require(seal['passed'] and seal['experiment'] == 'HTG1' and
             seal['stage'] == 'HTG1-outer-predictions-complete' and seal['rows'] == ROWS and
             seal['roles'] == 60 and seal['labels_read'] is False and seal['models_complete'] == models,
             'complete label-free prediction gate')
    _bound(seal, models)
    c.verify_receipt(path)
    c.event(operation='HTG1_outer_prediction_barrier_verified', barrier=prediction, rows=ROWS)
    return seal


def _seal_frame(path, frame):
    stream = BytesIO()
    frame.to_parquet(stream, index=False)
    c.atomic(path, stream.getvalue())


def _infer(role, post, models):
    import numpy as np
    import pandas as pd
    import torch

    x = torch.as_tensor(post[inv.POS].to_numpy(np.float64), device='cuda:0')
    _require(torch.isfinite(x).all() and x.shape == (24, 167), 'strict H-post Z167')
    common_new = None
    for arm in ARMS:
        row = models[role['id'], arm]
        desc = row['model']
        model = torch.load(c.checked(inv.reg.path(desc), desc['sha256'], 'same sealed frozen classifier'),
                           map_location='cuda:0', weights_only=True)
        if arm in NEW_ARMS:
            mu, scale = model['mu'], model['scale']
            if common_new is not None:
                _require(torch.equal(mu, common_new[0]) and torch.equal(scale, common_new[1]),
                         'same legal real scaler across all new arms')
            common_new = (mu, scale)
        else:
            coords = row['coordinates']
            state = torch.load(c.checked(inv.reg.path(coords), coords['sha256'], 'same sealed reference coordinates'),
                               map_location='cuda:0', weights_only=True)
            mu, scale = state['mu'], state['scale']
            _require(all(k not in model or torch.equal(model[k], state[k]) for k in ('mu', 'scale')),
                     'original reference model agrees with its coordinate receipt')
            _require(torch.allclose(mu, common_new[0], atol=1e-12, rtol=1e-12) and
                     torch.allclose(scale, common_new[1], atol=1e-12, rtol=1e-12),
                     'same legal real scaler for new and historical arms')
        w, b = model['weight'], model['bias']
        _require(w.shape == (6, 167) and b.shape == (6,) and mu.shape == scale.shape == (167,) and
                 all(a.is_cuda and a.dtype == torch.float64 and torch.isfinite(a).all() for a in (w, b, mu, scale)) and
                 (scale > 0).all() and ('local_weight' not in model or model['local_weight'].numel() == 0),
                 'frozen CUDA64 six-class linear Z167 only')
        with torch.inference_mode():
            z = ((x-mu)/scale) @ w.T + b
            lp = z.log_softmax(1)
            prediction = z.argmax(1).cpu().numpy()
            values = torch.cat((z, lp, lp.exp()), dim=1).cpu().numpy()
        yield pd.DataFrame(values, columns=SCORES).assign(scope_id=role['id'], arm=arm,
                                                          visit_id=post.visit_id, prediction=prediction)


def _add_truth(post, truth, role, labels):
    _require(set(truth.visit_id) == set(post.visit_id) and
             set(truth.content_id) == set(role['validation_contents']) and
             set(truth.content_id).isdisjoint(role['train_contents']) and
             truth.groupby('content_id').size().eq(4).all() and
             truth.label_id.value_counts().reindex(labels).eq(4).all() and
             len(set(truth.label_id)) == 6,
             'same visits and four held repeats per content and business')
    return truth.assign(scope_id=role['id'], role_target=role['target'], query_deployment=role['target'],
                        protocol=role['target'], group=role['group'],
                        is_U=truth.label_id.map({label: j in role['missing'] for j, label in enumerate(labels)}))


def _contrasts(points, samples, seed):
    import numpy as np

    tail = .05/(2*len(PRIMARY))
    rows = []
    for name, coefficients in PRIMARY:
        vector = np.asarray([coefficients.get(a, 0.) for a in ARMS])
        lo, hi = np.quantile(samples @ vector, [tail, 1-tail])
        rows.append(dict(name=name, terms=coefficients, estimate=float(points @ vector), lower=float(lo),
                         upper=float(hi), positive=bool(lo > 0.), coverage=1-2*tail, bootstrap_seed=seed,
                         interaction=name == 'H4', family_comparisons=len(PRIMARY), family_error_rate=.05))
    return rows


def _statistics_adapter():
    with c.private_common():
        previous = c.load_module('_htg1_private_outer_statistics', OLD_STATS, OLD_STATS_SHA)
    previous.ARMS, previous.CANDIDATE = ARMS, 'Task-P'
    previous.contrasts = lambda points, samples: _contrasts(points, samples, previous.BOOTSTRAP_SEED)
    return previous


def _scores(frame, roles, adapter, draws):
    import numpy as np
    import pandas as pd

    frame = frame.rename(columns={'scope_id': 'role_id'})
    _require(len(frame) == ROWS and set(frame.role_id) == set(roles) and set(frame.arm) == set(ARMS) and
             not frame.isna().any().any() and not frame.duplicated(['role_id', 'arm', 'visit_id']).any() and
             frame.groupby(['role_id', 'arm']).size().eq(24).all() and
             set(frame.query_deployment) == set(adapter.PROTOCOLS) and set(frame.group) == set(adapter.MASKS),
             'complete full outer score frame')
    identity = frame[['visit_id', 'content_id', 'label_id', 'protocol']].drop_duplicates()
    content = identity[['content_id', 'label_id']].drop_duplicates()
    _require(len(identity) == 480 and identity.visit_id.is_unique and
             identity.groupby(['protocol', 'content_id']).size().eq(4).all() and
             len(content) == 30 and content.content_id.is_unique and
             content.groupby('label_id').size().eq(5).all(), 'original physical support and global content clusters')
    for (dep, mask), data in frame.groupby(['query_deployment', 'group']):
        members = data[['role_id', 'visit_id', 'content_id']].drop_duplicates()
        _require(len(members) == 120 and members.role_id.nunique() == 5 and members.visit_id.is_unique and
                 members.groupby('content_id').size().eq(4).all() and
                 all(roles[rid]['target'] == dep and roles[rid]['group'] == mask for rid in members.role_id),
                 'five full folds within every deployment and mask')
    z = frame[[f'score{j}' for j in range(6)]].to_numpy(float)
    lp = frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
    p = frame[[f'p{j}' for j in range(6)]].to_numpy(float)
    shifted = z-z.max(1, keepdims=True)
    expected_lp = shifted-np.log(np.exp(shifted).sum(1, keepdims=True))
    _require(np.isfinite(z).all() and np.isfinite(lp).all() and np.isfinite(p).all() and
             np.abs(lp-expected_lp).max() <= 1e-10 and np.abs(np.exp(lp)-p).max() <= 1e-10 and
             np.array_equal(z.argmax(1), frame.prediction.to_numpy(int)), 'log-softmax and argmax replay')
    data = adapter.row_diagnostics(frame)
    contents, cube = adapter.count_cube(data)
    labels = content.set_index('content_id').label_id.to_dict()
    multiplicities = adapter.multiplicities(contents, labels, draws=draws)
    points = adapter.estimand_numpy(cube)
    gpu = adapter.bootstrap_cuda(cube, multiplicities, guard=c.guard)
    replay = adapter.independent_replay(data, contents, cube, multiplicities, gpu, c.guard)
    cells, overall, deployments, masks, business, classes, confusion = adapter.summaries(data)
    _require(np.abs(overall.set_index('arm').loc[list(ARMS), 'F1_U'].to_numpy()-points).max() < 1e-12,
             'same point and bootstrap estimand')
    contrasts = adapter.contrasts(points, gpu)
    flips, flip_summary, flip_business, flip_dep = adapter.flips(data)
    flip_content = flips.groupby(['comparison', 'candidate', 'reference', 'query_deployment',
                                  'content_id', 'label_id', 'is_U'])[list(adapter.COUNT_COLUMNS)].sum().reset_index()
    costs = []
    for ref in ('L-P-4', 'S4'):
        levels = [('overall', overall, .01)]
        levels.extend((dep, part, .02) for dep, part in deployments.groupby('query_deployment'))
        for level, rows, limit in levels:
            f1 = rows.set_index('arm').F1_C
            delta = float(f1.loc['Task-P']-f1.loc[ref])
            costs.append(dict(reference=ref, candidate='Task-P', scope=level, delta_F1_C=delta,
                              allowed_loss=limit, passed=delta >= -limit))
    worst = deployments.loc[deployments.groupby('arm').F1_U.idxmin(), ['arm', 'query_deployment', 'F1_U']]
    summary = dict(passed=True, roles=60, prediction_rows=ROWS, outer_models=MODELS, distinct_visits=480,
                   independent_contents=30, arms=list(ARMS), primary_comparisons=contrasts, C_cost=costs,
                   overall=overall.to_dict('records'), worst_deployment=worst.to_dict('records'),
                   descriptive_Task_P_minus_Task_Perm_F1_U=float(
                       points[ARMS.index('Task-P')]-points[ARMS.index('Task-Perm')]),
                   interval_conditional_on_fixed_models=True, historical_internal_H=True, independent_replay=replay,
                   estimand='pool five folds inside each deployment x mask full-six-class confusion, equal twelve cells')
    tables = dict(overall=overall, deployment=deployments, masks=masks, cells=cells, business=business,
                  classes=classes, confusion=confusion, C_cost=pd.DataFrame(costs),
                  flips=flip_summary, flips_business=flip_business, flips_deployment=flip_dep,
                  flips_content=flip_content)
    return summary, tables, dict(cube=cube, multiplicities=multiplicities, F1_U=gpu)


def run(attempt, book, models):
    """Authenticate all models, then H-post, then predictions, then H-labels."""
    import numpy as np
    import pandas as pd

    start = time.perf_counter()
    attempt = Path(attempt)
    home = attempt/'evaluation'
    _require(not c.fs(home).exists(), 'fresh H evaluation namespace')
    roles = book['outer_roles']
    entries = book['evaluation_entries']
    original = book['mur_contract']
    _require({s['id']: s for s in original['scopes'] if s['level'] == 'outer'} == roles and
             all(entries[rid] == original['evaluation_entries'][rid] for rid in roles),
             'same authorized H evaluation roster and typed capabilities')
    accepted = _model_gate(attempt, book, models)
    c.ensure_directory(home)
    predictions, members = [], []
    for rid, role in roles.items():
        inv._authorize_evaluation(role, entries[rid], original['evaluation_fixed'])
        post = _project(role, entries[rid], 'post', models)
        predictions.extend(_infer(role, post, accepted))
        members.append(post[['visit_id']].assign(scope_id=rid)[KEYS])
    logits = pd.concat(predictions, ignore_index=True)
    members = pd.concat(members, ignore_index=True)
    _validate_predictions(logits, members, roles)
    logits_path, members_path = home/'predictions.parquet', home/'members.parquet'
    _seal_frame(logits_path, logits)
    _seal_frame(members_path, members)
    pred_path = home/'predictions-complete.json'
    c.seal(pred_path, [logits_path, members_path, inv.reg.path(models)], experiment='HTG1',
           stage='HTG1-outer-predictions-complete', roles=60, rows=ROWS, labels_read=False, models_complete=models)
    prediction = c.descriptor(pred_path)
    _prediction_gate(attempt, prediction, models)
    predicted = time.perf_counter()
    adapter = _statistics_adapter()
    truth = []
    for rid, role in roles.items():
        observed = _project(role, entries[rid], 'label', prediction)
        truth.append(_add_truth(members[members.scope_id.eq(rid)], observed, role, adapter.LABELS))
    truth = pd.concat(truth, ignore_index=True)
    frame = logits.merge(truth, on=KEYS, how='left', validate='many_to_one')
    _require(len(frame) == ROWS and not frame.isna().any().any(), 'complete scored frame')
    scored_path = home/'scored.parquet'
    _seal_frame(scored_path, frame)
    score_mark = home/'scored-complete.json'
    c.seal(score_mark, [scored_path, pred_path], experiment='HTG1', stage='HTG1-outer-scored-complete',
           rows=ROWS, roles=60, actual_H_pre_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
    c.verify_receipt(score_mark)
    summary, tables, arrays = _scores(frame, roles, adapter, draws=adapter.DRAWS)
    directory = attempt/'statistics'
    c.ensure_directory(directory)
    paths = [score_mark]
    for name, table in tables.items():
        out = directory/(name+'.csv')
        c.atomic(out, table.to_csv(index=False, lineterminator='\n').encode('utf-8'))
        paths.append(out)
    stream = BytesIO()
    np.savez_compressed(stream, **arrays)
    array = directory/'bootstrap.npz'
    c.atomic(array, stream.getvalue())
    path = directory/'summary.json'
    summary['timing'] = dict(inference_seconds=predicted-start, scores_and_statistics_seconds=time.perf_counter()-predicted)
    c.immutable(path, summary)
    complete = directory/'complete.json'
    c.seal(complete, [*paths, array, path], experiment='HTG1', stage='HTG1-outer-statistics-complete',
           roles=60, rows=ROWS, primary_comparisons=len(PRIMARY))
    c.verify_receipt(complete)
    return dict(predictions=prediction, scored=c.descriptor(score_mark), statistics=c.descriptor(complete),
                summary=c.descriptor(path), models=models)


def audit_access(events, result, role_ids):
    _require(len(set(role_ids)) == 60, 'exact registered H scope for access audit')
    n = Counter()
    seen = {'post': set(), 'label': set()}
    for e in events:
        op = e['operation']
        n[op] += 1
        if op == 'HTG1_outer_model_barrier_verified':
            _require(n[op] == 1 and e['barrier'] == result['models'] and e['endpoints'] == MODELS,
                     'unique exact model barrier before H')
        elif op == 'HTG1_outer_prediction_barrier_verified':
            _require(n[op] == 1 and seen['post'] == set(role_ids) and not seen['label'] and
                     e['barrier'] == result['predictions'] and e['rows'] == ROWS,
                     'prediction barrier after complete H-post and before all labels')
        elif op in ('HTG1_H_post', 'HTG1_H_label'):
            side = op.rsplit('_', 1)[-1]
            rid = e['role_id']
            expected = result['models' if side == 'post' else 'predictions']
            _require(rid in role_ids and rid not in seen[side] and e['rows'] == 24 and
                     e['barrier'] == expected and n['HTG1_outer_model_barrier_verified'] == 1 and
                     n['HTG1_outer_prediction_barrier_verified'] == (0 if side == 'post' else 1),
                     'typed role read occurred only after its own global barrier')
            seen[side].add(rid)
    _require(seen['post'] == seen['label'] == set(role_ids), '60 post and 60 label reads')
    return dict(passed=True, H_post_roles=60, H_label_roles=60, rows=ROWS)


def engineering():
    """Exercise exact scoring and refusal paths on a synthetic 60-role panel."""
    from unittest.mock import patch

    import numpy as np

    def rejected(operation):
        try:
            operation()
        except RuntimeError:
            return True
        return False

    adapter = _statistics_adapter()
    fixture, config = adapter.synthetic_frame()
    roles = {role['id']: role for role in config['roles']}
    fixture = fixture.rename(columns={'role_id': 'scope_id'})
    label_free = fixture[[*KEYS, 'arm', 'prediction', *SCORES]]
    members = fixture[KEYS].drop_duplicates()
    _validate_predictions(label_free, members, roles)
    _require(rejected(lambda: _validate_predictions(label_free.iloc[:-1], members, roles)),
             'reject one missing logical prediction before labels')
    _require(rejected(lambda: _validate_predictions(label_free.assign(is_U=False), members, roles)),
             'reject mixed label-bearing inference product')
    model = inv._desc(c.OUT/'models-complete.json', '0'*64)
    prediction = inv._desc(c.OUT/'evaluation/predictions-complete.json', '1'*64)
    bad_model = dict(passed=True, experiment='HTG1', stage='HTG1-outer-models-complete',
                     roles=60, endpoints=MODELS-1, actual_H_reads=0, prediction_label_reads=0)
    with patch.object(inv, '_read', return_value=bad_model) as reading:
        _require(rejected(lambda: _model_gate(c.OUT, {'outer_roles': roles}, model)) and reading.call_count == 1,
                 'incomplete model barrier fails before reading registry or payload')
    bad_predictions = dict(passed=True, experiment='HTG1', stage='HTG1-outer-predictions-complete',
                           roles=60, rows=ROWS-1, labels_read=False, models_complete=model)
    with patch.object(inv, '_read', return_value=bad_predictions), patch.object(c, 'verify_receipt') as proof:
        _require(rejected(lambda: _prediction_gate(c.OUT, prediction, model)) and not proof.called,
                 'incomplete prediction barrier fails before label release')
    events = [dict(operation='HTG1_outer_model_barrier_verified', barrier=model, endpoints=MODELS)]
    events.extend(dict(operation='HTG1_H_post', role_id=rid, barrier=model, rows=24) for rid in roles)
    events.append(dict(operation='HTG1_outer_prediction_barrier_verified', barrier=prediction, rows=ROWS))
    events.extend(dict(operation='HTG1_H_label', role_id=rid, barrier=prediction, rows=24) for rid in roles)
    _require(audit_access(events, dict(models=model, predictions=prediction), roles)['passed'],
             'all held post/label chronology')
    events[60], events[62] = events[62], events[60]
    _require(rejected(lambda: audit_access(events, dict(models=model, predictions=prediction), roles)),
             'early label read blocked by the exact sealed sequence')
    points = np.array([.79, .83, .77, .80, .82, .815, .78])
    effects = adapter.contrasts(points, np.tile(points, (64, 1)))
    _require(np.abs(np.array([r['estimate'] for r in effects])-[.04, .015, .01, .01]).max() < 1e-14
             and all(r['coverage'] == .9875 for r in effects), 'hand-calculated four contrasts and interaction')
    summary, tables, arrays = _scores(fixture, roles, adapter, draws=128)
    _require(summary['prediction_rows'] == ROWS and len(tables['C_cost']) == 10 and
             len(tables['flips_content']) > 0 and arrays['F1_U'].shape == (128, len(ARMS)),
             'complete synthetic H scoring and shared bootstrap')
    return dict(passed=True, synthetic_only=True, numerical_H_reads=0, rows=ROWS, models=MODELS,
                primary_comparisons=len(PRIMARY), independent_replay=summary['independent_replay'])
