"""Approved five-hour continuation; inherit closed pilot, exclude user idle."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json, math, os, time
from eval.proxytracer_ptt_full import common as c

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/full/run-01'
START = '2026-11-16T08:19:14+00:00'
INHERIT = dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/run-01/closeout/results-complete.json',
    sha256='51794d4592acae2d77812b4f1c2671d2e99d90b09dc8f6075a26342b088a4b3c')
POLICY = dict(schema='PTT-Q4-F1-NR2-full-resources-v1', start=START, inheritance=INHERIT,
    inherited_activity_seconds=4626.754317, hard_seconds=18000, forecast_seconds=14400,
    reserve_seconds=300, production_authorized=True, validation_numeric_authorized=True,
    validation_only_after_all_models_sealed=True, outer_test_authorized=False,
    numerical_policy='ordered-parent-segment-fp64-accumulate-v1',
    maximum_A_updates=300, maximum_B_updates=1200, expected_forecast_gate_stops=True)


def read_ref(reference):
    c.require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'canonical full NR2 reference')
    path = Path(reference['path'])
    c.require(not path.is_absolute() and '..' not in path.parts and ':' not in reference['path'], 'relative artifact')
    return c.read(ROOT/path, reference['sha256'])


def bind():
    # Historical Reader's fixed authority; all writes owned by this nested/new namespace.
    from eval.proxytracer_ptt_q4_f1.runtime import bind as prior_bind
    prior_bind()


class Clock:
    def __init__(self):
        value = read_ref(INHERIT)
        c.require(value['passed'] and not value['production_started'] and
            value['activity_seconds'] == POLICY['inherited_activity_seconds'], 'latest closed pilot activity')
        self.initial = value['activity_seconds'] + (datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.anchor = time.monotonic(); self.hard = 18000; self.forecast = 14400; self.reserve = 300
        self.closing = False; self.events = []; self.previous = None; self._batch = None
        self.remaining_A = 300; self.remaining_B = 1200
        self.rates = dict(A=11.23021119972691, B=1.7742237001657486)
        self.job = None; self.job_steps = 0
        path = OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row = json.loads(line)
                c.require(row['previous'] == self.previous and row['sha256'] == c.digest(row['event']), 'full access chain')
                self.events.append(row['event']); self.previous = row['sha256']
        c.require(all(v['sequence'] == n+1 for n, v in enumerate(self.events)), 'ordered full journal')

    def activity(self): return self.initial + time.monotonic()-self.anchor

    def guard(self):
        if self.activity() >= self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('NR2 full five-hour cumulative hard limit / five-minute reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('NR2 full requested safe stop')

    def admission(self, remaining_A=None, remaining_B=None):
        self.guard()
        a = self.remaining_A if remaining_A is None else remaining_A
        b = self.remaining_B if remaining_B is None else remaining_B
        forecast = self.activity()+1.35*(a*self.rates['A']+b*self.rates['B'])+900
        if forecast > self.forecast:
            raise TimeoutError(f'NR2 full conservative cumulative forecast {forecast:.3f}s exceeds 14400s gate')
        return forecast

    def begin_job(self, name): self.job = name; self.job_steps = 0

    def observe_step(self, phase, seconds):
        c.require(phase in ('A', 'B') and math.isfinite(seconds) and seconds > 0, 'finite phase timing')
        self.job_steps += 1
        if phase == 'A': self.remaining_A -= 1
        else: self.remaining_B -= 1
        if self.job_steps >= 2: self.rates[phase] = max(self.rates[phase], float(seconds))
        if self.job_steps == 3 or self.job_steps % 20 == 0:
            forecast = self.admission()
            self.progress('measured-forecast', job=self.job, completed_job_steps=self.job_steps,
                remaining_A=self.remaining_A, remaining_B=self.remaining_B, rates=self.rates,
                conservative_cumulative_seconds=forecast)

    def event(self, operation, **fields):
        self.guard()
        if self._batch is not None:
            row = dict(fields, operation=operation, activity_seconds=self.activity())
            self._batch['operations'].append(row); return row
        row = dict(fields, operation=operation, sequence=len(self.events)+1, activity_seconds=self.activity())
        value = dict(previous=self.previous, event=row, sha256=c.digest(row))
        path = OUT/'journals/access.jsonl'; c.fs(path.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(path).open('ab') as f:
            f.write((json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)+'\n').encode())
            f.flush(); os.fsync(f.fileno())
        self.events.append(row); self.previous = value['sha256']; return row

    @contextmanager
    def batch_events(self, operation):
        if self._batch is not None: yield; return
        self._batch = dict(operation=operation, operations=[]); outcome = 'complete'
        try: yield
        except BaseException: outcome = 'exception'; raise
        finally:
            row = self._batch; self._batch = None; old = self.closing; self.closing = True
            try: self.event(row['operation'], operations=row['operations'], outcome=outcome)
            finally: self.closing = old

    def progress(self, stage, **fields):
        self.guard()
        return c.put(OUT/'control/progress.json', dict(fields, stage=stage, activity_seconds=self.activity(),
            hard_seconds=self.hard, forecast_seconds=self.forecast, reserve_seconds=self.reserve,
            production_authorized=True, outer_test_authorized=False), replace=True)

    def seal_events(self): return c.put(OUT/'control/access-events.json', self.events, replace=True)


def stop(clock, error, stage):
    import traceback
    clock.closing = True; events = clock.seal_events()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return c.put(OUT/'stops'/f'{stamp}.json', dict(status='stopped', stage=stage,
        error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc(),
        activity_seconds=clock.activity(), hard_seconds=18000, forecast_seconds=14400,
        events=events, original_stops_preserved=True, automatic_restart=False, outer_test_reads=0))
