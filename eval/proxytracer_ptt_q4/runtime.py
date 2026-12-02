"""New-run finite pilot clock; never reopen a completed historical budget."""
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
import json
import os
import time

from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4/run-01'
START='2026-11-15T04:34:00+00:00'
POLICY=dict(schema='PTT-Q4-pilot-resource-v1',start=START,hard_seconds=3600,
            reserve_seconds=300,diagnostic_hard_seconds=1800,
            production_authorized=False,old_unused_budget_reopened=False)


def read_ref(ref):
    c.require(isinstance(ref,dict) and set(ref)=={'path','sha256'},'canonical Q4 reference')
    rel=Path(ref['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in ref['path'],'relative workspace artifact')
    return c.read(ROOT/rel,ref['sha256'])


def activate():
    from eval.proxytracer_ptt_q3.runtime import _bind_analysis_source
    _bind_analysis_source()
    c.require(c.OUT in (c.PRIOR_OUT/'parse-r1',OUT),'one explicit fresh Q4 binding')
    c.OUT=OUT
    c.Clock=Clock
    policy=c.read(OUT/'control/resource-contract.json')
    c.require(policy==POLICY,'unchanged Q4 finite pilot policy')
    return Clock()


class Clock:
    def __init__(self):
        self.anchor=time.monotonic()
        self.initial=(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        c.require(self.initial>=0 and c.OUT==OUT,'current Q4 activity origin')
        self.hard,self.reserve=POLICY['hard_seconds'],POLICY['reserve_seconds']
        self.closing=False
        self.stage='engineering'
        self.events=[]
        self._batch=None
        state=OUT/'journals/access.jsonl'
        self.previous=None
        if c.fs(state).exists():
            for line in c.fs(state).read_text(encoding='utf-8').splitlines():
                record=json.loads(line)
                c.require(record['previous']==self.previous and record['sha256']==c.digest(record['event']),
                          'unbroken durable Q4 access chain')
                self.events.append(record['event']);self.previous=record['sha256']
        c.require(all(x['sequence']==i+1 for i,x in enumerate(self.events)),'ordered existing access journal')

    def activity(self):return self.initial+time.monotonic()-self.anchor

    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('Q4 cumulative one-hour pilot or five-minute closeout reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('Q4 requested safe stop')

    guard_engineering=guard

    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity())
            self._batch['operations'].append(row)
            return row
        row=dict(fields,operation=operation,sequence=len(self.events)+1,activity_seconds=self.activity())
        record=dict(previous=self.previous,event=row,sha256=c.digest(row))
        path=OUT/'journals/access.jsonl';c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        raw=(json.dumps(record,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
        with c.fs(path).open('ab') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        self.previous=record['sha256']
        self.events.append(row)
        return row

    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:
            yield
            return
        self._batch=dict(operation=operation,operations=[])
        outcome='complete'
        try:yield
        except BaseException:
            outcome='exception';raise
        finally:
            buffered=self._batch;self._batch=None
            # Preserve the attempted authorized roster even during safe stop.
            closing=self.closing;self.closing=True
            try:self.event(buffered['operation'],operations=buffered['operations'],outcome=outcome)
            finally:self.closing=closing

    def progress(self,stage,**fields):
        row=dict(fields,stage=stage,activity_seconds=self.activity(),hard_seconds=self.hard,
                 reserve_seconds=self.reserve)
        return c.put(OUT/'control/progress.json',row,replace=True)

    def seal_events(self):return c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    clock.closing=True
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    event=clock.seal_events()
    return c.put(OUT/'stops'/(stamp+'.json'),dict(status='stopped',stage=stage,
        exception=type(error).__name__,reason=str(error),activity_seconds=clock.activity(),
        access_events=event,old_results_preserved=True,production_started=False))
