"""PCV1 fixed four-role pilot. Never fits a frozen head or reads actual H."""
from common import *
import frozen_adapter
import material
import diagnostics
import numeric

def synthetic():
    import tests_material,tests_runtime,tests_statistics
    result=dict(passed=True,material=tests_material.run(),runtime=tests_runtime.run(),
        diagnostics=diagnostics.synthetic_test(),statistics=tests_statistics.run(),
        H_reads=0,new_actual_LR=0,new_head_fits=0)
    write(OUT/'engineering/synthetic.json',result);return result

def _model_meta(r,arm):return OUT/'models'/r['id']/(arm+'.json')

def fit_role(r):
    directory=OUT/'models'/r['id'];marker=directory/'complete.json'
    if marker.exists():
        m=sealed(marker);require(m['role_id']==r['id'] and m['arms']==9,'Same pilot role complete')
        return m
    started=time.perf_counter()
    with measure('formal_preparation',role_id=r['id'],target=r['target']):
        b,ctx=material.base(r);s=final_scope(r)
        heads=frozen_adapter.load_heads(r,s);ep=frozen_adapter.load_error_pack(r,s)
        require(torch.equal(ep['mu'],b['mu']) and torch.equal(ep['scale'],b['scale']),
            'Formal frozen head outputs use exact original PP coordinates')
        ha=frozen_adapter.audit_heads(r,s,heads,ep)
        pp=b['P_full'];theta=torch.cat([pp['weight'],pp['bias'][:,None]],1);d=b['datasets']['P']
        _,_,oldrisk=numeric.audit(theta,d['x'],d['y'],d['mass'],b['t'])
        meta=read(old_file(PTP/'models'/r['id']/'P-Matched-LR.json','Old PP original risk'))
        require(oldrisk['max_gradient']<=1e-5 and oldrisk['objective_replay_error']<1e-10 and
            oldrisk['gradient_replay_error']<1e-10 and
            abs(oldrisk['objective']-meta['optimizer']['objective'])<1e-10,
            'Old PP original material/risk replay')
    ap=OUT/'frozen-audits'/r['id']/'formal.json'
    write(ap,dict(passed=True,role_id=r['id'],head_replay=ha,old_PP_risk=oldrisk,
        PP_training_fingerprint=ctx['PP_fingerprint'],new_head_fits=0))
    assignment_path=OUT/'assignments'/r['id']/'mapping.pt'
    if not assignment_path.exists():
        put(assignment_path,ctx['assignment'],role_id=r['id'],new_head_fits=0,seed=20261026)
    files=[ap,assignment_path,assignment_path.with_suffix('.json')];records=[]
    for arm in MATERIAL_ARMS:
        admission(30.)
        with measure('final_material',role_id=r['id'],target=r['target'],arm=arm):
            data=material.build(r,arm,heads,b,ctx)
        matdir=OUT/'materials'/r['id'];mp=matdir/(arm+'.json');dp=matdir/(arm+'-diagnostics.pt')
        if not dp.exists():
            put(dp,data['source_diagnostics'],role_id=r['id'],arm=arm,training_only=True)
            write(mp,dict(**data['audit'],role_id=r['id'],t=float(b['t']),
                training_fingerprint=data['training_fingerprint'],source_diagnostics=rel(dp),
                source_diagnostics_sha256=sha(dp),H_reads=0))
        else:
            ma=read(mp);require(ma['training_fingerprint']==data['training_fingerprint'],'Same resumed material')
            checked(dp,ma['source_diagnostics_sha256'],'Accepted source diagnostics')
        p=directory/(arm+'.pt')
        if p.exists():
            old=read(p.with_suffix('.json'));checked(p,old['sha256'],'Previous PCV1 endpoint')
            require(old['training_fingerprint']==data['training_fingerprint'] and old['optimizer']['accepted'],
                'Compatible accepted endpoint')
            model=artifact(p);saved=old['optimizer']
            theta=torch.cat([model['weight'],model['bias'][:,None]],1)
            _,_,replay=numeric.audit(theta,data['x'],data['y'],data['mass'],data['t'])
            require(replay['max_gradient']<=1e-5 and abs(replay['objective']-saved['objective'])<1e-10,
                'Compatible prior endpoint original objective')
        else:
            with measure('final_LR',role_id=r['id'],target=r['target'],arm=arm):
                model,saved=numeric.fit(data['x'],data['y'],data['mass'],data['t'],dict(role_id=r['id'],arm=arm))
            model.update(mu=b['mu'],scale=b['scale'])
            put(p,model,role_id=r['id'],arm=arm,t=float(b['t']),optimizer=saved,
                training_fingerprint=data['training_fingerprint'],material_audit=rel(mp),material_audit_sha256=sha(mp),
                frozen_head_complete_sha256=sha(ROOT/contract()['head_assets'][r['id']][s['id']]['complete_path']))
        meta=read(p.with_suffix('.json'))
        require(meta['optimizer']['accepted'] and meta['optimizer']['max_gradient']<=1e-5 and
            meta['optimizer']['objective_replay_error']<1e-10 and
            meta['optimizer']['gradient_replay_error']<1e-10,'Every new material same NR2 gate')
        files.extend([p,p.with_suffix('.json'),mp,dp,dp.with_suffix('.json')])
        row=dict(meta['optimizer']);row.update(role_id=r['id'],arm=arm);records.append(row)
        progress('P1_LR_complete',role_id=r['id'],arm=arm,models_completed=len(records),models_total=9)
    sp=directory/'training-summary.json';write(sp,dict(passed=True,models=records));files.append(sp)
    seal(marker,files,role_id=r['id'],arms=9,new_LR=9,source_parents=96,H_reads=0,
        seconds=time.perf_counter()-started,new_complete_kernels=0,new_head_fits=0,new_M8_generation=0)
    return read(marker)

