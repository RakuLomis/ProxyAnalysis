"""Synthetic-only WVI1 intervention/risk acceptance, run inside the budget."""
from __future__ import annotations

import copy
import math
import numpy as np
import torch

import designs
import readouts


def _require(value,message):
    if not bool(value):
        raise AssertionError('WVI1 synthetic '+message)


def _numpy(phi,mass,parent_ids):
    phi=np.asarray(phi,float);mass=np.asarray(mass,float)
    weights=mass/mass.sum();mean=np.sum(phi*weights[:,None],axis=0)
    total=np.zeros((phi.shape[1],phi.shape[1]));between=np.zeros_like(total);within=np.zeros_like(total)
    parents=np.asarray(parent_ids,dtype=object);parent_means=[]
    for p in sorted(set(parent_ids)):
        rows=np.flatnonzero(parents==p);pi=weights[rows].sum();mu=(weights[rows,None]*phi[rows]).sum(0)/pi
        parent_means.append(mu)
        between+=pi*np.outer(mu-mean,mu-mean)
        for row in rows:
            difference=phi[row]-mu
            within+=weights[row]*np.outer(difference,difference)
    for row in range(len(phi)):
        difference=phi[row]-mean
        total+=weights[row]*np.outer(difference,difference)
    return dict(mean=mean,parent_mean=np.asarray(parent_means),total=total,between=between,within=within)


def _close(value,reference,message):
    if isinstance(value,torch.Tensor):
        value=value.detach().cpu().numpy()
    if isinstance(reference,torch.Tensor):
        reference=reference.detach().cpu().numpy()
    value=np.asarray(value,float);reference=np.asarray(reference,float)
    error=float(np.max(np.abs(value-reference)))
    limit=1e-10*max(1.,float(np.max(np.abs(reference))))
    _require(error<=limit,message+' error='+str(error))
    return error


def _fixture(device):
    rng=np.random.default_rng(2026102902)
    task=dict(id='source/wvi1-synthetic',kind='source',missing=[0,1],
              train_contents=[f'C{k}' for k in range(12)]+[f'U{label}-{c}' for label in (0,1) for c in range(3)],
              validation_contents=[f'held{i}' for i in range(6)],
              U_contents=[f'U{label}-{c}' for label in (0,1) for c in range(3)],sources=['src-a','src-b'])
    x=torch.as_tensor(rng.normal(size=(432,167)),device=device,dtype=torch.float64)
    ys=[k for k in range(2,6) for _ in range(12)]
    members=[dict(row_index=i,slot_type='real-C',source_task_id=task['id'],class_id=ys[i]) for i in range(48)]
    for label in (0,1):
        for dep in task['sources']:
            for c in range(3):
                for repeat in range(4):
                    for view in range(8):
                        index=len(members);ys.append(label)
                        parent=f'{dep}-U{label}-{c}-{repeat}'
                        members.append(dict(row_index=index,slot_type='generated-source-U',source_task_id=task['id'],
                            class_id=label,parent_token=parent,visit_token=parent,source_deployment=dep,protocol=dep,
                            content_id=f'U{label}-{c}',view=view,flow_count=5))
    y=torch.as_tensor(ys,device=device,dtype=torch.long)
    mass=torch.cat([torch.full((48,),1/72,device=device,dtype=torch.float64),
                    torch.full((384,),1/1152,device=device,dtype=torch.float64)])
    data=dict(x=x,y=y,mass=mass,members=members)
    basis=dict(version='PSD1-discriminative-RFF-v1',pairs=32,input_dimensions=167,scope_id=task['id'],seedmaps={})
    for seed in designs.SEEDS:
        basis['seedmaps'][str(seed)]=dict(omega=torch.as_tensor(rng.normal(size=(32,167))*.07,device=device,dtype=torch.float64))
    bundle=dict(task_id=task['id'],basis=basis,mu=x.new_zeros(167),scale=x.new_ones(167),datasets={'SRC-RP0':data})
    return task,bundle


