"""PSD1 independent P0/P1 runtime; immutable producers and narrow capabilities.

Pandas and Arrow deliberately load before Torch.  No historic runner is imported.
Actual H and target-U numerical packages have no capability in this namespace.
"""
from pathlib import Path
import ast, contextlib, hashlib, json, math, os, shutil, sys, threading, time, types, uuid
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import torch
import torch.nn.functional as F

ROOT = Path(os.environ.get('PSD1_WORKSPACE_ROOT', str(Path(__file__).resolve().parents[2]))).resolve()
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
DOC = ROOT/'docs/position-shape-discriminative-readout'
PLAN = ROOT/'plan/PSD1-position-shape-discriminative-readout-implementation-plan-20261027.md'
PAD = ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
PCV = ROOT/'outputs/parent-conditional-variation-20261026/run-01'
CMB = ROOT/'outputs/conditional-mean-bias-20261025/run-01'
MGD = ROOT/'outputs/material-gap-diagnosis-20261024/run-01'
GBD = ROOT/'outputs/geometry-bias-direction-20261024/run-01'
MPD = ROOT/'outputs/multimodal-distribution-preservation-20261024/run-01'
PTP = ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
CC1 = ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2 = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
PROTOCOLS = ['shadowsocks', 'vless', 'trojan', 'vmess']
LABELS = ['bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback']
MASKS = {'G0': [2,4], 'G1': [0,3], 'G2': [1,5]}
REPCOLS = POS = [f'x{i:03d}' for i in range(167)]
SEEDS = (2026102701, 2026102702, 2026102703)
KAPPAS = (.25, 1., 4.)
M, ALPHA, D = 8, 1., 32
SEED = 20261027
BASE_MATERIALS = ['P-NONE', 'P-ID', 'P-MARG', 'R-NONE', 'R-ID', 'R-MARG', 'R-LIN-ID', 'R-GT-ID']
LR_ARMS = [v+'-LR' for v in BASE_MATERIALS] + ['RR-LR','S-LR','L-P-OLD-LR']
RFF_ARMS = [v+'-RFF' for v in BASE_MATERIALS] + ['RR-RFF','S-RFF']
ARMS = LR_ARMS + RFF_ARMS
OLD_LR_ARMS = ['P-NONE-LR','P-ID-LR','P-MARG-LR','R-NONE-LR','RR-LR','S-LR','L-P-OLD-LR']
NEW_LR_ARMS = [a for a in LR_ARMS if a not in OLD_LR_ARMS]
HEAD_NAMES = {'LIN':'P-LIN', 'LOCAL4':'P-LOCAL4', 'GT':'P-LOCAL4-GroupTarget'}
READS, _CHECKED, _CFG, _CLOCK = [], {}, None, None
SOURCE_MANIFEST = None
_LOCK = threading.RLock()

class BudgetStop(RuntimeError):
    pass

def require(value, message):
    if not bool(value): raise RuntimeError(message)

def fs(path):
    value = str(Path(path).absolute()); sep = chr(92); prefix = sep*2+'?'+sep
    if os.name == 'nt' and not value.startswith(prefix):
        value = prefix+'UNC'+sep+value[2:] if value.startswith(sep*2) else prefix+value
    return Path(value)

def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()

def read(path):
    return json.loads(fs(path).read_text(encoding='utf-8-sig'))

def scalar(value):
    if isinstance(value, np.generic): return value.item()
    if isinstance(value, Path): return str(value)
    if isinstance(value, set): return sorted(value)
    if torch.is_tensor(value): return value.detach().cpu().tolist()
    raise TypeError(type(value).__name__)

def canonical(value):
    if isinstance(value, dict): return {str(k): canonical(v) for k,v in value.items()}
    if isinstance(value, (list,tuple)): return [canonical(v) for v in value]
    if isinstance(value, (str,int,float,bool)) or value is None: return value
    return canonical(scalar(value))

def writable(path):
    p = Path(path).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC), 'PSD1 write outside independent namespace')
    fs(p.parent).mkdir(parents=True, exist_ok=True)
    return p

def replace(source, target):
    for retry in range(7):
        try: os.replace(fs(source), fs(target)); return
        except PermissionError:
            if retry == 6: raise
            time.sleep(.02*2**retry)

def write(path, value):
    p = writable(path); tmp = p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with _LOCK:
        with fs(tmp).open('w', encoding='utf-8', newline='\n') as handle:
            json.dump(canonical(value), handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
        replace(tmp,p)

def textfile(path, value):
    p = writable(path); tmp = p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    fs(tmp).write_text(value,encoding='utf-8'); replace(tmp,p)

def save(frame, path):
    p = writable(path); tmp = p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as handle: frame.to_parquet(handle,index=False)
    replace(tmp,p)

def sha(path):
    p = Path(path)
    require(p.suffix.lower() not in {'.pcap','.pcapng','.cap'}, 'PSD1 does not access PCAP')
    digest = hashlib.sha256()
    with fs(p).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024*1024),b''): digest.update(chunk)
    return digest.hexdigest()

def digest_value(value):
    return value['sha256'] if isinstance(value,dict) else value

