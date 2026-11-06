"""Metadata-only KTA1 capabilities projected from sealed historical indexes.

No payload hash is invented from a live numerical file. Older CMA1 access-log
gaps remain recorded; its pre-existing frozen asset index supplies package SHA.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import PurePosixPath
import re
try:
    from . import common as c
    from . import scopes
except ImportError:
    import common as c
    import scopes

MFP='outputs/material-local-readout-mfp1/run-03/'
MFP_SEAL='678f648edcf1055d2eda91750886fe8de4e456b0c20fdd0450bea300673e81f5'
CMA='outputs/c-mean-task-alignment-20261020/run-01/manifests/'
CMA_CONTRACT='8449940ca00a8ec2f5a167885233d9e9dc230c358321ad4c04e704e4fb031a58'
CC='outputs/context-conditional-channel-20261019/run-01/'
CC_SOURCE_SEAL='89c1093fe4f864b4329ee513b500def73e80914e149c091a4edcaa5453abc878'
PACKAGES=('source-pre','source-post','C-post','C-paired','C-group-pre','C-group-post','source-pre-flow')
MATH=('feasible_connection.py','context.py','center.py','residual_pool.py','sampler.py',
      'representation.py','gpu_representation.py','probability_scores.py','learning.py')


def canonical(name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name:
        raise PermissionError('KTA1 canonical workspace-relative path required')
    p=PurePosixPath(name)
    if p.is_absolute() or str(p)!=name or any(v in ('','.','..') for v in name.split('/')):
        raise PermissionError('KTA1 path alias/traversal rejected')
    return name


def authorize(cfg,name,operation):
    canonical(name);d=cfg['whitelist'].get(name)
    if d is None or operation not in d['operations']:
        raise PermissionError('KTA1 path/operation is not an inherited registered capability')
    return d


def authorize_scope(cfg,scope):
    return scopes.authorize(cfg,scope)


class Authority:
    def __init__(self):self.fixed={};self.whitelist={};self.records=[]
    def register(self,name,digest,operation,purpose,parent):
        canonical(name);c.require(re.fullmatch('[0-9a-f]{64}',str(digest)) is not None,'inherited explicit SHA')
        c.require(name not in self.fixed or self.fixed[name]==digest,'consistent inherited authority')
        self.fixed[name]=digest;v=self.whitelist.setdefault(name,dict(path=name,sha256=digest,operations=[],ancestry=[]))
        if operation not in v['operations']:v['operations'].append(operation)
        if parent not in v['ancestry']:v['ancestry'].append(parent)
        self.records.append(dict(path=name,sha256=digest,operation=operation,purpose=purpose,parent=parent,payload_decoded=False))
    def json(self,name,digest,purpose,parent):
        c.require(name.endswith('.json'),'metadata-only inventory accepts JSON')
        self.register(name,digest,'metadata',purpose,parent)
        return c.auth_json(c.ROOT/name,digest,purpose)
    def child(self,parent_name,parent,name,purpose):
        c.require(name in parent.get('files',{}),'direct historical seal membership '+name)
        return self.json(name,parent['files'][name],purpose,dict(parent=parent_name,field='files'))


def build():
    a=Authority()
    mfproot=MFP+'P0-P2-complete.json'
    complete=a.json(mfproot,MFP_SEAL,'sealed MFP1 source-only metadata provenance','pinned accepted historical pilot seal')
    c.require(complete.get('passed') is True,'accepted MFP1 source producer')
    inherited=a.child(mfproot,complete,MFP+'inventory.json','closed all120 source inventory')
    c.require(inherited['metadata_audit']['passed'] and len(inherited['source_tasks'])==120,
              'source inventory independently accepted before numerical reads')
    cmacontract=a.json(CMA+'contract.json',CMA_CONTRACT,'historical frozen source package-index authority',
                       'pinned pre-existing CMA1 authorized contract, not a new whitelist')
    assetname=CMA+'frozen-asset-index.json'
    assets=a.json(assetname,cmacontract['asset_index_sha256'],'existing exact package/code index',
                  dict(parent=CMA+'contract.json',field='asset_index_sha256'))
    oldfiles=assets['files'];ccname=CC+'manifests/contract.json'
    cccontract=a.json(ccname,cmacontract['old_CC1_contract_sha256'],'original CC1 labels/scopes/math manifest',
                     dict(parent=CMA+'contract.json',field='old_CC1_contract_sha256'))
    ccsealname=CC+'source-models-complete.json'
    ccseal=a.json(ccsealname,CC_SOURCE_SEAL,'accepted source-only original kernel seal',
                  'pinned completed CC1 source model manifest')
    c.require(ccseal['passed'] and ccseal['rules_contract_sha256']==a.fixed[ccname],
              'CC1 source kernels belong to the same frozen rules')
    tasks=deepcopy(inherited['source_tasks']);registry={s['id']:s for s in tasks}
    original={s['id']:s for s in cccontract['source_tasks']}
    c.require(len(registry)==120 and set(registry)==set(original),'same120 original META tasks')
    for s in tasks:
        c.require(s['level']==s['kind']=='source' and len(s['train_contents'])==18 and len(s['C_contents'])==12
                  and len(s['U_contents'])==6 and len(s['validation_contents'])==6
                  and not set(s['train_contents'])&set(s['validation_contents']),'closed source content scopes')
        for key in ('target','sources','C_contents','U_contents','train_contents','validation_contents','missing'):
            c.require(s[key]==original[s['id']][key],'source registration agrees across historical producers '+key)
    entries={};packages={};model_refs={};kernel_assets={}
    for s in tasks:
        c.guard();sid=s['id'];entries[sid]=deepcopy(inherited['entries'][sid]);packages[sid]={};model_refs[sid]={};kernel_assets[sid]={}
        for name,d in entries[sid].items():
            if not isinstance(d,dict) or 'path' not in d:continue
            for pk,hk,op in (('path','sha256','training'),('metadata_path','metadata_sha256','metadata'),('complete','complete_sha256','metadata')):
                if pk in d:
                    c.require(inherited['fixed'].get(d[pk])==d[hk] and '/'+sid+'/' in d[pk],
                              'previous source inventory directly authorizes training descendant')
                    a.register(d[pk],d[hk],op,'original permitted source training '+name,dict(parent=MFP+'inventory.json',field='entries/'+sid+'/'+name))
        for package in PACKAGES:
            path=CC+'packages/'+sid+'/'+package+'.parquet';side=path[:-8]+'.package.json'
            c.require(path in oldfiles and side in oldfiles,'package and metadata already in old frozen asset index')
            md=a.json(side,oldfiles[side],'registered narrow source/C package metadata',dict(parent=assetname,field='files'))
            c.require(md['role_id']==sid and md['kind']==package and md['sha256']==oldfiles[path],
                      'original package producer identity/digest')
            a.register(path,oldfiles[path],'training','only exact source/C scoped projections',dict(parent=assetname,field='files'))
            packages[sid][package]=dict(path=path,sha256=oldfiles[path],metadata_path=side,
                metadata_sha256=oldfiles[side],kind=package,role_id=sid,columns=deepcopy(md['columns']),expected_rows=md['rows'])
        for risk,oldname in (('S','S4'),('K00-P','P00'),('K00-G','G00')):
            d=deepcopy(inherited['model_refs'][sid][oldname]);parent=a.json(d['parent_complete'],d['parent_complete_sha256'],
                'accepted exact-risk source reference parent',dict(parent=MFP+'inventory.json',field='model_refs/'+sid+'/'+oldname))
            c.require(parent['passed'] and parent['scope_id']==sid and d['risk_audit']['accepted']
                and d['risk_audit']['t']==4. and d['risk_audit']['lambda_x']==.0025,'same fixedt4 original source reference')
            for pk,hk,op in (('path','sha256','parameter'),('metadata_path','metadata_sha256','metadata')):
                c.require(parent['files'].get(d[pk])==d[hk],'reference parameter directly sealed')
                a.register(d[pk],d[hk],op,'frozen original '+risk,dict(parent=d['parent_complete'],field='files'))
            model_refs[sid][risk]=d
        model_refs[sid]['RawPre-small']=None
        for kind in ('P','G'):
            path=CC+'kernels/'+sid+'/'+kind+'/complete.json';md=a.child(ccsealname,ccseal,path,'exact full-C old kernel metadata')
            pool=CC+'kernels/'+sid+'/'+kind+'/pool.pt';c.require(pool in md['files'] and md['task_id']==sid and md['kind']==kind,'scoped kernel producer')
            a.register(pool,md['files'][pool],'kernel','same full-C kernel only',dict(parent=path,field='files'))
            kernel_assets[sid][kind]=dict(path=pool,sha256=md['files'][pool],complete_path=path,
                complete_sha256=a.fixed[path],input_sha256=md['input_sha256'],train_tokens=deepcopy(md['scope']['contents']))
    code={}
    for name in MATH:
        path='eval/context_conditional_channel/'+name
        c.require(path in oldfiles and cccontract['source_sha256'].get(path)==oldfiles[path],
                  'CC1 mathematics consistent with historical frozen asset index')
        a.register(path,oldfiles[path],'code','private AST mathematics only',dict(parent=assetname,field='files'))
        code[name]=dict(path=path,sha256=oldfiles[path])
    assets_code=deepcopy(inherited['historical_assets_code'])
    a.register(assets_code['path'],assets_code['sha256'],'code','pure certified source training assets',
               dict(parent=MFP+'inventory.json',field='historical_assets_code'))
    content_labels={};bridges={}
    for s in tasks:
        d=deepcopy(inherited['bridge_descriptors'][s['id']]);bridges[s['id']]=d
        a.register(d['path'],d['sha256'],'metadata','full-six source identity bridge only',
                   dict(parent=MFP+'inventory.json',field='bridge_descriptors/'+s['id']))
        if len(content_labels)<30:
            value=a.json(d['path'],d['sha256'],'content label metadata from accepted source bridge',
                         dict(parent=MFP+'inventory.json',field='bridge_descriptors/'+s['id']))
            c.require(value['audit']['passed'] and value['audit']['scope_id']==s['id'],'source bridge metadata scope')
            for row in value['rows']:
                key=str(row['content_id']);label=int(row['class_id'])
                c.require(key not in content_labels or content_labels[key]==label,'global content label consistency')
                content_labels[key]=label
    c.require(len(content_labels)==30 and all(sum(y==k for y in content_labels.values())==5 for k in range(6)),
              '30 fixed global content labels, five per business')
    cfg=dict(experiment='KTA1',version='KTA1-source-only-capabilities-v1',scopes=tasks,source_tasks=tasks,
        scope_registry=registry,labels=deepcopy(inherited['labels']),policy_groups=deepcopy(inherited['policy_groups']),
        entries=entries,packages=packages,model_refs=model_refs,kernel_assets=kernel_assets,
        legacy_code=code,historical_assets_code=assets_code,bridge_descriptors=bridges,
        content_labels=content_labels,fixed=a.fixed,whitelist=a.whitelist,authority_inventory=a.records,
        M=8,M_score=64,t=4.,lambda_x=.0025,source_query_allowed=False,source_query_pre_allowed=False,
        actual_H_allowed=False,actual_H_pre_allowed=False,target_U_training_numeric_allowed=False,
        full_round_authorized=False,new_MUR_policy=False,historical_CMA1_access_audit_complete=False,
        raw_reference_compatible_endpoints=0,raw_reference_new_fit_required=True,
        compatibility_note='historical Raw fixedt4 source reference unavailable; do not invent cache; count new fixed comparator separately')
    cfg.update(scopes.build(cfg));cfg['allowed_training_scope_ids']=deepcopy(cfg['pilot_ids']);cfg['metadata_audit']=validate(cfg)
    return cfg


def validate(cfg):
    c.require(len(cfg['source_tasks'])==len(cfg['scope_registry'])==len(cfg['packages'])==len(cfg['entries'])==120,
              'closed120 source inventory')
    c.require(len(cfg['pilot_ids'])==12 and cfg['calibration_heads']==960 and cfg['probe_definitions']==1440,
              'fixed12 pilot,960 calibration folds,1440 strict probe definitions')
    full=cfg.get('execution_stage')=='source-full'
    if full:
        d=cfg['source_full_authorization'];a=c.auth_json(c.ROOT/d['path'],d['sha256'],'explicit source-full authority')
        c.require(a['passed'] and a['stage']=='source-full' and a['source_tasks']==120
            and a['full_round_authorized'] is True and cfg['full_round_authorized'] is True,
            'signed source-full stage capability')
        c.require(cfg['allowed_training_scope_ids']==[r['id'] for r in cfg['source_tasks']],
            'exactly all120 registered source scopes, no H')
    else:c.require(cfg.get('allowed_training_scope_ids')==cfg['pilot_ids'],'current authorization is exactly twelve pilot scopes')
    for s in cfg['source_tasks']:
        authorize_scope(cfg,s);c.require(set(cfg['packages'][s['id']])==set(PACKAGES),'all narrow training packages')
    forbidden=('source_query_allowed','source_query_pre_allowed','actual_H_allowed','actual_H_pre_allowed','target_U_training_numeric_allowed')
    c.require(not any(cfg[k] for k in forbidden) and (full or cfg['full_round_authorized'] is False),'forbidden training capabilities absent')
    return dict(passed=True,metadata_only=True,source_tasks=120,pilot_tasks=12,calibration_heads=960,
        strict_probe_definitions=1440,packages=840,baseline_reuse_candidates=360,raw_reuse_candidates=0,
        training_tensor_reads=0,kernel_tensor_reads=0,source_query_reads=0,H_reads=0,
        target_U_training_numeric_reads=0,historical_CMA1_access_audit_gap_preserved=True)
