"""TRC1 full runtime: immutable source assets and staged data capabilities.

Actual H-pre and target-U training numeric data are NEVER authorized.  Real
query-post is released only after all models, and query labels only after all
source/outer predictions.  These API checks do not claim OS-level isolation.
"""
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
import contextlib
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
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/full-01'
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
_PARENT_AUTHORITY_SHA=None
_FIT_RECORDS=[];_LOCK=threading.RLock();_STOP=False;_SCOPE_STATES={};_JOURNAL_SEQ=0
PILOT_IDS=[0,1,2]
FULL_CAP_SECONDS=46800.
ESTIMATE_GATE_SECONDS=37440.
WORK_STOP_SECONDS=45900.
CLOSEOUT_STOP_SECONDS=46620.
_READ_CAPABILITY=threading.local()
_SEAL_CACHE={}
reuse_candidates={}
old_zero_records={}
_QUERY_READS=Counter()
_FIT_ACCEPTED=0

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
        full_cap_seconds=FULL_CAP_SECONDS,estimate_gate_seconds=ESTIMATE_GATE_SECONDS,
        work_stop_seconds=WORK_STOP_SECONDS,closeout_stop_seconds=CLOSEOUT_STOP_SECONDS,
        full_budget_authorized=True,pid=os.getpid(),
        fits_started=len(_FIT_RECORDS),fits_accepted=_FIT_ACCEPTED,
        reused_engineering_primary_endpoints=len(reuse_candidates),
        inherited_engineering_repeat_fits=64,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,
        query_reads=dict(_QUERY_READS),exit_tail_not_exact=True))
    _LAST_LEDGER=elapsed()

def guard():
    if _PHASE=='closeout':
        if elapsed()>=CLOSEOUT_STOP_SECONDS:raise SafeStop('Full cumulative closeout reserve reached')
        return
    if _STOP:raise SafeStop('Execution has a recorded prior stop')
    if (OUT/'supervision/stop-request.json').exists():raise SafeStop('Independent supervisor requested safe stop')
    if elapsed()>=WORK_STOP_SECONDS:raise SafeStop('13h cumulative full cap: fixed closeout reserve reached')
    if OUT.exists() and elapsed()-_LAST_LEDGER>5:ledger('heartbeat')

def progress(stage,**fields):
    obj=dict(fields,stage=stage,phase=_PHASE,activity_seconds=elapsed(),pid=os.getpid(),unix=time.time())
    write(OUT/'progress.json',obj);ledger(stage)
    print(json.dumps(obj,ensure_ascii=False,default=scalar),flush=True)

note=progress
def phase(name):
    global _PHASE
    allowed=['P0','P3','P4','P5_predict','P6_score','closeout']
    require(name in allowed,'Unregistered full experiment phase')
    require(name=='closeout' or allowed.index(name)>=allowed.index(_PHASE),
            'Full experiment cannot return to an earlier data permission phase')
    if name=='P4':
        marker=verify_seal(OUT/'manifests/all-selections-seal.json')
        require(marker.get('selections_completed')==72 and marker.get('fold_receipts')==576
                and marker.get('query_used') is False and marker.get('H_used') is False,
                'All72 four-fold selections must seal before final fitting')
    if name=='P5_predict':_model_barrier()
    if name=='P6_score':_prediction_barrier()
    _PHASE=name;guard();progress(name+'_running')

def _path(p):
    p=Path(p).resolve()
    require(p.is_relative_to(ROOT),'Read outside workspace')
    require('datasets' not in {v.casefold() for v in p.parts} and
            p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'Native raw access forbidden')
    name=p.name.casefold()
    require(not name.startswith(('h-pre','source-query-pre','target-u','u-training')),
            'Actual H-pre, query-pre and target-U training numeric reads forbidden')
    if name.startswith(('h-','source-query-')):
        require(str(p) in getattr(_READ_CAPABILITY,'paths',set()),
                'Query/H package requires its exact post-seal evaluation capability')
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

