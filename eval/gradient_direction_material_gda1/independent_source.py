"""Independent GDA1 arithmetic replay from supplied sealed derived tables.

No model, raw feature, old query/H package, selection fitter or producer math
module is imported. The owner supplies already sealed source scoring/results.
"""
from __future__ import annotations
import math
import numpy as np
import pandas as pd
import common as c

FAMILIES=('CE','GP','GG','XI','GS')
PSIS=(-1,0,1)
ORDER=(0,-1,1)
METRICS=('CE','CE_U','CE_C','Brier','Brier_U','Brier_C','F1_U','F1_C','F1_all','accuracy')
COUNTS=('correct','correct_U','correct_C','C_to_U','U_to_C','U_internal_wrong')
METHODS=(*FAMILIES,'uniform','S4')

def _require(ok,message):
    if not bool(ok):raise RuntimeError('GDA1 independent source: '+str(message))

def _arm(f,p):return 'S4' if f=='S4' else f+'-psi'+str(int(p))

def _frame(result,name):
    value=result['tables'][name]
    return value if isinstance(value,pd.DataFrame) else pd.DataFrame(value)

def _close(a,b,name,errors,tol=1e-12):
    a,b=float(a),float(b);error=abs(a-b)
    _require(math.isfinite(a) and math.isfinite(b) and error<=tol,name+' mismatch')
    errors[name]=max(errors.get(name,0.),error)

def _mean(values):
    values=list(values);_require(values,'nonempty independently averaged support')
    return math.fsum(float(v) for v in values)/len(values)

def _cm(y,p):
    value=np.zeros((6,6),dtype=np.int64)
    for truth,prediction in zip(y,p):value[int(truth),int(prediction)]+=1
    return value

def _f1(cm):
    out=[]
    for k in range(6):
        denominator=int(cm[k,:].sum())+int(cm[:,k].sum())
        out.append(2*int(cm[k,k])/denominator if denominator else 0.)
    return out

def _measure(frame,missing):
    y=frame.true_class.to_numpy(int);p=frame.prediction.to_numpy(int);u=np.isin(y,list(missing))
    _require(len(frame)==48 and frame.scope_id.nunique()==2 and set(frame.inner_index)=={0,1},'two complete inner queries before CM')
    _require(np.array_equal(u,frame.is_U.to_numpy(bool)) and all(int((y==k).sum())==8 for k in range(6)), 'full balanced six-class query')
    cm=_cm(y,p);f=_f1(cm);correct=y==p;pu=np.isin(p,list(missing));cc=[k for k in range(6) if k not in missing]
    row=dict(F1_U=_mean(f[k] for k in missing),F1_C=_mean(f[k] for k in cc),F1_all=_mean(f),accuracy=float(correct.sum()/48),
        correct=int(correct.sum()),correct_U=int((correct&u).sum()),correct_C=int((correct&~u).sum()),
        C_to_U=int((~u&pu).sum()),U_to_C=int((u&~pu).sum()),U_internal_wrong=int((u&pu&~correct).sum()))
    for name in ('CE','Brier'):
        values=frame[name].to_numpy(float)
        row[name]=_mean(values);row[name+'_U']=_mean(values[u]);row[name+'_C']=_mean(values[~u])
    return row,cm

def _lookup(frame,keys):
    _require(not frame.duplicated(list(keys)).any(),'unique result table keys '+str(keys))
    return {tuple(r[k] for k in keys):r for r in frame.to_dict('records')}

