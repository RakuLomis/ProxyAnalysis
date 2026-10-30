"""PAD1 full-run H capabilities, immutable predictions and one-way scoring.

This module is deliberately separate from the pilot capabilities.  Its entry points
are ``predict()``, ``score()`` and ``run()``; neither fits a model.  H-post is
projected only after the full 2,580-endpoint seal, and H identities/labels only
after all 61,920 predictions have been sealed.  Historical files must already
be in full_contract's authenticated parent inventory.
"""
if __package__:
    from .common import *
else:
    from common import *

PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
PREDICTION_COLS = ['role_id', 'target', 'group', 'arm', 'visit_id', 'prediction',
                   *PROB_COLS, *LOGP_COLS, *SCORE_COLS]
FULL = OUT / 'full'
CONTRACT_PATH = OUT / 'manifests/full-recovery-contract.json'
OLD_NAMES = {a: a for a in ['PP', 'RR', 'S', 'L-P']}
OLD_NAMES.update({f'ID-{h}': f'PC-{h}' for h in HEAD_KINDS})
OLD_MODEL_NAMES = {'RR': 'Post-FULL-LR', 'S': 'Z167-POS-S', 'L-P': 'CC-P-V',
                   **{f'ID-{h}': f'PC-{h}' for h in HEAD_KINDS}}
ROLE_COUNT = len(PROTOCOLS) * len(MASKS) * 5
VISITS_PER_ROLE = 24
ENDPOINTS = ROLE_COUNT * len(ARMS)
TRAINED = ROLE_COUNT * len(MATERIAL_ARMS)
REUSED = ROLE_COUNT * len(OLD_ARMS)
ROWS = ENDPOINTS * VISITS_PER_ROLE
NEW_ROWS = TRAINED * VISITS_PER_ROLE
OLD_ROWS = REUSED * VISITS_PER_ROLE


def _contract():
    # No fallback to the pilot contract, which intentionally has no H authority.
    if __package__:
        from . import full_contract
    else:
        import full_contract
    cfg = full_contract.contract()
    require(cfg.get('full_authorized') is True and cfg.get('H_reads_allowed') is True,
            'PAD1 full authorization and deferred H capability required')
    require(cfg.get('H_pre_allowed') is False and cfg.get('target_U_training_allowed') is False,
            'PAD1 forbidden capabilities must remain disabled')
    require(cfg['arms'] == ARMS and len(cfg['roles']) == ROLE_COUNT and
            len({r['id'] for r in cfg['roles']}) == ROLE_COUNT, 'Full fixed role/43-arm inventory')
    require(len(ARMS) == 43 and len(NEW_ARMS) == 36 and len(OLD_ARMS) == 7
            and ENDPOINTS == 2580 and TRAINED == 2160 and REUSED == 420
            and ROWS == 61920 and NEW_ROWS == 51840 and OLD_ROWS == 10080,
            'PAD1 fixed full model and prediction counts')
    return cfg


def _source(path, cfg, purpose):
    """Resolve only an already authenticated historical contract/index entry."""
    path = Path(path); key = rel(path)
    require('H-pre' not in key and 'target-U' not in key, 'Forbidden full input')
    require(key in cfg['fixed'], 'Full input lacks historical authority: ' + key)
    return checked(path, cfg['fixed'][key], purpose)


