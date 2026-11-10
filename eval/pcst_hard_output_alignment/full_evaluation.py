"""HOA1 five-arm post-only inference, delayed truth release and paired scoring."""

from io import BytesIO
from pathlib import Path
import time

from eval.paired_conditional_spectral_transport_pcst1 import common as c

from . import full_registry as registry


ARMS = (*registry.REFERENCE_ARMS, *registry.NEW_ARMS)
PRIMARY = tuple(zip(('C1', 'C2', 'C3', 'C4'),
                    ('HOA1-P-167',) * 4, ('PCST-P-167', 'K00-167', 'S-167', 'HOA1-Perm-167')))
LOGITS = [f'logit_{j}' for j in range(6)]
ID = ['scope_id', 'arm', 'visit_id']
KEYS = ['scope_id', 'visit_id']
ROLE_COUNT, VISITS = 360, 24
EXPERIMENT = registry.EXPERIMENT
LEGACY_SHA = '84648912f5b7e0685d4af0fb9cf15a8a8bcbc559cf9dcacf6d8240a65360e85f'


def _bound(seal, desc, message):
    c.require(seal['files'].get(desc['path']) == desc['sha256'], message)


def _model_barrier(attempt, roles, references, models_complete):
    c.require(registry.path(models_complete) == attempt/'models-complete.json',
              'HOA1 models belong to the current attempt')
    seal = registry.read(models_complete, 'HOA1 complete all-arm model barrier')
    c.require(seal['passed'] and seal['experiment'] == EXPERIMENT and seal['roles'] == ROLE_COUNT
              and seal['logical_endpoints'] == ROLE_COUNT*len(ARMS)
              and seal['source_query_reads'] == seal['query_label_reads'] == 0,
              'HOA1 all 1800 accepted endpoints sealed with query and truth closed')
    record = registry.read(registry.member(seal, attempt/'model-registry.json'),
                           'HOA1 bound endpoint registry')
    expected = {role['id'] for role in roles}
    old, accepted, role_seals = references['references'], {}, {}
    c.require(len(expected) == ROLE_COUNT and set(old) == expected, 'HOA1 exact role roster')
    for entry in record['entries']:
        c.guard()
        rid, arm = entry['role_id'], entry['arm']
        key = rid, arm
        c.require(rid in expected and arm in ARMS and key not in accepted,
                  'HOA1 one endpoint per registered arm and role')
        if arm in registry.REFERENCE_ARMS:
            c.require(all(entry[k] == old[rid][arm][k] for k in ('model', 'complete'))
                      and entry.get('old_role_complete', entry['role_complete']) == old[rid][arm]['role_complete'],
                      'HOA1 reference endpoint equals F0 certification')
        else:
            desc = entry['role_complete']
            if rid not in role_seals:
                c.require(registry.path(desc).is_relative_to(attempt), 'HOA1 same-attempt role producer')
                _bound(seal, desc, 'HOA1 global barrier binds the new role producer')
                role_seal = registry.read(desc, 'HOA1 accepted new role seal')
                c.require(role_seal['passed'] and role_seal['role_id'] == rid, 'HOA1 exact role identity')
                role_seals[rid] = desc, role_seal
            saved, role_seal = role_seals[rid]
            c.require(saved == desc, 'HOA1 both new arms belong to the same role')
            _bound(role_seal, entry['complete'], 'HOA1 role binds both accepted endpoints')
            endpoint = registry.read(entry['complete'], 'HOA1 accepted new endpoint')
            c.require(endpoint['passed'] and endpoint['role_id'] == rid and endpoint['arm'] == arm,
                      'HOA1 endpoint matches the role and arm')
            _bound(endpoint, entry['model'], 'HOA1 exact sealed model bytes')
            meta = registry.read(registry.member(endpoint, registry.path(entry['model']).with_suffix('.json')),
                                 'HOA1 head numerical acceptance')
            audit = meta['audit']
            c.require(meta['passed'] and meta['accepted'] and meta['model'] == entry['model']
                      and audit['accepted'] and audit['dimensions'] == 167 and audit['row_count'] == 1488
                      and 0 <= audit['max_gradient'] <= 1e-5
                      and 0 <= audit['objective_replay_error'] < 1e-10
                      and 0 <= audit['gradient_replay_error'] < 1e-10
                      and audit['lambda_x'] == audit['lambda_local'] == .0025
                      and audit['bias_regularized'] is False, 'HOA1 original ordinary-CE numerical gate')
        c.checked(registry.path(entry['model']), entry['model']['sha256'],
                  'HOA1 model bytes authenticated before source-query post')
        accepted[key] = entry
    c.require(set(accepted) == {(rid, arm) for rid in expected for arm in ARMS},
              'HOA1 entire five-arm matrix before opening query-post')
    return accepted


def _parquet(receipt, path, columns, purpose, *, arms=None):
    import pyarrow.dataset as ds

    desc = registry.member(receipt, path)
    verified = c.checked(path, desc['sha256'], purpose)
    predicate = None if arms is None else ds.field('arm').isin(arms)
    return ds.dataset(str(verified), format='parquet').to_table(columns=columns, filter=predicate).to_pandas()


def _old_prediction_seal(references):
    desc = references['predictions_barrier']
    c.require(registry.path(desc) == registry.OLD/'evaluation/predictions-complete.json',
              'HOA1 exact historical unlabeled prediction path')
    seal = registry.read(desc, 'HOA1 old prediction ancestry')
    c.require(seal['passed'] and seal['experiment'] == 'PCST1'
              and seal['stage'] == 'predictions-complete' and seal['labels_read'] is False
              and seal['rows'] == 69120 and seal['roles'] == ROLE_COUNT
              and seal['models_complete'] == references['model_barrier'],
              'HOA1 old predictions sealed label-free from the certified models')
    _bound(seal, references['model_barrier'], 'HOA1 old predictions bind the original models')
    return seal


