"""Final90 training and globally sealed outer-post projections.

The O1 pilot remains permanently closed.  This independent Reader adds only
the production test-post capability and its original-schema STAT178 producer.
No test input can fit a codec, a scale or normalization statistics.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas  # noqa: F401 -- retain supported native import ordering
import pyarrow.parquet as pq
import numpy as np

from eval.proxytracer_ptt_full import common as c, field_codec, cache
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_q4_f1_o1 import reader as pilot_reader
from eval.proxytracer_baseline import features
from eval.proxytracer_stage1 import post_data
from .runtime import ROOT, OUT, POLICY, read_ref
from .scheduler import MODEL_SCHEMA

SCOPE = pilot_reader.SCOPE
MODEL_KEYS = frozenset(('JS', 'JP', 'LR'))
STAT_SCHEMA = 'PTT-Q4-F1-O1-full-test-stat178-v1'
EVENT_INVENTORY = pilot_reader.EVENT_INVENTORY
EVENT_ROOT = pilot_reader.EVENT_ROOT
raw_sources = pilot_reader.raw_sources
cache_inventory = pilot_reader.cache_inventory
event_inventory = pilot_reader.event_inventory


def _canonical(reference):
    return pilot_reader.historical._canonical(reference)


def _approved_test_policy():
    c.require(POLICY.get('production_authorized') is True and
        POLICY.get('outer_test_numeric_authorized', POLICY.get('test_numeric_authorized')) is True,
        'explicit complete-run production and test-post policy')


def decode_post_events(payload, source, row):
    """Pure original-schema/W6 replay; caller must authorize before reading bytes."""
    c.require(sha256(payload).hexdigest() == source['sha256'], 'original test-post W bytes')
    stream = pq.ParquetFile(BytesIO(payload))
    c.require(stream.schema_arrow.names == list(post_data.EVENT_SCHEMA)
        and stream.metadata.num_rows == source['rows'], 'original test-post W schema and row count')
    table = stream.read(columns=list(post_data.EVENT_COLUMNS))
    c.require(all(column.null_count == 0 for column in table.columns), 'non-null test W event fields')
    arrays = tuple(column.to_numpy() for column in table.columns)
    c.require(np.all((arrays[0] >= row['start_ns']) & (arrays[0] < row['end_ns'])), 'canonical half-open test W window')
    raw = features.from_arrays(*arrays); w6 = features.w6_from_arrays(*arrays)
    replay = np.asarray(post_data.replay(table, row['start_ns'], row['end_ns']), dtype=np.float64)
    c.require(np.array_equal(w6, replay), 'independent exact test-post W6 replay')
    c.require(raw.shape == (178,) and np.isfinite(raw).all() and (raw >= 0).all(), 'finite nonnegative decoded raw178')
    return raw, w6


def _qualified_neural(metadata, method, train_ids, classes, a_reference):
    context = metadata.get('identity_context', {})
    c.require(metadata.get('passed') is True and metadata.get('production_complete') is True
        and metadata.get('schema') == 'PTT-Q4-F1-O1-B-complete-v1'
        and metadata.get('physical_A_updates') == 0 and metadata.get('physical_B_updates') == 300
        and metadata.get('classes') == classes
        and context.get('schema') == 'PTT-Q4-F1-O1-B-identity-v1'
        and context.get('scope_id') == SCOPE and context.get('training_role') == 'outer-final90'
        and context.get('inner_repeat') is None and context.get('train_visit_count') == 90
        and context.get('batches_per_B_epoch') == 3 and context.get('train_ids') == train_ids
        and context.get('classes') == classes and context.get('phase') == 'B'
        and context.get('arm') == {'JS': 'Full-SUP', 'JP': 'Full-P'}[method]
        and context.get('seed') == 20261112 and context.get('points') == [100]
        and context.get('engineering') is False and context.get('engineering_override') is False
        and context.get('model') == 'PTT128-STAT178-fusion192-direct-stat-NR2-v1'
        and context.get('pooling_policy') == 'ordered-parent-segment-fp64-accumulate-v1'
        and metadata.get('identity_sha256') == c.digest(context)
        and context.get('initialization') == (a_reference if method == 'JP' else None),
        'complete exact final90 method and own-A model-seal identity')


class FullReader(pilot_reader.O1Reader):
    def __init__(self, book, scope_id, inner_repeat, arm, clock):
        super().__init__(book, scope_id, inner_repeat, arm, clock)
        self._test_ref = None
        self._test_record = None

    def _test_authorized(self):
        _approved_test_policy()
        c.require(self._test_ref is not None and read_ref(self._test_ref) == self._test_record,
            'unchanged complete new final model seal before every test projection')
        c.require(self.capability.models_sealed and self.capability.test_ids ==
            tuple(row['session_id'] for row in self.test), 'current exact outer-post capability')

    def set_test_seal(self, reference):
        _approved_test_policy()
        c.require(self.phase == 'B', 'test only after transition to inference B phase')
        reference = _canonical(reference)
        c.require((ROOT/reference['path']).absolute().is_relative_to(OUT), 'own complete-run model seal namespace')
        value = read_ref(reference)
        c.require(value.get('passed') is True and value.get('schema') == MODEL_SCHEMA
            and set(value.get('models', {})) == MODEL_KEYS and isinstance(value.get('A'), dict),
            'all fixed final neural and LR models sealed before test')
        train_ids = [row['session_id'] for row in self.train]
        classes = self.scope['classes']
        a_reference = _canonical(value['A'])
        c.require((ROOT/a_reference['path']).absolute().is_relative_to(OUT), 'own final A producer')
        a = read_ref(a_reference); a_context = a.get('identity_context', {})
        c.require(a.get('passed') is True and a.get('production_complete') is True
            and a.get('physical_A_updates') == 100 and a.get('physical_B_updates') == 0
            and a_context.get('training_role') == 'outer-final90' and a_context.get('inner_repeat') is None
            and a_context.get('train_ids') == train_ids and a_context.get('scope_id') == SCOPE
            and a_context.get('engineering') is False and a_context.get('phase') == 'A'
            and a.get('identity_sha256') == c.digest(a_context), 'same-role complete new final90 A100')
        for key in ('JS', 'JP'):
            endpoint_ref = _canonical(value['models'][key])
            c.require((ROOT/endpoint_ref['path']).absolute().is_relative_to(OUT), 'own new final B producer')
            _qualified_neural(read_ref(endpoint_ref), key, train_ids, classes, a_reference)
        lr_ref = _canonical(value['models']['LR'])
        c.require((ROOT/lr_ref['path']).absolute().is_relative_to(OUT), 'current independently verified LR receipt')
        lr = read_ref(lr_ref)
        c.require(lr.get('passed') is True and lr.get('pure_post_inference') is True
            and lr.get('scope_id', lr.get('role_id')) == SCOPE and lr.get('classes') == classes
            and set(lr.get('train_ids', [])) == set(train_ids) and len(lr.get('train_ids', [])) == 90,
            'verified final90 post-only LR member and class identity')
        if self._test_ref is not None:
            c.require(reference == self._test_ref and value == self._test_record, 'immutable final test barrier')
        self._test_ref = deepcopy(reference); self._test_record = deepcopy(value)
        self.capability = replace(self.capability, test_ids=tuple(row['session_id'] for row in self.test), models_sealed=True)
        return reference

    def _authorize(self, row, side, split):
        sid = row.get('session_id')
        c.require(sid in self.byid and row == self.byid[sid], 'canonical unchanged O1 final parent metadata')
        c.require(side in ('pre', 'post') and split in ('train', 'test'), 'final has no validation numerical route')
        if split == 'test':
            c.require(side == 'post' and self.phase == 'B', 'outer values are post-only in inference phase')
            self._test_authorized()
        require_read(self.capability, arm=self.arm, side=side, session_id=sid, split=split)
        c.require(side == 'post' or (split == 'train' and self.phase == 'A' and self.arm == 'Full-P'),
            'pre is legal only for paired training A')
        self.clock.guard()
        return sid

    def get(self, row, side, *, split='train'):
        if split == 'train': return super().get(row, side, split=split)
        sid = self._authorize(row, side, split); key = sid, side; hit = key in self.packages
        if not hit:
            source = raw_sources().get(key)
            c.require(source is not None, 'existing certified outer post fields only, no PCAP extraction')
            cert = read_ref(source['complete_ref'])
            c.require(cert == source['certificate'] and cert['passed'] and cert['session_id'] == sid
                and cert['side'] == side and cert['input'] == self.book['captures'][sid][side]
                and cert['window'] == [row['start_ns'], row['end_ns']]
                and cert['compatibility'] == self._compat, 'exact historical post source, window and sampler')
            package = read_ref(cert['files']['selected']); summary = read_ref(cert['files']['summary'])
            cache._quality(cert, summary)
            c.require(package['session_id'] == sid and package['side'] == side, 'same outer selected parent and side')
            self.packages[key], self.certificates[key] = package, cert
            for kind, ref in (('complete', source['complete_ref']), ('selected', cert['files']['selected']), ('summary', cert['files']['summary'])):
                self.raw_cache_refs[f'{sid}.{side}.{kind}'] = _canonical(ref)
        self.clock.event('o1_full_test_field_projection', scope_id=SCOPE, inner_repeat=None, arm=self.arm,
            phase=self.phase, session_id=sid, side=side, split=split, cache_hit=hit,
            source=self.raw_cache_refs.get(f'{sid}.{side}.complete'), outer_test_reads=1, model_seal=self._test_ref)
        return self.packages[key]

    def stats_raw(self, row, side, *, split='train'):
        if split == 'train': return super().stats_raw(row, side, split=split)
        sid = self._authorize(row, side, split); source = self._stat_source(row, side)
        key = sid, side, source['sha256'], features.SCHEMA_SHA256; hit = key in self.stat_cache
        if not hit:
            folder = OUT/'test-stat-cache'/sid/'post'; complete_path = folder/'complete.json'
            if c.fs(complete_path).exists():
                cert = c.read(complete_path)
                c.require(cert.get('schema') == STAT_SCHEMA and cert['passed'] and cert['session_id'] == sid
                    and cert['side'] == 'post' and cert['source'] == source
                    and cert['schema_sha256'] == features.SCHEMA_SHA256 and cert['inventory'] == EVENT_INVENTORY
                    and cert['window'] == [row['start_ns'], row['end_ns']] and cert['model_seal'] == self._test_ref
                    and cert['W6_exact_replay'] and cert['positive_payload_only'] and cert['raw_capture_reads'] == 0,
                    'same own sealed test-post statistic certificate')
                stored = read_ref(cert['raw'])
                c.require(stored['session_id'] == sid and stored['side'] == 'post', 'exact stored test-post parent')
                raw = np.asarray(stored['raw178'], dtype=np.float64); reference = c.desc(complete_path)
            else:
                payload = c.fs(ROOT/source['path']).read_bytes()
                raw, w6 = decode_post_events(payload, source, row)
                raw_ref = c.put(folder/'raw.json', dict(session_id=sid, side='post', raw178=raw.tolist(), w6=w6.tolist()))
                reference = c.put(complete_path, dict(passed=True, schema=STAT_SCHEMA, session_id=sid, side='post',
                    source=deepcopy(source), inventory=EVENT_INVENTORY, model_seal=self._test_ref,
                    window=[row['start_ns'], row['end_ns']], schema_sha256=features.SCHEMA_SHA256,
                    raw=raw_ref, numeric_event_rows=source['rows'], W6_exact_replay=True,
                    positive_payload_only=True, raw_capture_reads=0))
            c.require(raw.shape == (178,) and np.isfinite(raw).all() and (raw >= 0).all(), 'finite nonnegative test raw178')
            self.stat_cache[key] = raw; self.stat_refs[sid+'.post'] = reference
        self.clock.event('o1_full_test_stat_projection', scope_id=SCOPE, inner_repeat=None, arm=self.arm,
            phase=self.phase, session_id=sid, side=side, split=split, cache_hit=hit, source=source,
            schema_sha256=features.SCHEMA_SHA256, outer_test_reads=1, model_seal=self._test_ref)
        return self.stat_cache[key].copy()

    def stats_rows(self, rows, side, scale=None, *, split, device='cuda:0', dtype=None):
        if split == 'train': return super().stats_rows(rows, side, scale, split=split, device=device, dtype=dtype)
        rows = list(rows)
        for row in rows: self._authorize(row, side, split)
        c.require(self._stat_scale is not None, 'restore saved training scale before test, never fit on query')
        fitted = self._stat_scale; scale = fitted if scale is None else scale
        c.require(scale == fitted and scale['train_post_ids'] == sorted(row['session_id'] for row in self.train)
            and scale['fit_side'] == 'post' and scale['clipping'] is False
            and scale['schema_sha256'] == features.SCHEMA_SHA256, 'exact saved train90 scale, no test adaptation')
        import torch
        dtype = torch.float32 if dtype is None else dtype
        c.require(str(device).startswith('cuda') and torch.cuda.is_available() and dtype == torch.float32, 'CUDA FP32 fusion statistics')
        mu = np.asarray(scale['mu'], dtype=np.float64); sigma = np.asarray(scale['scale'], dtype=np.float64)
        c.require(mu.shape == sigma.shape == (178,) and np.isfinite(mu).all() and np.isfinite(sigma).all() and (sigma > 0).all(), 'finite saved scale')
        output = []; scale_hash = c.digest(scale)
        with self._batch_events('o1_full_test_stat_batch'):
            for row in rows:
                raw = self.stats_raw(row, side, split=split)
                key = row['session_id'], side, scale_hash, str(device)
                if key not in self.stat_encoded:
                    value = (features.transforms(raw)-mu)/sigma
                    c.require(np.isfinite(value).all(), 'finite untruncated test statistics')
                    self.stat_encoded[key] = torch.as_tensor(value, device=device, dtype=dtype)
                output.append(self.stat_encoded[key])
        return torch.stack(output)

    def batch_rows(self, rows, side, codec, *, split, pipeline_state=None):
        if split == 'train': return super().batch_rows(rows, side, codec, split=split, pipeline_state=pipeline_state)
        rows = list(rows)
        c.require(pipeline_state is None and rows and len({row['session_id'] for row in rows}) == len(rows), 'new exact test route, no historical pipeline or duplicate rows')
        for row in rows: self._authorize(row, side, split)
        self._check_codec(codec)
        # Same low-level assembly and sorting as FieldReader.batch_rows.  Do not
        # call its historical PipelineState test branch or relabel test as val.
        import torch
        c.require(torch.cuda.is_available(), 'CUDA test packet projection, no CPU fallback')
        values_out = {}; presences = []; observations = []; connections = []; parents = []
        codec_key = c.digest(codec)
        with self._batch_events('o1_full_test_same_side_fusion_batch'):
            for parent, row in enumerate(rows):
                package = self.get(row, side, split=split); key = row['session_id'], side, codec_key
                if key not in self.encoded:
                    values, presence, observed = field_codec.transform(package['records'], codec)
                    mapping = {v:i for i,v in enumerate(sorted({r['conn_key'] for r in package['records']}))}
                    local = torch.tensor([mapping[r['conn_key']] for r in package['records']], device='cuda:0', dtype=torch.long)
                    self.encoded[key] = values, presence, observed, local, len(mapping)
                values, presence, observed, local, count = self.encoded[key]
                for name,value in values.items(): values_out.setdefault(name, []).append(value)
                presences.append(presence); observations.append(observed)
                connections.append(local+len(parents)); parents.extend([parent]*count)
            view = dict(field_values={name:torch.cat(value, dim=0) for name,value in values_out.items()},
                presence=torch.cat(presences, dim=0), observed=torch.cat(observations, dim=0))
            ci = torch.cat(connections, dim=0); cv = torch.tensor(parents, dtype=torch.long, device='cuda:0')
            view['stat178'] = self.stats_rows(rows, side, split=split)
        return view, ci, cv

    def authorize_test(self, pipeline_state):
        raise RuntimeError('O1 full uses its own explicit set_test_seal, never a historical pipeline')


VisitReader = FullReader
O1FullReader = FullReader
