"""Independent1h NLS1 P0/P1 clock, including development and closeout."""
import contextlib,datetime as dt,threading,time,uuid
import common as c
START='2026-11-04T15:19:00+08:00'
LIMIT=3600.;RESERVE=300.

def authorize():
    origin=dict(passed=True,experiment='NLS1',independent_pilot=True,started_iso=START,
        started_unix=dt.datetime.fromisoformat(START).timestamp(),inherited_activity_seconds=0.,
        includes_development=True,hard_seconds=LIMIT,closeout_reserve_seconds=RESERVE)
    c.immutable(c.OUT/'budget/origin.json',origin)
    value=dict(passed=True,experiment='NLS1',pilot_authorized=True,pilot_tasks=12,source_tasks=120,
        new_LR_limit=36,pilot_hard_seconds=LIMIT,closeout_reserve_seconds=RESERVE,full_round_authorized=False,
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,source_query_allowed=False,
        target_U_training_numeric_allowed=False,historical_predictions_decode_allowed=False,
        new_generation_allowed=False,n_loss_temperature=.25,other_temperature=1.,inference_temperature=1.,
        user_authorization='好的，请你根据计划开始实施',
        plan=c.descriptor(c.PLAN),manifest=c.descriptor(c.ROOT/'plan/NLS1-experiment-manifest-v1-20261104.json'))
    c.immutable(c.OUT/'budget/authorization.json',value);return value

class Clock:
    def __init__(self):
        self.start=dt.datetime.fromisoformat(START).timestamp();self.limit=LIMIT;self.reserve=RESERVE
        self.closing=False;self.session='nls1-pilot-'+uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):raise TimeoutError('NLS1 independent1h pilot/reserved5min closeout')
        if not self.closing and c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('NLS1 explicit safe stop')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        with self._lock:
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,activity_seconds=self.activity(),
                hard_seconds=self.limit,remaining_seconds=max(0.,self.limit-self.activity()),reserve_seconds=self.reserve,
                closing=self.closing,phases=self.phases,pilot_only=True,full_round_authorized=False,**fields))
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();start=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-start);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
