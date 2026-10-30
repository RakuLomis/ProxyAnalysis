"""Launch exactly one registered RR2 supervisor hidden, preserving old runs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-01'
DEST=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-launch-01'
CONTRACT='ef9c3d2f14740184da9d60264c8eee5d3428c4ab8a5410c16bcb992259f5c55f'
SNAPSHOT='69bdb0e41002a3703a16f7a3726dfeabe87a0bf5ba271df1f408d9c4862f8bc3'

def main():
    if DEST.exists() or any((OUT/'supervision').iterdir()):raise RuntimeError('Preserve existing launch; no duplicate supervisor')
    raw=(OUT/'recovery-contract.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CONTRACT:raise RuntimeError('Registered recovery contract changed')
    if hashlib.sha256((OUT/'source-snapshot.json').read_bytes()).hexdigest()!=SNAPSHOT:
        raise RuntimeError('Registered source snapshot changed')
    cfg=json.loads(raw)
    active=cfg['prior_seconds']+cfg['prep_allowance_seconds']+time.perf_counter()-cfg['anchor_perf']
    if active>=cfg['cap_seconds']-900:raise RuntimeError('Work reserve already reached')
    DEST.mkdir(parents=True)
    command=[str(Path('D:/Tools/Anaconda/envs/Pytorch312/python.exe')),'-I','-S',
        str(ROOT/'eval/trc1_full_rr2/boot.py'),'--snapshot',str(OUT/'source-snapshot.json'),
        '--sha',SNAPSHOT,'--entry','supervise','--out',str(OUT),'--contract-sha256',CONTRACT]
    with (DEST/'supervisor.stdout.log').open('xb',buffering=0) as stdout, \
         (DEST/'supervisor.stderr.log').open('xb',buffering=0) as stderr:
        child=subprocess.Popen(command,cwd=str(ROOT),stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),close_fds=True)
    result=dict(launched=True,supervisor_pid=child.pid,command=command,registered_contract_sha256=CONTRACT,
        source_snapshot_sha256=SNAPSHOT,cumulative_activity_seconds_at_launch=active,
        cap_seconds=cfg['cap_seconds'],estimate_gate_seconds=cfg['estimate_gate_seconds'],
        hidden=True,no_dependency_model_loss_permission_or_numeric_gate_change=True)
    with (DEST/'launch.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result));return 0

if __name__=='__main__':sys.exit(main())
