"""Full PSD1 control layer; accepted pilot mathematics is reused unchanged.

Four independent model fits may occupy four CUDA streams. There is no tensor
batching across risks, and each fit preserves its own objective, initialization,
line search and original-coordinate acceptance test. H has no reader here.
"""
from common import *
import concurrent.futures
import common, numeric, features, materials, source_select, workflow
import full_contract

_COUNTS=None
_COUNT_LOCK=threading.RLock()
_TOTAL=dict(source_RFF=2160,formal_standard_RFF=1440,formal_MARG_RFF=360,formal_new_LR=240)


def _scan_counts():
    values={key:0 for key in _TOTAL}; sources=set(); formal=set()
    for path in (OUT/'selection/candidates').rglob('*.json'):
        m=read(path)
        if m.get('optimizer',{}).get('accepted') and fs(path.with_suffix('.pt')).exists():
            values['source_RFF']+=1
    for path in (OUT/'models').rglob('*.json'):
        if path.name in ('complete.json','endpoints.json'): continue
        m=read(path)
        if not m.get('optimizer',{}).get('accepted') or not fs(path.with_suffix('.pt')).exists(): continue
        arm=m['arm']
        key=('formal_new_LR' if arm in NEW_LR_ARMS else
             'formal_MARG_RFF' if arm in ('P-MARG-RFF','R-MARG-RFF') else 'formal_standard_RFF')
        values[key]+=1
    for r in common.contract()['roles']:
        if fs(OUT/'selection'/r['id']/'complete.json').exists(): sources.add(r['id'])
        if fs(OUT/'models'/r['id']/'complete.json').exists(): formal.add(r['id'])
    values.update(source_roles=len(sources),formal_roles=len(formal),
        source_tasks=2*len(sources),reused_LR=7*len(formal),
        source_role_ids=sorted(sources),formal_role_ids=sorted(formal))
    for key,total in _TOTAL.items(): require(0<=values[key]<=total,'PSD1 full bounded endpoint inventory '+key)
    return values


def counts(refresh=False):
    global _COUNTS
    with _COUNT_LOCK:
        if _COUNTS is None or refresh: _COUNTS=_scan_counts()
        result=dict(_COUNTS)
    result.update(scientific_new_fits=sum(result[k] for k in _TOTAL),
        formal_new_fits=sum(result[k] for k in _TOTAL if k!='source_RFF'),
        source_candidate_fits=result['source_RFF'],physical_endpoints=41*result['formal_roles'])
    return result


def _mark(kind,amount=1):
    with _COUNT_LOCK:
        if _COUNTS is not None: _COUNTS[kind]+=amount


def _complete(kind,rid):
    with _COUNT_LOCK:
        if _COUNTS is None: return
        key=kind+'_role_ids'
        if rid not in _COUNTS[key]:
            _COUNTS[key].append(rid); _COUNTS[key].sort(); _COUNTS[kind+'_roles']+=1
            if kind=='source': _COUNTS['source_tasks']+=2
            else: _COUNTS['reused_LR']+=7


