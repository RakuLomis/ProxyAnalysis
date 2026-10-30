"""Synthetic-only full evaluator/branch barrier regression; caller budgets it."""
from common import *
import full_evaluate as evaluate


def _H_wrapper_synthetic():
    """Exercise the exact memory block used after real prediction sealing."""
    rng=np.random.default_rng(2026102802);n=24;y=np.repeat(np.arange(6),4);visits=['memory-visit-'+str(i) for i in range(n)]
    rid='synthetic-H-block';material='R-ID';seed=SEEDS[0]
    r=dict(id=rid,target='synthetic',group='G1',ptp_t=4.,missing=list(MASKS['G1']))
    truth=pd.DataFrame(dict(visit_id=visits,content_id=['memory-content-'+str(v) for v in y],
        label_id=np.array(LABELS)[y],is_U=np.isin(y,r['missing'])))
    # One of all four LR/J outcomes per class, so the wrapper cannot omit
    # the opposite failure group while producing a plausible aggregate.
    z00=rng.normal(0,.02,size=(n,6));joint=rng.normal(0,.02,size=(n,6))
    for i,label in enumerate(y):
        group=i%4;z00[i,label if group in (0,1) else (label+1)%6]+=3.
        joint[i,label if group in (0,2) else (label+2)%6]+=4.
    fourier=rng.normal(0,.1,size=(n,6));db=rng.normal(0,.05,size=6)
    fc=rng.normal(0,.02,size=6);dw=joint-z00-db-fourier
    penalties={name:dict(linear_L2=.1 if name in ('B00','B01') else .11,
        Fourier_L2=.03 if name in ('B01','B11') else 0.) for name in evaluate.diagnostics.CORNERS}
    const=dict(delta_bias=db.tolist(),Fourier_constant=fc.tolist(),penalties=penalties)
    def package(a,w,f):
        block=pd.DataFrame(dict(role_id=rid,target=r['target'],group=r['group'],material=material,seed=seed,
            visit_id=visits,row_index=np.arange(n),**{'z00'+str(j):a[:,j] for j in range(6)},
            **{'deltaW'+str(j):w[:,j] for j in range(6)},**{'Fourier'+str(j):f[:,j] for j in range(6)}))
        scores=dict(B00=a,B10=a+w+db,B01=a+f,B11=a+w+db+f);records=[]
        for method,z in scores.items():
            records.append(pd.DataFrame(dict(role_id=rid,target=r['target'],group=r['group'],material=material,method=method,
                seed=0 if method=='B00' else seed,visit_id=visits,prediction=z.argmax(1),
                **{k:z[:,j] for j,k in enumerate(evaluate.SCORES)})))
        return block,pd.concat(records,ignore_index=True)
    block,scored=package(z00,dw,fourier)
    out=evaluate._score_branch_block(r,material,seed,block,truth.iloc[::-1].reset_index(drop=True),const,scored,dict(kappa=1.))
    row=out['row_metrics'];require(len(row)==24 and set(row.old_error_group)=={0,1,2,3}
        and row.old_error_group.value_counts().eq(6).all(),'synthetic H wrapper all four old error groups')
    require(row.visit_id.tolist()==visits and row.content_id.tolist()==truth.content_id.tolist()
        and row.is_U.equals(truth.is_U),'synthetic H wrapper joins truth by visit and preserves row order')
    require(len(out['risks'])==36 and len(out['paths'])==len(out['centered_paths'])==9
        and len(out['errors'])==len(out['margins'])==12 and len(out['activities'])==3
        and len(out['spectral'])==6 and out['centers'][0]['max_full_score_error']<1e-10,
        'synthetic H wrapper full output schema and reference centering')
    ce_error=max(v['identity_error'] for v in out['paths'])
    require(ce_error<1e-10 and all(v['full_prediction_unchanged'] for v in out['centers']),
        'synthetic H wrapper original CE paths and unchanged full model')
    # Empty error groups are retained with counts0 and NA, not dropped.
    good=rng.normal(0,.01,size=(n,6));good[np.arange(n),y]+=5.
    bb,ss=package(good,np.zeros_like(good),np.zeros_like(good))
    empty=evaluate._score_branch_block(r,material,seed,bb,truth,const,ss,dict(kappa=1.))
    absent=[v for v in empty['errors'] if v['old_error_group'] in (1,2,3)]
    require(len(absent)==9 and all(v['visits']==0 and v['B11_ce'] is None for v in absent),
        'synthetic H wrapper retains empty error strata explicitly')
    def new_package(linear,f):
        block=pd.DataFrame(dict(role_id=rid,target=r['target'],group=r['group'],material=material,method='RF167',seed=seed,
            visit_id=visits,row_index=np.arange(n),**{'linear'+str(j):linear[:,j] for j in range(6)},
            **{'Fourier'+str(j):f[:,j] for j in range(6)}))
        z=linear+f;score=pd.DataFrame(dict(role_id=rid,material=material,method='RF167',seed=seed,
            visit_id=visits,prediction=z.argmax(1),**{k:z[:,j] for j,k in enumerate(evaluate.SCORES)}))
        return block,score
    cn=dict(V_frobenius_squared=2.,lambda_F=.0025,fourier_L2=.005,
        metadata_path='synthetic-no-file.json',metadata_sha256='c'*64)
    nb,ns=new_package(joint-fourier,fourier)
    activity=evaluate._new_branch_activity_block(r,material,'RF167',seed,nb,truth,cn,ns)
    require(len(activity)==3 and all(v['energy_reconstruction_relative_error']<1e-10 for v in activity),
        'synthetic new branch activity energy/RMS schema')
    zero=np.zeros_like(joint);zb,zs=new_package(zero,zero);zc=dict(cn,V_frobenius_squared=0.,fourier_L2=0.)
    zeroactivity=evaluate._new_branch_activity_block(r,material,'RF167',seed,zb,truth,zc,zs)
    require(all(v['Fourier_parameter_exact_zero'] and v['Fourier_centered_score_exact_zero']
        and v['total_centered_score_exact_zero'] and v['Fourier_to_total_energy_ratio'] is None for v in zeroactivity),
        'synthetic new branch zero-total ratio stays NA')
    return dict(passed=True,synthetic_only=True,rows=24,four_error_groups=True,empty_error_strata_retained=9,
        full_wrapper='actual _score_branch_block and _new_branch_activity_block',
        output_counts=dict(row_metrics=len(row),risks=len(out['risks']),CE_paths=len(out['paths']),
            centered_paths=len(out['centered_paths']),error_groups=len(out['errors']),spectral_classes=len(out['spectral']),new_activity=len(activity)),
        CE_path_max_error=ce_error,centered_full_score_error=out['centers'][0]['max_full_score_error'],
        no_file_or_package_reads=True,new_training=0,H_reads=0,target_U_training_numeric_reads=0)


