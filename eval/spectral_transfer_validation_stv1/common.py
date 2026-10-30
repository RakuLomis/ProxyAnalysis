"""STV1 independent, source-only runtime. Arrow loads before Torch."""
from pathlib import Path
import ast,contextlib,hashlib,json,math,os,shutil,sys,threading,time,types,uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT=Path(os.environ.get('STV1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2]))).resolve()
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/spectral-transfer-validation-stv1/run-01'
DOC=ROOT/'docs/spectral-transfer-validation-stv1'
PLAN=ROOT/'plan/STV1-spectral-transfer-validation-implementation-plan-20261028.md'
RBD=ROOT/'outputs/rff-branch-degradation-rbd1/run-01'
PSD=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
CC=CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
SEEDS=(2026102701,2026102702,2026102703)
KAPPAS=(.25,1.,4.)
RULES=('L','J','F')
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
        'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
REPCOLS=POS=[f'x{i:03d}' for i in range(167)]
MATERIALS=('SRC-RP0','SRC-RG0','RR','S')
READS=[];_CFG=None;_CLOCK=None;_CHECKED={};_LOCK=threading.RLock()

class BudgetStop(RuntimeError):pass
def require(value,message):
    if not bool(value):raise RuntimeError(message)
def fs(path):
    value=str(Path(path).absolute());sep=chr(92);prefix=sep*2+'?'+sep
    if os.name=='nt' and not value.startswith(prefix):value=prefix+'UNC'+sep+value[2:] if value.startswith(sep*2) else prefix+value
    return Path(value)
def rel(path):return fs(path).resolve().relative_to(fs(ROOT).resolve()).as_posix()
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))
def canonical(value):
    if isinstance(value,dict):return {str(k):canonical(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [canonical(v) for v in value]
    if isinstance(value,set):return canonical(sorted(value))
    if isinstance(value,Path):return str(value)
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,np.ndarray):return canonical(value.tolist())
    if torch.is_tensor(value):return value.detach().cpu().tolist()
    return value
def writable(path):
    p=fs(path).resolve()
    require(p.is_relative_to(fs(OUT).resolve()) or p.is_relative_to(fs(DOC).resolve()),'STV1 writes outside independent namespace')
    fs(p.parent).mkdir(parents=True,exist_ok=True);return p
def replace(source,target):
    for i in range(7):
        try:os.replace(fs(source),fs(target));return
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
    require(Path(path).suffix.lower() not in {'.pcap','.pcapng','.cap'},'STV1 cannot scan PCAP')
    digest=hashlib.sha256()
    with fs(path).open('rb') as h:
        for chunk in iter(lambda:h.read(1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()
def digest(value):return value['sha256'] if isinstance(value,dict) else value
digest_value=digest
def checked(path,expected,purpose=''):
    expected=digest(expected);s=fs(path).stat();key=(s.st_size,s.st_mtime_ns,expected)
    if _CHECKED.get(str(path))!=key:require(sha(path)==expected,'STV1 hash mismatch '+purpose+': '+rel(path));_CHECKED[str(path)]=key
    return Path(path)
def seal(path,files,**meta):
    require(not fs(path).exists(),'STV1 accepted receipt immutable')
    write(path,dict(passed=True,files={rel(p):sha(p) for p in files},**meta))
def sealed(path):
    value=read(path);require(value.get('passed') is True,'STV1 unaccepted receipt '+rel(path))
    for p,d in value.get('files',{}).items():checked(ROOT/p,d,'direct seal member')
    return value
def contract():
    global _CFG
    p=OUT/'contract.json';checked(p,read(OUT/'contract-seal.json')['sha256'],'STV1 contract')
    if _CFG is None:_CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'STV1 frozen plan');return _CFG
def guard():
    require(_CLOCK is not None,'STV1 activity clock must precede execution');_CLOCK.guard()
def admission(seconds=0.):guard();_CLOCK.admission(seconds)
def activity():return _CLOCK.activity() if _CLOCK else 0.
def progress(stage,**fields):
    guard()
    for name in ['actual_H_reads','target_U_training_numeric_reads','source_query_pre_reads','query_payload_reads']:
        require(fields.get(name,0)==0,'STV1 forbidden read count in progress '+name)
    require(fields.get('full_experiment_started',False) is False,'STV1 pilot cannot claim full launch')
    value=dict(stage=stage,pid=os.getpid(),activity_seconds=activity(),unix=time.time(),
        actual_H_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0,full_experiment_started=False)
    value.update(canonical(fields));write(OUT/'progress.json',value)
def _numeric_authority(path,expected,purpose):
    guard();key=rel(path);low=key.lower()
    require(not any(v in low for v in ['/heldout-visits/','/full/scored/','/full/predictions/','source-query','source-predictions','/h-post','/h-pre','target-u']),
        'STV1 numeric capability denied: '+key)
    cfg=contract()
    if fs(path).resolve().is_relative_to(fs(OUT).resolve()):
        require('/materials/' in '/'+key or '/models/' in '/'+key,'STV1 unregistered own numerical cache')
    else:require(key in cfg['numeric_inputs'] and digest(cfg['numeric_inputs'][key])==digest(expected),'STV1 missing producer authority '+key)
    checked(path,expected,purpose)
    with _LOCK:READS.append(dict(path=key,sha256=digest(expected),purpose=purpose,actual_H_reads=0,source_query_pre_reads=0))
def load_authenticated_tensor(path,expected,purpose='source frozen tensor'):
    _numeric_authority(path,expected,purpose)
    with fs(path).open('rb') as h:return torch.load(h,map_location=device(),weights_only=True)
def read_authenticated_parquet(path,expected,columns=None,purpose='source training package'):
    _numeric_authority(path,expected,purpose)
    d=ds.dataset(str(fs(path))).to_table(columns=columns).to_pandas()
    return d
def put(path,value,**meta):
    p=writable(path);require(not fs(p).exists(),'STV1 accepted tensor immutable')
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as h:torch.save(value,h);h.flush();os.fsync(h.fileno())
    replace(tmp,p);write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))
def device():return torch.device('cuda:0')
def tensor(value,dtype=torch.float64):return torch.as_tensor(np.asarray(value),device=device(),dtype=dtype) if not torch.is_tensor(value) else value.to(device=device(),dtype=dtype)
def configure():
    require(torch.cuda.is_available(),'STV1 CUDA required; no CPU training fallback')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
def truths(frame):
    v=frame.label_id.map(dict(zip(LABELS,range(6))));require(v.notna().all(),'STV1 unknown business');return v.to_numpy(int)
def token(prefix,value):return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def relative(actual,expected,message,tol=1e-10):
    require(actual.shape==expected.shape,message+' dimensions');e=float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.)) if actual.numel() else 0.
    require(e<=tol,message);return e
