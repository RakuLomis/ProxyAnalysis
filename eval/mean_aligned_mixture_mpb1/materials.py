"""MPB1 fixed C-risk policy x U-risk mixture, without any I/O or fitting.

All feature rows are supplied in the exact previously frozen classifier
coordinate. 'source-raw' below means S's original source-post branch in that
coordinate; it never means newly decoded packet data. RR retains its original
CORAL and Post_delta values. No source cross-side parent identity is consumed.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F

ARMS=('T-RR','T-P','T-G','F-RR','F-P','F-G','S')
NEW_ARMS=('T-G','F-RR','F-P','F-G')
INPUTS=('RR','S','SRC-RP0','SRC-RG0')
BETA=.5
TOLERANCE=1e-10
MASS_TOLERANCE=1e-12


def require(value,message):
    if not bool(value):raise RuntimeError('MPB1 materials '+message)


def _close(value,expected,message,tolerance=TOLERANCE):
    error=float((value-expected).abs().max())
    require(error<=tolerance*max(1.,float(expected.abs().max())),message+': '+str(error))
    return error


def _quality(data,rows):
    x,y,mass=data['x'],data['y'],data['mass']
    require(isinstance(x,torch.Tensor) and x.shape==(rows,167) and x.is_cuda
            and x.dtype==torch.float64 and bool(torch.isfinite(x).all()),'CUDA64 finite original x167')
    require(y.shape==mass.shape==(rows,) and y.dtype==torch.long and mass.dtype==torch.float64
            and y.device==mass.device==x.device and bool(torch.isfinite(mass).all())
            and bool((mass>0).all()) and bool(((y>=0)&(y<6)).all()),'same-device six-class labels/mass')
    total_error=abs(float(mass.sum())-1)
    class_mass=F.one_hot(y,6).to(mass.dtype).T@mass
    class_error=float((class_mass-1/6).abs().max())
    require(total_error<=MASS_TOLERANCE and class_error<=MASS_TOLERANCE,
            'unit total and six equal class masses')
    return dict(rows=rows,total_mass_error=total_error,class_mass_error=class_error,
                class_mass=class_mass.detach().cpu().tolist())


def _indices(y,missing,invert=False):
    take=torch.isin(y,torch.as_tensor(missing,device=y.device,dtype=y.dtype))
    return ~take if invert else take


def _slice(data,index):
    return dict(x=data['x'][index],y=data['y'][index],mass=data['mass'][index])


def _mean(data,label):
    take=data['y']==int(label);w=data['mass'][take]
    require(bool(take.any()),'nonempty class mean')
    return (w/w.sum())@data['x'][take]


def _exact(a,b,message):
    require(all(torch.equal(a[key],b[key]) for key in ('x','y','mass')),message)


def _metadata(task,source,source_rows,slot,offset):
    # Slot metadata contains source row indices only and is not a numerical
    # feature. It does not manufacture source-pre/source-post identity pairs.
    return [dict(row_index=offset+j,source_task_id=task['id'],slot_type=slot,
                 source_material=source,source_row_index=int(i)) for j,i in enumerate(source_rows)]


def _join(task,c,u,c_name,u_name,c_rows,u_parts):
    members=_metadata(task,c_name,c_rows,'C-'+c_name,0)
    for source,indices,slot in u_parts:
        members.extend(_metadata(task,source,indices,slot,len(members)))
    result={key:torch.cat([c[key],u[key]]) for key in ('x','y','mass')}
    require(len(members)==len(result['x']),'complete risk member positions')
    result['members']=members
    return result


@torch.no_grad()
def build(task,datasets):
    """Seven predeclared risks; original RR and S objects remain exact aliases."""
    require(set(INPUTS)<=set(datasets),'complete original training material inputs')
    require(task['kind']=='source' and len(task['sources'])==2 and len(task['missing'])==2
            and len(set(map(int,task['missing'])))==2,'registered source two-business mask')
    missing=tuple(map(int,task['missing']));covered=tuple(i for i in range(6) if i not in missing)
    require(all(0<=value<6 for value in missing) and len(task['train_contents'])==18
            and len(task['U_contents'])==6 and set(task['U_contents'])<=set(task['train_contents'])
            and not set(task['train_contents'])&set(task['validation_contents']),
            'source-only training scope excluding query contents')
    original_quality={name:_quality(datasets[name],n) for name,n in
                      [('RR',96),('S',336),('SRC-RP0',432),('SRC-RG0',432)]}
    rr,strong,p,g=(datasets[name] for name in INPUTS)
    require(all(data['x'].device==rr['x'].device for data in (strong,p,g)),'single original coordinate device')
    require(torch.equal(strong['y'][:144],strong['y'][144:288]),'S source main/CORAL row-label correspondence')
    require(not bool(_indices(rr['y'][:48],missing).any()) and bool(_indices(rr['y'][48:],missing).all()),
            'RR original C48 followed by U48')
    thin=_slice(rr,slice(0,48));real_u=_slice(rr,slice(48,96))
    _close(thin['mass'],thin['mass'].new_full((48,),1/72),'thin target C mass',MASS_TOLERANCE)
    _close(real_u['mass'],real_u['mass'].new_full((48,),1/144),'RR U mass',MASS_TOLERANCE)
    for generated in (p,g):
        _exact(_slice(generated,slice(0,48)),thin,'identical thin C across P/G/RR')
        require(bool(_indices(generated['y'][48:],missing).all()),'generated suffix contains only legal source-U')
        _close(generated['mass'][48:],generated['mass'].new_full((384,),1/1152),
               'original generated-U view mass',MASS_TOLERANCE)
    # Verify the exact existing S C policy, including absolute block positions.
    c_indices=torch.nonzero(_indices(strong['y'],missing,invert=True),as_tuple=False).flatten()
    require(len(c_indices)==240,'S original full C is exactly 240 rows')
    full=_slice(strong,c_indices)
    crows=c_indices.detach().cpu().tolist()
    parts={}
    part_rows={}
    for name,start,stop,expected_count,expected_mass in [
        ('source-raw',0,144,96,1/576),('source-CORAL',144,288,96,1/576),('target-C',288,336,48,1/144)]:
        index=torch.nonzero(_indices(strong['y'][start:stop],missing,invert=True),as_tuple=False).flatten()+start
        require(len(index)==expected_count,'S C '+name+' complete block support')
        value=_slice(strong,index)
        _close(value['mass'],value['mass'].new_full((expected_count,),expected_mass),
               'S original C '+name+' mass',MASS_TOLERANCE)
        parts[name]=value;part_rows[name]=index.detach().cpu().tolist()
    target=parts['target-C']
    require(torch.equal(target['x'],thin['x']) and torch.equal(target['y'],thin['y']),
            'S target-C and RR target-C feature/label identity')
    _close(target['mass']*2,thin['mass'],'thin/full target-C exact half quality',MASS_TOLERANCE)
    for label in covered:
        require(int((parts['source-raw']['y']==label).sum())==24
                and int((parts['source-CORAL']['y']==label).sum())==24
                and int((target['y']==label).sum())==12,'C class source24/CORAL24/target12 support')
    for label in missing:
        require(int((real_u['y']==label).sum())==24 and int((p['y'][48:]==label).sum())==192
                and int((g['y'][48:]==label).sum())==192,'U class 24 RR parents and 192 frozen views')
    u={'RR':real_u}
    u_parts={'RR':[('RR',list(range(48,96)),'real-source-U-RR')]}
    u_mean_rows=[]
    for name,source in [('P',p),('G',g)]:
        u[name]=dict(x=torch.cat([real_u['x'],source['x'][48:]]),
                     y=torch.cat([real_u['y'],source['y'][48:]]),
                     mass=torch.cat([.5*real_u['mass'],.5*source['mass'][48:]]))
        u_parts[name]=[('RR',list(range(48,96)),'real-source-U-RR'),
                       ('SRC-RP0' if name=='P' else 'SRC-RG0',list(range(48,432)),'generated-source-U')]
        _close(u[name]['mass'][:48],u[name]['mass'].new_full((48,),1/288),'mixture real-U mass',MASS_TOLERANCE)
        _close(u[name]['mass'][48:],u[name]['mass'].new_full((384,),1/2304),'mixture generated-U mass',MASS_TOLERANCE)
        for label in missing:
            rmean=_mean(real_u,label);gmean=_mean(_slice(source,slice(48,432)),label);mmean=_mean(u[name],label)
            error=_close(gmean,rmean,'frozen generated U retains original RR class location')
            mix_error=_close(mmean,rmean,'ordinary risk mixture retains RR U class location')
            u_mean_rows.append(dict(kind=name,class_id=label,RR_mean=rmean.detach().cpu().tolist(),
                                   generated_mean=gmean.detach().cpu().tolist(),mixture_mean=mmean.detach().cpu().tolist(),
                                   generated_RR_mean_error=error,mixture_RR_mean_error=mix_error))
    result={'T-RR':rr,'S':strong}
    for policy,cv,source,cix in [('T',thin,'RR',list(range(48))),('F',full,'S',crows)]:
        for kind in ('RR','P','G'):
            name=policy+'-'+kind
            if name=='T-RR':continue
            result[name]=_join(task,cv,u[kind],source,kind,cix,u_parts[kind])
    result={name:result[name] for name in ARMS}
    expected_rows={'T-RR':96,'T-P':480,'T-G':480,'F-RR':288,'F-P':672,'F-G':672,'S':336}
    qualities={name:_quality(result[name],expected_rows[name]) for name in ARMS}
    require(result['T-RR'] is rr and result['S'] is strong,'exact unchanged RR/S dictionary aliases')
    for kind in ('RR','P','G'):
        _exact(_slice(result['T-'+kind],slice(48,None)),_slice(result['F-'+kind],slice(240,None)),
               'U column bytes invariant across thin/full C policies')
    for policy,count in [('T',48),('F',240)]:
        reference=_slice(result[policy+'-RR'],slice(0,count))
        for kind in ('P','G'):
            _exact(_slice(result[policy+'-'+kind],slice(0,count)),reference,
                   'same C bytes and masses for three U choices')
    c_mean_rows=[]
    for label in covered:
        target_mean=_mean(thin,label);raw_mean=_mean(parts['source-raw'],label);coral_mean=_mean(parts['source-CORAL'],label)
        full_mean=_mean(full,label);expected=.25*raw_mean+.25*coral_mean+.5*target_mean
        error=_close(full_mean,expected,'full-C .25/.25/.5 within-class mean identity')
        shift=full_mean-target_mean
        component=[]
        for name,value in parts.items():
            take=value['y']==label
            component_mean=_mean(value,label)
            component_shift=component_mean-target_mean
            component.append(dict(source=name,rows=int(take.sum()),class_mass=float(value['mass'][take].sum()),
                                  class_normalized_share=.5 if name=='target-C' else .25,
                                  mean=component_mean.detach().cpu().tolist(),
                                  minus_target=component_shift.detach().cpu().tolist(),
                                  minus_target_RMS=float(component_shift.square().mean().sqrt()),
                                  minus_target_norm=float(component_shift.norm())))
        c_mean_rows.append(dict(class_id=label,coordinate='original-standardized',thin_mean=target_mean.detach().cpu().tolist(),
                               full_mean=full_mean.detach().cpu().tolist(),full_minus_thin=shift.detach().cpu().tolist(),
                               full_minus_thin_RMS=float(shift.square().mean().sqrt()),
                               full_minus_thin_norm=float(shift.norm()),mixture_identity_error=error,components=component))
    audit=dict(passed=True,version='MPB1-fixed-C-policy-ordinary-half-risk-v1',source_task_id=task['id'],
               beta=.5,arms=list(ARMS),new_arms=list(NEW_ARMS),rows=expected_rows,
               original_quality=original_quality,quality=qualities,
               full_C_rows=240,full_C_source_raw=96,full_C_source_CORAL=96,full_C_target=48,
               C_class_means=c_mean_rows,U_class_means=u_mean_rows,
               C_bytes_identical_within_policy=True,U_bytes_identical_across_C_policy=True,
               source_R_definition='exact frozen RR suffix including original Post_delta',
               thin_RR_exact_alias=True,S_exact_alias=True,no_new_parent_identity=True,
               no_coordinate_refit=True,no_new_generation=True,no_training=True,no_query_reads=True,
               explanation='full C replaces half target-C quality with existing source-C branches; not appending quality')
    return dict(datasets=result,audit=audit)
