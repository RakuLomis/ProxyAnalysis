"""Independent authorized one-hour pilot clock; includes development/closeout."""
import contextlib,datetime as dt,threading,time,uuid
import common as c
START='2026-11-04T10:20:30+08:00'
LIMIT=3600.;RESERVE=300.

def authorize():
    c.immutable(c.OUT/'budget/origin.json',dict(passed=True,experiment='KSI1',independent_pilot=True,
        started_iso=START,started_unix=dt.datetime.fromisoformat(START).timestamp(),
        inherited_activity_seconds=0.,includes_development=True,hard_seconds=LIMIT,closeout_reserve_seconds=RESERVE))
    value=dict(passed=True,pilot_authorized=True,source_tasks=120,pilot_tasks=12,pilot_hard_seconds=LIMIT,
        closeout_reserve_seconds=RESERVE,new_method_training_allowed=False,numerical_reference_tasks_max=84,
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False,source_query_post_offline_diagnostic_allowed=True,
        full_round_authorized=False,old_results_immutable=True,user_answer='好的，请你根据计划开始实施')
    c.immutable(c.OUT/'budget/authorization.json',value);return value

class Clock:
    def __init__(self):
        self.start=dt.datetime.fromisoformat(START).timestamp();self.limit=LIMIT;self.reserve=RESERVE
        self.session='ksi1-'+uuid.uuid4().hex;self.closing=False;self.phases=[];self._tick=time.monotonic()
        self._lock=threading.RLock()
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):
            raise TimeoutError('KSI1 independent1h cumulative pilot/reserved5min closeout limit')
        if not self.closing and c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('KSI1 explicit stop request')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        with self._lock:c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
            activity_seconds=self.activity(),hard_seconds=self.limit,reserve_seconds=self.reserve,
            remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,phases=self.phases,**fields))
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();begin=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-begin);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
