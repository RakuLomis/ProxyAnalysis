"""MUR1 CUDA64 fixed-soft-target LR with unchanged original W regularization.

The authenticated NR2 step and Newton policy are reused in private namespaces.
No training asset, query, model checkpoint or historical controller is read.
The caller owns all numerical inputs and their permission/fingerprint checks.
"""
from __future__ import annotations
import hashlib
import importlib.util
from pathlib import Path
import threading
import time
import types

import torch
import torch.nn.functional as F

POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
            newton_max_updates=32,original_gradient_max=1e-5,
            objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
LAMBDA=.0025
OLD_MODULE='eval/risk_formulation_decomposition_rfd1/readouts.py'
OLD_MODULE_SHA='013aabcd70954cf3be49389ffe2bb46153fc2e91cfcdb0f61107f3d46f65780b'
ROWS=(1488,2944)
_CONFIG=None
_HARD=None
_LOCK=threading.RLock()


def require(ok,message):
    if not bool(ok):raise RuntimeError('MUR1 soft NR2: '+message)


def configure(root,expected,guard,progress):
    """Configure once; expected hashes are inherited, not discovered locally."""
    global _CONFIG,_HARD
    require(callable(guard) and callable(progress),'explicit budget/progress callbacks')
    root=Path(root).resolve();expected=dict(expected)
    digest=expected.get(OLD_MODULE,OLD_MODULE_SHA)
    digest=digest.get('sha256') if isinstance(digest,dict) else digest
    require(digest==OLD_MODULE_SHA,'old readout source matches sealed RFD1 execution')
    key=(str(root),tuple(sorted((k,str(v)) for k,v in expected.items())))
    with _LOCK:
        if _CONFIG is not None:
            require(_CONFIG['key']==key,'immutable configured numerical authority')
            _CONFIG.update(guard=guard,progress=progress)
            return dict(_CONFIG['acceptance'])
        path=root/OLD_MODULE;guard()
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'authenticated old hard NR2 module')
        spec=importlib.util.spec_from_file_location('_mur1_private_authenticated_hard_nr2',path)
        hard=importlib.util.module_from_spec(spec);spec.loader.exec_module(hard)
        # The callable wrappers refer to the MUR1 callbacks even after a
        # bounded controller handoff; no backend rebuild occurs per fit.
        _CONFIG=dict(root=root,expected=expected,key=key,guard=guard,progress=progress)
        try:
            accepted=hard.configure(root,expected,lambda:_guard(),lambda stage,**kw:_progress(stage,**kw))
            require(hard.POLICY==POLICY,'unchanged original NR2 policy')
        except BaseException:
            _CONFIG=None;raise
        _HARD=hard
        result=dict(passed=True,hard_module=OLD_MODULE,hard_module_sha256=digest,
            numerical_sources=accepted['certified_sources'],policy=dict(POLICY),lambda_x=LAMBDA,
            bias_regularized=False,reference_KL_direction='teacher_to_student',
            augmented_mass_not_normalized=True,old_controllers_imported=False)
        _CONFIG['acceptance']=result
        return dict(result)


def _guard():
    require(_CONFIG is not None,'configure before numerical operations')
    _CONFIG['guard']()


def _progress(stage,**kw):
    require(_CONFIG is not None,'configured progress')
    _CONFIG['progress'](stage,**kw)


def hard_backend_module():
    _guard();require(_HARD is not None,'authenticated hard module initialized');return _HARD


def _numeric():return hard_backend_module()._backend()