def _load_historical_logits(seal):
    import numpy as np
    import pyarrow

    root = registry.OLD/'evaluation'
    try:
        return _parquet(seal, root/'predictions.parquet', [*ID, *LOGITS],
                        'HOA1 old unlabeled 167-only logits', arms=registry.REFERENCE_ARMS)
    except (FileNotFoundError, OSError, RuntimeError, pyarrow.ArrowException) as exc:
        c.guard()
        c.event(operation='HOA1_historical_logits_unavailable', reason=type(exc).__name__,
                fallback='certified_reference_models_on_same_query_post')
        return None


def _read_query_post(inventory, producers, role, barrier):
    import pyarrow.dataset as ds
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    producer, desc, columns = old._query_candidate(inventory, producers, role, 'post')
    c.require(columns == [desc['source_id'], *old.POS], 'HOA1 source-query Z167-only projection')
    meta = c.auth_json(c.ROOT/desc['metadata_path'], desc['metadata_sha256'],
                       'HOA1 authenticated original query-post sidecar')
    c.require(meta['role_id'] == producer['id'] and meta['kind'] == desc['kind']
              and meta['rows'] == VISITS and meta['sha256'] == desc['sha256']
              and set(columns) <= set(meta['columns']), 'HOA1 role and narrow query producer')
    path = c.checked(c.ROOT/desc['path'], desc['sha256'], 'HOA1 source-query post-only package')
    frame = ds.dataset(str(path), format='parquet').to_table(columns=columns).to_pandas()
    c.guard()
    frame = frame.rename(columns={desc['source_id']: 'visit_id'})
    c.require(len(frame) == VISITS and frame.visit_id.is_unique and not frame.isna().any().any(),
              'HOA1 exact opaque 24 query visits')
    frame['visit_id'] = frame.visit_id.astype(str)
    c.event(operation='HOA1_source_query_post', role_id=role['id'], producer_role_id=producer['id'],
            barrier=barrier, path=desc['path'], columns=columns, rows=VISITS, actual_H_reads=0,
            query_pre_reads=0, target_U_training_numeric_reads=0)
    return frame


def _predict(head, role_id, frame, entries, arms):
    import numpy as np
    import pandas as pd
    import torch
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    def state(arm):
        desc = entries[role_id, arm]['model']
        return torch.load(c.checked(registry.path(desc), desc['sha256'], 'HOA1 frozen Z167 head'),
                          map_location='cuda:0', weights_only=True)

    raw = torch.as_tensor(frame[old.POS].to_numpy(np.float64), device='cuda:0', dtype=torch.float64)
    old._shape(raw, (VISITS, 167))
    base = state('S-167')
    mu, scale = base['mu'], base['scale']
    old._shape(mu, (167,))
    old._shape(scale, (167,), positive=True)
    x = (raw - mu) / scale
    extra = x.new_empty((VISITS, 0))
    with torch.inference_mode():
        for arm in arms:
            c.guard()
            model = base if arm == 'S-167' else state(arm)
            c.require(torch.equal(model['mu'], mu) and torch.equal(model['scale'], scale)
                      and 'spectral_mu' not in model and 'spectral_scale' not in model,
                      'HOA1 equal frozen base coordinates and 167 features only')
            logits = head.predict(model, x, extra)
            old._shape(logits, (VISITS, 6))
            yield pd.DataFrame(logits.cpu().numpy(), columns=LOGITS).assign(
                scope_id=role_id, arm=arm, visit_id=frame.visit_id.to_numpy())


def _validate_logits(logits, members, roles, arms):
    import numpy as np

    c.require(set(logits) == set([*ID, *LOGITS]) and set(members) == set(KEYS)
              and len(members) == len(roles)*VISITS and not members.duplicated(KEYS).any()
              and set(members.scope_id) == set(roles)
              and members.groupby('scope_id', observed=True).size().eq(VISITS).all(),
              'HOA1 exact label-free roster and schema')
    c.require(len(logits) == len(members)*len(arms) and not logits.duplicated(ID).any()
              and not logits[ID].isna().any().any() and np.isfinite(logits[LOGITS].to_numpy(np.float64)).all()
              and set(logits.arm) == set(arms), 'HOA1 complete finite six-class logits')
    for arm in arms:
        paired = members.merge(logits[logits.arm.eq(arm)][KEYS], on=KEYS,
                               how='outer', validate='one_to_one', indicator=True)
        c.require(paired['_merge'].eq('both').all(), 'HOA1 identical opaque role and visit support in every arm')


def _prediction_barrier(directory, pred, models_complete):
    c.require(registry.path(pred) == directory/'predictions-complete.json',
              'HOA1 label release belongs to current predictions')
    seal = registry.read(pred, 'HOA1 all predictions before label release')
    c.require(seal['passed'] and seal['experiment'] == EXPERIMENT and seal['stage'] == 'predictions-complete'
              and seal['roles'] == ROLE_COUNT and seal['rows'] == ROLE_COUNT*VISITS*len(ARMS)
              and seal['labels_read'] is False and seal['models_complete'] == models_complete,
              'HOA1 frozen label-free five-arm predictions and full model ancestry')
    _bound(seal, models_complete, 'HOA1 prediction receipt binds the all-model barrier')
    c.verify_receipt(directory/'predictions-complete.json')
    return seal


