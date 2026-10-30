"""In-memory PCV1 full-run tests; no historical, H, or training inputs.

The runner owns execution and budget accounting.  Importing this module does
not run a test.  ``run(cuda=True)`` additionally checks the synthetic bootstrap
on the configured CUDA64 runtime.
"""
if __package__:
    from .common import *
    from . import full_evaluate as evaluation, full_statistics as statistics
else:
    from common import *
    import full_evaluate as evaluation
    import full_statistics as statistics


def _barriers():
    """Complete fixtures and individual gate failures, all without file I/O."""
    namespace = evaluation.__dict__
    original = {k: namespace[k] for k in ['_contract', 'sealed', 'sha', '_source']}
    digest = 'synthetic-sha256'
    roles = [dict(id='synthetic-role-' + str(i), target=PROTOCOLS[i % len(PROTOCOLS)],
                  group=list(MASKS)[i % len(MASKS)], validation_contents=['held'],
                  train_contents=['train']) for i in range(evaluation.ROLE_COUNT)]
    files, fixed, registry = {}, {}, []
    for role in roles:
        for arm in ARMS:
            directory = evaluation.FULL / 'synthetic-test' / role['id']
            entry = dict(role_id=role['id'], arm=arm, path=rel(directory / (arm + '.pt')),
                         metadata=rel(directory / (arm + '.json')), sha256=digest)
            files[entry['path']] = files[entry['metadata']] = digest
            if arm == 'RR':
                entry['coordinate_path'] = rel(directory / 'coordinates.pt')
                entry['coordinate_metadata'] = rel(directory / 'coordinates.json')
                for key in ['coordinate_path', 'coordinate_metadata']:
                    files[entry[key]] = fixed[entry[key]] = digest
            registry.append(entry)
    diagnostic_path = evaluation.FULL / 'diagnostics-complete.json'
    head_path = evaluation.FULL / 'frozen-heads-complete.json'
    files[rel(diagnostic_path)] = files[rel(head_path)] = digest
    diagnostic = dict(passed=True, roles=evaluation.ROLE_COUNT, scopes=evaluation.ROLE_COUNT * 8,
                      content=evaluation.ROLE_COUNT * 4, business=evaluation.ROLE_COUNT * 4, heads=5)
    heads = dict(passed=True, roles=evaluation.ROLE_COUNT, scopes=evaluation.ROLE_COUNT * 9,
                 frozen_heads_replayed=evaluation.ROLE_COUNT * 9 * 5, new_head_fits=0)
    model = dict(passed=True, contract_sha256=digest, roles=evaluation.ROLE_COUNT, arms=len(ARMS),
                 endpoints=evaluation.ENDPOINTS, trained_classifiers=evaluation.TRAINED,
                 reused=evaluation.REUSED, diagnostic_scopes=evaluation.ROLE_COUNT * 8,
                 frozen_heads_replayed=evaluation.ROLE_COUNT * 9 * 5, endpoint_registry=registry,
                 files=files)
    prediction = dict(passed=True, contract_sha256=digest, roles=evaluation.ROLE_COUNT,
                      arms=len(ARMS), endpoints=evaluation.ENDPOINTS, rows=evaluation.ROWS,
                      new_rows=evaluation.NEW_ROWS, historical_rows=evaluation.OLD_ROWS,
                      H_labels_read=False, models_complete_sha256=digest, files={'synthetic': digest})
    prediction['files'] = {rel(evaluation.FULL / 'predictions/visits.parquet'): digest,
                           **{rel(evaluation.FULL / 'predictions' / r['id'] / 'complete.json'): digest for r in roles}}
    cfg = dict(roles=roles, packages={}, fixed=fixed)
    receipts = {'models-complete.json': model, 'predictions-complete.json': prediction,
                diagnostic_path.name: diagnostic, head_path.name: heads}
    source_attempts, cases = [], []

    def no_source(*args, **kwargs):
        source_attempts.append(True)
        raise AssertionError('Synthetic barrier reached an actual source')

    def denied(name, kind, *, model_change=None, prediction_change=None,
               diagnostics_change=None, heads_change=None):
        current = dict(receipts)
        if model_change is not None:
            current['models-complete.json'] = dict(model, **model_change)
        if prediction_change is not None:
            current['predictions-complete.json'] = dict(prediction, **prediction_change)
        if diagnostics_change is not None:
            current[diagnostic_path.name] = dict(diagnostic, **diagnostics_change)
        if heads_change is not None:
            current[head_path.name] = dict(heads, **heads_change)
        namespace['sealed'] = lambda path: current[Path(path).name]
        try:
            evaluation.h_package(roles[0], kind)
        except RuntimeError:
            cases.append(name)
        else:
            raise AssertionError('Synthetic incomplete gate was accepted: ' + name)

    try:
        namespace['_contract'] = lambda: cfg
        namespace['sha'] = lambda path: digest
        namespace['_source'] = no_source
        namespace['sealed'] = lambda path: receipts[Path(path).name]
        require(evaluation._barrier('models', cfg) is model, 'Complete synthetic model gate')
        require(evaluation._barrier('predictions', cfg) is prediction, 'Complete synthetic prediction gate')
        denied('H-pre-unavailable', 'H-pre')
        denied('target-U-unavailable', 'target-U-post')
        denied('partial-trained-classifiers', 'H-post', model_change={'trained_classifiers': evaluation.TRAINED - 1})
        denied('partial-historical-endpoints', 'H-post', model_change={'reused': evaluation.REUSED - 1})
        denied('partial-endpoint-registry', 'H-post', model_change={'endpoint_registry': registry[:-1]})
        denied('missing-diagnostic-count', 'H-post', model_change={'diagnostic_scopes': 0})
        denied('partial-diagnostic-scopes', 'H-post', diagnostics_change={'scopes': evaluation.ROLE_COUNT * 8 - 1})
        denied('partial-diagnostic-business', 'H-post', diagnostics_change={'business': 0})
        denied('partial-frozen-head-replay', 'H-post', heads_change={'frozen_heads_replayed': 0})
        denied('new-head-fit-unavailable', 'H-post', heads_change={'new_head_fits': 1})
        unbound = dict(files); del unbound[registry[0]['path']]
        denied('unbound-classifier', 'H-post', model_change={'files': unbound})
        unbound = dict(files); del unbound[rel(head_path)]
        denied('unbound-frozen-head-marker', 'H-post', model_change={'files': unbound})
        unbound = dict(files); del unbound[registry[len(MATERIAL_ARMS)]['coordinate_path']]
        denied('unbound-historical-coordinates', 'H-post', model_change={'files': unbound})
        denied('contract-binding-mismatch', 'H-post', model_change={'contract_sha256': 'wrong'})
        denied('partial-new-predictions', 'H-label', prediction_change={'new_rows': evaluation.NEW_ROWS - 1})
        denied('partial-all-predictions', 'H-label', prediction_change={'rows': evaluation.ROWS - 1})
        denied('partial-old-predictions', 'H-label', prediction_change={'historical_rows': evaluation.OLD_ROWS - 1})
        denied('prior-H-label-read', 'H-label', prediction_change={'H_labels_read': True})
        denied('prediction-model-binding-mismatch', 'H-label', prediction_change={'models_complete_sha256': 'wrong'})
        require(not source_attempts, 'Every denied gate fails before any source is opened')
    finally:
        namespace.update(original)
    return dict(passed=True, denied_cases=cases, complete_barriers=2, source_opens=0)


