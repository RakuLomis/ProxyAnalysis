"""PAD1 independent CUDA64 pilot runtime and finite authenticated inputs."""
from pathlib import Path
import ast,contextlib,hashlib,json,math,os,shutil,sys,threading,time,types,uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT=Path(os.environ.get('PAD1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2]))).resolve()
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
DOC=ROOT/'docs/parent-assignment-alignment'
PLAN=ROOT/'plan/PAD1-parent-assignment-alignment-implementation-plan-20261026.md'
PCV=ROOT/'outputs/parent-conditional-variation-20261026/run-01'
CMB=ROOT/'outputs/conditional-mean-bias-20261025/run-01'
GBD=ROOT/'outputs/geometry-bias-direction-20261024/run-01'
PTP=ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
MGD=ROOT/'outputs/material-gap-diagnosis-20261024/run-01'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
REPCOLS=POS=[f'x{i:03d}' for i in range(167)]
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
M=8
ALPHA=1.
SEED=20261026
HEAD_NAMES={'PC-LIN':'P-LIN','PC-LOCAL4':'P-LOCAL4','PC-FOURIER8':'P-FOURIER8',
            'PC-LOCAL4-GT':'P-LOCAL4-GroupTarget','PC-FOURIER8-GT':'P-FOURIER8-GroupTarget'}
HEAD_KINDS=['LIN','LOCAL4','FOURIER8']
POLICIES=['REP1','REP2','REP3',*[f'MIX{i:02d}' for i in range(1,9)],'MARG']
NEW_ARMS=[f'{p}-{h}' for h in HEAD_KINDS for p in POLICIES]
OLD_ARMS=['PP','RR','S','L-P',*[f'ID-{h}' for h in HEAD_KINDS]]
ARMS=OLD_ARMS+NEW_ARMS
MATERIAL_ARMS=NEW_ARMS
PRIMARY=[]
for h in HEAD_KINDS:
    for policy,n in [('REP',3),('MIX',8),('MARG',1)]:
        controls=[f'REP{i}-{h}' for i in range(1,4)] if policy=='REP' else (
            [f'MIX{i:02d}-{h}' for i in range(1,9)] if policy=='MIX' else [f'MARG-{h}'])
        PRIMARY.append(dict(name=f'ID-{h}-mean-{policy}',terms={f'ID-{h}':1.,**{k:-1./n for k in controls}}))
READS=[]
_CHECKED={}
_CFG=None
_LOCK=threading.RLock()
_CLOCK=None
SOURCE_MANIFEST=None

class BudgetStop(RuntimeError):pass
def require(ok,message):
    if not bool(ok):raise RuntimeError(message)
def fs(p):
    value=str(Path(p).absolute());sep=chr(92);prefix=sep*2+'?'+sep
    if os.name=='nt' and not value.startswith(prefix):
        value=prefix+'UNC'+sep+value[2:] if value.startswith(sep*2) else prefix+value
    return Path(value)
def rel(p):return Path(p).resolve().relative_to(ROOT).as_posix()
def read(p):return json.loads(fs(p).read_text(encoding='utf-8-sig'))
def scalar(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,Path):return str(v)
    if isinstance(v,set):return sorted(v)
    if torch.is_tensor(v):return v.detach().cpu().tolist()
    raise TypeError(type(v).__name__)
def canonical(v):
    if isinstance(v,dict):return {str(k):canonical(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):return [canonical(x) for x in v]
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    return canonical(scalar(v))
def writable(p):
    p=Path(p).resolve();require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'PAD1 writes outside new namespace')
    fs(p.parent).mkdir(parents=True,exist_ok=True);return p
def replace(a,b):
    for k in range(7):
        try:os.replace(fs(a),fs(b));return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def write(p,value):
    p=writable(p);temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with _LOCK:
        with fs(temp).open('w',encoding='utf-8',newline='\n') as h:
            json.dump(canonical(value),h,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False);h.write('\n')
            h.flush();os.fsync(h.fileno())
        replace(temp,p)
def textfile(p,value):
    p=writable(p);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    fs(tmp).write_text(value,encoding='utf-8');replace(tmp,p)
def save(df,p):
    p=writable(p);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as h:df.to_parquet(h,index=False)
    replace(tmp,p)
def sha(p):
    p=Path(p);require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'PAD1 PCAP unavailable')
    h=hashlib.sha256()
    with fs(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def checked(p,digest,purpose=''):
    p=Path(p);s=fs(p).stat();key=(s.st_size,s.st_mtime_ns,digest)
    if _CHECKED.get(str(p))!=key:
        require(sha(p)==digest,'PAD1 input hash mismatch '+purpose+': '+rel(p));_CHECKED[str(p)]=key
    return p
def contract():
    global _CFG
    p=OUT/'manifests/contract.json';checked(p,read(p.with_name('seal.json'))['sha256'],'PAD1 contract')
    if _CFG is None:_CFG=read(p)
    checked(PLAN,_CFG['plan_sha256'],'PAD1 frozen plan');return _CFG
def old_file(p,purpose='certified frozen input'):
    p=Path(p);key=rel(p)
    require('H-' not in p.name and 'target-U' not in key and 'source-query' not in p.name,'PAD1 pilot has no actual H or target-U capability')
    fixed=contract()['fixed'];require(key in fixed,'PAD1 unregistered input: '+key)
    return checked(p,fixed[key],purpose)
certified_old=old_file
def audit_read(p,purpose,**meta):
    key=rel(p);require('H-' not in Path(p).name and 'target-U' not in key,'PAD1 forbidden pilot read')
    READS.append(dict(path=key,purpose=purpose,**meta))
def artifact(p):
    p=Path(p)
    if not p.resolve().is_relative_to(OUT):
        old_file(p);old_file(p.with_suffix('.json'),'frozen tensor metadata')
    m=read(p.with_suffix('.json'));checked(p,m['sha256'],'tensor payload')
    audit_read(p,'tensor',sha256=m['sha256'])
    with fs(p).open('rb') as h:return torch.load(h,map_location=device(),weights_only=True)
def put(p,v,**meta):
    p=writable(p);require(not fs(p).exists(),'PAD1 accepted payload cannot be overwritten: '+rel(p))
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as h:torch.save(v,h);h.flush();os.fsync(h.fileno())
    replace(tmp,p);write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))