def read_new_frame(p,columns=None):
    """Read only a new artifact; a consumed sealing proof is caller-owned."""
    p=_path(p);require(p.is_relative_to(OUT),'New frame reader cannot open historical packages')
    trace('new_parquet_started',path=rel(p),columns=columns)
    value=pd.read_parquet(p,columns=columns)
    trace('new_parquet_completed',path=rel(p),columns=columns,rows=len(value))
    _event(p,'new-artifact-projection',columns=columns,rows=len(value))
    return value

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
    _role(r);require(isinstance(index,int) and not isinstance(index,bool) and index in range(4),'Unregistered fold')
    f=r['C_folds'][index];require(f['index']==index,'Fold order changed');return f

def set_fit_scope(r,fold,K):
    global _ACTIVE
    _role(r)
    require(K in {'P','G'} and ((_PHASE=='P3' and fold is not None) or
            (_PHASE=='P4' and fold is None)),'Fit scope outside registered fold/full-C phase')
    if fold is not None:_fold(r,fold)
    require(_ACTIVE is None or _ACTIVE['released'],'Previous training capability remains open')
    key=(r['id'],fold,K)
    require(key not in _SCOPE_STATES,'A started/released fold cannot be reopened')
    _ACTIVE=dict(role_id=r['id'],fold=fold,K=K,released=False,attempted_ids=set())
    if fold is None:
        selection=read_json(OUT/'P3/selection'/r['id']/'choices.json')
        require(selection['passed'] and selection['role_id']==r['id'],
                'Full-C fits require a sealed same-role finite selection')
        _ACTIVE['candidate_ids']={int(selection['choices'][arm+'-'+K]['candidate_id'])
                                  for arm in ['Z','M','R']}
        require(0 in _ACTIVE['candidate_ids'] and _ACTIVE['candidate_ids']<=set(range(25)),
                'Full-C selected candidate ids changed')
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
    a=_active(r);require(_PHASE in {'P3','P4'} and not a['released'],'Held data released; training capability closed')
    require(name in {'source-pre','source-post','source-pre-flow','C-post'},'Forbidden training package')
    require(columns is not None and set(columns)<=set(META+POS+ATOMIC),'Unexpected numeric columns')
    if a['fold'] is None:
        require(_PHASE=='P4','Full-C training outside final-fit phase');held=set()
    else:
        require(_PHASE=='P3','Fold training outside fold-fit phase')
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

def register_candidates(r,fold,K,status):
    a=_active(r,fold,K)
    require(_PHASE=='P3' and not a['released'] and 'candidate_status' not in a,
            'Training candidate feasibility must register once before held release')
    require(set(status)==set(range(25)) and all(isinstance(v,dict) and
            isinstance(v.get('feasible'),bool) for v in status.values()),
            'All25 frozen training decoder outcomes must be recorded')
    require(status[0]['feasible'],'Zero decoder is a mandatory feasible candidate')
    for i,v in status.items():
        if not v['feasible']:
            require(i!=0 and v.get('reason') in {
                'Invalid codec input','Exp/count overflow; no clipping or retry'},
                'Only registered original decoder failures may disable a candidate')
    a['candidate_status']=dict(status)
    write(OUT/'P3/candidate-status'/r['id']/K/f'fold-{fold}.json',dict(
        role_id=r['id'],fold=fold,K=K,registered_before_any_fit=True,
        status=status,invalid_for_both_M_and_Q=True))