def _barrier(kind, cfg):
    require(kind in {'models', 'predictions'}, 'Registered global barrier')
    marker = FULL / (kind + '-complete.json')
    receipt = sealed(marker)
    require(receipt.get('contract_sha256') == sha(CONTRACT_PATH), 'Full barrier contract binding')
    require(receipt.get('roles') == ROLE_COUNT and receipt.get('arms') == len(ARMS) and
            receipt.get('endpoints') == ENDPOINTS, 'Full 2,580-endpoint global barrier')
    require(bool(receipt.get('files')), 'Global barrier requires authenticated payload inventory')
    if kind == 'models':
        require(receipt.get('trained_classifiers') == TRAINED and receipt.get('reused') == REUSED,
                'Every new classifier and historical endpoint must precede H')
        require(receipt.get('diagnostic_scopes') == 480 and receipt.get('probe_scopes') == 240
                and receipt.get('new_head_fits') == 0,
                'All strict diagnostics and frozen probes must precede H')
        for name in ['diagnostics', 'probes']:
            p = FULL / (name + '-complete.json')
            require(receipt['files'].get(rel(p)) == sha(p), 'Model barrier binds ' + name)
            m = sealed(p)
            require(m.get('roles') == ROLE_COUNT, 'Complete registered roles in ' + name)
            if name == 'diagnostics':
                require(m.get('scopes') == 480 and m.get('content') == 240 and m.get('business') == 240
                        and m.get('parent_cost_rows') == 230400 and m.get('task_cost_rows') == 46080,
                        'All legal-C assignment diagnostics precede H')
            else:
                require(m.get('scopes') == 240 and m.get('probes') == 240 and m.get('new_fits') == 0,
                        'All lawful content-out frozen probes precede H')
        registry = receipt.get('endpoint_registry', [])
        expected = {(r['id'], arm) for r in cfg['roles'] for arm in ARMS}
        require(len(registry) == ENDPOINTS and {(_role_id(e), e['arm']) for e in registry} == expected,
                'Full endpoint registry coverage')
        for e in registry:
            require(receipt['files'].get(e['path']) == e['sha256'], 'Endpoint payload bound to global seal')
            side = e.get('metadata_path', e.get('metadata'))
            require(isinstance(side, str) and side in receipt['files'], 'Endpoint sidecar bound to global seal')
            if e['arm'] in OLD_ARMS:
                expected_old = cfg['reuse_endpoints'][_role_id(e)][e['arm']]
                require(e['path'] == expected_old['path'] and e['sha256'] == expected_old['sha256'],
                        'PAD1 reused endpoint exactly matches authenticated history')
            if e['arm'] in {'RR'}:
                coordinate, coordinate_side = _coordinate_paths(e)
                require(rel(coordinate) in receipt['files'] and rel(coordinate_side) in receipt['files'] and
                        cfg['fixed'].get(rel(coordinate)) == receipt['files'][rel(coordinate)] and
                        cfg['fixed'].get(rel(coordinate_side)) == receipt['files'][rel(coordinate_side)],
                        'Historical RR frozen preprocessing must join the full model barrier')
    else:
        require(receipt.get('rows') == ROWS and receipt.get('new_rows') == NEW_ROWS and
                receipt.get('historical_rows') == OLD_ROWS and
                receipt.get('H_labels_read') is False, 'All predictions precede any new H label read')
        require(receipt.get('models_complete_sha256') == sha(FULL / 'models-complete.json'),
                'Global predictions must bind the full model barrier')
        require(rel(FULL / 'predictions/visits.parquet') in receipt['files'] and
                all(rel(FULL / 'predictions' / r['id'] / 'complete.json') in receipt['files']
                    for r in cfg['roles']), 'All role partitions and combined predictions globally sealed')
    return receipt


