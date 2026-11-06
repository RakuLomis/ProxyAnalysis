"""MFP1-H1 closed outer60 training authority and held metadata registration.

Only explicitly inherited JSON members are decoded.  Parameter/native/H
payloads are never opened or hashed here.  Mixed historical receipt trees are
not recursively traversed.  Held-H descriptors live in a separate capability
map and never enter the training whitelist/fixed map.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import PurePosixPath
import math
import re

try:
    from . import common as c
except ImportError:
    import common as c

VERSION='MFP1-H1-typed-outer60-metadata-authority-v1'
MFP='outputs/material-local-readout-mfp1/run-03/full-r3/'
MUR='outputs/material-utility-reference-mur1/run-01/full/'
MFP_VERIFIED_SHA='99753881f5ee1e8ba6d8e56b37d907cd9053aae1b410f39cd4df51dcef88c352'
MUR_COMPLETE_SHA='dc51eca18fa7242b4d4ca8d71baf3aa1dc464c603e77d6692799afda9e8e60ec'
MFP_SOURCE='f7ade3b5f05eeb6db03b512f457266c3602159262b1942ec8b6d2385636fe617'
ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
KAPPAS=(0,1,10,100)
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
    'github.com::repository_view','wikipedia.org::article_view',
    'youtube.com::search_results_view','youtube.com::video_playback')
META=['visit_token','protocol','content_id','label_id']
POS=['Z167-POS_x%03d'%j for j in range(167)]
MATH_NAMES=('post_context.py','local_basis.py','convex_head.py','risk_adapter.py',
            'bounded_hessian.py','resource_runtime.py')


def canonical(name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name:
        raise PermissionError('MFP1-H1 canonical workspace-relative path required')
    value=PurePosixPath(name)
    if value.is_absolute() or str(value)!=name or any(p in ('','.','..') for p in name.split('/')):
        raise PermissionError('MFP1-H1 path alias/traversal rejected')
    return name


def authorize(cfg,name,operation):
    name=canonical(name);item=cfg['whitelist'].get(name)
    if item is None or operation not in item['operations']:
        raise PermissionError('MFP1-H1 path or operation not granted')
    return item


def authorize_scope(cfg,scope):
    if not isinstance(scope,dict) or scope.get('level')!='outer' or scope.get('kind')!='outer':
        raise PermissionError('MFP1-H1 only exact outer scopes are registered')
    if cfg['scope_registry'].get(scope.get('id'))!=scope:
        raise PermissionError('MFP1-H1 scope differs from closed outer registration')
    return scope


def authorize_training_scope(cfg,scope):
    authorize_scope(cfg,scope)
    if scope['id'] not in cfg.get('allowed_training_scope_ids',[]):
        raise PermissionError('MFP1-H1 this stage does not authorize scope numerical reads')
    return scope


def _training_name(name,sid):
    name=canonical(name)
    c.require('/'+sid+'/' in name,'asset/model belongs to exact outer role')
    c.require(not any(term in name.lower() for term in
        ('/h-pre','/h-post','/h-label','/source-query','/target-u','/kernels/','/kernel/','/predictions/','/scored/')),
        'training authority excludes held/query/target-U/kernel data')
    return name


class Authority:
    def __init__(self):
        self.fixed={};self.whitelist={};self.records=[];self.cache={};self.evaluation_metadata={}

    def register(self,name,digest,operation,purpose,ancestry):
        name=canonical(name)
        c.require(re.fullmatch('[0-9a-f]{64}',str(digest)) is not None,'explicit inherited SHA256')
        c.require(name not in self.fixed or self.fixed[name]==digest,'conflicting authority '+name)
        self.fixed[name]=digest
        item=self.whitelist.setdefault(name,dict(path=name,sha256=digest,operations=[],purposes=[],ancestry=[]))
        if operation not in item['operations']:item['operations'].append(operation)
        if purpose not in item['purposes']:item['purposes'].append(purpose)
        if ancestry not in item['ancestry']:item['ancestry'].append(ancestry)
        self.records.append(dict(path=name,sha256=digest,operation=operation,purpose=purpose,
            ancestry=ancestry,payload_decoded=False))
        return dict(path=name,sha256=digest)

    def json(self,name,digest,purpose,ancestry):
        self.register(name,digest,'metadata',purpose,ancestry)
        c.require(name.endswith('.json'),'P0 decodes JSON metadata only')
        key=(name,digest)
        if key not in self.cache:
            self.cache[key]=c.auth_json(c.ROOT/name,digest,purpose)
            c.event(operation='MFP1_H1_outer_metadata_read',path=name,numerical=False,
                data_scope='outer-training-provenance',H_payload_reads=0,recursive=False)
        return self.cache[key]

    def child(self,parent_name,parent,name,purpose):
        c.require(name in parent.get('files',{}),'selected direct historical receipt member '+name)
        return self.json(name,parent['files'][name],purpose,dict(parent=parent_name,kind='direct-files-member'))

    def held_metadata(self,name,digest,purpose,ancestry):
        """Authentication of a JSON sidecar does not grant any held payload."""
        name=canonical(name);c.require(name.endswith('.json'),'held registration only JSON metadata')
        c.require(name not in self.evaluation_metadata or self.evaluation_metadata[name]==digest,
            'held metadata hash conflict')
        self.evaluation_metadata[name]=digest
        key=(name,digest)
        if key not in self.cache:self.cache[key]=c.auth_json(c.ROOT/name,digest,purpose)
        self.records.append(dict(path=name,sha256=digest,operation='held-metadata-only',
            purpose=purpose,ancestry=ancestry,payload_decoded=False))
        c.event(operation='MFP1_H1_held_metadata_only',path=name,numerical=False,
            data_scope='held-provenance-metadata-only',H_payload_reads=0)
        return self.cache[key]


def validate_registration(scopes):
    byid={s['id']:s for s in scopes}
    c.require(len(byid)==len(scopes)==60,'sixty unique formal outer roles')
    groups={}
    for sid,s in byid.items():
        c.require(s['level']==s['kind']=='outer' and sid==f"main/f{s['outer']}/{s['target']}/{s['group']}/outer",
            'exact original formal outer role spelling')
        c.require(type(s['outer']) is int and s['outer'] in range(5) and s['group'] in ('G0','G1','G2'),
            'five original content folds and three business masks')
        c.require(len(set(s['sources']))==len(s['sources'])==3 and s['target'] not in s['sources'],
            'three real source deployments exclude actual target')
        train,valid=set(s['train_contents']),set(s['validation_contents'])
        cc,uu=set(s['C_contents']),set(s['U_contents'])
        c.require(len(train)==24 and len(valid)==6 and train.isdisjoint(valid) and
            len(cc)==16 and len(uu)==8 and cc.isdisjoint(uu) and cc|uu==train,
            'outer24/6 global content and C16/U8 training partition')
        c.require(len(set(s['missing']))==len(s['missing'])==2 and set(s['missing'])<=set(range(6)),
            'unchanged complete-six-class two-business missing mask')
        groups.setdefault(str(s['outer'])+'/'+s['target'],[]).append(sid)
    c.require(len(groups)==20 and all(len(ids)==3 and {byid[sid]['group'] for sid in ids}=={'G0','G1','G2'}
        for ids in groups.values()),'twenty fold/actual-target groups share three masks')
    return byid,groups


def _bridge(value,scope):
    audit,rows=value['audit'],value['rows'];sid=scope['id']
    c.require(audit.get('passed') is True and audit['scope_id']==sid and audit['level']=='outer'
        and audit['source_parents']==288 and audit['views_per_parent']==8,
        'accepted outer288-parent metadata bridge')
    c.require(len(rows)==288 and len({r['pre_visit_token'] for r in rows})==288
        and {r['post_row_index'] for r in rows}==set(range(288)), 'outer full-six source-X parent bijection')
    for row in rows:
        c.require(row['scope_id']==sid and row['source_deployment'] in scope['sources']
            and row['content_id'] in scope['train_contents'] and row['class_id'] in range(6)
            and row['repetition'] in (1,2,3,4)
            and len(row['p_view_rows'])==len(row['g_view_rows'])==8,
            'registered outer source/content/repetition/native lineage')
    c.require(set(r['class_id'] for r in rows)==set(range(6))
        and all(n==16 for n in Counter((r['class_id'],r['source_deployment']) for r in rows).values()),
        'six classes by three source deployments each sixteen parents')
    for kind in ('p','g'):
        c.require(sorted(j for row in rows for j in row[kind+'_view_rows'])==list(range(2304)),
            'complete original '+kind+' M8 row permutation')


def _register_training(a,desc,sid,purpose,expected_rows=None):
    desc=deepcopy(desc)
    for pk,hk,op in (('path','sha256','training'),('metadata_path','metadata_sha256','metadata'),
                     ('complete','complete_sha256','metadata')):
        if pk in desc:
            _training_name(desc[pk],sid)
            a.register(desc[pk],desc[hk],op,purpose,dict(scope_id=sid,descriptor=purpose,field=pk))
    if 'complete' in desc:
        parent=a.json(desc['complete'],desc['complete_sha256'],purpose+' completed producer',dict(scope_id=sid))
        c.require(parent.get('passed') is True and parent['files'].get(desc['path'])==desc['sha256'],
            'registered tensor is direct accepted producer member')
    if 'metadata_path' in desc:
        md=a.json(desc['metadata_path'],desc['metadata_sha256'],purpose+' sidecar',dict(scope_id=sid))
        c.require(md.get('sha256')==desc['sha256'],'training sidecar binds expected payload SHA')
        if expected_rows is not None:c.require(desc['expected_rows']==expected_rows,'fixed training row count')
    return desc


def build():
    c.require(c._clock is not None,'initialize independent P0-P2 activity clock before inventory')
    a=Authority()
    # Read only selected JSON ancestors. Never recursively verify this mixed
    # historical root, which also names past H prediction/scoring descendants.
    verified=a.json(MFP+'verified-complete.json',MFP_VERIFIED_SHA,'completed source-only MFP1 root','H1 pinned source completion')
    c.require(verified.get('passed') is True and verified.get('source_only') is True
        and verified.get('actual_H_allowed') is False,'accepted source-only result root')
    final=a.child(MFP+'verified-complete.json',verified,MFP+'complete.json','source scientific completion metadata')
    c.require(final.get('logical_endpoints')==4800 and final.get('logical_predictions')==115200
        and final.get('source_only') is True,'completed fixed MFP source experiment')
    selection_name=MFP+'policy/selection.json'
    selection=a.child(MFP+'complete.json',final,selection_name,'eighty frozen local regularization selections')
    c.require(selection.get('passed') is True and selection.get('policy_groups')==20
        and len(selection.get('audits',[]))==80 and selection.get('seed_selection') is False
        and selection.get('independent_success_evidence') is False,'fixed development selection contract')
    local_choices={key:{arm:int(value[arm]) for arm in ARMS} for key,value in selection['choices'].items()}
    c.require(len(local_choices)==20 and all(v[arm] in KAPPAS for v in local_choices.values() for arm in ARMS),
        'twenty four-risk OFF/1/10/100 choices')
    audits={(v['policy_group'],v['arm']):v for v in selection['audits']}
    c.require(len(audits)==80,'unique group/risk selection audits')
    for key,values in local_choices.items():
        for arm,kappa in values.items():
            audit=audits[key,arm];scores=audit['candidate_scores']
            minimum=min(float(v) for v in scores.values())
            chosen=next(k for k in (0,100,10,1) if float(scores[str(k)])-minimum<=1e-12)
            c.require(chosen==kappa==audit['selected_kappa'] and audit['tie_preference']==[0,100,10,1]
                and audit['tie_tolerance']==1e-12 and audit['independent_success_evidence'] is False,
                'frozen full-six CE choice and deterministic tie rule')
    source_contract=a.child(MFP+'complete.json',final,MFP+'contract.json','source training/selection scope authority')
    source_inventory=a.child(MFP+'complete.json',final,MFP+'inventory.json','source provenance projection only')
    source_models_name=final['models_complete_path']
    source_models=a.child(MFP+'complete.json',final,source_models_name,'accepted source model metadata cost parent')
    source_local=deepcopy(source_models['local_registry'])
    c.require(source_models.get('passed') is True and source_models['local_endpoints']==4320
        and source_models['files'].get(source_local['path'])==source_local['sha256'],
        'source-only4320 local model registry direct cost-metadata authority')
    a.register(source_local['path'],source_local['sha256'],'metadata','old source optimizer timing metadata only',
        dict(parent=source_models_name,field='local_registry'))
    source_model_registry=dict(source_local,models_complete_path=source_models_name,
        models_complete_sha256=a.fixed[source_models_name],purpose='sealed source fit times only',
        old_query_scores_allowed=False,parameters_decoded=False)
    c.require(source_contract['source_sha256']==MFP_SOURCE,'exact accepted MFP executed mathematical version')
    execution_name=MFP+'source-snapshots/'+MFP_SOURCE+'/execution.json'
    execution=a.child(MFP+'complete.json',final,execution_name,'frozen accepted mathematical source manifest')
    c.require(execution['source_sha256']==MFP_SOURCE,'one original accepted mathematical source identity')
    code_dir=str(PurePosixPath(execution_name).parent);math_code={}
    for filename in MATH_NAMES:
        desc=dict(path=code_dir+'/'+filename,sha256=execution['files'][filename])
        a.register(desc['path'],desc['sha256'],'code','unchanged accepted '+filename,dict(parent=execution_name,field='files/'+filename))
        math_code[filename]=desc
    mur=a.json(MUR+'complete.json',MUR_COMPLETE_SHA,'completed MUR root','H1 pinned old complete')
    c.require(mur.get('passed') is True and mur.get('status')=='complete','accepted historical MUR producer')
    contract=a.child(MUR+'complete.json',mur,MUR+'contract.json','MUR formal scope authority')
    science=a.child(MUR+'complete.json',mur,MUR+'science-complete.json','MUR model and policy producer index')
    invname=MUR+'inventory.json'
    inherited=a.json(invname,contract['inventory_sha256'],'old closed training inventory',dict(parent=MUR+'contract.json',field='inventory_sha256'))
    c.require(tuple(inherited['labels'])==LABELS,'fixed six business label order')
    scopes=deepcopy([s for s in contract['scopes'] if s['level']=='outer'])
    c.require(scopes==[s for s in inherited['scopes'] if s['level']=='outer'],'formal roles agree in contract/inventory')
    registry,groups=validate_registration(scopes)
    c.require(set(groups)==set(local_choices),'frozen source choices map exactly to formal target groups')
    policy_seal_name=MUR+'policy/complete.json'
    policy_seal=a.child(MUR+'science-complete.json',science,policy_seal_name,'accepted MUR direction producer')
    policy_name=MUR+'policy/selection.json'
    policy=a.child(policy_seal_name,policy_seal,policy_name,'frozen P/G direction choices only')
    c.require(policy.get('passed') is True and policy.get('H_reads')==0,'P/G directions selected without H')
    choices={key:{kind:int(value[kind]) for kind in ('P','G')} for key,value in policy['choices'].items()}
    c.require(set(choices)==set(groups) and all(v[k] in (-1,0,1) for v in choices.values() for k in ('P','G')),
        'same20 frozen P/G policies')
    outer_seal_name=MUR+'outer/models-complete.json'
    outer_seal=a.child(MUR+'science-complete.json',science,outer_seal_name,'old outer model branch only')
    er=outer_seal['endpoint_registry'];c.require(outer_seal['files'].get(er['path'])==er['sha256'], 'direct outer endpoint registry')
    old_models=a.json(er['path'],er['sha256'],'existing outer OFF candidates metadata',dict(parent=outer_seal_name,field='endpoint_registry'))
    endpoints={(e['scope_id'],e['arm']):e for e in old_models['endpoints']}
    c.require(len(endpoints)==540 and set(sid for sid,arm in endpoints)==set(registry),'540 old endpoints across formal60')
    # Policy mathematics are already authenticated by the accepted source run;
    # they support both source and outer via the unchanged scope_spec helper.
    policy_code=deepcopy(source_inventory['policy_code'])
    c.require(set(policy_code)=={'weight_policy.py','source_parent_bridge.py'},'two original pure policy mathematical modules')
    for name,d in policy_code.items():
        c.require(source_inventory['fixed'][d['path']]==d['sha256'],'source-certified original policy code authority')
        a.register(d['path'],d['sha256'],'code','original full-six outer-capable policy '+name,dict(parent=MFP+'inventory.json',field='policy_code/'+name))
    historical=deepcopy(inherited['historical_execution'])
    historical_execution=a.json(historical['path'],historical['sha256'],'RFD pure training helper source index',dict(parent=invname,field='historical_execution'))
    assets=deepcopy(inherited['historical_assets_code'])
    c.require(assets['path']==str(PurePosixPath(historical['path']).parent)+'/assets.py'
        and assets['sha256']==historical_execution['files']['assets.py'],'exact original pure training helper source')
    a.register(assets['path'],assets['sha256'],'code','RFD pure training mathematics',dict(parent=historical['path'],field='files/assets.py'))
    entries={};refs={};candidates={};bridges={};weights={};scope_receipts={}
    for index,scope in enumerate(scopes):
        c.guard();sid=scope['id'];raw=inherited['entries'][sid]
        c.require(raw['level']=='outer','outer-only training entry')
        entry={}
        entry['core']=_register_training(a,raw['core'],sid,'legal outer core')
        entry['strong_bundle']=_register_training(a,raw['core']['strong_bundle'],sid,'outer strong S training bundle')
        entry['core']['strong_bundle']=deepcopy(entry['strong_bundle'])
        for key in ('P_N','G_N','source_post_identity','source_pre_identity','C_identity'):
            count=2304 if key in ('P_N','G_N') else 64 if key=='C_identity' else 288
            entry[key]=_register_training(a,raw[key],sid,key,count)
            d=entry[key]
            if key in ('P_N','G_N'):
                md=a.cache[d['metadata_path'],d['metadata_sha256']]
                c.require(d['columns']==META+['view']+POS and ('passed' not in md or md['passed'] is True)
                    and md['task_id']==sid and md['method']==('CC-P-V' if key=='P_N' else 'CC-G-V')
                    and md['M']==8 and md['rows']==2304 and md['purpose']=='classification-train'
                    and md['seed']==20261019,'original native M8 producer identity/seed/purpose')
                if 'passed' not in md:
                    entry[key]['legacy_status_provenance']='old-sidecar-has-no-passed-field;bound-by-completed-MUR-contract/inventory/RFD-training-authority'
            else:c.require(d['columns']==META,'identity-only source/C metadata projection')
        for key in ('level','native_t','legacy_parent_t'):
            if key in raw:entry[key]=deepcopy(raw[key])
        entries[sid]=entry
        scope_name=MUR+'scopes/'+sid+'/complete.json'
        parent=a.child(outer_seal_name,outer_seal,scope_name,'old accepted outer scope model branch')
        c.require(parent.get('passed') is True and parent['scope_id']==sid and parent['level']=='outer'
            and parent['logical_models']==9 and parent['H_reads']==parent['query_reads']==0,
            'old outer models sealed before held evaluation')
        scope_receipts[sid]=dict(path=scope_name,sha256=a.fixed[scope_name])
        bname=MUR+'scopes/'+sid+'/parent-bridge.json'
        bridge=a.child(scope_name,parent,bname,'outer288 full-six source-parent bridge')
        _bridge(bridge,scope);bridges[sid]=dict(path=bname,sha256=a.fixed[bname],source_scope_complete=scope_receipts[sid])
        wname=MUR+'scopes/'+sid+'/weight-policies.json'
        a.child(scope_name,parent,wname,'outer original parent-weight policy diagnostics')
        weights[sid]=dict(path=wname,sha256=a.fixed[wname])
        selected_name=MUR+'scopes/'+sid+'/selected-policy.json'
        selected=a.child(scope_name,parent,selected_name,'same formal role selected directions')
        groupkey=str(scope['outer'])+'/'+scope['target']
        c.require(selected['group_key']==groupkey and all(selected['directions'][k]==choices[groupkey][k] for k in ('P','G')),
            'per-role outer parent policy matches frozen20-group selection')
        r={}
        for arm in ('S4','P00','P10','G00'):
            e=deepcopy(endpoints[sid,arm]);mdname=e['metadata_path']
            c.require(e.get('accepted') is True and e['level']=='outer' and e['tau']==0.
                and e['training_rows']==(640 if arm=='S4' else 2944), 'existing same-risk tau0 OFF candidate')
            risk=e['risk_audit']
            c.require(risk.get('accepted') is True and risk['dimensions']==167
                and risk.get('lambda_x')==.0025 and risk.get('bias_regularized') is False
                and math.isfinite(float(risk['max_gradient'])) and float(risk['max_gradient'])<=1e-5
                and float(risk['objective_replay_error'])<1e-10 and float(risk['gradient_replay_error'])<1e-10,
                'existing original-coordinate numerical OFF qualification')
            c.require(parent['files'].get(e['path'])==e['sha256'] and parent['files'].get(mdname)==e['metadata_sha256'],
                'model bytes and sidecar bound by old outer scope')
            _training_name(e['path'],sid);_training_name(mdname,sid)
            a.register(e['path'],e['sha256'],'parameter','accepted outer '+arm,dict(parent=scope_name,kind='direct-files-member'))
            md=a.json(mdname,e['metadata_sha256'],'outer '+arm+' parameter sidecar',dict(parent=scope_name,kind='direct-files-member'))
            c.require(md['scope_id']==sid and md['arm']==arm and md['tau']==0.
                and md['sha256']==e['sha256'] and md['risk_fingerprint']==e['risk_fingerprint']
                and md['optimizer'].get('accepted') is True,'existing outer OFF original objective and acceptance')
            cname=MUR+'scopes/'+sid+'/models/'+arm+'.complete.json'
            done=a.child(scope_name,parent,cname,'accepted outer '+arm+' endpoint receipt')
            c.require(done.get('passed') is True and done['risk_fingerprint']==e['risk_fingerprint']
                and done['files'].get(e['path'])==e['sha256']
                and done['files'].get(mdname)==e['metadata_sha256'], 'direct existing OFF endpoint bindings')
            e.update(complete_path=cname,parent_complete=scope_name,parent_complete_sha256=a.fixed[scope_name],
                accepted=True,mathematical_replay_still_required=True)
            r[arm]=e
        refs[sid]={key:r[key] for key in ('S4','P00','G00')}
        candidates[sid]=dict(S=r['S4'],P0=r['P00'],PW=r['P10'],
            GW=r['G00'] if choices[groupkey]['G']==0 else None)
        if (index+1)%12==0:c.progress('H1-outer-provenance-metadata',completed=index+1,total=60,tensor_reads=0,H_reads=0)
    # Register future H capability separately, through original producer JSON;
    # not one byte of the H parquet files is read or hashed by this inventory.
    rfd=deepcopy(inherited['inherited_training_contract'])
    rfd_contract=a.json(rfd['path'],rfd['sha256'],'RFD original held metadata parent',dict(parent=invname,field='inherited_training_contract'))
    evaluation_entries={};evaluation_fixed={}
    resources={}
    for scope in scopes:
        sid=scope['id'];evaluation_entries[sid]={}
        for kind in ('post','label'):
            desc=deepcopy(inherited['evaluation_entries'][sid][kind]);original=rfd_contract['evaluation_entries'][sid][kind]
            c.require(desc['level']=='outer' and desc['kind']=='H-'+kind and desc['expected_rows']==24,
                'typed formal24-row held descriptor')
            for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                canonical(desc[pk]);c.require(original[pk]==desc[pk] and original[hk]==desc[hk]
                    and rfd_contract['evaluation_fixed'][desc[pk]]==desc[hk], 'closed inherited held descriptor digest')
                evaluation_fixed[desc[pk]]=desc[hk]
            resource=desc['parent_resource']
            if resource not in resources:
                resources[resource]=a.held_metadata(resource,desc['parent_resource_sha256'],'original H producer index metadata',
                    dict(parent=rfd['path'],field='evaluation_entries/'+sid+'/'+kind+'/parent_resource'))
            producer=resources[resource]['query_entries'][sid]['H-'+kind]
            c.require(all(producer[pk]==desc[pk] and producer[hk]==desc[hk] for pk,hk in
                (('path','sha256'),('metadata_path','metadata_sha256'))),'original H producer directly binds projected package')
            md=a.held_metadata(desc['metadata_path'],desc['metadata_sha256'],'future H package sidecar metadata',
                dict(parent=resource,field='query_entries/'+sid+'/H-'+kind))
            cols=[desc['source_id']]+(POS if kind=='post' else ['content_id','label_id'])
            c.require(desc['columns']==cols and md['role_id']==sid and md['kind']=='H-'+kind
                and md['rows']==24 and md['sha256']==desc['sha256'] and set(cols)<=set(md['columns'])
                and set(cols)<=set(producer['columns']), 'narrow future H schema matches producer metadata')
            if kind=='post':c.require(not {'label','label_id','truth','true_class','y','is_U','content_id'}&set(md['columns']),
                'held post physically excludes label metadata')
            evaluation_entries[sid][kind]=desc
    pilot=[s['id'] for s in scopes if s['outer']==0 and s['group']=='G0']
    c.require(len(pilot)==4,'fixed four f0/G0 outer engineering roles')
    cfg=dict(experiment='MFP1-H1',version=VERSION,workspace_root=str(c.ROOT),
        scopes=scopes,roles=deepcopy(scopes),outer_tasks=deepcopy(scopes),scope_registry=registry,
        all_scope_ids=list(registry),pilot_ids=pilot,pilot_role_ids=pilot,allowed_training_scope_ids=pilot,
        policy_groups=groups,labels=list(LABELS),entries=entries,model_refs=refs,model_candidates=candidates,
        bridge_descriptors=bridges,bridge_refs=deepcopy(bridges),weight_policy_descriptors=weights,
        policy_choices=choices,local_choices=local_choices,policy_code=policy_code,math_code=math_code,
        policy_selection=dict(path=policy_name,sha256=a.fixed[policy_name]),
        local_selection=dict(path=selection_name,sha256=a.fixed[selection_name]),
        historical_assets_code=assets,historical_execution=historical,mur_scope_receipts=scope_receipts,
        source_model_registry=source_model_registry,
        fixed=a.fixed,whitelist=a.whitelist,authority_inventory=a.records,
        evaluation_entries=evaluation_entries,evaluation_fixed=evaluation_fixed,
        evaluation_metadata_authority=a.evaluation_metadata,
        inherited_training_contract=dict(path=MUR+'contract.json',sha256=a.fixed[MUR+'contract.json']),
        old_complete=dict(path=MUR+'complete.json',sha256=MUR_COMPLETE_SHA),
        MFP_source_verified=dict(path=MFP+'verified-complete.json',sha256=MFP_VERIFIED_SHA),
        M=8,t=4.,lambda_x=.0025,tau=0.,bias_regularized=False,expected_scopes=60,
        expected_OFF_logical_endpoints=240,expected_LOCAL_logical_endpoints=720,
        expected_metric_seed_endpoints=1440,expected_predictions=34560,
        expected_existing_OFF_references=189,expected_new_GW_OFF_fits=51,
        expected_nonOFF_LOCAL_fits=441,expected_new_fit_max=492,
        expected_basis_max=180,expected_nonOFF_needed_basis=153,
        authorized_stages=['P0','P1','P2'],full_authorized=False,full_experiment_authorized=False,
        actual_H_allowed=False,H_label_allowed=False,actual_H_pre_allowed=False,
        source_query_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
        new_generation=False,new_kernel_loads=False,new_teacher_fits=False,new_policy_selection=False,
        historical_predictions_allowed=False,historical_scores_allowed=False,old_results_and_stops_preserved=True)
    cfg['metadata_audit']=metadata_audit(cfg)
    c.event(operation='H1_outer_inventory_complete',outer_scopes=60,pilot_scopes=4,
        existing_OFF_references=189,new_GW_OFF_required=51,LOCAL_nonOFF=441,H_payload_reads=0,
        model_tensor_reads=0,new_training=0,numerical=False)
    return cfg


def metadata_audit(cfg):
    c.require(len(cfg['scopes'])==len(cfg['entries'])==len(cfg['model_refs'])==len(cfg['model_candidates'])==60,
        'all sixty outer metadata registrations close')
    missing=0;existing=0
    for scope in cfg['scopes']:
        sid=scope['id'];authorize_scope(cfg,scope)
        c.require(set(cfg['model_refs'][sid])=={'S4','P00','G00'} and set(cfg['model_candidates'][sid])==set(ARMS),
            'four OFF risks and original teacher/uniform references')
        for arm,d in cfg['model_candidates'][sid].items():
            if d is None:c.require(arm=='GW','only selected nonzero Group OFF is missing');missing+=1
            else:existing+=1;authorize(cfg,d['path'],'parameter')
    nonoff={arm:9*sum(v[arm]!=0 for v in cfg['local_choices'].values()) for arm in ARMS}
    basis=9*sum(any(v[arm]!=0 for arm in ARMS) for v in cfg['local_choices'].values())
    c.require(existing==189 and missing==51 and sum(nonoff.values())==441 and basis==153,
        'metadata-only189existing/51missingOFF/441LOCAL/153neededbasis')
    payloads={d['path'] for kinds in cfg['evaluation_entries'].values() for d in kinds.values()}
    c.require(len(cfg['evaluation_entries'])==60 and all(p not in cfg['fixed'] and p not in cfg['whitelist'] for p in payloads),
        'held payloads never granted in training capabilities')
    return dict(passed=True,outer_scopes=60,pilot_scopes=4,existing_OFF=existing,new_GW_OFF_required=missing,
        nonOFF_LOCAL_by_arm=nonoff,nonOFF_LOCAL_total=sum(nonoff.values()),basis_needed=basis,
        future_H_packages=120,H_payloads_not_training_fixed=True,source_models_reused_as_outer=False,
        training_payload_reads=0,model_parameter_reads=0,H_payload_reads=0,new_training=0,
        full_authorized=False)


def synthetic_permissions(cfg=None):
    """Pure scope/capability negative canaries, no files or numerical work."""
    if cfg is None:
        scope=dict(id='main/f0/ss/G0/outer',level='outer',kind='outer')
        cfg=dict(scope_registry={scope['id']:scope},allowed_training_scope_ids=[scope['id']],whitelist={})
    else:scope=cfg['scope_registry'][cfg['pilot_ids'][0]]
    authorize_scope(cfg,scope);authorize_training_scope(cfg,scope)
    rejected=[]
    for name,fn in [
        ('source-scope',lambda:authorize_scope(cfg,dict(scope,level='source',kind='source'))),
        ('unknown-scope',lambda:authorize_scope(cfg,dict(scope,id='main/f9/unknown/G0/outer'))),
        ('held-as-training',lambda:authorize(cfg,'outputs/forbidden/H-post.parquet','training')),
        ('traversal',lambda:canonical('../unsafe.json'))]:
        try:fn()
        except (PermissionError,RuntimeError):rejected.append(name)
        else:raise AssertionError('metadata permission canary unexpectedly accepted: '+name)
    return dict(passed=True,rejected=rejected,file_opens=0,tensor_decodes=0,new_training=0,H_reads=0)
