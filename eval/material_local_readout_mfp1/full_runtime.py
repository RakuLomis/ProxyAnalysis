"""MFP1 approved full-source activity ledger; confirmation wait is excluded."""
from __future__ import annotations
import contextlib
import datetime as dt
import math
import os
import time
import uuid
try:
    from . import common as c
except ImportError:
    import common as c

FULL=c.OUT/os.environ.get('MFP1_FULL_NAMESPACE','full')
R2_INHERITED_ACTIVITY=5423.816368818283
R2_STARTED_UNIX=dt.datetime.fromisoformat('2026-11-01T20:12:32.935694+08:00').timestamp()
R3_INHERITED_ACTIVITY=6499.5525460243225
R3_STARTED_UNIX=dt.datetime.fromisoformat('2026-11-01T20:40:50.416479+08:00').timestamp()

def approved_budget(record,namespace=None):
    """Closed metadata authorization policy, never infer a larger allowance."""
    namespace=os.environ.get('MFP1_FULL_NAMESPACE','full') if namespace is None else namespace
    c.require(namespace in ('full','full-r1','full-r2','full-r3'),'registered full-source budget namespace')
    declared=record.get('full_namespace')
    c.require(declared is None or declared==namespace,'budget namespace agrees with execution namespace')
    hard=float(record.get('hard_seconds',-1));gate=float(record.get('forecast_gate_seconds',record.get('gate_seconds',-1)))
    if namespace in ('full-r2','full-r3'):
        authorization=record.get('budget_authorization')
        c.require(declared==namespace and isinstance(authorization,dict)
            and authorization.get('explicit_user_authorized') is True
            and authorization.get('namespace')==namespace and authorization.get('source_only') is True
            and authorization.get('hard_seconds')==54000 and authorization.get('forecast_gate_seconds')==43200
            and hard==54000 and gate==43200,'explicit user-approved15h hard/12h forecast policy')
        if namespace=='full-r3':
            c.require(authorization.get('forecast_mode')=='warning_only'
                and record.get('forecast_mode','warning_only')=='warning_only',
                'explicit full-r3 user authorization makes forecast warning-only')
        else:
            c.require(authorization.get('forecast_mode','hard_gate')=='hard_gate'
                and record.get('forecast_mode','hard_gate')=='hard_gate',
                'full-r2 retains its original stopping forecast gate')
    else:
        c.require(hard==43200 and gate==34560,'legacy full/full-r1 retains12h hard/9.6h forecast policy')
        c.require(record.get('forecast_mode','hard_gate')=='hard_gate',
            'legacy forecast gate cannot silently become warning-only')
    return dict(namespace=namespace,hard_seconds=hard,forecast_gate_seconds=gate,
        explicit_user_budget_revision=namespace in ('full-r2','full-r3'),source_only=True,
        forecast_mode='warning_only' if namespace=='full-r3' else 'hard_gate',
        warning_policy_explicitly_authorized=namespace=='full-r3')

