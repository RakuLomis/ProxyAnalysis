"""Single original B30-prefix/A6 replay. Record before applying original gates."""
from copy import deepcopy
from pathlib import Path
import os
import pandas
import pyarrow
import torch
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.trainer import _snapshot_rng,_restore_rng
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_q4.model import build_fusion_transport
from eval.proxytracer_ptt_q4_f1 import engineering as e
from eval.proxytracer_ptt_q4_f1.fit import views,train_step_fusion,SEED,RECIPE
from .runtime import ROOT,OUT


def cpu(value):
    if isinstance(value,torch.Tensor):return value.detach().cpu().clone()
    if isinstance(value,dict):return {k:cpu(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [cpu(v) for v in value]
    return value


def clone(value):
    if isinstance(value,torch.Tensor):return value.detach().clone()
    if isinstance(value,(tuple,list)):return [clone(v) for v in value]
    return value


def first_step64(initial,gradient,group):
    initial=initial.double();gradient=gradient.double()
    return initial*(1-float(group['lr'])*float(group['weight_decay']))-float(group['lr'])*gradient/(gradient.abs()+float(group['eps']))


def named(model,transport):
    return {**{'model.'+n:p for n,p in model.named_parameters()},
            **{'transport.'+n:p for n,p in transport.named_parameters()}}


def mismatch(left,right):
    mask=~torch.isclose(left,right,atol=1e-4,rtol=1e-4)
    return dict(passed=not bool(mask.any()),violations=int(mask.sum()),
        max_abs=float((left-right).abs().max()))


def traced_A(model,transport,vv,ci,cv,y,mass,codes,clock,home):
    left,right=deepcopy(model),deepcopy(model)
    lt,rt=deepcopy(transport),deepcopy(transport)
    for m in (left,right):m.aggregator.requires_grad_(False);m.stat_direct.requires_grad_(False)
    captures={};outputs={};handles=[];active={}
    old_clip=torch.nn.utils.clip_grad_norm_
    def clip(parameters,*args,**kwargs):
        params=list(parameters);record=active['record'];items=active['named']
        record['raw_gradients']={n:p.grad.detach().clone() for n,p in items.items() if p.grad is not None}
        result=old_clip(params,*args,**kwargs)
        record['norm_before_clip']=result.detach().clone()
        record['clipped_gradients']={n:p.grad.detach().clone() for n,p in items.items() if p.grad is not None}
        return result
    rng=_snapshot_rng(torch.device('cuda:0'));after=[]
    try:
        torch.nn.utils.clip_grad_norm_=clip
        for key,m,t,execution in (('retain',left,lt,'retain'),('replay',right,rt,'two_pass')):
            if key=='replay':_restore_rng(rng,torch.device('cuda:0'))
            items=named(m,t);record={};captures[key]=record
            active.update(record=record,named=items)
            record['initial_parameters']={n:p.detach().clone() for n,p in items.items()}
            optimizer=torch.optim.AdamW([p for p in items.values() if p.requires_grad],lr=RECIPE['lr_a'],weight_decay=1e-4)
            record['optimizer_group']={k:v for k,v in optimizer.param_groups[0].items() if k!='params'}
            for label,module in (('projector',t.projector),('residual',t.residual),('transport',t)):
                record[label+'_outputs']=[]
                def hook(_m,_i,out,label=label,record=record):record[label+'_outputs'].append(clone(out))
                handles.append(module.register_forward_hook(hook))
            result=train_step_fusion(m,t,vv,ci,cv,len(y),codes,mass,y,mass,'Full-P',optimizer,
                phase='A',microbatch=2048,execution=execution,clip_norm=5.,guard=clock.guard)
            record['final_parameters']={n:p.detach().clone() for n,p in items.items()}
            record['optimizer_states']={n:{k:clone(v) for k,v in optimizer.state[p].items()}
                for n,p in items.items() if p in optimizer.state}
            record['buffers']={n:v.detach().clone() for n,v in m.named_buffers()}
            outputs[key]={k:clone(result[k]) for k in ('header_representations','visit_representations')}
            record['loss']=result['loss'];record['audit']=result['audit']
            after.append(_snapshot_rng(torch.device('cuda:0')))
            for h in handles:h.remove()
            handles=[]
    finally:
        torch.nn.utils.clip_grad_norm_=old_clip
        for h in handles:h.remove()
    clock.guard()
    evidence=cpu(dict(captures=captures,outputs=outputs))
    path=Path(home)/'A6-full-evidence.pt';c.fs(path.parent).mkdir(parents=True,exist_ok=True)
    with c.fs(path).open('xb') as f:torch.save(evidence,f);f.flush();os.fsync(f.fileno())
    evidence_ref=c.desc(path)
    a,b=evidence['captures']['retain'],evidence['captures']['replay']
    parameter_checks={n:mismatch(p,b['final_parameters'][n]) for n,p in a['final_parameters'].items()}
    gradient_checks={n:mismatch(g,b['clipped_gradients'][n]) for n,g in a['clipped_gradients'].items()}
    target='transport.projector.0.weight';index=(124,97)
    target_rows={}
    ideals={}
    for key,value in (('retain',a),('replay',b)):
        p=value['initial_parameters'][target];g=value['clipped_gradients'][target]
        ideals[key]=first_step64(p,g,value['optimizer_group'])
        state=value['optimizer_states'][target];group=value['optimizer_group'];step=float(state['step'])
        beta1,beta2=group['betas']
        from_moments=p.double()*(1-group['lr']*group['weight_decay'])-group['lr']/(1-beta1**step)*state['exp_avg'].double()/(state['exp_avg_sq'].double().sqrt()/(1-beta2**step)**.5+group['eps'])
        target_rows[key]=dict(initial=float(p[index]),raw_gradient=float(value['raw_gradients'][target][index]),
            clipped_gradient=float(g[index]),gradient_norm_before_clip=float(value['norm_before_clip']),
            clip_coefficient=min(1.,5./(float(value['norm_before_clip'])+1e-6)),
            final=float(value['final_parameters'][target][index]),exp_avg=float(state['exp_avg'][index]),
            exp_avg_sq=float(state['exp_avg_sq'][index]),step=step,
            fp64_from_gradient=float(ideals[key][index]),fp64_from_moments=float(from_moments[index]),
            fp64_gradient_replay_max_abs=float((ideals[key]-value['final_parameters'][target].double()).abs().max()),
            fp64_moment_replay_max_abs=float((from_moments-value['final_parameters'][target].double()).abs().max()),
            optimizer_group=group)
    output_checks={}
    for label in outputs['retain']:
        output_checks[label]=[mismatch(x,y) for x,y in zip(evidence['outputs']['retain'][label],evidence['outputs']['replay'][label])]
    rng_equal=all(torch.equal(x,y) for x,y in zip(after[0],after[1]))
    checks=dict(parameters=parameter_checks,clipped_gradients=gradient_checks,outputs=output_checks,
        RNG_equal=rng_equal,loss_abs=abs(a['loss']-b['loss']))
    gate=all(v['passed'] for v in parameter_checks.values()) and all(v['passed'] for v in gradient_checks.values()) and rng_equal and checks['loss_abs']<=1e-5
    result=dict(passed=True,diagnostic_complete=True,original_parameter_gate_passed=all(v['passed'] for v in parameter_checks.values()),
        compared_gate_subset_passed=gate,full_original_engineering_qualification=False,evidence=evidence_ref,
        target_parameter=target,target_shape=list(a['final_parameters'][target].shape),target_index=list(index),
        original_coordinate=target_rows,parameter_checks=parameter_checks,gradient_checks=gradient_checks,
        output_checks=output_checks,RNG_equal=rng_equal,loss_abs=checks['loss_abs'],
        offending_parameters=[dict(parameter=n,**v) for n,v in parameter_checks.items() if not v['passed']],
        target_actual_cross_path_difference=abs(target_rows['retain']['final']-target_rows['replay']['final']),
        target_FP64_predicted_cross_path_difference=abs(target_rows['retain']['fp64_from_gradient']-target_rows['replay']['fp64_from_gradient']),
        mathematical_objective_unchanged=True,instrumentation_can_change_scheduling=True,
        physical_disposable_updates=2,actual_training_precision='CUDA float32',offline_reference='CPU float64 only')
    return c.put(Path(home)/'A6-analysis.json',result)


def run(clock,book,role,home):
    clock.guard();home=Path(home)
    reader,codec,scale,statistics,model=e._prepare_real(clock,book,role,home/'prepare')
    labels,quality=weights(reader.train,reader.scope['classes'],reader.scope['label'])
    full_y=torch.tensor(labels,device='cuda:0',dtype=torch.long);full_mass=torch.tensor(quality,device='cuda:0',dtype=torch.float32)
    batch=stage_b_schedule(reader.train,SEED+410000,1)[0];idx=batch['indices'];selected=torch.tensor(idx,device='cuda:0')
    reader.set_phase('B');vv,ci,cv=views(reader,idx,codec,'B',0,SEED)
    mass=full_mass[selected]*batch['mass_multiplier'];codes=torch.arange(30,device='cuda:0')
    prefix=e.compare_step(model,None,vv,ci,cv,full_y[selected],mass,codes,mass,'B',clock)
    prefix_ref=c.put(home/'B30-prefix.json',dict(prefix,exact_original_RNG_prefix=True,physical_disposable_updates=2))
    contents=sorted({r['content_id'] for r in reader.train})[:3]
    idx=[j for j,row in enumerate(reader.train) if row['content_id'] in contents]
    c.require(len(idx)==6,'same original A6 members')
    y=full_y[torch.tensor(idx,device='cuda:0')]
    codes=torch.tensor([contents.index(reader.train[j]['content_id']) for j in idx],device='cuda:0')
    mass=torch.full((6,),1/6,device='cuda:0');reader.set_phase('A')
    vv,ci,cv=views(reader,idx,codec,'A',0,SEED)
    result=traced_A(model,build_fusion_transport(seed=SEED+200000),vv,ci,cv,y,mass,codes,clock,home)
    return c.put(home/'complete.json',dict(passed=True,diagnostic_complete=True,
        B30_prefix=prefix_ref,A6=result,registered_sequences=1,physical_disposable_updates=4,
        A6_members=[reader.train[j]['session_id'] for j in idx],A6_contents=contents,
        production_started=False,original_stop_preserved=True,validation_reads=0,outer_test_reads=0))
