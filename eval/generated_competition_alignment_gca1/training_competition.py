"""Frozen generated-slot competition. No readers, optimizers or persistence.

The conditional wrong-class share r, actual weighted logit-gradient mass a,
and parameter gradients are distinct quantities throughout this module.
"""
from __future__ import annotations

import time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import common as c

ARMS=('K00P','K11P','K11Pperm')
COMBINATIONS=(('self','K00P','K00P'),('self','K11P','K11P'),
              ('self','K11Pperm','K11Pperm'),('commonK00','K11P','K00P'),
              ('commonK00','K11Pperm','K00P'))
BLOCKS={'H96':slice(0,96),'T11':slice(96,107),'Q60':slice(107,167)}
NEAR_TIE_ABS=1e-10


def _norm(v):return dict(norm=float(v.norm()),max_abs=float(v.abs().max()))


def _optional(row,key):
    value=row.get(key)
    return None if value is None or (isinstance(value,float) and np.isnan(value)) else str(value)


def _safe(value,denominator):
    return None if denominator<=0 else float(value)/float(denominator)


def _competition(z,y,mass):
    """Stable softmax over five wrong logits; never divide by 1-p_true."""
    c.require(z.ndim==2 and z.shape[1]==6 and z.dtype==torch.float64
              and bool(torch.isfinite(z).all()),'finite six-class CUDA64 logits')
    wrong=torch.ones_like(z,dtype=torch.bool);wrong.scatter_(1,y[:,None],False)
    excluded=z.masked_fill(~wrong,float('-inf'))
    highest=excluded.argmax(1);prediction=z.argmax(1);correct=prediction.eq(y)
    top=excluded.max(1).values;second=excluded.topk(2,dim=1).values[:,1]
    out=dict(z=z,wrong=wrong,highest_wrong=highest,prediction=prediction,correct=correct,
        wrong_tie_count=excluded.eq(top[:,None]).sum(1),
        wrong_top_gap=top-second,wrong_near_tie=(top-second).le(NEAR_TIE_ABS),
        true_margin=z.gather(1,y[:,None]).squeeze(1)-top)
    for suffix,tau in (('1',1.),('low',.25)):
        scaled=z/tau;p=scaled.softmax(1);r=(excluded/tau).softmax(1)
        c.require(bool(torch.isfinite(p).all()) and bool(torch.isfinite(r).all()),'finite competition probabilities')
        c.require(torch.equal(scaled.argmax(1),prediction)
                  and torch.equal((excluded/tau).argmax(1),highest),
                  'positive temperature cannot change fixed-logit argmax or wrong competitor')
        a=mass[:,None]*p*wrong
        true_gradient=mass*(p.gather(1,y[:,None]).squeeze(1)-1)
        loss=mass*tau*F.cross_entropy(scaled,y,reduction='none')
        c.require(float((r.sum(1)-1).abs().max())<1e-12 and
                  float((a.sum(1)+true_gradient).abs().max())<1e-12,
                  'wrong shares sum one; wrong pressure balances true-class gradient')
        out.update({'p_'+suffix:p,'r_'+suffix:r,'a_'+suffix:a,
            'true_gradient_'+suffix:true_gradient,'wrong_pressure_'+suffix:a.sum(1),'loss_'+suffix:loss})
    delta=out['a_low']-out['a_1']
    out.update(delta_a=delta,A_plus=delta.clamp_min(0),A_minus=(-delta).clamp_min(0))
    c.require(float((out['A_plus']-out['A_minus']-delta).abs().max())<1e-14,
              'positive minus negative pressure is exact net change')
    return out


