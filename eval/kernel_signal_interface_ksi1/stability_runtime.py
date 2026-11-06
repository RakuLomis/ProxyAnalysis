"""Inherited KSI1 activity clock; excludes the user-confirmation interval."""
import contextlib,datetime as dt,threading,time,uuid
import common as c
DIR=c.OUT/'stability-sr1'
START='2026-11-04T11:00:30+08:00'
LIMIT=3600.;RESERVE=300.

def authorize():
    c.require(c.read(c.OUT/'postpilot-review-status.json')['implicit_attribution_qualified'] is False,
        'old attribution not qualified and original record preserved')
    previous=c.read(c.OUT/'budget/latest.json')
    origin=DIR/'budget/origin.json'
    if c.fs(origin).exists():return c.read(origin)
    c.require(previous['stage']=='awaiting-numerical-qualification-decision'
        and abs(previous['activity_seconds']-1348.1359407901764)<1.,'same closed previous budget, no wait time charged')
    value=dict(passed=True,started_iso=START,started_unix=dt.datetime.fromisoformat(START).timestamp(),
        inherited_activity_seconds=previous['activity_seconds'],prior_closeout_charge_seconds=30.,
        hard_seconds=LIMIT,reserve_seconds=RESERVE,confirmation_wait_charged=False,
        parent_budget=previous,parent_review=c.descriptor(c.OUT/'postpilot-review-complete.json'),
        new_LR_fits_allowed=0,new_Newton_trial_limit=84,full_round_authorized=False,A1_authorized=False)
    c.immutable(origin,value);return value

class Clock:
    def __init__(self):
        o=c.read(DIR/'budget/origin.json');self.start=o['started_unix'];self.inherited=o['inherited_activity_seconds']+o['prior_closeout_charge_seconds']
        self.limit=LIMIT;self.reserve=RESERVE;self.closing=False;self.session='ksi1-sr1-'+uuid.uuid4().hex
        self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):raise TimeoutError('KSI1 inherited1h pilot/reserved5min closeout')
        if not self.closing and c.fs(DIR/'control/stop-request.json').exists():raise InterruptedError('KSI1-SR1 requested stop')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        with self._lock:
            value=dict(passed=True,stage=stage,session=self.session,activity_seconds=self.activity(),
                hard_seconds=self.limit,reserve_seconds=self.reserve,remaining_seconds=max(0.,self.limit-self.activity()),
                closing=self.closing,phases=self.phases,SR1=True,full_round_started=False,**fields)
            c.write(DIR/'budget/latest.json',value);c.write(c.OUT/'budget/latest.json',value)
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();t=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-t);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
