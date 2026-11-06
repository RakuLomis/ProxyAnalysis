"""Pure source-full budget arithmetic by role and calibration-head units.

No files, tensors, fitting, prediction or experiment permissions are opened
by this module. In particular a bounded source-evaluation stage does not
turn an over-gate complete transfer forecast into an authorized full run.
"""
from __future__ import annotations
from collections import Counter
import math
from pathlib import PurePosixPath

ROLES=120
HEADS=960
PROBES_PER_ROLE=12
SAFETY=1.5
HARD=108000.
FULL_GATE=86400.
RESERVE=300.
EVAL_CAP=1800.
REGISTERED_TRANSFER_ALLOCATED=(47721.350288612506-5604.536244012415)*SAFETY+900.
ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')


def require(value,message):
    if not bool(value):raise ValueError('KTA1 budget units: '+str(message))


def _number(value,name):
    require(isinstance(value,(int,float)) and not isinstance(value,bool)
        and math.isfinite(float(value)) and value>=0,'finite nonnegative '+name)
    return float(value)


def _rows(values,name):
    result=[]
    for value in values:
        row=dict(value) if isinstance(value,dict) else dict(seconds=value)
        row['seconds']=_number(row['seconds'],name+' seconds');result.append(row)
    return result


def _rates(rows):
    """Expose load sensitivity; these ratios do not redefine work units."""
    result={}
    for field in ('input_parent_visits','target_input_connections','source_input_connections',
                  'paired_connection_events','parent_forecast_rows'):
        values=[r['seconds']/_number(r[field],field) for r in rows if r.get(field,0)>0]
        if values:result['seconds_per_'+field]=dict(observations=len(values),mean=sum(values)/len(values),
            minimum=min(values),maximum=max(values),descriptive_only=True)
    return result


def transfer_forecast(*,activity_seconds,head_measurements,role_preparations,
                      completed_heads,prepared_roles,evaluation_remaining_seconds=1800.,
                      registered_remaining_floor_seconds=0.,safety=SAFETY):
    """Separate role preparation and head scopes, preserving the 1.5 factor.

    Each role preparation is the *wall time* of the twelve-probe preparation
    block. Summing per-worker optimizer times is not a valid input when four
    workers overlap. Head scopes exclude that block and include their own two
    kernels/three held contents. Means preserve the previous rate convention;
    observed range and protocol/family coverage are returned, never hidden.

    ``registered_remaining_floor_seconds`` allows the controller to retain
    its already frozen minimum allocation rather than silently reducing it.
    Returning a numeric forecast never issues execution authorization.
    """
    activity=_number(activity_seconds,'cumulative activity')
    evaluation=_number(evaluation_remaining_seconds,'evaluation remainder')
    floor=_number(registered_remaining_floor_seconds,'registered remainder floor')
    require(safety==SAFETY,'original fixed 1.5 conservative multiplier')
    require(isinstance(completed_heads,int) and 0<=completed_heads<=HEADS,'head completion count')
    require(isinstance(prepared_roles,int) and 0<=prepared_roles<=ROLES,'role preparation count')
    require(completed_heads<=prepared_roles*8,'a completed head requires its role preparation')
    heads=_rows(head_measurements,'head');roles=_rows(role_preparations,'role preparation')
    require(heads or completed_heads==HEADS,'measured head wall time required before empirical extrapolation')
    require(roles or prepared_roles==ROLES,'measured role preparation wall time required')
    head_rate=sum(r['seconds'] for r in heads)/len(heads) if heads else 0.
    role_rate=sum(r['seconds'] for r in roles)/len(roles) if roles else 0.
    remaining_heads=HEADS-completed_heads;remaining_roles=ROLES-prepared_roles
    head_raw=remaining_heads*head_rate;role_raw=remaining_roles*role_rate
    measured=SAFETY*(head_raw+role_raw);remaining=max(floor,measured)
    projected=activity+remaining+evaluation
    strata=Counter((str(r.get('query_deployment','unrecorded')),str(r.get('family','unrecorded'))) for r in heads)
    return dict(version='KTA1-role-head-separated-forecast-v1',
        activity_seconds=activity,hard_seconds=HARD,full_forecast_gate_seconds=FULL_GATE,
        closeout_reserve_seconds=RESERVE,safety_multiplier=SAFETY,
        rates=dict(policy='separate arithmetic means of observed wall-time units',
            role_preparation_seconds=role_rate,head_seconds=head_rate,
            role_preparation_min=None if not roles else min(v['seconds'] for v in roles),
            role_preparation_max=None if not roles else max(v['seconds'] for v in roles),
            head_min=None if not heads else min(v['seconds'] for v in heads),
            head_max=None if not heads else max(v['seconds'] for v in heads)),
        work=dict(total_roles=ROLES,prepared_roles=prepared_roles,remaining_roles=remaining_roles,
            total_heads=HEADS,completed_heads=completed_heads,remaining_heads=remaining_heads,
            probes_per_role=PROBES_PER_ROLE,role_seconds_raw=role_raw,head_seconds_raw=head_raw),
        measured_remaining_transfer_seconds=measured,registered_remaining_floor_seconds=floor,
        remaining_transfer_seconds=remaining,evaluation_remaining_seconds=evaluation,
        projected_cumulative_seconds=projected,projected_cumulative_hours=projected/3600,
        diagnostic_full_gate_passed=projected<=FULL_GATE,
        full_gate_excess_seconds=max(0.,projected-FULL_GATE),
        full_resume_authorization_issued=False,
        coverage=dict(head_observations=len(heads),role_observations=len(roles),
            deployment_family=[dict(query_deployment=k[0],family=k[1],heads=v) for k,v in sorted(strata.items())],
            observed_load_rates=_rates(heads),one_head_cannot_establish_full_runtime=len(heads)<=1),
        limitations=['Empirical workload extrapolation, not a runtime upper bound.',
            'A role preparation can include unseparated controller overhead; identify residual estimates explicitly.',
            'No rule changes, source selection, model changes, or original stop reinterpretation are authorized.'])