def _inputs(data,teacher_prob,protect_mass,tau,*,cuda=False,registered=False):
    require(isinstance(data,dict) and all(k in data for k in ('x','y','mass')),'hard x/y/mass risk')
    x,y,mu=data['x'],data['y'],data['mass'];tau=float(tau)
    require(tau in (0.,.05),'registered tau 0 or .05')
    require(all(torch.is_tensor(v) for v in (x,y,mu)) and x.ndim==2 and x.shape[1]==167 and
            x.dtype==mu.dtype==torch.float64 and y.dtype==torch.long and
            y.shape==mu.shape==(len(x),) and x.device==y.device==mu.device and
            bool(torch.isfinite(x).all()) and bool(torch.isfinite(mu).all()) and bool((mu>0).all()) and
            bool(((y>=0)&(y<6)).all()),'finite same-device hard risk coordinates')
    if cuda:require(x.is_cuda,'CUDA64 required; no fitting CPU fallback')
    if registered:require(len(x) in ROWS,'registered source1488 or outer2944 risk')
    require(abs(float(mu.sum())-1.)<1e-12 and
            float((F.one_hot(y,6).to(mu.dtype).T@mu-1/6).abs().max())<1e-12,
            'original hard mass1, each true class1/6')
    require(torch.is_tensor(teacher_prob) and torch.is_tensor(protect_mass) and
            teacher_prob.device==protect_mass.device==x.device and
            teacher_prob.dtype==protect_mass.dtype==x.dtype and
            teacher_prob.shape==(len(x),6) and protect_mass.shape==(len(x),) and
            not teacher_prob.requires_grad and not protect_mass.requires_grad and
            bool(torch.isfinite(teacher_prob).all()) and bool(torch.isfinite(protect_mass).all()) and
            bool((teacher_prob>=0).all()) and bool((protect_mass>=0).all()),'fixed finite teacher and protection')
    protect=protect_mass>0;psum=teacher_prob.sum(1)
    require(bool(protect.any()) and abs(float(protect_mass.sum())-1.)<1e-12 and
            float((F.one_hot(y,6).to(mu.dtype).T@protect_mass-1/6).abs().max())<1e-12 and
            float((psum[protect]-1.).abs().max())<1e-12,'protection mass1/class1/6 and protected teacher distributions')
    if bool((~protect).any()):
        unused=psum[~protect]
        require(bool(((unused.abs()<1e-12)|((unused-1).abs()<1e-12)).all()),'unused teacher rows are zero or distributions')
    return x,y,mu,teacher_prob,protect_mass,tau


def _packed(state,x):
    require(isinstance(state,dict) and all(k in state for k in ('weight','bias')),'weight/bias state')
    w,b=state['weight'],state['bias']
    require(w.shape==(6,167) and b.shape==(6,) and w.device==b.device==x.device and
            w.dtype==b.dtype==x.dtype and bool(torch.isfinite(w).all()) and bool(torch.isfinite(b).all()),
            'finite original full six-class parameters')
    return torch.cat([w,b[:,None]],1)


def _fold(y,mu,p,nu,tau):
    augmented=mu+tau*nu
    targets=(mu[:,None]*F.one_hot(y,6).to(mu.dtype)+tau*nu[:,None]*p)/augmented[:,None]
    constant=tau*(nu*torch.special.xlogy(p,p).sum(1)).sum()
    require(abs(float(augmented.sum())-(1+tau))<1e-12 and
            float((targets.sum(1)-1).abs().max())<1e-12 and bool(torch.isfinite(targets).all()),
            'unnormalized augmented mass1+tau and normalized soft targets')
    return augmented,targets,constant


def original_objective(theta,data,teacher_prob,protect_mass,tau):
    """Direct stable hard CE + teacher-to-student KL + original W L2."""
    x,y,mu,p,nu,tau=_inputs(data,teacher_prob,protect_mass,tau)
    logits=x@theta[:,:167].T+theta[:,167]
    logp=logits.log_softmax(1)
    ce=(mu*(logits.logsumexp(1)-logits.gather(1,y[:,None]).squeeze(1))).sum()
    kl=(nu*(torch.special.xlogy(p,p).sum(1)-(p*logp).sum(1))).sum()
    return ce+tau*kl+LAMBDA*theta[:,:167].square().sum()


def folded_objective(theta,data,teacher_prob,protect_mass,tau):
    x,y,mu,p,nu,tau=_inputs(data,teacher_prob,protect_mass,tau)
    a,q,constant=_fold(y,mu,p,nu,tau);z=x@theta[:,:167].T+theta[:,167]
    return (a*(z.logsumexp(1)-(q*z).sum(1))).sum()+constant+LAMBDA*theta[:,:167].square().sum()


