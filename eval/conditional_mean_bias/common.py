"""CMB1 isolated pilot runtime: immutable parents, CUDA64, one-hour ceiling."""
from pathlib import Path
import ast
import contextlib
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
import types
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
OUT=ROOT/'outputs/conditional-mean-bias-20261025/run-01'
DOC=ROOT/'docs/conditional-mean-bias'
PLAN=ROOT/'plan/CMB1-conditional-mean-bias-local-fourier-implementation-plan-20261025.md'
ATTACHMENT=Path('C:/Users/Windows/Desktop/CMB1_conditional_mean_MoE_Fourier_plan.md')
MGD=ROOT/'outputs/material-gap-diagnosis-20261024/run-01'
GBD=ROOT/'outputs/geometry-bias-direction-20261024/run-01'
PTP=ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
CMA1=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
REPCOLS=POS=[f'x{i:03d}' for i in range(167)]
SEED=20261019
M=M_TRAIN=8
KINDS=['CONST','LIN','LOCAL4','FOURIER8']
NEW_ARMS=[k+'-'+v for k in ['P','G'] for v in KINDS]+['P-LOCAL4-GroupTarget','P-FOURIER8-GroupTarget']
OLD_ARMS=['PP','G-FULL','RR','RP','RG','S','L-P']
ARMS=NEW_ARMS+OLD_ARMS
READS=[]
_CHECKED={}
_CFG=None
_CLOCK=None
_LOCK=threading.RLock()
PILOT_LIMIT=3600.
CLOSEOUT_RESERVE=150.

class BudgetStop(RuntimeError): pass

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def fs(p):
    value=str(Path(p).absolute())
    separator=chr(92); prefix=separator*2+'?'+separator
    if os.name=='nt' and not value.startswith(prefix):
        value=(prefix+'UNC'+separator+value[2:]) if value.startswith(separator*2) else (prefix+value)
    return Path(value)
def read(p): return json.loads(fs(p).read_text(encoding='utf-8-sig'))
def scalar(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x,Path): return str(x)
    if isinstance(x,set): return sorted(x)
    if torch.is_tensor(x): return x.detach().cpu().tolist()
    raise TypeError(type(x).__name__)
def sha(p):
    p=Path(p)
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'CMB1 PCAP prohibited')
    h=hashlib.sha256()
    with fs(p).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def checked(p,digest,purpose=''):
    p=Path(p); st=fs(p).stat(); sig=(st.st_size,st.st_mtime_ns,digest)
    if _CHECKED.get(str(p))!=sig:
        require(sha(p)==digest,'CMB1 hash mismatch '+purpose+': '+rel(p)); _CHECKED[str(p)]=sig
    return p
def writable(p):
    p=Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'CMB1 write outside new roots')
    fs(p.parent).mkdir(parents=True,exist_ok=True); return p
def replace(src,dst):
    for k in range(7):
        try: os.replace(fs(src),fs(dst)); return
        except PermissionError:
            if k==6: raise
            time.sleep(.02*2**k)
def write(p,obj):
    p=writable(p); temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with _LOCK:
        with fs(temp).open('w',encoding='utf-8',newline='\n') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        replace(temp,p)
def textfile(p,value):
    p=writable(p); temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    fs(temp).write_text(value,encoding='utf-8'); replace(temp,p)
def save(df,p):
    p=writable(p); temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(temp).open('wb') as handle: df.to_parquet(handle,index=False)
    replace(temp,p)
def put(p,value,**meta):
    p=writable(p); require(not fs(p).exists(),'CMB1 tensor already exists: '+rel(p))
    temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    # Python's file interface supports these legal Windows paths; passing the
    # path directly to Torch's C++ writer can fail at MAX_PATH before opening.
    with fs(temp).open('wb') as handle:
        torch.save(value,handle); handle.flush(); os.fsync(handle.fileno())
    replace(temp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))
def audit_read(p,purpose,**fields):
    key=rel(p)
    require('H-pre' not in key and 'target-U' not in key,'CMB1 forbidden read')
    READS.append(dict(path=key,purpose=purpose,**fields))
def contract():
    global _CFG
    p=OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'CMB1 contract')
    if _CFG is None: _CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'CMB1 plan'); return _CFG
def old_file(p,purpose='parent input'):
    p=Path(p); key=rel(p)
    require('H-' not in p.name and 'source-query' not in p.name,'Pilot cannot read any H/query payload')
    fixed=contract()['fixed']; require(key in fixed,'Unregistered CMB1 parent: '+key)
    return checked(p,fixed[key],purpose)
certified_old=old_file
def artifact(p):
    p=Path(p)
    if not p.resolve().is_relative_to(OUT):
        old_file(p,'certified parent tensor'); old_file(p.with_suffix('.json'),'parent tensor sidecar')
    meta=read(p.with_suffix('.json')); checked(p,meta['sha256'],'tensor')
    audit_read(p,'tensor',sha256=meta['sha256'])
    with fs(p).open('rb') as handle: return torch.load(handle,map_location=device(),weights_only=True)
