"""One-hour engineering contract; no production or held-out numerical access."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import time
from eval.proxytracer_ptt_full import common as c

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
START = '2026-11-16T02:51:00+00:00'
POLICY = dict(schema='PTT-Q4-F1-engineering-resources-v1', start=START,
    hard_seconds=3600, reserve_seconds=300, production_authorized=False,
    validation_numeric_authorized=False, outer_test_authorized=False,
    old_activity_or_unused_budget_inherited=False)


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'}, 'canonical Q4-F1 reference')
    value=reference['path'];relative=Path(value)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in value,
              'workspace-relative Q4-F1 source')
    return c.read(ROOT/relative, reference['sha256'])


def bind():
    c.require(c.OUT in (c.PRIOR_OUT/'parse-r1',OUT),'one independent Q4-F1 owner')
    c.OUT=OUT
    from eval.proxytracer_ptt_q3.runtime import _bind_analysis_source
    _bind_analysis_source()


def activate():
    bind()
    c.require(c.read(OUT/'control/resource-contract.json')==POLICY, 'approved finite pilot resources')
    c.Clock=Clock
    return Clock()


class Clock:
    def __init__(self):
        self.anchor=time.monotonic()
        self.initial=(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.hard,self.reserve=3600,300
        self.closing=False;self.events=[];self.previous=None;self._batch=None
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                c.require(row['previous']==self.previous and row['sha256']==c.digest(row['event']), 'Q4-F1 access chain')
                self.events.append(row['event']);self.previous=row['sha256']
        c.require(all(x['sequence']==i+1 for i,x in enumerate(self.events)), 'ordered Q4-F1 access events')

    def activity(self):return self.initial+time.monotonic()-self.anchor

    def guard(self):
        if self.activity() >= self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('Q4-F1 one-hour cumulative engineering cap / five-minute closeout reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('Q4-F1 requested safe stop')

    guard_engineering=guard

    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity())
            self._batch['operations'].append(row);return row
        row=dict(fields,operation=operation,sequence=len(self.events)+1,activity_seconds=self.activity())
        item=dict(previous=self.previous,event=row,sha256=c.digest(row))
        path=OUT/'journals/access.jsonl';c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        raw=(json.dumps(item,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
        with c.fs(path).open('ab') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=item['sha256'];return row

    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:
            yield;return
        self._batch=dict(operation=operation,operations=[]);outcome='complete'
        try:yield
        except BaseException:
            outcome='exception';raise
        finally:
            value=self._batch;self._batch=None
            prior=self.closing;self.closing=True
            try:self.event(value.pop('operation'),**value,outcome=outcome)
            finally:self.closing=prior

    def progress(self,stage,**fields):
        self.guard()
        c.require(fields.get('production_authorized',False) is False,'pilot never authorizes production')
        value={**fields,'stage':stage,'activity_seconds':self.activity(),
               'hard_seconds':self.hard,'reserve_seconds':self.reserve,'production_authorized':False}
        c.put(OUT/'control/progress.json',value,replace=True)

    def seal_events(self):
        c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    clock.closing=True
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    import traceback
    return c.put(OUT/'stops'/f'{stamp}.json',dict(status='stopped',stage=stage,
        error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc(),
        activity_seconds=clock.activity(),hard_seconds=clock.hard,production_started=False,
        old_results_preserved=True,automatic_restart=False))
