"""Full synthetic DataFrame regression for all RBD1 statistics paths."""
from common import *
import full_statistics as stats


def run(cuda=True):
    guard();rng=np.random.default_rng(2026102802)
    ip,ig,iv,ic,rep=np.indices((4,3,124,30,4)).reshape(5,-1)
    targets=np.array(PROTOCOLS)[ip];groups=np.array(list(MASKS))[ig];truth=ic//5
    material=np.array([v[0] for v in stats.VARIANTS])[iv]
    method=np.array([v[1] for v in stats.VARIANTS])[iv]
    seed=np.array([v[2] for v in stats.VARIANTS],dtype=np.int64)[iv]
    scores=rng.normal(0,.7,size=(len(ic),6));scores[np.arange(len(ic)),truth]+=1.4
    z=scores-scores.max(1,keepdims=True);lp=z-np.log(np.exp(z).sum(1,keepdims=True));prob=np.exp(lp)
    contents=[f'synthetic-content-{i:02d}' for i in range(30)]
    frame=pd.DataFrame(dict(role_id=[f'synthetic/f{int(c)%5}/{p}/{g}' for c,p,g in zip(ic,targets,groups)],
        target=targets,group=groups,material=material,method=method,seed=seed,
        visit_id=[f'synthetic/{p}/c{int(c):02d}/r{int(r)}' for p,c,r in zip(targets,ic,rep)],
        content_id=np.array(contents)[ic],label_id=np.array(LABELS)[truth],
        is_U=np.array([int(y) in MASKS[g] for y,g in zip(truth,groups)],dtype=bool),prediction=scores.argmax(1),
        **{f'score{j}':scores[:,j] for j in range(6)},**{f'logp{j}':lp[:,j] for j in range(6)},**{f'p{j}':prob[:,j] for j in range(6)}))
    validation=stats.validate(frame,dict(rows=178560,endpoints=7440),{})
    data=stats.row_diagnostics(frame);cube=stats.cube_from(data,contents)
    business={c:LABELS[i//5] for i,c in enumerate(contents)}
    mult=stats.content_multiplicities(contents,business,draws=19)
    require(np.array_equal(mult.sum(1),np.full(19,30.))
        and all((mult[:,j:j+5].sum(1)==5).all() for j in range(0,30,5)),'RBD1 synthetic stratified shared counts')
    physical,logical=(stats.bootstrap_cuda(cube,mult,chunk=7) if cuda else stats.estimand_numpy(cube,mult))
    point,pointlogical=stats.estimand_numpy(cube);one,one_logical=stats.estimand_numpy(cube,np.ones((1,30)))
    require(np.max(np.abs(point-one[0]))<1e-12 and np.max(np.abs(pointlogical-one_logical[0]))<1e-12,
        'RBD1 synthetic pooled point/all-one resample')
    specs=stats.fixed_primary();primary=stats.contrasts(pointlogical,logical,specs)
    summaries,classes,matrices,quality=stats.physical_summaries(data)
    require(len(summaries)==4*3*124==1488 and len(matrices)==1488*36,
        'RBD1 full physical model and six-class confusion grid')
    replay=stats.independent_replay(data,contents,cube,mult,physical,logical,primary,specs,summaries)
    logical_summary=stats.reduce_table(summaries,['target','group','arm','material','method'],stats.METRICS)
    pooled=stats.reduce_table(logical_summary,['arm','material','method'],stats.METRICS)
    require(np.max(np.abs(pooled.set_index('arm').loc[stats.ARMS].F1_U.to_numpy()-pointlogical))<1e-12,
        'RBD1 synthetic model metrics and independent estimand')
    # Correct U classes must still pay for C -> U false positives.
    cm=np.zeros((6,6));cm[0,0]=4;cm[1,1]=4;before=stats.f1_numpy(cm)[0];cm[2,0]=4
    require(stats.f1_numpy(cm)[0]<before,'RBD1 full-six-class F1 denominator')
    # Physical seed metrics must not become one artificial confusion ensemble.
    first=np.zeros((6,6));second=first.copy();first[0,0]=10;second[0,1]=30
    average=.5*(stats.f1_numpy(first)[0]+stats.f1_numpy(second)[0]);ensemble=stats.f1_numpy(first+second)[0]
    require(abs(average-ensemble)>.01,'RBD1 no seed confusion ensemble')
    flip=stats.flips(data);require(len(stats.flip_pairs())==22 and len(flip)==95040,'RBD1 full paired error comparison grid')
    fy=stats.truths(flip);cc=flip.prediction_candidate.to_numpy()==fy;cr=flip.prediction_reference.to_numpy()==fy
    require(np.array_equal(flip.repaired.to_numpy(),cc&~cr) and np.array_equal(flip.new_error.to_numpy(),~cc&cr),
        'RBD1 synthetic paired flips independent truth replay')
    # Negative schema/identity tests act on metadata, never a real package.
    broken=frame.copy();broken.loc[0,'method']='unregistered'
    try:stats.validate(broken,dict(rows=178560,endpoints=7440),{})
    except RuntimeError:bad_registry=True
    else:raise RuntimeError('RBD1 unregistered synthetic rule accepted')
    return dict(passed=True,synthetic_only=True,rows=178560,roles=60,physical_variants=124,logical_rules=48,
        physical_metric_groups=1488,draws=19,CUDA=bool(cuda),validation=validation,independent_replay=replay,
        full_DataFrame_branch_executed=True,seed_metrics_not_ensembled=True,paired_error_rows=len(flip),
        probability_quality_rows=len(quality),bad_registry_rejected=bad_registry,
        actual_H_reads=0,target_U_training_numeric_reads=0,new_training=False,new_inference=False)
