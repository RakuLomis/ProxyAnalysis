"""Full HOA1 T and registered S panels on the frozen PCST1 split inventory."""
from collections import defaultdict
import hashlib
import inspect
import time

from eval.paired_conditional_spectral_transport_pcst1 import common as c


def _path(desc):
    return c.ROOT / c.canonical(desc['path'])


def _read(desc, purpose):
    return c.auth_json(_path(desc), desc['sha256'], purpose)


def _member(receipt, desc):
    return receipt['files'].get(c.canonical(desc['path'])) == desc['sha256']


def _score_adapter(state, upstream):
    # Reuse the original metric operations and aggregation order. Only the
    # terminal roster assertion was hard-coded to two paths and three arms.
    file = c.CODE/'upstream.py'
    frozen = [sha for name, sha in state['ancestry']['source_files'].items() if name.endswith('/upstream.py')]
    c.require(len(frozen) == 1 and hashlib.sha256(c.fs(file).read_bytes()).hexdigest() == frozen[0],
              'HOA1 upstream scorer must use the authenticated PCST1 source')
    source = inspect.getsource(upstream._score)
    original = "c.require(len(rows) == 18, 'three held contents x two paths x three methods')"
    replacement = "c.require(len(rows) == 3*sum(len(arms) for arms in clouds.values()), 'HOA1 upstream roster')"
    c.require(source.count(original) == 1, 'HOA1 only change the old row-count assertion')
    namespace = dict(vars(upstream))
    exec(compile(source.replace(original, replacement), str(file), 'exec'), namespace)
    return namespace['_score']


def _roster(state, scope_ids, S_scope_ids):
    by_id = {row['scope_id']: row for row in state['scopes']}
    ids = tuple(by_id) if scope_ids is None else tuple(scope_ids)
    source_ids = set(S_scope_ids)
    c.require(ids and len(ids) == len(set(ids)) and set(ids) <= set(by_id)
              and source_ids <= set(by_id) - set(state['pilot_scope_ids']), 'HOA1 registered T/S scope ids')
    return [by_id[sid] for sid in ids], source_ids


def _refs(fits):
    by_key = defaultdict(dict)
    for entry in fits:
        key, arm = entry['key'], entry['arm']
        c.require(arm in ('P', 'Perm') and arm not in by_key[key], 'HOA1 one reusable fit per C9 key and arm')
        by_key[key][arm] = entry
    c.require(all(set(pair) == {'P', 'Perm'} for pair in by_key.values()), 'HOA1 complete reusable C9 pairs')
    return by_key


def _reuse_pair(entries, scope, key, transport):
    import torch

    models, seals = {}, []
    for arm in ('P', 'Perm'):
        entry = entries[arm]
        complete = entry['complete']
        seal = _read(complete, 'HOA1 reuse certified C9 fit')
        model = entry['model']
        record_path = _path(model).with_suffix('.json')
        record = c.bound(seal, record_path, 'HOA1 exact C9 fit scope')
        c.require(seal['passed'] and seal['new_fit'] and seal['exact_state_readback']
                  and seal['key'] == entry['key'] == key and seal['arm'] == entry['arm'] == arm
                  and entry['scope'] == record['scope'] == scope and record['model'] == model
                  and _member(seal, model), 'HOA1 identical scope, binding and state')
        state = torch.load(c.checked(_path(model), model['sha256'], 'HOA1 certified C9 state'),
                           map_location='cuda:0', weights_only=True)
        models[arm] = transport.restore(state)
        seals.append(complete)
        c.event(operation='HOA1_C9_state_reused', key=key, arm=arm, model=model, receipt=complete)
    pair_path = _path(seals[0]).with_name('complete.json')
    pair = c.verify_receipt(pair_path)
    c.require(pair['key'] == key and pair['scope'] == scope and pair['fit_count'] == 2
              and all(_member(pair, item) for item in seals), 'HOA1 paired fit receipt')
    return models, c.descriptor(pair_path)


def _new_clouds(models, grouped, seed, runtime, upstream, transport):
    import torch

    codec = runtime.modules['codec']
    clouds = {}
    for arm, model in models.items():
        c.guard()
        latent, states = transport.sample(model, grouped.encoded, grouped.context, grouped.parent, upstream.M, seed)
        atoms, audit = codec.decode(latent.reshape(-1, transport.DIM))
        atoms = atoms.reshape_as(latent)
        occupancy = torch.bincount(states.reshape(-1), minlength=3).to(torch.float64) / states.numel()
        clouds['PCST2-'+arm] = upstream.Cloud(latent, atoms, upstream._access(atoms, grouped, runtime),
                                             dict(audit, state_mass=occupancy.tolist()))
    return clouds


