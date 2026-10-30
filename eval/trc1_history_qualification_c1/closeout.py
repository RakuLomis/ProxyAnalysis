"""Seal finite continuation and preserve the first exact-authority rejection."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
BASE=ROOT/'outputs/task-risk-consistency-control-20261023'
OLD=BASE/'history-qualification-01'
OUT=BASE/'history-qualification-c1-01'
ANCHOR=311842.0729742
ALLOWANCE=10
INHERITED=7609
FULL_CAP=46800

def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def elapsed():return ALLOWANCE+time.perf_counter()-ANCHOR
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,value):
    require(Path(p).is_relative_to(OUT),'Closeout write ownership')
    Path(p).parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
    with Path(p).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())

def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['seal','finish']);a=parser.parse_args()
    require(elapsed()<1200 and INHERITED+elapsed()<FULL_CAP,'Finite closeout budget')
    require(not any(n in sys.modules for n in ('numpy','pandas','pyarrow','torch')),'Native runtime')
    if a.phase=='seal':
        require(load(OLD/'completion.json')['passed'] is False,'Prior rejected attempt lost')
        require(load(OUT/'completion.json')['passed'] is True,'No successful metadata completion')
        require(sha(OLD/'source-snapshot.json')=='263ce410448b35fb52e14cd66328969278fdbbca783cdd3295786ce811370080',
                'First source snapshot changed')
        require(sha(OUT/'source-snapshot.json')=='7f2d3991a0fd1a9348f2058b95e0d4c4c1dd67671474043e41dbf7fa6945ec21',
                'Continuation source snapshot changed')
        original=load(OLD/'source-snapshot.json')['modules']
        for key,row in original.items():require(sha(row['path'])==row['sha256'],'Original handed-off source changed: '+key)
        adapter=load(OUT/'adapter-source.json')
        require(sha(adapter['path'])==adapter['sha256'],'Continuation adapter changed')
        save(OUT/'closeout-source.json',dict(path=str(Path(__file__)),sha256=sha(__file__),
            source=Path(__file__).read_text(encoding='utf-8'),no_further_edits=True))
        save(OUT/'source-preservation.json',dict(passed=True,original_modules=len(original),
            first_attempt_source_and_stop_unchanged=True,adapter_unchanged=True))
        files={}
        for parent in (OLD,OUT):
            for p in sorted(parent.rglob('*')):
                if p.is_file() and p.name!='seal.json' and not p.is_relative_to(OUT/'independent'):
                    files[p.relative_to(ROOT).as_posix()]=sha(p)
        save(OUT/'seal.json',dict(files=files,worker_passed=True,first_attempt_stop_preserved=True,
             full_experiment_restarted=False,scientific_coverage_complete=False))
        print(json.dumps(dict(passed=True,seal_sha256=sha(OUT/'seal.json'),files=len(files))))
    else:
        verification=load(OUT/'independent/verification.json')
        require(verification['passed'] is True and verification['worker_passed'] is True,'Independent readback did not pass')
        charge=math.ceil(elapsed()+60)
        budget=dict(inherited_activity_seconds=INHERITED,local_activity_seconds=elapsed(),
            tail_allowance_seconds=60,conservative_cumulative_charge_seconds=INHERITED+charge,
            remaining_full_seconds=FULL_CAP-INHERITED-charge,full_cap_seconds=FULL_CAP,
            estimate_gate_seconds=37440,local_cap_seconds=1200,local_work_cap_seconds=900,
            budget_reset=False,training_calls=0,model_or_kernel_loaded=0,full_restart=False)
        save(OUT/'final-budget-accounting.json',budget)
        paths=[OUT/'independent/verification.json',OUT/'independent/budget-accounting.json',
               OUT/'final-budget-accounting.json',OUT/'seal.json']
        report=ROOT/'docs/task-risk-consistency-control/TRC1-history-qualification-closeout-20261023.md'
        require(report.is_file(),'Detailed report missing before final seal')
        paths.append(report)
        save(OUT/'final-seal.json',dict(files={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
             completion='historical-integrity-and-metadata-qualified-numeric-replay-pending',
             old_stop_and_audit_gaps_preserved=True,full_restart=False))
        # A separate direct final-byte comparison; no claim that a second fresh process ran here.
        seal=load(OUT/'final-seal.json')
        require(all(sha(ROOT/p)==s for p,s in seal['files'].items()),'Final exact-file readback')
        print(json.dumps(dict(passed=True,budget=budget,final_seal_sha256=sha(OUT/'final-seal.json'))))
    return 0

if __name__=='__main__':sys.exit(main())
