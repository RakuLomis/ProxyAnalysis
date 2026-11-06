"""No I/O or tensors: budget-unit arithmetic and finite-stage boundaries."""
from __future__ import annotations
from copy import deepcopy
import math
import budget_units as b


def run():
    # Public metadata arithmetic for the preserved stopped run, never a rerun.
    old=b.legacy_first_head(activity_seconds=9977.61922287941,
        elapsed_transfer_seconds=59.98311910009943,head_scope_seconds=52.13089930010028,
        evaluation_remaining_seconds=1800.,registered_remaining_floor_seconds=64008.476044955445,
        role_id='source/illustrative',query_deployment='vless',family='MIX')
    assert abs(old['old_projected_cumulative_seconds']-98063.33604837244)<1e-8
    assert abs(old['projected_cumulative_seconds']-88169.53910037351)<1e-8
    assert old['diagnostic_full_gate_passed'] is False
    assert old['old_stop_was_required_by_recorded_policy'] is True
    assert abs(old['work']['role_seconds_raw']-119*(59.98311910009943-52.13089930010028))<1e-10
    assert old['work']['remaining_heads']==959 and old['work']['remaining_roles']==119
    # Eight heads share one role preparation; no multiplication by eight.
    fixed=b.transfer_forecast(activity_seconds=5000.,head_measurements=[dict(seconds=10.)]*8,
        role_preparations=[dict(seconds=8.)],completed_heads=8,prepared_roles=1,evaluation_remaining_seconds=100.)
    assert fixed['measured_remaining_transfer_seconds']==1.5*(952*10+119*8)
    assert fixed['diagnostic_full_gate_passed'] and not fixed['full_resume_authorization_issued']
    floor=b.transfer_forecast(activity_seconds=5000.,head_measurements=[dict(seconds=1.)],
        role_preparations=[dict(seconds=1.)],completed_heads=1,prepared_roles=1,
        registered_remaining_floor_seconds=50000.,evaluation_remaining_seconds=0.)
    assert floor['remaining_transfer_seconds']==50000.
    stage=b.source_eval_stage_contract(dict(path='outputs/artificial/models-complete.json',sha256='1'*64),
        activity_seconds=10000.,full_forecast=old)
    assert stage['diagnostic_full_gate_passed'] is False and stage['all_models']==1080 and stage['post_prediction_rows']==25920
    assert not stage['full_transfer_resume_authorized'] and not stage['actual_H_allowed']
    assert b.finite_eval_budget(activity_seconds=10000.,stage_elapsed_seconds=10.)['stage_may_continue']
    assert not b.finite_eval_budget(activity_seconds=10000.,stage_elapsed_seconds=1800.)['stage_may_continue']
    assert not b.finite_eval_budget(activity_seconds=107700.,stage_elapsed_seconds=10.)['stage_may_continue']
    rejected=[]
    for name,fn in [
        ('changed-safety',lambda:b.transfer_forecast(activity_seconds=0.,head_measurements=[dict(seconds=1.)],
            role_preparations=[dict(seconds=1.)],completed_heads=1,prepared_roles=1,safety=1.)),
        ('head-without-role',lambda:b.transfer_forecast(activity_seconds=0.,head_measurements=[dict(seconds=1.)],
            role_preparations=[dict(seconds=1.)],completed_heads=1,prepared_roles=0)),
        ('wrong-stage',lambda:b.finite_eval_budget(activity_seconds=0.,stage_elapsed_seconds=0.,registered_stage='all-transfer')),
        ('invalid-duration',lambda:b.finite_eval_budget(activity_seconds=math.nan,stage_elapsed_seconds=0.))]:
        try:fn()
        except ValueError:rejected.append(name)
        else:raise AssertionError(name+' unexpectedly accepted')
    heads=[];roles=[];pools=[]
    for i in range(4):
        rid='role-i1-'+str(i);roles.append(dict(role_id=rid,query_deployment='p'+str(i),seconds=6.,
            complete12probes=True,probe_count=12,new_fits=10,reused=2))
        for family in ('MIX','LOBO'):
            hid=rid+'/'+family
            heads.append(dict(head_id=hid,role_id=rid,query_deployment='p'+str(i),family=family,
                seconds=49.2,content_duration_total=49.,noncontent_seconds=.2,includes_role_preparation=False,
                all_three_contents_numerically_executed=True,
                target_input_connections=100,source_input_connections=200,input_parent_visits=36,parent_forecast_rows=252))
            pools.extend([dict(head_id=hid,record=dict(new_center_fits=0,reused_current=True)) for _ in range(2)])
    profile=dict(passed=True,head_measurements=heads,role_preparations=roles,pool_records=pools,
        prior_completion=dict(completed_head_ids=['role-i0/MIX'],prepared_role_ids=['role-i0']))
    cold=b.forecast_from_fixed_profile(profile,activity_seconds=12000.,fixed_head_ids=[r['head_id'] for r in heads])
    expected_rate=49.+1.3864084999077022
    assert abs(cold['rates']['future_head_seconds']-expected_rate)<1e-12
    assert cold['work']['remaining_heads']==951 and cold['work']['remaining_roles']==115
    expected_total=12000.+max(b.REGISTERED_TRANSFER_ALLOCATED*951/960,1.5*(951*expected_rate+115*7.852219799999148))+300.
    assert abs(cold['projected_cumulative_seconds']-expected_total)<1e-8
    assert cold['remaining_closeout_seconds']==300 and cold['evaluation_remaining_seconds']==0
    assert cold['pool_cache_accounting']['new_Ridge_centers_in_profile']==0
    assert not cold['full_resume_authorization_issued']
    # A report-only slow-head stress cannot become a new automatic gate.
    stress=deepcopy(profile)
    for r in stress['head_measurements']:r.update(seconds=43.,content_duration_total=41.5,noncontent_seconds=1.5)
    stress['head_measurements'][0].update(seconds=99.,content_duration_total=97.5)
    examined=b.forecast_from_fixed_profile(stress,activity_seconds=12000.)
    assert examined['diagnostic_full_gate_passed']
    assert examined['stress_scenarios']['max_head_projected_cumulative_seconds']>86400.
    assert not examined['stress_scenarios']['automatic_gate']
    partial=deepcopy(profile);partial['role_preparations'][0].update(complete12probes=False,probe_count=2,new_fits=0,reused=2)
    try:b.forecast_from_fixed_profile(partial,activity_seconds=12000.)
    except ValueError:rejected.append('partial-probes-not-full-role')
    else:raise AssertionError('partial probe role was treated as complete')
    return dict(passed=True,synthetic_only=True,legacy_stop_preserved=True,
        unit_correct_forecast_still_exceeds24h=True,roles_separate_from_heads=True,
        source_eval_does_not_unlock_transfer=True,original_hard_and_forecast_caps_unchanged=True,
        eight_head_cold_replacement=True,partial_cache_accounting=True,max_head_stress_report_only=True,
        completed_head_and_role_union_exact=True,evaluation_already_complete_cost_zero=True,
        rejected=rejected,new_fits=0,new_generations=0,real_data_reads=0)


if __name__=='__main__':print(run())