def _members(pack):
    members=pack['members'];mask=pack['n_mask'];x=pack['risks']['K00P']['x']
    c.require(len(members)==1488 and mask.dtype==torch.bool and mask.shape==(1488,)
              and mask.device==x.device,'complete certified original member mask')
    native=[];groups={};slots={}
    for i,m in enumerate(members):
        c.require(m['row_index']==i,'ordered original member indices')
        take=m['slot_type']=='native-P';native.append(take)
        slots[m['slot_type']]=slots.get(m['slot_type'],0)+1
        if take:
            c.require('parent_token' in m and 'view' in m,'explicit parent and M8 view identity')
            p=str(m['parent_token']);groups.setdefault(p,[]).append(i)
    c.require(native==[288<=i<1440 for i in range(1488)]
              and slots=={'source-post':144,'plain-CORAL':144,'native-P':1152,'target-C':48}
              and torch.equal(mask,torch.tensor(native,device=x.device,dtype=torch.bool))
              and len(groups)==144 and all(sorted(int(members[i]['view']) for i in ids)==list(range(8))
                  and len(ids)==8 for ids in groups.values()),'ledger native-P equals N1152 and144 complete M8 parents')
    keys=list(groups);lookup={p:i for i,p in enumerate(keys)}
    index=torch.tensor([lookup[str(members[i]['parent_token'])] for i in range(288,1440)],device=x.device)
    gather=F.one_hot(index,144).T.to(x.dtype)
    return members,keys,groups,gather


def _direct(state,x,y,mass,tau):
    """Independent old n_gradient form, original N quality and no new L2."""
    z=x@state['weight'].T+state['bias'];p=(z/tau).softmax(1)
    error=(p-F.one_hot(y,6).to(x.dtype))*mass[:,None]
    loss=(mass*tau*F.cross_entropy(z/tau,y,reduction='none')).sum()
    gradient=torch.cat([error.T@x,error.sum(0)[:,None]],1)
    return loss,gradient


def _quality(pack):
    base=pack['risks']['K00P'];x=base['x']
    c.require(x.is_cuda and x.dtype==torch.float64 and x.shape==(1488,167),'original N role CUDA64 x1488x167')
    for arm in ARMS:
        d=pack['risks'][arm];s=pack['states'][arm]
        c.require(d['x'].shape==x.shape and d['x'].device==x.device and d['x'].dtype==x.dtype
                  and bool(torch.isfinite(d['x']).all()) and torch.equal(d['y'],base['y'])
                  and torch.equal(d['mass'],base['mass']),'same original labels and quality across materials')
        c.require(d['y'].dtype==torch.long and d['mass'].dtype==x.dtype
                  and d['y'].device==d['mass'].device==x.device
                  and bool(((d['y']>=0)&(d['y']<6)).all()) and bool((d['mass']>0).all())
                  and bool(torch.isfinite(d['mass']).all())
                  and abs(float(d['mass'].sum())-1)<1e-12
                  and abs(float(d['mass'][pack['n_mask']].sum())-1/30)<1e-12,
                  'original positive normalized quality and N mass one thirtieth')
        c.require(s['weight'].shape==(6,167) and s['bias'].shape==(6,)
                  and s['weight'].device==s['bias'].device==x.device
                  and s['weight'].dtype==s['bias'].dtype==x.dtype
                  and bool(torch.isfinite(s['weight']).all()) and bool(torch.isfinite(s['bias']).all()),
                  'three unchanged original A0 classifiers')
    return x


