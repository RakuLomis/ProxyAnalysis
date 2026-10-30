"""Complete fixed PAD1 materials and diagnostics before any actual H input."""
from common import *
import full_contract,workflow,material,frozen_assets,numeric,diagnostics

def endpoint_ok(r,arm):
    p=OUT/'models'/r['id']/(arm+'.pt')
    if not p.exists():return False
    m=read(p.with_suffix('.json'));op=m['optimizer'];a=ROOT/m['material_audit']
    require(m['role_id']==r['id'] and m['arm']==arm and float(m['t'])==float(r['ptp_t'])
        and op['accepted'] and op['max_gradient']<=1e-5 and op['objective_replay_error']<1e-10
        and op['gradient_replay_error']<1e-10,'Same qualified full endpoint')
    checked(p,m['sha256'],'Qualified PAD classifier');checked(a,m['material_audit_sha256'],'Same material audit')
    aa=read(a)
    require(aa['passed'] and aa['training_fingerprint']==m['training_fingerprint'] and aa['C_exact']
        and aa['mean_relative_error']<=1e-10 and aa['within_parent_difference_error']<=1e-10
        and aa['centered_correction_error']<=1e-10 and aa['old_delta_untouched'],'Frozen material invariants')
    require(aa['rows']==(12352 if arm.startswith('MARG-') else 832),'Exact material count')
    hd=ROOT/contract()['head_assets'][r['id']][final_scope(r)['id']]['complete_path']
    require(aa['frozen_head_complete_sha256']==sha(hd),'Same frozen head producer')
    if arm.startswith('MARG-'):
        rr=OUT/'verification'/r['id']/(arm+'-risk.json');require(read(rr)['passed'],'MARG independent risk accepted')
    return True

def diag_ok(r,s):
    p=diagnostics._directory(r,s)/'complete.json'
    if not p.exists():return False
    m=sealed(p);a=read(p.with_name('summary.json'));b=sealed(p.with_name('predictions-complete.json'))
    expected=192 if s['kind']=='content' else 768
    require(m['role_id']==r['id'] and m['scope_id']==s['id'] and a['passed']
        and a['baseline_kind']=='unshifted_M8' and a['parent_cost_rows']==expected
        and a['task_cost_rows']==(192 if s['kind']=='content' else 0)
        and a['H_post_reads']==a['H_pre_reads']==a['target_U_training_numeric_reads']==0
        and a['new_probe_fits']==a['new_head_fits']==a['new_generation']==0
        and b['scope_id']==s['id'],'Complete exact legal-C scope')
    if s['kind']=='content':require(a['probe_reused'] and a['original_probe_risk_recomputed'],'Every content probe original risk verified')
    return True

def counts():
    c=dict(LR=0,standard_LR=0,MARG_LR=0,roles=0,diagnostics=0,content=0,business=0,probes=0)
    for r in contract()['roles']:
        for arm in NEW_ARMS:
            if (OUT/'models'/r['id']/(arm+'.json')).exists():
                c['LR']+=1;c['MARG_LR' if arm.startswith('MARG-') else 'standard_LR']+=1
        if (OUT/'models'/r['id']/'complete.json').exists():c['roles']+=1
        for s in role_scopes(r):
            if s['kind']=='final':continue
            if (diagnostics._directory(r,s)/'complete.json').exists():
                c['diagnostics']+=1;c[s['kind']]+=1
                if s['kind']=='content':c['probes']+=1
    return c

def forecast():
    costs=read(OUT/'engineering/acceptance.json')['unit_costs'];c=counts()
    parts=dict(remaining_standard_LR=(1980-c['standard_LR'])*costs['standard_LR'],
        remaining_MARG_LR=(180-c['MARG_LR'])*costs['MARG_LR'],
        remaining_standard_material=(1980-c['standard_LR'])*costs['standard_material'],
        remaining_MARG_material=(180-c['MARG_LR'])*costs['MARG_material'],
        remaining_MARG_verification=(180-c['MARG_LR'])*costs['MARG_risk_verification'],
        formal_preparation=(60-c['roles'])*costs['formal_preparation'],
        remaining_content_diagnostics=(240-c['content'])*costs['diagnostic_content'],
        remaining_business_diagnostics=(240-c['business'])*costs['diagnostic_business'],
        authentication_H_statistics_reporting_closeout=900.)
    estimate=activity()+1.25*sum(parts.values())
    result=dict(passed=estimate<=13680.,activity_seconds=activity(),counts=c,components=parts,
        safety_multiplier=1.25,conservative_total_seconds=estimate,gate_seconds=13680.,hard_seconds=17100.,pilot_maxima_frozen=True)
    write(OUT/'full/forecast-latest.json',result)
    if not result['passed']:raise BudgetStop('PAD conservative total exceeds confirmed 3.8-hour gate')
    return result

