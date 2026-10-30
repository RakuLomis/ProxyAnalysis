"""C1 budget-stop closeout only; never executes the path probe or any training."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-c1-01'
REPORT=ROOT/'docs/task-risk-consistency-control/TRC1-FR1-C1-finite-continuation-report-20261022.md'
def elapsed():return 10+time.perf_counter()-298457.9470492
def guard():
    if elapsed()>=1200:raise RuntimeError('C1 local closeout cap exhausted')
    if any(n in sys.modules for n in ['numpy','pandas','pyarrow','torch']):raise RuntimeError('Scientific library imported')
def h(path):
    result=hashlib.sha256()
    with path.open('rb') as f:
        while True:
            guard();data=f.read(1048576)
            if not data:break
            result.update(data)
    return result.hexdigest()
def rel(path):return path.relative_to(ROOT).as_posix()
def save(name,obj):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    with p.open('xb') as f:f.write(raw);f.flush()
    return hashlib.sha256(raw).hexdigest()
def main():
    guard()
    if len(sys.argv)>1 and sys.argv[1]=='verify':
        assert h(OUT/'seal.json')==sys.argv[2]
        seal=json.loads((OUT/'seal.json').read_text(encoding='utf-8-sig'))
        for name,digest in seal['files'].items():
            p=ROOT/name
            assert p==REPORT or p.is_relative_to(OUT)
            assert h(p)==digest,name
        save('independent-readback/verification.json',dict(passed=True,files=len(seal['files']),
            probe_executed=False,scientific_complete=False,original_stops_preserved=True,
            local_activity_seconds=elapsed(),cumulative_activity_seconds=5930+elapsed()))
        return 0
    completion=json.loads((OUT/'C0/completion.json').read_text(encoding='utf-8-sig'))
    parent=json.loads((OUT/'parent-finalization.json').read_text(encoding='utf-8-sig'))
    assert completion['passed'] is False and completion['raw_probe_exit'] is None
    assert parent['raw_returncode']==2 and parent['logs_closed'] and parent['source_unchanged']
    assert REPORT.exists()
    save('report-reference.json',dict(path=rel(REPORT),sha256=h(REPORT)))
    charge=math.ceil(5930+elapsed()+30)
    assert charge<=7130
    save('budget-accounting.json',dict(prior_conservative_charge_seconds=5930,
        conservative_cumulative_charge_seconds=charge,additional_activity_charge_seconds=charge-5930,
        local_activity_seconds_before_closeout=elapsed(),tail_allowance_seconds=30,
        local_cap_seconds=1200,work_cap_seconds=900,closeout_reserve_seconds=300,
        full_cap_seconds=46800,estimate_gate_seconds=37440,remaining_full_seconds=46800-charge,
        budget_reset=False,probe_started=False,training_calls=0,full_restart=False))
    save('completion.json',dict(passed=False,state='stop_C0_preparation_stage_budget',
        original_raw_returncode=2,current_path_capability_verified=False,
        inherited_R0_R1_precheck_only=True,C1_to_C5_not_executed=True,
        model_loads=0,kernel_loads=0,training_calls=0,full_restart=False,
        old_stops_preserved=True,scientific_full_coverage_passed=False))
    files={rel(p):h(p) for p in OUT.rglob('*') if p.is_file()}
    files[rel(REPORT)]=h(REPORT)
    digest=save('seal.json',dict(version='FR1-C1-stop-seal-v1',files=files,
        repair_passed=False,scientific_full_coverage_passed=False))
    snapshot=OUT/'closeout-snapshot.json';snapshot_sha=h(snapshot)
    boot='import json,pathlib,hashlib,sys;raw=pathlib.Path(sys.argv[1]).read_bytes();assert hashlib.sha256(raw).hexdigest()==sys.argv[2];s=json.loads(raw);b=s["source"].encode();assert hashlib.sha256(b).hexdigest()==s["sha256"];ns={"__file__":s["path"],"__name__":"fr1_c1_closeout_frozen"};exec(compile(b,s["path"],"exec"),ns);sys.argv=[s["path"],"verify",sys.argv[3]];sys.exit(ns["main"]())'
    d=OUT/'independent-readback';d.mkdir()
    with (d/'stdout.log').open('xb') as so,(d/'stderr.log').open('xb') as se:
        child=subprocess.Popen([sys.executable,'-B','-c',boot,str(snapshot),snapshot_sha,digest],
            cwd=ROOT,stdin=subprocess.DEVNULL,stdout=so,stderr=se,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:rc=child.wait(timeout=min(20,max(.1,1195-elapsed())))
        except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=3);rc=2
    assert 5930+elapsed()<charge,'Declared tail allowance insufficient'
    result=dict(passed=rc==0,raw_returncode=rc,logs_closed=True,root_seal_sha256=digest,
        repair_validation_passed=False,probe_executed=False,original_stops_preserved=True,
        observed_local_seconds=elapsed(),charged_cumulative_seconds=charge,
        full_restart=False,scientific_full_coverage_passed=False)
    save('independent-readback/finalization.json',result)
    save('independent-readback/seal.json',dict(files={rel(p):h(p) for p in d.iterdir() if p.is_file()}))
    print(json.dumps(result),flush=True)
    return 0 if result['passed'] else 2
if __name__=='__main__':sys.exit(main())
