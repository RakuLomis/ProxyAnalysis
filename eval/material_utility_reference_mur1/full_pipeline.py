"""MUR1 fully authorized training endpoints, isolated from engineering scopes.

The only readers supplied here are the already closed training and metadata
readers.  This module has no META/H evaluation capability.  Every new endpoint
and every logical alias has a new full-authorized receipt; original engineering
members and their completion records remain read-only.
"""
from __future__ import annotations

import os
import time
import traceback

import torch
import common as c
import pipeline
import weight_policy
import protect
import source_parent_bridge
import soft_target_nr2 as soft

FULL = c.OUT / 'full'
META_ARMS = tuple('META-'+family+'-psi'+str(psi) for family in ('P','G','D') for psi in (-1,0,1))
OUTER_ARMS = ('P00','P10','P01','P11','G00','G11','PD11','PS11','S4')
VERSION = 'MUR1-full-authorized-training-pipeline-v1'


def _authorization(cfg):
    path = FULL/'contract.json'
    value = c.read(path)
    c.require(cfg.get('full_authorized') is True and value.get('full_authorized') is True,
              'explicit full training authorization, independent of engineering contract')
    return dict(full_contract_sha256=c.sha(path),
                mathematical_contract_sha256=c.sha(c.OUT/'contract.json'))


def _execution():
    path = os.environ.get('MUR1_FULL_EXECUTION_PATH', os.environ.get('MUR1_EXECUTION_PATH'))
    sha = os.environ.get('MUR1_FULL_EXECUTION_SHA256', os.environ.get('MUR1_EXECUTION_SHA256'))
    c.require(isinstance(path,str) and isinstance(sha,str) and len(sha)==64,
              'frozen full execution source authority')
    c.checked(c.ROOT/path,sha,'full endpoint executed source manifest')
    return dict(execution_path=path,execution_sha256=sha)


def _audit(state,data,protection,tau):
    value = pipeline.original_replay(state,data,protection,tau)
    c.require(value['accepted'] is True and float(value['max_gradient'])<=1e-5
              and float(value['objective_replay_error'])<1e-10
              and float(value['gradient_replay_error'])<1e-10,
              'unchanged full original-coordinate numerical qualification')
    return value


def _coordinate(state,atoms):
    for key in ('mu','scale'):
        if key in state:c.require(torch.equal(state[key],atoms[key]),'same frozen full model coordinate '+key)


def _prepare(scope,cfg,reader,metadata_reader):
    start=time.perf_counter();authorization=_authorization(cfg)
    atoms=reader.load_scope(scope);n=144 if scope['level']=='source' else 288
    raw=metadata_reader.read(scope)
    bridge,bridge_audit=source_parent_bridge.build_bridge(scope,atoms['post']['members'][:n],
        atoms['P_N']['members'],atoms['G_N']['members'],raw)
    states={};references={}
    for arm,key in [('P00','canonical_LP'),('G00','canonical_GLP'),('S4','canonical_S')]:
        states[arm],references[arm]=pipeline.reference(scope,arm,atoms[key],atoms,cfg)
    pr=protect.build(scope,atoms['canonical_LP'],states['S4'])
    pg=protect.build(scope,atoms['canonical_GLP'],states['S4'])
    c.require(torch.equal(pr['protect_mass'],pg['protect_mass'])
              and torch.equal(pr['teacher_prob'][:2*n],pg['teacher_prob'][:2*n])
              and torch.equal(pr['teacher_prob'][10*n:],pg['teacher_prob'][10*n:]),
              'same full P/G real protection and frozen teacher')
    directory=FULL/'scopes'/scope['id']
    c.immutable(directory/'parent-bridge.json',dict(rows=bridge,audit=bridge_audit))
    c.immutable(directory/'protect-audit.json',dict(P=pr['audit'],G=pg['audit']))
    coordinates=directory/'coordinates.pt'
    if c.fs(coordinates).exists():
        saved=torch.load(c.fs(coordinates),map_location='cuda',weights_only=True)
        c.require(set(saved)=={'mu','scale'} and all(torch.equal(saved[key],atoms[key]) for key in saved),
                  'full immutable same-scope coordinate readback')
    else:pipeline.save_tensor(coordinates,{key:atoms[key] for key in ('mu','scale')})
    descriptor=dict(coordinates_path=c.rel(coordinates),coordinates_sha256=c.sha(coordinates))
    timing=dict(scope_id=scope['id'],level=scope['level'],prepare_seconds=time.perf_counter()-start,
                bridge_parents=len(bridge),new_fits=0)
    return atoms,bridge,states,references,pr,pg,directory,descriptor,authorization,timing