def sealed(marker,expected=None,field=None):
    p=Path(marker); require(p.exists(),'Missing producer seal: '+rel(p)); m=read(p)
    require(m.get('passed') is True,'Unaccepted producer seal: '+rel(p))
    for key,value in m.get('files',{}).items(): checked(ROOT/key,value,'seal member')
    if expected is not None: require(m.get(field or 'rows')==expected,'Seal count')
    return m
def seal(marker,files,**meta):
    require(not Path(marker).exists(),'CMB1 completed scope immutable')
    write(marker,dict(passed=True,files={rel(p):sha(p) for p in files},**meta))
def configure():
    require(torch.cuda.is_available(),'CMB1 requires CUDA, no CPU fit fallback')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(value,dtype=torch.float64):
    if torch.is_tensor(value): return value.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(value),device=device(),dtype=dtype)
def truths(df):
    y=df.label_id.map(dict(zip(LABELS,range(6)))); require(y.notna().all(),'Business label mismatch')
    return y.to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def relative(actual,expected,message,tol=1e-10):
    err=float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.))
    require(err<=tol,message); return err
def activity():
    p=OUT/'cost-ledger.json'; prior=read(p)['activity_seconds'] if p.exists() else 0.
    return prior+(time.perf_counter()-_CLOCK if _CLOCK is not None else 0.)
pilot_activity=activity
def remaining(): return PILOT_LIMIT-activity()
def guard():
    if remaining()<=CLOSEOUT_RESERVE: raise BudgetStop('CMB1 one-hour cumulative pilot reserve reached')
    require(not (OUT/'STOP').exists(),'CMB1 explicit stop')
def admission(estimated_seconds=0.):
    guard()
    if remaining()<=CLOSEOUT_RESERVE+float(estimated_seconds): raise BudgetStop('CMB1 insufficient scope admission budget')
def charge(seconds,name,status='complete',**fields):
    p=OUT/'cost-ledger.json'; log=read(p) if p.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
    log['activity_seconds']+=float(seconds); log['pilot_seconds']=log['activity_seconds']
    log['stages'].append(dict(stage=name,status=status,seconds=float(seconds),unix=time.time(),**fields))
    write(p,log)
def progress(name,**fields):
    d=dict(stage=name,unix=time.time(),activity_seconds=activity(),pilot_seconds=activity())
    d.update(fields); write(OUT/'progress.json',d)
def codecheck():
    active=OUT/'manifests/execution-code-active.json'
    if active.exists():
        a=read(active); m=read(checked(ROOT/a['path'],a['sha256'],'source receipt'))
        for k,v in m['files'].items(): checked(ROOT/k,v,'frozen CMB1 source')
def freeze_code(reason=None):
    active=OUT/'manifests/execution-code-active.json'; files={rel(p):sha(p) for p in sorted(CODE.glob('*.py'))}
    if active.exists():
        a=read(active)
        if read(ROOT/a['path'])['files']==files: return
        require(reason is not None,'Engineering source revision requires reason')
    key='code-'+str(time.time_ns()); snap=OUT/'source-snapshot'/key
    for p in CODE.glob('*.py'): shutil.copyfile(p,writable(snap/p.name))
    p=OUT/'manifests'/(key+'.json')
    write(p,dict(files=files,reason=reason or 'Authorized CMB1 P0/P1 implementation',
        previous=read(active) if active.exists() else None,contract_sha256=sha(OUT/'manifests/contract.json')))
    write(active,dict(path=rel(p),sha256=sha(p)))
@contextlib.contextmanager
def measure(kind,**fields):
    tick=time.perf_counter()
    try: yield
    finally:
        elapsed=time.perf_counter()-tick
        write(OUT/'timings'/(str(time.time_ns())+'.json'),dict(kind=kind,seconds=elapsed,**fields))
@contextlib.contextmanager
def stage(name):
    global _CLOCK
    require(_CLOCK is None,'CMB1 nested budget stage'); codecheck()
    marker=OUT/'stages'/(name+'.json'); require(not marker.exists(),'Completed stage immutable')
    _CLOCK=time.perf_counter(); READS.clear(); status='stopped'; progress(name+'_running')
    try: guard(); yield; guard(); status='complete'
    except BaseException as e:
        write(OUT/'stops'/(name+'-'+str(time.time_ns())+'.json'),dict(stage=name,error=str(e),type=type(e).__name__,
             activity_seconds=activity(),old_results_preserved=True))
        raise
    finally:
        ap=OUT/'access-logs'/(name+'-'+str(time.time_ns())+'.json')
        write(ap,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,target_U_training_allowed=False))
        elapsed=time.perf_counter()-_CLOCK; _CLOCK=None
        charge(elapsed,name,status=status,access_log=rel(ap),access_sha256=sha(ap))
        receipt=dict(passed=True,stage=name,status=status,seconds=elapsed,access_log=rel(ap),access_sha256=sha(ap))
        if status=='complete': write(marker,receipt)
        progress(name+'_'+status)
