"""User-approved P3 budget, inheriting the closed pilot but excluding idle time."""
from datetime import datetime,timezone
from pathlib import Path
from contextlib import contextmanager
import json,os,time
from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/p3/run-01'
START='2026-11-15T13:54:00+00:00'
INHERIT=dict(path='outputs/proxytracer-ptt-full/bn1/run-01/closeout/final-verification.json',
            sha256='37a7b8f24af877b350c1120bdf269e0704faded1278c2d3c01f938b34674d521')
POLICY=dict(schema='PTT-BN1-P3-resources-v1',start=START,inheritance=INHERIT,
    inherited_activity_seconds=1563.403191,hard_seconds=18000,forecast_seconds=14400,reserve_seconds=300,
    source_training_authorized=True,outer_test_authorized=False,unused_old_budget_reopened=False)


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical P3 artifact')
    rel=Path(reference['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in reference['path'],'relative P3 artifact')
    return c.read(ROOT/rel,reference['sha256'])


def bind():
    c.require(c.OUT in (c.PRIOR_OUT/'parse-r1',OUT),'explicit fresh P3 owner')
    c.OUT=OUT
    from eval.proxytracer_ptt_q3.runtime import _bind_analysis_source
    _bind_analysis_source()


def activate():
    bind();c.require(c.read(OUT/'control/resource-contract.json')==POLICY,'approved five/four-hour policy')
    previous=read_ref(INHERIT)
    c.require(previous['passed'] and previous['activity_seconds']==POLICY['inherited_activity_seconds'],'exact latest pilot inheritance')
    c.Clock=Clock;return Clock()


class Clock:
    def __init__(self):
        self.anchor=time.monotonic();self.initial=1563.403191+(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.hard,self.reserve,self.forecast=18000,300,14400;self.closing=False;self.events=[];self.previous=None;self._batch=None
        self.remaining_A,self.remaining_B=300,1200
        self.rates={'A':14.934203300159425,'B':1.3240555999800563}
        self.job_steps=0;self.job=None
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                c.require(row['previous']==self.previous and row['sha256']==c.digest(row['event']),'P3 audit chain')
                self.events.append(row['event']);self.previous=row['sha256']
        c.require(all(r['sequence']==i+1 for i,r in enumerate(self.events)),'P3 audit sequence')

    def activity(self):return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):raise TimeoutError('P3 five-hour cumulative hard cap / reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():raise InterruptedError('P3 requested safe stop')
    def admission(self,remaining_A,remaining_B,*,A_seconds=14.934203300159425,B_seconds=1.3240555999800563,overhead=900.):
        self.guard();forecast=self.activity()+1.35*(remaining_A*A_seconds+remaining_B*B_seconds)+overhead
        if forecast>self.forecast:raise TimeoutError(f'P3 conservative forecast {forecast:.2f}s exceeds approved 14400s gate')
        return forecast
    def begin_job(self,name):self.job=name;self.job_steps=0
    def observe_step(self,phase,seconds):
        c.require(phase in ('A','B') and seconds>0,'finite measured P3 phase timing')
        self.job_steps+=1
        if phase=='A':self.remaining_A-=1
        else:self.remaining_B-=1
        if self.job_steps>=2:self.rates[phase]=max(self.rates[phase],float(seconds))
        if self.job_steps==3 or self.job_steps%20==0:
            value=self.admission(self.remaining_A,self.remaining_B,A_seconds=self.rates['A'],B_seconds=self.rates['B'])
            self.progress('P3-measured-forecast',job=self.job,phase=phase,completed_job_steps=self.job_steps,
                remaining_A=self.remaining_A,remaining_B=self.remaining_B,A_rate=self.rates['A'],B_rate=self.rates['B'],
                conservative_cumulative_forecast=value)
    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity());self._batch['operations'].append(row);return row
        row=dict(fields,sequence=len(self.events)+1,operation=operation,activity_seconds=self.activity())
        value=dict(previous=self.previous,event=row,sha256=c.digest(row));path=OUT/'journals/access.jsonl'
        c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
        with c.fs(path).open('ab') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=value['sha256'];return row
    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:yield;return
        self._batch=dict(operation=operation,operations=[]);status='complete'
        try:yield
        except BaseException:status='exception';raise
        finally:
            row=self._batch;self._batch=None;old=self.closing;self.closing=True
            try:self.event(row['operation'],operations=row['operations'],outcome=status)
            finally:self.closing=old
    def progress(self,stage,**fields):
        return c.put(OUT/'control/progress.json',dict(fields,stage=stage,activity_seconds=self.activity(),
            hard_seconds=self.hard,forecast_seconds=self.forecast,reserve_seconds=self.reserve),replace=True)
    def seal_events(self):return c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    clock.closing=True;events=clock.seal_events();stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    return c.put(OUT/'stops'/(stamp+'.json'),dict(status='stopped',stage=stage,reason=str(error),
        exception=type(error).__name__,activity_seconds=clock.activity(),events=events,old_results_preserved=True,
        outer_test_reads=0,settings_changed=False))