def run_role(pack,guard=None):
    """Five fixed receiver/material forwards; return compact explicit frames."""
    guard=guard or c.guard;started=time.perf_counter();guard();_quality(pack)
    members,parents,groups,gather=_members(pack);role=pack['role']
    common=dict(role_id=role['id'],role_target=role.get('role_target',role.get('excluded_deployment')),
        query_deployment=role['query_deployment'],mask=role['group'])
    missing=set(map(int,role['missing']));row_frames=[];parent_frames=[];pairs=[];audits=[]
    raw_ids=list(range(288,1440));parent_meta=[]
    basey=pack['risks']['K00P']['y']
    for parent in parents:
        ids=groups[parent];labels={int(basey[i]) for i in ids}
        source={_optional(members[i],'source_deployment') for i in ids}
        content={_optional(members[i],'content_id') for i in ids}
        c.require(len(labels)==len(source)==len(content)==1,'same parent has fixed class and optional certified provenance')
        y=next(iter(labels));parent_meta.append(dict(common,parent_token=parent,true_class=y,is_U=y in missing,
            source_deployment=next(iter(source)),content_id=next(iter(content)),view_count=8))
    identity=[]
    for i in raw_ids:
        m=members[i];y=int(basey[i])
        identity.append(dict(common,row_index=i,parent_token=str(m['parent_token']),view=int(m['view']),
            true_class=y,is_U=y in missing,source_deployment=_optional(m,'source_deployment'),
            content_id=_optional(m,'content_id')))
    for policy,kernel,receiver in COMBINATIONS:
        guard();part_started=time.perf_counter();d=pack['risks'][kernel];state=pack['states'][receiver]
        x,y,mass=d['x'][pack['n_mask']],d['y'][pack['n_mask']],d['mass'][pack['n_mask']]
        z=x@state['weight'].T+state['bias'];v=_competition(z,y,mass)
        frame=pd.DataFrame(identity);frame['diagnostic_type']=policy;frame['kernel']=kernel;frame['receiver']=receiver
        frame['sample_mass']=mass.cpu().numpy();frame['prediction']=v['prediction'].cpu().numpy()
        frame['correct']=v['correct'].cpu().numpy();frame['highest_wrong']=v['highest_wrong'].cpu().numpy()
        for name in ('wrong_tie_count','wrong_top_gap','wrong_near_tie','true_margin',
                     'true_gradient_1','true_gradient_low','wrong_pressure_1','wrong_pressure_low','loss_1','loss_low'):
            frame[name]=v[name].cpu().numpy()
        wide={}
        for name in ('z','p_1','p_low','r_1','r_low','a_1','a_low','delta_a','A_plus','A_minus'):
            a=v[name].cpu().numpy()
            for k in range(6):wide[name+'_'+str(k)]=a[:,k]
        frame=pd.concat([frame,pd.DataFrame(wide)],axis=1)
        pmass=gather@mass;pf=pd.DataFrame(parent_meta);pf['diagnostic_type']=policy;pf['kernel']=kernel;pf['receiver']=receiver
        pf['parent_mass']=pmass.cpu().numpy()
        top_count=gather@F.one_hot(v['highest_wrong'],6).to(x.dtype)
        pf['dominant_wrong_class']=top_count.argmax(1).cpu().numpy()
        pf['dominant_wrong_views']=top_count.max(1).values.cpu().numpy().astype(np.int64)
        pf['all_views_same_wrong']=top_count.max(1).values.eq(8).cpu().numpy()
        pf['correct_views']=(gather@v['correct'].to(x.dtype)).cpu().numpy().astype(np.int64)
        pwide={};replays=[];gradients={}
        for name in ('a_1','a_low','delta_a','A_plus','A_minus'):
            aggregate=gather@v[name]
            for k in range(6):pwide[name+'_'+str(k)]=aggregate[:,k].cpu().numpy()
        for name in ('r_1','r_low'):
            aggregate=(gather@(mass[:,None]*v[name]))/pmass[:,None]
            for k in range(6):pwide[name+'_'+str(k)]=aggregate[:,k].cpu().numpy()
        for suffix,tau in (('1',1.),('low',.25)):
            guard();error=v['a_'+suffix]+F.one_hot(y,6).to(x.dtype)*v['true_gradient_'+suffix][:,None]
            # Full row outer products exist only for sum/replay; never exported.
            row_g=torch.cat([error[:,:,None]*x[:,None,:],error[:,:,None]],dim=2)
            frame['N_row_gradient_norm_'+suffix]=row_g.flatten(1).norm(dim=1).cpu().numpy()
            for block,sl in BLOCKS.items():
                frame['N_row_gradient_'+block+'_norm_'+suffix]=row_g[:,:,:167][:,:,sl].flatten(1).norm(dim=1).cpu().numpy()
            frame['N_row_gradient_bias_norm_'+suffix]=error.norm(dim=1).cpu().numpy()
            parent_g=(gather@row_g.flatten(1)).reshape(144,6,168)
            parent_loss=gather@v['loss_'+suffix]
            direct_loss,direct_g=_direct(state,x,y,mass,tau)
            row_error=float((row_g.sum(0)-direct_g).abs().max())
            parent_error=float((parent_g.sum(0)-direct_g).abs().max())
            loss_error=max(abs(float(v['loss_'+suffix].sum()-direct_loss)),abs(float(parent_loss.sum()-direct_loss)))
            pressure_error=float((v['a_'+suffix].sum(1)-v['wrong_pressure_'+suffix]).abs().max())
            c.require(max(row_error,parent_error,loss_error,pressure_error)<1e-10,'row and parent original N loss/gradient replay')
            pwide['loss_'+suffix]=parent_loss.cpu().numpy()
            pwide['wrong_pressure_'+suffix]=(gather@v['wrong_pressure_'+suffix]).cpu().numpy()
            pwide['true_gradient_'+suffix]=(gather@v['true_gradient_'+suffix]).cpu().numpy()
            pwide['gradient_norm_'+suffix]=parent_g.flatten(1).norm(dim=1).cpu().numpy()
            for block,sl in BLOCKS.items():
                pwide['gradient_'+block+'_norm_'+suffix]=parent_g[:,:,:167][:,:,sl].flatten(1).norm(dim=1).cpu().numpy()
            pwide['gradient_bias_norm_'+suffix]=parent_g[:,:,167].norm(dim=1).cpu().numpy()
            replays.append(dict(temperature=tau,N_loss=float(direct_loss),N_gradient=_norm(direct_g),
                row_gradient_error=row_error,parent_gradient_error=parent_error,loss_error=loss_error,
                pressure_error=pressure_error,blocks={**{b:_norm(direct_g[:,:167][:,sl]) for b,sl in BLOCKS.items()},
                    'bias':_norm(direct_g[:,167])},sum_parent_gradient_norm=float(parent_g.flatten(1).norm(dim=1).sum())))
            gradients[suffix]=direct_g
            del row_g,parent_g
        pf=pd.concat([pf,pd.DataFrame(pwide)],axis=1)
        ycpu=y.cpu().numpy();correctcpu=v['correct'].cpu().numpy()
        # Every class and wrong-class is retained even for empty correct/wrong strata.
        for truth in range(6):
            class_mask=ycpu==truth;class_mass=float(mass[y.eq(truth)].sum())
            for subset,which in (('all',class_mask),('correct',class_mask&correctcpu),('wrong',class_mask&~correctcpu)):
                idx=torch.as_tensor(which,device=x.device)
                denominator=float(mass[idx].sum());subframe=frame.loc[which]
                aplus=v['A_plus'][idx].sum(0);aminus=v['A_minus'][idx].sum(0)
                a1_vector=v['a_1'][idx].sum(0);al_vector=v['a_low'][idx].sum(0)
                r1_vector=(mass[idx,None]*v['r_1'][idx]).sum(0)
                rl_vector=(mass[idx,None]*v['r_low'][idx]).sum(0)
                parent_plus=gather[:,idx]@v['A_plus'][idx]
                plus_den=float(aplus.sum());minus_den=float(aminus.sum())
                content_values=subframe.content_id.dropna();sources=sorted(subframe.source_deployment.dropna().unique())
                for competitor in range(6):
                    if competitor==truth:continue
                    a1=float(a1_vector[competitor]);al=float(al_vector[competitor])
                    pp=float(aplus[competitor]);mm=float(aminus[competitor])
                    parent_amounts=parent_plus[:,competitor];top_parent=parent_amounts.topk(3).values
                    pair=dict(common,diagnostic_type=policy,kernel=kernel,receiver=receiver,
                        true_class=truth,competitor_class=competitor,is_U=truth in missing,row_subset=subset,
                        N_class_mass=denominator,N_class_mass_all=class_mass,
                        parent_count=int(subframe.parent_token.nunique()),view_count=int(which.sum()),
                        content_count=None if len(content_values)!=len(subframe) or not len(subframe) else int(content_values.nunique()),
                        source_deployments=None if len(subframe.source_deployment.dropna())!=len(subframe) or not len(subframe) else '|'.join(sources),
                        source_count=None if len(subframe.source_deployment.dropna())!=len(subframe) or not len(subframe) else len(sources),
                        a_1=a1,a_low=al,A_plus=pp,A_minus=mm,delta_a=al-a1,
                        r_1=_safe(float(r1_vector[competitor]),denominator),
                        r_low=_safe(float(rl_vector[competitor]),denominator),
                        A_plus_denominator=plus_den,A_minus_denominator=minus_den,
                        A_plus_share=_safe(pp,plus_den),A_minus_share=_safe(mm,minus_den),
                        A_plus_top1_parent_share=_safe(float(top_parent[0]),pp),
                        A_plus_top3_parent_share=_safe(float(top_parent.sum()),pp),
                        a_1_per_class_mass=_safe(a1,class_mass),a_low_per_class_mass=_safe(al,class_mass),
                        A_plus_per_class_mass=_safe(pp,class_mass),A_minus_per_class_mass=_safe(mm,class_mass),
                        highest_wrong_mass=float(mass[idx&v['highest_wrong'].eq(competitor)].sum()),
                        all_views_same_wrong_parents=int(pf.loc[pf.parent_token.isin(subframe.parent_token),'all_views_same_wrong'].sum()))
                    pairs.append(pair)
                c.require(abs(float(v['a_1'][idx].sum())-float(v['wrong_pressure_1'][idx].sum()))<1e-10
                          and abs(float(v['a_low'][idx].sum())-float(v['wrong_pressure_low'][idx].sum()))<1e-10,
                          'class-pair wrong masses recover total non-true pressure')
        row_frames.append(frame);parent_frames.append(pf)
        audits.append(dict(diagnostic_type=policy,kernel=kernel,receiver=receiver,rows=1152,parents=144,
            N_mass=float(mass.sum()),two_temperature_replays=replays,
            gradient_difference=_norm(gradients['low']-gradients['1']),
            optional_source_available=bool(frame.source_deployment.notna().all()),
            optional_content_available=bool(frame.content_id.notna().all()),seconds=time.perf_counter()-part_started))
    rows=pd.concat(row_frames,ignore_index=True);parents_out=pd.concat(parent_frames,ignore_index=True)
    pair_frame=pd.DataFrame(pairs)
    c.require(len(rows)==5760 and len(parents_out)==720 and len(pair_frame)==450,
              'exact five forwards,144 M8 parents and all30x3 pair strata')
    c.require(not rows.duplicated(['role_id','diagnostic_type','kernel','receiver','parent_token','view']).any(),
              'no duplicate role/combo/parent/view identities')
    summary=dict(passed=True,role_id=role['id'],forward_calls=5,N_rows=5760,parent_rows=720,pair_rows=450,
        all_pair_rows=150,original_N_mass=1/30,temperatures=[1.,.25],near_tie_abs=NEAR_TIE_ABS,
        no_epsilon_conditional_softmax=True,new_fits=0,new_generation=0,query_feature_reads=0,
        query_forwards=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        Hessian_evaluations=0,implicit_derivatives=0,descriptive_not_causal=True,
        main_and_common_receivers_separate=True,seconds=time.perf_counter()-started)
    return dict(row_frame=rows,parent_frame=parents_out,pair_frame=pair_frame,summary=summary,
                audit=dict(passed=True,role_id=role['id'],combinations=audits,
                    original_member_count=1488,ledger_derived_N_mask=True,raw_inputs_not_exported=True))