def legacy_first_head(*,activity_seconds,elapsed_transfer_seconds,head_scope_seconds,
                      evaluation_remaining_seconds=1800.,registered_remaining_floor_seconds=0.,
                      role_id='first-role',query_deployment='unrecorded',family='MIX'):
    """Explain the accepted stopped record without rewriting its policy.

    Its residual duration is a descriptive startup estimate, not a clean
    twelve-probe stopwatch. Do not call it a precise probe fitting cost.
    """
    elapsed=_number(elapsed_transfer_seconds,'first transfer elapsed')
    head=_number(head_scope_seconds,'first head scope')
    require(elapsed>=head,'first head is inside transfer elapsed')
    residual=elapsed-head
    corrected=transfer_forecast(activity_seconds=activity_seconds,
        head_measurements=[dict(seconds=head,role_id=role_id,query_deployment=query_deployment,family=family)],
        role_preparations=[dict(seconds=residual,role_id=role_id,
            measurement_source='legacy elapsed minus first head; includes unseparated overhead')],
        completed_heads=1,prepared_roles=1,evaluation_remaining_seconds=evaluation_remaining_seconds,
        registered_remaining_floor_seconds=registered_remaining_floor_seconds)
    old_measured=elapsed*(HEADS-1)*SAFETY
    old_projection=float(activity_seconds)+max(float(registered_remaining_floor_seconds),old_measured)+float(evaluation_remaining_seconds)
    corrected.update(legacy_record_preserved=True,old_measured_remaining_seconds=old_measured,
        old_projected_cumulative_seconds=old_projection,old_stop_was_required_by_recorded_policy=old_projection>FULL_GATE,
        frontloaded_role_preparation_plus_unattributed_seconds=residual,
        residual_is_descriptive_not_precise_probe_fit_walltime=True,
        repeated_startup_remaining_overcount_seconds=(HEADS-1-(ROLES-1))*residual*SAFETY,
        science_result_inferred=False)
    return corrected


