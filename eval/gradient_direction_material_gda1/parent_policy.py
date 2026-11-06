"""GDA1 bounded whole-parent policies on the immutable P LP risk."""
from __future__ import annotations
from collections import defaultdict
import hashlib,json
import numpy as np
import torch
import torch.nn.functional as F

KAPPA=.5
STD_THRESHOLD=1e-12
PERMUTATION_SEED=2026103102
FAMILIES=('CE','GP','GG','XI','GS')

def require(ok,message):
    if not bool(ok):raise RuntimeError('GDA1 policy: '+str(message))

def cells(rows):
    result=defaultdict(list)
    for i,r in enumerate(rows):result[(int(r['class_id']),str(r['source_deployment']))].append(i)
    return result

def content_cycle(scope_id,class_id,source_deployment,contents,seed=PERMUTATION_SEED):
    require(seed==PERMUTATION_SEED,'fixed permutation seed')
    contents=sorted(contents);require(len(contents)==len(set(contents))>1,'nonself content support')
    raw=json.dumps([seed,scope_id,int(class_id),source_deployment],ensure_ascii=False,sort_keys=True,separators=(',',':'))
    derived=int(hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16],16)
    order=np.random.default_rng(derived).permutation(contents).tolist()
    return {value:order[(j+1)%len(order)] for j,value in enumerate(order)},derived

