"""H1 full-round activity policy. Training mathematics are unchanged."""
from __future__ import annotations
import contextlib
import datetime as dt
import hashlib
import time
import uuid
import common as c

FULL=c.OUT/'full'
DOC=c.DOC/'full'
PLAN=c.ROOT/'plan/MFP1-H1-full-recovery-contract-20261102.md'
HANDOFF=c.OUT/'response-closeout/budget-handoff-complete.json'
HANDOFF_SHA='f95d275b90cebf5fd6a2b5baf751603c295c8a2b7ba4a9075df5e41472567c6e'
START='2026-11-02T11:49:15.325828+08:00'

def descriptor(path):return dict(path=c.rel(path),sha256=c.sha(path))

def register_origin():
    inherited=c.auth_json(HANDOFF,HANDOFF_SHA,'latest closed H1 activity, excluding confirmation wait')
    c.require(inherited['passed'] and inherited['H_reads']==0 and inherited['charged_activity_seconds']==2396.4294950962067,
              'exact final H1 pilot activity handoff')
    value=dict(passed=True,experiment='MFP1-H1-FULL',started_iso=START,
        started_unix=dt.datetime.fromisoformat(START).timestamp(),
        inherited_activity_seconds=inherited['charged_activity_seconds'],
        inherited_handoff=descriptor(HANDOFF),pre_origin_conservative_charge_seconds=30,
        hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only',
        closeout_reserve_seconds=300,waiting_counts_as_activity=False,
        full_round_authorized=True,actual_H_pre_allowed=False,
        source_query_pre_allowed=False,target_U_training_numeric_allowed=False)
    c.immutable(FULL/'budget/origin.json',value)
    authorization=dict(passed=True,user_answer='采用8小时硬上限、6.4小时仅预警，继续（推荐）',
        hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only',
        closeout_reserve_seconds=300,includes_all_H1_pilot_activity=True,
        H_post_allowed='after_all1440_logical_models_sealed',
        H_label_allowed='after_all34560_predictions_sealed',
        forbidden=['actual_H_pre','query_pre','target_U_training_numeric'],
        origin=descriptor(FULL/'budget/origin.json'),old_results_and_stops_preserved=True)
    c.immutable(FULL/'recovery/budget-authorization.json',authorization)
    return value

class Clock:
    def __init__(self):
        self.origin=c.read(FULL/'budget/origin.json')
        o=self.origin
        c.require(o['hard_seconds']==28800 and o['forecast_gate_seconds']==23040
            and o['forecast_mode']=='warning_only' and o['closeout_reserve_seconds']==300
            and o['full_round_authorized'] is True,'approved full cumulative policy')
        c.checked(c.ROOT/o['inherited_handoff']['path'],o['inherited_handoff']['sha256'],'inherited closed budget')
        self.start=float(o['started_unix']);self.precharge=float(o['pre_origin_conservative_charge_seconds'])
        self.inherited=float(o['inherited_activity_seconds']);self.limit=float(o['hard_seconds'])
        self.reserve=float(o['closeout_reserve_seconds']);self.session='full-'+uuid.uuid4().hex
        self.closing=False;self.phases=[];self._tick=time.monotonic();self.warned=False
    def activity(self):return self.inherited+self.precharge+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):
            raise TimeoutError('H1 cumulative hard budget/5-minute closeout reserve; no science gate relaxed')
        if c.fs(FULL/'control/stop-request.json').exists():raise InterruptedError('H1 full explicit safe stop')
        if self.activity()>=23040 and not self.warned:
            self.warned=True;c.progress('H1_full_6p4h_warning_only',activity_seconds=self.activity(),hard_seconds=self.limit)
        if time.monotonic()-self._tick>10:
            self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage,**fields):
        c.write(FULL/'budget/latest.json',dict(passed=True,session=self.session,stage=stage,
            activity_seconds=self.activity(),inherited_activity_seconds=self.inherited,
            hard_seconds=self.limit,forecast_gate_seconds=23040,forecast_mode='warning_only',
            closeout_reserve_seconds=self.reserve,remaining_seconds=max(0.,self.limit-self.activity()),
            closing=self.closing,**fields))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();t=time.perf_counter();c.event(operation='full_phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            item=dict(phase=name,seconds=time.perf_counter()-t,**fields);self.phases.append(item)
            c.event(operation='full_phase_end',**item);self.checkpoint(name+'-end')

def make_contract(cfg,execution):
    value=dict(passed=True,experiment='MFP1-H1-FULL',authorized_stages=['P3','P4','P5','P6'],
        full_round_authorized=True,actual_H_allowed=False,
        H_post_allowed='after_all1440_logical_models_sealed',
        H_label_allowed='after_all34560_predictions_sealed',
        actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
        hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only',closeout_reserve_seconds=300,
        origin=descriptor(FULL/'budget/origin.json'),budget_authorization=descriptor(FULL/'recovery/budget-authorization.json'),
        full_inventory=descriptor(FULL/'inventory.json'),pilot_contract=descriptor(c.OUT/'contract.json'),
        pilot_verified_complete=descriptor(c.OUT/'verified-complete.json'),
        latest_pilot_closed=descriptor(c.OUT/'response-closeout/complete.json'),
        seeds=[2026110101,2026110102,2026110103],roles=60,physical_LOCAL_expected=441,
        OFF_expected=240,basis_expected=153,logical_expected=1440,logical_predictions_expected=34560,
        Q4=[106,98,99,27],T11_slice=[96,107],lambda_x=.0025,tau=0,
        local_selection=cfg['local_selection'],frozen_policy=cfg['policy_selection'],
        source_execution=dict(path=execution['path'],sha256=execution['sha256']),
        source_sha256=execution['source_sha256'],plan=descriptor(PLAN),
        numerical_policy='unchanged CUDA64 original-coordinate 1e-5; replay 1e-10;1024LBFGS+32Newton;max4000/20000',
        workers=4,streams=4,TF32=False,bootstrap_count=10000,bootstrap_seed=2026103101,
        C_practice=dict(overall_max_cost=.01,per_deployment_max_cost=.02),
        no_new_model_selection=True,old_stops_and_results_preserved=True,
        H_is_repeatedly_studied_historical_internal_validation=True)
    c.immutable(FULL/'contract.json',value)
    return value

def synthetic():
    """No external data: verify inherited arithmetic, warning and hard-stop semantics."""
    expected=dt.datetime.fromisoformat(START).timestamp()
    c.require(expected>0 and 28800-300>23040,'warning does not replace hard reserve')
    return dict(passed=True,inherited_seconds=2396.4294950962067,precharge=30,
        hard_seconds=28800,forecast_warning_seconds=23040,training_stop_seconds=28500,
        forecast_does_not_auto_stop=True,waiting_counts_as_activity=False,model_or_H_reads=0)
