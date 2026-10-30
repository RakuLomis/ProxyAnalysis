"""PQ2 isolated, sealed cache-only execution. No mutation of historical runs."""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import sys
import time
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
DOC = ROOT/'docs/protocol-positive-quantile-drift'
PLAN = ROOT/'plan/PQ2-positive-support-joint-representation-implementation-plan-20261019.md'
OLD = ROOT/'outputs/protocol-quantile-drift-20261019/run-01'
NATIVE = ROOT/'outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet'
FOLDS = NATIVE.parents[1]/'cohorts/folds.parquet'
PARENT = ROOT/'outputs/connection-joint-response-20261010/run-01'
HISTORICAL = ROOT/'outputs/calibrated-deployment-business-transfer-20261006/run-01'
AUDIT = ROOT/'outputs/mihomo-protocol-audit-20261003'
PROTOCOLS = ['shadowsocks','vless','trojan','vmess']
LABELS = ['bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback']
FEATURES = ['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down',
            'FR_packet_runs','R_unique_zero_runs']
ATOMIC = [f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
HIST = [f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
REPS = {'Z167-ALL':167,'Z167-POS':167}
COLS = {rep:[f'x{i:03d}' for i in range(n)] for rep,n in REPS.items()}
NEW_ARMS = [rep+suffix for rep in REPS for suffix in ['-S','-RawPre-small','-P-small','-G-small']]
ARMS = NEW_ARMS+['H96-P-small','H107-S','Q131-P-small']
MASKS = {'G0':[2,4],'G1':[0,3],'G2':[1,5]}
TS = [0.,.25,1.,4.]
READS = []
_CHECKED = {}
_CLOCK = None
_PRIOR = 0.
_LOCAL_CLOCK = None

def require(ok, message):
    if not bool(ok): raise RuntimeError(message)

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def sha(p):
    p=Path(p); require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PCAP forbidden')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def scalar(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x,Path): return str(x)
    raise TypeError(type(x).__name__)
def writable(p):
    p=Path(p).resolve(); require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'PQ2 write outside roots')
    p.parent.mkdir(parents=True,exist_ok=True); return p
def write(p,x):
    p=writable(p); t=p.with_name(p.name+'.tmp')
    t.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)+'\n',encoding='utf-8')
    os.replace(t,p)
def textfile(p,x): writable(p).write_text(x,encoding='utf-8')
def save(d,p):
    p=writable(p); t=p.with_name(p.name+'.tmp'); d.to_parquet(t,index=False); os.replace(t,p)
def put(p,x,**metadata):
    p=writable(p); require(not p.exists(),'Accepted artifact immutable')
    t=p.with_name(p.name+'.tmp'); torch.save(x,t); os.replace(t,p)
    write(p.with_suffix('.json'),{'sha256':sha(p),**metadata})
def checked(p,expected,purpose):
    p=Path(p); sig=(p.stat().st_size,p.stat().st_mtime_ns,expected)
    if _CHECKED.get(str(p))!=sig:
        require(sha(p)==expected,'Source hash mismatch: '+rel(p)); _CHECKED[str(p)]=sig
    READS.append({'path':rel(p),'purpose':purpose,'sha256':expected})
def contract():
    p=OUT/'manifests/contract.json'; checked(p,read(p.with_name('seal.json'))['sha256'],'contract')
    c=read(p); checked(PLAN,c['plan_sha256'],'approved-plan'); return c
def configure():
    require(torch.cuda.is_available(),'CUDA required; CPU fallback forbidden')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(x,dtype=torch.float64): return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d): return d.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def rolepath(r): return OUT/'packages'/r['id']
def package(r,name,purpose):
    allow={'train':{'source-pre','source-post','C-post'},'paired':{'C-paired'},
           'group':{'C-group-pre','C-group-post'},'source-flow':{'source-pre-flow'},
           'replay':{'source-post-flow'},'query':{'H-post'},'score':{'H-label'},'diagnostic-query':{'C-diagnostic-query'},'diagnostic-truth':{'C-diagnostic-truth'},
           'select':{'inner-query-0','inner-query-1'}}
    require(name in allow.get(purpose,set()),'Package capability mismatch')
    if purpose=='query': require((OUT/'models/complete.json').exists(),'All models before H numeric read')
    if purpose=='diagnostic-truth': require((OUT/'diagnostics'/r['id']/'predictions-complete.json').exists(),'LOCO predictions before truth')
    if purpose=='score': require((OUT/'predictions/complete.json').exists(),'All predictions before H labels')
    p=rolepath(r)/(name+'.parquet'); info=read(p.with_suffix('.package.json'))
    require(info['role_id']==r['id'] and info['kind']==name,'Package role identity')
    checked(p,info['sha256'],purpose); d=pd.read_parquet(p)
    require(list(d)==info['columns'] and len(d)==info['rows'],'Package schema changed'); return d
def store(r,name,d):
    p=rolepath(r)/(name+'.parquet'); require(not p.exists(),'Package immutable'); save(d,p)
    write(p.with_suffix('.package.json'),dict(sha256=sha(p),role_id=r['id'],kind=name,rows=len(d),columns=list(d)))
def artifact(p):
    p=Path(p); info=read(p.with_suffix('.json')); checked(p,info['sha256'],'artifact')
    return torch.load(p,map_location=device(),weights_only=True)
def progress(name,**fields):
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),**fields))
    print(name,fields,flush=True)
def budget_start(limit):
    global _CLOCK,_PRIOR
    p=OUT/'cost-ledger.json'; _PRIOR=read(p)['activity_seconds'] if p.exists() else 0.
    _CLOCK=(time.perf_counter(),limit)
def elapsed(): return _PRIOR+(time.perf_counter()-_CLOCK[0] if _CLOCK else 0.)
def guard():
    if _CLOCK: require(elapsed()<_CLOCK[1],'Cumulative activity budget exhausted')
    if _LOCAL_CLOCK: require(time.perf_counter()-_LOCAL_CLOCK[0]<_LOCAL_CLOCK[1],'Engineering pilot 1h activity cap')
def local_budget(seconds=None):
    global _LOCAL_CLOCK
    _LOCAL_CLOCK=None if seconds is None else (time.perf_counter(),seconds)
def codecheck():
    c=contract()
    for p,h in c['source_sha256'].items(): checked(ROOT/p,h,'sealed-code')
@contextlib.contextmanager
def stage(name):
    configure(); codecheck(); READS.clear(); begin=time.perf_counter()
    marker=OUT/'stages'/(name+'.json'); require(not marker.exists(),'Stage already completed')
    progress(name+'_running')
    try:
        yield
        write(marker,dict(passed=True,seconds=time.perf_counter()-begin,reads=READS))
        progress(name+'_complete',seconds=time.perf_counter()-begin)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(exception=str(exc),type=type(exc).__name__,seconds=time.perf_counter()-begin,reads=READS,automatic_retry=False))
        progress(name+'_stopped',reason=str(exc)); raise
    finally:
        p=OUT/'cost-ledger.json'; ledger=read(p) if p.exists() else dict(activity_seconds=0.,stages=[])
        seconds=time.perf_counter()-begin; ledger['activity_seconds']+=seconds
        ledger['stages'].append(dict(stage=name,seconds=seconds,unix=time.time()))
        write(p,ledger)
