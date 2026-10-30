"""MGD1 bounded runtime; historical assets are immutable inputs."""
from pathlib import Path
import contextlib
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
import uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/material-gap-diagnosis-20261024/run-01'
DOC=ROOT/'docs/material-gap-diagnosis'
PLAN=ROOT/'plan/MGD1-training-material-gap-diagnosis-implementation-plan-20261024.md'
GBD=ROOT/'outputs/geometry-bias-direction-20261024/run-01'
MPD=ROOT/'outputs/multimodal-distribution-preservation-20261024/run-01'
PTP=ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
CMA1=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
CMAFULL=ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
REPCOLS=[f'x{i:03d}' for i in range(167)]
ARMS=['PP','RR','RP','PR','Pavg','RPavg','RG','G-FULL-LR','S','L-P']
NEW_ARMS=['RP','PR','Pavg','RPavg','RG']
CONTRAST_FAMILIES={'mechanism':[
    dict(name='mean-on-P',terms={'RP':1,'PP':-1}),
    dict(name='mean-on-R',terms={'RR':1,'PR':-1}),
    dict(name='same-R-mean-residual',terms={'RP':1,'RR':-1}),
    dict(name='mean-residual-interaction',terms={'RR':1,'PR':-1,'RP':-1,'PP':1}),
    dict(name='parent-average-P',terms={'Pavg':1,'PP':-1}),
    dict(name='parent-average-R-mean',terms={'RPavg':1,'RP':-1}),
    dict(name='same-mean-pair-vs-group',terms={'RP':1,'RG':-1})]}
READS=[]
_CHECKED={}
_CFG=None
_PARENT=None
_CLOCK=None
_MODE='pilot'
_LOCK=threading.RLock()

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def scalar(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x,Path): return str(x)
    if torch.is_tensor(x): return x.detach().cpu().tolist()
    raise TypeError(type(x).__name__)
def sha(p):
    p=Path(p)
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'MGD1 PCAP reads prohibited')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def checked(p,digest,purpose=''):
    p=Path(p); s=p.stat(); signature=(s.st_size,s.st_mtime_ns,digest)
    if _CHECKED.get(str(p))!=signature:
        require(sha(p)==digest,'MGD1 hash mismatch '+purpose+': '+rel(p))
        _CHECKED[str(p)]=signature
    return p
def writable(p):
    p=Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'MGD1 write outside new roots')
    p.parent.mkdir(parents=True,exist_ok=True)
    return p
def replace(src,dst):
    for k in range(7):
        try: os.replace(src,dst); return
        except PermissionError:
            if k==6: raise
            time.sleep(.02*2**k)
def write(p,obj):
    p=writable(p); tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    with _LOCK:
        with tmp.open('w',encoding='utf-8',newline='\n') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        replace(tmp,p)
def textfile(p,text):
    p=writable(p); tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(text,encoding='utf-8'); replace(tmp,p)
def save(d,p):
    p=writable(p); tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    d.to_parquet(tmp,index=False); replace(tmp,p)
def put(p,value,**fields):
    p=writable(p); require(not p.exists(),'MGD1 accepted tensors immutable: '+rel(p))
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp'); torch.save(value,tmp); replace(tmp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**fields))
def audit_read(p,purpose,**fields):
    key=rel(p)
    require('H-pre' not in key and 'target-U' not in key,'Forbidden MGD1 read')
    READS.append(dict(path=key,purpose=purpose,**fields))
def contract():
    global _CFG
    p=OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'MGD1 contract')
    if _CFG is None: _CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'MGD1 plan')
    return _CFG
def parent_contract():
    global _PARENT
    p=PTP/'manifests/contract.json'
    checked(p,read(PTP/'manifests/seal.json')['sha256'],'PTP1 contract')
    if _PARENT is None: _PARENT=read(p)
    return _PARENT
def old_file(p,purpose='historical input'):
    p=Path(p); key=rel(p); fixed=contract()['fixed']
    require(key in fixed,'MGD1 unregistered historical input: '+key)
    return checked(p,fixed[key],purpose)
def parent_marker(p):
    p=old_file(p,'parent completion'); m=read(p)
    require(m.get('passed') is True,'Unaccepted parent completion')
    for k,v in m.get('files',{}).items():
        digest=v['sha256'] if isinstance(v,dict) else v
        require(contract()['fixed'].get(k)==digest,'Parent inventory conflict')
    audit_read(p,'parent-completion-metadata')
    return m
def parent_artifact(p):
    p=old_file(p,'parent tensor'); meta=read(old_file(p.with_suffix('.json'),'parent tensor metadata'))
    require(meta['sha256']==contract()['fixed'][rel(p)],'Parent tensor metadata hash')
    audit_read(p,'parent-authorized-tensor',sha256=meta['sha256'])
    return torch.load(p,map_location=device(),weights_only=True)