def run(cfg,scored,result):
    _require(isinstance(scored,pd.DataFrame) and isinstance(result,dict),'supplied sealed DataFrame and result only')
    tasks={s['id']:s for s in cfg['source_tasks']};groups=cfg['policy_groups'];labels=cfg['labels']
    _require(len(tasks)==120 and all(s['level']=='source' for s in tasks.values()) and len(groups)==20,'source-only fixed registration')
    arms={_arm(f,p) for f in FAMILIES for p in PSIS}|{'S4'}
    needed={'scope_id','arm','family','psi','visit_id','content_id','label_id','true_class','prediction','CE','Brier','is_U','inner_index','group','query_deployment','outer','excluded_deployment'}
    _require(needed<=set(scored) and len(scored)==46080 and not scored[list(needed)].isna().any().any(),'complete source score schema/rows')
    _require(set(scored.scope_id)==set(tasks) and set(scored.arm)==arms and not scored.duplicated(['scope_id','arm','visit_id']).any(),'unique120x16x24 identities')
    _require(scored.content_id.nunique()==18 and scored.visit_id.nunique()==288,'18 distinct contents288 actual source query visits')
    _require(np.isfinite(scored[['CE','Brier']].to_numpy(float)).all(),'finite supplied losses')
    errors={};prediction_checks=0;zero_checks=0
    for sid,part in scored.groupby('scope_id',sort=False):
        c.guard();s=tasks[sid]
        _require(len(part)==384 and set(part.arm)==arms,'sixteen logical source models')
        for key in ('inner_index','group','query_deployment','outer','excluded_deployment'):_require(part[key].eq(s[key]).all(),'source identity '+key)
        _require(set(part.content_id)==set(s['validation_contents']) and set(part.content_id).isdisjoint(s['train_contents']),'source content separation')
        identities=None;baseline=None
        zero_cols=['prediction','CE','Brier']+[x for x in part if x.startswith(('score','logp','p')) and x[-1:].isdigit()]
        for arm,one in part.groupby('arm',sort=False):
            _require(len(one)==24 and one.visit_id.nunique()==24 and one.true_class.value_counts().reindex(range(6),fill_value=0).eq(4).all(),'24 visits/four per class')
            _require(all(a==_arm(f,p) for a,f,p in zip(one.arm,one.family,one.psi)),'explicit family/direction arm')
            y=one.true_class.to_numpy(int)
            _require(np.isin(y,np.arange(6)).all() and np.array_equal(np.asarray(labels,object)[y],one.label_id.to_numpy()),'true class and label identity')
            _require(np.array_equal(one.is_U.to_numpy(bool),np.isin(y,s['missing'])),'scope U membership')
            current=one.set_index('visit_id').sort_index()
            identity=current[['content_id','label_id','true_class','is_U']]
            if identities is None:identities=identity
            else:_require(identity.equals(identities),'identical query visits/truth across all arms')
            if arm.endswith('-psi0'):
                if baseline is None:baseline=current[zero_cols]
                else:_require(current[zero_cols].equals(baseline),'all five zero arms exact aliases');zero_checks+=1
            score_names=['score'+str(k) for k in range(6)]
            if set(score_names)<=set(one):
                z=one[score_names].to_numpy(float);_require(np.isfinite(z).all(),'finite raw scores')
                _require(np.array_equal(z.argmax(1),one.prediction.to_numpy(int)),'raw argmax replay including ties')
                normalized=z-z.max(1,keepdims=True);lp=normalized-np.log(np.exp(normalized).sum(1,keepdims=True));prob=np.exp(lp)
                ix=np.arange(24)
                _close(np.max(np.abs(-lp[ix,y]-one.CE.to_numpy(float))),0.,'CE_from_raw_scores',errors,1e-10)
                brier=((prob-np.eye(6)[y])**2).sum(1)
                _close(np.max(np.abs(brier-one.Brier.to_numpy(float))),0.,'Brier_from_raw_scores',errors,1e-10)
            prediction_checks+=1
    mask_table=_frame(result,'candidate_mask_metrics');group_table=_frame(result,'candidate_group_metrics')
    cm_table=_frame(result,'candidate_mask_confusion')
    _require(len(mask_table)==960 and len(group_table)==320 and len(cm_table)==34560,'complete candidate metric tables')
    mask_lookup=_lookup(mask_table,('policy_group','family','psi','mask'))
    group_lookup=_lookup(group_table,('policy_group','family','psi'))
    confusion_lookup=_lookup(cm_table,('policy_group','family','psi','mask','true_class','prediction'))
    measures={};checked_masks=0;checked_cm=0;covered=[]
    choices=result['selection']['choices'];_require(set(choices)==set(groups),'all20 selected groups')
    selected={};independent_choices={};choice_checks=0
    for key,ids in groups.items():
        c.guard();_require(len(set(ids))==len(ids)==6 and set(ids)<=set(tasks),'six source scopes in group')
        definitions=[tasks[i] for i in ids];covered.extend(ids)
        _require({(s['group'],s['inner_index']) for s in definitions}=={(g,i) for g in ('G0','G1','G2') for i in (0,1)},'three masks/two inner membership')
        part=scored[scored.scope_id.isin(ids)]
        _require(part.query_deployment.nunique()==1,'one pseudo query deployment per policy group')
        for family,psi in [(f,p) for f in FAMILIES for p in PSIS]+[('S4',0)]:
            components=[]
            for mask in ('G0','G1','G2'):
                sub=part[part.arm.eq(_arm(family,psi))&part.group.eq(mask)]
                missing=tasks[sub.scope_id.iloc[0]]['missing'];m,cm=_measure(sub,missing)
                stored=mask_lookup[key,family,psi,mask]
                for name in METRICS:_close(stored[name],m[name],'mask_'+name,errors)
                for name in COUNTS:_require(int(stored[name])==m[name],'mask integer '+name)
                for y in range(6):
                    for p in range(6):_require(int(confusion_lookup[key,family,psi,mask,y,p]['count'])==int(cm[y,p]),'independent confusion cell');checked_cm+=1
                for loss in ('CE','Brier'):_close(m[loss],m[loss+'_U']/3+2*m[loss+'_C']/3,'CU_'+loss,errors)
                components.append(m);checked_masks+=1
            aggregate={name:_mean(m[name] for m in components) for name in METRICS}
            aggregate.update({name:sum(m[name] for m in components) for name in COUNTS})
            measures[key,family,psi]=aggregate;stored=group_lookup[key,family,psi]
            for name in METRICS:_close(stored[name],aggregate[name],'group_'+name,errors)
            for name in COUNTS:_require(int(stored[name])==aggregate[name],'group integer '+name)
        independent_choices[key]={}
        for family in ('CE','GP','GG','XI'):
            risks={psi:measures[key,family,psi]['CE'] for psi in PSIS};lowest=min(risks.values())
            chosen=next(psi for psi in ORDER if risks[psi]-lowest<=1e-12)
            _require(type(choices[key][family]) is int and choices[key][family]==chosen,'independent three-point CE/tie choice')
            _require(risks[chosen]<=risks[0]+1e-12,'included-uniform CE selection invariant')
            independent_choices[key][family]=chosen;choice_checks+=1
        _require(choices[key]['GS']==choices[key]['GP'],'GS inherits GP instead of own optimization')
        independent_choices[key]['GS']=choices[key]['GP']
        for method in METHODS:
            f='GP' if method=='uniform' else method;p=0 if method in ('uniform','S4') else choices[key][method]
            selected[key,method]=measures[key,f,p]
    _require(len(covered)==len(set(covered))==120 and set(covered)==set(tasks),'policy groups cover all120 exactly once')
    selected_groups=_lookup(_frame(result,'selected_group_metrics'),('policy_group','method'))
    summary_rows={r['method']:r for r in result['summary']['selected_metrics']}
    _require(set(summary_rows)==set(METHODS) and len(selected_groups)==140,'seven complete selected methods')
    for key in groups:
        for method in METHODS:
            actual=selected[key,method];stored=selected_groups[key,method]
            for name in METRICS:_close(stored[name],actual[name],'selected_group_'+name,errors)
            for name in COUNTS:_require(int(stored[name])==actual[name],'selected group integer '+name)
    for method in METHODS:
        for name in METRICS:_close(summary_rows[method][name],_mean(selected[key,method][name] for key in groups),'summary_'+name,errors)
        for name in COUNTS:_require(int(summary_rows[method][name])==sum(selected[key,method][name] for key in groups),'summary integer '+name)
    comparisons={r['reference']:r for r in result['summary']['primary_comparisons']}
    _require(set(comparisons)=={'uniform','CE','GG','GS','XI','S4'},'all six planned GP comparisons')
    state_lookup=_lookup(_frame(result,'state_loss_contributions'),('comparison','subset','loss','decision_state'))
    _require(len(state_lookup)==144,'complete six comparisons x3subsets x2losses x4states')
    repaired_total=0;new_total=0;state_checks=0
    for reference,row in comparisons.items():
        gp_parts=[];ref_parts=[]
        for key,ids in groups.items():
            gp_arm=_arm('GP',choices[key]['GP'])
            ref_arm=_arm('GP',0) if reference=='uniform' else _arm(reference,0 if reference=='S4' else choices[key][reference])
            take=scored[scored.scope_id.isin(ids)]
            gp_parts.append(take[take.arm.eq(gp_arm)]);ref_parts.append(take[take.arm.eq(ref_arm)])
        a=pd.concat(gp_parts).set_index(['scope_id','visit_id']).sort_index()
        b=pd.concat(ref_parts).set_index(['scope_id','visit_id']).sort_index()
        _require(len(a)==len(b)==2880 and a.index.equals(b.index) and a.true_class.equals(b.true_class),'complete paired selected source visits')
        y=a.true_class.to_numpy(int);p1=a.prediction.to_numpy(int);p0=b.prediction.to_numpy(int)
        old=p0==y;new=p1==y;repair=int((~old&new).sum());added=int((old&~new).sum())
        _require(row['repair_count']==repair and row['new_error_count']==added
            and row['WW_changed']==int((~old&~new&(p0!=p1)).sum())
            and row['prediction_changed']==int((p0!=p1).sum())
            and int(new.sum()-old.sum())==repair-added,'independent repair/new-error addback')
        for name in METRICS:_close(row['delta_'+name],_mean(selected[key,'GP'][name]-selected[key,reference][name] for key in groups),'comparison_'+name,errors)
        states=np.asarray(['CC' if o and n else 'RC' if not o and n else 'NE' if o and not n else 'WW' for o,n in zip(old,new)])
        masks={'all':np.ones(2880,bool),'U':a.is_U.to_numpy(bool),'C':~a.is_U.to_numpy(bool)}
        for loss in ('CE','Brier'):
            delta=a[loss].to_numpy(float)-b[loss].to_numpy(float)
            _close(_mean(delta),_mean(delta[masks['U']])/3+2*_mean(delta[masks['C']])/3,'selected_CU_loss_addback',errors)
            for subset,mask in masks.items():
                contribution=0.
                for status in ('CC','RC','NE','WW'):
                    values=delta[mask&(states==status)];stored=state_lookup['GP-'+reference,subset,loss,status]
                    count=len(values);expected=math.fsum(float(v) for v in values)/2880
                    _require(stored['count']==count,'four-state subset integer count')
                    _close(stored['weighted_contribution'],expected,'state_weighted_loss',errors)
                    _close(stored['original_mass'],count/2880,'state_original_mass',errors)
                    if count:_close(stored['conditional_loss_change'],_mean(values),'state_conditional_loss',errors)
                    else:_require(pd.isna(stored['conditional_loss_change']),'empty state conditional mean is NA')
                    gain=math.fsum(max(-float(v),0.) for v in values)/2880
                    harm=math.fsum(max(float(v),0.) for v in values)/2880
                    _close(stored['gross_gain'],gain,'state_gross_gain',errors)
                    _close(stored['gross_harm'],harm,'state_gross_harm',errors)
                    _close(stored['absolute_change'],gain+harm,'state_absolute_change',errors)
                    _close(expected,harm-gain,'state_gross_net_addback',errors)
                    contribution+=expected;state_checks+=1
                _close(contribution,math.fsum(float(v) for v in delta[mask])/2880,'four_state_loss_addback',errors)
        repaired_total+=repair;new_total+=added
    cost=result['summary']['C_practical_cost']
    _require(len(cost)==50,'five families x2references x5cost checks')
    expected_cost_keys=set();all_gp=True;cost_checks=0
    for stored in cost:
        method=stored['method'];reference=stored['reference'];aggregation=stored['aggregation']
        _require(method in FAMILIES and reference in ('uniform','S4'),'C cost declared methods')
        dep=stored.get('query_deployment')
        if aggregation=='overall':ids=list(groups);bound=-.01;dep=None
        else:
            _require(aggregation=='query_deployment','C cost aggregation')
            ids=[key for key in groups if tasks[groups[key][0]]['query_deployment']==dep]
            _require(len(ids)==5,'five groups for actual query deployment');bound=-.02
        key=(method,reference,aggregation,dep);_require(key not in expected_cost_keys,'unique C cost row');expected_cost_keys.add(key)
        value=_mean(selected[key,method]['F1_C'] for key in ids)-_mean(selected[key,reference]['F1_C'] for key in ids)
        _close(stored['delta_F1_C'],value,'C_practical_delta',errors)
        _require(stored['lower_allowed']==bound and bool(stored['passed'])==(float(stored['delta_F1_C'])>=bound),'original exact C threshold')
        if abs(value-bound)>1e-12:_require(bool(stored['passed'])==(value>=bound),'independent C threshold classification away from roundoff boundary')
        if method=='GP':all_gp=all_gp and bool(stored['passed'])
        cost_checks+=1
    _require(result['summary']['GP_all_C_practical_cost_passed']==all_gp,'all GP C cost status')
    summary=result['summary'];audit=result['audit']
    _require(summary['source_development_only'] is True and summary['independent_success_evidence'] is False
        and summary['H_reads']==summary['query_pre_reads']==summary['target_U_training_numeric_reads']==0
        and summary['new_bootstrap']==0 and audit['passed'] is True,'development-only interpretation')
    _require(len(_frame(result,'selected_policy_visits'))==14400 and len(_frame(result,'paired_visit_changes'))==17280,'selected/comparison denominators separate')
    return dict(passed=True,independent_implementation=True,producer_math_imported=False,source_only=True,
        scored_rows=46080,source_scopes=120,logical_prediction_endpoints=prediction_checks,
        policy_groups=20,unique_contents=18,unique_visits=288,zero_alias_pair_checks=zero_checks,
        checked_mask_metrics=checked_masks,checked_group_metrics=len(measures),checked_CM_cells=checked_cm,
        independently_checked_direction_selections=choice_checks,GS_following_checks=20,
        selected_methods=7,selected_group_rows=140,primary_comparisons=6,
        checked_four_state_loss_rows=state_checks,checked_C_practical_cost_rows=cost_checks,
        repaired_role_events_across_overlapping_comparisons=repaired_total,
        new_error_role_events_across_overlapping_comparisons=new_total,
        max_errors=errors,full_six_CM_before_inner_mask_aggregation=True,source_development_only=True,
        model_loads=0,raw_feature_reads=0,old_package_reads=0,H_reads=0,query_pre_reads=0,
        target_U_training_numeric_reads=0,new_training=0,new_inference=0,new_scoring=0)
