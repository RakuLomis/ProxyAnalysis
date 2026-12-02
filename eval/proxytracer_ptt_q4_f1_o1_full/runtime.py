"""Approved cumulative 3h/2.4h O1 continuation, excluding user idle."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import json,math,os,time
from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01'
START='2026-11-16T12:41:20+00:00'
INHERIT=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/o1/run-01/closeout/results-complete-r1.json',
    sha256='f2766dd78660d32b6d3a68c8e42ac8043a8e59e0506d8fd4b8cee29c1a46691f')
POLICY=dict(schema='PTT-Q4-F1-O1-full-resources-v1',start=START,inheritance=INHERIT,
    inherited_activity_seconds=1273.726944,hard_seconds=10800,forecast_seconds=8640,reserve_seconds=300,
    production_authorized=True,test_numeric_authorized=True,outer_test_numeric_authorized=True,
    test_requires_all_models_sealed=True,validation_numeric_authorized=False,
    test_pre_authorized=False,other_H_or_U_authorized=False,validation_authorized=False,
    maximum_A_updates=100,maximum_B_updates=600,expected_forecast_gate_stops=True,
    pooling_policy='ordered-parent-segment-fp64-accumulate-v1')


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical O1 full reference')
    path=Path(reference['path'])
    c.require(not path.is_absolute() and '..' not in path.parts and ':' not in reference['path'],'relative full reference')
    return c.read(ROOT/path,reference['sha256'])


def bind():
    from eval.proxytracer_ptt_q4_f1.runtime import bind as old_bind
    old_bind()


class Clock:
    def __init__(self):
        inherited=read_ref(INHERIT)
        c.require(inherited['passed'] and not inherited['production_started'] and
            inherited['activity_seconds']==POLICY['inherited_activity_seconds'],'latest closed O1 pilot')
        self.initial=inherited['activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.anchor=time.monotonic();self.hard=10800;self.forecast=8640;self.reserve=300
        self.closing=False;self.events=[];self.previous=None;self._batch=None
        self.remaining_A=100;self.remaining_B=600
        self.rates=dict(A=17.259793399833143,B=1.888568399939686)
        self.job=None;self.job_steps=0
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                c.require(row['previous']==self.previous and row['sha256']==c.digest(row['event']),'full O1 event hash chain')
                self.events.append(row['event']);self.previous=row['sha256']
        c.require(all(v['sequence']==n+1 for n,v in enumerate(self.events)),'ordered O1 full events')

    def activity(self):return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('O1 cumulative three-hour hard cap / five-minute reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('O1 full requested safe stop')
    def admission(self):
        self.guard();estimate=self.activity()+1.35*(self.remaining_A*self.rates['A']+self.remaining_B*self.rates['B'])+900
        if estimate>self.forecast:raise TimeoutError(f'O1 conservative cumulative forecast {estimate:.3f}s exceeds 8640s gate')
        return estimate
    def begin_job(self,key):self.job=key;self.job_steps=0
    def observe_step(self,phase,seconds):
        c.require(phase in ('A','B') and math.isfinite(seconds) and seconds>0,'finite measured update')
        self.job_steps+=1
        if phase=='A':self.remaining_A-=1
        else:self.remaining_B-=1
        if self.job_steps>=2:self.rates[phase]=max(self.rates[phase],float(seconds))
        if self.job_steps==3 or self.job_steps%20==0:
            forecast=self.admission()
            self.progress('measured-forecast',job=self.job,completed_job_steps=self.job_steps,
                remaining_A=self.remaining_A,remaining_B=self.remaining_B,rates=self.rates,
                conservative_cumulative_seconds=forecast)
    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            value=dict(fields,operation=operation,activity_seconds=self.activity())
            self._batch['operations'].append(value);return value
        row=dict(fields,operation=operation,sequence=len(self.events)+1,activity_seconds=self.activity())
        value=dict(previous=self.previous,event=row,sha256=c.digest(row));path=OUT/'journals/access.jsonl'
        c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(path).open('ab') as f:
            f.write((json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=value['sha256'];return row
    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:yield;return
        self._batch=dict(operation=operation,operations=[]);outcome='complete'
        try:yield
        except BaseException:outcome='exception';raise
        finally:
            value=self._batch;self._batch=None;old=self.closing;self.closing=True
            try:self.event(value['operation'],operations=value['operations'],outcome=outcome)
            finally:self.closing=old
    def progress(self,stage,**fields):
        self.guard()
        return c.put(OUT/'control/progress.json',dict(fields,stage=stage,activity_seconds=self.activity(),
            hard_seconds=self.hard,forecast_seconds=self.forecast,reserve_seconds=self.reserve,
            production_authorized=True,test_pre_authorized=False),replace=True)
    def seal_events(self):return c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    import traceback
    clock.closing=True;events=clock.seal_events();stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return c.put(OUT/'stops'/f'{stamp}.json',dict(status='stopped',stage=stage,error_type=type(error).__name__,
        error=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),hard_seconds=10800,
        forecast_seconds=8640,events=events,old_stops_preserved=True,automatic_restart=False))
