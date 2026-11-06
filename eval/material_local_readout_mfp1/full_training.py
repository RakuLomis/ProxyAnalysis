"""MFP1 fully authorized source training, immutable pilot-compatible math."""
from __future__ import annotations
from io import BytesIO
import hashlib
import importlib.util
import os
import threading
import time
import torch
import common as c
import risk_adapter
import local_basis
import convex_head as head

FULL=c.OUT/os.environ.get('MFP1_FULL_NAMESPACE','full')
ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
KAPPAS=(1,10,100)
_CONFIG=None
_PILOT={}
_BASIS={}
_HEAD=head
_POOL=None
_RUNTIME_CERTIFICATE=None
_RESOURCE_LOCK=threading.RLock()

def _private_numeric(source_manifest):
    """Load only current frozen mathematical code, never an old controller."""
    files=source_manifest['files']
    path=c.checked(c.CODE/'convex_head.py',files['convex_head.py'],'frozen private full numerical module')
    spec=importlib.util.spec_from_file_location('_mfp1_private_bounded_NR2_'+source_manifest['source_sha256'][:16],str(path))
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value

def _resources(numerical_module,source_manifest,pool):
    global _HEAD,_POOL,_RUNTIME_CERTIFICATE
    import bounded_hessian,resource_runtime
    for name in ('bounded_hessian.py','resource_runtime.py'):
        c.require(name in source_manifest['files'],'frozen full engineering resource source '+name)
        c.checked(c.CODE/name,source_manifest['files'][name],'frozen same-target full resource implementation')
    value=_private_numeric(source_manifest) if numerical_module is None else numerical_module
    c.require(c.sha(value.__file__)==source_manifest['files']['convex_head.py'],
        'caller supplied numerical module exactly matches frozen scientific source')
    numeric=value.configure(source_manifest['files']['convex_head.py'])
    certificate=bounded_hessian.install(value,guard=c.guard)
    c.require(certificate['adapter_sha256']==source_manifest['files']['bounded_hessian.py']
        and certificate['original_head_sha256']==source_manifest['files']['convex_head.py']
        and not certificate['mathematical_change'] and not certificate['objective_changed']
        and not certificate['gradient_changed'] and not certificate['regularization_changed']
        and not certificate['acceptance_gates_changed'],'same-target certified bounded Hessian adaptation')
    with _RESOURCE_LOCK:
        if _POOL is None:
            _POOL=pool if pool is not None else resource_runtime.BoundedPool(4,guard=c.guard,
                callback=lambda event,**detail:c.progress(event,**detail))
        elif pool is not None:c.require(_POOL is pool,'one persistent resource pool per complete run')
        snapshot=_POOL.snapshot()
        c.require(snapshot['workers']==snapshot['persistent_streams']==snapshot['initialized_workers']==4
            and not snapshot['closed'] and not snapshot['callback_errors'],
            'four persistent certified workers/streams without callback failures')
        _HEAD=value
        _RUNTIME_CERTIFICATE=dict(passed=True,bounded_hessian=certificate,
            persistent_resources=snapshot,scientific_source_unchanged=True,
            old_controller_imported=False,source_query_reads=0,H_reads=0)
    return numeric,dict(_RUNTIME_CERTIFICATE)

def parallel(function,jobs):
    c.require(_CONFIG is not None and _POOL is not None,'configure persistent full resources before map')
    return _POOL.map(function,jobs)

def scope_cleanup(label=None):
    """Caller must release loaded/jobs/last-data/feature/basis references first."""
    c.require(_POOL is not None,'persistent resource pool exists before scope cleanup')
    snapshot=_POOL.snapshot()
    c.require(not snapshot['map_running'] and snapshot['active_tasks']==0,
        'all persistent workers idle before releasing typed scope caches')
    # Only typed asset caches are cleared here.  No returned endpoint metadata
    # or caller-owned tensor is modified; remaining live allocations are logged.
    risk_adapter.clear_cache()
    record=_POOL.scope_cleanup(label)
    c.require(not _POOL.snapshot()['callback_errors'],'resource cleanup callback audit complete')
    return record

