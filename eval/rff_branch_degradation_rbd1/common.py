"""Independent RBD1 pilot; metadata/Arrow load before Torch; no H reader."""
from pathlib import Path
import ast,contextlib,hashlib,json,math,os,shutil,sys,threading,time,types,uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT=Path(os.environ.get('RBD1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2]))).resolve()
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/rff-branch-degradation-rbd1/run-01'
DOC=ROOT/'docs/rff-branch-degradation-rbd1'
PSD=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
PLAN=ROOT/'plan/RBD1-RFF-branch-degradation-diagnostic-implementation-plan-20261027.md'
SEEDS=(2026102701,2026102702,2026102703)
KAPPAS=(.25,1.,4.)
MATERIALS=['P-NONE','P-ID','P-MARG','R-NONE','R-ID','R-MARG','R-LIN-ID','R-GT-ID','RR','S']
TRAIN_MATERIALS=['R-NONE','R-ID','RR','S']
RULES=('LOCK','RF167')
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
        'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
READS=[];_CFG=None;_CLOCK=None;_CHECKED={};_LOCK=threading.RLock()

class BudgetStop(RuntimeError):pass
def require(v,message):
    if not bool(v):raise RuntimeError(message)
def fs(path):
    value=str(Path(path).absolute());sep=chr(92);prefix=sep*2+'?'+sep
    if os.name=='nt' and not value.startswith(prefix):value=prefix+'UNC'+sep+value[2:] if value.startswith(sep*2) else prefix+value
    return Path(value)
def rel(path):return Path(path).resolve().relative_to(ROOT).as_posix()
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))
def canonical(v):
    if isinstance(v,dict):return {str(k):canonical(a) for k,a in v.items()}
    if isinstance(v,(list,tuple)):return [canonical(a) for a in v]
    if isinstance(v,set):return canonical(sorted(v))
    if isinstance(v,Path):return str(v)
    if isinstance(v,np.generic):return v.item()
    if torch.is_tensor(v):return v.detach().cpu().tolist()
    return v
def writable(path):
    p=Path(path).resolve();require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'RBD1 writes outside independent output')
    fs(p.parent).mkdir(parents=True,exist_ok=True);return p
def replace(src,dest):
    for i in range(7):
        try:os.replace(fs(src),fs(dest));return
        except PermissionError:
            if i==6:raise
            time.sleep(.02*2**i)
def write(path,value):
    with _LOCK:
        p=writable(path);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
        with fs(tmp).open('w',encoding='utf-8',newline='\n') as h:
            json.dump(canonical(value),h,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False);h.write('\n');h.flush();os.fsync(h.fileno())
        replace(tmp,p)
def textfile(path,value):
    p=writable(path);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp');fs(tmp).write_text(value,encoding='utf-8');replace(tmp,p)
def save(frame,path):
    p=writable(path);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as h:frame.to_parquet(h,index=False)
    replace(tmp,p)
def sha(path):
    require(Path(path).suffix.lower() not in {'.pcap','.pcapng','.cap'},'RBD1 cannot scan PCAP')
    h=hashlib.sha256()
    with fs(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def digest(v):return v['sha256'] if isinstance(v,dict) else v
def checked(path,expected,purpose=''):
    expected=digest(expected);p=Path(path);st=fs(p).stat();key=(st.st_size,st.st_mtime_ns,expected)
    if _CHECKED.get(str(p))!=key:require(sha(p)==expected,'RBD1 hash mismatch '+purpose+': '+rel(p));_CHECKED[str(p)]=key
    return p
def sealed(path):
    m=read(path);require(m.get('passed') is True,'RBD1 unaccepted receipt '+rel(path))
    for p,d in m.get('files',{}).items():checked(ROOT/p,d,'direct sealed member')
    return m
def seal(path,files,**meta):
    require(not fs(path).exists(),'RBD1 accepted receipt immutable')
    write(path,dict(passed=True,files={rel(p):sha(p) for p in files},**meta))
def contract():
    global _CFG
    p=OUT/'contract.json';checked(p,read(OUT/'contract-seal.json')['sha256'],'RBD1 authorization')
    if _CFG is None:_CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'RBD1 frozen plan');return _CFG
def forbidden(path):
    key=rel(path);low=key.lower();name=Path(path).name.lower()
    require('target-u' not in low and not name.startswith(('h-','h_')),'RBD1 H/target-U pilot capability denied')
    require('/full/predictions/' not in low and '/full/scored/' not in low and '/heldout-visits/' not in low,
        'RBD1 pilot denies all actual H numerical derivatives')
    require('source-query' not in name,'RBD1 pilot uses sealed source scores, not query packages')
    return key
def old_file(path,purpose='certified existing RBD1 input'):
    key=forbidden(path);cfg=contract();require(key in cfg['fixed'],'RBD1 input lacks certified producer '+key)
    checked(path,cfg['fixed'][key],purpose);READS.append(dict(path=key,purpose=purpose,sha256=digest(cfg['fixed'][key])))
    return Path(path)
def load_tensor(path,purpose='frozen training/model tensor'):
    guard();path=Path(path);old_file(path,purpose);side=path.with_suffix('.json');old_file(side,'tensor metadata')
    meta=read(side);require(meta['sha256']==sha(path),'RBD1 tensor sidecar identity')
    with fs(path).open('rb') as h:return torch.load(h,map_location=device(),weights_only=True)
def put(path,value,**meta):
    p=writable(path);require(not fs(p).exists(),'RBD1 accepted model cannot be overwritten')
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as h:torch.save(value,h);h.flush();os.fsync(h.fileno())
    replace(tmp,p);write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))
def device():return torch.device('cuda:0')
def tensor(x,dtype=torch.float64):return torch.as_tensor(x,device=device(),dtype=dtype) if not torch.is_tensor(x) else x.to(device=device(),dtype=dtype)
def configure():
    require(torch.cuda.is_available(),'RBD1 CUDA is required');torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
def guard():require(_CLOCK is not None,'RBD1 activity clock must precede scientific work');_CLOCK.guard()
def admission(seconds=0.):guard();_CLOCK.admission(seconds)
def activity():return _CLOCK.activity() if _CLOCK else 0.
def progress(stage,**fields):
    guard();write(OUT/'progress.json',dict(stage=stage,activity_seconds=activity(),unix=time.time(),full_experiment_started=False,
        actual_H_reads=0,target_U_training_numeric_reads=0,**canonical(fields)))
@contextlib.contextmanager
def measure(kind,**fields):
    start=time.perf_counter()
    try:yield
    finally:write(OUT/'timings'/(str(time.time_ns())+'.json'),dict(kind=kind,seconds=time.perf_counter()-start,**fields))
def relative(actual,expected,message,tol=1e-10):
    require(actual.shape==expected.shape,message+' dimensions');err=float((actual-expected).abs().max()/expected.abs().max().clamp_min(1)) if actual.numel() else 0.
    require(err<=tol,message);return err
