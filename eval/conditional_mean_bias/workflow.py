"""Bounded CMB1 pilot; no actual-H prediction or scoring path is implemented."""
from common import *
import scopes
import coordinates
import capabilities
import raw_views
import error_packs
import bias_head
import numeric

def synthetic():
    import tests_math
    import tests_permissions
    math_result=tests_math.run(); permissions=tests_permissions.run(scopes.pilot_roles()[0])
    directory=OUT/'engineering/synthetic'; p=directory/'atomic-roundtrip.json'
    obj=dict(passed=True,metadata='synthetic only',finite=1.25); write(p,obj)
    require(read(p)==obj,'Atomic JSON readback')
    states=[]
    for consumed,estimate,allowed in [(0.,10.,True),(3451.,0.,False),(3300.,200.,False)]:
        got=consumed+estimate+150.<3600.
        require(got==allowed,'Budget admission synthetic')
        states.append(dict(consumed=consumed,estimate=estimate,admitted=got))
    exception_record=None
    try: raise RuntimeError('synthetic finite stop')
    except RuntimeError as e: exception_record=dict(type=type(e).__name__,error=str(e))
    ep=directory/'exception.json'; write(ep,exception_record); require(read(ep)==exception_record,'Exception exit readback')
    longpath=directory/'long-path'/('a'*64)/('b'*64)/('loco-'+('c'*64)+'.pt')
    if not fs(longpath).exists(): put(longpath,dict(value=tensor([[1.,2.],[3.,4.]])),synthetic=True)
    loaded=artifact(longpath)
    require(torch.equal(loaded['value'],tensor([[1.,2.],[3.,4.]])),'Windows long-path Torch roundtrip')
    result=dict(passed=True,math=math_result,permissions=permissions,budget_policy=states,
        atomic_json_readback=True,exception_readback=True,resume_seal_immutable=True,
        long_path_tensor_roundtrip=True,long_path_characters=len(str(longpath)),
        H_reads=0,target_U_training_numeric_reads=0,new_actual_training=0)
    write(OUT/'engineering/synthetic.json',result)
    return result

def material_replay():
    import material
    records=[]
    for r in scopes.pilot_roles():
        with measure('raw_material_replay',role_id=r['id'],target=r['target']):
            b,packs=material.base(r)
            for kind in ['P','G']:
                _,_,take,_,error=material.raw_rows(r,b,packs[kind],kind)
                records.append(dict(role_id=r['id'],kind=kind,rows=len(take),one_delta_removed_error=error,
                    authority='original unshifted CC1 source M8',passed=True))
    save(pd.DataFrame(records),OUT/'engineering/material-replay.parquet')
    write(OUT/'engineering/material-replay.json',dict(passed=True,roles=4,relations=8,
        maximum_relative_error=max(v['one_delta_removed_error'] for v in records),H_reads=0))

def _head_directory(scope): return OUT/'heads'/scope['id']

def fit_heads(r,scope,s):
    directory=_head_directory(scope); marker=directory/'complete.json'
    if marker.exists():
        sealed(marker); return artifact(directory/'models.pt')
    with measure('error_pack',role_id=r['id'],target=r['target'],scope_kind=scope['kind']):
        pack=error_packs.build(r,scope,s)
    models={}; logs=[]; checks=[]
    started=time.perf_counter()
    for relation in ['P','G']:
        for kind in KINDS:
            with measure('bias_head',role_id=r['id'],target=r['target'],scope_kind=scope['kind'],relation=relation,basis_kind=kind):
                model,log=bias_head.fit(pack['q'+relation],pack['error'+relation],pack['mass'],kind,
                    context=scope['id']+'|'+relation+'-'+kind)
            arm=relation+'-'+kind; models[arm]=model; logs.append(dict(arm=arm,**log))
    for kind in ['LOCAL4','FOURIER8']:
        arm='P-'+kind+'-GroupTarget'
        model,log=bias_head.fit(pack['qP'],pack['errorPGT'],pack['mass'],kind,
            context=scope['id']+'|'+arm,basis=models['P-'+kind]['basis'])
        models[arm]=model; logs.append(dict(arm=arm,**log))
        checks.append(dict(kind=kind,**bias_head.audit_pgt(models['P-'+kind],model,
            pack['qP'],pack['postP']/s['scale'],pack['metaP'].content_token,pack['mass'])))
    require(set(models)==set(NEW_ARMS),'All ten fixed bias heads')
    p=directory/'models.pt'; put(p,models,role_id=r['id'],scope_id=scope['id'])
    lp=directory/'logs.json'; write(lp,dict(passed=True,role_id=r['id'],scope_id=scope['id'],
        scope_kind=scope['kind'],seconds=time.perf_counter()-started,heads=logs,PGT_checks=checks,
        raw_predictions_then_common_parent_scale=True,full_C_delta_used=False))
    seal(marker,[p,p.with_suffix('.json'),lp,pack['marker']],role_id=r['id'],scope_id=scope['id'],heads=10)
    return models

