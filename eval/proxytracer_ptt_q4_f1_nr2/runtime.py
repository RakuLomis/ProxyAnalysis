from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import json,os,time
from eval.proxytracer_ptt_full import common as c

ROOT=Path(__file__).resolve().parents[2]
OLD_OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
OUT=OLD_OUT/'nr2/run-01'
START='2026-11-16T07:28:45+00:00'
INHERIT=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/nr1/run-01/closeout/results-complete-r1.json',
    sha256='2af99bda05128ffc5899862aee14d88bde7d25bd7a15b23d5fe740134fa70ee2')
POLICY=dict(schema='PTT-Q4-F1-NR2-resources-v1',start=START,inheritance=INHERIT,
    inherited_activity_seconds=3322.48394,hard_seconds=6300,reserve_seconds=300,
    production_authorized=False,validation_numeric_authorized=False,outer_test_authorized=False,
    registered_real_sequences=3,maximum_disposable_optimizer_updates=25,
    pooling_policy='ordered-parent-segment-fp64-accumulate-v1',
    numerical_candidate_count=1,automatic_backend_or_tolerance_search=False)


def read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical NR2 reference')
    rel=Path(reference['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in reference['path'],'relative NR2 source')
    return c.read(ROOT/rel,reference['sha256'])


def bind():
    from eval.proxytracer_ptt_q4_f1.runtime import bind as previous_bind
    previous_bind()  # Historical Reader authority only, not its expired Clock.


class Clock:
    def __init__(self):
        inherited=read_ref(INHERIT)
        c.require(inherited['passed'] and inherited['activity_seconds']==3322.48394,'latest closed NR1 activity')
        self.initial=3322.48394+(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        self.anchor=time.monotonic();self.hard,self.reserve=6300,300
        self.closing=False;self.events=[];self.previous=None;self._batch=None
        path=OUT/'journals/access.jsonl'
        if c.fs(path).exists():
            for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                c.require(row['previous']==self.previous and row['sha256']==c.digest(row['event']),'NR2 access hash chain')
                self.events.append(row['event']);self.previous=row['sha256']
        c.require(all(v['sequence']==i+1 for i,v in enumerate(self.events)),'ordered NR2 journal')
        self.comparison_count=0
    def activity(self):return self.initial+time.monotonic()-self.anchor
    def guard(self):
        if self.activity()>=self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('NR2 cumulative 105-minute cap / five-minute reserve')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():raise InterruptedError('NR2 safe stop requested')
    guard_engineering=guard
    def event(self,operation,**fields):
        self.guard()
        if self._batch is not None:
            row=dict(fields,operation=operation,activity_seconds=self.activity());self._batch['operations'].append(row);return row
        row=dict(fields,operation=operation,sequence=len(self.events)+1,activity_seconds=self.activity())
        entry=dict(previous=self.previous,event=row,sha256=c.digest(row));path=OUT/'journals/access.jsonl'
        c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(path).open('ab') as f:
            f.write((json.dumps(entry,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
        self.events.append(row);self.previous=entry['sha256'];return row
    @contextmanager
    def batch_events(self,operation):
        if self._batch is not None:yield;return
        self._batch=dict(operation=operation,operations=[]);outcome='complete'
        try:yield
        except BaseException:outcome='exception';raise
        finally:
            row=self._batch;self._batch=None;before=self.closing;self.closing=True
            try:self.event(row.pop('operation'),**row,outcome=outcome)
            finally:self.closing=before
    def progress(self,stage,**fields):
        self.guard();c.require(not fields.get('production_authorized',False),'NR2 engineering only')
        c.put(OUT/'control/progress.json',{**fields,'stage':stage,'activity_seconds':self.activity(),
            'hard_seconds':self.hard,'reserve_seconds':self.reserve,'production_authorized':False},replace=True)
    def seal_events(self):c.put(OUT/'control/access-events.json',self.events,replace=True)


def stop(clock,error,stage):
    import traceback
    clock.closing=True;stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return c.put(OUT/'stops'/f'{stamp}.json',dict(status='stopped',stage=stage,error_type=type(error).__name__,
        error=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),hard_seconds=6300,
        original_stops_preserved=True,automatic_restart=False,production_started=False))
