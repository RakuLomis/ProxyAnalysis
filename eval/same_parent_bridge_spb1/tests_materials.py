"""SPB1 synthetic-only material acceptance; no files, models or training."""
from __future__ import annotations

import copy
import time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

try:
    from . import materials
except ImportError:
    import materials


def require(value,message):
    if not bool(value):raise AssertionError('SPB1 synthetic '+message)


def close(value,expected,message):
    if isinstance(value,torch.Tensor):value=value.detach().cpu().numpy()
    if isinstance(expected,torch.Tensor):expected=expected.detach().cpu().numpy()
    value,expected=np.asarray(value,float),np.asarray(expected,float)
    error=float(np.max(np.abs(value-expected)))
    require(error<=1e-10*max(1.,float(np.max(np.abs(expected)))),message+': '+str(error))
    return error


def numpy_moments(x,mass,parents):
    x=np.asarray(x,float);w=np.asarray(mass,float);w=w/w.sum();parents=np.asarray(parents)
    mean=np.sum(w[:,None]*x,0);total=np.zeros((x.shape[1],x.shape[1]));between=np.zeros_like(total);within=np.zeros_like(total)
    for parent in sorted(set(parents)):
        ix=np.flatnonzero(parents==parent);p=w[ix].sum();mu=np.sum(w[ix,None]*x[ix],0)/p
        between+=p*np.outer(mu-mean,mu-mean)
        for j in ix:within+=w[j]*np.outer(x[j]-mu,x[j]-mu)
    for j in range(len(x)):total+=w[j]*np.outer(x[j]-mean,x[j]-mean)
    return dict(mean=mean,total=total,between=between,within=within)


def fixture(device='cuda'):
    rng=np.random.default_rng(2026103001)
    def tensor(value,dtype=torch.float64):return torch.as_tensor(value,device=device,dtype=dtype)
    task=dict(id='source/SPB1-synthetic',kind='source',sources=['src-A','src-B'],missing=[0,1],
              U_contents=['U%d-c%d'%(y,c) for y in (0,1) for c in range(3)],
              C_contents=['C%d-c%d'%(y,c) for y in (2,3,4,5) for c in range(3)],
              validation_contents=['held%d'%i for i in range(6)])
    task['train_contents']=task['C_contents']+task['U_contents']
    cy=np.repeat(np.arange(2,6),12);cx=rng.normal(size=(48,167))
    rows=[];ru=[]
    for label in (0,1):
        for dep in task['sources']:
            for content in ['U%d-c%d'%(label,c) for c in range(3)]:
                for repetition in range(1,5):
                    rid=48+len(rows);parent='%s-%s-r%d'%(dep,content,repetition)
                    rows.append(dict(generated_parent_token=parent,rr_row_index=rid,class_id=label,
                                     source_deployment=dep,content_id=content,repetition=repetition,
                                     source_task_id=task['id']))
                    ru.append(rng.normal(size=167)+label*.4)
    ru=np.asarray(ru);ry=np.r_[cy,[row['class_id'] for row in rows]]
    rr=dict(x=tensor(np.r_[cx,ru]),y=tensor(ry,torch.long),
            mass=tensor(np.r_[np.full(48,1/72),np.full(48,1/144)]))
    datasets={'RR':rr}
    for kind,name in [('p','SRC-RP0'),('g','SRC-RG0')]:
        view=ru[:,None,:]+rng.normal(size=(48,8,167))*(.7 if kind=='p' else 1.2)
        for label in (0,1):
            take=np.asarray([row['class_id']==label for row in rows])
            view[take]+=ru[take].mean(0)-view[take].mean((0,1))
        entries=[];values=[];labels=[]
        for i,row in enumerate(rows):
            for v in range(8):
                entries.append(dict(row_index=48+len(entries),slot_type='generated-source-U',
                    source_task_id=task['id'],parent_token=row['generated_parent_token'],
                    source_deployment=row['source_deployment'],content_id=row['content_id'],
                    class_id=row['class_id'],view=v))
                values.append(view[i,v]);labels.append(row['class_id'])
        permutation=rng.permutation(384);values=np.asarray(values)[permutation];labels=np.asarray(labels)[permutation]
        entries=[entries[int(j)] for j in permutation]
        for index,entry in enumerate(entries,48):entry['row_index']=index
        for row in rows:
            index_by_view={e['view']:i+48 for i,e in enumerate(entries) if e['parent_token']==row['generated_parent_token']}
            row[kind+'_view_rows']=[index_by_view[v] for v in range(8)]
        datasets[name]=dict(x=tensor(np.r_[cx,values]),y=tensor(np.r_[cy,labels],torch.long),
            mass=tensor(np.r_[np.full(48,1/72),np.full(384,1/1152)]),
            members=[dict(row_index=i,slot_type='real-C',class_id=int(cy[i])) for i in range(48)]+entries)
    for row in rows:
        donor=next(r for r in rows if r['source_deployment']==row['source_deployment']
                   and r['content_id']==row['content_id'] and r['repetition']==row['repetition']%4+1)
        row['rep_donor_rr_row_index']=donor['rr_row_index']
    datasets['S']=dict(x=tensor(rng.normal(size=(336,167))),y=tensor(np.repeat(np.arange(6),56),torch.long),
                       mass=tensor(np.full(336,1/336)))
    bridge=pd.DataFrame(rows).iloc[rng.permutation(48)].reset_index(drop=True)
    return task,datasets,bridge