def close_resources():
    """Safe closeout only; no numerical solve, data reads, or peak reset."""
    if _POOL is None:return dict(passed=True,initialized=False,new_training=0)
    record=_POOL.close()
    c.require(not record['callback_errors'],'persistent pool final callback audit complete')
    return record

def save_tensor(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())

def fingerprint(data):return risk_adapter.fingerprint(data)

def local_fingerprint(material,basis_sha,eta):
    return hashlib.sha256(c.data_bytes(dict(original_hard_risk=material,basis_sha256=basis_sha,eta=float(eta),
        objective='MFP1-CE-original-W-L2-local-V-L2-v1',zero_initialization=True))).hexdigest()

def configure(cfg,contract,pilot,bases,source_manifest,*,numerical_module=None,pool=None):
    global _CONFIG,_PILOT,_BASIS
    c.require(contract['full_source_authorized'] and not contract['actual_H_allowed'] and
        not contract['source_query_pre_allowed'] and not contract['target_U_training_numeric_allowed'],
        'explicit new full source training authority')
    c.require(contract['source_tasks']==cfg['source_tasks'] and len(cfg['source_tasks'])==120,'unchanged120 source tasks')
    import full_runtime as budget_runtime
    budget_runtime.approved_budget(contract)
    numerical,runtime=_resources(numerical_module,source_manifest,pool)
    assets=risk_adapter.configure(cfg)
    binding=c.sha(FULL/'contract.json')
    if _CONFIG is not None:c.require(_CONFIG['contract_sha']==binding,'immutable full training contract')
    _CONFIG=dict(cfg=cfg,contract=contract,contract_sha=binding,source=source_manifest)
    _PILOT=pilot;_BASIS=bases
    return dict(passed=True,source_scopes=120,pilot_reuse_candidates=len(pilot),pilot_reuse_basis=len(bases),
        numerical=numerical,engineering_runtime=runtime,assets=assets,actual_H_allowed=False,query_pre_allowed=False)

def _scope(scope):
    c.guard();c.require(_CONFIG is not None,'configure full source authorization first')
    c.require(scope['level']=='source' and scope==_CONFIG['cfg']['scope_registry'].get(scope['id']),
        'exact source training capability')
    c.require(c.sha(FULL/'contract.json')==_CONFIG['contract_sha'],'full source contract unchanged')

def _audit(state,data,features,eta):
    return _HEAD.audit(state,data['x'],data['y'],data['mass'],features,eta)

def _coordinates(state,atoms):
    for name in ('mu','scale'):
        if name in state:c.require(torch.equal(state[name],atoms[name]),'same original source model coordinate '+name)

def prepare(scope):
    _scope(scope);start=time.perf_counter();loaded=risk_adapter.load_scope(scope,_CONFIG['cfg'])
    atoms=loaded['atoms'];directory=FULL/'scopes'/scope['id']
    path=directory/'coordinates.pt';side=path.with_suffix('.json')
    if c.fs(path).exists():
        md=c.read(side);saved=torch.load(c.checked(path,md['sha256'],'own frozen source coordinates'),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved[k],atoms[k]) for k in ('mu','scale')),'own immutable coordinate replay')
    else:
        save_tensor(path,{k:atoms[k] for k in ('mu','scale')})
        c.immutable(side,dict(passed=True,scope_id=scope['id'],sha256=c.sha(path),full_contract_sha256=_CONFIG['contract_sha']))
    loaded['coordinate_descriptor']=dict(path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side))
    c.immutable(directory/'risk-audit.json',dict(loaded['audit'],full_contract_sha256=_CONFIG['contract_sha']))
    return loaded,time.perf_counter()-start

