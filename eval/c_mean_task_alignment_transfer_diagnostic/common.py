"""DI1 bounded, read-only source capabilities. No training runtime is imported."""
import time
BOOT = float(__import__('os').environ.get('DI1_BOOT', time.perf_counter()))
from pathlib import Path
import ast
import hashlib
import json
import os
import sys
import threading
from collections import Counter
sys.dont_write_bytecode = True
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OLD = ROOT/'outputs/context-conditional-channel-20261019/run-01'
TD1 = ROOT/'outputs/task-distortion-cross-readout-20261020/run-01'
PQ2 = ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
LEGACY = ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
SCI = ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
CR1 = ROOT/'outputs/c-mean-task-alignment-20261020/closeout-cr1-01'
OUT = ROOT/'outputs/c-mean-task-alignment-transfer-diagnostic-20261021/run-01'
DOC = ROOT/'docs/c-mean-task-alignment/DI1'
PLAN = ROOT/'plan/CMA1-DI1-task-feedback-transfer-diagnostic-plan-20261021.md'
POS = [f'Z167-POS_x{i:03d}' for i in range(167)]
ATOMIC = [f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
FEATURES = ['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
META = ['visit_token','protocol','content_id','label_id']
LABELS = ['bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback']
MASKS = {'G0':[2,4],'G1':[0,3],'G2':[1,5]}
PROTOCOLS = ['shadowsocks','vless','trojan','vmess']
_CONTRACT = None
_ASSETS = {}
_SHA_CACHE = {}
_FILES = {}
_READS = Counter()
_EVENTS = []
_PHASE = 'D0'
_PROMOTED = False
_LAST_LEDGER = 0.
_MODEL_CACHE = {}
_DERIVED = {}
_LOCK = threading.RLock()


class SafeStop(RuntimeError):
    pass


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('DI1: '+message)


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def encoded(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False, default=lambda x: x.item() if isinstance(x,np.generic)
                      else str(x) if isinstance(x,Path) else x.detach().cpu().tolist()
                      if isinstance(x,torch.Tensor) else (_ for _ in ()).throw(TypeError(type(x).__name__))).encode('utf-8')


def elapsed():
    return time.perf_counter()-BOOT


def write(p, value):
    p = Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC), 'Write outside new DI1 roots')
    p.parent.mkdir(parents=True, exist_ok=True)
    temporary = p.with_name(p.name+f'.{os.getpid()}.tmp')
    with temporary.open('wb') as stream:
        stream.write(encoded(value)+b'\n'); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary,p)


def save(df,p):
    p = Path(p).resolve()
    require(p.is_relative_to(OUT), 'Parquet write outside DI1')
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+f'.{os.getpid()}.tmp')
    df.to_parquet(tmp,index=False); os.replace(tmp,p)


def ledger(stage):
    global _LAST_LEDGER
    write(OUT/'cost-ledger.json',dict(activity_seconds=elapsed(),pilot_activity_seconds=min(elapsed(),600.)
        if not _PROMOTED else _PILOT_FINISHED,stage=stage,phase=_PHASE,pid=os.getpid(),
        pilot_cap_seconds=600.,diagnostic_cap_seconds=3600.,promoted=_PROMOTED,
        new_fits=0,parameter_updates=0,new_H_predictions=0,original_H_pre_reads=0,
        target_U_training_numeric_reads=0,exit_tail_not_exact=True))
    _LAST_LEDGER=elapsed()


def guard():
    limit=3600. if _PROMOTED else 600.
    if elapsed()>=limit-60.:
        raise SafeStop(f'Finite activity reserve reached: phase={_PHASE}, limit={limit}')
    if elapsed()-_LAST_LEDGER>5:
        ledger('heartbeat')


def progress(name,**fields):
    write(OUT/'progress.json',dict(fields,stage=name,phase=_PHASE,activity_seconds=elapsed(),
                                  pid=os.getpid(),unix=time.time()))
    ledger(name)
    print(json.dumps(dict(fields,stage=name,activity_seconds=elapsed()),ensure_ascii=False),flush=True)


