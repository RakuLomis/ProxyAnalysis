"""OSC1 full-source query capabilities with the new 32-variant global gates.

Training methods delegate to the already authenticated pilot reader.  Query
post and label methods never delegate to WVI1's different model-matrix gate.
The only numerical query paths are immutable descriptors in query_entries;
there is no H, query-pre, native-table or target-U reader in this module.
"""
from __future__ import annotations

from pathlib import Path
import json

import common

SEEDS = (2026102701, 2026102702, 2026102703)
GENERATED = ('SRC-RP0', 'SRC-RG0')
REFERENCES = ('RR', 'S')
DESIGNS = ('O', 'BW', 'TC')
POST_COLUMNS = ['visit_id', *['Z167-POS_x%03d' % i for i in range(167)]]
LABEL_COLUMNS = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']


def _require(ok, message):
    common.require(ok, 'OSC1 FullReader: ' + message)


def expected_identities(task_ids):
    """Exactly 32 physical variants per registered source task."""
    result = set()
    for tid in task_ids:
        for material in GENERATED:
            for design in DESIGNS:
                result.add((tid, material, design, 'L', 0))
                for seed in SEEDS:
                    result.add((tid, material, design, 'F', seed))
        for material in REFERENCES:
            result.add((tid, material, 'O', 'L', 0))
            for seed in SEEDS:
                result.add((tid, material, 'O', 'F', seed))
    return result


def validate_model_registry(receipt, task_ids):
    """Metadata-only identity and direct model/sidecar SHA binding checks."""
    expected = expected_identities(task_ids)
    entries = receipt.get('endpoint_registry')
    _require(isinstance(entries, list), 'global model endpoint registry missing')
    observed = [(v['source_task_id'], v['material'], v['design'], v['rule'],
                 int(v.get('seed') or 0)) for v in entries]
    _require(len(observed) == len(expected) == 3840 and
             len(set(observed)) == 3840 and set(observed) == expected,
             '3840 exact O/BW/TC L/F source endpoint identities required')
    files = receipt.get('files', {})
    for endpoint in entries:
        _require(endpoint.get('accepted') is True,
                 'unaccepted endpoint entered the global query gate')
        if 'optimizer' in endpoint:
            _require(endpoint['optimizer'].get('accepted') is True,
                     'endpoint optimizer acceptance missing')
        for path_key, sha_key in [('path', 'sha256'), ('metadata_path', 'metadata_sha256')]:
            _require(isinstance(endpoint.get(path_key), str) and
                     isinstance(endpoint.get(sha_key), str) and
                     files.get(endpoint[path_key]) == endpoint[sha_key],
                     'endpoint parameter/sidecar not bound by global receipt')
    return expected


def validate_scope_header(receipt, task_ids, contract_sha):
    _require(receipt.get('passed') is True and receipt.get('contract_sha256') == contract_sha,
             'global receipt not accepted under the immutable full contract')
    _require(receipt.get('source_tasks') == 120 and receipt.get('models') == 3840 and
             len(receipt.get('source_task_ids', [])) == 120 and
             set(receipt.get('source_task_ids', [])) == set(task_ids),
             'full 120-task/3840-model barrier scope required')


def validate_prediction_header(receipt, task_ids, contract_sha, models_sha):
    validate_scope_header(receipt, task_ids, contract_sha)
    _require(receipt.get('rows') == 92160 and receipt.get('labels_read') is False and
             receipt.get('models_complete_sha256') == models_sha,
             'all 92160 predictions must be sealed before any query label')


