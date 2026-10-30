"""MGD1 complete material intervention matrix and post-only evaluation."""
from common import *
import materials
import numeric


def cache_role(r):
    root=OUT/'materials'/r['id']; marker=root/'complete.json'
    if marker.exists():
        m=sealed(marker); require(m['role_id']==r['id'],'Cached material role')
        return artifact(root/'bundle.pt')
    tick=time.perf_counter(); b=materials.build_role(r); b['construction_seconds']=time.perf_counter()-tick
    p=root/'bundle.pt'; put(p,b,role_id=r['id'],new_generation=0)
    audit=root/'audits.json'; write(audit,dict(passed=True,role_id=r['id'],rows=b['audits'],
            fingerprints=b['fingerprints'],reuse_logs=b['reuse_logs'],new_generation=0))
    seal(marker,[p,p.with_suffix('.json'),audit],role_id=r['id'],new_generator_calls=0)
    return b


def certify_all():
    rows=[]; reuse=[]; files=[]; parents=[]; jensen=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r)
        rows.extend(b['audits']); reuse.extend(b['reuse_logs'])
        parents.extend(dict(role_id=r['id'],**v) for v in b['parent_average_map'])
        jensen.extend(dict(role_id=r['id'],**v) for v in b['Jensen'])
        files.append(OUT/'materials'/r['id']/'complete.json')
        progress('P0_material_certification_role',completed=i,total=60)
    require(len(reuse)==300,'Five authenticated old endpoints per role')
    for p,data in [(OUT/'materials/summary.parquet',rows),(OUT/'reuse/summary.parquet',reuse),
                   (OUT/'materials/parent-average-map.parquet',parents),(OUT/'materials/Jensen.parquet',jensen)]:
        save(pd.DataFrame(data),p); files.append(p)
    seal(OUT/'materials/complete.json',files,roles=60,new_generator_calls=0,reused_endpoints=300)


def synthetic():
    import verify_statistics
    import margins
    import source_diagnostics
    a=materials.synthetic_test(); s=verify_statistics.synthetic_test(); m=margins.synthetic_test()
    c=source_diagnostics.synthetic_test()
    p=OUT/'engineering/receipt-smoke.json'; write(p,dict(passed=True,files={},endpoints=600,rows=14400))
    sealed(p,600,field='endpoints'); sealed(p,14400,field='rows')
    try: sealed(p,14400,field='endpoints')
    except RuntimeError: pass
    else: raise RuntimeError('Rows/endpoints conflated')
    for name in ['H-post','H-label']:
        try: h_package(contract()['roles'][0],name)
        except RuntimeError as exc: require('barrier' in str(exc).lower(),'Negative H capability test failed for wrong reason')
        else: raise RuntimeError('Premature H capability available')
    write(OUT/'engineering/synthetic.json',dict(passed=True,materials=a,statistics=s,margins=m,source_diagnosis=c,
          premature_H_reads=0,notification_and_receipt_fields=True))
    progress('synthetic_complete',activity_seconds=activity(),passed=True)


def _fit_path(r,arm): return OUT/'fits'/r['id']/(arm+'.pt')


def _validate(r,arm,b,model,meta):
    d=b['datasets'][arm]
    theta=torch.cat([model['weight'],model['bias'][:,None]],1)
    _,_,detail=numeric.audit(theta,d['x'],d['y'],d['mass'],b['t'])
    require(detail['max_gradient']<=1e-5 and detail['objective_replay_error']<1e-10
            and detail['gradient_replay_error']<1e-10,'Original MGD1 FULL risk gate')
    require(meta['fingerprint']==d['fingerprint'] and meta['accepted'],'Accepted fit fingerprint')
    require(abs(detail['objective']-meta['optimizer']['objective'])<1e-10,'Sealed MGD1 original objective value')
    z=d['x']@model['weight'].T+model['bias']
    detail['CE']=float((F.cross_entropy(z,d['y'],reduction='none')*d['mass']).sum())
    detail['L2']=.0005*(1+b['t'])*float(model['weight'].square().sum())
    detail['risk_component_replay_error']=abs(detail['CE']+detail['L2']-detail['objective'])
    return dict(role_id=r['id'],arm=arm,**detail)