def phase(name):
    global _PHASE
    _PHASE=name
    guard(); progress(name+'_running')


def promote(estimate):
    global _PROMOTED,_PILOT_FINISHED
    require(not _PROMOTED and elapsed()<600, 'Pilot promotion invalid')
    require(estimate['conservative_total_seconds']<=3600, 'Conservative diagnostic budget exceeds1h')
    _PILOT_FINISHED=elapsed(); _PROMOTED=True
    write(OUT/'engineering/promotion.json',dict(estimate,passed=True,pilot_seconds=_PILOT_FINISHED))
    progress('pilot_promoted')


def _path(p):
    p=Path(p).resolve()
    require(p.is_relative_to(ROOT), 'Read outside workspace')
    require('Datasets' not in p.parts and p.suffix.lower() not in {'.pcap','.pcapng','.cap'},
            'Native data access forbidden')
    require(not p.name.startswith(('H-','target-U','U-training')), 'All actual H packages/U-training forbidden')
    return p


def sha(p):
    guard(); p=_path(p); stat=p.stat(); signature=(stat.st_size,stat.st_mtime_ns)
    key=rel(p)
    if key in _SHA_CACHE and _SHA_CACHE[key][0]==signature:
        return _SHA_CACHE[key][1]
    h=hashlib.sha256()
    with p.open('rb') as stream:
        for data in iter(lambda:stream.read(4*1024*1024),b''):
            guard(); h.update(data)
    digest=h.hexdigest()
    if key in _FILES: require(_FILES[key]==digest,'Consumed file changed: '+key)
    _SHA_CACHE[key]=(signature,digest)
    return digest


def _event(p,purpose,**fields):
    _READS[purpose]+=1
    _EVENTS.append(dict(path=rel(p),purpose=purpose,phase=_PHASE,**fields))


def checked(p,expected,purpose):
    p=_path(p)
    require(sha(p)==expected,'SHA mismatch: '+rel(p))
    _FILES[rel(p)]=expected
    _event(p,purpose)
    return p


def _register(files):
    for name,h in files.items():
        require(name not in _ASSETS or _ASSETS[name]==h,'Conflicting source SHA: '+name)
        _ASSETS[name]=h


