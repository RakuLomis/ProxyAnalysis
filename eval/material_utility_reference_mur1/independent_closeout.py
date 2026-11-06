"""Read-only, stdlib pilot receipt audit. No model decoder or evaluation I/O."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/material-utility-reference-mur1/run-01'
OLD='993f0e37e32836044ba9b88649275a6c23ccc76b82118550f1866bd373ac48aa'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def require(v,m):
    if not bool(v):raise RuntimeError('MUR1 independent closeout: '+m)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def run():
    t=time.perf_counter();checks={};digests={}
    receipt=read(OUT/'P0-P2-complete.json');require(receipt['passed'] and receipt['full_authorized'] is False,'pilot complete only')
    def verify(r):
        for k,h in r['files'].items():
            p=ROOT/k;require(p.is_relative_to(ROOT) and '..' not in p.parts,'confined sealed path')
            if k not in digests:digests[k]=sha(p)
            require(digests[k]==h,'sealed hash mismatch '+k)
    verify(receipt)
    reg=read(OUT/'P2-endpoint-registry.json')['endpoints'];require(len(reg)==204 and len({(e['scope_id'],e['arm']) for e in reg})==204,'204 endpoints')
    require(sum(e.get('exact_historical_alias',False) for e in reg)==72,'72 old aliases')
    owned=[e for e in reg if not e.get('exact_historical_alias',False)];require(len(owned)==132,'132 accepted new scientific endpoints')
    inventory=read(OUT/'inventory.json');ids=inventory['pilot_source_ids']+inventory['pilot_role_ids'];require(len(ids)==24,'24 scopes')
    for sid in ids:verify(read(OUT/'scopes'/sid/'complete.json'))
    for e in reg:
        a=e['risk_audit'];require(a['accepted'] and a['max_gradient']<=1e-5 and a['objective_replay_error']<1e-10 and a['gradient_replay_error']<1e-10,'unchanged numerical acceptance')
        require(sha(ROOT/e['path'])==e['sha256'] and sha(ROOT/e['metadata_path'])==e['metadata_sha256'],'parameter metadata exact source')
    require(sha(ROOT/'outputs/risk-formulation-decomposition-rfd1/run-01/full/complete.json')==OLD,'old RFD1 final unchanged')
    acc=read(OUT/'P0-P2-acceptance.json');require(acc['passed'],'acceptance true')
    for k,v in acc.items():
        if k.endswith('_reads'):require(v==0,'forbidden/evaluation read count '+k)
    summary=read(OUT/'P0-P2-summary.json');require(summary['passed'] and not summary['full_started'],'no full execution')
    require(summary['activity_seconds']<3600,'pilot activity budget')
    # This session's log is bound directly by the receipt; prior attempts remain archived.
    logkeys=[k for k in receipt['files'] if '/logs/' in k and k.endswith('.jsonl')]
    require(len(logkeys)==1,'one closeout session log')
    log=ROOT/logkeys[0];session=log.stem
    require(not (OUT/'stops'/('report-'+session+'.json')).exists(),'no report/archive failure')
    for line in log.read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        if row.get('numerical'):require(row.get('data_scope')=='legal-training','only legal training numerical observation')
    report=ROOT/'docs/material-utility-reference-mur1/P0-P2-engineering-cuda-timing-report.md'
    require(report.read_bytes()==(OUT/'attempts'/session/'report.md').read_bytes(),'report archive exact')
    syn=read(OUT/'synthetic'/('acceptance-'+session+'.json'));require(all(v['passed'] for v in syn.values()),'synthetic gates')
    for code in [0,7]:
        launch=read(OUT/'synthetic'/('launcher-'+str(code))/'exit.json')
        require(launch['child_exit_code']==code and launch['error'] is None and not launch['child_still_running'],'launcher exit replay')
    return dict(passed=True,experiment='MUR1-P0-P2',verified_files=len(digests),logical_endpoints=204,new_scientific_endpoints=132,old_aliases=72,pilot_scopes=24,no_tensor_decoding=True,no_training=True,no_inference=True,no_scoring=True,actual_H_reads=0,actual_query_reads=0,old_RFD1_complete_unchanged=True,full_authorized=False,original_coordinate_gradient_max=max(e['risk_audit']['max_gradient'] for e in reg),seconds=time.perf_counter()-t,pilot_complete_sha256=sha(OUT/'P0-P2-complete.json'),session=session,active_seconds_at_independent_closeout=time.time()-read(OUT/'budget/start.json')['started_unix'])

if __name__=='__main__':
    result=run();p=OUT/'independent-closeout.json'
    require(not p.exists(),'independent receipt immutable')
    p.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