def fit_role(r):
    b=cache_role(r); root=OUT/'models'/r['id']; marker=root/'complete.json'
    if marker.exists():
        sealed(marker); return artifact(root/'states.pt'),pd.read_parquet(root/'fit-summary.parquet').to_dict('records')
    states=dict(b['baseline_models']); summaries=[]; files=[]; replay=[]
    for i,arm in enumerate(NEW_ARMS,1):
        guard(); p=_fit_path(r,arm); d=b['datasets'][arm]
        if p.exists():
            meta=read(p.with_suffix('.json'))
            require(meta['role_id']==r['id'] and meta['arm']==arm,'Cached role/arm')
            model=artifact(p)
        else:
            tick=time.perf_counter()
            try: model,log=numeric.fit(d['x'],d['y'],d['mass'],b['t'],dict(role_id=r['id'],arm=arm))
            except BaseException as exc:
                write(OUT/'failures'/r['id']/(arm+'-'+str(time.time_ns())+'.json'),dict(role_id=r['id'],arm=arm,
                      error=str(exc),type=type(exc).__name__,seconds=time.perf_counter()-tick,fingerprint=d['fingerprint'],H_reads=0))
                raise
            require(log['accepted'],'Unqualified LR cannot be used')
            model.update(mu=b['mu'],scale=b['scale'])
            put(p,model,role_id=r['id'],arm=arm,accepted=True,optimizer=log,fingerprint=d['fingerprint'],t=b['t'])
            meta=read(p.with_suffix('.json'))
        detail=_validate(r,arm,b,model,meta); replay.append(detail); states[arm]=model
        log=meta['optimizer']
        keys=['accepted','seconds','iterations','function_evaluations','lbfgs_updates','newton_updates',
              'objective','CE','L2','max_gradient','objective_replay_error','gradient_replay_error']
        summary=dict(role_id=r['id'],target=r['target'],group=r['group'],arm=arm,t=b['t'],
                     **{k:log[k] for k in keys if k in log})
        summary.update(CE=detail['CE'],L2=detail['L2'],risk_component_replay_error=detail['risk_component_replay_error'])
        summaries.append(summary)
        files.extend([p,p.with_suffix('.json')]); progress('fit_main_endpoint',role_id=r['id'],arm=arm,completed=i,total=5)
    require(set(states)==set(ARMS),'Ten complete classifiers per role')
    p=root/'states.pt'; put(p,states,role_id=r['id'],arms=10,new_fits=5,reused=5)
    f=root/'fit-summary.parquet'; save(pd.DataFrame(summaries),f)
    v=root/'risk-replay.json'; write(v,dict(passed=True,role_id=r['id'],rows=replay,new_optimization=False))
    files.extend([p,p.with_suffix('.json'),f,v,OUT/'materials'/r['id']/'complete.json'])
    seal(marker,files,role_id=r['id'],endpoints=10,new_fits=5,reused=5)
    return states,summaries


def pilot():
    import source_diagnostics
    tick=time.perf_counter(); times=[]; diagnostic=[]; torch.cuda.reset_peak_memory_stats()
    for r in contract()['roles']:
        if r['id'] not in contract()['pilot_role_ids']: continue
        t0=time.perf_counter(); _,logs=fit_role(r); main_seconds=time.perf_counter()-t0
        t1=time.perf_counter(); result=source_diagnostics.run_scope(r,0); diagnostic_seconds=time.perf_counter()-t1
        require(result['passed'],'C source scope engineering')
        times.append(dict(role_id=r['id'],seconds=main_seconds,new_main_fits=5,
                          optimizer_seconds=sum(x.get('seconds',0.) for x in logs)))
        diagnostic.append(dict(role_id=r['id'],fold=0,seconds=diagnostic_seconds,result=result))
        progress('P1_engineering_role',completed=len(times),total=4,role_id=r['id'],H_reads=0)
    main=max(x['seconds'] for x in times)*56*1.5
    source=max(x['seconds'] for x in diagnostic)*236*1.5
    forecast=activity()+main+source+900+600+300
    result=dict(passed=forecast<23040,forecast_within_gate=forecast<23040,engineering_passed=True,
         main_role_timings=times,diagnostic_scope_timings=diagnostic,
         new_main_fits=20,new_diagnostic_fits=4,remaining_main_fits=280,remaining_diagnostic_fits=236,
         elapsed_seconds=time.perf_counter()-tick,forecast_total_seconds=forecast,
         forecast_components=dict(remaining_main=main,remaining_source_diagnosis=source,prediction=900,statistics_verification=600,closeout=300),
         conservative_gate_seconds=23040,peak_allocated_bytes=torch.cuda.max_memory_allocated(),
         peak_reserved_bytes=torch.cuda.max_memory_reserved(),device='cuda:0',dtype='float64',
         new_generator_calls=0,new_Ridge_fits=0,H_reads=0,
         execution_policy='Original independent NR2 serial solver; no unverified batched or CUDA-Graph solver')
    write(OUT/'engineering/acceptance.json',result)
    require(result['passed'],'MGD1 conservative full forecast exceeds 6.4h')