def run():
    require(len(evaluate.variants())==len(set(evaluate.variants()))==124,'synthetic exact physical variants')
    roles=[dict(id='synthetic-'+str(i)) for i in range(60)];cfg=dict(roles=roles)
    registry=[dict(role_id=r['id'],material=m,rule=rule,seed=seed,path='synthetic/model.pt',
        sha256='a'*64,metadata_path='synthetic/model.json') for r in roles
        for m in TRAIN_MATERIALS for rule in RULES for seed in SEEDS]
    evaluate._new_registry(registry,cfg);neg=[]
    for name,entries in [('missing-model',registry[:-1]),('duplicate-model',registry[:-1]+registry[:1])]:
        try:evaluate._new_registry(entries,cfg)
        except RuntimeError:neg.append(name)
        else:raise RuntimeError('synthetic incomplete scientific registry accepted')
    header=dict(passed=True,roles=60,new_models=1440,old_endpoints=2400,nested_checks=1800,contract_sha256='b'*64)
    evaluate._header(header,'models','b'*64)
    for key in ['new_models','old_endpoints','nested_checks']:
        bad=dict(header);bad[key]-=1
        try:evaluate._header(bad,'models','b'*64)
        except RuntimeError:neg.append('incomplete-'+key)
        else:raise RuntimeError('synthetic incomplete H gate accepted')
    phead=dict(passed=True,roles=60,physical_variants=124,endpoints=7440,rows=178560,H_labels_read=False,contract_sha256='b'*64)
    evaluate._header(phead,'predictions','b'*64)
    for kind in ['H-pre','target-U','source-query-pre']:
        try:evaluate.h_package({},kind)
        except RuntimeError:neg.append(kind)
        else:raise RuntimeError('synthetic forbidden H capability accepted')
    rng=np.random.default_rng(2026102801);raw=rng.normal(size=(9,167));mu=rng.normal(size=167)*.1
    scale=rng.uniform(.5,2,size=167);omega=rng.normal(size=(32,167))*.2
    weight=rng.normal(size=(6,231))*.1;bias=rng.normal(size=6)*.1
    query=pd.DataFrame(raw,columns=evaluate.REPCOLS);query['visit_id']=['syn-'+str(i) for i in range(9)]
    model=dict(weight=tensor(weight),bias=tensor(bias),mu=tensor(mu),scale=tensor(scale),omega=tensor(omega))
    out=evaluate.prediction_frame(model,query)
    x=(raw-mu)/scale;phi=np.concatenate([np.cos(x@omega.T),np.sin(x@omega.T)],axis=1)/np.sqrt(32)
    score=x@weight[:,:167].T+phi@weight[:,167:].T+bias
    z=score-score.max(1,keepdims=True);lp=z-np.log(np.exp(z).sum(1,keepdims=True))
    error=max(float(np.abs(out[evaluate.SCORES].to_numpy()-score).max()),
        float(np.abs(out[evaluate.LOGPS].to_numpy()-lp).max()))
    require(error<1e-10 and np.array_equal(out.prediction.to_numpy(),score.argmax(1)),
        'synthetic full post-only predictor vs independent NumPy')
    try:evaluate.prediction_frame(model,query.assign(label_id='forbidden'))
    except RuntimeError:neg.append('truth-column')
    else:raise RuntimeError('synthetic full predictor accepted truth')
    lr=dict(weight=model['weight'][:,:167],bias=model['bias'])
    zero=dict(model,weight=torch.cat([lr['weight'],torch.zeros_like(model['weight'][:,167:])],1))
    baseline=evaluate.prediction_frame(zero,query)
    expected=tensor(x)@lr['weight'].T+lr['bias']
    zeroerror=float(np.abs(baseline[evaluate.SCORES].to_numpy()-expected.cpu().numpy()).max())
    require(zeroerror<1e-12,'synthetic zero Fourier exactly retains LR')
    h_wrapper=_H_wrapper_synthetic()
    return dict(passed=True,synthetic_only=True,physical_variants=124,new_registry_models=1440,
        full_prediction_rows=178560,negative_checks=neg,independent_forward_error=error,
        zero_Fourier_forward_error=zeroerror,new_training=0,H_reads=0,target_U_training_numeric_reads=0,
        device='cuda:0',dtype='float64',H_memory_wrapper=h_wrapper)
