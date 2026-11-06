"""Artificial original-risk and closed-reader checks; no production tensors."""
from __future__ import annotations
import copy
import math
import torch
import torch.nn.functional as F
import common as c
import training


def _reject(fn):
    try:fn()
    except (RuntimeError,ValueError,PermissionError,KeyError):return
    raise AssertionError('Expected artificial training-interface rejection')


def run():
    c.require(torch.cuda.is_available(),'CUDA64 training-interface synthetic acceptance')
    device=torch.device('cuda');generator=torch.Generator(device=device).manual_seed(2026103103)
    x=torch.randn((288,167),generator=generator,device=device,dtype=torch.float64)*.05
    y=torch.arange(6,device=device).repeat_interleave(48)
    mass=torch.full((288,),1/288,device=device,dtype=torch.float64)
    data=dict(x=x,y=y,mass=mass)
    state=dict(weight=torch.randn((6,167),generator=generator,device=device,dtype=torch.float64)*.01,
               bias=torch.randn((6,),generator=generator,device=device,dtype=torch.float64)*.02)
    nr=training.backend();value,g,log=nr.audit_details(state,data,t=4.)
    z=x@state['weight'].T+state['bias']
    r=(z.softmax(1)-F.one_hot(y,6).to(x.dtype))*mass[:,None]
    direct=torch.cat([r.T@x+.005*state['weight'],r.sum(0)[:,None]],1)
    direct_value=(F.cross_entropy(z,y,reduction='none')*mass).sum()+.0025*state['weight'].square().sum()
    c.require(float((g-direct).abs().max())<1e-10 and abs(float(value-direct_value))<1e-10,
        'artificial original hard CE and W-only L2 independently match')
    c.require(log['lambda_x']==.0025 and log['bias_regularized'] is False,'same effective regularization')
    c.require(nr.POLICY==training.POLICY,'same bounded original NR2 policy')
    zero=dict(weight=torch.zeros_like(state['weight']),bias=torch.zeros_like(state['bias']))
    flat=dict(weight=zero['weight'],bias=torch.full_like(zero['bias'],3.))
    zero_data=dict(data,x=torch.zeros_like(x))
    az=training.audit(zero,zero_data);af=training.audit(flat,zero_data)
    c.require(abs(az['objective']-math.log(6))<1e-12 and abs(af['objective']-az['objective'])<1e-12
        and az['regularization']==af['regularization']==0.,'common bias unpenalized and harmless')
    _reject(lambda:training.audit(state,data))
    fp=training.fingerprint(data);changed=dict(data,mass=mass.clone());changed['mass'][0]+=1e-8
    c.require(fp!=training.fingerprint(changed),'fingerprint includes exact row mass')
    changed=dict(data,x=x.clone());changed['x'][0,0]+=1e-8
    c.require(fp!=training.fingerprint(changed),'fingerprint includes exact input bytes')
    # Exact capability rejection must precede common.checked, which is the
    # only byte/hash boundary used by the source-only reader.
    touched=[];old=c.checked
    def forbidden_open(*a,**kw):touched.append((a,kw));raise AssertionError('must reject before open')
    c.checked=forbidden_open
    try:
        for key in ('outputs/actual-H/tensor.pt','../outside.pt','F:/outside.pt','outputs\\alias.pt'):
            _reject(lambda key=key:training._READER._check(key,'a'*64))
        _reject(lambda:training._READER.load_scope(dict(id='outer/f0/forbidden',level='outer')))
    finally:c.checked=old
    c.require(not touched,'unknown or outer input rejected before byte access')
    # No fit call is made. The real backend is evaluated only on artificial
    # data; gate rejection tests cannot create a new accepted endpoint.
    torch.cuda.synchronize()
    return dict(passed=True,artificial_only=True,device='cuda',dtype='float64',rows=288,
        original_objective_abs_error=abs(float(value-direct_value)),
        analytic_gradient_abs_error=float((g-direct).abs().max()),
        independent_autograd_error=log['gradient_replay_error'],
        original_stationarity_gate_preserved=True,bias_regularized=False,
        zero_common_bias_invariant=True,unknown_paths_rejected_before_open=True,
        rejected_unknown_routes=5,model_parameter_loads=0,production_training_tensor_reads=0,
        new_classifier_fits=0,query_reads=0,H_reads=0,dependency_changes=False)
