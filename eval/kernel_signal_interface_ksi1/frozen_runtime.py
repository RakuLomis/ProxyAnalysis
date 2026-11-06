"""Finite inherited-budget clock for the authorized frozen120 extension."""
import contextlib,datetime as dt,threading,time,uuid
import common as c
DIR=c.OUT/'frozen-full'
START='2026-11-04T11:44:00+08:00'
LIMIT=3600.;RESERVE=300.

def authorize():
    origin=DIR/'budget/origin.json'
    if c.fs(origin).exists():return c.read(origin)
    previous=c.read(c.OUT/'budget/latest.json')
    c.require(previous['stage']=='stability-reviewed-closed-awaiting-next-contract'
        and abs(previous['activity_seconds']-2360.784656524658)<1.,'inherit latest closed SR1 clock; exclude confirmation wait')
    review=c.read(c.OUT/'stability-sr1/review-status.json')
    c.require(review['execution_completed'] and not review['implicit_attribution_qualified'],'close derivative branch unchanged')
    value=dict(passed=True,started_iso=START,started_unix=dt.datetime.fromisoformat(START).timestamp(),
        inherited_activity_seconds=previous['activity_seconds'],prior_closeout_charge_seconds=30.,
        hard_seconds=LIMIT,reserve_seconds=RESERVE,confirmation_wait_charged=False,parent_budget=previous,
        source_frozen_tasks=120,new_model_fits_allowed=0,new_Hessians_allowed=0,new_derivative_checks_allowed=0,
        actual_H_allowed=False,query_pre_allowed=False,target_U_training_numeric_allowed=False,A1_authorized=False,
        parent_review=c.descriptor(c.OUT/'stability-sr1/final-review-complete.json'),
        user_authorization='好的，请你继续：完整120源内冻结诊断，不新增训练或导数验收')
    c.immutable(origin,value);return value

class Clock:
    def __init__(self):
        o=c.read(DIR/'budget/origin.json');self.start=o['started_unix']
        self.inherited=o['inherited_activity_seconds']+o['prior_closeout_charge_seconds'];self.limit=LIMIT;self.reserve=RESERVE
        self.closing=False;self.session='ksi1-frozen-full-'+uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):raise TimeoutError('inherited1h budget/reserved5min closeout')
        if not self.closing and c.fs(DIR/'control/stop-request.json').exists():raise InterruptedError('frozen-full explicit stop')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        with self._lock:
            value=dict(passed=True,stage=stage,session=self.session,activity_seconds=self.activity(),hard_seconds=self.limit,
                reserve_seconds=self.reserve,remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,
                phases=self.phases,frozen_source_full=True,actual_H_started=False,A1_started=False,**fields)
            c.write(DIR/'budget/latest.json',value);c.write(c.OUT/'budget/latest.json',value)
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();begin=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-begin);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