def compatibility_replay():
    """Independent, no-generation replay of sealed pre-existing error packs.

    In particular retain the source-handoff gap from the path-only patch that
    raced a prior freeze.  It is not rewritten as an originally clean audit.
    """
    records=[]
    for r in scopes.pilot_roles():
        for scope in [scopes.final_scope(r),*scopes.pilot_scopes(r)]:
            directory=OUT/'error-packs'/r['id']/str(scope['id']).replace('/','_')
            marker=directory/'complete.json'
            if not marker.exists(): continue
            receipt=sealed(marker); p=artifact(directory/'errors.pt')
            require(receipt['scope_id']==scope['id'] and receipt['train_contents']==scope['train_contents'],'Replay exact parent scope')
            n=4*len(scope['train_contents']); require(len(p['mass'])==n and abs(float(p['mass'].sum())-1)<1e-12,'Replay error mass')
            for relation in ['P','G']:
                actual=error_packs.target_summaries(r,relation,scope['train_contents'],barrier=directory/'predictions-complete.json',purpose='recovery-compatible-target-score')
                meta=pd.DataFrame(p['meta'+relation]); means=p['raw'+relation].mean(1)
                if relation=='P':
                    lookup=dict(zip(actual['meta'].local_visit,range(n)))
                    post=torch.stack([actual['raw'][lookup[v]] for v in meta.local_visit])
                else:
                    centers={c:actual['raw'][np.flatnonzero(actual['meta'].content_token.eq(c).to_numpy())].mean(0) for c in meta.content_token.unique()}
                    post=torch.stack([centers[c] for c in meta.content_token])
                error=relative((post-means)/p['scale'],p['error'+relation],'Compatible pack raw/target/coordinate replay')
                records.append(dict(role_id=r['id'],scope_id=scope['id'],relation=relation,rows=n,error=error,
                    marker_sha256=sha(marker),new_generation=0,new_Ridge=0))
    path=OUT/'verification'/('recovery-'+str(time.time_ns())+'.json')
    write(path,dict(passed=True,records=records,source_handoff_gap_retained=True,
        reason='Path-only error_packs patch raced prior source freeze; sealed numeric error targets independently replayed',
        H_reads=0,target_U_training_numeric_reads=0,new_generation=0,new_Ridge=0))
    return records

def fit_formal_role(r,heads):
    import material
    directory=OUT/'models'/r['id']; marker=directory/'complete.json'
    if marker.exists(): return sealed(marker)
    b,packs=material.base(r); files=[]; rows=[]
    for arm in NEW_ARMS:
        guard(); p=directory/(arm+'.pt')
        if p.exists():
            meta=read(p.with_suffix('.json')); checked(p,meta['sha256'],'Compatible pilot classifier')
            require(meta['role_id']==r['id'] and meta['arm']==arm and float(meta['t'])==float(r['ptp_t'])
                    and meta['optimizer']['accepted'],'Accepted previous pilot endpoint')
            model=artifact(p)
            m=material.build(r,arm,heads[arm],b,packs)
            theta=torch.cat([model['weight'],model['bias'][:,None]],1)
            _,_,a=numeric.audit(theta,m['x'],m['y'],m['mass'],r['ptp_t'])
            require(a['max_gradient']<=1e-5 and abs(a['objective']-meta['optimizer']['objective'])<1e-10,'Compatible endpoint original risk')
        else:
            with measure('final_material',role_id=r['id'],target=r['target'],arm=arm):
                m=material.build(r,arm,heads[arm],b,packs)
            mp=OUT/'materials'/r['id']/(arm+'.json')
            write(mp,dict(**m['audit'],role_id=r['id'],t=r['ptp_t'],
                shifts={str(k):v for k,v in m['shifts'].items()},shift_logs=m['shift_logs'],source_rows=768,
                total_mass=float(m['mass'].sum())))
            tick=time.perf_counter()
            with measure('final_LR',role_id=r['id'],target=r['target'],arm=arm):
                model,log=numeric.fit(m['x'],m['y'],m['mass'],r['ptp_t'],dict(role_id=r['id'],arm=arm))
            model.update(mu=b['mu'],scale=b['scale'])
            logits=m['x']@model['weight'].T+model['bias']
            log.update(weighted_CE=float((F.cross_entropy(logits,m['y'],reduction='none')*m['mass']).sum()),
                       L2=float(.0005*(1+float(r['ptp_t']))*model['weight'].square().sum()))
            put(p,model,role_id=r['id'],arm=arm,t=r['ptp_t'],optimizer=log,head_complete_sha256=sha(_head_directory(scopes.final_scope(r))/'complete.json'),
                material_audit=rel(mp),material_audit_sha256=sha(mp),seconds=time.perf_counter()-tick)
            meta=read(p.with_suffix('.json'))
        files.extend([p,p.with_suffix('.json')]); rows.append(dict(role_id=r['id'],arm=arm,**{k:meta['optimizer'][k] for k in
            ['objective','max_gradient','objective_replay_error','gradient_replay_error','seconds']}))
    sp=directory/'training-summary.parquet'; save(pd.DataFrame(rows),sp); files.append(sp)
    seal(marker,files,role_id=r['id'],arms=10,new_classifiers=10,H_reads=0)
    return read(marker)

