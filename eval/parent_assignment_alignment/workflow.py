"""PAD1 P0/P1 finite engineering matrix only; actual H capabilities absent."""
from common import *
import assignment,material,frozen_assets,numeric,diagnostics

def make_assignments():
    cfg=contract();files=[];total=0
    for i,r in enumerate(cfg['roles'],1):
        guard();path=ROOT/cfg['member_paths'][r['id']]
        old_file(path,'Authenticated PP member-only metadata')
        cols=['parent_token','source_deployment','content_id','business_label','class_id','view','role_id','material']
        frame=ds.dataset(path).to_table(columns=cols,filter=ds.field('class_id').isin(r['missing'])).to_pandas()
        require(len(frame)==768 and set(frame.role_id)=={r['id']} and set(frame.material)=={'P'},'Exact source U member rows')
        require(not set(frame.content_id)&set(r['validation_contents']),'No H metadata in training parents')
        u=frame.sort_values(['parent_token','view']).drop_duplicates('parent_token').reset_index(drop=True)
        meta=pd.DataFrame(dict(parent_token=u.parent_token,protocol=u.source_deployment,
            content_id=u.content_id,class_id=u.class_id,label_id=u.business_label))
        require(len(meta)==96 and frame.groupby('parent_token').size().eq(8).all(),'Original 96 parents')
        mass=torch.full((96,),1/288,dtype=torch.float64)
        value=assignment.build(r,meta,mass);directory=OUT/'assignments'/r['id'];p=directory/'mapping.pt'
        payload=dict(**value,parent_meta=meta.to_dict('records'),parent_mass=mass)
        if not p.exists():put(p,payload,role_id=r['id'],metadata_only=True)
        else:
            old=artifact(p);require(canonical(old['audit'])==canonical(value['audit']),'Identical metadata mapping on recovery')
        rows=[]
        for policy,donors in value['donors'].items():
            for recipient,j in enumerate(donors.tolist()):
                rows.append(dict(role_id=r['id'],policy=policy,recipient=meta.iloc[recipient].parent_token,
                    donor=meta.iloc[int(j)].parent_token,content_id=meta.iloc[recipient].content_id,
                    donor_content=meta.iloc[int(j)].content_id,source_deployment=meta.iloc[recipient].protocol,
                    class_id=int(meta.iloc[recipient].class_id)))
        for block in value['marg_groups']:
            for recipient in block.tolist():
                for j in block.tolist():
                    rows.append(dict(role_id=r['id'],policy='MARG',recipient=meta.iloc[recipient].parent_token,
                        donor=meta.iloc[j].parent_token,content_id=meta.iloc[recipient].content_id,
                        donor_content=meta.iloc[j].content_id,source_deployment=meta.iloc[recipient].protocol,
                        class_id=int(meta.iloc[recipient].class_id)))
        table=directory/'assignment-manifest.parquet';marker=directory/'complete.json'
        if not marker.exists():
            save(pd.DataFrame(rows),table);seal(marker,[p,p.with_suffix('.json'),table],role_id=r['id'],parents=96,
                REP=3,MIX=8,MARG=True,metadata_only=True,score_dependent=False)
        else:sealed(marker)
        files.append(marker);total+=len(rows)
        audit_read(path,'PAD1 source-parent assignment metadata only',role_id=r['id'],columns=cols,rows=768,side='metadata')
        if i%10==0:progress('P0_assignment_metadata',completed=i,total=60)
    p=OUT/'manifests/assignments-complete.json'
    if not p.exists():seal(p,files,roles=60,metadata_rows=total,heads_share_mapping=True,new_fits=0)
    write(OUT/'manifests/P0-complete.json',dict(passed=True,roles=60,reused_endpoints=420,
        diagnostics=480,probes=240,assignment_roles=60,H_reads=0,new_fits=0))

def synthetic():
    import tests_material,tests_statistics,report
    result=dict(passed=True,materials=tests_material.run(),statistics=tests_statistics.run(),
        alignment=diagnostics.synthetic_test(),report=report.synthetic(),new_actual_LR=0,H_reads=0)
    write(OUT/'engineering/synthetic.json',result);return result

def _assignment(r,ctx):
    saved=artifact(OUT/'assignments'/r['id']/'mapping.pt')
    require(pd.DataFrame(saved['parent_meta']).parent_token.tolist()==ctx['meta'].parent_token.tolist(),'Numeric parent order equals metadata seal')
    fresh=assignment.build(r,ctx['meta'],ctx['parent_mass'])
    require(canonical(saved['audit'])==canonical(fresh['audit']),'Numeric assignment exact metadata replay')
    return fresh