def reuse():
    p=OUT/'full/reuse-complete.json'
    if p.exists():return sealed(p)
    audit=OUT/'verification/independent-pilot-complete.json';a=read(audit)
    require(a['passed'] and a['models']==36 and a['diagnostic_scopes']==8,'Independent finite pilot verified')
    files=[audit,OUT/'pilot-completion.json',OUT/'engineering/complete.json',OUT/'manifests/assignments-complete.json']
    for k,v in a['files'].items():checked(ROOT/k,v,'Pilot reuse audit member')
    for r in pilot_roles():
        for h in HEAD_KINDS:
            for pfx in ['REP1','MIX01','MARG']:require(endpoint_ok(r,pfx+'-'+h),'All pilot endpoints compatible')
        files.append(OUT/'models'/r['id']/'pilot-complete.json')
        for s in pilot_scopes(r):
            require(diag_ok(r,s),'All pilot diagnostics compatible');files.append(diagnostics._directory(r,s)/'complete.json')
    seal(p,files,LR=36,diagnostics=8,new_fits=0,contract_sha256=sha(full_contract.PATH),H_reads=0)
    return read(p)

def fit_role(r):
    marker=OUT/'models'/r['id']/'complete.json'
    if marker.exists():
        m=sealed(marker);require(m['role_id']==r['id'] and m['arms']==36,'Same complete role');return m
    with measure('full_formal_preparation',role_id=r['id']):
        b,ctx=frozen_assets.base(r);heads=frozen_assets.heads(r,final_scope(r));assign=workflow._assignment(r,ctx)
        info={h:frozen_assets.head_info(heads['P-'+h],ctx) for h in HEAD_KINDS}
        oldchecks=[]
        for arm in ['PP',*[f'ID-{h}' for h in HEAD_KINDS]]:
            d=b['datasets']['P'] if arm=='PP' else material.build(r,arm,b,ctx,info[arm[3:]],assign)
            fp=d['fingerprint'] if arm=='PP' else d['training_fingerprint'];model,meta=frozen_assets.endpoint(r,arm)
            require(fp==meta['training_fingerprint'],'All reused ID/PP exact material')
            _,_,rr=numeric.audit(torch.cat([model['weight'],model['bias'][:,None]],1),d['x'],d['y'],d['mass'],b['t'])
            require(rr['max_gradient']<=1e-5 and abs(rr['objective']-meta['optimizer']['objective'])<1e-10,'Frozen original endpoint risk')
            oldchecks.append(dict(arm=arm,**rr))
    files=[];logs=[]
    for h in HEAD_KINDS:
        for policy in POLICIES:
            guard();admission(120.);arm=policy+'-'+h;p=marker.parent/(arm+'.pt')
            with measure('full_material_MARG' if policy=='MARG' else 'full_material_standard',role_id=r['id'],arm=arm):
                data=material.build(r,arm,b,ctx,info[h],assign)
            ap=OUT/'materials'/r['id']/(arm+'.json')
            if ap.exists():
                require(read(ap)['training_fingerprint']==data['training_fingerprint'],'Same saved material fingerprint')
            else:
                write(ap,{**data['audit'],'role_id':r['id'],'arm':arm,'t':float(b['t']),
                    'training_fingerprint':data['training_fingerprint'],
                    'frozen_head_complete_sha256':sha(ROOT/contract()['head_assets'][r['id']][final_scope(r)['id']]['complete_path'])})
            if policy=='MARG':
                vp=OUT/'verification'/r['id']/(arm+'-risk.json')
                if not vp.exists():
                    import tests_material
                    with measure('full_MARG_risk_verification',role_id=r['id'],arm=arm):
                        rr=tests_material.risk_replay(data['x'],data['y'],data['mass'],b['t'])
                    write(vp,rr)
                require(read(vp)['passed'],'Independent MARG risk');files.append(vp)
            if p.exists():
                require(endpoint_ok(r,arm),'Existing endpoint qualification')
                model=artifact(p);saved=read(p.with_suffix('.json'))['optimizer']
            else:
                with measure('full_LR_MARG' if policy=='MARG' else 'full_LR_standard',role_id=r['id'],arm=arm):
                    model,saved=numeric.fit(data['x'],data['y'],data['mass'],b['t'],dict(role_id=r['id'],arm=arm))
                model.update(mu=b['mu'],scale=b['scale'])
                put(p,model,role_id=r['id'],arm=arm,t=float(b['t']),optimizer=saved,
                    training_fingerprint=data['training_fingerprint'],material_audit=rel(ap),material_audit_sha256=sha(ap))
            _,_,replay=numeric.audit(torch.cat([model['weight'],model['bias'][:,None]],1),data['x'],data['y'],data['mass'],b['t'])
            require(replay['max_gradient']<=1e-5 and abs(replay['objective']-saved['objective'])<1e-10,'All saved models original risk replay')
            logs.append({**saved,'arm':arm,'replay':replay});files.extend([p,p.with_suffix('.json'),ap])
            progress('full_LR_complete',role_id=r['id'],arm=arm,completed=len(logs),total=36)
    log=marker.parent/'full-risk-replay.json';write(log,dict(passed=True,role_id=r['id'],old_endpoints=oldchecks,models=logs));files.append(log)
    seal(marker,files,role_id=r['id'],arms=36,new_LR=36,H_reads=0,new_head_fits=0,new_generation=0)
    return read(marker)

