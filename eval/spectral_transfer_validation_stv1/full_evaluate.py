"""Frozen STV1 source-query inference and post-seal spectral diagnostics.

No fitting, generator execution, query-pre, target-U or actual-H reader.
"""
from common import *
import full_capabilities as cap
import readouts,source_assets

FULL=OUT/'full'
SCORES=[f'score{i}' for i in range(6)]
LOGPS=[f'logp{i}' for i in range(6)]
PROBS=[f'p{i}' for i in range(6)]
KEYS=['endpoint_id','source_task_id','parent_role_id','role_target','query_deployment','group','material','rule','seed','visit_id']
PRED_COLS=[*KEYS,'prediction',*SCORES,*LOGPS,*PROBS]
_CACHE={}


def center(value):return value-value.mean(-1,keepdim=True)
def _list(value):return value.detach().cpu().numpy().tolist() if torch.is_tensor(value) else np.asarray(value).tolist()
def _identity(task,entry=None):
    row=dict(source_task_id=task['id'],parent_role_id=task['parent_role_id'],role_target=task['role_target'],
        query_deployment=task['query_deployment'],group=task['group'])
    if entry is not None:row.update(endpoint_id=cap.endpoint_id(entry),material=entry['material'],rule=entry['rule'],seed=int(entry.get('seed') or 0))
    return row


def weighted_moments(values,mass):
    require(values.ndim==2 and mass.shape==(len(values),) and values.dtype==mass.dtype==torch.float64
        and bool(torch.isfinite(values).all()) and bool(torch.isfinite(mass).all()) and bool((mass>0).all()),
        'STV1 finite original-mass moments')
    w=mass/mass.sum();mean=w@values;dev=values-mean;cov=dev.T@(w[:,None]*dev)
    return mean,cov


def feature_record(x,phi,mass,identity):
    mx,_=weighted_moments(x,mass);mp,cov=weighted_moments(phi,mass)
    norm_error=float((phi.square().sum(1)-1).abs().max())
    trace_error=abs(float(cov.trace()-(1-mp.square().sum())))
    require(norm_error<1e-12 and trace_error<1e-10,'STV1 fixed unit-phi moment identity')
    return dict(identity,rows=len(x),mass=float(mass.sum()),mean_x=_list(mx),mean_phi=_list(mp),
        variance_phi=_list(cov.diag()),covariance_phi=_list(cov.reshape(-1)),covariance_phi_trace=float(cov.trace()),
        phi_unit_norm_error=norm_error,phi_trace_identity_error=trace_error)


def _load_model(entry,prepared):
    checked(ROOT/entry['metadata_path'],entry['metadata_sha256'],'STV1 frozen endpoint metadata')
    meta=read(ROOT/entry['metadata_path'])
    require(meta['sha256']==entry['sha256'] and meta['optimizer']['accepted'],'STV1 accepted frozen parameter identity')
    state=load_authenticated_tensor(ROOT/entry['path'],entry['sha256'],'STV1 fixed classifier inference')
    d=167 if entry['rule']=='L' else 231
    require(state['weight'].shape==(6,d) and state['bias'].shape==(6,)
        and state['weight'].dtype==state['bias'].dtype==torch.float64
        and state['weight'].is_cuda and state['bias'].is_cuda
        and bool(torch.isfinite(state['weight']).all()) and bool(torch.isfinite(state['bias']).all()),
        'STV1 frozen six-class CUDA64 classifier')
    for key in ('mu','scale'):
        if key in state:require(torch.equal(state[key],prepared[key]),'STV1 classifier frozen '+key)
    seed=int(entry.get('seed') or 0)
    if entry['rule']!='L' and 'omega' in state:
        require(torch.equal(state['omega'],prepared['basis']['seedmaps'][str(seed)]['omega']),
            'STV1 classifier exact frozen frequency coordinate')
    return state


