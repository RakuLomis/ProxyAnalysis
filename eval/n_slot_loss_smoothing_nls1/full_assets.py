"""NLS1 closed source-full references to original source training risks.

Controlled reader adaptation: reuse certified KSI1/KTA1 metadata, authorize
only the registered120 training scopes, include same-risk S references, and derive
N masks from immutable member slots. No prediction/query/generation interface.
Stage authenticates metadata; numerical payloads are only opened by load_role.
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
KSI=c.ROOT/'outputs/kernel-signal-interface-ksi1/run-01'
FROZEN=KSI/'frozen-full'
FROZEN_SHA='c26f4149355cb76de1345ede3403c0188002250d71e4a10bb34cbc2fc98a82dc'
MODELS_SHA='937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367'
PILOT_SHA='4721f5cf7bf444b4abe6ad317b453bc2d89fce33741d92a56e7c1736a964a61b'
INVENTORY_SHA='3fc784f3229dd8e4432a55fa73057485fc8492cc96ce09788a2cbfe478069b52'
SR1_REVIEW_SHA='c560e7a703d08a9a8072bd28a3fc72ef90395627a8ae32ff8b1556a8be435c21'
_AUTH=None
PILOT=c.OUT.parent
FINAL_REVIEW_SHA='ff83663c3f2fff26b80ff748e61a50e784767ee5e6d2be1dd82c83a3468836cc'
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
    """Authenticate sealed NLS1 pilot inventory and compatible36 A1 endpoints."""
    c.guard();c.science_authorized();started=time.perf_counter()
    final=_receipt(PILOT/'pilot-final-review-complete.json',FINAL_REVIEW_SHA)
    c.require(final['pilot_completed'] is True and final['accepted_A1_models']==36
        and final['full_round_authorized'] is False,'old completed pilot is not retroactive full authority')
    pilot=_direct(final,PILOT/'pilot-complete.json');_receipt(PILOT/'pilot-complete.json')
    c.require(pilot['execution_passed'] and pilot['pilot_only'] and pilot['accepted_models']==36
        and not pilot['actual_H_completed'] and not pilot['business_evaluation_completed']
        and not pilot['full_round_started'] and pilot['source_query_reads']==0,'complete old training-only pilot')
    inv=_direct(pilot,PILOT/'inventory.json');summary=_direct(pilot,PILOT/'pilot-summary.json')
    execution=_direct(pilot,PILOT/'execution.json');registry=_direct(pilot,PILOT/'endpoint-registry.json')
    c.require(summary['passed'] and len(summary['role_records'])==12 and len(registry['endpoints'])==36,
        'original fixed12 role and36 accepted endpoint registry')
    for name in ('objective.py','convex_head.py'):
        c.checked(c.CODE/name,execution['files'][name],'unchanged original NLS1 scientific implementation')
        c.checked(c.ROOT/execution['snapshot']/name,execution['files'][name],'same pilot frozen scientific implementation')
    roles=deepcopy(inv['roles']);ids=[r['id'] for r in roles];pilot_ids=list(inv['pilot_ids'])
    c.require(len(ids)==len(set(ids))==120 and len(pilot_ids)==12
        and pilot_ids==[r['id'] for r in roles if r['outer']==0 and r['inner_index']==1]
        and all(r['kind']==r['level']=='source' for r in roles),'same source120 and fixed12 pilot scopes')
    authority=c.descriptor(c.OUT/'contract.json');contract=c.auth_json(c.OUT/'contract.json',authority['sha256'],'new full source training contract')
    c.require(contract['passed'] and contract['stage']=='source-full' and contract['source_tasks']==120
        and contract['full_round_authorized'] is True,'new explicit source-full authority')
    cfg=deepcopy(inv['cfg']);cfg.update(execution_stage='source-full',full_round_authorized=True,
        allowed_training_scope_ids=ids,source_full_authorization=authority,source_query_allowed=False)
    c.require(all(cfg[k] is False for k in ('actual_H_allowed','actual_H_pre_allowed',
        'source_query_pre_allowed','target_U_training_numeric_allowed')),'same closed source-only capabilities')
    expected_mask=hashlib.sha256(bytes([0]*288+[1]*1152+[0]*48)).hexdigest()
    policy=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
        original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
    reused=[]
    for entry in registry['endpoints']:
        c.guard();e=deepcopy(entry);sid=e['scope_id'];arm=e['kernel']
        c.require(sid in pilot_ids and arm in ARMS,'only original three-kernel pilot endpoints')
        d=e['complete'];c.checked(c.ROOT/canonical(d['path']),d['sha256'],'preserved accepted pilot endpoint seal')
        complete=_receipt(c.ROOT/d['path'])
        c.require(complete['accepted'] and complete['scope_id']==sid and complete['kernel']==arm
            and complete['n_loss_temperature']==.25 and complete['source_query_reads']==0,'same accepted pilot A1 endpoint')
        for key in ('metadata','model'):
            desc=e[key];c.require(complete['files'].get(desc['path'])==desc['sha256'],'pilot endpoint directly binds '+key)
        md=c.auth_json(c.ROOT/e['metadata']['path'],e['metadata']['sha256'],'compatible prior A1 parameter metadata')
        old=inv['catalog']['model_metadata'][sid+'|'+arm]
        c.require(md['passed'] and md['accepted'] and md['scope_id']==sid and md['kernel']==arm
            and md['material_fingerprint']==old['risk_fingerprint'] and md['N_mask_sha256']==expected_mask
            and md['model']==e['model'] and md['n_loss_temperature']==.25 and md['other_temperature']==1.
            and md['inference_temperature']==1. and md['outer_temperature_prefactor'] is True
            and md['lambda_W']==.0025 and md['bias_regularized'] is False
            and md['row_count']==1488 and md['solver_policy']==policy,'same material, mask, loss, regularization and solver')
        fp=md['objective_fingerprint'];c.require(fp['source_sha256']==execution['files']['objective.py']
            and fp['N_mask_sha256']==expected_mask and fp['temperature']==.25
            and fp['other_temperature']==1. and fp['temperature_outside_CE_prefactor'] is True
            and abs(fp['N_mass']-1/30)<1e-12 and fp['N_rows']==1152,'same versioned objective identity')
        a=md['audit'];c.require(a['accepted'] and a['max_gradient']<=1e-5
            and a['objective_replay_error']<1e-10 and a['gradient_replay_error']<1e-10,'unchanged numerical acceptance')
        for key in ('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads','old_predictions_decoded','new_generation'):
            c.require(md[key]==0,'same closed pilot permission '+key)
        e['reuse_metadata']=deepcopy(md);e['arm']=arm+'_A1';e['reused_pilot']=True;reused.append(e)
    c.require(len({(e['scope_id'],e['kernel']) for e in reused})==36,'all36 unique compatible prior endpoints')
    records=deepcopy(summary['role_records'])
    for row in records:
        c.require(row['role_id'] in pilot_ids,'same original role alias member')
        for key in ('alias','diagnostics'):
            d=row[key];c.require(pilot['files'].get(d['path'])==d['sha256'],'pilot global seal binds role '+key)
            value=c.auth_json(c.ROOT/d['path'],d['sha256'],'preserved pilot role '+key)
            c.require(value['passed'] and value['role_id']==row['role_id'],'same accepted role metadata')
    old_references=[]
    for e in [*inv['catalog']['endpoints'],*inv['catalog']['S_endpoints']]:
        kernel=e['arm'];old_references.append(dict(scope_id=e['scope_id'],
            arm='S' if kernel=='S' else kernel+'_A0',kernel=kernel,
            model=dict(path=e['path'],sha256=e['sha256']),
            metadata=dict(path=e['metadata_path'],sha256=e['metadata_sha256']),
            original_entry=deepcopy(e),reused_pilot=False))
    c.require(len(old_references)==480 and len({(e['scope_id'],e['arm']) for e in old_references})==480,
        'all480 certified old parameter references, no invented baselines')
    return dict(cfg=cfg,catalog=deepcopy(inv['catalog']),roles=roles,pilot_roles=deepcopy(inv['pilot_roles']),
        pilot_ids=pilot_ids,allowed_ids=ids,reuse_endpoints=reused,reuse_role_records=records,
        old_references=old_references,
        origin=dict(pilot_final_review=c.descriptor(PILOT/'pilot-final-review-complete.json'),
            pilot_complete=c.descriptor(PILOT/'pilot-complete.json'),pilot_inventory=c.descriptor(PILOT/'inventory.json'),
            compatible_A1_endpoints=36,remaining_A1_fits=324,old_references=480,
            scientific_source={k:execution['files'][k] for k in ('objective.py','convex_head.py')},
            source_scopes=120,new_full_authority=authority,old_predictions_decoded=0,
            numerical_payloads_deserialized=0,old_results_preserved=True,seconds=time.perf_counter()-started),
        forbidden_counts=dict(H_reads=0,query_pre_reads=0,source_query_post_reads=0,
            target_U_training_numeric_reads=0,new_generation=0))


def configure(value):
    global _STAGE,_READER
    c.require(_STAGE is None,'NLS1 full source capability configured once');c.science_authorized()
    c.require(value['cfg']['execution_stage']=='source-full' and len(value['allowed_ids'])==120
        and value['allowed_ids']==value['cfg']['allowed_training_scope_ids']
        and value['cfg']['source_query_allowed'] is False and value['cfg']['full_round_authorized'] is True,
        'exact120 training only; evaluation requires separate sealed capability')
    _STAGE=value
    import asset_reader
    result=asset_reader.configure(value['cfg']);_READER=asset_reader
    return dict(passed=True,parent_reader=result,allowed_scopes=120,source_query_reader=False,
        old_prediction_decoder=False,new_generation=0)


def _scope(role):
    c.require(_STAGE is not None,'configure authenticated NLS1 metadata before numerical reads')
    c.require(role['id'] in _STAGE['allowed_ids'] and _STAGE['cfg']['scope_registry'][role['id']]==role
        and role['kind']==role['level']=='source','only exact original120 source task objects')
    c.science_authorized();c.guard()


def _member_mask(members,*,strong=False):
    expected=336 if strong else 1488
    c.require(len(members)==expected,'complete original member ledger before mask')
    mask=[];parents={};slots={}
    for i,row in enumerate(members):
        c.require(row['row_index']==i,'original ordered row index')
        slot=row['slot_type'];slots[slot]=slots.get(slot,0)+1;native=slot=='native-P'
        c.require(slot in ('source-post','plain-CORAL','target-C','native-P'),
            'only original P-risk training slots, no inferred or other-native mask')
        if native:parents.setdefault(str(row['parent_token']),[]).append(int(row['view']))
        mask.append(native)
    if strong:
        c.require(not any(mask) and slots=={'source-post':144,'plain-CORAL':144,'target-C':48},
            'real-post S336 contains no generated slot')
    else:
        c.require(mask==[288<=i<1440 for i in range(1488)] and sum(mask)==1152
            and slots=={'source-post':144,'plain-CORAL':144,'native-P':1152,'target-C':48}
            and len(parents)==144 and all(len(v)==8 and sorted(v)==list(range(8)) for v in parents.values()),
            'ledger-derived mask equals original N1152 range and144 complete M8 parents')
    return mask,dict(passed=True,slot='native-P',rows=expected,N_rows=sum(mask),
        begin=None if strong else 288,end=None if strong else 1440,parents=len(parents),
        views=0 if strong else 8,member_mask_verified=True,range_equal=True,
        parent_view_verified=True,metadata_only=True,no_generated_slot=strong)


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
    mask,mask_audit=_member_mask(base['members'])
    n_mask=torch.tensor(mask,device=base['x'].device,dtype=torch.bool)
    mass=float(base['mass'][n_mask].sum());c.require(abs(mass-1/30)<1e-12,'original N mass remains1/30')
    mask_audit.update(N_mass=mass,metadata_only=False)
    strong=risk_adapter._base(loaded,'S');risk_adapter._quality(strong,336)
    smask,smask_audit=_member_mask(strong['members'],strong=True)
    S_n_mask=torch.tensor(smask,device=strong['x'].device,dtype=torch.bool)
    sentry=next(e for e in _STAGE['catalog']['S_endpoints'] if e['scope_id']==sid)
    c.require(risk_adapter.fingerprint(strong)==sentry['risk_fingerprint'],'same original S336 training risk')
    _COUNTS['model_tensor_reads']+=1;S_state=_tensor(sentry,'original frozen source real-post S parameters')
    c.require(all(torch.equal(S_state[k],loaded['atoms'][k]) for k in ('mu','scale'))
        and S_state['weight'].shape==(6,167) and S_state['bias'].shape==(6,),
        'same S source feature coordinates and six-class LR')
    smask_audit.update(N_mass=0.,metadata_only=False,n_loss_temperature_identity=True)
    _COUNTS['training_role_reads']+=1
    result=dict(role=role,risks=risks,states=states,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale'],
        members=deepcopy(base['members']),n_mask=n_mask,mask=n_mask,mask_audit=mask_audit,
        S_risk=strong,S_state=S_state,S_n_mask=S_n_mask,S_mask_audit=smask_audit,
        S_metadata=deepcopy(_STAGE['catalog']['S_model_metadata'][sid]),S_reference=deepcopy(sentry),
        risk_fingerprints={a:entries[a]['risk_fingerprint'] for a in ARMS},
        provenance=dict(passed=True,material=md,models=entries,S_model=sentry,
            original_risk_fingerprints_replayed=True,actual_M8_reused=True,new_generation=0,
            no_prediction_reads=True,member_N_mask=mask_audit),
        model_metadata={a:_STAGE['catalog']['model_metadata'][sid+'|'+a] for a in ARMS})
    _LAST=result;return result

def clear_cache():
    global _LAST
    _LAST=None
    if _READER is not None:_READER.clear_cache()

def engineering():
    """Pure metadata canaries; caller performs separate CUDA loss tests."""
    rejected=[]
    for name in ('../escape','F:/outside','outputs\\wrong','/absolute'):
        try:canonical(name)
        except RuntimeError:rejected.append(name)
    c.require(len(rejected)==4 and len(ARMS)==3,'source-only typed asset path rejection')
    members=[]
    for slot,count in [('source-post',144),('plain-CORAL',144),('native-P',1152),('target-C',48)]:
        for j in range(count):members.append(dict(row_index=len(members),slot_type=slot,
            parent_token='parent%d'%(j//8),view=j%8))
    mask,audit=_member_mask(members);bad=deepcopy(members);bad[0]['slot_type']='native-P'
    try:_member_mask(bad)
    except RuntimeError:mask_rejected=True
    else:mask_rejected=False
    c.require(mask_rejected,'native slot outside N must fail rather than use hardcoded range')
    strong=[dict(row_index=i,slot_type='source-post' if i<144 else 'plain-CORAL' if i<288 else 'target-C')
        for i in range(336)]
    _,saudit=_member_mask(strong,strong=True)
    return dict(passed=True,synthetic_only=True,path_rejections=4,wrong_slot_rejected=True,
        N_member_mask_audit=audit,S_noN_audit=saudit,no_generator=True,no_query_reader=True,
        no_old_prediction_decoder=True,new_fits=0,new_tensor_decodes=0,only_three_kernel_risks=True,
        S_noN_exact_temperature_alias=True)