def _identities(clouds):
    return {path: {arm: value.identity() for arm, value in arms.items()} for path, arms in clouds.items()}


def _verify_scores(new, archived, paths):
    from .assessment import ARMS, ATOL, RTOL, FROZEN_ARMS

    def key(row):
        return row['path'], row['arm'], row['content']

    expected = {key(row): row for row in archived if row['path'] in paths}
    replay = {key(row): row for row in new if row['arm'] in FROZEN_ARMS}
    c.require(len(new) == 3*len(ARMS)*len(paths) and set(expected) == set(replay)
              and len(replay) == 3*len(FROZEN_ARMS)*len(paths), 'HOA1 exact archived T/S score roster')
    largest = 0.
    for k, ref in expected.items():
        row = replay[k]
        c.require(set(row['metrics']) == set(ref['metrics']) and
                  {k: v for k, v in row.items() if k != 'metrics'} ==
                  {k: v for k, v in ref.items() if k != 'metrics'}, 'HOA1 same T/S content and metadata')
        for field, value in row['metrics'].items():
            old = ref['metrics'][field]
            if value is None or old is None:
                c.require(value is old, 'HOA1 same eligibility for archived score')
            else:
                error = abs(value-old)
                c.require(error <= ATOL + RTOL*abs(old), f'HOA1 frozen {k[:2]} {field} mismatch')
                largest = max(largest, error)
    return largest


def _reuse_T(entry, scope, pilot_seal):
    mark = entry['complete']
    receipt = _read(mark, 'HOA1 reused pilot split')
    c.require(_member(pilot_seal, mark) and receipt['passed_replay'] and receipt['scored_after_forecast']
              and receipt['scope_id'] == entry['scope_id'] == scope['scope_id']
              and _member(receipt, entry['scores']), 'HOA1 same frozen pilot T receipt')
    scores = _read(entry['scores'], 'HOA1 reuse sealed T metrics without opening numerical inputs')
    c.require(scores['scope_id'] == scope['scope_id'] and len(scores['rows']) == 15
              and len(scores['old_score_replay']) == 9, 'HOA1 complete reusable pilot T scores')
    return scores


def _fit_or_restore(key, train_scope, pre, post, codec, refs, cache, home, transport):
    from .pilot import fit_pair

    fits, reused = [], False
    if key not in cache:
        if key in refs:
            models, pair = _reuse_pair(refs[key], train_scope, key, transport)
            reused = True
        else:
            models, fits, pair = fit_pair(home/'generators'/key, key, train_scope, pre, post, codec)
        cache[key] = models, pair
    models, pair = cache[key]
    return models, pair, fits, reused


