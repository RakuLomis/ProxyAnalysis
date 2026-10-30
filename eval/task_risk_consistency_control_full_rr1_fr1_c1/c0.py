"""FR1-C1 fixed-control bootstrap and one bounded frozen path probe (stdlib)."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-c1-01'
OLD=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-01'
REG=json.loads((OUT/'registration.json').read_text(encoding='utf-8-sig'))
BOOT=REG['anchor_perf']; PRIOR=5930

def elapsed():return 10+time.perf_counter()-BOOT
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def guard():
    require(elapsed()<120,'C0 finite120-second allocation exhausted')
    require(not any(n in sys.modules for n in ['numpy','pandas','pyarrow','torch']),'Scientific runtime forbidden')
def digest(data):return hashlib.sha256(data).hexdigest()
def write(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    return digest(data)
def pinned(path,sha):
    guard();data=path.read_bytes();require(digest(data)==sha,'Fixed bootstrap SHA mismatch: '+str(path))
    return json.loads(data.decode('utf-8-sig'))

def main():
    error=None;result={};rc=None
    try:
        guard()
        seal=pinned(OLD/'seal.json','8f70429508993c264a5c8e55a508f159ae904be2d77ba089887408a5c584c54d')
        def old(name):
            path=OLD/name;key=path.relative_to(ROOT).as_posix()
            require(key in seal['files'],'Fixed control absent from prior FR1 seal')
            return pinned(path,seal['files'][key])
        budget=old('budget-accounting.json');oldR0=old('R0/authority-summary.json');oldR1=old('R1/result.json')
        require(budget['conservative_cumulative_charge_seconds']==5930 and budget['full_cap_seconds']==46800
            and budget['estimate_gate_seconds']==37440,'Latest budget contract differs')
        original=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
        cfg=pinned(original/'recovery-contract.json','bb03c52bb9e499f3f8947efaf58d084e8d7891eba369d718970e0b5bbb72e368')
        for name,sha in cfg['code_sha256'].items():guard();require(digest((ROOT/name).read_bytes())==sha,'Original source changed')
        R1pins={'control_io.py':'3064414ea11cd0c9353c9be64b5494d613b32d2a1137b6ca1e795fed98ab86ea',
            'test_control_io.py':'6f57d8b7e6324b1f21c35b2a3894912ec7310d1937e9fee67d904c09a29fc2ce'}
        for name,sha in R1pins.items():
            guard();require(digest((ROOT/'eval/task_risk_consistency_control_full_rr1_fr1'/name).read_bytes())==sha,'R1 source incompatible')
        result['inheritance']=dict(passed=True,inherited_seconds=5930,original_source_checks=21,
            old_R0_referenced=True,fresh_current_registration=True,old_R1_reused_not_executed=True,
            old_R1_test_groups=len(oldR1['tests']),new_integration_still_required=True)
        write('C0/inheritance.json',result['inheritance'])
        probe=ROOT/'eval/task_risk_consistency_control_full_rr1_fr1_c1/path_probe.py'
        raw=probe.read_bytes();ast.parse(raw,filename=str(probe));sha=digest(raw)
        handoff=OUT/'handoff/path-probe-editor.json'
        receipt=json.loads(handoff.read_text(encoding='utf-8-sig'))
        require(receipt['sha256']==sha and receipt['no_further_edits'] is True,'Probe editor handoff not final')
        snapshot=dict(version='FR1-C1-probe-snapshot-v1',path=str(probe),sha256=sha,source=raw.decode('utf-8'),
            handoff_sha256=digest(handoff.read_bytes()),source_set=[str(probe)])
        snapsha=write('C0/probe-snapshot.json',snapshot)
        require(digest(probe.read_bytes())==sha,'Probe changed after freeze')
        bootstrap='import json,hashlib,pathlib,sys; p=pathlib.Path(sys.argv[1]); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()==sys.argv[2]; s=json.loads(b); raw=s["source"].encode(); assert hashlib.sha256(raw).hexdigest()==s["sha256"]; ns={"__file__":s["path"],"__name__":"fr1_c1_frozen_probe"}; exec(compile(raw,s["path"],"exec"),ns); value=ns["run_probe"](pathlib.Path(sys.argv[3]),pathlib.Path(sys.argv[4]),lambda:None); print(json.dumps(value,ensure_ascii=True),flush=True); sys.exit(0 if value.get("passed") else 2)'
        with (OUT/'C0/probe.stdout.log').open('xb') as stdout,(OUT/'C0/probe.stderr.log').open('xb') as stderr:
            child=subprocess.Popen([sys.executable,'-B','-c',bootstrap,str(OUT/'C0/probe-snapshot.json'),snapsha,
                str(ROOT),str(OUT/'C0/probe')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:rc=child.wait(timeout=max(.01,120-elapsed()-5))
            except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=3);raise RuntimeError('C0 probe finite deadline')
        require(digest(probe.read_bytes())==sha,'Probe source changed during execution')
        lines=(OUT/'C0/probe.stdout.log').read_text(encoding='utf-8-sig').splitlines()
        result['probe']=json.loads(lines[-1]) if lines else {}
        write('C0/probe-result.json',result['probe'])
        require(rc==0 and result['probe'].get('passed') is True,'C0 required path capability not verified')
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write('C0/stop.json',error)
    value=dict(passed=error is None,error=error,results=result,raw_probe_exit=rc,
        local_activity_seconds=elapsed(),cumulative_activity_seconds=5930+elapsed(),
        local_cap_seconds=1200,local_work_cap_seconds=900,closeout_reserve_seconds=300,
        full_cap_seconds=46800,estimate_gate_seconds=37440,training_calls=0,tensor_loads=0,
        complete_experiment_restarted=False,old_stops_preserved=True)
    write('C0/completion.json',value);print(json.dumps(value,ensure_ascii=True),flush=True)
    return 0 if value['passed'] else 2

if __name__=='__main__':sys.exit(main())
