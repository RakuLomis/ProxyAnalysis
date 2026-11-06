"""GCA1 generated CUDA64 fixtures only. No readers or model fitting."""
from __future__ import annotations

import math
import time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import common as c
import training_competition as tc


def _fixture():
    gen=torch.Generator().manual_seed(2026110441)
    x=(torch.randn((1488,167),generator=gen,dtype=torch.float64)*.2).to('cuda')
    y=torch.arange(1488,device='cuda')%6
    # The class is constant across the eight views of each parent.
    y[288:1440]=(torch.arange(144,device='cuda')%6).repeat_interleave(8)
    mass=x.new_empty(1488)
    members=[]
    for slot,begin,end,total in (('source-post',0,144,.4),('plain-CORAL',144,288,.4),
                               ('native-P',288,1440,1/30),('target-C',1440,1488,1/6)):
        mass[begin:end]=total/(end-begin)
        for i in range(begin,end):
            m=dict(row_index=i,slot_type=slot)
            if slot=='native-P':
                parent=(i-288)//8;cls=parent%6
                m.update(parent_token='p%03d'%parent,view=(i-288)%8,
                    source_deployment='src%d'%((parent//6)%2),content_id='class%dc%d'%(cls,(parent//6)%3))
            members.append(m)
    risks={a:dict(x=x.clone(),y=y,mass=mass,members=members) for a in tc.ARMS}
    risks['K11P']['x'][288:1440,0]+=.15
    risks['K11Pperm']['x'][288:1440,1]-=.1
    states={}
    for a in tc.ARMS:
        states[a]=dict(weight=(torch.randn((6,167),generator=gen,dtype=torch.float64)*.03).to('cuda'),
                       bias=(torch.randn(6,generator=gen,dtype=torch.float64)*.05).to('cuda'))
    role=dict(id='source/synthetic/held',role_target='excluded',query_deployment='held',
              group='G0',missing=[0,3],kind='source',level='source')
    return dict(role=role,risks=risks,states=states,members=members,
        n_mask=torch.arange(1488,device='cuda').ge(288)&torch.arange(1488,device='cuda').lt(1440),
        mu=x.new_zeros(167),scale=x.new_ones(167))


def _cpu_prob(z,tau,exclude=None):
    value=np.array(z,dtype=np.float64,copy=True)/tau
    if exclude is not None:value[np.arange(len(value)),exclude]=-np.inf
    shifted=value-value.max(1,keepdims=True);p=np.exp(shifted)
    return p/p.sum(1,keepdims=True)


def engineering(guard=None):
    guard=guard or (lambda:None);start=time.perf_counter();guard()
    c.require(torch.cuda.is_available(),'CUDA64 competition engineering')
    z=torch.tensor([[10,9,8,-5,-5,-5],[1000,0,1,2,3,4],[0,0,0,0,0,0],
                    [1,2,2,2,-1,-1],[1,2,2-5e-11,0,-1,-1]],device='cuda',dtype=torch.float64)
    y=torch.zeros(5,device='cuda',dtype=torch.long);mass=z.new_tensor([.001,.002,.003,.004,.005])
    values=tc._competition(z,y,mass)
    c.require(float(values['r_low'][0,1])>float(values['r_1'][0,1])
              and float(values['a_low'][0,1])<float(values['a_1'][0,1]),
              'conditional share can rise while actual weighted pressure falls')
    c.require(float(values['wrong_pressure_1'][1])==float(values['wrong_pressure_low'][1])==0.
              and bool(torch.isfinite(values['r_1'][1]).all())
              and bool(torch.isfinite(values['r_low'][1]).all()),
              'zero wrong pressure does not invalidate stable five-way conditional shares')
    c.require(float(values['A_plus'][2].sum())==0. and tc._safe(0.,0.) is None,
              'no positive increase yields undefined normalized distribution, never pseudo-counts')
    c.require(int(values['highest_wrong'][3])==1 and int(values['wrong_tie_count'][3])==3
              and bool(values['wrong_near_tie'][4]),'first-index exact ties and separately reported near ties')
    cpu_errors=[]
    zcpu=z.cpu().numpy();ycpu=y.cpu().numpy()
    for suffix,tau in (('1',1.),('low',.25)):
        pp=_cpu_prob(zcpu,tau);rr=_cpu_prob(zcpu,tau,ycpu)
        for reference,actual in ((pp,values['p_'+suffix]),(rr,values['r_'+suffix])):
            err=float(np.max(np.abs(reference-actual.cpu().numpy())));cpu_errors.append(err)
            c.require(err<1e-12,'fixed five-row independent CPU softmax replay')
        zz=z.detach().clone().requires_grad_()
        objective=(mass*tau*F.cross_entropy(zz/tau,y,reduction='none')).sum()
        g=torch.autograd.grad(objective,zz)[0]
        analytical=values['a_'+suffix]+F.one_hot(y,6).to(z.dtype)*values['true_gradient_'+suffix][:,None]
        c.require(float((g-analytical).abs().max())<1e-12,'independent native-CE AD weighted logit gradient')
    pack=_fixture();result=tc.run_role(pack,guard)
    parameter_AD_errors=[]
    for tau in (1.,.25):
        data=pack['risks']['K11P'];take=slice(288,304)
        state={k:v.detach().clone().requires_grad_() for k,v in pack['states']['K00P'].items()}
        loss,raw=tc._direct(state,data['x'][take],data['y'][take],data['mass'][take],tau)
        gw,gb=torch.autograd.grad(loss,(state['weight'],state['bias']))
        error=float((raw-torch.cat([gw,gb[:,None]],1)).abs().max());parameter_AD_errors.append(error)
        c.require(error<1e-10,'independent AD fixed16 synthetic parameter gradient with original quality')
    c.require(result['summary']['forward_calls']==5 and len(result['row_frame'])==5760
              and len(result['parent_frame'])==720 and len(result['pair_frame'])==450,
              'full synthetic native1152/M8 schema and five fixed combinations')
    pair=result['pair_frame'];allpair=pair[pair.row_subset.eq('all')]
    c.require(len(allpair)==150 and allpair.groupby(['diagnostic_type','kernel','receiver','true_class']).size().eq(5).all(),
              'all five competitors retained in each complete class pair matrix')
    c.require(result['row_frame'].query('diagnostic_type == "self" and kernel == "K11P"').parent_token.nunique()==144,
              'self K11 parent identity support')
    second=result['row_frame'].copy();second['role_id']='source/synthetic/different-role'
    combined=pd.concat([result['row_frame'],second],ignore_index=True)
    c.require(not combined.duplicated(['role_id','diagnostic_type','kernel','receiver','parent_token','view']).any(),
              'same parent token in another role never creates a cross-role row pairing')
    # All parents have one fixed class, source and content; views are explicitly
    # sorted by identity. Their physical row order need not equal view order.
    members=[dict(m) for m in pack['members']]
    for parent in range(144):
        for view in range(8):members[288+parent*8+view]['view']=7-view
    shuffled={**pack,'members':members}
    _,parents,groups,gather=tc._members(shuffled)
    c.require(len(parents)==144 and all(sorted(int(members[i]['view']) for i in ids)==list(range(8))
        for ids in groups.values()) and torch.equal(gather.sum(1),torch.full((144,),8.,device='cuda',dtype=torch.float64)),
        'M8 identity validation permits ordering but not missing or duplicate views')
    corrupt=[dict(m) for m in members];corrupt[288]['view']=corrupt[289]['view']
    rejected=False
    try:tc._members({**pack,'members':corrupt})
    except RuntimeError:rejected=True
    c.require(rejected,'duplicate M8 identity rejected rather than silently sorted away')
    # Optional provenance is never manufactured from a parent-token string.
    optional_rows=[dict(m) for m in pack['members']]
    for m in optional_rows:m.pop('source_deployment',None);m.pop('content_id',None)
    c.require(tc._optional(optional_rows[288],'source_deployment') is None
              and tc._optional(optional_rows[288],'content_id') is None,'unavailable provenance remains NA')
    # A no-error generated class has an empty wrong stratum, not a zero
    # conditional distribution. This is tested directly without new forwards.
    equal=tc._competition(torch.zeros((3,6),device='cuda',dtype=torch.float64),
        torch.zeros(3,device='cuda',dtype=torch.long),torch.full((3,),1/90,device='cuda',dtype=torch.float64))
    c.require(bool(equal['correct'].all()) and tc._safe(0,0) is None,'no-error conditional stratum NA')
    max_replay=max(max(a[k] for k in ('row_gradient_error','parent_gradient_error','loss_error','pressure_error'))
        for combo in result['audit']['combinations'] for a in combo['two_temperature_replays'])
    c.require(max_replay<1e-10,'all full generated row/parent original gradient and loss checks')
    return dict(passed=True,synthetic_only=True,CUDA64=True,real_payload_reads=0,real_model_reads=0,new_training=0,
        generated_fixture_forwards=5,row_records=5760,parent_records=720,pair_records=450,
        CPU_fixed_rows=5,CPU_max_error=max(cpu_errors),original_N_replay_max_error=max_replay,
        parameter_AD_fixed_rows=16,parameter_AD_max_error=max(parameter_AD_errors),
        conditional_share_vs_actual_pressure_opposite=True,positive_negative_exact=True,
        zero_pressure_finite_conditional=True,zero_denominator_NA=True,no_error_NA=True,
        first_index_tie=True,near_tie_separate=True,positive_temperature_argmax_unchanged=True,
        M8_order_explicit=True,duplicate_view_rejected=True,cross_role_identity_separate=True,optional_provenance_uninvented=True,
        seconds=time.perf_counter()-start)
