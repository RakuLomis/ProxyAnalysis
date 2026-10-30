"""GBD1 bounded readout fitting over immutable generated material."""
from common import *
import materials
import geometry
import numeric
import lowdim


def centered(q): return q-q.mean(1,keepdim=True)
def ce(z,y,w): return float((F.cross_entropy(z,y,reduction='none')*w).sum())


def cache_role(r):
    root=OUT/'materials'/r['id']; marker=root/'complete.json'
    if marker.exists():
        m=sealed(marker); require(m['role_id']==r['id'],'Cached material role')
        return artifact(root/'bundle.pt')
    started=time.perf_counter(); b=materials.build_role(r); b['geometry']=geometry.prepare(b)
    b['construction_seconds']=time.perf_counter()-started
    put(root/'bundle.pt',b,role_id=r['id'],new_generation=0)
    p=root/'reuse.json'; write(p,b['reuse_log'])
    seal(marker,[root/'bundle.pt',root/'bundle.json',p],role_id=r['id'],training_members_changed=False)
    return b


def certify_all_material():
    rows=[]; files=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); rows.append(b['reuse_log'])
        files.append(OUT/'materials'/r['id']/'complete.json')
        progress('P0_material_reuse_role',completed=i,total=60,role_id=r['id'])
    p=OUT/'materials/P-FULL-reuse.parquet'; save(pd.DataFrame(rows),p); files.append(p)
    seal(OUT/'materials/complete.json',files,roles=60,P_full_reused=60,new_generation=0)


def _fit_path(r,arm): return OUT/'fits'/r['id']/(arm+'.pt')


def _fit(r,arm,b,callback):
    p=_fit_path(r,arm)
    if p.exists():
        meta=read(p.with_suffix('.json'))
        require(meta['role_id']==r['id'] and meta['arm']==arm and meta['accepted'] is True,
                'Cached accepted fit role/arm')
        material=arm.split('-')[0]
        require(meta['fingerprint']==b['datasets'][material]['fingerprint'],'Cached fit material fingerprint')
        return artifact(p),meta['optimizer']
    started=time.perf_counter()
    try:
        state,log=callback()
    except BaseException as exc:
        write(OUT/'failures'/r['id']/(arm+'-'+str(time.time_ns())+'.json'),dict(role_id=r['id'],arm=arm,
            error=str(exc),type=type(exc).__name__,seconds=time.perf_counter()-started,
            training_fingerprint=b['datasets'][arm.split('-')[0]]['fingerprint'],H_reads=0))
        raise
    require(log['accepted'],'Unaccepted fit cannot be sealed')
    put(p,state,role_id=r['id'],arm=arm,accepted=True,optimizer=log,
        fingerprint=b['datasets'][arm.split('-')[0]]['fingerprint'])
    return state,log


def _reference(r,arm):
    if arm=='P-FULL-LR': return parent_artifact(PTP/'models'/r['id']/'P-Matched-LR.pt')
    p=ROOT/parent_contract()['historical_models'][r['id']][arm]['path']
    return parent_artifact(p)


def _summary(r,arm,log):
    keys=['accepted','seconds','iterations','evals','accepted_updates','function_evaluations',
          'objective','initial_objective','CE','L2','max_gradient','original_bias_gradient_max',
          'acceptance_residual','amplitude','amplitude_gradient','amplitude_boundary',
          'amplitude_projected_residual','amplitude_KKT_residual','group_gradient',
          'lbfgs_updates','newton_updates','objective_replay_error','gradient_replay_error']
    return dict(role_id=r['id'],target=r['target'],group=r['group'],arm=arm,
                **{k:log[k] for k in keys if k in log})


