"""PSD1 complete fixed engineering pilot; actual H has no reader here."""
from common import *
import concurrent.futures
import numeric, features, materials, source_select

def _scalar_frame(rows):
    return pd.DataFrame([{key:value for key,value in row.items()
                          if value is None or isinstance(value,(str,bool,int,float,np.generic))} for row in rows])

def _fingerprint(x,y,mass,mu,scale,t,kappa,seed):
    digest=hashlib.sha256()
    for key,value in [('x',x),('y',y),('mass',mass),('mu',mu),('scale',scale)]:
        digest.update(key.encode()); digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(json.dumps(dict(t=float(t),kappa=kappa,seed=seed),sort_keys=True).encode())
    return digest.hexdigest()

def _model_path(r,arm,seed=None):
    return OUT/'models'/r['id']/(arm+('' if seed is None else '-seed'+str(seed))+'.pt')

def _fit(r,arm,d,p,basis,choice,seed=None):
    kappa=None if seed is None else float(choice)
    x=d['x'] if seed is None else features.map_features(d['x'],basis,seed)
    signature=_fingerprint(x,d['y'],d['mass'],p['mu'],p['scale'],p['t'],kappa,seed)
    path=_model_path(r,arm,seed)
    if path.exists():
        meta=read(path.with_suffix('.json'))
        require(meta['fingerprint']==signature and meta['optimizer']['accepted'], 'PSD1 cached endpoint compatibility')
        state=artifact(path); log=meta['optimizer']
    else:
        admission()
        state,log=numeric.fit(x,d['y'],d['mass'],p['t'],dict(role_id=r['id'],arm=arm,seed=seed,scope='formal-pilot'),kappa)
        state.update(mu=p['mu'],scale=p['scale'])
        if seed is not None:
            state.update(omega=basis['seedmaps'][str(seed)]['omega'],h=basis['h'],seed=int(seed),kappa=kappa,
                         map_version=basis['version'],Fourier_dimensions=64)
        put(path,state,role_id=r['id'],arm=arm,seed=seed,kappa=kappa,t=float(p['t']),
            fingerprint=signature,material_fingerprint=d['fingerprint'],optimizer=log,
            basis_path=rel(OUT/'materials'/r['id']/'basis.pt'),actual_H_reads=0,
            target_U_training_numeric_reads=0)
    theta=torch.cat([state['weight'],state['bias'][:,None]],1)
    _,_,audit=numeric.audit(theta,x,d['y'],d['mass'],p['t'],kappa)
    require(audit['max_gradient']<=1e-5 and abs(audit['objective']-log['objective'])<1e-10,
            'PSD1 saved endpoint independent original-risk replay')
    return dict(role_id=r['id'],arm=arm,seed=seed,kappa=kappa,path=rel(path),sha256=sha(path),
        metadata_path=rel(path.with_suffix('.json')),metadata_sha256=sha(path.with_suffix('.json')),
        reused=False,rows=len(x),dimensions=x.shape[1],fingerprint=signature,**{k:log.get(k) for k in
        ['seconds','cuda_event_seconds','max_gradient','objective','objective_replay_error','gradient_replay_error',
         'lbfgs_updates','newton_updates','function_evaluations','cuda_process_peak_allocated_MiB']}),state,x