def _split(scope, reader, runtime, historical, refs, cache, output, use_s, scorer, identity):
    import torch

    from eval.paired_conditional_spectral_transport_pcst1 import pilot, post_features as pf, transport, upstream
    from eval.pcst_connection_crps_audit import replay
    from eval.pseudo_target_rotation_ptv1.training_reader import token
    from . import assessment

    start = time.perf_counter()
    role, split, old, old_T = replay._scope_inputs(scope)
    sid, key = scope['scope_id'], old['generator_cache_key']
    home = output/'scopes'/sid
    c.ensure_directory(home.parent)
    c.fs(home).mkdir(exist_ok=False)
    codec = runtime.modules['codec']
    train_pre, train_post = reader.target_atomic(role, contents=split['train'])
    pre, post_encoded = pf.paired(train_pre, train_post, codec)
    post = pf.grouped(train_post, codec)
    train_scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
    c.require(len(pre.keys) == 36 and pre.keys == post.keys and torch.equal(pre.parent, post.parent)
              and torch.equal(post_encoded, post.encoded)
              and replay._training_key(train_scope, pre, post_encoded) == key, 'HOA1 exact old C9 inputs')
    read_done = time.perf_counter()
    new_models, new_pair, fits, reused_fit = _fit_or_restore(key, train_scope, pre, post, codec, refs, cache,
                                                           output, transport)
    fit_done = time.perf_counter()
    old_models, _ = historical._restore(key, train_scope)
    coords = old_models['P'].coordinates
    raw_scale, access_scale = upstream._post_scales(train_post, runtime, coords)
    c.require(pilot._tensor_hash(coords.mean, coords.scale, raw_scale, access_scale) == old['train_scales_sha256']
              and all(torch.equal(m.coordinates.mean, coords.mean) and torch.equal(m.coordinates.scale, coords.scale)
                      for m in new_models.values()), 'HOA1 common authenticated C9 scales')
    prepared, _ = historical._pool(train_pre, train_post, split, old['K00_pool_sha256'])
    frames = {'T': reader.target_pre(role, split['held'])}
    groups = {'T': pf.grouped(frames['T'], codec)}
    c.require(len(groups['T'].keys) == 12 and len(frames['T']) == old['held_pre_source']['rows']
              and set(frames['T'].content_token) == {token(x) for x in split['held']}, 'HOA1 exact C3 pre')
    seedkey = old['seed_key']
    if use_s:
        source = reader.source_atomic(role)
        frames['S'] = source[source.content_id.isin(split['held'])].reset_index(drop=True)
        c.require(frames['S'].local_visit.nunique() == 24 and set(frames['S'].content_id) == set(split['held']),
                  'HOA1 S forecast uses exactly held C3 from the authorized two source deployments')
        frozen, groups, seedkey = upstream._clouds(role, split, prepared, old_models, frames, runtime)
    else:
        frozen = {'T': replay._forecast(role, split, prepared, old_models, frames['T'], groups['T'], runtime, seedkey)}
    c.require(seedkey == old['seed_key'] and {p: list(g.keys) for p, g in groups.items()} ==
              {p: old['members'][p] for p in groups}, 'HOA1 authenticated original T/S forecast members and seed')
    references = _identities(frozen)
    c.require(references == {p: old['forecasts'][p] for p in frames}, 'HOA1 exact old M64 forecast fingerprints')
    candidates = {p: _new_clouds(new_models, g, pf._seed(seedkey, f"PCST1-full-M64-{split['scheme']}-{p}"),
                                  runtime, upstream, transport) for p, g in groups.items()}
    identities = _identities(candidates)
    candidate_file = home/'candidate-forecasts.json'
    c.immutable(candidate_file, dict(scope_id=sid, role_id=role['id'], split=split, identity=identity,
                forecasts=identities, draws=upstream.M, models=new_pair, truth_decoded=False,
                members={p: list(g.keys) for p, g in groups.items()},
                codec_audits={p: {a: x.audit for a, x in v.items()} for p, v in candidates.items()}))
    candidate_mark = home/'candidate-complete.json'
    c.seal(candidate_mark, [candidate_file, _path(new_pair)], scope_id=sid, truth_decoded=False)
    c.verify_receipt(candidate_mark)
    candidate_desc = c.descriptor(candidate_mark)
    c.event(operation='HOA1_candidates_sealed_before_truth', scope_id=sid, role_id=role['id'],
            split=split['scheme'], slot=split['slot'], paths=list(frames), receipt=candidate_desc)
    proof = dict(passed=True, exact_replay=True, truth_decoded=False, scope_id=sid, role_id=role['id'],
                 split=split, forecasts=references, original=scope['forecast_complete'],
                 candidates=candidate_desc, generator_cache_key=key)
    proof_file, before = home/'reference-forecast-proof.json', home/'reference-forecast-complete.json'
    c.immutable(proof_file, proof)
    c.seal(before, [proof_file, candidate_mark], scope_id=sid, truth_decoded=False, candidates=candidate_desc)
    barrier = c.descriptor(before)
    sealed = time.perf_counter()
    truth_frame = replay._held_post(reader, role, split, frames['T'], old, barrier, proof)
    truth = pf.grouped(truth_frame, codec)
    contents = {token(name): name for name in split['held']}
    names = dict(enumerate(contents[t] for t in sorted(contents)))
    restored = replay.ReplayResult(frames['T'], truth, groups['T'], pre, post, frozen['T'], coords,
                                   raw_scale, access_scale, old_T, names, proof, {}, barrier)
    T = assessment.compare(restored, candidates['T'], codec, scope=scope, guard=c.guard)
    same_paths = {p: frozen[p] | candidates[p] for p in frames}
    score_rows = scorer(role, split, same_paths, groups, frames, truth_frame, runtime, coords, (raw_scale, access_scale))
    original_rows = replay._json(scope['score'], 'HOA1 frozen original T/S score replay')['rows']
    max_replay_error = _verify_scores(score_rows, original_rows, set(frames))
    c.require(_identities(candidates) == identities and _identities(frozen) == references,
              'HOA1 scores use the exact sealed forecasts')
    for row in score_rows:
        row['content'] = c.digest(['RCA1-content', str(row['content'])])[:16]
    score = home/'scores.json'
    c.immutable(score, dict(T=T, matched_paths=score_rows if use_s else [], max_reference_replay_error=max_replay_error))
    end = time.perf_counter()
    phase = dict(C9_read=read_done-start, C9_fit_or_restore=fit_done-read_done,
                 forecasts_and_seal=sealed-fit_done, truth_scores_and_io=end-sealed, total=end-start)
    details, complete = home/'record.json', home/'complete.json'
    row = dict(scope_id=sid, identity=identity, role_id=role['id'], scheme=split['scheme'], slot=split['slot'],
               paths=list(frames), T_reused=False, C9_generator_key=key, C9_reused=reused_fit,
               fits=fits, candidate=candidate_desc, reference=barrier, scores=c.descriptor(score), phase_seconds=phase)
    c.immutable(details, row)
    c.seal(complete, [details, score, candidate_mark, before], scope_id=sid, identity=identity,
           forecasts_before_truth=True, paths=list(frames))
    c.verify_receipt(complete)
    reader.clear_cache()
    return dict(row, complete=c.descriptor(complete)), T, score_rows if use_s else []