def _json(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def read_json(p):
    p=_path(p); key=rel(p)
    require(p.suffix=='.json','read_json schema')
    if p.is_relative_to(OUT): return _json(p)
    require(key in _ASSETS,'Metadata not in frozen registry: '+key)
    checked(p,_ASSETS[key],'metadata')
    value=_json(p)
    if isinstance(value,dict) and isinstance(value.get('files'),dict):
        _register({k:v for k,v in value['files'].items() if isinstance(v,str) and len(v)==64})
    return value


def contract():
    require(_CONTRACT is not None,'Source contract not initialized')
    return _CONTRACT


def reused(r):
    c=contract()
    return r['id'] in set(c['pilot_source_ids'])|set(c['pilot_role_ids'])


def material_root(r):
    return LEGACY if reused(r) else SCI


def _role(r):
    c=contract(); members={v['id']:v for v in c['source_tasks']+c['roles']}
    require(r.get('id') in members and r==members[r['id']],'Caller changed frozen role/C/U scope')


def _read_frame(p,purpose,columns=None,**event):
    p=_path(p); key=rel(p)
    require(key in _ASSETS,'Frame not registered: '+key)
    checked(p,_ASSETS[key],purpose)
    _event(p,purpose+'-projection',columns=columns,**event)
    return pd.read_parquet(p,columns=columns)


def read_package(r,name,columns=None):
    _role(r)
    require(name in {'source-post','source-pre','C-post'},'Forbidden training package')
    require(columns is not None and set(columns)<=set(META+POS),'Training columns changed')
    p=OLD/'packages'/r['id']/(name+'.parquet')
    meta=read_json(p.with_suffix('.package.json'))
    require(meta['role_id']==r['id'] and meta['kind']==name,'Training package identity')
    d=_read_frame(p,'training:'+name,columns)
    if 'content_id' in d:
        require(set(d.content_id)==set(r['C_contents'] if name=='C-post' else r['train_contents']),
                'Training content permission changed')
    if 'protocol' in d:
        require(set(d.protocol)==({r['target']} if name=='C-post' else set(r['sources'])),
                'Forbidden target deployment training values')
    require(len(d)==((48 if r['kind']=='source' else 64) if name=='C-post' else
                      (144 if r['kind']=='source' else 288)),'Training visit count changed')
    return d


def query(r,side):
    _role(r)
    require(r['kind']=='source' and side in {'pre','post'},'Only original source query replay allowed')
    require(_PHASE in {'P1','D1'},'Query features outside frozen replay phase')
    require(read_json(SCI/'manifests/all-models-seal.json')['passed'] is True and
            read_json(SCI/'source/predictions/complete.json')['passed'] is True,
            'Original global barriers absent')
    columns=['visit_id','content_token','local_visit',*ATOMIC] if side=='pre' else ['visit_id',*POS]
    p=OLD/'packages'/r['id']/('source-query-'+side+'.parquet')
    d=_read_frame(p,'source-query-'+side,columns)
    require(d.visit_id.nunique()==24,'Source query coverage')
    return d


def model_path(r,arm):
    _role(r)
    if arm=='P-Align': return SCI/'models'/r['kind']/r['id']/'P-Align.pt'
    if r['kind']=='source':
        if arm=='S': return OLD/'models/probe'/r['id']/'S.pt'
        require(arm in {'R','P','L-P'},'Source model not allowed')
        return TD1/'B/models'/r['id']/('R' if arm=='R' else 'P')/'LR.pt'
    require(arm in {'S','P','L-P'},'Outer model not allowed')
    return (PQ2 if arm=='S' else OLD)/'models/outer'/r['id']/(
        'Z167-POS-S.pt' if arm=='S' else 'CC-P-V.pt')


def load_model(r,arm):
    p=model_path(r,arm); meta=read_json(p.with_suffix('.json'))
    require(meta['optimizer']['accepted'],'Unaccepted frozen model')
    checked(p,meta['sha256'],'frozen-model')
    model=torch.load(p,map_location=device(),weights_only=True)
    for key,shape in [('weight',(6,167)),('bias',(6,)),('mu',(167,)),('scale',(167,))]:
        require(model[key].shape==shape and model[key].dtype==torch.float64 and
                model[key].is_cuda and torch.isfinite(model[key]).all(),'Frozen model tensor schema')
    require((model['scale']>0).all(),'Nonpositive frozen model scale')
    return model


def read_views(r,kind,aligned=False):
    _role(r)
    require(kind=='P','DI1 does not add G inference/material work')
    if aligned:
        base=material_root(r)
        marker=read_json(base/'materials'/r['kind']/r['id']/'complete.json')
        record=next(v for v in marker['materials'] if v['arm']=='P-Align')
        p=base/'training-views'/r['kind']/r['id']/'P-Align.parquet'
        require(record['training_views']==rel(p),'PA training material path changed')
    else:
        p=(TD1/'B/training-views' if r['kind']=='source' else OLD/'views')/r['id']/'CC-P-V.parquet'
    sidecar=p.with_suffix('.json')
    if aligned and rel(sidecar) not in _ASSETS:
        # Current bytes are not re-labelled as historically file-hash sealed.
        # The accepted material/model fingerprint is the independent authority.
        require(not reused(r) and record['training_views']==rel(p),
                'Unregistered derived material capability')
        checked(sidecar,sha(sidecar),'observed-derived-sidecar-not-historically-hashed')
        meta=_json(sidecar)
        require(meta['arm']=='P-Align' and meta['kind']==r['kind'] and meta['key']==r['id'] and
                meta['delta']==record['delta'],'Derived provenance differs from original material seal')
        _DERIVED[r['id']]=dict(path=rel(p),sidecar=rel(sidecar),
            historical_individual_file_hash_sealed=False,
            expected_training_fingerprint=record['training_fingerprint'],
            exact_material_fingerprint_verified=False)
    else:
        meta=read_json(sidecar)
    require(meta.get('role_id',meta.get('task_id'))==r['id'] and meta['M']==8 and
            meta['seed']==20261019 and meta['purpose']=='classification-train',
            'Training view purpose/membership mismatch')
    checked(p,meta['sha256'],'frozen-training-views')
    d=pd.read_parquet(p,columns=META+['view']+POS)
    require(len(d)==(144 if r['kind']=='source' else 288)*8 and
            not d.duplicated(['visit_token','view']).any(),'Training view count/keys')
    return d


def confirm_material(r,materials):
    if r['id'] in _DERIVED:
        rows=materials[materials.material.eq('P-Align')]
        require(len(rows)==1 and rows.exact_fingerprint.all() and
                rows.training_fingerprint.iloc[0]==_DERIVED[r['id']]['expected_training_fingerprint'],
                'Derived material lacks original sealed fingerprint authentication')
        _DERIVED[r['id']]['exact_material_fingerprint_verified']=True


def pool(r,fold=None):
    _role(r)
    if fold is None:
        folder=OLD/'kernels'/r['id']/'P'
    else:
        require(fold in range(4),'Unregistered C fold')
        base=LEGACY if reused(r) else SCI
        folder=base/'C-oof'/r['id']/'P'/f'fold-{fold}'/'kernel'
        coof=read_json(base/'C-oof'/r['id']/'complete.json')
        require(coof['passed'] and not coof['held_real_post_consumed'],'Invalid generation seal')
    marker=read_json(folder/'complete.json') if (folder/'complete.json').exists() else None
    p=folder/'pool.pt'
    if marker is not None:
        require(marker['passed'] and marker['kind']=='P','Kernel seal identity')
    require(rel(p) in _ASSETS,'Pool payload absent from accepted seal')
    checked(p,_ASSETS[rel(p)],'frozen-P-pool')
    value=torch.load(p,map_location=device(),weights_only=True)
    expected=sorted(token('pq-content:',v) for v in (r['C_contents'] if fold is None else
                    r['C_folds'][fold]['train_contents']))
    require(value['kind']=='P' and value['contents']==expected and
            value['full_model']['train_contents']==expected and value['context']['contents']==expected,
            'Kernel training scope mismatch')
    return value


def delta(r):
    _role(r)
    p=SCI/'alignment'/r['id']/'P-Align.pt'
    meta=read_json(p.with_suffix('.json')); checked(p,meta['sha256'],'frozen-delta')
    d=torch.load(p,map_location=device(),weights_only=True)['delta']
    require(d.shape==(12,) and d.dtype==torch.float64 and torch.isfinite(d).all() and
            (d.abs()<=.25).all(),'Original delta changed')
    return d


def existing_frame(r,name,columns=None):
    _role(r)
    paths={'prediction':SCI/'source/predictions/tasks'/r['id']/'visits.parquet',
           'teacher':SCI/'source/predictions/tasks'/r['id']/'fixed-teacher.parquet',
           'scored':SCI/'source/scores/tasks'/r['id']/'visits.parquet',
           'P-features':OLD/'source-predictions'/r['id']/'CC-P-V.parquet'}
    require(r['kind']=='source' and name in paths,'Existing source diagnostic only')
    if name=='scored': require((OUT/'D1/predictions-complete.json').exists(),
                                'New diagnostic labels after complete prediction seal only')
    return _read_frame(paths[name],'existing-'+name,columns)


def token(prefix,value):
    return hashlib.sha256((prefix+str(value)).encode()).hexdigest()


def device():
    require(torch.cuda.is_available(),'CUDA required; no CPU inference fallback')
    return torch.device('cuda:0')


def tensor(value,dtype=torch.float64):
    if isinstance(value,torch.Tensor):
        return value.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(value),device=device(),dtype=dtype)