def h_package(r, kind):
    """A field-level post/label capability; H-pre and target-U have no route."""
    require(kind in {'H-post', 'H-label'}, 'Only deferred H-post/H-label capabilities exist')
    cfg = _contract()
    registered = {v['id']: v for v in cfg['roles']}
    require(r['id'] in registered and r == registered[r['id']], 'Caller modified full H role')
    barrier_kind = 'models' if kind == 'H-post' else 'predictions'
    _barrier(barrier_kind, cfg)  # Must happen before even opening the H sidecar.
    entry = cfg.get('packages', {}).get(r['id'], {}).get(kind, {})
    path = ROOT / entry['path'] if entry else PQ2 / 'packages' / r['id'] / (kind + '.parquet')
    side = ROOT / entry['metadata_path'] if entry.get('metadata_path') else path.with_suffix('.package.json')
    meta = read(_source(side, cfg, 'full deferred H package metadata'))
    cols = ['visit_id', *(['Z167-POS_' + v for v in REPCOLS] if kind == 'H-post'
                         else ['content_id', 'label_id'])]
    require(meta['role_id'] == r['id'] and meta['kind'] == kind and meta['rows'] == 24,
            'Certified full H package role/kind/member count')
    require(set(cols) <= set(meta['columns']) and meta['sha256'] == cfg['fixed'][rel(path)],
            'Full H field projection and authoritative payload hash')
    _source(path, cfg, 'PAD1 deferred ' + kind)
    # The immutable role-specific package is itself the authorized H partition.
    # Projection precedes Arrow numeric loading; post projection contains no
    # content/business identities and no pre-side or training-U fields.
    frame = ds.dataset(fs(path)).to_table(columns=cols).to_pandas()
    require(len(frame) == 24 and frame.visit_id.is_unique, '24 distinct role H visits')
    # Pilot audit_read deliberately rejects every H file.  This separately
    # authorized capability appends only after the global barrier succeeds.
    READS.append(dict(path=rel(path), purpose='PAD1-full-' + kind + '-after-global-barrier', role_id=r['id'],
               package=kind, side='post' if kind == 'H-post' else 'metadata', columns=cols,
               rows=24, contents=sorted(r['validation_contents']), filtered_before_numeric=True,
               immutable_role_partition=True, barrier=rel(FULL / (barrier_kind + '-complete.json')),
               barrier_sha256=sha(FULL / (barrier_kind + '-complete.json')),
               sha256=meta['sha256']))
    if kind == 'H-post':
        frame = frame.rename(columns=dict(zip(cols[1:], REPCOLS)))
        require(list(frame) == ['visit_id', *REPCOLS], 'Exact post-only inference interface')
    else:
        require(set(frame.content_id) == set(r['validation_contents']) and
                not set(frame.content_id) & set(r['train_contents']), 'Certified H content membership')
        require(frame.groupby('content_id').size().eq(4).all(), 'Four H visits per content')
    return frame


def _role_id(entry):
    rid = entry.get('role_id', entry.get('rid'))
    require(isinstance(rid, str) and bool(rid) and
            ('rid' not in entry or entry['rid'] == rid), 'Unambiguous endpoint role identity')
    return rid


def _coordinate_paths(entry):
    # GBD's RR files contain only affine weights.  Their original
    # preprocessing is the GBD material bundle, exactly as in MGD _old_model;
    # it is a separately authenticated dependency, never refitted on H.
    path = ROOT / entry['coordinate_path'] if entry.get('coordinate_path') else (
           GBD / 'materials' / _role_id(entry) / 'bundle.pt')
    side = ROOT / entry['coordinate_metadata'] if entry.get('coordinate_metadata') else path.with_suffix('.json')
    return path, side


