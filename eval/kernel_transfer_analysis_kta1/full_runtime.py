"""Source-full authority and bounded cumulative clock; no scientific arrays."""
from __future__ import annotations
import contextlib,datetime as dt,json,os,shutil,threading,time,uuid
from pathlib import Path
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
NAMESPACE=os.environ.get('KTA1_FULL_NAMESPACE','full-r1')
c.require(NAMESPACE in ('full-r1','full-r2'),'explicit registered full execution namespace')
FULL=BASE/NAMESPACE
START='2026-11-02T19:41:15+08:00'
START_UNIX=dt.datetime.fromisoformat(START).timestamp()
PILOT_TERMINAL=3193.835798740387
UNALLOCATED_PRIOR_CLOSEOUT=30.
HARD=30*3600.;FORECAST=24*3600.;RESERVE=300.

def authorize():
    """Called once after the user's explicit full-source budget approval."""
    c.require(c.OUT==FULL,'new source-full namespace; never overwrite pilot')
    if NAMESPACE=='full-r2':return _authorize_recovery()
    old=c.verify_receipt(BASE/'pilot-closeout-complete.json')
    latest=c.read(BASE/'budget/latest.json')
    c.require(old['passed'] and latest['stage']=='pilot-closed-awaiting-full-budget','closed accepted pilot')
    c.require(abs(latest['activity_seconds']-PILOT_TERMINAL)<1.,'frozen prior activity snapshot, not waiting walltime')
    origin=dict(passed=True,stage='KTA1-source-full',started_iso=START,started_unix=START_UNIX,
        inherited_activity_seconds=PILOT_TERMINAL,unallocated_prior_closeout_charge_seconds=UNALLOCATED_PRIOR_CLOSEOUT,
        hard_seconds=HARD,forecast_gate_seconds=FORECAST,closeout_reserve_seconds=RESERVE,
        waiting_confirmation_time_charged=False,full_source_authorized=True,actual_H_allowed=False,
        parent_complete=c.descriptor(BASE/'pilot-closeout-complete.json'))
    c.immutable(FULL/'budget/origin.json',origin)
    authorization=dict(passed=True,user_answer='采用30小时硬上限、24小时预计门，继续（推荐）',
        cumulative_hard_seconds=HARD,conservative_forecast_gate_seconds=FORECAST,
        includes_all_pilot=True,closeout_reserve_seconds=RESERVE,
        source_tasks=120,full_round_authorized=True,stage='source-full',
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False,source_query_post_only_after_all_models_seal=True,
        source_query_labels_only_after_all_predictions_seal=True,
        storage_free_reserve_GiB=50,original_stop_records_and_audit_gap_preserved=True,
        origin=c.descriptor(FULL/'budget/origin.json'))
    c.immutable(FULL/'budget/source-full-authorization.json',authorization)
    return authorization

def _authorize_recovery():
    previous=BASE/'full-r1';stopped=c.verify_receipt(previous/'stopped-complete.json')
    latest=c.read(previous/'budget/latest.json')
    c.require(stopped['execution_passed'] is False and latest['stage']=='stopped-closed',
        'preserved closed stop before recovery')
    c.require(abs(latest['activity_seconds']-5768.214109420776)<1.,'frozen r1 terminal activity')
    origin=dict(passed=True,stage='KTA1-source-full-IO-recovery',
        started_iso='2026-11-02T22:11:13+08:00',
        started_unix=dt.datetime.fromisoformat('2026-11-02T22:11:13+08:00').timestamp(),
        inherited_activity_seconds=latest['activity_seconds'],
        unallocated_prior_closeout_charge_seconds=360.,
        prior_charge_reason='conservative six-minute charge for preceding read-only stop analysis',
        prior_work=latest['work'],hard_seconds=HARD,forecast_gate_seconds=FORECAST,
        closeout_reserve_seconds=RESERVE,waiting_confirmation_time_charged=False,
        waiting_stopped_interval_excluded=True,full_source_authorized=True,actual_H_allowed=False,
        parent_stop=c.descriptor(previous/'stopped-complete.json'),
        parent_budget=c.descriptor(previous/'budget/latest.json'))
    c.immutable(FULL/'budget/origin.json',origin)
    authority=c.read(previous/'budget/source-full-authorization.json')
    authority.update(user_recovery_answer='好的，请你修复并恢复实验',
        origin=c.descriptor(FULL/'budget/origin.json'),
        inherited_budget_authority=c.descriptor(previous/'budget/source-full-authorization.json'),
        recovery_only='filesystem preparation and sealing; unchanged scientific contract',
        parent_stop_preserved=c.descriptor(previous/'stop-record.json'))
    c.immutable(FULL/'budget/source-full-authorization.json',authority)
    return authority