def train_all():
    rows=[]; files=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); states,logs=fit_role(r); b=cache_role(r)
        for arm in NEW_ARMS: _validate(r,arm,b,states[arm],read(_fit_path(r,arm).with_suffix('.json')))
        rows.extend(logs); files.append(OUT/'models'/r['id']/'complete.json')
        progress('P2_main_role_complete',completed=i,total=60)
    require(len(rows)==300,'Exactly 300 new formal main classifiers')
    p=OUT/'fits/training-summary.parquet'; save(pd.DataFrame(rows),p); files.append(p)
    seal(OUT/'models/complete.json',files,endpoints=600,roles=60,arms=10,new_fits=300,reused=300)


def h_package(r,kind):
    require(kind in {'H-post','H-label'},'Only post/label H capabilities')
    sealed(OUT/('models/complete.json' if kind=='H-post' else 'predictions/complete.json'),
           600 if kind=='H-post' else 14400,field='endpoints' if kind=='H-post' else 'rows')
    p=PQ2/'packages'/r['id']/(kind+'.parquet'); meta=read(old_file(p.with_suffix('.package.json'))); old_file(p)
    require(meta['role_id']==r['id'] and meta['kind']==kind and meta['rows']==24,'H package role/kind')
    cols=['visit_id']+(['Z167-POS_'+v for v in REPCOLS] if kind=='H-post' else ['content_id','label_id'])
    d=pd.read_parquet(p,columns=cols)
    if kind=='H-post': d=d.rename(columns=dict(zip(cols[1:],REPCOLS)))
    require(len(d)==24 and d.visit_id.is_unique,'Twenty-four H visits')
    audit_read(p,'MGD1-'+kind+'-after-global-barrier',role_id=r['id'],columns=cols,rows=len(d))
    return d


def predict():
    if (OUT/'predictions/complete.json').exists():
        sealed(OUT/'predictions/complete.json',14400,field='rows'); return
    sealed(OUT/'models/complete.json',600,field='endpoints'); rows=[]; blocks=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); states=artifact(OUT/'models'/r['id']/'states.pt')
        q=h_package(r,'H-post'); raw=tensor(q[REPCOLS]); common_x=(raw-b['mu'])/b['scale']
        for arm in ARMS:
            model=states[arm]; x=(raw-model['mu'])/model['scale']; z=x@model['weight'].T+model['bias']
            lp=z.log_softmax(1); p=lp.exp()
            require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(lp).all()) and bool(torch.isfinite(p).all()),'Finite predictions')
            require(float((p.sum(1)-1).abs().max())<=1e-12,'Six-class probability sum')
            d=pd.DataFrame(p.cpu().numpy(),columns=[f'p{j}' for j in range(6)])
            d[[f'logp{j}' for j in range(6)]]=lp.cpu().numpy(); d[[f'score{j}' for j in range(6)]]=z.cpu().numpy()
            d['prediction']=z.argmax(1).cpu().numpy(); d['visit_id']=q.visit_id.to_numpy()
            d['role_id'],d['target'],d['group'],d['arm']=r['id'],r['target'],r['group'],arm; rows.append(d)
            if arm in {'PP','RR'}:
                require(torch.equal(model['mu'],b['mu']) and torch.equal(model['scale'],b['scale']),'Block common standard coordinate')
                bd=pd.DataFrame(dict(visit_id=q.visit_id.to_numpy(),role_id=r['id'],arm=arm))
                parts=[]
                for name,lo,hi in [('H',0,96),('T',96,107),('Q',107,167)]:
                    term=common_x[:,lo:hi]@model['weight'][:,lo:hi].T; parts.append(term)
                    bd[[name+str(j) for j in range(6)]]=term.cpu().numpy()
                bias=model['bias'][None].expand(len(q),-1); bd[[f'b{j}' for j in range(6)]]=bias.cpu().numpy()
                error=float((sum(parts)+bias-z).abs().max())
                require(error<=1e-10*max(1.,float(z.abs().max())),'Feature block score replay')
                blocks.append(bd)
        progress('P3_post_prediction_role',completed=i,total=60,H_labels_read=False)
    frame=pd.concat(rows,ignore_index=True); block=pd.concat(blocks,ignore_index=True)
    require(len(frame)==14400 and frame.visit_id.nunique()==480 and len(block)==2880,'Complete predictions and blocks')
    p=OUT/'predictions/visits.parquet'; bp=OUT/'diagnostics/block-scores.parquet'; save(frame,p); save(block,bp)
    oldpath=old_file(GBD/'predictions/visits.parquet')
    old=pd.read_parquet(oldpath,columns=['role_id','arm','visit_id',*[f'p{j}' for j in range(6)],'prediction'])
    replay=[]
    for arm,source in [('PP','P-FULL-LR'),('RR','Post-FULL-LR'),('G-FULL-LR','G-FULL-LR'),('S','S'),('L-P','L-P')]:
        a=frame[frame.arm==arm].merge(old[old.arm==source],on=['role_id','visit_id'],validate='one_to_one',suffixes=('_new','_old'))
        require(len(a)==1440 and np.array_equal(a.prediction_new,a.prediction_old),'Historical argmax replay')
        err=float(np.abs(a[[f'p{j}_new' for j in range(6)]].to_numpy()-a[[f'p{j}_old' for j in range(6)]].to_numpy()).max())
        require(err<=1e-10,'Historical probability replay'); replay.append(dict(arm=arm,parent=source,rows=1440,error=err))
    audit_read(oldpath,'historical-five-baseline-probability-projection',columns=['role_id','arm','visit_id','prediction',*[f'p{j}' for j in range(6)]])
    rp=OUT/'predictions/historical-replay.json'; write(rp,dict(passed=True,replays=replay))
    seal(OUT/'predictions/complete.json',[p,bp,rp],rows=14400,endpoints=600,arms=10,roles=60,H_labels_read=False)