def sealed(p):
    p=Path(p);require(fs(p).exists(),'Missing complete receipt: '+rel(p));d=read(p)
    require(d.get('passed') is True,'Unaccepted complete receipt: '+rel(p))
    for k,v in d.get('files',{}).items():checked(ROOT/k,v,'complete producer member')
    return d
def seal(p,files,**meta):
    require(not fs(p).exists(),'PAD1 complete scope immutable')
    write(p,dict(passed=True,files={rel(q):sha(q) for q in files},**meta))
def device():return torch.device('cuda:0')
def tensor(v,dtype=torch.float64):
    if torch.is_tensor(v):return v.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(v),device=device(),dtype=dtype)
def configure():
    require(torch.cuda.is_available(),'PAD1 requires CUDA; CPU training fallback prohibited')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
def truths(df):
    y=df.label_id.map(dict(zip(LABELS,range(6))));require(y.notna().all(),'Unknown business label');return y.to_numpy(int)
def token(prefix,v):return hashlib.sha256((prefix+str(v)).encode()).hexdigest()
def relative(a,b,message,tol=1e-10):
    require(a.shape==b.shape,message+' shape')
    error=float((a-b).abs().max()/b.abs().max().clamp_min(1.)) if a.numel() else 0.
    require(error<=tol,message);return error
def activity():return _CLOCK.activity() if _CLOCK else (read(OUT/'cost-ledger.json')['activity_seconds'] if (OUT/'cost-ledger.json').exists() else 0.)
pilot_activity=activity
def guard():
    require(_CLOCK is not None,'PAD1 accounting clock must start before scientific work');_CLOCK.guard()
def admission(seconds=0.):guard();_CLOCK.admission(seconds)
def progress(name,**fields):
    guard();value=dict(stage=name,unix=time.time(),activity_seconds=activity(),
        full_experiment_started=False,H_reads=0,target_U_training_numeric_reads=0)
    value.update(fields);write(OUT/'progress.json',value)
@contextlib.contextmanager
def measure(kind,**meta):
    t=time.perf_counter()
    try:yield
    finally:write(OUT/'timings'/(str(time.time_ns())+'.json'),dict(kind=kind,seconds=time.perf_counter()-t,**meta))
def role_scopes(r):return contract()['scope_dag'][r['id']]['heads']
def final_scope(r):return next(s for s in role_scopes(r) if s['kind']=='final')
def pilot_scopes(r):
    ss=role_scopes(r)
    return [next(s for s in ss if s['kind']=='content' and s['index']==0),
            min((s for s in ss if s['kind']=='business'),key=lambda s:s['index'])]
def pilot_roles():return [r for r in contract()['roles'] if r['id'] in contract()['pilot_role_ids']]