def _load_endpoint(entry, receipt, coordinate_cache=None):
    path = ROOT / entry['path']; side = ROOT / entry.get('metadata_path', entry.get('metadata'))
    checked(path, entry['sha256'], 'Globally sealed full endpoint')
    checked(side, receipt['files'][rel(side)], 'Globally sealed full endpoint sidecar')
    meta = read(side)
    rid = _role_id(entry)
    require(meta['sha256'] == entry['sha256'] and meta['role_id'] == rid and
            meta['arm'] == OLD_MODEL_NAMES.get(entry['arm'], entry['arm']),
            'Full endpoint sidecar identity')
    optimizer = meta.get('optimizer', {})
    require(optimizer.get('accepted') is True and optimizer.get('dimensions') == 167 and
            optimizer.get('max_gradient', float('inf')) <= 1e-5 and
            optimizer.get('objective_replay_error', float('inf')) < 1e-10 and
            optimizer.get('gradient_replay_error', float('inf')) < 1e-10,
            'Only accepted original-risk endpoints can predict H')
    require(np.isfinite(float(optimizer['t'])) and
            ('t' not in meta or float(meta['t']) == float(optimizer['t'])) and
            ('t' not in entry or float(entry['t']) == float(optimizer['t'])),
            'Historical/new endpoint preserves its own original t and risk')
    audit_read(path, 'PAD1-full-sealed-classifier', role_id=rid, arm=entry['arm'],
               sha256=entry['sha256'], barrier=rel(FULL / 'models-complete.json'))
    with fs(path).open('rb') as handle:
        model = torch.load(handle, map_location=device(), weights_only=True)
    if entry['arm'] in {'RR'}:
        coordinate, side = _coordinate_paths(entry); cache = {} if coordinate_cache is None else coordinate_cache
        if rel(coordinate) not in cache:
            checked(coordinate, receipt['files'][rel(coordinate)], 'Historical original frozen preprocessing')
            checked(side, receipt['files'][rel(side)], 'Historical coordinate sidecar')
            coordinate_meta = read(side)
            require(coordinate_meta['sha256'] == receipt['files'][rel(coordinate)] and
                    coordinate_meta['role_id'] == rid, 'Historical coordinate role/hash')
            with fs(coordinate).open('rb') as handle:
                original = torch.load(handle, map_location=device(), weights_only=True)
            cache[rel(coordinate)] = {k: original[k] for k in ['mu', 'scale']}
            del original
            audit_read(coordinate, 'PAD1-full-historical-frozen-preprocessing', role_id=rid,
                       sha256=receipt['files'][rel(coordinate)], used_fields=['mu', 'scale'],
                       complete_tensor_loaded=True, refitted=False, barrier=rel(FULL / 'models-complete.json'))
        for key, value in cache[rel(coordinate)].items():
            if key in model:
                require(torch.equal(model[key], value), 'Historical original preprocessing identity')
        model = dict(model, **cache[rel(coordinate)])
    return model


def prediction_frame(model, query):
    require(set(model) >= {'weight', 'bias', 'mu', 'scale'}, 'Frozen affine preprocessing required')
    require(tuple(model['weight'].shape) == (6, 167) and tuple(model['bias'].shape) == (6,) and
            tuple(model['mu'].shape) == (167,) and tuple(model['scale'].shape) == (167,),
            'Frozen six-class/167-dimensional endpoint')
    require(all(model[k].dtype == torch.float64 and model[k].is_cuda
                for k in ['weight', 'bias', 'mu', 'scale']), 'Frozen inference is CUDA64')
    require(all(bool(torch.isfinite(model[k]).all()) for k in ['weight', 'bias', 'mu', 'scale']) and
            bool((model['scale'] > 0).all()), 'Finite frozen classifier and positive scale')
    raw = tensor(query[REPCOLS])
    with torch.no_grad():
        x = (raw - model['mu']) / model['scale']
        z = x @ model['weight'].T + model['bias']; logp = z.log_softmax(1); prob = logp.exp()
    require(all(bool(torch.isfinite(v).all()) for v in [x, z, logp, prob]), 'Finite full H prediction')
    require(float((prob.sum(1) - 1).abs().max()) <= 1e-12, 'Full H probability simplex')
    frame = pd.DataFrame(prob.cpu().numpy(), columns=PROB_COLS)
    frame[LOGP_COLS] = logp.cpu().numpy(); frame[SCORE_COLS] = z.cpu().numpy()
    frame['prediction'] = z.argmax(1).cpu().numpy(); frame['visit_id'] = query.visit_id.to_numpy()
    return frame


