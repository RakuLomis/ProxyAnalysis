"""Pure synthetic callback/recovery checks; no experiment data or tensors."""
from copy import deepcopy
import threading
import transfer_runtime_r6 as r
from transfer_forecast_ledger import TransferForecastLedger
from tests_transfer_forecast_ledger import fixture

def run():
    profile,forecast,heads,roles=fixture()
    ledger=TransferForecastLedger(profile,forecast,heads,roles)
    for old_role in roles[:2]:
        ledger.record_role(old_role,1.7,new_fits=0,reused=12,probe_count=12,fully_cached=True,
            eligible_full_cold_observation=False,partial_reference_observation=False)
    for j in range(1,8):
        ledger.record_head(roles[0]+'/h'+str(j),52.,reused_current_all=False,role_id=roles[0],family='MIX',
            query_deployment='p',content_duration_total=50.,noncontent_seconds=2.,new_Ridge_centers=20,
            fresh_contents=3,eligible_full_head_observation=True)
    restored=TransferForecastLedger.from_state(deepcopy(ledger.state()))
    assert len(restored.completed)==16 and len(restored.fresh_heads)==7
    clock=r.Clock.__new__(r.Clock);clock.ledger=restored;clock.inherited_head_ids=set(restored.completed)
    clock.inherited_role_ids=set(restored.prepared);clock.current_heads=set();clock.current_roles=set()
    clock._lock=threading.RLock();clock._refresh=lambda:None;clock.checkpoint=lambda _:None;clock.guard=lambda:None
    before=deepcopy(restored.state())
    clock.record_role(roles[0],.02,new_fits=0,reused=12,probe_count=12,fully_cached=True,
        eligible_full_cold_observation=False)
    clock.record_head(roles[0]+'/h1',.01,reused_current_all=True,role_id=roles[0],family='MIX',query_deployment='p',
        content_duration_total=.005,noncontent_seconds=.005,fresh_contents=0,eligible_full_head_observation=False)
    assert restored.state()==before
    rejected=False
    try:clock.record_head(roles[0]+'/h1',.02,reused_current_all=True,role_id=roles[0],fresh_contents=0,
        eligible_full_head_observation=False)
    except RuntimeError:rejected=True
    assert rejected
    rejected=False
    try:clock.record_head(roles[0]+'/h2',52.,reused_current_all=False,role_id=roles[0],fresh_contents=3,
        eligible_full_head_observation=True)
    except RuntimeError:rejected=True
    assert rejected
    clock.record_role(roles[5],24.,new_fits=12,reused=0,probe_count=12,fully_cached=False,
        eligible_full_cold_observation=True,partial_reference_observation=False)
    clock.record_head(roles[5]+'/h0',54.,reused_current_all=False,role_id=roles[5],family='MIX',query_deployment='p',
        content_duration_total=52.,noncontent_seconds=2.,new_Ridge_centers=20,fresh_contents=3,
        eligible_full_head_observation=True)
    assert len(restored.completed)==17 and len(restored.prepared)==6 and len(restored.fresh_heads)==8
    assert restored.project(14000.)['hard_seconds']==129600. and restored.project(14000.)['forecast_gate_seconds']==103680.
    assert TransferForecastLedger.from_state(restored.state()).state()==restored.state()
    return dict(passed=True,synthetic_only=True,completed16_retained=True,cold7_retained=True,
        inherited_replay_does_not_overwrite_old_observations=True,new_head_advances_to17=True,
        duplicate_callback_rejected=True,completed_head_retraining_rejected=True,
        original36h_28p8h_policy=True,no_experiment_reads=True,new_fits=0)

if __name__=='__main__':print(run())