def _audit_packed(theta,data,p,nu,tau):
    x,y,mu=data['x'],data['y'],data['mass'];a,q,constant=_fold(y,mu,p,nu,tau)
    z=x@theta[:,:167].T+theta[:,167];logp=z.log_softmax(1)
    hard_ce=(mu*(z.logsumexp(1)-z.gather(1,y[:,None]).squeeze(1))).sum()
    protected_kl=(nu*(torch.special.xlogy(p,p).sum(1)-(p*logp).sum(1))).sum()
    regularization=LAMBDA*theta[:,:167].square().sum()
    value=hard_ce+tau*protected_kl+regularization
    err=a[:,None]*z.softmax(1)-mu[:,None]*F.one_hot(y,6).to(x.dtype)-tau*nu[:,None]*p
    gradient=torch.cat([err.T@x+2*LAMBDA*theta[:,:167],err.sum(0)[:,None]],1)
    folded=(a*(z.logsumexp(1)-(q*z).sum(1))).sum()+constant+regularization
    with torch.enable_grad():
        independent_theta=theta.detach().clone().requires_grad_()
        iz=x@independent_theta[:,:167].T+independent_theta[:,167]
        # Separate library hard CE and KL are independent of the analytic
        # folded target and residual implementation above.
        independent=(mu*F.cross_entropy(iz,y,reduction='none')).sum()
        independent+=tau*(nu*F.kl_div(F.log_softmax(iz,dim=1),p,reduction='none').sum(1)).sum()
        independent+=LAMBDA*independent_theta[:,:167].square().sum()
        ad=torch.autograd.grad(independent,independent_theta)[0]
    objective_error=max(abs(float(value)-float(independent.detach())),abs(float(value)-float(folded)))
    gradient_error=float((gradient-ad).abs().max())
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(gradient).all()) and
            objective_error<1e-10 and gradient_error<1e-10,'independent original soft-KL objective/gradient replay')
    return value.detach(),gradient.detach(),dict(objective=float(value),hard_CE=float(hard_ce),
        protect_KL=float(protected_kl),weighted_protect_KL=float(tau*protected_kl),
        regularization=float(regularization),reference_entropy_constant=float(constant),
        augmented_data_mass=float(a.sum()),max_gradient=float(gradient.abs().max()),
        objective_replay_error=objective_error,gradient_replay_error=gradient_error,
        folded_objective_error=abs(float(value)-float(folded)),lambda_x=LAMBDA,bias_regularized=False,
        tau=float(tau),t=4.,dimensions=167,classes=6,row_count=len(x),dtype='float64',device=str(x.device))


def audit_details(state,data,teacher_prob,protect_mass,tau):
    _guard();x,_,_,p,nu,tau=_inputs(data,teacher_prob,protect_mass,tau,cuda=True,registered=True)
    return _audit_packed(_packed(state,x),data,p,nu,tau)


def audit(state,data,teacher_prob,protect_mass,tau):
    _,_,log=audit_details(state,data,teacher_prob,protect_mass,tau)
    require(log['max_gradient']<=1e-5,'original-coordinate stationarity qualification')
    return dict(log,accepted=True,policy=dict(POLICY))


def reduced_hessian(theta,data,teacher_prob,protect_mass,tau):
    """Original full penalized W / five unpenalized bias-contrast coordinates."""
    x,y,mu,p,nu,tau=_inputs(data,teacher_prob,protect_mass,tau)
    return _numeric().reduced_hessian(theta,x,y,mu+tau*nu,4.,None)


