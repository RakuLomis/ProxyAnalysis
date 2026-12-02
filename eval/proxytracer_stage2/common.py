"""ProxyTracer Stage 2 append-only receipts and pilot activity budget."""

from datetime import datetime, timezone
from hashlib import file_digest
import json
from pathlib import Path
import time

from eval.proxytracer_stage1 import run as first


ROOT = first.ROOT
OUT = ROOT/'outputs/proxytracer-stage2/run-01'
DOC = ROOT/'docs/proxytracer-stage2'
PLAN = ROOT/'plan/ProxyTracer-stage2-model-performance-plan-20261111.md'
START = '2026-11-11T02:04:22+00:00'
PILOT_CAP = 3600
RESERVE = 300
ARMS = ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')
RECIPES = (
    dict(id='C0', lr=.0003, gamma=.0001),
    dict(id='C1', lr=.0003, gamma=.001),
    dict(id='C2', lr=.001, gamma=.0001),
    dict(id='C3', lr=.001, gamma=.001),
)
SELECT_SEED = 20261111
FINAL_SEEDS = (20261112, 20261113, 20261114)
_clock = None
_events = []


def require(ok, why):
    if not bool(ok):
        raise RuntimeError('ProxyTracer stage2: '+why)


def guard():
    if _clock is not None:
        _clock.guard()


def sha(path):
    guard()
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = ROOT/resolved
    with resolved.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def desc(path):
    path = Path(path)
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))


def checked(value, why='certified source'):
    guard()
    path = Path(value['path'])
    require(not path.is_absolute() and '..' not in path.parts, 'relative source path required')
    path = ROOT/path
    require(sha(path) == value['sha256'], 'changed '+why)
    return path


def read(value, why='metadata'):
    path = checked(value, why) if isinstance(value, dict) else Path(value)
    return json.loads(path.read_text(encoding='utf-8'))


def put(path, value, *, replace=False):
    guard()
    require(Path(path).is_relative_to(OUT) or Path(path).is_relative_to(DOC), 'own output path required')
    return first.put(Path(path), value, new=not replace)


def event(operation, **kwargs):
    guard()
    row = dict(sequence=len(_events)+1, operation=operation, **kwargs)
    _events.append(row)
    return row


class Clock:
    def __init__(self, home):
        global _clock

        self.home = home
        self.anchor = time.monotonic()
        self.initial = (datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        require(0 <= self.initial < PILOT_CAP-RESERVE, 'pilot activity anchor and remaining budget')
        self.closing = False
        _clock = self

    def activity(self):
        return self.initial+time.monotonic()-self.anchor

    def guard(self):
        require(self.activity() < PILOT_CAP-(0 if self.closing else RESERVE),
                'pilot cumulative activity limit or reserved closeout')

    def progress(self, stage, **fields):
        return first.put(self.home/'progress.json', dict(stage=stage, activity_seconds=self.activity(),
              cumulative_limit=PILOT_CAP, closeout_reserve=RESERVE, **fields), new=False)


def journal(path):
    return put(path, dict(events=_events))
