"""Pure GDA1 source-development selection and full-six-class diagnostics.

The caller supplies an authenticated scored table only after its prediction
barrier. This module has no file, tensor, training, or H reader.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import common as c

FAMILIES=('CE','GP','GG','XI','GS')
PSIS=(-1,0,1)
TIES=(0,-1,1)
STATES=('CC','RC','NE','WW')
METRICS=('CE','CE_U','CE_C','Brier','Brier_U','Brier_C','F1_U','F1_C','F1_all','accuracy')
COMPARATORS=('uniform','CE','GG','GS','XI','S4')

def require(ok,message):
    if not bool(ok):raise RuntimeError('GDA1 source analysis: '+str(message))

def arm(family,psi):return 'S4' if family=='S4' else family+'-psi'+str(int(psi))

def confusion(y,p):
    return np.bincount(np.asarray(y,int)*6+np.asarray(p,int),minlength=36).reshape(6,6)

def f1(cm):
    value=np.asarray(cm,float);require(value.shape==(6,6),'full six-class confusion')
    denominator=value.sum(0)+value.sum(1)
    return np.divide(2*np.diag(value),denominator,out=np.zeros(6),where=denominator>0)

def _measure(frame,missing):
    require(len(frame)==48 and frame.scope_id.nunique()==2 and set(frame.inner_index)=={0,1},'two inner24-visit scopes pooled first')
    y=frame.true_class.to_numpy(int);p=frame.prediction.to_numpy(int);u=np.isin(y,missing)
    require(frame.true_class.value_counts().reindex(range(6),fill_value=0).eq(8).all(),'balanced six-class mask query')
    require(np.array_equal(u,frame.is_U.to_numpy(bool)),'original U membership')
    cm=confusion(y,p);ff=f1(cm);cc=[k for k in range(6) if k not in missing]
    result=dict(rows=48,correct=int((y==p).sum()),correct_U=int(((y==p)&u).sum()),correct_C=int(((y==p)&~u).sum()),
        F1_U=float(ff[list(missing)].mean()),F1_C=float(ff[cc].mean()),F1_all=float(ff.mean()),accuracy=float((y==p).mean()),
        C_to_U=int((~u&np.isin(p,missing)).sum()),U_to_C=int((u&~np.isin(p,missing)).sum()),
        U_internal_wrong=int((u&np.isin(p,missing)&(p!=y)).sum()))
    for name in ('CE','Brier'):
        values=frame[name].to_numpy(float)
        result[name]=float(values.mean());result[name+'_U']=float(values[u].mean());result[name+'_C']=float(values[~u].mean())
        require(abs(result[name]-(result[name+'_U']/3+2*result[name+'_C']/3))<=1e-12,'U/C complete-risk identity')
    return result,cm

def _validate(cfg,frame):
    scopes={s['id']:s for s in cfg['source_tasks']}
    require(len(scopes)==120 and all(s['level']=='source' for s in scopes.values()),'exact source120 registry')
    require(len(cfg['labels'])==6 and len(cfg['policy_groups'])==20,'fixed six labels/twenty groups')
    arms={arm(f,p) for f in FAMILIES for p in PSIS}|{'S4'}
    needed={'scope_id','arm','family','psi','visit_id','true_class','is_U','prediction','CE','Brier','content_id','label_id','query_deployment','group','inner_index','outer','excluded_deployment'}
    require(needed<=set(frame) and len(frame)==46080 and not frame[list(needed)].isna().any().any(),'complete46080 scored logical rows')
    require(set(frame.scope_id)==set(scopes) and set(frame.arm)==arms and not frame.duplicated(['scope_id','arm','visit_id']).any(),'unique exact candidate registry')
    require(np.isfinite(frame[['CE','Brier']].to_numpy(float)).all(),'finite proper losses')
    require(frame.true_class.between(0,5).all() and frame.prediction.between(0,5).all(),'six-class truth/prediction')
    require(np.array_equal(np.asarray(cfg['labels'],object)[frame.true_class.to_numpy(int)],frame.label_id.to_numpy()),'fixed label order')
    require(all(name==arm(fam,psi) for name,fam,psi in zip(frame.arm,frame.family,frame.psi)),'family/psi arm identity')
    zero_error=0.
    for sid,part in frame.groupby('scope_id',sort=False):
        c.guard();s=scopes[sid]
        require(len(part)==384 and part.arm.nunique()==16,'16logical endpoints per scope')
        require(set(part.content_id)==set(s['validation_contents']) and set(part.content_id).isdisjoint(s['train_contents']),'held source contents only')
        for key in ('outer','inner_index','excluded_deployment','query_deployment','group'):
            require(part[key].eq(s[key]).all(),'registered '+key)
        require(np.array_equal(part.is_U.to_numpy(bool),np.isin(part.true_class,s['missing'])),'scope mask identity')
        identities=None;baseline=None
        identity_cols=['visit_id','true_class','content_id','label_id','is_U']
        zero_cols=['prediction','CE','Brier']+[x for x in frame if x.startswith(('score','logp')) and x[-1:].isdigit()]
        for name,p in part.groupby('arm',sort=False):
            require(len(p)==24 and p.visit_id.nunique()==24 and p.true_class.value_counts().reindex(range(6),fill_value=0).eq(4).all(),'24different balanced visits per endpoint')
            ident=p[identity_cols].set_index('visit_id').sort_index()
            if identities is None:identities=ident
            else:require(ident.equals(identities),'same query identity/truth across candidates')
            if name.endswith('-psi0'):
                current=p.set_index('visit_id').sort_index()[zero_cols]
                if baseline is None:baseline=current
                else:
                    require(current.equals(baseline),'zero directions are exact uniform prediction aliases')
    require(frame.content_id.nunique()==18 and frame.visit_id.nunique()==288,'global18contents288visits, not logical rows as independence')
    return scopes

def analyze(cfg,frame):
    """Return JSON summaries and tables, with no IO or new policy fitting."""
    scopes=_validate(cfg,frame);data=frame.copy()
    data['policy_group']=[str(scopes[s]['outer'])+'/'+scopes[s]['excluded_deployment'] for s in data.scope_id]
    groups=cfg['policy_groups'];mask_rows=[];group_rows=[];cm_rows=[]
    for key,ids in groups.items():
        c.guard();require(len(ids)==6 and set(ids)<=set(scopes),'six source scopes per policy group')
        definitions=[scopes[i] for i in ids]
        require({(s['group'],s['inner_index']) for s in definitions}=={(g,i) for g in ('G0','G1','G2') for i in (0,1)},'three masks and two inner tasks')
        part=data[data.scope_id.isin(ids)]
        require(part.query_deployment.nunique()==1,'one actual pseudo-query deployment per policy group')
        for family,psi in [(f,p) for f in FAMILIES for p in PSIS]+[('S4',0)]:
            masks=[]
            for mask in ('G0','G1','G2'):
                take=part[part.arm.eq(arm(family,psi))&part.group.eq(mask)]
                missing=scopes[take.scope_id.iloc[0]]['missing']
                value,cm=_measure(take,missing)
                ident=dict(policy_group=key,family=family,psi=int(psi),arm=arm(family,psi),mask=mask,outer=definitions[0]['outer'],excluded_deployment=definitions[0]['excluded_deployment'],query_deployment=take.query_deployment.iloc[0])
                mask_rows.append(dict(ident,**value));masks.append(value)
                for y in range(6):
                    for p in range(6):cm_rows.append(dict(ident,true_class=y,prediction=p,count=int(cm[y,p])))
            result=dict(policy_group=key,family=family,psi=int(psi),arm=arm(family,psi),outer=definitions[0]['outer'],excluded_deployment=definitions[0]['excluded_deployment'],query_deployment=part.query_deployment.iloc[0],rows=144)
            for metric in METRICS:result[metric]=float(np.mean([r[metric] for r in masks]))
            for count in ('correct','correct_U','correct_C','C_to_U','U_to_C','U_internal_wrong'):result[count]=sum(r[count] for r in masks)
            group_rows.append(result)
    mask_table=pd.DataFrame(mask_rows);group_table=pd.DataFrame(group_rows)
    require(len(mask_table)==960 and len(group_table)==320,'complete mask/group candidate metrics')
    choices={};audits=[]
    for key in groups:
        choices[key]={}
        for family in ('CE','GP','GG','XI'):
            part=group_table[group_table.policy_group.eq(key)&group_table.family.eq(family)]
            costs={int(r.psi):float(r.CE) for r in part.itertuples()};require(set(costs)==set(PSIS),'three complete fixed choices')
            lowest=min(costs.values());chosen=next(p for p in TIES if costs[p]-lowest<=1e-12)
            choices[key][family]=chosen
            audits.append(dict(policy_group=key,family=family,selected_psi=chosen,candidate_scores={str(p):v for p,v in costs.items()},tie_tolerance=1e-12,tie_preference=list(TIES),source_task_ids=groups[key],independent_success_evidence=False,H_used=False))
            require(costs[chosen]<=costs[0]+1e-12,'CE-selected developer risk cannot exceed included uniform')
        choices[key]['GS']=choices[key]['GP']
        audits.append(dict(policy_group=key,family='GS',selected_psi=choices[key]['GP'],inherited_from='GP',independently_selected=False,source_task_ids=groups[key],H_used=False))
    selection=dict(passed=True,choices=choices,audits=audits,groups=20,independent_direction_selections=80,GP_following_GS_directions=20,selection_fits=0,metric='pool_two_inner_then_equal_three_masks_full_six_CE',source_development_only=True,H_reads=0,zero_choice_retained=True)
    selected_group=[];selected_visits=[]
    for key,ids in groups.items():
        for method in (*FAMILIES,'uniform','S4'):
            family='GP' if method=='uniform' else method
            psi=0 if method in ('uniform','S4') else choices[key][method]
            g=group_table[group_table.policy_group.eq(key)&group_table.family.eq(family)&group_table.psi.eq(psi)]
            require(len(g)==1,'one selected group row')
            selected_group.append(dict(g.iloc[0],method=method,selected_psi=int(psi)))
            take=data[data.scope_id.isin(ids)&data.arm.eq(arm(family,psi))].copy();require(len(take)==144,'complete selected group queries')
            take['method']=method;take['selected_psi']=int(psi);selected_visits.append(take)
    selected_group=pd.DataFrame(selected_group);visits=pd.concat(selected_visits,ignore_index=True)
    summary_rows=[];deployment_rows=[]
    for method,part in selected_group.groupby('method',sort=False):
        require(len(part)==20,'twenty equal selected policy groups')
        r=dict(method=method,policy_groups=20,role_query_events=2880)
        for metric in METRICS:r[metric]=float(part[metric].mean())
        for count in ('correct','correct_U','correct_C','C_to_U','U_to_C','U_internal_wrong'):r[count]=int(part[count].sum())
        r.update(selected_minus_one=int(part.selected_psi.eq(-1).sum()),selected_zero=int(part.selected_psi.eq(0).sum()),selected_plus_one=int(part.selected_psi.eq(1).sum()))
        for dep,d in part.groupby('query_deployment',sort=True):
            require(len(d)==5,'five outer metadata groups per query deployment')
            dr=dict(method=method,query_deployment=dep,policy_groups=5)
            for metric in METRICS:dr[metric]=float(d[metric].mean())
            deployment_rows.append(dr)
        r['worst_query_deployment_F1_U']=min(d['F1_U'] for d in deployment_rows if d['method']==method)
        summary_rows.append(r)
    summary_table=pd.DataFrame(summary_rows);deployment_table=pd.DataFrame(deployment_rows)
    fixed=[]
    for (family,psi),part in group_table.groupby(['family','psi'],sort=True):
        row=dict(family=family,psi=int(psi),policy_groups=len(part))
        for metric in METRICS:row[metric]=float(part[metric].mean())
        fixed.append(row)
    pair_parts=[];comparison_rows=[];state_rows=[];cu_rows=[];transition_rows=[]
    keep=['scope_id','visit_id','true_class','content_id','label_id','query_deployment','is_U','policy_group','group','outer','inner_index']
    nums=['prediction','CE','Brier']+[k for k in ('confidence','true_probability','true_margin','top_two_margin') if k in data]
    for comparator in COMPARATORS:
        base=visits[visits.method.eq(comparator)];candidate=visits[visits.method.eq('GP')]
        paired=candidate[keep+nums].merge(base[keep+nums],on=['scope_id','visit_id'],suffixes=('_after','_before'),validate='one_to_one')
        require(len(paired)==2880,'complete GP comparison role visits')
        for k in keep[2:]:require(paired[k+'_after'].equals(paired[k+'_before']),'comparison identity '+k);paired[k]=paired[k+'_after']
        y=paired.true_class.to_numpy(int);p0=paired.prediction_before.to_numpy(int);p1=paired.prediction_after.to_numpy(int)
        old=p0==y;new=p1==y;state=np.select([old&new,~old&new,old&~new],['CC','RC','NE'],default='WW')
        paired['comparison']='GP-'+comparator;paired['decision_state']=state;paired['prediction_changed']=p0!=p1
        pu0=np.array([p in scopes[s]['missing'] for s,p in zip(paired.scope_id,p0)]);pu1=np.array([p in scopes[s]['missing'] for s,p in zip(paired.scope_id,p1)])
        paired['predicted_U_before']=pu0;paired['predicted_U_after']=pu1
        for name in ('CE','Brier'):paired['delta_'+name]=paired[name+'_after']-paired[name+'_before']
        repaired=int((state=='RC').sum());new_error=int((state=='NE').sum())
        require(int(new.sum()-old.sum())==repaired-new_error,'accuracy repair-new count identity')
        gp=selected_group[selected_group.method.eq('GP')].set_index('policy_group');ref=selected_group[selected_group.method.eq(comparator)].set_index('policy_group')
        row=dict(comparison='GP-'+comparator,reference=comparator,role_query_events=2880,repair_count=repaired,new_error_count=new_error,WW_changed=int(((state=='WW')&(p0!=p1)).sum()),prediction_changed=int((p0!=p1).sum()),correct_before=int(old.sum()),correct_after=int(new.sum()),development_only=True,confirmatory_interval_computed=False)
        for metric in METRICS:row['delta_'+metric]=float((gp[metric]-ref[metric]).mean())
        delta=(gp.F1_U-ref.F1_U).to_numpy(float);row.update(F1_U_positive_groups=int((delta>1e-12).sum()),F1_U_negative_groups=int((delta<-1e-12).sum()),F1_U_equal_groups=int((np.abs(delta)<=1e-12).sum()))
        comparison_rows.append(row);pair_parts.append(paired)
        for subset,mask in [('all',np.ones(2880,bool)),('U',paired.is_U.to_numpy(bool)),('C',~paired.is_U.to_numpy(bool))]:
            for loss in ('CE','Brier'):
                dd=paired['delta_'+loss].to_numpy(float);subtotal=0.
                for status in STATES:
                    take=mask&(state==status);v=dd[take];value=float(v.sum()/2880);subtotal+=value
                    state_rows.append(dict(comparison=row['comparison'],subset=subset,loss=loss,decision_state=status,count=int(take.sum()),original_mass=float(take.sum()/2880),conditional_loss_change=float(v.mean()) if len(v) else None,weighted_contribution=value,gross_gain=float(np.maximum(-v,0).sum()/2880),gross_harm=float(np.maximum(v,0).sum()/2880),absolute_change=float(np.abs(v).sum()/2880)))
                require(abs(subtotal-float(dd[mask].sum()/2880))<1e-12,'four-state weighted risk addback')
        for truth_u in (False,True):
            for a in (False,True):
                for b in (False,True):
                    for status in STATES:
                        take=(paired.is_U.to_numpy(bool)==truth_u)&(pu0==a)&(pu1==b)&(state==status)
                        cu_rows.append(dict(comparison=row['comparison'],truth_U=truth_u,predicted_U_before=a,predicted_U_after=b,decision_state=status,count=int(take.sum())))
        for yy in range(6):
            for aa in range(6):
                for bb in range(6):
                    take=(y==yy)&(p0==aa)&(p1==bb)
                    status='CC' if yy==aa==bb else 'RC' if yy!=aa and yy==bb else 'NE' if yy==aa and yy!=bb else 'WW'
                    transition_rows.append(dict(comparison=row['comparison'],true_class=yy,prediction_before=aa,prediction_after=bb,decision_state=status,count=int(take.sum())))
    cost_rows=[]
    for method in FAMILIES:
        for reference in ('uniform','S4'):
            m=summary_table.set_index('method');delta=float(m.loc[method,'F1_C']-m.loc[reference,'F1_C'])
            cost_rows.append(dict(method=method,reference=reference,aggregation='overall',query_deployment=None,delta_F1_C=delta,lower_allowed=-.01,passed=delta>=-.01))
            for dep in deployment_table.query_deployment.unique():
                d=deployment_table[deployment_table.query_deployment.eq(dep)].set_index('method');delta=float(d.loc[method,'F1_C']-d.loc[reference,'F1_C'])
                cost_rows.append(dict(method=method,reference=reference,aggregation='query_deployment',query_deployment=dep,delta_F1_C=delta,lower_allowed=-.02,passed=delta>=-.02))
    business_rows=[];selected_cm=[]
    for method,part in visits.groupby('method',sort=False):
        cm=confusion(part.true_class,part.prediction);ff=f1(cm)
        for y in range(6):
            business_rows.append(dict(method=method,true_class=y,label=cfg['labels'][y],role_query_events=int(cm[y].sum()),correct=int(cm[y,y]),recall=float(cm[y,y]/cm[y].sum()),pooled_role_event_class_F1=float(ff[y])))
            for p in range(6):selected_cm.append(dict(method=method,true_class=y,prediction=p,count=int(cm[y,p])))
    state_table=pd.DataFrame(state_rows)
    for _,idx in state_table.groupby(['comparison','subset','loss'],sort=False).groups.items():
        for field in ('gross_gain','gross_harm','absolute_change'):
            den=float(state_table.loc[idx,field].sum());state_table.loc[idx,field+'_share']=state_table.loc[idx,field]/den if den>0 else np.nan
    tables=dict(candidate_mask_metrics=mask_table,candidate_group_metrics=group_table,candidate_mask_confusion=pd.DataFrame(cm_rows),fixed_candidate_summary=pd.DataFrame(fixed),selected_group_metrics=selected_group,selected_summary=summary_table,selected_query_deployment_metrics=deployment_table,primary_comparisons=pd.DataFrame(comparison_rows),C_practical_cost=pd.DataFrame(cost_rows),selected_policy_visits=visits[visits.method.isin(FAMILIES)].copy(),paired_visit_changes=pd.concat(pair_parts,ignore_index=True),state_loss_contributions=state_table,CU_transitions=pd.DataFrame(cu_rows),six_class_prediction_transitions=pd.DataFrame(transition_rows),selected_business_metrics=pd.DataFrame(business_rows),selected_confusion=pd.DataFrame(selected_cm))
    require(len(tables['selected_policy_visits'])==14400 and len(tables['paired_visit_changes'])==17280,'fixed selected and comparison logical denominators')
    summary=dict(passed=True,experiment='GDA1',source_development_only=True,independent_success_evidence=False,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_training_in_analysis=0,new_bootstrap=0,new_policy_fits=0,scopes=120,policy_groups=20,logical_scored_rows=46080,unique_contents=18,unique_visits=288,selected_policy_rows=14400,uniform_selected_scope_family_units=sum(6*int(v[f]==0) for v in choices.values() for f in FAMILIES),selected_metrics=summary_table.to_dict('records'),primary_comparisons=comparison_rows,C_practical_cost=pd.DataFrame(cost_rows).to_dict('records'),GP_all_C_practical_cost_passed=all(r['passed'] for r in cost_rows if r['method']=='GP'),selection_frequencies=[dict(family=f,psi=p,groups=sum(int(v[f]==p) for v in choices.values())) for f in FAMILIES for p in PSIS],aggregation='two-inner full-six CM pooled per mask; mean three masks; mean20 policy groups',selected_development_CE_nonincrease_is_success_evidence=False,F1_state_additivity_claimed=False,GS_direction_inherited_from_GP=True)
    return dict(summary=summary,selection=selection,tables=tables,audit=dict(passed=True,all_120_source_tasks=True,all_20_policy_groups=True,score_rows=46080,mask_metric_rows=960,group_metric_rows=320,independent_direction_selections=80,GS_followed_GP=20,all_uniform_aliases_exact=True,full_six_class_competition=True,source_development_only=True,H_efficacy_claimed=False))

def summarize_training_scores(diagnostics):
    """Optional pure aggregation of supplied source-training diagnostics.

    No files or query results are opened; correlations never select a policy.
    Repeated source parents remain role events, not independent observations.
    """
    rows=[];scope_rows=[]
    for record in diagnostics:
        sid=record['scope_id']
        for raw in record['rows']:
            row=dict(scope_id=sid,**{k:raw.get(k) for k in ('generated_gradient_norm','real_gradient_norm','group_gradient_norm','M8_mean_individual_gradient_norm','M8_cancellation_ratio','M8_individual_cosine_mean')})
            row.update({family:raw.get('scores',{}).get(family) for family in ('CE','GP','GG','XI')})
            rows.append(row)
    f=pd.DataFrame(rows);require(not f.empty,'nonempty supplied training diagnostics')
    for sid,part in f.groupby('scope_id',sort=False):
        for a,b in (('GP','XI'),('GP','CE'),('GP','GG'),('GP','real_gradient_norm'),('GP','generated_gradient_norm')):
            take=part[[a,b]].dropna();valid=len(take)>1 and take[a].std(ddof=0)>0 and take[b].std(ddof=0)>0
            scope_rows.append(dict(scope_id=sid,left=a,right=b,valid_parent_role_events=len(take),Pearson=float(take[a].corr(take[b])) if valid else None,Spearman=float(take[a].rank().corr(take[b].rank())) if valid else None))
    distribution=[]
    for key in ('CE','GP','GG','XI','generated_gradient_norm','real_gradient_norm','group_gradient_norm','M8_mean_individual_gradient_norm','M8_cancellation_ratio','M8_individual_cosine_mean'):
        take=f[key].dropna().to_numpy(float)
        distribution.append(dict(quantity=key,parent_role_events=len(f),valid_parent_role_events=len(take),missing_parent_role_events=len(f)-len(take),mean=float(take.mean()) if len(take) else None,min=float(take.min()) if len(take) else None,Q05=float(np.quantile(take,.05)) if len(take) else None,Q50=float(np.quantile(take,.5)) if len(take) else None,Q95=float(np.quantile(take,.95)) if len(take) else None,max=float(take.max()) if len(take) else None))
    correlations=pd.DataFrame(scope_rows);equal_scope=[]
    for (a,b),part in correlations.groupby(['left','right'],sort=False):
        equal_scope.append(dict(left=a,right=b,source_scopes=len(part),valid_scope_correlations=int(part.Pearson.notna().sum()),mean_scope_Pearson=float(part.Pearson.mean()) if part.Pearson.notna().any() else None,mean_scope_Spearman=float(part.Spearman.mean()) if part.Spearman.notna().any() else None))
    return dict(summary=dict(passed=True,source_training_only=True,scopes=f.scope_id.nunique(),parent_role_events=len(f),distributions=distribution,equal_scope_correlations=equal_scope,used_for_policy_selection=False,independence_claimed=False),tables=dict(training_score_distributions=pd.DataFrame(distribution),training_score_scope_correlations=correlations))

def synthetic():
    """Full artificial logical matrix; no actual source/query/model reads."""
    labels=['artificial-'+str(i) for i in range(6)];tasks=[];groups={};rows=[]
    deps=('ss','vl','tr','vm');masks={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
    for outer in range(5):
        for di,excluded in enumerate(deps):
            query=deps[(di+1)%4];key=str(outer)+'/'+excluded;groups[key]=[]
            for mask,missing in masks.items():
                for inner in (0,1):
                    sid=f'source/f{outer}/{excluded}/{mask}/i{inner}/{query}';ci=(outer+inner)%3
                    contents=[f'c{y}-{ci}' for y in range(6)]
                    s=dict(id=sid,level='source',outer=outer,inner_index=inner,excluded_deployment=excluded,role_target=excluded,query_deployment=query,group=mask,missing=missing,validation_contents=contents,train_contents=['training-'+str(i) for i in range(18)])
                    tasks.append(s);groups[key].append(sid)
                    for family,psi in [(f,p) for f in FAMILIES for p in PSIS]+[('S4',0)]:
                        for y in range(6):
                            for rep in range(4):
                                z=np.full(6,-.1);z[y]=1.
                                if (y==2 and rep==1) or (y==4 and rep==2):z[(y+1)%6]=2.
                                shift=(.2*psi if family=='CE' else .3*psi if family=='GP' else -.25*psi if family=='GG' else -.2*psi if family=='GS' else -.1 if family=='S4' else 0.)
                                z[y]+=shift
                                if family=='GP' and psi==1 and y==2 and rep==1:z[y]=3.
                                if family=='GP' and psi==1 and y==0 and rep==0:z[(y+1)%6]=2.
                                lp=z-z.max();lp-=np.log(np.exp(lp).sum());prob=np.exp(lp)
                                rows.append(dict(scope_id=sid,arm=arm(family,psi),family=family,psi=psi,visit_id=f'{query}/{contents[y]}/{rep}',content_id=contents[y],label_id=labels[y],true_class=y,is_U=y in missing,prediction=int(z.argmax()),CE=float(-lp[y]),Brier=float(((prob-np.eye(6)[y])**2).sum()),query_deployment=query,group=mask,inner_index=inner,outer=outer,excluded_deployment=excluded,**{'score'+str(i):z[i] for i in range(6)}))
    cfg=dict(source_tasks=tasks,policy_groups=groups,labels=labels);frame=pd.DataFrame(rows)
    result=analyze(cfg,frame)
    require(all(v['CE']==1 and v['GP']==1 and v['GG']==-1 and v['XI']==0 and v['GS']==v['GP'] for v in result['selection']['choices'].values()),'artificial known choices, tie and GS inheritance')
    pairs=result['tables']['paired_visit_changes'];require(set(pairs[pairs.comparison.eq('GP-uniform')].decision_state)==set(STATES),'artificial all four decision states')
    bad=frame.iloc[:-1]
    try:analyze(cfg,bad)
    except RuntimeError:pass
    else:raise AssertionError('missing artificial prediction must be rejected')
    return dict(passed=True,artificial_only=True,scored_rows=len(frame),unique_contents=frame.content_id.nunique(),unique_visits=frame.visit_id.nunique(),known_three_point_choices=True,GS_inherits_GP_even_when_own_CE_prefers_other=True,full_CM_before_mask_average=True,four_decision_states=True,missing_row_rejected=True,H_reads=0,real_payload_reads=0,new_training=0)
