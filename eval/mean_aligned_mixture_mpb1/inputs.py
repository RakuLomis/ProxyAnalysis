"""MPB1 closed training-only reader; no historical reader/controller import.

Only the already certified STV1 training bundle and the three registered LR
references can be decoded.  Native tables, source identities, bridges and query
capabilities are deliberately absent from the public interface and allowlist.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path

REFERENCE_ARMS = ('T-RR', 'T-P', 'S')
OLD_ARM_NAMES = {'T-RR': {'T-RR', 'RR'}, 'T-P': {'T-P', 'MIX-P'}, 'S': {'S'}}
DATASET_ROWS = {'RR': 96, 'S': 336, 'SRC-RP0': 432, 'SRC-RG0': 432}
FORBIDDEN_PARTS = ('source-query', '/query/', '/heldout/', '/scored/', '/scoring/',
                   '/predictions/', '/h-pre', '/h-post', 'paired-flow-features',
                   '/source-parent-bridge', '/source-pre', '/source-post', 'target-u')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1 TrainingReader: ' + str(message))


def _fs(path):
    text = str(Path(path).absolute())
    if os.name == 'nt' and not text.startswith('\\\\?\\'):
        text = '\\\\?\\UNC\\' + text[2:] if text.startswith('\\\\') else '\\\\?\\' + text
    return Path(text)


def _digest(value):
    require(isinstance(value, str) and len(value) == 64 and
            all(c in '0123456789abcdef' for c in value), 'canonical expected SHA256 required')
    return value


def _validate_task(task):
    require(isinstance(task, dict) and task.get('kind') == 'source' and
            isinstance(task.get('id'), str) and len(task['sources']) == 2 and
            len(set(task['sources'])) == 2 and len(task['train_contents']) == 18 and
            len(set(task['train_contents'])) == 18 and len(task['validation_contents']) == 6 and
            len(set(task['validation_contents'])) == 6 and len(task['C_contents']) == 12 and
            len(task['U_contents']) == 6 and len(set(task['missing'])) == 2,
            'original source-task shape/identity required')
    require(task['target'] == task['query_deployment'] and
            task['target'] not in task['sources'] and
            task['excluded_deployment'] not in [*task['sources'], task['target']] and
            set(task['train_contents']).isdisjoint(task['validation_contents']) and
            set(task['C_contents']).isdisjoint(task['U_contents']) and
            set(task['C_contents']) | set(task['U_contents']) == set(task['train_contents']),
            'source deployment/content isolation failed')


def validate_reference_sidecar(task, arm, endpoint, side):
    """Recognize two authenticated historical producer metadata formats.

    STV1 writes the parameter SHA inside its model sidecar. SPB1 owned MIX-P
    sidecars omit it; their parameter and sidecar digests are instead direct
    members of the independently certified SPB1 global model receipt. An
    omitted field is accepted only with that exact producer/evidence schema.
    """
    require(arm in REFERENCE_ARMS and endpoint.get('accepted') is True,
            'registered accepted reference identity required')
    sid = side.get('source_task_id', side.get('task_id'))
    require(sid == task['id'] and side.get('optimizer', {}).get('accepted') is True,
            'old reference producer scope/numerical acceptance failed')
    if 'sha256' in side:
        require(side['sha256'] == endpoint['sha256'],
                'existing internal parameter SHA differs from certified model bytes')
        authority = 'internal-parameter-SHA-and-certified-sidecar'
    else:
        require(arm == 'T-P' and endpoint.get('origin_signature_kind') == 'SPB1' and
                endpoint.get('origin_arm', endpoint.get('arm')) == 'MIX-P' and
                side.get('arm') == 'MIX-P' and endpoint.get('parent_global_membership_checked') is True,
                'missing internal SHA allowed only for certified original SPB1 owned MIX-P')
        evidence = endpoint.get('parent_global_membership', {})
        require(evidence.get('path') == 'outputs/same-parent-bridge-spb1/run-01/full/models-complete.json',
                'MIX-P parent global producer receipt identity missing')
        _digest(evidence.get('sha256'))
        require(evidence.get('parameter_path') == endpoint['path'] and
                evidence.get('parameter_sha256') == endpoint['sha256'] and
                evidence.get('metadata_path') == endpoint['metadata_path'] and
                evidence.get('metadata_sha256') == endpoint['metadata_sha256'],
                'MIX-P expected parameter/sidecar hashes lack exact parent direct membership')
        _digest(side.get('fingerprint'))
        if 'fingerprint' in endpoint:
            require(endpoint['fingerprint'] == side['fingerprint'], 'registered MIX-P risk fingerprint conflict')
        context = side.get('mathematical_context', {})
        require(context.get('version') == 'SPB1-original-LR-v1' and
                context.get('source_task_id') == task['id'] and context.get('arm') == 'MIX-P' and
                context.get('beta') == .5 and context.get('lambda_x') == .0025 and
                context.get('t') == 4. and context.get('bias_regularized') is False and
                side.get('training_rows') == 480,
                'MIX-P source task/risk/context schema incomplete')
        _digest(context.get('bridge_sha256'))  # provenance only, never open the bridge
        _digest(side.get('contract_sha256'))
        risk = side.get('original_risk', {})
        require(risk.get('accepted') is True and risk.get('row_count') == 480 and
                risk.get('dimensions') == 167 and risk.get('classes') == 6 and
                risk.get('lambda_x') == .0025 and risk.get('lambda_F') is None and
                risk.get('t') == 4. and risk.get('bias_regularized') is False,
                'MIX-P accepted original-risk producer facts incomplete')
        for key, bound, inclusive in [('max_gradient', 1e-5, True),
                                      ('objective_replay_error', 1e-10, False),
                                      ('gradient_replay_error', 1e-10, False)]:
            value = risk.get(key)
            require(isinstance(value, (int, float)) and math.isfinite(value) and value >= 0 and
                    (value <= bound if inclusive else value < bound),
                    'MIX-P historical original-risk numerical acceptance: '+key)
        authority = 'SPB1-certified-global-direct-parameter-and-sidecar-membership'
    old_name = side.get('arm', side.get('material', arm))
    require(old_name in OLD_ARM_NAMES[arm], 'old reference semantic arm differs from registered alias')
    return dict(passed=True, historical_authority_kind=authority,
                model_parameter_SHA_internal='sha256' in side,
                original_task=task['id'], original_arm=old_name,
                numerical_qualification_policy_changed=False, bridge_payload_read=False)


class TrainingReader:
    """Two public data operations: load_bundle(task), load_reference(task, arm)."""

    def __init__(self, root, cfg, guard, log):
        require(callable(guard) and callable(log), 'explicit budget/log callbacks required')
        self._root = _fs(root).resolve()
        self._guard, self._log = guard, log
        tasks = cfg.get('source_tasks')
        require(isinstance(tasks, list) and len(tasks) == 120,
                'exact 120 registered source tasks required')
        self._tasks = {t['id']: deepcopy(t) for t in tasks}
        require(len(self._tasks) == 120, 'source task ids must be unique')
        self._entries, self._allow = {}, {}
        self._hashes = {}
        self._last_bundle = None
        for task in self._tasks.values():
            _validate_task(task)
            tid = task['id']
            raw = cfg['entries'][tid]
            require(set(raw['references']) == set(REFERENCE_ARMS), 'exact three old reference capabilities required')
            # Do not retain cfg/query_entries/native/bridge descriptors.
            entry = {k: deepcopy(raw[k]) for k in ('bundle', 'bundle_complete', 'bundle_metadata')}
            entry['references'] = {arm: deepcopy(raw['references'][arm]) for arm in REFERENCE_ARMS}
            for key in ('bundle', 'bundle_complete', 'bundle_metadata'):
                desc = entry[key]
                path = self._register(desc['path'], desc['sha256'], 'training-' + key)
                require('/materials/' + tid + '/' in '/' + path,
                        'bundle descriptor belongs to a different source task')
            require(Path(entry['bundle']['path']).name == 'bundle.pt' and
                    Path(entry['bundle_complete']['path']).name == 'complete.json' and
                    Path(entry['bundle_metadata']['path']).name == 'bundle.json',
                    'original immutable material bundle filenames required')
            for arm, endpoint in entry['references'].items():
                require(endpoint.get('accepted') is True, 'unaccepted reference model registration')
                etid = endpoint.get('source_task_id', endpoint.get('task_id'))
                require(etid == tid, 'registered reference model task mismatch')
                for pk, hk, purpose in [('path', 'sha256', 'reference-parameter'),
                                         ('metadata_path', 'metadata_sha256', 'reference-metadata')]:
                    path = self._register(endpoint[pk], endpoint[hk], purpose)
                    require('/' + tid + '/' in '/' + path,
                            'reference descriptor belongs to another task')
                require(Path(endpoint['path']).suffix == '.pt' and
                        Path(endpoint['metadata_path']).suffix == '.json',
                        'reference must be certified parameter and JSON sidecar')
            self._entries[tid] = entry

    def _path(self, value):
        p = Path(value)
        p = _fs(p if p.is_absolute() else self._root / p).resolve()
        require(p.is_relative_to(self._root), 'path escaped the fixed workspace')
        return p

    def _key(self, value):
        return self._path(value).relative_to(self._root).as_posix()

    def _register(self, value, expected, purpose):
        key = self._key(value)
        require(not any(part in '/' + key.lower() for part in FORBIDDEN_PARTS),
                'wide/query/native/identity path cannot be a training capability: ' + key)
        expected = _digest(expected)
        require(key not in self._allow or self._allow[key]['sha256'] == expected,
                'conflicting registered expected source digest')
        self._allow[key] = dict(sha256=expected, purpose=purpose)
        return key

    def _registered(self, task):
        require(isinstance(task, dict) and task.get('id') in self._tasks and
                task == self._tasks[task['id']], 'unknown or caller-modified source task')
        _validate_task(task)
        return self._entries[task['id']]

    def _verify(self, value, expected):
        self._guard()
        key = self._key(value)
        require(key in self._allow and self._allow[key]['sha256'] == _digest(expected),
                'path not in the narrow registered training allowlist: ' + key)
        path = self._root / key
        require(path.is_file(), 'registered immutable training asset missing: ' + key)
        stat = path.stat(); stamp = (stat.st_size, stat.st_mtime_ns, expected)
        if self._hashes.get(key) != stamp:
            h = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    self._guard(); h.update(block)
            require(h.hexdigest() == expected, 'training source SHA mismatch: ' + key)
            self._hashes[key] = stamp
            self._log(dict(operation='training_file_authenticated', path=key, sha256=expected,
                           numerical=False, capability=self._allow[key]['purpose'], accepted=True))
        return path

    def _json(self, descriptor):
        path = self._verify(descriptor['path'], descriptor['sha256'])
        with path.open('r', encoding='utf-8-sig') as stream:
            value = json.load(stream)
        require(isinstance(value, dict), 'registered metadata JSON object required')
        return value

    def _tensor(self, descriptor, purpose):
        import torch
        path = self._verify(descriptor['path'], descriptor['sha256'])
        with path.open('rb') as stream:
            value = torch.load(stream, map_location='cuda', weights_only=True)
        self._log(dict(operation='training_tensor_read', path=self._key(path),
                       sha256=descriptor['sha256'], numerical=True, accepted=True, purpose=purpose))
        self._guard()
        return value

    @staticmethod
    def _quality(data, rows, task, name):
        import torch
        require(isinstance(data, dict) and {'x', 'y', 'mass'} <= set(data), name + ' risk arrays missing')
        x, y, w = data['x'], data['y'], data['mass']
        require(all(isinstance(v, torch.Tensor) for v in (x, y, w)) and
                x.is_cuda and y.is_cuda and w.is_cuda and x.dtype == w.dtype == torch.float64 and
                y.dtype == torch.long and x.shape == (rows, 167) and y.shape == w.shape == (rows,) and
                bool(torch.isfinite(x).all()) and bool(torch.isfinite(w).all()) and bool((w > 0).all()) and
                bool(((y >= 0) & (y < 6)).all()), name + ' CUDA64 fixed training risk schema')
        require(abs(float(w.sum()) - 1.) <= 1e-12 and
                float((torch.nn.functional.one_hot(y, 6).to(w.dtype).T @ w - 1/6).abs().max()) <= 1e-12,
                name + ' total or six-class quality changed')
        if name in ('RR', 'SRC-RP0', 'SRC-RG0'):
            missing = torch.as_tensor(task['missing'], device=y.device, dtype=y.dtype)
            require(not bool(torch.isin(y[:48], missing).any()) and bool(torch.isin(y[48:], missing).all()),
                    name + ' original real-C/generated-U slot order changed')
        return x

    def load_bundle(self, task):
        entry = self._registered(task)
        import torch
        receipt = self._json(entry['bundle_complete'])
        require(receipt.get('passed') is True and receipt.get('task_id') == task['id'] and
                set(receipt.get('materials', [])) == set(DATASET_ROWS) and
                receipt.get('readout_t') == 4. and receipt.get('kappa') == 1.,
                'original accepted source-training bundle receipt scope changed')
        for name in ('bundle', 'bundle_metadata'):
            desc = entry[name]
            require(receipt.get('files', {}).get(self._key(desc['path'])) == desc['sha256'],
                    'bundle payload/sidecar must be direct certified receipt members')
        side = self._json(entry['bundle_metadata'])
        require(side.get('task_id') == task['id'] and side.get('readout_t') == 4. and
                side.get('sha256') == entry['bundle']['sha256'],
                'original source bundle sidecar identity changed')
        value = self._tensor(entry['bundle'], 'MPB1 original source/C training bundle only')
        require(isinstance(value, dict) and value.get('task_id') == task['id'] and
                set(value.get('datasets', {})) == set(DATASET_ROWS), 'training bundle belongs to another source scope')
        mu, scale = value['mu'], value['scale']
        require(isinstance(mu, torch.Tensor) and isinstance(scale, torch.Tensor) and
                mu.shape == scale.shape == (167,) and mu.is_cuda and scale.is_cuda and
                mu.dtype == scale.dtype == torch.float64 and bool(torch.isfinite(mu).all()) and
                bool(torch.isfinite(scale).all()) and bool((scale > 0).all()),
                'original frozen CUDA64 mean/scale invalid')
        for name, rows in DATASET_ROWS.items():
            self._quality(value['datasets'][name], rows, task, name)
        rr = value['datasets']['RR']
        for name in ('SRC-RP0', 'SRC-RG0'):
            data = value['datasets'][name]
            require(all(torch.equal(data[k][:48], rr[k][:48]) for k in ('x', 'y', 'mass')),
                    name + ' original true C rows differ from RR')
        basis = value['basis']
        require(isinstance(basis, dict) and basis.get('scope_id') == task['id'] and
                basis.get('input_dimensions') == 167 and basis.get('pairs') == 32 and
                isinstance(basis.get('h2'), (int, float)) and math.isfinite(float(basis['h2'])) and
                float(basis['h2']) > 0, 'historical fingerprint needs the original source basis/h2')
        # The authenticated tensor may contain additional producer diagnostics;
        # callers receive only the four risks and their historical coordinates.
        result = dict(task_id=task['id'], datasets=value['datasets'], mu=mu, scale=scale, basis=basis)
        if 't' in value:
            result['t'] = value['t']
        self._last_bundle = (task['id'], result)
        return result

    def load_reference(self, task, arm):
        entry = self._registered(task)
        require(arm in REFERENCE_ARMS, 'arbitrary arm or wider parameter capability denied')
        import torch
        endpoint = entry['references'][arm]
        require(endpoint.get('accepted') is True, 'old reference endpoint not accepted')
        model = dict(path=endpoint['path'], sha256=endpoint['sha256'])
        metadata = dict(path=endpoint['metadata_path'], sha256=endpoint['metadata_sha256'])
        side = self._json(metadata)
        metadata_audit = validate_reference_sidecar(task, arm, endpoint, side)
        self._log(dict(operation='historical_reference_metadata_authenticated',
                       source_task_id=task['id'], arm=arm, numerical=False,
                       metadata_path=metadata['path'], metadata_sha256=metadata['sha256'],
                       **metadata_audit))
        state = self._tensor(model, 'MPB1 selected accepted LR reference: ' + arm)
        require(isinstance(state, dict) and {'weight', 'bias'} <= set(state), 'LR reference arrays missing')
        w, b = state['weight'], state['bias']
        require(isinstance(w, torch.Tensor) and isinstance(b, torch.Tensor) and w.is_cuda and b.is_cuda and
                w.dtype == b.dtype == torch.float64 and w.shape == (6, 167) and b.shape == (6,) and
                bool(torch.isfinite(w).all()) and bool(torch.isfinite(b).all()),
                'old LR must be finite six-class CUDA64 parameters')
        require(self._last_bundle is not None and self._last_bundle[0] == task['id'],
                'authenticate the original task bundle before its parameter reuse')
        for key in ('mu', 'scale'):
            if key in state:
                require(torch.equal(state[key], self._last_bundle[1][key]), 'old model original coordinate mismatch: ' + key)
        # Preserve old arm/path/namespace and provenance. The owner registers
        # a new logical alias only after independent new-risk replay.
        return state, deepcopy(endpoint)


def synthetic():
    """Pure fake descriptors: prove narrow API and pre-I/O request rejection."""
    root = Path.cwd()
    tasks = []
    entries = {}
    fake_sha = 'a' * 64
    for i in range(120):
        tid = 'source/MPB1-synthetic-%03d' % i
        contents = ['synthetic-train-%02d' % j for j in range(18)]
        task = dict(id=tid, kind='source', sources=['synthetic-source-a', 'synthetic-source-b'],
            train_contents=contents, C_contents=contents[:12], U_contents=contents[12:],
            validation_contents=['synthetic-query-%d' % j for j in range(6)], missing=[2, 4],
            target='synthetic-pseudotarget', query_deployment='synthetic-pseudotarget',
            excluded_deployment='synthetic-actual-target')
        tasks.append(task)
        base = 'outputs/synthetic-closed-training/materials/' + tid + '/'
        desc = lambda name: dict(path=base + name, sha256=fake_sha)
        references = {}
        for arm in REFERENCE_ARMS:
            path = 'outputs/synthetic-closed-training/models/' + tid + '/' + arm + '.pt'
            references[arm] = dict(path=path, sha256=fake_sha, metadata_path=path[:-3]+'.json',
                metadata_sha256=fake_sha, accepted=True, source_task_id=tid)
        entries[tid] = dict(bundle=desc('bundle.pt'), bundle_complete=desc('complete.json'),
                            bundle_metadata=desc('bundle.json'), references=references)
    events = []; calls = []
    cfg = dict(source_tasks=tasks, entries=entries,
               query_entries={'must_not_be_retained': 'forbidden-query-metadata'},
               native={'must_not_be_retained': 'forbidden-native-metadata'})
    reader = TrainingReader(root, cfg, lambda: calls.append('guard'), events.append)
    missing = ['native_metadata', 'post_identity', 'query', 'load_post', 'load_labels',
               'load_query_post', 'load_query_pre', 'load_query_labels', 'load_parent_bridge', 'authorize', 'cfg']
    require(not any(hasattr(reader, name) for name in missing), 'wide public reader capability escaped')
    require(set(reader._entries[tasks[0]['id']]) == {'bundle', 'bundle_complete', 'bundle_metadata', 'references'},
            'wide cfg fields retained in a task entry')
    rejected = []
    def expect(name, callback):
        try:
            callback()
        except RuntimeError:
            rejected.append(name)
        else:
            raise RuntimeError('MPB1 synthetic unexpectedly accepted ' + name)
    # All requests below fail in task/arm validation, before any file open or
    # torch import/parameter decode. No valid read is attempted on fake paths.
    expect('unknown_task', lambda: reader.load_bundle(dict(tasks[0], id='source/not-registered')))
    expect('changed_query_members', lambda: reader.load_bundle(dict(tasks[0], validation_contents=['bad']*6)))
    expect('changed_source_deployments', lambda: reader.load_bundle(dict(tasks[0], sources=['wrong','other'])))
    expect('arbitrary_reference_arm', lambda: reader.load_reference(tasks[0], 'T-G'))
    for name in ('H-pre', 'H-post', 'source-query-pre', 'source-query-post', 'native', 'source-parent-bridge'):
        expect('forbidden_arm_'+name, lambda n=name: reader.load_reference(tasks[0], n))
    bad = deepcopy(cfg); key = tasks[0]['id']
    bad['entries'][key]['bundle']['path'] = 'outputs/forbidden/source-query-post.parquet'
    expect('query_payload_as_training_descriptor', lambda: TrainingReader(root, bad, lambda: None, events.append))
    bad = deepcopy(cfg); bad['entries'][key]['references']['T-P']['path'] = 'outputs/paired-flow-features.parquet'
    expect('native_payload_as_parameter', lambda: TrainingReader(root, bad, lambda: None, events.append))
    # Historical producer-type acceptance is pure metadata. A missing SPB1
    # internal parameter SHA is not the same as an existing incorrect SHA.
    endpoint = deepcopy(entries[key]['references']['T-P'])
    endpoint.update(origin_signature_kind='SPB1', origin_arm='MIX-P',
        parent_global_membership_checked=True,
        parent_global_membership=dict(path='outputs/same-parent-bridge-spb1/run-01/full/models-complete.json',
            sha256='b'*64, parameter_path=endpoint['path'], parameter_sha256=endpoint['sha256'],
            metadata_path=endpoint['metadata_path'], metadata_sha256=endpoint['metadata_sha256']))
    old_side = dict(task_id=key,arm='MIX-P',fingerprint='c'*64,optimizer=dict(accepted=True),
        mathematical_context=dict(version='SPB1-original-LR-v1',source_task_id=key,arm='MIX-P',
            beta=.5,lambda_x=.0025,t=4.,bias_regularized=False,bridge_sha256='d'*64),
        contract_sha256='e'*64,training_rows=480,
        original_risk=dict(accepted=True,row_count=480,dimensions=167,classes=6,
            lambda_x=.0025,lambda_F=None,t=4.,bias_regularized=False,max_gradient=1e-6,
            objective_replay_error=1e-13,gradient_replay_error=1e-13))
    positive = validate_reference_sidecar(tasks[0],'T-P',endpoint,old_side)
    require(positive['passed'] and not positive['model_parameter_SHA_internal'],
            'certified historical SPB1 no-internal-SHA format rejected')
    wrong = dict(old_side,sha256='f'*64)
    expect('present_wrong_internal_SHA_denied', lambda: validate_reference_sidecar(tasks[0],'T-P',endpoint,wrong))
    no_proof = dict(endpoint,parent_global_membership_checked=False)
    expect('missing_parent_direct_membership_denied',lambda:validate_reference_sidecar(tasks[0],'T-P',no_proof,old_side))
    wrong_proof=deepcopy(endpoint);wrong_proof['parent_global_membership']['metadata_sha256']='f'*64
    expect('wrong_parent_metadata_SHA_denied',lambda:validate_reference_sidecar(tasks[0],'T-P',wrong_proof,old_side))
    wrong_risk=deepcopy(old_side);wrong_risk['original_risk']['accepted']=False
    expect('unaccepted_SPB1_original_risk_denied',lambda:validate_reference_sidecar(tasks[0],'T-P',endpoint,wrong_risk))
    expect('missing_internal_SHA_on_RR_denied',lambda:validate_reference_sidecar(tasks[0],'T-RR',
        entries[key]['references']['T-RR'],dict(task_id=key,material='RR',optimizer=dict(accepted=True))))
    require(not events and not calls, 'synthetic rejection reached budgeted filesystem/numerical I/O')
    return dict(passed=True, registered_source_tasks=120, reference_arms=list(REFERENCE_ARMS),
        public_data_API=['load_bundle(task)', 'load_reference(task, arm)'],
        no_native_bridge_identity_query_capability=True, rejected_cases=rejected,
        SPB1_owned_no_internal_SHA_with_global_proof_accepted=True,
        existing_wrong_internal_SHA_always_rejected=True,
        filesystem_payload_reads=0, tensor_decodes=0, real_query_reads=0,
        real_numerical_reads=0, new_fits=0)
