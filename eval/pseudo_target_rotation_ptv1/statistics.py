"""PTV1 fixed-method source rotation statistics; explicit frames, no readers.

The primary unit of pooling is excluded deployment x pseudo-target x mask.
All six classes compete before F1_U is extracted. Content-cluster bootstrap
uses the same stratified global-content multiplicities for every frozen arm.
Historical-ring and newly rotated directions retain separate estimands.
"""
from __future__ import annotations

import hashlib
import time
import numpy as np
import pandas as pd
import torch
import common as c

ARMS=('S','K00P','K11P','K11Pperm')
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
LOGITS=['logit_%d'%j for j in range(6)]
PROBS=['prob_%d'%j for j in range(6)]
METRICS=('F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'accuracy_U','accuracy_C','accuracy_all')
CONTRASTS=(('C1','K11P','K00P'),('C2','K11P','K11Pperm'),('C3','K00P','S'))
DRAWS=10000
BOOTSTRAP_SEED=2026110501
TAIL=.05/(2*3)
INDIVIDUAL_COVERAGE=1-.05/3


def _scopes(cfg):
    roles=cfg.get('source_tasks',cfg.get('roles',cfg.get('scopes')))
    c.require(isinstance(roles,list),'explicit complete source role registry')
    registry={s['id']:s for s in roles}
    c.require(len(registry)==len(roles)==360 and tuple(cfg['labels'])==LABELS,
              '360 unique source scopes and canonical six classes')
    deployments={s['excluded_deployment'] for s in roles}
    c.require(len(deployments)==4,'exact four TCP deployments')
    contexts={};historical=0
    for s in roles:
        ex=s['excluded_deployment'];q=s['query_deployment']
        c.require(s.get('level')==s.get('kind')=='source' and q in deployments and q!=ex
                  and len(s['missing'])==2 and len(s['validation_contents'])==6
                  and not set(s['validation_contents'])&set(s['train_contents'])
                  and set(s['sources'])==deployments-{ex,q} and len(s['sources'])==2
                  and isinstance(s['is_historical_direction'],bool),
                  'source-only content holdout, two legal sources, explicit historical flag')
        key=(s['outer'],ex,s['group'],s['inner_index'])
        contexts.setdefault(key,[]).append(s)
        historical+=int(s['is_historical_direction'])
    c.require(len(contexts)==120 and historical==120,'120 old ring and240 rotated roles')
    for values in contexts.values():
        first=values[0]
        c.require(len(values)==3 and len({v['query_deployment'] for v in values})==3
                  and sum(v['is_historical_direction'] for v in values)==1
                  and all(v['validation_contents']==first['validation_contents']
                          and v['train_contents']==first['train_contents']
                          and v['missing']==first['missing'] for v in values),
                  'all three legal pseudo-targets preserve context membership and mask')
    return registry


def _require_derived(frame,name,values):
    values=np.asarray(values)
    if name in frame:
        c.require(np.array_equal(frame[name].to_numpy(),values),'existing metadata agrees: '+name)
    frame[name]=values


def score(frame,cfg):
    """CUDA64 probabilities from caller-supplied sealed logits and labels only."""
    registry=_scopes(cfg);out=frame.copy()
    c.require(len(out)==34560 and set(out.arm)==set(ARMS) and set(out.scope_id)==set(registry)
              and not out.duplicated(['scope_id','arm','visit_id']).any(),
              'all four arms x360 roles x24 held-out visits')
    c.require(set(['visit_id','label_id','content_id','protocol','is_U',*LOGITS])<=set(out),
              'explicit sealed truth, identities, and logits')
    truth=out.label_id.map(dict(zip(LABELS,range(6))))
    c.require(truth.notna().all(),'canonical business labels')
    _require_derived(out,'true_class',truth.to_numpy(np.int64))
    for name,key in (('query_deployment','query_deployment'),('excluded_deployment','excluded_deployment'),
                     ('role_target','excluded_deployment'),('group','group'),
                     ('is_historical_direction','is_historical_direction')):
        _require_derived(out,name,out.scope_id.map({sid:s[key] for sid,s in registry.items()}))
    _require_derived(out,'policy_group',out.scope_id.map({sid:str(s['outer'])+'/'+s['excluded_deployment']
                                                       for sid,s in registry.items()}))
    for sid,part in out.groupby('scope_id',sort=False,observed=True):
        s=registry[sid];u=part[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        c.require(len(u)==24 and u.visit_id.is_unique and set(u.content_id)==set(s['validation_contents'])
                  and u.groupby('content_id',observed=True).size().eq(4).all()
                  and u.groupby('label_id',observed=True).size().eq(4).all()
                  and part.groupby('arm',observed=True).size().eq(24).all()
                  and set(part.protocol)=={s['query_deployment']}
                  and np.array_equal(part.is_U.to_numpy(bool),np.isin(part.true_class,s['missing'])),
                  'whole identical24 held-out visits across four classifiers')
        sets=[set(v.visit_id) for _,v in part.groupby('arm',observed=True)]
        c.require(all(v==sets[0] for v in sets),'matched query visit identities across arms')
    # A reused visit must have one physical identity irrespective of task/mask.
    canonical=out[out.arm.eq('S')]
    identities=canonical[['visit_id','content_id','protocol','true_class']].drop_duplicates()
    c.require(identities.visit_id.is_unique and identities.content_id.nunique()==18
              and identities.visit_id.nunique()==288
              and identities.groupby(['protocol','content_id'],observed=True).size().eq(4).all()
              and identities.groupby('protocol',observed=True).size().eq(72).all(),
              'actual query deduplication proves18 contents and288 visits, not merely role arithmetic')
    for historical in (False,True):
        p=canonical[canonical.is_historical_direction.eq(historical)]
        c.require(p.visit_id.nunique()==288 and p.content_id.nunique()==18,
                  'old and new directions use the same physical query support')
    z=out[LOGITS].to_numpy(np.float64)
    c.require(np.isfinite(z).all() and torch.cuda.is_available(),'finite logits and CUDA64 scoring')
    zz=torch.as_tensor(z,device='cuda',dtype=torch.float64)
    yy=torch.as_tensor(out.true_class.to_numpy(np.int64),device='cuda');row=torch.arange(len(out),device='cuda')
    logp=zz.log_softmax(1);p=logp.exp();other=zz.clone();other[row,yy]=float('-inf')
    c.require(bool(torch.isfinite(logp).all()) and bool(torch.isfinite(p).all()),'finite unsanitized model probabilities')
    prediction=zz.argmax(1).cpu().numpy()
    _require_derived(out,'prediction',prediction)
    out['CE']=(-logp[row,yy]).cpu().numpy()
    onehot=torch.nn.functional.one_hot(yy,6).to(zz.dtype)
    out['Brier']=((p-onehot).square().sum(1)).cpu().numpy()
    out['correct']=out.prediction.eq(out.true_class)
    out['confidence']=p.max(1).values.cpu().numpy();out['true_probability']=p[row,yy].cpu().numpy()
    out['true_margin']=(zz[row,yy]-other.max(1).values).cpu().numpy()
    out['competitor']=other.argmax(1).cpu().numpy()
    pp=p.cpu().numpy()
    for j in range(6):out[PROBS[j]]=pp[:,j]
    return out


def _f1(matrix):
    den=matrix.sum(-2)+matrix.sum(-1);diag=np.diagonal(matrix,axis1=-2,axis2=-1)
    return np.divide(2*diag,den,out=np.zeros_like(diag,dtype=float),where=den>0)


def _cell(part,missing):
    y=part.true_class.to_numpy(np.int64);pred=part.prediction.to_numpy(np.int64)
    matrix=np.bincount(y*6+pred,minlength=36).reshape(6,6);f=_f1(matrix)
    u=part.is_U.to_numpy(bool);cal=[j for j in range(6) if j not in missing]
    result=dict(F1_U=float(f[list(missing)].mean()),F1_C=float(f[cal].mean()),F1_all=float(f.mean()))
    for name,column in (('CE','CE'),('Brier','Brier'),('accuracy','correct')):
        value=part[column].to_numpy(float)
        result.update({name+'_U':float(value[u].mean()),name+'_C':float(value[~u].mean()),
                       name+'_all':float(value.mean())})
    result.update(U_events=int(u.sum()),C_events=int((~u).sum()),
        U_errors=int((u&~part.correct.to_numpy(bool)).sum()),C_errors=int((~u&~part.correct.to_numpy(bool)).sum()),
        U_to_C=int((u&np.isin(pred,cal)).sum()),C_to_U=int((~u&np.isin(pred,missing)).sum()))
    return result,matrix,f


def _estimand(cube,missing):
    f=_f1(cube.sum(2))
    return np.stack([f[:,i,list(missing[i])].mean(1) for i in range(len(missing))],axis=1).mean(1)


def bootstrap(cube,classes,missing,guard=None,*,draws=DRAWS,seed=BOOTSTRAP_SEED):
    c.require(torch.cuda.is_available(),'CUDA64 cluster statistics')
    classes=np.asarray(classes);n=len(classes);rng=np.random.default_rng(seed)
    c.require(n==18 and all(np.sum(classes==k)==3 for k in range(6)),
              'three observed global contents per business')
    mult=np.zeros((draws,n),np.int64)
    for k in range(6):
        ix=np.flatnonzero(classes==k);picks=ix[rng.integers(0,3,size=(draws,3))]
        for row in range(draws):mult[row]+=np.bincount(picks[row],minlength=n)
    c.require(np.all(mult.sum(1)==18),'whole shared business-stratified content multiplicities')
    g=torch.as_tensor(cube,device='cuda',dtype=torch.float64);flat=g.permute(2,0,1,3,4).reshape(n,-1)
    selected=torch.as_tensor([[float(j in v) for j in range(6)] for v in missing],device='cuda',dtype=torch.float64)
    samples=[]
    for first in range(0,draws,128):
        if guard:guard()
        mm=torch.as_tensor(mult[first:first+128],device='cuda',dtype=torch.float64)
        cm=(mm@flat).reshape(-1,len(ARMS),len(missing),6,6)
        den=cm.sum(-2)+cm.sum(-1);diag=cm.diagonal(dim1=-2,dim2=-1)
        f=torch.where(den>0,2*diag/den,torch.zeros_like(den))
        samples.append(((f*selected[None,None]).sum(-1)/2).mean(-1).cpu().numpy())
    samples=np.concatenate(samples);point=_estimand(cube,missing)
    chosen=np.unique(np.linspace(0,draws-1,min(64,draws),dtype=np.int64))
    cpu=np.asarray([_estimand(cube*mult[j][None,None,:,None,None],missing) for j in chosen])
    error=float(np.max(np.abs(samples[chosen]-cpu)))
    c.require(error<1e-12,'independent CPU64 fixed64-draw CUDA replay')
    return dict(samples=samples,point=point,multiplicities=mult,
        acceptance=dict(passed=True,CUDA64=True,CPU_fixed_draws=len(chosen),max_abs_error=error,
            seed=seed,draws=draws,content_stratified=True,shared_across_arms_directions_masks=True,
            unit='global content',independent_contents=18,conditional_on_frozen_models=True,
            probabilities_ensembled=False))


def _ledger(scored,candidate,reference,comparison):
    keys=['scope_id','visit_id'];cand=scored[scored.arm.eq(candidate)]
    fields=['prediction','correct','CE','Brier','confidence','true_probability','true_margin','competitor',*PROBS,*LOGITS]
    m=cand.merge(scored[scored.arm.eq(reference)][keys+fields],on=keys,
                 suffixes=('','_ref'),validate='one_to_one')
    m['candidate']=candidate;m['reference']=reference;m['comparison']=comparison
    m['repair']=~m.correct_ref&m.correct;m['new_error']=m.correct_ref&~m.correct
    m['both_wrong']=~m.correct_ref&~m.correct;m['both_correct']=m.correct_ref&m.correct
    m['changed_class']=m.prediction.ne(m.prediction_ref)
    m['error_state']=np.select([m.repair,m.new_error,m.both_wrong],['repair','new_error','both_wrong'],default='both_correct')
    for name in ('CE','Brier','confidence','true_probability','true_margin'):m['delta_'+name]=m[name]-m[name+'_ref']
    m['CE_damage']=m.delta_CE.clip(lower=0);m['CE_benefit']=(-m.delta_CE).clip(lower=0)
    missing={sid:set(p.loc[p.is_U,'true_class'].unique()) for sid,p in cand.groupby('scope_id',observed=True)}
    cu=np.asarray([int(v) in missing[sid] for sid,v in zip(m.scope_id,m.prediction)])
    ru=np.asarray([int(v) in missing[sid] for sid,v in zip(m.scope_id,m.prediction_ref)])
    m['candidate_U_to_C']=m.is_U&~cu;m['reference_U_to_C']=m.is_U&~ru
    m['candidate_C_to_U']=~m.is_U&cu;m['reference_C_to_U']=~m.is_U&ru
    dz=m[LOGITS].to_numpy()-m[[v+'_ref' for v in LOGITS]].to_numpy();row=np.arange(len(m))
    m['fixed_reference_margin_change']=dz[row,m.true_class.to_numpy(np.int64)]-dz[row,m.competitor_ref.to_numpy(np.int64)]
    return m


def _flips(part):
    return dict(events=len(part),repaired=int(part.repair.sum()),new_error=int(part.new_error.sum()),
        both_wrong=int(part.both_wrong.sum()),both_correct=int(part.both_correct.sum()),
        changed=int(part.changed_class.sum()),candidate_U_to_C=int(part.candidate_U_to_C.sum()),
        reference_U_to_C=int(part.reference_U_to_C.sum()),candidate_C_to_U=int(part.candidate_C_to_U.sum()),
        reference_C_to_U=int(part.reference_C_to_U.sum()),delta_CE=float(part.delta_CE.mean()),
        delta_Brier=float(part.delta_Brier.mean()),delta_margin=float(part.delta_true_margin.mean()),
        gross_CE_damage=float(part.CE_damage.sum()),gross_CE_benefit=float(part.CE_benefit.sum()))


def _segment(scored,masks):
    """The ring has12 cells; the additional directions have24. Never pool them."""
    records=[]
    for (arm,ex,q,mask),part in scored.groupby(['arm','excluded_deployment','query_deployment','group'],observed=True,sort=True):
        metric,_,_=_cell(part,masks[mask]);records.append(dict(arm=arm,excluded_deployment=ex,
            query_deployment=q,mask=mask,**metric))
    cells=pd.DataFrame(records)
    return cells,cells.groupby('arm',observed=True)[list(METRICS)].mean().reset_index()


def evaluate(scored,cfg,guard=None,*,draws=DRAWS):
    """Fixed four-method factorial evaluation, without model selection or I/O."""
    started=time.perf_counter();registry=_scopes(cfg)
    c.require(len(scored)==34560 and set(scored.arm)==set(ARMS),'complete four-arm scored rotation frame')
    masks={s['group']:tuple(map(int,s['missing'])) for s in registry.values()}
    for s in registry.values():c.require(masks[s['group']]==tuple(map(int,s['missing'])),'same missing classes per mask')
    rows=[];business=[];confusions=[]
    for (arm,ex,q,mask),part in scored.groupby(['arm','excluded_deployment','query_deployment','group'],observed=True,sort=True):
        if guard:guard()
        c.require(len(part)==240 and part.scope_id.nunique()==10 and
                  part.true_class.value_counts().reindex(range(6)).eq(40).all(),
                  'ten tasks full-six pooling within each of36 cells')
        metric,matrix,f=_cell(part,masks[mask]);base=dict(arm=arm,excluded_deployment=ex,query_deployment=q,mask=mask)
        rows.append(dict(base,**metric))
        for y in range(6):
            b=part[part.true_class.eq(y)]
            business.append(dict(base,class_id=y,business=LABELS[y],subset='U' if y in masks[mask] else 'C',
                F1=float(f[y]),CE=float(b.CE.mean()),Brier=float(b.Brier.mean()),margin=float(b.true_margin.mean()),
                events=len(b),correct=int(b.correct.sum())))
            for pred in range(6):confusions.append(dict(base,true_class=y,prediction=pred,count=int(matrix[y,pred])))
    cells=pd.DataFrame(rows);c.require(len(cells)==4*36,'complete36 cells per method')
    overall=cells.groupby('arm',observed=True)[list(METRICS)].mean().reset_index()
    directions=cells.groupby(['arm','excluded_deployment','query_deployment'],observed=True)[list(METRICS)].mean().reset_index()
    dep=cells.groupby(['arm','query_deployment'],observed=True)[list(METRICS)].mean().reset_index()
    exmetrics=cells.groupby(['arm','excluded_deployment'],observed=True)[list(METRICS)].mean().reset_index()
    maskmetrics=cells.groupby(['arm','mask'],observed=True)[list(METRICS)].mean().reset_index()
    overall['worst_deployment_F1_U']=overall.arm.map(dep.groupby('arm',observed=True).F1_U.min())
    overall['worst_direction_F1_U']=overall.arm.map(directions.groupby('arm',observed=True).F1_U.min())
    oldcells,oldmetrics=_segment(scored[scored.is_historical_direction],masks)
    newcells,newmetrics=_segment(scored[~scored.is_historical_direction],masks)
    c.require(len(oldcells)==48 and len(newcells)==96,'historical12 versus additional24 cells per arm')
    oldi=oldmetrics.set_index('arm');newi=newmetrics.set_index('arm');indexed=overall.set_index('arm')
    replay=float(np.max(np.abs(indexed.loc[list(ARMS),list(METRICS)].to_numpy()-
        (oldi.loc[list(ARMS),list(METRICS)].to_numpy()/3+2*newi.loc[list(ARMS),list(METRICS)].to_numpy()/3))))
    c.require(replay<1e-12,'primary36 equals fixed one-third old plus two-thirds additional cells')
    contents=sorted(scored.content_id.unique());identity=scored[['content_id','true_class']].drop_duplicates()
    c.require(len(contents)==len(identity)==18,'one business per actual observed content')
    classes=identity.set_index('content_id').loc[contents].true_class.to_numpy(np.int64)
    cellkeys=sorted(set(zip(scored.excluded_deployment,scored.query_deployment,scored.group)))
    c.require(len(cellkeys)==36,'all twelve directed excluded/pseudo choices x three masks')
    ci={v:i for i,v in enumerate(contents)};cube=np.zeros((4,36,18,6,6),np.int64)
    for (arm,ex,q,m,content),part in scored.groupby(['arm','excluded_deployment','query_deployment','group','content_id'],observed=True,sort=False):
        cube[ARMS.index(arm),cellkeys.index((ex,q,m)),ci[content]]=np.bincount(
            part.true_class.to_numpy(np.int64)*6+part.prediction.to_numpy(np.int64),minlength=36).reshape(6,6)
    boot=bootstrap(cube,classes,[masks[m] for _,_,m in cellkeys],guard,draws=draws)
    c.require(float(np.max(np.abs(indexed.loc[list(ARMS)].F1_U.to_numpy()-boot['point'])))<1e-12,
              'primary point and content-confusion cube agree')
    comparisons=[];contrastdraws=[]
    for name,candidate,reference in CONTRASTS:
        sample=boot['samples'][:,ARMS.index(candidate)]-boot['samples'][:,ARMS.index(reference)]
        interval=np.quantile(sample,[TAIL,1-TAIL],method='linear');contrastdraws.append(sample)
        comparisons.append(dict(comparison=name,candidate=candidate,reference=reference,
            delta_F1_U=float(indexed.loc[candidate,'F1_U']-indexed.loc[reference,'F1_U']),
            lower=float(interval[0]),upper=float(interval[1]),lower98_333333=float(interval[0]),
            upper98_333333=float(interval[1]),supported_positive=bool(interval[0]>0),
            individual_coverage=INDIVIDUAL_COVERAGE,family_comparisons=3,family_nominal_coverage=.95,
            lower_quantile=TAIL,upper_quantile=1-TAIL,draws=draws,content_clusters=18,
            conditional_on_fixed_models=True,
            **{'delta_'+m:float(indexed.loc[candidate,m]-indexed.loc[reference,m]) for m in METRICS if m!='F1_U'}))
    costs=[]
    for reference in ('K00P','S'):
        delta=float(indexed.loc['K11P','F1_C']-indexed.loc[reference,'F1_C'])
        costs.append(dict(candidate='K11P',reference=reference,level='overall',delta_F1_C=delta,allowed_loss=.01,passed=delta>=-.01))
        for q,part in dep.groupby('query_deployment',observed=True):
            p=part.set_index('arm');delta=float(p.loc['K11P','F1_C']-p.loc[reference,'F1_C'])
            costs.append(dict(candidate='K11P',reference=reference,level=q,delta_F1_C=delta,allowed_loss=.02,passed=delta>=-.02))
    ledgers=[];flips=[]
    for name,candidate,reference in CONTRASTS:
        ledger=_ledger(scored,candidate,reference,name);ledgers.append(ledger)
        for subset,p in (('all',ledger),('U',ledger[ledger.is_U]),('C',ledger[~ledger.is_U])):
            flips.append(dict(comparison=name,candidate=candidate,reference=reference,subset=subset,**_flips(p)))
    ledger=pd.concat(ledgers,ignore_index=True)
    def grouped_flips(keys):
        records=[];cols=['comparison','candidate','reference',*keys]
        for key,p in ledger.groupby(cols,observed=True,sort=False):records.append(dict(zip(cols,key),**_flips(p)))
        return pd.DataFrame(records)
    cm=pd.DataFrame(confusions);bt=pd.DataFrame(business)
    tables=dict(primary_metrics=overall,primary_36cell_metrics=cells,direction_metrics=directions,
        deployment_metrics=dep,excluded_deployment_metrics=exmetrics,mask_metrics=maskmetrics,
        business_metrics=bt,overall_business_metrics=bt.groupby(['arm','class_id','business','subset'],observed=True)[['F1','CE','Brier','margin']].mean().reset_index(),
        historical_12cell_metrics=oldcells,historical_metrics=oldmetrics,
        rotated_24cell_metrics=newcells,rotated_metrics=newmetrics,
        confusion_36cells=cm,confusion_overall=cm.groupby(['arm','true_class','prediction'],observed=True)['count'].sum().reset_index(),
        confusion_direction=cm.groupby(['arm','excluded_deployment','query_deployment','true_class','prediction'],observed=True)['count'].sum().reset_index(),
        primary_comparisons=pd.DataFrame(comparisons),C_cost=pd.DataFrame(costs),
        error_flip_summary=pd.DataFrame(flips),probability_margin_ledger=ledger,
        changed_predictions=ledger[ledger.changed_class].copy(),
        error_flips_direction=grouped_flips(['excluded_deployment','query_deployment','is_U']),
        error_flips_deployment=grouped_flips(['query_deployment','is_U']),
        error_flips_business=grouped_flips(['true_class','is_U']),
        error_flips_content=grouped_flips(['content_id','query_deployment','is_U']),
        error_flips_historical=grouped_flips(['is_historical_direction','is_U']))
    summary=dict(passed=True,source_only=True,source_tasks=360,historical_tasks=120,additional_tasks=240,
        logical_endpoints=1440,prediction_rows=len(scored),arms=list(ARMS),independent_contents=len(contents),
        independent_visits=int(scored.visit_id.nunique()),role_events_per_arm=8640,
        primary_cells=36,directed_excluded_query_pairs=12,
        primary_aggregation='pool full-six CM over ten roles within excluded x pseudo-target x mask; equal36cells',
        historical_aggregation='original ring120; twelve query-deployment x mask cells',
        rotated_aggregation='additional240; twenty-four excluded x pseudo-target x mask cells',
        performance=overall.to_dict('records'),historical_performance=oldmetrics.to_dict('records'),
        additional_performance=newmetrics.to_dict('records'),historical_additional_weighted_replay_error=replay,
        comparisons=comparisons,C_practice_cost=costs,all_C_practice_cost_passed=all(v['passed'] for v in costs),
        bootstrap=boot['acceptance'],actual_H_completed=False,old_results_not_replaced=True,
        no_method_or_direction_selection=True,source_intervals_separate_from_outer_family=True,
        probability_margin_ledger_rows=len(ledger),seconds=time.perf_counter()-started)
    return dict(summary=summary,tables=tables,arrays=dict(confusion_content_cube=cube,
        shared_content_multiplicities=boot['multiplicities'],bootstrap_F1_U=boot['samples'],
        point_F1_U=boot['point'],primary_comparison_draws=np.column_stack(contrastdraws)))


def engineering():
    """Artificial complete rotation, no readers, training, or real predictions."""
    names=['p0','p1','p2','p3'];contents=[[f'b{k}c{j}' for j in range(5)] for k in range(6)]
    masks={'G0':(2,4),'G1':(0,3),'G2':(1,5)};roles=[];records=[]
    for outer in range(5):
        for ex in range(4):
            for q in range(4):
                if q==ex:continue
                for mask,missing in masks.items():
                    for inner in range(2):
                        held=[contents[k][(outer+inner)%3] for k in range(6)]
                        train=[v for k,cs in enumerate(contents) for v in [x for x in cs if x!=held[k]][:3]]
                        old=q==(ex+1)%4
                        s=dict(id=f'source/artificial/f{outer}/{names[ex]}/{mask}/i{inner}/{names[q]}',
                            kind='source',level='source',outer=outer,excluded_deployment=names[ex],role_target=names[ex],
                            target=names[q],query_deployment=names[q],sources=[n for n in names if n not in (names[ex],names[q])],
                            group=mask,missing=list(missing),inner_index=inner,validation_contents=held,train_contents=train,
                            is_historical_direction=old)
                        roles.append(s)
                        for y,content in enumerate(held):
                            for rep in range(4):
                                visit=hashlib.sha256((names[q]+content+str(rep)).encode()).hexdigest()
                                for arm in ARMS:
                                    cutoff=(outer+2*y+q)%5
                                    if arm=='K11P':cutoff=min(4,cutoff+int(old))
                                    if arm=='K00P':cutoff=max(0,cutoff-int(not old))
                                    if arm=='S':cutoff=max(0,cutoff-1)
                                    prediction=y if rep<cutoff else (y+1)%6
                                    z=np.full(6,-.25);z[prediction]=1.
                                    records.append(dict(scope_id=s['id'],arm=arm,visit_id=visit,content_id=content,
                                        label_id=LABELS[y],protocol=names[q],is_U=y in missing,**dict(zip(LOGITS,z))))
    cfg=dict(source_tasks=roles,labels=list(LABELS));scored=score(pd.DataFrame(records),cfg)
    result=evaluate(scored,cfg,draws=128);summary=result['summary']
    c.require(summary['prediction_rows']==34560 and summary['independent_visits']==288
              and len(summary['comparisons'])==3 and summary['primary_cells']==36,
              'complete fixture counts and fixed three-comparison family')
    c.require(all(abs(v['lower_quantile']-1/120)<1e-15 and
                  abs(v['individual_coverage']-59/60)<1e-15 for v in summary['comparisons']),
              '98.333333 percent two-sided Bonferroni family95 intervals')
    primary=result['tables']['primary_metrics'].set_index('arm')
    old=result['tables']['historical_metrics'].set_index('arm')
    difference=float((primary.F1_U-old.F1_U).abs().max())
    c.require(difference>1e-4,'fixture distinguishes new36-cell from original ring12-cell estimand')
    return dict(passed=True,synthetic_only=True,source_tasks=360,prediction_rows=34560,primary_cells=36,
        old_ring_tasks=120,new_rotation_tasks=240,independent_contents=18,independent_visits=288,
        bootstrap_draws=128,CPU_fixed_draws=result['summary']['bootstrap']['CPU_fixed_draws'],
        bootstrap_CPU_CUDA_error=result['summary']['bootstrap']['max_abs_error'],
        old_new_estimator_difference=difference,family_comparisons=3,
        source_query_reads=0,H_reads=0,query_pre_reads=0,new_training=0)
