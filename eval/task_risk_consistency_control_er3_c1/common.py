"""TRC1 scoped P0--P2 runtime. Old roots are read-only; H/U are unavailable."""
import os
import time
BOOT=float(os.environ.get('TRC1_BOOT',time.perf_counter()))
PRIOR_SECONDS=float(os.environ.get('TRC1_PRIOR_SECONDS','nan'))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('MKL_NUM_THREADS','1')
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from collections import Counter
import hashlib
import json
import threading
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
OLD=ROOT/'outputs/context-conditional-channel-20261019/run-01'
PQ2=ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'
TD1=ROOT/'outputs/task-distortion-cross-readout-20261020/run-01'
LEGACY=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
SCI=ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
CR1=ROOT/'outputs/c-mean-task-alignment-20261020/closeout-cr1-01'
DI1=ROOT/'outputs/c-mean-task-alignment-transfer-diagnostic-20261021/run-01'
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-03'
PRIOR_OUT=ROOT/'outputs/task-risk-consistency-control-20261022/run-01'
DOC=ROOT/'docs/task-risk-consistency-control'
PLAN=ROOT/'plan/TRC1-task-objective-training-risk-consistency-controlled-plan-20261022.md'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
 'github.com::repository_view','wikipedia.org::article_view',
 'youtube.com::search_results_view','youtube.com::video_playback']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
META=['visit_token','protocol','content_id','label_id']
POS=[f'Z167-POS_x{i:03d}' for i in range(167)]
ATOMIC=[f'{f}_{d}' for f in ['W','P','U','E','R_unique','R_packet'] for d in ['up','down']]
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
SEED=20261019
M_TRAIN=8
_ASSETS={};_FILES={};_SHA_CACHE={};_EVENTS=[];_READS=Counter()
_CONTRACT=None;_PARENT=None;_ACTIVE=None;_PHASE='P0';_LAST_LEDGER=0.
_POOL_AUTHORITIES={}
_FIT_RECORDS=[];_LOCK=threading.RLock();_STOP=False;_SCOPE_STATES={};_JOURNAL_SEQ=0
PILOT_IDS=[0,1,2]

class SafeStop(RuntimeError):pass

def require(ok,message):
    if not bool(ok):raise RuntimeError('TRC1: '+message)

def scalar(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,Path):return str(v)
    if isinstance(v,torch.Tensor):return v.detach().cpu().tolist()
    if isinstance(v,set):return sorted(v)
    raise TypeError(type(v).__name__)

def rel(p):return Path(p).resolve().relative_to(ROOT).as_posix()
def encoded(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False,default=scalar).encode('utf-8')
def elapsed():return PRIOR_SECONDS+time.perf_counter()-BOOT

def trace(stage,**fields):
    """Durable attempted/completed boundaries, not reconstructed read history."""
    global _JOURNAL_SEQ
    with _LOCK:
        _JOURNAL_SEQ+=1
        value=dict(fields,event_seq=_JOURNAL_SEQ,event=stage,phase=_PHASE,
            activity_seconds=elapsed(),pid=os.getpid(),unix=time.time())
        p=writable(OUT/'audits/execution-boundaries.jsonl')
        with p.open('ab') as f:
            f.write(encoded(value)+b'\n');f.flush();os.fsync(f.fileno())

def writable(p):
    p=Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(DOC),'Write outside new TRC1 roots')
    p.parent.mkdir(parents=True,exist_ok=True)
    return p

