"""F2 adds physical distribution details while retaining the sealed F1 adapter."""
from functools import partial
import hashlib
import inspect
from statistics import mean
import time

from . import full_upstream as f1
from . import full_distribution_details as distribution


c = f1.c
F1_SOURCE_SHA = '6b378c0699410968169eb00e7e1f9ac6f91aae8799a2bd8b43a9bbb3cd0ffcb3'


def _fit_endpoint(distribution_identity, key, scope, pre, post, codec, refs, cache, output, transport):
    models, pair, fits, reused = f1._fit_or_restore(key, scope, pre, post, codec, refs, cache, output, transport)
    if fits:
        home = f1._path(pair).parent
        metadata, mark = home/'F2-fit-record.json', home/'F2-fit-complete.json'
        c.immutable(metadata, dict(key=key, scope=scope, pair=pair, fits=fits, distribution_identity=distribution_identity))
        c.seal(mark, [metadata, f1._path(pair), *(f1._path(row['complete']) for row in fits)],
               key=key, distribution_identity=distribution_identity, fit_count=2)
        c.verify_receipt(mark)
    return models, pair, fits, reused


def _split_with_distribution(distribution_identity):
    """Insert one derived-score call into the authenticated F1 scoring body."""
    file = c.ROOT/'eval/pcst_hard_output_alignment/full_upstream.py'
    c.require(hashlib.sha256(c.fs(file).read_bytes()).hexdigest() == F1_SOURCE_SHA,
              'F2 versioned extension of the exact F1 numerical source')
    source = inspect.getsource(f1._split)
    line = "    T = assessment.compare(restored, candidates['T'], codec, scope=scope, guard=c.guard)\n"
    c.require(source.count(line) == 1, 'F2 one distribution insertion after ordinary T scoring')
    source = source.replace(line, line + "    T['distribution_details'] = _detail(restored, candidates['T'], "
                            "scope=scope, guard=c.guard)\n    T['distribution_identity'] = _distribution_identity\n")
    namespace = dict(vars(f1), _detail=distribution.detail,
                     _distribution_identity=distribution_identity,
                     _fit_or_restore=partial(_fit_endpoint, distribution_identity))
    exec(compile(source, str(file), 'exec'), namespace)
    return namespace['_split']


def _forecast_identity(record, scope):
    desc = record['candidate']
    seal = f1._read(desc, 'F2 certified prior candidate forecast receipt')
    file = f1._path(desc).with_name('candidate-forecasts.json')
    candidate = c.bound(seal, file, 'F2 certified prior candidate fingerprint')
    c.require(seal['passed'] and seal['scope_id'] == candidate['scope_id'] == scope['scope_id']
              and seal['truth_decoded'] is False and candidate['truth_decoded'] is False
              and candidate['split'] == scope['split'] and candidate['draws'] == 64,
              'F2 prior same-scope prediction seal and member identity')
    return candidate, candidate.get('identity') if 'forecasts' not in candidate else candidate['forecasts']['T']


