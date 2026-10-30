"""GBD1 isolated, read-only-parent runtime and bounded execution accounting."""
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

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/geometry-bias-direction-20261024/run-01'
DOC = ROOT/'docs/geometry-bias-direction'
PLAN = ROOT/'plan/GBD1-geometry-bias-direction-unbinding-implementation-plan-20261024.md'
MPD = ROOT/'outputs/multimodal-distribution-preservation-20261024/run-01'
PTP = ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
CC1 = ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2 = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
PROTOCOLS = ['shadowsocks','vless','trojan','vmess']
LABELS = ['bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback']
MASKS = {'G0':[2,4], 'G1':[0,3], 'G2':[1,5]}
REPCOLS = [f'x{i:03d}' for i in range(167)]
ARMS = [f'{m}-{l}-{g}-{p}' for m in ['P','G','Post'] for l in ['ONE','CONTENT'] for g in ['M','E'] for p in ['F','B5']]
ARMS += ['P-ONE-M-B1','P-ONE-M-SB6','P-ONE-E-SB6','P-FULL-LR','G-FULL-LR','Post-FULL-LR','S','L-P']
def _contrast(name,terms): return dict(name=name,terms=terms)
CONTRAST_FAMILIES = {
    'mechanism': [
        _contrast('intercept',{'P-ONE-M-B5':1,'P-ONE-M-F':-1}),
        _contrast('geometry-fixed',{'P-ONE-E-F':1,'P-ONE-M-F':-1}),
        _contrast('geometry-free-bias',{'P-ONE-E-B5':1,'P-ONE-M-B5':-1}),
        _contrast('geometry-bias-interaction',{'P-ONE-E-B5':1,'P-ONE-E-F':-1,'P-ONE-M-B5':-1,'P-ONE-M-F':1}),
        _contrast('scale',{'P-ONE-M-SB6':1,'P-ONE-M-B5':-1}),
        _contrast('directions',{'P-FULL-LR':1,'P-ONE-M-SB6':-1})],
    'business': [
        _contrast('vs-S',{'P-ONE-E-B5':1,'S':-1}),
        _contrast('vs-Post',{'P-ONE-E-B5':1,'Post-ONE-E-B5':-1}),
        _contrast('vs-G',{'P-ONE-E-B5':1,'G-ONE-E-B5':-1})]
}
READS = []
_CHECKED = {}
_CFG = None
_PARENT = None
_CLOCK = None
_MODE = 'pilot'
_LOCK = threading.RLock()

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
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'GBD1 PCAP reads forbidden')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def checked(p,digest,purpose=''):
    p=Path(p); s=p.stat(); signature=(s.st_size,s.st_mtime_ns,digest)
    if _CHECKED.get(str(p))!=signature:
        require(sha(p)==digest,'GBD1 hash mismatch '+purpose+': '+rel(p)); _CHECKED[str(p)]=signature
    return p

def writable(p):
    p=Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'GBD1 write outside new roots')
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
    p=writable(p); require(not p.exists(),'Accepted GBD1 tensor immutable: '+rel(p))
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp'); torch.save(value,tmp); replace(tmp,p)
    write(p.with_suffix('.json'),dict(sha256=sha(p),**fields))

def audit_read(p,purpose,**fields):
    READS.append(dict(path=rel(p),purpose=purpose,**fields))

def contract():
    global _CFG
    p=OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'GBD1 contract')
    if _CFG is None: _CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'GBD1 plan')
    return _CFG

def parent_contract():
    global _PARENT
    p=PTP/'manifests/contract.json'
    checked(p,read(PTP/'manifests/seal.json')['sha256'],'PTP1 contract seal')
    if _PARENT is None: _PARENT=read(p)
    return _PARENT

def old_file(p,purpose='historical input'):
    p=Path(p); fixed=contract()['fixed']; key=rel(p)
    require(key in fixed,'GBD1 unregistered historical input: '+key)
    checked(p,fixed[key],purpose)
    return p

def parent_marker(p):
    p=old_file(p,'parent completion receipt'); m=read(p)
    require(m.get('passed') is True,'Unaccepted parent receipt: '+rel(p))
    for key,val in m.get('files',{}).items():
        digest=val['sha256'] if isinstance(val,dict) else val
        require(contract()['fixed'].get(key)==digest,'Parent receipt inventory conflict: '+key)
    audit_read(p,'parent-completion-metadata')
    return m

def parent_artifact(p):
    p=old_file(p,'parent tensor'); meta=read(old_file(p.with_suffix('.json'),'parent tensor metadata'))
    require(meta['sha256']==contract()['fixed'][rel(p)],'Parent tensor sidecar mismatch')
    audit_read(p,'parent-authorized-tensor',sha256=meta['sha256'])
    return torch.load(p,map_location=device(),weights_only=True)