def _release_truth(directory, prediction, models_complete, references):
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    _prediction_barrier(directory, prediction, models_complete)
    c.event(operation='HOA1_prediction_barrier_verified', barrier=prediction,
            rows=ROLE_COUNT*VISITS*len(ARMS))
    score_desc = references['scored_barrier']
    c.require(registry.path(score_desc) == registry.OLD/'evaluation/scored-inputs-complete.json',
              'HOA1 original sealed source-query truth location')
    seal = registry.read(score_desc, 'HOA1 scored producer authenticates the exact truth release')
    c.require(seal['passed'] and seal['experiment'] == 'PCST1' and seal['stage'] == 'scored-inputs-complete'
              and seal['source_roles'] == ROLE_COUNT and seal['unique_visits'] == 288
              and seal['unique_contents'] == 18 and seal['predictions_complete'] == references['predictions_barrier']
              and seal['actual_H_reads'] == seal['query_pre_reads'] == seal['target_U_training_numeric_reads'] == 0,
              'HOA1 historical source truth has the original PCST1 scope')
    _bound(seal, references['predictions_barrier'], 'HOA1 original truth binds original unlabeled predictions')
    path = registry.OLD/'evaluation/truth.parquet'
    truth = _parquet(seal, path, ['scope_id', *old.TRUTH], 'HOA1 historical query truth after new seal')
    c.event(operation='HOA1_source_query_labels', roles=ROLE_COUNT, rows=len(truth), barrier=prediction,
            path=c.rel(path), actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
    return truth


def _merge_truth(logits, truth, members, roles):
    import pandas as pd
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    c.require(len(truth) == len(members) and set(truth.scope_id) == set(roles)
              and not truth.isna().any().any() and not truth.duplicated(KEYS).any()
              and pd.api.types.is_bool_dtype(truth.is_U)
              and truth.visit_id.nunique() == 288 and truth.content_id.nunique() == 18,
              'HOA1 canonical source-only label roster')
    for sid, rows in truth.groupby('scope_id', observed=True):
        old._truth(roles[sid], rows)
    paired = members.merge(truth, on=KEYS, how='outer', validate='one_to_one', indicator=True)
    c.require(paired['_merge'].eq('both').all(), 'HOA1 same visit identity in post projection and delayed truth')
    scored = logits.merge(truth, on=KEYS, how='left', validate='many_to_one')
    c.require(len(scored) == len(logits) and not scored.isna().any().any(),
              'HOA1 no missing or duplicated labels after the gate')
    return scored[old.RAW]


def infer(attempt, inventory, references, models_complete, head):
    """Seal every label-free row first, then construct the scored-only product."""
    import pandas as pd
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    started = time.perf_counter()
    attempt = Path(attempt).absolute()
    directory = attempt/'evaluation'
    c.require(attempt.parent == c.OUT/'formal' and not c.fs(directory).exists(),
              'HOA1 fresh formal attempt evaluation directory')
    roles = {r['id']: r for r in inventory['roles']}
    models = _model_barrier(attempt, list(roles.values()), references, models_complete)
    c.ensure_directory(directory)
    c.event(operation='HOA1_model_barrier_verified', endpoints=len(models), barrier=models_complete)
    prior = _old_prediction_seal(references)
    imported = _load_historical_logits(prior)
    if imported is not None:
        c.event(operation='HOA1_historical_logits_read', rows=len(imported), barrier=models_complete,
                arms=list(registry.REFERENCE_ARMS), labels_read=False)
    producers = {r['id']: r for r in inventory['old_roles']}
    arms = ARMS if imported is None else registry.NEW_ARMS
    rows, members = [], []
    for index, (sid, role) in enumerate(roles.items(), 1):
        c.guard()
        post = _read_query_post(inventory, producers, role, models_complete)
        rows.extend(_predict(head, sid, post, models, arms))
        members.append(post[['visit_id']].assign(scope_id=sid))
        if index % 36 == 0:
            c.progress('HOA1-query-post-progress', roles=index, total=ROLE_COUNT)
    members = pd.concat(members, ignore_index=True)[KEYS]
    # Schema, scope and visit checks are independent of the historical truth.
    if imported is not None:
        try:
            _validate_logits(imported, members, roles, registry.REFERENCE_ARMS)
        except (RuntimeError, ValueError) as exc:
            c.event(operation='HOA1_historical_logits_unavailable', reason=type(exc).__name__,
                    fallback='certified_reference_models_on_same_query_post')
            for sid, role in roles.items():
                c.guard()
                post = _read_query_post(inventory, producers, role, models_complete)
                rows.extend(_predict(head, sid, post, models, registry.REFERENCE_ARMS))
            imported = None
    new_rows = ROLE_COUNT*VISITS*len(registry.NEW_ARMS)
    reused_rows = 0 if imported is None else len(imported)
    if imported is not None:
        rows.append(imported)
    logits = pd.concat(rows, ignore_index=True)[[*ID, *LOGITS]]
    _validate_logits(logits, members, roles, ARMS)
    logits_path, members_path = directory/'predictions.parquet', directory/'query-post-membership.parquet'
    old._parquet(logits_path, logits)
    old._parquet(members_path, members)
    prediction = directory/'predictions-complete.json'
    c.seal(prediction, [logits_path, members_path, registry.path(models_complete),
                       registry.path(references['predictions_barrier'])],
           experiment=EXPERIMENT, stage='predictions-complete', rows=len(logits), roles=ROLE_COUNT,
           labels_read=False, models_complete=models_complete, new_candidate_rows=new_rows,
           reused_reference_rows=reused_rows, replayed_reference_rows=ROLE_COUNT*VISITS*3-reused_rows)
    pred = c.descriptor(prediction)
    predicted = time.perf_counter()
    truth = _release_truth(directory, pred, models_complete, references)
    scored = _merge_truth(logits, truth, members, roles)
    truth_path, scored_path = directory/'truth.parquet', directory/'merged-scoring-inputs.parquet'
    old._parquet(truth_path, truth)
    old._parquet(scored_path, scored)
    done = directory/'scored-inputs-complete.json'
    c.seal(done, [scored_path, truth_path, prediction], experiment=EXPERIMENT, stage='scored-inputs-complete',
           total_rows=len(scored), source_roles=ROLE_COUNT, unique_visits=288, unique_contents=18,
           actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
           predictions_complete=pred, score_only_truth=True)
    c.verify_receipt(done)
    return dict(scored=c.descriptor(scored_path), scored_complete=c.descriptor(done),
                predictions_complete=pred, model_complete=models_complete,
                candidate_rows=new_rows, reused_reference_rows=reused_rows,
                replayed_reference_rows=ROLE_COUNT*VISITS*3-reused_rows,
                timings=dict(inference_and_seals=predicted-started, labels_and_merge=time.perf_counter()-predicted))


def _statistics_primitives():
    source = c.ROOT/'eval/pseudo_target_rotation_ptv1/statistics.py'
    with c.private_common():
        prior = c.load_module('_hoa1_private_five_arm_statistics', source, LEGACY_SHA)
    # Only the private adapter instance needs the number of arms for bootstrap
    # tensor shape. Frozen PCST1 and PTV1 module state remains untouched.
    prior.ARMS = ARMS
    return prior


def _score(frame, roles, prior, *, device='cuda:0'):
    import numpy as np
    import torch

    c.require(set(frame) == {*ID, *LOGITS, 'content_id', 'label_id', 'protocol', 'is_U'}
              and len(frame) == ROLE_COUNT*VISITS*len(ARMS) and set(frame.arm) == set(ARMS)
              and not frame.duplicated(ID).any(), 'HOA1 exact scored-input schema')
    values = frame.copy()
    y = values.label_id.map(dict(zip(prior.LABELS, range(6))))
    c.require(y.notna().all(), 'HOA1 canonical label ordering')
    values['true_class'] = y.astype(np.int64)
    for field in ('excluded_deployment', 'query_deployment', 'group', 'is_historical_direction'):
        values[field] = values.scope_id.map({rid: role[field] for rid, role in roles.items()})
    c.require(not values.isna().any().any(), 'HOA1 complete role metadata')
    for flag in (True, False):
        c.require(values.loc[values.is_historical_direction.eq(flag), 'visit_id'].nunique() == 288,
                  'HOA1 historical and rotated directions share physical query support')
    with torch.inference_mode():
        logits = torch.as_tensor(values[LOGITS].to_numpy(np.float64), device=device, dtype=torch.float64)
        labels = torch.as_tensor(values.true_class.to_numpy(), device=device, dtype=torch.long)
        row = torch.arange(len(values), device=device)
        logp = logits.log_softmax(1)
        p = logp.exp()
        c.require(torch.isfinite(logp).all() and torch.isfinite(p).all(),
                  'HOA1 finite six-class probabilities without clipping')
        competitor = logits.clone()
        competitor[row, labels] = -torch.inf
        values['prediction'] = logits.argmax(1).cpu().numpy()
        values['correct'] = values.prediction.eq(values.true_class)
        values['CE'] = (-logp[row, labels]).cpu().numpy()
        values['Brier'] = (p - torch.nn.functional.one_hot(labels, 6)).square().sum(1).cpu().numpy()
        values['confidence'] = p.max(1).values.cpu().numpy()
        values['true_probability'] = p[row, labels].cpu().numpy()
        values['true_margin'] = (logits[row, labels] - competitor.max(1).values).cpu().numpy()
        values['competitor'] = competitor.argmax(1).cpu().numpy()
        values[prior.PROBS] = p.cpu().numpy()
    return values


def _contrast_tables(overall, deployments, boot):
    import numpy as np

    tail = .05/(2*len(PRIMARY))
    coverage = 1-2*tail
    contrasts, deltas = [], []
    for name, candidate, reference in PRIMARY:
        delta = boot['samples'][:, ARMS.index(candidate)] - boot['samples'][:, ARMS.index(reference)]
        lo, hi = np.quantile(delta, [tail, 1-tail], method='linear')
        point = overall.loc[candidate] - overall.loc[reference]
        contrasts.append(dict(comparison=name, candidate=candidate, reference=reference, lower=float(lo),
                              upper=float(hi), interval_coverage=coverage, family_nominal_coverage=.95,
                              family_comparisons=4, supported_positive=bool(lo > 0),
                              conditional_on_fixed_models=True,
                              **{f'delta_{key}': float(point[key]) for key in point.index}))
        deltas.append(delta)
    costs = []
    for reference in ('K00-167', 'S-167'):
        candidate = 'HOA1-P-167'
        groups = [('overall', overall, .01)]
        groups.extend((dep, rows.set_index('arm'), .02)
                      for dep, rows in deployments.groupby('query_deployment', observed=True))
        for level, group, limit in groups:
            delta = float(group.loc[candidate, 'F1_C'] - group.loc[reference, 'F1_C'])
            costs.append(dict(candidate=candidate, reference=reference, level=level,
                              delta_F1_C=delta, allowed_loss=limit, passed=delta >= -limit))
    return contrasts, costs, np.column_stack(deltas)


def _error_tables(scored, prior):
    import pandas as pd

    flips, by_business, flows = [], [], []
    for name, candidate, reference in PRIMARY:
        c.guard()
        ledger = prior._ledger(scored, candidate, reference, name)
        c.require(len(ledger) == ROLE_COUNT*VISITS, 'HOA1 all paired error events')
        base = dict(comparison=name, candidate=candidate, reference=reference)
        for subset, part in (('all', ledger), ('U', ledger[ledger.is_U]), ('C', ledger[~ledger.is_U])):
            flips.append(dict(base, subset=subset, **prior._flips(part)))
        for (dep, true_class, is_U), part in ledger.groupby(
                ['query_deployment', 'true_class', 'is_U'], observed=True):
            by_business.append(dict(base, query_deployment=dep, true_class=int(true_class), is_U=bool(is_U),
                                    business=prior.LABELS[true_class], **prior._flips(part)))
        for (u, y, a, b), n in ledger.groupby(
                ['is_U', 'true_class', 'prediction_ref', 'prediction'], observed=True).size().items():
            flows.append(dict(base, is_U=bool(u), true_class=int(y), reference_prediction=int(a),
                              candidate_prediction=int(b), count=int(n)))
    return dict(error_flips=pd.DataFrame(flips), error_flows=pd.DataFrame(flows),
                error_flips_by_deployment_business=pd.DataFrame(by_business))


def evaluate(frame, roles, *, draws=10000, synthetic=False):
    """Run the registered five-arm, six-class evaluation on sealed score inputs."""
    import numpy as np
    import pandas as pd

    prior = _statistics_primitives()
    roster = prior._scopes(dict(roles=roles, labels=prior.LABELS))
    members = frame[KEYS].drop_duplicates()
    _validate_logits(frame[[*ID, *LOGITS]], members, roster, ARMS)
    truth_fields = ['content_id', 'label_id', 'protocol', 'is_U']
    truth = frame[[*KEYS, *truth_fields]].drop_duplicates()
    _merge_truth(frame[[*ID, *LOGITS]], truth, members, roster)
    identity = truth[['visit_id', 'content_id', 'protocol', 'label_id']].drop_duplicates()
    c.require(len(identity) == 288 and identity.visit_id.is_unique
              and identity.groupby(['protocol', 'content_id'], observed=True).size().eq(4).all()
              and identity.groupby('protocol', observed=True).size().eq(72).all(), 'HOA1 exact physical support')
    scored = _score(frame, roster, prior, device='cpu' if synthetic else 'cuda:0')
    masks = {role['group']: tuple(role['missing']) for role in roles}
    c.require(len(masks) == 3 and all(masks[r['group']] == tuple(r['missing']) for r in roles),
              'HOA1 unchanged three U class masks')
    groups = ['excluded_deployment', 'query_deployment', 'group']
    cells = sorted(set(scored[groups].itertuples(index=False, name=None)))
    cell_index = {key: j for j, key in enumerate(cells)}
    content_truth = scored[['content_id', 'true_class']].drop_duplicates().set_index('content_id').sort_index()
    contents = content_truth.index.tolist()
    c.require(len(cells) == 36 and len(contents) == 18 and content_truth.index.is_unique,
              'HOA1 fixed 36 pooling cells and 18 content clusters')
    content_index = {name: j for j, name in enumerate(contents)}
    cube = np.zeros((len(ARMS), len(cells), len(contents), 6, 6), dtype=np.int64)
    metrics, business = [], []
    for (arm, ex, q, mask), part in scored.groupby(['arm', *groups], observed=True, sort=True):
        c.guard()
        c.require(len(part) == 240 and part.scope_id.nunique() == 10
                  and part.true_class.value_counts().reindex(range(6)).eq(40).all()
                  and part.is_historical_direction.nunique() == 1,
                  'HOA1 ten roles and full six-class competition per cell')
        ai, ci = ARMS.index(arm), cell_index[ex, q, mask]
        scores, confusion, f1 = prior._cell(part, masks[mask])
        record = dict(arm=arm, excluded_deployment=ex, query_deployment=q, mask=mask,
                      historical=bool(part.is_historical_direction.iloc[0]))
        metrics.append(dict(record, **scores))
        for y, sub in part.groupby('true_class', observed=True):
            business.append(dict(record, true_class=int(y), business=prior.LABELS[y],
                                 subset='U' if y in masks[mask] else 'C', F1=float(f1[y]),
                                 CE=float(sub.CE.mean()), Brier=float(sub.Brier.mean()),
                                 correct=int(sub.correct.sum()), events=len(sub)))
        code = part.content_id.map(content_index).to_numpy() * 36
        code += part.true_class.to_numpy()*6 + part.prediction.to_numpy()
        cube[ai, ci] = np.bincount(code, minlength=len(contents)*36).reshape(len(contents), 6, 6)
        c.require(np.array_equal(cube[ai, ci].sum(0), confusion), 'HOA1 exact content confusion reconstruction')
    cell_metrics = pd.DataFrame(metrics)
    c.require(len(cell_metrics) == len(ARMS)*36 and int(cell_metrics.historical.sum()) == len(ARMS)*12,
              'HOA1 historical and rotated pooling coverage')
    columns = list(prior.METRICS)
    overall = cell_metrics.groupby('arm', observed=True)[columns].mean()
    dep = cell_metrics.groupby(['arm', 'query_deployment'], observed=True)[columns].mean().reset_index()
    direction = cell_metrics.groupby(['arm', *groups[:2]], observed=True)[columns].mean().reset_index()
    by_mask = cell_metrics.groupby(['arm', 'mask'], observed=True)[columns].mean().reset_index()
    historical = cell_metrics[cell_metrics.historical].groupby('arm', observed=True)[columns].mean()
    rotated = cell_metrics[~cell_metrics.historical].groupby('arm', observed=True)[columns].mean()
    c.require(np.max(np.abs(overall.to_numpy() - (historical/3 + 2*rotated/3).to_numpy())) < 1e-12,
              'HOA1 same equal 36-cell aggregation in both decompositions')
    overall['worst_deployment_F1_U'] = dep.groupby('arm', observed=True).F1_U.min()
    overall['worst_direction_F1_U'] = direction.groupby('arm', observed=True).F1_U.min()
    boot = prior.bootstrap(cube, content_truth.true_class.to_numpy(), [masks[m] for _, _, m in cells],
                           guard=c.guard, draws=draws)
    c.require(np.max(np.abs(overall.loc[list(ARMS), 'F1_U'].to_numpy() - boot['point'])) < 1e-12,
              'HOA1 ordinary scoring equals registered bootstrap point')
    contrasts, costs, delta_draws = _contrast_tables(overall, dep, boot)
    by_business = pd.DataFrame(business)
    confusion = pd.DataFrame([
        dict(arm=arm, excluded_deployment=ex, query_deployment=q, mask=mask,
             true_class=y, prediction=p, count=int(matrix[y, p]))
        for arm, matrices in zip(ARMS, cube.sum(2))
        for (ex, q, mask), matrix in zip(cells, matrices)
        for y in range(6) for p in range(6)
    ])
    tables = dict(overall=overall.reset_index(), deployment_metrics=dep, direction_metrics=direction,
                  mask_metrics=by_mask, cell_metrics=cell_metrics, historical=historical.reset_index(),
                  rotated=rotated.reset_index(), business_metrics=by_business,
                  overall_business=by_business.groupby(['arm', 'business', 'subset'], observed=True)[
                      ['F1', 'CE', 'Brier']].mean().reset_index(),
                  confusion_by_cell=confusion, confusion_overall=confusion.groupby(
                      ['arm', 'true_class', 'prediction'], observed=True)['count'].sum().reset_index(),
                  primary_comparisons=pd.DataFrame(contrasts), C_cost=pd.DataFrame(costs),
                  **_error_tables(scored, prior))
    summary = dict(passed=True, experiment=EXPERIMENT, matrix='source-only', roles=ROLE_COUNT,
                   historical_roles=120, rotated_roles=240, arms=list(ARMS), primary_cells=36,
                   logical_endpoints=ROLE_COUNT*len(ARMS), prediction_rows=len(scored),
                   events_per_arm=ROLE_COUNT*VISITS, independent_contents=len(contents),
                   distinct_physical_visits=288, performance=tables['overall'].to_dict('records'),
                   deployment_performance=dep.to_dict('records'), direction_performance=direction.to_dict('records'),
                   historical_performance=tables['historical'].to_dict('records'),
                   rotated_performance=tables['rotated'].to_dict('records'),
                   primary_comparisons=contrasts, C_cost=costs,
                   error_flips=tables['error_flips'].to_dict('records'), bootstrap=boot['acceptance'],
                   estimand='six-class confusion within each ten-role direction-mask cell; equal 36 cells',
                   actual_H_evaluated=False)
    arrays = dict(confusion_content_cube=cube, content_ids=np.asarray(contents), cell_keys=np.asarray(cells),
                  arms=np.asarray(ARMS), shared_content_multiplicities=boot['multiplicities'],
                  bootstrap_F1_U=boot['samples'], contrast_draws=delta_draws,
                  contrast_names=np.asarray([r['comparison'] for r in contrasts]))
    return summary, tables, arrays


def statistics(attempt, inventory, result):
    """Only read the current attempt's sealed scored product."""
    import numpy as np
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    started = time.perf_counter()
    scored, seal = result['scored'], result['scored_complete']
    evaluation = attempt/'evaluation'
    c.require(registry.path(scored) == evaluation/'merged-scoring-inputs.parquet'
              and registry.path(seal) == evaluation/'scored-inputs-complete.json',
              'HOA1 scoring accepts only its same-attempt gated product')
    source = registry.read(seal, 'HOA1 score producer')
    c.require(source['passed'] and source['experiment'] == EXPERIMENT and source['score_only_truth'] is True
              and source['predictions_complete'] == result['predictions_complete'],
              'HOA1 gated score product and prediction ancestry')
    _bound(source, scored, 'HOA1 exact sealed statistics input')
    _bound(source, result['predictions_complete'], 'HOA1 score seal binds same prediction barrier')
    frame = _parquet(source, registry.path(scored), old.RAW, 'HOA1 sealed score-only projection')
    c.event(operation='HOA1_statistics_scored_projection', path=scored['path'], rows=len(frame),
            barrier=seal, original_query_package_reads=0)
    summary, tables, arrays = evaluate(frame, inventory['roles'])
    reference_errors = _check_reference_scores(summary, tables, arrays)
    summary['historical_reference_replay'] = reference_errors
    directory = attempt/'statistics'
    c.require(not c.fs(directory).exists(), 'HOA1 statistics outputs are immutable')
    c.ensure_directory(directory)
    files = []
    for name, table in tables.items():
        c.guard()
        out = directory/f'{name}.csv'
        c.atomic(out, table.to_csv(index=False, lineterminator='\n').encode('utf-8'))
        files.append(out)
    payload = BytesIO()
    np.savez_compressed(payload, **arrays)
    cube, report, complete = (directory/x for x in ('bootstrap.npz', 'summary.json', 'complete.json'))
    c.atomic(cube, payload.getvalue())
    c.immutable(report, summary)
    c.seal(complete, [*files, cube, report, registry.path(seal)], experiment=EXPERIMENT, phase='F5-statistics',
           roles=ROLE_COUNT, prediction_rows=summary['prediction_rows'], no_original_query_reads=True)
    c.verify_receipt(complete)
    return dict(summary=c.descriptor(report), complete=c.descriptor(complete), seconds=time.perf_counter()-started)


def _check_reference_scores(summary, tables, arrays):
    import numpy as np

    old = registry.OLD
    origin = c.auth_json(old/'complete.json', registry.preparation.inventory.FULL_SHA,
                         'HOA1 prior completed statistics ancestry')
    seal = registry.read(registry.member(origin, old/'statistics/complete.json'),
                         'HOA1 historical statistics seal after label release')
    c.require(seal['passed'] and seal['experiment'] == 'PCST1' and seal['phase'] == 'P4-statistics',
              'HOA1 matching historical source statistics')
    historical = registry.read(registry.member(seal, old/'statistics/summary.json'),
                               'HOA1 original reference performance for numerical replay')
    c.require(historical['bootstrap']['seed'] == summary['bootstrap']['seed']
              and historical['bootstrap']['draws'] == summary['bootstrap']['draws'],
              'HOA1 identical bootstrap schedule')
    point_errors = {}
    for source, current in (('performance', 'overall'), ('deployment_performance', 'deployment_metrics'),
                            ('historical_performance', 'historical'), ('rotated_performance', 'rotated')):
        expected = {(row['arm'], row.get('query_deployment')): row
                    for row in historical[source] if row['arm'] in registry.REFERENCE_ARMS}
        checked = tables[current]
        got = {(row['arm'], row.get('query_deployment')): row for row in checked.to_dict('records')
               if row['arm'] in registry.REFERENCE_ARMS}
        c.require(set(expected) == set(got), 'HOA1 historical reference replay memberships')
        point_errors[source] = max(abs(got[key][field] - row[field])
                                   for key, row in expected.items() for field in row
                                   if isinstance(row[field], (int, float)) and field in got[key])
    payload = registry.member(seal, old/'statistics/bootstrap.npz')
    archive = c.checked(registry.path(payload), payload['sha256'], 'HOA1 historical score-derived bootstrap')
    with np.load(archive, allow_pickle=False) as cached:
        c.require(np.array_equal(cached['content_ids'], arrays['content_ids'])
                  and np.array_equal(cached['cell_keys'], arrays['cell_keys'])
                  and np.array_equal(cached['shared_content_multiplicities'], arrays['shared_content_multiplicities']),
                  'HOA1 same old and new content clusters, pooling cells and shared draws')
        cache_arms = list(cached['arms'])
        old_draws = cached['bootstrap_F1_U'][:, [cache_arms.index(arm) for arm in registry.REFERENCE_ARMS]]
        new_draws = arrays['bootstrap_F1_U'][:, :len(registry.REFERENCE_ARMS)]
        bootstrap_error = float(np.max(np.abs(old_draws-new_draws)))
    c.require(max(*point_errors.values(), bootstrap_error) < 1e-12,
              'HOA1 imported or replayed reference scores match PCST1')
    return dict(point_max_abs=point_errors, bootstrap_max_abs=bootstrap_error)


def audit_access(events, result, role_ids):
    """Check post, truth, and scoring chronology from the current run's audit."""
    from collections import Counter

    relevant = [r for r in events if r['operation'] in (
        'HOA1_model_barrier_verified', 'HOA1_historical_logits_read', 'HOA1_source_query_post',
        'HOA1_prediction_barrier_verified', 'HOA1_source_query_labels', 'HOA1_statistics_scored_projection')]
    denied = ('actual_H_reads', 'H_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    c.require(all(all(row.get(k, 0) == 0 for k in denied) for row in events)
              and [r['sequence'] for r in events] == list(range(1, len(events)+1)),
              'HOA1 ordered audit with all prohibited capabilities closed')
    grouped = {name: [r for r in relevant if r['operation'] == name]
               for name in {r['operation'] for r in relevant}}
    model, pred, labels, score = (grouped.get(k, []) for k in (
        'HOA1_model_barrier_verified', 'HOA1_prediction_barrier_verified',
        'HOA1_source_query_labels', 'HOA1_statistics_scored_projection'))
    c.require(len(model) == len(pred) == len(labels) == len(score) == 1
              and model[0]['sequence'] < pred[0]['sequence'] < labels[0]['sequence'] < score[0]['sequence']
              and model[0]['barrier'] == result['model_complete']
              and pred[0]['barrier'] == labels[0]['barrier'] == result['predictions_complete']
              and score[0]['barrier'] == result['scored_complete']
              and labels[0]['rows'] == ROLE_COUNT*VISITS
              and score[0]['rows'] == ROLE_COUNT*VISITS*len(ARMS),
              'HOA1 one ordered sequence of immutable model, prediction, truth, and score barriers')
    counts = Counter()
    post = grouped.get('HOA1_source_query_post', [])
    for row in post:
        counts[row['role_id']] += 1
        c.require(model[0]['sequence'] < row['sequence'] < pred[0]['sequence']
                  and row['barrier'] == result['model_complete'] and row['rows'] == VISITS,
                  'HOA1 post-only read between model and prediction barriers')
    c.require(set(counts) == set(role_ids) and set(counts.values()) in ({1}, {2}),
              'HOA1 one post-only pass, with at most one complete fallback replay')
    imported = grouped.get('HOA1_historical_logits_read', [])
    c.require(len(imported) <= 1 and all(model[0]['sequence'] < row['sequence'] < pred[0]['sequence']
                                       and row['barrier'] == result['model_complete']
                                       and row['labels_read'] is False for row in imported),
              'HOA1 historical logits import also occurs before label release')
    return dict(passed=True, query_post_reads=len(post), query_label_file_reads=1,
                rows=score[0]['rows'], historical_logits_file_reads=len(imported),
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)


def run(attempt, inventory, references, models_complete, head):
    attempt = Path(attempt).absolute()
    result = infer(attempt, inventory, references, models_complete, head)
    return dict(evaluation=result, statistics=statistics(attempt, inventory, result))


def engineering():
    """Exercise complete synthetic pooling and permission rejection before production."""
    import sys
    from unittest.mock import patch

    import pandas as pd
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    def rejects(call):
        try:
            call()
        except RuntimeError:
            return True
        return False

    c.require(old.engineering()['passed'], 'HOA1 inherited narrow source capability controls')
    directory = c.OUT/'evaluation'
    models = dict(path=c.rel(c.OUT/'models-complete.json'), sha256='1'*64)
    prediction = dict(path=c.rel(directory/'predictions-complete.json'), sha256='2'*64)
    premature = dict(passed=True, experiment=EXPERIMENT, stage='predictions-complete', roles=360, rows=1)
    with patch.object(registry, 'read', return_value=premature), patch.object(
            sys.modules[__name__], '_parquet') as projection:
        c.require(rejects(lambda: _release_truth(directory, prediction, models, {}))
                  and not projection.called, 'HOA1 incomplete prediction seal rejects truth before its reader')
    members = pd.DataFrame(dict(scope_id='r', visit_id=[str(j) for j in range(24)]))
    good = members.assign(arm=ARMS[0], **dict.fromkeys(LOGITS, 0.))
    _validate_logits(good, members, ['r'], [ARMS[0]])
    c.require(rejects(lambda: _validate_logits(good.assign(visit_id='other'), members, ['r'], [ARMS[0]]))
              and rejects(lambda: _validate_logits(good.assign(label_id='forbidden'), members, ['r'], [ARMS[0]])),
              'HOA1 label-free roster rejects unbound visits and truth columns')
    scored = dict(path=c.rel(directory/'scored-inputs-complete.json'), sha256='3'*64)
    result = dict(model_complete=models, predictions_complete=prediction, scored_complete=scored)
    audit = [
        dict(operation='HOA1_model_barrier_verified', sequence=1, barrier=models),
        dict(operation='HOA1_source_query_post', sequence=2, barrier=models, role_id='r', rows=24),
        dict(operation='HOA1_prediction_barrier_verified', sequence=3, barrier=prediction),
        dict(operation='HOA1_source_query_labels', sequence=4, barrier=prediction, rows=8640),
        dict(operation='HOA1_statistics_scored_projection', sequence=5, barrier=scored, rows=43200),
    ]
    c.require(audit_access(audit, result, ['r'])['passed']
              and rejects(lambda: audit_access([*audit[:2], dict(audit[3], sequence=3),
                                                dict(audit[2], sequence=4), audit[4]], result, ['r'])),
              'HOA1 rejects an early source-label event despite complete final scores')
    roles, rows = [], []
    deployments = ('p0', 'p1', 'p2', 'p3')
    for outer in range(5):
        for ex in deployments:
            for query in deployments:
                if query == ex:
                    continue
                for group in range(3):
                    for inner in range(2):
                        sid = f'{outer}/{ex}/{query}/{group}/{inner}'
                        held = [f'{y}/{(outer+inner)%3}' for y in range(6)]
                        train = [f'{y}/{j}' for y in range(6) for j in range(3) if f'{y}/{j}' not in held]
                        missing = (2*group, 2*group+1)
                        roles.append(dict(id=sid, kind='source', level='source', outer=outer, inner_index=inner,
                                          excluded_deployment=ex, query_deployment=query, group=f'G{group}',
                                          missing=missing, validation_contents=held, train_contents=train,
                                          sources=[p for p in deployments if p not in (ex, query)],
                                          is_historical_direction=query == deployments[(deployments.index(ex)+1)%4]))
                        for arm in ARMS:
                            for y, content in enumerate(held):
                                for rep in range(4):
                                    chosen = y if arm == 'HOA1-P-167' or rep < 2 else (y+1)%6
                                    values = {k: (2. if j == chosen else -.5) for j, k in enumerate(LOGITS)}
                                    rows.append(dict(scope_id=sid, arm=arm, visit_id=f'{query}/{content}/{rep}',
                                                     content_id=content, label_id=old.LABELS[y], protocol=query,
                                                     is_U=y in missing, **values))
    summary, tables, arrays = evaluate(pd.DataFrame(rows), roles, draws=64, synthetic=True)
    c.require(summary['prediction_rows'] == 43200 and summary['distinct_physical_visits'] == 288
              and len(tables['C_cost']) == 10 and tables['C_cost'].passed.all()
              and all(item['supported_positive'] and abs(item['interval_coverage']-.9875) < 1e-15
                      and abs(item['delta_F1_U']-.5) < 1e-15 for item in summary['primary_comparisons'])
              and arrays['contrast_draws'].shape == (64, 4), 'HOA1 exact known-truth synthetic effects')
    return dict(passed=True, synthetic_only=True, no_query_reads=True, no_H_reads=True,
                prediction_rows=43200, roles=360, C_cost_rows=10, bootstrap=summary['bootstrap'])
