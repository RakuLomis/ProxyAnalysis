"""Authenticated source-only post inference and delayed label release for PCST1."""
from io import BytesIO
from pathlib import Path
import time

from . import common as c, materials
from .pilot import ARMS, REFERENCES


POS = list(materials.POS)
LOGITS = [f'logit_{i}' for i in range(6)]
ID = ['scope_id', 'arm', 'visit_id']
TRUTH = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']
RAW = ID + LOGITS + TRUTH[1:]
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
PHYSICAL_POST = ['session_id', 'protocol', 'content_id', 'repetition',
                 *[f'post_{name}' for name in materials.ATOMIC]]
ROLE_COUNT = 360
VISITS = 24
PREDICTION_ROWS = ROLE_COUNT * VISITS * len(ARMS)
_MODEL_AUTHORITY = object()


def _json(desc, purpose):
    return c.auth_json(c.ROOT / c.canonical(desc['path']), desc['sha256'], purpose)


def _member(seal, desc, message):
    c.require(seal['files'].get(c.canonical(desc['path'])) == desc['sha256'], message)


def _file(seal, path):
    name = c.rel(path)
    return dict(path=name, sha256=seal['files'][name])


def _shape(tensor, size, *, positive=False):
    import torch
    c.require(tensor.shape == size and tensor.dtype == torch.float64 and tensor.is_cuda
              and torch.isfinite(tensor).all() and (not positive or (tensor > 0).all()),
              'finite CUDA64 inference coordinates or outputs')


def _verify_generator(desc, key, role, cache):
    path = c.ROOT / c.canonical(desc['path'])
    c.require(path.name == 'model.pt' and path.parent.name == 'P' and path.parent.parent.name == key
              and path.parent.parent.parent.name == 'generators' and path.is_relative_to(c.OUT),
              'training-only fixed spectral coordinates generator')
    scope = (role['target'], tuple(sorted(role['C_contents'])))
    if key not in cache:
        receipt_path = path.parent / 'complete.json'
        receipt = c.verify_receipt(receipt_path)
        _member(receipt, desc, 'generator producer binds exact model bytes')
        meta = _json(_file(receipt, path.parent / 'audit.json'), 'full-C generator fit scope')
        declared = meta['scope']
        c.require(receipt['arm'] == meta['arm'] == 'P' and receipt['generator_key'] == key
                  and meta['passed'] is True and meta['descriptor'] == desc
                  and meta['audit']['steps'] == 400 and declared['phase'] == 'full-C'
                  and (declared['target'], tuple(declared['contents'])) == scope,
                  'PCST P generator accepted on the same complete C scope')
        cache[key] = (desc, scope)
    c.require(cache[key] == (desc, scope), 'single immutable spectral generator per role C scope')