def _data(r,arm,b,ctx,heads,assign):
    h=arm.split('-')[-1];info=frozen_assets.head_info(heads['P-'+h],ctx)
    return material.build(r,arm,b,ctx,info,assign)

def pilot_role(r):
    directory=OUT/'models'/r['id'];marker=directory/'pilot-complete.json'
    if marker.exists():return sealed(marker)
    with measure('formal_preparation',role_id=r['id']):
        b,ctx=frozen_assets.base(r);heads=frozen_assets.heads(r,final_scope(r));assign=_assignment(r,ctx)
        oldchecks=[]
        for arm in ['PP',*[f'ID-{h}' for h in HEAD_KINDS]]:
            if arm=='PP':d=dict(**b['datasets']['P'],t=b['t'],mu=b['mu'],scale=b['scale']);fingerprint=d['fingerprint']
            else:d=_data(r,arm,b,ctx,heads,assign);fingerprint=d['training_fingerprint']
            model,meta=frozen_assets.endpoint(r,arm)
            require(fingerprint==meta['training_fingerprint'],'Exact reused ID/PP material fingerprint')
            theta=torch.cat([model['weight'],model['bias'][:,None]],1)
            _,_,risk=numeric.audit(theta,d['x'],d['y'],d['mass'],b['t'])
            require(risk['max_gradient']<=1e-5 and abs(risk['objective']-meta['optimizer']['objective'])<1e-10,
                'Reused ID/PP original risk')
            oldchecks.append(dict(arm=arm,**risk))
    files=[];logs=[]
    for h in HEAD_KINDS:
        for policy in ['REP1','MIX01','MARG']:
            guard();admission(120.);arm=policy+'-'+h;p=directory/(arm+'.pt')
            with measure('material_'+('MARG' if policy=='MARG' else 'standard'),role_id=r['id'],arm=arm):
                data=_data(r,arm,b,ctx,heads,assign)
            ap=OUT/'materials'/r['id']/(arm+'.json')
            if not ap.exists():write(ap,{**data['audit'],'role_id':r['id'],'arm':arm,'t':float(b['t']),
                'training_fingerprint':data['training_fingerprint'],'frozen_head_complete_sha256':sha(ROOT/contract()['head_assets'][r['id']][final_scope(r)['id']]['complete_path'])})
            else:require(read(ap)['training_fingerprint']==data['training_fingerprint'],'Unchanged resumed material')
            if policy=='MARG':
                import tests_material
                with measure('MARG_risk_verification',role_id=r['id'],arm=arm):
                    rr=tests_material.risk_replay(data['x'],data['y'],data['mass'],b['t'])
                write(OUT/'verification'/r['id']/(arm+'-risk.json'),rr)
            if p.exists():
                model=artifact(p);meta=read(p.with_suffix('.json'));saved=meta['optimizer']
                require(meta['training_fingerprint']==data['training_fingerprint'],'Same accepted training risk')
            else:
                with measure('LR_'+('MARG' if policy=='MARG' else 'standard'),role_id=r['id'],arm=arm):
                    model,saved=numeric.fit(data['x'],data['y'],data['mass'],b['t'],dict(role_id=r['id'],arm=arm))
                model.update(mu=b['mu'],scale=b['scale'])
                put(p,model,role_id=r['id'],arm=arm,t=float(b['t']),optimizer=saved,
                    training_fingerprint=data['training_fingerprint'],material_audit=rel(ap),material_audit_sha256=sha(ap))
            theta=torch.cat([model['weight'],model['bias'][:,None]],1)
            _,_,replay=numeric.audit(theta,data['x'],data['y'],data['mass'],b['t'])
            require(saved['accepted'] and replay['max_gradient']<=1e-5 and
                abs(replay['objective']-saved['objective'])<1e-10,'Saved LR independent original risk')
            logs.append({**saved,'arm':arm,'replay':replay});files.extend([p,p.with_suffix('.json'),ap])
            progress('P1_LR_complete',role_id=r['id'],arm=arm,completed=len(logs),total=9)
    summary=directory/'pilot-risk-replay.json';write(summary,dict(passed=True,old_endpoints=oldchecks,models=logs));files.append(summary)
    seal(marker,files,role_id=r['id'],new_LR=9,old_risk_replays=4,H_reads=0,new_heads=0,new_generation=0)
    return read(marker)