def _entry(scope,arm,meta,path,side,audit,coordinate,**flags):
    log=meta['optimizer']
    return dict(scope_id=scope['id'],level=scope['level'],arm=arm,accepted=True,
        path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side),
        risk_fingerprint=meta['risk_fingerprint'],risk_audit=audit,tau=float(meta['tau']),
        training_rows=int(meta['training_rows']),optimizer_seconds=float(log.get('seconds',0.)),
        lbfgs_updates=int(log['lbfgs_updates']),newton_updates=int(log['newton_updates']),
        function_evaluations=int(log['function_evaluations']),full_authorized=True,
        full_contract_sha256=meta['full_contract_sha256'],**coordinate,**flags)


def _restore(scope,job,atoms,directory,coordinate,authorization):
    marker=directory/'models'/(job['arm']+'.complete.json')
    if not c.fs(marker).exists():return None
    receipt=c.verify_receipt(marker)
    fp=pipeline.fingerprint(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],job['tau'])
    c.require(receipt['scope_id']==scope['id'] and receipt['arm']==job['arm']
              and receipt.get('full_authorized') is True
              and receipt['risk_fingerprint']==fp
              and all(receipt[key]==value for key,value in authorization.items()),
              'same full-authorized endpoint exact ordered risk and contracts')
    side=c.ROOT/receipt['metadata_path'];path=c.ROOT/receipt['parameter_path']
    c.require(receipt['files'].get(c.rel(path))==receipt['parameter_sha256']
              and c.rel(side) in receipt['files'],'full endpoint directly bound parameter and sidecar')
    meta=c.auth_json(side,receipt['files'][c.rel(side)],'full endpoint metadata for read-only reuse')
    c.require(meta['scope_id']==scope['id'] and meta['arm']==job['arm'] and meta['risk_fingerprint']==fp
              and meta['sha256']==receipt['parameter_sha256']
              and meta['full_authorized'] is True
              and all(meta[key]==value for key,value in authorization.items()),'same full model metadata')
    parameter=c.checked(path,receipt['parameter_sha256'],'full accepted model read-only replay')
    state=torch.load(parameter,map_location='cuda',weights_only=True);_coordinate(state,atoms)
    audit=_audit(state,job['data'],job['protect'],job['tau'])
    c.require(abs(audit['objective']-meta['optimizer']['objective'])<1e-10,'full stored original objective replay')
    c.event(operation='full_endpoint_reused',scope_id=scope['id'],arm=job['arm'],new_fit=False,
            source='own-full-accepted-endpoint',numerical=False)
    return _entry(scope,job['arm'],meta,path,side,audit,coordinate,new_fit=False,
                  reused_full_endpoint=True,exact_alias=bool(meta.get('exact_alias',False))),state