def basis(scope,loaded,seed):
    _scope(scope);start=time.perf_counter();real=loaded['real_reference'];key=(scope['id'],seed)
    if key in _BASIS:
        d=_BASIS[key]
        c.event(operation='full_reused_pilot_basis_open',scope_id=scope['id'],path=d['basis_path'],
            numerical=True,data_scope='accepted-basis',source_query_reads=0,H_reads=0,query_pre_reads=0)
        value=torch.load(c.checked(c.ROOT/d['basis_path'],d['basis_sha256'],'exact accepted pilot basis'),map_location='cuda',weights_only=True)
        c.require(value['seed']==seed and value['rank']==d['rank'],'same accepted pilot seed/rank')
        audit=local_basis.audit(real['x'],real['mass'],value)
        record={k:d[k] for k in ('basis_path','basis_sha256','basis_metadata_path','basis_metadata_sha256')}
        record.update(reused_pilot_basis=True)
    else:
        path=FULL/'scopes'/scope['id']/'basis'/f'seed{seed}.pt';side=path.with_suffix('.json')
        if c.fs(side).exists():
            md=c.read(side);c.require(md['full_contract_sha256']==_CONFIG['contract_sha'],'same full basis contract')
            value=torch.load(c.checked(path,md['sha256'],'own accepted full basis'),map_location='cuda',weights_only=True)
            audit=local_basis.audit(real['x'],real['mass'],value)
        else:
            value=local_basis.fit(real['x'],real['mass'],seed,guard=c.guard)
            audit=local_basis.audit(real['x'],real['mass'],value);save_tensor(path,value)
            c.immutable(side,dict(passed=True,scope_id=scope['id'],seed=seed,rank=value['rank'],k=value['k'],
                sha256=c.sha(path),parameter_path=c.rel(path),audit=audit,full_contract_sha256=_CONFIG['contract_sha'],
                reference_rows=192,source_sha256=_CONFIG['source']['source_sha256']))
        record=dict(basis_path=c.rel(path),basis_sha256=c.sha(path),basis_metadata_path=c.rel(side),basis_metadata_sha256=c.sha(side),reused_pilot_basis=False)
    c.require(value.get('synthetic_only') is False and value['reference_rows']==192,'real same-scope gate basis')
    record.update(rank=value['rank'],seed=seed,scope_id=scope['id'])
    return value,record,audit,time.perf_counter()-start

def _entry(scope,arm,seed,kappa,path,side,marker,metadata,*,new_fit=False,reused_pilot=False):
    audit=metadata['risk_audit'];log=metadata['optimizer']
    return dict(scope_id=scope['id'],level='source',arm=arm,seed=seed,kappa=kappa,
        readout='OFF' if kappa==0 else 'LOCAL',accepted=True,full_authorized=True,new_fit=new_fit,reused_pilot=reused_pilot,
        original_full_new_fit=bool(metadata.get('new_fit',False)),zero_rank_alias=bool(kappa and metadata.get('basis_record',{}).get('rank')==0),
        inherited_original_new_fit=bool(metadata.get('inherited_original_new_fit',False)),
        inherited_original_full_new_fit=bool(metadata.get('inherited_original_full_new_fit',False)),
        original_reused_scientific=metadata.get('original_reused_scientific'),
        origin_source=metadata.get('origin_source'),
        path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side),complete_path=c.rel(marker),
        risk_fingerprint=metadata['risk_fingerprint'],material_risk_fingerprint=metadata['material_risk_fingerprint'],
        risk_audit=audit,eta=metadata['eta'],optimizer_seconds=float(log.get('seconds',0.)),
        lbfgs_updates=int(log.get('lbfgs_updates',0)),newton_updates=int(log.get('newton_updates',0)),
        function_evaluations=int(log.get('function_evaluations',0)),coordinate_descriptor=metadata['coordinate_descriptor'],
        **{k:v for k,v in metadata.get('basis_record',{}).items() if k not in ('scope_id','seed')})

