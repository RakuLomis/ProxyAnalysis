"""B1 append-only provenance and the independently capped statistical pilot."""

from datetime import datetime, timezone
from hashlib import file_digest
from pathlib import Path
import json
import time

from eval.proxytracer_stage1 import run as first

ROOT = first.ROOT
OUT = ROOT/'outputs/proxytracer-baseline/run-01/stat'
DOC = ROOT/'docs/proxytracer-baseline'
PLAN = ROOT/'plan/ProxyTracer-B1-rich-input-performance-plan-20261111.md'
HOME = OUT/'pilot/a01'
START = '2026-11-11T09:38:31+00:00'
CAP, RESERVE = 3600, 300
ARMS = ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')
RECIPES = tuple(dict(id=f'C{i}', lr=lr, gamma=gamma)
                for i, (lr, gamma) in enumerate((lr, g) for lr in (.0003, .001)
                                                for g in (.0001, .001, .01)))
LR_LAMBDAS = (.0001, .001, .0025, .01, .1)
SELECT_SEED = 20261112
FINAL_SEEDS = (20261113, 20261114, 20261115)
PILOT_ROLES = ('S1-URL-shadowsocks-1', 'S1-DOM-shadowsocks-1',
               'S2-URL-pooled-1', 'S2-DOM-pooled-1')
TOLERANCES = dict(parameters_atol=5e-5, logits_atol=1e-4, logits_rtol=1e-4,
                  gradient_atol=1e-4, gradient_rtol=1e-4)
_clock = None
_events = []


def require(ok, why):
    if not bool(ok):
        raise RuntimeError('ProxyTracer B1: '+why)


def guard():
    if _clock is not None:
        _clock.guard()


def sha(path):
    guard()
    path = Path(path)
    if not path.is_absolute():
        path = ROOT/path
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def desc(path):
    path = Path(path)
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))


def checked(value, why='source'):
    guard()
    path = Path(value['path'])
    require(not path.is_absolute() and '..' not in path.parts, 'canonical relative source')
    path = ROOT/path
    require(sha(path) == value['sha256'], 'changed '+why)
    return path


def read(value, why='metadata'):
    path = checked(value, why) if isinstance(value, dict) else Path(value)
    return json.loads(path.read_text(encoding='utf-8'))


def put(path, value, *, replace=False):
    guard()
    path = Path(path)
    require(path.is_relative_to(OUT) or path.is_relative_to(DOC), 'own output namespace')
    return first.put(path, value, new=not replace)


def event(operation, **fields):
    guard()
    entry = dict(sequence=len(_events)+1, operation=operation, **fields)
    _events.append(entry)
    return entry


class Clock:
    def __init__(self, home=HOME):
        global _clock
        self.home, self.anchor = home, time.monotonic()
        self.initial = (datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.closing = False
        require(0 <= self.initial < CAP-RESERVE, 'approved independent statistical pilot clock')
        _clock = self

    def activity(self):
        return self.initial+time.monotonic()-self.anchor

    def guard(self):
        require(self.activity() < CAP-(0 if self.closing else RESERVE), 'pilot cap or closeout reserve')

    def progress(self, stage, **fields):
        return first.put(self.home/'progress.json', dict(stage=stage, activity_seconds=self.activity(),
                         cumulative_limit=CAP, closeout_reserve=RESERVE, **fields), new=False)
