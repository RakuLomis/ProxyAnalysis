"""Bounded Q4-F1 P1 assembly, replay and inner-training timing acceptance.

This module is only dispatched by the root after P0/source freeze.  All real
observations are inner-i2 training members; no validation/test capability or
business-score gate exists.  Engineering A assets only initialize engineering
B.  Old Q4 numerical helpers are pure imports, never old Readers/Clocks/OUT.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from time import perf_counter
import gc
import json

import pandas  # noqa: F401 -- retain supported native import order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c,field_codec,graphs
from eval.proxytracer_ptt_full.contract import FIELDS,EXPERT_FIELDS
from eval.proxytracer_ptt_full.fit import _save_torch
from eval.proxytracer_ptt_full.pipeline import RECIPES
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_ptt_full.trainer import _snapshot_rng,_restore_rng
from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_bn1.normalization import (
    SCHEMA as NORMALIZATION,NUMERICAL_FIELDS,FIELD_EXPERT,EXPERT_ORDER,
    statistics_from_encoded_batches,validate_fixed_statistics,batchnorm_registry,
)
from .model import build_fusion_transport,reset_fusion_head,forward_visits
from .runtime import ROOT,OUT,OLD_OUT,read_ref


SEED=20261112
SYNTHETIC_SEED=2026111601
RECIPE=next(row for row in RECIPES if row['id']=='Conservative-rate')
ATOL=RTOL=1e-4


def _put(path,value):
    # A result accidentally containing retained CUDA outputs must fail before
    # anything is written.  Never stringify a tensor into a plausible audit.
    json.dumps(value,allow_nan=False)
    c.require(not c.fs(path).exists(),'fresh engineering artifact only')
    return c.put(path,value)


def _state(model):return {name:value.detach().clone() for name,value in model.state_dict().items()}


def _unchanged(model,before):
    current=model.state_dict()
    return current.keys()==before.keys() and all(torch.equal(value,before[name]) for name,value in current.items())


def _close(a,b):
    torch.testing.assert_close(a,b,atol=ATOL,rtol=RTOL)


def _role(roles,inner=2):
    mapping=roles.get('roles',roles)
    row=mapping[str(inner)]
    c.require(isinstance(row,dict) and isinstance(row.get('statistics'),dict) and
              set(row['statistics'])=={'path','sha256'}, 'root-authenticated existing fixed-population role reference')
    return row


def compare_step(model,transport,views,connections,parents,labels,ce_mass,codes,ssl_mass,
                 phase,clock,*,microbatch=2048):
    """One retained and one replayed update, not a large-BN-batch comparison."""
    from .fit import train_step_fusion
    clock.guard();clock.comparison_count=getattr(clock,'comparison_count',0)+1
    case_home=OUT/'comparisons'/f'{clock.comparison_count:02d}-{phase}'
    device=next(model.parameters()).device
    c.require(device.type=='cuda' and phase in ('A','B'),'CUDA only engineering A/B update')
    original=_state(model);left,right=deepcopy(model),deepcopy(model)
    lt,rt=(deepcopy(transport),deepcopy(transport)) if transport is not None else (None,None)
    if phase=='A':
        for clone in (left,right):
            clone.aggregator.requires_grad_(False);clone.stat_direct.requires_grad_(False)
    lp=[p for p in left.parameters() if p.requires_grad]
    rp=[p for p in right.parameters() if p.requires_grad]
    if phase=='A':lp+=list(lt.parameters());rp+=list(rt.parameters())
    rate=RECIPE['lr_a'] if phase=='A' else RECIPE['lr_b']
    lo=torch.optim.AdamW(lp,lr=rate,weight_decay=1e-4)
    ro=torch.optim.AdamW(rp,lr=rate,weight_decay=1e-4)
    initial_left=_state(left);initial_right=_state(right)
    calls={f'{side}_{name}':0 for side in ('left','right') for name in ('stat','head','direct')}
    handles=[]
    for side,clone in (('left',left),('right',right)):
        for name,module in (('stat',clone.stat_encoder),('head',clone.aggregator),('direct',clone.stat_direct)):
            def hook(_module,_args,_out,key=side+'_'+name):calls[key]+=1
            handles.append(module.register_forward_hook(hook))
    kwargs=dict(views=views,connection_index=connections,connection_to_visit=parents,n_visits=len(labels),
        url_codes=codes,ssl_mass=ssl_mass,y=labels,ce_mass=ce_mass,arm='Full-P' if phase=='A' else 'Full-SUP',
        phase=phase,microbatch=microbatch,guard=clock.guard,clip_norm=5.)
    clip_target={};active_side=['left']
    native_clip=torch.nn.utils.clip_grad_norm_
    def record_clip(parameters,*args,**kwargs):
        target=lt.projector[0].weight if active_side[0]=='left' and lt is not None else rt.projector[0].weight if rt is not None else None
        if target is not None and target.grad is not None:
            clip_target[active_side[0]]=target.grad[124,97].detach().clone()
        return native_clip(parameters,*args,**kwargs)
    start_rng=_snapshot_rng(device)
    try:
        torch.nn.utils.clip_grad_norm_=record_clip
        a=train_step_fusion(left,lt,optimizer=lo,execution='retain',**kwargs)
        expected_rng=_snapshot_rng(device);_restore_rng(start_rng,device)
        active_side[0]='right'
        b=train_step_fusion(right,rt,optimizer=ro,execution='two_pass',**kwargs)
        c.require(all(torch.equal(x,y) for x,y in zip(expected_rng,_snapshot_rng(device))),'same encoder/head dropout RNG after replay')
        c.require(abs(a['loss']-b['loss'])<=1e-5,'original retained/replayed objective agreement')
        gradient_error=parameter_error=0.
        modules=[(left,right)]+([(lt,rt)] if lt is not None else [])
        for lhs,rhs in modules:
            for (name,p),(other,q) in zip(lhs.named_parameters(),rhs.named_parameters()):
                clock.guard();c.require(name==other and (p.grad is None)==(q.grad is None),'same gradient presence and coordinate')
                if p.grad is not None:
                    _close(p.grad,q.grad);gradient_error=max(gradient_error,float((p.grad-q.grad).abs().max()))
                _close(p,q);parameter_error=max(parameter_error,float((p-q).abs().max()))
            for (name,p),(other,q) in zip(lhs.named_buffers(),rhs.named_buffers()):
                c.require(name==other and torch.equal(p,q),'fixed buffers/counters and all other buffers replay exactly')
        # state_dict contains every shared-field alias, whereas the ordinary
        # named_parameters iterator deduplicates them.  Do not mistake an
        # updated affine/embedding alias for a supposedly fixed buffer.
        parameter_names={name for name,_ in left.named_parameters(remove_duplicate=False)}
        c.require(all(torch.equal(value,initial_left[name]) for name,value in left.state_dict().items() if name not in parameter_names) and
                  all(torch.equal(value,initial_right[name]) for name,value in right.state_dict().items() if name not in parameter_names),
                  'fixed population buffers and counters cannot change in either execution')
        for key in ('visit_representations','header_representations','visit_logits'):
            for x,y in zip(a[key],b[key]):
                if x is None:c.require(y is None,'A never executes an unused classification output')
                else:_close(x,y)
        ls,rs=lo.state_dict()['state'],ro.state_dict()['state']
        c.require(ls.keys()==rs.keys(),'same original AdamW state members')
        for index in ls:
            c.require(ls[index].keys()==rs[index].keys(),'same AdamW field names')
            for key in ls[index]:_close(ls[index][key],rs[index][key])
        c.require(calls['left_stat']==calls['right_stat']==len(views) and
                  calls['left_head']==calls['right_head']==calls['left_direct']==calls['right_direct']==int(phase=='B'),
                  'one statistic call per view and one B fusion/direct-head call, never replayed')
        affine=[]
        for field,row in batchnorm_registry(left)['fields'].items():
            module=left.get_submodule(row['canonical_path'])
            for part in ('weight','bias'):
                value=getattr(module,part);path=row['canonical_path']+'.'+part
                affine.append(dict(field=field,parameter=part,requires_grad=value.requires_grad,
                    grad_present=value.grad is not None,
                    grad_max_abs=None if value.grad is None else float(value.grad.abs().max()),
                    parameter_max_change=float((value.detach()-initial_left[path]).abs().max())))
        c.require(any(row['grad_present'] and row['grad_max_abs']>0 for row in affine) and
                  any(row['parameter_max_change']>0 for row in affine),'supported BN affine has gradients and real updates')
        stat_grad=any(p.grad is not None and bool((p.grad.abs()>0).any()) for p in left.stat_encoder.parameters())
        c.require(stat_grad,'statistic encoder receives finite nonzero task/association gradient')
        if phase=='A':
            for name,p in left.named_parameters():
                if name.startswith(('aggregator.','stat_direct.')):
                    c.require(p.grad is None and torch.equal(p,initial_left[name]),'A classification paths unused and not decayed')
        else:
            c.require(all(p.grad is not None for p in list(left.aggregator.parameters())+list(left.stat_direct.parameters())),
                      'both B logit paths participate in original CE')
        result=dict(passed=True,phase=phase,visits=len(labels),views=len(views),microbatch=microbatch,
            loss=a['loss'],gradient_max_abs=gradient_error,parameter_max_abs=parameter_error,calls=calls,
            retained_seconds=a['audit']['seconds'],replay_seconds=b['audit']['seconds'],
            fixed_buffers_and_counters_exact=True,BN_RNG_optimizer_verified=True,
            original_model_unchanged=True,statistic_encoder_gradient_nonzero=stat_grad,affine=affine,
            physical_disposable_updates=2,production_endpoint=False,atol=ATOL,rtol=RTOL)
        if phase=='A':
            index=(124,97);coordinate={}
            for side,trans,opt in (('left',lt,lo),('right',rt,ro)):
                weight=trans.projector[0].weight;adam=opt.state[weight]
                coordinate[side]=dict(initial=float(transport.projector[0].weight[index]),
                    gradient_before_clip=float(clip_target[side]),gradient_after_clip=float(weight.grad[index]),
                    final=float(weight[index]),exp_avg=float(adam['exp_avg'][index]),
                    exp_avg_sq=float(adam['exp_avg_sq'][index]),step=float(adam['step']))
            result['NR1_coordinate']=dict(parameter='transport.projector.0.weight',index=list(index),sides=coordinate)
        if clock.comparison_count in (1,2,3,4):
            def saved(obj):
                return dict(state={n:v.detach().cpu().clone() for n,v in obj.state_dict().items()},
                    gradients={n:p.grad.detach().cpu().clone() for n,p in obj.named_parameters() if p.grad is not None})
            def cpu_saved(v):
                if isinstance(v,torch.Tensor):return v.detach().cpu().clone()
                if isinstance(v,dict):return {k:cpu_saved(x) for k,x in v.items()}
                if isinstance(v,(tuple,list)):return [cpu_saved(x) for x in v]
                return v
            file=case_home/'passed-evidence.pt';c.fs(file.parent).mkdir(parents=True,exist_ok=True)
            with c.fs(file).open('xb') as stream:
                torch.save(cpu_saved(dict(left=saved(left),right=saved(right),
                    lt=None if lt is None else saved(lt),rt=None if rt is None else saved(rt),
                    left_optimizer=lo.state_dict(),right_optimizer=ro.state_dict(),
                    a_outputs={k:a[k] for k in ('header_representations','visit_representations','visit_logits')},
                    b_outputs={k:b[k] for k in ('header_representations','visit_representations','visit_logits')})),stream)
            result['evidence']=c.desc(file)
        result['pooling_policy']='ordered-parent-segment-fp64-accumulate-v1'
        result['case_home']=case_home.relative_to(ROOT).as_posix()
        _put(case_home/'complete.json',result)
        return result
    except BaseException as error:
        def packed(obj):
            return dict(model={n:v.detach().cpu().clone() for n,v in obj.state_dict().items()},
                gradients={n:p.grad.detach().cpu().clone() for n,p in obj.named_parameters() if p.grad is not None})
        tensor_path=case_home/'failure-evidence.pt';c.fs(tensor_path.parent).mkdir(parents=True,exist_ok=True)
        evidence=dict(left=packed(left),right=packed(right),left_optimizer=lo.state_dict(),right_optimizer=ro.state_dict(),
            left_transport=None if lt is None else packed(lt),right_transport=None if rt is None else packed(rt),
            a_audit=locals().get('a',{}).get('audit'),b_audit=locals().get('b',{}).get('audit'))
        def cpu_tree(value):
            if isinstance(value,torch.Tensor):return value.detach().cpu().clone()
            if isinstance(value,dict):return {k:cpu_tree(v) for k,v in value.items()}
            if isinstance(value,(tuple,list)):return [cpu_tree(v) for v in value]
            return value
        with c.fs(tensor_path).open('xb') as stream:torch.save(cpu_tree(evidence),stream)
        _put(case_home/'failed.json',dict(passed=False,phase=phase,error_type=type(error).__name__,error=str(error),
            parameter_name=locals().get('name'),evidence=c.desc(tensor_path),
            completed_update_calls=int('a' in locals())+int('b' in locals()),
            original_tolerances=dict(atol=ATOL,rtol=RTOL),production_started=False))
        raise
    finally:
        torch.nn.utils.clip_grad_norm_=native_clip
        for handle in handles:handle.remove()
        c.require(_unchanged(model,original),'retained/replayed disposable copies cannot change their source model')


def _synthetic_fixture(home,clock):
    """All 29 real-config field widths with generated scalar values only."""
    clock.guard();config=field_codec.embedding_config();count=12
    vocab={f:{'__OOV__':0,'0':1,'1':2} for f in FIELDS if config[f]['type']=='categorical'}
    ids=[f'synthetic-{j}' for j in range(6)]
    codec=dict(train_post_ids=ids,config=config,vocab=vocab,
               numerical={f:dict(mean=0.,scale=1.) for f in NUMERICAL_FIELDS})
    cfg,voc=field_codec.write_model_files(codec,Path(home)/'codec')
    presence=torch.ones(count,5,device='cuda:0')
    presence[:,EXPERT_ORDER.index('tls_handshake')]=0
    presence[:,EXPERT_ORDER.index('tls_record')]=0;presence[0,EXPERT_ORDER.index('tls_record')]=1
    presence[:,EXPERT_ORDER.index('tcp_options')]=0;presence[[1,5],EXPERT_ORDER.index('tcp_options')]=1
    observed=torch.zeros(count,len(FIELDS),device='cuda:0',dtype=torch.bool);values={}
    for j,field in enumerate(FIELDS):
        clock.guard();active=presence[:,EXPERT_ORDER.index(FIELD_EXPERT[field])]>0
        obs=active if config[field]['type']=='categorical' else active & ((torch.arange(count,device='cuda:0')+j)%5!=0)
        observed[:,j]=obs
        if config[field]['type']=='categorical':value=torch.where(obs,torch.ones(count,device='cuda:0',dtype=torch.long),0)
        else:
            value=torch.linspace(-1.,1.,count,device='cuda:0')+.01*j
            value=torch.where(obs,value,0.)
            if field=='ip.frag_offset':value.zero_()
            value=value[:,None]
        values[field]=value
    packages=[]
    for j,sid in enumerate(ids):
        packages.append((sid,dict(field_values={k:v[2*j:2*j+2] for k,v in values.items()},
            presence=presence[2*j:2*j+2],observed=observed[2*j:2*j+2])))
    stats=statistics_from_encoded_batches(packages,codec,clock=clock)
    pre_stat=torch.randn(6,178,device='cuda:0');post_stat=torch.randn(6,178,device='cuda:0')
    views=[]
    for j in range(4):
        # Distinct field masks, but identical same-side unaugmented STAT178.
        masks={f:(torch.arange(count,device='cuda:0')+k+j)%7==0 for k,f in enumerate(FIELDS)}
        views.append(dict(field_values=values,presence=presence,ssl_mask=masks,
                          stat178=pre_stat if j%2==0 else post_stat))
    return codec,cfg,voc,stats,views,[torch.arange(count,device='cuda:0')//2]*4,[torch.arange(6,device='cuda:0')]*4


def synthetic_acceptance(clock,home):
    from .fit import build_fixed_fusion_model
    clock.guard();started=perf_counter();home=Path(home)
    c.require(torch.cuda.is_available(),'Q4-F1 synthetic model acceptance requires CUDA')
    torch.manual_seed(SYNTHETIC_SEED);torch.cuda.manual_seed_all(SYNTHETIC_SEED)
    torch.backends.cuda.matmul.allow_tf32=False
    codec,cfg,vocab,stats,views,ci,cv=_synthetic_fixture(home,clock)
    init_rng=_snapshot_rng(torch.device('cuda:0'))
    model=build_fixed_fusion_model(cfg,vocab,graphs.build_graphs(),5,stats)
    c.require(all(torch.equal(a,b) for a,b in zip(init_rng,_snapshot_rng(torch.device('cuda:0')))),
              'isolated model/class-head initialization RNG')
    model30=build_fixed_fusion_model(cfg,vocab,graphs.build_graphs(),30,stats)
    nonhead=lambda m:{k:v for k,v in m.state_dict().items() if not k.startswith(('aggregator.','stat_direct.'))}
    c.require(nonhead(model).keys()==nonhead(model30).keys() and
              all(torch.equal(v,nonhead(model30)[k]) for k,v in nonhead(model).items()),'task-independent fusion A initialization')
    del model30
    before={k:v.detach().clone() for k,v in nonhead(model).items()};reset_fusion_head(model,SEED+500000)
    c.require(all(torch.equal(v,model.state_dict()[k]) for k,v in before.items()),'fresh B heads preserve entire A/stat encoder/fixed BN')
    validate_fixed_statistics(model,stats)
    transport=build_fusion_transport(seed=SEED+200000)
    labels=torch.tensor([0,1,2,3,4,0],device='cuda:0');codes=torch.tensor([0,0,1,1,2,2],device='cuda:0')
    mass=torch.full((6,),1/6,device='cuda:0')
    a=compare_step(model,transport,views,ci,cv,labels,mass,codes,mass,'A',clock,microbatch=6)
    b=compare_step(model,None,views[:1],ci[:1],cv[:1],labels,mass,codes,mass,'B',clock,microbatch=6)
    model.eval().requires_grad_(False);before=_state(model)
    view={k:v for k,v in views[0].items() if k!='ssl_mask'}
    with torch.inference_mode():
        expected,h=forward_visits(model,view,ci[0],cv[0],6,microbatch=6,guard=clock.guard)
        other,_=forward_visits(model,view,ci[0],cv[0],6,microbatch=4,guard=clock.guard);_close(expected,other)
    c.require(tuple(expected.shape)==(6,5) and tuple(h.shape)==(6,192),'assembled fusion192 DOM5 inference')
    payload_ref=_save_torch(home/'model.pt',dict(model={k:v.detach().cpu().clone() for k,v in model.state_dict().items()},
        codec=codec,statistics=stats,synthetic_only=True,production_complete=False),guard=clock.guard)
    payload=torch.load(c.fs(ROOT/payload_ref['path']),map_location='cpu',weights_only=True)
    reloaded=build_fixed_fusion_model(cfg,vocab,graphs.build_graphs(),5,stats)
    reloaded.load_state_dict(payload['model'],strict=True);reloaded.eval();validate_fixed_statistics(reloaded,stats)
    with torch.inference_mode():
        replay,_=forward_visits(reloaded,view,ci[0],cv[0],6,microbatch=6,guard=clock.guard);_close(expected,replay)
    c.require(_unchanged(model,before),'synthetic inference/checkpoint checks preserve original state')
    result=dict(passed=True,synthetic_only=True,A=a,B=b,checkpoint=payload_ref,
        fixed_BN_registry=batchnorm_registry(model),task_independent_A_initialization_exact=True,
        head_reset_preserves_A=True,checkpoint_fixed_implementation_reconstructed=True,
        eval_microbatch_invariant=True,real_numeric_reads=0,production_endpoint=False,seconds=perf_counter()-started)
    del model,reloaded,transport,views
    gc.collect();torch.cuda.empty_cache()
    return _put(home/'complete.json',result)


def _prepare_real(clock,book,role,home):
    from .reader import Q4F1Reader
    from .fit import build_fixed_fusion_model
    reader=Q4F1Reader(book,'S1-DOM-vless-1',2,'Full-P',clock).set_phase('A')
    codec=reader.prepare_raw(True);scale=reader.fit_stat_scale();statistics=read_ref(role['statistics'])
    c.require(statistics['train_post_ids']==sorted(r['session_id'] for r in reader.train) and
              statistics['codec_sha256']==c.digest(codec),'exact i2 existing fixed post-population and codec')
    cfg,vocab=field_codec.write_model_files(codec,Path(home)/'codec')
    torch.manual_seed(SEED);model=build_fixed_fusion_model(cfg,vocab,graphs.build_graphs(),5,statistics)
    return reader,codec,scale,statistics,model


def real_equivalence(clock,book,role,home):
    from .fit import views
    started=perf_counter();clock.guard();home=Path(home)
    reader,codec,scale,statistics,model=_prepare_real(clock,book,role,home)
    scale_ref=_put(home/'stat-scale.json',scale)
    labels,quality=weights(reader.train,reader.scope['classes'],reader.scope['label'])
    full_y=torch.tensor(labels,device='cuda:0',dtype=torch.long)
    full_mass=torch.tensor(quality,device='cuda:0',dtype=torch.float32)
    batch=stage_b_schedule(reader.train,SEED+410000,1)[0];idx=batch['indices'];selected=torch.tensor(idx,device='cuda:0')
    reader.set_phase('B');vv,ci,cv=views(reader,idx,codec,'B',0,SEED)
    codes=torch.arange(30,device='cuda:0');mass=full_mass[selected]*batch['mass_multiplier']
    b=compare_step(model,None,vv,ci,cv,full_y[selected],mass,codes,mass,'B',clock)
    contents=sorted({r['content_id'] for r in reader.train})[:3]
    idx=[j for j,row in enumerate(reader.train) if row['content_id'] in contents]
    c.require(len(idx)==6,'exact three URLs/two training repetitions for bounded A6 replay')
    y=full_y[torch.tensor(idx,device='cuda:0')]
    codes=torch.tensor([contents.index(reader.train[j]['content_id']) for j in idx],device='cuda:0')
    mass=torch.full((6,),1/6,device='cuda:0');reader.set_phase('A');vv,ci,cv=views(reader,idx,codec,'A',0,SEED)
    a=compare_step(model,build_fusion_transport(seed=SEED+200000),vv,ci,cv,y,mass,codes,mass,'A',clock)
    validate_fixed_statistics(model,statistics)
    result=dict(passed=True,A=a,B=b,inner_repeat=2,training_members=len(reader.train),
        statistic_scale_sha256=c.digest(scale),statistic_scale=scale_ref,fixed_statistics=role['statistics'],
        production_endpoint=False,real_disposable_updates=4,validation_reads=0,test_reads=0,
        raw_capture_reads=0,pre_numeric_reads_restricted_to_A_training=True,seconds=perf_counter()-started,
        peak_allocated_bytes=torch.cuda.max_memory_allocated())
    del model,reader,vv
    gc.collect();torch.cuda.empty_cache()
    return _put(home/'complete.json',result)


def eval_layout_acceptance(model,reader,codec,statistics,clock):
    """Only training post; original 2048 training partition is unchanged."""
    batch=stage_b_schedule(reader.train,SEED+410000,1)[0]
    members=[reader.train[j] for j in batch['indices']]
    c.require(len(members)==30,'bounded thirty training-parent eval comparison')
    source=_state(model);clone=deepcopy(model).eval().requires_grad_(False);before=_state(clone)
    reader.set_phase('B')
    def forward(rows,partition=2048):
        clock.guard();view,ci,cv=reader.batch_rows(rows,'post',codec,split='train')
        c.require('stat178' in view,'same-side full-W statistics attached by new reader')
        with torch.inference_mode():return forward_visits(clone,view,ci,cv,len(rows),microbatch=partition,guard=clock.guard)[0]
    try:
        base=forward(members);partition=forward(members,1024)
        reverse=forward(list(reversed(members))).flip(0)
        split=torch.cat((forward(members[:15]),forward(members[15:])),0)
        for value in (partition,reverse,split):_close(base,value)
        validate_fixed_statistics(clone,statistics)
        c.require(_unchanged(clone,before) and _unchanged(model,source),'eval layout replay leaves original and clone states unchanged')
        return dict(passed=True,train_post_only=True,parents=30,canonical_microbatch=2048,alternative_eval_microbatch=1024,
            packet_partition_max_abs=float((base-partition).abs().max()),
            parent_permutation_max_abs=float((base-reverse).abs().max()),
            parent_batch_split_max_abs=float((base-split).abs().max()),atol=ATOL,rtol=RTOL,
            fixed_buffers_exact=True,training_partition_changed=False,validation_reads=0,test_reads=0)
    finally:del clone


def timing_record(label,phase,complete_ref,result):
    complete=read_ref(complete_ref)
    c.require(complete.get('passed') is True and complete.get('production_complete') is False,
              'timing endpoint is accepted engineering only')
    step_seconds=list(result.get('step_seconds',complete.get('step_seconds',[])))
    c.require(len(step_seconds)==3 and all(np.isfinite(v) and v>0 for v in step_seconds),'three finite cold/warm update measurements')
    count=complete.get('physical_A_updates') if phase=='A' else complete.get('physical_B_updates')
    c.require(count==3,'engineering timing endpoint contains exactly three physical updates')
    return dict(passed=True,label=label,phase=phase,complete=complete_ref,physical_updates=3,
        visits=60 if phase=='A' else 30,step_seconds=step_seconds,cold_seconds=step_seconds[0],
        warm_seconds=step_seconds[1:],warm_min_seconds=min(step_seconds[1:]),warm_max_seconds=max(step_seconds[1:]),
        train_seconds=result.get('train_seconds',complete.get('train_seconds')),
        endpoint_total_seconds=complete.get('seconds'),production_complete=False,
        reusable_for_production=False)


def typed_readback_acceptance(result,reader,complete_ref,clock,*,require_cuda=True):
    """New typed engineering B reload, never a production model or new fit."""
    from .fit import read_snapshot,build_fixed_fusion_model
    clock.guard();live=result['model'];live_state=_state(live)
    live_modes=[module.training for module in live.modules()]
    c.require(not require_cuda or next(live.parameters()).device.type=='cuda','typed model replay uses CUDA')
    complete,payload=read_snapshot(complete_ref,purpose='engineering',guard=clock.guard)
    rejected=False
    try:read_snapshot(complete_ref,purpose='production',guard=clock.guard)
    except (RuntimeError,ValueError):rejected=True
    c.require(rejected,'engineering B snapshot must be rejected for production use')
    statistics=read_ref(complete['statistics'])
    c.require(payload['codec']==result['codec'] and payload['stat_scale']==result['stat_scale'],
              'typed reload preserves exact field codec and full-W statistical scale')
    restored=build_fixed_fusion_model(ROOT/complete['model_config']['path'],ROOT/complete['vocabulary']['path'],
        graphs.build_graphs(),5,statistics)
    restored.load_state_dict(payload['model'],strict=True);validate_fixed_statistics(restored,statistics)
    restored.eval();restored.requires_grad_(False)
    baseline=deepcopy(live).eval().requires_grad_(False)
    initial_restored=_state(restored)
    batch=stage_b_schedule(reader.train,SEED+410000,1)[0]
    members=[reader.train[j] for j in batch['indices']]
    reader.set_phase('B');view,ci,cv=reader.batch_rows(members,'post',result['codec'],split='train')
    c.require(len(members)==30 and 'stat178' in view,'typed replay only on thirty legal training post visits')
    with torch.inference_mode():
        expected,_=forward_visits(baseline,view,ci,cv,30,microbatch=2048,guard=clock.guard)
        observed,_=forward_visits(restored,view,ci,cv,30,microbatch=2048,guard=clock.guard)
    _close(expected,observed)
    c.require(_unchanged(live,live_state) and live_modes==[module.training for module in live.modules()] and
              _unchanged(restored,initial_restored),'typed readback preserves live mode/state and restored fixed buffers')
    value=dict(passed=True,complete=complete_ref,snapshot=complete['snapshots']['engineering-final'],
        typed_schema=payload['schema'],fixed_implementation_reconstructed=True,strict_state_restoration=True,
        exact_coordinates_preserved=True,production_use_rejected=True,training_post_parents=30,
        maximum_abs_logit_error=float((expected-observed).abs().max()),atol=ATOL,rtol=RTOL,
        live_mode_and_state_unchanged=True,restored_state_unchanged=True,new_optimizer_steps=0,
        validation_reads=0,test_reads=0,business_scoring=False)
    del baseline,restored
    gc.collect();torch.cuda.empty_cache()
    return value


def time_assets(clock,book,role,home):
    from .reader import Q4F1Reader
    from .fit import produce_a,fit_b
    home=Path(home);clock.guard();records=[];receipts={}
    pair=Q4F1Reader(book,'S1-DOM-vless-1',2,'Full-P',clock)
    a=produce_a(pair,RECIPE,SEED,role['statistics'],home=home/'A60',engineering=True,steps=3)
    aref=a.get('complete',a.get('complete_ref'));records.append(timing_record('inner-A60','A',aref,a));receipts['A']=aref
    # Preserve only the authenticated engineering asset descriptor, not a live
    # model or the large legal-training packet cache across buckets.
    init={key:a[key] for key in ('complete','complete_ref','asset') if key in a}
    del a,pair;gc.collect();torch.cuda.empty_cache();clock.guard()
    pure=Q4F1Reader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
    s=fit_b(pure,RECIPE,SEED,role['statistics'],home=home/'JS-B30',engineering=True,steps=3)
    sref=s.get('complete',s.get('complete_ref'));records.append(timing_record('inner-JS-B30','B',sref,s));receipts['JS']=sref
    layout=eval_layout_acceptance(s['model'],pure,s['codec'],read_ref(role['statistics']),clock)
    readback=typed_readback_acceptance(s,pure,sref,clock)
    del s,pure;gc.collect();torch.cuda.empty_cache();clock.guard()
    pair=Q4F1Reader(book,'S1-DOM-vless-1',2,'Full-P',clock)
    p=fit_b(pair,RECIPE,SEED,role['statistics'],home=home/'JP-B30',engineering=True,steps=3,init_asset=init)
    pref=p.get('complete',p.get('complete_ref'));records.append(timing_record('inner-JP-B30','B',pref,p));receipts['JP']=pref
    c.require(set(receipts)=={'A','JS','JP'},'both methods get the same fixed timing policy')
    value=dict(passed=True,buckets=records,receipts=receipts,eval_layout=layout,typed_snapshot_readback=readback,physical_A_updates=3,
        physical_B_updates=6,engineering_A_only_initializes_engineering_B=True,
        all_endpoints_nonproduction=True,production_initialization_allowed=False,
        no_business_scoring=True,validation_reads=0,test_reads=0)
    del p,pair;gc.collect();torch.cuda.empty_cache()
    return _put(home/'complete.json',value)


def run(clock,book,roles,home):
    """Root-owned, fixed P1 sequence; never starts the production matrix."""
    clock.guard();started=perf_counter();home=Path(home)
    c.require(c.OUT==OLD_OUT and home.absolute().is_relative_to(OUT),'fresh Q4-F1 output owner')
    role=_role(roles,2)
    clock.progress('Q4-F1-engineering',stage_detail='synthetic',production_authorized=False)
    synthetic=synthetic_acceptance(clock,home/'synthetic')
    c.require(read_ref(synthetic).get('passed') is True,'synthetic fixed-fusion acceptance before real observations')
    clock.guard();clock.progress('Q4-F1-engineering',stage_detail='real-equivalence',production_authorized=False)
    real=real_equivalence(clock,book,role,home/'real-equivalence')
    c.require(read_ref(real).get('passed') is True,'bounded real retain/replay acceptance before timing updates')
    clock.guard();clock.progress('Q4-F1-engineering',stage_detail='timing',production_authorized=False)
    timing=time_assets(clock,book,role,home/'timing')
    clock.guard()
    records=read_ref(timing)
    c.require(read_ref(synthetic)['passed'] and read_ref(real)['passed'] and records['passed'],
              'all fixed engineering checks passed before budget discussion')
    result=dict(passed=True,schema='PTT-Q4-F1-engineering-complete-v1',synthetic=synthetic,
        real_equivalence=real,timing=timing,receipts=records['receipts'],buckets=records['buckets'],
        full_size_retained_A_executed=False,real_equivalence_A_visits=6,real_equivalence_B_visits=30,
        real_disposable_A_updates=2,real_disposable_B_updates=2,
        timing_A_updates=3,timing_B_updates=6,all_short_assets_nonproduction=True,
        heldout_numeric_reads=0,outer_test_reads=0,validation_pre_reads=0,
        new_scientific_model=False,production_started=False,production_budget_pending=True,
        seconds=perf_counter()-started,activity_seconds=clock.activity())
    clock.event('q4_f1_engineering_complete',synthetic=synthetic,real_equivalence=real,timing=timing,
                production_started=False,heldout_reads=0)
    return _put(home/'complete.json',result)