def _synthetic_scored():
    """Construct all roles/arms using generated scores and invented identities."""
    rng = np.random.default_rng(SEED + 101)
    contents = ['synthetic-content-' + str(y) + '-' + str(fold)
                for y in range(len(LABELS)) for fold in range(5)]
    rows, roles = [], []
    for target in PROTOCOLS:
        for group in MASKS:
            for fold in range(5):
                held = [contents[y * 5 + fold] for y in range(len(LABELS))]
                rid = '|'.join([target, group, str(fold)])
                roles.append(dict(id=rid, target=target, group=group,
                                  validation_contents=held, train_contents=[c for c in contents if c not in held]))
                for arm in ARMS:
                    for y, content in enumerate(held):
                        for repeat in range(4):
                            scores = rng.normal(size=len(LABELS)); scores[y] += .3
                            shifted = scores - scores.max()
                            logp = shifted - np.log(np.exp(shifted).sum())
                            row = dict(role_id=rid, target=target, group=group, arm=arm,
                                       visit_id='|'.join([target, content, str(repeat)]),
                                       content_id=content, label_id=LABELS[y], prediction=int(scores.argmax()))
                            row.update(zip(statistics.PROB_COLS, np.exp(logp)))
                            row.update(zip(statistics.LOGP_COLS, logp)); row.update(zip(statistics.SCORE_COLS, scores))
                            rows.append(row)
    cfg = dict(roles=roles, arms=list(ARMS), primary_family=PRIMARY,
               bootstrap_seed=SEED, bootstrap_draws=statistics.DRAWS)
    return pd.DataFrame(rows), cfg


