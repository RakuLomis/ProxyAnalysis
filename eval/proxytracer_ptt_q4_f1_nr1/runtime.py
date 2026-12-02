"""Finite diagnostic continuation, inheriting the last closed activity."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import json,os,time
from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
PRIOR_OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
OUT=PRIOR_OUT/'nr1/run-01'
START='2026-11-16T03:59:40+00:00'
INHERIT=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/closeout/stop-analysis-complete.json',
    sha256='29cd6cda0cc7b0e2fd70ba695dce48f34cf001b1b4767817eb3786fa8655a0f8')
POLICY=dict(schema='PTT-Q4-F1-NR1-finite-diagnostic-v1',start=START,inheritance=INHERIT,
    inherited_activity_seconds=1824.346673,hard_seconds=3600,reserve_seconds=300,
    maximum_registered_sequences=1,sequence='original B30 prefix then same A6 retain/replay',
    maximum_disposable_optimizer_updates=4,production_authorized=False,
    validation_numeric_authorized=False,outer_test_authorized=False,
    settings_and_original_tolerances_unchanged=True)


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical NR1 reference')
    path=reference['path'];rel=Path(path)
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in path,'relative NR1 source')
    return c.read(ROOT/rel,reference['sha256'])


def bind():
    from eval.proxytracer_ptt_q4_f1.runtime import bind as prior_bind
    prior_bind()  # Reader namespace is a read authority; its expired Clock is never activated.


class Clock:
    def __init__(self):
        previous=read_ref(INHERIT)
        c.require(previous['passed'] and previous['activity_seconds']==1824.346673
            and previous['status']=='stop_analyzed_numeric_acceptance_pending','last closed diagnostic inheritance')
        self.initial=1824.346673+(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.anchor=time.monotonic();self.hard,self.reserve=3600,300
        self.events=[];self.previous=None;self._batch=None;self.closing=False
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                c.require(row['previous']==self.previous and row['sha256']==c.digest(row['event']),'NR1 access hash chain')
                self.events.append(row['event']);self.previous=row['sha256']
        c.require(all(x['sequence']==i+1 for i,x in enumerate(self.events)),'NR1 ordered access chain')

    def activity(self):return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('NR1 inherited one-hour cap / five-minute closeout reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():raise InterruptedError('NR1 safe stop requested')
    guard_engineering=guard
    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity());self._batch['operations'].append(row);return row
        row=dict(fields,operation=operation,sequence=len(self.events)+1,activity_seconds=self.activity())
        item=dict(previous=self.previous,event=row,sha256=c.digest(row));p=OUT/'journals/access.jsonl'
        c.fs(p.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(p).open('ab') as f:
            f.write((json.dumps(item,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=item['sha256'];return row
    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:yield;return
        self._batch=dict(operation=operation,operations=[]);outcome='complete'
        try:yield
        except BaseException:outcome='exception';raise
        finally:
            row=self._batch;self._batch=None;old=self.closing;self.closing=True
            try:self.event(row.pop('operation'),**row,outcome=outcome)
            finally:self.closing=old
    def progress(self,stage,**fields):
        self.guard();c.require(not fields.get('production_authorized',False),'NR1 remains diagnostic only')
        c.put(OUT/'control/progress.json',{**fields,'stage':stage,'activity_seconds':self.activity(),
            'hard_seconds':self.hard,'reserve_seconds':self.reserve,'production_authorized':False},replace=True)
    def seal_events(self):c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    import traceback
    clock.closing=True;stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return c.put(OUT/'stops'/f'{stamp}.json',dict(status='stopped',stage=stage,error_type=type(error).__name__,
        error=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),hard_seconds=3600,
        original_stop_preserved=True,automatic_restart=False,production_started=False))