def forecast():
    """Frozen serial worst-case estimate; concurrency earns no forecast discount."""
    cfg=full_contract.contract(); c=counts(); e=read(OUT/'engineering/summary.json')
    worst=e['per_class_worst_seconds']; remaining={k:_TOTAL[k]-c[k] for k in _TOTAL}
    require(all(v>=0 for v in remaining.values()),'PSD1 full remaining fits nonnegative')
    numerical=(remaining['source_RFF']*worst['source_RFF']+
        remaining['formal_standard_RFF']*worst['standard_RFF']+
        remaining['formal_MARG_RFF']*worst['MARG_RFF']+remaining['formal_new_LR']*worst['LR'])
    source_roles=60-c['source_roles']; formal_roles=60-c['formal_roles']
    overhead=(source_roles*max(v['non_fit'] for v in e['source_role_overheads'])+
        formal_roles*max(v['non_fit'] for v in e['formal_role_overheads']))
    remainder=1.25*(numerical+overhead+1800.)
    total=activity()+remainder
    value=dict(passed=True,activity_seconds=activity(),counts=c,remaining=remaining,
        remaining_source_roles=source_roles,remaining_formal_roles=formal_roles,
        numerical_remaining_seconds=numerical,role_nonfit_remaining_seconds=overhead,
        overhead_reserve_seconds=1800.,safety_multiplier=1.25,
        remaining_seconds=remainder,conservative_total_seconds=total,full_conservative_seconds=total,
        conservative_gate_seconds=38880.,hard_seconds=48600.,within_gate=total<=38880.,
        forecast_assumes_serial_execution=True,selected_concurrency=4,
        timing_authority=rel(OUT/'engineering/summary.json'),
        timing_authority_sha256=sha(OUT/'engineering/summary.json'))
    write(OUT/'full/forecast-latest.json',value)
    return value


def _forecast_admission():
    value=forecast()
    if not value['within_gate']: raise BudgetStop('PSD1 full frozen conservative forecast exceeds 38880 seconds')
    admission()
    return value


def reuse():
    """Verify all six accepted pilot closures without a new numerical fit."""
    full_contract.contract(); files=[]; rows=[]
    for r in pilot_roles():
        guard(); rid=r['id']
        model=OUT/'models'/rid/'complete.json'; m=sealed(model)
        require(m['endpoints']==41 and m['new_fits']==34 and m['reused']==7,'PSD1 pilot role exact reusable matrix')
        selection=OUT/'selection'/rid/'complete.json'; s=sealed(selection)
        candidates=sealed(selection.parent/'models-complete.json')
        require(s['models']==36 and s['rows']==864 and candidates['models']==36,
            'PSD1 pilot exact source candidate closure')
        material=OUT/'materials'/rid/'complete.json'; sealed(material)
        ep=read(model.parent/'endpoints.json')['endpoints']
        require(len(ep)==41 and len(candidates['registry'])==36,'PSD1 pilot endpoint identity')
        for entry in ep:
            if entry['reused']:
                v=common.contract()['reuse_endpoints'][rid][entry['arm']]
                require(v['sha256']==entry['sha256'] and v['path']==entry['path'],'PSD1 pilot reused original endpoint')
            else:
                meta=read(ROOT/entry['metadata_path']); op=meta['optimizer']
                checked(ROOT/entry['metadata_path'],entry['metadata_sha256'],'PSD1 pilot accepted fit metadata')
                require(op['accepted'] and op['max_gradient']<=1e-5
                    and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
                    'PSD1 pilot original numerical acceptance retained')
        files.extend([model,selection,material,selection.parent/'models-complete.json'])
        rows.append(dict(role_id=rid,formal_new=34,reused=7,source_candidates=36,
            tensors_loaded=0,new_fits=0,original_scientific_receipts_unchanged=True))
    c=counts(refresh=True)
    require(c['source_RFF']>=216 and c['formal_new_fits']>=204 and c['formal_roles']>=6,
        'PSD1 pilot accepted minimum inventory')
    marker=OUT/'full/pilot-reuse-complete.json'
    if not fs(marker).exists():
        seal(marker,files,roles=6,source_candidate_fits=216,formal_new_fits=204,reused=42,
            endpoints=246,rows=rows,metadata_only=True,new_training=0,actual_H_reads=0,
            target_U_training_numeric_reads=0)
    else: sealed(marker)
    return dict(passed=True,roles=6,source_candidate_fits=216,formal_new_fits=204,reused=42,
        endpoints=246,counts=c,new_training=0)