def forward(state,x,phi=None):
    """All six classes, no labels or routing fields accepted."""
    require(x.ndim==2 and x.shape[1]==167 and x.is_cuda and x.dtype==torch.float64
        and bool(torch.isfinite(x).all()),'STV1 finite post-only standardized input')
    weight,bias=state['weight'],state['bias']
    linear=x@weight[:,:167].T+bias
    if weight.shape[1]==167:
        require(phi is None,'STV1 L inference has no spectral branch');spectral=torch.zeros_like(linear)
    else:
        require(weight.shape[1]==231 and phi is not None and phi.shape==(len(x),64),
            'STV1 frozen Fourier design at inference');spectral=phi@weight[:,167:].T
    total=linear+spectral
    require(bool(torch.isfinite(total).all()),'STV1 finite frozen logits')
    return total,linear,spectral


def score_moment(linear,spectral,total,y,mass,identity):
    require(y.shape==mass.shape==(len(total),) and total.shape==(len(y),6),'STV1 same-row score moment')
    ml,cl=weighted_moments(center(linear),mass);mf,cf=weighted_moments(center(spectral),mass)
    mt,ct=weighted_moments(center(total),mass);w=mass/mass.sum()
    lp=total.log_softmax(1);p=lp.exp();one=F.one_hot(y,6).to(p.dtype)
    energy_l=float(w@center(linear).square().sum(1));energy_f=float(w@center(spectral).square().sum(1))
    cross=float(w@(2*center(linear)*center(spectral)).sum(1));energy_t=float(w@center(total).square().sum(1))
    require(abs(energy_l+energy_f+cross-energy_t)<1e-10*max(1.,abs(energy_t)),'STV1 centered score energy identity')
    return dict(identity,rows=len(y),mass=float(mass.sum()),linear_mean=_list(ml),Fourier_mean=_list(mf),total_mean=_list(mt),
        linear_covariance=_list(cl.reshape(-1)),Fourier_covariance=_list(cf.reshape(-1)),total_covariance=_list(ct.reshape(-1)),
        linear_energy=energy_l,Fourier_energy=energy_f,linear_Fourier_cross=cross,total_energy=energy_t,
        linear_RMS=math.sqrt(energy_l/6),Fourier_RMS=math.sqrt(energy_f/6),total_RMS=math.sqrt(energy_t/6),
        CE=float(-(w*lp[torch.arange(len(y),device=y.device),y]).sum()),
        Brier=float(w@(p-one).square().sum(1)),accuracy=float(w@total.argmax(1).eq(y).to(w.dtype)))


