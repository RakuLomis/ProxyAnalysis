"""Independent one-hour O1 pilot. No production or outer numerical capability."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json, os, time
from eval.proxytracer_ptt_full import common as c

ROOT = Path(__file__).resolve().parents[2]
OLD_OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
OUT = OLD_OUT/'o1/run-01'
START = '2026-11-16T12:18:34+00:00'
POLICY = dict(schema='PTT-Q4-F1-O1-engineering-resources-v1', start=START,
    hard_seconds=3600, reserve_seconds=300, production_authorized=False,
    validation_numeric_authorized=False, outer_test_numeric_authorized=False,
    inherited_activity_seconds=0, previous_budget_reopened=False,
    engineering_maximum_A_updates=9, engineering_maximum_B_updates=12,
    maximum_disposable_optimizer_updates=21, fixed_real_repetitions=3,
    pooling_policy='ordered-parent-segment-fp64-accumulate-v1')


def read_ref(reference):
    c.require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'canonical O1 artifact')
    path = Path(reference['path'])
    c.require(not path.is_absolute() and '..' not in path.parts and ':' not in reference['path'], 'relative O1 artifact')
    return c.read(ROOT/path, reference['sha256'])


def bind():
    from eval.proxytracer_ptt_q4_f1.runtime import bind as prior_bind
    prior_bind()  # Read-only historical source authority; old clocks not activated.


class Clock:
    def __init__(self):
        self.initial = (datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.anchor = time.monotonic(); self.hard = 3600; self.reserve = 300
        self.closing = False; self.events = []; self.previous = None; self._batch = None
        self.comparison_count = 0
        path = OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row = json.loads(line)
                c.require(row['previous'] == self.previous and row['sha256'] == c.digest(row['event']), 'O1 access chain')
                self.events.append(row['event']); self.previous = row['sha256']
        c.require(all(r['sequence'] == i+1 for i,r in enumerate(self.events)), 'ordered O1 events')

    def activity(self): return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity() >= self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('O1 independent one-hour pilot cap / five-minute reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('O1 requested safe stop')
    guard_engineering = guard

    def event(self, operation, **fields):
        self.guard()
        if self._batch is not None:
            value = dict(fields, operation=operation, activity_seconds=self.activity())
            self._batch['operations'].append(value); return value
        row = dict(fields, operation=operation, sequence=len(self.events)+1, activity_seconds=self.activity())
        value = dict(previous=self.previous, event=row, sha256=c.digest(row))
        path = OUT/'journals/access.jsonl'; c.fs(path.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(path).open('ab') as stream:
            stream.write((json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)+'\n').encode())
            stream.flush(); os.fsync(stream.fileno())
        self.events.append(row); self.previous = value['sha256']; return row

    @contextmanager
    def batch_events(self, operation):
        if self._batch is not None: yield; return
        self._batch = dict(operation=operation, operations=[]); outcome = 'complete'
        try: yield
        except BaseException: outcome = 'exception'; raise
        finally:
            value = self._batch; self._batch = None; old = self.closing; self.closing = True
            try: self.event(value['operation'], operations=value['operations'], outcome=outcome)
            finally: self.closing = old

    def progress(self, stage, **fields):
        self.guard(); c.require(not fields.get('production_authorized', False), 'O1 pilot only')
        return c.put(OUT/'control/progress.json', dict(fields, stage=stage, activity_seconds=self.activity(),
            hard_seconds=3600, reserve_seconds=300, production_authorized=False, outer_test_authorized=False), replace=True)
    def seal_events(self): return c.put(OUT/'control/access-events.json', self.events, replace=True)


def stop(clock, error, stage):
    import traceback
    clock.closing = True; events = clock.seal_events()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return c.put(OUT/'stops'/f'{stamp}.json', dict(status='stopped', stage=stage, error_type=type(error).__name__,
        error=str(error), traceback=traceback.format_exc(), activity_seconds=clock.activity(),
        hard_seconds=3600, production_started=False, old_stops_preserved=True,
        events=events, automatic_restart=False, test_numeric_reads=0))