def _old_predictions(cfg):
    entry = cfg['old_predictions']
    marker = ROOT / entry['metadata_complete']; source = ROOT / entry['path']
    receipt = read(_source(marker, cfg, 'Certified PCV1 full prediction producer'))
    require(receipt.get('passed') is True and receipt.get('roles') == ROLE_COUNT and
            receipt.get('arms', 0) >= len(OLD_ARMS) and
            receipt.get('endpoints') == ROLE_COUNT * receipt['arms'] and
            receipt.get('rows') == receipt['endpoints'] * VISITS_PER_ROLE and
            receipt.get('H_labels_read') is False, 'Completed historical prediction producer')
    require(receipt['files'].get(rel(source)) == cfg['fixed'].get(rel(source)),
            'Historical prediction payload inherited from producer file map')
    _source(source, cfg, 'Certified historical seven-arm prediction projection')
    columns = PREDICTION_COLS
    old = ds.dataset(fs(source)).to_table(columns=columns,
            filter=ds.field('arm').isin(list(OLD_NAMES.values()))).to_pandas()
    audit_read(source, 'PAD1-full-seven-old-prediction-projection', columns=columns, rows=len(old),
               arms=list(OLD_NAMES.values()), H_labels_read=False, sha256=cfg['fixed'][rel(source)],
               authority=rel(marker), authority_sha256=cfg['fixed'][rel(marker)])
    old['arm'] = old.arm.map({v: k for k, v in OLD_NAMES.items()})
    require(len(old) == OLD_ROWS and not old.duplicated(['role_id', 'arm', 'visit_id']).any(),
            'All historical endpoints have 24 saved predictions')
    require(set(old.role_id) == {r['id'] for r in cfg['roles']} and set(old.arm) == set(OLD_ARMS),
            'Historical role/arm projection coverage')
    require(old.groupby(['role_id', 'arm']).size().eq(VISITS_PER_ROLE).all()
            and np.isfinite(old[[*PROB_COLS, *LOGP_COLS, *SCORE_COLS]].to_numpy(dtype=np.float64)).all(),
            'PAD1 historical prediction complete finite 24-visit partitions')
    return old