def _seal_endpoint(scope,job,state,log,audit,path,side,atoms,directory,coordinate,authorization,
                   alias=None,new_fit=False):
    fp=pipeline.fingerprint(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],job['tau'])
    meta=dict(scope_id=scope['id'],level=scope['level'],arm=job['arm'],risk_fingerprint=fp,
        tau=float(job['tau']),policy=job['detail'],optimizer=log,risk_audit=audit,
        sha256=c.sha(path),parameter_path=c.rel(path),training_rows=len(job['data']['x']),
        full_authorized=True,version=VERSION,**authorization,**_execution(),**coordinate)
    if alias is not None:meta.update(exact_alias=True,origin=alias)
    c.immutable(side,meta)
    files=[path,side,FULL/'contract.json',c.ROOT/coordinate['coordinates_path']]
    if alias is not None:
        files.append(c.ROOT/alias['metadata_path'])
        if alias.get('complete_path'):files.append(c.ROOT/alias['complete_path'])
    c.seal(directory/'models'/(job['arm']+'.complete.json'),files,
        scope_id=scope['id'],arm=job['arm'],risk_fingerprint=fp,
        parameter_path=c.rel(path),parameter_sha256=c.sha(path),metadata_path=c.rel(side),
        full_authorized=True,**authorization)
    return _entry(scope,job['arm'],meta,path,side,audit,coordinate,new_fit=new_fit,
                  exact_alias=alias is not None,pilot_reused=bool(alias and alias.get('pilot_reused'))),state


def _alias(scope,job,origin,atoms,directory,coordinate,authorization,pilot=False):
    path=c.checked(c.ROOT/origin['path'],origin['sha256'],'same-risk certified alias parameter')
    previous=c.auth_json(c.ROOT/origin['metadata_path'],origin['metadata_sha256'],'same-risk original alias metadata')
    expected=pipeline.fingerprint(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],job['tau'])
    if 'risk_fingerprint' in origin:c.require(origin['risk_fingerprint']==expected,'logical alias exact original risk descriptor')
    if 'risk_fingerprint' in previous:c.require(previous['risk_fingerprint']==expected,'logical alias original metadata risk')
    state=torch.load(path,map_location='cuda',weights_only=True);_coordinate(state,atoms)
    audit=_audit(state,job['data'],job['protect'],job['tau'])
    c.require(previous['optimizer']['accepted'] is True
              and abs(audit['objective']-previous['optimizer']['objective'])<1e-10,
              'exact alias original objective and numerical acceptance')
    alias=dict(path=origin['path'],sha256=origin['sha256'],metadata_path=origin['metadata_path'],
               metadata_sha256=origin['metadata_sha256'],original_arm=origin['arm'],pilot_reused=pilot)
    if origin.get('complete_path'):alias['complete_path']=origin['complete_path']
    side=directory/'models'/(job['arm']+'.json')
    c.event(operation='full_endpoint_exact_alias',scope_id=scope['id'],arm=job['arm'],
            original_arm=origin['arm'],pilot_reused=pilot,new_fit=False,numerical=False)
    return _seal_endpoint(scope,job,state,previous['optimizer'],audit,path,side,atoms,directory,
                          coordinate,authorization,alias=alias,new_fit=False)