def pilot():
    result=[];started=time.perf_counter()
    for index,r in enumerate(pilot_roles(),1):
        admission(120.)
        with measure('formal_role',role_id=r['id'],target=r['target']):
            models=fit_role(r)
        diag=[]
        for s in pilot_scopes(r):
            admission(90.)
            with measure('diagnostic_scope',role_id=r['id'],target=r['target'],scope_kind=s['kind']):
                heads=frozen_adapter.load_heads(r,s)
                audit=frozen_adapter.audit_heads(r,s,heads)
                write(OUT/'frozen-audits'/r['id']/(s['kind']+'-'+str(s['index'])+'.json'),audit)
                diag.append(diagnostics.run_scope(r,s,heads=heads))
        result.append(dict(passed=True,role_id=r['id'],target=r['target'],models=9,
            formal_seconds=models['seconds'],diagnostics=diag,H_reads=0))
        write(OUT/'engineering/pilot-roles.json',dict(passed=index==4,roles=result))
        progress('P1_role_complete',completed=index,total=4,role_id=r['id'])
    write(OUT/'engineering/pilot-roles.json',dict(passed=True,roles=result,seconds=time.perf_counter()-started))
    return result

def independent_replay():
    """Saved-parameter original-risk replay, without fitting any parameter."""
    entries=[];heads=[]
    for r in pilot_roles():
        b,ctx=material.base(r);hs=frozen_adapter.load_heads(r,final_scope(r))
        for arm in MATERIAL_ARMS:
            guard();data=material.build(r,arm,hs,b,ctx);m=artifact(OUT/'models'/r['id']/(arm+'.pt'))
            meta=read(_model_meta(r,arm));theta=torch.cat([m['weight'],m['bias'][:,None]],1)
            _,_,a=numeric.audit(theta,data['x'],data['y'],data['mass'],data['t'])
            require(a['max_gradient']<=1e-5 and a['objective_replay_error']<1e-10 and
                a['gradient_replay_error']<1e-10 and abs(a['objective']-meta['optimizer']['objective'])<1e-10 and
                data['training_fingerprint']==meta['training_fingerprint'],'Saved LR independent replay')
            entries.append(dict(role_id=r['id'],arm=arm,**a))
        for s in [final_scope(r),*pilot_scopes(r)]:
            hs=frozen_adapter.load_heads(r,s);a=frozen_adapter.audit_heads(r,s,hs)
            heads.extend(dict(role_id=r['id'],scope_id=s['id'],**x) for x in a['heads'])
    result=dict(passed=True,models=entries,heads=heads,LR=36,frozen_heads=60,new_LR=0,
        new_head_fits=0,H_reads=0,target_U_training_numeric_reads=0)
    write(OUT/'verification/independent-risk-replay.json',result);return result