def _parallel(items,solve, *, marg=None):
    """Fixed four-stream policy; at most one expanded MARG fit per batch."""
    ordinary=list(items) if marg is None else [v for v in items if not marg(v)]
    expanded=[] if marg is None else [v for v in items if marg(v)]
    results=[]
    while ordinary or expanded:
        guard(); batch=[]
        if expanded: batch.append(expanded.pop(0))
        while ordinary and len(batch)<4: batch.append(ordinary.pop(0))
        if not batch: continue
        # The reference/material/basis tensors are complete on the main stream
        # before independent model streams consume them.
        torch.cuda.synchronize()
        def one(item):
            stream=torch.cuda.Stream(device=device())
            with torch.cuda.stream(stream): answer=solve(item)
            stream.synchronize()
            return answer
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(batch)) as pool:
            results.extend(list(pool.map(one,batch)))
    return results


def _source_role(r):
    marker=OUT/'selection'/r['id']/'complete.json'
    if fs(marker).exists(): return source_select.run_role_selection(r)
    # Populate the exact original cache, then let the unchanged source selector
    # enforce its original candidate -> predictions -> labels -> choice order.
    numeric.step_backend()
    for s in source_select._registered_parent(r):
        p=source_select.prepare(s,float(r['ptp_t']))
        todo=[(ref,seed,kappa) for ref in source_select.REFS for seed in SEEDS for kappa in KAPPAS]
        def solve(item):
            ref,seed,kappa=item
            path,fitted=source_select._candidate(s,p,ref,seed,kappa,float(r['ptp_t']))
            if fitted: _mark('source_RFF')
            return path
        _parallel(todo,solve)
    result=source_select.run_role_selection(r)
    _complete('source',r['id']); return result


def _fit_full(r,arm,d,p,basis,choice,seed=None):
    """Exact workflow._fit mathematics with truthful full-run context only."""
    kappa=None if seed is None else float(choice)
    x=d['x'] if seed is None else features.map_features(d['x'],basis,seed)
    signature=workflow._fingerprint(x,d['y'],d['mass'],p['mu'],p['scale'],p['t'],kappa,seed)
    path=workflow._model_path(r,arm,seed); fitted=False
    if fs(path).exists():
        meta=read(path.with_suffix('.json'))
        require(meta['fingerprint']==signature and meta['optimizer']['accepted'],'PSD1 full cached endpoint exact compatibility')
        state=artifact(path); log=meta['optimizer']
    else:
        admission()
        state,log=numeric.fit(x,d['y'],d['mass'],p['t'],
            dict(role_id=r['id'],arm=arm,seed=seed,scope='formal-full'),kappa)
        state.update(mu=p['mu'],scale=p['scale'])
        if seed is not None:
            state.update(omega=basis['seedmaps'][str(seed)]['omega'],h=basis['h'],seed=int(seed),
                kappa=kappa,map_version=basis['version'],Fourier_dimensions=64)
        put(path,state,role_id=r['id'],arm=arm,seed=seed,kappa=kappa,t=float(p['t']),
            fingerprint=signature,material_fingerprint=d['fingerprint'],optimizer=log,
            basis_path=rel(OUT/'materials'/r['id']/'basis.pt'),full_execution=True,
            actual_H_reads=0,target_U_training_numeric_reads=0)
        fitted=True
    theta=torch.cat([state['weight'],state['bias'][:,None]],1)
    _,_,audit=numeric.audit(theta,x,d['y'],d['mass'],p['t'],kappa)
    require(audit['max_gradient']<=1e-5 and abs(audit['objective']-log['objective'])<1e-10,
        'PSD1 full saved endpoint independent original-risk replay')
    if fitted:
        _mark('formal_new_LR' if seed is None else 'formal_MARG_RFF'
            if arm in ('P-MARG-RFF','R-MARG-RFF') else 'formal_standard_RFF')
    return dict(role_id=r['id'],arm=arm,seed=seed,kappa=kappa,path=rel(path),sha256=sha(path),
        metadata_path=rel(path.with_suffix('.json')),metadata_sha256=sha(path.with_suffix('.json')),
        reused=False,rows=len(x),dimensions=x.shape[1],fingerprint=signature,
        **{k:log.get(k) for k in ['seconds','cuda_event_seconds','max_gradient','objective',
            'objective_replay_error','gradient_replay_error','lbfgs_updates','newton_updates',
            'function_evaluations','cuda_process_peak_allocated_MiB']})