def prepare_training_moments(task,prepared,bundle):
    """New frozen descriptive forward on legal training data, before query."""
    guard();directory=OUT/'training-moments'/task['id'];marker=directory/'complete.json'
    registry_path=OUT/'models'/task['id']/'registry.json';model_done=OUT/'models'/task['id']/'complete.json'
    require(fs(model_done).exists(),'STV1 whole task models precede training-moment forward')
    done=sealed(model_done);require(done['source_task_id']==task['id'] and done['endpoints']==28,'STV1 source moment model closure')
    cap.bound(done,registry_path,'training-score endpoint registry')
    fingerprints={m:bundle['datasets'][m]['training_fingerprint'] for m in MATERIALS}
    if fs(marker).exists():
        result=sealed(marker)
        require(result['source_task_id']==task['id'] and result['model_registry_sha256']==sha(registry_path)
            and result['training_fingerprints']==fingerprints,'STV1 unchanged cached training moments')
        return result
    entries=read(registry_path)['endpoints'];require(len(entries)==28,'STV1 training moment fixed model inventory')
    features=[];scores=[]
    with torch.no_grad():
        for material in MATERIALS:
            guard();data=bundle['datasets'][material];x,y,mass=data['x'],data['y'],data['mass']
            phis={int(s):readouts.fourier(x,prepared['basis'],int(s)) for s in SEEDS}
            for seed in SEEDS:
                for label in range(6):
                    take=y==label;require(bool(take.any()),'STV1 training moments all six classes')
                    identity=dict(_identity(task),material=material,seed=int(seed),class_id=label,label_id=LABELS[label],
                        scope='U' if label in task['missing'] else 'C',cohort='training',coordinate='source-training-fixed')
                    features.append(feature_record(x[take],phis[int(seed)][take],mass[take],identity))
            for entry in [e for e in entries if e['material']==material]:
                state=_load_model(entry,prepared);seed=int(entry.get('seed') or 0)
                total,linear,spectral=forward(state,x,None if entry['rule']=='L' else phis[seed])
                for label in range(6):
                    take=y==label;identity=dict(_identity(task,entry),class_id=label,label_id=LABELS[label],
                        scope='U' if label in task['missing'] else 'C',cohort='training')
                    scores.append(score_moment(linear[take],spectral[take],total[take],y[take],mass[take],identity))
    require(len(features)==72 and len(scores)==168,'STV1 complete task training moments')
    fp=directory/'training-feature-moments.parquet';sp=directory/'training-score-moments.parquet'
    save(pd.DataFrame(features),fp);save(pd.DataFrame(scores),sp)
    seal(marker,[fp,sp,model_done,registry_path],source_task_id=task['id'],feature_rows=72,score_rows=168,
        model_registry_sha256=sha(registry_path),training_fingerprints=fingerprints,
        no_new_training=True,no_new_generator=True,query_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return sealed(marker)


def _prediction_frame(total,visits,identity):
    lp=total.log_softmax(1);p=lp.exp();z=total.detach().cpu().numpy();a=lp.detach().cpu().numpy();b=p.detach().cpu().numpy()
    data=dict(visit_id=list(map(str,visits)),prediction=z.argmax(1),**identity)
    data.update({k:z[:,i] for i,k in enumerate(SCORES)});data.update({k:a[:,i] for i,k in enumerate(LOGPS)});data.update({k:b[:,i] for i,k in enumerate(PROBS)})
    return pd.DataFrame(data)[PRED_COLS]


def predict():
    guard();cfg=cap._cfg();barrier=cap.gate('models',cfg);marker=FULL/'predictions-complete.json'
    if fs(marker).exists():return cap.gate('predictions',cfg)
    index=cap.registry(barrier,cfg);files=[];all_predictions=[];unlabelled_visits=set()
    for count,task in enumerate(cfg['source_tasks'],1):
        guard();directory=FULL/'predictions'/task['id'];done=directory/'complete.json'
        if not fs(done).exists():
            query=cap.query(task,'post');prepared=source_assets.prepare(task)
            with torch.no_grad():
                x=(tensor(query[REPCOLS].to_numpy(float))-prepared['mu'])/prepared['scale']
                phis={int(s):readouts.fourier(x,prepared['basis'],s) for s in SEEDS}
                feature=pd.DataFrame(dict(visit_id=query.visit_id.astype(str),source_task_id=task['id'],
                    **{v:x[:,i].detach().cpu().numpy() for i,v in enumerate(REPCOLS)}))
                phi=pd.concat([pd.DataFrame(dict(visit_id=query.visit_id.astype(str),source_task_id=task['id'],seed=int(seed),
                    **{f'phi{i:02d}':value[:,i].detach().cpu().numpy() for i in range(64)})) for seed,value in phis.items()],ignore_index=True)
                predictions=[];branches=[]
                for material,rule,seed in cap.variants():
                    entry=index[(task['id'],material,rule,seed)];state=_load_model(entry,prepared)
                    total,linear,spectral=forward(state,x,None if rule=='L' else phis[seed]);identity=_identity(task,entry)
                    predictions.append(_prediction_frame(total,query.visit_id,identity))
                    lc=linear.detach().cpu().numpy();fc=spectral.detach().cpu().numpy()
                    branches.append(pd.DataFrame(dict(visit_id=query.visit_id.astype(str),**identity,
                        **{f'linear{i}':lc[:,i] for i in range(6)},**{f'Fourier{i}':fc[:,i] for i in range(6)})))
            pred=pd.concat(predictions,ignore_index=True);branch=pd.concat(branches,ignore_index=True)
            require(len(pred)==len(branch)==672 and len(feature)==24 and len(phi)==72,'STV1 task query forward complete')
            paths=[directory/'visits.parquet',directory/'query-features.parquet',directory/'query-phi.parquet',directory/'branches.parquet']
            for frame,path in zip([pred,feature,phi,branch],paths):save(frame,path)
            seal(done,paths,source_task_id=task['id'],models=28,rows=672,query_rows=24,
                models_complete_sha256=sha(FULL/'models-complete.json'),labels_read=False,
                actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
        receipt=sealed(done)
        require(receipt['source_task_id']==task['id'] and receipt['rows']==672 and receipt['models']==28
            and receipt['models_complete_sha256']==sha(FULL/'models-complete.json') and not receipt['labels_read'],
            'STV1 cached query predictions bind own full models')
        pred=pd.read_parquet(fs(cap.bound(receipt,directory/'visits.parquet','task prediction table')))
        require(list(pred)==PRED_COLS and len(pred)==672,'STV1 exact unlabelled inference schema')
        all_predictions.append(pred);unlabelled_visits.update(pred.visit_id.astype(str))
        files.extend([done,*[ROOT/p for p in receipt['files']]])
        progress('STV1_full_source_predictions_complete',source_task_id=task['id'],index=count,total=120)
    result=pd.concat(all_predictions,ignore_index=True)
    require(len(result)==80640 and len(unlabelled_visits)==288 and result.endpoint_id.nunique()==3360
        and not result.duplicated(['endpoint_id','visit_id']).any(),'STV1 all source predictions /288 visits')
    path=FULL/'predictions/visits.parquet';save(result,path);files.append(path)
    seal(marker,files,contract_sha256=cap.contract_digest(),models=3360,source_tasks=120,
        source_task_ids=[s['id'] for s in cfg['source_tasks']],rows=80640,distinct_query_visits=288,
        models_complete_sha256=sha(FULL/'models-complete.json'),labels_read=False,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return cap.gate('predictions',cfg)


def _derived(receipt,path,purpose):
    checked(path,receipt['files'][rel(path)],purpose)
    READS.append(dict(path=rel(path),purpose=purpose,sha256=receipt['files'][rel(path)],sealed_derivative=True,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0))
    return pd.read_parquet(fs(path))


def validate_scored(frame,cfg):
    require(len(frame)==80640 and frame.endpoint_id.nunique()==3360 and frame.source_task_id.nunique()==120
        and not frame.duplicated(['endpoint_id','visit_id']).any(),'STV1 exact scored physical matrix')
    require(frame.visit_id.nunique()==288 and frame.content_id.nunique()==18
        and set(frame.content_id)==set(cfg['expected_query_contents']),'STV1 actual source query coverage')
    visits=frame[['visit_id','content_id','protocol','label_id']].drop_duplicates()
    require(len(visits)==288 and visits.visit_id.is_unique
        and visits.groupby(['protocol','content_id']).size().eq(4).all()
        and visits.groupby('label_id').content_id.nunique().eq(3).all(),
        'STV1 288 distinct visits, four repeats and three query contents per business')
    require((frame.protocol==frame.query_deployment).all()
        and (frame.prediction.to_numpy(int)==frame[SCORES].to_numpy(float).argmax(1)).all(),
        'STV1 actual query deployment and frozen decisions')
    y=truths(frame);lp=frame[LOGPS].to_numpy(float);p=frame[PROBS].to_numpy(float)
    require(np.isfinite(frame[SCORES+LOGPS+PROBS].to_numpy(float)).all()
        and np.max(np.abs(np.exp(lp)-p))<1e-12 and np.max(np.abs(p.sum(1)-1))<1e-12,
        'STV1 complete finite prediction probabilities')
    for task in cfg['source_tasks']:
        part=frame[frame.source_task_id.eq(task['id'])]
        require(len(part)==672 and part.visit_id.nunique()==24 and set(part.content_id)==set(task['validation_contents'])
            and not set(part.content_id)&set(task['train_contents'])
            and np.array_equal(part.is_U.to_numpy(bool),np.isin(y[part.index.to_numpy()],task['missing'])),
            'STV1 scored task exact held content and U membership')
    return dict(passed=True,rows=80640,models=3360,source_tasks=120,query_contents=18,unique_query_visits=288,
        repeated_role_query_rows=2880,query_U_per_task=8,query_C_per_task=16,source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0)


def score():
    guard();cfg=cap._cfg();pred_barrier=cap.gate('predictions',cfg);marker=FULL/'scoring-input-complete.json'
    if fs(marker).exists():return sealed(marker)
    pred=_derived(pred_barrier,FULL/'predictions/visits.parquet','STV1 sealed label-free predictions')
    frames=[]
    for task in cfg['source_tasks']:
        labels=cap.query(task,'label');part=pred[pred.source_task_id.eq(task['id'])].copy()
        require(set(part.visit_id)==set(labels.visit_id),'STV1 query label keys exactly match frozen predictions')
        frame=part.merge(labels,on='visit_id',validate='many_to_one',sort=False);frame['true_class']=truths(frame)
        frames.append(frame)
    scored=pd.concat(frames,ignore_index=True);validation=validate_scored(scored,cfg)
    path=FULL/'scored/visits.parquet';save(scored,path);vp=FULL/'scored/validation.json';write(vp,validation)
    seal(marker,[path,vp],contract_sha256=cap.contract_digest(),models=3360,source_tasks=120,
        source_task_ids=[s['id'] for s in cfg['source_tasks']],rows=80640,
        predictions_complete_sha256=sha(FULL/'predictions-complete.json'),
        labels_after_all_predictions=True,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return sealed(marker)


def feature_relation(training,reference,identity):
    tx=np.asarray(training['mean_x'],float);rx=np.asarray(reference['mean_x'],float)
    tp=np.asarray(training['mean_phi'],float);rp=np.asarray(reference['mean_phi'],float)
    tc=np.asarray(training['covariance_phi'],float).reshape(64,64);rc=np.asarray(reference['covariance_phi'],float).reshape(64,64)
    dx=tx-rx;dp=tp-rp
    return dict(identity,delta_x_RMS=float(np.sqrt(np.mean(dx*dx))),delta_phi_RMS=float(np.sqrt(np.mean(dp*dp))),
        finite_RFF_mean_distance_squared=float(dp@dp),centered_phi_covariance_RMSE=float(np.sqrt(np.mean((tc-rc)**2))),
        origin_phi_variance_trace=float(training['covariance_phi_trace']),reference_phi_variance_trace=float(reference['covariance_phi_trace']),
        reference_is_target_U_training=False,coordinate='same fixed source scope',OOF=identity['relation']!='training-to-RR')


def branch_rows(branch,scored):
    keys=['endpoint_id','visit_id'];labels=scored[[*keys,'true_class','is_U','content_id','label_id','prediction']]
    joined=branch.merge(labels,on=keys,validate='one_to_one',sort=False)
    linear=joined[[f'linear{i}' for i in range(6)]].to_numpy(float);spectral=joined[[f'Fourier{i}' for i in range(6)]].to_numpy(float)
    total=linear+spectral;y=joined.true_class.to_numpy(int);r=np.arange(len(y))
    altered=total.copy();altered[r,y]=-np.inf;k=altered.argmax(1)
    lm=linear[r,y]-linear[r,k];fm=spectral[r,y]-spectral[r,k];tm=total[r,y]-total[r,k]
    require(np.max(np.abs(lm+fm-tm))<1e-10,'STV1 frozen query fixed competitor margin decomposition')
    joined['competitor']=k;joined['linear_margin']=lm;joined['Fourier_margin']=fm;joined['total_margin']=tm
    for prefix,z in [('linear',linear),('Fourier',spectral),('total',total)]:
        z=z-z.mean(1,keepdims=True);joined[prefix+'_RMS']=np.sqrt((z*z).mean(1))
    joined['correct']=joined.prediction.eq(joined.true_class)
    return joined


def diagnostics():
    """Offline class-conditional moments after all source labels are unlocked."""
    guard();cfg=cap._cfg();pred_barrier=cap.gate('predictions',cfg);model_barrier=cap.gate('models',cfg)
    scoring=sealed(FULL/'scoring-input-complete.json');marker=FULL/'query-diagnostics/complete.json'
    if fs(marker).exists():return sealed(marker)
    scored=_derived(scoring,FULL/'scored/visits.parquet','STV1 scored derivative for offline diagnostics')
    features=[];scoremom=[];relations=[];projected=[];allbranches=[]
    for count,task in enumerate(cfg['source_tasks'],1):
        guard();identity=_identity(task);current=scored[scored.source_task_id.eq(task['id'])].copy()
        labels=current[['visit_id','content_id','label_id','true_class','is_U']].drop_duplicates()
        require(len(labels)==24 and labels.visit_id.is_unique,'STV1 diagnostic actual query row keys')
        directory=FULL/'predictions'/task['id']
        xf=_derived(pred_barrier,directory/'query-features.parquet','STV1 frozen query x derivative').merge(labels,on='visit_id',validate='one_to_one')
        pf=_derived(pred_barrier,directory/'query-phi.parquet','STV1 frozen query phi derivative').merge(labels,on='visit_id',validate='many_to_one')
        br=_derived(pred_barrier,directory/'branches.parquet','STV1 frozen query actual branch derivative')
        branch=branch_rows(br,current);allbranches.append(branch)
        train_marker=OUT/'training-moments'/task['id']/'complete.json';cap.bound(model_barrier,train_marker,'training moments')
        tr=sealed(train_marker)
        train_features=_derived(tr,train_marker.parent/'training-feature-moments.parquet','STV1 frozen source training phi moments')
        train_scores=_derived(tr,train_marker.parent/'training-score-moments.parquet','STV1 frozen source training actual scores')
        query_index={}
        with torch.no_grad():
            for seed in SEEDS:
                ph=pf[pf.seed.eq(int(seed))].merge(xf[['visit_id',*REPCOLS]],on='visit_id',validate='one_to_one')
                for label in range(6):
                    d=ph[ph.true_class.eq(label)]
                    rec=feature_record(tensor(d[REPCOLS].to_numpy(float)),tensor(d[[f'phi{i:02d}' for i in range(64)]].to_numpy(float)),
                        tensor(np.full(len(d),1/len(d))),dict(identity,material='QUERY',seed=int(seed),class_id=label,label_id=LABELS[label],
                            scope='U' if label in task['missing'] else 'C',cohort='query',coordinate='source-training-fixed'))
                    features.append(rec);query_index[(int(seed),label)]=rec
            for (eid,material,rule,seed),part in branch.groupby(['endpoint_id','material','rule','seed'],sort=True):
                for label in range(6):
                    d=part[part.true_class.eq(label)]
                    linear=tensor(d[[f'linear{i}' for i in range(6)]].to_numpy(float));spectral=tensor(d[[f'Fourier{i}' for i in range(6)]].to_numpy(float))
                    rec=score_moment(linear,spectral,linear+spectral,tensor(np.full(len(d),label),torch.long),tensor(np.full(len(d),1/len(d))),
                        dict(identity,endpoint_id=eid,material=material,rule=rule,seed=int(seed),class_id=label,label_id=LABELS[label],
                            scope='U' if label in task['missing'] else 'C',cohort='query'))
                    rec.update(linear_margin=float(d.linear_margin.mean()),Fourier_margin=float(d.Fourier_margin.mean()),total_margin=float(d.total_margin.mean()))
                    scoremom.append(rec)
                    old=train_scores[(train_scores.endpoint_id==eid)&train_scores.class_id.eq(label)]
                    require(len(old)==1,'STV1 same trained model/class projection reference');old=old.iloc[0]
                    dl=np.asarray(old.linear_mean)-np.asarray(rec['linear_mean']);df=np.asarray(old.Fourier_mean)-np.asarray(rec['Fourier_mean'])
                    projected.append(dict(identity,endpoint_id=eid,material=material,rule=rule,seed=int(seed),class_id=label,label_id=LABELS[label],
                        scope=rec['scope'],linear_mean_shift_norm=float(np.linalg.norm(dl)),Fourier_mean_shift_norm=float(np.linalg.norm(df)),
                        total_mean_shift_norm=float(np.linalg.norm(dl+df)),training_CE=float(old.CE),query_CE=rec['CE'],
                        training_Brier=float(old.Brier),query_Brier=rec['Brier'],OOF=True))
        for seed in SEEDS:
            for label in range(6):
                rr=train_features[train_features.material.eq('RR')&train_features.seed.eq(seed)&train_features.class_id.eq(label)]
                require(len(rr)==1,'STV1 one RR training class moment');rr=rr.iloc[0]
                for material in MATERIALS:
                    train=train_features[train_features.material.eq(material)&train_features.seed.eq(seed)&train_features.class_id.eq(label)]
                    require(len(train)==1,'STV1 same-scope generated/real training class moment');train=train.iloc[0]
                    base=dict(identity,material=material,seed=int(seed),class_id=label,label_id=LABELS[label],scope='U' if label in task['missing'] else 'C')
                    relations.append(feature_relation(train,rr,dict(base,relation='training-to-RR')))
                    relations.append(feature_relation(train,query_index[(int(seed),label)],dict(base,relation='training-to-query')))
                relations.append(feature_relation(rr,query_index[(int(seed),label)],dict(base,material='RR',relation='RR-to-query')))
        progress('STV1_full_query_diagnostics_complete',index=count,total=120,source_task_id=task['id'])
    feature_frame=pd.DataFrame(features);model_frame=pd.DataFrame(scoremom);transfer=pd.DataFrame(relations)
    projection=pd.DataFrame(projected);branches=pd.concat(allbranches,ignore_index=True)
    return seal_diagnostic_tables(feature_frame,model_frame,transfer,projection,branches)


def seal_diagnostic_tables(feature_frame,model_frame,transfer,projection,branches):
    """Shared real/synthetic closeout path; no classification or fitting."""
    guard();marker=FULL/'query-diagnostics/complete.json'
    require(len(feature_frame)==2160 and len(model_frame)==20160 and len(transfer)==19440 and len(projection)==20160
        and len(branches)==80640,'STV1 complete fixed query spectral diagnostic grid')
    transfer_fields=['delta_x_RMS','delta_phi_RMS','finite_RFF_mean_distance_squared','centered_phi_covariance_RMSE',
        'origin_phi_variance_trace','reference_phi_variance_trace']
    feature_summary=transfer.groupby(['relation','material','query_deployment','scope'],sort=True)[transfer_fields].mean().reset_index()
    branch_fields=['linear_RMS','Fourier_RMS','total_RMS','linear_margin','Fourier_margin','total_margin','CE','Brier','accuracy']
    branch_summary=model_frame.groupby(['material','rule','query_deployment','scope'],sort=True)[branch_fields].mean().reset_index()
    project_fields=['linear_mean_shift_norm','Fourier_mean_shift_norm','total_mean_shift_norm','training_CE','query_CE','training_Brier','query_Brier']
    projection_summary=projection.groupby(['material','rule','query_deployment','scope'],sort=True)[project_fields].mean().reset_index()
    data={'query-feature-moments':feature_frame,'query-model-score-moments':model_frame,'spectral-transfer-ledger':transfer,
        'projected-transfer-ledger':projection,'fixed-query-branch-rows':branches,'spectral-transfer-summary':feature_summary,
        'branch-summary':branch_summary,'projected-transfer-summary':projection_summary}
    files=[]
    for name,frame in data.items():
        path=marker.parent/(name+'.parquet');save(frame,path);files.append(path)
    seal(marker,files,contract_sha256=cap.contract_digest(),models=3360,source_tasks=120,scored_rows=80640,
        scoring_input_sha256=sha(FULL/'scoring-input-complete.json'),predictions_complete_sha256=sha(FULL/'predictions-complete.json'),
        source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0,no_new_training=True,
        interpretation='within-scope scalar moments; train/query shift includes content differences; no cross-scope vector averaging')
    return sealed(marker)
