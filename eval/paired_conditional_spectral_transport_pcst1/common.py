"""PCST1 isolated receipts, write paths and cumulative pilot guard."""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import importlib.util
from pathlib import Path
import sys
import time


CODE = Path(__file__).absolute().parent
ROOT = CODE.parents[1]
OUT = ROOT / 'outputs/paired-conditional-spectral-transport-pcst1/run-01'
DOC = ROOT / 'docs/paired-conditional-spectral-transport-pcst1'
PLAN = ROOT / 'plan/PCST1-paired-conditional-spectral-transport-plan-20261106.md'
PTV = ROOT / 'outputs/pseudo-target-rotation-ptv1/run-01'
START = '2026-11-06T12:06:50+08:00'
HARD = 3600
RESERVE = 300

_source = ROOT / 'eval/pseudo_target_rotation_ptv1/common.py'
_expected = '71bcc58fa098b389d5aaa2305dde2329ebeae4f5da7d78da503b5367f204bf7c'
if hashlib.sha256(_source.read_bytes()).hexdigest() != _expected:
    raise RuntimeError('PCST1: certified receipt primitives changed')
_spec = importlib.util.spec_from_file_location('_pcst1_receipts', _source)
_io = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_io)
_io.OUT, _io.DOC, _io.CODE, _io.PLAN = OUT, DOC, CODE, PLAN
fs, rel, canonical = _io.fs, _io.rel, _io.canonical
sha, descriptor, checked, auth_json = _io.sha, _io.descriptor, _io.checked, _io.auth_json
read, write, atomic, immutable = _io.read, _io.write, _io.atomic, _io.immutable
data_bytes, ensure_directory = _io.data_bytes, _io.ensure_directory
seal, verify_receipt, load_module = _io.seal, _io.verify_receipt, _io.load_module
event, progress, guard = _io.event, _io.progress, _io.guard
SESSION = _io._SESSION
_AUTH = None


def require(condition, message):
    if not bool(condition):
        raise RuntimeError('PCST1: ' + message)


def digest(value):
    return hashlib.sha256(data_bytes(value)).hexdigest()


def bound(parent, path, purpose):
    return auth_json(path, parent['files'][rel(path)], purpose)


def allow(contract):
    global _AUTH
    require(contract['experiment'] == 'PCST1' and contract['stage'] == 'fixed36-pilot'
            and contract['hard_seconds'] == HARD and contract['reserve_seconds'] == RESERVE
            and len(set(contract['role_ids'])) == 36
            and all(v is False for v in contract['prohibited'].values()),
            'fixed36 and closed query/H authority')
    require(_AUTH is None or _AUTH == contract, 'immutable pilot authority')
    _AUTH = contract


def allow_full(contract, role_ids, pilot_ids):
    global _AUTH
    expected = set(role_ids)
    pilot = set(pilot_ids)
    require(contract.get('experiment') == 'PCST1' and contract.get('stage') == 'full-source'
            and contract.get('full_authorized') is True
            and contract.get('hard_seconds') == 14400 and contract.get('forecast_gate_seconds') == 11520
            and contract.get('reserve_seconds') == RESERVE and len(expected) == 360 and len(pilot) == 36
            and len(contract['role_ids']) == 360 and set(contract['role_ids']) == expected
            and set(contract['pilot_role_ids']) == pilot <= expected
            and set(contract['remaining_role_ids']) == expected - pilot
            and set(contract['prohibited']) == {
                'H', 'H_pre', 'query_pre', 'query_post', 'query_labels', 'target_U_training_numeric'}
            and all(value is False for value in contract['prohibited'].values()),
            'exact full training authority with all evaluation readers still closed')
    require(_AUTH is None or _AUTH == contract, 'immutable full authority')
    _AUTH = contract


def science_authorized():
    guard()
    require(_AUTH is not None, 'fixed numerical pilot authorization required')
    return _AUTH


@contextmanager
def private_common():
    """Bind the existing pure support modules to PCST1's scoped I/O at import."""
    previous = sys.modules.get('common')
    sys.modules['common'] = sys.modules[__name__]
    try:
        yield
    finally:
        if previous is None:
            sys.modules.pop('common', None)
        else:
            sys.modules['common'] = previous


class Clock:
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = time.time() - datetime.fromisoformat(START).timestamp()
        require(self.prelaunch >= 0, 'registered activity anchor precedes launch')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        _io.initialize(self)

    def activity(self):
        return self.prelaunch + time.monotonic() - self.start

    def guard(self):
        cap = HARD if self.closing else HARD - RESERVE
        if self.activity() >= cap:
            raise TimeoutError('PCST1 cumulative hard limit or closeout reserve')
        if not self.closing and fs(OUT / 'control/stop-request.json').exists():
            raise InterruptedError('PCST1 requested safe stop')

    def checkpoint(self, stage, **fields):
        write(self.attempt / 'progress.json', dict(experiment='PCST1', stage=stage,
              cumulative_activity_seconds=self.activity(), hard_seconds=HARD,
              reserve_seconds=RESERVE, **fields))

    @contextmanager
    def phase(self, name):
        self.guard()
        start = time.perf_counter()
        try:
            yield
        finally:
            self.phases.append(dict(phase=name, seconds=time.perf_counter()-start))

    def snapshot_log(self, path):
        rows = [row for row in _io._events if row['session_id'] == SESSION]
        atomic(path, b''.join(data_bytes(row).replace(b'\n', b' ') + b'\n' for row in rows))
        return rows
