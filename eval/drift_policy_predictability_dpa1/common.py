"""DPA1 pilot budget and isolated reuse of the certified PTV1 file primitives."""
from __future__ import annotations

from contextlib import contextmanager
import datetime as dt
import hashlib
import importlib.util
from pathlib import Path
import time


CODE = Path(__file__).absolute().parent
ROOT = CODE.parents[1]
OUT = ROOT / 'outputs/drift-policy-predictability-dpa1/run-01'
DOC = ROOT / 'docs/drift-policy-predictability-dpa1'
PLAN = ROOT / 'plan/DPA1-drift-policy-predictability-plan-20261105.md'
PTV = ROOT / 'outputs/pseudo-target-rotation-ptv1/run-01'
FULL = PTV / 'full/f1-01'
PTV_CODE = ROOT / 'eval/pseudo_target_rotation_ptv1'
ACTIVE_START = '2026-11-05T21:42:45+08:00'
PILOT_LIMIT = 1800.
RESERVE = 300.

_source = PTV_CODE / 'common.py'
_digest = '71bcc58fa098b389d5aaa2305dde2329ebeae4f5da7d78da503b5367f204bf7c'
if hashlib.sha256(_source.read_bytes()).hexdigest() != _digest:
    raise RuntimeError('DPA1: certified PTV1 file primitive source mismatch')
_spec = importlib.util.spec_from_file_location('_dpa1_private_io', _source)
_io = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_io)
_io.OUT, _io.DOC, _io.CODE, _io.PLAN = OUT, DOC, CODE, PLAN

fs, rel, canonical = _io.fs, _io.rel, _io.canonical
sha, descriptor, checked, auth_json = _io.sha, _io.descriptor, _io.checked, _io.auth_json
read, write, atomic, immutable = _io.read, _io.write, _io.atomic, _io.immutable
data_bytes, clean, ensure_directory = _io.data_bytes, _io.clean, _io.ensure_directory
seal, verify_receipt, load_module = _io.seal, _io.verify_receipt, _io.load_module
event, progress, guard, initialize = _io.event, _io.progress, _io.guard, _io.initialize
SESSION = _io._SESSION


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('DPA1: ' + str(message))


class PilotClock:
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = time.time() - dt.datetime.fromisoformat(ACTIVE_START).timestamp()
        require(self.prelaunch >= 0., 'registered activity anchor precedes launch')
        self.start = time.monotonic()
        self.tick = self.start
        self.stage = 'engineering-pilot'
        self.closing = False
        self.phases = []

    def activity(self):
        return self.prelaunch + time.monotonic() - self.start

    def checkpoint(self, stage=None):
        if stage is not None:
            self.stage = stage
        row = dict(experiment='DPA1', attempt=self.attempt.name, stage=self.stage,
                   activity_seconds=self.activity(), hard_seconds=PILOT_LIMIT, reserve_seconds=RESERVE,
                   closing=self.closing, full_round_authorized=False)
        write(OUT / 'budget/latest.json', row)
        return row

    def guard(self):
        if self.activity() >= (PILOT_LIMIT if self.closing else PILOT_LIMIT - RESERVE):
            raise TimeoutError('DPA1 pilot cumulative activity boundary')
        if self.closing:
            return
        if fs(OUT / 'control/stop-request.json').exists():
            raise InterruptedError('DPA1 safe stop requested')
        if time.monotonic() - self.tick >= 10:
            self.tick = time.monotonic()
            self.checkpoint()

    @contextmanager
    def phase(self, stage):
        self.guard()
        self.checkpoint(stage)
        start = time.perf_counter()
        event(operation='DPA1_phase_start', phase=stage)
        try:
            yield
        finally:
            row = dict(phase=stage, seconds=time.perf_counter() - start)
            self.phases.append(row)
            event(operation='DPA1_phase_end', **row)
            self.checkpoint()
