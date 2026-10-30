"""Finish the fixed RBD1 matrix with exact pilot reuse before any H read."""
from common import *
import gc
import assets,features,solver,pilot,full_contract

def counts():
    rows=[];roleids=[];diags=[]
    for r in common_contract_roles():
        p=OUT/'fits'/r['id']/'complete.json'
        if fs(p).exists():
            meta=read(p);require(meta['scientific_fits']==24,'RBD1 fixed complete role');roleids.append(r['id'])
            rows.extend(read(p.parent/'registry.json')['endpoints'])
        if fs(OUT/'diagnostics'/r['id']/'complete.json').exists():diags.append(r['id'])
    return dict(scientific_fits=len(rows),roles=len(roleids),diagnostic_roles=len(diags),role_ids=roleids,diagnostic_role_ids=diags)
def common_contract_roles():return contract()['roles']

def forecast():
    c=counts();summary=read(OUT/'engineering/pilot-summary.json');remaining_by={}
    numerical=0.
    for item in summary['per_cell_cost']:
        completed=sum(1 for rid in c['role_ids'] for _ in SEEDS)
        remain=180-completed;require(remain>=0,'RBD1 remaining fits nonnegative')
        remaining_by[item['material']+'::'+item['rule']]=remain;numerical+=remain*item['max_seconds']
    olddiag=[read(p)['seconds'] for p in (OUT/'stages').glob('*.json') if read(p)['stage']=='pilot_role_diagnostics']
    diag=(60-c['diagnostic_roles'])*max(olddiag);remaining=1.25*(numerical+diag+1800.)
    value=dict(passed=True,counts=c,remaining_fits=1440-c['scientific_fits'],remaining_by_cell=remaining_by,
        numerical_seconds=numerical,diagnostic_seconds=diag,other_allowance_seconds=1800.,safety_multiplier=1.25,
        remaining_seconds=remaining,activity_seconds=activity(),conservative_total_seconds=activity()+remaining,
        gate_seconds=5760.,hard_seconds=7200.,within_gate=activity()+remaining<=5760.,serial_worst_no_concurrency_discount=True)
    write(OUT/'full/forecast-latest.json',value);return value

def audit_entries(r,p,entries):
    require(len(entries)==24 and {(e['material'],e['rule'],int(e['seed'])) for e in entries}=={
        (m,q,s) for m in TRAIN_MATERIALS for q in RULES for s in SEEDS},'RBD1 cached role exact 24 endpoints')
    logs=[]
    for e in entries:
        guard();path=ROOT/e['path'];checked(path,e['sha256'],'RBD1 cached scientific state');side=ROOT/e['metadata_path'];meta=read(side)
        require(meta['sha256']==e['sha256'] and meta['optimizer']['accepted'],'RBD1 cached accepted metadata')
        m,rule,seed=e['material'],e['rule'],int(e['seed']);d=p['materials'][m];lr=p['endpoints'][(m,0)];k=float(p['endpoint_meta'][(m,seed)]['kappa'])
        fp=hashlib.sha256((d['fingerprint']+p['endpoint_entries'][(m,0)]['sha256']+str(seed)+str(k)+rule+str(p['t'])).encode()).hexdigest()
        require(meta['fingerprint']==e['fingerprint']==fp,'RBD1 full cached ordered exact training signature')
        with fs(path).open('rb') as h:state=torch.load(h,map_location=device(),weights_only=True)
        require(torch.equal(state['mu'],p['mu']) and torch.equal(state['scale'],p['scale']) and
            torch.equal(state['omega'],p['basis']['seedmaps'][str(seed)]['omega']) and state['rule']==rule,'RBD1 cached coordinates and phi')
        phi=features.fourier(d['x'],p['basis'],seed);_,_,a=solver.audit_rule(rule,state,d,lr,phi,p['t'],k)
        require(a['max_gradient']<=1e-5 and abs(a['objective']-meta['optimizer']['objective'])<1e-10,'RBD1 cached original free-risk replay')
        logs.append(dict(role_id=r['id'],material=m,rule=rule,seed=seed,path=e['path'],objective=a['objective'],max_gradient=a['max_gradient']))
    return logs