def predict():
    guard(); cfg = _contract(); receipt = _barrier('models', cfg)
    if (FULL / 'predictions-complete.json').exists():
        return _barrier('predictions', cfg)
    registry = {(_role_id(e), e['arm']): e for e in receipt['endpoint_registry']}
    previous = _old_predictions(cfg); outputs = []; role_markers = []
    for index, r in enumerate(cfg['roles'], 1):
        guard(); directory = FULL / 'predictions' / r['id']; marker = directory / 'complete.json'
        if marker.exists():
            m = sealed(marker)
            require(m.get('role_id') == r['id'] and m.get('rows') == VISITS_PER_ROLE * len(ARMS) and
                    m.get('models_complete_sha256') == sha(FULL / 'models-complete.json') and
                    m.get('H_labels_read') is False, 'Compatible full role prediction seal')
            frame = pd.read_parquet(directory / 'visits.parquet')
        else:
            query = h_package(r, 'H-post'); parts = []; checks = []; coordinate_cache = {}
            for arm in ARMS:
                model = _load_endpoint(registry[(r['id'], arm)], receipt, coordinate_cache)
                actual = prediction_frame(model, query)
                if arm in OLD_ARMS:
                    old = previous[(previous.role_id == r['id']) & (previous.arm == arm)]
                    old = old.set_index('visit_id').loc[query.visit_id].reset_index()
                    require(len(old) == 24 and set(old.target) == {r['target']} and
                            set(old.group) == {r['group']}, 'Historical prediction role route')
                    replay_errors = {}
                    for name, cols in [('probability', PROB_COLS), ('log_probability', LOGP_COLS),
                                       ('score', SCORE_COLS)]:
                        a, b = actual[cols].to_numpy(), old[cols].to_numpy()
                        error = float(np.abs(a - b).max() / max(1., float(np.abs(b).max())))
                        require(error <= 1e-10, 'Historical classifier/preprocessing/prediction compatibility')
                        replay_errors[name] = error
                    require(np.array_equal(actual.prediction, old.prediction), 'Historical prediction argmax replay')
                    checks.append(dict(arm=arm, passed=True, rows=24, relative_error=max(replay_errors.values()),
                                       relative_errors=replay_errors,
                                       endpoint_sha256=registry[(r['id'], arm)]['sha256']))
                    actual = old.copy()  # Preserve the originally sealed predictions exactly.
                actual['role_id'], actual['target'], actual['group'], actual['arm'] = (
                    r['id'], r['target'], r['group'], arm)
                parts.append(actual[PREDICTION_COLS])
                del model
            frame = pd.concat(parts, ignore_index=True)
            p = directory / 'visits.parquet'; rp = directory / 'historical-replay.json'
            save(frame, p); write(rp, dict(passed=True, replays=checks, H_labels_read=False,
                                          old_values_preserved=True, new_optimization=False))
            seal(marker, [p, rp], rows=VISITS_PER_ROLE * len(ARMS), role_id=r['id'], arms=len(ARMS), H_labels_read=False,
                 models_complete_sha256=sha(FULL / 'models-complete.json'))
        require(list(frame) == PREDICTION_COLS and frame.groupby('arm').size().eq(24).all() and
                set(frame.arm) == set(ARMS), 'No labels in complete role prediction partition')
        outputs.append(frame); role_markers.append(marker)
        progress('full_H_post_prediction', completed=index, total=ROLE_COUNT, H_labels_read=False,
                 full_experiment_started=True,
                 H_reads=sum(v.get('package') in {'H-post', 'H-label'} for v in READS))
    frame = pd.concat(outputs, ignore_index=True)
    require(len(frame) == ROWS and frame.visit_id.nunique() == 480 and
            not frame.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Full sealed prediction matrix')
    path = FULL / 'predictions/visits.parquet'; save(frame, path)
    seal(FULL / 'predictions-complete.json', [path, *role_markers], rows=ROWS, new_rows=NEW_ROWS,
         historical_rows=OLD_ROWS, endpoints=ENDPOINTS, roles=ROLE_COUNT, arms=len(ARMS), H_labels_read=False,
         H_pre_reads=0, target_U_training_numeric_reads=0, new_optimization=False,
         contract_sha256=sha(CONTRACT_PATH), models_complete_sha256=sha(FULL / 'models-complete.json'))
    return _barrier('predictions', cfg)


def score():
    guard(); cfg = _contract(); _barrier('predictions', cfg)
    marker = FULL / 'scoring-input-complete.json'; path = FULL / 'predictions/scored-visits.parquet'
    if marker.exists():
        m = sealed(marker)
        require(m.get('rows') == ROWS and m.get('predictions_complete_sha256') ==
                sha(FULL / 'predictions-complete.json'), 'Full scoring input prediction binding')
        data = pd.read_parquet(path)
    else:
        labels = []
        for r in cfg['roles']:
            guard(); label = h_package(r, 'H-label'); label['role_id'] = r['id']; labels.append(label)
        label = pd.concat(labels, ignore_index=True)
        require(len(label) == ROLE_COUNT * VISITS_PER_ROLE and not label.duplicated(['role_id', 'visit_id']).any(),
                'One labels-only projection per role/visit')
        data = pd.read_parquet(FULL / 'predictions/visits.parquet').merge(
            label, on=['role_id', 'visit_id'], validate='many_to_one', how='left')
        require(len(data) == ROWS and data[['content_id', 'label_id']].notna().all().all(),
                'Full scoring membership without dropped predictions')
        save(data, path)
        seal(marker, [path], rows=ROWS, endpoints=ENDPOINTS, arms=len(ARMS), roles=ROLE_COUNT,
             contract_sha256=sha(CONTRACT_PATH),
             predictions_complete_sha256=sha(FULL / 'predictions-complete.json'))
    if __package__:
        from . import full_statistics
    else:
        import full_statistics
    full_statistics.save_statistics(data, cfg=cfg)
    verified = full_statistics.verify_statistics(data, cfg=cfg)
    final = FULL / 'statistics-complete.json'
    if not final.exists():
        seal(final, [FULL / 'statistics/complete.json', FULL / 'statistics/verification.json'],
             rows=ROWS, endpoints=ENDPOINTS, arms=len(ARMS), roles=ROLE_COUNT, independent_statistics_passed=True,
             bootstrap_draws=10000, bootstrap_seed=20261026, family=len(PRIMARY),
             contract_sha256=sha(CONTRACT_PATH), scoring_input_sha256=sha(marker))
    else:
        complete = sealed(final)
        require(complete.get('rows') == ROWS and complete.get('endpoints') == ENDPOINTS and
                complete.get('arms') == len(ARMS) and complete.get('roles') == ROLE_COUNT and
                complete.get('independent_statistics_passed') is True and
                complete.get('family') == len(PRIMARY) and complete.get('bootstrap_seed') == SEED and
                complete.get('bootstrap_draws') == full_statistics.DRAWS and
                complete.get('contract_sha256') == sha(CONTRACT_PATH) and
                complete.get('scoring_input_sha256') == sha(marker), 'Same immutable full statistics result')
    return dict(passed=True, rows=len(data), statistics=rel(FULL / 'statistics/complete.json'),
                independent=verified, completion=rel(final))


def run():
    """One-way full evaluation: all post predictions, their seal, then labels."""
    predictions = predict()
    result = score()
    return dict(passed=result['passed'], predictions=rel(FULL / 'predictions-complete.json'),
                prediction_rows=predictions['rows'], scoring=result)


def synthetic_test():
    """Complete in-memory barriers plus negative fixtures; no file opens."""
    import copy
    namespace = globals()
    names = ['_contract', 'sealed', 'sha', '_source']
    original = {name: namespace[name] for name in names}
    digest = 'synthetic-sha'
    roles = [dict(id='synthetic-role-' + str(i), target='synthetic', group='G0',
                  validation_contents=['held'], train_contents=['train']) for i in range(ROLE_COUNT)]
    cfg = dict(roles=roles, packages={}, fixed={}, reuse_endpoints={})
    files, registry = {}, []
    for r in roles:
        cfg['reuse_endpoints'][r['id']] = {}
        for arm in ARMS:
            path = 'synthetic/' + r['id'] + '/' + arm + '.pt'
            side = path[:-3] + '.json'
            entry = dict(role_id=r['id'], arm=arm, path=path, metadata=side, sha256=digest)
            registry.append(entry); files[path] = files[side] = digest
            if arm in OLD_ARMS:
                cfg['reuse_endpoints'][r['id']][arm] = dict(entry)
            if arm == 'RR':
                coordinate, coordinate_side = _coordinate_paths(entry)
                for p in [coordinate, coordinate_side]:
                    files[rel(p)] = cfg['fixed'][rel(p)] = digest
    for name in ['diagnostics', 'probes']:
        files[rel(FULL / (name + '-complete.json'))] = digest
    common = dict(passed=True, contract_sha256=digest, roles=ROLE_COUNT, arms=len(ARMS), endpoints=ENDPOINTS)
    models = dict(common, files=files, endpoint_registry=registry, trained_classifiers=TRAINED,
                  reused=REUSED, diagnostic_scopes=480, probe_scopes=240, new_head_fits=0)
    diagnostic = dict(passed=True, roles=ROLE_COUNT, scopes=480, content=240, business=240,
                      parent_cost_rows=230400, task_cost_rows=46080)
    probes = dict(passed=True, roles=ROLE_COUNT, scopes=240, probes=240, new_fits=0)
    pred_files = {rel(FULL / 'predictions/visits.parquet'): digest}
    pred_files.update({rel(FULL / 'predictions' / r['id'] / 'complete.json'): digest for r in roles})
    predictions = dict(common, files=pred_files, rows=ROWS, new_rows=NEW_ROWS,
                       historical_rows=OLD_ROWS, H_labels_read=False, models_complete_sha256=digest)
    fixtures = {'models-complete.json': models, 'diagnostics-complete.json': diagnostic,
                'probes-complete.json': probes, 'predictions-complete.json': predictions}
    source_attempts, cases = [], []
    def forbidden_source(*args, **kwargs):
        source_attempts.append(True)
        raise AssertionError('Synthetic rejected capability reached a source')
    def reject(name, kind, changed):
        namespace['sealed'] = lambda path: changed[Path(path).name]
        try:
            h_package(roles[0], kind)
        except RuntimeError:
            cases.append(name)
        else:
            raise AssertionError('Incomplete PAD1 barrier was accepted: ' + name)
    try:
        namespace['_contract'] = lambda: cfg
        namespace['sha'] = lambda path: digest
        namespace['_source'] = forbidden_source
        namespace['sealed'] = lambda path: fixtures[Path(path).name]
        _barrier('models', cfg); _barrier('predictions', cfg)
        reject('deny-H-pre', 'H-pre', fixtures)
        reject('deny-target-U', 'target-U-post', fixtures)
        for field, value, name in [('trained_classifiers', TRAINED - 1, 'new-model-count'),
                ('reused', REUSED - 1, 'old-model-count'), ('contract_sha256', 'wrong', 'contract-binding'),
                ('diagnostic_scopes', 479, 'diagnostic-count'), ('probe_scopes', 239, 'probe-count'),
                ('new_head_fits', 1, 'new-head-fitting')]:
            changed = copy.deepcopy(fixtures); changed['models-complete.json'][field] = value
            reject('deny-' + name, 'H-post', changed)
        changed = copy.deepcopy(fixtures); changed['models-complete.json']['endpoint_registry'].pop()
        reject('deny-missing-endpoint', 'H-post', changed)
        changed = copy.deepcopy(fixtures)
        changed['models-complete.json']['files'].pop(rel(FULL / 'diagnostics-complete.json'))
        reject('deny-unbound-diagnostics', 'H-post', changed)
        changed = copy.deepcopy(fixtures); changed['diagnostics-complete.json']['parent_cost_rows'] -= 1
        reject('deny-incomplete-costs', 'H-post', changed)
        changed = copy.deepcopy(fixtures); changed['probes-complete.json']['new_fits'] = 1
        reject('deny-unregistered-new-probe', 'H-post', changed)
        changed = copy.deepcopy(fixtures)
        rr = next(e for e in registry if e['arm'] == 'RR'); coordinate, _ = _coordinate_paths(rr)
        changed['models-complete.json']['files'].pop(rel(coordinate))
        reject('deny-unbound-RR-preprocessing', 'H-post', changed)
        for field, value, name in [('rows', ROWS - 24, 'all-prediction-count'),
                ('new_rows', NEW_ROWS - 24, 'new-prediction-count'),
                ('historical_rows', OLD_ROWS - 24, 'old-prediction-count'),
                ('H_labels_read', True, 'labels-before-seal'),
                ('models_complete_sha256', 'wrong', 'prediction-model-binding')]:
            changed = copy.deepcopy(fixtures); changed['predictions-complete.json'][field] = value
            reject('deny-' + name, 'H-label', changed)
        require(not source_attempts, 'PAD1 barrier tests must never open a source')
    finally:
        namespace.update(original)
    return dict(passed=True, synthetic_only=True, complete_model_barrier=True,
        complete_prediction_barrier=True, endpoints=ENDPOINTS, rows=ROWS,
        denied_cases=cases, source_opens=0, H_reads=0, target_U_training_numeric_reads=0, new_training=0)


def synthetic_prediction_test():
    """CUDA64 affine/softmax/schema check on invented post-only inputs."""
    model = dict(weight=tensor(np.sin(np.arange(6 * 167).reshape(6, 167) / 100.)),
        bias=tensor(np.linspace(-.2, .3, 6)), mu=tensor(np.linspace(0., 1., 167)),
        scale=tensor(np.linspace(.5, 2., 167)))
    query = pd.DataFrame(np.arange(24 * 167, dtype=np.float64).reshape(24, 167) / 10000,
                         columns=REPCOLS)
    query.insert(0, 'visit_id', ['invented-' + str(i) for i in range(24)])
    frame = prediction_frame(model, query)
    require(len(frame) == 24 and frame.visit_id.tolist() == query.visit_id.tolist()
            and set(frame.prediction) <= set(range(6)), 'PAD1 synthetic post-only prediction schema')
    require(len(ARMS) * len(frame) == 1032 and 60 * len(ARMS) * len(frame) == 61920,
            'PAD1 synthetic 43-rule/60-role prediction counts')
    return dict(passed=True, CUDA=True, dtype='float64', invented_rows=24,
        full_role_rows=1032, full_rows=61920, H_reads=0, new_training=0)