def origin_handoff_authority(origin,inherited,namespace=None):
    """Pure origin/handoff validation; the caller authenticates JSON bytes."""
    policy=approved_budget(origin,namespace)
    base=float(origin['inherited_activity_seconds'])
    c.require(math.isfinite(base) and inherited.get('passed') is True
        and inherited.get('charged_activity_seconds')==base,
        'exact authenticated prior activity; no confirmation waiting charged')
    if policy['namespace'] in ('full-r2','full-r3'):
        revised=policy['namespace']=='full-r3'
        expected=c.rel(c.OUT/('full-r2' if revised else 'full-r1')/'stop-closeout/budget-handoff-complete.json')
        expected_base=R3_INHERITED_ACTIVITY if revised else R2_INHERITED_ACTIVITY
        expected_start=R3_STARTED_UNIX if revised else R2_STARTED_UNIX
        previous_hard,previous_gate=(54000,43200) if revised else (43200,34560)
        c.require(origin.get('inherited_budget_path')==expected and base==expected_base
            and inherited.get('full_source_authorized') is True
            and inherited.get('hard_seconds')==previous_hard and inherited.get('forecast_gate_seconds')==previous_gate
            and inherited.get('waiting_for_user_counts_as_activity') is False
            and inherited.get('scientific_complete') is False
            and inherited.get('old_stops_preserved') is True,
            'latest closed predecessor stop activity and original stops inherited exactly')
        c.require(abs(float(origin['started_unix'])-expected_start)<1e-6
            and float(origin.get('pre_origin_conservative_charge_seconds',-1))==30
            and origin.get('waiting_for_confirmation_counted') is False,
            'explicit new activity origin and30s conservative precharge exclude waiting')
        if revised:
            c.require(float(origin.get('closeout_reserve_seconds',-1))==300,
                'full-r3 preserves five-minute actual-hard-budget closeout reserve')
    else:
        c.require(inherited.get('full_source_authorized') is False,
            'legacy original pilot handoff remains unchanged')
    return dict(policy,inherited_activity_seconds=base,waiting_for_confirmation_counted=False)

