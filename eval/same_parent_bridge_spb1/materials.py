"""SPB1 fixed-beta source-post/material fusion, pure CUDA64 mathematics.

No file readers, models, query values, generators, optimizers or inferred source
identities. The caller must authenticate the supplied source-only visit bridge.
R is the exact existing RR coordinate, including CORAL and its saved delta.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

BETA = .5
M = 8
TOLERANCE = 1e-10
MASS_TOLERANCE = 1e-12
NEW_MATERIALS = ('BP', 'BG', 'BP-REP', 'MIX-P')
SOURCE_MATERIALS = ('RR', 'S', 'SRC-RP0', 'SRC-RG0')
BRIDGE_COLUMNS = ('generated_parent_token','rr_row_index','rep_donor_rr_row_index',
                  'p_view_rows','g_view_rows','class_id','source_deployment',
                  'content_id','repetition','source_task_id')


def require(value, message):
    if not bool(value):
        raise RuntimeError('SPB1 materials ' + message)


def _error(value, reference):
    return float((value-reference).abs().max())


def _close(value, reference, message, tolerance=TOLERANCE):
    error = _error(value, reference)
    require(error <= tolerance*max(1.,float(reference.abs().max())), message + ': ' + str(error))
    return error


def _quality(data, expected_rows):
    x, y, mass = data['x'], data['y'], data['mass']
    require(isinstance(x,torch.Tensor) and x.shape==(expected_rows,167) and x.is_cuda
            and x.dtype==torch.float64 and bool(torch.isfinite(x).all()), 'CUDA64 original x167')
    require(y.shape==mass.shape==(expected_rows,) and y.device==mass.device==x.device
            and y.dtype==torch.long and mass.dtype==torch.float64
            and bool(torch.isfinite(mass).all()) and bool((mass>0).all())
            and bool(((y>=0)&(y<6)).all()), 'six-class labels and finite positive original masses')
    total_error=abs(float(mass.sum())-1.)
    class_error=float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())
    require(total_error<=MASS_TOLERANCE and class_error<=MASS_TOLERANCE,
            'unit total and six equal class masses')
    return dict(rows=expected_rows,total_mass_error=total_error,class_mass_error=class_error)


def _ordered_members(data):
    """Metadata transport order is not a numerical feature-row identity."""
    rows=data['members']
    require(len(rows)==432 and all('row_index' in row for row in rows),
            'original complete members carry explicit row coordinates')
    mapping={int(row['row_index']):row for row in rows}
    require(len(mapping)==432 and set(mapping)==set(range(432)),
            'complete unique member row coordinates')
    return [mapping[index] for index in range(432)]


@torch.no_grad()
def convex_blend(real_rows, generated_rows, beta=BETA):
    """Matched numerical rows; beta=0/1 return the original exact tensor."""
    beta=float(beta)
    require(math.isfinite(beta) and 0.<=beta<=1., 'bounded finite diagnostic beta')
    require(real_rows.shape==generated_rows.shape and real_rows.ndim==2
            and real_rows.dtype==generated_rows.dtype==torch.float64
            and real_rows.device==generated_rows.device
            and bool(torch.isfinite(real_rows).all()) and bool(torch.isfinite(generated_rows).all()),
            'same-coordinate finite matched rows')
    if beta==0.: return real_rows
    if beta==1.: return generated_rows
    return (1.-beta)*real_rows+beta*generated_rows


@torch.no_grad()
def weighted_moments(x,mass,parents):
    """Finite empirical population B/W decomposition, without Bessel terms."""
    require(x.ndim==2 and len(x)>0 and mass.shape==(len(x),) and len(parents)==len(x)
            and x.dtype==mass.dtype==torch.float64 and x.device==mass.device,
            'weighted-moment arrays')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
            and bool((mass>0).all()), 'finite positive moment inputs')
    parents=list(map(str,parents));ordered=sorted(set(parents))
    require(all(ordered), 'nonempty parent keys')
    lookup={key:index for index,key in enumerate(ordered)}
    codes=torch.as_tensor([lookup[key] for key in parents],device=x.device,dtype=torch.long)
    membership=F.one_hot(codes,len(ordered)).T.to(x.dtype)
    w=mass/mass.sum();pmass=membership@w
    pm=(membership@(w[:,None]*x))/pmass[:,None]
    mean=w@x;prow=pm[codes]
    d=x-mean;db=pm-mean;dw=x-prow
    total=d.T@(w[:,None]*d)
    between=db.T@(pmass[:,None]*db)
    within=dw.T@(w[:,None]*dw)
    error=_close(total,between+within,'population T=B+W')
    return dict(mean=mean,total=total,between=between,within=within,parent_rows=prow,
                parent_mean=pm,parent_mass=pmass,normalized_mass=w,parent_ids=ordered,
                T_T=float(total.trace()),T_B=float(between.trace()),T_W=float(within.trace()),
                reconstruction_error=error)


def _bridge(task,datasets,bridge):
    require(task['kind']=='source' and len(task['sources'])==2
            and len(task['missing'])==2 and len(set(task['missing']))==2,
            'fixed two-source/two-U task')
    require(len(task['train_contents'])==18 and len(task['U_contents'])==6
            and set(task['U_contents'])<=set(task['train_contents'])
            and not set(task['train_contents'])&set(task['validation_contents']),
            'source training scope excludes held content')
    require(isinstance(bridge,pd.DataFrame) and len(bridge)==48
            and set(BRIDGE_COLUMNS)<=set(bridge.columns), 'certified forty-eight-parent bridge schema')
    require(bridge.generated_parent_token.astype(str).nunique()==48
            and set(bridge.source_task_id)=={task['id']}
            and set(bridge.source_deployment)==set(task['sources'])
            and set(bridge.content_id)==set(task['U_contents'])
            and set(map(int,bridge.class_id))==set(map(int,task['missing'])),
            'source-only bridge identity and complete U coverage')
    rr=datasets['RR']
    require(set(map(int,bridge.rr_row_index))==set(range(48,96))
            and set(map(int,bridge.rep_donor_rr_row_index))==set(range(48,96)),
            'RR original suffix and donor permutation bijection')
    require(bridge.rr_row_index.nunique()==bridge.rep_donor_rr_row_index.nunique()==48,
            'one-to-one actual and donor anchors')
    by_rr={int(row['rr_row_index']):row for row in bridge.to_dict('records')}
    rows=bridge.to_dict('records');seen={'p_view_rows':[],'g_view_rows':[]}
    member_maps={name:_ordered_members(datasets[name]) for name in ('SRC-RP0','SRC-RG0')}
    for row in rows:
        rid=int(row['rr_row_index']);donor=by_rr[int(row['rep_donor_rr_row_index'])]
        require(int(row['repetition']) in (1,2,3,4)
                and int(donor['repetition'])==int(row['repetition'])%4+1
                and rid!=int(row['rep_donor_rr_row_index']), 'fixed nonself 1->2->3->4->1 repetition cycle')
        require(all(donor[key]==row[key] for key in ('source_deployment','content_id','class_id')),
                'REP donor preserves same source deployment/content/business')
        label=int(row['class_id'])
        require(int(rr['y'][rid])==label, 'actual RR class agrees with generated parent')
        for material,key in [('SRC-RP0','p_view_rows'),('SRC-RG0','g_view_rows')]:
            indices=list(map(int,row[key]));data=datasets[material]
            require(len(indices)==8 and len(set(indices))==8
                    and all(48<=index<432 for index in indices), 'complete original M8 view indices')
            require(len(data['members'])==432, 'original complete C48/U384 members')
            for view,index in enumerate(indices):
                member=member_maps[material][index]
                require(int(data['y'][index])==label and int(member['class_id'])==label
                        and str(member['parent_token'])==str(row['generated_parent_token'])
                        and int(member['view'])==view
                        and member['source_deployment']==row['source_deployment']
                        and member['content_id']==row['content_id']
                        and member['source_task_id']==task['id']
                        and member['slot_type']=='generated-source-U',
                        'exact original source parent/view/member mapping')
            seen[key].extend(indices)
    for key,values in seen.items():
        require(len(values)==len(set(values))==384 and set(values)==set(range(48,432)),
                'each complete original generated-U row appears once: '+key)
    support=bridge.groupby(['source_deployment','content_id'],sort=True)
    require(len(support)==12 and all(len(group)==4 and set(map(int,group.repetition))=={1,2,3,4}
                                   and group.class_id.nunique()==1 for _,group in support),
            'twelve source-content groups with four authentic repeats')
    return rows


def _aligned(rows,rr,material,key,rep=False):
    output=torch.empty_like(material['x'][48:]);parents=['']*384
    for row in rows:
        anchor=int(row['rep_donor_rr_row_index'] if rep else row['rr_row_index'])
        indices=list(map(int,row[key]));ix=torch.as_tensor(indices,device=output.device,dtype=torch.long)-48
        # CUDA's deterministic indexed-copy path must receive the exact slice
        # shape; implicit (167,) -> (8,167) broadcast can trigger an internal
        # indexing assertion. Materialize the identical repeated anchor rows.
        anchor_rows=rr['x'][anchor].unsqueeze(0).expand(len(indices),output.shape[1]).contiguous()
        output[ix]=anchor_rows
        for index in indices:parents[index-48]=str(row['generated_parent_token'])
    require(all(parents),'complete aligned anchor assignment')
    return output,parents


@torch.no_grad()
def _geometry(name,generated,real_aligned,new_data,parents,rr,missing):
    records=[]
    for label in sorted(map(int,missing)):
        ix=torch.nonzero(generated['y'][48:]==label,as_tuple=False).flatten()
        pg=generated['x'][48:][ix];ra=real_aligned[ix];mass=generated['mass'][48:][ix]
        pids=[parents[int(index)] for index in ix.detach().cpu().tolist()]
        p=weighted_moments(pg,mass,pids);r=weighted_moments(ra,mass,pids)
        b=weighted_moments(new_data['x'][48:][ix],mass,pids)
        cross=(ra-r['mean']).T@(p['normalized_mass'][:,None]*(p['parent_rows']-p['mean']))
        expected_B=.25*r['total']+.25*p['between']+.25*(cross+cross.T)
        expected_W=.25*p['within']
        errors=dict(mean=_close(b['mean'],.5*(r['mean']+p['mean']),name+' class mean'),
                    between=_close(b['between'],expected_B,name+' B with cross-covariance'),
                    within=_close(b['within'],expected_W,name+' quarter W'),
                    total=_close(b['total'],expected_B+expected_W,name+' full covariance'))
        take=rr['y']==label;w=rr['mass'][take];rr_mean=(w/w.sum())@rr['x'][take]
        errors['RR_class_mean']=_close(b['mean'],rr_mean,name+' original RR class location')
        records.append(dict(material=name,class_id=label,beta=.5,T_T=b['T_T'],T_B=b['T_B'],T_W=b['T_W'],
                            original_P_T=p['T_T'],original_R_T=r['T_T'],
                            cross_covariance_trace=float(cross.trace()),
                            cross_covariance_frobenius=float(torch.linalg.matrix_norm(cross,ord='fro')),
                            mean_error=errors['mean'],between_covariance_error=errors['between'],
                            within_covariance_error=errors['within'],RR_class_mean_error=errors['RR_class_mean'],
                            max_error=max(errors.values()),finite_M_empirical=True))
    return records


def _members(source,rows,name):
    result=[dict(row) for row in _ordered_members(source)]
    key='g_view_rows' if name=='BG' else 'p_view_rows'
    for row in rows:
        actual=int(row['rr_row_index']);anchor=int(row['rep_donor_rr_row_index']) if name=='BP-REP' else actual
        for index in map(int,row[key]):
            result[index].update(row_index=index,bridge_material=name,rr_row_index=anchor,
                                 actual_parent_rr_row_index=actual,bridge_beta=.5)
    return result


@torch.no_grad()
def jensen_diagnostic(real_logits,generated_logits,labels,mass,beta=.5):
    """Fixed affine-head diagnostic only; lower middle CE is not task evidence."""
    require(real_logits.shape==generated_logits.shape==(len(labels),6)
            and labels.shape==mass.shape==(len(labels),), 'six-class fixed logit diagnostic')
    middle=convex_blend(real_logits,generated_logits,beta)
    w=mass/mass.sum()
    ce_mid=-(w*middle.log_softmax(1)[torch.arange(len(labels),device=labels.device),labels]).sum()
    ce_real=-(w*real_logits.log_softmax(1)[torch.arange(len(labels),device=labels.device),labels]).sum()
    ce_gen=-(w*generated_logits.log_softmax(1)[torch.arange(len(labels),device=labels.device),labels]).sum()
    mixed=(1-float(beta))*ce_real+float(beta)*ce_gen
    require(float(ce_mid-mixed)<=TOLERANCE*max(1.,abs(float(mixed))), 'convex CE Jensen inequality')
    return dict(midpoint_CE=float(ce_mid),mixture_CE=float(mixed),Jensen_gap=float(mixed-ce_mid),
                fixed_head_only=True,not_business_efficacy=True)


@torch.no_grad()
def build(task,datasets,bridge):
    """Build four fixed-beta risks; never alter original frozen data arrays."""
    require(set(SOURCE_MATERIALS)<=set(datasets),'four original source material risks')
    originals={name:_quality(datasets[name],rows) for name,rows in
               [('RR',96),('S',336),('SRC-RP0',432),('SRC-RG0',432)]}
    rr=datasets['RR'];p=datasets['SRC-RP0'];g=datasets['SRC-RG0']
    for data in (p,g):
        require(data['x'].device==rr['x'].device,'shared CUDA coordinate device')
        require(torch.equal(data['x'][:48],rr['x'][:48]) and torch.equal(data['y'][:48],rr['y'][:48])
                and torch.equal(data['mass'][:48],rr['mass'][:48]),'exact common original C48 slots')
        require(bool((data['mass'][:48]-1/72).abs().max()<=MASS_TOLERANCE)
                and bool((data['mass'][48:]-1/1152).abs().max()<=MASS_TOLERANCE),
                'original C and generated-U weights')
    require(bool((rr['mass'][48:]-1/144).abs().max()<=MASS_TOLERANCE),'original RR U father mass')
    rows=_bridge(task,datasets,bridge)
    result={};geometry=[];aligned={}
    for name,material,key,rep in [('BP',p,'p_view_rows',False),('BG',g,'g_view_rows',False),
                                  ('BP-REP',p,'p_view_rows',True)]:
        anchors,parents=_aligned(rows,rr,material,key,rep=rep)
        aligned[name]=(anchors,parents)
        x=torch.cat([material['x'][:48],convex_blend(anchors,material['x'][48:],BETA)])
        data=dict(x=x,y=material['y'],mass=material['mass'],members=_members(material,rows,name))
        require(torch.equal(x[:48],rr['x'][:48]),name+' real C bytes unchanged')
        _quality(data,432);result[name]=data
        geometry.extend(_geometry(name,material,anchors,data,parents,rr,task['missing']))
    rr_rows=torch.arange(48,96,device=rr['x'].device,dtype=torch.long)
    x=torch.cat([rr['x'][:48],rr['x'][rr_rows],p['x'][48:]])
    y=torch.cat([rr['y'][:48],rr['y'][rr_rows],p['y'][48:]])
    mass=torch.cat([rr['mass'][:48],.5*rr['mass'][rr_rows],.5*p['mass'][48:]])
    by_rr={int(row['rr_row_index']):row for row in rows}
    ordered_p_members=_ordered_members(p)
    members=[dict(row,row_index=index,bridge_material='MIX-P') for index,row in enumerate(ordered_p_members[:48])]
    for index in range(48,96):
        row=by_rr[index]
        members.append(dict(row_index=len(members),slot_type='real-source-U-RR',
            parent_token=str(row['generated_parent_token']),source_task_id=task['id'],
            source_deployment=row['source_deployment'],content_id=row['content_id'],
            class_id=int(row['class_id']),rr_row_index=index,view=-1,bridge_material='MIX-P'))
    for row in ordered_p_members[48:]:
        members.append(dict(row,row_index=len(members),bridge_material='MIX-P'))
    result['MIX-P']=dict(x=x,y=y,mass=mass,members=members)
    _quality(result['MIX-P'],480)
    require(len(members)==480 and bool((mass[48:96]-1/288).abs().max()<=MASS_TOLERANCE)
            and bool((mass[96:]-1/2304).abs().max()<=MASS_TOLERANCE),'explicit ordinary-mixture slots and weights')
    mix_diagnostics=[]
    for label in sorted(map(int,task['missing'])):
        take=result['MIX-P']['y']==label;mix=weighted_moments(x[take],mass[take],
                                                              ['mixrow'+str(i) for i in range(int(take.sum()))])
        pi=p['y'][48:]==label;pp=p['x'][48:][pi];ra=aligned['BP'][0][pi];ww=p['mass'][48:][pi]
        pp_parents=[aligned['BP'][1][i] for i in torch.nonzero(pi).flatten().cpu().tolist()]
        pm=weighted_moments(pp,ww,pp_parents)
        rm=weighted_moments(ra,ww,['rrrow'+str(i) for i in range(len(ra))])
        delta=pm['mean']-rm['mean']
        expected=.5*pm['total']+.5*rm['total']+.25*torch.outer(delta,delta)
        covariance_error=_close(mix['total'],expected,'MIX-P marginal covariance')
        bt=result['BP']['x'][48:][pi]
        bm=weighted_moments(bt,ww,['blendrow'+str(i) for i in range(len(bt))])
        d=pp-ra;second=d.T@((ww/ww.sum())[:,None]*d)
        convex_difference_error=_close(mix['total']-bm['total'],.25*second,'mixture minus blend covariance identity')
        mix_diagnostics.append(dict(class_id=label,mean_RR_error=_close(mix['mean'],rm['mean'],'MIX RR class mean'),
                                     total_trace=mix['T_T'],covariance_error=covariance_error,
                                     mixture_minus_blend_covariance_error=convex_difference_error))
    audit=dict(passed=True,version='SPB1-beta-half-original-RR-materials-v1',source_task_id=task['id'],
               beta=.5,bridge_parents=48,REP='same-source-content-repeat-1to2to3to4to1',
               original_material_quality=originals,new_material_rows={name:len(data['x']) for name,data in result.items()},
               geometry=geometry,mixture_geometry=mix_diagnostics,
               C_rows_unchanged=True,labels_and_class_mass_unchanged=True,
               no_generation=True,no_training=True,no_query_reads=True,
               source_R_definition='exact existing RR suffix; no CORAL/delta recomputation',
               parent_identity_authentication='required caller-owned certified source bridge')
    return dict(datasets=result,audit=audit)
