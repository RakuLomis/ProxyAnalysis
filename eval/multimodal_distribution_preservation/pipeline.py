"""MPD1 support construction, engineering, sealed post-only prediction and RFF."""
from common import *
import materials
import scoring


def cache_role(r,gamma=None):
    root=OUT/'materials'/r['id']; marker=root/'complete.json'
    if marker.exists():
        m=sealed(marker); require(m['role_id']==r['id'] and m['gamma']==gamma,'Cached material identity')
        return artifact(root/'bundle.pt')
    b=materials.build_role(r,gamma=gamma)
    if r['kind']=='outer': b['gauss']=scoring.gauss_from_content(b['materials']['P']['CONTENT'])
    put(root/'bundle.pt',b,role_id=r['id'],gamma=gamma,task_kind=r['kind'])
    files=[root/'bundle.pt',root/'bundle.json']
    for key in ['audits','moments','partitions']:
        if b[key]:
            p=root/(key+'.parquet'); save(pd.DataFrame(b[key]),p); files.append(p)
    for method,records in b['material_metadata'].items():
        p=root/(method+'-members.parquet'); save(pd.DataFrame(records),p); files.append(p)
    seal(marker,files,role_id=r['id'],gamma=gamma,task_kind=r['kind'],new_training=0,new_generator_calls=0)
    return b


def _mixed_support(one,content,missing,use_u):
    values=[]; mass=[]; labels=[]
    for y in range(6):
        s=content if ((y in missing)==use_u) else one
        take=s['labels']==y
        values.append(s['values'][take]); mass.append(s['mass'][take]); labels.append(s['labels'][take])
    return dict(values=torch.cat(values),mass=torch.cat(mass),labels=torch.cat(labels))


def _family(query,support,bandwidths):
    """Distance once; all bandwidths share the identical normalized support."""
    z,mass,labels=scoring.validate_support(support)
    results={h:[] for h in bandwidths}; diagnostics=[]
    for y in range(6):
        take=labels==y; d2=scoring.distance(query,z[take]); logmass=mass[take].log()[None]
        for h in bandwidths:
            component=logmass-d2/(2*h*h)
            response=torch.logsumexp(component,1)
            results[h].append(response+math.log(1/6))
            if h==1.:
                logr=component-response[:,None]; resp=logr.exp()
                diagnostics.append(dict(d2=d2,entropy=-(resp*logr).sum(1),maximum=resp.amax(1),responsibility=resp))
    return {h:torch.stack(v,1) for h,v in results.items()},diagnostics


def all_scores(b,query,missing):
    results={}; details={}
    for method,supports in b['materials'].items():
        for level,support in supports.items():
            hs=[1.,.5,2.] if method in {'P','Post'} else [1.]
            scores,diag=_family(query,support,hs)
            for h,value in scores.items(): results[f'{method}-{level}'+('' if h==1. else f'-h{h:g}')]=value
            details[(method,level)]=diag
    u=tensor([y in missing for y in range(6)],torch.bool)[None]
    results['P-01']=torch.where(u,results['P-CONTENT'],results['P-ONE'])
    results['P-10']=torch.where(u,results['P-ONE'],results['P-CONTENT'])
    results['P-GAUSS']=scoring.gaussian_scores(query,b['gauss'])
    for seed,support in b['randoms'].items(): results[f'P-RAND-{seed}']=scoring.kernel_scores(query,support)
    require(set(results)==set(ARMS)-{'S','L-P','P-Matched-LR'},'Kernel arm inventory')
    return results,details


def _score_replay(a,b,name):
    ae=float((a-b).abs().max()); scale=max(1.,float(a.abs().max()),float(b.abs().max()))
    require(ae<=1e-10*scale,name+' score replay')
    pe=float((a.softmax(1)-b.softmax(1)).abs().max())
    le=float((a.log_softmax(1)-b.log_softmax(1)).abs().max())
    ls=max(1.,float(a.log_softmax(1).abs().max()),float(b.log_softmax(1).abs().max()))
    require(pe<=1e-10 and le<=1e-10*ls and torch.equal(a.argmax(1),b.argmax(1)),name+' probability/argmax replay')
    return dict(score_absolute_error=ae,score_scale=scale,probability_error=pe,logp_error=le)