def source_eval_stage_contract(model_barrier,*,activity_seconds,full_forecast,
                               local_activity_cap_seconds=EVAL_CAP):
    """Describe only the reordered fixed source evaluation, not a new permit.

    The scheduler authenticates the user's stage contract and the actual
    global model receipt separately. Full transfer remains locked regardless
    of whether this finite post/label evaluation can fit under the hard cap.
    """
    require(local_activity_cap_seconds==EVAL_CAP,'finite source-evaluation cap fixed1800 seconds')
    require(isinstance(model_barrier,dict) and {'path','sha256'}<=set(model_barrier),'global model descriptor required')
    path=model_barrier['path'];p=PurePosixPath(path)
    require(isinstance(path,str) and not p.is_absolute() and str(p)==path and ':' not in path and '\\' not in path
        and all(v not in ('','.','..') for v in path.split('/')),'canonical global model receipt path')
    h=model_barrier['sha256'];require(isinstance(h,str) and len(h)==64 and all(v in '0123456789abcdef' for v in h),'explicit model receipt SHA')
    require(isinstance(full_forecast,dict) and 'diagnostic_full_gate_passed' in full_forecast,'preserve complete transfer forecast separately')
    activity=_number(activity_seconds,'stage inherited cumulative activity')
    return dict(version='KTA1-finite-source-evaluation-before-transfer-v1',
        execution_stage='classification-evaluation-only',model_barrier=dict(model_barrier),
        source_tasks=120,arms=list(ARMS),all_models=1080,post_prediction_rows=25920,
        source_query_post_after_all_models_seal=True,source_labels_after_all_predictions_seal=True,
        no_new_fits=True,no_new_generation=True,actual_H_allowed=False,actual_H_pre_allowed=False,
        query_pre_allowed=False,target_U_training_numeric_allowed=False,
        inherited_cumulative_activity_seconds=activity,local_activity_cap_seconds=EVAL_CAP,
        cumulative_hard_seconds=HARD,full_forecast_gate_seconds=FULL_GATE,closeout_reserve_seconds=RESERVE,
        diagnostic_full_gate_passed=full_forecast['diagnostic_full_gate_passed'],
        full_forecast_unchanged=dict(full_forecast),full_transfer_resume_authorized=False,
        original_stops_preserved=True,permission_issued_by_this_metadata_function=False)


def finite_eval_budget(*,activity_seconds,stage_elapsed_seconds,registered_stage='classification-evaluation-only'):
    activity=_number(activity_seconds,'cumulative activity');elapsed=_number(stage_elapsed_seconds,'finite stage elapsed')
    require(registered_stage=='classification-evaluation-only','only explicitly registered evaluation stage')
    remainder=min(max(0.,EVAL_CAP-elapsed),max(0.,HARD-RESERVE-activity))
    return dict(stage=registered_stage,stage_may_continue=elapsed<EVAL_CAP and activity<HARD-RESERVE,
        local_elapsed_seconds=elapsed,local_cap_seconds=EVAL_CAP,remaining_stage_science_seconds=remainder,
        cumulative_activity_seconds=activity,cumulative_hard_seconds=HARD,closeout_reserve_seconds=RESERVE,
        full_forecast_gate_seconds=FULL_GATE,full_transfer_resume_authorized=False,
        model_fits_authorized=False,new_generation_authorized=False)