def _formal_role(r,selection):
    marker=OUT/'models'/r['id']/'complete.json'
    if fs(marker).exists():
        value=sealed(marker); require(value['endpoints']==41,'PSD1 full existing complete role'); return value
    p=materials.prepare_role(r); basis=features.build(p['reference_x'],r['id'])
    directory=OUT/'materials'/r['id']; bp=directory/'basis.pt'
    if not fs(bp).exists(): put(bp,basis,role_id=r['id'],real_reference_rows=len(p['reference_x']),reference_kind='unadapted-real-post-only')
    else:
        old=artifact(bp)
        require(old['h2']==basis['h2'] and all(torch.equal(old['seedmaps'][str(s)]['omega'],
            basis['seedmaps'][str(s)]['omega']) for s in SEEDS),'PSD1 full unchanged shared frozen basis')
    data={name:materials.build_material(r,p,name) for name in BASE_MATERIALS+['RR','S']}
    files=[bp,bp.with_suffix('.json')]; audits=[]
    for name,d in data.items():
        path=directory/(name+'.pt')
        if not fs(path).exists(): put(path,d,role_id=r['id'],material=name,fingerprint=d['fingerprint'],new_generation=0)
        else: require(read(path.with_suffix('.json'))['fingerprint']==d['fingerprint'],'PSD1 full original material cache fingerprint')
        files.extend([path,path.with_suffix('.json')])
        audit=dict(d.get('audit',{})); audit.update(role_id=r['id'],material=name,rows=len(d['x'])); audits.append(audit)
    ap=directory/'audits.json'
    if not fs(ap).exists():
        write(ap,dict(passed=True,role_id=r['id'],audits=audits,
            feature_audits=[features.feature_audit(p['reference_x'],basis,s) for s in SEEDS],
            h2=basis['h2'],reference_rows=len(p['reference_x']),new_generation=0))
    files.append(ap)
    if not fs(directory/'complete.json').exists():
        seal(directory/'complete.json',files,role_id=r['id'],materials=10,reference_rows=352,
            new_M8=0,new_kernel=0,new_heads=0)
    else: sealed(directory/'complete.json')
    old=materials.old_endpoints(r,p); require(set(old)==set(OLD_LR_ARMS),'PSD1 full seven exact LR aliases')
    endpoints=[]; rolefiles=[directory/'complete.json']
    for arm in OLD_LR_ARMS:
        e=old[arm]; replay=e['replay']; require(replay.get('max_gradient',0.)<=1e-5,'PSD1 full reused original gradient')
        certificate=OUT/'reuse'/r['id']/(arm+'.json'); source=Path(e['source_path'])
        if not source.is_absolute(): source=ROOT/source
        if not fs(certificate).exists():
            write(certificate,dict(passed=True,role_id=r['id'],arm=arm,source_path=rel(source),
                source_sha256=e['source_sha256'],replay=replay,metadata=e.get('metadata'),
                training_unchanged=True,old_parameters_modified=False))
        else:
            existing=read(certificate)
            require(existing['source_path']==rel(source) and existing['source_sha256']==e['source_sha256'],
                'PSD1 full immutable reuse certificate')
        endpoints.append(dict(role_id=r['id'],arm=arm,seed=None,kappa=None,reused=True,
            path=rel(source),sha256=e['source_sha256'],reuse_certificate=rel(certificate),
            max_gradient=replay.get('max_gradient'),objective=replay.get('objective')))
        rolefiles.append(certificate)
    choices=selection.get('choices',selection); tasks=[]
    for arm in NEW_LR_ARMS: tasks.append((arm,arm[:-3],None,None))
    for arm in RFF_ARMS:
        name=arm[:-4]
        kappa=choices['kappa_RR'] if name=='RR' else choices['kappa_S'] if name=='S' else choices['kappa_shared']
        for seed in SEEDS: tasks.append((arm,name,kappa,seed))
    numeric.step_backend()
    entries=_parallel(tasks,lambda spec:_fit_full(r,spec[0],data[spec[1]],p,basis,spec[2],spec[3]),
        marg=lambda spec:spec[0] in ('P-MARG-RFF','R-MARG-RFF'))
    entries.sort(key=lambda e:(ARMS.index(e['arm']),e['seed'] or 0))
    for entry in entries:
        endpoints.append(entry); rolefiles.extend([ROOT/entry['path'],ROOT/entry['metadata_path']])
    require(len(endpoints)==41 and len(entries)==34,'PSD1 full exact role matrix')
    ep=OUT/'models'/r['id']/'endpoints.json'
    write(ep,dict(passed=True,role_id=r['id'],endpoints=endpoints,choices=choices)); rolefiles.append(ep)
    seal(marker,rolefiles,role_id=r['id'],endpoints=41,new_fits=34,reused=7,choices=choices,
        full_execution=True,actual_H_reads=0,target_U_training_numeric_reads=0)
    _complete('formal',r['id'])
    progress('formal_full_role_complete',role_id=r['id'],endpoints=41,new_fits=34,counts=counts())
    return read(marker)