class Clock:
    def __init__(self):
        origin=c.read(FULL/'budget/origin.json')
        self.start=float(origin['started_unix']);self.base=float(origin['inherited_activity_seconds'])
        self.precharge=float(origin.get('pre_origin_conservative_charge_seconds',0))
        self.limit=float(origin['hard_seconds']);self.gate=float(origin['forecast_gate_seconds'])
        self.reserve=float(origin['closeout_reserve_seconds']);self.closing=False
        self.session=uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic()
        self.budget_policy=approved_budget(origin)
        d=c.auth_json(c.ROOT/origin['inherited_budget_path'],origin['inherited_budget_sha256'],'closed authenticated activity handoff')
        self.origin_authority=origin_handoff_authority(origin,d)
        if 'explicit_authorization_path' in origin or 'explicit_authorization_sha256' in origin:
            c.require('explicit_authorization_path' in origin and 'explicit_authorization_sha256' in origin,
                'complete optional explicit budget-authorization descriptor')
            declaration=c.auth_json(c.ROOT/origin['explicit_authorization_path'],origin['explicit_authorization_sha256'],
                'explicit user budget-authorization metadata')
            c.require(declaration.get('passed') is True
                and declaration.get('authorization')==origin.get('budget_authorization')
                and declaration.get('charged_activity_seconds')==self.base
                and declaration.get('inherited_budget_path')==origin['inherited_budget_path']
                and declaration.get('inherited_budget_sha256')==origin['inherited_budget_sha256'],
                'user authorization matches current budget and exact inherited handoff')
            self.origin_authority['explicit_authorization_descriptor_verified']=True
    def activity(self):return self.base+self.precharge+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('MFP1 approved full-source reserve/hard activity budget')
        if c.fs(FULL/'control/stop-request.json').exists() or c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('MFP1 explicit safe stop')
        if time.monotonic()-self._tick>15:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        c.write(FULL/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),
            inherited_activity_seconds=self.base,pre_origin_conservative_charge_seconds=self.precharge,
            hard_seconds=self.limit,forecast_gate_seconds=self.gate,remaining_seconds=max(0.,self.limit-self.activity()),
            closing=self.closing,waiting_for_confirmation_counted=False,full_namespace=self.budget_policy['namespace'],
            forecast_mode=self.budget_policy['forecast_mode'],closeout_reserve_seconds=self.reserve))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();start=time.perf_counter();c.event(operation='full_phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-start,**fields);self.phases.append(row)
            c.event(operation='full_phase_end',**row);self.checkpoint(name+'-end')

def forecast_decision(policy,predicted_cumulative_seconds,*,activity_seconds=None,reserve_seconds=300,closing=False):
    """Separate forecast warning semantics from the unchanged actual hard cap."""
    predicted=float(predicted_cumulative_seconds)
    c.require(math.isfinite(predicted),'finite conservative cumulative forecast')
    mode=policy.get('forecast_mode','hard_gate')
    warning_mode=mode=='warning_only'
    c.require(mode in ('hard_gate','warning_only') and (not warning_mode or
        (policy.get('namespace')=='full-r3' and policy.get('warning_policy_explicitly_authorized') is True)),
        'warning-only execution requires the explicitly authenticated full-r3 policy')
    passed=predicted<=float(policy['forecast_gate_seconds'])
    hard_allowed=True
    if activity_seconds is not None:
        actual=float(activity_seconds)
        c.require(math.isfinite(actual) and math.isfinite(float(reserve_seconds))
            and 0<=float(reserve_seconds)<float(policy['hard_seconds']),'finite actual-hard budget state')
        hard_allowed=actual<(float(policy['hard_seconds']) if closing else
                             float(policy['hard_seconds'])-float(reserve_seconds))
    return dict(passed=passed,warning=bool(not passed and warning_mode),
        execution_allowed=bool(hard_allowed and (passed or warning_mode)),
        forecast_mode=mode,forecast_gate_seconds=float(policy['forecast_gate_seconds']),
        hard_seconds=float(policy['hard_seconds']),actual_hard_budget_allows_execution=hard_allowed,
        closeout_reserve_seconds=float(reserve_seconds),
        forecast_warning_does_not_relax_actual_hard_cap=True)

def forecast(clock,cfg,entries,timings,*,stage):
    """Finite, source-only cost forecast; no scores enter the budget policy."""
    prior=c.read(c.OUT/'P2-forecast-stratified-v2.json')
    family={key:float(value['maximum_seconds']) for key,value in prior['family_optimizer_costs'].items()}
    revision=FULL/'recovery/execution-cost-certificate.json'
    if c.fs(revision).exists():
        if c.fs(FULL/'contract.json').exists():
            c.checked(revision,c.read(FULL/'contract.json')['execution_cost_certificate_sha256'],'frozen cost certificate')
        cost=c.read(revision)
        cost_budget=approved_budget(cost)
        c.require(cost['passed'] and cost['same_scientific_problem']
            and cost_budget['forecast_gate_seconds']==clock.gate and cost_budget['hard_seconds']==clock.limit
            and cost_budget['forecast_mode']==clock.budget_policy['forecast_mode'],
            'certified same-target measured execution costs, unchanged forecast gate')
        c.checked(c.ROOT/cost['engineering_complete']['path'],cost['engineering_complete']['sha256'],'bounded real four-head replay cost authority')
        for sample in cost['historical_cost_samples']:
            family[sample['family']]=max(family[sample['family']],float(sample['effective_seconds']))
    for e in entries:
        if e.get('new_fit'):
            key=e['arm']+'/k'+str(e['kappa'])
            family[key]=max(family[key],float(e['optimizer_seconds']))
    keys={(e['scope_id'],e['arm'],int(e['seed']),int(e['kappa'])) for e in entries}
    c.require(len(keys)==len(entries),'unique accepted scientific candidate keys')
    remaining_work=0.;remaining=0;unfinished_scopes=0
    for s in cfg['source_tasks']:
        n=0
        for arm in ('S','P0','PW','GW'):
            for seed in (2026110101,2026110102,2026110103):
                for k in (1,10,100):
                    if (s['id'],arm,seed,k) not in keys:
                        remaining_work+=family[arm+'/k'+str(k)];remaining+=1;n+=1
        unfinished_scopes+=int(n>0)
    optimizer_total=float(prior['total_observed_optimizer_seconds'])
    window_total=float(prior['total_observed_fit_window_seconds'])
    stress_overlap=float(prior['observed_min_scope_overlap'])
    for t in timings:
        # A partially reused pilot scope has fewer new kernels and cannot
        # estimate throughput for a future complete36-new-head scope.
        if t.get('new_fit_count',0)==36 and t.get('fit_wall_seconds',0)>0:
            ratio=float(t['optimizer_seconds_sum'])/float(t['fit_wall_seconds'])
            if ratio>0:
                optimizer_total+=float(t['optimizer_seconds_sum']);window_total+=float(t['fit_wall_seconds'])
                stress_overlap=min(stress_overlap,ratio,4.)
    overlap=min(4.,optimizer_total/window_total)
    # Explicit fixed allowance for not-yet-performed pipeline work. Time spent
    # implementing the scheduler is already in the current activity ledger.
    nonfit=1200. if stage=='training' else 1200.
    prepare=unfinished_scopes*1.5
    conservative_remaining=1.2*(remaining_work/max(overlap,1.)+prepare+nonfit)
    stress_remaining=1.2*(remaining_work/max(stress_overlap,1.)+prepare+nonfit)
    result=dict(passed=clock.activity()+conservative_remaining<=clock.gate,stage=stage,
        accepted_unique_candidates=len(keys),remaining_unique_candidates=remaining,
        conservative_remaining_seconds=conservative_remaining,conservative_cumulative_seconds=clock.activity()+conservative_remaining,
        low_overlap_stress_remaining_seconds=stress_remaining,low_overlap_stress_cumulative_seconds=clock.activity()+stress_remaining,
        activity_seconds=clock.activity(),hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,
        effective_overlap_for_forecast=max(overlap,1.),stress_overlap=max(stress_overlap,1.),family_maximum_optimizer_seconds=family,
        unfinished_scopes=unfinished_scopes,prepare_allowance_seconds=prepare,nonfit_allowance_seconds=nonfit,
        uncertainty_multiplier=1.2,forecast_policy='P2 empirical-conservative pooled-overlap gate;low-overlap separate sensitivity',source_only=True,H_reads=0)
    decision=forecast_decision(clock.budget_policy,result['conservative_cumulative_seconds'],
        activity_seconds=clock.activity(),reserve_seconds=clock.reserve,closing=clock.closing)
    result.update(decision)
    c.write(FULL/'budget/forecast-latest.json',result)
    c.progress('full_source_forecast',accepted=len(keys),remaining=remaining,
        conservative_cumulative_seconds=result['conservative_cumulative_seconds'],gate=clock.gate,passed=result['passed'],
        warning=result['warning'],execution_allowed=result['execution_allowed'],forecast_mode=result['forecast_mode'])
    c.require(result['execution_allowed'],'MFP1 current explicit forecast/actual hard-budget policy stops execution')
    return result

def synthetic_budget():
    """Artificial metadata positives/negative canaries only; zero file opens."""
    from copy import deepcopy
    auth=dict(explicit_user_authorized=True,namespace='full-r2',hard_seconds=54000,
        forecast_gate_seconds=43200,source_only=True)
    origin=dict(full_namespace='full-r2',budget_authorization=auth,hard_seconds=54000,
        forecast_gate_seconds=43200,inherited_activity_seconds=R2_INHERITED_ACTIVITY,
        inherited_budget_path=c.rel(c.OUT/'full-r1/stop-closeout/budget-handoff-complete.json'),
        started_unix=R2_STARTED_UNIX,pre_origin_conservative_charge_seconds=30,
        waiting_for_confirmation_counted=False)
    handoff=dict(passed=True,charged_activity_seconds=R2_INHERITED_ACTIVITY,
        full_source_authorized=True,hard_seconds=43200,forecast_gate_seconds=34560,
        waiting_for_user_counts_as_activity=False,scientific_complete=False,old_stops_preserved=True)
    good=origin_handoff_authority(origin,handoff,'full-r2')
    for legacy in ('full','full-r1'):
        approved_budget(dict(hard_seconds=43200,forecast_gate_seconds=34560),legacy)
    rejected=[]
    cases=[]
    bad=deepcopy(origin);bad.pop('budget_authorization');cases.append(('missing-user-authority',bad,handoff,'full-r2'))
    bad=deepcopy(origin);bad['full_namespace']='full-r1';cases.append(('namespace-mismatch',bad,handoff,'full-r2'))
    cases.append(('legacy-no-silent-expansion',origin,handoff,'full-r1'))
    bad=deepcopy(handoff);bad['charged_activity_seconds']+=1;cases.append(('changed-inheritance',origin,bad,'full-r2'))
    bad=deepcopy(origin);bad['started_unix']+=60;cases.append(('changed-active-origin',bad,handoff,'full-r2'))
    bad=deepcopy(origin);bad['pre_origin_conservative_charge_seconds']=0;cases.append(('dropped-precharge',bad,handoff,'full-r2'))
    bad=deepcopy(handoff);bad['waiting_for_user_counts_as_activity']=True;cases.append(('waiting-charged',origin,bad,'full-r2'))
    for name,o,h,namespace in cases:
        try:origin_handoff_authority(o,h,namespace)
        except RuntimeError:rejected.append(name)
        else:raise AssertionError('budget negative canary unexpectedly passed: '+name)
    auth3=dict(explicit_user_authorized=True,namespace='full-r3',hard_seconds=54000,
        forecast_gate_seconds=43200,source_only=True,forecast_mode='warning_only')
    origin3=dict(full_namespace='full-r3',budget_authorization=auth3,hard_seconds=54000,
        forecast_gate_seconds=43200,inherited_activity_seconds=R3_INHERITED_ACTIVITY,
        inherited_budget_path=c.rel(c.OUT/'full-r2/stop-closeout/budget-handoff-complete.json'),
        started_unix=R3_STARTED_UNIX,pre_origin_conservative_charge_seconds=30,
        waiting_for_confirmation_counted=False,closeout_reserve_seconds=300)
    handoff3=dict(passed=True,charged_activity_seconds=R3_INHERITED_ACTIVITY,
        full_source_authorized=True,hard_seconds=54000,forecast_gate_seconds=43200,
        waiting_for_user_counts_as_activity=False,scientific_complete=False,old_stops_preserved=True)
    good3=origin_handoff_authority(origin3,handoff3,'full-r3')
    warning=forecast_decision(good3,45000,activity_seconds=7000)
    c.require(warning['passed'] is False and warning['warning'] is True and
        warning['execution_allowed'] is True,'authorized warning-only continuation is not a forecast pass')
    at_reserve=forecast_decision(good3,45000,activity_seconds=53700)
    at_hard=forecast_decision(good3,45000,activity_seconds=54000,closing=True)
    c.require(not at_reserve['execution_allowed'] and not at_hard['execution_allowed'],
        'warning policy does not waive five-minute reserve or15h actual hard stop')
    previous=forecast_decision(good,45000,activity_seconds=7000)
    c.require(not previous['passed'] and not previous['warning'] and not previous['execution_allowed'],
        'full-r2 forecast excess continues to stop')
    newcases=[]
    bad=deepcopy(origin3);bad['budget_authorization'].pop('forecast_mode')
    newcases.append(('missing-warning-authorization',bad,handoff3,'full-r3'))
    bad=deepcopy(origin3);bad['budget_authorization']['explicit_user_authorized']=False
    newcases.append(('warning-needs-explicit-user-authority',bad,handoff3,'full-r3'))
    bad=deepcopy(origin);bad['budget_authorization']['forecast_mode']='warning_only'
    newcases.append(('r2-cannot-silently-warn',bad,handoff,'full-r2'))
    bad=deepcopy(origin3);bad['closeout_reserve_seconds']=0
    newcases.append(('warning-does-not-remove-reserve',bad,handoff3,'full-r3'))
    for name,o,h,namespace in newcases:
        try:origin_handoff_authority(o,h,namespace)
        except RuntimeError:rejected.append(name)
        else:raise AssertionError('warning policy negative canary unexpectedly passed: '+name)
    return dict(passed=True,policy=good,warning_policy=good3,warning_decision=warning,
        actual_reserve_stop=at_reserve,actual_hard_stop=at_hard,
        full_r2_excess_still_stops=previous,legacy_budgets_unchanged=True,rejected=rejected,
        file_opens=0,tensor_decodes=0,new_training=0,query_reads=0,H_reads=0)