def _risk_chain(r,b,states):
    d=b['datasets']['P']; x,y,w=d['x'],d['y'],d['mass']; lam=.0005*(1+b['t']); rows=[]
    full=states['P-FULL-LR']; fw=full['weight']-full['weight'].mean(0,keepdim=True); fb=full['bias']-full['bias'].mean()
    fullCE=ce(x@fw.T+fb,y,w); fullJ=fullCE+lam*float(fw.square().sum())
    for metric in ['M','E']:
        W0,b0=geometry.one_parameters(b['geometry'],'P',metric)
        fixed=x@W0.T+b0; bias=states['P-ONE-'+metric+'-B5']['beta']; sb=states['P-ONE-'+metric+'-SB6']
        fixedL2=lam*float(W0.square().sum())
        stats={
            'F':dict(CE=ce(fixed,y,w),L2=fixedL2),
            'B5':dict(CE=ce(fixed+bias,y,w),L2=fixedL2),
            'SB6':dict(CE=ce(float(sb['a'])*(x@W0.T)+sb['bias'],y,w),L2=fixedL2*float(sb['a'])**2),
            'FULL':dict(CE=fullCE,L2=lam*float(fw.square().sum()))}
        for k in stats: stats[k]['J']=stats[k]['CE']+stats[k]['L2']
        for left,right in [('B5','F'),('SB6','B5'),('FULL','SB6')]:
            delta=stats[left]['J']-stats[right]['J']; tol=1e-6*max(1.,abs(stats[left]['J']),abs(stats[right]['J']))
            row=dict(role_id=r['id'],target=r['target'],group=r['group'],geometry=metric,left=left,right=right,
                J_left=stats[left]['J'],J_right=stats[right]['J'],delta_J=delta,tolerance=tol,order_within_diagnostic_tolerance=delta<=tol,
                FULL_gauge='P6W-P6b',FULL_original_common_weight_norm=float(full['weight'].mean(0).norm()),
                FULL_J_canonical=fullJ,**{side+'_'+key:value for side,k in [('left',left),('right',right)] for key,value in stats[k].items()})
            rows.append(row)
            require(delta<=tol,'GBD1 material/gauge/optimization risk nesting outside registered diagnostic tolerance: '+str(row))
    return rows


def fit_role(r):
    root=OUT/'models'/r['id']; marker=root/'complete.json'
    if marker.exists():
        sealed(marker); return artifact(root/'states.pt'),pd.read_parquet(root/'fit-summary.parquet').to_dict('records')
    b=cache_role(r); geom=b['geometry']; states={}; summaries=[]; files=[]
    for m in ['P','G','Post']:
        d=b['datasets'][m]
        for level in ['ONE','CONTENT']:
            for metric in ['M','E']:
                guard(); prefix=f'{m}-{level}-{metric}'
                states[prefix+'-F']=dict(type='F',material=m,level=level,metric=metric)
                q=centered(geometry.fixed_scores(d['x'],geom,m,level,metric))
                arm=prefix+'-B5'
                state,log=_fit(r,arm,b,lambda q=q,d=d,arm=arm:lowdim.fit_bias(q,d['y'],d['mass'],dict(role_id=r['id'],arm=arm)))
                states[arm]=dict(type='B5',material=m,level=level,metric=metric,**state)
                summaries.append(_summary(r,arm,log)); files.extend([_fit_path(r,arm),_fit_path(r,arm).with_suffix('.json')])
                progress('fit_endpoint',role_id=r['id'],arm=arm,completed=len(summaries),total=17)
    d=b['datasets']['P']; q=centered(geometry.fixed_scores(d['x'],geom,'P','ONE','M'))
    v=tensor([2/3 if y in r['missing'] else -1/3 for y in range(6)])
    arm='P-ONE-M-B1'
    state,log=_fit(r,arm,b,lambda:lowdim.fit_bias(q,d['y'],d['mass'],dict(role_id=r['id'],arm=arm),vector=v))
    states[arm]=dict(type='B1',material='P',level='ONE',metric='M',**state); summaries.append(_summary(r,arm,log))
    files.extend([_fit_path(r,arm),_fit_path(r,arm).with_suffix('.json')])
    for metric in ['M','E']:
        arm='P-ONE-'+metric+'-SB6'; W0,b0=geometry.one_parameters(geom,'P',metric)
        beta=states['P-ONE-'+metric+'-B5']['beta']
        state,log=_fit(r,arm,b,lambda W0=W0,b0=b0,beta=beta,arm=arm:lowdim.fit_scale(d['x'],d['y'],d['mass'],W0,b0,beta,b['t'],dict(role_id=r['id'],arm=arm)))
        states[arm]=dict(type='SB6',material='P',level='ONE',metric=metric,**state); summaries.append(_summary(r,arm,log))
        files.extend([_fit_path(r,arm),_fit_path(r,arm).with_suffix('.json')])
    for m in ['G','Post']:
        arm=m+'-FULL-LR'; d=b['datasets'][m]
        state,log=_fit(r,arm,b,lambda d=d,arm=arm:numeric.fit(d['x'],d['y'],d['mass'],b['t'],dict(role_id=r['id'],arm=arm)))
        states[arm]=dict(type='FULL',material=m,**state); summaries.append(_summary(r,arm,log))
        files.extend([_fit_path(r,arm),_fit_path(r,arm).with_suffix('.json')])
    states['P-FULL-LR']=dict(type='FULL',material='P',weight=b['P_full']['weight'],bias=b['P_full']['bias'],historical=True)
    for arm in ['S','L-P']: states[arm]=dict(type='reference',arm=arm)
    require(set(states)==set(ARMS) and len(summaries)==17,'32 rules and17 new fits per role')
    risks=_risk_chain(r,b,states)
    p=root/'states.pt'; put(p,states,role_id=r['id'],arms=32,new_fits=17)
    fp=root/'fit-summary.parquet'; save(pd.DataFrame(summaries),fp)
    rp=root/'risk-chain.parquet'; save(pd.DataFrame(risks),rp)
    files.extend([p,p.with_suffix('.json'),fp,rp,OUT/'materials'/r['id']/'complete.json'])
    seal(marker,files,role_id=r['id'],endpoints=32,new_fits=17,P_FULL_reused=True)
    return states,summaries