def formal_role(r,selection):
    marker=OUT/'models'/r['id']/'complete.json'
    if marker.exists():
        value=sealed(marker); require(value['endpoints']==41,'PSD1 cached 41-endpoint role'); return value
    p=materials.prepare_role(r)
    basis=features.build(p['reference_x'],r['id'])
    directory=OUT/'materials'/r['id']; bp=directory/'basis.pt'
    if not bp.exists():
        put(bp,basis,role_id=r['id'],real_reference_rows=len(p['reference_x']),reference_kind='unadapted-real-post-only')
    else:
        old=artifact(bp)
        require(old['h2']==basis['h2'] and all(torch.equal(old['seedmaps'][str(s)]['omega'],basis['seedmaps'][str(s)]['omega']) for s in SEEDS),
                'PSD1 unchanged shared basis')
    data={name:materials.build_material(r,p,name) for name in BASE_MATERIALS+['RR','S']}
    files=[bp,bp.with_suffix('.json')]; audits=[]
    for name,d in data.items():
        path=directory/(name+'.pt')
        if not path.exists(): put(path,d,role_id=r['id'],material=name,fingerprint=d['fingerprint'],new_generation=0)
        else: require(read(path.with_suffix('.json'))['fingerprint']==d['fingerprint'],'PSD1 material cache fingerprint')
        files.extend([path,path.with_suffix('.json')])
        audit=dict(d.get('audit',{})); audit.update(role_id=r['id'],material=name,rows=len(d['x']))
        audits.append(audit)
    fmap=[features.feature_audit(p['reference_x'],basis,s) for s in SEEDS]
    ap=directory/'audits.json'
    write(ap,dict(passed=True,role_id=r['id'],audits=audits,feature_audits=fmap,
                  h2=basis['h2'],reference_rows=len(p['reference_x']),new_generation=0))
    files.append(ap)
    if r['id']==pilot_roles()[0]['id']:
        checks=[]
        for name in ('P-MARG','R-MARG'):
            checks.append(materials.independent_MARG_risk_replay(r,p,name))
            checks.append(materials.independent_MARG_risk_replay(r,p,name,
                transform=lambda value:features.map_features(value,basis,SEEDS[0]),kappa=.25))
        write(OUT/'engineering/MARG-independent-risk.json',dict(passed=True,checks=checks,
            new_fits=0,actual_H_reads=0,target_U_training_numeric_reads=0))
    if not (directory/'complete.json').exists():
        seal(directory/'complete.json',files,role_id=r['id'],materials=10,reference_rows=352,new_M8=0,new_kernel=0,new_heads=0)
    old=materials.old_endpoints(r,p)
    require(set(old)==set(OLD_LR_ARMS),'PSD1 seven exact historical LR aliases')
    endpoints=[]; rolefiles=[directory/'complete.json']
    for arm in OLD_LR_ARMS:
        e=old[arm]; state=e['state']; replay=e['replay']
        require(replay.get('max_gradient',0.)<=1e-5,'PSD1 reused original gradient')
        certificate=OUT/'reuse'/r['id']/(arm+'.json')
        source=Path(e['source_path'])
        source=source if source.is_absolute() else ROOT/source
        write(certificate,dict(passed=True,role_id=r['id'],arm=arm,source_path=rel(source),
            source_sha256=e['source_sha256'],replay=replay,metadata=e.get('metadata'),
            training_unchanged=True,old_parameters_modified=False))
        endpoints.append(dict(role_id=r['id'],arm=arm,seed=None,kappa=None,reused=True,
            path=rel(source),sha256=e['source_sha256'],reuse_certificate=rel(certificate),
            max_gradient=replay.get('max_gradient'),objective=replay.get('objective')))
        rolefiles.append(certificate)
    choices=selection.get('choices',selection)
    for arm in NEW_LR_ARMS:
        name=arm[:-3]
        entry,_,_=_fit(r,arm,data[name],p,basis,None)
        endpoints.append(entry); rolefiles.extend([ROOT/entry['path'],ROOT/entry['metadata_path']])
    for arm in RFF_ARMS:
        name=arm[:-4]
        kappa=choices['kappa_RR'] if name=='RR' else choices['kappa_S'] if name=='S' else choices['kappa_shared']
        for seed in SEEDS:
            entry,_,_=_fit(r,arm,data[name],p,basis,kappa,seed)
            endpoints.append(entry); rolefiles.extend([ROOT/entry['path'],ROOT/entry['metadata_path']])
    require(len(endpoints)==41 and sum(not e['reused'] for e in endpoints)==34,'PSD1 pilot role endpoint count')
    ep=OUT/'models'/r['id']/'endpoints.json'; write(ep,dict(passed=True,role_id=r['id'],endpoints=endpoints,choices=choices))
    rolefiles.append(ep)
    seal(marker,rolefiles,role_id=r['id'],endpoints=41,new_fits=34,reused=7,choices=choices,
         actual_H_reads=0,target_U_training_numeric_reads=0)
    progress('formal_pilot_role_complete',role_id=r['id'],endpoints=41,new_fits=34)
    return read(marker)

def synthetic():
    import tests_math
    values=tests_math.run_synthetic()
    path=OUT/'engineering/math-tests.json'; write(path,values)
    if hasattr(materials,'synthetic_test'):
        write(OUT/'engineering/material-tests.json',materials.synthetic_test())
    for name in ['H-post.parquet','H-label.parquet','target-U.parquet']:
        try: forbidden(OUT/name)
        except RuntimeError: pass
        else: raise RuntimeError('PSD1 forbidden capability did not reject '+name)
    try: forbidden(ROOT/'outputs/test/packages/heldout-visits/vless/f0.parquet')
    except RuntimeError: pass
    else: raise RuntimeError('PSD1 actual heldout path was not rejected')
    write(OUT/'engineering/permission-tests.json',dict(passed=True,actual_H_reads=0,target_U_training_numeric_reads=0,
            H_name_and_heldout_path_rejected=True))
    write(OUT/'engineering/Newton-probe.json',tests_math.newton_probe())
    return values

