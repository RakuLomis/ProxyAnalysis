"""Explicit source-evaluation-first continuation; full diagnostic stop retained."""
from __future__ import annotations
import contextlib,datetime as dt,threading,time,uuid
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
PREVIOUS=BASE/'full-r2'
CURRENT=BASE/'full-r3'
START=dt.datetime.fromisoformat('2026-11-03T11:43:59+08:00').timestamp()
HARD=108000.;GATE=86400.;RESERVE=300.
PARENT_ACTIVITY=9977.61922287941
ANALYSIS_CHARGE=480.

def authorize():
    c.require(c.OUT==CURRENT,'separate continuation namespace')
    stopped=c.verify_receipt(PREVIOUS/'stopped-complete.json');old=c.read(PREVIOUS/'budget/latest.json')
    c.require(stopped['execution_passed'] is False and old['stage']=='stopped-closed'
        and abs(old['activity_seconds']-PARENT_ACTIVITY)<1.,'frozen valid budget stop and activity')
    c.immutable(CURRENT/'budget/origin.json',dict(passed=True,
        started_unix=START,started_iso='2026-11-03T11:43:59+08:00',
        inherited_activity_seconds=PARENT_ACTIVITY,prior_readonly_analysis_seconds=ANALYSIS_CHARGE,
        prior_charge='conservative eight minutes for the preceding two read-only status/stop analyses',
        waiting_stopped_and_confirmation_intervals_charged=False,
        hard_seconds=HARD,forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        parent_stop=c.descriptor(PREVIOUS/'stopped-complete.json'),
        active_scope='classification-evaluation-only',full_transfer_resume_authorized=False))
    authority=c.read(PREVIOUS/'budget/source-full-authorization.json')
    authority.update(user_continuation_answer='请你继续实验',
        continuation_order='evaluate already-sealed classifiers first; separately reassess diagnostic workload',
        active_scope='classification-evaluation-only',full_transfer_resume_authorized=False,
        origin=c.descriptor(CURRENT/'budget/origin.json'),
        parent_budget_authority=c.descriptor(PREVIOUS/'budget/source-full-authorization.json'),
        parent_stop_preserved=c.descriptor(PREVIOUS/'stop-record.json'))
    c.immutable(CURRENT/'budget/source-full-authorization.json',authority)
    return authority

class Clock:
    def __init__(self):
        self.origin=c.read(c.OUT/'budget/origin.json');self.session='kta1-eval-'+uuid.uuid4().hex
        self.start=self.origin['started_unix'];self.inherited=self.origin['inherited_activity_seconds']+self.origin['prior_readonly_analysis_seconds']
        self.limit=HARD;self.forecast_gate=GATE;self.reserve=RESERVE;self.closing=False
        self._tick=time.monotonic();self._lock=threading.RLock();self.phases=[]
        self.completed=0;self.total=360;self.seconds=0.;self.allowance=1800.
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def projected(self):
        fraction=self.completed/self.total
        measured=0. if not self.completed else self.seconds/self.completed*(self.total-self.completed)*1.5
        return self.activity()+max(self.allowance*(1-fraction),measured)
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):
            raise TimeoutError('KTA1 unchanged cumulative30h hard/reserved closeout limit')
        if not self.closing:
            if c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('explicit staged safe stop')
            if self.projected()>self.forecast_gate:raise TimeoutError('KTA1 unchanged24h active-stage forecast gate')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def update(self,stage,completed,total,seconds):
        c.require(stage=='evaluation_closeout' and total==360 and self.completed<=completed<=total,
            'monotone fixed source evaluation progress; no diagnostic job authorization')
        self.completed=int(completed);self.total=int(total);self.seconds=float(seconds)
        self.checkpoint('source-evaluation-progress');self.guard()
    def checkpoint(self,stage):
        with self._lock:
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=self.limit,forecast_gate_seconds=self.forecast_gate,
                projected_active_stage_cumulative_seconds=self.projected(),closeout_reserve_seconds=self.reserve,
                active_scope='classification-evaluation-only',
                evaluation_completed_units=self.completed,evaluation_total_units=self.total,
                old_full_run_stop_preserved=True,full_transfer_resume_authorized=False,
                old_full_projected_seconds=98063.33604837244,
                unit_separated_first_head_descriptive_full_seconds=88169.539,
                full_diagnostic_forecast_gate_passed=False,actual_H_allowed=False,
                source_query_pre_allowed=False,closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();started=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-started);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')

def engineering():
    c.require(HARD==30*3600 and GATE==24*3600 and RESERVE==300,'unchanged original budget thresholds')
    c.require(88169.539>GATE,'unit-separated descriptive full forecast still over original gate')
    return dict(passed=True,synthetic_only=True,no_fits=True,no_generation=True,
        active_scope_only='classification-evaluation-only',full_diagnostic_stop_not_reclassified=True,
        hard_hours=30,forecast_hours=24,actual_H_allowed=False,source_query_pre_allowed=False)