def checked(path, expected, purpose=''):
    p = Path(path); expected = digest_value(expected); st = fs(p).stat()
    key = (st.st_size,st.st_mtime_ns,expected)
    if _CHECKED.get(str(p)) != key:
        require(isinstance(expected,str) and sha(p)==expected, 'PSD1 source digest mismatch '+purpose+': '+rel(p))
        _CHECKED[str(p)] = key
    return p

def contract():
    global _CFG
    p = OUT/'manifests/contract.json'
    checked(p,read(p.with_name('seal.json'))['sha256'],'PSD1 scientific contract')
    if _CFG is None: _CFG = read(p)
    checked(PLAN,_CFG['plan_sha256'],'PSD1 unchanged authorized plan')
    return _CFG

def forbidden(path, *, source_query=False):
    p = Path(path); key = rel(p); name = p.name.lower()
    require('target-u' not in key.lower(), 'PSD1 target-U numerical capability denied')
    require(not (name.startswith('h-') or name.startswith('h_')), 'PSD1 actual H capability denied')
    require('/heldout-visits/' not in ('/'+key.lower()+'/') and '/packages/h/' not in ('/'+key.lower()+'/'),
            'PSD1 actual held-out package capability denied')
    if not source_query:
        require(not ('source-query' in name and p.suffix.lower() not in {'.json'}),
                'PSD1 source query requires sealed narrow capability')
    return key

def old_file(path, purpose='authenticated producer input'):
    p = Path(path); key = forbidden(p)
    cfg = contract(); require(key in cfg['fixed'], 'PSD1 input has no prior producer authority: '+key)
    return checked(p,cfg['fixed'][key],purpose)
certified_old = old_file

def audit_read(path,purpose,**fields):
    key = forbidden(path,source_query=bool(fields.get('source_query_authorized')))
    READS.append(dict(path=key,purpose=purpose,**canonical(fields)))

def artifact(path):
    p = Path(path); forbidden(p)
    if not p.resolve().is_relative_to(OUT):
        old_file(p); old_file(p.with_suffix('.json'),'authenticated tensor metadata')
    meta = read(p.with_suffix('.json')); checked(p,meta['sha256'],'tensor payload')
    audit_read(p,'tensor',sha256=meta['sha256'])
    with fs(p).open('rb') as handle: return torch.load(handle,map_location=device(),weights_only=True)

def put(path,value,**meta):
    p = writable(path); require(not fs(p).exists(),'PSD1 accepted tensor cannot be overwritten: '+rel(p))
    tmp = p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(tmp).open('wb') as handle: torch.save(value,handle); handle.flush(); os.fsync(handle.fileno())
    replace(tmp,p); write(p.with_suffix('.json'),dict(sha256=sha(p),**meta))

def sealed(path,expected=None,field=None):
    p = Path(path); value = read(p); require(value.get('passed') is True,'Unaccepted receipt '+rel(p))
    if expected is not None: require(value.get(field)==expected,'PSD1 receipt field mismatch '+str(field))
    for key,digest in value.get('files',{}).items(): checked(ROOT/key,digest,'direct producer member')
    return value

def seal(path,files,**meta):
    require(not fs(path).exists(),'PSD1 sealed scope immutable: '+rel(path))
    write(path,dict(passed=True,files={rel(p):sha(p) for p in files},**meta))

def device(): return torch.device('cuda:0')
def tensor(value,dtype=torch.float64):
    if torch.is_tensor(value): return value.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(value),device=device(),dtype=dtype)
def configure():
    require(torch.cuda.is_available(),'PSD1 CUDA required; CPU training fallback denied')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
def truths(frame):
    values=frame.label_id.map(dict(zip(LABELS,range(6))))
    require(values.notna().all(),'Unknown business label'); return values.to_numpy(int)
def token(prefix,value): return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def relative(actual,expected,message,tol=1e-10):
    require(actual.shape==expected.shape,message+' shape')
    error=float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.)) if actual.numel() else 0.
    require(error<=tol,message); return error
def activity():
    return _CLOCK.activity() if _CLOCK else (read(OUT/'cost-ledger.json')['activity_seconds'] if (OUT/'cost-ledger.json').exists() else 0.)
pilot_activity=activity
def guard():
    require(_CLOCK is not None,'PSD1 activity clock must precede scientific work'); _CLOCK.guard()
def admission(seconds=0.): guard(); _CLOCK.admission(seconds)
def progress(name,**fields):
    guard(); value=dict(stage=name,unix=time.time(),activity_seconds=activity(),
        full_experiment_started=False,actual_H_reads=0,target_U_training_numeric_reads=0)
    value.update(canonical(fields)); write(OUT/'progress.json',value)
@contextlib.contextmanager
def measure(kind,**fields):
    started=time.perf_counter()
    try: yield
    finally: write(OUT/'timings'/(str(time.time_ns())+'.json'),dict(kind=kind,seconds=time.perf_counter()-started,**fields))
def final_scope(r): return next(s for s in contract()['scope_dag'][r['id']]['heads'] if s['kind']=='final')
def pilot_roles():
    cfg=contract(); lookup={r['id']:r for r in cfg['roles']}
    return [lookup[key] for key in cfg['pilot_role_ids']]
