"""Artificial-only MUR1 soft objective / NR2 qualification.

All arrays are made in memory. No production package, model, query or held
sample is opened, and this file does not authorize full scientific fitting.
"""
from __future__ import annotations
import time
import types
import torch
import torch.nn.functional as F


def run(m):
    started=time.perf_counter();m._guard()
    require=m.require;g=torch.Generator(device='cpu').manual_seed(2026103103)
    n=24;x=torch.randn((n,167),generator=g,dtype=torch.float64)*.2
    y=torch.arange(6,dtype=torch.long).repeat_interleave(4)
    mass=torch.full((n,),1/n,dtype=torch.float64)
    teacher=(torch.randn((n,6),generator=g,dtype=torch.float64)*.3).softmax(1)
    keep=torch.arange(n)%4<2;teacher[~keep]=0.
    nu=keep.to(torch.float64)/int(keep.sum())
    theta=torch.randn((6,168),generator=g,dtype=torch.float64)*.03
    data=dict(x=x,y=y,mass=mass)
    cpu_value,cpu_grad,cpu_log=m._audit_packed(theta,data,teacher,nu,.05)
    folded=m.folded_objective(theta,data,teacher,nu,.05)
    require(abs(float(cpu_value)-float(folded))<1e-10,'synthetic original/folded objectives')
    require(abs(cpu_log['augmented_data_mass']-1.05)<1e-12,'positive tau data mass remains1.05')
    # Tau0 mathematics must match the authenticated hard objective/gradient.
    zero_v,zero_g,_=m._audit_packed(theta,data,teacher,nu,0.)
    old=m._numeric();hard_v,hard_g,_=old.audit(theta,x,y,mass,4.,None)
    require(abs(float(zero_v)-float(hard_v))<1e-10 and
            float((zero_g-hard_g).abs().max())<1e-10,'tau0 exact hard-risk mathematical degeneration')
    direction=torch.randn(theta.shape,generator=g,dtype=torch.float64)
    direction/=direction.norm();analytic=float((cpu_grad*direction).sum());fd=[]
    for h in (1e-4,1e-5):
        plus=m.original_objective(theta+h*direction,data,teacher,nu,.05)
        minus=m.original_objective(theta-h*direction,data,teacher,nu,.05)
        error=abs(float((plus-minus)/(2*h))-analytic)
        require(error<1e-8,'synthetic independent directional finite difference')
        fd.append(dict(step=h,error=error))
    q=old.basis(x);size=6*167;common=theta[:,167].mean()
    u=torch.cat([theta[:,:167].reshape(-1),q.T@theta[:,167]])
    def decode(v):return torch.cat([v[:size].reshape(6,167),(q@v[size:]+common)[:,None]],1)
    hvdir=torch.randn(u.shape,generator=g,dtype=torch.float64);hvdir/=hvdir.norm()
    h=m.reduced_hessian(theta,data,teacher,nu,.05)
    _,ad_hv=torch.autograd.functional.hvp(lambda v:m.original_objective(decode(v),data,teacher,nu,.05),u,hvdir)
    h_error=float((h@hvdir-ad_hv).abs().max())
    require(h.shape==(1007,1007) and h_error<1e-10 and float((h-h.T).abs().max())<1e-10,
            'original penalized W/unpenalized five-bias Hessian and AD-vector replay')
    shifted=theta.clone();shifted[:,167]+=3.25
    shift_error=abs(float(m.original_objective(shifted,data,teacher,nu,.05))-float(cpu_value))
    require(shift_error<1e-10,'common bias translation has no artificial penalty')
    # Zero probabilities are valid teacher components; nonprotected rows may
    # be all zero. No epsilon/clipping changes the target distribution.
    sparse=teacher.clone();sparse[keep]=F.one_hot(y[keep],6).to(torch.float64)
    _,_,sparse_log=m._audit_packed(theta,data,sparse,nu,.05)
    failures=[]
    bad_cases=[]
    for name,index in [('teacher_nan',0),('teacher_negative',1),('teacher_not_distribution',2)]:
        bad=teacher.clone()
        if index==0:bad[0,0]=float('nan')
        elif index==1:bad[0,0]=-.1
        else:bad[0]*=2
        bad_cases.append((name,bad,nu,.05))
    badnu=nu.clone();badnu[0]=-.1;bad_cases.append(('negative_protection',teacher,badnu,.05))
    bad_cases.append(('unregistered_tau',teacher,nu,.1))
    for name,p,v,tau in bad_cases:
        try:m._inputs(data,p,v,tau)
        except RuntimeError:failures.append(name)
    require(len(failures)==len(bad_cases),'synthetic malformed targets/protection/tau rejected')
    require(torch.cuda.is_available(),'CUDA synthetic verification required')
    cuda={k:v.cuda() for k,v in data.items()};p_cuda=teacher.cuda();nu_cuda=nu.cuda();theta_cuda=theta.cuda()
    gpu_value,gpu_grad,gpu_log=m._audit_packed(theta_cuda,cuda,p_cuda,nu_cuda,.05)
    objective_cpu_cuda_error=abs(float(cpu_value)-float(gpu_value))
    gradient_cpu_cuda_error=float((cpu_grad-gpu_grad.cpu()).abs().max())
    require(objective_cpu_cuda_error<1e-10 and gradient_cpu_cuda_error<1e-10,'CPU/CUDA64 original objective and gradient')
    cuda_h=m.reduced_hessian(theta_cuda,cuda,p_cuda,nu_cuda,.05)
    hessian_cpu_cuda_error=float((h-cuda_h.cpu()).abs().max())
    require(hessian_cpu_cuda_error<1e-10,'CPU/CUDA64 exact original Hessian')
    # Exercise the inherited Newton control flow with per-fit soft audit
    # bindings, independently of whether synthetic LBFGS reaches its phase cap.
    globals_=dict(old.newton.__globals__)
    globals_['audit']=lambda th,xx,yy,mm,tt,kappa=None:m._audit_packed(th,cuda,p_cuda,nu_cuda,.05)
    newton=types.FunctionType(old.newton.__code__,globals_,'synthetic_mur1_soft_newton',old.newton.__defaults__)
    newton_log=dict(function_evaluations=0)
    newton_theta=newton(torch.zeros_like(theta_cuda),cuda['x'],cuda['y'],cuda['mass']+.05*nu_cuda,4.,newton_log,None)
    _,_,newton_audit=m._audit_packed(newton_theta,cuda,p_cuda,nu_cuda,.05)
    require(newton_audit['max_gradient']<=1e-5 and newton_log['newton_updates']<=32,'bounded inherited Newton soft-target endpoint')
    # One fully artificial, registered-size fit confirms closure/line search,
    # return schema and independent final gates without touching real samples.
    nf=1488;yf=torch.arange(6,dtype=torch.long).repeat_interleave(nf//6)
    xf=torch.randn((nf,167),generator=g,dtype=torch.float64)*.03
    mf=torch.full((nf,),1/nf,dtype=torch.float64)
    pf=torch.zeros((nf,6),dtype=torch.float64);vf=torch.zeros(nf,dtype=torch.float64)
    for label in range(6):
        row=label*(nf//6);pf[row]=torch.randn((6,),generator=g,dtype=torch.float64).softmax(0);vf[row]=1/6
    fitdata=dict(x=xf.cuda(),y=yf.cuda(),mass=mf.cuda())
    fitted,fitlog=m.fit(fitdata,pf.cuda(),vf.cuda(),.05,dict(synthetic_only=True,seed=2026103103))
    final=m.audit(fitted,fitdata,pf.cuda(),vf.cuda(),.05)
    require(fitlog['accepted'] and final['accepted'] and fitlog['newton_updates']<=32 and
            fitlog['lbfgs_updates']<=1024 and fitlog['function_evaluations']<=20000,'synthetic full NR2 accepted endpoint')
    return dict(passed=True,version='MUR1-artificial-soft-KL-qualification-v1',
        original_folded_objective_error=abs(float(cpu_value)-float(folded)),
        objective_replay_error=cpu_log['objective_replay_error'],gradient_replay_error=cpu_log['gradient_replay_error'],
        hessian_vector_error=h_error,common_bias_shift_error=shift_error,directional_checks=fd,
        objective_CPU_CUDA_error=objective_cpu_cuda_error,gradient_CPU_CUDA_error=gradient_cpu_cuda_error,
        Hessian_CPU_CUDA_error=hessian_cpu_cuda_error,zero_teacher_probabilities_accepted=True,
        sparse_teacher_gradient_error=sparse_log['gradient_replay_error'],negative_cases_rejected=failures,
        synthetic_newton_updates=newton_log['newton_updates'],synthetic_newton_final_gradient=newton_audit['max_gradient'],
        synthetic_full_fit=fitlog,synthetic_full_fit_independent_audit=final,
        production_reads=0,H_reads=0,query_reads=0,target_U_training_numeric_reads=0,
        synthetic_model_fits=1,production_model_fits=0,seconds=time.perf_counter()-started)
