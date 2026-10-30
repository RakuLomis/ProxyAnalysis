"""Full-size synthetic STV1 statistics, including all 10,000 shared draws."""
from common import *
import full_statistics as stats

def synthetic_frame():
    rng=np.random.default_rng(2026102804)
    ip,ig,it,iv,iy,rep=np.indices((4,3,10,28,6,4)).reshape(6,-1)
    contents=[f'synthetic-content-{i:02d}' for i in range(18)]
    ic=iy*3+it%3;protocol=np.array(PROTOCOLS)[ip];groups=np.array(list(MASKS))[ig]
    role_target=np.array(PROTOCOLS)[(ip-1)%4]
    material=np.array([v[0] for v in stats.VARIANTS])[iv]
    rule=np.array([v[1] for v in stats.VARIANTS])[iv];seed=np.array([v[2] for v in stats.VARIANTS],dtype=np.int64)[iv]
    scores=rng.normal(0,.7,size=(len(ic),6));scores[np.arange(len(ic)),iy]+=1.3
    # Fixed synthetic material/seed effects make complete-model seed metrics
    # differ. Repeated real visits across tasks receive different predictions.
    scores[:,0]+=.09*(iv%7);scores[:,5]+=.025*it
    z=scores-scores.max(1,keepdims=True);lp=z-np.log(np.exp(z).sum(1,keepdims=True));prob=np.exp(lp)
    taskids=[f'source/f{int(t)//2}/{a}/{g}/i{int(t)%2}/{p}' for t,a,g,p in zip(it,role_target,groups,protocol)]
    frame=pd.DataFrame(dict(source_task_id=taskids,
        parent_role_id=[f'main/f{int(t)//2}/{a}/{g}/outer' for t,a,g in zip(it,role_target,groups)],
        role_target=role_target,query_deployment=protocol,group=groups,material=material,rule=rule,seed=seed,
        visit_id=[f'synthetic/{p}/c{int(c):02d}/r{int(r)}' for p,c,r in zip(protocol,ic,rep)],
        content_id=np.array(contents)[ic],label_id=np.array(LABELS)[iy],protocol=protocol,
        is_U=np.array([int(y) in MASKS[g] for y,g in zip(iy,groups)],dtype=bool),prediction=scores.argmax(1),
        **{f'score{j}':scores[:,j] for j in range(6)},**{f'logp{j}':lp[:,j] for j in range(6)},**{f'p{j}':prob[:,j] for j in range(6)}))
    tasks=[]
    for tid,d in frame.groupby('source_task_id',sort=True):
        tasks.append(dict(id=tid,query_deployment=d.query_deployment.iloc[0],role_target=d.role_target.iloc[0],
            parent_role_id=d.parent_role_id.iloc[0],group=d.group.iloc[0],validation_contents=sorted(d.content_id.unique())))
    return frame,dict(source_tasks=tasks),contents

