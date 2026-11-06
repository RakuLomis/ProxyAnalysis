"""Full-r6 IO-only recovery, inheriting the accepted36h/28.8h ledger."""
from __future__ import annotations
import contextlib,datetime as dt,threading,time,uuid
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
PREVIOUS=BASE/'full-r5';CURRENT=BASE/'full-r6'
HARD=129600.;GATE=103680.;RESERVE=300.
START=dt.datetime.fromisoformat('2026-11-03T17:07:00+08:00').timestamp()
STOP_SHA='66b695df3d0a2237aee33c83516db47a713e6e39bc11e47b46d701e5274793b3'

def authorize():
    c.require(c.OUT==CURRENT,'new IO-only cache recovery namespace')
    c.checked(PREVIOUS/'stopped-complete.json',STOP_SHA,'preserved Full-r5 cache import stop')
    stop=c.verify_receipt(PREVIOUS/'stopped-complete.json')
    latest=c.read(PREVIOUS/'budget/latest.json');terminal=c.read(PREVIOUS/'terminal-summary.json')
    c.require(stop['execution_passed'] is False and latest['stage']=='stopped-closed'
        and terminal['error']['type']=='RuntimeError'
        and terminal['error']['message'].endswith('/imported-pilot-cache.json'),
        'same sealed multi-level cache credential collision')
    c.require(abs(latest['activity_seconds']-13766.766036987305)<1.,'frozen latest cumulative activity')
    c.immutable(CURRENT/'budget/origin.json',dict(passed=True,started_unix=START,
        started_iso='2026-11-03T17:07:00+08:00',inherited_activity_seconds=latest['activity_seconds'],
        prior_closeout_charge_seconds=30.,waiting_confirmation_time_charged=False,
        hard_seconds=HARD,forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        parent_stop=c.descriptor(PREVIOUS/'stopped-complete.json'),parent_activity=c.descriptor(PREVIOUS/'budget/latest.json'),
        parent_ledger=c.descriptor(PREVIOUS/'budget/ledger-state.json'),
        parent_registry=c.descriptor(PREVIOUS/'transfer/registry.json'),
        completed_source_evaluation=c.descriptor(BASE/'full-r3/evaluation-stage-complete.json')))
    authority=c.read(PREVIOUS/'budget/source-full-authorization.json')
    for key in ('numeric_local_cap_seconds','continuation_order','recovery_only','user_answer'):
        authority.pop(key,None)
    authority.update(user_budget_answer='累计36小时硬上限、28.8小时预计门，继续（推荐）',
        user_recovery_answer='修复多层缓存导入凭证重名并补合成验收，核验复用后继续剩余944头',
        cumulative_hard_seconds=HARD,conservative_forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
        active_scope='remaining-full-source-diagnostics',source_tasks=120,stage='source-full',
        full_transfer_resume_authorized=True,full_round_authorized=True,
        classification_model_training_allowed=False,diagnostic_strict_probe_training_allowed=True,
        origin=c.descriptor(CURRENT/'budget/origin.json'),
        inherited_budget_authority=c.descriptor(PREVIOUS/'budget/source-full-authorization.json'),
        old_budget_gate_not_reclassified=True,old_results_and_stops_preserved=True)
    c.immutable(CURRENT/'budget/source-full-authorization.json',authority)
    c.immutable(CURRENT/'budget/authorization-clarification.json',dict(passed=True,
        authority=c.descriptor(CURRENT/'budget/source-full-authorization.json'),
        active_scope='remaining-full-source-diagnostics',hard_seconds=HARD,forecast_gate_seconds=GATE,
        closeout_reserve_seconds=RESERVE,numeric_local_cap_seconds=None,
        inactive_inherited_fields=['numeric_local_cap_seconds','continuation_order','recovery_only','user_answer'],
        historical_fields_preserved_without_execution_effect=True,
        active_order='authenticate48 completed content cells and32 complete kernels; resume remaining944 heads',
        actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False))
    return authority

class Clock:
    def __init__(self):
        from transfer_forecast_ledger import TransferForecastLedger
        origin=c.read(c.OUT/'budget/origin.json');self.start=origin['started_unix']
        self.inherited=origin['inherited_activity_seconds']+origin['prior_closeout_charge_seconds']
        parent=origin['parent_ledger'];state=c.auth_json(c.ROOT/parent['path'],parent['sha256'],'same completed16-head budget seed')
        self.ledger=TransferForecastLedger.from_state(state)
        c.require(len(self.ledger.completed)==16 and len(self.ledger.prepared)==5
            and len(self.ledger.fresh_heads)==7,'preserve sixteen complete heads and seven cold observations')
        self.inherited_head_ids=set(self.ledger.completed);self.inherited_role_ids=set(self.ledger.prepared)
        self.current_heads=set();self.current_roles=set()
        self.limit=HARD;self.forecast_gate=GATE;self.reserve=RESERVE;self.closing=False
        self.session='kta1-r6-'+uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic();self._lock=threading.RLock()
        self._refresh()
    def activity(self):return self.inherited+max(0.,time.time()-self.start)
    def _refresh(self):
        now=self.activity();self.forecast=self.ledger.project(now)
        self._remaining=self.forecast['projected_cumulative_seconds']-now
    def projected(self):return self.activity()+self._remaining
    def guard(self):
        if self.activity()>=self.limit-(0 if self.closing else self.reserve):
            raise TimeoutError('KTA1 approved cumulative36h hard/reserved closeout limit')
        if not self.closing:
            if c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('explicit diagnostic safe stop')
            if self.projected()>self.forecast_gate:raise TimeoutError('KTA1 approved28.8h full diagnostic forecast gate')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def record_role(self,role_id,seconds,**fields):
        with self._lock:
            c.require(role_id not in self.current_roles,'one preparation callback per current role')
            if role_id in self.inherited_role_ids:
                c.require(fields.get('fully_cached') is True and fields.get('new_fits')==0
                    and fields.get('reused')==12 and fields.get('probe_count')==12
                    and fields.get('eligible_full_cold_observation') is False,
                    'inherited complete roles only replay identical twelve probes')
            else:self.ledger.record_role(role_id,seconds,**fields)
            self.current_roles.add(role_id);self._refresh()
        self.checkpoint('role-budget-updated');self.guard()
    def record_head(self,head_id,seconds,**fields):
        with self._lock:
            c.require(head_id not in self.current_heads,'one callback per current head')
            if head_id in self.inherited_head_ids:
                c.require(fields.get('reused_current_all') is True and fields.get('fresh_contents')==0
                    and fields.get('eligible_full_head_observation') is False
                    and self.ledger.head_registry[head_id]==fields.get('role_id'),
                    'inherited complete heads replay only, retaining original cold-rate observations')
            else:self.ledger.record_head(head_id,seconds,**fields)
            self.current_heads.add(head_id);self._refresh()
        self.checkpoint('head-budget-updated');self.guard()
    def checkpoint(self,stage):
        with self._lock:
            state=self.ledger.state();c.write(c.OUT/'budget/ledger-state.json',state)
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=self.limit,forecast_gate_seconds=self.forecast_gate,
                projected_cumulative_seconds=self.projected(),closeout_reserve_seconds=self.reserve,
                remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,
                role_head_work_units_separate=True,evaluation_already_complete=True,
                full_transfer_resume_authorized=True,actual_H_allowed=False,source_query_pre_allowed=False,
                current_replay_heads=len(self.current_heads),current_prepared_roles=len(self.current_roles),
                inherited_complete_heads=16,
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