def _models(inventory, material_cert, roles, registry_desc, models_desc, attempt):
    c.require(models_desc['path'] == c.rel(attempt / 'models-complete.json')
              and registry_desc['path'] == c.rel(attempt / 'model-registry.json'),
              'same-attempt full model barrier and registry')
    c.checked(c.ROOT / models_desc['path'], models_desc['sha256'], 'all 2880 source endpoints sealed')
    seal = c.verify_receipt(c.ROOT / models_desc['path'])
    c.require(seal['experiment'] == 'PCST1' and seal['stage'] == 'models-complete'
              and seal['roles'] == ROLE_COUNT and seal['logical_endpoints'] == PREDICTION_ROWS // VISITS,
              'exact full source endpoint matrix before query-post')
    _member(seal, registry_desc, 'model barrier directly binds the registry')
    registry = _json(registry_desc, 'complete PCST model registry')
    contract_desc = _file(seal, attempt / 'contract.json')
    c.require(registry['contract'] == contract_desc and registry['passed'] is True
              and registry['roles'] == ROLE_COUNT and registry['endpoints'] == PREDICTION_ROWS // VISITS,
              'same full source contract and model registry')
    contract = _json(contract_desc, 'closed full source evaluation authority')
    by_role = {r['id']: r for r in roles}
    c.require(c.data_bytes(contract) == c.data_bytes(c.science_authorized()) and contract['stage'] == 'full-source'
              and contract['full_authorized'] is True and tuple(contract['arms']) == ARMS
              and contract['source_query_enabled_after_models_seal'] is True
              and contract['labels_enabled_after_predictions_seal'] is True
              and set(contract['role_ids']) == set(by_role) and len(by_role) == len(roles) == ROLE_COUNT,
              'source-only evaluation authorized through two ordered barriers')
    c.require(set(contract['prohibited']) == {'H', 'H_pre', 'query_pre', 'query_post',
              'query_labels', 'target_U_training_numeric'}
              and all(v is False for v in contract['prohibited'].values()),
              'full training permissions remain closed before evaluation')
    pinned_inventory, pinned_cert = materials.certify(c)
    c.require(pinned_inventory == inventory and pinned_cert == material_cert
              and by_role == {r['id']: r for r in pinned_inventory['roles']},
              'P0-certified query capabilities and complete registered roles')

    entries, roles_seen, generators = {}, {}, {}
    for entry in registry['entries']:
        c.guard()
        sid, arm = entry['role_id'], entry['arm']
        c.require(sid in by_role and arm in ARMS and (sid, arm) not in entries,
                  'exactly one accepted endpoint per role and arm')
        role_desc = entry['role_complete']
        if sid not in roles_seen:
            _member(seal, role_desc, 'role producer directly bound by global model barrier')
            role_seal = _json(role_desc, 'same-role model completion')
            c.require(role_seal['passed'] is True and role_seal['role_id'] == sid,
                      'complete same-role training receipt')
            summary_path = (c.ROOT / role_desc['path']).parent / 'summary.json'
            summary = _json(_file(role_seal, summary_path), 'accepted role endpoint summaries')
            c.require(summary['passed'] is True and summary['role_id'] == sid
                      and set(summary['endpoints']) == set(ARMS),
                      'one exact risk audit per role and arm')
            _verify_generator(entry['generator'], summary['generator']['cache_key'], by_role[sid], generators)
            roles_seen[sid] = (role_desc, role_seal, summary, entry['generator'])
        saved_desc, role_seal, summary, generator = roles_seen[sid]
        c.require(role_desc == saved_desc and entry['generator'] == generator,
                  'all arms share identical role membership and spectral coordinates')
        accepted = summary['endpoints'][arm]
        audit = accepted['audit']
        c.require(audit['accepted'] is True and audit['dimensions'] == int(arm.rsplit('-', 1)[-1])
                  and audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] < 1e-10
                  and audit['gradient_replay_error'] < 1e-10 and audit['bias_regularized'] is False
                  and audit['lambda_x'] == audit['lambda_local'] == .0025,
                  'same accepted original risk numerical gate for inference')
        legacy = arm in REFERENCES
        source = accepted['source'] if legacy else accepted
        c.require(accepted['reused'] is legacy and source['model'] == entry['model']
                  and source['complete'] == entry['complete'],
                  'evaluation endpoint equals its accepted training record')
        if not legacy:
            _member(role_seal, entry['complete'], 'new endpoint belongs to same role completion')
        endpoint = _json(entry['complete'], 'accepted endpoint model producer')
        c.require(endpoint['passed'] is True and endpoint['role_id'] == sid
                  and endpoint['arm'] == REFERENCES.get(arm, arm), 'same directly sealed endpoint identity')
        _member(endpoint, entry['model'], 'accepted endpoint model tensor directly bound')
        c.checked(c.ROOT / entry['model']['path'], entry['model']['sha256'], 'sealed model bytes before query')
        entries[sid, arm] = entry
    c.require(set(entries) == {(sid, arm) for sid in by_role for arm in ARMS},
              'all 2880 endpoint bytes authenticated before opening source-query post')
    return entries, _MODEL_AUTHORITY


