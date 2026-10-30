"""RBD1 fixed-model statistics from the globally sealed scored derivative.

Only post predictions and score-only labels are consumed. No fitting, model
or raw H reader is imported. All seeds retain complete confusion matrices;
their metrics, rather than probabilities, are averaged into logical rules.
"""
from common import *

FULL=OUT/'full';DEST=FULL/'statistics'
BOOTSTRAP_SEED=2026102801
METHODS=('B00','B10','B01','B11')
LOGICAL_RULES=[(m,k) for m in MATERIALS for k in METHODS]+[(m,k) for m in TRAIN_MATERIALS for k in RULES]
ARMS=[m+'::'+k for m,k in LOGICAL_RULES]
VARIANTS=[(m,k,0) for m in MATERIALS for k in ('B00',)]+[
    (m,k,int(s)) for m in MATERIALS for k in ('B10','B01','B11') for s in SEEDS]+[
    (m,k,int(s)) for m in TRAIN_MATERIALS for k in RULES for s in SEEDS]
V=len(VARIANTS)
VIDS=[m+'::'+k+'::s'+str(s) for m,k,s in VARIANTS]
METRICS=['F1_U','F1_C','F1_all','accuracy_U','accuracy_C','accuracy_all',
    'CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
    'correct_U','correct_C','correct_all','errors_U','errors_C','errors_all',
    'C_to_U','U_to_C','U_internal_wrong','C_internal_wrong']


def arm_key(material,method):return material+'::'+method
def variants_for(arm):return [i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==arm]
def seeds_for(arm):return [s for m,k,s in VARIANTS if arm_key(m,k)==arm]


def fixed_primary():
    def entry(name,terms):return dict(name=name,terms=terms)
    return [
        entry('R1-LOCK-vs-J-R-ID',{'R-ID::LOCK':1.,'R-ID::B11':-1.}),
        entry('R2-RF167-vs-J-R-ID',{'R-ID::RF167':1.,'R-ID::B11':-1.}),
        entry('R3-LOCK-vs-LR-R-ID',{'R-ID::LOCK':1.,'R-ID::B00':-1.}),
        entry('R4-RF167-vs-LR-R-ID',{'R-ID::RF167':1.,'R-ID::B00':-1.}),
        entry('R5-LOCK-material-interaction',{'R-ID::LOCK':1.,'R-ID::B11':-1.,'RR::LOCK':-1.,'RR::B11':1.}),
        entry('R6-RF167-material-interaction',{'R-ID::RF167':1.,'R-ID::B11':-1.,'RR::RF167':-1.,'RR::B11':1.}),
        entry('R7-LOCK-R-ID-vs-S',{'R-ID::LOCK':1.,'S::LOCK':-1.}),
        entry('R8-RF167-R-ID-vs-S',{'R-ID::RF167':1.,'S::RF167':-1.})]


def _cfg():
    import full_contract
    return full_contract.contract()


def truths(frame):
    y=frame.label_id.map(dict(zip(LABELS,range(6))))
    require(y.notna().all(),'RBD1 scored labels must be six registered businesses')
    return y.to_numpy(int)


def logical_reduce(physical):
    return np.stack([physical[...,variants_for(arm)].mean(-1) for arm in ARMS],-1)


def f1_numpy(cm):
    tp=np.diagonal(cm,axis1=-2,axis2=-1);den=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp,den,out=np.zeros_like(tp,dtype=float),where=den>0)


def estimand_numpy(cube,multiplicities=None):
    cm=cube.sum(3) if multiplicities is None else np.einsum('bc,pgvcij->bpgvij',multiplicities,cube)
    f=f1_numpy(cm)
    if multiplicities is None:
        physical=np.stack([np.take(f[:,g],MASKS[group],axis=-1).mean(-1).mean(0)
            for g,group in enumerate(MASKS)]).mean(0)
    else:
        physical=np.stack([np.take(f[:,:,g],MASKS[group],axis=-1).mean(-1).mean(1)
            for g,group in enumerate(MASKS)],1).mean(1)
    return physical,logical_reduce(physical)