def off(scope,loaded,arm):
    _scope(scope);data=loaded['risks'][arm];d=loaded['lr_references'][arm]['metadata'];state=loaded['lr_references'][arm]['state']
    material=fingerprint(data);features=data['x'].new_empty((len(data['x']),0))
    audit=_audit(state,data,features,.0025)
    c.require(abs(audit['objective']-d['expected_objective'])<1e-10 and material==d['risk_fingerprint'],
        'exact original OFF ordered risk and objective')
    path=c.ROOT/d['path'];side=FULL/'scopes'/scope['id']/'models'/(arm+'-OFF.json');marker=side.with_suffix('.complete.json')
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],level='source',arm=arm,seed=0,kappa=0,eta=0.,
        readout='OFF',risk_fingerprint=material,material_risk_fingerprint=material,risk_audit=audit,
        optimizer=dict(audit,seconds=0.,lbfgs_updates=0,newton_updates=0,function_evaluations=0),
        parameter_path=d['path'],sha256=d['sha256'],original_metadata_path=d['metadata_path'],original_metadata_sha256=d['metadata_sha256'],
        original_expected_objective=d['expected_objective'],coordinate_descriptor=loaded['coordinate_descriptor'],
        full_contract_sha256=_CONFIG['contract_sha'],full_source_authorized=True,new_fit=False,exact_historical_alias=True,
        source_sha256=_CONFIG['source']['source_sha256'],tau=0.,lambda_x=.0025,bias_regularized=False)
    c.immutable(side,metadata)
    if not c.fs(marker).exists():c.seal(marker,[path,side,c.ROOT/d['metadata_path'],FULL/'contract.json'],
        scope_id=scope['id'],arm=arm,seed=0,kappa=0,source_only=True,risk_fingerprint=material,full_contract_sha256=_CONFIG['contract_sha'])
    else:c.verify_receipt(marker)
    return _entry(scope,arm,0,0,path,side,marker,metadata)

