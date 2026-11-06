"""Pure frozen-score competition tables: no readers, features, models or fitting."""
from __future__ import annotations
import json
import numpy as np
import pandas as pd
import common as c

KERNELS=('K00P','K11P','K11Pperm')
ARMS=tuple(k+'_'+a for k in KERNELS for a in ('A0','A1'))+('S',)
LOGITS=tuple('logit_'+str(j) for j in range(6))
COMPARISONS=(('C2','K11P_A1','K11P_A0'),('D-K00-loss','K00P_A1','K00P_A0'),
    ('D-permutation-loss','K11Pperm_A1','K11Pperm_A0'),
    ('KSI1-K11-K00','K11P_A0','K00P_A0'),('C1','K11P_A1','K00P_A0'))
NEAR_TIE=1e-12

def registry(cfg_or_roles):
    if isinstance(cfg_or_roles,dict):
        values=cfg_or_roles.get('source_tasks',cfg_or_roles.get('roles'))
        if values is None:values=list(cfg_or_roles['scope_registry'].values())
    else:values=cfg_or_roles
    result={r.get('id',r.get('role_id')):r for r in values}
    c.require(len(result)==len(values) and None not in result,'explicit unique source role metadata')
    return result

def _missing(role):
    values=tuple(map(int,role['missing']));c.require(len(values)==2 and len(set(values))==2,'two missing businesses')
    return values

def _mask(role):return str(role.get('group',role.get('mask')))

def _dep(role):
    value=role.get('query_deployment',role.get('target'));c.require(isinstance(value,str),'explicit true query deployment')
    return value

def _softmax(z):
    shifted=z-z.max(1,keepdims=True);p=np.exp(shifted);return p/p.sum(1,keepdims=True)

def _unique_json(series):return json.dumps(sorted(set(map(str,series))),ensure_ascii=False)

def _scored(frame,roles,synthetic):
    f=frame.copy();required={'scope_id','arm','visit_id','content_id','true_class','is_U',*LOGITS}
    c.require(required<=set(f),'sealed six-class score identity and logits required')
    c.require(set(f.scope_id)==set(roles) and set(f.arm)==set(ARMS),'complete explicit source role/seven-arm score set')
    c.require(not f.duplicated(['scope_id','arm','visit_id']).any() and len(f)==len(roles)*7*24,'seven times24 unique role visits')
    if not synthetic:c.require(len(roles)==120,'production query diagnostics only full source120')
    for sid,part in f.groupby('scope_id',sort=False):
        c.guard();role=roles[sid];missing=_missing(role);canonical=None
        for arm,rows in part.groupby('arm',sort=False):
            c.require(len(rows)==24 and rows.visit_id.nunique()==24 and rows.content_id.nunique()==6 and
                rows.groupby('true_class').size().reindex(range(6),fill_value=0).eq(4).all(),
                '24 whole held visits, four per business')
            c.require(np.array_equal(rows.is_U.to_numpy(bool),np.isin(rows.true_class,missing)),'same role C/U mask')
            identity=rows.set_index('visit_id')[['content_id','true_class','is_U']].sort_index()
            if canonical is None:canonical=identity
            else:c.require(identity.equals(canonical),'same visit identity and truth across all arms')
        if 'validation_contents' in role:c.require(set(part.content_id)==set(role['validation_contents']),'held content registration')
        if 'train_contents' in role:c.require(not set(part.content_id)&set(role['train_contents']),'no held content in training')
        if 'protocol' in part:c.require(set(part.protocol)=={_dep(role)},'query protocol is actual pseudo target')
        f.loc[f.scope_id.eq(sid),'query_deployment']=_dep(role)
        f.loc[f.scope_id.eq(sid),'role_target']=role.get('role_target',role.get('excluded_deployment',''))
        f.loc[f.scope_id.eq(sid),'mask']=_mask(role)
    z=f[list(LOGITS)].to_numpy(np.float64);y=f.true_class.to_numpy(np.int64)
    c.require(np.isfinite(z).all() and np.isin(y,np.arange(6)).all(),'finite logits and six-class truth')
    p=_softmax(z);pred=z.argmax(1);idx=np.arange(len(y));other=z.copy();other[idx,y]=-np.inf
    q=_softmax(other);competitor=other.argmax(1);margin=z[idx,y]-other.max(1)
    shifted=z-z.max(1,keepdims=True);ce=np.log(np.exp(shifted).sum(1))-shifted[idx,y]
    for key,value in [('prediction',pred),('CE',ce),('true_margin',margin)]:
        if key in f:
            actual=f[key].to_numpy();ok=np.array_equal(actual,value) if key=='prediction' else np.max(np.abs(actual-value))<1e-10
            c.require(ok,'frozen original score replay '+key)
    for j in range(6):
        name='prob_'+str(j)
        if name in f:c.require(np.max(np.abs(f[name].to_numpy(float)-p[:,j]))<1e-10,'frozen probability replay')
        f['p_'+str(j)]=p[:,j];f['q_'+str(j)]=q[:,j]
    f['prediction']=pred;f['correct']=pred==y;f['competitor']=competitor;f['margin']=margin;f['CE']=ce
    f['Brier']=((p-np.eye(6)[y])**2).sum(1)
    sorted_other=np.sort(other,axis=1);f['competitor_exact_tie']=sorted_other[:,-1]==sorted_other[:,-2]
    f['competitor_near_tie']=(sorted_other[:,-1]-sorted_other[:,-2])<=NEAR_TIE
    return f