def content_multiplicities(contents,business_by_content,draws=10000,seed=BOOTSTRAP_SEED):
    rng=np.random.default_rng(seed);counts=np.zeros((draws,len(contents)),dtype=np.float64)
    for label in LABELS:
        ix=np.array([i for i,c in enumerate(contents) if business_by_content[c]==label])
        require(len(ix)==5,'RBD1 five global contents per business')
        chosen=rng.choice(ix,size=(draws,len(ix)),replace=True)
        np.add.at(counts,(np.repeat(np.arange(draws),len(ix)),chosen.ravel()),1.)
    return counts


def _clock_active():
    import common
    return common._CLOCK is not None


def bootstrap_cuda(cube,multiplicities,chunk=64):
    require(torch.cuda.is_available(),'RBD1 statistical CUDA required')
    c=tensor(cube);values=[]
    for start in range(0,len(multiplicities),chunk):
        if _clock_active():guard()
        cm=torch.einsum('bc,pgvcij->bpgvij',tensor(multiplicities[start:start+chunk]),c)
        tp=cm.diagonal(dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
        f=torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        physical=torch.stack([f[:,:,g,:][...,MASKS[group]].mean(-1).mean(1)
            for g,group in enumerate(MASKS)],1).mean(1)
        values.append(physical.cpu().numpy())
    physical=np.concatenate(values)
    return physical,logical_reduce(physical)


def validate(frame,receipt,cfg):
    required={'role_id','target','group','material','method','seed','visit_id','prediction',
        'content_id','label_id','is_U'}|{f'logp{j}' for j in range(6)}|{f'p{j}' for j in range(6)}
    require(required<=set(frame),'RBD1 complete scored derivative schema')
    require(len(ARMS)==48 and V==124 and len(set(VARIANTS))==124,'RBD1 fixed rule inventory')
    require(len(frame)==178560 and frame.role_id.nunique()==60 and frame.visit_id.nunique()==480
        and frame.content_id.nunique()==30,'RBD1 scored population: 60 roles/480 visits/30 contents')
    require(set(frame[['material','method','seed']].itertuples(index=False,name=None))==set(VARIANTS),
        'RBD1 complete 124 physical variants; B00 aliases have only seed0')
    require(not frame.duplicated(['role_id','material','method','seed','visit_id']).any(),
        'RBD1 no duplicate physical scored row')
    sizes=frame.groupby(['role_id','material','method','seed']).size()
    require(len(sizes)==7440 and sizes.eq(24).all(),'RBD1 all 7440 endpoints each24 held visits')
    require(set(frame.target)==set(PROTOCOLS) and set(frame.group)==set(MASKS)
        and set(frame.label_id)==set(LABELS),'RBD1 deployment/mask/label registry')
    if cfg.get('roles'):
        require(set(frame.role_id)=={r['id'] for r in cfg['roles']},'RBD1 exact sixty registered roles')
    for role_id,role_frame in frame.groupby('role_id',sort=False):
        require(role_frame.target.nunique()==role_frame.group.nunique()==1,'RBD1 immutable role identity')
        parents=role_frame[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        require(len(parents)==24 and parents.content_id.nunique()==6
            and parents.groupby('content_id').size().eq(4).all() and parents.label_id.nunique()==6,
            'RBD1 six held content/four repetitions per role')
        group=role_frame.group.iloc[0]
        require(np.array_equal(np.isin(truths(role_frame),MASKS[group]),role_frame.is_U.to_numpy(bool)),
            'RBD1 true-label C/U mask replay')
    identity=frame.groupby('visit_id').agg(contents=('content_id','nunique'),labels=('label_id','nunique'))
    require(identity.eq(1).all().all(),'RBD1 global visit/content/label identity')
    probabilities=frame[[f'p{j}' for j in range(6)]].to_numpy(float)
    logp=frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
    require(np.isfinite(probabilities).all() and np.isfinite(logp).all()
        and (probabilities>=0).all() and (probabilities<=1).all(),'RBD1 finite probability/log-probability')
    softmax_error=float(np.max(np.abs(np.exp(logp)-probabilities)))
    require(softmax_error<=1e-10 and np.max(np.abs(probabilities.sum(1)-1))<=1e-10
        and np.array_equal(logp.argmax(1),frame.prediction.to_numpy(int)),'RBD1 frozen probability/argmax replay')
    if all(f'score{j}' in frame for j in range(6)):
        score=frame[[f'score{j}' for j in range(6)]].to_numpy(float);z=score-score.max(1,keepdims=True)
        lp=z-np.log(np.exp(z).sum(1,keepdims=True))
        require(np.isfinite(score).all() and np.max(np.abs(lp-logp))<=1e-10,'RBD1 raw-logit logsoftmax replay')
    require(receipt.get('rows')==178560 and receipt.get('endpoints')==7440,'RBD1 scored seal dimensions')
    return dict(passed=True,rows=178560,roles=60,physical_endpoints=7440,physical_variants=124,
        logical_rules=48,unique_visits=480,unique_contents=30,softmax_max_error=softmax_error,
        seed_aggregation='pool folds then mean complete model metrics; never probability ensemble')


def cube_from(frame,contents):
    cube=np.zeros((4,3,V,30,6,6),dtype=np.float64)
    pmap=dict(zip(PROTOCOLS,range(4)));gmap=dict(zip(MASKS,range(3)))
    vmap=dict(zip(VARIANTS,range(V)));cmap=dict(zip(contents,range(30)))
    indexes=(frame.target.map(pmap).to_numpy(int),frame.group.map(gmap).to_numpy(int),
        np.array([vmap[(m,k,int(s))] for m,k,s in zip(frame.material,frame.method,frame.seed)]),
        frame.content_id.map(cmap).to_numpy(int),truths(frame),frame.prediction.to_numpy(int))
    np.add.at(cube,indexes,1.)
    return cube


def row_diagnostics(frame):
    d=frame.copy();y=truths(d);p=d[[f'p{j}' for j in range(6)]].to_numpy(float)
    d['arm']=[arm_key(m,k) for m,k in zip(d.material,d.method)]
    d['true_class']=y;d['correct']=d.prediction.to_numpy(int)==y
    d['CE']=-d[[f'logp{j}' for j in range(6)]].to_numpy(float)[np.arange(len(d)),y]
    d['Brier']=(p-np.eye(6)[y]).__pow__(2).sum(1)
    d['confidence']=p.max(1);d['true_probability']=p[np.arange(len(d)),y]
    d['predicted_U']=[int(v) in MASKS[g] for v,g in zip(d.prediction,d.group)]
    return d


def physical_summaries(frame):
    summaries=[];classes=[];matrices=[];quality=[]
    keys=['target','group','arm','material','method','seed']
    for key,model_frame in frame.groupby(keys,sort=True):
        identity=dict(zip(keys,key));y=model_frame.true_class.to_numpy(int);p=model_frame.prediction.to_numpy(int)
        cm=np.bincount(y*6+p,minlength=36).reshape(6,6);f=f1_numpy(cm)
        ui=MASKS[identity['group']];ci=[k for k in range(6) if k not in ui]
        row=dict(identity,F1_U=float(f[ui].mean()),F1_C=float(f[ci].mean()),F1_all=float(f.mean()))
        for metric_scope,take in [('U',model_frame[model_frame.is_U]),('C',model_frame[~model_frame.is_U]),('all',model_frame)]:
            row.update({f'accuracy_{metric_scope}':float(take.correct.mean()),f'CE_{metric_scope}':float(take.CE.mean()),
                f'Brier_{metric_scope}':float(take.Brier.mean()),f'correct_{metric_scope}':int(take.correct.sum()),
                f'errors_{metric_scope}':int((~take.correct).sum())})
            for outcome,q in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                quality.append(dict(identity,metric_scope=metric_scope,outcome=outcome,visits=len(q),
                    CE=float(q.CE.mean()) if len(q) else None,Brier=float(q.Brier.mean()) if len(q) else None,
                    confidence=float(q.confidence.mean()) if len(q) else None,
                    true_probability=float(q.true_probability.mean()) if len(q) else None,
                    max_CE=float(q.CE.max()) if len(q) else None,
                    confidence_over_09=int(q.confidence.ge(.9).sum()),confidence_over_099=int(q.confidence.ge(.99).sum())))
        row['C_to_U']=int((~model_frame.is_U & model_frame.predicted_U).sum())
        row['U_to_C']=int((model_frame.is_U & ~model_frame.predicted_U).sum())
        row['U_internal_wrong']=int((model_frame.is_U & model_frame.predicted_U & ~model_frame.correct).sum())
        row['C_internal_wrong']=int((~model_frame.is_U & ~model_frame.predicted_U & ~model_frame.correct).sum())
        summaries.append(row)
        for j,label in enumerate(LABELS):
            take=model_frame[model_frame.true_class.eq(j)];wrong=take[~take.correct]
            classes.append(dict(identity,label_id=label,class_id=j,scope='U' if j in ui else 'C',
                F1=float(f[j]),CE=float(take.CE.mean()),Brier=float(take.Brier.mean()),accuracy=float(take.correct.mean()),
                correct=int(take.correct.sum()),errors=len(wrong),max_CE=float(take.CE.max()),
                wrong_confidence=float(wrong.confidence.mean()) if len(wrong) else None))
            matrices.extend([dict(identity,truth=j,predicted=k,count=int(cm[j,k])) for k in range(6)])
    return pd.DataFrame(summaries),pd.DataFrame(classes),pd.DataFrame(matrices),pd.DataFrame(quality)


def reduce_table(frame,keys,numeric):
    result=frame.groupby(keys,sort=True,dropna=False)[numeric].mean().reset_index()
    result['aggregation']='equal complete-model metrics; no probability/confusion ensemble'
    return result


def flip_pairs():
    pairs=[]
    for material in TRAIN_MATERIALS:
        for method in RULES:
            candidate=arm_key(material,method)
            pairs.extend([(candidate,arm_key(material,'B11')),(candidate,arm_key(material,'B00'))])
            if material!='S':pairs.append((candidate,arm_key('S',method)))
    return pairs


def flips(frame):
    fields=['role_id','visit_id','target','group','content_id','label_id','is_U'];outputs=[]
    cache={(a,int(s)):d for (a,s),d in frame.groupby(['arm','seed'],sort=False)}
    for candidate,reference in flip_pairs():
        for seed in seeds_for(candidate):
            refseed=seed if reference.split('::')[1]!='B00' else 0
            left=cache[(candidate,seed)];right=cache[(reference,refseed)]
            cols=['prediction','correct','confidence','CE','Brier']
            joined=left[fields+cols].merge(right[fields+cols],on=fields,suffixes=('_candidate','_reference'),validate='one_to_one')
            require(len(joined)==1440,'RBD1 fixed paired post prediction population')
            joined['candidate']=candidate;joined['reference']=reference;joined['candidate_seed']=seed;joined['reference_seed']=refseed
            joined['repaired']=joined.correct_candidate & ~joined.correct_reference
            joined['new_error']=~joined.correct_candidate & joined.correct_reference
            joined['changed']=joined.prediction_candidate.ne(joined.prediction_reference)
            joined['wrong_to_wrong_changed']=~joined.correct_candidate & ~joined.correct_reference & joined.changed
            outputs.append(joined)
    return pd.concat(outputs,ignore_index=True)


def contrasts(points,samples,specs):
    require(len(specs)==8,'RBD1 registered eight-comparison family')
    coverage=1-.05/8;tail=(1-coverage)/2;result=[]
    for spec in specs:
        weights=np.array([float(spec['terms'].get(a,0)) for a in ARMS]);values=samples@weights
        lo,hi=np.quantile(values,[tail,1-tail])
        result.append(dict(name=spec['name'],terms=spec['terms'],estimate=float(points@weights),lower=float(lo),upper=float(hi),
            positive=bool(lo>0),negative=bool(hi<0),coverage=coverage,draws=len(samples),
            statistic='full-six-class F1_U, pooled folds, equal deployments/masks, complete seed metrics'))
    return result


def independent_replay(frame,contents,cube,mult,gpu_physical,gpu_logical,primary,specs,summaries=None):
    """Independent full-count/moment/CPU-bootstrap replay, including DataFrames."""
    reconstructed=np.zeros_like(cube);cmap={c:i for i,c in enumerate(contents)};vmap=dict(zip(VARIANTS,range(V)))
    pmap=dict(zip(PROTOCOLS,range(4)));gmap=dict(zip(MASKS,range(3)));metric_errors=[]
    summary_index=None if summaries is None else summaries.set_index(['target','group','material','method','seed'])
    for keys,model_frame in frame.groupby(['target','group','material','method','seed'],sort=False):
        p,g,m,k,s=keys;iv=vmap[(m,k,int(s))];ip=pmap[p];ig=gmap[g]
        truth=np.array([LABELS.index(v) for v in model_frame.label_id]);pred=model_frame.prediction.to_numpy(int)
        codes=np.array([cmap[c]*36+int(y)*6+int(z) for c,y,z in zip(model_frame.content_id,truth,pred)])
        reconstructed[ip,ig,iv]=np.bincount(codes,minlength=30*36).reshape(30,6,6)
        if summary_index is not None:
            row=summary_index.loc[(p,g,m,k,int(s))]
            prob=model_frame[[f'p{j}' for j in range(6)]].to_numpy(float);lp=model_frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
            cm=reconstructed[ip,ig,iv].sum(0);f=[]
            for j in range(6):
                denominator=sum(cm[j,z]+cm[z,j] for z in range(6))
                f.append(2*cm[j,j]/denominator if denominator else 0.)
            for metric_scope,ids in [('U',MASKS[g]),('C',[j for j in range(6) if j not in MASKS[g]]),('all',list(range(6)))]:
                take=np.isin(truth,ids);indexes=np.flatnonzero(take)
                ce=float(np.mean([-lp[i,truth[i]] for i in indexes]))
                brier=float(np.mean([sum((prob[i,j]-(j==truth[i]))**2 for j in range(6)) for i in indexes]))
                values={f'F1_{metric_scope}':float(np.mean([f[j] for j in ids])),f'CE_{metric_scope}':ce,
                    f'Brier_{metric_scope}':brier,f'accuracy_{metric_scope}':float(np.mean(pred[take]==truth[take]))}
                metric_errors.extend(abs(float(row[name])-value) for name,value in values.items())
    require(np.array_equal(reconstructed,cube),'RBD1 independent full count-cube replay')
    require(max(metric_errors,default=0.)<=1e-12,'RBD1 independent complete physical metric replay')
    # Do not reuse the saved multiplicity construction or helper.
    rng=np.random.default_rng(BOOTSTRAP_SEED);im=np.zeros_like(mult)
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    for label in LABELS:
        indexes=[i for i,c in enumerate(contents) if labels[c]==label]
        chosen=rng.choice(indexes,size=(len(mult),len(indexes)),replace=True)
        for i in indexes:im[:,i]=np.count_nonzero(chosen==i,axis=1)
    require(np.array_equal(im,mult),'RBD1 independent business-stratified shared contents replay')
    outputs=[]
    for start in range(0,len(mult),64):
        if _clock_active():guard()
        cm=np.einsum('bc,pgvcij->bpgvij',im[start:start+64],reconstructed)
        current=np.zeros((len(cm),V))
        for ip in range(4):
            for ig,g in enumerate(MASKS):
                for j in MASKS[g]:
                    den=cm[:,ip,ig,:,j,:].sum(-1)+cm[:,ip,ig,:,:,j].sum(-1)
                    current+=np.divide(2*cm[:,ip,ig,:,j,j],den,out=np.zeros_like(den),where=den>0)/24
        outputs.append(current)
    physical=np.concatenate(outputs)
    logical=np.column_stack([physical[:,[i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==arm]].mean(1) for arm in ARMS])
    pe=float(np.max(np.abs(physical-gpu_physical)));le=float(np.max(np.abs(logical-gpu_logical)))
    require(max(pe,le)<=1e-12,'RBD1 full CPU/CUDA bootstrap agreement')
    cm=reconstructed.sum(3);point=np.zeros(V)
    for ip in range(4):
        for ig,g in enumerate(MASKS):
            for j in MASKS[g]:
                den=cm[ip,ig,:,j,:].sum(-1)+cm[ip,ig,:,:,j].sum(-1)
                point+=np.divide(2*cm[ip,ig,:,j,j],den,out=np.zeros(V),where=den>0)/24
    pointlogical=np.array([point[[i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==arm]].mean() for arm in ARMS])
    checks=[];alpha=.05/8
    for saved,spec in zip(primary,specs):
        values=sum(float(w)*logical[:,ARMS.index(a)] for a,w in spec['terms'].items())
        lo,hi=np.percentile(values,[100*alpha/2,100*(1-alpha/2)])
        estimate=sum(float(w)*pointlogical[ARMS.index(a)] for a,w in spec['terms'].items())
        error=max(abs(lo-saved['lower']),abs(hi-saved['upper']),abs(estimate-saved['estimate']))
        require(error<=1e-12 and bool(lo>0)==saved['positive'] and bool(hi<0)==saved['negative'],
            'RBD1 independent eight-family interval replay '+spec['name'])
        checks.append(dict(name=spec['name'],maximum_error=float(error)))
    return dict(passed=True,count_cube_exact=True,multiplicities_exact=True,CPU_GPU_draws=len(mult),
        physical_variants=V,logical_rules=48,physical_metric_groups=len(metric_errors)//12,
        physical_metric_max_error=max(metric_errors,default=0.),physical_max_error=pe,logical_max_error=le,
        primary_contrasts=checks,new_training=False,new_inference=False,actual_H_pre_reads=0,target_U_training_numeric_reads=0)


def _save(name,frame,paths):
    path=DEST/(name+'.parquet');save(frame,path);paths.append(path)


def build():
    marker=DEST/'complete.json'
    if fs(marker).exists():return sealed(marker)
    cfg=_cfg();scoring=FULL/'scoring-input-complete.json';receipt=sealed(scoring);payload=FULL/'scored/visits.parquet'
    require(rel(payload) in receipt['files'],'RBD1 certified scored derivative required')
    READS.append(dict(path=rel(payload),purpose='RBD1 statistics only existing sealed scored derivative',sha256=receipt['files'][rel(payload)]))
    raw=pd.read_parquet(fs(payload));validation=validate(raw,receipt,cfg);frame=row_diagnostics(raw)
    contents=sorted(frame.content_id.unique());labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    require(int(cfg.get('bootstrap_draws',10000))==10000 and int(cfg.get('bootstrap_seed',BOOTSTRAP_SEED))==BOOTSTRAP_SEED,
        'RBD1 fixed 10000 draws and new bootstrap seed')
    specs=cfg['primary_family'];require([v['terms'] for v in specs]==[v['terms'] for v in fixed_primary()],
        'RBD1 fixed eight primary contrasts')
    cube=cube_from(frame,contents);mult=content_multiplicities(contents,labels)
    physical_boot,logical_boot=bootstrap_cuda(cube,mult);point_physical,point_logical=estimand_numpy(cube)
    primary=contrasts(point_logical,logical_boot,specs)
    physical,classes,matrices,quality=physical_summaries(frame)
    keys=['arm','material','method']
    logical=reduce_table(physical,['target','group',*keys],METRICS)
    pooled=reduce_table(logical,keys,METRICS);deployment=reduce_table(logical,['target',*keys],METRICS)
    seeds=reduce_table(physical,[*keys,'seed'],METRICS)
    require(np.max(np.abs(pooled.set_index('arm').loc[ARMS].F1_U.to_numpy()-point_logical))<=1e-12,
        'RBD1 full-fold tables agree with bootstrap point estimand')
    class_metrics=['F1','CE','Brier','accuracy','correct','errors','max_CE','wrong_confidence']
    logical_classes=reduce_table(classes,['target','group',*keys,'label_id','class_id','scope'],class_metrics)
    business=reduce_table(logical_classes,[*keys,'label_id','scope'],class_metrics[:6])
    dbusiness=reduce_table(logical_classes,['target',*keys,'label_id','scope'],class_metrics[:6])
    detailcols=['role_id','target','group','arm','material','method','seed','visit_id','content_id','label_id','is_U',
        'true_class','prediction','correct','predicted_U','CE','Brier','confidence','true_probability']
    content=frame.groupby(['target','group','arm','material','method','seed','content_id','label_id','is_U'],sort=True).agg(
        visits=('visit_id','size'),correct=('correct','sum'),CE=('CE','mean'),Brier=('Brier','mean'),confidence=('confidence','mean')).reset_index()
    flip=flips(frame);expected_flip_rows=len(flip_pairs())*3*1440
    require(len(flip_pairs())==22 and len(flip)==expected_flip_rows==95040,'RBD1 66 physical paired error populations')
    fkeys=['candidate','reference','candidate_seed','reference_seed','target','group','is_U']
    flipsummary=flip.groupby(fkeys).agg(visits=('visit_id','size'),repaired=('repaired','sum'),new_error=('new_error','sum'),
        changed=('changed','sum'),wrong_to_wrong_changed=('wrong_to_wrong_changed','sum')).reset_index()
    truth=truths(flip);cc=flip.prediction_candidate.to_numpy()==truth;cr=flip.prediction_reference.to_numpy()==truth
    ch=flip.prediction_candidate.to_numpy()!=flip.prediction_reference.to_numpy()
    for name,expected in [('repaired',cc&~cr),('new_error',~cc&cr),('changed',ch),('wrong_to_wrong_changed',~cc&~cr&ch)]:
        require(np.array_equal(flip[name].to_numpy(),expected),'RBD1 independent paired flip replay '+name)
    costs=[];pindex=pooled.set_index('arm');dindex=deployment.set_index(['target','arm'])
    for material,method in LOGICAL_RULES:
        arm=arm_key(material,method)
        for reference in dict.fromkeys([arm_key('S',method),'S::B00']):
            overall=float(pindex.loc[arm,'F1_C']-pindex.loc[reference,'F1_C'])
            changes={p:float(dindex.loc[(p,arm),'F1_C']-dindex.loc[(p,reference),'F1_C']) for p in PROTOCOLS}
            costs.append(dict(arm=arm,reference=reference,C_F1_change=overall,deployment_changes=changes,
                overall_cost_within_1pp=overall>=-.01,each_deployment_cost_within_2pp=min(changes.values())>=-.02,
                practical_screen_passed=overall>=-.01 and min(changes.values())>=-.02,
                interpretation='point-estimate practice screen, not noninferiority/equivalence confidence inference'))
    verification=independent_replay(frame,contents,cube,mult,physical_boot,logical_boot,primary,specs,physical)
    verification.update(error_flip_rows=len(flip),physical_error_comparisons=66,repaired_boolean_replay=True)
    paths=[]
    for name,value in [('physical-summary',physical),('deployment-mask',logical),('pooled',pooled),('deployment',deployment),
        ('seed-summary',seeds),('physical-classes',classes),('classes',logical_classes),('business',business),
        ('deployment-business',dbusiness),('confusion-physical',matrices),('content-errors',frame[detailcols]),
        ('content-summary',content),('probability-quality',quality),('error-flips',flip),('error-flip-summary',flipsummary),
        ('bootstrap',pd.DataFrame(logical_boot,columns=ARMS).assign(draw=np.arange(len(mult)))),
        ('bootstrap-physical',pd.DataFrame(physical_boot,columns=VIDS).assign(draw=np.arange(len(mult)))),
        ('bootstrap-multiplicities',pd.DataFrame(mult,columns=contents).assign(draw=np.arange(len(mult))))]:_save(name,value,paths)
    for name,value in [('validation',validation),('verification',verification),
        ('primary-mechanism',dict(passed=True,family=8,coverage=1-.05/8,draws=10000,seed=BOOTSTRAP_SEED,comparisons=primary,
            interval_scope='fixed historical cohort, fitted models and frozen selected kappa; not external blind validation')),
        ('C-cost',dict(passed=True,comparisons=costs))]:
        path=DEST/(name+'.json');write(path,value);paths.append(path)
    seal(marker,paths,rows=178560,endpoints=7440,roles=60,logical_rules=48,physical_variants=124,
        unique_contents=30,unique_visits=480,draws=10000,primary_family=8,bootstrap_seed=BOOTSTRAP_SEED,
        scoring_input_complete_sha256=sha(scoring),validation=validation,
        per_seed_complete_metrics_before_average=True,independent_verification=rel(DEST/'verification.json'),
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,new_training=False,new_inference=False)
    return sealed(marker)


def run():return build()