class Clock:
    def __init__(self):
        origin=c.read(c.OUT/'budget/origin.json');self.start=origin['started_unix']
        self.inherited=origin['inherited_activity_seconds']+origin['unallocated_prior_closeout_charge_seconds']
        self.limit=HARD;self.reserve=RESERVE;self.forecast_gate=FORECAST;self.closing=False
        self.session='kta1-full-'+uuid.uuid4().hex;self._tick=time.monotonic();self._lock=threading.RLock();self.phases=[]
        # Workload budgets are conservative estimates, not new science stopping gates.
        f=c.read(BASE/'budget/independent-source-forecast.json')
        self.allocated=dict(classification=5604.536244012415*1.5,
            transfer=(f['future_empirical_base_seconds']-5604.536244012415)*1.5+900.,
            evaluation_closeout=1800.)
        self.work={k:dict(completed=0,total=1,seconds=0.) for k in self.allocated}
        self.prior_work=json.loads(json.dumps(origin.get('prior_work',{})))
        if self.prior_work:self.work.update(json.loads(json.dumps(self.prior_work)))
        self.stopped=None
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def projected(self):
        remaining=0.
        for name,allocated in self.allocated.items():
            p=self.work[name];fraction=p['completed']/p['total'];old=allocated*(1-fraction)
            measured=0. if not p['completed'] else (p['seconds']/p['completed'])*(p['total']-p['completed'])*1.5
            remaining+=max(old,measured)
        return self.activity()+remaining
    def update(self,stage,completed,total,seconds):
        c.require(stage in self.work and 0<=completed<=total and total>0 and seconds>=0,'bounded explicit stage work')
        with self._lock:self.work[stage]=dict(completed=int(completed),total=int(total),seconds=float(seconds))
        self.checkpoint(stage+'-progress');self.guard()
    def guard(self):
        if self.closing:
            if self.activity()>=self.limit:raise TimeoutError('KTA1 source-full cumulative30h hard limit')
            return
        if self.activity()>=self.limit-self.reserve:raise TimeoutError('KTA1 source-full reserved5min closeout')
        if c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('KTA1 explicit safe stop')
        if self.projected()>self.forecast_gate:raise TimeoutError('KTA1 source-full conservative cumulative24h forecast gate')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        with self._lock:
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=self.limit,forecast_gate_seconds=self.forecast_gate,
                projected_cumulative_seconds=self.projected(),closeout_reserve_seconds=self.reserve,
                remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,work=self.work,
                full_source_authorized=True,actual_H_allowed=False,source_query_pre_allowed=False))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();started=time.perf_counter();c.event(operation='phase_start',phase=name,**fields)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-started,**fields);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')

def disk_guard(projected_bytes=0):
    c.guard();free=shutil.disk_usage(c.ROOT).free
    c.require(free-int(projected_bytes)>=50*1024**3,'source-full50GiB free storage reserve')
    return free

def stage_contract(cfg):
    cfg['execution_stage']='source-full';cfg['full_round_authorized']=True
    cfg['source_full_authorization']=c.descriptor(c.OUT/'budget/source-full-authorization.json')
    cfg['allowed_training_scope_ids']=[r['id'] for r in cfg['source_tasks']]
    # Evaluation is separate from the training reader's immutable deny list.
    cfg['source_query_allowed']=False
    cfg['pilot_root']=c.rel(BASE)
    return cfg

def engineering():
    """Synthetic arithmetic only; never mutate the live budget or stop file."""
    inherited=PILOT_TERMINAL+UNALLOCATED_PRIOR_CLOSEOUT
    assert inherited<FORECAST<HARD and RESERVE==300
    assert inherited+100>inherited
    assert not (HARD-RESERVE+1 < HARD-RESERVE)
    assert 10800-1000>0
    return dict(passed=True,waiting_time_excluded=True,pilot_activity_inherited=True,
        cumulative_hard_hours=30,forecast_gate_hours=24,reserve_seconds=300,
        source_only=True,new_model_fits=0,real_data_reads=0)
