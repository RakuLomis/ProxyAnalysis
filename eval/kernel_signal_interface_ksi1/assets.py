"""Closed KSI1 references to the completed KTA1 source-only experiment.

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

def stage():
    """Certify all120 metadata scopes; do not deserialize tensors or Arrow."""
    started=time.perf_counter();c.guard()
    root=_receipt(R6/'complete.json',PINS['r6-complete'])
    c.require(root['execution_passed'] and root['source_full_experiment_completed'] and not root['actual_H_completed'],
        'completed source-only KTA1, actualH remains unobserved')
    proof=_direct(root,R6/'independent-verification.json')
    c.require(proof['passed'] and proof['calibration_heads']==960 and proof['held_content_cells']==2880
        and proof['strict_probes']==1440 and proof['P_G_kernels']==1920,'complete previous scientific matrix')
    stop=_receipt(R2/'stopped-complete.json',PINS['r2-stop'])
    oldcfg=_direct(stop,R2/'inventory.json');models=_receipt(R2/'models-complete.json',PINS['r2-models'])
    registry=_direct(models,R2/'classification/endpoint-registry.json')
    oldeval=_receipt(R3/'evaluation/complete.json',PINS['r3-evaluation'])
    # R3 own inventory is bound by its stage receipt, not inferred from payload.
    source_stage_path=R3/'evaluation-stage-complete.json'
    source_stage_sha=proof['source_evaluation']['source_stage_complete']['sha256']
    source_stage=_receipt(source_stage_path,source_stage_sha);evalcfg=_direct(source_stage,R3/'inventory.json')
    for key in ('scope_registry','source_tasks','labels'):
        c.require(oldcfg[key]==evalcfg[key],'same original source registration '+key)
    endpoints={(e['scope_id'],e['arm']):deepcopy(e) for e in registry['endpoints'] if e['arm'] in ARMS}
    c.require(len(endpoints)==360,'all120 source scopes and three frozen endpoints')
    roles=deepcopy(oldcfg['source_tasks']);pilot_ids=list(oldcfg['pilot_ids']);rolemap={r['id']:r for r in roles}
    c.require(len(roles)==120 and len(pilot_ids)==12 and set(pilot_ids)<=set(rolemap),'fixed original twelve tasks')
    materials={};model_metadata={}
    for role in roles:
        c.guard();sid=role['id'];c.require(role['level']==role['kind']=='source','no outer role')
        c.require(len(role['train_contents'])==18 and len(role['validation_contents'])==6
            and not set(role['train_contents'])&set(role['validation_contents']),'whole-content source training scope')
        key=hashlib.sha256(sid.encode()).hexdigest()[:20]
        directory=R2/'classification/materials'/key;marker=directory/'complete.json'
        # Own producer + sealed model fingerprint closes numerical authenticity
        # at load_role; do not claim this checkpoint was globally sealed in R2.
        material=_receipt(marker);c.require(material['passed'] and material['role_id']==sid,'saved actual M8 producer')
        values=directory/'new-risk-values.pt';c.require(c.rel(values) in material['files'],'actual numeric values directly sealed')
        audit=_direct(material,directory/'audit.json')
        c.require(audit['passed'] and audit['role_id']==sid and audit['risk_audit']['passed'],'same accepted training material audit')
        for arm in ARMS:
            e=endpoints[(sid,arm)];name=canonical(e['path']);mdname=canonical(e['metadata_path'])
            c.require(models['files'].get(name)==e['sha256'] and models['files'].get(mdname)==e['metadata_sha256'],
                'global model seal directly binds parameter and sidecar')
            md=c.auth_json(c.ROOT/mdname,e['metadata_sha256'],'frozen original risk/parameter metadata')
            c.require(md['passed'] and md['accepted'] and md['scope_id']==sid and md['arm']==arm
                and md['sha256']==e['sha256'] and md['risk_fingerprint']==e['risk_fingerprint']
                and material['parent_fingerprints'][arm]==e['risk_fingerprint'],'exact material-to-model risk fingerprint bridge')
            c.require(md['lambda_x']==.0025 and md['t']==4. and md['tau']==0 and not md['bias_regularized'],
                'fixed original LR regularization and coordinates')
            a=md['risk_audit'];c.require(a['accepted'] and a['row_count']==1488 and a['dimensions']==167
                and a['max_gradient']<=1e-5 and a['objective_replay_error']<1e-10
                and a['gradient_replay_error']<1e-10,'original numerical acceptance')
            for forbidden in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
                c.require(md[forbidden]==0,'previous source endpoint permissions')
            model_metadata[sid+'|'+arm]=md
        materials[sid]=dict(complete=c.descriptor(marker),values=dict(path=c.rel(values),sha256=material['files'][c.rel(values)]),
            audit=c.descriptor(directory/'audit.json'),parent_fingerprints=material['parent_fingerprints'],
            numerical_fingerprint_replay_required=True,not_a_retroactive_global_R2_material_seal=True)
    cfg=deepcopy(oldcfg)
    cfg.update(execution_stage='ksi1-source-pilot',full_round_authorized=False,
        allowed_training_scope_ids=pilot_ids,source_query_allowed=False,
        evaluation_entries=deepcopy(evalcfg['evaluation_entries']),evaluation_fixed=deepcopy(evalcfg['evaluation_fixed']))
    c.require(all(cfg[k] is False for k in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed')),
        'no new H/pre/target-U capability')
    scored=R3/'evaluation/scored-predictions.parquet';c.require(c.rel(scored) in oldeval['files'],'scored predictions directly bound')
    catalog=dict(passed=True,source_only=True,payloads_deserialized=0,
        previous_complete=c.descriptor(R6/'complete.json'),previous_models=c.descriptor(R2/'models-complete.json'),
        previous_evaluation=c.descriptor(R3/'evaluation/complete.json'),previous_source_stage=c.descriptor(source_stage_path),
        endpoints=[endpoints[(r['id'],a)] for r in roles for a in ARMS],materials=materials,
        model_metadata=model_metadata,scored_predictions=dict(path=c.rel(scored),sha256=oldeval['files'][c.rel(scored)]),
        scientific_source=deepcopy(proof),scope_count=120,pilot_count=12,model_references=360,
        material_global_seal_gap_preserved=True,source_query_pre_allowed=False,actual_H_allowed=False,
        target_U_training_numeric_allowed=False,seconds=time.perf_counter()-started)
    return dict(cfg=cfg,catalog=catalog,roles=roles,pilot_roles=[rolemap[s] for s in pilot_ids],
        pilot_ids=pilot_ids,forbidden_counts=dict(H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))

def configure(value):
    global _STAGE,_READER
    c.require(_STAGE is None,'KSI1 asset capability configured once')
    c.science_authorized();_STAGE=value
    import asset_reader
    result=asset_reader.configure(value['cfg']);_READER=asset_reader
    return dict(passed=True,parent_reader=result,allowed_scopes=12,query_post_requires_own_response_seal=True)

def _scope(role):
    c.require(_STAGE is not None,'configure authenticated metadata before numerical reads')
    c.require(role['id'] in _STAGE['pilot_ids'] and _STAGE['cfg']['scope_registry'][role['id']]==role
        and role['kind']==role['level']=='source','only exact twelve authorized source task objects')
    c.science_authorized();c.guard()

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
    chosen=list(_STAGE['pilot_ids'] if pilot_ids is None else pilot_ids)
    c.require(set(chosen)<=set(_STAGE['pilot_ids']) and len(chosen)==len(set(chosen)),'prediction pilot scope filter')
    import pyarrow.dataset as ds
    if _PRED is None:
        d=_STAGE['catalog']['scored_predictions'];path=c.checked(c.ROOT/d['path'],d['sha256'],'completed existing source prediction table')
        predicate=ds.field('scope_id').isin(_STAGE['pilot_ids']) & ds.field('arm').isin(ARMS)
        _PRED=ds.dataset(str(path),format='parquet').to_table(filter=predicate).to_pandas()
        c.require(len(_PRED)==12*3*24 and not _PRED.duplicated(['scope_id','arm','visit_id']).any(),'three original arms and exact24 pilot query identities')
        _COUNTS['existing_prediction_reads']+=1;c.event(operation='KSI1_existing_prediction_read',path=d['path'],
            sha256=d['sha256'],rows=len(_PRED),retrospective=True,new_model_inference=False)
    return _PRED[_PRED.scope_id.isin(chosen)].copy()

def query(role,response_barrier):
    global _GLOBAL_QUERY_BARRIER
    _scope(role)
    c.require(isinstance(response_barrier,dict) and {'path','sha256'}<=set(response_barrier),'explicit current response seal before query features')
    name=canonical(response_barrier['path']);path=c.ROOT/name
    c.require(path.absolute().is_relative_to(c.OUT.absolute()),'response barrier belongs to current KSI1 namespace')
    seal=c.auth_json(path,response_barrier['sha256'],'training response committed before real-query feature diagnostic')
    c.require(seal['passed'] and seal['role_id']==role['id'] and seal['training_response_sealed'] is True,
        'exact role and completed training-only response barrier')
    global_path=c.OUT/'training-responses-complete.json'
    if _GLOBAL_QUERY_BARRIER is None:
        global_seal=c.verify_receipt(global_path)
        c.require(global_seal['passed'] and global_seal['training_response_sealed'] is True
            and global_seal['roles']==12,'all fixed twelve training responses committed before query features')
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
        old_material_fp_replay_required=True,only_three_frozen_arms=True,new_fits=0,new_tensor_decodes=0)
