"""Approved36h/28.8h continuation with distinct role/head budget units."""
from __future__ import annotations
import contextlib,datetime as dt,threading,time,uuid
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
PREVIOUS=BASE/'full-r4'
CURRENT=BASE/'full-r5'
HARD=129600.;GATE=103680.;RESERVE=300.
START=dt.datetime.fromisoformat('2026-11-03T15:24:20+08:00').timestamp()

def authorize():
    c.require(c.OUT==CURRENT,'new complete diagnostic continuation namespace')
    profile=c.verify_receipt(PREVIOUS/'timing-stage-complete.json')
    evaluation=c.verify_receipt(BASE/'full-r3/evaluation-stage-complete.json')
    latest=c.read(PREVIOUS/'budget/latest.json')
    c.require(profile['execution_passed'] and evaluation['execution_passed']
        and latest['stage']=='awaiting-budget-confirmation','closed finite stages and explicit approval node')
    c.require(abs(latest['activity_seconds']-12592.771671772003)<1.,'frozen inherited activity before approval wait')
    c.immutable(CURRENT/'budget/origin.json',dict(passed=True,started_unix=START,
        started_iso='2026-11-03T15:24:20+08:00',inherited_activity_seconds=latest['activity_seconds'],
        prior_closeout_charge_seconds=30.,waiting_confirmation_time_charged=False,
        hard_seconds=HARD,forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        parent_timing=c.descriptor(PREVIOUS/'timing-stage-complete.json'),
        parent_activity=c.descriptor(PREVIOUS/'budget/latest.json'),
        completed_source_evaluation=c.descriptor(BASE/'full-r3/evaluation-stage-complete.json')))
    authority=c.read(PREVIOUS/'budget/source-full-authorization.json')
    authority.update(user_budget_answer='累计36小时硬上限、28.8小时预计门，继续（推荐）',
        cumulative_hard_seconds=HARD,conservative_forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        active_scope='remaining-full-source-diagnostics',source_tasks=120,stage='source-full',
        full_transfer_resume_authorized=True,full_round_authorized=True,
        classification_model_training_allowed=False,diagnostic_strict_probe_training_allowed=True,
        origin=c.descriptor(CURRENT/'budget/origin.json'),
        old_budget_gate_not_reclassified=True,old_results_and_stops_preserved=True,
        inherited_source_evaluation=c.descriptor(BASE/'full-r3/evaluation-stage-complete.json'))
    c.immutable(CURRENT/'budget/source-full-authorization.json',authority)
    c.immutable(CURRENT/'budget/authorization-clarification.json',dict(passed=True,
        authority=c.descriptor(CURRENT/'budget/source-full-authorization.json'),
        active_scope='remaining-full-source-diagnostics',hard_seconds=HARD,forecast_gate_seconds=GATE,
        closeout_reserve_seconds=RESERVE,numeric_local_cap_seconds=None,
        inactive_inherited_fields=['numeric_local_cap_seconds','continuation_order','recovery_only','user_answer'],
        historical_fields_preserved_without_execution_effect=True,
        active_order='reuse authenticated source evaluation and27 cells; finish remaining951 heads; independent closeout',
        actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False))
    return authority

class Clock:
    def __init__(self):
        from transfer_forecast_ledger import TransferForecastLedger
        origin=c.read(c.OUT/'budget/origin.json');self.start=origin['started_unix']
        self.inherited=origin['inherited_activity_seconds']+origin['prior_closeout_charge_seconds']
        self.limit=HARD;self.forecast_gate=GATE;self.reserve=RESERVE;self.closing=False
        self.session='kta1-transfer-'+uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
        self.profile=c.read(PREVIOUS/'fixed-timing/profile.json')
        self.seed=c.read(PREVIOUS/'budget/full-diagnostic-reassessment.json')
        cfg=c.read(BASE/'full-r2/inventory.json')
        self.head_registry={h['id']:h['role_id'] for d in cfg['scope_dag'].values() for h in d['heads']}
        self.ledger=TransferForecastLedger(self.profile,self.seed,self.head_registry,list(cfg['scope_registry']),
            hard_seconds=HARD,forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE)
        self._remaining=None;self._refresh()
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def _refresh(self):
        self.forecast=self.ledger.project(self.activity())
        self._remaining=self.forecast['projected_cumulative_seconds']-self.activity()
    def projected(self):return self.activity()+self._remaining
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):
            raise TimeoutError('KTA1 approved cumulative36h hard/reserved closeout limit')
        if not self.closing:
            if c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('explicit diagnostic safe stop')
            if self.projected()>self.forecast_gate:raise TimeoutError('KTA1 approved28.8h full diagnostic forecast gate')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def record_role(self,role_id,seconds,**fields):
        with self._lock:self.ledger.record_role(role_id,seconds,**fields);self._refresh()
        self.checkpoint('role-budget-updated');self.guard()
    def record_head(self,head_id,seconds,**fields):
        with self._lock:self.ledger.record_head(head_id,seconds,**fields);self._refresh()
        self.checkpoint('head-budget-updated');self.guard()
    def checkpoint(self,stage):
        with self._lock:
            state=self.ledger.state()
            c.write(c.OUT/'budget/ledger-state.json',state)
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=self.limit,forecast_gate_seconds=self.forecast_gate,
                projected_cumulative_seconds=self.projected(),closeout_reserve_seconds=self.reserve,
                remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,
                role_head_work_units_separate=True,evaluation_already_complete=True,
                full_transfer_resume_authorized=True,actual_H_allowed=False,source_query_pre_allowed=False,
                ledger_counts=dict(completed_heads=len(state['completed_head_ids']),
                    prepared_roles=len(state['prepared_role_ids']),fresh_heads=len(state['fresh_head_observations']),
                    cold_roles=len(state['cold_role_observations']))))
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();started=time.perf_counter();c.event(operation='phase_start',phase=name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-started);self.phases.append(row)
            c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
