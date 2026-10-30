"""STV1 fixed source-query statistics; no fitting, models or raw query reader.

Predictions from all ten tasks within each deployment/mask are pooled first.
Seeds retain complete metrics and are averaged afterwards. Shared stratified
resampling is over the actual eighteen contents, including every repeated task
exposure of a content; task rows never become independent bootstrap units.
"""
from common import *

FULL=OUT/'full';DEST=FULL/'statistics'
BOOTSTRAP_SEED=2026102803
READOUTS=('L','J','F')
LOGICAL_RULES=[(m,k) for m in MATERIALS for k in READOUTS]
ARMS=[m+'::'+k for m,k in LOGICAL_RULES]
VARIANTS=[(m,k,int(s)) for m in MATERIALS for k in READOUTS for s in ((0,) if k=='L' else SEEDS)]
V=len(VARIANTS);C=18
VIDS=[m+'::'+k+'::s'+str(s) for m,k,s in VARIANTS]
METRICS=['F1_U','F1_C','F1_all','accuracy_U','accuracy_C','accuracy_all',
    'CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
    'correct_U','correct_C','correct_all','errors_U','errors_C','errors_all',
    'C_to_U','U_to_C','U_internal_wrong','C_internal_wrong']

def arm_key(material,rule):return material+'::'+rule
def variants_for(arm):return [i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==arm]
def seeds_for(arm):return [s for m,k,s in VARIANTS if arm_key(m,k)==arm]
def _cfg():
    import full_contract
    return full_contract.contract()
def _clock_active():
    import common
    return common._CLOCK is not None
def fixed_primary():
    return [dict(name=n,terms=t) for n,t in [
        ('S1-F-vs-L-SRC-RP0',{'SRC-RP0::F':1.,'SRC-RP0::L':-1.}),
        ('S2-F-SRC-RP0-vs-S',{'SRC-RP0::F':1.,'S::F':-1.}),
        ('S3-F-SRC-RP0-vs-SRC-RG0',{'SRC-RP0::F':1.,'SRC-RG0::F':-1.}),
        ('S4-spectral-increment-material-interaction',{'SRC-RP0::F':1.,'SRC-RP0::L':-1.,'RR::F':-1.,'RR::L':1.})]]
def truths(frame):
    y=frame.label_id.map(dict(zip(LABELS,range(6))))
    require(y.notna().all(),'STV1 scored labels are six registered businesses');return y.to_numpy(int)
def logical_reduce(physical):
    return np.stack([physical[...,variants_for(a)].mean(-1) for a in ARMS],-1)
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
    require(len(contents)==18 and len(set(contents))==18,'STV1 eighteen actual query contents')
    rng=np.random.default_rng(seed);counts=np.zeros((draws,len(contents)),dtype=np.float64)
    for label in LABELS:
        ix=np.array([i for i,c in enumerate(contents) if business_by_content[c]==label])
        require(len(ix)==3,'STV1 three actual query contents per business')
        chosen=rng.choice(ix,size=(draws,3),replace=True)
        np.add.at(counts,(np.repeat(np.arange(draws),3),chosen.ravel()),1.)
    return counts