def pilot():
    roles=pilot_roles(); require(len(roles)==6,'PSD1 fixed six pilot roles')
    selection=[]
    for r in roles:
        guard(); selection.append(source_select.run_role_selection(r))
    selections=dict(zip([r['id'] for r in roles],selection))
    for r in roles:
        guard(); formal_role(r,selections[r['id']])
    return dict(passed=True,roles=6,source_tasks=12,source_fits=216,formal_new=204,reused=42,endpoints=246,
                H_reads=0,target_U_training_numeric_reads=0)

def source_pilot():
    results={}
    for r in pilot_roles():
        guard()
        with measure('source_role_selection_total',role_id=r['id']):
            results[r['id']]=source_select.run_role_selection(r)
    write(OUT/'engineering/pilot-selection-summary.json',dict(passed=True,roles=6,results=results,
          source_tasks=12,fits=216,query_prediction_rows=5184))
    return results

def formal_pilot():
    results=read(OUT/'engineering/pilot-selection-summary.json')['results']
    for r in pilot_roles():
        guard()
        with measure('formal_role_materials_reuse_and_fit_total',role_id=r['id']):
            formal_role(r,results[r['id']])

def scope_inventory():
    rows=[]
    for r in contract()['roles']:
        for scope in contract()['scope_dag'][r['id']]['heads']:
            if scope['kind']=='final': continue
            rows.append(dict(role_id=r['id'],scope_id=scope['id'],scope_kind=scope['kind'],
                train_contents=len(scope['train_contents']),held_contents=len(scope['held_contents']),
                inherited_baseline_kind='unshifted_M8',
                strict_PP_absolute='NA_no_scope_position_asset',strict_RP_absolute='NA_no_scope_position_asset',
                new_M8=0,new_kernel=0,availability_only=True))
    require(len(rows)==480,'PSD1 480 registered diagnostic scopes')
    save(pd.DataFrame(rows),OUT/'manifests/scope-position-availability.parquet')
    write(OUT/'manifests/scope-position-summary.json',dict(passed=True,scopes=480,
        content=sum(v['scope_kind']=='content' for v in rows),business=sum(v['scope_kind']=='business' for v in rows),
        strict_absolute_metrics_fabricated=False,full_C_shift_used=False,new_M8=0,new_kernel=0,
        note='Existing raw-M8 diagnostics are not certified scope-safe PP/RP absolute coordinates.'))