def artifact(p):
    p=Path(p)
    if not p.resolve().is_relative_to(OUT): return parent_artifact(p)
    meta=read(p.with_suffix('.json')); checked(p,meta['sha256'],'GBD1 tensor')
    return torch.load(p,map_location=device(),weights_only=True)

def configure():
    require(torch.cuda.is_available(),'GBD1 requires CUDA; no CPU fallback')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
def device(): return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):
    if torch.is_tensor(x): return x.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(x),device=device(),dtype=dtype)
def truths(d):
    a=d.label_id.map(dict(zip(LABELS,range(6)))); require(not a.isna().any(),'Unknown business label')
    return a.to_numpy(int)

def sealed(marker,expected=None,field=None):
    p=Path(marker); require(p.exists(),'Missing producer barrier: '+rel(p)); m=read(p)
    require(m.get('passed') is True,'Producer barrier not accepted')
    for key,digest in m.get('files',{}).items(): checked(ROOT/key,digest,'GBD1 producer file')
    if expected is not None:
        actual=m.get(field) if field is not None else m.get('endpoints',m.get('rows'))
        require(actual==expected,'Producer barrier count mismatch'+(' field='+field if field else ''))
    return m

def seal(marker,files,**fields):
    require(not Path(marker).exists(),'GBD1 completed scope immutable')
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
def guard():
    require(activity()<28800,'GBD1 eight-hour cumulative activity budget exhausted')
    if _MODE=='pilot': require(pilot_activity()<3600,'GBD1 one-hour cumulative pilot exhausted')
    require(not (OUT/'STOP').exists(),'Explicit GBD1 STOP marker')
def progress(name,**fields):
    result=dict(stage=name,unix=time.time(),activity_seconds=activity(),pilot_seconds=pilot_activity())
    result.update(fields)
    write(OUT/'progress.json',result)

def codecheck():
    p=OUT/'manifests/execution-code-active.json'
    if p.exists():
        a=read(p); m=read(checked(ROOT/a['path'],a['sha256'],'active GBD1 source'))
        for k,v in m['files'].items(): checked(ROOT/k,v,'frozen GBD1 source')

def freeze_code(reason=None):
    old=OUT/'manifests/execution-code-active.json'
    files={rel(p):sha(p) for p in sorted(CODE.glob('*.py'))}
    if old.exists():
        prior=read(old); oldfiles=read(ROOT/prior['path'])['files']
        if files==oldfiles: return
        require(reason is not None,'Source change requires explicit engineering revision reason')
    key='code-'+str(time.time_ns()); snapshot=OUT/'source-snapshot'/key
    for p in CODE.glob('*.py'): shutil.copyfile(p,writable(snapshot/p.name))
    p=OUT/'manifests'/(key+'.json')
    write(p,dict(files=files,reason=reason or 'Initial GBD1 implementation',contract_sha256=sha(OUT/'manifests/contract.json'),previous=read(old) if old.exists() else None))
    write(old,dict(path=rel(p),sha256=sha(p)))

@contextlib.contextmanager
def stage(name):
    global _CLOCK
    require(_CLOCK is None,'Nested GBD1 activity stage'); codecheck()
    marker=OUT/'stages'/(name+'.json'); require(not marker.exists(),'Completed stage immutable')
    _CLOCK=time.perf_counter(); READS.clear(); status='stopped'; progress(name+'_running')
    try:
        guard(); yield; guard(); status='complete'
    except BaseException as exc:
        write(OUT/'stops'/(name+'-'+str(time.time_ns())+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,activity_seconds=activity(),old_results_preserved=True))
        progress(name+'_stopped',error=str(exc)); raise
    finally:
        elapsed=time.perf_counter()-_CLOCK
        p=OUT/'access-logs'/(name+'-'+str(time.time_ns())+'.json')
        write(p,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,target_U_training_allowed=False))
        lp=OUT/'cost-ledger.json'; ledger=read(lp) if lp.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
        ledger['activity_seconds']+=elapsed
        if _MODE=='pilot': ledger['pilot_seconds']+=elapsed
        receipt=dict(stage=name,status=status,seconds=elapsed,mode=_MODE,access_log=rel(p),access_sha256=sha(p),unix=time.time())
        ledger['stages'].append(receipt); write(lp,ledger); _CLOCK=None
        if status=='complete': write(marker,dict(passed=True,**receipt))
        progress(name+'_'+status)


# The inherited dimension-generic numeric extractor consumes this binding.
certified_old = old_file