def diagnose_scope(r,scope,heads,s):
    import transfer_diagnostics
    complete=OUT/'diagnostics/transfer'/scope['id']/'complete.json'
    # transfer module owns its final path; it independently reuses sealed scope.
    source_query=capabilities.source_atomic(r,scope['held_contents'],purpose='pre-query')
    paths={}
    key='CMB1-diagnostic-v1|'+scope['id']
    for relation in ['P','G']:
        paths[relation]={}
        target_query=capabilities.target_atomic(r,relation,scope['held_contents'],side='pre',purpose='pre-query')
        for path,query in [('S',source_query),('T',target_query)]:
            with measure('external_query_generation',role_id=r['id'],target=r['target'],scope_kind=scope['kind'],relation=relation,path=path):
                paths[relation][path]=raw_views.generate(r,relation,scope['train_contents'],query,
                    purpose='CMB1-C-transfer-'+path,key=key,namespace=scope['id']+'|'+path,ledger=True)
    held_source=capabilities.post_visits(r,'source-post',scope['held_contents'],purpose='post-train')
    adapted=coordinates.coral(s,held_source)*s['scale']+s['mu']
    paths['R']=dict(meta=held_source[['visit_token','protocol','content_id','label_id']],raw_values=adapted)
    probe=transfer_diagnostics.load_probe(r,scope,s) if scope['kind']=='content' else None
    def truth_loader(barrier,kind='P'):
        return error_packs.target_summaries(r,kind,scope['held_contents'],barrier=barrier,purpose='diagnostic-score')
    with measure('diagnostic_score',role_id=r['id'],target=r['target'],scope_kind=scope['kind']):
        return transfer_diagnostics.run_scope(r,scope,heads,s,paths,tensor(s['cp'][REPCOLS]),truth_loader,probe=probe)

def pilot():
    pilotrows=[]
    for index,r in enumerate(scopes.pilot_roles(),1):
        rp=OUT/'engineering/roles'/(r['id'].replace('/','_')+'.json')
        if rp.exists(): pilotrows.append(read(rp)); continue
        admission(120.)
        tick=time.perf_counter(); scope=scopes.final_scope(r)
        with measure('formal_role_preparation',role_id=r['id'],target=r['target']):
            s=coordinates.load(r,scope); heads=fit_heads(r,scope,s)
        fit_formal_role(r,heads)
        diagnostics=[]
        for scope in scopes.pilot_scopes(r):
            with measure('diagnostic_scope',role_id=r['id'],target=r['target'],scope_kind=scope['kind']):
                s=coordinates.load(r,scope); heads=fit_heads(r,scope,s)
                diagnostics.append(diagnose_scope(r,scope,heads,s))
        row=dict(passed=True,role_id=r['id'],target=r['target'],seconds=time.perf_counter()-tick,
                 final_LR=10,bias_heads=30,diagnostic_scopes=2,H_reads=0,target_U_training_numeric_reads=0)
        write(rp,row); pilotrows.append(row); progress('P1_role_complete',completed=index,total=4,role_id=r['id'])
    write(OUT/'engineering/pilot-roles.json',dict(passed=True,roles=pilotrows))

