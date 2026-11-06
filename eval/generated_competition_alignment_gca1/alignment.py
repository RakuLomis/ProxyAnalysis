"""Pure categorical alignment of frozen training/query distributions, not pairs."""
from __future__ import annotations
import json
import math
import numpy as np
import pandas as pd
import common as c

KERNELS=('K00P','K11P','K11Pperm')
COMBOS=(('self','K00P','K00P'),('self','K11P','K11P'),('self','K11Pperm','K11Pperm'),
    ('commonK00','K11P','K00P'),('commonK00','K11Pperm','K00P'))
METRICS=('overlap_plus_soft','JS_plus_soft','overlap_minus_soft','JS_minus_soft',
    'overlap_plus_error','JS_plus_error','overlap_minus_error','JS_minus_error')
COMPARISONS=(('self-K11-K00',COMBOS[1],COMBOS[0]),('self-K11-PERM',COMBOS[1],COMBOS[2]),
    ('common-K11-K00',COMBOS[3],COMBOS[0]),('common-PERM-K00',COMBOS[4],COMBOS[0]),
    ('common-K11-PERM',COMBOS[3],COMBOS[4]))

def _registry(roles):
    if isinstance(roles,dict):values=roles.get('source_tasks',roles.get('roles',list(roles.get('scope_registry',{}).values())))
    else:values=roles
    result={r.get('id',r.get('role_id')):r for r in values}
    c.require(len(result)==len(values) and None not in result,'explicit registered alignment roles');return result

def _dep(role):return role.get('query_deployment',role.get('target'))
def _mask(role):return str(role.get('group',role.get('mask')))
def _defined(x):return isinstance(x,(int,float,np.integer,np.floating)) and math.isfinite(float(x))
def _optional(x):return float(x) if _defined(x) else None

def _keys(value):
    if isinstance(value,str):
        try:value=json.loads(value)
        except json.JSONDecodeError:return set()
    return set(map(str,value)) if isinstance(value,(list,tuple,set)) else set()

def _keys_json(values):return json.dumps(sorted(values),ensure_ascii=False)

def _normal(values):
    a=np.asarray(values,dtype=np.float64)
    c.require(a.shape==(5,) and np.isfinite(a).all() and (a>=0).all(),'five finite nonnegative competitor values')
    total=float(a.sum());c.require(math.isfinite(total),'finite competitor mass sum')
    return (None,total) if total==0 else (a/total,total)

def _prob(values,name):
    a=np.asarray(values,dtype=np.float64)
    c.require(a.shape==(5,) and np.isfinite(a).all() and (a>=0).all() and abs(float(a.sum())-1)<1e-10,
        'five-class normalized '+name);return a

def overlap_js(p,q):
    """NA stays NA; natural-log JS, exact zero terms and no pseudocounts."""
    if p is None or q is None:return None,None
    p=_prob(p,'P');q=_prob(q,'Q');m=(p+q)/2
    overlap=float(np.minimum(p,q).sum());via_tv=1-float(np.abs(p-q).sum())/2
    c.require(abs(overlap-via_tv)<1e-12,'overlap/TV identity')
    a=p>0;b=q>0
    js=float((np.sum(p[a]*np.log(p[a]/m[a]))+np.sum(q[b]*np.log(q[b]/m[b])))/2)
    c.require(-1e-14<=js<=math.log(2)+1e-14,'natural-log JS range')
    return overlap,js

def _training(frame,roles):
    f=frame.copy()
    for old,new in [('material','kernel'),('competitor','competitor_class'),('combo_policy','diagnostic_type')]:
        if old in f and new not in f:f[new]=f[old]
    if 'diagnostic_type' in f:f['diagnostic_type']=f.diagnostic_type.replace({'primary':'self'})
    f['receiver']=f.receiver.replace({k+'_A0':k for k in KERNELS})
    if 'row_subset' in f:f=f[f.row_subset.eq('all')].copy()
    required={'role_id','kernel','receiver','diagnostic_type','true_class','competitor_class','A_plus','A_minus','N_class_mass'}
    c.require(required<=set(f),'explicit training categorical pair schema')
    c.require(set(f.role_id)==set(roles) and len(f)==len(roles)*150,'five physical combos times30 training class pairs')
    c.require(not f.duplicated(['role_id','kernel','receiver','diagnostic_type','true_class','competitor_class']).any(),
        'unique training pair rows')
    for sid,part in f.groupby('role_id',sort=False):
        c.require(set(zip(part.diagnostic_type,part.kernel,part.receiver))==set(COMBOS),'registered five receiver/material combos')
        for _,rows in part.groupby(['kernel','receiver','diagnostic_type'],sort=False):
            c.require(set(zip(rows.true_class,rows.competitor_class))=={(y,k) for y in range(6) for k in range(6) if y!=k},
                'all30 training class pairs, no diagonal')
    return f