def bootstrap_cuda(cube,multiplicities,chunk=128):
    require(torch.cuda.is_available(),'STV1 main statistical computation requires CUDA')
    c=tensor(cube);values=[]
    for start in range(0,len(multiplicities),chunk):
        if _clock_active():guard()
        cm=torch.einsum('bc,pgvcij->bpgvij',tensor(multiplicities[start:start+chunk]),c)
        tp=cm.diagonal(dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
        f=torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        physical=torch.stack([f[:,:,g,:][...,MASKS[group]].mean(-1).mean(1)
            for g,group in enumerate(MASKS)],1).mean(1)
        values.append(physical.cpu().numpy())
    physical=np.concatenate(values);return physical,logical_reduce(physical)

def validate(frame,receipt,cfg):
    required={'source_task_id','parent_role_id','role_target','query_deployment','group','material','rule','seed','visit_id',
        'content_id','label_id','protocol','is_U'}|{f'logp{j}' for j in range(6)}|{f'p{j}' for j in range(6)}
    require(required<=set(frame),'STV1 complete scored derivative schema')
    require(len(ARMS)==12 and V==28 and len(set(VARIANTS))==28,'STV1 fixed twelve rules/28 physical variants')
    require(len(frame)==80640 and frame.source_task_id.nunique()==120 and frame.visit_id.nunique()==288
        and frame.content_id.nunique()==18,'STV1 120 tasks/288 visits/18 contents, not repeated-row sample counts')
    require(set(frame[['material','rule','seed']].itertuples(index=False,name=None))==set(VARIANTS),
        'STV1 all physical variants; L aliases use only actual seed0')
    require(not frame.duplicated(['source_task_id','material','rule','seed','visit_id']).any(),'STV1 duplicate physical prediction')
    sizes=frame.groupby(['source_task_id','material','rule','seed']).size()
    require(len(sizes)==3360 and sizes.eq(24).all(),'STV1 all 3360 physical endpoints have24 query visits')
    require(set(frame.query_deployment)==set(PROTOCOLS) and set(frame.group)==set(MASKS)
        and set(frame.label_id)==set(LABELS) and frame.protocol.eq(frame.query_deployment).all(),'STV1 registry/protocol identities')
    content_labels=frame[['content_id','label_id']].drop_duplicates()
    require(len(content_labels)==18 and content_labels.groupby('label_id').size().eq(3).all(),'STV1 actual source query business support')
    registered={s['id']:s for s in cfg.get('source_tasks',[])}
    if registered:require(set(frame.source_task_id)==set(registered),'STV1 exact source task registry')
    for task_id,current in frame.groupby('source_task_id',sort=False):
        require(current.query_deployment.nunique()==current.group.nunique()==current.parent_role_id.nunique()==current.role_target.nunique()==1,
            'STV1 immutable task identity')
        parents=current[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        require(len(parents)==24 and parents.content_id.nunique()==6 and parents.groupby('content_id').size().eq(4).all()
            and parents.label_id.nunique()==6 and int(parents.is_U.sum())==8,'STV1 task six query contents/four repetitions/U8 C16')
        group=current.group.iloc[0]
        require(np.array_equal(np.isin(truths(current),MASKS[group]),current.is_U.to_numpy(bool)),'STV1 true-label U mask')
        if registered:
            s=registered[task_id]
            require(current.query_deployment.iloc[0]==s['query_deployment'] and current.role_target.iloc[0]==s['role_target']
                and current.parent_role_id.iloc[0]==s['parent_role_id'] and group==s['group']
                and set(parents.content_id)==set(s['validation_contents']),'STV1 scored task matches registered validation scope')
    tasks=frame[['source_task_id','query_deployment','group']].drop_duplicates()
    require(tasks.groupby(['query_deployment','group']).size().eq(10).all(),'STV1 ten task exposures per deployment/mask')
    visits=frame[['visit_id','content_id','label_id','query_deployment']].drop_duplicates()
    require(len(visits)==288 and visits.groupby(['query_deployment','content_id']).size().eq(4).all()
        and len(visits[['query_deployment','content_id']].drop_duplicates())==72,'STV1 actual unique visit/content/deployment support')
    probs=frame[[f'p{j}' for j in range(6)]].to_numpy(float);logp=frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
    require(np.isfinite(probs).all() and np.isfinite(logp).all() and (probs>=0).all() and (probs<=1).all(),'STV1 finite predictions')
    softmax_error=float(np.max(np.abs(np.exp(logp)-probs)))
    require(softmax_error<=1e-10 and np.max(np.abs(probs.sum(1)-1))<=1e-10,'STV1 probabilities/log-probability replay')
    if 'prediction' in frame:require(np.array_equal(logp.argmax(1),frame.prediction.to_numpy(int)),'STV1 predicted class replay')
    if all(f'score{j}' in frame for j in range(6)):
        score=frame[[f'score{j}' for j in range(6)]].to_numpy(float);z=score-score.max(1,keepdims=True)
        lp=z-np.log(np.exp(z).sum(1,keepdims=True))
        require(np.isfinite(score).all() and np.max(np.abs(lp-logp))<=1e-10,'STV1 raw logits/logsoftmax replay')
    require(receipt.get('rows')==80640 and receipt.get('models',receipt.get('endpoints'))==3360,'STV1 sealed scored dimensions')
    return dict(passed=True,rows=80640,source_tasks=120,physical_endpoints=3360,physical_variants=28,logical_rules=12,
        distinct_query_visits=288,unique_contents=18,task_visit_events=2880,query_contents_per_business=3,
        softmax_max_error=softmax_error,aggregation='pool task events per deployment/mask; equal cells; mean complete seed metrics')

def row_diagnostics(frame):
    d=frame.copy();y=truths(d);prob=d[[f'p{j}' for j in range(6)]].to_numpy(float)
    d['prediction']=d[[f'logp{j}' for j in range(6)]].to_numpy(float).argmax(1)
    d['arm']=[arm_key(m,k) for m,k in zip(d.material,d.rule)];d['method']=d.rule;d['target']=d.query_deployment
    d['true_class']=y;d['correct']=d.prediction.to_numpy(int)==y
    d['CE']=-d[[f'logp{j}' for j in range(6)]].to_numpy(float)[np.arange(len(d)),y]
    d['Brier']=((prob-np.eye(6)[y])**2).sum(1);d['confidence']=prob.max(1);d['true_probability']=prob[np.arange(len(d)),y]
    d['predicted_U']=[int(p) in MASKS[g] for p,g in zip(d.prediction,d.group)]
    return d
def cube_from(frame,contents):
    require(len(contents)==18,'STV1 content cube must have18 columns')
    cube=np.zeros((4,3,V,18,6,6),dtype=np.float64)
    pmap=dict(zip(PROTOCOLS,range(4)));gmap=dict(zip(MASKS,range(3)));vmap=dict(zip(VARIANTS,range(V)));cmap=dict(zip(contents,range(18)))
    indexes=(frame.query_deployment.map(pmap).to_numpy(int),frame.group.map(gmap).to_numpy(int),
        np.array([vmap[(m,k,int(s))] for m,k,s in zip(frame.material,frame.rule,frame.seed)]),
        frame.content_id.map(cmap).to_numpy(int),truths(frame),frame.prediction.to_numpy(int))
    np.add.at(cube,indexes,1.);return cube
def physical_summaries(frame):
    summaries=[];classes=[];matrices=[];quality=[]
    keys=['query_deployment','group','arm','material','rule','seed']
    for key,block in frame.groupby(keys,sort=True):
        identity=dict(zip(keys,key));identity.update(target=identity['query_deployment'],method=identity['rule'])
        y=block.true_class.to_numpy(int);pred=block.prediction.to_numpy(int);cm=np.bincount(y*6+pred,minlength=36).reshape(6,6)
        f=f1_numpy(cm);ui=MASKS[identity['group']];ci=[j for j in range(6) if j not in ui]
        row=dict(identity,F1_U=float(f[ui].mean()),F1_C=float(f[ci].mean()),F1_all=float(f.mean()),
            prediction_events=len(block),distinct_visits=block.visit_id.nunique(),source_tasks=block.source_task_id.nunique())
        for scope,take in [('U',block[block.is_U]),('C',block[~block.is_U]),('all',block)]:
            row.update({f'accuracy_{scope}':float(take.correct.mean()),f'CE_{scope}':float(take.CE.mean()),
                f'Brier_{scope}':float(take.Brier.mean()),f'correct_{scope}':int(take.correct.sum()),f'errors_{scope}':int((~take.correct).sum())})
            for outcome,q in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                quality.append(dict(identity,metric_scope=scope,outcome=outcome,prediction_events=len(q),visits=len(q),distinct_visits=q.visit_id.nunique(),
                    CE=float(q.CE.mean()) if len(q) else None,Brier=float(q.Brier.mean()) if len(q) else None,
                    confidence=float(q.confidence.mean()) if len(q) else None,true_probability=float(q.true_probability.mean()) if len(q) else None,
                    max_CE=float(q.CE.max()) if len(q) else None,confidence_over_09=int(q.confidence.ge(.9).sum()),
                    confidence_over_099=int(q.confidence.ge(.99).sum())))
        row['C_to_U']=int((~block.is_U & block.predicted_U).sum());row['U_to_C']=int((block.is_U & ~block.predicted_U).sum())
        row['U_internal_wrong']=int((block.is_U & block.predicted_U & ~block.correct).sum())
        row['C_internal_wrong']=int((~block.is_U & ~block.predicted_U & ~block.correct).sum());summaries.append(row)
        for j,label in enumerate(LABELS):
            take=block[block.true_class.eq(j)];wrong=take[~take.correct]
            classes.append(dict(identity,label_id=label,class_id=j,scope='U' if j in ui else 'C',F1=float(f[j]),
                CE=float(take.CE.mean()),Brier=float(take.Brier.mean()),accuracy=float(take.correct.mean()),
                correct=int(take.correct.sum()),errors=len(wrong),prediction_events=len(take),distinct_visits=take.visit_id.nunique(),
                max_CE=float(take.CE.max()),wrong_confidence=float(wrong.confidence.mean()) if len(wrong) else None))
            matrices.extend([dict(identity,truth=j,predicted=k,count=int(cm[j,k])) for k in range(6)])
    return pd.DataFrame(summaries),pd.DataFrame(classes),pd.DataFrame(matrices),pd.DataFrame(quality)
def reduce_table(frame,keys,numeric):
    value=frame.groupby(keys,sort=True,dropna=False)[numeric].mean().reset_index()
    value['aggregation']='pooled task-event CM then equal deployment/mask and complete seed metrics; no ensemble'
    if 'rule' in value:value['method']=value.rule
    if 'query_deployment' in value:value['target']=value.query_deployment
    return value
def flip_pairs():
    pairs=[]
    for material in MATERIALS:
        pairs.extend([(arm_key(material,'F'),arm_key(material,'L')),(arm_key(material,'J'),arm_key(material,'L')),
                      (arm_key(material,'F'),arm_key(material,'J'))])
        if material!='S':pairs.extend([(arm_key(material,'F'),'S::F'),(arm_key(material,'J'),'S::J')])
    pairs.append(('SRC-RP0::F','SRC-RG0::F'));return pairs
def flips(frame):
    fields=['source_task_id','parent_role_id','visit_id','role_target','query_deployment','group','content_id','label_id','is_U']
    cache={(a,int(s)):d for (a,s),d in frame.groupby(['arm','seed'],sort=False)};outputs=[]
    for candidate,reference in flip_pairs():
        for seed in seeds_for(candidate):
            refseed=0 if reference.endswith('::L') else seed
            cols=['prediction','correct','confidence','CE','Brier'];left=cache[(candidate,seed)];right=cache[(reference,refseed)]
            q=left[fields+cols].merge(right[fields+cols],on=fields,suffixes=('_candidate','_reference'),validate='one_to_one')
            require(len(q)==2880,'STV1 each paired comparison has2880 task visit events')
            q['candidate']=candidate;q['reference']=reference;q['candidate_seed']=seed;q['reference_seed']=refseed
            q['repaired']=q.correct_candidate & ~q.correct_reference;q['new_error']=~q.correct_candidate & q.correct_reference
            q['changed']=q.prediction_candidate.ne(q.prediction_reference)
            q['wrong_to_wrong_changed']=~q.correct_candidate & ~q.correct_reference & q.changed;outputs.append(q)
    return pd.concat(outputs,ignore_index=True)
def contrasts(points,samples,specs):
    require(len(specs)==4,'STV1 fixed four-comparison family');coverage=1-.05/4;tail=(1-coverage)/2;out=[]
    for spec in specs:
        w=np.array([float(spec['terms'].get(a,0.)) for a in ARMS]);v=samples@w;lo,hi=np.quantile(v,[tail,1-tail])
        out.append(dict(name=spec['name'],terms=spec['terms'],estimate=float(points@w),lower=float(lo),upper=float(hi),
            positive=bool(lo>0),negative=bool(hi<0),coverage=coverage,draws=len(samples),
            statistic='complete-six-class F1_U; task events pooled per query deployment/mask; mean complete seed metrics'))
    return out

def independent_replay(frame,contents,cube,mult,gpu_physical,gpu_logical,primary,specs,summaries=None):
    reconstructed=np.zeros_like(cube);cmap={c:i for i,c in enumerate(contents)};vmap=dict(zip(VARIANTS,range(V)))
    pmap=dict(zip(PROTOCOLS,range(4)));gmap=dict(zip(MASKS,range(3)));metric_errors=[]
    lookup=None if summaries is None else summaries.set_index(['query_deployment','group','material','rule','seed'])
    for keys,block in frame.groupby(['query_deployment','group','material','rule','seed'],sort=False):
        p,g,m,k,s=keys;ip=pmap[p];ig=gmap[g];iv=vmap[(m,k,int(s))]
        truth=np.array([LABELS.index(x) for x in block.label_id]);pred=block.prediction.to_numpy(int)
        codes=np.array([cmap[c]*36+int(y)*6+int(z) for c,y,z in zip(block.content_id,truth,pred)])
        reconstructed[ip,ig,iv]=np.bincount(codes,minlength=18*36).reshape(18,6,6)
        if lookup is not None:
            row=lookup.loc[(p,g,m,k,int(s))];prob=block[[f'p{j}' for j in range(6)]].to_numpy(float)
            lp=block[[f'logp{j}' for j in range(6)]].to_numpy(float);cm=reconstructed[ip,ig,iv].sum(0);f=[]
            for j in range(6):
                den=sum(cm[j,z]+cm[z,j] for z in range(6));f.append(2*cm[j,j]/den if den else 0.)
            for scope,ids in [('U',MASKS[g]),('C',[j for j in range(6) if j not in MASKS[g]]),('all',list(range(6)))]:
                take=np.isin(truth,ids);ix=np.flatnonzero(take)
                vals={f'F1_{scope}':float(np.mean([f[j] for j in ids])),f'CE_{scope}':float(np.mean([-lp[i,truth[i]] for i in ix])),
                    f'Brier_{scope}':float(np.mean([sum((prob[i,j]-(j==truth[i]))**2 for j in range(6)) for i in ix])),
                    f'accuracy_{scope}':float(np.mean(pred[take]==truth[take]))}
                metric_errors.extend(abs(float(row[n])-v) for n,v in vals.items())
    require(np.array_equal(cube,reconstructed),'STV1 independent task-event count cube')
    require(max(metric_errors,default=0.)<=1e-12,'STV1 independent complete physical metrics')
    rng=np.random.default_rng(BOOTSTRAP_SEED);im=np.zeros_like(mult)
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    for label in LABELS:
        ix=[i for i,c in enumerate(contents) if labels[c]==label];chosen=rng.choice(ix,size=(len(mult),3),replace=True)
        for i in ix:im[:,i]=np.count_nonzero(chosen==i,axis=1)
    require(np.array_equal(im,mult),'STV1 independent stratified eighteen-content multiplicities')
    outputs=[]
    for start in range(0,len(mult),128):
        if _clock_active():guard()
        cm=np.einsum('bc,pgvcij->bpgvij',im[start:start+128],reconstructed);current=np.zeros((len(cm),V))
        for ip in range(4):
            for ig,g in enumerate(MASKS):
                for j in MASKS[g]:
                    den=cm[:,ip,ig,:,j,:].sum(-1)+cm[:,ip,ig,:,:,j].sum(-1)
                    current+=np.divide(2*cm[:,ip,ig,:,j,j],den,out=np.zeros_like(den),where=den>0)/24
        outputs.append(current)
    physical=np.concatenate(outputs);logical=np.column_stack([physical[:,[i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==a]].mean(1) for a in ARMS])
    pe=float(np.max(np.abs(physical-gpu_physical)));le=float(np.max(np.abs(logical-gpu_logical)))
    require(max(pe,le)<=1e-12,'STV1 full CPU/CUDA bootstrap agreement')
    cm=reconstructed.sum(3);point=np.zeros(V)
    for ip in range(4):
        for ig,g in enumerate(MASKS):
            for j in MASKS[g]:
                den=cm[ip,ig,:,j,:].sum(-1)+cm[ip,ig,:,:,j].sum(-1)
                point+=np.divide(2*cm[ip,ig,:,j,j],den,out=np.zeros(V),where=den>0)/24
    pointlogical=np.array([point[[i for i,(m,k,_) in enumerate(VARIANTS) if arm_key(m,k)==a]].mean() for a in ARMS])
    checks=[];alpha=.05/4
    for saved,spec in zip(primary,specs):
        values=sum(float(w)*logical[:,ARMS.index(a)] for a,w in spec['terms'].items())
        lo,hi=np.percentile(values,[100*alpha/2,100*(1-alpha/2)])
        estimate=sum(float(w)*pointlogical[ARMS.index(a)] for a,w in spec['terms'].items())
        e=max(abs(lo-saved['lower']),abs(hi-saved['upper']),abs(estimate-saved['estimate']))
        require(e<=1e-12 and bool(lo>0)==saved['positive'] and bool(hi<0)==saved['negative'],'STV1 independent four-family interval '+spec['name'])
        checks.append(dict(name=spec['name'],maximum_error=float(e)))
    return dict(passed=True,count_cube_exact=True,multiplicities_exact=True,CPU_GPU_draws=len(mult),physical_variants=V,logical_rules=12,
        physical_metric_groups=len(metric_errors)//12,physical_metric_max_error=max(metric_errors,default=0.),
        physical_max_error=pe,logical_max_error=le,primary_contrasts=checks,new_training=False,new_inference=False,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)

def _save(name,frame,files):
    p=DEST/(name+'.parquet');save(frame,p);files.append(p)
def build():
    guard();marker=DEST/'complete.json'
    if fs(marker).exists():return sealed(marker)
    cfg=_cfg();scoring=FULL/'scoring-input-complete.json';receipt=sealed(scoring);payload=FULL/'scored/visits.parquet'
    require(rel(payload) in receipt['files'],'STV1 globally sealed scored derivative required')
    checked(payload,receipt['files'][rel(payload)],'STV1 scored derivative')
    READS.append(dict(path=rel(payload),purpose='STV1 complete source-query statistics only',sha256=receipt['files'][rel(payload)]))
    raw=pd.read_parquet(fs(payload));validation=validate(raw,receipt,cfg);frame=row_diagnostics(raw)
    contents=sorted(frame.content_id.unique());labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    require(int(cfg.get('bootstrap_draws',10000))==10000 and int(cfg.get('bootstrap_seed',BOOTSTRAP_SEED))==BOOTSTRAP_SEED,'STV1 frozen bootstrap policy')
    specs=cfg.get('primary_family',fixed_primary())
    require([s['terms'] for s in specs]==[s['terms'] for s in fixed_primary()],'STV1 four primary contrasts unchanged')
    cube=cube_from(frame,contents);mult=content_multiplicities(contents,labels)
    physical_boot,logical_boot=bootstrap_cuda(cube,mult);pointphysical,pointlogical=estimand_numpy(cube)
    primary=contrasts(pointlogical,logical_boot,specs);physical,classes,matrices,quality=physical_summaries(frame)
    keys=['arm','material','rule'];logical=reduce_table(physical,['query_deployment','group',*keys],METRICS)
    pooled=reduce_table(logical,keys,METRICS);deployment=reduce_table(logical,['query_deployment',*keys],METRICS)
    seeds=reduce_table(physical,[*keys,'seed'],METRICS)
    require(np.max(np.abs(pooled.set_index('arm').loc[ARMS].F1_U.to_numpy()-pointlogical))<=1e-12,'STV1 point tables agree with bootstrap estimand')
    classmetrics=['F1','CE','Brier','accuracy','correct','errors','max_CE','wrong_confidence']
    logicalclasses=reduce_table(classes,['query_deployment','group',*keys,'label_id','class_id','scope'],classmetrics)
    business=reduce_table(logicalclasses,[*keys,'label_id','class_id','scope'],classmetrics[:6])
    dbusiness=reduce_table(logicalclasses,['query_deployment',*keys,'label_id','class_id','scope'],classmetrics[:6])
    detailcols=['source_task_id','parent_role_id','role_target','query_deployment','group','arm','material','rule','method','seed',
        'visit_id','content_id','label_id','is_U','true_class','prediction','correct','predicted_U','CE','Brier','confidence','true_probability']
    content=frame.groupby(['query_deployment','group','arm','material','rule','seed','content_id','label_id','is_U'],sort=True).agg(
        prediction_events=('visit_id','size'),distinct_visits=('visit_id','nunique'),correct=('correct','sum'),CE=('CE','mean'),Brier=('Brier','mean'),confidence=('confidence','mean')).reset_index()
    flip=flips(frame);require(len(flip_pairs())==19 and len(flip)==19*3*2880==164160,'STV1 complete fixed error-flip families')
    fkeys=['candidate','reference','candidate_seed','reference_seed','query_deployment','group','is_U']
    flipsummary=flip.groupby(fkeys).agg(prediction_events=('visit_id','size'),distinct_visits=('visit_id','nunique'),
        repaired=('repaired','sum'),new_error=('new_error','sum'),changed=('changed','sum'),wrong_to_wrong_changed=('wrong_to_wrong_changed','sum')).reset_index()
    flipsummary['visits']=flipsummary.prediction_events
    fy=truths(flip);cc=flip.prediction_candidate.to_numpy()==fy;cr=flip.prediction_reference.to_numpy()==fy
    ch=flip.prediction_candidate.to_numpy()!=flip.prediction_reference.to_numpy()
    for name,expected in [('repaired',cc&~cr),('new_error',~cc&cr),('changed',ch),('wrong_to_wrong_changed',~cc&~cr&ch)]:
        require(np.array_equal(flip[name].to_numpy(),expected),'STV1 independent error flip replay '+name)
    pidx=pooled.set_index('arm');didx=deployment.set_index(['query_deployment','arm']);costs=[]
    for material,rule in LOGICAL_RULES:
        arm=arm_key(material,rule);reference=arm_key('S',rule);overall=float(pidx.loc[arm,'F1_C']-pidx.loc[reference,'F1_C'])
        changes={p:float(didx.loc[(p,arm),'F1_C']-didx.loc[(p,reference),'F1_C']) for p in PROTOCOLS}
        costs.append(dict(arm=arm,reference=reference,C_F1_change=overall,deployment_changes=changes,
            overall_cost_within_1pp=overall>=-.01,each_deployment_cost_within_2pp=min(changes.values())>=-.02,
            practical_screen_passed=overall>=-.01 and min(changes.values())>=-.02,
            interpretation='point-estimate practice screen; not noninferiority confidence inference'))
    verification=independent_replay(frame,contents,cube,mult,physical_boot,logical_boot,primary,specs,physical)
    verification.update(error_flip_rows=len(flip),physical_error_comparisons=57,repaired_boolean_replay=True)
    files=[]
    for name,value in [('physical-summary',physical),('deployment-mask',logical),('pooled',pooled),('deployment',deployment),
        ('seed-summary',seeds),('physical-classes',classes),('classes',logicalclasses),('business',business),('deployment-business',dbusiness),
        ('confusion-physical',matrices),('content-errors',frame[detailcols]),('content-summary',content),('probability-quality',quality),
        ('error-flips',flip),('error-flip-summary',flipsummary),('bootstrap',pd.DataFrame(logical_boot,columns=ARMS).assign(draw=np.arange(len(mult)))),
        ('bootstrap-physical',pd.DataFrame(physical_boot,columns=VIDS).assign(draw=np.arange(len(mult)))),
        ('bootstrap-multiplicities',pd.DataFrame(mult,columns=contents).assign(draw=np.arange(len(mult))))]:_save(name,value,files)
    family=dict(passed=True,family=4,coverage=.9875,draws=10000,seed=BOOTSTRAP_SEED,comparisons=primary,
        interval_scope='fixed historical source tasks, eighteen contents and fitted models; not actual H or external blind validation')
    for name,value in [('validation',validation),('verification',verification),('primary-family',family),('primary-mechanism',family),('C-cost',dict(passed=True,comparisons=costs))]:
        p=DEST/(name+'.json');write(p,value);files.append(p)
    seal(marker,files,rows=80640,endpoints=3360,source_tasks=120,logical_rules=12,physical_variants=28,
        unique_contents=18,distinct_query_visits=288,task_visit_events=2880,draws=10000,primary_family=4,bootstrap_seed=BOOTSTRAP_SEED,
        scoring_input_complete_sha256=sha(scoring),validation=validation,per_seed_complete_metrics_before_average=True,
        independent_verification=rel(DEST/'verification.json'),new_training=False,new_inference=False,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return sealed(marker)
def run():return build()