def run(cuda=True):
    _require(not cuda or torch.cuda.is_available(),'CUDA required for registered acceptance')
    device=torch.device('cuda' if cuda else 'cpu')
    rng=np.random.default_rng(2026102903);checks=[]
    # General unequal-weight geometry uses independent NumPy references.
    parent=[f'p{i//4}' for i in range(20)]
    latent=rng.normal(size=(20,4));phi_np=np.c_[np.cos(latent),np.sin(latent)]/2.
    mass_np=rng.uniform(.1,2.,20)
    phi=torch.as_tensor(phi_np,device=device,dtype=torch.float64)
    mass=torch.as_tensor(mass_np,device=device,dtype=torch.float64)
    result=designs.transform_class(phi,mass,parent)
    ref=_numpy(phi_np,mass_np,parent);errors=[]
    for key in ('mean','parent_mean','total','between','within'):
        errors.append(_close(result['base'][key],ref[key],'original NumPy '+key))
    for name,alpha in [('W50',.5),('W0',0.)]:
        current=_numpy(result['values'][name].cpu().numpy(),mass_np,parent)
        errors.append(_close(current['parent_mean'],ref['parent_mean'],name+' parent mean'))
        errors.append(_close(current['between'],ref['between'],name+' B'))
        errors.append(_close(current['within'],alpha**2*ref['within'],name+' W'))
    trace=_numpy(result['values']['T50'].cpu().numpy(),mass_np,parent)
    errors.append(_close(np.trace(trace['total']),np.trace(ref['between'])+.25*np.trace(ref['within']),'T50 trace'))
    checks.append(dict(name='weighted-geometry-independent-NumPy',passed=True,max_error=max(errors)))

    perm=rng.permutation(20)
    permuted=designs.transform_class(phi[torch.as_tensor(perm,device=device)],mass[torch.as_tensor(perm,device=device)],
                                      [parent[i] for i in perm])
    error=max(_close(permuted['values'][name],result['values'][name][torch.as_tensor(perm,device=device)],'reorder '+name)
              for name in designs.DESIGNS)
    checks.append(dict(name='parent-and-view-reordering',passed=True,max_error=error))

    constant=phi[:1].expand_as(phi).clone()
    near=designs.transform_class(constant,mass,parent)
    _require(near['near_zero'] and near['gamma']==1. and near['values']['T50'] is constant,'near-zero identity rule')
    _require(near['values']['O'] is constant,'O returns original tensor exact alias')
    checks.append(dict(name='zero-trace-and-exact-O-alias',passed=True,max_error=0.))

    # Convex feature operations need not stay on the unit sphere.  This is
    # expected and must not be hidden by row re-normalization.
    wnorm=result['values']['W50'].square().sum(1)
    _require(float(wnorm.max())<=1.+1e-12 and float((wnorm-1).abs().max())>.01,'off-manifold retained honestly')
    checks.append(dict(name='unit-bound-without-renormalization',passed=True,
                       minimum_squared_norm=float(wnorm.min()),maximum_squared_norm=float(wnorm.max())))

    # Full production-shaped schema includes C48 and original all-six masses.
    if cuda:
        task,bundle=_fixture(device)
        data=bundle['datasets']['SRC-RP0']
        before={k:designs.array_digest(data[k]) for k in ('x','y','mass')}
        built=designs.build(task,bundle,'SRC-RP0',designs.SEEDS[0])
        _require(all(torch.equal(value[:48],built['O'][:48]) for name,value in built.items() if name in designs.DESIGNS),'C byte equality')
        _require(before=={k:designs.array_digest(data[k]) for k in before},'original arrays unchanged')
        _require(all(value.shape==(432,64) for name,value in built.items() if name in designs.DESIGNS),'no M8 row removal')
        checks.append(dict(name='full-C48-U384-design-and-mass-contract',**built['audit']))

        state=dict(weight=torch.as_tensor(rng.normal(size=(6,231))*.08,device=device,dtype=torch.float64),
                   bias=torch.as_tensor(rng.normal(size=6)*.02,device=device,dtype=torch.float64))
        _,gradient,info=readouts.independent_risk(state,data,built['W50'])
        x_np=data['x'].cpu().numpy();hp_np=built['W50'].cpu().numpy();y=data['y'].cpu().numpy();mass=data['mass'].cpu().numpy()
        w=state['weight'].cpu().numpy();bb=state['bias'].cpu().numpy();joined=np.c_[x_np,hp_np]
        logits=joined@w.T+bb;stable=logits-logits.max(1,keepdims=True);probs=np.exp(stable);probs/=probs.sum(1,keepdims=True)
        loss=float(np.sum(mass*(-stable[np.arange(432),y]+np.log(np.exp(stable).sum(1))))+.0025*np.square(w).sum())
        res=(probs-np.eye(6)[y])*mass[:,None];grad=np.c_[res.T@joined+.005*w,res.sum(0)]
        errors=[_close(info['objective'],loss,'NumPy weighted CE/L2'),_close(gradient,grad,'NumPy gradient')]
        checks.append(dict(name='explicit-design-risk-autograd-and-NumPy',passed=True,max_error=max(errors)))
        _,old_gradient,old_info=readouts.independent_risk(state,data,built['O'])
        risk_difference=abs(info['objective']-old_info['objective']);gradient_difference=float((gradient-old_gradient).abs().max())
        _require(risk_difference>1e-6 and gradient_difference>1e-6,'wrong-original-Phi replay detected')
        checks.append(dict(name='changed-Phi-actually-enters-loss-and-gradient',passed=True,
                           objective_difference=risk_difference,gradient_difference=gradient_difference))
        wrong=copy.deepcopy(bundle)
        wrong['datasets']['SRC-RP0']['members'][49]['view']=0
        rejected=False
        try:
            designs.build(task,wrong,'SRC-RP0',designs.SEEDS[0])
        except RuntimeError:
            rejected=True
        _require(rejected,'duplicated/missing-view rejection')
        checks.append(dict(name='incorrect-parent-membership-rejected',passed=True))
    return dict(passed=True,cases=len(checks),checks=checks,device=str(device),dtype='float64',
                production_reads=0,new_fits=0,new_generations=0,
                unchanged_original_numerical_policy=True)