def _subsets(role):
    u=tuple(map(int,role['missing']));c.require(len(u)==2 and len(set(u))==2,'role two U businesses')
    return [('U',u),('C',tuple(y for y in range(6) if y not in u)),('all',tuple(range(6)))]

def _aggregate_roles(frame,roles,identity,*,synthetic):
    """Role classes -> cell roles -> mask -> deployment; never drop empty cells."""
    cells=[];deployments=[];overall=[]
    deps=sorted({_dep(r) for r in roles.values()});masks=sorted({_mask(r) for r in roles.values()})
    expected=[(d,m) for d in deps for m in masks]
    full_grid=len(deps)==4 and len(masks)==3 and len(expected)==12
    if not synthetic:c.require(full_grid,'four actual query deployments times three masks')
    groupkeys=identity+['subset','metric']
    for key,part in frame.groupby(groupkeys,sort=False,dropna=False):
        if not isinstance(key,tuple):key=(key,)
        fields=dict(zip(groupkeys,key));group_cells=[];all_contents=set();all_visits=set();valid_roles=0
        c.require(set(part.role_id)==set(roles),'aggregation retains every registered role, including NA')
        for dep,mask in expected:
            registered={sid for sid,r in roles.items() if _dep(r)==dep and _mask(r)==mask}
            selected=part[part.role_id.isin(registered)];valid=selected[selected.value.map(_defined)]
            c.require(set(selected.role_id)==registered,'complete cell registry without silent role deletion')
            contents=set();visits=set()
            for _,row in valid.iterrows():contents|=_keys(row.query_content_keys);visits|=_keys(row.query_visit_keys)
            row=dict(fields,query_deployment=dep,mask=mask,value=None if len(valid)==0 else float(valid.value.mean()),
                registered_roles=len(registered),valid_roles=len(valid),valid_role_fraction=None if not registered else len(valid)/len(registered),
                distinct_query_contents=len(contents),distinct_query_visits=len(visits),
                query_content_keys=_keys_json(contents),query_visit_keys=_keys_json(visits))
            cells.append(row);group_cells.append(row);all_contents|=contents;all_visits|=visits;valid_roles+=len(valid)
        for dep in deps:
            selected=[r for r in group_cells if r['query_deployment']==dep];defined=[r for r in selected if _defined(r['value'])]
            deployments.append(dict(fields,query_deployment=dep,value=float(np.mean([r['value'] for r in defined]))
                if len(selected)==3 and len(defined)==3 else None,required_masks=3,defined_masks=len(defined),
                registered_roles=sum(r['registered_roles'] for r in selected),valid_roles=sum(r['valid_roles'] for r in selected)))
        defined=[r for r in group_cells if _defined(r['value'])]
        overall.append(dict(fields,value=float(np.mean([r['value'] for r in group_cells])) if full_grid and len(defined)==12 else None,
            required_cells=12,defined_cells=len(defined),registered_cells=len(expected),registered_roles=len(roles),
            valid_roles=valid_roles,distinct_query_contents=len(all_contents),distinct_query_visits=len(all_visits),
            query_content_keys=_keys_json(all_contents),query_visit_keys=_keys_json(all_visits),
            incomplete_cells_make_global_NA=True))
    return pd.DataFrame(cells),pd.DataFrame(deployments),pd.DataFrame(overall)

