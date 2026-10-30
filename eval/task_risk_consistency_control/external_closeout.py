"""Standard-library-only external observation, never an experiment restart.

Do not write the missing original completion/audit files or change old progress.
Wall-envelope charge is explicitly conservative, not recovered process time.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import math
import os
import time

ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'outputs/task-risk-consistency-control-20261022/run-01'
OUT=RUN/'external-closeout-01'
REPORT=ROOT/'docs/task-risk-consistency-control/TRC1-P0-P2-interrupted-pilot-report-20261022.md'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def write(name,value):
    p=OUT/name;assert not p.exists(),str(p)
    b=json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode('utf-8')+b'\n'
    temporary=p.with_name(p.name+'.tmp')
    with temporary.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.replace(temporary,p)

def main():
    assert RUN.exists() and not OUT.exists(),'Retain prior external observations; never overwrite'
    OUT.mkdir()
    progress=read(RUN/'progress.json');cost=read(RUN/'cost-ledger.json')
    assert progress['stage']=='P0_sources_registered' and cost['fits_started']==0
    assert not any((RUN/name).exists() for name in
        ['completion.json','P0/complete.json','P0/inventory.json','P1/receipts.json'])
    now=time.time();boot=progress['unix']-progress['activity_seconds']
    envelope=math.ceil(max(now-boot,0.))
    events=[json.loads(line) for line in (RUN/'P2/telemetry-samples.jsonl').read_text().splitlines() if line]
    source_seal=read(RUN/'P0/code-seal.json')
    code_checks={p:sha(ROOT/p)==h for p,h in source_seal['files'].items()}
    assert all(code_checks.values()),'Original run code changed after registration'
    cfg=read(RUN/'manifests/contract.json')
    parent=ROOT/'outputs/c-mean-task-alignment-20261020/run-01/manifests/contract.json'
    index=parent.with_name('frozen-asset-index.json')
    assert sha(parent)==cfg['parent_contract_sha256']
    assert sha(index)==read(parent)['asset_index_sha256']
    observations=dict(state='externally_observed_P0_interruption',passed=False,
        supervisor_observation=True,original_process_normal_completion=False,
        process_id=progress['pid'],tool_reported_exit_code=1,
        independently_captured_raw_python_returncode=None,
        exact_stop_time=None,observed_at_UTC=datetime.now(timezone.utc).isoformat(),
        last_progress_seconds=progress['activity_seconds'],last_ledger_seconds=cost['activity_seconds'],
        last_telemetry_seconds=max(v['activity_seconds'] for v in events),
        telemetry_samples=len(events),last_progress=progress['stage'],
        P0_completed=False,P1_started=False,P2_started=False,new_LR_fits=0,
        new_training_views=0,new_H_predictions=0,full_experiment_started=False,
        actual_H_pre_reads_via_runtime=0,target_U_training_numeric_reads_via_runtime=0,
        query_reads_via_runtime=0,
        in_memory_metadata_access_events_not_sealed=True,
        audit_log_reconstructed=False,new_audit_gap_preserved=True,
        causal_diagnosis='unknown; native/external interruption remains a hypothesis',
        forbidden_causal_claims=['confirmed Arrow crash','confirmed OpenMP conflict',
            'CUDA OOM','LR numerical gate failure','scientific negative result'],
        old_results_preserved=True,original_progress_or_ledger_overwritten=False,
        no_dependency_changes=True,no_experiment_restart=True)
    write('observations.json',observations)
    write('read-only-probes.json',dict(experiment_restarted=False,new_fits=0,probes=[
        dict(name='torch-then-pandas-arrow-import',faulthandler_access_violation_message=True,
             subsequently_finished_imports=True,final_tool_exit_code=0,causal_identification=False),
        dict(name='conda-run-launcher',tool_exit_code=1,message='The system cannot execute the specified program.'),
        dict(name='original-import-order-and-one-source-META',tool_exit_code=0,
             command_wall_seconds=4.9104584,rows=144,contents=18,
             path='outputs/context-conditional-channel-20261019/run-01/packages/source/f0/shadowsocks/G0/i0/vless/source-post.parquet',
             columns=['visit_token','protocol','content_id','label_id'],
             verified_original_asset_index_SHA='8408a58726d6039d2fc107bec5780e0d390e1f48531addb366f5c040e2de75a4',
             original_process_audit_backfill=False)]))
    write('budget-accounting.json',dict(pilot_cumulative_cap_seconds=1800,
        verified_original_activity_lower_bound_seconds=max(v['activity_seconds'] for v in events),
        exact_original_activity_unknown=True,
        conservative_start_to_external_closeout_wall_envelope_seconds=envelope,
        conservative_cumulative_charge_seconds=envelope,
        includes_diagnostic_commands_human_analysis_and_waiting=True,
        this_is_not_measured_process_active_time=True,
        budget_reset=False,remaining_under_conservative_charge_seconds=max(1800-envelope,0),
        full_cost_estimate_available=False,full_budget_authorized=False,
        numerical_throughput_measurements=0,formal_experiment_started=False))
    write('preservation.json',dict(original_code_checks=code_checks,
        parent_contract_SHA=sha(parent),parent_asset_index_SHA=sha(index),
        original_run_files={rel(p):sha(p) for p in RUN.rglob('*') if p.is_file() and not p.is_relative_to(OUT)},
        report=dict(path=rel(REPORT),sha256=sha(REPORT)),
        external_closeout_source=dict(path=rel(Path(__file__).resolve()),sha256=sha(Path(__file__))),
        no_historical_audit_gap_backfilled=True))
    write('seal.json',dict(passed=True,observation_only=True,
        files={rel(p):sha(p) for p in OUT.iterdir() if p.is_file()}))
    print(json.dumps(dict(state=observations['state'],report=rel(REPORT),
        wall_envelope_charge_seconds=envelope,engineering_passed=False,
        full_experiment_started=False),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