class FullReader:
    def __init__(self, root, cfg, base_reader, log=None, guard=None):
        self.root = common.fs(root).resolve()
        _require(self.root == common.fs(common.ROOT).resolve(), 'workspace differs from the owning runtime')
        self.cfg = cfg
        self._base = base_reader
        self.log = log or (lambda row: None)
        self.guard = guard or common.guard
        tasks = cfg.get('source_tasks', cfg.get('tasks', []))
        self.task_by_id = {t['id']: t for t in tasks}
        _require(len(tasks) == len(self.task_by_id) == 120,
                 'original 120 source tasks must be unique')
        _require(tuple(map(int, cfg.get('science_seeds', cfg.get('seeds', SEEDS)))) == SEEDS,
                 'three original frozen spectral seeds required')
        _require(set(cfg['query_entries']) == set(self.task_by_id),
                 'query capabilities must cover exactly the registered tasks')
        self.namespace = common.fs(common.OUT / 'full').resolve()
        self.contract_path = self.namespace / 'contract.json'
        self._gates = {}
        self._post_visits = {}

    # Do not use __getattr__: that could accidentally expose the inherited
    # WVI1 query methods or an arbitrary parquet decoder as a public capability.
    def load_bundle(self, taskid):
        _require(taskid in self.task_by_id, 'unknown training task')
        return self._base.load_bundle(taskid)

    def load_reference(self, taskid, material, rule, seed=0):
        _require(taskid in self.task_by_id, 'unknown reference training task')
        return self._base.load_reference(taskid, material, rule, seed)

    load_model = load_reference

    def reference_entry(self, taskid, material, rule, seed=0):
        _require(taskid in self.task_by_id, 'unknown training reference metadata task')
        return self._base.reference_entry(taskid, material, rule, seed)

    def read_feature_moments(self, taskid):
        _require(taskid in self.task_by_id, 'unknown feature-moment training task')
        return self._base.read_feature_moments(taskid)

    def read_score_moments(self, taskid):
        _require(taskid in self.task_by_id, 'unknown score-moment training task')
        return self._base.read_score_moments(taskid)

    def _key(self, path):
        target = Path(path)
        target = common.fs(target if target.is_absolute() else self.root / target).resolve()
        _require(target.is_relative_to(self.root), 'path escapes the workspace')
        return target.relative_to(self.root).as_posix()

    def _hash(self, path, expected=None):
        self.guard()
        path = common.fs(path)
        _require(path.is_file(), 'required immutable source is missing: ' + self._key(path))
        if expected is not None:
            common.checked(path, expected, 'OSC1 full immutable gate member')
            return expected
        result = common.sha(path)
        self.guard()
        return result

    def _full_contract(self):
        self.guard()
        digest = self._hash(self.contract_path)
        frozen = common.read(self.contract_path)
        _require(frozen.get('full_authorized') is True,
                 'full source experiment must be explicitly authorized')
        _require(frozen.get('actual_H_allowed') is False and
                 frozen.get('source_query_pre_allowed') is False and
                 frozen.get('target_U_training_numeric_allowed', frozen.get('target_U_training_allowed')) is False,
                 'forbidden H/pre/U capabilities changed')
        tasks = frozen.get('source_tasks', frozen.get('tasks', []))
        _require({v['id']: v for v in tasks} == self.task_by_id,
                 'in-memory source-task members differ from the immutable full contract')
        _require(frozen.get('query_entries') == self.cfg.get('query_entries'),
                 'query descriptors differ from the immutable full contract')
        return frozen, digest

    def _prediction_members(self, receipt):
        """Read only file footers to independently count the sealed rows."""
        import pyarrow.parquet as pq
        values = receipt.get('prediction_files')
        if values is None:
            single = receipt.get('prediction_path', receipt.get('predictions_path'))
            values = [single] if single else None
        _require(isinstance(values, list) and len(values) > 0,
                 'prediction parquet member list missing from global prediction gate')
        keys = [self._key(v['path'] if isinstance(v, dict) else v) for v in values]
        _require(len(set(keys)) == len(keys), 'prediction member listed more than once')
        rows = 0
        for key in keys:
            _require(key in receipt['files'] and key.endswith('.parquet') and
                     (self.root / key).resolve().is_relative_to(self.namespace),
                     'prediction member must be a direct own-full parquet seal member')
            path = self.root / key
            self._hash(path, receipt['files'][key])
            footer = pq.ParquetFile(common.fs(path))
            names = set(footer.schema_arrow.names)
            _require(not names.intersection({'truth', 'label_id', 'y', 'content_id', 'is_U'}),
                     'pre-score prediction table contains truth/semantic fields')
            rows += footer.metadata.num_rows
        _require(rows == 92160, 'sealed prediction parquet footers do not total 92160 rows')
        return keys

    def _gate(self, path, kind):
        """No model tensor or query value is opened by this metadata gate."""
        _require(kind in ('models', 'predictions'), 'unknown query gate kind')
        wanted = self.namespace / (kind + '-complete.json')
        _require(self._key(path) == self._key(wanted),
                 'only this OSC1 full global barrier may open query capabilities')
        _, contract_sha = self._full_contract()
        barrier_sha = self._hash(wanted)
        key = (barrier_sha, contract_sha)
        if kind in self._gates and self._gates[kind][0] == key:
            return self._gates[kind][1], barrier_sha
        receipt = common.read(wanted)
        validate_scope_header(receipt, self.task_by_id, contract_sha)
        if kind == 'models':
            validate_model_registry(receipt, self.task_by_id)
        else:
            _, models_sha = self._gate(self.namespace / 'models-complete.json', 'models')
            validate_prediction_header(receipt, self.task_by_id, contract_sha, models_sha)
        for member, expected in receipt.get('files', {}).items():
            self._hash(self.root / self._key(member), expected)
        if kind == 'predictions':
            self._prediction_members(receipt)
        self.log(dict(operation='own_barrier_read', numerical=False, accepted=True,
                      path=self._key(wanted), sha256=barrier_sha, kind=kind,
                      contract_sha256=contract_sha, expected_models=3840,
                      expected_source_tasks=120))
        self._gates[kind] = (key, receipt)
        return receipt, barrier_sha

    def validate_models_barrier(self, models_barrier):
        return self._gate(models_barrier, 'models')

    def validate_predictions_barrier(self, predictions_barrier):
        return self._gate(predictions_barrier, 'predictions')

    def _task(self, taskid):
        _require(taskid in self.task_by_id, 'unknown source query task')
        task = self.task_by_id[taskid]
        _require(task['kind'] == 'source' and len(task['sources']) == 2 and
                 task['target'] == task['query_deployment'] and
                 task['query_deployment'] not in task['sources'] and
                 task['excluded_deployment'] not in [*task['sources'], task['query_deployment']] and
                 set(task['train_contents']).isdisjoint(task['validation_contents']),
                 'source-only deployment/content isolation failed')
        return task

    def _gated_table(self, taskid, kind, columns, barrier):
        import pyarrow.parquet as pq
        self._task(taskid)
        gatekind = 'models' if kind == 'post' else 'predictions'
        _, barrier_sha = self._gate(barrier, gatekind)
        entry = self.cfg['query_entries'][taskid][kind]
        descriptor = entry['payload']
        phase = 'post' if kind == 'post' else 'label'
        _require(descriptor.get('numerical') is True and descriptor.get('capability') == phase and
                 int(entry['rows']) == 24,
                 'typed fixed query capability/size mismatch')
        key = self._key(descriptor['path'])
        name = 'source-query-' + kind
        _require('/packages/source/' in '/' + key and Path(key).name == name + '.parquet' and
                 '/'+taskid+'/' in '/'+key,
                 'query path is not the certified exact source partition')
        meta = entry['metadata']
        self._hash(self.root / meta['path'], meta['sha256'])
        side = common.read(self.root / meta['path'])
        _require(side['role_id'] == taskid and side['kind'] == name and side['rows'] == 24 and
                 side['sha256'] == descriptor['sha256'] and set(columns) <= set(side['columns']),
                 'query producer sidecar/source/task/schema mismatch')
        self._hash(self.root / key, descriptor['sha256'])
        table = pq.ParquetFile(common.fs(self.root / key))
        schema = set(table.schema_arrow.names)
        if kind == 'post':
            _require(not schema.intersection({'truth', 'label_id', 'y', 'content_id', 'is_U'}),
                     'post inference partition contains semantic labels')
        _require(set(columns) <= schema, 'required frozen query columns missing')
        frame = table.read(columns=columns).to_pandas()
        self.log(dict(operation='source_query_post' if kind == 'post' else 'source_query_label',
                      numerical=True, accepted=True, path=key, sha256=descriptor['sha256'],
                      source_task_id=taskid, rows=len(frame), columns=columns,
                      barrier=self._key(barrier), barrier_sha256=barrier_sha,
                      purpose='OSC1 after-own-full-'+gatekind+'-barrier'))
        self.guard()
        return frame

    def load_query_post(self, taskid, models_barrier):
        import numpy as np
        frame = self._gated_table(taskid, 'post', POST_COLUMNS, models_barrier)
        _require(len(frame) == 24 and frame.visit_id.is_unique and not frame.isna().any().any(),
                 'post-only query must have 24 distinct complete visits')
        frame = frame.rename(columns={name: 'x%03d' % i for i, name in enumerate(POST_COLUMNS[1:])})
        _require(list(frame) == ['visit_id', *['x%03d' % i for i in range(167)]] and
                 np.isfinite(frame.iloc[:, 1:].to_numpy(float)).all(),
                 'post-only 167-dimensional inference schema failed')
        self._post_visits[taskid] = set(frame.visit_id.astype(str))
        return frame

    def load_query_labels(self, taskid, predictions_barrier):
        import numpy as np
        task = self._task(taskid)
        frame = self._gated_table(taskid, 'label', LABEL_COLUMNS, predictions_barrier)
        labels = self.cfg['labels']; y = frame.label_id.map(dict(zip(labels, range(6))))
        _require(len(frame) == 24 and frame.visit_id.is_unique and
                 not frame.isna().any().any() and y.notna().all() and
                 set(frame.content_id) == set(task['validation_contents']) and
                 set(frame.content_id).isdisjoint(task['train_contents']) and
                 frame.groupby('content_id').size().eq(4).all() and
                 set(frame.protocol) == {task['query_deployment']} and set(y) == set(range(6)) and
                 int(frame.is_U.sum()) == 8 and
                 np.array_equal(frame.is_U.to_numpy(bool), np.isin(y, task['missing'])),
                 'sealed source labels violate task/content/visit/6-class/C-U membership')
        if taskid in self._post_visits:
            _require(set(frame.visit_id.astype(str)) == self._post_visits[taskid],
                     'post-only prediction and postsealed label visits differ')
        return frame