def derive(training_pair_frame,querytables,roles,*,synthetic=False):
    roles=_registry(roles)
    if not synthetic:c.require(len(roles)==120,'full source120 alignment only')
    training=_training(training_pair_frame,roles);query=querytables['baseline_pairs'].copy()
    needed={'role_id','receiver','true_class','competitor_class','Q_soft','Q_err','query_rows','baseline_error_count',
        'query_content_keys','query_visit_keys'}
    c.require(needed<=set(query),'explicit frozen query baseline categorical distribution')
    c.require(len(query)==len(roles)*90 and not query.duplicated(['role_id','receiver','true_class','competitor_class']).any(),
        'three receiver baselines times30 query pairs')
    c.require(set(query.role_id)==set(roles),'same registered roles, no train/query row matching')
    qi=query.set_index(['role_id','receiver','true_class','competitor_class']);class_rows=[];pair_rows=[]
    overlay=querytables.get('pairwise_margin_summary',pd.DataFrame())
    overlaymap={} if overlay.empty else {(r.role_id,r.comparison,int(r.true_class),int(r.competitor_class)):r
        for r in overlay.itertuples(index=False)}
    endpoint_names={'K00P':'D-K00-loss','K11P':'C2','K11Pperm':'D-permutation-loss'}
    for key,part in training.groupby(['role_id','diagnostic_type','kernel','receiver','true_class'],sort=False):
        c.guard();sid,policy,kernel,receiver,y=key;y=int(y);role=roles[sid];rivals=[k for k in range(6) if k!=y]
        part=part.set_index('competitor_class').loc[rivals]
        q=query.loc[(query.role_id==sid)&(query.receiver==receiver)&(query.true_class==y)].set_index('competitor_class').loc[rivals]
        plus,pden=_normal(part.A_plus.to_numpy());minus,mden=_normal(part.A_minus.to_numpy())
        soft=_prob(q.Q_soft.to_numpy(),'query soft competition')
        errors=q.Q_err.to_numpy(dtype=float);error=None if np.isnan(errors).all() else _prob(errors,'conditional query error')
        c.require(np.isnan(errors).all() or np.isfinite(errors).all(),'Qerr all-NA or complete distribution')
        c.require(q.baseline_error_count.nunique()==1 and q.query_rows.nunique()==1,'one same-class query support')
        c.require((int(q.baseline_error_count.iloc[0])==0)==(error is None),'no-error Qerr NA convention')
        mass=part.N_class_mass.to_numpy(float);c.require(np.isfinite(mass).all() and (mass>0).all() and np.max(np.abs(mass-mass[0]))<1e-12,
            'same original class N mass across rivals')
        values={}
        for pname,p in [('plus',plus),('minus',minus)]:
            for qname,qvalue in [('soft',soft),('error',error)]:
                ov,js=overlap_js(p,qvalue);values['overlap_'+pname+'_'+qname]=ov;values['JS_'+pname+'_'+qname]=js
        fields=dict(role_id=sid,diagnostic_type=policy,kernel=kernel,receiver=receiver,true_class=y,
            query_deployment=_dep(role),mask=_mask(role),is_U=y in role['missing'],
            A_plus_total=pden,A_minus_total=mden,N_class_mass=float(mass[0]),
            baseline_query_errors=int(q.baseline_error_count.iloc[0]),query_rows=int(q.query_rows.iloc[0]),
            query_content_keys=q.query_content_keys.iloc[0],query_visit_keys=q.query_visit_keys.iloc[0],
            plus_defined=plus is not None,minus_defined=minus is not None,error_defined=error is not None,
            primary_alignment='overlap(normalize(A_plus),Q_soft)',no_visit_correspondence=True)
        class_rows.append({**fields,**values})
        endpoint=endpoint_names[kernel] if policy=='self' else 'KSI1-K11-K00' if kernel=='K11P' else None
        for j,k in enumerate(rivals):
            t=part.loc[k];qr=q.loc[k];er=overlaymap.get((sid,endpoint,y,k)) if endpoint else None
            pair_rows.append({**fields,'competitor_class':k,'A_plus':float(t.A_plus),'A_minus':float(t.A_minus),
                'A_plus_class_normalized':float(t.A_plus/mass[0]),'A_minus_class_normalized':float(t.A_minus/mass[0]),
                'P_plus':None if plus is None else float(plus[j]),'P_minus':None if minus is None else float(minus[j]),
                'Q_soft':float(soft[j]),'Q_err':None if error is None else float(error[j]),
                'a_1':_optional(t.get('a_1')),'a_low':_optional(t.get('a_low')),
                'r_1':_optional(t.get('r_1')),'r_low':_optional(t.get('r_low')),
                'training_highest_wrong_mass':_optional(t.get('highest_wrong_mass')),
                'query_highest_wrong_count':_optional(qr.get('hard_competitor_count')),
                'parent_count':_optional(t.get('parent_count')),'view_count':_optional(t.get('view_count')),
                'training_content_count':_optional(t.get('content_count')),
                'A_plus_top1_parent_share':_optional(t.get('A_plus_top1_parent_share')),
                'A_plus_top3_parent_share':_optional(t.get('A_plus_top3_parent_share')),
                'source_deployments':t.get('source_deployments'),
                'endpoint_comparison':endpoint,'endpoint_pair_margin_change':None if er is None else er.pair_margin_change,
                'endpoint_not_causal_prediction':True})
    classes=pd.DataFrame(class_rows);index={(r['role_id'],r['diagnostic_type'],r['kernel'],r['receiver'],r['true_class']):r for r in class_rows}
    role_rows=[]
    for policy,kernel,receiver in COMBOS:
        for sid,role in roles.items():
            for subset,ys in _subsets(role):
                selected=[index[(sid,policy,kernel,receiver,y)] for y in ys]
                contents=set().union(*[_keys(r['query_content_keys']) for r in selected]);visits=set().union(*[_keys(r['query_visit_keys']) for r in selected])
                for metric in METRICS:
                    values=[r[metric] for r in selected];valid=all(_defined(v) for v in values)
                    role_rows.append(dict(role_id=sid,diagnostic_type=policy,kernel=kernel,receiver=receiver,subset=subset,
                        metric=metric,value=float(np.mean(values)) if valid else None,required_businesses=len(ys),
                        valid_businesses=sum(_defined(v) for v in values),query_content_keys=_keys_json(contents),
                        query_visit_keys=_keys_json(visits),all_required_businesses_must_be_defined=True))
    role_frame=pd.DataFrame(role_rows)
    cells,deps,overall=_aggregate_roles(role_frame,roles,['diagnostic_type','kernel','receiver'],synthetic=synthetic)
    common_rows=[];common_business=[]
    for comparison,cand,ref in COMPARISONS:
        for sid,role in roles.items():
            for metric in METRICS:
                for subset,ys in _subsets(role):
                    cv=[];rv=[];valid_y=[];contents=set();visits=set()
                    for y in ys:
                        a=index[(sid,*cand,y)];b=index[(sid,*ref,y)];valid=_defined(a[metric]) and _defined(b[metric])
                        common_business.append(dict(comparison=comparison,role_id=sid,subset=subset,metric=metric,
                            true_class=y,common_valid=valid,candidate_value=a[metric],reference_value=b[metric]))
                        if valid:
                            cv.append(a[metric]);rv.append(b[metric]);valid_y.append(y)
                            contents|=_keys(a['query_content_keys']);visits|=_keys(a['query_visit_keys'])
                    complete=len(valid_y)==len(ys);av=float(np.mean(cv)) if complete else None;bv=float(np.mean(rv)) if complete else None
                    common_rows.append(dict(comparison=comparison,role_id=sid,subset=subset,metric=metric,
                        value=None if not complete else av-bv,candidate_value=av,reference_value=bv,
                        required_businesses=len(ys),common_valid_businesses=len(valid_y),common_valid_role=complete,
                        query_content_keys=_keys_json(contents),query_visit_keys=_keys_json(visits),
                        receiver_policy='self' if comparison.startswith('self') else 'commonK00',
                        common_K00_reference_is_exact_alias=(ref==COMBOS[0] and comparison.startswith('common'))))
    common_frame=pd.DataFrame(common_rows)
    common_cells,common_deps,common_overall=_aggregate_roles(common_frame,roles,['comparison'],synthetic=synthetic)
    summary=dict(passed=True,roles=len(roles),physical_combos=5,training_all_pair_rows=len(training),
        class_alignment_rows=len(classes),pair_alignment_rows=len(pair_rows),primary='overlap_plus_soft',
        primary_subset='U',JS_logarithm='natural',zero_denominator='NA',common_valid_cohort_comparisons=True,
        strict_role_business_and_12cell_coverage=True,no_training_query_visit_pairing=True,new_training=0,
        new_inference=0,new_statistics_tests=0,synthetic_only=synthetic)
    return dict(summary=summary,class_alignment=classes,pair_alignment=pd.DataFrame(pair_rows),role_alignment=role_frame,
        cell_alignment=cells,deployment_alignment=deps,overall_alignment=overall,
        common_valid_business=pd.DataFrame(common_business),common_valid_roles=common_frame,
        common_valid_cells=common_cells,common_valid_deployments=common_deps,common_valid_overall=common_overall)