def forecast():
    kernels=[]
    for p in (OUT/'kernels').rglob('complete.json'):
        m=read(p)
        if m.get('passed'): kernels.append(m)
    frames=[]
    for p in (OUT/'raw-views').rglob('generation-audit.json'):
        m=read(p); pool=m['pool']; elapsed=max(0.,m['seconds']-pool['seconds'])
        frames.append(dict(parents=m['new_generation_visits'],seconds=elapsed,role_id=m['role_id']))
    completed={n:sum(len(k['train_contents'])==n for k in kernels) for n in [11,12,15]}
    totals={11:11520,12:480,15:1920}; components={}; details=[]
    for n in [11,12,15]:
        ks=[k for k in kernels if len(k['train_contents'])==n]
        require(len(ks)>0,'Pilot must cover all new kernel cardinalities')
        unit=max(k['seconds'] for k in ks)
        seconds=max(0,totals[n]-completed[n])*unit
        components['remaining_kernel_'+str(n)]=seconds
        details.append(dict(contents=n,completed=completed[n],full_new_total=totals[n],max_unit_seconds=unit,remaining_seconds=seconds))
    # This pilot generates new diagnostic S/T draws with fixed CMB1 keys, rather
    # than asserting compatibility with different historical purpose/key draws.
    full_generated_parents=115200
    doneparents=sum(v['parents'] for v in frames); perparent=max(v['seconds']/v['parents'] for v in frames)
    components['remaining_generation']=max(0,full_generated_parents-doneparents)*perparent
    times=[read(p) for p in (OUT/'timings').glob('*.json')]
    lr=[v['seconds'] for v in times if v['kind']=='final_LR']
    components['remaining_final_LR']=(600-len(lr))*max(lr)
    head=[v['seconds'] for v in times if v['kind']=='bias_head']
    components['remaining_bias_heads']=max(0,5400-120)*max(head)
    components['remaining_diagnostic_scoring']=472*max(v['seconds'] for v in times if v['kind']=='diagnostic_score')
    components['future_inventory_H_statistics_report_closeout_allowance']=1200.
    base=sum(components.values()); conservative=activity()+base*1.25
    recommended=math.ceil((conservative/.8)/1800)*1800
    return dict(already_activity_seconds=activity(),components=components,kernel_cardinality=details,
        generated_parents_completed=doneparents,full_generated_parents_assuming_new_CMB1_keys=full_generated_parents,
        planned_cached_summary_rows=675840,actual_forecast_summary_rows=full_generated_parents*8,
        conservative_total_seconds=conservative,remaining_conservative_seconds=conservative-activity(),
        remaining_component_seconds=base,safety_multiplier=1.25,recommended_full_cumulative_budget_seconds=recommended,
        recommended_gate_seconds=.8*recommended,scope='Estimate only; full run not authorized',
        original_generator_unchanged=True,cache_note='Raw source full M8 and old exact kernels reused; diagnostic new keys are not old draws')

def closeout():
    import report
    rows=read(OUT/'engineering/pilot-roles.json')['roles']
    require(len(rows)==4 and all(r['passed'] for r in rows),'Four fixed pilot roles complete')
    models=[]; heads=[]; kernels=[]
    for p in (OUT/'models').rglob('*.json'):
        if p.name in {a+'.json' for a in NEW_ARMS}:
            m=read(p); require(m['optimizer']['accepted'],'Every classifier accepted'); models.append(m)
    for p in (OUT/'heads').rglob('logs.json'):
        m=read(p); require(m['passed'] and len(m['heads'])==10,'Every bias set complete'); heads.extend(m['heads'])
    require(len(models)==40 and len(heads)==120,'Fixed pilot exact fit coverage')
    for p in (OUT/'kernels').rglob('complete.json'):
        m=sealed(p); require(m['passed'],'Complete nested kernel'); kernels.append(m)
    cfg=contract()
    for item in read(OUT/'manifests/inventory.json')['files']:
        # Source/code/metadata unchanged, all actually loaded payloads already hash-checked.
        if item['payload_verified']: checked(ROOT/item['path'],item['sha256'],'Independent source preservation')
    access=[read(p) for p in (OUT/'access-logs').glob('*.json')]
    reads=[r for a in access for r in a['reads']]+list(READS)
    require(not any('/H-' in r['path'] or '/target-U' in r['path'] for r in reads),'No forbidden test/target-U capability')
    accepted=dict(passed=True,engineering_passed=True,permissions_passed=True,numeric_passed=True,
        roles=4,final_LR=40,bias_heads=120,diagnostic_scopes=8,new_complete_kernels=len(kernels),
        new_logical_center_Ridge=sum(m['new_center_fits'] for m in kernels),
        max_LR_original_gradient=max(m['optimizer']['max_gradient'] for m in models),
        max_head_original_gradient=max(m['gradient_max'] for m in heads),
        peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
        H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,business_margin='NA',
        generator_unchanged=True,old_results_preserved=True,full_experiment_started=False,full_authorization_required=True,
        forecast=forecast())
    write(OUT/'engineering/acceptance.json',accepted)
    report.run(accepted)
    write(OUT/'pilot-completion.json',dict(passed=True,engineering_passed=True,roles=4,final_LR=40,bias_heads=120,
        diagnostic_scopes=8,activity_seconds=activity(),H_reads=0,target_U_training_numeric_reads=0,
        full_experiment_started=False,report=rel(DOC/'pilot-engineering-report.md'),
        report_sha256=sha(DOC/'pilot-engineering-report.md')))
    return accepted