def audit_role(r,b):
    started=time.perf_counter(); errors=[]
    std=b['parent_models']['P']['means']
    probes=torch.cat([std,-std,torch.zeros_like(std[:1])])
    query=scoring.whiten(probes,b['chol'])
    scores,_=all_scores(b,query,r['missing'])
    for method,m in b['parent_models'].items():
        expected=probes@m['weight'].T+m['bias']-.5*query.square().sum(1,keepdim=True)
        errors.append(dict(role_id=r['id'],test='ONE-'+method,**_score_replay(scores[method+'-ONE'],expected,method)))
        support=b['materials'][method]['EMP']
        # Independent CPU implementation uses explicit pair differences and a stable shift.
        q=query.cpu().numpy(); z=support['values'].cpu().numpy()
        mass=support['mass'].cpu().numpy(); labels=support['labels'].cpu().numpy(); cpu=[]
        for y in range(6):
            take=labels==y; a=-.5*((q[:,None]-z[None,take])**2).sum(-1)+np.log(mass[take])[None]
            mx=a.max(1); cpu.append(mx+np.log(np.exp(a-mx[:,None]).sum(1))+math.log(1/6))
        errors.append(dict(role_id=r['id'],test='EMP-NumPy-'+method,
                           **_score_replay(scores[method+'-EMP'],tensor(np.stack(cpu,1)),method+' CPU')))
    dense=scoring.gaussian_scores(query,b['gauss'],dense=True)
    errors.append(dict(role_id=r['id'],test='GAUSS-dense',**_score_replay(scores['P-GAUSS'],dense,'GAUSS')))
    for arm in ['P-01','P-10']:
        used=_mixed_support(b['materials']['P']['ONE'],b['materials']['P']['CONTENT'],r['missing'],arm=='P-01')
        errors.append(dict(role_id=r['id'],test=arm+'-independent-support',**_score_replay(scores[arm],scoring.kernel_scores(query,used),arm)))
    torch.cuda.synchronize()
    return dict(passed=True,role_id=r['id'],seconds=time.perf_counter()-started,tests=errors)


def synthetic():
    import tests_numeric
    import verify_statistics
    numeric=tests_numeric.run(); statistics=verify_statistics.synthetic_test()
    p=OUT/'engineering/synthetic.json'; write(p,dict(passed=True,numeric=numeric,statistics=statistics))
    # The new reader exposes no pre or unknown-capability fallback.
    for forbidden in ['H-pre','target-U-post','source-pre-flow']:
        try: package(contract()['roles'][0],forbidden)
        except RuntimeError: pass
        else: raise RuntimeError('Forbidden training capability accepted')
    test=OUT/'engineering/io-smoke.json'; write(test,dict(passed=True,fields=[1,'two',True]))
    require(read(test)==dict(passed=True,fields=[1,'two',True]),'Atomic JSON smoke readback')
    save(pd.DataFrame({'a':[1,2],'b':['x','y']}),OUT/'engineering/io-smoke.parquet')
    require(pd.read_parquet(OUT/'engineering/io-smoke.parquet').a.tolist()==[1,2],'Parquet smoke readback')


def pilot():
    started=time.perf_counter(); rolelogs=[]; audits=[]; torch.cuda.reset_peak_memory_stats()
    for r in contract()['roles']:
        if r['id'] not in contract()['pilot_role_ids']: continue
        guard(); tick=time.perf_counter(); b=cache_role(r)
        rolelogs.append(dict(role_id=r['id'],material_seconds=time.perf_counter()-tick))
        audits.append(audit_role(r,b)); del b
        progress('P1_pilot_role',completed=len(audits),total=4,role_id=r['id'])
    torch.cuda.synchronize(); elapsed=time.perf_counter()-started
    # Source RFF is separately bounded; include I/O, all scores, CPU verification and reports.
    build_estimate=max(v['material_seconds'] for v in rolelogs)*60*2
    score_estimate=max(v['seconds'] for v in audits)*60*3
    forecast=activity()+build_estimate+score_estimate+900+900+300
    accepted=dict(passed=forecast<23040,forecast_within_gate=forecast<23040,
                  engineering_passed=True,roles=rolelogs,audits=audits,pilot_seconds_this_stage=elapsed,
                  forecast_total_seconds=forecast,conservative_gate_seconds=23040,
                  estimate_components=dict(materials=build_estimate,scoring=score_estimate,RFF_and_sources=900,statistics_verify=900,closeout=300),
                  GPU=torch.cuda.get_device_name(0),cuda_dtype='float64',device='cuda:0',
                  peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                  no_H_reads=True,new_training=0,new_generation=0)
    write(OUT/'engineering/acceptance.json',accepted)
    require(accepted['passed'],'MPD1 conservative full forecast exceeds6.4h')