def _query_candidate(inventory, producers, role, kind):
    materials._role_policy(role)
    q = inventory['query_candidates'][role['id']]
    producer = producers[q['producer_role_id']]
    c.require(q['metadata_only'] is True and q['post_requires_all_model_seal'] is True
              and q['label_requires_all_prediction_seal'] is True and q['expected_rows'] == VISITS
              and q['consumer_role_id'] == role['id'] and producer['kind'] == producer['level'] == 'source'
              and q['query_deployment'] == producer['target'] == role['query_deployment']
              and set(q['validation_contents']) == set(producer['validation_contents']) == set(role['validation_contents'])
              and producer['missing'] == role['missing'], 'same held source query and pseudo-target role')
    cfg = inventory['inherited_metadata']['cfg']
    desc = q[kind]
    columns = [desc['source_id'], *POS] if kind == 'post' else TRUTH
    c.require(desc == cfg['evaluation_entries'][producer['id']][kind]
              and desc['level'] == 'source' and desc['expected_rows'] == VISITS
              and desc['kind'] == f'source-query-{kind}' and desc['columns'] == columns,
              'closed original source query producer and exact narrow projection')
    for path, digest in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        c.require(cfg['evaluation_fixed'].get(c.canonical(desc[path])) == desc[digest],
                  'source query descriptor and metadata are authenticated')
    return producer, desc, columns