def throughput():
    """At most 12 real-material replays + one separate synthetic Newton solve."""
    r=pilot_roles()[0]; directory=OUT/'materials'/r['id']; basis=artifact(directory/'basis.pt')
    selection=read(OUT/'selection'/r['id']/'choices.json')
    choice=selection.get('choices',selection)
    specs=[('RR',SEEDS[0],4.),('S',SEEDS[1],1.),('P-ID',SEEDS[2],.25),('R-MARG',SEEDS[0],choice['kappa_shared'])]
    data=[]
    for arm,seed,kappa in specs:
        d=artifact(directory/(arm+'.pt'))
        data.append((arm,features.map_features(d['x'],basis,seed),d['y'],d['mass'],float(d.get('t',r['ptp_t'])),float(kappa)))
    torch.cuda.synchronize(); records=[]; references={}; modes=[]; attempts=[]
    for workers in (1,2,4):
        guard()
        estimated=0. if not modes else max(v['seconds'] for v in modes)*1.5
        admission(estimated)
        started=time.perf_counter()
        def solve(item):
            index,value=item; arm,x,y,mass,t,kappa=value
            attempt=dict(concurrency=workers,case=arm,index=index,status='started'); attempts.append(attempt)
            try:
                stream=torch.cuda.Stream()
                with torch.cuda.stream(stream):
                    state,log=numeric.fit(x,y,mass,t,dict(role_id=r['id'],arm='engineering-'+arm,concurrency=workers),kappa)
                    logits=x@state['weight'].T+state['bias']; logits=logits-logits.mean(1,keepdim=True)
                stream.synchronize(); attempt.update(status='accepted',seconds=log['seconds'])
                return index,logits,log
            except BaseException as exc:
                attempt.update(status='failed',error=str(exc),type=type(exc).__name__); raise
        try:
            if workers==1: results=[solve(item) for item in enumerate(data)]
            else:
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                    results=list(pool.map(solve,enumerate(data)))
            torch.cuda.synchronize(); elapsed=time.perf_counter()-started; eligible=True
            for index,logits,log in results:
                error=0. if workers==1 else float((logits-references[index]).abs().max())
                if workers==1: references[index]=logits.detach().clone()
                eligible=eligible and error<=1e-8
                record=dict(log); record.update(concurrency=workers,case=data[index][0],centered_logit_replay_max=error)
                records.append(record)
            modes.append(dict(concurrency=workers,seconds=elapsed,models=4,models_per_second=4/elapsed,
                              numerical_replay_eligible=eligible))
        except BudgetStop: raise
        except BaseException as exc:
            modes.append(dict(concurrency=workers,seconds=time.perf_counter()-started,models=4,
                              numerical_replay_eligible=False,error=str(exc),type=type(exc).__name__))
            if workers==1:
                write(OUT/'engineering/throughput-attempts.json',dict(attempts=attempts,planned=12)); raise
    eligible=[v for v in modes if v.get('numerical_replay_eligible')]
    require(eligible,'PSD1 no valid throughput mode')
    selected=max(eligible,key=lambda v:v['models_per_second'])['concurrency']
    save(_scalar_frame(records),OUT/'engineering/throughput-fits.parquet')
    value=dict(passed=True,modes=modes,selected_concurrency=selected,engineering_replay_fits=len(attempts),
               planned_replay_fits=12,accepted_replay_fits=sum(v['status']=='accepted' for v in attempts),
               failed_replay_fits=sum(v['status']=='failed' for v in attempts),attempts=attempts,
               synthetic_Newton_fits=1,engineering_fit_cap=16,selection_uses_business_score=False,
               no_science_endpoints_changed=True)
    write(OUT/'engineering/throughput.json',value); return value

