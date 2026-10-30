"""MPB1 full-source post/label capabilities behind owned global barriers.

No historical reader, model loader, generator, training routine, native table,
H/pre reader, or arbitrary parquet endpoint is exposed.  Logging callbacks
receive one dictionary.  All hashes come from the already authorized resource
descriptors or this run's immutable global receipts.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath


OWN = 'outputs/mean-aligned-mixture-mpb1/run-01/full'
ARMS = ('T-RR', 'T-P', 'T-G', 'F-RR', 'F-P', 'F-G', 'S')
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
POST_COLUMNS = ['visit_id', *['Z167-POS_x%03d' % i for i in range(167)]]
LABEL_COLUMNS = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']
FORBIDDEN_PREDICTION_COLUMNS = {'truth', 'label', 'label_id', 'y', 'content_id', 'is_U', 'true_class'}


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1 FullReader: ' + message)


def fs(path):
    text = str(Path(path).absolute())
    if os.name == 'nt' and not text.startswith('\\\\?\\'):
        text = '\\\\?\\UNC\\' + text[2:] if text.startswith('\\\\') else '\\\\?\\' + text
    return Path(text)


def _digest(value):
    require(isinstance(value, str) and len(value) == 64
            and all(c in '0123456789abcdef' for c in value), 'canonical expected SHA256')
    return value


def _task_id(endpoint):
    tid = endpoint.get('source_task_id', endpoint.get('task_id'))
    require(isinstance(tid, str) and bool(tid), 'endpoint source task identity')
    if 'source_task_id' in endpoint and 'task_id' in endpoint:
        require(endpoint['source_task_id'] == endpoint['task_id'], 'conflicting endpoint task aliases')
    return tid


def expected_identities(task_ids):
    task_ids = list(task_ids)
    require(len(task_ids) == len(set(task_ids)) == 120, '120 unique registered task ids')
    return {(tid, arm) for tid in task_ids for arm in ARMS}


def validate_scope_header(receipt, task_ids, contract_sha):
    expected = set(task_ids)
    require(len(expected) == 120 and receipt.get('passed') is True
            and receipt.get('contract_sha256') == contract_sha,
            'accepted global receipt under the owned full contract')
    require(receipt.get('models') == 840 and receipt.get('source_tasks') == 120
            and len(receipt.get('source_task_ids', [])) == 120
            and set(receipt.get('source_task_ids', [])) == expected,
            'complete 120-task / 840-model global scope')


def validate_model_registry(receipt, task_ids):
    expected = expected_identities(task_ids)
    entries = receipt.get('endpoint_registry')
    require(isinstance(entries, list), 'global endpoint registry required')
    actual = [(_task_id(e), e.get('arm')) for e in entries]
    require(len(actual) == len(set(actual)) == 840 and set(actual) == expected,
            'all seven arms for all120 tasks, without duplicates or partial models')
    members = receipt.get('files')
    require(isinstance(members, dict), 'global parameter/sidecar direct member hashes')
    for endpoint in entries:
        require(endpoint.get('accepted') is True, 'unqualified model entered post gate')
        for field in ('risk_audit', 'optimizer'):
            if field in endpoint:
                require(endpoint[field].get('accepted') is True, 'model numerical qualification: ' + field)
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            require(isinstance(endpoint.get(pk), str) and bool(endpoint[pk]), 'endpoint member path')
            require(members.get(endpoint[pk]) == _digest(endpoint.get(hk)),
                    'endpoint parameter/sidecar lacks direct global SHA binding')
    return expected


def validate_prediction_header(receipt, task_ids, contract_sha, model_sha):
    validate_scope_header(receipt, task_ids, contract_sha)
    require(receipt.get('rows') == 20160 and receipt.get('labels_read') is False
            and receipt.get('models_complete_sha256') == model_sha,
            '20160 frozen unlabeled predictions tied to the accepted full model gate')


def validate_prediction_file_registry(receipt):
    """Authenticate exactly the owned 120-file prediction capability list."""
    entries = receipt.get('prediction_files')
    members = receipt.get('files')
    require(isinstance(entries, list) and len(entries) == 120
            and isinstance(members, dict), 'exactly120 owned prediction parquet members')
    names = []
    for entry in entries:
        name = entry.get('path') if isinstance(entry, dict) else entry
        require(isinstance(name, str) and '\\' not in name, 'canonical relative prediction member')
        parts = PurePosixPath(name).parts
        require(not PurePosixPath(name).is_absolute() and '..' not in parts
                and name.startswith(OWN + '/') and name.endswith('.parquet'),
                'prediction members must be confined to own/full')
        expected = _digest(members.get(name))
        if isinstance(entry, dict) and 'sha256' in entry:
            require(_digest(entry['sha256']) == expected, 'prediction descriptor SHA conflicts with global member')
        names.append(name)
    require(len(names) == len(set(names)), 'duplicate prediction parquet member')
    return names


def validate_prediction_identities(frame, task_ids):
    """Own result metadata only; never decode score columns or query labels."""
    task_column = 'source_task_id' if 'source_task_id' in frame else 'task_id'
    require({task_column, 'arm', 'visit_id'} <= set(frame), 'prediction identity metadata columns')
    if 'source_task_id' in frame and 'task_id' in frame:
        require(frame.source_task_id.eq(frame.task_id).all(), 'prediction task aliases differ')
    require(len(frame) == 20160 and not frame[[task_column, 'arm', 'visit_id']].isna().any().any(),
            'complete nonempty prediction identity projection')
    require(not frame.duplicated([task_column, 'arm', 'visit_id']).any(), 'duplicate physical prediction identity')
    observed = set(frame[[task_column, 'arm']].itertuples(index=False, name=None))
    require(observed == expected_identities(task_ids), 'all840 physical endpoint identities before labels')
    counts = frame.groupby([task_column, 'arm'], sort=False).size()
    require(len(counts) == 840 and counts.eq(24).all(), '24 visits per frozen model')
    visits = {}
    for tid, block in frame.groupby(task_column, sort=False):
        ids = set(block.visit_id.astype(str))
        require(len(ids) == 24 and all(ids), '24 unique nonempty source visits per task')
        for _, arm_rows in block.groupby('arm', sort=False):
            require(set(arm_rows.visit_id.astype(str)) == ids, 'common query visits for all seven arms')
        visits[tid] = ids
    return visits


def validate_post_frame(frame):
    import numpy as np
    require(list(frame) == POST_COLUMNS and len(frame) == 24 and frame.visit_id.is_unique
            and not frame.isna().any().any() and all(frame.visit_id.astype(str)),
            'strict24-visit post-only summary input')
    require(np.isfinite(frame[POST_COLUMNS[1:]].to_numpy(dtype=np.float64)).all(),
            'finite original raw167 post summaries')


class FullReader:
    def __init__(self, root, cfg, log, guard):
        require(callable(log) and callable(guard), 'explicit log(dict) and guard() callbacks')
        self.root = fs(root).resolve()
        self.cfg = deepcopy(cfg)
        self.log, self.guard = log, guard
        tasks = self.cfg.get('source_tasks', self.cfg.get('tasks'))
        require(isinstance(tasks, list), 'registered original source task list')
        self.tasks = {t['id']: t for t in tasks}
        require(len(tasks) == len(self.tasks) == 120, '120 exact source tasks')
        self.queries = self.cfg['query_entries']
        require(set(self.queries) == set(self.tasks), 'typed post/label capabilities for all registered tasks')
        require(tuple(self.cfg.get('labels', LABELS)) == LABELS, 'original six business labels')
        self.namespace = fs(self.root / OWN).resolve()
        self.contract_path = self.namespace / 'contract.json'
        if 'full_contract_path' in self.cfg:
            require(self._path(self.cfg['full_contract_path']) == self.contract_path, 'only owned full contract path')
        require(self.cfg.get('expected_models', 840) == 840
                and self.cfg.get('expected_predictions', 20160) == 20160, 'fixed full physical matrix')
        require(tuple(self.cfg.get('arms', ARMS)) == ARMS, 'fixed seven-arm MPB1 matrix')
        self._hashes = {}
        self._jsons = {}
        self._gates = {}
        self._post_visits = {}
        self._prediction_visits = {}

    def _path(self, value):
        p = Path(value)
        resolved = fs(p if p.is_absolute() else self.root / p).resolve()
        require(resolved.is_relative_to(self.root), 'path escapes authorized workspace')
        return resolved

    def _relative(self, value):
        return self._path(value).relative_to(self.root).as_posix()

    def _hash(self, value, expected=None):
        self.guard()
        p = self._path(value)
        require(p.is_file(), 'required immutable gate/capability is missing: ' + self._relative(p))
        stat = p.stat()
        stamp = (stat.st_size, stat.st_mtime_ns)
        key = self._relative(p)
        if key in self._hashes:
            old_stamp, actual = self._hashes[key]
            require(stamp == old_stamp, 'immutable accepted member changed: ' + key)
        else:
            h = hashlib.sha256()
            with p.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    self.guard()
                    h.update(block)
            actual = h.hexdigest()
            require(stamp == (p.stat().st_size, p.stat().st_mtime_ns), 'member changed during hash')
            self._hashes[key] = (stamp, actual)
            self.log(dict(operation='full_input_hash', numerical=False, accepted=True,
                          path=key, sha256=actual))
        if expected is not None:
            require(actual == _digest(expected), 'member SHA differs from certified authority: ' + key)
        return actual

    def _json(self, value, expected=None):
        p = self._path(value)
        digest = self._hash(p, expected)
        key = self._relative(p)
        if key not in self._jsons:
            with p.open('r', encoding='utf-8-sig') as stream:
                result = json.load(stream)
            require(isinstance(result, dict), 'JSON metadata object required')
            self._jsons[key] = result
            self.log(dict(operation='full_metadata_read', numerical=False, accepted=True,
                          path=key, sha256=digest))
        return self._jsons[key], digest

    def _contract(self):
        frozen, digest = self._json(self.contract_path)
        require(frozen.get('full_authorized') is True and frozen.get('actual_H_allowed') is False
                and frozen.get('source_query_pre_allowed') is False
                and frozen.get('target_U_training_numeric_allowed') is False,
                'full authorization or forbidden H/pre/U capability changed')
        tasks = frozen.get('source_tasks', frozen.get('tasks', []))
        require({t['id']: t for t in tasks} == self.tasks and frozen.get('query_entries') == self.queries,
                'immutable full contract and allowed source task/query descriptors differ')
        require(frozen.get('expected_models', 840) == 840
                and frozen.get('expected_predictions', 20160) == 20160,
                'immutable full matrix scope')
        require(tuple(frozen.get('arms', ARMS)) == ARMS, 'immutable seven-arm MPB1 scope')
        return digest

    def _prediction_members(self, receipt):
        import pandas as pd
        import pyarrow.parquet as pq
        names = validate_prediction_file_registry(receipt)
        frames, row_count = [], 0
        for name in names:
            path = self._path(name)
            require(path.is_relative_to(self.namespace) and name.endswith('.parquet')
                    and name in receipt['files'], 'prediction files must be direct own/full parquet members')
            self._hash(path, receipt['files'][name])
            table = pq.ParquetFile(path)
            columns = set(table.schema_arrow.names)
            require(not FORBIDDEN_PREDICTION_COLUMNS & columns, 'labels or semantic truth in unscored predictions')
            task_column = 'source_task_id' if 'source_task_id' in columns else 'task_id'
            require({task_column, 'arm', 'visit_id'} <= columns, 'own prediction identity schema')
            require(table.metadata.num_rows == 168, 'one task with seven24-visit arms per prediction parquet')
            row_count += table.metadata.num_rows
            wanted = [task_column, 'arm', 'visit_id']
            if {'source_task_id', 'task_id'} <= columns:
                wanted.append('task_id')
            projected = table.read(columns=wanted).to_pandas()
            require(projected[task_column].nunique(dropna=False) == 1,
                    'each owned prediction parquet must contain exactly one source task')
            frames.append(projected)
            self.log(dict(operation='own_prediction_identity_projection', numerical=False,
                          accepted=True, path=name, columns=wanted, rows=table.metadata.num_rows))
        require(row_count == 20160, 'prediction parquet footers total20160 required')
        self._prediction_visits = validate_prediction_identities(pd.concat(frames, ignore_index=True), self.tasks)
        for tid, ids in self._post_visits.items():
            require(ids == self._prediction_visits[tid], 'frozen predictions differ from actual source-post query ids')

    def _gate(self, path, kind):
        require(kind in ('models', 'predictions'), 'only owned model/prediction global gates')
        wanted = self.namespace / (kind + '-complete.json')
        require(self._path(path) == wanted, 'query gate must be exact own/full global receipt')
        contract_sha = self._contract()
        receipt, receipt_sha = self._json(wanted)
        cache = (receipt_sha, contract_sha)
        if kind in self._gates:
            require(self._gates[kind][0] == cache, 'accepted global gate changed')
            return self._gates[kind][1], receipt_sha
        validate_scope_header(receipt, self.tasks, contract_sha)
        if kind == 'models':
            validate_model_registry(receipt, self.tasks)
        else:
            _, model_sha = self._gate(self.namespace / 'models-complete.json', 'models')
            validate_prediction_header(receipt, self.tasks, contract_sha, model_sha)
        require(isinstance(receipt.get('files'), dict) and receipt['files'], 'global direct file hashes')
        for member, expected in receipt['files'].items():
            self._hash(member, expected)
        if kind == 'predictions':
            self._prediction_members(receipt)
        self._gates[kind] = (cache, receipt)
        self.log(dict(operation='own_global_barrier_read', numerical=False, accepted=True,
                      kind=kind, path=self._relative(wanted), sha256=receipt_sha,
                      contract_sha256=contract_sha, models=840, source_tasks=120))
        return receipt, receipt_sha

    def validate_models_barrier(self, path):
        return self._gate(path, 'models')

    def validate_predictions_barrier(self, path):
        return self._gate(path, 'predictions')

    def _task(self, value):
        tid = value if isinstance(value, str) else value['id']
        require(tid in self.tasks, 'unknown source task')
        task = self.tasks[tid]
        if not isinstance(value, str):
            require(value == task, 'caller changed registered source task')
        require(task.get('kind') == 'source' and len(task['sources']) == 2
                and task['target'] == task['query_deployment']
                and task['query_deployment'] not in task['sources']
                and task['excluded_deployment'] not in [*task['sources'], task['query_deployment']]
                and not set(task['train_contents']) & set(task['validation_contents']),
                'source-only global-content and deployment isolation')
        return tid, task

    def _table(self, value, kind, barrier):
        import pyarrow.parquet as pq
        tid, task = self._task(value)
        gate_kind = 'models' if kind == 'post' else 'predictions'
        _, barrier_sha = self._gate(barrier, gate_kind)
        columns = POST_COLUMNS if kind == 'post' else LABEL_COLUMNS
        entry = self.queries[tid][kind]
        payload, meta = entry['payload'], entry['metadata']
        require(payload.get('numerical') is True and payload.get('capability') == kind
                and entry.get('rows') == 24, 'typed original post/label capability')
        path = self._path(payload['path'])
        name = self._relative(path)
        require('/packages/source/' in '/' + name and '/' + tid + '/' in '/' + name
                and path.name == 'source-query-' + kind + '.parquet', 'exact certified source-query partition only')
        side, _ = self._json(meta['path'], meta['sha256'])
        require(side.get('role_id') == tid and side.get('kind') == 'source-query-' + kind
                and side.get('rows') == 24 and side.get('sha256') == payload['sha256']
                and set(columns) <= set(side.get('columns', [])), 'query producer role/type/rows/columns mismatch')
        self._hash(path, payload['sha256'])
        table = pq.ParquetFile(path)
        schema = set(table.schema_arrow.names)
        if kind == 'post':
            require(not FORBIDDEN_PREDICTION_COLUMNS & schema, 'post partition contains truth/semantic fields')
        require(set(columns) <= schema, 'missing certified query columns')
        frame = table.read(columns=columns).to_pandas()
        self.log(dict(operation='source_query_post' if kind == 'post' else 'source_query_label',
                      numerical=True, accepted=True, path=name, sha256=payload['sha256'],
                      source_task_id=tid, rows=len(frame), columns=columns,
                      barrier=self._relative(barrier), barrier_sha256=barrier_sha,
                      actual_H_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0))
        self.guard()
        return tid, task, frame

    def load_post(self, task, models_receipt_path):
        tid, _, frame = self._table(task, 'post', models_receipt_path)
        validate_post_frame(frame)
        ids = set(frame.visit_id.astype(str))
        if tid in self._post_visits:
            require(self._post_visits[tid] == ids, 'query source visit identity changed')
        self._post_visits[tid] = ids
        return frame

    def load_labels(self, task, predictions_receipt_path):
        import numpy as np
        tid, definition, frame = self._table(task, 'label', predictions_receipt_path)
        truth = frame.label_id.map(dict(zip(LABELS, range(6))))
        require(list(frame) == LABEL_COLUMNS and len(frame) == 24 and frame.visit_id.is_unique
                and not frame.isna().any().any() and truth.notna().all()
                and set(frame.content_id) == set(definition['validation_contents'])
                and not set(frame.content_id) & set(definition['train_contents'])
                and frame.groupby('content_id').size().eq(4).all()
                and set(frame.protocol) == {definition['query_deployment']}
                and set(truth) == set(range(6)) and frame.is_U.isin([True, False]).all()
                and int(frame.is_U.sum()) == 8
                and np.array_equal(frame.is_U.to_numpy(bool), np.isin(truth, definition['missing'])),
                'whole-content six-class source labels and C/U membership')
        require(set(frame.visit_id.astype(str)) == self._prediction_visits[tid],
                'postsealed source labels differ from complete prediction visits')
        return frame


def synthetic():
    """Artificial metadata/identity tests only, without files or production I/O."""
    import pandas as pd
    import numpy as np
    tids = ['source/MPB1-synthetic-%03d' % i for i in range(120)]
    contract_sha, model_sha = '0'*64, '1'*64
    model = dict(passed=True, source_tasks=120, source_task_ids=tids, models=840,
                 contract_sha256=contract_sha, endpoint_registry=[], files={})
    for tid, arm in sorted(expected_identities(tids)):
        prefix = 'outputs/mean-aligned-mixture-mpb1/run-01/tasks/' + tid + '/models/' + arm
        entry = dict(task_id=tid, arm=arm, accepted=True, path=prefix+'.pt', sha256='2'*64,
                     metadata_path=prefix+'.json', metadata_sha256='3'*64,
                     risk_audit=dict(accepted=True))
        model['endpoint_registry'].append(entry)
        model['files'].update({entry['path']: entry['sha256'], entry['metadata_path']: entry['metadata_sha256']})
    validate_scope_header(model, tids, contract_sha)
    validate_model_registry(model, tids)
    prediction = dict(passed=True, source_tasks=120, source_task_ids=tids, models=840,
                      rows=20160, labels_read=False, contract_sha256=contract_sha,
                      models_complete_sha256=model_sha, prediction_files=[], files={})
    for i, tid in enumerate(tids):
        name = OWN + '/predictions/task-%03d.parquet' % i
        prediction['prediction_files'].append(dict(path=name, sha256='6'*64))
        prediction['files'][name] = '6'*64
    validate_prediction_header(prediction, tids, contract_sha, model_sha)
    validate_prediction_file_registry(prediction)
    negatives = 0
    def rejected(fn):
        nonlocal negatives
        try:
            fn()
        except RuntimeError:
            negatives += 1
            return
        raise RuntimeError('MPB1 FullReader synthetic invalid case unexpectedly accepted')
    for modify in ('partial', 'duplicate', 'unaccepted', 'model_hash', 'sidecar_hash'):
        bad = deepcopy(model)
        if modify == 'partial': bad['endpoint_registry'].pop()
        if modify == 'duplicate': bad['endpoint_registry'][-1] = deepcopy(bad['endpoint_registry'][0])
        if modify == 'unaccepted': bad['endpoint_registry'][0]['accepted'] = False
        if modify == 'model_hash': bad['endpoint_registry'][0]['sha256'] = '4'*64
        if modify == 'sidecar_hash': del bad['files'][bad['endpoint_registry'][0]['metadata_path']]
        rejected(lambda bad=bad: validate_model_registry(bad, tids))
    for key, value in [('rows', 20159), ('labels_read', True), ('models_complete_sha256', '4'*64)]:
        bad = dict(prediction, **{key:value})
        rejected(lambda bad=bad: validate_prediction_header(bad,tids,contract_sha,model_sha))
    rejected(lambda: validate_scope_header(dict(model,contract_sha256='5'*64),tids,contract_sha))
    for modify in ('partial', 'duplicate', 'outside', 'missing_hash', 'descriptor_hash'):
        bad = deepcopy(prediction)
        if modify == 'partial': bad['prediction_files'].pop()
        if modify == 'duplicate': bad['prediction_files'][-1] = deepcopy(bad['prediction_files'][0])
        if modify == 'outside': bad['prediction_files'][0]['path'] = 'outputs/legacy/query.parquet'
        if modify == 'missing_hash': del bad['files'][bad['prediction_files'][0]['path']]
        if modify == 'descriptor_hash': bad['prediction_files'][0]['sha256'] = '7'*64
        rejected(lambda bad=bad: validate_prediction_file_registry(bad))
    identities = pd.DataFrame([dict(task_id=tid, arm=arm, visit_id=tid+'/visit-%02d'%visit)
                               for tid in tids for arm in ARMS for visit in range(24)])
    ids = validate_prediction_identities(identities,tids)
    rejected(lambda: validate_prediction_identities(identities.iloc[:-1],tids))
    duplicated = identities.copy();duplicated.iloc[-1] = duplicated.iloc[-2]
    rejected(lambda: validate_prediction_identities(duplicated,tids))
    wrong_arm = identities.copy();wrong_arm.loc[0,'arm'] = 'old-foreign-arm'
    rejected(lambda: validate_prediction_identities(wrong_arm,tids))
    different_visit = identities.copy();different_visit.loc[0,'visit_id'] = 'foreign-visit'
    rejected(lambda: validate_prediction_identities(different_visit,tids))
    post = pd.DataFrame(np.zeros((24,167)),columns=POST_COLUMNS[1:])
    post.insert(0,'visit_id',['synthetic-visit-%02d'%i for i in range(24)])
    validate_post_frame(post)
    bad = post.assign(label_id='forbidden')
    rejected(lambda:validate_post_frame(bad))
    bad_finite = post.copy();bad_finite.iloc[0,1] = np.inf
    rejected(lambda:validate_post_frame(bad_finite))
    require(len(ids)==120 and negatives==20,'all synthetic scope/duplicate/SHA/semantic negatives checked')
    return dict(passed=True, synthetic=True, production_reads=0, model_loads=0, new_training=0,
                source_tasks=120, models=840, prediction_rows=20160, arms=list(ARMS),
                partial_and_duplicate_rejected=True, parameter_and_sidecar_SHA_binding=True,
                post_only_schema=True, predictions_before_labels=True, negative_cases=negatives,
                arbitrary_legacy_reader_inherited=False, own_full_prediction_members_required=True)
