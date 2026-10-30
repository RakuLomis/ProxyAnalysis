"""TD1 isolated execution context, immutable assets and cumulative activity clock."""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import sys
import time
import threading
from collections import Counter
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OLD = ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2 = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
OUT = ROOT/'outputs/task-distortion-cross-readout-20261020/run-01'
DOC = ROOT/'docs/task-distortion-cross-readout'
PLAN = ROOT/'plan/TD1-task-distortion-material-reader-cross-implementation-plan-20261020.md'
ATTACHMENT = Path('C:/Users/Windows/.codex/attachments/3dea33da-7aed-4aeb-be2c-2d1c3238366b/已粘贴的文本.txt')
PROTOCOLS = ['shadowsocks', 'vless', 'trojan', 'vmess']
LABELS = ['bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback']
MASKS = {'G0':[2,4], 'G1':[0,3], 'G2':[1,5]}
FEATURES = ['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
ATOMIC = [f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
HIST = [f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
COLS = {r:[f'x{i:03d}' for i in range(167)] for r in ['Z167-POS','Z167-ALL']}
POS = ['Z167-POS_'+v for v in COLS['Z167-POS']]
REPS = {'Z167-POS':167,'Z167-ALL':167}
SEED = 20261019
SEEDS = [20261020,20261021,20261022]
M_TRAIN, M_SCORE, K_CONTENT = 8,64,8
RECIPES = [dict(id='N00',lr=3e-4,gamma=1e-4),dict(id='N01',lr=3e-4,gamma=1e-3),
           dict(id='N10',lr=1e-3,gamma=1e-4),dict(id='N11',lr=1e-3,gamma=1e-3)]
B_RECIPE = RECIPES[1]
METHODS = ['CC-P-C','CC-G-C','CC-P-I','CC-P-V','CC-P-SHUF','CC-G-I','CC-G-V','Legacy-P0','Legacy-G0']
ARM_MAP = {'S':'Z167-POS-S','Raw':'Z167-POS-RawPre-small','P':'CC-P-V','G':'CC-G-V'}
STOP = threading.Event()
_LOCK = threading.RLock()
_CACHE = {}
_CONTRACT = None
_ASSETS = None
_CLOCK = None
_PRIOR = 0.
_PILOT_PRIOR = 0.
_PILOT = True
_READS = Counter()
_FILES = {}
_EVENTS = {}

def require(ok,message):
    if not bool(ok): raise RuntimeError(message)

def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def scalar(v):
    if isinstance(v,np.generic): return v.item()
    if isinstance(v,Path): return str(v)
    if isinstance(v,torch.Tensor): return v.detach().cpu().tolist()
    if isinstance(v,set): return sorted(v)
    raise TypeError(type(v).__name__)

def writable(p):
    p=Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'TD1 write outside registered output roots')
    p.parent.mkdir(parents=True,exist_ok=True)
    return p

def write(p,obj):
    with _LOCK:
        p=writable(p); tmp=p.with_name(p.name+f'.{os.getpid()}.{threading.get_ident()}.tmp')
        tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True,
                                 allow_nan=False,default=scalar)+'\n',encoding='utf-8')
        os.replace(tmp,p)

def textfile(p,text): writable(p).write_text(text,encoding='utf-8')
def save(df,p):
    p=writable(p); tmp=p.with_name(p.name+f'.{os.getpid()}.{threading.get_ident()}.tmp')
    df.to_parquet(tmp,index=False); os.replace(tmp,p)

def sha(p):
    p=Path(p).resolve()
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PCAP reads forbidden')
    require('Datasets' not in p.parts and p.name!='paired-flow-features.parquet','Native data reads forbidden')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return h.hexdigest()

def checked(p,expected,purpose):
    p=Path(p).resolve(); st=p.stat(); sig=(st.st_size,st.st_mtime_ns,str(expected))
    with _LOCK:
        if _CACHE.get(str(p))!=sig:
            require(sha(p)==expected,'Asset hash mismatch: '+rel(p)); _CACHE[str(p)]=sig
        _READS[purpose]+=1
        _FILES[rel(p)]=expected

def put(p,obj,**meta):
    p=writable(p); require(not p.exists(),'Immutable model already exists: '+rel(p))
    tmp=p.with_name(p.name+f'.{os.getpid()}.tmp'); torch.save(obj,tmp); os.replace(tmp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))