def _resume_scope(home, scope, use_s, identity):
    mark = home/'scopes'/scope['scope_id']/'complete.json'
    if not c.fs(mark).is_file():
        return None
    paths = ['T', 'S'] if use_s else ['T']
    receipt = c.verify_receipt(mark)
    row = c.bound(receipt, mark.with_name('record.json'), 'HOA1 compatible full split record')
    c.require(receipt['scope_id'] == row['scope_id'] == scope['scope_id']
              and receipt['identity'] == row['identity'] == identity
              and row['paths'] == receipt['paths'] == paths and receipt['forecasts_before_truth'] is True
              and row['C9_generator_key'] == scope['generator_cache_key']
              and all(_member(receipt, row[k]) for k in ('candidate', 'reference', 'scores')),
              'HOA1 same complete full split identity and forecast barriers')
    scores = _read(row['scores'], 'HOA1 compatible full split scores')
    c.require(len(scores['T']['rows']) == 15 and len(scores['matched_paths']) == (30 if use_s else 0),
              'HOA1 complete compatible T and optional S score roster')
    return dict(row, complete=c.descriptor(mark)), scores['T'], scores['matched_paths']


def _matched_summary(rows):
    from statistics import mean

    index = defaultdict(dict)
    for row in rows:
        key = tuple(row[x] for x in ('role_id', 'target', 'scheme', 'slot', 'content', 'arm'))
        c.require(row['path'] not in index[key], 'HOA1 unique matched T/S cell')
        index[key][row['path']] = row['metrics']
    strata = defaultdict(list)
    for (_, target, scheme, _, _, arm), by_path in index.items():
        c.require(set(by_path) == {'T', 'S'}, 'HOA1 both paths on same held truth')
        c.require(all(by_path['S'][k] is None for k in ('conditional_cf_mse', 'joint_cf_mse',
                    'physical_crps_raw', 'physical_crps_std')), 'HOA1 S has no paired connection score')
        for key in (('ALL', None, arm), (scheme, None, arm), (scheme, target, arm)):
            strata[key].append(by_path)
    output = []
    for (scheme, target, arm), members in strata.items():
        metrics = tuple(members[0]['T'])
        path_means = {p: {k: mean(x[p][k] for x in members if x[p][k] is not None)
                         if any(x[p][k] is not None for x in members) else None for k in metrics}
                      for p in ('T', 'S')}
        differences = {k: [x['S'][k]-x['T'][k] for x in members if x['S'][k] is not None
                           and x['T'][k] is not None] for k in metrics}
        output.append(dict(scheme=scheme, target=target, arm=arm, matched_cells=len(members),
                           means=path_means, S_minus_T={k: mean(v) if v else None for k, v in differences.items()},
                           paired_metric_counts={k: len(v) for k, v in differences.items()}))
    return output


