"""PTP1 isolated runtime, scoped historical reads and cumulative activity."""
from pathlib import Path
import ast
import contextlib
import hashlib
import json
import math
import os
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
OUT=ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
DOC=ROOT/'docs/paired-prototype-transfer'
PLAN=ROOT/'plan/PTP1-paired-drift-prototype-transfer-implementation-plan-20261024.md'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
CMA1=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
CMAFULL=ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
REPCOLS=POS=[f'x{i:03d}' for i in range(167)]
HIST=[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
ARMS=['S','L-P','P-Proto-Cal','P-Proto-0','G-Proto-Cal','Post-Proto-Cal','RawPre-Proto-Cal','P-Matched-LR']
PROTO_ARMS=ARMS[2:7]
GAMMAS=[.25,.5,.75,1.]
SEED=20261019
READS=[]
_CHECKED={}
_CONTRACT=None
_STAGE_CLOCK=None
_LOCAL=None
_LOCK=threading.RLock()
_MODE='pilot'

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)

def rel(p): return Path(p).absolute().relative_to(ROOT).as_posix()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def scalar(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x,Path): return str(x)
    if torch.is_tensor(x): return x.detach().cpu().tolist()
    raise TypeError(type(x).__name__)

def sha(p):
    p=Path(p); require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PCAP bytes forbidden')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def writable(p):
    p=Path(p).absolute()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'Write outside PTP1 roots')
    p.parent.mkdir(parents=True,exist_ok=True); return p

def _replace(a,b):
    for attempt in range(7):
        try: os.replace(a,b); return
        except PermissionError:
            if attempt==6: raise
            time.sleep(.02*2**attempt)

def write(p,obj):
    p=writable(p); tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    with _LOCK:
        with tmp.open('w',encoding='utf-8',newline='\n') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)
            f.write('\n');f.flush();os.fsync(f.fileno())
        _replace(tmp,p)

def textfile(p,value): writable(p).write_text(value,encoding='utf-8')
def save(d,p):
    p=writable(p);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    d.to_parquet(tmp,index=False);_replace(tmp,p)

def put(p,value,**meta):
    p=writable(p); require(not p.exists(),'Accepted tensor immutable: '+rel(p))
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp');torch.save(value,tmp);_replace(tmp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))

def checked(p,expected,purpose=''):
    p=Path(p);s=p.stat();key=str(p);sig=(s.st_size,s.st_mtime_ns,expected)
    with _LOCK:
        if _CHECKED.get(key)!=sig:
            require(sha(p)==expected,'Hash mismatch '+purpose+': '+rel(p));_CHECKED[key]=sig
    return p

def contract():
    global _CONTRACT
    p=OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'contract')
    if _CONTRACT is None: _CONTRACT=read(p)
    checked(PLAN,_CONTRACT['plan_sha256'],'plan')
    return _CONTRACT

def certified_old(p,purpose='historical'):
    p=Path(p);key=rel(p);cfg=contract()
    require(key in cfg['fixed'],'Unregistered historical input: '+key)
    return checked(p,cfg['fixed'][key],purpose)

def audit_read(p,purpose,**fields):
    with _LOCK: READS.append(dict(path=rel(p),purpose=purpose,**fields))

def artifact(p):
    p=Path(p)
    if not p.absolute().is_relative_to(OUT):
        certified_old(p,'historical tensor');certified_old(p.with_suffix('.json'),'tensor sidecar')
    meta=read(p.with_suffix('.json'));checked(p,meta['sha256'],'tensor payload')
    audit_read(p,'tensor',sha256=meta['sha256'])
    return torch.load(p,map_location=device(),weights_only=True)

def configure():
    require(torch.cuda.is_available(),'CUDA required')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):
    if torch.is_tensor(x): return x.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d):
    a=d.label_id.map(dict(zip(LABELS,range(6))));require(not a.isna().any(),'Unknown label')
    return a.to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()

def assert_role(r):
    require(r['kind'] in {'outer','source'},'Task kind')
    require(r['target'] not in r['sources'],'Target in sources')
    require(len(r['sources'])==(3 if r['kind']=='outer' else 2),'Source count')
    tr,h,C,U=map(set,[r['train_contents'],r['validation_contents'],r['C_contents'],r['U_contents']])
    require(not tr&h and not C&U and C|U==tr,'Global content isolation')
    require((len(tr),len(C),len(U),len(h))==((24,16,8,6) if r['kind']=='outer' else (18,12,6,6)),'Scope counts')
    if r['kind']=='source':require(r['excluded_deployment'] not in [r['target'],*r['sources']],'Actual target in pseudo scope')

def package(r,name,contents=None,columns=None,purpose='training'):
    """Only train packages; scoped Arrow filter precedes numeric materialization."""
    assert_role(r)
    allow={'source-post','source-pre','source-pre-flow','C-post'}
    require(name in allow,'No package capability for '+name)
    actual=set(r['C_contents'] if name=='C-post' else r['train_contents'])
    chosen=actual if contents is None else set(contents)
    require(chosen<=actual and chosen,'Package contents outside allowed train/C scope')
    cols=columns or ['visit_token','protocol','content_id','label_id']+(ATOMIC if name=='source-pre-flow' else REPCOLS)
    permitted={'visit_token','protocol','content_id','label_id',*(ATOMIC if name=='source-pre-flow' else REPCOLS)}
    require(set(cols)<=permitted,'Forbidden package fields')
    p=CC1/'packages'/r['id']/(name+'.parquet');side=p.with_suffix('.package.json')
    certified_old(side,'package metadata');m=read(side)
    require(m['kind']==name and m['role_id']==r['id'],'Package identity')
    certified_old(p,'allowed training payload');require(m['sha256']==contract()['fixed'][rel(p)],'Package producer seal')
    filt=ds.field('content_id').isin(sorted(chosen))
    nativecols=[('Z167-POS_'+v if v in REPCOLS else v) for v in cols]
    require(set(nativecols)<=set(m['columns']),'Historical projected schema mismatch')
    d=ds.dataset(p).to_table(columns=nativecols,filter=filt).to_pandas()
    d=d.rename(columns=dict(zip(nativecols,cols)))
    require(len(d)>0,'Empty allowed package')
    if 'protocol' in d:require(set(d.protocol)==({r['target']} if name=='C-post' else set(r['sources'])),'Package deployments')
    if 'content_id' in d:require(set(d.content_id)==chosen,'Package content coverage')
    audit_read(p,purpose,role_id=r['id'],package=name,columns=nativecols,rows=len(d),contents=sorted(chosen),filtered_before_numeric=True)
    return d

