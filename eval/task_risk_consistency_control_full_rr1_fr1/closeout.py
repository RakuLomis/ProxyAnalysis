"""FR1 report sealing and fresh-process byte-only independent verification."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import runtime as r

def main():
    r.guard(True)
    if len(sys.argv)>1 and sys.argv[1]=='verify':
        seal_path=r.OUT/'seal.json';expected=sys.argv[2]
        r.require(r.rawhash(seal_path,lambda:r.guard(True))==expected,'FR1 final seal changed')
        seal=json.loads(seal_path.read_text(encoding='utf-8-sig'))
        for name,h in seal['files'].items():
            r.require(r.rawhash(r.ROOT/name,lambda:r.guard(True))==h,'FR1 artifact SHA changed: '+name)
        r.write('independent-readback/verification.json',dict(passed=True,files=len(seal['files']),
            native_runtime_imported=False,numeric_payload_deserialized=False,scientific_full_coverage_passed=False,
            original_run_remains_stopped=True,**r.clock()))
        return 0
    summary=json.loads((r.OUT/'supervision/stage-finalization.json').read_text(encoding='utf-8-sig'))
    worker=json.loads((r.OUT/'worker-completion.json').read_text(encoding='utf-8-sig'))
    report=r.ROOT/'docs/task-risk-consistency-control/TRC1-full-RR1-FR1-repair-report-20261022.md'
    r.require(report.exists(),'FR1 detailed report missing')
    r.write('report-reference.json',dict(path=r.rel(report),sha256=r.rawhash(report,lambda:r.guard(True))))
    charge=math.ceil(5123+r.elapsed()+20)
    r.require(charge<=6323,'FR1 cumulative allocated budget exhausted')
    r.write('budget-accounting.json',dict(prior_conservative_charge_seconds=5123,
        conservative_cumulative_charge_seconds=charge,additional_activity_charge_seconds=charge-5123,
        local_activity_seconds_before_closeout=r.elapsed(),tail_allowance_seconds=20,
        local_cap_seconds=1200,full_cap_seconds=46800,estimate_gate_seconds=37440,
        remaining_full_seconds=46800-charge,budget_reset=False,training_calls=0,full_restart=False))
    r.write('completion.json',dict(passed=summary['passed'] and worker['passed'],repair_validation_passed=summary['passed'] and worker['passed'],
        original_run_state='stopped',scientific_full_coverage_passed=False,closeout_integrity_passed=worker.get('results',{}).get('R4',{}).get('passed',False),
        native_runtime_imported=False,numeric_payload_deserialized=False,training_calls=0,
        full_experiment_started=False,old_stops_preserved=True,report=r.rel(report),**r.clock()))
    files={r.rel(p):r.rawhash(p,lambda:r.guard(True)) for p in r.OUT.rglob('*') if p.is_file()}
    files[r.rel(report)]=r.rawhash(report,lambda:r.guard(True))
    seal=r.write('seal.json',dict(version='FR1-final-seal-v1',files=files,scientific_full_coverage_passed=False))
    from supervise import child_command
    bundle_sha=summary['bundle_sha256'];directory=r.OUT/'independent-readback';directory.mkdir(exist_ok=True)
    with (directory/'stdout.log').open('xb') as out,(directory/'stderr.log').open('xb') as err:
        child=subprocess.Popen(child_command('closeout',bundle_sha,['verify',seal['sha256']]),cwd=r.ROOT,
            stdin=subprocess.DEVNULL,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:rc=child.wait(timeout=max(.1,min(15,1195-r.elapsed())))
        except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=3);rc=2
    r.require(5123+r.elapsed()<=charge,'FR1 tail allowance insufficient; explicit new accounting needed')
    result=dict(passed=rc==0,raw_returncode=rc,source_snapshot_sha256=bundle_sha,root_seal_sha256=seal['sha256'],
        logs_closed=True,charged_seconds=charge,observed_cumulative_seconds=5123+r.elapsed(),
        no_original_stop_reclassification=True,scientific_full_coverage_passed=False,**r.clock())
    r.write('independent-readback/finalization.json',result)
    r.write('independent-readback/seal.json',dict(files={r.rel(p):r.rawhash(p,lambda:r.guard(True))
        for p in directory.iterdir() if p.is_file()},parent_finality=True))
    print(json.dumps(result),flush=True)
    return 0 if result['passed'] else 2

if __name__=='__main__':sys.exit(main())