def forecast_from_fixed_profile(profile,*,activity_seconds,prior_completion=None,fixed_head_ids=None,
        registered_remaining_floor_seconds=None,
        legacy_cold_role_seconds=7.852219799999148,
        legacy_cold_head_noncontent_seconds=1.3864084999077022,
        evaluation_remaining_seconds=0.,closeout_remaining_seconds=300.,
        full_target_input_connections=566072,full_source_input_connections_upper=1698216):
    """Finite registered eight-head profile, with cold-cache cost disclosed.

    Head time is split into the three complete content jobs and noncontent
    preparation. Cached P/G kernels cannot imply free future cold building:
    the future noncontent rate is at least the previously observed cold-head
    value. Probe preparation is a twelve-slot role wall-time unit, not a sum
    of overlapping worker solve times. The four role measurements may use
    two accepted cached probes each; the old cold-role floor is retained.

    Only max(registered floor, 1.5*mean work) drives the original 24h gate.
    Max-head and per-connection stress projections are descriptive, not new
    automatic stopping rules. This function issues no execution permission.
    """
    require(isinstance(profile,dict) and profile.get('passed') is True,'completed fixed profile metadata')
    heads=_rows(profile['head_measurements'],'fixed head');roles=_rows(profile['role_preparations'],'fixed role')
    require(len(heads)==8 and len(roles)==4,'registered eight heads/four complete role preparations')
    head_ids=[v['head_id'] for v in heads];role_ids=[v['role_id'] for v in roles]
    require(len(set(head_ids))==8 and len(set(role_ids))==4,'no duplicate measured work units')
    if fixed_head_ids is not None:require(set(head_ids)==set(fixed_head_ids),'exact preregistered head identities')
    strata=Counter((v['query_deployment'],v['family']) for v in heads)
    require(len(strata)==8 and all(n==1 for n in strata.values())
        and len({k[0] for k in strata})==4 and {k[1] for k in strata}=={'MIX','LOBO'},
        'one MIX and LOBO per each of four deployments')
    require({v['role_id'] for v in heads}==set(role_ids)
        and Counter(v['role_id'] for v in heads)=={v:2 for v in role_ids},'two heads share each single role preparation')
    cold_role=_number(legacy_cold_role_seconds,'registered cold role floor')
    cold_head=_number(legacy_cold_head_noncontent_seconds,'registered cold head noncontent floor')
    contents=[];overhead=[];fit_counts=[]
    for v in heads:
        require(v.get('all_three_contents_numerically_executed') is True,
            'timing head must numerically execute all three held contents')
        duration=v.get('content_duration_total',v.get('content_seconds_total'))
        content=_number(duration,'complete three-content duration')
        extra=_number(v.get('noncontent_seconds',v['seconds']-content),'head noncontent duration')
        require(abs(content+extra-v['seconds'])<1e-5,'head content/noncontent wall-time reconciliation')
        require(v.get('includes_role_preparation',False) is False,'head time must exclude role preparation')
        contents.append(content);overhead.append(extra)
    for v in roles:
        require(v.get('complete12probes',v.get('probe_count')==12) is True and v.get('probe_count',12)==12,
            'only complete twelve-probe role wall units may be extrapolated')
        new=v.get('new_fits');reuse=v.get('reused')
        require(isinstance(new,int) and isinstance(reuse,int) and new>=0 and reuse>=0 and new+reuse==12,
            'explicit cold/warm probe slot accounting')
        fit_counts.append(dict(role_id=v['role_id'],new_fits=new,reused=reuse))
    prior=profile.get('prior_completion',{}) if prior_completion is None else prior_completion
    old_heads=list(prior.get('completed_head_ids',[]));old_roles=list(prior.get('prepared_role_ids',[]))
    require(len(old_heads)==len(set(old_heads))==1 and len(old_roles)==len(set(old_roles))==1,
        'one separately certified old complete head and prepared role')
    require(not set(old_heads)&set(head_ids) and not set(old_roles)&set(role_ids),
        'prior i0 completion and fixed i1 profile cannot be double counted')
    completed=len(set(old_heads)|set(head_ids));prepared=len(set(old_roles)|set(role_ids))
    if registered_remaining_floor_seconds is None:
        registered_remaining_floor_seconds=REGISTERED_TRANSFER_ALLOCATED*(HEADS-completed)/HEADS
    mean_content=sum(contents)/8;mean_overhead=sum(overhead)/8
    future_overhead=max(mean_overhead,cold_head);cold_increment=future_overhead-mean_overhead
    future_head=mean_content+future_overhead;future_role=max(cold_role,max(v['seconds'] for v in roles))
    adjusted=[dict(v,seconds=v['seconds']+cold_increment,observed_seconds=v['seconds']) for v in heads]
    primary=transfer_forecast(activity_seconds=activity_seconds,head_measurements=adjusted,
        role_preparations=[dict(seconds=future_role)],completed_heads=completed,prepared_roles=prepared,
        evaluation_remaining_seconds=evaluation_remaining_seconds,
        registered_remaining_floor_seconds=registered_remaining_floor_seconds)
    closeout=_number(closeout_remaining_seconds,'remaining closeout')
    require(closeout==RESERVE,'unchanged five-minute remaining closeout reserve')
    primary['projected_cumulative_seconds']+=closeout
    primary['projected_cumulative_hours']=primary['projected_cumulative_seconds']/3600
    primary['diagnostic_full_gate_passed']=primary['projected_cumulative_seconds']<=FULL_GATE
    primary['full_gate_excess_seconds']=max(0.,primary['projected_cumulative_seconds']-FULL_GATE)
    primary['remaining_closeout_seconds']=closeout
    primary['rates'].update(policy='mean three-content + max(mean noncontent,cold floor); max role wall/cold floor',
        role_observed_max=max(v['seconds'] for v in roles),role_cold_floor=cold_role,
        mean_content_seconds=mean_content,mean_noncontent_seconds=mean_overhead,
        future_noncontent_seconds=future_overhead,cold_noncontent_increment_seconds=cold_increment,
        future_head_seconds=future_head,future_role_preparation_seconds=future_role)
    primary['coverage'].update(head_observations=8,role_observations=4,one_head_cannot_establish_full_runtime=False,
        observed_load_rates=_rates(heads),measured_preparation_slots=fit_counts,
        cached_probe_slots_do_not_imply_future_cached_slots=True)
    pools=profile.get('pool_records',profile.get('pools',[]));pool_info=[]
    require(len(pools)==16,'sixteen registered P/G kernel profile records')
    for p in pools:
        r=p.get('record',p.get('pool',p));new=r.get('new_center_fits')
        require(isinstance(new,int) and new==0,'this fixed profile reuses accepted kernels; cold fits not silently attributed')
        pool_info.append(dict(new_center_fits=new,reused_current=r.get('reused_current'),reused_historical=r.get('reused_historical')))
    maximum_head=max(c+max(o,cold_head) for c,o in zip(contents,overhead))
    role_work=(ROLES-prepared)*future_role;maximum_raw=(HEADS-completed)*maximum_head+role_work
    maximum_projection=float(activity_seconds)+max(float(registered_remaining_floor_seconds),SAFETY*maximum_raw)+float(evaluation_remaining_seconds)+closeout
    stress=dict(maximum_corrected_head_seconds=maximum_head,max_head_projected_cumulative_seconds=maximum_projection,
        max_head_projected_cumulative_hours=maximum_projection/3600,report_only=True,automatic_gate=False)
    rates=[]
    for v,content in zip(heads,contents):
        t=v.get('target_input_connections',0);s=v.get('source_input_connections',0)
        if t>0 and s>0:rates.append(content/(_number(t,'target connection exposure')+_number(s,'source connection exposure')))
    if len(rates)==8:
        upper=_number(full_target_input_connections,'full target exposure')+_number(full_source_input_connections_upper,'full source exposure upper')
        # Deliberately do not assume unknown remaining-content identity counts.
        # This diagnostic does not credit already completed connection loads.
        raw=upper*max(rates)+(HEADS-completed)*max(max(overhead),cold_head)+role_work
        projection=float(activity_seconds)+max(float(registered_remaining_floor_seconds),SAFETY*raw)+float(evaluation_remaining_seconds)+closeout
        stress.update(max_content_seconds_per_input_connection=max(rates),full_connection_exposure_upper=upper,
            connection_stress_credits_completed_loads=False,
            workload_max_projected_cumulative_seconds=projection,workload_max_projected_cumulative_hours=projection/3600,
            per_connection_proxy_not_component_causal_attribution=True)
    primary.update(fixed_profile_version='KTA1-eight-head-cold-aware-unit-forecast-v1',
        original_stop_records_preserved=True,full_resume_authorization_issued=False,
        fixed_head_ids=head_ids,prior_completed_head_ids=old_heads,prepared_role_ids=old_roles+role_ids,
        evaluation_already_scored=float(evaluation_remaining_seconds)==0.,
        pool_cache_accounting=dict(records=pool_info,new_Ridge_centers_in_profile=0,
            cold_build_not_measured_by_profile=True,cold_noncontent_floor_from_old_head=cold_head,
            cold_replacement_avoids_double_whole_C9_allowance=True),stress_scenarios=stress,
        numeric_gate_policy='max(registered floor,1.5*mean remaining units)+activity+evaluation+300sec closeout',
        original_registered_transfer_allocation_seconds=REGISTERED_TRANSFER_ALLOCATED,
        legacy_cold_role_floor_scope='old transfer elapsed minus first head; includes unattributed controller overhead',
        scientific_inputs_read_by_this_function=0,model_or_numerical_gate_changed=False)
    return primary
