"""PCGR1 isolated runtime: authenticated scoped reads and atomic stage closeout."""
from pathlib import Path
import ast
import contextlib
import hashlib
import importlib.util
import inspect
import json
import math
import os
import sys
import threading
import time
import types
import uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
# Keep the previously verified native import order.
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/paired-consistency-regularization-20261024/run-01'
DOC=ROOT/'docs/paired-consistency-regularization'
PLAN=ROOT/'plan/PCGR1-paired-consistency-geometric-regularization-implementation-plan-20261024.md'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
HIST=[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
REPS={'Z167-ALL':167,'Z167-POS':167}
COLS={rep:[f'x{i:03d}' for i in range(n)] for rep,n in REPS.items()}
REPCOLS=['Z167-POS_'+c for c in COLS['Z167-POS']]
GEO_ARMS=['Iso-Reg','PostRep-Reg','Group-M2-Reg','Group-Cov-Reg','Pair-M2-Reg','Pair-Cov-Reg']
ARMS=['S']+GEO_ARMS
LAMBDAS=[0.,.0005,.0025,.01,.05,.25]
READS=[]
_CHECKED={}
_MODULES={}
_PACKAGES={}
_CONTRACT=None
_STAGE_CLOCK=None
_LOCAL=None
_LOCK=threading.RLock()

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)

def rel(p): return Path(p).absolute().relative_to(ROOT).as_posix()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    p=Path(p)
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PCAP read forbidden')
    h=hashlib.sha256()
    with p.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def scalar(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x,Path): return str(x)
    raise TypeError(type(x).__name__)
def writable(p):
    p=Path(p).absolute()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'Write outside PCGR1 roots')
    p.parent.mkdir(parents=True,exist_ok=True)
    return p
def _replace(temp,p):
    for attempt in range(6):
        try: os.replace(temp,p); return
        except PermissionError:
            if attempt==5: raise
            time.sleep(.02*2**attempt)
def write(p,obj):
    p=writable(p); temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('w',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    _replace(temp,p)
def textfile(p,text): writable(p).write_text(text,encoding='utf-8')
def save(d,p):
    p=writable(p); temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    d.to_parquet(temp,index=False); _replace(temp,p)
def put(p,obj,**metadata):
    p=writable(p); require(not p.exists(),'Accepted artifact is immutable: '+rel(p))
    temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    torch.save(obj,temp); _replace(temp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**metadata))
def checked(p,expected,purpose):
    p=Path(p); stat=p.stat(); key=str(p)
    signature=(stat.st_size,stat.st_mtime_ns,expected)
    with _LOCK:
        if _CHECKED.get(key)!=signature:
            require(sha(p)==expected,'Source hash mismatch: '+rel(p))
            _CHECKED[key]=signature
    return p
def audit_read(p,purpose,**fields):
    READS.append(dict(path=rel(p),purpose=purpose,**fields))
def contract():
    global _CONTRACT
    p=OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'contract')
    if _CONTRACT is None: _CONTRACT=read(p)
    checked(PLAN,_CONTRACT['plan_sha256'],'plan')
    return _CONTRACT
def certified_old(p,purpose):
    p=Path(p); c=contract(); key=rel(p)
    require(key in c['fixed'],'Unregistered historical input: '+key)
    checked(p,c['fixed'][key],purpose)
    return p
def artifact(p):
    p=Path(p)
    if not p.is_relative_to(OUT):
        certified_old(p,'historical-model')
        certified_old(p.with_suffix('.json'),'historical-model-metadata')
    info=read(p.with_suffix('.json')); checked(p,info['sha256'],'model')
    audit_read(p,'model-tensor',sha256=info['sha256'])
    return torch.load(p,map_location=device(),weights_only=True)
def configure():
    require(torch.cuda.is_available(),'CUDA required; CPU numeric fallback forbidden')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):
    if torch.is_tensor(x): return x.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d):
    a=d.label_id.map(dict(zip(LABELS,range(6))))
    require(not a.isna().any(),'Unknown six-business label')
    return a.to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def rolepath(r,scope='outer'): return OUT/'packages'/r['id']/scope
def contents(r,scope='outer',kind='train'):
    require(scope in {'outer','i0','i1'},'Unregistered task scope')
    allowed=set(r['C_contents'] if kind=='C' else r['train_contents'])
    if scope!='outer': allowed-=set(r['inner_validation_contents'][int(scope[1])])
    return sorted(allowed)
def assert_role(r):
    require(r['target'] not in r['sources'] and len(r['sources'])==3,'Role deployments')
    require(set([r['target'],*r['sources']])==set(PROTOCOLS),'Role protocol partition')
    tr,held,C,U=map(set,[r['train_contents'],r['validation_contents'],r['C_contents'],r['U_contents']])
    require((len(tr),len(held),len(C),len(U))==(24,6,16,8),'Role content counts')
    require(not tr&held and not C&U and C|U==tr,'Global content isolation')
    require(not set(r['inner_validation_contents'][0])&set(r['inner_validation_contents'][1]),'Inner contents overlap')
    require(all(set(x)<=tr and len(x)==6 for x in r['inner_validation_contents']),'Inner content range')