def all_roles(clock):
    """Finish all source choices before formal fitting; never read actual H."""
    import full_diagnostics
    roles=common.contract()['roles']; results={}; counts()
    for r in roles:
        _forecast_admission()
        with clock.phase('full_source_selection',role_id=r['id']):
            with measure('full_source_role_selection_total',role_id=r['id']): results[r['id']]=_source_role(r)
        progress('full_source_role_complete',role_id=r['id'],counts=counts())
    for r in roles:
        _forecast_admission()
        with clock.phase('full_formal_role',role_id=r['id']):
            with measure('full_formal_role_materials_reuse_and_fit_total',role_id=r['id']):
                _formal_role(r,results[r['id']])
            full_diagnostics.role(r)
    full_diagnostics.seal_all()
    c=counts(refresh=True)
    require(c['source_RFF']==2160 and c['formal_new_fits']==2040 and c['formal_roles']==60,
        'PSD1 full all source/formal fits accounted')
    return c


def models_barrier():
    """Bind the full transitive scientific closure before any actual H read."""
    import full_diagnostics
    cfg=full_contract.contract(); marker=OUT/'full/models-complete.json'
    if fs(marker).exists(): return sealed(marker)
    files={}; registry=[]; source_count=0; source_rows=0; visited=set()
    def member(path,expected=None):
        path=Path(path); key=rel(path)
        if expected is not None: checked(path,expected,'PSD1 pre-H immutable closure')
        digest=sha(path) if expected is None else digest_value(expected)
        require(key not in files or files[key]==digest,'PSD1 closure hash identity')
        files[key]=digest
    def receipt(path):
        key=rel(path)
        if key in visited: return read(path)
        visited.add(key); value=sealed(path); member(path)
        for child,digest in value.get('files',{}).items(): member(ROOT/child,digest)
        return value
    for r in cfg['roles']:
        guard(); rid=r['id']; source=OUT/'selection'/rid
        s=receipt(source/'complete.json'); sm=receipt(source/'models-complete.json')
        sp=receipt(source/'predictions-complete.json')
        require(s['role_id']==rid and s['models']==36 and s['rows']==864 and sm['models']==36
            and sp['rows']==864 and len(sm['registry'])==36,'PSD1 full source selection closure')
        for task in source_select._registered_parent(r): receipt(OUT/'selection/prepared'/task['id']/'complete.json')
        for e in sm['registry']:
            meta_path=(ROOT/e['path']).with_suffix('.json'); m=read(meta_path)
            require(m['optimizer']['accepted'] and m['optimizer']['max_gradient']<=1e-5,
                'PSD1 source model original acceptance before H')
            require(rel(meta_path) in sm['files'],'PSD1 source model metadata direct source seal')
            member(meta_path,sm['files'][rel(meta_path)])
        source_count+=36; source_rows+=864
        mm=receipt(OUT/'materials'/rid/'complete.json'); require(mm['materials']==10,'PSD1 full ten materials per role')
        fm=receipt(OUT/'models'/rid/'complete.json')
        require(fm['endpoints']==41 and fm['new_fits']==34 and fm['reused']==7,'PSD1 full formal role matrix')
        endpoints=read(OUT/'models'/rid/'endpoints.json')['endpoints']
        for raw in endpoints:
            e=dict(raw); e['seed']=int(e['seed']) if e.get('seed') is not None else 0
            e.update(state='accepted',accepted=True)
            if e['reused']:
                old=cfg['reuse_endpoints'][rid][e['arm']]
                require(e['path']==old['path'] and e['sha256']==old['sha256'],'PSD1 old model exact authority')
                mp=ROOT/old.get('metadata_path',old.get('metadata'))
                e.update(metadata_path=rel(mp),metadata_sha256=digest_value(cfg['fixed'][rel(mp)]))
                coord=GBD/'materials'/rid/'bundle.pt'; cm=coord.with_suffix('.json')
                require(rel(coord) in cfg['fixed'] and rel(cm) in cfg['fixed'],'PSD1 old model original coordinate authority')
                e.update(coordinate_path=rel(coord),coordinate_sha256=digest_value(cfg['fixed'][rel(coord)]),
                    coordinate_metadata=rel(cm),coordinate_metadata_sha256=digest_value(cfg['fixed'][rel(cm)]))
                for p in (ROOT/e['path'],mp,coord,cm): member(p,cfg['fixed'][rel(p)])
                receipt(ROOT/e['reuse_certificate'])
            else:
                member(ROOT/e['path'],e['sha256']); member(ROOT/e['metadata_path'],e['metadata_sha256'])
                m=read(ROOT/e['metadata_path']); op=m['optimizer']
                require(op['accepted'] and op['max_gradient']<=1e-5
                    and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
                    'PSD1 full original numerical acceptance before H')
            registry.append(e)
    diag=full_diagnostics.seal_all(); dp=OUT/'full/diagnostics-complete.json'; receipt(dp)
    # The diagnostics receipt directly binds its role receipts; bind their
    # direct payloads as well so the global H gate is independently replayable.
    for key in list(files):
        if key.endswith('.json') and ('/diagnostics/' in key):
            v=read(ROOT/key)
            if v.get('passed') and isinstance(v.get('files'),dict): receipt(ROOT/key)
    require(len(registry)==2460 and len({(e['role_id'],e['arm'],e['seed']) for e in registry})==2460
        and sum(e['reused'] for e in registry)==420 and source_count==2160 and source_rows==51840,
        'PSD1 complete global endpoint and selection identity')
    member(full_contract.PATH,sha(full_contract.PATH)); member(full_contract.SEAL,sha(full_contract.SEAL))
    value=dict(passed=True,roles=60,arms=21,physical_variants=41,endpoints=2460,
        trained_classifiers=2040,reused=420,source_selection_classifiers=2160,source_tasks=120,
        source_prediction_rows=51840,endpoint_registry=registry,files=files,
        contract_path=rel(full_contract.PATH),contract_sha256=sha(full_contract.PATH),
        frequency_seeds=list(SEEDS),kappas=list(KAPPAS),family=11,
        diagnostics_path=rel(dp),diagnostics_sha256=sha(dp),diagnostic_roles=60,
        all_selection_and_materials_sealed=True,actual_H_reads=0,target_U_training_numeric_reads=0,
        old_results_preserved=True,old_stops_preserved=True,historical_audit_gaps_retained=True)
    write(marker,value); return sealed(marker)