def _quality(scope,original,changed,rows,multipliers):
    n=144;base=original['mass'];mass=changed['mass']
    require(changed['x'] is original['x'] and changed['y'] is original['y'] and changed['members'] is original['members'],'input/label/member exact identity')
    require(torch.equal(base[:2*n],mass[:2*n]) and torch.equal(base[10*n:],mass[10*n:]),'X/A/T mass bitwise unchanged')
    ratio=mass[2*n:10*n]/base[2*n:10*n]
    require(float(ratio.min())>=.5-1e-12 and float(ratio.max())<=1.5+1e-12,'final bounded ratios')
    errors=[]
    for cell,ids in cells(rows).items():
        ix=[v for i in ids for v in rows[i]['native_lp_rows']]
        error=abs(float(mass[ix].sum()-base[ix].sum()));errors.append(error)
        require(error<1e-12,'cell generated mass preserved')
    require(abs(float(mass.sum())-1)<1e-12 and abs(float(mass[2*n:10*n].sum())-1/30)<1e-12 and float((F.one_hot(original['y'],6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,'total/class/native mass preserved')
    for i,r in enumerate(rows):require(float((mass[r['native_lp_rows']]/base[r['native_lp_rows']]-multipliers[i]).abs().max())<1e-12,'whole-parent shared M8 multiplier')
    return dict(passed=True,total_mass=float(mass.sum()),generated_mass=float(mass[2*n:10*n].sum()),max_cell_mass_error=max(errors),min_ratio=float(ratio.min()),max_ratio=float(ratio.max()),X_A_T_mass_bitwise_unchanged=True,vectors_labels_members_unchanged=True,generated_mass_L1_change=float((mass[2*n:10*n]-base[2*n:10*n]).abs().sum()),generated_mass_TV_change=float((mass[2*n:10*n]-base[2*n:10*n]).abs().sum()/2))

@torch.no_grad()
def build(scope,data,scoring,family,psi):
    require(family in FAMILIES and type(psi) is int and psi in (-1,0,1),'registered family/direction')
    require(scope['level']=='source','no outer risk capability')
    rows=scoring['rows'];n=len(rows);require(n==144,'144 source parents')
    mass=data['mass'];q=scoring['parent_mass'];require(q.is_cuda and q.dtype==torch.float64 and q.shape==(n,) and (q>0).all(),'original generated parent masses')
    donor_rows={}
    if family=='GS':
        _,pair=build(scope,data,scoring,'GP',psi)
        old=torch.tensor([r['multiplier'] for r in pair['parent_rows']],device=mass.device,dtype=mass.dtype)
        w=torch.empty_like(old);cell_info=[]
        for (label,deployment),ids in sorted(cells(rows).items()):
            require(float((q[ids]/q[ids][0]-1).abs().max())<1e-12,'equal parent mass for exact permutation')
            cycle,derived=content_cycle(scope['id'],label,deployment,{rows[i]['content_id'] for i in ids})
            lookup={(rows[i]['content_id'],int(rows[i]['repetition'])):i for i in ids}
            require(len(lookup)==len(ids) and len(cycle)==3,'three complete source contents')
            for i in ids:
                donor=lookup[(cycle[rows[i]['content_id']],int(rows[i]['repetition']))]
                require(donor!=i and rows[donor]['content_id']!=rows[i]['content_id'],'nonself cross-content donor')
                w[i]=old[donor];donor_rows[i]=donor
            require(torch.equal(old[ids].sort().values,w[ids].sort().values),'exact multiplier multiset')
            cell_info.append(dict(class_id=label,source_deployment=deployment,parents=len(ids),derived_seed=derived,multiplier_multiset_preserved=True,ESS_before=float(q[ids].sum().square()/q[ids].square().sum()),ESS_after=float((q[ids]*w[ids]).sum().square()/(q[ids]*w[ids]).square().sum())))
        scaled=torch.zeros_like(w);u=torch.zeros_like(w);valid=torch.ones_like(w,dtype=torch.bool);raw=None
    else:
        raw=scoring['scores'][family];valid=scoring['valid'][family]
        require(raw.shape==valid.shape==(n,) and raw.device==mass.device and raw.dtype==torch.float64 and valid.dtype==torch.bool and torch.isfinite(raw).all(),'finite registered raw score/valid mask')
        w=torch.ones_like(raw);scaled=torch.zeros_like(raw);u=torch.zeros_like(raw);cell_info=[]
        for (label,deployment),ids in sorted(cells(rows).items()):
            index=torch.tensor(ids,device=mass.device,dtype=torch.long);pi=q[index]/q[index].sum()
            usable=bool(valid[index].all());mean=(pi*raw[index]).sum();std=torch.sqrt((pi*(raw[index]-mean).square()).sum())
            z=torch.zeros_like(pi) if not usable or float(std)<STD_THRESHOLD else (raw[index]-mean)/std
            value=torch.tanh(float(psi)*z);center=(pi*value).sum();wi=1+KAPPA*(value-center)/(1+center.abs())
            require(abs(float((pi*wi).sum())-1)<1e-12,'weighted mean1')
            w[index]=wi;scaled[index]=z;u[index]=value
            cell_info.append(dict(class_id=label,source_deployment=deployment,parents=len(ids),undefined_parents=int((~valid[index]).sum()),undefined_cell_uniform=not usable,constant_score=usable and float(std)<STD_THRESHOLD,score_mean=float(mean) if usable else None,score_std=float(std) if usable else None,weighted_multiplier_mean=float((pi*wi).sum()),ESS_before=float(q[index].sum().square()/q[index].square().sum()),ESS_after=float((q[index]*wi).sum().square()/(q[index]*wi).square().sum())))
    alias=bool(torch.equal(w,torch.ones_like(w)))
    if alias:changed=data
    else:
        new_mass=mass.clone()
        for i,r in enumerate(rows):new_mass[r['native_lp_rows']]=mass[r['native_lp_rows']]*w[i]
        changed=dict(data,mass=new_mass)
        for key in ('training_fingerprint','native_t_fingerprint','fingerprint','mathematical_context','context'):changed.pop(key,None)
    quality=_quality(scope,data,changed,rows,w)
    parents=[]
    for i,r in enumerate(rows):
        v=dict(r,raw_score=float(raw[i]) if raw is not None and valid[i] else None,standardized_score=float(scaled[i]),u=float(u[i]),multiplier=float(w[i]),original_parent_mass=float(q[i]))
        if family=='GS':v.update(donor_pre_visit_token=rows[donor_rows[i]]['pre_visit_token'],donor_content_id=rows[donor_rows[i]]['content_id'],repetition_aligned=True)
        parents.append(v)
    return changed,dict(passed=True,version='GDA1-parent-policy-v1',scope_id=scope['id'],family=family,psi=psi,parent_count=n,views_per_parent=8,uniform_exact_alias=alias,kappa_w=KAPPA,std_threshold=STD_THRESHOLD,parent_rows=parents,cells=cell_info,quality=quality,score_is_oof=False,teacher='original frozen S4',new_policy_selection=False if family=='GS' else None,selected_psi_inherited_from='GP' if family=='GS' else None,seed=PERMUTATION_SEED if family=='GS' else None,new_training=0,query_reads=0,H_reads=0)