def artifact(p):
    p=Path(p).resolve(); require(p.is_relative_to(OUT),'Local artifact outside TD1')
    m=read(p.with_suffix('.json')); checked(p,m['sha256'],'TD1-artifact')
    return torch.load(p,map_location=device(),weights_only=True)

def configure():
    require(torch.cuda.is_available(),'CUDA required, CPU fitting fallback forbidden')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False

def device(): return torch.device('cuda:0')
def tensor(v,dtype=torch.float64):
    if isinstance(v,torch.Tensor): return v.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(v),device=device(),dtype=dtype)

def truths(df):
    z=df.label_id.map(dict(zip(LABELS,range(6))))
    require(z.notna().all(),'Unknown six-business label')
    return z.to_numpy(int)

def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()

def contract():
    global _CONTRACT
    p=OUT/'manifests/contract.json'
    m=read(p.with_name('seal.json')); checked(p,m['sha256'],'TD1-contract')
    if _CONTRACT is None: _CONTRACT=read(p)
    checked(PLAN,_CONTRACT['plan_sha256'],'TD1-approved-plan')
    return _CONTRACT

def assets():
    global _ASSETS
    c=contract(); p=OUT/'manifests/frozen-asset-index.json'
    checked(p,c['asset_index_sha256'],'TD1-asset-index')
    if _ASSETS is None: _ASSETS=read(p)['files']
    return _ASSETS

def _authorize_old(p,purpose,columns=None):
    p=Path(p).resolve()
    require(p.is_relative_to(OLD) or p.is_relative_to(PQ2) or p.is_relative_to(ROOT/'eval'),
            'Old asset outside registered roots')
    key=rel(p); require(key in assets(),'Unregistered old asset: '+key)
    name=p.name
    if p.is_relative_to(OLD/'packages'):
        if name.startswith('H-'):
            required='H-query' if name.startswith('H-post') else 'H-score'
            require(purpose==required,'Actual H package outside its capability')
            marker=OUT/('manifests/all-outer-models-seal.json' if required=='H-query' else 'C/predictions/complete.json')
            require(marker.exists() and read(marker).get('passed') is True,'Actual H phase barrier not reached')
        elif name.startswith('source-query-'):
            require('/source/' in key,'Source query task scope changed')
            require(not name.startswith(('source-query-pre','source-query-paired','source-query-connection')),
                    'TD1 does not need query-pre or paired truth')
            require(purpose.startswith('A-') or purpose.startswith('B-'),'Source query used outside diagnostic score')
            if purpose.startswith('B-'):
                require((OUT/'B/models/complete.json').exists(),'B model global seal not reached')
                if name.startswith('source-query-label'):
                    require((OUT/'B/predictions/complete.json').exists(),'B predictions must seal before labels')
    if purpose=='P0-metadata':
        require(columns is not None and not any(v in POS or v in ATOMIC for v in columns),
                'P0 metadata read requested numeric traffic')
    checked(p,assets()[key],purpose)
    return p

def old_read(p,purpose): return read(_authorize_old(p,purpose))
def old_frame(p,purpose,columns=None,filters=None):
    p=_authorize_old(p,purpose,columns)
    d=pd.read_parquet(p,columns=columns,filters=filters)
    event=dict(path=rel(p),purpose=purpose,columns=columns,filters=filters,rows=len(d),
               filtered_before_numeric=filters is not None)
    key=json.dumps(event,sort_keys=True,ensure_ascii=False,default=scalar)
    with _LOCK:
        if key not in _EVENTS: _EVENTS[key]=dict(event,count=0)
        _EVENTS[key]['count']+=1
    return d
def old_artifact(p,purpose='frozen-model'):
    p=_authorize_old(p,purpose)
    return torch.load(p,map_location=device(),weights_only=True)