def _aggregate(part,fields=None):
    out=dict(fields or {});n=len(part)
    out.update(events=n,distinct_visits=int(part.visit_id.nunique()),distinct_contents=int(part.content_id.nunique()),
        roles=int(part.role_id.nunique()),repaired=int(part.repair.sum()),new_error=int(part.new_error.sum()),
        both_wrong=int(part.both_wrong.sum()),both_correct=int(part.both_correct.sum()),
        wrong_to_wrong_changed=int(part.wrong_to_wrong_changed.sum()),
        delta_CE=None if n==0 else float(part.delta_CE.mean()),delta_Brier=None if n==0 else float(part.delta_Brier.mean()),
        delta_margin=None if n==0 else float(part.actual_margin_change.mean()),
        gross_CE_benefit=float((-part.delta_CE).clip(lower=0).sum()),gross_CE_damage=float(part.delta_CE.clip(lower=0).sum()))
    return out

def derive(scored,cfg_or_roles,*,synthetic=False):
    """Use explicit frozen score rows; never pair training parents with query."""
    roles=registry(cfg_or_roles);f=_scored(scored,roles,synthetic);baseline=[];endpoints=[];pairwise=[];pair_errors=[]
    for sid,role in roles.items():
        c.guard();missing=_missing(role)
        for kernel in KERNELS:
            base=f[(f.scope_id==sid)&(f.arm==kernel+'_A0')]
            for y in range(6):
                group=base[base.true_class==y];wrong=group[~group.correct];den=len(wrong)
                for k in range(6):
                    if k==y:continue
                    baseline.append(dict(role_id=sid,kernel=kernel,receiver=kernel,diagnostic_type='self',
                        role_target=role.get('role_target',role.get('excluded_deployment','')),query_deployment=_dep(role),
                        mask=_mask(role),true_class=y,competitor_class=k,is_U=y in missing,
                        Q_soft=float(group['q_'+str(k)].mean()),Q_probability=float(group['p_'+str(k)].mean()),
                        query_pair_margin=float((group['logit_'+str(y)]-group['logit_'+str(k)]).mean()),
                        hard_competitor_count=int(group.competitor.eq(k).sum()),query_rows=len(group),
                        baseline_error_count=den,error_count=int(wrong.prediction.eq(k).sum()),error_rate=den/len(group),
                        Q_err=None if den==0 else float(wrong.prediction.eq(k).sum()/den),
                        query_content_keys=_unique_json(group.content_id),query_visit_keys=_unique_json(group.visit_id),
                        query_distinct_contents=group.content_id.nunique(),query_distinct_visits=group.visit_id.nunique(),
                        exact_ties=int(group.competitor_exact_tie.sum()),near_ties=int(group.competitor_near_tie.sum())))
        for comparison,candidate,reference in COMPARISONS:
            left=f[(f.scope_id==sid)&(f.arm==reference)].set_index('visit_id').sort_index()
            right=f[(f.scope_id==sid)&(f.arm==candidate)].set_index('visit_id').sort_index()
            c.require(left.index.equals(right.index),'same physical query endpoints per role')
            for visit in left.index:
                a=left.loc[visit];b=right.loc[visit];y=int(a.true_class);oldk=int(a.competitor)
                ac,bc=bool(a.correct),bool(b.correct)
                state='repair' if not ac and bc else 'new_error' if ac and not bc else 'both_correct' if ac else \
                    'both_wrong_changed' if int(a.prediction)!=int(b.prediction) else 'both_wrong_same'
                row=dict(role_id=sid,comparison=comparison,candidate=candidate,reference=reference,visit_id=str(visit),
                    content_id=str(a.content_id),true_class=y,is_U=y in missing,query_deployment=_dep(role),
                    role_target=role.get('role_target',role.get('excluded_deployment','')),mask=_mask(role),
                    reference_pred=int(a.prediction),alternative_pred=int(b.prediction),reference_competitor=oldk,
                    alternative_competitor=int(b.competitor),error_state=state,repair=not ac and bc,new_error=ac and not bc,
                    both_wrong=not ac and not bc,both_correct=ac and bc,
                    wrong_to_wrong_changed=not ac and not bc and int(a.prediction)!=int(b.prediction),
                    competitor_changed=oldk!=int(b.competitor),reference_margin=float(a.margin),alternative_margin=float(b.margin),
                    actual_margin_change=float(b.margin-a.margin),fixed_margin_change=float(
                        b['logit_'+str(y)]-b['logit_'+str(oldk)]-a.margin),
                    delta_CE=float(b.CE-a.CE),delta_Brier=float(b.Brier-a.Brier),
                    reference_pred_is_U=int(a.prediction) in missing,alternative_pred_is_U=int(b.prediction) in missing)
                endpoints.append(row)
                for k in range(6):
                    if k==y:continue
                    pairwise.append({**row,'competitor_class':k,
                        'reference_pair_margin':float(a['logit_'+str(y)]-a['logit_'+str(k)]),
                        'alternative_pair_margin':float(b['logit_'+str(y)]-b['logit_'+str(k)]),
                        'pair_margin_change':float(b['logit_'+str(y)]-b['logit_'+str(k)]-
                            a['logit_'+str(y)]+a['logit_'+str(k)])})
    endpoint=pd.DataFrame(endpoints);pairmargin=pd.DataFrame(pairwise);baseline_frame=pd.DataFrame(baseline)
    for (sid,comparison),group in endpoint.groupby(['role_id','comparison'],sort=False):
        for y in range(6):
            part=group[group.true_class==y]
            for k in range(6):
                if k==y:continue
                old=part.reference_pred.eq(k);new=part.alternative_pred.eq(k)
                pair_errors.append(dict(role_id=sid,comparison=comparison,candidate=part.candidate.iloc[0],reference=part.reference.iloc[0],
                    query_deployment=part.query_deployment.iloc[0],mask=part['mask'].iloc[0],true_class=y,competitor_class=k,
                    is_U=bool(part.is_U.iloc[0]),query_rows=len(part),reference_error_count=int(old.sum()),
                    alternative_error_count=int(new.sum()),repaired_from_k=int((old&part.repair).sum()),
                    new_error_to_k=int((new&part.new_error).sum()),still_wrong_same_k=int((old&new).sum()),
                    still_wrong_left_k=int((old&part.both_wrong&~new).sum()),still_wrong_enter_k=int((new&part.both_wrong&~old).sum())))
    margin_summary=[]
    for key,part in pairmargin.groupby(['role_id','comparison','true_class','competitor_class'],sort=False):
        margin_summary.append(dict(zip(['role_id','comparison','true_class','competitor_class'],key),
            query_deployment=part.query_deployment.iloc[0],mask=part['mask'].iloc[0],is_U=bool(part.is_U.iloc[0]),
            events=len(part),pair_margin_change=float(part.pair_margin_change.mean()),
            actual_margin_change=float(part.actual_margin_change.mean()),fixed_margin_change=float(part.fixed_margin_change.mean())))
    summary_rows=[];by_content=[];by_business=[];by_deployment=[];sensitivity=[];concentration=[]
    for comparison,part in endpoint.groupby('comparison',sort=False):
        for subset,take in [('all',part),('U',part[part.is_U]),('C',part[~part.is_U])]:
            summary_rows.append(_aggregate(take,dict(comparison=comparison,subset=subset,
                candidate=part.candidate.iloc[0],reference=part.reference.iloc[0])))
            for content in sorted(part.content_id.unique()):
                sensitivity.append(_aggregate(take[take.content_id!=content],dict(comparison=comparison,subset=subset,
                    removed_content=content,descriptive_only=True,no_retraining=True)))
            for y in range(6):
                gy=take[take.true_class==y]
                for k in range(6):
                    if k==y:continue
                    for kind,selected in [('repair',gy[gy.repair&gy.reference_pred.eq(k)]),
                        ('new_error',gy[gy.new_error&gy.alternative_pred.eq(k)]),
                        ('reference_wrong',gy[gy.reference_pred.eq(k)])]:
                        counts=selected.groupby('content_id').size().sort_values(ascending=False);n=len(selected)
                        concentration.append(dict(comparison=comparison,subset=subset,true_class=y,competitor_class=k,
                            kind=kind,events=n,distinct_visits=selected.visit_id.nunique(),distinct_contents=selected.content_id.nunique(),
                            roles=selected.role_id.nunique(),top1_events=0 if n==0 else int(counts.iloc[0]),
                            top3_events=int(counts.iloc[:3].sum()),top1_share=None if n==0 else float(counts.iloc[0]/n),
                            top3_share=None if n==0 else float(counts.iloc[:3].sum()/n)))
        for fields,target in [(['content_id','query_deployment','is_U'],by_content),
            (['true_class','is_U'],by_business),(['query_deployment','is_U'],by_deployment)]:
            for key,group in part.groupby(fields,sort=False,dropna=False):
                if not isinstance(key,tuple):key=(key,)
                target.append(_aggregate(group,dict(comparison=comparison,**dict(zip(fields,key)))))
    summary=dict(passed=True,roles=len(roles),scored_rows=len(f),baseline_pair_rows=len(baseline_frame),
        endpoint_rows=len(endpoint),pairwise_margin_rows=len(pairmargin),class_pair_error_rows=len(pair_errors),
        distinct_visits=f.visit_id.nunique(),distinct_contents=f.content_id.nunique(),new_inference=0,new_training=0,
        no_training_query_parent_pairing=True,no_new_F1_or_bootstrap=True,synthetic_only=synthetic)
    return dict(summary=summary,baseline_pairs=baseline_frame,endpoint_rows=endpoint,pairwise_margin_rows=pairmargin,
        pairwise_margin_summary=pd.DataFrame(margin_summary),class_pair_errors=pd.DataFrame(pair_errors),
        endpoint_summary=pd.DataFrame(summary_rows),by_content=pd.DataFrame(by_content),by_business=pd.DataFrame(by_business),
        by_deployment=pd.DataFrame(by_deployment),content_concentration=pd.DataFrame(concentration),
        content_sensitivity=pd.DataFrame(sensitivity))