def run(state, reader, runtime, attempt, *, pilot_receipt, identity, pilot_fits, pilot_records,
        scope_ids=None, S_scope_ids=(), progress=None, resume_roots=()):
    """Run only requested T/S scopes, and resume compatible sealed C9 and split endpoints."""
    from eval.paired_conditional_spectral_transport_pcst1 import upstream
    from eval.pcst_connection_crps_audit import replay
    from . import assessment

    started = time.perf_counter()
    roster, source_ids = _roster(state, scope_ids, S_scope_ids)
    output = attempt/'upstream'
    c.ensure_directory(output)
    pilot_seal = _read(pilot_receipt, 'HOA1 pinned fixed12 completion')
    c.require(pilot_seal['experiment'] == 'PCST2-HOA1' and pilot_seal['phase'] == 'fixed12-pilot'
              and (pilot_seal['scopes'], pilot_seal['fits']) == (12, 16)
              and all(_member(pilot_seal, x['complete']) for x in [*pilot_fits, *pilot_records]),
              'HOA1 reusable endpoints directly bound to fixed12 pilot')
    pilot_T = {row['scope_id']: row for row in pilot_records}
    c.require(len(pilot_T) == len(pilot_records) == 12 and set(pilot_T) == set(state['pilot_scope_ids'])
              and len(pilot_fits) == 16, 'HOA1 exact reusable fixed12 roster')
    records, paired_scores, matched_rows, new_fits = [], [], [], []
    recovered, prior_fit_records = {}, []
    for scope in roster:
        sid = scope['scope_id']
        if sid in pilot_T:
            continue
        for previous in (output, *(root/'upstream' for root in resume_roots)):
            result = _resume_scope(previous, scope, sid in source_ids, identity)
            if result is not None:
                recovered[sid] = result
                prior_fit_records.extend(result[0]['fits'])
                break
    refs = _refs([*pilot_fits, *prior_fit_records])
    historical = replay.Replay(reader, runtime, state['generator_index'])
    cache = {}
    scorer = _score_adapter(state, upstream)
    for scope in roster:
        c.guard()
        sid, role, split = scope['scope_id'], scope['role'], scope['split']
        if sid in pilot_T:
            started_read = time.perf_counter()
            old = pilot_T[sid]
            T = _reuse_T(old, scope, pilot_seal)
            record = dict(scope_id=sid, identity=identity, role_id=role['id'], scheme=split['scheme'],
                          slot=split['slot'], paths=['T'], T_reused=True, C9_generator_key=scope['generator_cache_key'],
                          C9_reused=True, fits=[], complete=old['complete'], scores=old['scores'],
                          phase_seconds=dict(total=time.perf_counter()-started_read))
            matched = []
        elif sid in recovered:
            record, T, matched = recovered[sid]
        else:
            record, T, matched = _split(scope, reader, runtime, historical, refs, cache, output,
                                        sid in source_ids, scorer, identity)
            new_fits.extend(record['fits'])
        records.append(record)
        paired_scores.append(T)
        matched_rows.extend(matched)
        if progress is not None:
            progress(completed_splits=len(records), total_splits=len(roster), role_id=role['id'],
                     scheme=split['scheme'], slot=split['slot'], new_fit_count=len(new_fits))
    source_count = sum('S' in row['paths'] for row in records)
    c.require(len(records) == len(roster) and source_count == len({r['scope_id'] for r in roster} & source_ids)
              and len(matched_rows) == 30*source_count, 'HOA1 complete T and requested S panels')
    summary = output/'summary.json'
    c.immutable(summary, dict(passed=True, identity=identity, T_scopes=len(records), S_scopes=source_count,
                all_T=assessment.summarize(paired_scores),
                pilot_T=assessment.summarize([value for rec, value in zip(records, paired_scores) if rec['T_reused']]),
                new_T=assessment.summarize([value for rec, value in zip(records, paired_scores) if not rec['T_reused']]),
                matched_S_T=_matched_summary(matched_rows), scopes=[row['complete'] for row in records]))
    complete = output/'complete.json'
    c.seal(complete, [summary, *(_path(row['complete']) for row in records)], identity=identity,
           T_scopes=len(records), S_scopes=source_count, restored_T=sum(r['T_reused'] for r in records))
    c.verify_receipt(complete)
    return dict(records=records, fits=new_fits, new_fit_count=len(new_fits),
                new_C9_keys=len({r['key'] for r in new_fits}), seconds=time.perf_counter()-started,
                T_scopes=len(records), S_scopes=source_count,
                summary=c.descriptor(summary), complete=c.descriptor(complete))