def fit_one(scope,job,loaded):
    _scope(scope);arm,seed,kappa=job['arm'],job['seed'],job['kappa'];eta=.0025*kappa
    data=job['data'];features=job['features'];b=job['basis_record'];material=job['material_fp']
    risk=local_fingerprint(material,b['basis_sha256'],eta)
    directory=FULL/'scopes'/scope['id']/'models';name=f'{arm}-seed{seed}-k{kappa}'
    path=directory/(name+'.pt');side=path.with_suffix('.json');marker=path.with_suffix('.complete.json')
    new_fit=False;reused=False;inherited=None
    if c.fs(marker).exists():
        receipt=c.verify_receipt(marker);metadata=c.read(side)
        c.require(receipt['full_contract_sha256']==_CONFIG['contract_sha'] and metadata['risk_fingerprint']==risk,
            'same full contract and local ordered objective on resume')
        path=c.ROOT/metadata['parameter_path'];state=torch.load(c.checked(path,metadata['sha256'],'own full candidate resume'),map_location='cuda',weights_only=True)
        audit=_audit(state,data,features,eta);c.require(abs(audit['objective']-metadata['risk_audit']['objective'])<1e-10,'own candidate original objective replay')
        return _entry(scope,arm,seed,kappa,path,side,marker,metadata,new_fit=False,reused_pilot=metadata['reused_pilot'])
    key=(scope['id'],arm,seed,kappa)
    if key in _PILOT:
        old=_PILOT[key]
        c.require(old['risk_fingerprint']==risk and old['material_risk_fingerprint']==material,'exact pilot full mathematical risk and basis bytes')
        path=c.ROOT/old['path']
        c.event(operation='full_pilot_candidate_parameter_open',scope_id=scope['id'],path=old['path'],
            numerical=True,data_scope='model-parameters',source_query_reads=0,H_reads=0,query_pre_reads=0)
        state=torch.load(c.checked(path,old['sha256'],'same accepted pilot candidate'),map_location='cuda',weights_only=True)
        _coordinates(state,loaded['atoms']);audit=_audit(state,data,features,eta)
        c.require(abs(audit['objective']-old['risk_audit']['objective'])<1e-10,'pilot objective independently replays under full risk')
        prior=c.auth_json(c.ROOT/old['metadata_path'],old['metadata_sha256'],'pilot optimizer origin')
        log=prior['optimizer'];reused=True
        origin=old.get('reuse_origin','pilot')
        inherited=dict(reuse_origin=origin,scope_id=old['scope_id'],arm=old['arm'],
            seed=int(old['seed']),kappa=int(old['kappa']),
            inherited_original_new_fit=bool(old.get('original_full_new_fit',old.get('new_fit',False))),
            inherited_original_full_new_fit=bool(old.get('original_full_new_fit',False)) if origin=='stopped-full' else False,
            prior_source_sha256=prior.get('source_sha256'),prior_contract_sha256=prior.get('full_contract_sha256'),
            prior_parameter_path=old['path'],prior_parameter_sha256=old['sha256'],
            prior_metadata_path=old['metadata_path'],prior_metadata_sha256=old['metadata_sha256'],
            prior_complete_path=old['complete_path'],prior_complete_sha256=c.sha(c.ROOT/old['complete_path']),
            current_new_fit=False,old_stops_and_endpoints_unchanged=True)
    elif features.shape[1]==0:
        state=loaded['lr_references'][arm]['state'];d=loaded['lr_references'][arm]['metadata'];path=c.ROOT/d['path']
        audit=_audit(state,data,features,eta)
        log=dict(audit,seconds=0.,lbfgs_updates=0,newton_updates=0,function_evaluations=0,alias_zero_rank=True)
    else:
        state,log=_HEAD.fit(data['x'],data['y'],data['mass'],features,eta,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,**kw))
        audit=_audit(state,data,features,eta);state=dict(state,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale'])
        save_tensor(path,state);new_fit=True
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],level='source',arm=arm,seed=seed,kappa=kappa,eta=eta,
        readout='LOCAL',risk_fingerprint=risk,material_risk_fingerprint=material,risk_audit=audit,optimizer=log,
        parameter_path=c.rel(path),sha256=c.sha(path),basis_record=b,coordinate_descriptor=loaded['coordinate_descriptor'],
        full_contract_sha256=_CONFIG['contract_sha'],full_source_authorized=True,new_fit=new_fit,reused_pilot=reused,
        source_sha256=_CONFIG['source']['source_sha256'],tau=0.,lambda_x=.0025,bias_regularized=False,
        training_rows=len(data['x']),dimensions=167+features.shape[1],
        same_target_runtime_certificate=_RUNTIME_CERTIFICATE,
        inherited_original_new_fit=False if inherited is None else inherited['inherited_original_new_fit'],
        inherited_original_full_new_fit=False if inherited is None else inherited['inherited_original_full_new_fit'],
        original_reused_scientific=inherited,
        origin_source=None if inherited is None else dict(path=inherited['prior_metadata_path'],
            sha256=inherited['prior_metadata_sha256'],source_sha256=inherited['prior_source_sha256']))
    c.immutable(side,metadata)
    files=[path,side,c.ROOT/b['basis_path'],c.ROOT/b['basis_metadata_path'],FULL/'contract.json']
    if reused:files.extend([c.ROOT/_PILOT[key]['complete_path'],c.ROOT/_PILOT[key]['metadata_path']])
    c.seal(marker,files,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,source_only=True,
        risk_fingerprint=risk,full_contract_sha256=_CONFIG['contract_sha'])
    return _entry(scope,arm,seed,kappa,path,side,marker,metadata,new_fit=new_fit,reused_pilot=reused)