def engineering():
    roles=[];rows=[]
    for r in range(2):
        role=dict(id='source/artificial/'+str(r),query_deployment='artificial',group='G'+str(r),
            missing=[0,1] if r==0 else [2,3],validation_contents=['c'+str(y) for y in range(6)],train_contents=['training'])
        roles.append(role)
        for arm in ARMS:
            for y in range(6):
                for rep in range(4):
                    z=np.full(6,-1.);z[y]=1.
                    if rep==0:z[:]=0.
                    elif rep in (1,3):z[(y+1)%6]=2.
                    if arm.endswith('_A1'):
                        if rep==1:z[y]=3.
                        elif rep==2:z[(y+1)%6]=2.
                        elif rep==3:z[(y+2)%6]=3.
                    rows.append(dict(scope_id=role['id'],arm=arm,visit_id='shared-'+str(y)+'-'+str(rep),
                        content_id='c'+str(y),true_class=y,is_U=y in role['missing'],protocol='artificial',
                        **dict(zip(LOGITS,z))))
    result=derive(pd.DataFrame(rows),roles,synthetic=True);t=result['endpoint_rows'];b=result['baseline_pairs']
    c.require(len(t)==2*24*5 and len(result['pairwise_margin_rows'])==len(t)*5,'complete five endpoint comparisons/five rivals')
    c.require(t.repair.any() and t.new_error.any() and t.wrong_to_wrong_changed.any(),'repair damage changed-wrong retained')
    c.require(b.groupby(['role_id','kernel','true_class']).Q_soft.sum().sub(1).abs().max()<1e-12,'conditional competitor sums1')
    c.require(result['summary']['distinct_visits']==24 and result['summary']['roles']==2,'same visit across roles not merged')
    tie=t[(t.visit_id=='shared-0-0')];c.require((tie.reference_pred==0).all(),'first-index tie preserved')
    # A separate all-correct input proves zero-error Q_err is NA, never a fake zero distribution.
    clean=pd.DataFrame(rows)
    for y in range(6):
        mask=clean.true_class.eq(y)
        for j in range(6):clean.loc[mask,'logit_'+str(j)]=2. if j==y else 0.
    noerr=derive(clean,roles,synthetic=True)['baseline_pairs']
    c.require(noerr.Q_err.isna().all(),'no baseline errors gives NA conditional error distribution')
    return dict(passed=True,synthetic_only=True,no_real_query=True,new_inference=0,new_training=0,
        role_visit_join=True,zero_error_NA=True,argmax_ties=True,all30pairs=True,content_sensitivity_descriptive=True)
