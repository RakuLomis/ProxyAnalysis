"""Full H1 selected-risk fitting/replay; training capabilities never include H.

The mathematical files are byte-identical to the accepted source experiment.
This module only owns typed reuse, immutable wrapping and bounded scheduling.
"""
from __future__ import annotations
from copy import deepcopy
from io import BytesIO
import hashlib
import time
import torch
import common as c
import inventory
import convex_head as head
import bounded_hessian
import local_basis
import resource_runtime
import outer_risk_adapter as adapter

FULL=c.OUT/'full'
ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
CFG=None
CONTRACT_SHA=None
REUSE=None
POOL=None


def save(path,value):
    c.require(not c.fs(path).exists(),'never overwrite an existing numerical artifact')
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())


def configure(cfg,contract,execution,reuse):
    global CFG,CONTRACT_SHA,REUSE,POOL
    c.require(contract['full_round_authorized'] is True and contract['actual_H_allowed'] is False
        and contract['actual_H_pre_allowed'] is False and contract['source_query_pre_allowed'] is False
        and contract['target_U_training_numeric_allowed'] is False,'explicit outer training authority without held/pre capability')
    c.require(contract['hard_seconds']==28800 and contract['forecast_gate_seconds']==23040
        and contract['forecast_mode']=='warning_only','unchanged approved full-round activity policy')
    c.require(set(cfg['allowed_training_scope_ids'])==set(cfg['scope_registry'])
        and len(cfg['allowed_training_scope_ids'])==60 and cfg['full_round_authorized'] is True
        and cfg['actual_H_allowed'] is False,'closed sixty-role training grant')
    for name in ('post_context.py','local_basis.py','convex_head.py','bounded_hessian.py','resource_runtime.py'):
        c.require(execution['files'][name]==cfg['math_code'][name]['sha256'],
            'same byte-identical accepted source mathematical/resource code')
        c.checked(c.CODE/name,execution['files'][name],'unchanged accepted H1 mathematical/resource source')
    c.require(reuse['certificate']==cfg['pilot_reuse_certificate'],'typed prior-pilot reuse certificate')
    numerical=head.configure(execution['files']['convex_head.py'])
    hessian=bounded_hessian.install(head,guard=c.guard)
    assets=adapter.configure(cfg)
    CFG=cfg;CONTRACT_SHA=c.sha(FULL/'contract.json');REUSE=reuse
    c.require(c.read(FULL/'contract.json')==contract,'current closed full contract content')
    POOL=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**kw:c.progress(stage,**kw))
    return dict(passed=True,numerical=numerical,hessian=hessian,assets=assets,
        workers=4,streams=4,pilot_LOCAL_metadata_candidates=39,pilot_OFF_metadata_candidates=16,
        original_coordinate_replay_required=True,H_reads=0)


def check(scope):
    c.guard();c.require(CFG is not None,'full configuration before numerical work')
    inventory.authorize_training_scope(CFG,scope)
    c.require(len(CFG['allowed_training_scope_ids'])==60 and scope['level']==scope['kind']=='outer',
        'registered full outer role only')
    c.require(c.sha(FULL/'contract.json')==CONTRACT_SHA,'immutable full H1 contract')


def _descriptor(path,side):
    return dict(path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side))