def _supplement(scope, record, reader, runtime, historical, refs, cache, output, distribution_identity):
    import torch

    from eval.paired_conditional_spectral_transport_pcst1 import pilot, post_features as pf, transport, upstream
    from eval.pcst_connection_crps_audit import replay
    from eval.pseudo_target_rotation_ptv1.training_reader import token

    started = time.perf_counter()
    role, split, old, old_T = replay._scope_inputs(scope)
    sid, key = scope['scope_id'], old['generator_cache_key']
    candidate, expected = _forecast_identity(record, scope)
    home = output/'distribution-supplements'/sid
    c.ensure_directory(home.parent)
    c.fs(home).mkdir(exist_ok=False)
    codec = runtime.modules['codec']
    train_pre, train_post = reader.target_atomic(role, contents=split['train'])
    pre, post_encoded = pf.paired(train_pre, train_post, codec)
    post = pf.grouped(train_post, codec)
    train_scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
    c.require(key in refs and pre.keys == post.keys and torch.equal(pre.parent, post.parent)
              and torch.equal(post_encoded, post.encoded) and replay._training_key(train_scope, pre, post_encoded) == key,
              'F2 detail-only replay requires certified C9 inputs and existing C9 state')
    new_models, pair, fits, _ = f1._fit_or_restore(key, train_scope, pre, post, codec, refs, cache, output, transport)
    c.require(not fits and pair == candidate['models'], 'F2 detail-only replay uses exact sealed state without fitting')
    models, _ = historical._restore(key, train_scope)
    coords = models['P'].coordinates
    raw_scale, access_scale = upstream._post_scales(train_post, runtime, coords)
    c.require(pilot._tensor_hash(coords.mean, coords.scale, raw_scale, access_scale) == old['train_scales_sha256']
              and all(torch.equal(m.coordinates.mean, coords.mean) and torch.equal(m.coordinates.scale, coords.scale)
                      for m in new_models.values()), 'F2 detail-only replay same C9 scales')
    prepared, _ = historical._pool(train_pre, train_post, split, old['K00_pool_sha256'])
    frame = reader.target_pre(role, split['held'])
    groups = pf.grouped(frame, codec)
    c.require(list(groups.keys) == old['members']['T'] and len(frame) == old['held_pre_source']['rows'],
              'F2 detail-only replay exact held T members')
    seedkey = old['seed_key']
    frozen = replay._forecast(role, split, prepared, models, frame, groups, runtime, seedkey)
    seed = pf._seed(seedkey, f"PCST1-full-M64-{split['scheme']}-T")
    new = f1._new_clouds(new_models, groups, seed, runtime, upstream, transport)
    identities = {a: x.identity() for a, x in new.items()}
    references = {a: x.identity() for a, x in frozen.items()}
    c.require(identities == expected and references == old['forecasts']['T'],
              'F2 detail-only replay matches prior candidate and original T predictions exactly')
    proof = dict(passed=True, exact_replay=True, truth_decoded=False, scope_id=sid, role_id=role['id'], split=split,
                 distribution_identity=distribution_identity, candidate_forecasts=identities,
                 reference_forecasts=references, original=scope['forecast_complete'],
                 prior_candidate=record['candidate'], prior_scope=record['complete'])
    file, mark = home/'reference-forecast-proof.json', home/'reference-forecast-complete.json'
    c.immutable(file, proof)
    c.seal(mark, [file, f1._path(record['candidate']), f1._path(record['complete'])], scope_id=sid,
           truth_decoded=False, detail_only=True)
    barrier = c.descriptor(mark)
    c.event(operation='HOA1_candidates_sealed_before_truth', scope_id=sid, role_id=role['id'],
            split=split['scheme'], slot=split['slot'], paths=['T'], detail_only=True, receipt=barrier)
    truth_frame = replay._held_post(reader, role, split, frame, old, barrier, proof)
    truth = pf.grouped(truth_frame, codec)
    contents = {token(name): name for name in split['held']}
    names = dict(enumerate(contents[t] for t in sorted(contents)))
    restored = replay.ReplayResult(frame, truth, groups, pre, post, frozen, coords, raw_scale, access_scale,
                                   old_T, names, proof, {}, barrier)
    result = distribution.detail(restored, new, scope=scope, guard=c.guard)
    score, complete = home/'distribution-details.json', home/'complete.json'
    c.immutable(score, result)
    c.seal(complete, [score, file, mark, f1._path(record['complete'])], scope_id=sid,
           distribution_identity=distribution_identity, source_scope=record['complete'], no_new_fits=True,
           no_S_reads=True, seconds=time.perf_counter()-started)
    c.verify_receipt(complete)
    reader.clear_cache()
    return result, c.descriptor(complete)


def _resume_supplement(output, scope, record, distribution_identity):
    home = output/'distribution-supplements'/scope['scope_id']
    mark = home/'complete.json'
    if not c.fs(mark).is_file():
        return None
    seal = c.verify_receipt(mark)
    c.require(seal['scope_id'] == scope['scope_id'] and seal['distribution_identity'] == distribution_identity
              and seal['source_scope'] == record['complete'] and seal['no_new_fits'] and seal['no_S_reads'],
              'F2 identical distribution supplement and prior source scope')
    result = c.bound(seal, home/'distribution-details.json', 'F2 compatible sealed T-only details')
    return result, c.descriptor(mark)


