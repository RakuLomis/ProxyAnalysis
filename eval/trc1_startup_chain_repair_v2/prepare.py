"""Freeze complete startup-repair source closure after explicit editor handoff."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
CODE=ROOT/'eval/trc1_startup_chain_repair_v2'
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02'
NAMES=['contracts','boot','probe_adapter','workflow','prepare','synthetic_child','readback']

def sha(raw):return hashlib.sha256(raw).hexdigest()
def validate_handoff(receipts,records):
    if set(receipts)!=set(records):raise RuntimeError('Source closure differs from handoff receipt set')
    for name,record in records.items():
        if receipts[name].get('sha256')!=record['sha256'] or receipts[name].get('no_further_edits') is not True:
            raise RuntimeError('Missing or stale editor handoff: '+name)

def main():
    records={}
    for name in NAMES:
        path=CODE/(name+'.py');before=path.stat();raw=path.read_bytes();after=path.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise RuntimeError('Source changed during freeze')
        ast.parse(raw,filename=str(path));records[name]=dict(path=str(path),source=raw.decode('utf-8'),sha256=sha(raw))
    path=ROOT/'eval/task_risk_consistency_control_full_rr1_fr1_c1/path_probe.py';raw=path.read_bytes()
    if sha(raw)!='cfbef09b3a5fbaacc0881e523ed4a4abdaace9d8952287dbf0e1f678d61ea6ea':raise RuntimeError('Original probe changed')
    records['legacy_probe']=dict(path=str(path),source=raw.decode('utf-8'),sha256=sha(raw))
    receipts=json.loads((OUT/'handoff.json').read_text(encoding='utf-8-sig'))['modules']
    validate_handoff(receipts,records)
    # Negative checks use in-memory copies, never mutate real sources/snapshot.
    for label,copy in [('missing',dict(list(receipts.items())[1:])),('stale',dict(receipts,contracts=dict(sha256='0'*64,no_further_edits=True)))]:
        try:validate_handoff(copy,records)
        except RuntimeError:pass
        else:raise RuntimeError('Handoff negative test accepted: '+label)
    if any(sha(Path(v['path']).read_bytes())!=v['sha256'] for v in records.values()):raise RuntimeError('Source changed after editor handoff')
    value=dict(version='startup-repair-frozen-closure-v1',modules=records,handoff_receipts_verified=True,
        handoff_sha256=sha((OUT/'handoff.json').read_bytes()),negative_missing_stale_rejected=True,
        preparation_time_charged=True,full_experiment_entry_absent=True)
    data=(json.dumps(value,ensure_ascii=True,sort_keys=True)+'\n').encode('utf-8')
    snapshot=OUT/'source-snapshot.json'
    with snapshot.open('xb') as f:f.write(data)
    if any(sha(Path(v['path']).read_bytes())!=v['sha256'] for v in records.values()):raise RuntimeError('Source changed immediately after freeze')
    expected=sha(data);namespace={'__file__':records['boot']['path']}
    exec(compile(records['boot']['source'],records['boot']['path'],'exec'),namespace)
    return namespace['execute'](str(snapshot),expected,'workflow',['run','--snapshot',str(snapshot),'--sha',expected])

if __name__=='__main__':sys.exit(main())

