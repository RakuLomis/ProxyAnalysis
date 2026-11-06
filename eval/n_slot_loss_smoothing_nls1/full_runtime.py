"""NLS1 cumulative4h full stage, inheriting closed pilot and excluding wait."""
import contextlib,datetime as dt,threading,time,uuid
import common as c
PARENT=c.ROOT/'outputs/n-slot-loss-smoothing-nls1/run-01'
START='2026-11-04T15:47:30+08:00'
LIMIT=14400.;GATE=11520.;RESERVE=300.

def authorize():
    origin=c.OUT/'budget/origin.json'
    if c.fs(origin).exists():return c.read(origin)
    previous=c.read(PARENT/'budget/latest.json');ready=c.read(PARENT/'ready-status.json')
    c.require(previous['stage']=='awaiting-full-budget-final-closed' and ready['passed']
        and ready['accepted_A1_models']==36 and not ready['full_round_authorized'],
        'closed accepted pilot before new full-source authority')
    c.require(abs(previous['activity_seconds']-1149.8663477897644)<1.,'inherit latest closed activity exactly')
    c.verify_receipt(PARENT/'pilot-final-review-complete.json')
    value=dict(passed=True,experiment='NLS1',stage='source-full',started_iso=START,
        started_unix=dt.datetime.fromisoformat(START).timestamp(),inherited_activity_seconds=previous['activity_seconds'],
        prior_closeout_charge_seconds=30.,confirmation_wait_charged=False,hard_seconds=LIMIT,
        conservative_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        parent_ready=c.descriptor(PARENT/'ready-status.json'),parent_final=c.descriptor(PARENT/'pilot-final-review-complete.json'),
        user_authorization='采用4小时上限、3.2小时预计门，继续（推荐）')
    c.immutable(origin,value)
    c.immutable(c.OUT/'budget/authorization.json',dict(passed=True,experiment='NLS1',stage='source-full',
        source_tasks=120,full_round_authorized=True,new_fit_limit=324,reused_fit_count=36,
        hard_seconds=LIMIT,conservative_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
        query_post_after_all_models_only=True,labels_and_old_predictions_after_all_new_predictions_only=True,
        n_loss_temperature=.25,other_temperature=1.,inference_temperature=1.,origin=c.descriptor(origin)))
    return value

class Clock:
    def __init__(self):
        o=c.read(c.OUT/'budget/origin.json');self.start=o['started_unix']
        self.inherited=o['inherited_activity_seconds']+o['prior_closeout_charge_seconds']
        self.limit=LIMIT;self.reserve=RESERVE;self.closing=False;self.session='nls1-full-'+uuid.uuid4().hex
        self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):raise TimeoutError('NLS1 cumulative4h/reserved5min closeout')
        if not self.closing and c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('NLS1 full explicit safe stop')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        with self._lock:
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=LIMIT,conservative_gate_seconds=GATE,
                reserve_seconds=RESERVE,remaining_seconds=max(0.,LIMIT-self.activity()),closing=self.closing,
                full_round_authorized=True,actual_H_allowed=False,phases=self.phases,**fields))
    def forecast(self,remaining_seconds,stage):
        estimate=self.activity()+float(remaining_seconds)
        self.checkpoint(stage,conservative_remaining_seconds=remaining_seconds,conservative_cumulative_seconds=estimate)
        if estimate>GATE:raise TimeoutError('NLS1 approved3.2h conservative forecast gate')
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();begin=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-begin);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