def engineering():
    p=np.array([1.,0.,0.,0.,0.]);q=np.array([0.,1.,0.,0.,0.])
    a,b=overlap_js(p,q);c.require(a==0 and abs(b-math.log(2))<1e-14,'disjoint distributions JS log2')
    c.require(overlap_js(None,q)==(None,None),'NA overlap stays NA')
    roles=[];training=[];query=[]
    missing={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
    for dep in range(4):
        for mask,u in missing.items():
            sid='source/artificial/'+str(dep)+'/'+mask;roles.append(dict(id=sid,query_deployment='p'+str(dep),group=mask,missing=u))
            for y in range(6):
                for k in range(6):
                    if k==y:continue
                    for receiver in KERNELS:
                        query.append(dict(role_id=sid,receiver=receiver,true_class=y,competitor_class=k,Q_soft=.2,
                            Q_err=None if y==0 else float(k==(y+1)%6),query_rows=4,baseline_error_count=0 if y==0 else 1,
                            query_content_keys=json.dumps(['content'+str(y)]),query_visit_keys=json.dumps(['v'+str(dep)+'/'+str(y)])))
                    for policy,kernel,receiver in COMBOS:
                        zero=dep==0 and mask=='G0' and y==2 and policy=='self' and kernel=='K11P'
                        for subset in ('all','correct','wrong'):
                            training.append(dict(role_id=sid,kernel=kernel,receiver=receiver,diagnostic_type=policy,
                                true_class=y,competitor_class=k,row_subset=subset,A_plus=0. if zero else 1.+k,
                                A_minus=1.,N_class_mass=1/120 if y in u else 1/240,a_1=.01,a_low=.02,r_1=.2,r_low=.2))
    result=derive(pd.DataFrame(training),dict(baseline_pairs=pd.DataFrame(query)),roles,synthetic=True)
    cl=result['class_alignment'];c.require(cl[(cl.kernel=='K11P')&(cl.diagnostic_type=='self')&(cl.A_plus_total==0)].overlap_plus_soft.isna().all(),
        'zero positive mass has NA alignment')
    own=result['overall_alignment'];row=own[(own.kernel=='K11P')&(own.diagnostic_type=='self')&(own.subset=='U')&(own.metric=='overlap_plus_soft')].iloc[0]
    c.require(pd.isna(row.value) and row.defined_cells==11,'one empty required cell makes global NA')
    co=result['common_valid_overall'];row=co[(co.comparison=='self-K11-K00')&(co.subset=='U')&(co.metric=='overlap_plus_soft')].iloc[0]
    c.require(pd.isna(row.value) and row.valid_roles==11,'common cohort excludes NA jointly and reports coverage')
    c.require(len(cl)==12*5*6 and len(result['pair_alignment'])==12*5*30,'all subsets filtered to five physical combos')
    c.require(cl[cl.true_class==0].overlap_plus_error.isna().all(),'zero query errors stay NA')
    return dict(passed=True,synthetic_only=True,no_real_query=True,new_inference=0,new_training=0,
        all30pairs=True,zero_error_NA=True,zero_positive_NA=True,strict12cell_NA=True,
        common_valid_cohorts=True,natural_log_JS=True,receiver_isolation=True)