def _full_math(cuda=False):
    data, cfg = _synthetic_scored()
    draws = 19
    actual = statistics.build_statistics(data, cfg, draws=draws, cuda=False)
    replay = statistics._independent(data, draws=draws)
    errors = {}
    for key in ['summary', 'classes', 'crossings']:
        a, b = actual[key], replay[key]
        numerical = b.select_dtypes(include='number').columns.tolist()
        identity = [c for c in b if c not in numerical]
        require(a[identity].equals(b[identity]), 'Synthetic independent table identity: ' + key)
        errors[key] = statistics._close(a[numerical], b[numerical], 'synthetic ' + key)
    require(np.array_equal(actual['multiplicities'], replay['multiplicities']), 'Synthetic independent shared draws')
    errors['bootstrap'] = statistics._close(actual['bootstrap'], replay['bootstrap'], 'synthetic independent bootstrap')
    if cuda:
        errors['cuda64'] = statistics._close(statistics.bootstrap_cuda(replay['cube'], replay['multiplicities'], chunk=5),
                                             replay['bootstrap'], 'synthetic CUDA64 bootstrap')
    require(actual['primary']['family'] == len(PRIMARY) and actual['primary']['seed'] == SEED and
            actual['primary']['coverage'] == 1 - .05 / len(PRIMARY), 'Synthetic nine-test interval policy')
    point = actual['pooled'].set_index('arm').loc[ARMS, 'F1_U'].to_numpy()
    for saved, (candidate, reference) in zip(actual['primary']['comparisons'], PRIMARY):
        ai, bi = ARMS.index(candidate), ARMS.index(reference)
        low, high = np.quantile(replay['bootstrap'][:, ai] - replay['bootstrap'][:, bi],
                                [statistics.TAIL, 1 - statistics.TAIL])
        errors[saved['name']] = statistics._close(
            [saved['delta_F1_U'], saved['CI_low'], saved['CI_high']], [point[ai] - point[bi], low, high],
            'synthetic registered interval')
    baseline = actual['summary'][actual['summary'].arm == 'S'].set_index(['target', 'group'])
    for cost in actual['costs']:
        selected = actual['summary'][actual['summary'].arm == cost['arm']].set_index(['target', 'group'])
        delta = baseline.F1_C - selected.F1_C; deployments = delta.groupby('target').mean().to_dict()
        require(cost['passed'] == bool(delta.mean() <= .01 and max(deployments.values()) <= .02),
                'Synthetic fixed C practice screen')
    require(len(actual['flips']) == statistics.ROLE_COUNT * statistics.VISITS_PER_ROLE * len(statistics.error_pairs()),
            'Synthetic complete pairwise error matrix')
    return dict(passed=True, rows=len(data), logical_endpoints=statistics.ENDPOINTS,
                arms=len(ARMS), primary_family=len(PRIMARY), draws=draws, seed=SEED,
                cuda64_checked=bool(cuda), maximum_replay_error=max(errors.values()), errors=errors)


def run(cuda=False):
    result = dict(passed=True, synthetic_only=True, barriers=_barriers(),
                  mathematical_replay=statistics.synthetic_test(), full_matrix=_full_math(cuda=cuda),
                  H_reads=0, new_training=0, historical_tensor_loads=0)
    require(evaluation.TRAINED == 540 and evaluation.REUSED == 180 and evaluation.ENDPOINTS == 720 and
            evaluation.NEW_ROWS == 12960 and evaluation.OLD_ROWS == 4320 and evaluation.ROWS == 17280,
            'Full registered accounting is nine new and three historical arms')
    return result