def closeout():
    endpoints=[]; sourcefits=[]; sourcefiles=[]; formal=[]; features_rows=[]
    for r in pilot_roles():
        marker=OUT/'models'/r['id']/'complete.json'; m=sealed(marker)
        require(m['endpoints']==41 and m['new_fits']==34 and m['reused']==7,'PSD1 full pilot role coverage')
        formal.append(marker); endpoints.extend(read(marker.parent/'endpoints.json')['endpoints'])
        sm=OUT/'selection'/r['id']/'complete.json'; sealed(sm); sourcefiles.append(sm)
        candidates=read(OUT/'selection'/r['id']/'models-complete.json')['registry']
        require(len(candidates)==36,'PSD1 36 source candidate timing metadata')
        for item in candidates:
            candidate_meta=(ROOT/item['path']).with_suffix('.json'); v=read(candidate_meta)
            sourcefits.append(dict(path=rel(candidate_meta),**v['optimizer']))
        a=read(OUT/'materials'/r['id']/'audits.json')
        features_rows.extend(a['feature_audits'])
    require(len(endpoints)==246 and sum(not e['reused'] for e in endpoints)==204,'PSD1 246 physical pilot endpoints')
    for path in [OUT/'engineering/math-tests.json',OUT/'engineering/permission-tests.json',OUT/'engineering/Newton-probe.json',OUT/'engineering/throughput.json']:
        require(read(path)['passed'],'PSD1 engineering component failed '+path.name)
    newmeta=[read(ROOT/e['metadata_path']) for e in endpoints if not e['reused']]
    logrows=[]
    for m in newmeta:
        row=dict(m['optimizer']); row.update(role_id=m['role_id'],arm=m['arm'],seed=m.get('seed'))
        logrows.append(row)
    source_logrows=sourcefits
    # Selection's own immutable receipts are authoritative for 216 candidates;
    # individual JSON logs are also collected for exact, auditable timing.
    save(_scalar_frame(logrows),OUT/'engineering/formal-fit-timing.parquet')
    if source_logrows: save(_scalar_frame(source_logrows),OUT/'engineering/source-fit-timing.parquet')
    saved=OUT/'engineering/pilot-endpoints.json'; write(saved,dict(passed=True,endpoints=endpoints))
    throughput_result=read(OUT/'engineering/throughput.json')
    for dim in (167,231):
        require(any(m['optimizer']['dimensions']==dim for m in newmeta),'PSD1 both readout dimensions covered')
    def worst(rows,condition):
        values=[float(v['seconds']) for v in rows if condition(v) and v.get('seconds') is not None]
        return max(values) if values else None
    max_standard=worst([m['optimizer'] for m in newmeta],lambda x:x['dimensions']==231 and x['row_count']<10000)
    max_marg=worst([m['optimizer'] for m in newmeta],lambda x:x['dimensions']==231 and x['row_count']>10000)
    max_linear=worst([m['optimizer'] for m in newmeta],lambda x:x['dimensions']==167)
    max_source=worst(source_logrows,lambda x:True)
    require(all(v is not None for v in [max_standard,max_marg,max_linear,max_source]),'PSD1 complete timing classes')
    remaining=dict(source_RFF=1944,formal_standard_RFF=1296,formal_MARG_RFF=324,formal_new_LR=216,
                   reused_LR_certificates=378,source_tasks=108,formal_roles=54)
    numerical_remaining=(remaining['source_RFF']*max_source+remaining['formal_standard_RFF']*max_standard+
                         remaining['formal_MARG_RFF']*max_marg+remaining['formal_new_LR']*max_linear)
    # Account for measured scope initialization, certification, feature mapping,
    # source inference, model writes and original-risk reuse separately.
    total_records=[read(path) for path in (OUT/'timings').glob('*.json')]
    source_overheads=[]; formal_overheads=[]
    for r in pilot_roles():
        rid=r['id']
        source_total=sum(v['seconds'] for v in total_records if v['kind']=='source_role_selection_total' and v['role_id']==rid)
        source_fit=sum(float(v['seconds']) for v in source_logrows if v.get('parent_role_id')==rid)
        formal_total=sum(v['seconds'] for v in total_records if v['kind']=='formal_role_materials_reuse_and_fit_total' and v['role_id']==rid)
        formal_fit=sum(float(v['seconds']) for v in logrows if v['role_id']==rid)
        source_overheads.append(dict(role_id=rid,total=source_total,fit=source_fit,non_fit=max(0.,source_total-source_fit)))
        formal_overheads.append(dict(role_id=rid,total=formal_total,fit=formal_fit,non_fit=max(0.,formal_total-formal_fit)))
    max_source_overhead=max(v['non_fit'] for v in source_overheads)
    max_formal_overhead=max(v['non_fit'] for v in formal_overheads)
    nonfit_remaining=54*(max_source_overhead+max_formal_overhead)
    # Deliberately do not extrapolate perfect concurrency or quote PAD1's time.
    overhead_reserve=1800.
    forecast=activity()+1.25*(numerical_remaining+nonfit_remaining+overhead_reserve)
    value=dict(passed=True,roles=6,source_tasks=12,source_candidate_fits=216,formal_new_fits=204,
        historical_reused=42,endpoints=246,source_prediction_rows=5184,
        scientific_new_fits=420,engineering_replay_fits=throughput_result['engineering_replay_fits'],synthetic_Newton_fits=1,
        actual_H_reads=0,target_U_training_numeric_reads=0,new_M8=0,new_kernel=0,new_heads=0,
        old_results_preserved=True,full_experiment_started=False,full_authorization_required=True,
        selected_concurrency=throughput_result['selected_concurrency'],remaining=remaining,
        per_class_worst_seconds=dict(source_RFF=max_source,standard_RFF=max_standard,MARG_RFF=max_marg,LR=max_linear),
        full_conservative_seconds=forecast,full_numerical_remaining_seconds=numerical_remaining,
        full_nonfit_remaining_seconds=nonfit_remaining,source_role_overheads=source_overheads,formal_role_overheads=formal_overheads,
        overhead_reserve_seconds=overhead_reserve,safety_multiplier=1.25,
        forecast_assumes_serial_execution=True,reference_budget_seconds=28800.,reference_forecast_gate_seconds=23040.,
        reference_eight_hour_gate_passed=forecast<=23040.)
    write(OUT/'engineering/summary.json',value)
    files=[saved,OUT/'engineering/math-tests.json',OUT/'engineering/permission-tests.json',
        OUT/'engineering/Newton-probe.json',OUT/'engineering/throughput.json',OUT/'engineering/summary.json',
        OUT/'engineering/formal-fit-timing.parquet',OUT/'engineering/source-fit-timing.parquet',*formal,*sourcefiles]
    seal(OUT/'engineering/complete.json',files,**{k:v for k,v in value.items() if k!='passed'})
    return value