def deny_fit(*args,**kwargs):
    raise RuntimeError('DI1 forbids fitting and parameter updates')


def initialize():
    global _CONTRACT
    require(not OUT.exists(),'Existing DI1 run preserved; no automatic restart')
    OUT.mkdir(parents=True)
    torch.set_num_threads(1)
    require(torch.cuda.is_available(),'CUDA unavailable')
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    # Original scientific metadata establishes the root of every data capability.
    seal=_json(LEGACY/'manifests/seal.json')
    checked(LEGACY/'manifests/contract.json',seal['sha256'],'original-contract')
    _CONTRACT=_json(LEGACY/'manifests/contract.json')
    checked(LEGACY/'manifests/frozen-asset-index.json',_CONTRACT['asset_index_sha256'],'original-asset-index')
    _register(_json(LEGACY/'manifests/frozen-asset-index.json')['files'])
    for p in sorted((LEGACY/'manifests').glob('engineering-assets-supplement*.json')):
        value=_json(p)
        require(value['parent_contract_sha256']==seal['sha256'],'Inherited supplement contract conflict')
        checked(p,sha(p),'original-asset-supplement'); _register(value['files'])
    # CR1 pins frozen source/audit files without re-running its old coordinator.
    close=_json(CR1/'completion.json')
    require(close['passed'] and close['state']=='closeout_complete_scientific_outputs_preserved' and
            close['historical_access_audit_complete'] is False,'Accepted original closeout missing')
    checked(CR1/'seal.json',close['seal_sha256'],'CR1-seal')
    crseal=_json(CR1/'seal.json'); _register(crseal['files'])
    preservation=read_json(CR1/'preservation-verification.json'); _register(preservation['files'])
    observed=read_json(SCI/'audits/access-events/final_report.json')
    _register(observed['unique_read_files'])
    _register(read_json(SCI/'manifests/parent-stops-preserved.json')['files'])
    for p in [SCI/'manifests/all-models-seal.json',SCI/'source/predictions/complete.json',
              SCI/'source/scores/complete.json',SCI/'outer/scores/complete.json']:
        m=read_json(p); require(m['passed'],'Scientific barrier missing')
    for p in read_json(SCI/'manifests/all-models-seal.json')['files']:
        m=read_json(ROOT/p); require(m['passed'],'Model task incomplete')
    for p in [LEGACY/'manifests/execution-code.json',SCI/'manifests/execution-code.json']:
        m=read_json(p)
        for name,h in m['files'].items(): checked(ROOT/name,h,'original-source-code')
    for r in _CONTRACT['source_tasks']+_CONTRACT['roles']:
        base=material_root(r)
        read_json(base/'materials'/r['kind']/r['id']/'complete.json')
    checked(PLAN,_CONTRACT.get('DI1_plan_sha256',sha(PLAN)),'approved-DI1-plan')
    # No optimiser code is imported or called. These explicit traps also stop an
    # accidental future path before any step/fit can execute.
    torch.optim.Optimizer.step=deny_fit
    torch.optim.LBFGS.step=deny_fit
    torch.optim.Adam.step=deny_fit
    torch.optim.SGD.step=deny_fit
    torch.set_grad_enabled(False)
    progress('D0_sources_registered',roles=60,source_tasks=120)


def audit_snapshot():
    write(OUT/'audits/access-events.json',dict(read_counts=dict(_READS),files=dict(_FILES),events=_EVENTS,
        historical_access_audit_complete=False,new_training_calls=0,new_parameter_updates=0,
        actual_H_package_reads=0,target_U_training_numeric_reads=0,API_not_OS_access_proof=True,
        derived_material_source_limitations=_DERIVED))


def seal(path,files,**fields):
    write(path,dict(passed=True,files={rel(p):sha(p) for p in files},**fields))
