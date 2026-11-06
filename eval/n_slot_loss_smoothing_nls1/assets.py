"""NLS1 closed pilot-only references to original source training risks.

Controlled reader adaptation: reuse certified KSI1/KTA1 metadata, authorize
only the original12 training scopes, include same-risk S references, and derive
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
    """Authenticate source120 inventory and480 old endpoints, no numeric reads."""
    started=time.perf_counter();c.guard();c.science_authorized()
    frozen=_receipt(FROZEN/'complete.json',FROZEN_SHA)
    c.require(frozen.get('execution_passed') is True and frozen.get('actual_H_completed') is False
        and frozen.get('A1_started') is False,'completed frozen-only predecessor, no inherited A1 authority')
    old=_direct(frozen,FROZEN/'inventory.json')
    pilot=_receipt(KSI/'pilot-complete.json',PILOT_SHA)
    c.require(pilot['files'].get(c.rel(KSI/'inventory.json'))==INVENTORY_SHA,
        'original pilot directly binds historical source inventory')
    c.checked(KSI/'inventory.json',INVENTORY_SHA,'unchanged original KSI1 source metadata inventory')
    c.require(old['origin']['inventory']==dict(path=c.rel(KSI/'inventory.json'),sha256=INVENTORY_SHA),
        'completed frozen inventory refers to the original pilot metadata')
    closure=_direct(frozen,FROZEN/'closure-status.json')
    c.require(closure['passed'] is True and closure['source_frozen_diagnostics_completed'] is True
        and closure['old_stop_preserved'] is True and closure['A1_started'] is False,
        'predecessor closeout and original stop remain preserved')
    roles=deepcopy(old['roles']);ids=[r['id'] for r in roles];pilot_ids=list(old['pilot_ids'])
    c.require(len(ids)==len(set(ids))==120 and len(pilot_ids)==len(set(pilot_ids))==12
        and set(pilot_ids)<=set(ids) and all(r['kind']==r['level']=='source' for r in roles),
        'all120 metadata scopes, exactly original12 pilot training capabilities')
    c.require(pilot_ids==[r['id'] for r in roles if r['outer']==0 and r['inner_index']==1],
        'original fixed f0 i1 pilot, no result-dependent task selection')
    models=_receipt(R2/'models-complete.json',MODELS_SHA)
    registry=_direct(models,R2/'classification/endpoint-registry.json')
    entries={(e['scope_id'],e['arm']):deepcopy(e) for e in registry['endpoints']
        if e['arm'] in (*ARMS,'S')}
    c.require(len(entries)==480 and all((sid,a) in entries for sid in ids for a in (*ARMS,'S')),
        'same120 scopes, three original kernels and real-post S')
    catalog=deepcopy(old['catalog']);Smeta={};Sentries=[]
    for role in roles:
        sid=role['id'];c.guard()
        c.require(len(role['sources'])==2 and len(role['train_contents'])==18
            and len(role['C_contents'])==12 and len(role['validation_contents'])==6
            and not set(role['train_contents'])&set(role['validation_contents']),
            'whole-content source144/C48/query24 metadata isolation')
        for arm in (*ARMS,'S'):
            e=entries[(sid,arm)]
            c.require(models['files'].get(e['path'])==e['sha256']
                and models['files'].get(e['metadata_path'])==e['metadata_sha256'],
                'sealed original models directly bind parameters and sidecars')
            md=c.auth_json(c.ROOT/canonical(e['metadata_path']),e['metadata_sha256'],
                'NLS1 certified prior source model metadata')
            c.require(md['passed'] and md['accepted'] and md['scope_id']==sid and md['arm']==arm
                and md['sha256']==e['sha256'] and md['risk_fingerprint']==e['risk_fingerprint'],
                'same original role, parameter and risk identity')
            c.require(md['lambda_x']==.0025 and md['t']==4. and md['tau']==0
                and md['bias_regularized'] is False,'unchanged prior hard-CE objective policy')
            a=md['risk_audit'];expected=336 if arm=='S' else 1488
            c.require(a['accepted'] and a['row_count']==expected and a['dimensions']==167
                and a['max_gradient']<=1e-5 and a['objective_replay_error']<1e-10
                and a['gradient_replay_error']<1e-10,'original endpoint numerical acceptance')
            for forbidden in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
                c.require(md[forbidden]==0,'preserved old training permission '+forbidden)
            if arm=='S':Smeta[sid]=md;Sentries.append(e)
            else:
                olde=next(z for z in catalog['endpoints'] if z['scope_id']==sid and z['arm']==arm)
                c.require(olde==e and catalog['model_metadata'][sid+'|'+arm]==md
                    and catalog['materials'][sid]['parent_fingerprints'][arm]==e['risk_fingerprint'],
                    'same actual saved M8 material to old model risk bridge')
    catalog.update(S_endpoints=Sentries,S_model_metadata=Smeta,
        S_reuse_count=120,total_reference_count=480,S_has_no_generated_slot=True)
    cfg=deepcopy(old['cfg']);cfg.pop('source_full_authorization',None)
    cfg.update(execution_stage='nls1-source-pilot',full_round_authorized=False,
        allowed_training_scope_ids=pilot_ids,source_query_allowed=False)
    c.require(cfg['source_tasks']==roles and all(cfg[k] is False for k in
        ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed')),
        'pilot-only training; no query/pre/H/target-U capability')
    return dict(cfg=cfg,catalog=catalog,roles=roles,pilot_roles=deepcopy(old['pilot_roles']),
        pilot_ids=pilot_ids,allowed_ids=pilot_ids,
        origin=dict(frozen_complete=c.descriptor(FROZEN/'complete.json'),frozen_inventory=c.descriptor(FROZEN/'inventory.json'),
            original_pilot=c.descriptor(KSI/'pilot-complete.json'),original_inventory=c.descriptor(KSI/'inventory.json'),
            previous_models=c.descriptor(R2/'models-complete.json'),
            previous_registry=c.descriptor(R2/'classification/endpoint-registry.json'),
            source_scopes=120,pilot_training_scopes=12,three_kernel_references=360,S_references=120,
            numerical_payloads_deserialized=0,old_predictions_decoded=0,old_stops_preserved=True,
            material_global_seal_gap_preserved=True,seconds=time.perf_counter()-started),
        forbidden_counts=dict(H_reads=0,query_pre_reads=0,source_query_post_reads=0,
            target_U_training_numeric_reads=0,new_generation=0))


def configure(value):
    global _STAGE,_READER
    c.require(_STAGE is None,'NLS1 asset capability configured once')
    c.science_authorized()
    c.require(value['cfg']['execution_stage']=='nls1-source-pilot'
        and value['allowed_ids']==value['pilot_ids']==value['cfg']['allowed_training_scope_ids']
        and len(value['allowed_ids'])==12 and value['cfg']['source_query_allowed'] is False
        and value['cfg']['full_round_authorized'] is False,'only fixed12 pilot training authorized')
    _STAGE=value
    import asset_reader
    result=asset_reader.configure(value['cfg']);_READER=asset_reader
    return dict(passed=True,parent_reader=result,allowed_scopes=12,old_metadata_scopes=120,
        source_query_reader=False,old_prediction_decoder=False,new_generation=0)


def _scope(role):
    c.require(_STAGE is not None,'configure authenticated NLS1 metadata before numerical reads')
    c.require(role['id'] in _STAGE['allowed_ids'] and _STAGE['cfg']['scope_registry'][role['id']]==role
        and role['kind']==role['level']=='source','only exact original12 source pilot task objects')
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
