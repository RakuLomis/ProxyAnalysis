"""Synthetic CUDA acceptance for Q3; no real data or trained endpoint reads."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import json

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from eval.proxytracer_ptt_full.full_model import SingletonSafeBatchNorm1d, canonical_batch
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.test_model import _factory_inputs
from . import model as visiting, trainer


class TinyVisitModel(nn.Module):
    def __init__(self,classes):
        super().__init__()
        self.encoder=nn.Sequential(nn.Linear(4,24),SingletonSafeBatchNorm1d(24),nn.ReLU(),
            nn.Dropout(.3),nn.Linear(24,128),nn.ReLU())
        self.aggregator=nn.Sequential(nn.LayerNorm(128),nn.Linear(128,256),nn.LeakyReLU(),
            nn.Dropout(.3),nn.Linear(256,classes))


def tiny_batch(model,field_values,presence,*,ssl_mask=None):
    values=torch.stack([field_values[k].reshape(-1) for k in sorted(field_values)],1)
    if ssl_mask:
        masks=torch.stack([ssl_mask.get(k,torch.zeros_like(v,dtype=torch.bool)).reshape(-1)
                           for k,v in sorted(field_values.items())],1)
        values=values.masked_fill(masks,0.)
    return values


def rng():return torch.get_rng_state().clone(),torch.cuda.get_rng_state().clone()
def restore(state):
    torch.set_rng_state(state[0]);torch.cuda.set_rng_state(state[1])
def close(a,b):torch.testing.assert_close(a,b,atol=1e-4,rtol=1e-4)


def compare_step(model,view,ci,cv,y,mass,*,microbatch):
    left,right=deepcopy(model),deepcopy(model)
    before={k:v.detach().clone() for k,v in model.state_dict().items()}
    lo=torch.optim.AdamW(left.parameters(),lr=3e-4,weight_decay=1e-4)
    ro=torch.optim.AdamW(right.parameters(),lr=3e-4,weight_decay=1e-4)
    calls={'left':0,'right':0}
    def hook(which):
        def record(_module,_input,_output):calls[which]+=1
        return record
    lh=left.aggregator.register_forward_hook(hook('left'))
    rh=right.aggregator.register_forward_hook(hook('right'))
    initial=rng()
    a=trainer.train_step_visit(left,view,ci,cv,len(y),y,mass,lo,microbatch=microbatch,execution='retain')
    final=rng();restore(initial)
    b=trainer.train_step_visit(right,view,ci,cv,len(y),y,mass,ro,microbatch=microbatch,execution='two_pass')
    lh.remove();rh.remove()
    assert calls=={'left':1,'right':1},calls
    assert all(torch.equal(x,z) for x,z in zip(final,rng())), 'head-inclusive RNG replay'
    assert abs(a['loss']-b['loss'])<1e-5
    grad_error=parameter_error=0.
    left_names=dict(left.named_parameters());right_names=dict(right.named_parameters())
    assert left_names.keys()==right_names.keys()
    for name,p in left_names.items():
        q=right_names[name]
        assert (p.grad is None)==(q.grad is None),name
        if p.grad is not None:
            close(p.grad,q.grad);grad_error=max(grad_error,float((p.grad-q.grad).abs().max()))
        close(p,q);parameter_error=max(parameter_error,float((p-q).abs().max()))
    for name,value in left.named_buffers():
        other=dict(right.named_buffers())[name]
        if value.is_floating_point():close(value,other)
        else:assert torch.equal(value,other),name
    ls,rs=lo.state_dict()['state'],ro.state_dict()['state']
    assert ls.keys()==rs.keys()
    for key in ls:
        assert ls[key].keys()==rs[key].keys()
        for field in ls[key]:close(ls[key][field],rs[key][field])
    close(a['visit_logits'][0],b['visit_logits'][0])
    close(a['visit_representations'][0],b['visit_representations'][0])
    assert any(not torch.equal(value,before[name]) for name,value in right.state_dict().items()
               if name.startswith('aggregator.') and value.is_floating_point()), 'head actually updates'
    return dict(passed=True,loss=a['loss'],gradient_max_abs=grad_error,parameter_max_abs=parameter_error,
        one_head_call_each=True,optimizer_state_equal=True,BN_and_head_inclusive_RNG_equal=True,
        microbatch=microbatch,retain_seconds=a['audit']['seconds'],two_pass_seconds=b['audit']['seconds'])


def encoder_equivalence(model,values,presence,mask):
    results=[]
    for training in (False,True):
        left,right=deepcopy(model),deepcopy(model)
        left.train(training);right.train(training)
        seen=[]
        handle=left.aggregator.register_forward_pre_hook(lambda m,args:seen.append(rng()))
        def forbid(*_):raise AssertionError('packet encoder executed the class head')
        no_head=right.aggregator.register_forward_pre_hook(forbid)
        state=rng()
        with torch.no_grad():
            expected=left(canonical_batch(left,values,presence,ssl_mask=mask),return_packet_repr=True)[2]
            restore(state)
            actual=visiting.encode_packet_repr(right,canonical_batch(right,values,presence,ssl_mask=mask))
        handle.remove();no_head.remove()
        assert len(seen)==1
        assert all(torch.equal(x,z) for x,z in zip(seen[0],rng())), 'encoding consumes no head RNG'
        close(expected,actual)
        assert left.state_dict().keys()==right.state_dict().keys(), 'unchanged tensor state names'
        for name,value in left.named_buffers():
            other=dict(right.named_buffers())[name]
            if value.is_floating_point():close(value,other)
            else:assert torch.equal(value,other),name
        results.append(dict(passed=True,training=training,representation_max_abs=float((expected-actual).abs().max()),
            encoder_BN_equal=True,head_skipped=True,head_prefix_RNG_exact=True))
    return results


def run_synthetic(home):
    if not torch.cuda.is_available():raise RuntimeError('Q3 synthetic CUDA acceptance requires CUDA')
    home=Path(home);home.mkdir(parents=True,exist_ok=True)
    started=perf_counter();torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.manual_seed(2026111401);torch.cuda.manual_seed_all(2026111401)
    cases=[]
    ci=torch.repeat_interleave(torch.arange(6,device='cuda:0'),torch.tensor([5,7,2,9,6,8],device='cuda:0'))
    cv=torch.tensor([0,0,1,2,2,2],device='cuda:0')
    view=dict(field_values={f'f{k}':torch.randn(len(ci),device='cuda:0') for k in range(4)},
              presence=torch.ones(len(ci),5,device='cuda:0'))
    y=torch.tensor([0,1,2],device='cuda:0');mass=torch.tensor([.2,.3,.5],device='cuda:0')
    with patch.object(trainer,'canonical_batch',tiny_batch),\
         patch.object(trainer,'encode_packet_repr',lambda model,batch:model.encoder(batch)),\
         patch.object(trainer,'visit_logits',lambda model,h:model.aggregator(h)):
        for classes in (5,30):
            for micro in (8,16):
                m=TinyVisitModel(classes).cuda()
                cases.append(dict(kind='tiny',classes=classes,**compare_step(m,view,ci,cv,y,mass,microbatch=micro)))
    fixture=home/'fields';fixture.mkdir(exist_ok=True)
    cfg,vocab,graph,values,presence,mask=_factory_inputs(fixture)
    full=visiting.build_visit_model(cfg,vocab,graph,5)
    encoded=encoder_equivalence(full,values,presence,mask)
    ci=torch.tensor([0,0,0,1,1,2,2,2,2,3,4,4],device='cuda:0')
    cv=torch.tensor([0,0,1,1,1],device='cuda:0')
    view=dict(field_values=values,presence=presence,ssl_mask=mask)
    y=torch.tensor([1,3],device='cuda:0');mass=torch.tensor([.5,.5],device='cuda:0')
    cases.append(dict(kind='real-five-expert-synthetic',classes=5,
        **compare_step(full,view,ci,cv,y,mass,microbatch=6)))
    # The actual inference helper pools first and calls the head exactly once.
    full.eval();calls=[]
    handle=full.aggregator.register_forward_hook(lambda *args:calls.append(1))
    with torch.inference_mode():
        logits,h=visiting.forward_visits(full,view,ci,cv,2,microbatch=6)
        assert calls==[1]
        handle.remove()
        close(logits,full.aggregator(h))
    torch.cuda.synchronize()
    return dict(passed=True,synthetic_only=True,real_traffic_reads=0,real_model_loads=0,
        cases=cases,encoder_equivalence=encoded,inference_head_once=True,
        objective='weighted visit CE; no extra division',atol=1e-4,rtol=1e-4,
        CUDA_required=True,seconds=perf_counter()-started)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--home',type=Path,required=True)
    args=parser.parse_args();result=run_synthetic(args.home)
    (args.home/'complete.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(result,sort_keys=True))
