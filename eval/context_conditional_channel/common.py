"""CC1 isolated execution, explicit capabilities, immutable endpoints, CUDA only."""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import sys
import time
import threading
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/context-conditional-channel-20261019/run-01'
DOC = ROOT/'docs/context-conditional-channel'
PLAN = ROOT/'plan/CC1-context-conditional-channel-joint-residual-implementation-plan-20261019.md'
PQ2 = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
NATIVE = ROOT/'outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet'
FOLDS = NATIVE.parents[1]/'cohorts/folds.parquet'
PROTOCOLS = ['shadowsocks','vless','trojan','vmess']
LABELS = ['bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback']
FEATURES = ['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
ATOMIC = [f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
HIST = [f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
REPS = {'Z167-ALL':167,'Z167-POS':167}
COLS = {rep:[f'x{i:03d}' for i in range(n)] for rep,n in REPS.items()}
MASKS = {'G0':[2,4],'G1':[0,3],'G2':[1,5]}
NEW_ARMS = ['CC-P-C','CC-G-C','CC-P-I','CC-P-V','CC-P-SHUF','CC-G-I','CC-G-V']
FROZEN_ARMS = ['Z167-POS-S','Z167-POS-RawPre-small','Z167-POS-P-small','Z167-POS-G-small','Z167-ALL-S','Z167-ALL-RawPre-small']
ARMS = NEW_ARMS+FROZEN_ARMS
SEED=20261019
M_TRAIN=8
M_SCORE=64
K_CONTENT=8
READS=[]
_CHECKED={}
_LOCK=threading.RLock()
_CLOCK=None
_PRIOR=0.
_PILOT_PRIOR=0.
_PILOT=True
_CAPABILITY=threading.local()
STOP=threading.Event()

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def sha(p):
    p=Path(p); require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PCAP forbidden')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def scalar(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,Path):return str(x)
    if isinstance(x,torch.Tensor):return x.detach().cpu().tolist()
    raise TypeError(type(x).__name__)
def writable(p):
    p=Path(p).resolve();require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'CC1 write outside roots')
    p.parent.mkdir(parents=True,exist_ok=True);return p
def write(p,x):
    with _LOCK:
        p=writable(p);t=p.with_name(p.name+f'.{os.getpid()}.{threading.get_ident()}.tmp')
        t.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=scalar)+'\n',encoding='utf-8')
        os.replace(t,p)
def textfile(p,x):writable(p).write_text(x,encoding='utf-8')
def save(d,p):
    p=writable(p);t=p.with_name(p.name+f'.{os.getpid()}.{threading.get_ident()}.tmp')
    d.to_parquet(t,index=False);os.replace(t,p)
def put(p,x,**metadata):
    p=writable(p);require(not p.exists(),'Accepted artifact immutable: '+rel(p))
    t=p.with_name(p.name+'.tmp');torch.save(x,t);os.replace(t,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**metadata))
def checked(p,expected,purpose):
    p=Path(p);sig=(p.stat().st_size,p.stat().st_mtime_ns,expected)
    if _CHECKED.get(str(p))!=sig:
        require(sha(p)==expected,'Source hash mismatch: '+rel(p));_CHECKED[str(p)]=sig
    READS.append(dict(path=rel(p),purpose=purpose,sha256=expected,worker=getattr(_CAPABILITY,'kind','controller')))
def contract():
    p=OUT/'manifests/contract.json';checked(p,read(p.with_name('seal.json'))['sha256'],'contract')
    c=read(p);checked(PLAN,c['plan_sha256'],'approved-plan');return c
def configure():
    require(torch.cuda.is_available(),'CUDA required; CPU fitting fallback forbidden')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
def device():return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):
    if isinstance(x,torch.Tensor):return x.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d):return d.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(int)
def token(prefix,value):return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def rolepath(r):return OUT/'packages'/r['id']
def store(r,name,d):
    p=rolepath(r)/(name+'.parquet');require(not p.exists(),'Package immutable')
    save(d,p);write(p.with_suffix('.package.json'),dict(sha256=sha(p),role_id=r['id'],kind=name,rows=len(d),columns=list(d)))