def begin_fit(slot,descriptor):
    with _LOCK:
        guard();require(_PHASE in {'P3','P4'} and _ACTIVE is not None and not _ACTIVE['released'],
                        'Fitting after held release or outside registered full scope')
        require(descriptor['role_id']==_ACTIVE['role_id'] and descriptor['fold']==_ACTIVE['fold'] and
                descriptor['K']==_ACTIVE['K'],'Fit descriptor scope mismatch')
        i=descriptor['candidate_id']
        require(i in range(25) and descriptor.get('repeat') is False,
                'Full run has only registered25 primary candidates; no new engineering repeats')
        if _PHASE=='P3':
            require(_ACTIVE.get('candidate_status',{}).get(i,{}).get('feasible') is True,
                    'A fold student requires pre-registered decoder feasibility')
        else:
            require(i in _ACTIVE['candidate_ids'],'Final fit is not a same-role selected or zero candidate')
        require(i not in _ACTIVE['attempted_ids'],'An attempted student cannot silently restart')
        require(len(_FIT_RECORDS)<14720,'Full14720 physical-fit safety cap exhausted')
        _ACTIVE['attempted_ids'].add(i)
        record=dict(descriptor,fit_id=len(_FIT_RECORDS),state='started',start_seconds=elapsed(),
            rows=len(slot['x']),t=float(slot['t']),training_fingerprint=slot['training_fingerprint'])
        _FIT_RECORDS.append(record)
        write(OUT/'audits/fit-records'/f'{record["fit_id"]:05d}.json',record)
        trace('fit_started',**record)
        return record['fit_id']

def end_fit(fit_id,audit):
    global _FIT_ACCEPTED
    with _LOCK:
        r=_FIT_RECORDS[fit_id]
        require(r['state']=='started','Fit lifecycle already ended')
        require(audit.get('accepted') and audit['max_gradient']<=1e-5 and
                audit['objective_replay_error']<=1e-10 and audit['gradient_replay_error']<=1e-10,'Unaccepted fit')
        r.update(state='accepted',end_seconds=elapsed(),seconds=elapsed()-r['start_seconds'],optimizer=audit)
        _FIT_ACCEPTED+=1
        write(OUT/'audits/fit-records'/f'{fit_id:05d}.json',r)
        trace('fit_completed',fit_id=fit_id,role_id=r['role_id'],fold=r['fold'],K=r['K'],
            candidate_id=r['candidate_id'],repeat=r['repeat'],optimizer=audit)

def fail_fit(fit_id,exc):
    with _LOCK:
        _FIT_RECORDS[fit_id].update(state='failed',end_seconds=elapsed(),error=str(exc),error_type=type(exc).__name__)
        write(OUT/'audits/fit-records'/f'{fit_id:05d}.json',_FIT_RECORDS[fit_id])
        trace('fit_failed',fit_id=fit_id,error=str(exc),error_type=type(exc).__name__)

def put(p,obj,**meta):
    p=writable(p);require(p.is_relative_to(OUT) and not p.exists(),'Immutable artifact path already exists/outside OUT')
    tmp=p.with_name(p.name+'.tmp');torch.save(obj,tmp);os.replace(tmp,p)
    info=dict(meta,sha256=sha(p));write(p.with_suffix('.json'),info)
    return dict(path=rel(p),sidecar=rel(p.with_suffix('.json')),**info)

def release_held(r,fold,K,records):
    a=_active(r,fold,K);require(not a['released'],'Held scope already released')
    require(_PHASE=='P3' and isinstance(a.get('candidate_status'),dict),
            'Held release requires registered fold candidate outcomes')
    expected=sorted(i for i,v in a['candidate_status'].items() if v['feasible'])
    require(0 in expected and len(records)==len(expected),'All training-feasible candidates must seal')
    ids=[];files=[]
    for rec in records:
        path=ROOT/rec['path'];sidecar=path.with_suffix('.json')
        m=read_json(sidecar)
        if not path.is_relative_to(OUT):
            key=(r['id'],fold,K,rec['candidate_id'])
            require(rec.get('reused') is True and key in reuse_candidates and
                    reuse_candidates[key]['path']==rec['path'] and
                    _ASSETS.get(rec['path'])==m['sha256'] and
                    rec.get('replay',{}).get('max_gradient',float('inf'))<=1e-5,
                    'Foreign fold candidate is not an authenticated engineering replay')
        checked(path,m['sha256'],'P3-candidate-model-seal')
        require(m['role_id']==r['id'] and m['fold']==fold and m['K']==K and
                m['optimizer']['accepted'] and m['t']==4. and bool(m['training_fingerprint']),
                'Candidate model lacks original objective/role proof')
        require(rec.get('accepted') is True and rec['sha256']==m['sha256'] and
                rec['training_fingerprint']==m['training_fingerprint'] and
                rec['row_fingerprint']==m['row_fingerprint'] and
                rec['delta']==m['delta']==contract()['candidates'][m['candidate_id']]['delta'],
                'Released model record differs from its sealed candidate identity')
        ids.append(m['candidate_id'])
        files.extend([path,sidecar])
    require(sorted(ids)==expected and len(set(ids))==len(ids),'Full candidate model coverage incomplete')
    fits=[v for v in _FIT_RECORDS if v['role_id']==r['id'] and v['fold']==fold and v['K']==K]
    require(all(v['state']=='accepted' for v in fits),'Unaccepted new fit before held release')
    seal(OUT/'P3/held-barriers'/r['id']/f'fold-{fold}'/K/'complete.json',
         files,role_id=r['id'],fold=fold,K=K,models_before_held=True,candidate_ids=expected)
    a['released']=True