def all_roles(clock):
    for index,r in enumerate(contract()['roles'],1):
        if not (OUT/'models'/r['id']/'complete.json').exists():
            with clock.phase('Full_role_models',role_id=r['id']):fit_role(r)
        else:sealed(OUT/'models'/r['id']/'complete.json')
        for s in role_scopes(r):
            if s['kind']=='final' or diag_ok(r,s):continue
            admission(30.)
            with clock.phase('Full_legal_C_scope',role_id=r['id'],scope_id=s['id']):
                with measure('full_diagnostic_'+s['kind'],role_id=r['id'],scope_id=s['id']):
                    diagnostics.run_scope(r,s,replay_probe_risk=True,oracle=True)
                require(diag_ok(r,s),'New scope qualification')
        progress('full_role_complete',completed=index,total=60,role_id=r['id']);forecast()

def models_barrier():
    marker=OUT/'full/models-complete.json'
    if marker.exists():return sealed(marker)
    drefs=[];prefs=[];dt=tt=0;cfg=full_contract.contract()
    for r in cfg['roles']:
        for s in role_scopes(r):
            if s['kind']=='final':continue
            require(diag_ok(r,s),'All diagnostic scopes before H')
            p=diagnostics._directory(r,s)/'complete.json';summary=p.with_name('summary.json');a=read(summary)
            drefs.extend([p,summary,p.with_name('predictions-complete.json')]);dt+=a['parent_cost_rows'];tt+=a['task_cost_rows']
            if s['kind']=='content':prefs.append(p.with_name('probe-audit.json'))
    require(len(drefs)==1440 and len(prefs)==240 and dt==230400 and tt==46080,'Exact complete diagnostic coverage')
    dp=OUT/'full/diagnostics-complete.json';pp=OUT/'full/probes-complete.json'
    if not dp.exists():seal(dp,drefs,roles=60,scopes=480,content=240,business=240,parent_cost_rows=dt,task_cost_rows=tt,new_head_fits=0,H_reads=0)
    if not pp.exists():seal(pp,prefs,roles=60,scopes=240,probes=240,new_fits=0,original_risk_recomputed=True,H_reads=0)
    files=[dp,pp,OUT/'manifests/assignments-complete.json'];registry=[]
    for r in cfg['roles']:
        require((OUT/'models'/r['id']/'complete.json').exists(),'All formal roles complete')
        files.append(OUT/'models'/r['id']/'complete.json')
        for arm in ARMS:
            if arm in NEW_ARMS:
                require(endpoint_ok(r,arm),'All2160 classifiers qualified')
                p=OUT/'models'/r['id']/(arm+'.pt');meta=p.with_suffix('.json');digest=read(meta)['sha256']
            else:
                e=cfg['reuse_endpoints'][r['id']][arm];p=ROOT/e['path'];meta=ROOT/e['metadata'];digest=e['sha256']
                checked(p,digest,'Frozen old endpoint before H')
            files.extend([p,meta]);registry.append(dict(role_id=r['id'],arm=arm,path=rel(p),sha256=digest,metadata=rel(meta)))
        for p in [GBD/'materials'/r['id']/'bundle.pt',GBD/'materials'/r['id']/'bundle.json']:
            checked(p,cfg['fixed'][rel(p)],'RR frozen original coordinates');files.append(p)
    require(len(registry)==2580,'Complete43-rule endpoint registry')
    seal(marker,files,roles=60,arms=43,endpoints=2580,trained_classifiers=2160,reused=420,endpoint_registry=registry,
        diagnostic_scopes=480,probe_scopes=240,new_head_fits=0,new_generation=0,H_reads=0,H_pre_reads=0,
        target_U_training_numeric_reads=0,contract_sha256=sha(full_contract.PATH))
    return read(marker)