def _run_impl(cuda=True):
    started=time.perf_counter();require(not cuda or torch.cuda.is_available(),'CUDA available')
    if not cuda:
        # Core moments/endpoint/Jensen functions support CPU; production build
        # remains strictly CUDA and is never weakened for synthetic convenience.
        rng=np.random.default_rng(2026103002);x=torch.tensor(rng.normal(size=(12,5)),dtype=torch.float64)
        mass=torch.tensor(rng.uniform(.1,2.,12),dtype=torch.float64);parents=['p%d'%(i//3) for i in range(12)]
        actual=materials.weighted_moments(x,mass,parents);ref=numpy_moments(x.numpy(),mass.numpy(),parents)
        errors=[close(actual[key],ref[key],'CPU weighted NumPy '+key) for key in ref]
        require(materials.convex_blend(x,x+1,0) is x,'beta0 exact real alias')
        gen=x+1;require(materials.convex_blend(x,gen,1) is gen,'beta1 exact generated alias')
        return dict(passed=True,synthetic_only=True,device='cpu',max_error=max(errors),
                    deterministic_algorithms=True,
                    production_build_requires_CUDA=True,no_data_reads=True,no_training=True,
                    seconds=time.perf_counter()-started)
    task,data,bridge=fixture('cuda');original={name:{key:value[key].clone() for key in ('x','y','mass')} for name,value in data.items()}
    actual=materials.build(task,data,bridge);require(set(actual['datasets'])==set(materials.NEW_MATERIALS),'four fixed materials')
    errors=[];rr=data['RR']
    for name,source,key,rep in [('BP','SRC-RP0','p_view_rows',False),('BG','SRC-RG0','g_view_rows',False),
                                 ('BP-REP','SRC-RP0','p_view_rows',True)]:
        expected=data[source]['x'].cpu().numpy().copy()
        for row in bridge.to_dict('records'):
            rid=int(row['rep_donor_rr_row_index'] if rep else row['rr_row_index'])
            ix=np.asarray(row[key],int)
            expected[ix]=.5*rr['x'][rid].cpu().numpy()+.5*expected[ix]
        errors.append(close(actual['datasets'][name]['x'],expected,name+' independent bridge arithmetic'))
        current=actual['datasets'][name]
        for label in task['missing']:
            take=(current['y']==label).nonzero().flatten().cpu().tolist()
            parents=[current['members'][i]['parent_token'] for i in take]
            mom=materials.weighted_moments(current['x'][take],current['mass'][take],parents)
            ref=numpy_moments(expected[take],current['mass'][take].cpu().numpy(),parents)
            for k in ref:errors.append(close(mom[k],ref[k],name+' NumPy '+k))
    reordered=materials.build(task,data,bridge.iloc[::-1].reset_index(drop=True))
    for name in materials.NEW_MATERIALS:
        for key in ('x','y','mass'):
            require(torch.equal(actual['datasets'][name][key],reordered['datasets'][name][key]),
                    'bridge row order has no numerical effect '+name+'/'+key)
    reordered_metadata=dict(data)
    for name in ('SRC-RP0','SRC-RG0'):
        reordered_metadata[name]=dict(data[name],members=list(reversed(data[name]['members'])))
    remapped=materials.build(task,reordered_metadata,bridge)
    for name in materials.NEW_MATERIALS:
        require(torch.equal(remapped['datasets'][name]['x'],actual['datasets'][name]['x']),
                'metadata transport order has no numerical effect '+name)
    for name,value in data.items():
        for key in ('x','y','mass'):require(torch.equal(value[key],original[name][key]),'original risk not mutated')
    # Exact beta endpoint tensors and the expanded-RR weighted CE objective.
    p=data['SRC-RP0'];anchors=torch.empty_like(p['x'][48:])
    for row in bridge.to_dict('records'):
        ix=torch.as_tensor(row['p_view_rows'],device='cuda')-48
        anchor_rows=rr['x'][int(row['rr_row_index'])].unsqueeze(0).expand(len(ix),anchors.shape[1]).contiguous()
        anchors[ix]=anchor_rows
    require(materials.convex_blend(anchors,p['x'][48:],0) is anchors,'beta0 tensor alias')
    generated=p['x'][48:];require(materials.convex_blend(anchors,generated,1) is generated,'beta1 tensor alias')
    rng=np.random.default_rng(2026103003);weight=torch.tensor(rng.normal(size=(6,167))*.04,device='cuda',dtype=torch.float64)
    bias=torch.tensor(rng.normal(size=6)*.01,device='cuda',dtype=torch.float64)
    def ce(x,y,mass):return (mass*F.cross_entropy(x@weight.T+bias,y,reduction='none')).sum()+.0025*weight.square().sum()
    expanded=torch.cat([p['x'][:48],anchors])
    errors.append(close(ce(expanded,p['y'],p['mass']),ce(rr['x'],rr['y'],rr['mass']),'beta0 expanded RR complete risk'))
    jensen=materials.jensen_diagnostic(anchors@weight.T+bias,generated@weight.T+bias,p['y'][48:],p['mass'][48:])
    # Same fixed affine head: explicit MIX is ordinary risk, not fused input.
    mx=actual['datasets']['MIX-P']
    mix_ce=ce(mx['x'],mx['y'],mx['mass'])
    rce=ce(rr['x'],rr['y'],rr['mass']);pce=ce(p['x'],p['y'],p['mass'])
    errors.append(close(mix_ce,.5*rce+.5*pce,'MIX complete risk half RR half P'))
    rejected=[]
    cases=[]
    bad=bridge.copy(deep=True);bad.loc[0,'source_task_id']='forbidden-task';cases.append(('wrong-task',data,bad))
    bad=bridge.copy(deep=True);bad.loc[0,'rep_donor_rr_row_index']=int(bad.loc[0,'rr_row_index']);cases.append(('REP-self-donor',data,bad))
    bad=bridge.copy(deep=True);bad.at[0,'p_view_rows']=list(bridge.iloc[1].p_view_rows);cases.append(('wrong-parent-views',data,bad))
    broken=dict(data);broken['SRC-RP0']=dict(p,mass=p['mass'].clone());broken['SRC-RP0']['mass'][48]*=2.;cases.append(('changed-mass',broken,bridge))
    for name,ds,b in cases:
        try:materials.build(task,ds,b)
        except RuntimeError:rejected.append(name)
    require(len(rejected)==len(cases),'scope/identity/mass errors rejected')
    torch.cuda.synchronize()
    return dict(passed=True,synthetic_only=True,device='cuda',beta=.5,new_material_rows={k:len(v['x']) for k,v in actual['datasets'].items()},
                deterministic_algorithms=True,
                max_error=max(errors),geometry_max_error=max(r['max_error'] for r in actual['audit']['geometry']),
                Jensen=jensen,rejected_cases=rejected,bridge_order_invariant=True,
                beta_endpoints_exact_alias=True,RR_complete_risk_replayed=True,
                no_data_reads=True,no_training=True,seconds=time.perf_counter()-started)


def run(cuda=True):
    """Exercise the same strict deterministic mode required in production."""
    previous=torch.are_deterministic_algorithms_enabled()
    previous_warn=torch.is_deterministic_algorithms_warn_only_enabled()
    torch.use_deterministic_algorithms(True,warn_only=False)
    try:
        require(torch.are_deterministic_algorithms_enabled(),'strict deterministic production mode')
        return _run_impl(cuda)
    finally:
        torch.use_deterministic_algorithms(previous,warn_only=previous_warn)


if __name__=='__main__':
    import json
    print(json.dumps(dict(cpu=run(False),cuda=run(True)),ensure_ascii=False))