def score_states(r,b,states,x,raw=None):
    qs={}; scores={}
    for m in ['P','G','Post']:
        for level in ['ONE','CONTENT']:
            for metric in ['M','E']: qs[(m,level,metric)]=geometry.fixed_scores(x,b['geometry'],m,level,metric)
    for arm,state in states.items():
        kind=state['type']
        if kind=='reference':
            require(raw is not None,'Reference uses original raw post input')
            model=_reference(r,arm); z=((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
        elif kind=='FULL': z=x@state['weight'].T+state['bias']
        elif kind=='SB6':
            W0,_=geometry.one_parameters(b['geometry'],'P',state['metric'])
            z=float(state['a'])*(x@W0.T)+state['bias']
        else:
            z=qs[(state['material'],state['level'],state['metric'])]
            if kind in {'B5','B1'}: z=z+state['beta']
        scores[arm]=z
    return scores


def synthetic():
    import tests_numeric
    import verify_statistics
    a=tests_numeric.run(); s=verify_statistics.synthetic_test()
    write(OUT/'engineering/synthetic.json',dict(passed=True,numeric=a,statistics=s))
    test=OUT/'engineering/receipt-smoke.json'; write(test,dict(passed=True,files={},rows=46080,endpoints=1920))
    sealed(test,46080,field='rows'); sealed(test,1920,field='endpoints')
    try: sealed(test,46080,field='endpoints')
    except RuntimeError: pass
    else: raise RuntimeError('Rows/endpoints field conflation')
    progress('notification-smoke',activity_seconds=activity(),pilot_seconds=pilot_activity())


def _probe_fitted(r,b,states):
    probes=b['datasets']['P']['one']; raw=probes*b['scale']+b['mu']
    scores=score_states(r,b,states,probes,raw)
    errors=[]
    for m in ['P','G','Post']:
        for metric in ['M','E']:
            for level in ['ONE','CONTENT']:
                f=f'{m}-{level}-{metric}-F'; bias=f'{m}-{level}-{metric}-B5'
                beta=states[bias]['beta']; delta=scores[bias]-scores[f]
                error=float((delta-beta[None]).abs().max())
                require(error<=1e-10*max(1.,float(scores[f].abs().max())),'Bias exact margin-shift replay')
                errors.append(dict(arm=bias,bias_addition_error=error))
    for metric in ['M','E']:
        f=scores[f'P-ONE-{metric}-F']; W0,b0=geometry.one_parameters(b['geometry'],'P',metric)
        beta=states[f'P-ONE-{metric}-B5']['beta']
        reference=probes@W0.T+b0+beta
        error=float((reference.softmax(1)-scores[f'P-ONE-{metric}-B5'].softmax(1)).abs().max())
        require(error<=1e-10,'SB6 a1 embedded B5 probability')
        errors.append(dict(arm='P-ONE-'+metric+'-SB6-initial',probability_error=error))
    return errors


def validate_fits(r,b,states):
    """Replay every original readout target without any optimizer step."""
    logs=[]; Q=lowdim.basis(); lam=.0005*(1+b['t'])
    for arm,state in states.items():
        kind=state['type']
        if kind in {'F','reference'}: continue
        d=b['datasets'][state['material']]; x,y,w=d['x'],d['y'],d['mass']
        if kind=='FULL':
            theta=torch.cat([state['weight'],state['bias'][:,None]],1)
            _,_,detail=numeric.audit(theta,x,y,w,b['t'])
            require(detail['max_gradient']<=1e-5,'Cached FULL original gradient')
        else:
            if kind=='SB6':
                W0,_=geometry.one_parameters(b['geometry'],'P',state['metric'])
                k=x@W0.T; a=float(state['a']); z=a*k+state['bias']
                L2=lam*a*a*float(W0.square().sum())
            else:
                q=centered(geometry.fixed_scores(x,b['geometry'],state['material'],state['level'],state['metric']))
                z=q+state['beta']; L2=0.
            p=z.softmax(1); err=(p-F.one_hot(y,6))*w[:,None]; gb=err.sum(0)
            if kind=='B1':
                v=tensor([2/3 if j in r['missing'] else -1/3 for j in range(6)])
                residual=abs(float(gb@v))
            elif kind=='B5': residual=float(gb.abs().max())
            else:
                ga=float((err*k).sum())+2*lam*a*float(W0.square().sum())
                residual=max(float(gb.abs().max()),abs(ga) if a>0 else max(0.,-ga),abs(a-max(0.,a-ga)))
                require(a>=0,'Cached SB6 feasible amplitude')
            require(residual<=1e-5,'Cached original lowdim gradient/KKT')
            detail=dict(objective=ce(z,y,w)+L2,max_gradient=residual)
        if not state.get('historical',False):
            meta=read(_fit_path(r,arm).with_suffix('.json'))
            diff=abs(detail['objective']-meta['optimizer']['objective'])
            require(diff<1e-10,'Cached original risk value replay')
            detail['objective_value_replay_error']=diff
        logs.append(dict(role_id=r['id'],arm=arm,**detail))
    return logs


def batch_probe(b):
    """32-model B5 derivative microbenchmark, with separate per-model masses."""
    d=b['datasets']['P']; q=centered(geometry.fixed_scores(d['x'],b['geometry'],'P','ONE','M'))
    Q=lowdim.basis(); qb=q[None].expand(32,-1,-1).contiguous(); labels=F.one_hot(d['y'],6)
    def batched():
        p=qb.softmax(-1); err=(p-labels[None])*d['mass'][None,:,None]
        g=err.sum(1)@Q
        mean=p@Q; design=Q[None,None]-mean[:,:,None,:]
        H=torch.einsum('n,bnc,bncj,bnck->bjk',d['mass'],p,design,design)
        return g,H
    def serial():
        results=[]
        for i in range(32):
            p=qb[i].softmax(-1); err=(p-labels)*d['mass'][:,None]; mean=p@Q
            design=Q[None]-mean[:,None,:]
            results.append((err.sum(0)@Q,torch.einsum('n,nc,ncj,nck->jk',d['mass'],p,design,design)))
        return torch.stack([v[0] for v in results]),torch.stack([v[1] for v in results])
    batched(); serial(); torch.cuda.synchronize()
    timings={}; results={}
    for name,fn in [('serial',serial),('batch32',batched)]:
        start=torch.cuda.Event(enable_timing=True); end=torch.cuda.Event(enable_timing=True)
        start.record(); result=fn(); end.record(); end.synchronize()
        timings[name]=start.elapsed_time(end)/1000; results[name]=result
    error=max(float((a-b).abs().max()) for a,b in zip(results['serial'],results['batch32']))
    require(error<1e-10,'Batch32 original derivative replay')
    return dict(passed=True,models=32,derivative_max_error=error,CUDA_seconds=timings,
        full_iterative_batched_solver_enabled=False,
        execution_policy='Independent serial Newton is convergence authority; batch32 derivative kernel audited, not promoted to unverified iterative solver',
        no_loss_division_by_models=True)


def pilot():
    started=time.perf_counter(); timings=[]; probes=[]; torch.cuda.reset_peak_memory_stats()
    for r in contract()['roles']:
        if r['id'] not in contract()['pilot_role_ids']: continue
        guard(); b=cache_role(r); algebra=geometry.audit_role(b,b['geometry'])
        tick=time.perf_counter(); states,logs=fit_role(r); elapsed=time.perf_counter()-tick
        fitted=_probe_fitted(r,b,states); risk=validate_fits(r,b,states)
        probes.append(dict(role_id=r['id'],algebra=algebra,fitted=fitted,original_risk_replay=risk))
        if len(timings)==0: batch=batch_probe(b)
        timings.append(dict(role_id=r['id'],seconds=elapsed,new_fits=17,fit_seconds=sum(v.get('seconds',0.) for v in logs)))
        progress('P1_engineering_role',completed=len(timings),total=4,role_id=r['id'])
    remaining=max(t['seconds'] for t in timings)*56*1.5
    forecast=activity()+remaining+900+600+300
    acceptance=dict(passed=forecast<23040,forecast_within_gate=forecast<23040,engineering_passed=True,
        role_timings=timings,probes=probes,physical_new_fits=68,remaining_new_fits=952,
        elapsed_seconds=time.perf_counter()-started,forecast_total_seconds=forecast,
        estimate_components=dict(remaining_fit_material_seconds=remaining,prediction=900,statistics_verification=600,closeout=300),
        conservative_gate_seconds=23040,peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
        device='cuda:0',dtype='float64',H_reads=0,new_generator_calls=0,batch32_derivative_audit=batch)
    write(OUT/'engineering/acceptance.json',acceptance)
    require(acceptance['passed'],'GBD1 conservative forecast gate exceeded')


def train_all():
    summaries=[]; chains=[]; geoms=[]; files=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); states,logs=fit_role(r)
        validation=validate_fits(r,b,states)
        vp=OUT/'verification/original-risk'/r['id']/'replay.json'; write(vp,dict(passed=True,rows=validation,new_optimization=False))
        summaries.extend(logs); root=OUT/'models'/r['id']
        chains.extend(pd.read_parquet(root/'risk-chain.parquet').to_dict('records'))
        geoms.append(dict(role_id=r['id'],target=r['target'],group=r['group'],**b['geometry']['audit']))
        files.extend([root/'complete.json',root/'states.pt',root/'states.json',OUT/'materials'/r['id']/'bundle.pt',OUT/'materials'/r['id']/'bundle.json',vp])
        progress('P2_fitted_role',completed=i,total=60,role_id=r['id'])
    for p,d in [(OUT/'fits/training-summary.parquet',pd.DataFrame(summaries)),
                (OUT/'diagnostics/risk-chain.parquet',pd.DataFrame(chains)),(OUT/'geometry/summary.parquet',pd.DataFrame(geoms))]:
        save(d,p); files.append(p)
    require(len(summaries)==1020,'Exact registered new-fit count')
    seal(OUT/'models/complete.json',files,endpoints=1920,roles=60,arms=32,new_fits=1020,reused_P_FULL=60,new_generator_calls=0)


def h_package(r,kind):
    require(kind in {'H-post','H-label'},'No other H capability')
    sealed(OUT/('models/complete.json' if kind=='H-post' else 'predictions/complete.json'),1920 if kind=='H-post' else 46080,
           field='endpoints' if kind=='H-post' else 'rows')
    p=PQ2/'packages'/r['id']/(kind+'.parquet'); meta=read(old_file(p.with_suffix('.package.json'))); old_file(p)
    require(meta['role_id']==r['id'] and meta['kind']==kind and meta['rows']==24,'H producer role/kind')
    cols=['visit_id']+(['Z167-POS_'+v for v in REPCOLS] if kind=='H-post' else ['content_id','label_id'])
    d=pd.read_parquet(p,columns=cols)
    if kind=='H-post': d=d.rename(columns=dict(zip(cols[1:],REPCOLS)))
    require(len(d)==24 and d.visit_id.is_unique,'24 H post visits')
    audit_read(p,'GBD1-'+kind+'-after-global-barrier',role_id=r['id'],columns=cols,rows=len(d))
    return d


def predict():
    sealed(OUT/'models/complete.json',1920,field='endpoints'); frames=[]; diagnostics=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); root=OUT/'models'/r['id']; sealed(root/'complete.json'); states=artifact(root/'states.pt')
        q=h_package(r,'H-post'); raw=tensor(q[REPCOLS]); x=(raw-b['mu'])/b['scale']
        scores=score_states(r,b,states,x,raw)
        for arm in ARMS:
            z=scores[arm]; lp=z.log_softmax(1); prob=lp.exp()
            require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(lp).all()) and bool(torch.isfinite(prob).all()),'Finite prediction')
            require(float((prob.sum(1)-1).abs().max())<=1e-12,'Six-class probability sum')
            d=pd.DataFrame(prob.cpu().numpy(),columns=[f'p{j}' for j in range(6)])
            d[[f'logp{j}' for j in range(6)]]=lp.cpu().numpy(); d[[f'score{j}' for j in range(6)]]=z.cpu().numpy()
            d['prediction']=z.argmax(1).cpu().numpy(); d['visit_id']=q.visit_id.to_numpy()
            d['role_id'],d['target'],d['group'],d['arm']=r['id'],r['target'],r['group'],arm; frames.append(d)
        # Score-level proof does not receive true labels or content identities.
        for m in ['P','G','Post']:
            for level in ['ONE','CONTENT']:
                for metric in ['M','E']:
                    stem=f'{m}-{level}-{metric}'; beta=states[stem+'-B5']['beta']
                    difference=scores[stem+'-B5']-scores[stem+'-F']-beta[None]
                    diagnostics.append(dict(role_id=r['id'],material=m,level=level,metric=metric,
                        additive_bias_error=float(difference.abs().max()),beta=beta.cpu().tolist()))
        progress('P3_post_prediction_role',completed=i,total=60,H_labels_read=False)
    d=pd.concat(frames,ignore_index=True); require(len(d)==46080 and d.visit_id.nunique()==480,'Complete prediction counts')
    require(not d.duplicated(['role_id','arm','visit_id']).any(),'Unique prediction keys')
    p=OUT/'predictions/visits.parquet'; save(d,p); dp=OUT/'diagnostics/bias-margins.parquet'; save(pd.DataFrame(diagnostics),dp)
    # Old reference probability replays, projected without labels.
    old=pd.read_parquet(old_file(MPD/'predictions/visits.parquet'),columns=['role_id','arm','visit_id',*[f'p{j}' for j in range(6)]])
    replays=[]
    pairs=[(f'{m}-{l}-M-F',f'{m}-{l}') for m in ['P','G','Post'] for l in ['ONE','CONTENT']]+[('S','S'),('L-P','L-P'),('P-FULL-LR','P-Matched-LR')]
    for arm,parent_arm in pairs:
        a=d[d.arm==arm].merge(old[old.arm==parent_arm],on=['role_id','visit_id'],validate='one_to_one',suffixes=('_new','_old'))
        require(len(a)==1440,'Historical fixed-rule prediction coverage')
        err=float(np.abs(a[[f'p{j}_new' for j in range(6)]].to_numpy()-a[[f'p{j}_old' for j in range(6)]].to_numpy()).max())
        require(err<=1e-10,'Historical F/reference probability replay')
        replays.append(dict(arm=arm,parent_arm=parent_arm,rows=len(a),probability_error=err))
    rp=OUT/'predictions/historical-replay.json'; write(rp,dict(passed=True,replays=replays))
    audit_read(MPD/'predictions/visits.parquet','historical-probability-projection',columns=['role_id','arm','visit_id',*[f'p{j}' for j in range(6)]])
    seal(OUT/'predictions/complete.json',[p,dp,rp],rows=46080,endpoints=1920,arms=32,roles=60,H_labels_read=False,H_pre_reads=0)


def score():
    sealed(OUT/'predictions/complete.json',46080,field='rows'); labels=[]
    for r in contract()['roles']:
        a=h_package(r,'H-label'); a['role_id']=r['id']; labels.append(a)
    d=pd.read_parquet(OUT/'predictions/visits.parquet').merge(pd.concat(labels,ignore_index=True),on=['role_id','visit_id'],validate='many_to_one')
    require(len(d)==46080,'Scored prediction count')
    p=OUT/'predictions/scored-visits.parquet'; save(d,p)
    seal(OUT/'predictions/scoring-input-complete.json',[p],rows=46080)
    import evaluate
    return evaluate.save_statistics(d)