def fit(data,teacher_prob,protect_mass,tau,context=None):
    _guard();x,y,mu,p,nu,tau=_inputs(data,teacher_prob,protect_mass,tau,cuda=True,registered=True)
    if tau==0.:
        state,log=hard_backend_module().fit(data,context)
        log=dict(log,tau=0.,reference_KL_used=False,soft_solver_delegated_to_original_hard=True)
        return state,log
    numeric=_numeric();augmented,targets,constant=_fold(y,mu,p,nu,tau)
    started=time.perf_counter();ev0,ev1=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True);ev0.record()
    a=torch.cat([x,torch.ones((len(x),1),device=x.device,dtype=x.dtype)],1)
    diagonal=torch.cat([x.new_full((167,),2*LAMBDA),x.new_zeros(1)])
    gram=a.T@(a*augmented[:,None])/6+torch.diag(diagonal)
    l=torch.linalg.cholesky(gram);ax=torch.linalg.solve_triangular(l,a.T,upper=False).T
    v=torch.nn.Parameter(torch.zeros((6,168),device=x.device,dtype=x.dtype))
    step=numeric.step_backend();opt=torch.optim.LBFGS([v],**step.SETTINGS)
    record={};phase=False;calls=0;last=started
    def decode():return torch.linalg.solve_triangular(l.T,v.T,upper=True).T
    def loss():
        logits=ax@v.T
        return -(augmented[:,None]*targets*F.log_softmax(logits,dim=1)).sum()+constant+LAMBDA*decode()[:,:167].square().sum()
    def convergence(flat):
        nonlocal phase
        chain=flat.reshape(6,168)@l.T
        if float(chain.abs().max())<=1e-5:
            _,g,_=_audit_packed(decode(),data,p,nu,tau)
            require(float((g-chain).abs().max())<1e-10,'original soft-KL preconditioner gradient chain')
            if float(g.abs().max())<=1e-5:return True
        if int(opt.state[v].get('n_iter',0))>=1024:phase=True;return True
        return False
    step.install_local_step(opt,record,convergence);initial=float(loss().detach())
    def closure():
        nonlocal calls,last
        _guard();calls+=1;opt.zero_grad();value=loss()
        require(bool(torch.isfinite(value)),'finite soft-KL optimizer objective');value.backward()
        require(bool(torch.isfinite(v.grad).all()),'finite transformed soft-KL gradient')
        if time.perf_counter()-last>40:
            detail=dict(context or {})
            detail.update(calls=calls,iterations=int(opt.state[v].get('n_iter',0)),tau=tau)
            _progress('MUR1_soft_NR2_heartbeat',**detail)
            last=time.perf_counter()
        return value
    with torch.enable_grad():opt.step(closure)
    theta=decode().detach();_,_,a_log=_audit_packed(theta,data,p,nu,tau)
    iterations=int(opt.state[v].get('n_iter',0));evaluations=int(opt.state[v].get('func_evals',0))
    log=dict(context or {});log.update(solver='MUR1-fixed-soft-target-NR2',t=4.,tau=tau,kappa=None,
        dimensions=167,initial_objective=initial,lbfgs_updates=iterations,newton_updates=0,
        function_evaluations=evaluations,closure_calls=calls,lbfgs_exit=record,phase_checkpoint=phase,
        lambda_x=LAMBDA,lambda_F=None,bias_regularized=False,initialization='zero',policy=dict(POLICY),
        reference_KL_used=True,augmented_mass_normalized=False,reference_entropy_constant_retained=True)
    require(record.get('reason') not in ('non_descent_failure','unchanged_parameter_failure'),'original NR2 LBFGS safety policy')
    if a_log['max_gradient']>1e-5:
        require(phase and iterations==1024 and evaluations<20000,'unchanged bounded Newton transition')
        # Reuse the authenticated finite Newton/line-search control flow, with
        # a per-fit namespace. No concurrent fit can overwrite another target.
        globals_=dict(numeric.newton.__globals__)
        globals_['audit']=lambda th,xx,yy,mm,tt,kappa=None:_audit_packed(th,data,p,nu,tau)
        newton=types.FunctionType(numeric.newton.__code__,globals_,'mur1_soft_newton',numeric.newton.__defaults__)
        theta=newton(theta,x,y,augmented,4.,log,None)
    _,_,accepted=_audit_packed(theta,data,p,nu,tau)
    require(accepted['max_gradient']<=1e-5 and accepted['objective']<=initial+1e-10 and
            iterations+log['newton_updates']<4000 and log['function_evaluations']<=20000,
            'unchanged finite NR2 original-coordinate acceptance')
    ev1.record();ev1.synchronize()
    log.update(**accepted,accepted=True,seconds=time.perf_counter()-started,
        cuda_event_seconds=ev0.elapsed_time(ev1)/1000.,hard_source_sha256=dict(_CONFIG['expected']),
        cuda_allocated_MiB=torch.cuda.memory_allocated(x.device)/1048576,
        cuda_reserved_MiB=torch.cuda.memory_reserved(x.device)/1048576,
        cuda_process_peak_allocated_MiB=torch.cuda.max_memory_allocated(x.device)/1048576,
        peak_counters_reset=False)
    return dict(weight=theta[:,:167].detach(),bias=theta[:,167].detach()),log


def synthetic():
    import importlib.util
    path=Path(__file__).with_name('tests_soft_objective.py')
    spec=importlib.util.spec_from_file_location('_mur1_soft_objective_synthetic',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.run(__import__(__name__,fromlist=['dummy']))
