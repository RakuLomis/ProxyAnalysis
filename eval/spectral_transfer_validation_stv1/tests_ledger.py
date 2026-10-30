"""Synthetic-only STV1 ledger algebra, weighted score and path regression."""
import contextlib
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
import ledger


def spectral_fixture():
    rng=np.random.default_rng(2026102803);rows=[]
    for label in range(6):
        a=rng.normal(size=(4,64));a/=np.linalg.norm(a,axis=1,keepdims=True)
        b=rng.normal(size=(4,64));b/=np.linalg.norm(b,axis=1,keepdims=True)
        pa=a.mean(0);pb=b.mean(0);ca=(a-pa).T@(a-pa)/4;cb=(b-pb).T@(b-pb)/4
        dx=rng.normal(size=167)*.1;dp=pa-pb;score=rng.normal(size=6);score-=score.mean()
        rows.append(dict(role_id='synthetic-role',target='synthetic-deployment',group='G0',material='R-ID',
            seed=2026102701,t=4.,kappa=1.,class_id=label,label_id='synthetic-class-'+str(label),
            delta_x=dx,delta_phi=dp,centered_spectral_score_shift=score,
            delta_x_RMS=float(np.sqrt(np.mean(dx*dx))),delta_phi_RMS=float(np.sqrt(np.mean(dp*dp))),
            centered_spectral_score_RMS=float(np.sqrt(np.mean(score*score))),
            generated_phi_mean=pa,reference_phi_mean=pb,
            generated_centered_phi_variance=np.diag(ca),reference_centered_phi_variance=np.diag(cb),
            generated_centered_phi_covariance_trace=float(np.trace(ca)),
            reference_centered_phi_covariance_trace=float(np.trace(cb)),
            centered_phi_covariance_RMSE=float(np.sqrt(np.mean((ca-cb)**2))),
            reference_kind='adapted-source-U-post' if label in [1,5] else 'real-target-C-post',
            OOF=False,true_target_U_used=False))
    return pd.DataFrame(rows)


def score_fixture():
    rng=np.random.default_rng(2026102804);n=12;raw=pd.DataFrame(dict(row_index=np.arange(n)))
    for prefix in ['z00','deltaW','Fourier']:
        a=rng.normal(size=(n,6))
        for j in range(6):raw[prefix+str(j)]=a[:,j]
    classes=np.repeat(np.arange(6),2);is_u=np.isin(classes,[1,5])
    mass=np.tile([1/18,1/9],6)
    members=pd.DataFrame(dict(row_index=np.arange(n),class_id=classes,sample_mass=mass,
        parent_token=['p'+str(i) for i in range(n)],content_id=['c'+str(y) for y in classes],is_U=is_u))
    metrics=pd.DataFrame(dict(row_index=np.arange(n),is_U=is_u,old_error_group=np.arange(n)%4,
        Fourier_margin=rng.normal(size=n),B00_ce=np.ones(n),B11_ce=np.full(n,.8),
        symmetric_CE_affine=np.full(n,-.3),symmetric_CE_fourier=np.full(n,.1)))
    endpoint=dict(delta_bias=rng.normal(size=6),centered_Fourier_constant=np.zeros(6))
    identity=dict(role_id='synthetic-role',target='synthetic-deployment',group='G0',material='R-ID',
        seed=2026102701,t=4.,kappa=1.,cohort='training')
    return raw,metrics,members,endpoint,identity


def geometry_fixture():
    rng=np.random.default_rng(2026102805);z=rng.normal(size=(11,5));mass=np.full(11,1/11)
    mu=mass@z;sd=np.sqrt(mass@((z-mu)**2))
    identity=dict(role_id='synthetic-role',target='synthetic-deployment',group='G0',material='R-ID',
        seed=2026102701,t=4.,kappa=1.,cohort='training',block='Fourier')
    cols=pd.DataFrame([dict(identity,column=j,weighted_mean=mu[j],weighted_SD=sd[j]) for j in range(5)])
    summaries=[];eig=[]
    for name,x in [('raw',z),('centered',z-mu)]:
        values=np.linalg.eigvalsh(x.T@(mass[:,None]*x));trace=float(values.sum())
        threshold=np.finfo(float).eps*max(x.shape)*float(values[-1])
        summaries.append(dict(identity,centering=name,rows=11,columns=5,rank=int((values>threshold).sum()),
            rank_cutoff=threshold,participation_rank=trace*trace/float(values@values),trace=trace))
        eig.extend([dict(identity,centering=name,index=i,eigenvalue=v) for i,v in enumerate(values)])
    return pd.DataFrame(summaries),cols,pd.DataFrame(eig)


