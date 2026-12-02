"""CPU-only final90 role/cache permission checks; synthetic dictionaries only."""
from __future__ import annotations
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
import json

import pandas  # noqa: F401 -- same native import order
import pyarrow  # noqa: F401
import numpy as np
import pytest

from eval.proxytracer_ptt_full import common as c
from . import reader


class FakeClock:
    def __init__(self): self.events = []; self.guards = 0
    def guard(self): self.guards += 1
    def progress(self, *args, **kwargs): pass
    def event(self, operation, **fields):
        row = dict(operation=operation, **fields); self.events.append(row); return row
    @contextmanager
    def batch_events(self, operation): yield


def book():
    classes = ['bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com']
    visits = []
    for content in range(30):
        domain = classes[min(content//5, 4)]
        for repetition in (1, 2, 3, 4):
            visits.append(dict(session_id=f'o1-toy-{content:02d}-r{repetition}',
                content_id=f'u{content:02d}', url=f'u{content:02d}', repetition=repetition,
                protocol='vless', domain=domain, start_ns=100, end_ns=200))
    scope = dict(id=reader.SCOPE, deployment='vless', fold=1, label='domain', task='DOM', classes=classes,
        train=[r['session_id'] for r in visits if r['repetition'] != 1],
        test=[r['session_id'] for r in visits if r['repetition'] == 1], inner_repeats=[2, 3, 4])
    captures = {r['session_id']: {side: dict(path=f'synthetic/not-opened-{side}.pcap', sha256='0'*64, bytes=0)
        for side in ('pre', 'post')} for r in visits}
    return dict(visits=visits, scopes=[scope], captures=captures)


def _reject(fn):
    with pytest.raises((RuntimeError, ValueError, KeyError, TypeError)): fn()


def _fixture(roster):
    documents = {}; fields = {}; statistics = {}; event_refs = {}; compat = {'synthetic': True}
    for row in roster['visits']:
        if row['content_id'] != 'u00': continue
        sid = row['session_id']; event_refs[sid] = {}
        for side in ('pre', 'post'):
            base = f'synthetic/{sid}/{side}'
            reference = lambda name: dict(path=base+'/'+name, sha256='a'*64)
            selected = dict(session_id=sid, side=side,
                records=[dict(ordinal=1, timestamp_ns=110, conn_key='synthetic', direction=1,
                    is_original_W_member=True, values={'ip.len': 80, 'ip.proto': 6})])
            cert = dict(passed=True, session_id=sid, side=side, input=roster['captures'][sid][side],
                window=[100, 200], compatibility=compat,
                files=dict(selected=reference('selected.json'), summary=reference('summary.json')))
            field_ref = reference('complete.json'); fields[sid, side] = dict(certificate=cert, complete_ref=field_ref)
            documents[field_ref['path']] = cert
            documents[cert['files']['selected']['path']] = selected
            documents[cert['files']['summary']['path']] = dict(passed=True)
            event = dict(path=(reader.EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix(), sha256='e'*64, rows=3)
            event_refs[sid][side] = event
            raw = reference('raw178.json')
            documents[raw['path']] = dict(session_id=sid, side=side, raw178=[0.]*178)
            stat = dict(passed=True, session_id=sid, side=side, source=event, window=[100, 200], raw=raw,
                schema_sha256=reader.historical.features.SCHEMA_SHA256)
            stat_ref = reference('stat-complete.json'); documents[stat_ref['path']] = stat
            statistics[sid+'.'+side] = dict(complete_ref=stat_ref, certificate=stat)
    events = dict(passed=True, scopes={s['id']:s for s in roster['scopes']},
        by_id={r['session_id']:r for r in roster['visits']}, event_refs=event_refs)
    return dict(documents=documents, fields=fields, authority=dict(passed=True, certificates=statistics),
        events=events, compat=compat)


@contextmanager
def fixture():
    roster = book(); data = _fixture(roster); clock = FakeClock(); h = reader.historical
    with patch.object(c, 'OUT', h.OUT), patch.object(reader, '_compatibility', return_value=data['compat']), \
        patch.object(h, 'raw_sources', return_value=data['fields']) as field_access, \
        patch.object(h, 'cache_inventory', return_value=data['authority']) as stat_access, \
        patch.object(h, 'event_inventory', return_value=data['events']), \
        patch.object(h, '_read', side_effect=lambda r: deepcopy(data['documents'][r['path']])) as read, \
        patch.object(h.cache, '_quality', return_value=None), \
        patch.object(h.cache, 'extract_authorized', side_effect=AssertionError('no native extraction')):
        yield roster, data, clock, field_access, stat_access, read


def test_constructor_is_final90_metadata_only():
    with fixture() as (roster, data, clock, fields, stats, read):
        for arm in ('Full-SUP', 'Full-P'):
            obj = reader.O1Reader(roster, reader.SCOPE, None, arm, clock)
            assert len(obj.train) == 90 and len(obj.test) == 30 and not obj.validation
            assert obj.inner_repeat is None and obj.training_role == 'outer-final90'
            assert obj.capability.test_ids == obj.capability.validation_ids == ()
        assert fields.call_count == stats.call_count == read.call_count == 0


@pytest.mark.parametrize('inner', [1, 2, 3, 4, 0])
def test_inner_roles_rejected(inner):
    with fixture() as (roster, *_): _reject(lambda: reader.O1Reader(roster, reader.SCOPE, inner, 'Full-P', FakeClock()))


def test_incomplete_training_rectangle_rejected():
    with fixture() as (roster, *_):
        for change in ('missing', 'duplicate_repeat', 'wrong_outer_repeat'):
            bad = deepcopy(roster)
            if change == 'missing': bad['scopes'][0]['train'].pop()
            elif change == 'duplicate_repeat': next(v for v in bad['visits'] if v['session_id'] == 'o1-toy-00-r4')['repetition'] = 3
            else: next(v for v in bad['visits'] if v['session_id'] == 'o1-toy-00-r1')['repetition'] = 2
            _reject(lambda: reader.O1Reader(bad, reader.SCOPE, None, 'Full-P', FakeClock()))


def test_training_caches_reauthorize_pre_by_phase_and_preserve_values():
    with fixture() as (roster, data, clock, *_):
        obj = reader.O1Reader(roster, reader.SCOPE, None, 'Full-P', clock)
        row = next(v for v in roster['visits'] if v['session_id'] == 'o1-toy-00-r2')
        assert obj.get(row, 'post')['side'] == 'post' and obj.get(row, 'pre')['side'] == 'pre'
        assert obj.stats_raw(row, 'pre').shape == (178,)
        first = obj.stats_raw(row, 'post'); first[0] = 999.
        assert obj.stats_raw(row, 'post')[0] == 0.
        obj.set_phase('B')
        for fn in (lambda: obj.get(row, 'pre'), lambda: obj.stats_raw(row, 'pre'),
            lambda: obj.prepare_raw(True), lambda: obj.input_references(True)):
            _reject(fn)
        assert obj.get(row, 'post')['side'] == 'post'
        obj.capability = replace(obj.capability, train_ids=tuple(s for s in obj.capability.train_ids if s != row['session_id']))
        _reject(lambda: obj.get(row, 'post')); _reject(lambda: obj.stats_raw(row, 'post'))


def test_pure_post_arm_never_reads_pre():
    with fixture() as (roster, data, clock, fields, stats, read):
        obj = reader.O1Reader(roster, reader.SCOPE, None, 'Full-SUP', clock)
        row = next(v for v in roster['visits'] if v['session_id'] == 'o1-toy-00-r2')
        _reject(lambda: obj.get(row, 'pre')); _reject(lambda: obj.stats_raw(row, 'pre'))
        _reject(lambda: obj.set_phase('A'))
        assert fields.call_count == stats.call_count == read.call_count == 0


@pytest.mark.parametrize('split', ['test', 'validation'])
@pytest.mark.parametrize('side', ['pre', 'post'])
def test_forbidden_query_rejected_before_any_cache_or_numeric_backend(split, side):
    with fixture() as (roster, data, clock, fields, stats, read):
        obj = reader.O1Reader(roster, reader.SCOPE, None, 'Full-P', clock)
        row = next(v for v in roster['visits'] if v['session_id'] == 'o1-toy-00-r1')
        obj.packages[row['session_id'], side] = {'tainted': 'must never return'}
        obj.stat_cache['tainted'] = np.zeros(178)
        for fn in (lambda: obj.get(row, side, split=split), lambda: obj.stats_raw(row, side, split=split),
            lambda: obj.batch_rows([row], side, {}, split=split),
            lambda: obj.stats_rows([row], side, split=split)):
            _reject(fn)
        assert fields.call_count == stats.call_count == read.call_count == 0
        assert not clock.events


def test_unchanged_metadata_and_foreign_seals_required():
    with fixture() as (roster, data, clock, fields, stats, read):
        obj = reader.O1Reader(roster, reader.SCOPE, None, 'Full-P', clock)
        row = next(v for v in roster['visits'] if v['session_id'] == 'o1-toy-00-r2')
        _reject(lambda: obj.get(dict(row, end_ns=201), 'post'))
        ref = dict(path='synthetic/old-model-seal.json', sha256='a'*64)
        for fn in (lambda: obj.set_validation_seal(ref), lambda: obj.authorize_test(ref),
            lambda: obj.set_test_seal(ref), obj._validation_authorized):
            _reject(fn)
        assert fields.call_count == stats.call_count == read.call_count == 0


def run_synthetic():
    # A tiny callable receipt for the engineering coordinator, independent of
    # pytest's parametrized collection and without any actual traffic read.
    test_constructor_is_final90_metadata_only()
    test_incomplete_training_rectangle_rejected()
    test_training_caches_reauthorize_pre_by_phase_and_preserve_values()
    test_pure_post_arm_never_reads_pre()
    test_unchanged_metadata_and_foreign_seals_required()
    for inner in (1, 2, 3, 4, 0): test_inner_roles_rejected(inner)
    for split in ('test', 'validation'):
        for side in ('pre', 'post'): test_forbidden_query_rejected_before_any_cache_or_numeric_backend(split, side)
    return dict(passed=True, synthetic_only=True, train_parents=90, metadata_outer_parents=30,
        role='outer-final90', callable_cases=14, test_numeric_capability=False,
        test_pre_reads=0, test_post_reads=0, validation_reads=0, real_numeric_reads=0,
        CUDA_jobs=0, model_loads=0, optimizer_updates=0)


if __name__ == '__main__': print(json.dumps(run_synthetic(), sort_keys=True))