def read_held(r,fold):
    a=_active(r,fold);require(_PHASE=='P3' and a['released'],'Held C target before candidate model seal')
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
    if _PHASE in {'P3','P4'}:
        a=_active(r,fold,K)
        require(not a['released'] and ((_PHASE=='P3' and fold is not None and
                a['fold']==fold) or (_PHASE=='P4' and fold is None and a['fold'] is None)),
                'Full/foreign/released kernel cannot cross fitting scopes')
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
    a=_active(r,fold,K)
    require(_PHASE=='P3' and a['released'],'Held pre cloud before all candidate model seals')
    f=_fold(r,fold);m=_coof(r)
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
    a=_active(r,fold,K);require(_PHASE=='P3' and a['released'],'Mean target before candidate model barrier')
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

def verify_seal(p):
    """Independently replay new seal hashes, retaining stat-checked read cache."""
    p=_path(p);require(p.is_relative_to(OUT),'Only new-run seal verification is generic')
    st=p.stat();signature=(st.st_size,st.st_mtime_ns)
    cached=_SEAL_CACHE.get(rel(p))
    if cached is not None and cached['signature']==signature:
        unchanged=True
        for name,sig in cached['stats'].items():
            st2=(ROOT/name).stat()
            if (st2.st_size,st2.st_mtime_ns)!=sig:
                unchanged=False;break
        if unchanged:return cached['value']
    value=read_json(p)
    require(value.get('passed') is True and isinstance(value.get('files'),dict),
            'New seal is not qualified: '+rel(p))
    stats={}
    for name,digest in value['files'].items():
        path=_path(ROOT/name)
        require(isinstance(digest,str) and len(digest)==64,'Malformed new seal SHA')
        checked(path,digest,'new-seal-independent-readback')
        st2=path.stat();stats[name]=(st2.st_size,st2.st_mtime_ns)
    _SEAL_CACHE[rel(p)]=dict(signature=signature,stats=stats,value=value)
    return value

def old_zero_record(r,K):
    _role(r);require(r['kind']=='outer' and K in {'P','G'},'Old zero is outer P/G only')
    require((r['id'],K) in old_zero_records,'Old zero metadata registry missing')
    return dict(old_zero_records[(r['id'],K)])

