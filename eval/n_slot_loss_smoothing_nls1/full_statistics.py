"""NLS1 complete source statistics: explicit sealed frames only, no readers.

Full-six confusion pooling within deployment x missing-business mask precedes
equal-cell aggregation. Shared content bootstrap is conditional on frozen
models; logit/probability ledgers describe endpoint differences, not causes.
"""
from __future__ import annotations

import hashlib
import time
import numpy as np
import pandas as pd
import torch
import common as c

ARMS=('K00P_A0','K00P_A1','K11P_A0','K11P_A1','K11Pperm_A0','K11Pperm_A1','S')
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
LOGITS=['logit_%d'%j for j in range(6)]
PROBS=['prob_%d'%j for j in range(6)]
METRICS=('F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'accuracy_U','accuracy_C','accuracy_all')
DRAWS=10000
BOOTSTRAP_SEED=2026110401
CANDIDATE='K11P_A1'
# Every term is evaluated on the same content multiplicities, including C5.
CONTRASTS=(
    ('C1',(('K11P_A1',1),('K00P_A0',-1))),
    ('C2',(('K11P_A1',1),('K11P_A0',-1))),
    ('C3',(('K11P_A1',1),('K00P_A1',-1))),
    ('C4',(('K11P_A1',1),('K11Pperm_A1',-1))),
    ('C5',(('K11P_A1',1),('K00P_A1',-1),('K11P_A0',-1),('K00P_A0',1))))
PAIR_LEDGERS=tuple((name,terms[0][0],terms[1][0]) for name,terms in CONTRASTS[:4])+(
    ('D-S','K11P_A1','S'),('D-K00-loss','K00P_A1','K00P_A0'),
    ('D-permutation-loss','K11Pperm_A1','K11Pperm_A0'))


def _scopes(cfg):
    roles=cfg['source_tasks'];registry={s['id']:s for s in roles}
    c.require(len(registry)==len(roles)==120 and tuple(cfg['labels'])==LABELS,
              'complete120 source scopes and canonical six classes')
    for s in roles:
        c.require(s.get('level')==s.get('kind')=='source' and len(s['missing'])==2
                  and len(s['validation_contents'])==6
                  and not set(s['validation_contents'])&set(s['train_contents']),
                  'source-only global-content holdout with two missing businesses')
    return registry


def score(frame,cfg):
    """Post-seal six-way CUDA64 probabilities; no prediction or label readers."""
    registry=_scopes(cfg);out=frame.copy()
    c.require(len(out)==120*len(ARMS)*24 and set(out.arm)==set(ARMS)
              and set(out.scope_id)==set(registry)
              and not out.duplicated(['scope_id','arm','visit_id']).any(),
              'all seven frozen arms and exact20160 labelled predictions')
    c.require(set(['label_id','content_id','protocol','is_U',*LOGITS])<=set(out),
              'explicit caller-provided sealed truth and logits')
    truth=out.label_id.map(dict(zip(LABELS,range(6))))
    c.require(truth.notna().all(),'canonical business labels')
    if 'true_class' in out:c.require(np.array_equal(out.true_class.to_numpy(),truth.to_numpy()),'existing truth replay')
    out['true_class']=truth.astype(np.int64)
    out['query_deployment']=out.scope_id.map({sid:s['query_deployment'] for sid,s in registry.items()})
    out['role_target']=out.scope_id.map({sid:s.get('role_target',s['excluded_deployment']) for sid,s in registry.items()})
    out['group']=out.scope_id.map({sid:s['group'] for sid,s in registry.items()})
    out['policy_group']=out.scope_id.map({sid:str(s['outer'])+'/'+s['excluded_deployment'] for sid,s in registry.items()})
    for sid,part in out.groupby('scope_id',sort=False,observed=True):
        s=registry[sid];u=part[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        c.require(len(u)==24 and u.visit_id.is_unique and set(u.content_id)==set(s['validation_contents'])
                  and u.groupby('content_id',observed=True).size().eq(4).all()
                  and u.groupby('label_id',observed=True).size().eq(4).all()
                  and part.groupby('arm',observed=True).size().eq(24).all()
                  and set(part.protocol)=={s['query_deployment']}
                  and np.array_equal(part.is_U.to_numpy(bool),np.isin(part.true_class,s['missing'])),
                  'same24 whole held-out visits across seven classifiers')
        visit_sets=[set(v.visit_id) for _,v in part.groupby('arm',observed=True)]
        c.require(all(v==visit_sets[0] for v in visit_sets),'same query visit identities across arms')
    z=out[LOGITS].to_numpy(np.float64)
    c.require(np.isfinite(z).all() and torch.cuda.is_available(),'finite logits and CUDA64 scoring')
    zz=torch.as_tensor(z,device='cuda',dtype=torch.float64)
    yy=torch.as_tensor(out.true_class.to_numpy(np.int64),device='cuda')
    logp=zz.log_softmax(1);p=logp.exp();row=torch.arange(len(out),device='cuda')
    c.require(bool(torch.isfinite(logp).all()) and bool(torch.isfinite(p).all()),
              'finite probability scoring; never silently sanitize overflowing logits')
    prediction=zz.argmax(1);other=zz.clone();other[row,yy]=float('-inf')
    out['prediction']=prediction.cpu().numpy();out['CE']=(-logp[row,yy]).cpu().numpy()
    onehot=torch.nn.functional.one_hot(yy,6).to(zz.dtype)
    out['Brier']=((p-onehot).square().sum(1)).cpu().numpy()
    out['correct']=out.prediction.eq(out.true_class)
    out['confidence']=p.max(1).values.cpu().numpy();out['true_probability']=p[row,yy].cpu().numpy()
    out['true_margin']=(zz[row,yy]-other.max(1).values).cpu().numpy()
    out['competitor']=other.argmax(1).cpu().numpy()
    pp=p.cpu().numpy()
    for j in range(6):out[PROBS[j]]=pp[:,j]
    canonical=out[out.arm.eq('S')]
    c.require(canonical.content_id.nunique()==18 and canonical.visit_id.nunique()==288,
              '18 actual content clusters and288 distinct visits')
    return out


def _f1(matrix):
    den=matrix.sum(-2)+matrix.sum(-1);diag=np.diagonal(matrix,axis1=-2,axis2=-1)
    return np.divide(2*diag,den,out=np.zeros_like(diag,dtype=float),where=den>0)


def _cell(part,missing):
    y=part.true_class.to_numpy(np.int64);pred=part.prediction.to_numpy(np.int64)
    matrix=np.bincount(y*6+pred,minlength=36).reshape(6,6);f=_f1(matrix)
    u=part.is_U.to_numpy(bool);cal=[k for k in range(6) if k not in missing]
    metric=dict(F1_U=float(f[list(missing)].mean()),F1_C=float(f[cal].mean()),F1_all=float(f.mean()))
    for name,column in (('CE','CE'),('Brier','Brier'),('accuracy','correct')):
        value=part[column].to_numpy(float)
        metric.update({name+'_U':float(value[u].mean()),name+'_C':float(value[~u].mean()),name+'_all':float(value.mean())})
    metric.update(U_to_C=int((u&np.isin(pred,cal)).sum()),C_to_U=int((~u&np.isin(pred,missing)).sum()),
        U_events=int(u.sum()),C_events=int((~u).sum()),
        U_errors=int((u&~part.correct.to_numpy(bool)).sum()),C_errors=int((~u&~part.correct.to_numpy(bool)).sum()))
    return metric,matrix,f


def _estimand(cube,missing):
    f=_f1(cube.sum(2))
    return np.stack([f[:,i,list(missing[i])].mean(1) for i in range(len(missing))],axis=1).mean(1)


def bootstrap(cube,classes,missing,guard=None,*,draws=DRAWS,seed=BOOTSTRAP_SEED):
    c.require(torch.cuda.is_available(),'CUDA64 source statistics')
    classes=np.asarray(classes);rng=np.random.default_rng(seed);n=len(classes)
    c.require(n==18 and all(np.sum(classes==k)==3 for k in range(6)),'three global content clusters per business')
    mult=np.zeros((draws,n),np.int64)
    for k in range(6):
        ix=np.flatnonzero(classes==k);picks=ix[rng.integers(0,3,size=(draws,3))]
        for row in range(draws):mult[row]+=np.bincount(picks[row],minlength=n)
    c.require(np.all(mult.sum(1)==18),'whole shared stratified content multiplicities')
    g=torch.as_tensor(cube,device='cuda',dtype=torch.float64)
    flat=g.permute(2,0,1,3,4).reshape(n,-1)
    selected=torch.as_tensor([[float(j in v) for j in range(6)] for v in missing],device='cuda',dtype=torch.float64)
    samples=[]
    for first in range(0,draws,128):
        if guard:guard()
        mm=torch.as_tensor(mult[first:first+128],device='cuda',dtype=torch.float64)
        cm=(mm@flat).reshape(-1,len(ARMS),len(missing),6,6)
        den=cm.sum(-2)+cm.sum(-1);diag=cm.diagonal(dim1=-2,dim2=-1)
        f=torch.where(den>0,2*diag/den,torch.zeros_like(den))
        samples.append(((f*selected[None,None]).sum(-1)/2).mean(-1).cpu().numpy())
    sample=np.concatenate(samples);point=_estimand(cube,missing)
    chosen=np.unique(np.linspace(0,draws-1,min(64,draws),dtype=np.int64))
    cpu=np.asarray([_estimand(cube*mult[r][None,None,:,None,None],missing) for r in chosen])
    error=float(np.max(np.abs(sample[chosen]-cpu)))
    c.require(error<1e-12,'independent CPU64 fixed-draw replay of CUDA64 statistic')
    return dict(samples=sample,point=point,multiplicities=mult,
        acceptance=dict(passed=True,CUDA64=True,CPU_fixed_draws=len(chosen),max_abs_error=error,
            seed=seed,draws=draws,content_stratified=True,shared_across_all_arms=True,
            unit='global content',independent_contents=18,conditional_on_frozen_models=True,
            same_draw_interaction=True,probabilities_ensembled=False))


def _ledger(scored,candidate,reference,comparison):
    keys=['scope_id','visit_id'];cand=scored[scored.arm.eq(candidate)]
    fields=['prediction','correct','CE','Brier','confidence','true_probability','true_margin','competitor',*PROBS,*LOGITS]
    ref=scored[scored.arm.eq(reference)][keys+fields]
    m=cand.merge(ref,on=keys,suffixes=('','_ref'),validate='one_to_one')
    m['candidate']=candidate;m['reference']=reference;m['comparison']=comparison
    m['repair']=~m.correct_ref&m.correct;m['new_error']=m.correct_ref&~m.correct
    m['both_wrong']=~m.correct_ref&~m.correct;m['both_correct']=m.correct_ref&m.correct
    m['changed_class']=m.prediction.ne(m.prediction_ref)
    m['error_state']=np.select([m.repair,m.new_error,m.both_wrong],['repair','new_error','both_wrong'],default='both_correct')
    for column in ('CE','Brier','confidence','true_probability','true_margin'):
        m['delta_'+column]=m[column]-m[column+'_ref']
    m['CE_damage']=m.delta_CE.clip(lower=0);m['CE_benefit']=(-m.delta_CE).clip(lower=0)
    m['wrong_more_confident']=m.both_wrong&m.confidence.gt(m.confidence_ref)
    m['wrong_to_wrong_changed']=m.both_wrong&m.changed_class
    m['competitor_changed']=m.competitor.ne(m.competitor_ref)
    # Mask is role-specific. Membership is taken from canonical labels of that
    # same source scope, not from prediction outcomes or an external label set.
    missing_by_scope={sid:set(p.loc[p.is_U,'true_class'].unique())
                      for sid,p in cand.groupby('scope_id',observed=True)}
    candidate_in_u=np.asarray([int(pred) in missing_by_scope[sid]
                              for sid,pred in zip(m.scope_id,m.prediction)],dtype=bool)
    reference_in_u=np.asarray([int(pred) in missing_by_scope[sid]
                              for sid,pred in zip(m.scope_id,m.prediction_ref)],dtype=bool)
    m['candidate_U_to_C']=m.is_U&~candidate_in_u
    m['reference_U_to_C']=m.is_U&~reference_in_u
    m['candidate_C_to_U']=~m.is_U&candidate_in_u
    m['reference_C_to_U']=~m.is_U&reference_in_u
    y=m.true_class.to_numpy(np.int64);comp=m.competitor_ref.to_numpy(np.int64)
    dz=m[LOGITS].to_numpy()-m[[v+'_ref' for v in LOGITS]].to_numpy()
    m['fixed_reference_margin_change']=dz[np.arange(len(m)),y]-dz[np.arange(len(m)),comp]
    return m


def _flip_summary(part):
    return dict(events=len(part),repaired=int(part.repair.sum()),new_error=int(part.new_error.sum()),
        both_wrong=int(part.both_wrong.sum()),both_correct=int(part.both_correct.sum()),
        changed=int(part.changed_class.sum()),wrong_to_wrong_changed=int(part.wrong_to_wrong_changed.sum()),
        wrong_more_confident=int(part.wrong_more_confident.sum()),
        candidate_U_to_C=int(part.candidate_U_to_C.sum()),reference_U_to_C=int(part.reference_U_to_C.sum()),
        candidate_C_to_U=int(part.candidate_C_to_U.sum()),reference_C_to_U=int(part.reference_C_to_U.sum()),
        delta_CE=float(part.delta_CE.mean()),delta_Brier=float(part.delta_Brier.mean()),
        delta_margin=float(part.delta_true_margin.mean()),
        gross_CE_damage=float(part.CE_damage.sum()),gross_CE_benefit=float(part.CE_benefit.sum()))


def evaluate(scored,cfg,guard=None,*,draws=DRAWS):
    """Seven fixed arms; no model selection, fitting or additional truth reads."""
    start=time.perf_counter();registry=_scopes(cfg)
    c.require(len(scored)==120*len(ARMS)*24 and set(scored.arm)==set(ARMS),'complete seven-arm scored frame')
    masks={s['group']:tuple(map(int,s['missing'])) for s in registry.values()}
    for s in registry.values():c.require(masks[s['group']]==tuple(map(int,s['missing'])),'fixed missing labels per mask')
    cell_rows=[];business_rows=[];confusions=[];secondary_rows=[]
    for (arm,dep,mask),part in scored.groupby(['arm','query_deployment','group'],sort=True,observed=True):
        if guard:guard()
        c.require(len(part)==240 and part.scope_id.nunique()==10 and
                  part.true_class.value_counts().reindex(range(6)).eq(40).all(),'ten tasks pooled before full-six F1')
        metric,matrix,perclass=_cell(part,masks[mask]);base=dict(arm=arm,query_deployment=dep,mask=mask)
        cell_rows.append(dict(base,**metric))
        for truth in range(6):
            b=part[part.true_class.eq(truth)]
            business_rows.append(dict(base,class_id=truth,business=LABELS[truth],subset='U' if truth in masks[mask] else 'C',
                F1=float(perclass[truth]),CE=float(b.CE.mean()),Brier=float(b.Brier.mean()),
                margin=float(b.true_margin.mean()),events=len(b),correct=int(b.correct.sum())))
            for pred in range(6):confusions.append(dict(base,true_class=truth,prediction=pred,count=int(matrix[truth,pred])))
    for (arm,policy,mask),part in scored.groupby(['arm','policy_group','group'],sort=True,observed=True):
        c.require(len(part)==48 and part.scope_id.nunique()==2,'secondary two-inner policy pooling only')
        metric,_,_=_cell(part,masks[mask]);secondary_rows.append(dict(arm=arm,policy_group=policy,mask=mask,**metric))
    cells=pd.DataFrame(cell_rows);secondary=pd.DataFrame(secondary_rows)
    c.require(len(cells)==len(ARMS)*12 and len(secondary)==len(ARMS)*60,'complete12 primary and60 secondary cells per arm')
    overall=cells.groupby('arm',sort=False,observed=True)[list(METRICS)].mean().reset_index()
    dep=cells.groupby(['arm','query_deployment'],observed=True)[list(METRICS)].mean().reset_index()
    mask_table=cells.groupby(['arm','mask'],observed=True)[list(METRICS)].mean().reset_index()
    overall['worst_deployment_F1_U']=overall.arm.map(dep.groupby('arm',observed=True).F1_U.min())
    contents=sorted(scored.content_id.unique());bycontent=scored[['content_id','true_class']].drop_duplicates()
    c.require(len(contents)==len(bycontent)==18,'one label per independent content')
    content_classes=bycontent.set_index('content_id').loc[contents].true_class.to_numpy(np.int64)
    cellkeys=sorted(set(zip(scored.query_deployment,scored.group)));ci={v:i for i,v in enumerate(contents)}
    c.require(len(cellkeys)==12,'exact twelve deployment x mask cells')
    cube=np.zeros((len(ARMS),len(cellkeys),18,6,6),np.int64)
    for (arm,d,m,content),part in scored.groupby(['arm','query_deployment','group','content_id'],observed=True,sort=False):
        cm=np.bincount(part.true_class.to_numpy(np.int64)*6+part.prediction.to_numpy(np.int64),minlength=36).reshape(6,6)
        cube[ARMS.index(arm),cellkeys.index((d,m)),ci[content]]=cm
    boot=bootstrap(cube,content_classes,[masks[m] for _,m in cellkeys],guard,draws=draws)
    indexed=overall.set_index('arm');point=indexed.loc[list(ARMS)].F1_U.to_numpy()
    c.require(float(np.max(np.abs(point-boot['point'])))<1e-12,'primary point matches content CM cube')
    comparisons=[];contrasts=[]
    for name,terms in CONTRASTS:
        sample=sum(coef*boot['samples'][:,ARMS.index(arm)] for arm,coef in terms)
        interval=np.quantile(sample,[.005,.995],method='linear');contrasts.append(sample)
        row=dict(comparison=name,terms=[dict(arm=a,coefficient=k) for a,k in terms],
            candidate=terms[0][0],reference=terms[1][0] if len(terms)==2 else 'same-draw interaction',
            delta_F1_U=float(sum(k*indexed.loc[a,'F1_U'] for a,k in terms)),
            lower99=float(interval[0]),upper99=float(interval[1]),supported_positive=bool(interval[0]>0),
            individual_coverage=.99,family_comparisons=5,family_nominal_coverage=.95,
            draws=draws,content_clusters=18,conditional_on_fixed_models=True,
            interaction=len(terms)>2,
            **{'delta_'+metric:float(sum(k*indexed.loc[a,metric] for a,k in terms)) for metric in METRICS if metric!='F1_U'})
        comparisons.append(row)
    costs=[]
    for ref in ('K00P_A0','S'):
        delta=float(indexed.loc[CANDIDATE,'F1_C']-indexed.loc[ref,'F1_C'])
        costs.append(dict(candidate=CANDIDATE,reference=ref,level='overall',delta_F1_C=delta,allowed_loss=.01,passed=delta>=-.01))
        for deployment,part in dep.groupby('query_deployment',sort=True,observed=True):
            pp=part.set_index('arm');delta=float(pp.loc[CANDIDATE,'F1_C']-pp.loc[ref,'F1_C'])
            costs.append(dict(candidate=CANDIDATE,reference=ref,level=deployment,delta_F1_C=delta,allowed_loss=.02,passed=delta>=-.02))
    ledgers=[];flips=[];flip_parts=[]
    for name,candidate,reference in PAIR_LEDGERS:
        ledger=_ledger(scored,candidate,reference,name);ledgers.append(ledger)
        for subset,part in (('all',ledger),('U',ledger[ledger.is_U]),('C',ledger[~ledger.is_U])):
            flips.append(dict(comparison=name,candidate=candidate,reference=reference,subset=subset,**_flip_summary(part)))
        for state,part in ledger.groupby('error_state',observed=True):
            flip_parts.append(dict(comparison=name,candidate=candidate,reference=reference,error_state=state,**_flip_summary(part)))
    ledger=pd.concat(ledgers,ignore_index=True)
    def grouped_flips(keys):
        records=[]
        for key,part in ledger.groupby(['comparison','candidate','reference',*keys],observed=True,sort=False):
            records.append(dict(zip(['comparison','candidate','reference',*keys],key),**_flip_summary(part)))
        return pd.DataFrame(records)
    confidence=scored.groupby(['arm','is_U','correct'],observed=True).agg(events=('confidence','size'),
        mean_confidence=('confidence','mean'),mean_CE=('CE','mean'),mean_Brier=('Brier','mean'),
        mean_true_probability=('true_probability','mean'),mean_true_margin=('true_margin','mean'),
        max_CE=('CE','max')).reset_index()
    business=pd.DataFrame(business_rows)
    overall_business=business.groupby(['arm','class_id','business','subset'],observed=True)[['F1','CE','Brier','margin']].mean().reset_index()
    confusion=pd.DataFrame(confusions)
    tables=dict(primary_metrics=overall,primary_deployment_mask_metrics=cells,deployment_metrics=dep,mask_metrics=mask_table,
        business_metrics=business,overall_business_metrics=overall_business,
        confusion_deployment_mask=confusion,
        confusion_overall=confusion.groupby(['arm','true_class','prediction'],observed=True)['count'].sum().reset_index(),
        confusion_deployment=confusion.groupby(['arm','query_deployment','true_class','prediction'],observed=True)['count'].sum().reset_index(),
        confusion_mask=confusion.groupby(['arm','mask','true_class','prediction'],observed=True)['count'].sum().reset_index(),
        secondary_policy_mask_metrics=secondary,
        secondary_overall_metrics=secondary.groupby('arm',observed=True)[list(METRICS)].mean().reset_index(),
        primary_comparisons=pd.DataFrame(comparisons),C_cost=pd.DataFrame(costs),
        error_flip_summary=pd.DataFrame(flips),error_flip_probability_partition=pd.DataFrame(flip_parts),
        probability_margin_ledger=ledger,changed_predictions=ledger[ledger.changed_class].copy(),
        error_flips_business=grouped_flips(['true_class','is_U']),
        error_flips_deployment=grouped_flips(['query_deployment','is_U']),
        error_flips_content=grouped_flips(['content_id','query_deployment','is_U']),
        confidence_by_correctness=confidence)
    summary=dict(passed=True,source_only=True,source_tasks=120,models=120*len(ARMS),
        new_classification_fits=360,prediction_rows=len(scored),arms=list(ARMS),
        independent_contents=18,independent_visits=288,role_events_per_arm=2880,
        primary_aggregation='pool full-six CM within query-deployment x mask, equal12cells',
        secondary_aggregation='pool2inner perpolicy/mask,equal60cells;historical comparison only',
        main_candidate=CANDIDATE,five_primary_comparisons=[v[0] for v in CONTRASTS],
        performance=overall.to_dict('records'),comparisons=comparisons,C_practice_cost=costs,
        all_C_practice_cost_passed=all(v['passed'] for v in costs),bootstrap=boot['acceptance'],
        actual_H_completed=False,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        old_results_not_replaced=True,full_source_not_pilot=True,
        probability_margin_ledger_rows=len(ledger),both_wrong_unchanged_retained=True,
        source_intervals_separate_from_outer_family=True,seconds=time.perf_counter()-start)
    return dict(summary=summary,tables=tables,arrays=dict(confusion_content_cube=cube,
        shared_content_multiplicities=boot['multiplicities'],bootstrap_F1_U=boot['samples'],point_F1_U=boot['point'],
        primary_comparison_draws=np.column_stack(contrasts)))


def engineering():
    """Complete artificial120-task fixture, CUDA64 + fixed64 CPU draw replay."""
    names=['p0','p1','p2','p3'];contents=[[f'b{k}c{j}' for j in range(3)] for k in range(6)]
    masks={'G0':(2,4),'G1':(0,3),'G2':(1,5)};roles=[];records=[]
    for outer in range(5):
        for ex in range(4):
            target=names[(ex+1)%4]
            for group,missing in masks.items():
                for inner in range(2):
                    held=[contents[k][(outer+inner)%3] for k in range(6)]
                    train=[v for cs in contents for v in cs if v not in held]
                    role=dict(id=f'source/artificial/f{outer}/{names[ex]}/{group}/i{inner}',kind='source',level='source',
                        outer=outer,excluded_deployment=names[ex],role_target=names[ex],target=target,query_deployment=target,
                        group=group,missing=list(missing),validation_contents=held,train_contents=train)
                    roles.append(role)
                    for y,content in enumerate(held):
                        for rep in range(4):
                            visit=hashlib.sha256((target+content+str(rep)).encode()).hexdigest()
                            for arm in ARMS:
                                cutoff=(outer+2*y)%5
                                if arm=='K11P_A1':cutoff=min(4,cutoff+1)
                                if arm=='K00P_A1':cutoff=max(0,cutoff-1)
                                pred=y if rep<cutoff else (y+1)%6
                                z=np.full(6,-.25);z[pred]=1.
                                records.append(dict(scope_id=role['id'],arm=arm,visit_id=visit,content_id=content,
                                    label_id=LABELS[y],protocol=target,is_U=y in missing,**dict(zip(LOGITS,z))))
    cfg=dict(source_tasks=roles,labels=list(LABELS));frame=pd.DataFrame(records)
    scored=score(frame,cfg);result=evaluate(scored,cfg,draws=128)
    c.require(result['summary']['prediction_rows']==20160 and len(result['summary']['comparisons'])==5,
              'seven-arm full fixture and five-family source summary')
    primary=result['tables']['primary_metrics'].set_index('arm')
    secondary=result['tables']['secondary_overall_metrics'].set_index('arm')
    diff=float((primary.F1_U-secondary.F1_U).abs().max())
    c.require(diff>1e-4,'fixture distinguishes twelve pooled cells from mean60 policy F1')
    draws=result['arrays']['bootstrap_F1_U'];inter=result['arrays']['primary_comparison_draws'][:,-1]
    expected=draws[:,ARMS.index('K11P_A1')]-draws[:,ARMS.index('K00P_A1')]-draws[:,ARMS.index('K11P_A0')]+draws[:,ARMS.index('K00P_A0')]
    c.require(np.array_equal(inter,expected),'same-draw four-term interaction exact replay')
    ledger=result['tables']['probability_margin_ledger']
    c.require(len(ledger)==20160 and ledger.both_wrong.any() and ledger.both_correct.any(),
              'all still-wrong and unchanged visits retained in probability ledger')
    return dict(passed=True,synthetic_only=True,source_tasks=120,arms=len(ARMS),prediction_rows=len(scored),
        source_query_reads=0,H_reads=0,query_pre_reads=0,new_training=0,
        bootstrap_draws=128,bootstrap_CPU_CUDA_error=result['summary']['bootstrap']['max_abs_error'],
        CPU_fixed_draws=result['summary']['bootstrap']['CPU_fixed_draws'],
        primary_secondary_F1_difference=diff,primary12cell_estimator=True,
        same_draw_interaction=True,still_wrong_retained=True,all_class_confusion=True)