def construct_all():
    files=[]; audits=[]; moments=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); tests=audit_role(r,b)
        p=OUT/'supports'/r['id']/'audit.json'; write(p,tests); files.append(p)
        files.append(OUT/'materials'/r['id']/'complete.json')
        audits.extend(b['audits']); moments.extend(b['moments']); del b
        progress('P2_support_role',completed=i,total=60,role_id=r['id'])
    for name,records in [('mean-invariance',audits),('moments',moments)]:
        p=OUT/'diagnostics'/(name+'.parquet'); save(pd.DataFrame(records),p); files.append(p)
    seal(OUT/'supports/complete.json',files,roles=60)


def model_endpoints():
    sealed(OUT/'supports/complete.json'); files=[]; endpoints=[]
    for r in contract()['roles']:
        guard(); root=OUT/'models'/r['id']; bundle=OUT/'materials'/r['id']/'bundle.pt'
        for arm in ARMS:
            record=dict(role_id=r['id'],arm=arm,bundle_path=rel(bundle),bundle_sha256=sha(bundle),post_only=True)
            if arm in {'S','L-P'}:
                info=parent_contract()['historical_models'][r['id']][arm]; p=ROOT/info['path']; parent_artifact(p)
                record.update(reference_path=rel(p),reference_sha256=info['sha256'])
            elif arm=='P-Matched-LR':
                p=PTP/'models'/r['id']/(arm+'.pt'); parent_artifact(p)
                record.update(reference_path=rel(p),reference_sha256=contract()['fixed'][rel(p)])
            p=root/(arm+'.json'); write(p,record); files.append(p); endpoints.append(record)
        files.extend([bundle,bundle.with_suffix('.json'),OUT/'materials'/r['id']/'complete.json'])
    seal(OUT/'models/complete.json',files,endpoints=1980,roles=60,arms=33,inventory=endpoints,new_fits=0,new_generator_calls=0)


def h_package(r,kind):
    require(kind in {'H-post','H-label'},'MPD1 H capability forbidden')
    if kind=='H-post': sealed(OUT/'models/complete.json',1980)
    else: sealed(OUT/'predictions/complete.json',47520,field='rows')
    p=PQ2/'packages'/r['id']/(kind+'.parquet'); m=read(old_file(p.with_suffix('.package.json')))
    old_file(p); require(m['role_id']==r['id'] and m['kind']==kind and m['rows']==24,'H scope')
    cols=['visit_id']+(['Z167-POS_'+v for v in REPCOLS] if kind=='H-post' else ['content_id','label_id'])
    d=pd.read_parquet(p,columns=cols)
    if kind=='H-post': d=d.rename(columns=dict(zip(cols[1:],REPCOLS)))
    require(len(d)==24 and d.visit_id.is_unique,'24 H visits per role')
    audit_read(p,'MPD1-'+kind+'-after-global-barrier',role_id=r['id'],columns=cols,rows=len(d))
    return d


def _reference(r,arm):
    p=ROOT/parent_contract()['historical_models'][r['id']][arm]['path'] if arm in {'S','L-P'} else PTP/'models'/r['id']/(arm+'.pt')
    return parent_artifact(p)


