"""MFP1 source-only metadata projection from accepted MUR1 provenance.

This module authenticates selected JSON indexes only. It never recursively
verifies a mixed old receipt and never opens tensor, query, H or kernel bytes.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import PurePosixPath
import re
import common as c

PREFIX='outputs/material-utility-reference-mur1/run-01/full/'
ENTRY_FIELDS=('core','P_N','G_N','source_post_identity','source_pre_identity','C_identity',
              'level','native_t','legacy_parent_t')
IDENTITY_COLUMNS=['visit_token','protocol','content_id','label_id']
SOURCE_FIELDS=('id','level','kind','outer','inner_index','excluded_deployment',
               'role_target','query_deployment','target','group','missing','sources',
               'train_contents','validation_contents','C_contents','U_contents',
               'parent_role_id','t_effective')


def canonical(name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name:
        raise PermissionError('MFP1 canonical workspace-relative path required')
    p=PurePosixPath(name)
    if p.is_absolute() or str(p)!=name or any(k in ('','.','..') for k in name.split('/')):
        raise PermissionError('MFP1 path alias/traversal rejected')
    return name


def authorize(cfg,name,operation):
    name=canonical(name)
    d=cfg['whitelist'].get(name)
    if d is None or operation not in d['operations']:
        raise PermissionError('MFP1 path or operation not granted')
    return d


def authorize_scope(cfg,scope):
    if not isinstance(scope,dict) or scope.get('level')!='source' or scope.get('kind')!='source':
        raise PermissionError('MFP1 only registered source scopes are permitted')
    if cfg.get('scope_registry',{}).get(scope.get('id'))!=scope:
        raise PermissionError('MFP1 exact source scope registration required')
    return scope


def _scoped_name(name,sid):
    canonical(name)
    c.require('/'+sid+'/' in name,'source asset path retains exact registered scope')
    lowered=name.lower()
    c.require(not any(v in lowered for v in ('/source-query','/outer/','/h-pre','/h-post','/h-label','/target-u')),
              'no evaluation or forbidden target asset descendant')
    return name


class Authority:
    def __init__(self):
        self.fixed={};self.whitelist={};self.records=[];self._json_cache={}

    def register(self,name,digest,operation,purpose,ancestry):
        name=canonical(name)
        c.require(re.fullmatch('[0-9a-f]{64}',str(digest)) is not None,'explicit inherited digest')
        c.require(name not in self.fixed or self.fixed[name]==digest,'conflicting source authority '+name)
        self.fixed[name]=digest
        d=self.whitelist.setdefault(name,dict(path=name,sha256=digest,operations=[],purposes=[],ancestry=[]))
        if operation not in d['operations']:d['operations'].append(operation)
        if purpose not in d['purposes']:d['purposes'].append(purpose)
        if ancestry not in d['ancestry']:d['ancestry'].append(ancestry)
        self.records.append(dict(path=name,sha256=digest,operation=operation,purpose=purpose,ancestry=ancestry,
                                 payload_decoded=False))
        return dict(path=name,sha256=digest)

    def json(self,name,digest,purpose,ancestry):
        d=self.register(name,digest,'metadata',purpose,ancestry)
        c.require(name.endswith('.json'),'P0 metadata reader only JSON')
        if name not in self._json_cache:
            self._json_cache[name]=c.auth_json(c.ROOT/name,digest,purpose)
            c.event(operation='MFP1_source_metadata_read',path=name,numerical=False,
                    data_scope='source-provenance-metadata',recursive=False)
        return self._json_cache[name]

    def child(self,parent_path,parent,name,purpose):
        c.require(name in parent.get('files',{}),'selected direct receipt member '+name)
        return self.json(name,parent['files'][name],purpose,dict(parent=parent_path,kind='direct-files-member'))


def validate_registration(tasks,groups,labels):
    c.require(len(tasks)==120 and len({s['id'] for s in tasks})==120,'120 unique source scopes')
    c.require(len(labels)==len(set(labels))==6,'six fixed labels')
    byid={s['id']:s for s in tasks}
    for s in tasks:
        c.require(s['level']==s['kind']=='source' and s['id'].startswith('source/'),'source-only scope')
        c.require(type(s['outer']) is int and s['outer'] in range(5) and s['inner_index'] in (0,1),
                  'five outer metadata folds and two source inner splits')
        c.require(len(set(s['sources']))==len(s['sources'])==2 and s['target']==s['query_deployment']
                  and s['target'] not in s['sources'] and s['excluded_deployment']==s['role_target']
                  and s['excluded_deployment'] not in [s['target'],*s['sources']],
                  'actual excluded target, pseudo target and sources separated')
        train,valid=set(s['train_contents']),set(s['validation_contents'])
        cc,uu=set(s['C_contents']),set(s['U_contents'])
        c.require(len(train)==18 and len(valid)==6 and train.isdisjoint(valid)
                  and len(cc)==12 and len(uu)==6 and cc.isdisjoint(uu) and cc|uu==train,
                  'registered source content partition18/6 and C12/U6')
        c.require(s['group'] in ('G0','G1','G2') and len(set(s['missing']))==len(s['missing'])==2
                  and set(s['missing'])<=set(range(6)),'full six class business masks')
    c.require(len(groups)==20,'twenty policy groups')
    covered=[]
    for key,ids in groups.items():
        c.require(len(ids)==len(set(ids))==6 and set(ids)<=set(byid),'complete six-source-task group')
        ss=[byid[sid] for sid in ids]
        c.require(all(str(s['outer'])+'/'+s['excluded_deployment']==key for s in ss)
                  and {(s['group'],s['inner_index']) for s in ss}=={(g,i) for g in ('G0','G1','G2') for i in (0,1)},
                  'fixed group identity and3masks x2inner')
        covered.extend(ids)
    c.require(len(covered)==120 and set(covered)==set(byid),'policy groups exactly cover source scopes')
    return byid


def _bridge(value,scope):
    audit=value['audit'];rows=value['rows'];sid=scope['id']
    c.require(audit.get('passed') is True and audit['scope_id']==sid and audit['level']=='source'
              and audit['source_parents']==144 and audit['views_per_parent']==8
              and audit.get('query_reads')==audit.get('H_reads')==audit.get('target_U_training_numeric_reads')==0,
              'accepted old source-only parent bridge metadata')
    c.require(len(rows)==144 and len({r['pre_visit_token'] for r in rows})==144
              and {r['post_row_index'] for r in rows}==set(range(144)),'144-parent exact source-X bijection')
    for row in rows:
        c.require(row['scope_id']==sid and row['source_deployment'] in scope['sources']
                  and row['content_id'] in scope['train_contents'] and row['class_id'] in range(6)
                  and row['repetition'] in (1,2,3,4) and len(row['p_view_rows'])==len(row['g_view_rows'])==8,
                  'bridge parent has allowed source/content/class/repetition')
    c.require({r['class_id'] for r in rows}==set(range(6)),'all-six source bridge')


def build():
    c.require(c._clock is not None,'initialize cumulative engineering budget before metadata inventory')
    a=Authority()
    manifest=dict(experiment='MFP1',version='MFP1-source-only-P0-P2-v1',labels=[
        'bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback'])
    root=dict(path=PREFIX+'complete.json',sha256='dc51eca18fa7242b4d4ca8d71baf3aa1dc464c603e77d6692799afda9e8e60ec')
    final=a.json(root['path'],root['sha256'],'pinned completed MUR1 source provenance index','MFP1 pinned historical provenance root')
    c.require(final.get('passed') is True and final.get('status')=='complete','completed old provenance root')
    contract_name=PREFIX+'contract.json';science_name=PREFIX+'science-complete.json'
    contract=a.child(root['path'],final,contract_name,'old source registrations and inventory digest')
    science=a.child(root['path'],final,science_name,'select old META model branch only')
    c.require(science.get('passed') is True,'old scientific producer accepted')
    policy_name=PREFIX+'policy/complete.json'
    policyseal=a.child(science_name,science,policy_name,'frozen MUR1 source-development policy selection ancestry')
    c.require(policyseal.get('passed') is True and policyseal.get('groups')==20
              and policyseal.get('H_reads')==0,'accepted source-only policy seal')
    selection_name=PREFIX+'policy/selection.json'
    selection=a.child(policy_name,policyseal,selection_name,'read frozen P/G directions only; no reselection or query-metric export')
    c.require(selection.get('passed') is True and selection.get('H_reads')==0,'accepted historical policy metadata')
    choices={key:{kind:int(value[kind]) for kind in ('P','G')} for key,value in selection['choices'].items()}
    c.require(len(choices)==20 and all(v[k] in (-1,0,1) for v in choices.values() for k in ('P','G')),
              'twenty frozen P/G direction pairs')
    # This JSON includes old development audits.  Only the sealed choices above
    # are exported or consumed; no old scores, predictions or query files open.
    c.event(operation='MFP1_frozen_policy_metadata_projection',path=selection_name,numerical=False,
            choices_only=True,development_scores_used_for_new_selection=False,query_payload_reads=0,H_reads=0)
    invname=PREFIX+'inventory.json'
    inherited=a.json(invname,contract['inventory_sha256'],'trusted source-only projection from old inventory',
                     dict(parent=contract_name,field='inventory_sha256'))
    tasks=[{k:deepcopy(s[k]) for k in SOURCE_FIELDS if k in s}
           for s in contract['scopes'] if s.get('level')=='source']
    oldtasks=[{k:deepcopy(s[k]) for k in SOURCE_FIELDS if k in s}
              for s in inherited['source_tasks']]
    c.require(tasks==oldtasks,'old source registration agrees across contract/inventory')
    groups=deepcopy(contract['policy_groups']);labels=deepcopy(inherited['labels'])
    c.require(groups==inherited['policy_groups'] and labels==manifest['labels'],'fixed policy groups and label order')
    registry=validate_registration(tasks,groups,labels)
    c.require(set(choices)==set(groups),'selected policy groups exactly match source registrations')
    meta_name=PREFIX+'meta/models-complete.json'
    modelseal=a.child(science_name,science,meta_name,'META models metadata only')
    c.require(modelseal.get('passed') is True and modelseal.get('models')==1080 and modelseal.get('level')=='meta'
              and modelseal.get('contract_sha256')==a.fixed[contract_name],'META-only model seal identity')
    er=modelseal['endpoint_registry']
    c.require(modelseal['files'].get(er['path'])==er['sha256'],'direct META endpoint registry ancestry')
    modelreg=a.json(er['path'],er['sha256'],'META accepted endpoint registry metadata',dict(parent=meta_name,field='endpoint_registry'))
    endpoint={(e['scope_id'],e['arm']):e for e in modelreg['endpoints']}
    c.require(len(endpoint)==len(modelreg['endpoints'])==1080
              and {k[0] for k in endpoint}==set(registry),'1080 unique registered source endpoints')
    entries={};refs={};ce_refs={};bridges={};old_scopes={};original_refs={}
    for index,s in enumerate(tasks):
        c.guard();sid=s['id'];origin=inherited['entries'][sid]
        c.require(origin['level']=='source','source-only inherited training entry')
        entry={k:deepcopy(origin[k]) for k in ENTRY_FIELDS if k in origin}
        entries[sid]=entry
        for key in ('core','P_N','G_N','source_post_identity','source_pre_identity','C_identity'):
            d=entry[key];ancestry=dict(parent=invname,field='entries/'+sid+'/'+key)
            for pk,hk,op in (('path','sha256','training'),('metadata_path','metadata_sha256','metadata'),
                              ('complete','complete_sha256','metadata')):
                if pk in d:
                    _scoped_name(d[pk],sid)
                    if d[pk] in inherited['fixed']:c.require(inherited['fixed'][d[pk]]==d[hk],'no inherited training SHA conflict')
                    a.register(d[pk],d[hk],op,'exact allowed source training '+key,ancestry)
            if key=='core':
                parent=a.json(d['complete'],d['complete_sha256'],'source core completed container header',ancestry)
                c.require(parent.get('passed') is True and parent['files'].get(d['path'])==d['sha256'],
                          'source core is direct accepted member')
            else:
                md=a.json(d['metadata_path'],d['metadata_sha256'],'source training sidecar '+key,ancestry)
                c.require(md['sha256']==d['sha256'],'source summary sidecar digest')
                if key in ('P_N','G_N'):
                    c.require(md.get('passed') is True and md['task_id']==sid and md['method']==('CC-P-V' if key=='P_N' else 'CC-G-V')
                              and md['M']==8 and md['purpose']=='classification-train' and md['seed']==20261019
                              and md['rows']==d['expected_rows']==1152,'accepted TD1 source P M8 producer')
                else:
                    c.require(d['columns']==IDENTITY_COLUMNS and d['expected_rows']==(48 if key=='C_identity' else 144),
                              'identity-only projected source/C descriptors')
        scope_name=PREFIX+'scopes/'+sid+'/complete.json'
        cert=a.child(meta_name,modelseal,scope_name,'accepted old source scope model metadata')
        c.require(cert.get('passed') is True and cert['scope_id']==sid and cert['level']=='source'
                  and cert['logical_models']==9 and cert['query_reads']==cert['H_reads']==0,
                  'old source candidate scope accepted before any query reads')
        old_scopes[sid]=dict(path=scope_name,sha256=a.fixed[scope_name])
        bridge_name=PREFIX+'scopes/'+sid+'/parent-bridge.json'
        bridge=a.child(scope_name,cert,bridge_name,'old accepted full-six source-parent bridge metadata')
        _bridge(bridge,s)
        bridges[sid]=dict(path=bridge_name,sha256=a.fixed[bridge_name],source_scope_complete=old_scopes[sid])
        refs[sid]={};original_refs[sid]={}
        for arm in ('S4','P00','G00'):
            r=deepcopy(inherited['model_refs'][sid][arm]);risk=r['risk_audit']
            c.require(r.get('accepted') is True and r['scope_id']==sid and r['level']=='source'
                      and risk.get('accepted') is True and risk['dimensions']==167 and risk['classes']==6
                      and risk['t']==4. and risk['lambda_x']==.0025 and risk['bias_regularized'] is False,
                      'same-risk frozen source reference '+arm)
            _scoped_name(r['parent_complete'],sid)
            rp=a.json(r['parent_complete'],r['parent_complete_sha256'],'accepted reference source scope',
                      dict(parent=invname,field='model_refs/'+sid+'/'+arm))
            c.require(rp.get('passed') is True and rp['scope_id']==sid and rp['query_reads']==0,'source reference scope accepted')
            for pk,hk,op in (('path','sha256','parameter'),('metadata_path','metadata_sha256','metadata')):
                _scoped_name(r[pk],sid)
                c.require(rp['files'].get(r[pk])==r[hk],'source reference directly bound in parent')
                a.register(r[pk],r[hk],op,'accepted original source reference '+arm,dict(parent=r['parent_complete'],kind='direct-files-member'))
            md=a.json(r['metadata_path'],r['metadata_sha256'],'accepted original source LR metadata '+arm,
                      dict(parent=r['parent_complete'],kind='direct-files-member'))
            c.require(md.get('optimizer',{}).get('accepted') is True and md['sha256']==r['sha256'],
                      'accepted original LR parameter identity')
            refs[sid][arm]=r;original_refs[sid][arm]=dict(path=r['parent_complete'],sha256=r['parent_complete_sha256'])
        ce_refs[sid]={}
        key=str(s['outer'])+'/'+s['excluded_deployment']
        for kind in ('P','G'):
            psi=choices[key][kind]
            if psi==0:
                ce_refs[sid][kind]=deepcopy(refs[sid][kind+'00'])
                continue
            r=deepcopy(endpoint[sid,'META-'+kind+'-psi'+str(psi)])
            c.require(r.get('accepted') is True and r['level']=='source' and r['tau']==0.
                      and r['training_rows']==1488 and r['risk_audit'].get('accepted') is True,
                      'selected MUR1 same-hard-risk source candidate')
            for pk,hk,op in (('path','sha256','parameter'),('metadata_path','metadata_sha256','metadata')):
                _scoped_name(r[pk],sid)
                c.require(cert['files'].get(r[pk])==r[hk],'selected candidate directly bound in source scope')
                a.register(r[pk],r[hk],op,'frozen selected '+kind+' candidate exact-risk reuse only',
                           dict(parent=scope_name,kind='direct-files-member'))
            md=a.json(r['metadata_path'],r['metadata_sha256'],'selected source LR sidecar metadata',
                      dict(parent=scope_name,kind='direct-files-member'))
            c.require(md['scope_id']==sid and md['arm']==r['arm'] and md['risk_fingerprint']==r['risk_fingerprint']
                      and md['sha256']==r['sha256'] and md.get('optimizer',{}).get('accepted') is True,
                      'frozen selected endpoint metadata identity')
            ce_refs[sid][kind]=r
        if (index+1)%24==0:c.progress('MFP1-source-provenance-inventory',source_scopes=index+1,total=120,tensor_reads=0,query_reads=0,H_reads=0)
    snapshots=[name for name in final['files'] if name.startswith(PREFIX+'source-snapshots/') and name.endswith('/execution.json')]
    c.require(len(snapshots)==1,'unique completed MUR1 executed source snapshot')
    mur_execution_name=snapshots[0]
    mur_execution=a.child(root['path'],final,mur_execution_name,'certified MUR1 mathematical policy source snapshot')
    mur_code_dir=str(PurePosixPath(mur_execution_name).parent)
    policy_code={}
    for filename in ('weight_policy.py','source_parent_bridge.py'):
        d=dict(path=mur_code_dir+'/'+filename,sha256=mur_execution['files'][filename])
        a.register(d['path'],d['sha256'],'code','original source-only policy/bridge mathematical helper',
                   dict(parent=mur_execution_name,field='files/'+filename))
        policy_code[filename]=d
    historical=deepcopy(inherited['historical_execution'])
    ex=a.json(historical['path'],historical['sha256'],'certified RFD1 numerical source snapshot index',dict(parent=invname,field='historical_execution'))
    code_dir=str(PurePosixPath(historical['path']).parent)
    assets=deepcopy(inherited['historical_assets_code'])
    c.require(assets['path']==code_dir+'/assets.py' and assets['sha256']==ex['files']['assets.py'],'historical training helper source ancestry')
    a.register(assets['path'],assets['sha256'],'code','authenticated original pure training helper',dict(parent=historical['path'],field='files/assets.py'))
    readout=dict(path=code_dir+'/readouts.py',sha256=ex['files']['readouts.py'])
    a.register(readout['path'],readout['sha256'],'code','authenticated original hard NR2 module',dict(parent=historical['path'],field='files/readouts.py'))
    numerical=deepcopy(inherited['numerical_source_sha256'])
    for name,h in numerical.items():
        if name in inherited['fixed']:c.require(inherited['fixed'][name]==h,'no numerical source conflict')
        a.register(name,h,'code','original NR2 numerical source',dict(parent=invname,field='numerical_source_sha256'))
    pilot=[s['id'] for s in tasks if s['outer']==0 and s['group']=='G0' and s['inner_index']==1]
    c.require(len(pilot)==4 and len(refs)==len(ce_refs)==len(bridges)==120,'closed source-only reference and pilot counts')
    cfg=dict(experiment='MFP1',version=manifest['version'],workspace_root=str(c.ROOT),
             scopes=tasks,source_tasks=deepcopy(tasks),scope_registry=registry,all_scope_ids=list(registry),
             pilot_ids=pilot,pilot_source_ids=pilot,policy_groups=groups,labels=labels,
             entries=entries,source_entries=deepcopy(entries),model_refs=refs,selected_model_refs=ce_refs,policy_choices=choices,policy_code=policy_code,
             policy_selection=dict(path=selection_name,sha256=a.fixed[selection_name]),ce_model_refs=ce_refs,
             legacy_CE_refs=deepcopy(ce_refs),bridge_refs=deepcopy(bridges),
             bridge_descriptors=bridges,source_bridges=deepcopy(bridges),mur1_scope_receipts=old_scopes,
             reference_scope_receipts=original_refs,numerical_source_sha256=numerical,
             numeric_readout=readout,historical_assets_code=assets,historical_execution=historical,
             fixed=a.fixed,whitelist=a.whitelist,authority_inventory=a.records,
             old_complete=deepcopy(root),inherited_training_contract=dict(path=contract_name,sha256=a.fixed[contract_name]),
             meta_model_seal=dict(path=meta_name,sha256=a.fixed[meta_name]),
             M=8,t=4.,lambda_x=.0025,bias_regularized=False,expected_scopes=120,
             expected_OFF_logical_endpoints=480,reference_descriptor_registrations=600,
             unique_reference_parameter_files=len({d['path'] for sid in registry
                 for d in [*refs[sid].values(),*ce_refs[sid].values()]}),
             expected_reference_parameters=600,authorized_stages=['P0','P1','P2'],full_authorized=False,
             source_query_allowed=False,META_post_allowed=False,META_label_allowed=False,
             actual_H_allowed=False,H_label_allowed=False,actual_H_pre_allowed=False,
             source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
             new_generation=False,new_kernel_loads=False,new_teacher_fits=False,new_policy_selection=False,
             actual_H_metadata_descendants_exported=False,query_metrics_exported=False,old_results_and_stops_preserved=True,
             scope_container_note='core is an inherited legal source-training bundle; physical decode may include unused legal source datasets; no query/H/actual-target-U capability')
    cfg['metadata_audit']=metadata_audit(cfg)
    c.event(operation='MFP1_source_inventory_complete',source_scopes=120,pilot_scopes=4,
            reference_descriptor_registrations=600,OFF_logical_endpoints=480,
            unique_parameter_files=cfg['unique_reference_parameter_files'],bridge_rows_registered=120*144,
            model_or_tensor_payload_reads=0,META_reads=0,H_reads=0,numerical=False)
    return cfg


def metadata_audit(cfg):
    """P0 closure from authenticated descriptors only; no numerical payloads."""
    c.require(len(cfg['scopes'])==len(cfg['entries'])==len(cfg['model_refs'])==len(cfg['selected_model_refs'])==120,
              'all120 source metadata registrations closed')
    for scope in cfg['scopes']:
        sid=scope['id'];authorize_scope(cfg,scope)
        c.require(set(cfg['model_refs'][sid])=={'S4','P00','G00'}
                  and set(cfg['selected_model_refs'][sid])=={'P','G'},'registered baseline and frozen-policy references')
        c.require({'core','P_N','G_N','source_post_identity','source_pre_identity','C_identity'}<=set(cfg['entries'][sid]),
                  'source-only native and identity capabilities complete')
        for kind in ('P','G'):
            key=str(scope['outer'])+'/'+scope['excluded_deployment'];psi=cfg['policy_choices'][key][kind]
            ref=cfg['selected_model_refs'][sid][kind]
            if psi==0:
                c.require(ref==cfg['model_refs'][sid][kind+'00'],'selected psi0 is exact uniform descriptor alias')
            else:
                c.require(ref['arm']=='META-'+kind+'-psi'+str(psi),'selected nonzero descriptor identity')
    c.require(not cfg['actual_H_allowed'] and not cfg['source_query_allowed']
              and not cfg['target_U_training_numeric_allowed'],'no evaluation capability in pilot')
    return dict(passed=True,source_scopes=120,metadata_only=True,bridge_rows=17280,
                frozen_policy_groups=20,OFF_logical_endpoints=480,reference_descriptor_registrations=600,
                unique_reference_parameter_files=cfg['unique_reference_parameter_files'],
                pilot_scopes=4,model_payload_reads=0,training_tensor_reads=0,kernel_tensor_reads=0,
                source_query_reads=0,query_pre_reads=0,H_reads=0,target_U_training_numeric_reads=0,
                new_training=0,new_policy_selection=False,query_metrics_exported=False)


def synthetic():
    """Authorization spelling and read-before-reject canaries; no file reads."""
    good='outputs/artificial-source/training.parquet'
    cfg=dict(whitelist={good:dict(operations=['training'])})
    assert authorize(cfg,good,'training')['operations']==['training']
    rejected=0
    for name,op in [(good,'query'),('outputs/unknown/model.pt','training'),
                    ('outputs/material-utility-reference-mur1/run-01/full/outer/scoring/scored.parquet','training'),
                    ('../'+good,'training'),('/'+good,'training'),(good.replace('/','\\'),'training'),
                    ('F:/'+good,'training'),('outputs//artificial-source/training.parquet','training')]:
        try:authorize(cfg,name,op)
        except PermissionError:rejected+=1
        else:raise AssertionError('unknown path/operation was granted')
    scope=dict(id='source/artificial',level='source',kind='source')
    cfg['scope_registry']={scope['id']:scope}
    assert authorize_scope(cfg,scope)==scope
    for bad in [dict(scope,level='outer',kind='outer'),dict(scope,id='source/unknown'),dict(scope,extra=True)]:
        try:authorize_scope(cfg,bad)
        except PermissionError:rejected+=1
        else:raise AssertionError('changed/outer scope was granted')
    return dict(passed=True,artificial_only=True,permission_canaries_rejected=rejected,
                file_opens=0,tensor_loads=0,query_reads=0,H_reads=0)


def synthetic_permissions(cfg=None):
    return synthetic()


authorize_path=authorize