def package(r,name,purpose,columns=None,filters=None):
    require(name in {'source-pre','source-post','C-post','source-pre-flow'},'Unregistered training package')
    kind=r['kind']
    require((kind=='source' and purpose=='B-train') or
            (kind in {'outer','selection'} and purpose in {'C-train','selection-query'}),
            'Package task/capability mismatch')
    parent=r['parent_role_id'] if kind=='selection' else r['id']
    p=OLD/'packages'/parent/(name+'.parquet')
    meta=old_read(p.with_suffix('.package.json'),'training-metadata')
    require(meta['role_id']==parent and meta['kind']==name,'Training package role/kind changed')
    filt=[] if filters is None else list(filters)
    if kind=='selection' and name!='C-post':
        contents=r['validation_contents'] if purpose=='selection-query' else r['train_contents']
        filt=[('content_id','in',contents)]+filt
    if purpose=='selection-query':
        require(kind=='selection' and name=='source-post','Selection validation accepts source-post only')
    d=old_frame(p,purpose,columns=columns,filters=filt or None)
    if 'protocol' in d:
        require(set(d.protocol)<=({r['target']} if name=='C-post' else set(r['sources'])),
                'Deployment outside permitted package')
    if 'content_id' in d:
        allowed=r['C_contents'] if name=='C-post' else (
            r['validation_contents'] if purpose=='selection-query' else r['train_contents'])
        require(set(d.content_id)<=set(allowed),'Content outside permitted package')
    return d

def budget_start():
    global _CLOCK,_PRIOR,_PILOT_PRIOR,_PILOT
    b=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else {}
    _PRIOR=float(b.get('activity_seconds',0)); _PILOT_PRIOR=float(b.get('pilot_seconds',0))
    _PILOT=not (OUT/'pilot/promotion.json').exists()
    _CLOCK=time.perf_counter()

def elapsed(): return _PRIOR+(time.perf_counter()-_CLOCK if _CLOCK is not None else 0.)
def pilot_elapsed(): return _PILOT_PRIOR+(time.perf_counter()-_CLOCK if _CLOCK is not None and _PILOT else 0.)
def guard():
    require(not STOP.is_set(),'Execution stopped after prior failure')
    if _CLOCK is not None:
        require(elapsed()<28800,'TD1 cumulative 8h activity budget exhausted')
        if _PILOT: require(pilot_elapsed()<3600,'TD1 pilot 1h activity cap exhausted')

def cost_checkpoint(stage='heartbeat'):
    if _CLOCK is None: return
    with _LOCK:
        p=OUT/'cost-ledger.json'; b=read(p) if p.exists() else {'events':[]}
        b.update(activity_seconds=elapsed(),pilot_seconds=pilot_elapsed(),last_unix=time.time())
        b['events'].append(dict(stage=stage,activity_seconds=elapsed(),unix=time.time()))
        write(p,b)

def promote():
    global _PILOT,_PILOT_PRIOR,_PRIOR,_CLOCK
    cost_checkpoint('pilot-promoted'); _PILOT_PRIOR=pilot_elapsed(); _PRIOR=elapsed()
    _CLOCK=time.perf_counter(); _PILOT=False

def progress(name,**fields):
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),
                                  activity_seconds=elapsed(),pilot_seconds=pilot_elapsed(),**fields))
    print(name,fields,flush=True)

def seal(path,files,**meta):
    fs={rel(p):sha(p) for p in dict.fromkeys(map(Path,files))}
    write(path,dict(passed=True,files=fs,**meta)); return read(path)

def verify_seal(path):
    m=read(path); require(m.get('passed') is True,'Endpoint not accepted: '+str(path))
    for p,h in m.get('files',{}).items(): checked(ROOT/p,h,'TD1-endpoint-seal')
    return m

def codecheck():
    p=OUT/'manifests/execution-code.json'
    if not p.exists(): return
    for f,h in read(p)['files'].items(): checked(ROOT/f,h,'TD1-execution-code')

@contextlib.contextmanager
def stage(name):
    configure(); codecheck(); start=time.perf_counter(); progress(name+'_running')
    try:
        guard(); yield; guard()
        write(OUT/'stages'/(name+'.json'),dict(passed=True,seconds=time.perf_counter()-start,
              read_counts=dict(_READS),unique_read_files=len(_FILES)))
        progress(name+'_complete',seconds=time.perf_counter()-start)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(type=type(exc).__name__,
              exception=str(exc),seconds=time.perf_counter()-start,read_counts=dict(_READS),automatic_retry=False))
        progress(name+'_stopped',reason=str(exc)); raise
    finally:
        write(OUT/'audits/access-events'/(name+'.json'),dict(events=list(_EVENTS.values()),
              read_counts=dict(_READS),unique_read_files=_FILES,
              provenance='observed API accesses; no retrospective filling of earlier stages'))
        cost_checkpoint(name)