def synthetic_metadata_checks():
    """Pure metadata mocks: no file, decoder, model, tensor or real-label read."""
    from copy import deepcopy
    tids = ['synthetic-source-%03d' % i for i in range(120)]
    expected = expected_identities(tids)
    registry = []; files = {}
    digest = 'a' * 64
    for j, ident in enumerate(sorted(expected)):
        tid, material, design, rule, seed = ident
        path = 'synthetic-models/m%04d.pt' % j; side = path[:-3] + '.json'
        registry.append(dict(source_task_id=tid, material=material, design=design, rule=rule,
                             seed=seed, path=path, sha256=digest, metadata_path=side,
                             metadata_sha256=digest, accepted=True, optimizer=dict(accepted=True)))
        files[path] = files[side] = digest
    receipt = dict(passed=True, contract_sha256=digest, source_tasks=120, source_task_ids=tids,
                   models=3840, endpoint_registry=registry, files=files)
    validate_scope_header(receipt, tids, digest)
    validate_model_registry(receipt, tids)
    rejected = []
    for name, mutate in [
        ('missing_endpoint', lambda r: r['endpoint_registry'].pop()),
        ('duplicate_endpoint', lambda r: r['endpoint_registry'].__setitem__(0, r['endpoint_registry'][1])),
        ('old_WVI_design', lambda r: r['endpoint_registry'][0].__setitem__('design', 'W50')),
        ('unaccepted_endpoint', lambda r: r['endpoint_registry'][0].__setitem__('accepted', False)),
        ('unbound_model_sha', lambda r: r['files'].__setitem__(r['endpoint_registry'][0]['path'], 'b'*64)),
        ('incomplete_scope', lambda r: r.__setitem__('source_tasks', 119)),
        ('wrong_contract', lambda r: r.__setitem__('contract_sha256', 'b'*64)),
    ]:
        bad = deepcopy(receipt); mutate(bad)
        try:
            validate_scope_header(bad, tids, digest); validate_model_registry(bad, tids)
        except RuntimeError:
            rejected.append(name)
        else:
            raise RuntimeError('OSC1 FullReader synthetic unexpectedly accepted: ' + name)
    pred = dict(receipt, rows=92160, labels_read=False, models_complete_sha256='c'*64)
    validate_prediction_header(pred, tids, digest, 'c'*64)
    for name, field, value in [('premature_labels', 'labels_read', True),
                              ('incomplete_predictions', 'rows', 92159),
                              ('wrong_model_barrier', 'models_complete_sha256', 'd'*64)]:
        bad = dict(pred); bad[field] = value
        try:
            validate_prediction_header(bad, tids, digest, 'c'*64)
        except RuntimeError:
            rejected.append(name)
        else:
            raise RuntimeError('OSC1 FullReader synthetic unexpectedly accepted: ' + name)
    return dict(passed=True, expected_tasks=120, variants_per_task=32, model_endpoints=3840,
                prediction_rows=92160, rejected_cases=rejected, numerical_decodes=0,
                new_fits=0, real_query_post_reads=0, real_query_label_reads=0)
