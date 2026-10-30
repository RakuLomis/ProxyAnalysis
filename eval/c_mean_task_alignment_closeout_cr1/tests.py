"""Pure-stdlib synthetic collision and closeout-interface tests.

All writes are confined to the caller's new synthetic work directory. No
scientific module, training procedure, real model or traffic array is loaded.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

from interfaces import coordinator_record, progress_record
from patch import load


def _encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+'.synthetic.tmp')
    with temp.open('wb') as stream:
        stream.write(_encoded(value)+b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


class _Journal:
    def __init__(self, directory):
        self.path = Path(directory)/'synthetic-journal.jsonl'
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            raise RuntimeError('Synthetic journal already exists; never overwrite a prior test')
        self.count = 0
        self.previous = '0'*64

    def append(self, event):
        material = dict(id=self.count+1, prev_hash=self.previous, event=deepcopy(event))
        digest = hashlib.sha256(_encoded(material)).hexdigest()
        record = dict(material, hash=digest)
        with self.path.open('ab') as stream:
            stream.write(_encoded(record)+b'\n')
            stream.flush()
            os.fsync(stream.fileno())
            end = stream.tell()
        self.count += 1
        receipt = dict(event_id=self.count, entry_hash=digest, byte_end=end,
                       durably_committed=True, journal_path=str(self.path))
        self.previous = digest
        return receipt

    def verify(self, receipt):
        try:
            raw = self.path.read_bytes()
            if not raw.endswith(b'\n') or receipt['byte_end'] != len(raw):
                return False
            previous = '0'*64
            rows = raw.splitlines()
            for index, line in enumerate(rows, 1):
                record = json.loads(line)
                digest = record.pop('hash')
                if (record['id'] != index or record['prev_hash'] != previous or
                        hashlib.sha256(_encoded(record)).hexdigest() != digest):
                    return False
                previous = digest
            return (receipt['event_id'] == len(rows) and receipt['entry_hash'] == previous and
                    receipt['durably_committed'] is True)
        except (OSError, KeyError, ValueError, TypeError):
            return False


def run(root, workdir):
    root, workdir = Path(root).resolve(), Path(workdir).resolve()
    base = root/'outputs/c-mean-task-alignment-20261020'
    prohibited = [root/'eval', root/'Datasets', root/'plan', base/'run-01', base/'rr1-01',
        base/'rr1-c1-01', base/'rr1-it1-01', base/'full-rr2-01', base/'full-rr2-r1-01']
    prohibited += list(base.glob('it1-rr1-*'))
    if workdir == root or not workdir.is_relative_to(root) or any(
            workdir == p.resolve() or workdir.is_relative_to(p.resolve()) for p in prohibited):
        raise RuntimeError('Synthetic tests require a new workspace-local nonhistorical directory')
    workdir.mkdir(parents=True, exist_ok=True)
    cases = []
    def check(name, condition, **details):
        if not condition:
            raise AssertionError(name)
        cases.append(dict(name=name, passed=True, **details))
    def rejects(name, function, errors=(TypeError, ValueError)):
        try:
            function()
        except errors as exc:
            check(name, True, exception=type(exc).__name__)
        else:
            raise AssertionError('Expected rejection: '+name)

    fixed = dict(stage='synthetic', pid=123, unix=1000., continuation_seconds=2.,
                 activity_seconds=25., pilot_seconds=20.)
    fields = dict(activity_seconds=24., stage='worker-stage', pid=999, unix=900.,
                  continuation_seconds=1., nested={'items':[1, 2]}, role_id='synthetic/role')
    source = deepcopy(fields)
    record = progress_record(fields, **fixed)
    check('progress_canonical_headers_win', all(record[k] == v for k, v in fixed.items()))
    check('progress_all_reported_fields_preserved', record['reported_fields'] == source)
    check('progress_noncolliding_top_fields_retained', record['role_id'] == fields['role_id'])
    check('progress_input_unchanged', fields == source)
    record['reported_fields']['nested']['items'].append(3)
    check('progress_nested_output_independent', fields == source)
    check('progress_empty_fields', progress_record({}, **fixed)['reported_fields'] == {})
    check('progress_reported_fields_source_key_preserved',
          progress_record({'reported_fields':{'source':True}}, **fixed)['reported_fields'] ==
          {'reported_fields':{'source':True}})
    rejects('progress_reserved_header_rejected', lambda: progress_record({}, reported_fields={}))
    for value in [True, False]:
        original = dict(type='worker_error', activity_seconds=3., cumulative_snapshot=value,
                        observed={'synthetic_only':True, 'events':[{'nested':[1, 2]}]})
        before = deepcopy(original)
        event = coordinator_record(original, activity_seconds=40.)
        check('coordinator_snapshot_'+str(value), event['cumulative_snapshot'] is value)
        check('coordinator_parent_clock_'+str(value), event['activity_seconds'] == 40. and
              event['reported_worker_message']['activity_seconds'] == 3.)
        check('coordinator_input_unchanged_'+str(value), original == before)
        check('coordinator_strict_roundtrip_'+str(value), json.loads(_encoded(event)) == event)
    check('coordinator_missing_snapshot_defaults_false',
          coordinator_record({'type':'worker_done'}, activity_seconds=40.)['cumulative_snapshot'] is False)
    for value in [1, 0, 'true', 'false', None, []]:
        rejects('coordinator_nonbool_snapshot_'+repr(value),
                lambda value=value: coordinator_record({'cumulative_snapshot':value}, activity_seconds=40.))
    original = {'type':'synthetic', 'reported_worker_message':{'old':'value'}, 'extra':[1, {'x':2}]}
    check('coordinator_reserved_message_field_retained_in_original',
          coordinator_record(original, activity_seconds=40.)['reported_worker_message'] == original)
    for value in [float('nan'), float('inf'), float('-inf')]:
        rejects('progress_nonfinite_'+repr(value), lambda value=value: progress_record({'value':value}, **fixed))
        rejects('coordinator_nonfinite_field_'+repr(value),
                lambda value=value: coordinator_record({'value':value}, activity_seconds=40.))
        rejects('coordinator_nonfinite_clock_'+repr(value),
                lambda value=value: coordinator_record({}, activity_seconds=value))
    for value in [True, -1., '40']:
        rejects('coordinator_invalid_clock_'+repr(value),
                lambda value=value: coordinator_record({}, activity_seconds=value))

    writes, callbacks, checkpoints = [], [], []
    synthetic_out = workdir/'fake-output'
    def safe_write(path, value):
        path = Path(path).resolve()
        if not path.is_relative_to(workdir):
            raise RuntimeError('Synthetic write escaped its workdir')
        _write(path, value)
        writes.append((path, deepcopy(value)))
    progress_environment = dict(OUT=synthetic_out, os=SimpleNamespace(getpid=lambda:123),
        time=SimpleNamespace(time=lambda:1000.), continuation_elapsed=lambda:2.,
        elapsed=lambda:25., pilot_elapsed=lambda:20., write=safe_write,
        PROGRESS_CALLBACK=lambda name, fields: callbacks.append((name, deepcopy(fields))),
        cost_checkpoint=lambda name: checkpoints.append(name), print=lambda *a, **kw:None)
    coordinator_environment = dict(OUT=synthetic_out, ROOT=root, RUN_ID='CR1-synthetic-only',
        activity=lambda:40., write_json=safe_write,
        require=lambda value, message: None if value else (_ for _ in ()).throw(RuntimeError(message)),
        time=SimpleNamespace(time_ns=lambda:1))
    compiled = load(root, progress_environment, coordinator_environment)
    old_hashes = compiled['proof']['source_sha256']
    rejects('sealed_old_progress_collision_reproduced',
            lambda: compiled['old_progress']('CMA1_completed', activity_seconds=24.), (TypeError,))
    compiled['new_progress']('CMA1_completed', activity_seconds=24.)
    check('new_compiled_progress_callback_and_clock',
          writes[-1][1]['activity_seconds'] == 25. and
          writes[-1][1]['reported_fields']['activity_seconds'] == 24. and
          callbacks[-1] == ('CMA1_completed', {'activity_seconds':24.}) and
          checkpoints[-1] == 'CMA1_completed')

    class FakeSupervisor:
        def __init__(self, name):
            self.journal = _Journal(workdir/name)
            self.receipt_verifier = self.journal
            self.audit_events = 0
            self.receipts = []
            self.phase = None
            self.stop_reason = None
            self.failure = None
            self.state = 'synthetic'
            self.worker_done = False
            self.checkpoints = []
        def validate_observed(self, observed):
            if observed.get('synthetic_only') is not True:
                raise RuntimeError('Only synthetic API events are permitted in interface tests')
        def sealed(self, relative):
            return relative in {'outer/scores/complete.json', 'source/scores/complete.json'}
        def checkpoint(self, name):
            self.checkpoints.append(name)

    error_message = dict(type='worker_error', reason='synthetic known collision',
        error_type='TypeError', observed={'synthetic_only':True}, cumulative_snapshot=True)
    old_fake = FakeSupervisor('old-collision')
    rejects('sealed_old_coordinator_collision_reproduced',
            lambda: compiled['old_handle'](old_fake, deepcopy(error_message)), (TypeError,))
    check('old_failure_wrote_no_fake_journal_event', old_fake.journal.count == 0)
    messages = [error_message,
        dict(type='worker_stopped', reason='synthetic safe stop',
             observed={'synthetic_only':True}, cumulative_snapshot=True),
        dict(type='worker_done', completion={'passed':True, 'synthetic_only':True},
             observed={'synthetic_only':True}),
        dict(type='progress', name='CR1_synthetic_progress', fields={'synthetic_only':True},
             observed={'synthetic_only':True})]
    for message in messages:
        fake = FakeSupervisor('new-'+message['type'])
        before = deepcopy(message)
        answer = compiled['new_handle'](fake, message)
        check('new_compiled_'+message['type']+'_durable_receipt',
              fake.journal.verify(answer['receipt']) and fake.audit_events == 1)
        check('new_compiled_'+message['type']+'_input_preserved', message == before)
        event = json.loads(fake.journal.path.read_text(encoding='utf-8').splitlines()[-1])['event']
        check('new_compiled_'+message['type']+'_parent_clock_and_raw_message',
              event['activity_seconds'] == 40. and event['reported_worker_message'] == before)
        if message['type'] == 'worker_done':
            check('synthetic_worker_done_only', fake.worker_done and fake.state == 'closing' and
                  answer['continue'] is False and message['completion']['synthetic_only'])
        elif message['type'] == 'worker_error':
            check('synthetic_worker_error_stays_stopped', fake.state == 'stopped' and
                  fake.failure.startswith('TypeError:') and answer['continue'] is False)
        elif message['type'] == 'worker_stopped':
            check('synthetic_worker_stopped_retains_reason', fake.state == 'stopped' and
                  fake.stop_reason == message['reason'] and answer['continue'] is False)
        else:
            check('synthetic_progress_safe_boundary', fake.phase == message['name'] and
                  answer['continue'] is True and fake.checkpoints == ['worker_safe_boundary'])
    check('old_sealed_source_bytes_unchanged', all(
        hashlib.sha256((root/name).read_bytes()).hexdigest() == expected
        for name, expected in old_hashes.items()))
    result = dict(passed=True, case_count=len(cases), cases=cases, patch_proof=compiled['proof'],
        synthetic_only=True, workdir=workdir.relative_to(root).as_posix(),
        old_scientific_modules_imported=False, scientific_fits=0, real_model_reads=0,
        real_traffic_reads=0, old_outputs_written=False, old_stop_records_relabelled=False,
        source_unchanged=True, synthetic_journal_fsync_and_receipts_verified=True)
    _write(workdir/'tests.json', result)
    return result
