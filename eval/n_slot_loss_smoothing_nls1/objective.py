"""NLS1 fixed N-slot loss; no data readers, fits or mutable task state."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import time
import torch
import torch.nn.functional as F

VERSION = 'NLS1-N-slot-tau-times-CE-v1'
L2 = .0025
N_MASS = 1/30
TEMPERATURES = (1., .25)


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('NLS1 objective: '+str(message))


def source_sha():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def mask_sha256(mask):
    require(torch.is_tensor(mask) and mask.dtype==torch.bool,'boolean mask hash')
    return hashlib.sha256(mask.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def temperature(mask, x, tau):
    """Return explicit row temperatures; no loss weight is changed here."""
    require(torch.is_tensor(mask) and torch.is_tensor(x) and x.ndim==2,
            'explicit N mask and design tensors')
    require(mask.dtype==torch.bool and mask.shape==(len(x),) and mask.device==x.device,
            'same-device boolean N mask, never inferred from labels or values')
    require(x.dtype==torch.float64 and math.isfinite(float(tau)) and float(tau) in TEMPERATURES,
            'float64 and registered temperature one or quarter')
    return torch.where(mask,x.new_tensor(float(tau)),x.new_tensor(1.))


def _validate(state,x,y,mass,mask,tau):
    t=temperature(mask,x,tau)
    require(x.shape[1]==167 and y.shape==mass.shape==(len(x),) and y.dtype==torch.long,
            'x167, six-class label and row-mass shapes')
    require(y.device==mass.device==x.device and mass.dtype==x.dtype,
            'same-device labels and original float64 masses')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all()) and
            bool((mass>0).all()) and bool(((y>=0)&(y<6)).all()),'finite design and positive six-class masses')
    require(not x.requires_grad and not mass.requires_grad,'fixed designs and masses')
    require(abs(float(mass.sum())-1.)<1e-12 and
            float((F.one_hot(y,6).to(x.dtype).T@mass-1/6).abs().max())<1e-12,
            'original total and class masses')
    expected=N_MASS if bool(mask.any()) else 0.
    require(abs(float(mass[mask].sum())-expected)<1e-12,
            'original N mass one thirtieth or explicit no-N reference, exactly once')
    require(isinstance(state,dict) and {'weight','bias'}<=set(state),'explicit W and bias')
    w,b=state['weight'],state['bias']
    require(w.shape==(6,167) and b.shape==(6,) and
            w.device==b.device==x.device and w.dtype==b.dtype==x.dtype and
            bool(torch.isfinite(w).all()) and bool(torch.isfinite(b).all()),'finite same-device W/b')
    local=state.get('local_weight')
    require(local is None or (local.shape==(6,0) and local.device==x.device and local.dtype==x.dtype),
            'no local features in this experiment')
    return t


def fingerprint(mask,mass,tau):
    return dict(version=VERSION,source_sha256=source_sha(),
        formula='sum_i mass_i * tau_i * CE(logits_i/tau_i,y_i) + .0025*||W||^2',
        temperature=float(tau),other_temperature=1.,temperature_outside_CE_prefactor=True,
        N_mask_sha256=mask_sha256(mask),
        N_rows=int(mask.sum()),N_mass=float(mass[mask].sum()),total_mass=float(mass.sum()),
        lambda_W=L2,bias_regularized=False,features=0,maximum_logit_gradient_scale_unchanged=True)


def value_gradient(state,x,y,mass,mask,tau):
    """Closed-form original-coordinate objective and 6x168 W/b gradient."""
    t=_validate(state,x,y,mass,mask,tau);w,b=state['weight'],state['bias']
    z=x@w.T+b; scaled=z/t[:,None]
    losses=t*(scaled.logsumexp(1)-scaled.gather(1,y[:,None]).squeeze(1))
    weighted=(mass*losses).sum();ridge=L2*w.square().sum()
    error=(scaled.softmax(1)-F.one_hot(y,6).to(x.dtype))*mass[:,None]
    gradient=torch.cat([error.T@x+2*L2*w,error.sum(0)[:,None]],1)
    ordinary=F.cross_entropy(z,y,reduction='none')
    require(bool(torch.isfinite(weighted+ridge)) and bool(torch.isfinite(gradient).all()),
            'finite original objective and analytic gradient')
    info=dict(objective=float(weighted+ridge),data_CE=float(weighted),linear_L2=float(ridge),
        local_L2=0.,regularization=float(ridge),max_gradient=float(gradient.abs().max()),
        weighted_N_loss=float((mass[mask]*losses[mask]).sum()),
        weighted_N_ordinary_CE=float((mass[mask]*ordinary[mask]).sum()),
        weighted_XAT_CE=float((mass[~mask]*ordinary[~mask]).sum()),
        n_loss_temperature=float(tau),N_rows=int(mask.sum()),N_mass=float(mass[mask].sum()),
        other_temperature=1.,temperature_outside_CE_prefactor=True,
        lambda_x=L2,bias_regularized=False,row_count=len(x),dimensions=167,
        local_dimensions=0,original_gradient_shape=[6,168])
    return weighted+ridge,gradient,info


def independent_value(state,x,y,mass,mask,tau):
    """AD reference uses native cross_entropy, independently of closed form."""
    t=temperature(mask,x,tau);z=x@state['weight'].T+state['bias']
    return (mass*t*F.cross_entropy(z/t[:,None],y,reduction='none')).sum()+L2*state['weight'].square().sum()


def synthetic(guard=None):
    """No real reads or fitting: independently check formulas and gradients."""
    guard=guard or (lambda:None);start=time.perf_counter();guard()
    require(torch.cuda.is_available(),'CUDA64 synthetic required')
    gen=torch.Generator().manual_seed(2026110419)
    x=torch.randn((12,167),generator=gen,dtype=torch.float64,device='cpu').to('cuda')*.2
    y=torch.arange(12,device='cuda')%6;mask=torch.arange(12,device='cuda')<6
    mass=x.new_empty(12);mass[:6]=N_MASS/6;mass[6:]=(1-N_MASS)/6
    state=dict(weight=(torch.randn((6,167),generator=gen,dtype=torch.float64)*.03).to('cuda'),
               bias=(torch.randn(6,generator=gen,dtype=torch.float64)*.03).to('cuda'))
    cases=[]
    for tau in TEMPERATURES:
        guard();value,raw,info=value_gradient(state,x,y,mass,mask,tau)
        ad={k:v.clone().requires_grad_() for k,v in state.items()}
        ref=independent_value(ad,x,y,mass,mask,tau)
        gw,gb=torch.autograd.grad(ref,(ad['weight'],ad['bias']))
        oe=abs(float(value)-float(ref));ge=float((raw-torch.cat([gw,gb[:,None]],1)).abs().max())
        require(oe<1e-10 and ge<1e-10,'independent objective/gradient replay')
        cases.append(dict(tau=tau,objective_error=oe,gradient_error=ge))
    zero={k:torch.zeros_like(v) for k,v in state.items()}
    _,g1,_=value_gradient(zero,x,y,mass,mask,1.);_,gq,_=value_gradient(zero,x,y,mass,mask,.25)
    require(float((g1-gq).abs().max())<1e-12,'zero-logit gradient unchanged by external tau prefactor')
    v1,_,_=value_gradient(state,x,y,mass,mask,1.)
    direct=(mass*F.cross_entropy(x@state['weight'].T+state['bias'],y,reduction='none')).sum()+L2*state['weight'].square().sum()
    require(abs(float(v1-direct))<1e-10,'tau one exactly replays ordinary CE')
    no_n=torch.zeros_like(mask)
    vs1,gs1,_=value_gradient(state,x,y,mass,no_n,1.)
    vsq,gsq,_=value_gradient(state,x,y,mass,no_n,.25)
    require(torch.equal(vs1,vsq) and torch.equal(gs1,gsq),
            'explicit no-N S reference is exactly unchanged at quarter temperature')
    z=x@state['weight'].T+state['bias'];t=temperature(mask,x,.25)
    require(bool((t[~mask]==1.).all()) and bool((t[mask]==.25).all()),'XAT row temperatures remain one')
    # An omitted outer prefactor gives a fourfold N-only logit gradient.
    zz=z.detach().requires_grad_();correct=(mass*t*F.cross_entropy(zz/t[:,None],y,reduction='none')).sum()
    gc=torch.autograd.grad(correct,zz)[0]
    zz=z.detach().requires_grad_();wrong=(mass*F.cross_entropy(zz/t[:,None],y,reduction='none')).sum()
    bad=torch.autograd.grad(wrong,zz)[0]
    require(float((bad[mask]-4*gc[mask]).abs().max())<1e-12 and
            float((bad[~mask]-gc[~mask]).abs().max())<1e-12,'outer tau coefficient is essential and applied once')
    rejected=[]
    for kind in ('NaN','Inf','mask_float','temperature_zero','wrong_N_mass'):
        xx=x.clone();mm=mask;ww=mass.clone();tt=.25
        if kind=='NaN':xx[0,0]=float('nan')
        elif kind=='Inf':xx[0,0]=float('inf')
        elif kind=='mask_float':mm=mask.to(x.dtype)
        elif kind=='temperature_zero':tt=0.
        else:ww=mass.roll(6)
        try:value_gradient(state,xx,y,ww,mm,tt)
        except RuntimeError:rejected.append(kind)
    require(len(rejected)==5,'invalid inputs rejected rather than fallback')
    return dict(passed=True,synthetic_only=True,CUDA64=True,no_real_reads=True,new_fits=0,
        cases=cases,tau1_CE_exact=True,zero_gradient_equal=True,outer_prefactor_once=True,
        XAT_temperature1=True,no_N_S_exact_alias=True,N_mass=N_MASS,rejected=rejected,seconds=time.perf_counter()-start)
