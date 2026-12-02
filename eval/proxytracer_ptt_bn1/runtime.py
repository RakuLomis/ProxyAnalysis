"""Independent one-hour BN1 pilot clock and durable batched access journal."""
from datetime import datetime,timezone
from pathlib import Path
from contextlib import contextmanager
import json,os,time
from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/run-01'
START='2026-11-15T12:15:00+00:00'
POLICY=dict(schema='PTT-BN1-P0-P2-resource-v1',start=START,hard_seconds=3600,reserve_seconds=300,
    source_P3_training_authorized=False,external_test_authorized=False,prior_budget_reopened=False)


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical BN1 reference')
    rel=Path(reference['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in reference['path'],'workspace-relative artifact')
    return c.read(ROOT/rel,reference['sha256'])


def bind():
    c.require(c.OUT in (c.PRIOR_OUT/'parse-r1',OUT),'fresh explicit BN1 binding')
    c.OUT=OUT
    from eval.proxytracer_ptt_q3.runtime import _bind_analysis_source
    _bind_analysis_source()


def activate():
    bind();c.require(c.read(OUT/'control/resource-contract.json')==POLICY,'unchanged approved BN1 pilot resources')
    c.Clock=Clock
    return Clock()


class Clock:
    def __init__(self):
        self.anchor=time.monotonic();self.initial=(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        c.require(self.initial>=0 and c.OUT==OUT,'valid BN1 start and owner')
        self.hard,self.reserve=3600,300;self.closing=False;self.events=[];self.previous=None;self._batch=None
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                item=json.loads(line)
                c.require(item['previous']==self.previous and item['sha256']==c.digest(item['event']),'durable access chain')
                self.events.append(item['event']);self.previous=item['sha256']
        c.require(all(e['sequence']==i+1 for i,e in enumerate(self.events)),'ordered BN1 access events')

    def activity(self):return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):raise TimeoutError('BN1 one-hour pilot / closeout reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():raise InterruptedError('BN1 requested stop')
    guard_engineering=guard

    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity());self._batch['operations'].append(row);return row
        row=dict(fields,sequence=len(self.events)+1,operation=operation,activity_seconds=self.activity())
        record=dict(event=row,previous=self.previous,sha256=c.digest(row));path=OUT/'journals/access.jsonl'
        c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        raw=(json.dumps(record,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
        with c.fs(path).open('ab') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=record['sha256'];return row

    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:yield;return
        self._batch=dict(operation=operation,operations=[]);outcome='complete'
        try:yield
        except BaseException:outcome='exception';raise
        finally:
            value=self._batch;self._batch=None;closing=self.closing;self.closing=True
            try:self.event(value['operation'],operations=value['operations'],outcome=outcome)
            finally:self.closing=closing

    def progress(self,stage,**fields):
        return c.put(OUT/'control/progress.json',dict(fields,stage=stage,activity_seconds=self.activity(),
            hard_seconds=self.hard,reserve_seconds=self.reserve),replace=True)
    def seal_events(self):return c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    clock.closing=True;events=clock.seal_events();stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    return c.put(OUT/'stops'/(stamp+'.json'),dict(status='stopped',stage=stage,error=type(error).__name__,
        reason=str(error),activity_seconds=clock.activity(),events=events,source_P3_started=False,old_results_preserved=True))