def _add_partial_fits(records, roster, previous_outputs, distribution_identity):
    known = {row['key'] for row in records}
    for key in sorted({scope['generator_cache_key'] for scope in roster} - known):
        c.guard()
        for output in previous_outputs:
            home = output/'generators'/key
            mark = home/'F2-fit-complete.json'
            if not c.fs(mark).is_file():
                continue
            seal = c.verify_receipt(mark)
            row = c.bound(seal, home/'F2-fit-record.json', 'F2 completed state before interrupted scoring')
            c.require(seal['distribution_identity'] == row['distribution_identity'] == distribution_identity
                      and seal['key'] == row['key'] == key and seal['fit_count'] == len(row['fits']) == 2
                      and f1._member(seal, row['pair']) and all(f1._member(seal, r['complete']) for r in row['fits']),
                      'F2 exact interrupted-fit recovery identity')
            records.extend(row['fits'])
            break


def _contrast_summary(details):
    from collections import defaultdict

    strata = defaultdict(list)
    for item in details:
        for row in item['contrasts']:
            keys = [('ALL', None), (row['scheme'], None), (row['scheme'], row['target'])]
            for scheme, target in dict.fromkeys(keys):
                strata[scheme, target, row['arm'], row['control']].append(row)
    return [dict(scheme=scheme, target=target, arm=arm, control=control, cells=len(rows),
                 axes={axis: {field: mean(r['axes'][axis][field] for r in rows)
                              for field in rows[0]['axes'][axis]} for axis in distribution.RAW_AXES},
                 mean_standardized_across_axes={k: mean(r['mean_standardized_across_axes'][k] for r in rows)
                                                for k in rows[0]['mean_standardized_across_axes']})
            for (scheme, target, arm, control), rows in strata.items()]


def _business_and_tail(roster, T_scores):
    from collections import defaultdict
    from eval.pcst_connection_crps_audit.reporting import _business
    from .assessment import ARMS

    field = 'physical_crps_std'
    strata, cells, decode = defaultdict(list), defaultdict(dict), defaultdict(list)
    for scope, scores in zip(roster, T_scores):
        c.guard()
        names = {c.digest(['RCA1-content', name])[:16]: _business(name) for name in scope['split']['held']}
        for row in scores['rows']:
            arm, scheme, content = row['arm'], row['scheme'], row['content']
            target = scope['role']['target']
            values = row['metrics']
            strata[scheme, target, names[content], arm].append(values)
            cells[scheme][scope['scope_id'], content][arm] = values[field]
            decode[scheme, arm].append(values['encoded_hard_crps'] - values['encoded_latent_crps'])
    business = [dict(scheme=scheme, target=target, business=name, arm=arm, cells=len(rows),
                     metrics={k: mean(r[k] for r in rows) for k in rows[0]})
                for (scheme, target, name, arm), rows in strata.items()]
    sensitivity = []
    for scheme, by_scope in cells.items():
        c.require(all(set(values) == set(ARMS) for values in by_scope.values()), 'F2 same tail-sensitivity arm roster')
        ranked = sorted(by_scope, key=lambda k: (-by_scope[k]['PCST-P'], k))
        rest = ranked[3:]
        sensitivity.append(dict(scheme=scheme, selected_by='frozen PCST-P physical_crps_std',
                                excluded=[dict(scope_id=sid, content=content) for sid, content in ranked[:3]],
                                full_cells=len(ranked), retained_cells=len(rest),
                                full={a: mean(by_scope[k][a] for k in ranked) for a in ARMS},
                                omit_same3={a: mean(by_scope[k][a] for k in rest) for a in ARMS} if rest else None))
    decode_summary = [dict(scheme=scheme, arm=arm, cells=len(values), encoded_hard_minus_latent=mean(values))
                      for (scheme, arm), values in decode.items()]
    return business, sensitivity, decode_summary