def fit_one(r,p,spec):
    m,rule,seed=spec;d=p['materials'][m];lr=p['endpoints'][(m,0)];phi=features.fourier(d['x'],p['basis'],seed)
    k=float(p['endpoint_meta'][(m,seed)]['kappa']);path=OUT/'fits'/r['id']/m/rule/('seed-'+str(seed)+'.pt')
    require(not fs(path).exists(),'RBD1 partial endpoint requires explicit compatible recovery')
    context=dict(role_id=r['id'],material=m,rule=rule,seed=seed,scope='full-scientific',engineering=None)
    fp=hashlib.sha256((d['fingerprint']+p['endpoint_entries'][(m,0)]['sha256']+str(seed)+str(k)+rule+str(p['t'])).encode()).hexdigest()
    admission();state,log=solver.fit_rule(rule,d,lr,phi,p['t'],k,context)
    state.update(mu=p['mu'],scale=p['scale'],omega=p['basis']['seedmaps'][str(seed)]['omega'],h=p['basis']['h'],seed=seed,kappa_old=k,rule=rule,material=m)
    _,_,a=solver.audit_rule(rule,state,d,lr,phi,p['t'],k)
    require(a['max_gradient']<=1e-5 and abs(a['objective']-log['objective'])<1e-10,'RBD1 full original free-risk replay')
    put(path,state,**context,fingerprint=fp,t=p['t'],kappa_old=k,optimizer=log,training_material_fingerprint=d['fingerprint'],
        old_LR_path=p['endpoint_entries'][(m,0)]['path'],old_LR_sha256=p['endpoint_entries'][(m,0)]['sha256'],
        basis_path=rel(PSD/'materials'/r['id']/'basis.pt'),basis_sha256=sha(PSD/'materials'/r['id']/'basis.pt'),
        actual_H_reads=0,target_U_training_numeric_reads=0,full_execution=True)
    return dict(role_id=r['id'],material=m,rule=rule,seed=seed,path=rel(path),sha256=sha(path),metadata_path=rel(path.with_suffix('.json')),
        metadata_sha256=sha(path.with_suffix('.json')),fingerprint=fp,log=log)

def run(clock):
    import diagnostics
    cfg=full_contract.contract();reuse=[]
    for r in cfg['roles']:
        f=forecast();require(f['within_gate'],'RBD1 conservative full forecast exceeds 5760 seconds')
        with clock.phase('full_role_diagnostics',role_id=r['id']):
            p=assets.load_role(r);diagnostics.run_role(r,p)
        with clock.phase('full_role_fits',role_id=r['id']):
            marker=OUT/'fits'/r['id']/'complete.json'
            if fs(marker).exists():
                sealed(marker);entries=read(marker.parent/'registry.json')['endpoints'];reuse.extend(audit_entries(r,p,entries))
            else:
                specs=[(m,q,s) for m in TRAIN_MATERIALS for q in RULES for s in SEEDS]
                entries=pilot.parallel(specs,lambda spec:fit_one(r,p,spec),4);files=[]
                for e in entries:files.extend([ROOT/e['path'],ROOT/e['metadata_path']])
                rp=marker.parent/'registry.json';write(rp,dict(passed=True,role_id=r['id'],endpoints=entries));files.append(rp)
                seal(marker,files,role_id=r['id'],scientific_fits=24,H_reads=0,target_U_training_numeric_reads=0,full_execution=True)
        progress('full_role_complete',role_id=r['id'],counts=counts());del p;gc.collect();torch.cuda.empty_cache()
    write(OUT/'full/pilot-numerical-reuse.json',dict(passed=True,rows=reuse,reused_scientific_models=144,new_fits=0))
    require(counts()['scientific_fits']==1440 and len(reuse)==144,'RBD1 complete new+reused scientific matrix')
    return counts()

def models_barrier():
    cfg=full_contract.contract();files={};registry=[]
    def add(p,expected=None):
        if expected is not None:checked(p,expected,'RBD1 complete global pre-H member')
        files[rel(p)]=sha(p) if expected is None else digest(expected)
    for p,d in contract()['fixed'].items():add(ROOT/p,d)
    for r in cfg['roles']:
        dp=OUT/'diagnostics'/r['id']/'complete.json';di=sealed(dp);require(di['nested_checks']==30 and di['all_nested_qualified'],'RBD1 all 1800 nested gates')
        for p,d in di['files'].items():add(ROOT/p,d)
        add(dp);mp=OUT/'fits'/r['id']/'complete.json';m=sealed(mp);require(m['scientific_fits']==24,'RBD1 complete model role')
        for p,d in m['files'].items():add(ROOT/p,d)
        add(mp)
        for e in read(mp.parent/'registry.json')['endpoints']:
            row={k:e[k] for k in ['role_id','material','rule','seed','path','sha256','metadata_path','fingerprint']}
            row['metadata_sha256']=sha(ROOT/row['metadata_path']);registry.append(row)
    for p in [full_contract.PATH,full_contract.SEAL,OUT/'full/pilot-numerical-reuse.json',OUT/'diagnostics/source-NA.parquet',OUT/'diagnostics/source-scores.parquet',OUT/'diagnostics/source-audits.parquet']:
        add(p)
    require(len(registry)==1440 and len({(e['role_id'],e['material'],e['rule'],e['seed']) for e in registry})==1440,'RBD1 exact new endpoint identity')
    marker=OUT/'full/models-complete.json';write(marker,dict(passed=True,roles=60,new_models=1440,old_endpoints=2400,nested_checks=1800,
        diagnostic_roles=60,new_endpoint_registry=registry,files=files,contract_sha256=sha(full_contract.PATH),
        formulas_frozen=True,all_models_and_formulas_sealed=True,actual_H_reads=0,target_U_training_numeric_reads=0))
    return sealed(marker)
