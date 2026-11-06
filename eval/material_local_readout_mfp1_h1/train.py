"""H1 pilot numerical execution; no held-post or label capability."""
from __future__ import annotations
from io import BytesIO
import hashlib
import time
import torch
import common as c
import convex_head as head
import bounded_hessian
import local_basis
import resource_runtime
import outer_risk_adapter as adapter

ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
POOL=None
CFG=None
CONTRACT_SHA=None


def save(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())


def configure(cfg,contract,execution):
    global POOL,CFG,CONTRACT_SHA
    c.require(contract['authorized_stages']==['P0','P1','P2'] and contract['actual_H_allowed'] is False
        and contract['H_label_allowed'] is False and contract['full_round_authorized'] is False,
        'only independently authorized pilot training, no H')
    for n in ('post_context.py','local_basis.py','convex_head.py','bounded_hessian.py','resource_runtime.py'):
        c.require(execution['files'][n]==cfg['math_code'][n]['sha256'],
            'H1 mathematical/resource files equal the previously certified MFP1 source')
        c.checked(c.CODE/n,execution['files'][n],'unchanged frozen H1 mathematical/runtime source')
    numerical=head.configure(execution['files']['convex_head.py'])
    hessian=bounded_hessian.install(head,guard=c.guard)
    assets=adapter.configure(cfg)
    CFG=cfg;CONTRACT_SHA=c.sha(c.OUT/'contract.json')
    POOL=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**kw:c.progress(stage,**kw))
    return dict(passed=True,numerical=numerical,hessian=hessian,assets=assets,workers=4,streams=4,H_reads=0)


def check(scope):
    c.guard();c.require(CFG is not None and scope['id'] in CFG['pilot_ids']
        and CFG['scope_registry'][scope['id']]==scope,'fixed four pilot outer scopes')
    c.require(c.sha(c.OUT/'contract.json')==CONTRACT_SHA,'immutable H1 pilot contract')


def prepare(scope):
    check(scope);started=time.perf_counter();loaded=adapter.load_scope(scope,CFG)
    atoms=loaded['atoms'];directory=c.OUT/'pilot/scopes'/scope['id'];path=directory/'coordinates.pt';side=path.with_suffix('.json')
    save(path,{k:atoms[k] for k in ('mu','scale')})
    c.immutable(side,dict(passed=True,scope_id=scope['id'],sha256=c.sha(path),contract_sha256=CONTRACT_SHA))
    loaded['coordinate_descriptor']=dict(path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side))
    c.immutable(directory/'risk-audit.json',loaded['audit'])
    return loaded,time.perf_counter()-started


def _descriptor(path,side):
    return dict(path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side))


def _entry(scope,arm,seed,kappa,path,side,complete,metadata):
    e=dict(scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,accepted=True,new_fit=metadata['new_fit'],
        reused=metadata['reused'],complete_path=c.rel(complete),risk_fingerprint=metadata['risk_fingerprint'],
        material_risk_fingerprint=metadata['material_risk_fingerprint'],risk_audit=metadata['risk_audit'],
        expected_objective=metadata['expected_objective'],coordinate_descriptor=metadata['coordinate_descriptor'],
        optimizer_seconds=float(metadata['optimizer'].get('seconds',0)),**_descriptor(path,side))
    if 'basis_descriptor' in metadata:e['basis_descriptor']=metadata['basis_descriptor']
    return e


