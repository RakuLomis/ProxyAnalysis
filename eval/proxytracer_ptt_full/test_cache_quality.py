"""Synthetic cache-quality regression: fake files, no real PCAP reader."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
import unittest
from unittest.mock import patch
from uuid import uuid4

import pandas  # noqa: F401 -- before native Arrow/Torch dependencies
import pyarrow as pa

from . import common as c
sys.path.insert(0, str(c.ROOT/'src'))
from . import cache, visit_data, extract_fields_v2, extract_fields, tls_stream, packet_sampler, contract, tcp_control
from .cache_recovery import (EXACT_FIELDS, REQUIRED_EQUIVALENCE_CHECKS,
                             require_cache_quality, source_only_reuse_conditions, verify_opaque_endpoint)
from .schedules import ReadCapability


class FakeClock:
    def __init__(self):
        self.events = []

    def guard(self):
        pass

    def event(self, name, **fields):
        self.events.append(dict(operation=name, **fields))

    def progress(self, stage, **fields):
        pass


def _write(path, data):
    c.fs(path.parent).mkdir(parents=True, exist_ok=True)
    c.fs(path).write_bytes(data)
    return c.desc(path)


def _json(path, value):
    return _write(path, (json.dumps(value, sort_keys=True)+'\n').encode())


def _compatibility():
    return dict(contract=c.digest(contract.definition()), tcp_control_policy='zero_window_probe_v1',
        source={name: c.file_hash(module.__file__) for name, module in (
            ('extract', extract_fields_v2), ('tcp_base', extract_fields), ('tls', tls_stream),
            ('sampler', packet_sampler), ('tcp_control', tcp_control))})


class CacheQualityTest(unittest.TestCase):
    def setUp(self):
        self.namespace = c.OUT/'engineering/synthetic-cache-quality'/uuid4().hex
        self.clock = FakeClock()
        self.sid = 'synthetic-parent'
        self.row = dict(session_id=self.sid, start_ns=10, end_ns=20)
        self.capture = _write(self.namespace/'fake-input.bin', b'not-a-real-PCAP; mock extractor only')
        self.source = dict(self.capture, bytes=40)
        self.book = dict(captures={self.sid: {'post': self.source, 'pre': self.source}}, sources={})
        self.cap = ReadCapability('Full-P', (self.sid,))

    def test_false_cache_hit_never_returns_or_extracts(self):
        complete = self.namespace/'cache'/self.sid/'post/complete.json'
        _json(complete, dict(passed=False))
        with patch.object(c, 'OUT', self.namespace), patch.object(extract_fields_v2, 'extract') as extract:
            with self.assertRaisesRegex(RuntimeError, 'unqualified raw field cache'):
                cache.extract_authorized(self.book, self.row, 'post', self.cap, self.clock)
            extract.assert_not_called()

    def test_qualified_hit_returns_only_unchanged_selected_bytes(self):
        folder = self.namespace/'cache'/self.sid/'post'
        selected = dict(records=[dict(ordinal=0, values={'ip.len': 44})], synthetic=True)
        files = dict(selected=_json(folder/'selected.json', selected),
                     summary=_json(folder/'summary.json', dict(passed=True)))
        saved = dict(passed=True, input=self.source, window=[10, 20], compatibility=_compatibility(), files=files)
        _json(folder/'complete.json', saved)
        with patch.object(c, 'OUT', self.namespace), patch.object(extract_fields_v2, 'extract') as extract:
            value, certificate = cache.extract_authorized(self.book, self.row, 'post', self.cap, self.clock)
            self.assertEqual(value, selected)
            self.assertTrue(certificate['passed'])
            extract.assert_not_called()
            c.fs(folder/'selected.json').write_bytes(b'changed')
            with self.assertRaises(RuntimeError):
                cache.extract_authorized(self.book, self.row, 'post', self.cap, self.clock)

    def test_new_false_quality_is_sealed_then_rejected_and_hit_stays_rejected(self):
        authority_path = 'outputs/extend-calibration-20260930/run-01/extraction-03/evidence-review-01/audit.json'
        relative = f'outputs/extend-calibration-20260930/run-01/extraction-03/sessions/{self.sid}/post-W-events.parquet'
        authority = dict(inputs={relative: 'a'*64})
        self.book['sources'][authority_path] = 'b'*64
        record = dict(ordinal=0, timestamp_ns=15, conn_key='synthetic-connection', direction=1,
                      is_original_W_member=True, values={'ip.version': 4, 'ip.hdr_len': 20, 'ip.len': 44,
                      'ip.flags': 2, 'ip.frag_offset': 0, 'ip.proto': 6, 'tcp.len': 4,
                      'tcp.hdr_len': 20, 'tcp.flags': 16, 'tcp.window_size_value': 1024, 'tcp.urgent_pointer': 0})
        response = dict(records=[record], tls_records=[], summary=dict(passed=False, synthetic_quality_failure=True))
        real_read, real_hash = c.read, c.file_hash

        def read(path, expected=None):
            if Path(path) == c.ROOT/authority_path:
                self.assertEqual(expected, 'b'*64)
                return authority
            return real_read(path, expected)

        def file_hash(path, guard=lambda: None):
            if Path(path) == c.ROOT/relative:
                return 'a'*64
            return real_hash(path, guard)

        class FakeParquet:
            def __init__(self, path):
                assert str(path).endswith('post-W-events.parquet')

            def read(self, columns):
                assert columns == ['raw_packet_ordinal']
                return pa.table({'raw_packet_ordinal': [0]})

        with patch.object(c, 'OUT', self.namespace), patch.object(c, 'read', side_effect=read), \
             patch.object(c, 'file_hash', side_effect=file_hash), \
             patch.object(cache.inventory, 'carrier_mapping', return_value={('tcp', 'a', 1, 'b', 2): 1}), \
             patch('pyarrow.parquet.ParquetFile', FakeParquet), \
             patch.object(extract_fields_v2, 'extract', return_value=response) as extract:
            with self.assertRaisesRegex(RuntimeError, 'quality'):
                cache.extract_authorized(self.book, self.row, 'post', self.cap, self.clock)
            saved = real_read(self.namespace/'cache'/self.sid/'post/complete.json')
            self.assertIs(saved['passed'], False)
            self.assertTrue(c.fs(c.ROOT/saved['files']['selected']['path']).exists())
            with self.assertRaisesRegex(RuntimeError, 'unqualified raw field cache'):
                cache.extract_authorized(self.book, self.row, 'post', self.cap, self.clock)
            self.assertEqual(extract.call_count, 1)

    def test_literal_false_and_summary_contradiction_rejected(self):
        for passed in (False, 'false', 0, 1, None):
            with self.assertRaises(ValueError):
                require_cache_quality(dict(passed=passed))
        with self.assertRaises(ValueError):
            require_cache_quality(dict(passed=True), dict(passed=False))
        self.assertTrue(require_cache_quality(dict(passed=True), dict(passed=True))['passed'])


def _reader(arm):
    rows = [dict(session_id='train', repetition=3), dict(session_id='val', repetition=2),
            dict(session_id='test', repetition=4)]
    scope = dict(id='synthetic-role', inner_repeats=[2, 3, 4], train=['train', 'val'], test=['test'])
    return visit_data.Reader(dict(scopes=[scope], visits=rows), scope['id'], 2, arm, FakeClock()), rows


class ReaderQualityTest(unittest.TestCase):
    def test_false_new_certificate_not_inserted_into_memory(self):
        reader, rows = _reader('Full-P')
        with patch.object(cache, 'extract_authorized', return_value=({'danger': True}, {'passed': False})) as extract:
            with self.assertRaisesRegex(RuntimeError, 'quality-qualified'):
                reader.get(rows[0], 'pre')
            self.assertEqual(reader.packages, {})
            self.assertEqual(extract.call_count, 1)

    def test_memory_hits_recheck_capability_and_forbidden_rows(self):
        from .schedules import require_read as policy
        reader, rows = _reader('Full-P')
        with patch.object(cache, 'extract_authorized', return_value=({'safe': True}, {'passed': True})) as extract, \
             patch.object(visit_data, 'require_read', wraps=policy) as checks:
            self.assertEqual(reader.get(rows[0], 'post'), {'safe': True})
            self.assertEqual(reader.get(rows[0], 'post'), {'safe': True})
            self.assertEqual(extract.call_count, 1)
            self.assertEqual(checks.call_count, 2)
            for forbidden in rows[1:]:
                reader.packages[forbidden['session_id'], 'pre'] = {'must_not_escape': True}
                with self.assertRaises(ValueError):
                    reader.get(forbidden, 'pre')
            self.assertEqual(extract.call_count, 1)

    def test_post_only_prepare_never_reads_pre(self):
        for arm in ('Full-SUP', 'Full-PostSSL', 'FieldMLP-SUP'):
            reader, rows = _reader(arm)
            with patch.object(cache, 'extract_authorized', return_value=({'safe': True}, {'passed': True})) as extract, \
                 patch.object(visit_data.field_codec, 'fit', return_value={'mock_codec': True}):
                self.assertEqual(reader.prepare_raw(False), {'mock_codec': True})
                self.assertEqual(extract.call_count, 1)
                self.assertEqual(extract.call_args.args[2], 'post')
                with self.assertRaises(ValueError):
                    reader.get(rows[0], 'pre')
                self.assertEqual(extract.call_count, 1)


def _endpoint(arm='Full-SUP'):
    digest = sha256(b'synthetic-model-input').hexdigest()
    endpoint = dict(passed=True, engineering_override=True, production_complete=False, arm=arm,
        scope_id='SS-DOM', inner_repeat=2, train_ids=['a', 'b'], classes=list('abcde'),
        recipe={'id': 'fixed'}, seed=7, requested_stage_b_epochs=[1],
        validation_pre_reads=0, outer_test_pre_reads=0, outer_test_reads=0,
        pretraining_asset=None, complete_ref=dict(path='synthetic-complete.json', sha256='f'*64))
    if arm == 'Full-PostSSL':
        endpoint['pretraining_asset'] = dict(path='synthetic-training.pt', sha256='e'*64)
    equivalence = dict(schema='PTT-post-source-equivalence-v1', passed=True,
        old_endpoint=endpoint['complete_ref'], checks={key: True for key in REQUIRED_EQUIVALENCE_CHECKS},
        audit_gaps=['synthetic historical gap explicitly retained'],
        post_caches=[dict(session_id=sid, side='post', old_passed=True, new_passed=True,
                         old_model_input_sha256=digest, new_model_input_sha256=digest) for sid in endpoint['train_ids']])
    return endpoint, {name: endpoint[name] for name in EXACT_FIELDS}, equivalence


class RecoveryConditionsTest(unittest.TestCase):
    def test_only_three_post_engineering_arms_and_no_production_upgrade(self):
        for arm in ('Full-SUP', 'Full-PostSSL', 'FieldMLP-SUP'):
            endpoint, expected, evidence = _endpoint(arm)
            decision = source_only_reuse_conditions(endpoint, expected, evidence)
            self.assertTrue(decision['reusable'])
            self.assertFalse(decision['production_reuse'])
        for arm in ('Full-P', 'Full-G', 'Full-BothSSL'):
            endpoint, expected, evidence = _endpoint(arm)
            self.assertFalse(source_only_reuse_conditions(endpoint, expected, evidence)['reusable'])

    def test_input_quality_membership_or_provenance_change_rejected(self):
        endpoint, expected, evidence = _endpoint()
        for field in REQUIRED_EQUIVALENCE_CHECKS:
            changed = deepcopy(evidence)
            changed['checks'][field] = False
            self.assertFalse(source_only_reuse_conditions(endpoint, expected, changed)['reusable'])
        for change in ('sha', 'quality', 'missing'):
            changed = deepcopy(evidence)
            if change == 'sha': changed['post_caches'][0]['new_model_input_sha256'] = '0'*64
            if change == 'quality': changed['post_caches'][0]['new_passed'] = False
            if change == 'missing': changed['post_caches'].pop()
            self.assertFalse(source_only_reuse_conditions(endpoint, expected, changed)['reusable'])
        self.assertFalse(source_only_reuse_conditions(endpoint, dict(expected, seed=8), evidence)['reusable'])

    def test_opaque_metadata_check_does_not_load_tensors(self):
        home = c.OUT/'engineering/synthetic-cache-quality'/uuid4().hex
        endpoint, _, _ = _endpoint()
        endpoint.pop('complete_ref')
        for field in ('codec', 'model_config', 'vocabulary'):
            endpoint[field] = _write(home/(field+'.bin'), b'synthetic metadata bytes')
        endpoint['snapshots'] = {'partial': _write(home/'not-a-tensor.pt', b'opaque fake tensor bytes')}
        endpoint['complete_ref'] = _json(home/'complete.json', endpoint)
        self.assertEqual(verify_opaque_endpoint(endpoint)['neural_tensors_loaded'], 0)
        c.fs(home/'not-a-tensor.pt').write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            verify_opaque_endpoint(endpoint)


def run():
    started = perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__, fromlist=['*']))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError('PTT cache quality synthetic checks failed')
    return dict(passed=True, tests=result.testsRun, synthetic_only=True, real_pcaps_read=0,
                neural_tensors_loaded=0, training_runs=0, seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    value = run()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(value, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(value, sort_keys=True))