def run_synthetic():
    started=time.perf_counter();frame=spectral_fixture()
    loc,within,centers,errors=ledger.spectral_tables(frame,[1,5])
    ledger.require(len(loc)==len(within)==6 and len(centers)==15,'Synthetic local six-center geometry')
    ledger.require(centers.highlighted_pair.sum()==2 and not centers.OOF.any(),'Synthetic pair/reference semantics')
    ledger.require(np.max(np.abs(loc.finite_RFF_mean_distance_squared.to_numpy()-
        (np.stack(frame.delta_phi)**2).sum(1)))<1e-12,'Synthetic finite RFF distance')
    bad=frame.copy(deep=True);bad.loc[0,'generated_centered_phi_covariance_trace']+=1e-3
    try:ledger.spectral_tables(bad,[1,5])
    except RuntimeError:bad_moment_rejected=True
    else:raise AssertionError('Incorrect moment accepted')
    raw,metrics,members,endpoint,identity=score_fixture()
    scores,groups=ledger.score_tables(raw,metrics,members,endpoint,identity)
    ledger.require(len(scores)==9 and set(groups.error_group)=={0,1,2,3},'Synthetic scopes and error groups')
    allrow=scores[scores.partition.eq('all')].iloc[0]
    v=raw[['Fourier'+str(i) for i in range(6)]].to_numpy(float);v-=v.mean(1,keepdims=True)
    w=members.sample_mass.to_numpy(float);mean=w@v;cov=(v-mean).T@(w[:,None]*(v-mean))
    ledger.require(np.max(np.abs(np.asarray(allrow.Fourier_covariance).reshape(6,6)-cov))<1e-12
        and np.max(np.abs(np.asarray(allrow.Fourier_mean)-mean))<1e-12,
        'Synthetic score covariance independent weighted replay')
    broken=members.copy();broken.loc[0,'row_index']=1
    try:ledger.score_tables(raw,metrics,broken,endpoint,identity)
    except RuntimeError:order_rejected=True
    else:raise AssertionError('Mismatched score/member rows accepted')
    geometry,ge=ledger.geometry_tables(*geometry_fixture())
    ledger.require(len(geometry)==2 and ge['participation_rank_error']<1e-12,'Synthetic full saved eigenvalue replay')
    # The allowlist is tested without reading real experiment data.
    parent=ledger.OUT/'engineering/synthetic-ledger-work'
    ledger.fs(parent).mkdir(parents=True,exist_ok=True)
    ledger.require(parent.resolve().is_relative_to(ledger.OUT.resolve()),'Synthetic ledger temporary scope')
    with tempfile.TemporaryDirectory(prefix='fixture-',dir=str(parent)) as tmp:
        root=Path(tmp).resolve();rbd=root/'rbd';rid='synthetic-role';role=dict(id=rid)
        directory=rbd/'diagnostics'/rid;directory.mkdir(parents=True)
        derivative=directory/'class-spectral-shift.parquet';derivative.write_text('synthetic opaque fixture',encoding='utf-8')
        unknown=directory/'unknown.parquet';unknown.write_text('synthetic forbidden',encoding='utf-8')
        marker=directory/'complete.json'
        import json
        digest=ledger.sha(derivative);udigest=ledger.sha(unknown)
        marker.write_text(json.dumps(dict(passed=True,role_id=rid,files={
            derivative.relative_to(root).as_posix():digest,unknown.relative_to(root).as_posix():udigest})),encoding='utf-8')
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(ledger,'ROOT',root));stack.enter_context(patch.object(ledger,'RBD',rbd))
            stack.enter_context(patch.object(ledger,'rel',lambda p:Path(p).resolve().relative_to(root).as_posix()))
            reader=ledger.BoundReader(role,dict(complete=marker.relative_to(root).as_posix(),complete_sha256=ledger.sha(marker)))
            ledger.require(reader.path('class-spectral-shift.parquet')==derivative,'Synthetic authorized derivative')
            try:reader.path('unknown.parquet')
            except RuntimeError:unknown_rejected=True
            else:raise AssertionError('Unregistered derivative type accepted')
            try:reader.path('../outside.parquet')
            except RuntimeError:outside_rejected=True
            else:raise AssertionError('Outside role derivative accepted')
    return dict(passed=True,synthetic_only=True,actual_experiment_data_read=False,new_training=0,new_forward=0,
        six_class_centers=True,center_pairs=15,unequal_inherited_mass=True,
        saved_score_covariance_replayed=True,full_Gram_eigenvalues_replayed=True,
        incorrect_moment_rejected=bad_moment_rejected,member_order_rejected=order_rejected,
        unknown_derivative_rejected=unknown_rejected,outside_role_rejected=outside_rejected,
        maximum_moment_error=max(errors.values()),seconds=time.perf_counter()-started)


if __name__=='__main__':
    import json
    print(json.dumps(run_synthetic(),ensure_ascii=False,indent=2))
