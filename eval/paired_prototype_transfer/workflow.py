"""PTP1 scoped calibration, post-only selection and complete role endpoints."""
from common import *
import coordinates
import metric
import lda
import numeric
import prototypes
from generate_oof import generate_source

_PREPARED={}
_METRICS={}


def _verify_files(marker):
    m=read(marker);require(m['passed'],'Unaccepted local result')
    for key,value in m['files'].items():checked(ROOT/key,value,'sealed PTP1 result')
    return m


def _seal(marker,files,**fields):
    require(not marker.exists(),'Completed scope immutable')
    write(marker,dict(passed=True,files={rel(p):sha(p) for p in files},**fields))


def _tensor_table(frame,values):
    out=frame[['visit_token','protocol','content_id','label_id']].copy().reset_index(drop=True)
    out[REPCOLS]=values.detach().cpu().numpy();return out


def calibration(r):
    """Source P/G queries and CORAL held data never enter their fitted scopes."""
    base=OUT/'calibration'/r['id'];marker=base/'complete.json'
    methods=['P','G','Post','Raw'] if r['kind']=='outer' else ['Post']
    if marker.exists():
        m=_verify_files(marker);require(m['methods']==methods and m['C_folds']==r['C_folds'],'Calibration identity')
        return artifact(base/'delta.pt')
    records=[];files=[]
    for f in r['C_folds']:
        guard();idx=f['index'];fp=base/('fold-'+str(idx));pm=fp/'predictions-complete.json'
        if pm.exists():
            _verify_files(pm);prediction=artifact(fp/'predicted-centers.pt')
        else:
            held=f['held_contents'];train=sorted(set(r['train_contents'])-set(held))
            source=package(r,'source-post',train,purpose='C-fold-training-source-post')
            cp=package(r,'C-post',f['train_contents'],purpose='C-fold-training-C-post')
            s=coordinates.fit(source,cp)
            postquery=package(r,'source-post',held,purpose='C-fold-held-source-post-query')
            transformed=coordinates.inverse(s,coordinates.coral(s,tensor(postquery[REPCOLS]),postquery.protocol))
            predpost=prototypes.content_means(postquery,transformed)
            prediction={'Post':predpost}
            if r['kind']=='outer':
                pre=package(r,'source-pre',held,purpose='C-fold-held-source-pre-query')
                prediction['Raw']=prototypes.content_means(pre)
                flow=package(r,'source-pre-flow',held,purpose='C-fold-held-source-pre-flow-query')
                flow['local_visit']=flow.visit_token
                flow['content_token']=flow.content_id.map(lambda x:token('pq-content:',x))
                for kind in ['P','G']:
                    views=generate_source(r,kind,idx,flow)
                    means=prototypes.parent_average(views)
                    prediction[kind]=prototypes.content_means(means)
            require(set(prediction)==set(methods),'Fold methods incomplete')
            require(all(set(v)==set(held) for v in prediction.values()),'Predicted held content coverage')
            put(fp/'predicted-centers.pt',prediction,role_id=r['id'],fold=idx,methods=methods,held_contents=held,
                target_held_post_consumed=False)
            _seal(pm,[fp/'predicted-centers.pt',fp/'predicted-centers.json'],role_id=r['id'],fold=idx,methods=methods,
                  target_held_post_consumed=False)
        # This explicit barrier precedes every scoring-only held target read.
        _verify_files(pm)
        target=package(r,'C-post',f['held_contents'],purpose='sealed-C-fold-held-post-center-target')
        actual=prototypes.content_means(target)
        labels=target.groupby('content_id').label_id.first().to_dict()
        for method in methods:
            for content in sorted(actual):
                delta=actual[content]-prediction[method][content]
                record=dict(role_id=r['id'],kind=r['kind'],fold=idx,method=method,content_id=content,label_id=labels[content])
                record.update(zip(REPCOLS,delta.detach().cpu().tolist()));records.append(record)
        files.extend([fp/'predictions-complete.json',fp/'predicted-centers.pt',fp/'predicted-centers.json'])
    errors=pd.DataFrame(records);delta={}
    for method in methods:
        d=errors[errors.method==method]
        expected=16 if r['kind']=='outer' else 12
        require(len(d)==expected and d.content_id.nunique()==expected,'Each C content must be held exactly once')
        counts=d.groupby('label_id').size();require(len(counts)==4 and counts.eq(expected//4).all(),'C class equal calibration support')
        # Average within each business, then across the four businesses.
        values=tensor(d[REPCOLS]);ys=truths(d)
        delta[method]=torch.stack([values[np.flatnonzero(ys==y)].mean(0) for y in sorted(set(ys.tolist()))]).mean(0)
    p=base/'errors.parquet';save(errors,p);files.append(p)
    put(base/'delta.pt',delta,role_id=r['id'],methods=methods,coordinate='raw167',strength=1.)
    files.extend([base/'delta.pt',base/'delta.json'])
    _seal(marker,files,role_id=r['id'],methods=methods,C_folds=r['C_folds'],held_contents_per_method=expected,
          target_U_reads=0,H_reads=0,source_query_pre_reads=0)
    progress('C_calibration_complete',role_id=r['id'],task_kind=r['kind'])
    return delta


def full_views(r,kind):
    e=contract()['full_views'][r['id']][kind];p=ROOT/e['path']
    certified_old(p,'full source M8');certified_old(ROOT/e['metadata_path'],'full source M8 metadata')
    m=read(ROOT/e['metadata_path'])
    require(m['input_sha256']==contract()['kernel_assets'][r['id']][kind]['full']['input_sha256'],'Full views and kernel input differ')
    cols=['visit_token','protocol','content_id','label_id','view']
    rawcols=['Z167-POS_'+v for v in REPCOLS]
    d=pd.read_parquet(p,columns=cols+rawcols).rename(columns=dict(zip(rawcols,REPCOLS)))
    require(len(d)==2304 and d.visit_token.nunique()==288 and not d.duplicated(['visit_token','view']).any(),'Full M8 coverage')
    require(set(d.protocol)==set(r['sources']) and set(d.content_id)==set(r['train_contents']),'Full M8 source-only scope')
    require(d.groupby('visit_token').size().eq(8).all() and set(d.view)==set(range(8)),'M8 parent counts')
    audit_read(p,'full-source-M8-view',role_id=r['id'],kind=kind,columns=cols+rawcols,rows=len(d))
    return d


def prepare(r):
    """Return a frozen raw/standardized prototype bundle, without query reads."""
    base=OUT/'prepared'/r['id'];marker=base/'complete.json'
    if r['id'] in _PREPARED:return _PREPARED[r['id']]
    if marker.exists():
        _verify_files(marker);out=artifact(base/'bundle.pt')
        if len(_PREPARED)>=8:_PREPARED.pop(next(iter(_PREPARED)))
        _PREPARED[r['id']]=out;return out
    delta=calibration(r)
    source=package(r,'source-post');cp=package(r,'C-post')
    s=coordinates.fit(source,cp);sigma=metric.build(s)
    real=prototypes.partial_means(cp)
    post=prototypes.class_means(source,coordinates.inverse(s,s['aux']))
    means={}
    postcal=post.clone()
    for y in range(6):postcal[y]=real[y] if y in real else post[y]+delta['Post']
    means['Post-Proto-Cal']=(postcal-s['mu'])/s['scale']
    allraw={'Post':post}
    if r['kind']=='outer':
        pre=package(r,'source-pre');raw=prototypes.class_means(pre);allraw['Raw']=raw
        rawcal=raw.clone()
        for y in range(6):rawcal[y]=real[y] if y in real else raw[y]+delta['Raw']
        means['RawPre-Proto-Cal']=(rawcal-s['mu'])/s['scale']
        for kind in ['P','G']:
            v=full_views(r,kind);parent=prototypes.parent_average(v)
            rawm=prototypes.class_means(parent);allraw[kind]=rawm
            cal=rawm.clone();zero=rawm.clone()
            for y in range(6):
                cal[y]=real[y] if y in real else rawm[y]+delta[kind]
                zero[y]=real[y] if y in real else rawm[y]
            means[('P' if kind=='P' else 'G')+'-Proto-Cal']=(cal-s['mu'])/s['scale']
            if kind=='P':means['P-Proto-0']=(zero-s['mu'])/s['scale']
    out=dict(mu=s['mu'],scale=s['scale'],Sigma=sigma,means=means,raw_source_means=allraw,
             delta_raw=delta,metric_audit=s['metric_audit'],coordinate_audit=s['coordinate_audit'])
    require(set(means)==(set(PROTO_ARMS) if r['kind']=='outer' else {'Post-Proto-Cal'}),'Prototype arm coverage')
    put(base/'bundle.pt',out,role_id=r['id'],task_kind=r['kind'],means_arms=sorted(means),coordinate='shared-post-standardized')
    _seal(marker,[base/'bundle.pt',base/'bundle.json'],role_id=r['id'],task_kind=r['kind'])
    if len(_PREPARED)>=8:_PREPARED.pop(next(iter(_PREPARED)))
    _PREPARED[r['id']]=out
    return out


def lda_endpoint(r,arm,gamma,path=None):
    b=prepare(r);key=(r['id'],float(gamma))
    if key not in _METRICS:
        if len(_METRICS)>=32:_METRICS.pop(next(iter(_METRICS)))
        _METRICS[key]=metric.shrink(b['Sigma'],gamma)
    sig,metriclog=_METRICS[key]
    model,log=lda.fit(b['means'][arm],sig,b['mu'],b['scale'],dict(role_id=r['id'],arm=arm,gamma=float(gamma)))
    log['metric']=metriclog
    if path is not None:
        if path.exists():
            meta=read(path.with_suffix('.json'));require(meta['role_id']==r['id'] and meta['arm']==arm and meta['gamma']==float(gamma),'LDA cached identity')
            old=artifact(path)
            require(all(torch.equal(model[k],old[k]) for k in model),'LDA cached exact parameter replay')
            return old,meta['optimizer']
        put(path,model,role_id=r['id'],arm=arm,gamma=float(gamma),optimizer=log)
    return model,log


def matched_endpoint(r,path=None):
    b=prepare(r);source=package(r,'source-post');cp=package(r,'C-post')
    s=dict(mu=b['mu'],scale=b['scale'],source=source,cp=cp)
    views=full_views(r,'P')
    material,audit=prototypes.matched_material(r,s,views,b['delta_raw']['P'],b['means']['P-Proto-Cal'])
    t=float(r['ptp_t']);h=hashlib.sha256()
    for key in ['x','y','mass','mu','scale']:
        a=material[key].detach().cpu().contiguous().numpy();h.update(key.encode());h.update(a.tobytes())
    h.update(str(t).encode());fingerprint=h.hexdigest()
    if path is not None and path.exists():
        meta=read(path.with_suffix('.json'));require(meta['training_fingerprint']==fingerprint and meta['optimizer']['accepted'],'Matched LR cache identity')
        model=artifact(path);theta=torch.cat([model['weight'],model['bias'][:,None]],1)
        _,_,replay=numeric.audit(theta,material['x'],material['y'],material['mass'],t)
        require(replay['max_gradient']<=1e-5,'Cached LR original gradient');return model,meta['optimizer']
    model,log=numeric.fit(material['x'],material['y'],material['mass'],t,dict(role_id=r['id'],arm='P-Matched-LR'))
    model.update(mu=b['mu'],scale=b['scale'])
    if path is not None:put(path,model,role_id=r['id'],arm='P-Matched-LR',t=t,training_fingerprint=fingerprint,optimizer=log,material_audit=audit)
    return model,log


def source_candidates():
    files=[]
    for i,r in enumerate(contract()['source_tasks']):
        for gamma in GAMMAS:
            p=OUT/'selection/candidates'/r['id']/('gamma-'+str(gamma)+'.pt')
            lda_endpoint(r,'Post-Proto-Cal',gamma,p);files.extend([p,p.with_suffix('.json')])
        progress('P2_source_candidates',completed=i+1,total=120)
    _seal(OUT/'selection/candidates/complete.json',files,endpoints=480,source_tasks=120)


def select():
    root=OUT/'selection';predmarker=root/'predictions/complete.json'
    if not predmarker.exists():
        rows=[]
        for r in contract()['source_tasks']:
            q=source_query(r,'post');raw=tensor(q[REPCOLS])
            for gamma in GAMMAS:
                m=artifact(root/'candidates'/r['id']/('gamma-'+str(gamma)+'.pt'))
                z=lda.predict(m,raw);lp=z.log_softmax(1)
                for visit,values in zip(q.visit_id,lp.detach().cpu().tolist()):
                    rows.append(dict(task_id=r['id'],parent_role_id=r['parent_role_id'],gamma=gamma,visit_id=visit,
                                     **dict(zip(['logp'+str(j) for j in range(6)],values))))
        p=root/'predictions/visits.parquet';save(pd.DataFrame(rows),p)
        _seal(predmarker,[p],rows=len(rows),source_tasks=120)
    _verify_files(predmarker);d=pd.read_parquet(root/'predictions/visits.parquet')
    scores=[]
    for r in contract()['source_tasks']:
        labels=source_query(r,'label');a=d[d.task_id==r['id']].merge(labels,on='visit_id',validate='many_to_one')
        ys=truths(a);a['true_class']=ys
        ce=-a[['logp'+str(j) for j in range(6)]].to_numpy()[np.arange(len(a)),ys]
        a['CE']=ce;a['is_U']=np.isin(ys,r['missing'])
        for gamma in GAMMAS:
            g=a[(a.gamma==gamma)&a.is_U];require(len(g)==8,'Eight U-query visits per gamma')
            scores.append(dict(task_id=r['id'],parent_role_id=r['parent_role_id'],role_target=r['role_target'],
                               query_deployment=r['target'],gamma=gamma,CE=float(g.CE.mean()),U_rows=8))
    result=[];sf=pd.DataFrame(scores)
    for r in contract()['roles']:
        values=sf[sf.parent_role_id==r['id']].groupby('gamma').CE.mean()
        require(len(values)==4,'Four source-only gamma scores')
        best=float(values.min());gamma=max(float(g) for g in values.index if values[g]<=best+1e-12)
        result.append(dict(role_id=r['id'],gamma=gamma,CE=float(values[gamma]),source_tasks=2,U_query_rows=16))
    p=root/'gamma-selections.parquet';save(pd.DataFrame(result),p);sp=root/'source-scores.parquet';save(sf,sp)
    _seal(root/'complete.json',[p,sp],roles=60,source_tasks=120,selection_metric='Post-Proto-Cal U CE',actual_H_reads=0)
    return result


def train():
    _verify_files(OUT/'selection/complete.json')
    choices=pd.read_parquet(OUT/'selection/gamma-selections.parquet').set_index('role_id').gamma.to_dict()
    files=[];endpoints=[]
    for i,r in enumerate(contract()['roles']):
        gamma=float(choices[r['id']]);prepare(r)
        for arm in ARMS:
            if arm in {'S','L-P'}:
                src=contract()['historical_models'][r['id']][arm];p=ROOT/src['path'];model=artifact(p)
                meta=read(p.with_suffix('.json'));info=dict(role_id=r['id'],arm=arm,path=rel(p),sha256=src['sha256'],historical=True)
                files.extend([p,p.with_suffix('.json')])
            else:
                p=OUT/'models'/r['id']/(arm+'.pt')
                model,log=(matched_endpoint(r,p) if arm=='P-Matched-LR' else lda_endpoint(r,arm,gamma,p))
                info=dict(role_id=r['id'],arm=arm,path=rel(p),sha256=sha(p),historical=False,gamma=gamma)
                files.extend([p,p.with_suffix('.json')])
            ep=OUT/'models/endpoints'/r['id']/(arm+'.json')
            if ep.exists():require(read(ep)==info,'Endpoint metadata changed')
            else:write(ep,info)
            files.append(ep);endpoints.append(info)
        progress('P3_model_role_complete',completed=i+1,total=60)
    _seal(OUT/'models/complete.json',files,endpoints=480,task_ids=[r['id'] for r in contract()['roles']],
          logical_arms=8,new_LDA=300,new_LR=60,historical=120,endpoint_inventory=endpoints)