def _pilot_candidate(scope,job,cfg):
    # Only fixed, approved engineering scopes may supply cached endpoints.
    if int(scope['outer'])!=0 or (scope['level']=='source' and int(scope['inner_index'])!=0):return None
    old_directory=c.OUT/'scopes'/scope['id'];marker=old_directory/'complete.json'
    authority=cfg.get('pilot_scope_receipts',{}).get(scope['id'])
    if authority is None:return None
    c.require(authority.get('path')==c.rel(marker) and isinstance(authority.get('sha256'),str)
              and len(authority['sha256'])==64,'pilot scope expected SHA inherited from accepted pilot completion')
    receipt=c.verify_receipt(marker,authority['sha256'])
    c.require(receipt['scope_id']==scope['id'] and receipt['logical_models']==(9 if scope['level']=='source' else 8),
              'same fixed complete engineering scope before reuse')
    names=[job['arm']] if scope['level']=='source' else {
        'P01':['P01'],'P11':['ENG-P-plus1-KL'],'G11':['ENG-G-plus1-KL'],
        'PD11':['ENG-D-plus1-KL'],'PS11':['ENG-PS-plus1-KL']}.get(job['arm'],[])
    fp=pipeline.fingerprint(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],job['tau'])
    for arm in names:
        side=old_directory/'models'/(arm+'.json');path=side.with_suffix('.pt')
        if not c.fs(side).exists():continue
        key=c.rel(side);c.require(key in receipt['files'],'old complete engineering metadata member')
        meta=c.auth_json(side,receipt['files'][key],'fixed engineering endpoint compatibility metadata')
        if meta['risk_fingerprint']!=fp:
            c.event(operation='pilot_endpoint_not_compatible',scope_id=scope['id'],arm=job['arm'],
                    original_arm=arm,reason='exact-risk-fingerprint-differs',numerical=False)
            continue
        own=c.verify_receipt(path.with_suffix('.complete.json'))
        c.require(own['risk_fingerprint']==fp and own['contract_sha256']==c.sha(c.OUT/'contract.json')
                  and meta['contract_sha256']==c.sha(c.OUT/'contract.json')
                  and meta['scope_id']==scope['id'] and float(meta['tau'])==float(job['tau'])
                  and receipt['files'].get(c.rel(path))==meta['sha256'], 'same original engineering endpoint contract/risk')
        return dict(scope_id=scope['id'],level=scope['level'],arm=arm,path=c.rel(path),sha256=meta['sha256'],metadata_path=c.rel(side),
                    metadata_sha256=receipt['files'][key],complete_path=c.rel(path.with_suffix('.complete.json')),
                    risk_fingerprint=fp)
    return None


def _fit_new(scope,job,atoms,directory,coordinate,authorization):
    context=dict(scope_id=scope['id'],level=scope['level'],arm=job['arm'],full_authorized=True,
                 full_contract_sha256=authorization['full_contract_sha256'])
    c.guard();started=time.perf_counter()
    c.event(operation='full_solver_start',scope_id=scope['id'],arm=job['arm'],tau=float(job['tau']),
            rows=len(job['data']['x']),numerical=False)
    try:
        if job['tau']:
            state,log=soft.fit(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],
                               job['tau'],context=context)
        else:state,log=soft.hard_backend_module().fit(job['data'],context=context)
        state=dict(state,mu=atoms['mu'],scale=atoms['scale'])
        audit=_audit(state,job['data'],job['protect'],job['tau'])
        path=directory/'models'/(job['arm']+'.pt');side=path.with_suffix('.json')
        pipeline.save_tensor(path,state)
        result=_seal_endpoint(scope,job,state,log,audit,path,side,atoms,directory,coordinate,authorization,new_fit=True)
        c.event(operation='full_solver_accepted',scope_id=scope['id'],arm=job['arm'],seconds=time.perf_counter()-started,
                max_gradient=audit['max_gradient'],objective=audit['objective'],numerical=False)
        return result
    except BaseException as exc:
        c.event(operation='full_solver_failed',scope_id=scope['id'],arm=job['arm'],seconds=time.perf_counter()-started,
                exception_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),numerical=False)
        raise


def _source_jobs(scope,atoms,bridge,states,pr,pg):
    jobs,aliases=pipeline.jobs_for(scope,atoms,bridge,states,pr,pg)
    lookup={job['arm']:job for job in jobs}
    for arm,origin in aliases:
        kind='G' if origin=='G00' else 'P'
        lookup[arm]=dict(arm=arm,data=atoms['canonical_GLP' if kind=='G' else 'canonical_LP'],
            detail=dict(psi=0,uniform_exact_alias=True),protect=pg if kind=='G' else pr,tau=0.)
    c.require(set(lookup)==set(META_ARMS),'all nine registered META candidates')
    return [lookup[arm] for arm in META_ARMS]