def source_query(r,kind):
    require(r['kind']=='source' and kind in {'post','label'},'Only post/label source-query capability')
    barrier=OUT/('selection/candidates/complete.json' if kind=='post' else 'selection/predictions/complete.json')
    require(barrier.exists() and read(barrier)['passed'],'Source selection barrier missing')
    name='source-query-'+kind;p=CC1/'packages'/r['id']/(name+'.parquet')
    certified_old(p.with_suffix('.package.json'),name+' sidecar');m=read(p.with_suffix('.package.json'))
    certified_old(p,name);require(m['role_id']==r['id'] and m['sha256']==contract()['fixed'][rel(p)],'Query identity')
    cols=['visit_id',*REPCOLS] if kind=='post' else ['visit_id','content_id','label_id','protocol']
    nativecols=[('Z167-POS_'+v if v in REPCOLS else v) for v in cols]
    d=pd.read_parquet(p,columns=nativecols).rename(columns=dict(zip(nativecols,cols)))
    require(len(d)==24 and d.visit_id.is_unique,'24 source query visits')
    if kind=='label':require(set(d.content_id)==set(r['validation_contents']) and set(d.protocol)=={r['target']},'Source query scope')
    audit_read(p,'source-query-'+kind,role_id=r['id'],columns=nativecols,rows=len(d))
    return d

def load_model(r,arm):
    if arm in {'S','L-P'}:
        info=contract()['historical_models'][r['id']][arm]
        return artifact(ROOT/info['path'])
    require(arm in ARMS,'Unknown arm');return artifact(OUT/'models'/r['id']/(arm+'.pt'))

def codecheck():
    p=OUT/'manifests/execution-code.json'
    active=OUT/'manifests/execution-code-active.json'
    if active.exists():
        a=read(active);p=ROOT/a['path'];checked(p,a['sha256'],'active source revision')
    if p.exists():
        for key,digest in read(p)['files'].items():checked(ROOT/key,digest,'frozen execution source')

def activity():
    p=OUT/'cost-ledger.json';prior=read(p)['activity_seconds'] if p.exists() else 0.
    return prior+(time.perf_counter()-_STAGE_CLOCK if _STAGE_CLOCK is not None else 0.)
def pilot_activity():
    p=OUT/'cost-ledger.json';prior=read(p).get('pilot_seconds',0.) if p.exists() else 0.
    return prior+(time.perf_counter()-_STAGE_CLOCK if _STAGE_CLOCK is not None and _MODE=='pilot' else 0.)
def set_mode(value):
    global _MODE
    require(value in {'pilot','full'},'Mode');_MODE=value
def local_budget(seconds=None):
    global _LOCAL
    _LOCAL=None if seconds is None else (time.perf_counter(),float(seconds))
def guard():
    require(activity()<28800,'PTP1 cumulative eight-hour activity budget exhausted')
    if _MODE=='pilot':require(pilot_activity()<3600,'PTP1 cumulative one-hour pilot exhausted')
    if _LOCAL: require(time.perf_counter()-_LOCAL[0]<_LOCAL[1],'Local activity budget exhausted')
    if (OUT/'STOP').exists():raise RuntimeError('Explicit STOP marker')
def progress(stage_name,**fields):
    result=dict(stage=stage_name,unix=time.time(),activity_seconds=activity(),pilot_seconds=pilot_activity())
    result.update(fields);write(OUT/'progress.json',result)

@contextlib.contextmanager
def stage(name):
    global _STAGE_CLOCK
    require(_STAGE_CLOCK is None,'Nested activity stage');codecheck()
    marker=OUT/'stages'/(name+'.json');require(not marker.exists(),'Completed stage immutable '+name)
    _STAGE_CLOCK=time.perf_counter();READS.clear();status='stopped';progress(name+'_running')
    try:
        guard();yield;guard()
        status='complete'
    except BaseException as exc:
        write(OUT/'stops'/(name+'-'+str(time.time_ns())+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,old_results_preserved=True,activity_seconds=activity()))
        progress(name+'_stopped',error=str(exc));raise
    finally:
        elapsed=time.perf_counter()-_STAGE_CLOCK
        ap=OUT/'access-logs'/(name+'-'+str(time.time_ns())+'.json')
        write(ap,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,target_U_training_allowed=False))
        ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
        ledger['activity_seconds']+=elapsed
        if _MODE=='pilot':ledger['pilot_seconds']+=elapsed
        receipt=dict(stage=name,status=status,seconds=elapsed,mode=_MODE,access_log=rel(ap),access_sha256=sha(ap),unix=time.time())
        ledger['stages'].append(receipt);write(OUT/'cost-ledger.json',ledger)
        _STAGE_CLOCK=None
        if status=='complete':write(marker,dict(passed=True,**receipt))
        progress(name+'_'+status)