def release_final_scope(r,K,records):
    a=_active(r,K=K)
    require(_PHASE=='P4' and a['fold'] is None and not a['released'] and len(records)==3,
            'Final scope requires zero, Mean and Risk endpoints before closure')
    expected_arms={v+'-'+K for v in ['Z','M','R']}
    require({v.get('arm') for v in records}==expected_arms,'Final logical endpoint coverage changed')
    selection=read_json(OUT/'P3/selection'/r['id']/'choices.json')
    paths=[]
    for rec in records:
        arm=rec['arm'];i=int(selection['choices'][arm]['candidate_id'])
        require(rec.get('accepted') is True and rec['candidate_id']==i and
                rec['role_id']==r['id'] and rec['K']==K and rec['fold'] is None and
                rec['t']==4. and rec['delta']==contract()['candidates'][i]['delta'],
                'Final endpoint does not match fixed same-role selection')
        path=_path(ROOT/rec['path']);meta=read_json(path.with_suffix('.json'))
        checked(path,rec['sha256'],'P4-final-endpoint-seal')
        require(rec['sha256']==meta['sha256'] and meta.get('optimizer',{}).get('accepted') is True
                and float(meta['t'])==4. and meta.get('training_fingerprint')==rec['training_fingerprint'],
                'Final parameter endpoint lacks original accepted small risk proof')
        if not path.is_relative_to(OUT):
            old=old_zero_record(r,K)
            require(i==0 and rec.get('reused') is True and old['model_path']==rec['path'] and
                    old['expected_sha256']==rec['sha256'] and old['expected_t']==4.
                    and rec.get('replay',{}).get('max_gradient',float('inf'))<=1e-5,
                    'Final foreign model is not the exact qualified old zero')
        else:
            require(meta['role_id']==r['id'] and meta['fold'] is None and meta['K']==K and
                    meta['candidate_id']==i,'New final candidate routing mismatch')
        logical=OUT/'P3/models'/r['kind']/r['id']/(arm+'.json')
        require(read_json(logical)==rec,'Logical endpoint descriptor changed before closure')
        paths.extend([path,path.with_suffix('.json'),logical])
    for rec in records:
        if rec['candidate_id']==0:
            z=next(v for v in records if v['arm']=='Z-'+K)
            require(rec['path']==z['path'] and rec['sha256']==z['sha256'],
                    'Selected zero must point to exact Z tensor bytes')
    fits=[v for v in _FIT_RECORDS if v['role_id']==r['id'] and v['fold'] is None and v['K']==K]
    require(all(v['state']=='accepted' for v in fits),'Unaccepted final fit before closure')
    seal(OUT/'P4/final-barriers'/r['id']/K/'complete.json',paths,
         role_id=r['id'],K=K,logical_endpoints=3,query_reads=0,H_reads=0)
    a['released']=True

def _model_barrier():
    marker=verify_seal(OUT/'manifests/all-models-seal.json')
    for r in contract()['source_tasks']+contract()['roles']:
        folder=OUT/'P3/models'/r['kind']/r['id']
        for name in ['complete.json']+[arm+'.json' for arm in ['Z-P','Z-G','M-P','M-G','R-P','R-G']]:
            require(rel(folder/name) in marker['files'],'Global all-models seal is missing a registered endpoint')
    return marker

def _prediction_barrier():
    marker=verify_seal(OUT/'manifests/all-predictions-seal.json')
    for kind,expected in [('source',1728),('outer',14400)]:
        p=OUT/kind/'predictions/complete.json'
        require(rel(p) in marker['files'],'Global prediction seal omits a registered scope')
        child=verify_seal(p)
        require(child.get('rows')==expected and child.get('labels_read') is False,
                'Complete prediction count or label-before-seal proof changed')
    return marker

@contextlib.contextmanager
def _exact_query_capability(paths):
    previous=getattr(_READ_CAPABILITY,'paths',set())
    require(not previous,'Nested query capability not allowed')
    _READ_CAPABILITY.paths={str(Path(v).resolve()) for v in paths}
    try:yield
    finally:_READ_CAPABILITY.paths=previous

def _query_package(r,name,columns,purpose):
    _role(r)
    expected=('source-query-post' if r['kind']=='source' else 'H-post') if purpose=='post' else (
        'source-query-label' if r['kind']=='source' else 'H-label')
    require(name==expected,'Exact query package routing mismatch')
    path=OLD/'packages'/r['id']/(name+'.parquet');sidecar=path.with_suffix('.package.json')
    with _exact_query_capability([path,sidecar]):
        meta=read_json(sidecar)
        require(meta['role_id']==r['id'] and meta['kind']==name and meta['rows']==24 and
                set(columns)<=set(meta['columns']),'Query package metadata changed')
        frame=_frame(path,('post-seal-query-' if purpose=='post' else 'post-prediction-label-')+name,columns)
    require(len(frame)==24 and list(frame.columns)==columns and frame.visit_id.is_unique,
            'Query projection is not exactly24 independent registered visits')
    _QUERY_READS[name]+=1
    return frame