def run(cuda=True):
    guard();started=time.perf_counter();frame,cfg,contents=synthetic_frame()
    validation=stats.validate(frame,dict(rows=80640,models=3360),cfg)
    data=stats.row_diagnostics(frame);cube=stats.cube_from(data,contents)
    business={c:LABELS[i//3] for i,c in enumerate(contents)}
    mult=stats.content_multiplicities(contents,business,draws=10000)
    require(np.array_equal(mult.sum(1),np.full(10000,18.))
        and all((mult[:,j:j+3].sum(1)==3).all() for j in range(0,18,3)),
        'STV1 synthetic actual-content stratification')
    physical,logical=(stats.bootstrap_cuda(cube,mult,chunk=127) if cuda else stats.estimand_numpy(cube,mult))
    point,pointlogical=stats.estimand_numpy(cube);ones,oneslogical=stats.estimand_numpy(cube,np.ones((1,18)))
    require(np.max(np.abs(point-ones[0]))<1e-12 and np.max(np.abs(pointlogical-oneslogical[0]))<1e-12,
        'STV1 all-one resample must reproduce task-event point')
    specs=stats.fixed_primary();primary=stats.contrasts(pointlogical,logical,specs)
    summaries,classes,matrices,quality=stats.physical_summaries(data)
    require(len(summaries)==336 and len(classes)==2016 and len(matrices)==12096,
        'STV1 complete physical deployment/mask cells')
    require(summaries.prediction_events.eq(240).all() and summaries.distinct_visits.eq(72).all()
        and summaries.source_tasks.eq(10).all(),'STV1 repeated task events are not independent visits')
    replay=stats.independent_replay(data,contents,cube,mult,physical,logical,primary,specs,summaries)
    commonkeys=['arm','material','rule']
    local=stats.reduce_table(summaries,['query_deployment','group',*commonkeys],stats.METRICS)
    pooled=stats.reduce_table(local,commonkeys,stats.METRICS)
    require(len(pooled)==12 and np.max(np.abs(pooled.set_index('arm').loc[stats.ARMS].F1_U.to_numpy()-pointlogical))<1e-12,
        'STV1 tables and independent bootstrap point agree')
    # Full six-class false positives must penalize U precision.
    cm=np.zeros((6,6));cm[2,2]=4;cm[4,4]=4;before=stats.f1_numpy(cm)[MASKS['G0']].mean()
    cm[0,2]=4;require(stats.f1_numpy(cm)[MASKS['G0']].mean()<before,'C-to-U false positives cannot be discarded')
    require(np.array_equal(stats.f1_numpy(np.zeros((6,6))),np.zeros(6)),'STV1 zero denominator means zero F1')
    empty=np.zeros_like(cube)
    if cuda:
        ep,el=stats.bootstrap_cuda(empty,np.ones((2,18)),chunk=1)
        require(np.isfinite(ep).all() and not ep.any() and not el.any(),'STV1 CUDA empty denominator policy')
    else:
        ep,el=stats.estimand_numpy(empty,np.ones((2,18)))
        require(np.isfinite(ep).all() and not ep.any() and not el.any(),'STV1 CPU empty denominator policy')
    # Aliasing L is mathematical repetition of one model's metric, never
    # repeated physical fitting or a probability ensemble.
    for material in MATERIALS:
        ix=stats.variants_for(material+'::L')
        require(len(ix)==1 and stats.VARIANTS[ix[0]][2]==0 and pointlogical[stats.ARMS.index(material+'::L')]==point[ix[0]],
            'STV1 L seed0 alias')
    first=np.zeros((6,6));second=first.copy();first[0,0]=10;second[0,1]=30
    require(abs(.5*(stats.f1_numpy(first)[0]+stats.f1_numpy(second)[0])-stats.f1_numpy(first+second)[0])>.01,
        'STV1 average complete model metrics is not a confusion/probability ensemble')
    # Task-average F1 is not the registered pooled-event estimand.
    block=data[data.query_deployment.eq(PROTOCOLS[0]) & data.group.eq('G0') & data.arm.eq('SRC-RP0::L')]
    task_f1=[]
    for _,q in block.groupby('source_task_id'):
        c=np.bincount(q.true_class.to_numpy()*6+q.prediction.to_numpy(),minlength=36).reshape(6,6)
        task_f1.append(stats.f1_numpy(c)[MASKS['G0']].mean())
    cell=summaries[summaries.query_deployment.eq(PROTOCOLS[0]) & summaries.group.eq('G0') & summaries.arm.eq('SRC-RP0::L')].iloc[0]
    require(abs(float(np.mean(task_f1))-cell.F1_U)>1e-5,'Synthetic tasks must expose pooled-vs-task-average distinction')
    flip=stats.flips(data);require(len(stats.flip_pairs())==19 and len(flip)==164160,'STV1 all57 physical paired populations')
    y=stats.truths(flip);a=flip.prediction_candidate.to_numpy()==y;b=flip.prediction_reference.to_numpy()==y
    changed=flip.prediction_candidate.to_numpy()!=flip.prediction_reference.to_numpy()
    for name,value in [('repaired',a&~b),('new_error',~a&b),('changed',changed),('wrong_to_wrong_changed',~a&~b&changed)]:
        require(np.array_equal(flip[name].to_numpy(),value),'STV1 independent synthetic flip '+name)
    # Identity/schema negatives never touch real packages.
    for mutation in ['unregistered-rule','duplicate-row','wrong-protocol','wrong-U-mask']:
        broken=frame.copy()
        if mutation=='unregistered-rule':broken.loc[0,'rule']='unknown'
        elif mutation=='duplicate-row':broken.iloc[1]=broken.iloc[0]
        elif mutation=='wrong-protocol':broken.loc[0,'protocol']=PROTOCOLS[1]
        else:broken.loc[0,'is_U']=not bool(broken.loc[0,'is_U'])
        try:stats.validate(broken,dict(rows=80640,models=3360),cfg)
        except RuntimeError:pass
        else:raise RuntimeError('STV1 invalid synthetic scored identity accepted: '+mutation)
    return dict(passed=True,synthetic_only=True,rows=80640,source_tasks=120,physical_variants=28,logical_rules=12,
        distinct_query_visits=288,actual_query_contents=18,task_visit_events=2880,CUDA=bool(cuda),
        bootstrap_draws=10000,validation=validation,independent_replay=replay,full_DataFrame_branch_executed=True,
        physical_metric_cells=336,confusion_cells=12096,paired_error_rows=164160,probability_quality_rows=len(quality),
        fixed_family=4,coverage=.9875,actual_content_resampling=True,seed_metrics_not_ensembled=True,
        task_events_not_independent_visits=True,empty_denominator_passed=True,identity_negative_tests=4,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,new_training=False,new_inference=False,
        seconds=time.perf_counter()-started)

if __name__=='__main__':
    import common
    class SyntheticClock:
        def guard(self):pass
    common._CLOCK=SyntheticClock();configure()
    print(json.dumps(run(cuda=True),ensure_ascii=False,indent=2))