def write(p,obj):
    with _LOCK:
        p=writable(p);tmp=p.with_name(p.name+f'.{os.getpid()}.{threading.get_ident()}.tmp')
        with tmp.open('wb') as f:f.write(encoded(obj)+b'\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)

def textfile(p,body):
    p=writable(p);tmp=p.with_name(p.name+'.tmp')
    tmp.write_text(body,encoding='utf-8');os.replace(tmp,p)

def save(df,p):
    p=writable(p);require(p.is_relative_to(OUT),'Tabular artifacts only in new OUT')
    tmp=p.with_name(p.name+'.tmp');df.to_parquet(tmp,index=False);os.replace(tmp,p)

def ledger(stage):
    global _LAST_LEDGER
    write(OUT/'cost-ledger.json',dict(stage=stage,phase=_PHASE,activity_seconds=elapsed(),
        prior_conservative_charge_seconds=PRIOR_SECONDS,new_supervised_seconds=time.perf_counter()-BOOT,
        pilot_cap_seconds=1800.,full_budget_authorized=False,pid=os.getpid(),
        fits_started=len(_FIT_RECORDS),fits_accepted=sum(v['state']=='accepted' for v in _FIT_RECORDS),
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,query_reads=0,
        new_H_predictions=0,exit_tail_not_exact=True))
    _LAST_LEDGER=elapsed()

def guard():
    if _PHASE=='closeout':
        if elapsed()>=1800.:raise SafeStop('Pilot hard cap reached during closeout')
        return
    if _STOP:raise SafeStop('Execution has a recorded prior stop')
    if (OUT/'supervision/stop-request.json').exists():raise SafeStop('Independent supervisor requested safe stop')
    if elapsed()>=1740.:raise SafeStop('30min cumulative pilot cap: 60s closeout reserve reached')
    if OUT.exists() and elapsed()-_LAST_LEDGER>5:ledger('heartbeat')

def progress(stage,**fields):
    obj=dict(fields,stage=stage,phase=_PHASE,activity_seconds=elapsed(),pid=os.getpid(),unix=time.time())
    write(OUT/'progress.json',obj);ledger(stage)
    print(json.dumps(obj,ensure_ascii=False,default=scalar),flush=True)

note=progress
def phase(name):
    global _PHASE
    require(name in {'P0','P1','P2','closeout'},'Full experiment not authorized by this pilot runtime')
    _PHASE=name;guard();progress(name+'_running')

def _path(p):
    p=Path(p).resolve()
    require(p.is_relative_to(ROOT),'Read outside workspace')
    require('Datasets' not in p.parts and p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'Native raw access forbidden')
    require(not p.name.startswith(('H-','target-U','U-training','source-query-')),'H/U/query unavailable during P0--P2')
    return p

def sha(p):
    guard();p=_path(p);st=p.stat();key=rel(p);sig=(st.st_size,st.st_mtime_ns)
    if key in _SHA_CACHE and _SHA_CACHE[key][0]==sig:return _SHA_CACHE[key][1]
    trace('SHA_started',path=key,bytes=st.st_size)
    h=hashlib.sha256()
    with p.open('rb') as f:
        for part in iter(lambda:f.read(4*1024*1024),b''):guard();h.update(part)
    digest=h.hexdigest()
    if key in _FILES:require(_FILES[key]==digest,'Consumed asset changed: '+key)
    _SHA_CACHE[key]=(sig,digest)
    trace('SHA_completed',path=key,sha256=digest)
    return digest

def _event(p,purpose,**fields):
    _READS[purpose]+=1
    _EVENTS.append(dict(fields,path=rel(p),purpose=purpose,phase=_PHASE,active_scope=None
        if _ACTIVE is None else {k:_ACTIVE[k] for k in ['role_id','fold','K','released']}))
    trace('access_event',**_EVENTS[-1])

def checked(p,expected,purpose):
    p=_path(p);require(sha(p)==expected,'SHA mismatch: '+rel(p))
    _FILES[rel(p)]=expected;_event(p,purpose)
    return p

def _register(files):
    for name,digest in files.items():
        if not isinstance(digest,str) or len(digest)!=64:continue
        require(name not in _ASSETS or _ASSETS[name]==digest,'Conflicting frozen SHA: '+name)
        _ASSETS[name]=digest

def _json(p):
    trace('JSON_started',path=rel(p))
    value=json.loads(Path(p).read_text(encoding='utf-8-sig'))
    trace('JSON_completed',path=rel(p))
    return value

def read_json(p):
    p=_path(p)
    if p.is_relative_to(OUT):return _json(p)
    require(rel(p) in _ASSETS,'Unregistered metadata: '+rel(p))
    checked(p,_ASSETS[rel(p)],'metadata');v=_json(p)
    if isinstance(v,dict) and isinstance(v.get('files'),dict):_register(v['files'])
    return v

def _frame(p,purpose,columns,filters=None):
    p=_path(p);require(rel(p) in _ASSETS,'Unregistered frame: '+rel(p))
    checked(p,_ASSETS[rel(p)],purpose)
    trace('parquet_started',path=rel(p),purpose=purpose,columns=columns,filters=filters)
    d=pd.read_parquet(p,columns=columns,filters=filters)
    trace('parquet_completed',path=rel(p),purpose=purpose,columns=columns,filters=filters,rows=len(d))
    _event(p,purpose+'-projection',columns=columns,filters=filters,rows=len(d),filtered_before_numeric=filters is not None)
    return d

def device():
    require(torch.cuda.is_available(),'CUDA required, CPU training/inference fallback forbidden')
    return torch.device('cuda:0')

def tensor(v,dtype=torch.float64):
    if isinstance(v,torch.Tensor):return v.to(device=device(),dtype=dtype)
    return torch.as_tensor(np.asarray(v),device=device(),dtype=dtype)

def truths(d):
    a=d.label_id.map(dict(zip(LABELS,range(6))))
    require(a.notna().all(),'Unknown business label')
    return a.to_numpy(int)

def token(prefix,value):return hashlib.sha256((prefix+str(value)).encode()).hexdigest()
def contract():
    require(_CONTRACT is not None,'TRC1 contract uninitialized');return _CONTRACT

def _role(r):
    members={r['id']:r for r in contract()['source_tasks']+contract()['roles']}
    require(r.get('id') in members and r==members[r['id']],'Caller changed frozen role/content permissions')

def _fold(r,index):
    _role(r);require(index in range(4),'Unregistered fold')
    f=r['C_folds'][index];require(f['index']==index,'Fold order changed');return f

def set_fit_scope(r,fold,K):
    global _ACTIVE
    _role(r);_fold(r,fold)
    require(_PHASE=='P1' and K in {'P','G'},'Fit scope outside pilot')
    key=(r['id'],fold,K)
    require(key not in _SCOPE_STATES,'A started/released fold cannot be reopened')
    _ACTIVE=dict(role_id=r['id'],fold=fold,K=K,released=False)
    _SCOPE_STATES[key]=_ACTIVE

def _active(r,fold=None,K=None):
    _role(r);require(_ACTIVE is not None and _ACTIVE['role_id']==r['id'],'No matching role capability')
    if fold is not None:require(_ACTIVE['fold']==fold,'Caller changed active fold')
    if K is not None:require(_ACTIVE['K']==K,'Caller crossed P/G relation scope')
    return _ACTIVE

def read_metadata(r,name):
    _role(r);require(_PHASE=='P0','Metadata inventory outside P0')
    require(name in {'source-pre','source-post','source-pre-flow','C-post'},'Metadata package not allowed')
    p=OLD/'packages'/r['id']/(name+'.parquet')
    return _frame(p,'P0-metadata',META)

def read_package(r,name,columns=None,filters=None,purpose='train'):
    a=_active(r);require(_PHASE=='P1' and not a['released'],'Held data released; training capability closed')
    require(name in {'source-pre','source-post','source-pre-flow','C-post'},'Forbidden training package')
    require(columns is not None and set(columns)<=set(META+POS+ATOMIC),'Unexpected numeric columns')
    f=_fold(r,a['fold']);held=set(f['held_contents'])
    allowed=sorted(set(r['C_contents'] if name=='C-post' else r['train_contents'])-held)
    require(filters is not None,'Training must be filtered before numeric loading')
    require(len(filters)==1 and filters[0][0]=='content_id' and filters[0][1]=='in' and
            set(filters[0][2])==set(allowed),'Training filter differs from global held exclusion')
    p=OLD/'packages'/r['id']/(name+'.parquet')
    meta=read_json(p.with_suffix('.package.json'))
    require(meta['role_id']==r['id'] and meta['kind']==name,'Training package identity mismatch')
    d=_frame(p,'training:'+name,columns,filters)
    if 'content_id' in d:require(set(d.content_id)==set(allowed) and not set(d.content_id)&held,'Global held content leaked')
    if 'protocol' in d:require(set(d.protocol)==({r['target']} if name=='C-post' else set(r['sources'])),'Training deployment mismatch')
    return d

def begin_fit(slot,descriptor):
    with _LOCK:
        guard();require(_PHASE=='P1' and _ACTIVE is not None and not _ACTIVE['released'],'Fitting after held release or outside pilot')
        require(descriptor['role_id']==_ACTIVE['role_id'] and descriptor['fold']==_ACTIVE['fold'] and
                descriptor['K']==_ACTIVE['K'],'Fit descriptor scope mismatch')
        require(descriptor['candidate_id'] in PILOT_IDS,'Nonpilot candidate fitting not allowed')
        require(len(_FIT_RECORDS)<256,'Pilot maximum256 actual solves exhausted')
        record=dict(descriptor,fit_id=len(_FIT_RECORDS),state='started',start_seconds=elapsed(),
            rows=len(slot['x']),t=float(slot['t']),training_fingerprint=slot['training_fingerprint'])
        _FIT_RECORDS.append(record);write(OUT/'audits/fit-events.json',_FIT_RECORDS)
        trace('fit_started',**record)
        return record['fit_id']

def end_fit(fit_id,audit):
    with _LOCK:
        r=_FIT_RECORDS[fit_id]
        require(r['state']=='started','Fit lifecycle already ended')
        require(audit.get('accepted') and audit['max_gradient']<=1e-5 and
                audit['objective_replay_error']<=1e-10 and audit['gradient_replay_error']<=1e-10,'Unaccepted fit')
        r.update(state='accepted',end_seconds=elapsed(),seconds=elapsed()-r['start_seconds'],optimizer=audit)
        write(OUT/'audits/fit-events.json',_FIT_RECORDS)
        trace('fit_completed',fit_id=fit_id,role_id=r['role_id'],fold=r['fold'],K=r['K'],
            candidate_id=r['candidate_id'],repeat=r['repeat'],optimizer=audit)

def fail_fit(fit_id,exc):
    with _LOCK:
        _FIT_RECORDS[fit_id].update(state='failed',end_seconds=elapsed(),error=str(exc),error_type=type(exc).__name__)
        write(OUT/'audits/fit-events.json',_FIT_RECORDS)
        trace('fit_failed',fit_id=fit_id,error=str(exc),error_type=type(exc).__name__)

def put(p,obj,**meta):
    p=writable(p);require(p.is_relative_to(OUT) and not p.exists(),'Immutable artifact path already exists/outside OUT')
    tmp=p.with_name(p.name+'.tmp');torch.save(obj,tmp);os.replace(tmp,p)
    info=dict(meta,sha256=sha(p));write(p.with_suffix('.json'),info)
    return dict(path=rel(p),sidecar=rel(p.with_suffix('.json')),**info)

def release_held(r,fold,K,records):
    a=_active(r,fold,K);require(not a['released'],'Held scope already released')
    fits=[v for v in _FIT_RECORDS if v['role_id']==r['id'] and v['fold']==fold and v['K']==K]
    require(len(fits)==4 and all(v['state']=='accepted' for v in fits),
            'All three main and independent zero fits must finish before held release')
    require(len(records)==3,'Pilot requires exactly3 sealed primary candidates before held read')
    ids=[]
    for rec in records:
        path=ROOT/rec['path'];require(path.is_relative_to(OUT),'Foreign candidate model')
        m=read_json(path.with_suffix('.json'));checked(path,m['sha256'],'new-candidate-model-seal')
        require(m['role_id']==r['id'] and m['fold']==fold and m['K']==K and
                m['optimizer']['accepted'] and m['t']==4. and bool(m['training_fingerprint']),
                'Candidate model lacks original objective/role proof')
        ids.append(m['candidate_id'])
    require(sorted(ids)==PILOT_IDS,'Pilot candidate model coverage incomplete')
    a['released']=True
    seal(OUT/'pilot/held-barriers'/r['id']/f'fold-{fold}'/K/'complete.json',
         [ROOT/v['path'] for v in records],role_id=r['id'],fold=fold,K=K,models_before_held=True)

def read_held(r,fold):
    a=_active(r,fold);require(a['released'],'Held C target before candidate model seal')
    f=_fold(r,fold);p=OLD/'packages'/r['id']/'C-post.parquet'
    meta=read_json(p.with_suffix('.package.json'))
    require(meta['role_id']==r['id'] and meta['kind']=='C-post','Held C metadata mismatch')
    d=_frame(p,'held-C-risk',META+POS,[('content_id','in',f['held_contents'])])
    require(set(d.content_id)==set(f['held_contents']) and set(d.protocol)=={r['target']} and
            len(d)==(12 if r['kind']=='source' else 16),'Held C true-post content/visit mismatch')
    return d

def inherited_root(r):
    return LEGACY if r['id'] in set(_PARENT['pilot_source_ids'])|set(_PARENT['pilot_role_ids']) else SCI

def _coof(r):
    m=read_json(inherited_root(r)/'C-oof'/r['id']/'complete.json')
    require(m['passed'] and m['C_folds']==r['C_folds'] and not m['held_real_post_consumed'],
            'Inherited kernel/cloud seal mismatch')
    return m

def pool(r,K,fold=None):
    _role(r);require(K in {'P','G'},'Unregistered base relation')
    if _PHASE=='P1':
        a=_active(r,fold,K)
        require(fold is not None and not a['released'],'Full/foreign/released kernel cannot enter fold fitting')
    else:require(_PHASE=='P0','Kernel reader outside registered inventory/fitting stage')
    if fold is None:
        folder=OLD/'kernels'/r['id']/K
        marker=read_json(folder/'complete.json')
        require(marker['passed'] and marker['kind']==K,'Full kernel identity mismatch')
        expected=sorted(token('pq-content:',v) for v in r['C_contents'])
    else:
        _coof(r);f=_fold(r,fold)
        folder=inherited_root(r)/'C-oof'/r['id']/K/f'fold-{fold}'/'kernel'
        expected=sorted(f['train_tokens'])
    p=folder/'pool.pt'
    if fold is None:
        from metadata_authority import resolve_full_metadata
        marker_path=folder/'complete.json'
        meta,authority=resolve_full_metadata(
            marker_path.read_bytes(),_ASSETS[rel(marker_path)],
            role_id=r['id'],K=K,expected_contents=expected,
            marker_path=rel(marker_path),payload_path=rel(p),
            registered_payload_sha256=_ASSETS.get(rel(p)),
            authority_chain=[dict(path=rel(marker_path),sha256=_ASSETS[rel(marker_path)],
                source='preexisting-registered-complete-marker')])
        trace('full_C_metadata_authenticated_from_complete',**authority)
    else:
        meta=read_json(p.with_suffix('.json'))
        authority=dict(role_id=r['id'],K=K,fold=fold,
            metadata_source='authenticated-fold-sidecar',
            metadata_path=rel(p.with_suffix('.json')),
            metadata_sha256=_ASSETS[rel(p.with_suffix('.json'))],
            payload_path=rel(p),payload_sha256=meta['sha256'],
            sidecar=rel(p.with_suffix('.json')),
            sidecar_sha256=_ASSETS[rel(p.with_suffix('.json'))],
            authority_chain=[dict(path=rel(p.with_suffix('.json')),
                sha256=_ASSETS[rel(p.with_suffix('.json'))],
                source='preexisting-registered-fold-sidecar')])
    _POOL_AUTHORITIES[(r['id'],K,fold)]=authority
    require(meta['kind']==K and rel(p) in _ASSETS and meta['sha256']==_ASSETS[rel(p)],'Pool metadata authority mismatch')
    checked(p,meta['sha256'],'frozen-'+K+'-pool')
    trace('kernel_load_started',path=rel(p),role_id=r['id'],fold=fold,K=K)
    v=torch.load(p,map_location=device(),weights_only=True)
    trace('kernel_load_completed',path=rel(p),role_id=r['id'],fold=fold,K=K)
    require(v['kind']==K and v['input_sha256']==meta['input_sha256'] and
            v['contents']==expected and v['scope']['contents']==expected and
            v['full_model']['train_contents']==expected and v['context']['contents']==expected,
            'Kernel has held/foreign contents')
    require(len(v['audits'])==len(expected)+1,'Missing inner LOCO centers')
    for audit in v['audits']:
        train=expected if audit['held'] is None else [s for s in expected if s!=audit['held']]
        require(audit['train_contents']==train,'Donor LOCO isolation mismatch')
    return v

def pool_authority(r,K,fold):
    _role(r)
    require((r['id'],K,fold) in _POOL_AUTHORITIES,
            'Pool authority requested before authenticated metadata')
    return dict(_POOL_AUTHORITIES[(r['id'],K,fold)])

def held_clouds(r,K,fold):
    _active(r,fold,K);f=_fold(r,fold);m=_coof(r)
    names=[n for n in m['clouds'][K] if '/fold-'+str(fold)+'/' in n]
    expected_n=12 if r['kind']=='source' else 16
    require(len(names)==expected_n,'Inherited held cloud count mismatch')
    out=[]
    for name in names:
        p=ROOT/name;meta=read_json(p.with_suffix('.json'))
        require(meta['task_id']==r['id'] and meta['kind']==K and meta['held_fold']==fold and
                meta['M']==8 and meta['purpose']=='CMA1-C-fit','Held M8 cloud source mismatch')
        checked(p,meta['sha256'],'inherited-held-pre-'+K)
        value=torch.load(p,map_location=device(),weights_only=True)
        value['pre_frame']=pd.DataFrame(value.pop('pre_metadata'))
        require(value['content_token'] in f['held_tokens'] and value['zero_replay']['passed'],'Held cloud membership')
        out.append(value)
    return out

def mean_targets(r,K,fold):
    a=_active(r,fold,K);require(a['released'],'Mean target before candidate model barrier')
    f=_fold(r,fold);identity=['content_token','local_visit']
    name='C-paired' if K=='P' else 'C-group-post'
    cols=identity+(['post_'+v for v in ATOMIC] if K=='P' else ATOMIC)
    p=OLD/'packages'/r['id']/(name+'.parquet')
    meta=read_json(p.with_suffix('.package.json'))
    require(meta['role_id']==r['id'] and meta['kind']==name,'Mean-target package identity')
    d=_frame(p,'mean-held-target-'+K,cols,[('content_token','in',f['held_tokens'])])
    atom=d[identity].copy();atom[ATOMIC]=d[cols[2:]].to_numpy(float)
    import frozen
    agg=frozen.adapter().summarize_views
    rows=[]
    for j,(visit,g) in enumerate(atom.groupby('local_visit',sort=True)):
        feature,_=agg(tensor(g[ATOMIC])[None])
        row=dict(content_token=str(g.content_token.iloc[0]),local_visit=str(visit) if K=='P' else f'anonymous-post-{j:04d}')
        row.update(zip(POS,feature[0].cpu().tolist()));rows.append(row)
    frame=pd.DataFrame(rows)
    require(len(frame)==(12 if r['kind']=='source' else 16) and
            set(frame.content_token)==set(f['held_tokens']) and frame.groupby('content_token').size().eq(4).all(),
            'Mean-target anonymous/paired scope mismatch')
    return frame

def seal(p,files,**fields):
    value=dict(fields,passed=True,files={rel(f):sha(f) for f in files});write(p,value);return value

def audit_snapshot():
    write(OUT/'audits/access-events.json',dict(events=_EVENTS,read_counts=dict(_READS),files=_FILES,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,query_reads=0,
        historical_access_audit_complete=False,API_not_OS_access_proof=True))

def initialize():
    global _PARENT,_CONTRACT
    require(os.environ.get('TRC1_SUPERVISED')=='1' and np.isfinite(PRIOR_SECONDS),
            'ER3 must be launched by its independent supervisor, not directly')
    require(OUT.exists() and {p.name for p in OUT.iterdir()}=={'supervision'},
            'Only supervisor registration may exist before worker initialization')
    reg=_json(OUT/'supervision/registration.json')
    require(reg['version']=='TRC1-ER3-supervised-v1' and reg['prior_activity_seconds']==PRIOR_SECONDS==692.
            and reg['pilot_cap_seconds']==1800 and reg['child_pid']==os.getpid()
            and reg['expected_output_root']==rel(OUT),'Invalid supervisor registration/budget')
    prior_path=ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-02/external-closeout-01/budget-accounting.json'
    previous=_json(prior_path)
    require(previous['conservative_cumulative_charge_seconds']==PRIOR_SECONDS==692.
            and previous['pilot_cap_seconds']==1800 and not previous['full_budget_authorized'],
            'Inherited ER2 closeout budget changed')
    require(hashlib.sha256(prior_path.read_bytes()).hexdigest()==reg['prior_budget_sha256'],
            'Supervisor/worker prior budget hash mismatch')
    entry_modules=['pandas','pyarrow.dataset','pyarrow.parquet','torch']
    require(all(name in sys.modules for name in entry_modules),
            'Arrow-first runtime prefix missing; entry must eagerly import dataset')
    code=_json(PRIOR_OUT/'P0/code-seal.json')
    for name,h in code['files'].items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,'Original interrupted source changed')
    for name in ['fold_materials.py','frozen.py','student.py','objectives.py','engineering.py','cuda_probe.py']:
        require((CODE/name).read_bytes()==(ROOT/'eval/task_risk_consistency_control'/name).read_bytes(),
                'Scientific/numerical/monitor source changed: '+name)
    trace('parquet_main_thread_preload_started')
    import pyarrow.parquet
    trace('parquet_main_thread_preload_completed')
    trace('CUDA_initialization_started')
    torch.set_num_threads(1)
    require(torch.cuda.is_available(),'CUDA unavailable')
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    trace('CUDA_initialization_completed')
    oldseal=_json(LEGACY/'manifests/seal.json')
    checked(LEGACY/'manifests/contract.json',oldseal['sha256'],'original-scientific-contract')
    _PARENT=_json(LEGACY/'manifests/contract.json')
    checked(LEGACY/'manifests/frozen-asset-index.json',_PARENT['asset_index_sha256'],'original-asset-index')
    _register(_json(LEGACY/'manifests/frozen-asset-index.json')['files'])
    for p in sorted((LEGACY/'manifests').glob('engineering-assets-supplement*.json')):
        v=_json(p);require(v['parent_contract_sha256']==oldseal['sha256'],'Supplement authority changed')
        checked(p,sha(p),'historical-supplement');_register(v['files'])
    close=_json(CR1/'completion.json');require(close['passed'] and not close['historical_access_audit_complete'],'CR1 source not complete')
    checked(CR1/'seal.json',close['seal_sha256'],'CR1-seal');_register(_json(CR1/'seal.json')['files'])
    _register(read_json(CR1/'preservation-verification.json')['files'])
    _register(read_json(SCI/'audits/access-events/final_report.json')['unique_read_files'])
    _register(read_json(SCI/'manifests/parent-stops-preserved.json')['files'])
    for p in [DI1/'diagnostic-completion.json',DI1/'seal.json']:
        checked(p,sha(p),'explicit-current-DI1-snapshot-anchor')
    di1=_json(DI1/'diagnostic-completion.json')
    require(di1['passed'] and di1['completed'] and di1['new_fits']==0 and
            di1['actual_H_pre_reads']==0 and di1['target_U_training_numeric_reads']==0,
            'DI1 frozen source did not complete within permissions')
    _register(_json(DI1/'seal.json')['files'])
    for p in [LEGACY/'manifests/execution-code.json',SCI/'manifests/execution-code.json']:
        value=read_json(p)
        for name,h in value['files'].items():checked(ROOT/name,h,'original-source-code')
    roles=_PARENT['roles'];sources=[r for r in _PARENT['source_tasks'] if r['outer']==0 and r['inner_index']==0]
    require(len(roles)==60 and len(sources)==12,'Fixed72 scope count mismatch')
    candidates=[dict(id=0,delta=[0.]*12)]
    for j in range(12):
        for sign in [-1.,1.]:
            values=[0.]*12;values[j]=sign*.125;candidates.append(dict(id=len(candidates),delta=values))
    _CONTRACT=dict(version='TRC1-P0-P2-ER3-ArrowFirst',plan_sha256=sha(PLAN),roles=roles,source_tasks=sources,
        candidates=candidates,pilot_candidate_ids=PILOT_IDS,t=4.,M=8,seed=SEED,beta=.1,
        sample_mass=dict(source_real=1/3,source_CORAL=.3,generated=1/30,C_real=1/3),
        source_cloud_key='TRC1-fold-v1|{role_id}|fold={fold}',source_cloud_purpose='classification-train',
        rho=1.,normalization_floor=1e-12,tie=1e-4,repeat_score_gate=1e-5,
        pilot_cap_seconds=1800.,pilot_fit_max=256,primary_comparisons=6,
        original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10,
        parent_contract_sha256=oldseal['sha256'],historical_access_audit_complete=False,
        historical_156_derived_file_SHA_gap_preserved=True,full_budget_authorized=False,
        automatic_full_requested_by_user=True,full_numeric_budget_pending_confirmation=True,
        current_authority='engineering repair only; full budget deferred until valid pilot timing',
        inherited_prior_activity_seconds=PRIOR_SECONDS,prior_run=rel(PRIOR_OUT),
        prior_stop_and_audit_gap_preserved=True,only_execution_interface_revised=True,
        six_scientific_modules_byte_identical=True,inventory_exception='metadata provenance only')
    write(OUT/'manifests/contract.json',_CONTRACT)
    seal(OUT/'manifests/contract-seal.json',[OUT/'manifests/contract.json',PLAN])
    write(OUT/'manifests/candidate-library.json',dict(candidates=candidates))
    write(OUT/'audits/environment.json',dict(python=sys.executable,torch=torch.__version__,
        cuda=torch.version.cuda,GPU=torch.cuda.get_device_name(0),VRAM_bytes=torch.cuda.get_device_properties(0).total_memory))
    progress('P0_sources_registered',roles=60,source_tasks=12,assets=len(_ASSETS))