def read_query_post(r):
    require(_PHASE=='P5_predict','Query numeric post only during frozen prediction phase')
    _model_barrier()
    name='source-query-post' if r['kind']=='source' else 'H-post'
    frame=_query_package(r,name,['visit_id',*POS],'post')
    require(np.isfinite(frame[POS].to_numpy(dtype=np.float64)).all(), 'Nonfinite actual post query')
    return frame

def read_query_labels(r):
    require(_PHASE=='P6_score','Query labels only during post-prediction scoring phase')
    _prediction_barrier()
    name='source-query-label' if r['kind']=='source' else 'H-label'
    frame=_query_package(r,name,['visit_id','content_id','label_id','protocol','is_U'],'label')
    require(set(frame.protocol)=={r['target']} and frame.content_id.nunique()==6 and
            frame.groupby('content_id').size().eq(4).all() and set(frame.label_id)==set(LABELS),
            'Query label global content/target membership changed')
    expected=set(r.get('validation_contents',r.get('query_contents',[])))
    require(expected and set(frame.content_id)==expected and
            np.array_equal(frame.is_U.to_numpy(bool),np.isin(truths(frame),r['missing'])),
            'Actual query content or frozen C/U mask changed')
    return frame

def read_C_evaluation(r):
    _role(r);require(_PHASE=='P5_predict','Frozen legal-C diagnostic only after final training')
    _model_barrier()
    path=OLD/'packages'/r['id']/'C-post.parquet'
    meta=read_json(path.with_suffix('.package.json'))
    require(meta['role_id']==r['id'] and meta['kind']=='C-post','C evaluation package identity')
    frame=_frame(path,'frozen-final-C-diagnostic',META+POS,
                 [('content_id','in',sorted(r['C_contents']))])
    require(set(frame.content_id)==set(r['C_contents']) and set(frame.protocol)=={r['target']} and
            len(frame)==(48 if r['kind']=='source' else 64) and
            not set(truths(frame))&set(r['missing']),'C diagnostic entered target-U or foreign contents')
    return frame

def read_bootstrap_weights(contents):
    require(_PHASE=='P6_score' and len(contents)==30 and len(set(contents))==30,
            'Bootstrap only during full global content scoring')
    _prediction_barrier()
    path=OLD/'scores/bootstrap-content-weights.parquet'
    frame=_frame(path,'sealed-shared-business-stratified-bootstrap',list(contents))
    require(list(frame.columns)==list(contents) and len(frame)==10000,
            'Original shared content bootstrap ordering/draw count changed')
    return frame

def audit_snapshot():
    write(OUT/'audits/access-events.json',dict(events=_EVENTS,read_counts=dict(_READS),files=_FILES,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,query_reads=dict(_QUERY_READS),
        historical_access_audit_complete=False,API_not_OS_access_proof=True))