def off(scope,loaded,arm):
    check(scope);data=loaded['risks'][arm];empty=data['x'].new_empty((len(data['x']),0))
    fp=adapter.fingerprint(data);ref=loaded['lr_references'].get(arm);reused=ref is not None
    directory=c.OUT/'pilot/scopes'/scope['id']/'models';side=directory/(arm+'-OFF.json');marker=side.with_suffix('.complete.json')
    if reused:
        state=ref['state'];origin=ref['metadata'];path=c.ROOT/origin['path']
        audit=head.audit(state,data['x'],data['y'],data['mass'],empty,.0025)
        c.require(fp==origin['risk_fingerprint'] and abs(audit['objective']-origin['expected_objective'])<1e-10,
            'original exact tau0 risk and objective before OFF reuse')
        optimizer=dict(origin.get('historical_optimizer',{}));expected=float(origin['expected_objective'])
    else:
        c.require(arm=='GW','only the explicitly registered GW tau0 baseline gap may require pilot LR fitting')
        state,optimizer=head.fit(data['x'],data['y'],data['mass'],empty,.0025,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,kappa=0,**kw))
        audit=head.audit(state,data['x'],data['y'],data['mass'],empty,.0025)
        expected=float(optimizer['objective']);c.require(abs(expected-audit['objective'])<1e-10,'new hard-LR objective independent replay')
        state=dict(state,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale']);path=directory/(arm+'-OFF.pt');save(path,state)
        origin=None
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,seed=0,kappa=0,readout='OFF',tau=0,
        lambda_x=.0025,bias_regularized=False,eta=0,empty_V_numerical_placeholder_eta=.0025,
        risk_fingerprint=fp,material_risk_fingerprint=fp,risk_audit=audit,optimizer=optimizer,
        expected_objective=expected,parameter_path=c.rel(path),sha256=c.sha(path),
        new_fit=not reused,reused=reused,coordinate_descriptor=loaded['coordinate_descriptor'],origin=origin,
        contract_sha256=CONTRACT_SHA,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    c.immutable(side,metadata);files=[path,side,c.OUT/'contract.json']
    if origin:files.append(c.ROOT/origin['metadata_path'])
    c.seal(marker,files,scope_id=scope['id'],arm=arm,risk_fingerprint=fp,contract_sha256=CONTRACT_SHA,H_reads=0)
    loaded.setdefault('accepted_OFF_states',{})[arm]=state
    return _entry(scope,arm,0,0,path,side,marker,metadata)


def basis(scope,loaded,seed):
    check(scope);t=time.perf_counter();ref=loaded['real_reference']
    c.require(len(ref['x'])==352,'new legal outer real X288/T64 reference')
    value=local_basis.fit(ref['x'],ref['mass'],seed,guard=c.guard)
    audit=local_basis.audit(ref['x'],ref['mass'],value)
    c.require(value['reference_rows']==352 and not value['synthetic_only'],'outer fitted actual-reference basis')
    path=c.OUT/'pilot/scopes'/scope['id']/'basis'/f'seed{seed}.pt';side=path.with_suffix('.json');save(path,value)
    c.immutable(side,dict(passed=True,scope_id=scope['id'],seed=seed,rank=value['rank'],k=value['k'],
        sha256=c.sha(path),audit=audit,reference_rows=352,contract_sha256=CONTRACT_SHA,H_reads=0))
    return value,_descriptor(path,side),time.perf_counter()-t


def local_fingerprint(material,basis_sha,eta):
    return hashlib.sha256(c.data_bytes(dict(original_hard_risk=material,basis_sha256=basis_sha,eta=float(eta),
        objective='MFP1-CE-original-W-L2-local-V-L2-v1',zero_initialization=True))).hexdigest()


def local(scope,job,loaded):
    check(scope);arm=job['arm'];seed=job['seed'];kappa=job['kappa'];data=job['data'];features=job['features'];eta=.0025*kappa
    c.require(kappa in (1,10,100),'selected fixed nonOFF local kappa')
    directory=c.OUT/'pilot/scopes'/scope['id']/'models';name=f'{arm}-seed{seed}-k{kappa}';path=directory/(name+'.pt');side=path.with_suffix('.json');marker=path.with_suffix('.complete.json')
    alias=features.shape[1]==0
    if alias:
        state=loaded['accepted_OFF_states'][arm];audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
        optimizer=dict(audit,seconds=0,zero_rank_alias=True);path=c.ROOT/job['off_entry']['path']
    else:
        state,optimizer=head.fit(data['x'],data['y'],data['mass'],features,eta,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,**kw))
        audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
        state=dict(state,mu=loaded['atoms']['mu'],scale=loaded['atoms']['scale']);save(path,state)
    material=adapter.fingerprint(data);risk=local_fingerprint(material,job['basis_descriptor']['sha256'],eta)
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,readout='LOCAL',tau=0,
        lambda_x=.0025,lambda_local=eta,bias_regularized=False,risk_fingerprint=risk,material_risk_fingerprint=material,
        expected_objective=float(optimizer['objective']),risk_audit=audit,optimizer=optimizer,
        parameter_path=c.rel(path),sha256=c.sha(path),basis_descriptor=job['basis_descriptor'],
        coordinate_descriptor=loaded['coordinate_descriptor'],new_fit=not alias,reused=alias,zero_rank_alias=alias,
        contract_sha256=CONTRACT_SHA,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    c.immutable(side,metadata);b=job['basis_descriptor']
    c.seal(marker,[path,side,c.ROOT/b['path'],c.ROOT/b['metadata_path'],c.OUT/'contract.json'],
        scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,risk_fingerprint=risk,contract_sha256=CONTRACT_SHA,H_reads=0)
    return _entry(scope,arm,seed,kappa,path,side,marker,metadata)


def replay(scope,loaded,jobs,entries):
    """Four fixed serial replays; never save new scientific parameter copies."""
    check(scope);chosen=[j for j in jobs if j['seed']==SEEDS[0]]
    c.require(len(chosen)==4 and all(j['kappa']==1 for j in chosen),'fixed Trojan four-arm k1 serial replay')
    table={(e['arm'],e['seed']):e for e in entries};rows=[]
    for job in chosen:
        c.guard();data=job['data'];features=job['features'];entry=table[job['arm'],job['seed']]
        original=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'accepted parallel pilot head'),map_location='cuda',weights_only=True)
        state,log=head.fit(data['x'],data['y'],data['mass'],features,.0025,guard=c.guard)
        a=head.predict(original,data['x'],features);b=head.predict(state,data['x'],features)
        oe=abs(log['objective']-entry['risk_audit']['objective']);le=float((a-b).abs().max());pe=float((a.softmax(1)-b.softmax(1)).abs().max())
        c.require(oe<1e-10 and le<1e-8 and pe<1e-10,'same-target serial/parallel original objective/logit/probability agreement')
        rows.append(dict(passed=True,arm=job['arm'],scope_id=scope['id'],seed=job['seed'],kappa=1,
            accepted_parameter_path=entry['path'],accepted_parameter_sha256=entry['sha256'],
            objective_error=oe,logit_error=le,probability_error=pe,seconds=log['seconds'],risk_audit=log,
            new_scientific_endpoint=False,H_reads=0))
    return dict(passed=True,replay_count=4,rows=rows,new_scientific_endpoints=0,H_reads=0)


def cleanup(label):
    adapter.clear_cache();return POOL.scope_cleanup(label)


def close():
    return POOL.close() if POOL is not None else dict(passed=True,initialized=False)