def predict():
    sealed(OUT/'models/complete.json',1980); rows=[]; diagnostic=[]; replays=[]
    for i,r in enumerate(contract()['roles'],1):
        guard(); b=cache_role(r); q=h_package(r,'H-post'); raw=tensor(q[REPCOLS])
        standard=(raw-b['mu'])/b['scale']; white=scoring.whiten(standard,b['chol'])
        scores,details=all_scores(b,white,r['missing'])
        for method,m in b['parent_models'].items():
            expected=standard@m['weight'].T+m['bias']-.5*white.square().sum(1,keepdim=True)
            replays.append(dict(role_id=r['id'],method=method,**_score_replay(scores[method+'-ONE'],expected,method+' H ONE')))
        for arm in ['S','L-P','P-Matched-LR']:
            m=_reference(r,arm); scores[arm]=((raw-m['mu'])/m['scale'])@m['weight'].T+m['bias']
        require(set(scores)==set(ARMS),'33 scoring arms')
        for arm in ARMS:
            z=scores[arm]; lp=z.log_softmax(1); prob=lp.exp()
            require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(lp).all()) and bool(torch.isfinite(prob).all()),'Finite six-class outputs')
            require(float((prob.sum(1)-1).abs().max())<=1e-12,'Six-class probability sum')
            d=pd.DataFrame(prob.cpu().numpy(),columns=[f'p{j}' for j in range(6)])
            d[[f'logp{j}' for j in range(6)]]=lp.cpu().numpy(); d[[f'score{j}' for j in range(6)]]=z.cpu().numpy()
            d['prediction']=z.argmax(1).cpu().numpy(); d['visit_id']=q.visit_id.to_numpy()
            d['role_id'],d['target'],d['group'],d['arm']=r['id'],r['target'],r['group'],arm
            rows.append(d)
        for method in ['P','G','Post','Raw']:
            for y in range(6):
                c={key:value.detach().cpu().numpy() for key,value in details[(method,'CONTENT')][y].items()}
                e={key:value.detach().cpu().numpy() for key,value in details[(method,'EMP')][y].items()}
                od=details[(method,'ONE')][y]['d2'][:,0].cpu().numpy()
                cs=scores[method+'-CONTENT'][:,y].cpu().numpy(); es=scores[method+'-EMP'][:,y].cpu().numpy()
                for j,visit in enumerate(q.visit_id):
                    diagnostic.append(dict(role_id=r['id'],target=r['target'],group=r['group'],visit_id=visit,material=method,class_id=y,
                        one_distance=float(od[j]),
                        nearest_content_distance=float(c['d2'][j].min()),content_score=float(cs[j]),
                        content_entropy=float(c['entropy'][j]),content_maxresp=float(c['maximum'][j]),
                        content_responsibility=c['responsibility'][j].tolist(),
                        EMP_score=float(es[j]),EMP_entropy=float(e['entropy'][j]),EMP_maxresp=float(e['maximum'][j])))
        del b
        progress('P4_H_post_role',completed=i,total=60,labels_read=False)
    d=pd.concat(rows,ignore_index=True); require(len(d)==47520 and d.visit_id.nunique()==480,'All formal predictions')
    require(not d.duplicated(['role_id','arm','visit_id']).any(),'Unique formal prediction keys')
    p=OUT/'predictions/visits.parquet'; save(d,p)
    old_file(PTP/'predictions/visits.parquet')
    old=pd.read_parquet(PTP/'predictions/visits.parquet',columns=['role_id','arm','visit_id',*[f'p{j}' for j in range(6)]])
    mapping={'P-ONE':'P-Proto-Cal','G-ONE':'G-Proto-Cal','Post-ONE':'Post-Proto-Cal','Raw-ONE':'RawPre-Proto-Cal',
             'S':'S','L-P':'L-P','P-Matched-LR':'P-Matched-LR'}
    historical=[]
    for arm,previous in mapping.items():
        a=d[d.arm==arm].merge(old[old.arm==previous],on=['role_id','visit_id'],validate='one_to_one',suffixes=('_new','_old'))
        require(len(a)==1440,'Historical prediction replay coverage')
        err=float(np.max(np.abs(a[[f'p{j}_new' for j in range(6)]].to_numpy()-a[[f'p{j}_old' for j in range(6)]].to_numpy())))
        require(err<=1e-10,'Historical frozen probability replay')
        historical.append(dict(arm=arm,parent_arm=previous,rows=len(a),probability_max_error=err))
    audit_read(PTP/'predictions/visits.parquet','historical-projected-probabilities-after-model-seal',columns=['role_id','arm','visit_id',*[f'p{j}' for j in range(6)]])
    dp=OUT/'diagnostics/local-support.parquet'; save(pd.DataFrame(diagnostic),dp)
    rp=OUT/'predictions/ONE-replay.json'; write(rp,dict(passed=True,endpoints=240,replays=replays,historical_probability_replay=historical))
    seal(OUT/'predictions/complete.json',[p,dp,rp],rows=len(d),endpoints=1980,roles=60,arms=33,H_labels_read=False,H_pre_reads=0)