def initialize():
    global _PARENT,_CONTRACT
    require(os.environ.get('TRC1_SUPERVISED')=='1' and np.isfinite(PRIOR_SECONDS),
            'Full run must be launched by its independent supervisor')
    allowed={'supervision','preverification','recovery-contract.json','recovery-contract.md'}
    require(OUT.exists() and {p.name for p in OUT.iterdir()}<=allowed and
            (OUT/'supervision/registration.json').exists(),
            'Only supervisor/recovery metadata may exist before initialization')
    reg=_json(OUT/'supervision/registration.json')
    require(reg['version']=='TRC1-full-supervised-v1' and
            reg['prior_activity_seconds']==PRIOR_SECONDS==2519. and
            reg['full_cap_seconds']==FULL_CAP_SECONDS and
            reg['estimate_gate_seconds']==ESTIMATE_GATE_SECONDS and
            reg['child_pid']==os.getpid() and reg['expected_output_root']==rel(OUT),
            'Invalid full supervisor registration or user budget authority')
    require(all(name in sys.modules for name in
            ['pandas','pyarrow.dataset','pyarrow.parquet','torch']),
            'Native runtime entry must eagerly load Arrow before Torch')
    for name in ['fold_materials.py','frozen.py','student.py','objectives.py',
                 'engineering.py','cuda_probe.py']:
        require((CODE/name).read_bytes()==(ROOT/'eval/task_risk_consistency_control'/name).read_bytes(),
                'Scientific/numerical/monitor source changed: '+name)
    trace('CUDA_initialization_started')
    torch.set_num_threads(1)
    require(torch.cuda.is_available(),'CUDA unavailable')
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    trace('CUDA_initialization_completed')
    from recovery import initialize_sources
    _PARENT=initialize_sources(sys.modules[__name__])
    roles=_PARENT['roles']
    sources=[r for r in _PARENT['source_tasks'] if r['outer']==0 and r['inner_index']==0]
    require(len(roles)==60 and len(sources)==12,'Fixed72 full scope count changed')
    candidates=[dict(id=0,delta=[0.]*12)]
    for j in range(12):
        for sign in [-1.,1.]:
            values=[0.]*12;values[j]=sign*.125
            candidates.append(dict(id=len(candidates),delta=values))
    _CONTRACT=dict(version='TRC1-full-01-v1',plan_sha256=sha(PLAN),
        roles=roles,source_tasks=sources,candidates=candidates,
        pilot_candidate_ids=PILOT_IDS,t=4.,M=8,seed=SEED,beta=.1,
        sample_mass=dict(source_real=1/3,source_CORAL=.3,generated=1/30,C_real=1/3),
        source_cloud_key='TRC1-fold-v1|{role_id}|fold={fold}',
        full_source_cloud_key='{role_id}',source_cloud_purpose='classification-train',
        rho=1.,normalization_floor=1e-12,tie=1e-4,repeat_score_gate=1e-5,
        pilot_fit_max=256,full_fit_max=14720,fold_students_max=14400,
        final_new_students_max=320,engineering_primary_reuse_max=192,
        historical_independent_engineering_repeat_fits=64,primary_comparisons=6,
        original_gradient_max=1e-5,objective_replay_tolerance=1e-10,
        gradient_replay_tolerance=1e-10,parent_contract_sha256=_PARENT_AUTHORITY_SHA,
        historical_access_audit_complete=False,historical_156_derived_file_SHA_gap_preserved=True,
        full_budget_authorized=True,full_numeric_budget_pending_confirmation=False,
        full_cap_seconds=FULL_CAP_SECONDS,estimate_gate_seconds=ESTIMATE_GATE_SECONDS,
        work_stop_seconds=WORK_STOP_SECONDS,closeout_stop_seconds=CLOSEOUT_STOP_SECONDS,
        inherited_prior_activity_seconds=PRIOR_SECONDS,
        current_authority='P0-P6 full experiment; actual H-pre and target-U training numeric forbidden',
        source_query_pre_authorized=False,all_models_before_any_query=True,
        all_source_and_outer_predictions_before_any_query_labels=True,
        old_results_and_stops_preserved=True,
        internal_historical_evaluation_not_external_blind_validation=True,
        six_scientific_modules_byte_identical=True,
        recovery_contract_sha256=sha(OUT/'recovery-contract.json'))
    write(OUT/'manifests/contract.json',_CONTRACT)
    seal(OUT/'manifests/contract-seal.json',[OUT/'manifests/contract.json',PLAN,
         OUT/'recovery-contract.json'])
    write(OUT/'manifests/candidate-library.json',dict(candidates=candidates))
    write(OUT/'audits/environment.json',dict(python=sys.executable,
        python_version=sys.version,torch=torch.__version__,cuda=torch.version.cuda,
        GPU=torch.cuda.get_device_name(0),VRAM_bytes=torch.cuda.get_device_properties(0).total_memory,
        deterministic=True,TF32=False,CPU_training_fallback=False,
        dependencies_changed=False))
    progress('P0_full_sources_registered',roles=60,source_tasks=12,
             assets=len(_ASSETS),reused_primary_registry=len(reuse_candidates))