class QueryRelease:
    """The sole numerical query reader. Constructed only after model certification."""
    def __init__(self, inventory, material_cert, models_desc, attempt, authority=None):
        self.inventory = inventory
        self.material_cert = material_cert
        self.producers = {r['id']: r for r in inventory['old_roles']}
        self.models = models_desc
        self.authority = authority
        self.attempt = attempt
        self.predictions = None
        self.counts = dict(query_post_reads=0, query_label_reads=0, native_post_reads=0,
                           model_reads=0, spectral_coordinate_reads=0, prediction_batches=0,
                           native_atoms=0, max_Z167_error=0., actual_H_reads=0,
                           query_pre_reads=0, target_U_training_numeric_reads=0)

    def release_labels(self, predictions):
        c.require(self.authority is _MODEL_AUTHORITY, 'model barrier must authorize label-free inference')
        c.require(self.predictions is None and predictions['path'] == c.rel(self.attempt / 'predictions-complete.json'),
                  'same-attempt immutable prediction barrier')
        c.checked(c.ROOT / predictions['path'], predictions['sha256'], 'complete label-free source predictions')
        seal = c.verify_receipt(c.ROOT / predictions['path'])
        c.require(seal['experiment'] == 'PCST1' and seal['stage'] == 'predictions-complete'
                  and seal['rows'] == PREDICTION_ROWS and seal['roles'] == ROLE_COUNT
                  and seal['labels_read'] is False and seal['models_complete'] == self.models,
                  'all 69120 registered prediction rows before query labels')
        self.predictions = predictions
        return seal

    def read(self, role, kind):
        import pyarrow.dataset as ds
        c.guard()
        c.require(kind in ('post', 'label'), 'query only supports source post or labels')
        if kind == 'label':
            c.require(self.predictions is not None, 'query labels require the complete prediction barrier')
        else:
            c.require(self.predictions is None, 'post prediction phase closes when label barrier opens')
        c.require(self.authority is _MODEL_AUTHORITY, 'model barrier must authorize query projection')
        producer, desc, columns = _query_candidate(self.inventory, self.producers, role, kind)
        md = c.auth_json(c.ROOT / desc['metadata_path'], desc['metadata_sha256'], 'sealed original query package metadata')
        c.require(md['role_id'] == producer['id'] and md['kind'] == desc['kind']
                  and md['rows'] == VISITS and md['sha256'] == desc['sha256']
                  and set(columns) <= set(md['columns']), 'original source-only query package sidecar')
        path = c.checked(c.ROOT / desc['path'], desc['sha256'], 'authorized source-query ' + kind)
        frame = ds.dataset(str(path), format='parquet').to_table(columns=columns).to_pandas()
        c.guard()
        if kind == 'post' and desc['source_id'] != 'visit_id':
            frame = frame.rename(columns={desc['source_id']: 'visit_id'})
        c.require(len(frame) == VISITS and frame.visit_id.is_unique and not frame.isna().any().any(),
                  'exact 24 non-null unique visits from authenticated source package')
        frame['visit_id'] = frame.visit_id.astype(str)
        self.counts[f'query_{kind}_reads'] += 1
        c.event(operation=f'PCST1_source_query_{kind}', role_id=role['id'], producer_role_id=producer['id'],
                path=desc['path'], columns=columns, rows=len(frame),
                barrier=self.models if kind == 'post' else self.predictions,
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        return frame

    def post_spectrum(self, role, summary, coordinates, frequencies, math):
        import numpy as np
        import pyarrow.dataset as ds
        import torch
        from .spectrum import visit_spectrum

        c.guard()
        c.require(self.authority is _MODEL_AUTHORITY and self.predictions is None,
                  'native post numeric phase requires verified models and closed labels')
        materials._role_policy(role)
        _shape(frequencies, (24, 12))
        c.require(set(PHYSICAL_POST) <= set(self.material_cert['native_post_columns']),
                  'native post-only projection certified at P0')
        protocol, contents = role['query_deployment'], role['validation_contents']
        path = c.checked(c.ROOT / materials.NATIVE, self.material_cert['native_sha256'],
                         'authenticated native post-only query bags')
        predicate = materials._post_predicate([protocol], contents)
        frame = ds.dataset(str(path), format='parquet').to_table(columns=PHYSICAL_POST, filter=predicate).to_pandas()
        c.guard()
        c.require(set(frame.protocol) == {protocol} and set(frame.content_id) == set(contents)
                  and not frame.isna().any().any(), 'exact query deployment and held contents before post projection')
        # Producer uses the same opaque post-only session token as the original query package.
        frame['visit_id'] = frame.pop('session_id').map(lambda value: materials._token('business-query-v1:', value))
        members = frame[['visit_id', 'content_id', 'repetition']].drop_duplicates()
        c.require(members.visit_id.is_unique and len(members) == VISITS
                  and set(members.visit_id) == set(summary.visit_id)
                  and members.groupby('content_id').repetition.agg(set).map(lambda x: x == {1, 2, 3, 4}).all(),
                  'same opaque 24 visits, content membership and original repetitions')
        positions = frame.groupby('visit_id', sort=False).indices
        atoms = frame[[f'post_{name}' for name in materials.ATOMIC]].copy()
        atoms.columns = list(materials.ATOMIC)
        encoded = math.modules['codec'].encode(torch.as_tensor(atoms.to_numpy(np.float64),
                                                dtype=torch.float64, device=frequencies.device))
        representation = math.modules['representation']
        vectors, replay = [], []
        for key in summary.visit_id:
            index = positions[key]
            result = representation.summarize(representation.from_atomic(atoms.iloc[index]))
            c.require(result['F'] == len(index), 'original per-parent post connection count')
            replay.append(result['Z167-POS'])
            index = torch.as_tensor(index, dtype=torch.long, device=frequencies.device)
            vectors.append(visit_spectrum(encoded[index], coordinates, frequencies))
        original = summary[POS].to_numpy(np.float64)
        reproduced = np.stack(replay)
        error = float(np.max(np.abs(original - reproduced)))
        c.require(np.array_equal(original, reproduced), f'exact original query Z167 replay, max difference {error}')
        self.counts['max_Z167_error'] = max(self.counts['max_Z167_error'], error)
        self.counts['native_post_reads'] += 1
        self.counts['native_atoms'] += len(atoms)
        c.event(operation='PCST1_query_native_post_bag_projection', role_id=role['id'], path=materials.NATIVE,
                columns=PHYSICAL_POST, rows=len(atoms), visits=VISITS, barrier=self.models,
                filter_protocols=[protocol], filter_contents=contents, filtered_before_numeric=True,
                output_is_aggregate_only=True, original_167_max_error=error,
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        keys = members.set_index('visit_id').loc[summary.visit_id, 'content_id'].reset_index()
        return torch.stack(vectors), keys


def _coordinates(desc, reader, cache):
    import torch
    from .spectrum import Coordinates, frequency_bank

    path = desc['path']
    if path not in cache:
        state = torch.load(c.checked(c.ROOT / path, desc['sha256'], 'training-sealed input spectral coordinate state'),
                           weights_only=True, map_location='cuda:0')
        mean, scale, frequencies = (state[k] for k in ('encoded_mean', 'encoded_scale', 'frequencies'))
        _shape(mean, (12,))
        _shape(scale, (12,), positive=True)
        _shape(frequencies, (24, 12))
        c.require(torch.equal(frequencies, frequency_bank(frequencies.device)), 'original fixed training spectral basis')
        cache[path] = (Coordinates(mean, scale), frequencies)
        reader.counts['spectral_coordinate_reads'] += 1
    return cache[path]


def _predict(role, query, features, entries, reader, math):
    import numpy as np
    import pandas as pd
    import torch

    rows, original, spectral = [], None, None
    sid = role['id']
    raw = torch.as_tensor(query[POS].to_numpy(np.float64), device='cuda', dtype=torch.float64)
    _shape(raw, (VISITS, 167))
    _shape(features, (VISITS, 48))
    with torch.inference_mode():
        for arm in ARMS:
            c.guard()
            model = entries[sid, arm]['model']
            path = c.checked(c.ROOT / model['path'], model['sha256'], 'accepted readout for source-post inference')
            state = torch.load(path, map_location='cuda:0', weights_only=True)
            mu, scale = state['mu'], state['scale']
            _shape(mu, (167,))
            _shape(scale, (167,), positive=True)
            if original is None:
                original = (mu, scale)
            c.require(torch.equal(mu, original[0]) and torch.equal(scale, original[1]),
                      'all eight arms share unchanged standardization of the original coordinates')
            if arm.endswith('-215'):
                fm, fs = state['spectral_mu'], state['spectral_scale']
                _shape(fm, (48,))
                _shape(fs, (48,), positive=True)
                if spectral is None:
                    spectral = (fm, fs)
                c.require(torch.equal(fm, spectral[0]) and torch.equal(fs, spectral[1]),
                          'all four 215-dimensional arms share the same training-only spectral coordinates')
                design = (features - fm) / fs
            else:
                design = raw.new_empty((VISITS, 0))
            logits = math.head.predict(state, (raw - mu) / scale, design)
            _shape(logits, (VISITS, 6))
            reader.counts['model_reads'] += 1
            reader.counts['prediction_batches'] += 1
            rows.append(pd.DataFrame(logits.cpu().numpy(), columns=LOGITS).assign(
                scope_id=sid, arm=arm, visit_id=query.visit_id.to_numpy()))
    return rows


def _truth(role, truth):
    import numpy as np
    y = truth.label_id.map(dict(zip(LABELS, range(6))))
    c.require(set(truth.protocol) == {role['query_deployment']}
              and set(truth.content_id) == set(role['validation_contents'])
              and set(truth.label_id) == set(LABELS) and y.notna().all()
              and truth.groupby('content_id', observed=True).size().eq(4).all()
              and truth.groupby('label_id', observed=True).size().eq(4).all()
              and np.array_equal(truth.is_U.to_numpy(), np.isin(y.to_numpy(), role['missing'])),
              'held label membership and original U/C mask')


def _parquet(path, frame):
    c.require(not c.fs(path).exists(), 'new evaluation artifacts are immutable')
    stream = BytesIO()
    frame.to_parquet(stream, index=False, engine='pyarrow', compression='zstd')
    c.atomic(path, stream.getvalue())


def _merge(logits, truth, members):
    keys = ['scope_id', 'visit_id']
    c.require(not truth.duplicated(keys).any() and not members.duplicated(keys).any(),
              'unique sealed truth and native visit identity')
    compare = members.merge(truth[[*keys, 'content_id']], on=keys, how='outer',
                            validate='one_to_one', indicator=True, suffixes=('_native', '_truth'))
    c.require(compare['_merge'].eq('both').all()
              and compare.content_id_native.eq(compare.content_id_truth).all(),
              'native post projection and sealed labels have same visit and content identities')
    merged = logits.merge(truth, on=keys, how='left', validate='many_to_one', indicator=True)
    c.require(len(merged) == len(logits) and merged['_merge'].eq('both').all()
              and not merged[RAW].isna().any().any()
              and len(truth) == len(logits[keys].drop_duplicates()), 'one sealed truth per predicted visit')
    return merged[RAW]


def run(inventory, material_cert, roles, model_registry_desc, models_complete_desc, math, attempt):
    """Verify all models, seal source-post predictions, then release and seal truth."""
    import pandas as pd
    import torch

    started = time.perf_counter()
    attempt = Path(attempt)
    evaluation = attempt / 'evaluation'
    c.require(torch.cuda.is_available() and not c.fs(evaluation).exists(), 'fresh CUDA-only evaluation phase')
    entries, authority = _models(inventory, material_cert, roles, model_registry_desc, models_complete_desc, attempt)
    c.ensure_directory(evaluation)
    reader = QueryRelease(inventory, material_cert, models_complete_desc, evaluation, authority)
    c.event(operation='PCST1_full_model_barrier_verified', barrier=models_complete_desc, endpoints=len(entries))
    rows, members, coordinate_cache = [], [], {}
    post_started = time.perf_counter()
    for number, role in enumerate(roles, 1):
        c.guard()
        reference = reader.read(role, 'post')
        coordinate_desc = entries[role['id'], ARMS[0]]['generator']
        coordinates, frequencies = _coordinates(coordinate_desc, reader, coordinate_cache)
        features, keys = reader.post_spectrum(role, reference, coordinates, frequencies, math)
        rows.extend(_predict(role, reference, features, entries, reader, math))
        members.append(keys.assign(scope_id=role['id']))
        if number % 36 == 0:
            c.progress('PCST1-query-post-progress', roles=number, total=ROLE_COUNT)
    logits = pd.concat(rows, ignore_index=True)[ID + LOGITS]
    membership = pd.concat(members, ignore_index=True)[['scope_id', 'visit_id', 'content_id']]
    c.require(len(logits) == PREDICTION_ROWS and not logits.duplicated(ID).any()
              and logits.groupby(['scope_id', 'arm'], observed=True).size().eq(VISITS).all()
              and len(membership) == ROLE_COUNT * VISITS
              and not membership.duplicated(['scope_id', 'visit_id']).any(), 'all label-free prediction rows')
    path, member_path = evaluation / 'predictions.parquet', evaluation / 'query-post-membership.parquet'
    _parquet(path, logits)
    _parquet(member_path, membership)
    predictions_path = evaluation / 'predictions-complete.json'
    c.seal(predictions_path, [path, member_path, c.ROOT / models_complete_desc['path']],
           experiment='PCST1', stage='predictions-complete', rows=len(logits),
           roles=ROLE_COUNT, labels_read=False, models_complete=models_complete_desc)
    pred = c.descriptor(predictions_path)
    reader.release_labels(pred)
    c.event(operation='PCST1_full_prediction_barrier_verified', barrier=pred, rows=len(logits))
    labels_started = time.perf_counter()
    truth = []
    for role in roles:
        labels = reader.read(role, 'label')
        _truth(role, labels)
        truth.append(labels.assign(scope_id=role['id']))
    truth = pd.concat(truth, ignore_index=True)
    scored = _merge(logits, truth, membership)
    c.require(len(scored) == PREDICTION_ROWS and not scored.duplicated(ID).any()
              and truth.visit_id.nunique() == 288 and truth.content_id.nunique() == 18,
              'complete common 360-role eight-arm scoring roster')
    truth_path, scored_path = evaluation / 'truth.parquet', evaluation / 'merged-scoring-inputs.parquet'
    _parquet(truth_path, truth)
    _parquet(scored_path, scored)
    access_path = evaluation / 'access-counts.json'
    timings = dict(model_metadata_and_hash=post_started - started,
                   query_post_and_inference=labels_started - post_started,
                   truth_projection_and_merge=time.perf_counter() - labels_started)
    c.require(reader.counts['query_post_reads'] == reader.counts['query_label_reads']
              == reader.counts['native_post_reads'] == ROLE_COUNT
              and reader.counts['model_reads'] == reader.counts['prediction_batches'] == ROLE_COUNT * len(ARMS)
              and reader.counts['max_Z167_error'] == 0., 'complete post and label access ledger')
    c.immutable(access_path, dict(passed=True, counts=reader.counts, timings=timings,
                                  models_complete=models_complete_desc, predictions_complete=pred))
    done = evaluation / 'scored-inputs-complete.json'
    c.seal(done, [scored_path, truth_path, predictions_path, access_path], experiment='PCST1',
           stage='scored-inputs-complete', total_rows=len(scored), source_roles=ROLE_COUNT,
           unique_visits=288, unique_contents=18, actual_H_reads=0, query_pre_reads=0,
           target_U_training_numeric_reads=0, predictions_complete=pred)
    c.verify_receipt(done)
    return dict(scored=c.descriptor(scored_path), scored_complete=c.descriptor(done),
                predictions_complete=pred, counts=reader.counts, timings=timings,
                seconds=time.perf_counter()-started)


def engineering():
    """Exercise fail-closed query scope, phase gate, and truth joins in memory."""
    import pandas as pd

    def rejected(call):
        try:
            call()
        except RuntimeError:
            return True
        return False

    role = dict(id='fixture', target='p', query_deployment='p', role_target='e',
                excluded_deployment='e', sources=['s1', 's2'], kind='source', level='source',
                train_contents=list(range(18)), C_contents=list(range(12)), U_contents=list(range(12, 18)),
                validation_contents=list(range(18, 24)), missing=[0, 1])
    wrong = dict(role, validation_contents=list(range(17, 23)))
    keys = ['scope_id', 'visit_id', 'content_id']
    members = pd.DataFrame([['r', 'v', 'a']], columns=keys)
    truth = members.assign(label_id=LABELS[0], protocol='p', is_U=True)
    logits = pd.DataFrame([dict(scope_id='r', visit_id='v', arm=arm,
                                **dict(zip(LOGITS, range(6)))) for arm in ARMS])
    value = _merge(logits, truth, members)
    reader = QueryRelease(dict(old_roles=[]), {}, None, c.OUT)
    c.require(rejected(lambda: _query_candidate({}, {}, wrong, 'post'))
              and rejected(lambda: reader.read(role, 'label'))
              and rejected(lambda: reader.read(role, 'post'))
              and rejected(lambda: _merge(logits, truth, members.assign(content_id='b')))
              and len(value) == len(ARMS) and list(value) == RAW,
              'synthetic overlap, early labels, and mismatched opaque visit membership rejected')
    return dict(passed=True, synthetic_only=True, no_real_reads=True, scores_schema=RAW)