def artifact(p):
    p=Path(p)
    if not p.resolve().is_relative_to(OUT): return parent_artifact(p)
    meta=read(p.with_suffix('.json')); checked(p,meta['sha256'],'MGD1 tensor')
    return torch.load(p,map_location=device(),weights_only=True)
def configure():
    require(torch.cuda.is_available(),'MGD1 requires CUDA; no CPU fallback')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):
    if torch.is_tensor(x): return x.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d):
    y=d.label_id.map(dict(zip(LABELS,range(6))))
    require(not y.isna().any(),'Unknown business label')
    return y.to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def sealed(marker,expected=None,field=None):
    p=Path(marker); require(p.exists(),'Missing producer barrier: '+rel(p)); m=read(p)
    require(m.get('passed') is True,'Unaccepted producer barrier')
    for k,v in m.get('files',{}).items(): checked(ROOT/k,v,'MGD1 sealed file')
    if expected is not None:
        actual=m.get(field) if field else m.get('endpoints',m.get('rows'))
        require(actual==expected,'Barrier count mismatch '+str(field))
    return m
def seal(marker,files,**fields):
    require(not Path(marker).exists(),'MGD1 completed scope immutable')
    write(marker,dict(passed=True,files={rel(p):sha(p) for p in files},**fields))
def activity():
    p=OUT/'cost-ledger.json'; old=read(p)['activity_seconds'] if p.exists() else 0.
    return old+(time.perf_counter()-_CLOCK if _CLOCK is not None else 0.)
def pilot_activity():
    p=OUT/'cost-ledger.json'; old=read(p).get('pilot_seconds',0.) if p.exists() else 0.
    return old+(time.perf_counter()-_CLOCK if _CLOCK is not None and _MODE=='pilot' else 0.)
def set_mode(value):
    global _MODE
    require(value in {'pilot','full'},'Invalid budget mode'); _MODE=value
def budget_mode(): return _MODE
def guard():
    require(activity()<28800,'MGD1 cumulative eight-hour activity limit')
    if _MODE=='pilot': require(pilot_activity()<3600,'MGD1 cumulative one-hour pilot limit')
    require(not (OUT/'STOP').exists(),'Explicit MGD1 stop marker')
def progress(name,**fields):
    obj=dict(stage=name,unix=time.time(),activity_seconds=activity(),pilot_seconds=pilot_activity())
    obj.update(fields); write(OUT/'progress.json',obj)
def codecheck():
    p=OUT/'manifests/execution-code-active.json'
    if p.exists():
        a=read(p); m=read(checked(ROOT/a['path'],a['sha256'],'active MGD1 source'))
        for k,v in m['files'].items(): checked(ROOT/k,v,'frozen MGD1 source')
def freeze_code(reason=None):
    active=OUT/'manifests/execution-code-active.json'
    files={rel(p):sha(p) for p in sorted(CODE.glob('*.py'))}
    if active.exists():
        old=read(active)
        if files==read(ROOT/old['path'])['files']: return
        require(reason is not None,'Source revision requires explicit engineering record')
    key='code-'+str(time.time_ns()); snapshot=OUT/'source-snapshot'/key
    for p in CODE.glob('*.py'): shutil.copyfile(p,writable(snapshot/p.name))
    p=OUT/'manifests'/(key+'.json')
    write(p,dict(files=files,reason=reason or 'Initial authorized MGD1 implementation',
                 previous=read(active) if active.exists() else None,contract_sha256=sha(OUT/'manifests/contract.json')))
    write(active,dict(path=rel(p),sha256=sha(p)))

@contextlib.contextmanager
def stage(name):
    global _CLOCK
    require(_CLOCK is None,'Nested activity stage'); codecheck()
    marker=OUT/'stages'/(name+'.json'); require(not marker.exists(),'Completed stage immutable')
    _CLOCK=time.perf_counter(); READS.clear(); status='stopped'; progress(name+'_running')
    try:
        guard(); yield; guard(); status='complete'
    except BaseException as exc:
        write(OUT/'stops'/(name+'-'+str(time.time_ns())+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,
              activity_seconds=activity(),old_results_preserved=True))
        progress(name+'_stopped',error=str(exc)); raise
    finally:
        p=OUT/'access-logs'/(name+'-'+str(time.time_ns())+'.json')
        write(p,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,target_U_training_allowed=False))
        elapsed=time.perf_counter()-_CLOCK
        lp=OUT/'cost-ledger.json'; log=read(lp) if lp.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
        log['activity_seconds']+=elapsed
        if _MODE=='pilot': log['pilot_seconds']+=elapsed
        receipt=dict(stage=name,status=status,seconds=elapsed,mode=_MODE,access_log=rel(p),access_sha256=sha(p),unix=time.time())
        log['stages'].append(receipt); write(lp,log); _CLOCK=None
        if status=='complete': write(marker,dict(passed=True,**receipt))
        progress(name+'_'+status)

certified_old=old_file
