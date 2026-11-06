"""Frozen-full KSI1 references to the completed KTA1 source-only experiment.

Controlled changes from assets.py: authenticated metadata reuse, source120
read-only scope, and independent all120 training-response query barriers.
Original material/model fingerprint, coordinate, risk and logits replay remain
unchanged. No training, Hessians, derivatives or generation are implemented.

Metadata certification precedes all tensor/Arrow reads. Saved M8 arrays are
accepted only after their exact risk fingerprints match the sealed model.
No generator, H, query-pre, or target-U training capability is exposed.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
from pathlib import Path, PurePosixPath
import time
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
R2=BASE/'full-r2';R3=BASE/'full-r3';R6=BASE/'full-r6'
ARMS=('K00P','K11P','K11Pperm')
POS=['Z167-POS_x%03d'%j for j in range(167)]
LOGITS=['logit_%d'%j for j in range(6)]
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
    'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback')
PINS={
    'r6-complete':'b929989fe891f34b77096c64083d4d384278d46c933d4cfcc0236e1c2a97f071',
    'r2-stop':'b2562ef35f51173d5e388286b8e36ded6987e5c95db79dd8d1ff718785e0f645',
    'r2-models':'937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367',
    'r3-evaluation':'1f735d90bb35872594a798c4b9606ce12cbea2dda25e89f2b9d2486db87d290f',
}
_STAGE=None
_READER=None
_LAST=None
_PRED=None
_GLOBAL_QUERY_BARRIER=None
DIR=c.OUT/'frozen-full'
PILOT_SHA='4721f5cf7bf444b4abe6ad317b453bc2d89fce33741d92a56e7c1736a964a61b'
INVENTORY_SHA='3fc784f3229dd8e4432a55fa73057485fc8492cc96ce09788a2cbfe478069b52'
SR1_REVIEW_SHA='c560e7a703d08a9a8072bd28a3fc72ef90395627a8ae32ff8b1556a8be435c21'
_AUTH=None
_COUNTS=dict(model_tensor_reads=0,material_tensor_reads=0,training_role_reads=0,
    source_query_post_reads=0,existing_prediction_reads=0,H_reads=0,query_pre_reads=0,
    target_U_training_numeric_reads=0,new_generation=0)

def access_snapshot():return deepcopy(_COUNTS)

def canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical relative KSI1 capability')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and p.as_posix()==name and all(v not in ('.','..') for v in p.parts),
        'no absolute, escaped or aliased capability')
    return name

def _receipt(path,pin=None):
    if pin is not None:c.checked(path,pin,'pinned completed source producer')
    return c.verify_receipt(path)

def _direct(receipt,path,expected=None):
    name=canonical(c.rel(path));c.require(name in receipt['files'],'direct producer member '+name)
    digest=receipt['files'][name]
    if expected is not None:c.require(digest==expected,'same certified member SHA')
    return c.auth_json(path,digest,'certified old KTA1 source metadata')

def _frozen_authorized():
    """Old pilot permission is necessary, never sufficient for source120."""
    c.science_authorized()
    path=DIR/'contract.json'
    if _AUTH is None:value=c.read(path)
    else:value=c.auth_json(path,_AUTH['sha256'],'same immutable frozen120 contract')
    c.require(value.get('passed') is True and value.get('frozen_source_full_authorized') is True
        and value.get('frozen120allowed') is True and value.get('source_tasks')==120
        and value.get('newfits')==value.get('new_model_fits')==value.get('new_Hessians')==0
        and value.get('frozen_only') is True and value.get('stage')=='source-full'
        and value.get('full_round_authorized') is True,'explicit source120 frozen-only authority, no fits or Hessians')
    for key in ('actual_H_allowed','source_query_pre_allowed','target_U_training_numeric_allowed','A1_authorized'):
        c.require(value.get(key) is False,'closed frozen-full capability '+key)
    return value


def stage():
    """Reuse sealed all120 metadata; no tensors, Arrow, fits or new producers."""
    started=time.perf_counter();c.guard();_frozen_authorized()
    pilot=_receipt(c.OUT/'pilot-complete.json',PILOT_SHA)
    c.require(pilot.get('execution_passed') is True and pilot.get('pilot_only') is True
        and pilot.get('actual_H_completed') is False and pilot.get('full_round_started') is False,
        'old completed pilot remains pilot-only')
    old=_direct(pilot,c.OUT/'inventory.json',INVENTORY_SHA)
    sr1=_receipt(c.OUT/'stability-sr1/final-review-complete.json',SR1_REVIEW_SHA)
    review=_direct(sr1,c.OUT/'stability-sr1/review-status.json')
    c.require(review.get('passed') is True and review.get('execution_completed') is True
        and review.get('old_final_qualification_count')==0
        and review.get('implicit_attribution_qualified') is False
        and review.get('all_registered_derivatives_qualified') is False
        and review.get('A1_started') is False and review.get('source_full_extension_started') is False,
        'SR1 closed with original zero qualification preserved; frozen extension is a new contract')
    roles=deepcopy(old['roles']);ids=[r['id'] for r in roles]
    c.require(len(ids)==len(set(ids))==120 and all(r['kind']==r['level']=='source' for r in roles),
        'exact120 previously authenticated source scopes')
    cfg=deepcopy(old['cfg']);authority=c.descriptor(DIR/'contract.json')
    cfg.update(execution_stage='source-full',full_round_authorized=True,
        allowed_training_scope_ids=ids,source_query_allowed=False,source_full_authorization=authority)
    c.require(cfg['source_tasks']==roles and all(cfg[k] is False for k in
        ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed')),
        'same source scope metadata; forbidden numerical paths remain closed')
    catalog=deepcopy(old['catalog'])
    c.require(catalog['scope_count']==120 and catalog['model_references']==360
        and len(catalog['endpoints'])==360 and len(catalog['materials'])==120,
        'all120 same actual M8 and original three-arm model references')
    return dict(cfg=cfg,catalog=catalog,roles=roles,pilot_roles=deepcopy(old['pilot_roles']),
        pilot_ids=deepcopy(old['pilot_ids']),allowed_ids=ids,
        origin=dict(pilot=c.descriptor(c.OUT/'pilot-complete.json'),inventory=c.descriptor(c.OUT/'inventory.json'),
            SR1_review=c.descriptor(c.OUT/'stability-sr1/final-review-complete.json'),
            old_final_qualification_count=0,implicit_attribution_qualified=False,
            derivative_branch_closed=True,metadata_reused=True,full_producer_stage_repeated=False,
            numerical_payloads_deserialized=0,seconds=time.perf_counter()-started),
        forbidden_counts=dict(H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))

def configure(value):
    global _STAGE,_READER,_AUTH
    c.require(_STAGE is None,'KSI1 asset capability configured once')
    _frozen_authorized();_AUTH=c.descriptor(DIR/'contract.json');_STAGE=value
    import asset_reader
    result=asset_reader.configure(value['cfg']);_READER=asset_reader
    return dict(passed=True,parent_reader=result,allowed_scopes=120,frozen_only=True,new_fits=0,query_post_requires_all120_response_seal=True)

def _scope(role):
    c.require(_STAGE is not None,'configure authenticated metadata before numerical reads')
    c.require(role['id'] in _STAGE['allowed_ids'] and _STAGE['cfg']['scope_registry'][role['id']]==role
        and role['kind']==role['level']=='source','only exact120 authorized frozen source task objects')
    _frozen_authorized();c.guard()

def _tensor(d,purpose):
    import torch
    path=c.checked(c.ROOT/canonical(d['path']),d['sha256'],purpose)
    c.guard();return torch.load(path,map_location='cuda:0',weights_only=True)

def load_role(role):
    global _LAST
    _scope(role);sid=role['id']
    if _LAST is not None and _LAST['role']['id']==sid:return _LAST
    import torch,risk_adapter
    loaded=_READER._READER.load_scope(role);base=risk_adapter._base(loaded,'K00P')
    md=_STAGE['catalog']['materials'][sid];material=_receipt(c.ROOT/md['complete']['path'],md['complete']['sha256'])
    _COUNTS['material_tensor_reads']+=1;values=_tensor(md['values'],'saved original classification M8 numeric values')
    risks={'K00P':base}
    for arm in ARMS[1:]:
        old=values[arm]
        c.require(torch.equal(old['y'],base['y']) and torch.equal(old['mass'],base['mass'])
            and torch.equal(old['x'][:288],base['x'][:288]) and torch.equal(old['x'][1440:],base['x'][1440:]),
            'only actual saved N values differ; original X/A/T y/mass exact')
        risks[arm]=dict(base,x=old['x'],y=base['y'],mass=base['mass'])
    states={};entries={a:next(e for e in _STAGE['catalog']['endpoints'] if e['scope_id']==sid and e['arm']==a) for a in ARMS}
    for arm,data in risks.items():
        e=entries[arm];risk_adapter._quality(data,1488)
        c.require(risk_adapter.fingerprint(data)==e['risk_fingerprint']==md['parent_fingerprints'][arm],
            'actual M8 risks close exactly to previously sealed model fingerprints')
        _COUNTS['model_tensor_reads']+=1;state=_tensor(e,'original frozen source LR parameters')
        c.require(all(torch.equal(state[k],loaded['atoms'][k]) for k in ('mu','scale')),'exact original model feature coordinates')
        c.require(state['weight'].shape==(6,167) and state['bias'].shape==(6,),'frozen six-class LR')
        states[arm]=state
    _COUNTS['training_role_reads']+=1
    result=dict(role=role,risks=risks,states=states,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale'],
        members=deepcopy(base['members']),provenance=dict(passed=True,material=md,models=entries,
            original_risk_fingerprints_replayed=True,actual_M8_reused=True,new_generation=0),
        model_metadata={a:_STAGE['catalog']['model_metadata'][sid+'|'+a] for a in ARMS})
    _LAST=result;return result

def prediction_frame(pilot_ids=None):
    global _PRED
    c.require(_STAGE is not None,'configured source prediction capability')
    chosen=list(_STAGE['allowed_ids'] if pilot_ids is None else pilot_ids)
    c.require(set(chosen)<=set(_STAGE['allowed_ids']) and len(chosen)==len(set(chosen)),'frozen120 prediction scope filter')
    import pyarrow.dataset as ds
    if _PRED is None:
        d=_STAGE['catalog']['scored_predictions'];path=c.checked(c.ROOT/d['path'],d['sha256'],'completed existing source prediction table')
        predicate=ds.field('scope_id').isin(_STAGE['allowed_ids']) & ds.field('arm').isin(ARMS)
        _PRED=ds.dataset(str(path),format='parquet').to_table(filter=predicate).to_pandas()
        c.require(len(_PRED)==120*3*24 and not _PRED.duplicated(['scope_id','arm','visit_id']).any(),'three original arms and exact24 source query identities per120 scopes')
        _COUNTS['existing_prediction_reads']+=1;c.event(operation='KSI1_existing_prediction_read',path=d['path'],
            sha256=d['sha256'],rows=len(_PRED),retrospective=True,new_model_inference=False)
    return _PRED[_PRED.scope_id.isin(chosen)].copy()

def query(role,response_barrier):
    global _GLOBAL_QUERY_BARRIER
    _scope(role)
    c.require(isinstance(response_barrier,dict) and {'path','sha256'}<=set(response_barrier),'explicit current response seal before query features')
    name=canonical(response_barrier['path']);path=c.ROOT/name
    c.require(path.absolute().is_relative_to(DIR.absolute()),'response barrier belongs to distinct frozen-full namespace')
    seal=c.auth_json(path,response_barrier['sha256'],'training response committed before real-query feature diagnostic')
    c.require(seal['passed'] and seal['role_id']==role['id'] and seal['training_response_sealed'] is True,
        'exact role and completed training-only response barrier')
    global_path=DIR/'training-responses-complete.json'
    if _GLOBAL_QUERY_BARRIER is None:
        global_seal=c.verify_receipt(global_path)
        c.require(global_seal['passed'] and global_seal['training_response_sealed'] is True
            and global_seal['roles']==120,'all120 frozen training diagnostics committed before query features')
        _GLOBAL_QUERY_BARRIER=dict(value=global_seal,descriptor=c.descriptor(global_path))
    else:
        dglobal=_GLOBAL_QUERY_BARRIER['descriptor'];c.checked(global_path,dglobal['sha256'],'same immutable global response barrier')
    c.require(_GLOBAL_QUERY_BARRIER['value']['files'].get(name)==response_barrier['sha256'],
        'global response seal directly binds this same per-role response')
    import torch,pyarrow.dataset as ds
    d=_STAGE['cfg']['evaluation_entries'][role['id']]['post'];cfg=_STAGE['cfg']
    prefix='outputs/context-conditional-channel-20261019/run-01/packages/'+role['id']+'/'
    c.require(d['path']==prefix+'source-query-post.parquet' and d['level']=='source' and d['kind']=='source-query-post'
        and d['expected_rows']==24 and d['columns']==[d['source_id']]+POS,'physical source-query-post-only typed partition')
    for key,hkey in (('path','sha256'),('metadata_path','metadata_sha256')):
        c.require(cfg['evaluation_fixed'].get(d[key])==d[hkey],'query source comes from original certified metadata index')
    metadata=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'original source query post producer')
    c.require(metadata['role_id']==role['id'] and metadata['kind']==d['kind'] and metadata['sha256']==d['sha256']
        and metadata['rows']==24,'exact source-query-post package producer')
    p=c.checked(c.ROOT/d['path'],d['sha256'],'legal source-query-post after response seal')
    frame=ds.dataset(str(p),format='parquet').to_table(columns=d['columns']).to_pandas()
    if d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
    c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any(),'exact24 held-out post visits')
    old=prediction_frame([role['id']]);truth=old[old.arm.eq('K00P')].set_index('visit_id').loc[frame.visit_id].reset_index()
    c.require(set(truth.content_id)==set(role['validation_contents']) and set(truth.protocol)=={role['query_deployment']}
        and not set(truth.content_id)&set(role['train_contents']),'whole-query held content and pseudo-target deployment')
    loaded=load_role(role);raw=torch.as_tensor(frame[POS].to_numpy(dtype='float64'),device='cuda',dtype=torch.float64)
    x=(raw-loaded['mu'])/loaded['scale'];y=torch.as_tensor(truth.true_class.to_numpy(dtype='int64'),device='cuda')
    is_U=torch.as_tensor(truth.is_U.to_numpy(dtype='bool'),device='cuda')
    logits={}
    for arm in ARMS:
        part=old[old.arm.eq(arm)].set_index('visit_id').loc[frame.visit_id]
        logits[arm]=torch.as_tensor(part[LOGITS].to_numpy(dtype='float64'),device='cuda')
        state=loaded['states'][arm];replay=x@state['weight'].T+state['bias']
        c.require(float((replay-logits[arm]).abs().max())<1e-10,'exact preserved post-logit replay under original coordinates')
    c.require(int(is_U.sum())==8 and len(y)==24,'U8/C16 diagnostic composition')
    _COUNTS['source_query_post_reads']+=1;c.event(operation='KSI1_post_response_query_read',role_id=role['id'],
        path=d['path'],sha256=d['sha256'],rows=24,response_seal=response_barrier,retrospective=True,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return dict(x=x,y=y,is_U=is_U,identity=truth[['visit_id','content_id','label_id','protocol','is_U']].to_dict('records'),
        preserved_logits=logits,role=role,response_barrier=deepcopy(response_barrier),raw_post=raw)

def clear_cache():
    global _LAST
    _LAST=None
    if _READER is not None:_READER.clear_cache()

def engineering():
    rejected=[]
    for name in ('../escape','F:/outside','outputs\\wrong','/absolute'):
        try:canonical(name)
        except RuntimeError:rejected.append(name)
    c.require(len(rejected)==4 and len(ARMS)==3,'source-only typed asset path rejection')
    return dict(passed=True,synthetic_only=True,path_rejections=4,no_generator=True,no_query_pre=True,
        old_material_fp_replay_required=True,only_three_frozen_arms=True,new_fits=0,new_tensor_decodes=0,
        new_Hessians=0,new_derivative_checks=0,source_scopes=120,all120_query_barrier_required=True)