def forecast():
    roles=read(OUT/'engineering/pilot-roles.json')['roles']
    logs=[read(_model_meta(r,a)) for r in pilot_roles() for a in MATERIAL_ARMS]
    lr_unit=max(v['optimizer']['seconds'] for v in logs)
    times=[read(p) for p in (OUT/'timings').glob('*.json')]
    def maximum(kind):
        a=[v['seconds'] for v in times if v['kind']==kind]
        require(a,'Missing pilot timing '+kind);return max(a)
    components=dict(remaining_LR=504*lr_unit,remaining_material=504*maximum('final_material'),
        remaining_formal_preparation=56*maximum('formal_preparation'),
        remaining_diagnostics=472*maximum('diagnostic_scope'),
        inventory_H_statistics_report_closeout=900.)
    value=activity()+1.25*sum(components.values())
    budget=math.ceil((value/.8)/900.)*900.
    return dict(already_activity_seconds=activity(),components=components,
        LR_maximum_seconds=lr_unit,safety_multiplier=1.25,conservative_total_seconds=value,
        conservative_remaining_seconds=value-activity(),recommended_full_cumulative_budget_seconds=budget,
        recommended_gate_seconds=.8*budget,scope='Estimate only; full run not authorized',
        full_new_LR=540,completed_LR=36,remaining_LR=504,full_diagnostics=480,completed_diagnostics=8,
        source_cache_compatible=True,new_kernels=0,new_head_fits=0,new_M8_generation=0)

def closeout():
    roledata=read(OUT/'engineering/pilot-roles.json')
    require(roledata['passed'] and len(roledata['roles'])==4,'All four fixed roles completed')
    refs=[];models=[];mat=[]
    for r in pilot_roles():
        m=sealed(OUT/'models'/r['id']/'complete.json');refs.append(OUT/'models'/r['id']/'complete.json')
        for arm in MATERIAL_ARMS:
            model=read(_model_meta(r,arm));models.append(model['optimizer'])
            mat.append(read(OUT/'materials'/r['id']/(arm+'.json')))
        for s in pilot_scopes(r):
            p=diagnostics._directory(r,s)/'complete.json';sealed(p);refs.append(p)
    replay=read(OUT/'verification/independent-risk-replay.json')
    require(replay['passed'] and replay['LR']==36 and len(replay['heads'])==60,'Independent risk replay exact coverage')
    access=[read(p) for p in (OUT/'access-logs').glob('*.json')]
    reads=[x for item in access for x in item['reads']]+list(READS)
    require(not any('H-' in Path(v['path']).name or 'target-U' in v['path'] for v in reads),'No forbidden source access')
    accepted=dict(passed=True,engineering_passed=True,numeric_passed=True,permissions_passed=True,
        roles=4,final_LR=36,frozen_heads_replayed=60,diagnostic_scopes=8,
        max_LR_original_gradient=max(v['max_gradient'] for v in models),
        max_head_original_gradient=max(v['gradient_max'] for v in replay['heads']),
        maximum_material_mean_error=max(v['mean_relative_error'] for v in mat),
        maximum_parent_view_error=max(v['within_parent_difference_error'] for v in mat),
        maximum_centered_correction_error=max(v['centered_correction_error'] for v in mat),
        H_reads=0,H_pre_reads=0,H_post_reads=0,target_U_training_numeric_reads=0,
        new_complete_kernels=0,new_center_Ridge=0,new_head_fits=0,new_M8_generation=0,
        frozen_CMB1_unchanged=True,CMB1_original_stops_preserved=True,source_handoff_gap_retained=True,
        full_experiment_started=False,full_authorization_required=True,forecast=forecast(),
        peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
        activity_seconds_before_report=activity())
    p=OUT/'engineering/acceptance.json';write(p,accepted)
    extras=[OUT/'engineering/pilot-roles.json',OUT/'verification/independent-risk-replay.json',*refs]
    seal(OUT/'engineering/complete.json',[p,*extras],roles=4,LR=36,diagnostic_scopes=8,H_reads=0)
    return accepted