def score():
    sealed(OUT/'predictions/complete.json',14400,field='rows')
    p=OUT/'predictions/scored-visits.parquet'; marker=OUT/'predictions/scoring-input-complete.json'
    if marker.exists():
        sealed(marker,14400,field='rows'); d=pd.read_parquet(p)
    else:
        labels=[]
        for r in contract()['roles']:
            a=h_package(r,'H-label'); a['role_id']=r['id']; labels.append(a)
        d=pd.read_parquet(OUT/'predictions/visits.parquet').merge(pd.concat(labels,ignore_index=True),on=['role_id','visit_id'],validate='many_to_one')
        require(len(d)==14400,'Complete scoring rows')
        save(d,p); seal(marker,[p],rows=14400)
    import evaluate
    import margins
    if not (OUT/'statistics/complete.json').exists(): evaluate.save_statistics(d)
    else: sealed(OUT/'statistics/complete.json')
    margins.run(d)


def source_all():
    import source_diagnostics
    for i,r in enumerate(contract()['roles'],1):
        for f in r['C_folds']: guard(); source_diagnostics.run_scope(r,f['index'])
        progress('P4_source_role_complete',completed=i,total=60)
    return source_diagnostics.summarize()


def verify_all():
    import verify_statistics
    result=verify_statistics.run()
    files={}
    for p in [OUT/'models/complete.json',OUT/'materials/complete.json',OUT/'predictions/complete.json',
              OUT/'statistics/complete.json',OUT/'diagnostics/old-quadrants/complete.json',OUT/'source-diagnostics/complete.json']:
        m=sealed(p); files[rel(p)]=sha(p); files.update(m.get('files',{}))
    for r in contract()['roles']:
        for kind in ['materials','models']:
            m=sealed(OUT/kind/r['id']/'complete.json'); files.update(m['files'])
        for f in r['C_folds']:
            root=OUT/'source-diagnostics'/r['id']/('fold-'+str(f['index']))
            m=sealed(root/'complete.json'); files.update(m['files'])
            summary=read(root/'summary.json'); probe=read(root/'probe-replay.json')
            require(summary['passed'] and summary['full_C_delta_used'] is False
                    and summary['new_generation']==0 and summary['new_Ridge']==0
                    and probe['held_training_reads']==0 and probe['target_U_reads']==0
                    and probe['max_gradient']<=1e-5,'Independent source-scope policy replay')
    for path,digest in files.items(): require(sha(ROOT/path)==digest,'Final fresh file replay')
    counts=dict(H_post_reads=0,H_label_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0)
    post_roles=set(); label_roles=set()
    for p in (OUT/'access-logs').glob('*.json'):
        for row in read(p)['reads']:
            require('H-pre' not in row['path'] and 'target-U' not in row['path'],'Forbidden access log')
            if row['purpose']=='MGD1-H-post-after-global-barrier':
                require(row['columns']==['visit_id']+['Z167-POS_'+v for v in REPCOLS],'Only allowed post fields')
                counts['H_post_reads']+=1
                post_roles.add(row['role_id'])
            if row['purpose']=='MGD1-H-label-after-global-barrier':
                counts['H_label_reads']+=1; label_roles.add(row['role_id'])
    expected={r['id'] for r in contract()['roles']}
    require(post_roles==expected and label_roles==expected,'Sixty unique H post/label role capabilities')
    write(OUT/'verification/complete.json',dict(passed=True,statistics=result,unique_rehashed_files=len(files),
        **counts,H_post_unique_roles=len(post_roles),H_label_unique_roles=len(label_roles),
        new_generation=0,old_results_preserved=True,historical_audit_gaps_retained=True))