def pilot():
    roles=[]
    for r in pilot_roles():
        with measure('formal_role',role_id=r['id']):pilot_role(r)
        dsumm=[]
        for s in pilot_scopes(r):
            with measure('diagnostic_'+s['kind'],role_id=r['id'],scope_id=s['id']):
                dsumm.append(diagnostics.run_scope(r,s,replay_probe_risk=True,oracle=True))
        roles.append(dict(role_id=r['id'],target=r['target'],models=9,diagnostics=dsumm))
        write(OUT/'engineering/pilot-roles.json',dict(passed=len(roles)==4,roles=roles))
    return roles

def closeout():
    roles=read(OUT/'engineering/pilot-roles.json');require(roles['passed'] and len(roles['roles'])==4,'All fixed pilot roles')
    models=[];audits=[];refs=[]
    for r in pilot_roles():
        p=OUT/'models'/r['id']/'pilot-complete.json';sealed(p);refs.append(p)
        for h in HEAD_KINDS:
            for policy in ['REP1','MIX01','MARG']:
                arm=policy+'-'+h;m=read(p.parent/(arm+'.json'));models.append(m['optimizer'])
                audits.append(read(OUT/'materials'/r['id']/(arm+'.json')))
    times=[read(p) for p in (OUT/'timings').glob('*.json')]
    def maximum(k):
        a=[x['seconds'] for x in times if x['kind']==k];require(a,'Missing timing '+k);return max(a)
    costs=dict(standard_LR=maximum('LR_standard'),MARG_LR=maximum('LR_MARG'),
        standard_material=maximum('material_standard'),MARG_material=maximum('material_MARG'),
        MARG_risk_verification=maximum('MARG_risk_verification'),formal_preparation=maximum('formal_preparation'),
        diagnostic_content=maximum('diagnostic_content'),diagnostic_business=maximum('diagnostic_business'))
    components=dict(remaining_standard_LR=1956*costs['standard_LR'],remaining_MARG_LR=168*costs['MARG_LR'],
        remaining_standard_material=1956*costs['standard_material'],remaining_MARG_material=168*costs['MARG_material'],
        remaining_MARG_verification=168*costs['MARG_risk_verification'],formal_preparation=56*costs['formal_preparation'],
        remaining_content_diagnostics=236*costs['diagnostic_content'],remaining_business_diagnostics=236*costs['diagnostic_business'],
        authentication_H_statistics_reporting_closeout=900.)
    estimate=activity()+1.25*sum(components.values());budget=math.ceil(estimate/.8/900)*900
    reads=[q for p in (OUT/'access-logs').glob('*.json') for q in read(p)['reads']]+list(READS)
    require(not any('H-' in Path(q['path']).name or 'target-U' in q['path'] for q in reads),'No forbidden numerical reads')
    result=dict(passed=True,engineering_passed=True,roles=4,new_LR=36,standard_LR=24,MARG_LR=12,
        reused_ID_PP_risk_replays=16,diagnostic_scopes=8,content_probes_reused=4,new_probes=0,
        max_original_gradient=max(m['max_gradient'] for m in models),
        maximum_objective_replay_error=max(m['objective_replay_error'] for m in models),
        maximum_gradient_replay_error=max(m['gradient_replay_error'] for m in models),
        unit_costs=costs,forecast_components=components,conservative_total_seconds=estimate,safety_multiplier=1.25,
        recommended_full_cumulative_seconds=budget,recommended_gate_seconds=.8*budget,
        candidate_11700_9360_admissible=estimate<=9360,full_authorized=False,full_experiment_started=False,
        full_new_LR=2160,remaining_new_LR=2124,reused_endpoints=420,formal_endpoints=2580,prediction_rows=61920,
        H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,new_heads=0,new_kernel=0,new_M8_generation=0,
        diagnostic_baseline='unshifted_M8',scope_PP_shift_missing=True,old_results_preserved=True,
        activity_seconds_before_report=activity(),peak_allocated_bytes=torch.cuda.max_memory_allocated(),
        peak_reserved_bytes=torch.cuda.max_memory_reserved())
    p=OUT/'engineering/acceptance.json';write(p,result)
    seal(OUT/'engineering/complete.json',[p,OUT/'engineering/synthetic.json',*refs],new_LR=36,H_reads=0)
    return result