def _outer_jobs(scope,atoms,bridge,states,pr,pg,selection):
    key=str(int(scope['outer']))+'/'+scope['target']
    c.require(key in selection and isinstance(selection[key],dict)
              and all(name in selection[key] for name in ('P','G','D')),'same outer/actual-target selected policy group')
    directions={name:selection[key][name] for name in ('P','G','D')}
    c.require(all(not isinstance(value,bool) and value in (-1,0,1) for value in directions.values()),
              'three-point policies from sealed META selection')
    lp,glp,teacher=atoms['canonical_LP'],atoms['canonical_GLP'],states['S4']
    p,dp=weight_policy.build(scope,lp,bridge,teacher,'P','utility',directions['P'])
    g,dg=weight_policy.build(scope,glp,bridge,teacher,'G','utility',directions['G'])
    d,dd=weight_policy.build(scope,lp,bridge,teacher,'P','difficulty',directions['D'])
    perm,ds=weight_policy.permute(scope,lp,p,bridge,dp)
    values=[('P00',lp,dict(psi=0,uniform=True),pr,0.),('P10',p,dp,pr,0.),
        ('P01',lp,dict(psi=0,uniform=True),pr,.05),('P11',p,dp,pr,.05),
        ('G00',glp,dict(psi=0,uniform=True),pg,0.),('G11',g,dg,pg,.05),
        ('PD11',d,dd,pr,.05),('PS11',perm,ds,pr,.05),
        ('S4',atoms['canonical_S'],dict(reference='pure-post-S4'),pr,0.)]
    return [dict(arm=arm,data=data,detail=detail,protect=pro,tau=tau) for arm,data,detail,pro,tau in values],directions,key


def _run(scope,cfg,reader,metadata_reader,selection=None):
    started=time.perf_counter()
    atoms,bridge,states,references,pr,pg,directory,coordinate,authorization,timing=_prepare(scope,cfg,reader,metadata_reader)
    previous=c.verify_receipt(directory/'complete.json') if c.fs(directory/'complete.json').exists() else None
    if scope['level']=='source':
        jobs=_source_jobs(scope,atoms,bridge,states,pr,pg);arms=META_ARMS
    else:
        jobs,directions,key=_outer_jobs(scope,atoms,bridge,states,pr,pg,selection);arms=OUTER_ARMS
        c.immutable(directory/'selected-policy.json',dict(group_key=key,directions=directions,
            shared_P10_P11_weights=True,full_contract_sha256=authorization['full_contract_sha256']))
    c.immutable(directory/'weight-policies.json',dict(policies=[dict(arm=job['arm'],detail=job['detail']) for job in jobs]))
    entries={};known={};pending=[];deferred={}
    # A fixed historical reference is usable only at the identical original risk.
    for arm,data,pro in [('P00',atoms['canonical_LP'],pr),('G00',atoms['canonical_GLP'],pg),('S4',atoms['canonical_S'],pr)]:
        known[pipeline.fingerprint(data,pro['teacher_prob'],pro['protect_mass'],0.)]=references[arm]
    for job in jobs:
        c.guard();restored=_restore(scope,job,atoms,directory,coordinate,authorization)
        fp=pipeline.fingerprint(job['data'],job['protect']['teacher_prob'],job['protect']['protect_mass'],job['tau'])
        if restored is not None:
            entries[job['arm']]=restored[0];known[fp]=restored[0];continue
        c.require(previous is None,'an accepted full scope cannot be missing an endpoint')
        if fp in known:
            origin=known[fp]
            if isinstance(origin,str):deferred[job['arm']]=(job,origin)
            else:entries[job['arm']]=_alias(scope,job,origin,atoms,directory,coordinate,authorization)[0]
            continue
        pilot=_pilot_candidate(scope,job,cfg)
        if pilot is not None:
            entry,_=_alias(scope,job,pilot,atoms,directory,coordinate,authorization,pilot=True)
            entries[job['arm']]=entry;known[fp]=entry;continue
        known[fp]=job['arm'];pending.append(job)
    solve_start=time.perf_counter();start_unix=time.time()
    outputs=pipeline.parallel([lambda job=job:_fit_new(scope,job,atoms,directory,coordinate,authorization) for job in pending])
    for entry,_ in outputs:entries[entry['arm']]=entry
    for arm,(job,origin) in deferred.items():
        c.require(origin in entries,'deduplicated physical endpoint accepted before logical alias')
        entries[arm]=_alias(scope,job,entries[origin],atoms,directory,coordinate,authorization)[0]
    ordered=[entries[arm] for arm in arms]
    c.require(len(ordered)==9 and {entry['arm'] for entry in ordered}==set(arms)
              and all(entry['accepted'] and entry['full_authorized'] for entry in ordered), 'complete accepted nine-endpoint full scope')
    timing.update(fit_wall_seconds=time.perf_counter()-solve_start,total_seconds=time.perf_counter()-started,
        fit_start_unix=start_unix,fit_end_unix=time.time(),new_fits=sum(entry['new_fit'] for entry in ordered),
        aliases=sum(bool(entry.get('exact_alias')) for entry in ordered),
        pilot_reused=sum(bool(entry.get('pilot_reused')) for entry in ordered),logical_models=9,
        query_reads=0,H_reads=0,full_authorized=True)
    if previous is None:
        c.immutable(directory/'endpoint-registry.json',dict(endpoints=ordered,timing=timing,
            full_authorized=True,**authorization))
        files=[directory/name for name in ('endpoint-registry.json','parent-bridge.json','protect-audit.json','coordinates.pt','weight-policies.json')]
        if scope['level']=='outer':files.append(directory/'selected-policy.json')
        for entry in ordered:
            files.extend([c.ROOT/entry['path'],c.ROOT/entry['metadata_path'],directory/'models'/(entry['arm']+'.complete.json')])
        c.seal(directory/'complete.json',files,scope_id=scope['id'],level=scope['level'],logical_models=9,
            new_models=len(pending),full_authorized=True,query_reads=0,H_reads=0,**authorization)
    else:
        c.require(previous['scope_id']==scope['id'] and previous['logical_models']==9
                  and all(previous[key]==value for key,value in authorization.items()), 'same full accepted scope contracts')
        c.require(not any(entry['new_fit'] for entry in ordered),'accepted full scope recovery cannot refit')
    return dict(entries=ordered,timing=timing,complete_path=directory/'complete.json',
                coordinates=coordinate,coords_descriptor=coordinate,bridge_audit=dict(parents=len(bridge),passed=True))