def _finished(output, identity, distribution_identity, scope_ids, source_ids):
    mark = output/'complete.json'
    if not c.fs(mark).is_file():
        return None
    seal = c.verify_receipt(mark)
    c.require(seal['identity'] == identity and seal['distribution_identity'] == distribution_identity
              and seal['scope_ids'] == scope_ids and seal['S_scope_ids'] == sorted(source_ids),
              'F2 same complete upstream scientific identity and coverage')
    index = c.bound(seal, output/'run-index.json', 'F2 sealed completed upstream run index')
    c.require([row['scope_id'] for row in index['records']] == scope_ids
              and index['T_scopes'] == index['distribution_scopes'] == len(scope_ids)
              and f1._member(seal, index['summary']), 'F2 exact complete upstream run index')
    return dict(index, complete=c.descriptor(mark), original_seconds=index['seconds'], seconds=0.,
                fits=[], new_fit_count=0, new_C9_keys=0, resumed_complete=True)


def run(state, reader, runtime, attempt, *, pilot_receipt, identity, pilot_fits, pilot_records,
        scope_ids=None, S_scope_ids=(), progress=None, resume_roots=()):
    """Complete T/S once. Retry in a new attempt and list certified old attempt roots."""
    from eval.paired_conditional_spectral_transport_pcst1 import upstream
    from eval.pcst_connection_crps_audit import replay
    from . import assessment

    started = time.perf_counter()
    roster, source_ids = f1._roster(state, scope_ids, S_scope_ids)
    selected_ids = [r['scope_id'] for r in roster]
    selected_s = set(selected_ids) & source_ids
    c.require(scope_ids is not None or (len(roster), len(selected_s)) == (288, 72), 'F2 full T/S roster size')
    source = [c.sha(c.ROOT/'eval/pcst_hard_output_alignment'/filename) for filename in
              ('full_upstream_f2.py', 'full_distribution_details.py')]
    distribution_identity = c.digest([identity, source, 'HOA1-F2-physical-distribution-v1'])
    output = attempt/'upstream'
    c.ensure_directory(output)
    previous_outputs = [output, *(root/'upstream' for root in resume_roots)]
    for previous in previous_outputs:
        mark = previous/'complete.json'
        if c.fs(mark).is_file() and 'distribution_identity' in c.read(mark):
            finished = _finished(previous, identity, distribution_identity, selected_ids, selected_s)
            c.require(finished['S_scopes'] == len(selected_s), 'F2 same completed S roster')
            return finished
    pilot_seal = f1._read(pilot_receipt, 'F2 pinned fixed12 predecessor')
    c.require(pilot_seal['experiment'] == 'PCST2-HOA1' and pilot_seal['phase'] == 'fixed12-pilot'
              and len(pilot_fits) == pilot_seal['fits'] == 16
              and len(pilot_records) == pilot_seal['scopes'] == 12
              and all(f1._member(pilot_seal, r['complete']) for r in [*pilot_fits, *pilot_records]),
              'F2 fixed12 records and C9 states directly bound to prior completion')
    pilot_T = {row['scope_id']: row for row in pilot_records}
    c.require(set(pilot_T) == set(state['pilot_scope_ids']), 'F2 exact reusable fixed12 scope roster')
    prior_fits, recovered = [], {}
    for scope in roster:
        c.guard()
        sid = scope['scope_id']
        if sid in pilot_T:
            continue
        for previous in previous_outputs:
            result = f1._resume_scope(previous, scope, sid in selected_s, identity)
            if result is not None:
                recovered[sid] = result
                prior_fits.extend(result[0]['fits'])
                break
    refs_list = [*pilot_fits, *prior_fits]
    _add_partial_fits(refs_list, roster, previous_outputs, distribution_identity)
    refs, cache = f1._refs(refs_list), {}
    historical = replay.Replay(reader, runtime, state['generator_index'])
    score, fresh = f1._score_adapter(state, upstream), _split_with_distribution(distribution_identity)
    records, T_scores, matched_rows, details, supplements, fits = [], [], [], [], [], []
    for scope in roster:
        c.guard()
        sid, role, split = scope['scope_id'], scope['role'], scope['split']
        if sid in pilot_T:
            source_record = pilot_T[sid]
            T = f1._reuse_T(source_record, scope, pilot_seal)
            record = dict(scope_id=sid, identity=identity, role_id=role['id'], scheme=split['scheme'],
                          slot=split['slot'], paths=['T'], T_reused=True, C9_generator_key=scope['generator_cache_key'],
                          C9_reused=True, fits=[], complete=source_record['complete'], scores=source_record['scores'],
                          phase_seconds=dict(total=0.))
            matched = []
        elif sid in recovered:
            record, T, matched = recovered[sid]
            source_record = record
        else:
            record, T, matched = fresh(scope, reader, runtime, historical, refs, cache, output,
                                       sid in selected_s, score, identity)
            source_record = record
            fits.extend(record['fits'])
        physical = T.get('distribution_details')
        if physical is not None:
            c.require(T['distribution_identity'] == distribution_identity, 'F2 same inline distribution score version')
        if physical is None:
            earlier = None
            for previous in previous_outputs:
                earlier = _resume_supplement(previous, scope, source_record, distribution_identity)
                if earlier is not None:
                    break
            if earlier is None:
                earlier = _supplement(scope, source_record, reader, runtime, historical, refs, cache, output,
                                      distribution_identity)
            physical, supplement = earlier
            supplements.append(supplement)
            record = dict(record, distribution_supplement=supplement)
        c.require(physical['scope_id'] == sid and len(physical['rows']) == 15 and len(physical['contrasts']) == 9,
                  'F2 complete physical distribution details for this T scope')
        records.append(record)
        T_scores.append(T)
        matched_rows.extend(matched)
        details.append(physical)
        if progress is not None:
            progress(completed_splits=len(records), total_splits=len(roster), role_id=role['id'],
                     scheme=split['scheme'], slot=split['slot'], new_fit_count=len(fits),
                     distribution_scopes=len(details), distribution_supplements=len(supplements))
    c.require(len(matched_rows) == 30*len(selected_s) and len(details) == len(roster), 'F2 all T and selected S scopes')
    business, sensitivity, decode_summary = _business_and_tail(roster, T_scores)
    summary, index_file, complete = (output/name for name in ('summary.json', 'run-index.json', 'complete.json'))
    c.immutable(summary, dict(passed=True, identity=identity, distribution_identity=distribution_identity,
                T_scopes=len(records), S_scopes=len(selected_s), distribution_scopes=len(details),
                all_T=assessment.summarize(T_scores),
                pilot_T=assessment.summarize([x for r, x in zip(records, T_scores) if r['T_reused']]),
                new_T=assessment.summarize([x for r, x in zip(records, T_scores) if not r['T_reused']]),
                matched_S_T=f1._matched_summary(matched_rows), distribution_details=distribution.summarize(details),
                distribution_contrasts=_contrast_summary(details),
                T_business=business, tail_sensitivity=sensitivity, encoded_decode_delta=decode_summary,
                scopes=[r['complete'] for r in records], distribution_supplements=supplements))
    index = dict(records=records, fits=fits, new_fit_count=len(fits), new_C9_keys=len({r['key'] for r in fits}),
                 seconds=time.perf_counter()-started, T_scopes=len(records), S_scopes=len(selected_s),
                 distribution_scopes=len(details), summary=c.descriptor(summary))
    c.immutable(index_file, index)
    members = [summary, index_file, *(f1._path(r['complete']) for r in records), *(f1._path(x) for x in supplements)]
    c.seal(complete, members, identity=identity, distribution_identity=distribution_identity,
           scope_ids=selected_ids, S_scope_ids=sorted(selected_s), T_scopes=len(records),
           S_scopes=len(selected_s), distribution_scopes=len(details), restored_T=sum(r['T_reused'] for r in records))
    c.verify_receipt(complete)
    return dict(index, complete=c.descriptor(complete))