def _decode(descriptor,purpose,scope):
    path=c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],purpose)
    c.event(operation='H1_full_accepted_training_artifact_open',scope_id=scope['id'],path=descriptor['path'],
        numerical=True,data_scope='model-parameters',payload_decoded=False,query_reads=0,H_reads=0,
        actual_H_reads=0,source_query_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return torch.load(path,map_location='cuda:0',weights_only=True)


def _coordinate_identity(state,loaded):
    for name in ('mu','scale'):
        if name in state:c.require(torch.equal(state[name],loaded['atoms'][name]),'same original outer '+name+' coordinates')


def prepare(scope):
    check(scope);started=time.perf_counter();loaded=adapter.load_scope(scope,CFG)
    atoms=loaded['atoms'];directory=FULL/'scopes'/scope['id'];path=directory/'coordinates.pt';side=path.with_suffix('.json')
    exists=c.fs(path).exists() or c.fs(side).exists()
    if exists:
        c.require(c.fs(path).exists() and c.fs(side).exists(),'complete existing coordinate pair before recovery')
        md=c.read(side)
        c.require(md['passed'] and md['scope_id']==scope['id'] and md['contract_sha256']==CONTRACT_SHA,
            'same full-role coordinate recovery identity')
        state=_decode(dict(path=c.rel(path),sha256=md['sha256']),'closed existing full coordinates',scope)
        c.require(set(state)=={'mu','scale'} and all(torch.equal(state[k],atoms[k]) for k in state),
            'current risk coordinates exactly replay existing full coordinates')
        del state
    else:
        prior=REUSE['coordinates'].get(scope['id'])
        if prior:
            state=_decode(prior,'accepted pilot coordinate identity replay',scope)
            c.require(set(state)=={'mu','scale'} and all(torch.equal(state[k],atoms[k]) for k in state),
                'outer coordinates unchanged from accepted pilot')
            del state
        save(path,{k:atoms[k] for k in ('mu','scale')})
        c.immutable(side,dict(passed=True,scope_id=scope['id'],sha256=c.sha(path),
            contract_sha256=CONTRACT_SHA,pilot_origin=deepcopy(prior),H_reads=0))
    loaded['coordinate_descriptor']=_descriptor(path,side)
    c.immutable(directory/'risk-audit.json',loaded['audit'])
    return loaded,time.perf_counter()-started


def _entry(scope,arm,seed,kappa,path,side,complete,md):
    e=dict(scope_id=scope['id'],arm=arm,readout=md['readout'],seed=int(seed),kappa=int(kappa),accepted=True,
        new_fit=md['new_fit'],reused=md['reused'],reused_pilot=md.get('reused_pilot',False),
        complete_path=c.rel(complete),risk_fingerprint=md['risk_fingerprint'],
        material_risk_fingerprint=md['material_risk_fingerprint'],risk_audit=md['risk_audit'],
        expected_objective=md['expected_objective'],coordinate_descriptor=md['coordinate_descriptor'],
        optimizer_seconds=float(md['optimizer'].get('seconds',0)),contract_sha256=CONTRACT_SHA,
        fit_performed_now=False,**_descriptor(path,side))
    if 'basis_descriptor' in md:e['basis_descriptor']=md['basis_descriptor']
    if 'origin' in md:e['origin']=md['origin']
    if 'zero_rank_alias' in md:e['zero_rank_alias']=md['zero_rank_alias']
    return e


def _audit(state,data,features,eta,expected):
    audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
    c.require(abs(audit['objective']-float(expected))<1e-10,'accepted original risk objective independent replay')
    return audit


def _existing(scope,arm,seed,kappa,side,marker,data,features,eta,risk,material,loaded,bdesc=None):
    if not(c.fs(side).exists() or c.fs(marker).exists()):return None
    c.require(c.fs(side).exists() and c.fs(marker).exists(),'partial current endpoint requires explicit recovery, never overwrite')
    done=c.verify_receipt(marker);md=c.read(side)
    c.require(md['passed'] and md['accepted'] and md['contract_sha256']==CONTRACT_SHA
        and md['scope_id']==scope['id'] and md['arm']==arm and md['seed']==seed and md['kappa']==kappa
        and md['risk_fingerprint']==risk and md['material_risk_fingerprint']==material
        and done['files'].get(c.rel(side))==c.sha(side),'same closed current endpoint identity')
    if bdesc:c.require(md['basis_descriptor']==bdesc,'same immutable basis on endpoint recovery')
    c.require(md['coordinate_descriptor']==loaded['coordinate_descriptor'],'same current coordinate wrapper')
    state=_decode(dict(path=md['parameter_path'],sha256=md['sha256']),'accepted full endpoint recovery',scope)
    _coordinate_identity(state,loaded);audit=_audit(state,data,features,eta,md['expected_objective'])
    path=c.ROOT/md['parameter_path'];entry=_entry(scope,arm,seed,kappa,path,side,marker,md)
    entry.update(resumed_closed_endpoint=True,loaded_replay_audit=audit)
    return state,entry


def _prior_model(scope,prior,data,features,eta,risk,material,loaded):
    md=c.auth_json(c.ROOT/prior['metadata_path'],prior['metadata_sha256'],'accepted pilot same-risk sidecar')
    c.require(prior.get('prior_metadata_qualified') is True and md['accepted']
        and md['risk_fingerprint']==risk and md['material_risk_fingerprint']==material,
        'prior pilot endpoint exact original risk/basis and selected candidate')
    state=_decode(prior,'accepted pilot endpoint for original-coordinate replay',scope)
    _coordinate_identity(state,loaded)
    audit=_audit(state,data,features,eta,md['expected_objective'])
    return state,audit,md


def _write_endpoint(scope,arm,seed,kappa,path,side,marker,metadata,extras=()):
    c.immutable(side,metadata)
    files=[path,side,FULL/'contract.json']+[c.ROOT/metadata['coordinate_descriptor'][k] for k in ('path','metadata_path')]
    files.extend(extras)
    origin=metadata.get('origin')
    if origin:
        for key in ('metadata_path','complete_path'):
            if origin.get(key):files.append(c.ROOT/origin[key])
    c.seal(marker,list(dict.fromkeys(files)),scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,
        risk_fingerprint=metadata['risk_fingerprint'],contract_sha256=CONTRACT_SHA,H_reads=0)
    return _entry(scope,arm,seed,kappa,path,side,marker,metadata)


def off(scope,loaded,arm):
    check(scope);c.require(arm in ARMS,'registered risk');data=loaded['risks'][arm]
    features=data['x'].new_empty((len(data['x']),0));fp=adapter.fingerprint(data)
    directory=FULL/'scopes'/scope['id']/'models';side=directory/(arm+'-OFF.json');marker=side.with_suffix('.complete.json')
    old=_existing(scope,arm,0,0,side,marker,data,features,.0025,fp,fp,loaded)
    if old:
        state,entry=old;loaded.setdefault('accepted_OFF_states',{})[arm]=state;return entry
    prior=REUSE['off'].get((scope['id'],arm));reference=loaded['lr_references'].get(arm)
    performed=False
    if prior:
        state,audit,pmd=_prior_model(scope,prior,data,features,.0025,fp,fp,loaded)
        path=c.ROOT/prior['path'];optimizer=deepcopy(pmd['optimizer']);expected=float(pmd['expected_objective'])
        origin=dict(prior,original_pilot_new_fit=bool(pmd['new_fit']),same_scientific_endpoint=True)
    elif reference is not None:
        state=reference['state'];origin=deepcopy(reference['metadata']);path=c.ROOT/origin['path']
        c.require(origin['risk_fingerprint']==fp,'historical tau0 OFF risk fingerprint')
        _coordinate_identity(state,loaded);expected=float(origin['expected_objective'])
        audit=_audit(state,data,features,.0025,expected);optimizer=deepcopy(origin.get('historical_optimizer',{}))
    else:
        c.require(arm=='GW','only independently registered GW tau0 OFF gap may be fitted')
        state,optimizer=head.fit(data['x'],data['y'],data['mass'],features,.0025,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,kappa=0,**kw))
        expected=float(optimizer['objective']);audit=_audit(state,data,features,.0025,expected)
        state=dict(state,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale']);path=directory/(arm+'-OFF.pt')
        save(path,state);origin=None;performed=True
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,seed=0,kappa=0,readout='OFF',tau=0,
        lambda_x=.0025,bias_regularized=False,eta=0,empty_V_numerical_placeholder_eta=.0025,
        risk_fingerprint=fp,material_risk_fingerprint=fp,risk_audit=audit,optimizer=optimizer,
        expected_objective=expected,parameter_path=c.rel(path),sha256=c.sha(path),new_fit=performed,
        reused=not performed,reused_pilot=prior is not None,origin=origin,
        coordinate_descriptor=loaded['coordinate_descriptor'],contract_sha256=CONTRACT_SHA,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    entry=_write_endpoint(scope,arm,0,0,path,side,marker,metadata)
    entry['fit_performed_now']=performed
    loaded.setdefault('accepted_OFF_states',{})[arm]=state
    return entry


def basis(scope,loaded,seed):
    check(scope);c.require(seed in SEEDS,'three pre-registered frequency/gating seeds');started=time.perf_counter()
    ref=loaded['real_reference'];c.require(len(ref['x'])==352,'exact source288/target-C64 real gate reference')
    directory=FULL/'scopes'/scope['id']/'basis';side=directory/f'seed{seed}.json';marker=side.with_suffix('.complete.json')
    prior=REUSE['bases'].get((scope['id'],seed))
    if c.fs(side).exists() or c.fs(marker).exists():
        c.require(c.fs(side).exists() and c.fs(marker).exists(),'closed existing basis pair, no overwrite')
        done=c.verify_receipt(marker);md=c.read(side)
        c.require(md['passed'] and md['scope_id']==scope['id'] and md['seed']==seed
            and md['contract_sha256']==CONTRACT_SHA and done['files'].get(c.rel(side))==c.sha(side),
            'same full352 basis metadata recovery')
        path=c.ROOT/md['parameter_path'];value=_decode(dict(path=c.rel(path),sha256=md['sha256']),'closed full basis',scope)
        local_basis.audit(ref['x'],ref['mass'],value)
        return value,_descriptor(path,side),time.perf_counter()-started
    if prior:
        value=_decode(prior,'accepted pilot352 basis exact replay',scope);path=c.ROOT/prior['path']
    else:
        value=local_basis.fit(ref['x'],ref['mass'],seed,guard=c.guard);path=directory/f'seed{seed}.pt';save(path,value)
    audit=local_basis.audit(ref['x'],ref['mass'],value)
    c.require(value['reference_rows']==352 and not value['synthetic_only'],'actual outer352 basis, not source192 basis')
    md=dict(passed=True,scope_id=scope['id'],seed=seed,rank=value['rank'],k=value['k'],
        parameter_path=c.rel(path),sha256=c.sha(path),audit=audit,reference_rows=352,
        contract_sha256=CONTRACT_SHA,pilot_origin=deepcopy(prior),new_basis_fit=prior is None,H_reads=0)
    c.immutable(side,md);files=[path,side,FULL/'contract.json']
    if prior:files.append(c.ROOT/prior['metadata_path'])
    c.seal(marker,files,scope_id=scope['id'],seed=seed,contract_sha256=CONTRACT_SHA,H_reads=0)
    return value,_descriptor(path,side),time.perf_counter()-started


def local_fingerprint(material,basis_sha,eta):
    return hashlib.sha256(c.data_bytes(dict(original_hard_risk=material,basis_sha256=basis_sha,eta=float(eta),
        objective='MFP1-CE-original-W-L2-local-V-L2-v1',zero_initialization=True))).hexdigest()


def local(scope,job,loaded):
    check(scope);arm=job['arm'];seed=int(job['seed']);kappa=int(job['kappa']);data=job['data'];features=job['features']
    group=str(scope['outer'])+'/'+scope['target'];c.require(arm in ARMS and seed in SEEDS
        and kappa in (1,10,100) and CFG['local_choices'][group][arm]==kappa,'fixed selected outer local risk/seed/kappa')
    eta=.0025*kappa;material=adapter.fingerprint(data);bdesc=job['basis_descriptor']
    risk=local_fingerprint(material,bdesc['sha256'],eta)
    directory=FULL/'scopes'/scope['id']/'models';name=f'{arm}-seed{seed}-k{kappa}'
    side=directory/(name+'.json');marker=side.with_suffix('.complete.json')
    old=_existing(scope,arm,seed,kappa,side,marker,data,features,eta,risk,material,loaded,bdesc)
    if old:return old[1]
    prior=REUSE['candidates'].get((scope['id'],arm,seed,kappa));alias=features.shape[1]==0;performed=False
    if prior:
        state,audit,pmd=_prior_model(scope,prior,data,features,eta,risk,material,loaded)
        path=c.ROOT/prior['path'];optimizer=deepcopy(pmd['optimizer']);expected=float(pmd['expected_objective'])
        origin=dict(prior,original_pilot_new_fit=bool(pmd['new_fit']),same_scientific_endpoint=True)
    elif alias:
        state=loaded['accepted_OFF_states'][arm];audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
        optimizer=dict(audit,seconds=0,zero_rank_alias=True);path=c.ROOT/job['off_entry']['path']
        expected=float(audit['objective']);origin=deepcopy(job['off_entry'])
    else:
        state,optimizer=head.fit(data['x'],data['y'],data['mass'],features,eta,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,**kw))
        expected=float(optimizer['objective']);audit=_audit(state,data,features,eta,expected)
        state=dict(state,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale']);path=directory/(name+'.pt')
        save(path,state);origin=None;performed=True
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,readout='LOCAL',tau=0,
        lambda_x=.0025,lambda_local=eta,bias_regularized=False,risk_fingerprint=risk,material_risk_fingerprint=material,
        expected_objective=expected,risk_audit=audit,optimizer=optimizer,parameter_path=c.rel(path),sha256=c.sha(path),
        basis_descriptor=bdesc,coordinate_descriptor=loaded['coordinate_descriptor'],new_fit=performed,
        reused=not performed,reused_pilot=prior is not None,zero_rank_alias=alias,origin=origin,
        contract_sha256=CONTRACT_SHA,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    entry=_write_endpoint(scope,arm,seed,kappa,path,side,marker,metadata,
        extras=[c.ROOT/bdesc[k] for k in ('path','metadata_path')])
    entry['fit_performed_now']=performed
    return entry


def validate_registry(cfg,local,off):
    """Metadata-only global scientific-key and original-gate completeness proof."""
    expected_off={(s['id'],a,0,0) for s in cfg['scopes'] for a in ARMS}
    expected_local={(s['id'],a,seed,int(cfg['local_choices'][str(s['outer'])+'/'+s['target']][a]))
        for s in cfg['scopes'] for a in ARMS for seed in SEEDS
        if cfg['local_choices'][str(s['outer'])+'/'+s['target']][a]!=0}
    c.require(len(expected_off)==240 and len(expected_local)==441,'frozen240OFF/441selectedLOCAL')
    keys=lambda rows:{(e['scope_id'],e['arm'],int(e['seed']),int(e['kappa'])) for e in rows}
    c.require(len(local)==441 and keys(local)==expected_local and len(off)==240 and keys(off)==expected_off,
        'all sixty roles have exact selected local and OFF records, no duplicates or missing roles')
    bases=set();coords=set()
    for e in local+off:
        a=e['risk_audit'];c.require(e['accepted'] and a['accepted'] and a['max_gradient']<=1e-5
            and a['objective_replay_error']<1e-10 and a['gradient_replay_error']<1e-10,
            'all global endpoints retain the original full-coordinate numerical gates')
        c.require(e['contract_sha256']==CONTRACT_SHA,'same final full contract for every wrapped endpoint')
        coords.add(e['coordinate_descriptor']['path'])
        if e['kappa']!=0:bases.add((e['scope_id'],e['seed'],e['basis_descriptor']['path']))
    c.require(len(coords)==60 and len(bases)==153,'sixty coordinate scopes and153 selected local bases')
    return dict(passed=True,LOCAL_scientific_definitions=441,OFF_scientific_definitions=240,
        physical_scientific_definitions=681,coordinate_scopes=60,basis_count=153,
        selected_LOCAL_pilot_reuses=sum(bool(e.get('reused_pilot')) for e in local),
        OFF_pilot_reuses=sum(bool(e.get('reused_pilot')) for e in off),
        LOCAL_full_new_fits=sum(bool(e['new_fit']) for e in local),OFF_full_new_fits=sum(bool(e['new_fit']) for e in off),
        original_coordinate_gates_unchanged=True,metadata_only=True,H_reads=0)


def cleanup(label):
    adapter.clear_cache();return POOL.scope_cleanup(label)


def close():
    return POOL.close() if POOL is not None else dict(passed=True,initialized=False)