def run_source(scope,cfg,reader,metadata_reader):
    c.require(scope['level']=='source','META source scope only')
    return _run(scope,cfg,reader,metadata_reader)


def run_outer(scope,cfg,reader,metadata_reader,selection):
    c.require(scope['level']=='outer','formal outer scope only')
    return _run(scope,cfg,reader,metadata_reader,selection)


def synthetic():
    """Metadata-only matrix/selection/identity test, without readers or CUDA."""
    import ast
    import types
    tree=ast.parse(c.fs(c.CODE/'full_pipeline.py').read_text(encoding='utf-8'))
    names={'_source_jobs','_outer_jobs'}
    selected=ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef)
                             and node.name in names],type_ignores=[])
    calls=[]
    class Policy:
        @staticmethod
        def build(scope,lp,bridge,teacher,kind,family,psi):
            calls.append((scope['id'],kind,family,psi))
            return (lp if psi==0 else dict(source=id(lp),kind=kind,family=family,psi=psi)),dict(psi=psi)
        @staticmethod
        def permute(scope,lp,data,bridge,detail):
            return (lp if detail['psi']==0 else dict(parent=data,permuted=True)),dict(psi=detail['psi'])
    def old_jobs(scope,atoms,bridge,states,pr,pg):
        jobs=[];aliases=[]
        for family,kind,rule,pro in [('P','P','utility',pr),('G','G','utility',pg),('D','P','difficulty',pr)]:
            for psi in (-1,0,1):
                arm='META-'+family+'-psi'+str(psi)
                lp=atoms['canonical_GLP' if kind=='G' else 'canonical_LP']
                if psi==0:aliases.append((arm,'G00' if kind=='G' else 'P00'))
                else:jobs.append(dict(arm=arm,data=dict(source=id(lp),psi=psi),detail=dict(psi=psi),protect=pro,tau=0.))
        return jobs,aliases
    namespace=dict(c=types.SimpleNamespace(require=c.require),pipeline=types.SimpleNamespace(jobs_for=old_jobs),
                   weight_policy=Policy,META_ARMS=META_ARMS)
    exec(compile(ast.fix_missing_locations(selected),'<MUR1 artificial matrix>','exec'),namespace)
    atoms=dict(canonical_LP={'fixture':'P'},canonical_GLP={'fixture':'G'},canonical_S={'fixture':'S'})
    states={'S4':{'fixture':'teacher'}};pr={'fixture':'P-protect'};pg={'fixture':'G-protect'}
    source=dict(id='synthetic/source',level='source')
    jobs=namespace['_source_jobs'](source,atoms,[],states,pr,pg)
    c.require(len(jobs)==9 and tuple(job['arm'] for job in jobs)==META_ARMS,
              'artificial all nine META candidates and exact registered order')
    zeros={job['arm']:job for job in jobs if job['detail']['psi']==0}
    c.require(zeros['META-P-psi0']['data'] is atoms['canonical_LP']
              and zeros['META-D-psi0']['data'] is atoms['canonical_LP']
              and zeros['META-G-psi0']['data'] is atoms['canonical_GLP'],'artificial uniform reference identity')
    outer=dict(id='synthetic/outer',level='outer',outer=2,target='vless')
    selection={'2/vless':dict(P=1,G=-1,D=0)}
    jobs,directions,key=namespace['_outer_jobs'](outer,atoms,[],states,pr,pg,selection)
    lookup={job['arm']:job for job in jobs}
    c.require(tuple(job['arm'] for job in jobs)==OUTER_ARMS and key=='2/vless' and directions==selection[key],
              'artificial selected same-fold/actual-target nine-arm matrix')
    c.require(lookup['P10']['data'] is lookup['P11']['data']
              and lookup['P10']['detail'] is lookup['P11']['detail']
              and lookup['PD11']['data'] is atoms['canonical_LP']
              and lookup['G11']['data']['psi']==-1
              and all(lookup[arm]['tau']==.05 for arm in ('P01','P11','G11','PD11','PS11')),
              'artificial P10/P11 exact shared weights and independently selected controls')
    zero,_,_=namespace['_outer_jobs'](outer,atoms,[],states,pr,pg,{'2/vless':dict(P=0,G=0,D=0)})
    zero={job['arm']:job for job in zero}
    c.require(all(zero[arm]['data'] is atoms['canonical_LP'] for arm in ('P00','P10','P01','P11','PD11','PS11')),
              'artificial uniform exact data aliases before same-risk deduplication')
    rejected=[]
    for name,bad in [('foreign-target',{'2/shadowsocks':dict(P=1,G=1,D=1)}),
                     ('foreign-fold',{'1/vless':dict(P=1,G=1,D=1)}),
                     ('missing-family',{'2/vless':dict(P=1,G=1)}),
                     ('foreign-direction',{'2/vless':dict(P=2,G=1,D=1)}),
                     ('boolean-direction',{'2/vless':dict(P=True,G=1,D=1)})]:
        try:namespace['_outer_jobs'](outer,atoms,[],states,pr,pg,bad)
        except RuntimeError:rejected.append(name)
        else:raise RuntimeError('MUR1 artificial invalid selected group accepted: '+name)
    return dict(passed=True,synthetic=True,META_arms=list(META_ARMS),outer_arms=list(OUTER_ARMS),
        shared_P10_P11_weights=True,exact_uniform_aliases=True,negative_cases=rejected,
        policy_build_calls=len(calls),physical_model_fits=0,real_training_reads=0,META_reads=0,H_reads=0,
        CUDA_operations=0,file_writes=0)
