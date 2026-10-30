"""Post-exit stdlib observation. Never completes/restarts the scientific worker."""
import time
BOOT=time.perf_counter()
from pathlib import Path
from datetime import datetime,timezone
import json
import hashlib
import math
import os

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-01'
DIR=OUT/'external-report-01'
OLD=ROOT/'outputs/task-risk-consistency-control-20261022/run-01'
REPORT=ROOT/'docs/task-risk-consistency-control/TRC1-ER1-engineering-budget-report-20261022.md'

def rel(p):return p.relative_to(ROOT).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(name,value):
    p=DIR/name;assert not p.exists(),'Retain existing independent observation'
    data=json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()+b'\n'
    tmp=p.with_name(p.name+'.tmp')
    with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)

def main():
    assert not DIR.exists(),'Do not overwrite external closeout'
    final=read(OUT/'supervision/finalization.json');budget=read(OUT/'supervision/budget-accounting.json')
    assert final['raw_returncode']==0xC0000005 and not final['timed_out'] and not final['termination_actions']
    assert final['counts']['reported_fits_started']==final['counts']['reported_fits_accepted']==0
    assert not (OUT/'completion.json').exists(),'Do not replace worker completion'
    seals={}
    for root in [OLD,OUT]:
        value=read(root/'P0/code-seal.json')
        flags={name:sha(ROOT/name)==h for name,h in value['files'].items()}
        assert all(flags.values()),'An interrupted execution code snapshot changed'
        seals[rel(root)]=flags
    same={name:(ROOT/'eval/task_risk_consistency_control'/name).read_bytes()==
          (ROOT/'eval/task_risk_consistency_control_er1'/name).read_bytes() for name in
          ['engineering.py','fold_materials.py','frozen.py','inventory.py','objectives.py','student.py','cuda_probe.py']}
    assert all(same.values()),'Frozen scientific implementation changed'
    proofs=read(OUT/'supervision/journal-and-log-seal.json')
    verified={p['path']:p['hash_complete'] and sha(ROOT/p['path'])==p['sha256'] and
        (ROOT/p['path']).stat().st_size==p['bytes'] for p in proofs['files']}
    assert all(verified.values()),'Captured exit evidence changed'
    events=[json.loads(s) for s in (OUT/'audits/execution-boundaries.jsonl').read_text().splitlines() if s]
    assert [r['event_seq'] for r in events]==list(range(1,len(events)+1))
    attempts=[v for v in events if v['event']=='parquet_started']
    assert len(attempts)==1 and attempts[0]['columns']==['visit_token','protocol','content_id','label_id']
    assert not any(v['event'] in ['parquet_completed','fit_started','fit_completed'] for v in events)
    fake=read(OUT/'supervision/selftest/finalization.json')
    assert fake['passed'] and fake['raw_returncode']==7 and not fake['worker_finally_marker_present']
    for key in ['stdout','stderr']:assert sha(ROOT/fake[key]['path'])==fake[key]['sha256']
    DIR.mkdir()
    write('verification.json',dict(passed=True,verification_scope='evidence preservation, not scientific pilot acceptance',
        worker_passed=False,worker_restarted=False,full_experiment_started=False,
        code_seals_unchanged=seals,frozen_modules_byte_identical=same,
        captured_evidence_unchanged=verified,journal_records=len(events),last_event=events[-1],
        native_import_failure_location='pyarrow.dataset.py:24 importing pyarrow._dataset',
        exact_DLL_or_dependency_cause_identified=False,old_run01_root_cause_rewritten=False,
        original_worker_completion_created=False,unfinished_read_marked_complete=False,
        old_audit_gaps_preserved=True,original_worker_audit_backfilled=False,
        raw_worker_returncode=final['raw_returncode'],H_or_U_numeric_reads_added=0,new_fits=0,
        report=dict(path=rel(REPORT),sha256=sha(REPORT)),
        observer=dict(path=rel(Path(__file__).resolve()),sha256=sha(Path(__file__))),
        observed_UTC=datetime.now(timezone.utc).isoformat()))
    increment=time.perf_counter()-BOOT
    charge=math.ceil(budget['cumulative_activity_seconds']+increment+2.)
    write('budget-accounting.json',dict(pilot_cumulative_cap_seconds=1800,
        previous_supervisor_cumulative_seconds=budget['cumulative_activity_seconds'],
        external_report_observer_seconds=increment,final_readback_reserve_seconds=2.,
        conservative_cumulative_charge_seconds=charge,remaining_seconds=1800-charge,
        original_counter_not_overwritten=True,budget_reset=False,
        original_charge_contains_conservative_envelopes=True,full_budget_pending_valid_timing=True,
        full_cost_estimate_available=False,full_experiment_started=False))
    write('seal.json',dict(passed=True,external_observation_only=True,
        files={rel(p):sha(p) for p in DIR.iterdir() if p.is_file()}))
    print(json.dumps(dict(report=rel(REPORT),state='interfaces_verified_P0_native_import_stopped',
        evidence_verified=True,scientific_pilot_passed=False,cumulative_charge=charge,
        new_fits=0,full_experiment_started=False),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