def source_package(r,name,scope='outer',purpose='baseline'):
    """Registered column projection/filter precedes any numeric materialization."""
    assert_role(r)
    allow={'baseline':{'source-post','C-post'},'post':{'C-post'},
           'pair':{'C-paired'},'group':{'C-group-pre','C-group-post'},
           'select':{'inner-query-0','inner-query-1'}}
    require(name in allow.get(purpose,set()),'Package capability mismatch before IO')
    if purpose=='select':
        require(scope in {'i0','i1'} and name=='inner-query-'+scope[1],'Wrong source-query fold')
    key=(r['id'],name,scope,purpose)
    if key in _PACKAGES: return _PACKAGES[key].copy()
    path=PQ2/'packages'/r['id']/(name+'.parquet')
    certified_old(path,purpose); certified_old(path.with_suffix('.package.json'),purpose+'-sidecar')
    info=read(path.with_suffix('.package.json'))
    require(info['role_id']==r['id'] and info['kind']==name,'Historical package identity')
    require(info['sha256']==contract()['fixed'][rel(path)],'Package sidecar seal')
    if purpose in {'pair','group'}:
        allowed=[token('pq-content:',c) for c in contents(r,scope,'C')]
        filt=ds.field('content_token').isin(allowed)
        cols=['content_token','local_visit']+(
            [side+'_'+f for side in ['pre','post'] for f in ATOMIC] if purpose=='pair' else ATOMIC)
    else:
        cols=['visit_token','content_id','protocol','label_id']+REPCOLS
        allowed=(r['inner_validation_contents'][int(scope[1])] if purpose=='select'
                 else contents(r,scope,'C' if name=='C-post' else 'train'))
        filt=ds.field('content_id').isin(allowed)
    require(set(cols)<=set(info['columns']),'Historical schema missing columns')
    d=ds.dataset(path).to_table(columns=cols,filter=filt).to_pandas()
    require(len(d)>0,'Empty allowed package')
    if purpose not in {'pair','group'}:
        expected=72 if purpose=='select' else ((64 if scope=='outer' else 48) if name=='C-post' else (288 if scope=='outer' else 216))
        require(len(d)==expected,'Scoped post row count')
        require(not d.content_id.isin(r['validation_contents']).any(),'H training read')
        if name=='C-post': require(not d.content_id.isin(r['U_contents']).any(),'Target U read')
    audit_read(path,purpose,role_id=r['id'],scope=scope,rows=len(d),columns=cols,
               filtered_before_materialization=True,H_pre_rows=0,target_U_rows=0)
    _PACKAGES[key]=d
    return d.copy()
def frozen_module(name):
    if name in _MODULES: return _MODULES[name]
    p=ROOT/'eval/protocol_positive_quantile_drift'/(name+'.py')
    certified_old(p,'frozen-representation-code')
    tree=ast.parse(p.read_text(encoding='utf-8'))
    tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
    module=types.ModuleType('PCGR1_frozen_'+name)
    module.__dict__.update(globals())
    exec(compile(ast.fix_missing_locations(tree),str(p),'exec'),module.__dict__)
    _MODULES[name]=module
    return module
def progress(name,**fields):
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),**fields))
    print(name,fields,flush=True)
def activity():
    p=OUT/'cost-ledger.json'
    return (read(p)['activity_seconds'] if p.exists() else 0.)+(
        time.perf_counter()-_STAGE_CLOCK if _STAGE_CLOCK is not None else 0.)
def guard():
    cfg=read(OUT/'budget-policy.json') if (OUT/'budget-policy.json').exists() else {'hard_seconds':14400}
    require(activity()<cfg['hard_seconds']-300,'Activity safety reserve reached')
    if _LOCAL:
        require(time.perf_counter()-_LOCAL[0]<_LOCAL[1]-60,'Local activity closeout reserve reached')
    require(not (OUT/'STOP_REQUESTED').exists(),'External safe stop requested')
def local_budget(seconds=None):
    global _LOCAL
    _LOCAL=None if seconds is None else (time.perf_counter(),float(seconds))
def codecheck():
    for p,h in contract()['source_sha256'].items(): checked(ROOT/p,h,'sealed-code')
@contextlib.contextmanager
def stage(name):
    global _STAGE_CLOCK
    configure(); codecheck()
    marker=OUT/'stages'/(name+'.json')
    require(not marker.exists(),'Completed stage is immutable: '+name)
    require(_STAGE_CLOCK is None,'Nested stage clock')
    _STAGE_CLOCK=time.perf_counter(); READS.clear(); status='stopped'
    progress(name+'_running')
    try:
        guard(); yield
        write(marker,dict(passed=True,seconds=time.perf_counter()-_STAGE_CLOCK))
        status='complete'; progress(name+'_complete')
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',
              dict(stage=name,error=str(exc),type=type(exc).__name__,old_results_preserved=True))
        progress(name+'_stopped',reason=str(exc)); raise
    finally:
        seconds=time.perf_counter()-_STAGE_CLOCK
        logpath=OUT/'access-logs'/f'{name}-{time.time_ns()}.json'
        write(logpath,dict(stage=name,status=status,reads=READS,H_pre_allowed=False,target_U_training_allowed=False))
        ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
        ledger['activity_seconds']+=seconds
        ledger['stages'].append(dict(stage=name,status=status,seconds=seconds,unix=time.time(),access_log=rel(logpath),access_sha256=sha(logpath)))
        write(OUT/'cost-ledger.json',ledger); _STAGE_CLOCK=None
