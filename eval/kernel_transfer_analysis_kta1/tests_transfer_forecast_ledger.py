"""No-I/O synthetic tests for the source transfer work-unit ledger."""
from copy import deepcopy
import json
import transfer_forecast_ledger as m


def fixture():
    roles=['r%03d'%i for i in range(120)]
    heads={role+'/h'+str(j):role for role in roles for j in range(8)}
    measured=[]
    for role in roles[1:5]:
        for j in range(2):
            measured.append(dict(head_id=role+'/h'+str(j),role_id=role,
                content_duration_total=49.,noncontent_seconds=.2,seconds=49.2,
                all_three_contents_numerically_executed=True))
    profile=dict(passed=True,head_measurements=measured,
        role_preparations=[dict(role_id=r,seconds=23.) for r in roles[1:5]])
    forecast=dict(fixed_profile_version='KTA1-eight-head-cold-aware-unit-forecast-v1',
        fixed_head_ids=[r['head_id'] for r in measured],prior_completed_head_ids=[roles[0]+'/h0'],
        prepared_role_ids=roles[:5],pool_cache_accounting=dict(cold_noncontent_floor_from_old_head=1.3864084999077022),
        rates=dict(future_head_seconds=50.3864084999077,future_role_preparation_seconds=23.),
        diagnostic_full_gate_passed=False)
    return profile,forecast,heads,roles


def run():
    profile,forecast,heads,roles=fixture();unchanged=deepcopy(forecast)
    ledger=m.TransferForecastLedger(profile,forecast,heads,roles)
    p=ledger.project(12622.)
    expected=12622.+max(m.REGISTERED_TRANSFER_ALLOCATED*951/960,1.5*(951*50.3864084999077+115*23.))+300.
    assert abs(p['projected_cumulative_seconds']-expected)<1e-8
    assert p['forecast_gate_seconds']==103680 and p['hard_seconds']==129600 and p['original_24h_profile_flag'] is False
    assert forecast==unchanged and p['completed_heads']==9 and p['prepared_roles']==5
    # Rewrapping completed references costs actual time but creates no fast sample.
    ledger.record_role(roles[0],.1,new_fits=0,reused=12,fully_cached=True)
    ledger.record_head(roles[0]+'/h0',.2,reused_current_all=True,role_id=roles[0],family='MIX',query_deployment='p',
        content_duration_total=.1,noncontent_seconds=.1,new_Ridge_centers=0,fresh_contents=0)
    replay=ledger.project(12630.)
    assert replay['future_head_seconds']==p['future_head_seconds'] and replay['prepared_roles']==5
    assert replay['cold_role_rate_observations']==replay['fresh_full_head_rate_observations']==0
    # A new cold role is counted once, separately from its eight heads.
    ledger.record_role(roles[5],25.,new_fits=12,reused=0,fully_cached=False,
        eligible_full_cold_observation=True,partial_reference_observation=False)
    ledger.record_head(roles[5]+'/h0',61.,reused_current_all=False,role_id=roles[5],family='LOBO',query_deployment='p',
        content_duration_total=59.,noncontent_seconds=2.,new_Ridge_centers=20,fresh_contents=3,
        eligible_full_head_observation=True,target_input_connections=100,source_input_connections=200)
    fresh=ledger.project(12700.)
    assert fresh['prepared_roles']==6 and fresh['completed_heads']==10 and fresh['future_role_preparation_seconds']==25.
    assert fresh['cold_role_rate_observations']==fresh['fresh_full_head_rate_observations']==1
    # Partially imported work completes its unit but is not a full timing sample.
    ledger.record_head(roles[5]+'/h1',4.,reused_current_all=False,role_id=roles[5],family='MIX',query_deployment='p',
        content_duration_total=3.,noncontent_seconds=1.,new_Ridge_centers=0,fresh_contents=1)
    assert ledger.project(12710.)['fresh_full_head_rate_observations']==1
    state=json.loads(json.dumps(ledger.state()));restored=m.TransferForecastLedger.from_state(state)
    assert restored.project(12720.)==ledger.project(12720.)
    bad=deepcopy(state);bad['completed_head_ids']=bad['completed_head_ids'][:-1];rejected=False
    try:m.TransferForecastLedger.from_state(bad)
    except ValueError:rejected=True
    assert rejected
    assert not ledger.project(103680.)['diagnostic_full_gate_passed']
    rejected=False
    try:m.TransferForecastLedger(profile,forecast,heads,roles,forecast_gate_seconds=86400.)
    except ValueError:rejected=True
    assert rejected
    return dict(passed=True,synthetic_only=True,budget_change_requires_explicit36h_28_8h=True,
        old24h_flags_preserved=True,separate_role_head_units=True,fast_replay_not_cold_observation=True,
        partial_head_not_rate_sample=True,source_evaluation_remaining_zero=True,
        state_roundtrip_and_tamper_rejection=True,new_fits=0,new_generations=0,real_data_reads=0)


if __name__=='__main__':print(run())