def score():
    sealed(OUT/'predictions/complete.json',47520,field='rows')
    d=pd.read_parquet(OUT/'predictions/visits.parquet'); labels=[]
    for r in contract()['roles']:
        a=h_package(r,'H-label'); a['role_id']=r['id']; labels.append(a)
    d=d.merge(pd.concat(labels,ignore_index=True),on=['role_id','visit_id'],validate='many_to_one')
    require(len(d)==47520 and not d.label_id.isna().any(),'Sealed labels align')
    p=OUT/'predictions/scored-visits.parquet'; save(d,p)
    seal(OUT/'predictions/scoring-input-complete.json',[p],rows=len(d),global_prediction_barrier=rel(OUT/'predictions/complete.json'))
    import evaluate
    return evaluate.save_statistics(d)


def source_rff():
    import rff
    p=old_file(PTP/'selection/gamma-selections.parquet'); choices=pd.read_parquet(p).set_index('role_id').gamma.to_dict()
    rows=[]; summaries=[]; scopefiles=[]
    for r in contract()['source_tasks']:
        if r['id'] not in contract()['rff_source_ids']: continue
        guard(); gamma=float(choices[r['parent_role_id']]); b=cache_role(r,gamma=gamma)
        # Each own-source support receipt is the only source-query post barrier.
        sealed(OUT/'materials'/r['id']/'complete.json')
        p=CC1/'packages'/r['id']/'source-query-post.parquet'; meta=read(old_file(p.with_suffix('.package.json')))
        old_file(p); require(meta['kind']=='source-query-post' and meta['role_id']==r['id'] and meta['rows']==24,'Source query scope')
        cols=['visit_id']+['Z167-POS_'+v for v in REPCOLS]
        q=pd.read_parquet(p,columns=cols).rename(columns=dict(zip(cols[1:],REPCOLS)))
        audit_read(p,'source-RFF-post-only-after-own-support-seal',role_id=r['id'],columns=cols,rows=len(q))
        require(len(q)==24 and q.visit_id.is_unique,'Source 24 query visits')
        white=scoring.whiten((tensor(q[REPCOLS])-b['mu'])/b['scale'],b['chol'])
        result,summary=rff.audit(white,b['materials']['Post'],dict(source_task_id=r['id'],parent_role_id=r['parent_role_id'],
            role_target=r['role_target'],query_deployment=r['target'],gamma=gamma))
        result['visit_id']=result.query_index.map(dict(enumerate(q.visit_id.tolist())))
        rows.append(result); summaries.append(summary); scopefiles.append(OUT/'materials'/r['id']/'complete.json')
        progress('P6_source_RFF_scope',completed=len(rows),total=12)
    d=pd.concat(rows,ignore_index=True); s=pd.concat(summaries,ignore_index=True)
    require(len(d)==7776 and len(s)==324 and d.visit_id.nunique()==96,'RFF diagnostic counts')
    p=OUT/'rff-source/responses.parquet'; sp=OUT/'rff-source/summary.parquet'; save(d,p); save(s,sp)
    seal(OUT/'rff-source/complete.json',[p,sp,*scopefiles],rows=7776,endpoints=324,scopes=12,unique_visits=96,query_pre_reads=0,new_fits=0)