def package(r,name,purpose):
    from capabilities import require_read
    require_read(r,name,purpose)
    p=rolepath(r)/(name+'.parquet');info=read(p.with_suffix('.package.json'))
    require(info['role_id']==r['id'] and info['kind']==name,'Package role identity')
    checked(p,info['sha256'],purpose);d=pd.read_parquet(p)
    require(list(d)==info['columns'] and len(d)==info['rows'],'Package schema changed');return d
@contextlib.contextmanager
def worker(kind):
    old=getattr(_CAPABILITY,'kind',None);_CAPABILITY.kind=kind
    try:yield
    finally:_CAPABILITY.kind=old
def worker_kind():return getattr(_CAPABILITY,'kind','controller') or 'controller'
def artifact(p):
    p=Path(p);info=read(p.with_suffix('.json'))
    if worker_kind() in {'P','G'}:
        require(info.get('kind')==worker_kind(),'Residual/center artifact capability mismatch')
    checked(p,info['sha256'],'artifact')
    return torch.load(p,map_location=device(),weights_only=True)
def progress(name,**fields):
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),activity_seconds=elapsed(),**fields))
    print(name,fields,flush=True)
def budget_start(limit=28800):
    global _CLOCK,_PRIOR,_PILOT_PRIOR,_PILOT
    p=OUT/'cost-ledger.json';ledger=read(p) if p.exists() else {}
    _PRIOR=ledger.get('activity_seconds',0.);_PILOT_PRIOR=ledger.get('pilot_seconds',0.)
    _PILOT=not (OUT/'pilot/promotion.json').exists() or not read(OUT/'pilot/promotion.json').get('passed',False)
    _CLOCK=(time.perf_counter(),limit)
def elapsed():return _PRIOR+(time.perf_counter()-_CLOCK[0] if _CLOCK else 0.)
def pilot_elapsed():return _PILOT_PRIOR+(time.perf_counter()-_CLOCK[0] if _CLOCK and _PILOT else 0.)
def guard():
    require(not STOP.is_set(),'Execution cancelled after a prior failure; no continuation')
    if _CLOCK:require(elapsed()<_CLOCK[1],'Cumulative 8h activity budget exhausted')
    if _CLOCK and _PILOT:require(pilot_elapsed()<3600,'Pilot 1h activity cap exhausted')
def cost_checkpoint(stage_name='heartbeat'):
    if not _CLOCK:return
    p=OUT/'cost-ledger.json';ledger=read(p) if p.exists() else {'events':[]}
    ledger.update(activity_seconds=elapsed(),pilot_seconds=pilot_elapsed() if _PILOT else ledger.get('pilot_seconds',_PILOT_PRIOR),last_unix=time.time())
    ledger['events'].append(dict(stage=stage_name,activity_seconds=ledger['activity_seconds'],unix=time.time()))
    write(p,ledger)
def promote():
    global _PILOT,_PRIOR,_CLOCK,_PILOT_PRIOR
    cost_checkpoint('pilot_promoted');_PILOT_PRIOR=pilot_elapsed();_PRIOR=elapsed();_CLOCK=(time.perf_counter(),28800);_PILOT=False
def codecheck():
    c=contract()
    for p,h in c['source_sha256'].items():checked(ROOT/p,h,'sealed-code')
@contextlib.contextmanager
def stage(name):
    configure();codecheck();READS.clear();begin=time.perf_counter();marker=OUT/'stages'/(name+'.json')
    require(not marker.exists(),'Stage already completed');progress(name+'_running')
    try:
        guard();yield;guard()
        write(marker,dict(passed=True,seconds=time.perf_counter()-begin,reads=READS));progress(name+'_complete',seconds=time.perf_counter()-begin)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(exception=str(exc),type=type(exc).__name__,seconds=time.perf_counter()-begin,reads=READS,automatic_retry=False))
        progress(name+'_stopped',reason=str(exc));raise
    finally:cost_checkpoint(name)
