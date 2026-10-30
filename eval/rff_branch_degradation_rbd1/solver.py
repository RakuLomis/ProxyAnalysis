"""RBD1 same-risk NR2 adaptations: frozen-linear LOCK and joint RF167.

All penalties and acceptance checks are in the original six-class coordinates.
Only bias has the historical five-contrast gauge in joint Newton solves.
"""
from common import *
import ast,inspect,textwrap,types,threading,time
from collections import Counter
import torch.optim.lbfgs as installed

POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_STEP=None
_STEP_LOCK=threading.Lock()


def coefficients(t,kappa,rule='OLD'):
    require(float(t) in (0.,.25,1.,4.) and float(kappa) in tuple(map(float,KAPPAS)),
        'RBD1 original t/kappa must remain registered')
    require(rule in ('OLD','LOCK','RF167'),'RBD1 registered solver rule')
    lx=.0005*(1+float(t));lf=lx*float(kappa)/167.
    return lx,lf*(167. if rule=='RF167' else 1.)


def basis(like):
    q=torch.zeros((6,5),device=like.device,dtype=like.dtype)
    for j in range(5):
        den=((j+1)*(j+2))**.5;q[:j+1,j]=1/den;q[j+1,j]=-(j+1)/den
    return q


def _arrays(data,phi):
    x,y,mass=data['x'],data['y'],data['mass']
    require(x.is_cuda and x.dtype==torch.float64 and x.ndim==2 and x.shape[1]==167
        and phi.is_cuda and phi.dtype==x.dtype and phi.shape==(len(x),64),'RBD1 CUDA64 original inputs')
    require(y.is_cuda and y.dtype==torch.long and mass.is_cuda and mass.dtype==x.dtype
        and y.shape==mass.shape==(len(x),) and bool(torch.isfinite(x).all())
        and bool(torch.isfinite(phi).all()) and bool(torch.isfinite(mass).all())
        and bool((mass>0).all()) and abs(float(mass.sum())-1)<1e-12,
        'RBD1 finite original weighted training arrays')
    require(float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
        'RBD1 original equal class mass')
    return x,y,mass


def initial_state(lr,like):
    require(lr['weight'].shape==(6,167) and lr['bias'].shape==(6,), 'RBD1 same-material LR dimensions')
    require(all(v.is_cuda and v.dtype==torch.float64 and bool(torch.isfinite(v).all())
        for v in (lr['weight'],lr['bias'])),'RBD1 finite frozen LR')
    return dict(weight=torch.cat([lr['weight'],torch.zeros((6,64),device=like.device,dtype=like.dtype)],1),
        bias=lr['bias'].detach().clone())


def _audit_original(state,x,y,mass,lx,lf):
    w,b=state['weight'],state['bias'];d=x.shape[1]
    require(w.shape==(6,d) and b.shape==(6,) and d in (167,231),'RBD1 original full-class state')
    z=x@w.T+b;ce=(mass*(z.logsumexp(1)-z.gather(1,y[:,None]).squeeze(1))).sum()
    linear=lx*w[:,:167].square().sum();spectral=lf*w[:,167:].square().sum() if d==231 else ce.new_zeros(())
    value=ce+linear+spectral
    lam=x.new_full((d,),lx)
    if d==231:lam[167:]=lf
    error=(z.softmax(1)-F.one_hot(y,6))*mass[:,None]
    grad=torch.cat([error.T@x+2*lam[None,:]*w,error.sum(0)[:,None]],1)
    with torch.enable_grad():
        a=w.detach().clone().requires_grad_();bb=b.detach().clone().requires_grad_()
        independent=(F.cross_entropy(x@a.T+bb,y,reduction='none')*mass).sum()
        independent=independent+lx*a[:,:167].square().sum()
        if d==231:independent=independent+lf*a[:,167:].square().sum()
        gw,gb=torch.autograd.grad(independent,(a,bb));ag=torch.cat([gw,gb[:,None]],1)
    oe=abs(float(value)-float(independent.detach()));ge=float((grad-ag).abs().max())
    require(oe<1e-10 and ge<1e-10,'RBD1 original-coordinate CE/L2 and gradient replay')
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(grad).all()),'RBD1 finite risk and gradient')
    return value.detach(),grad.detach(),dict(objective=float(value),data_CE=float(ce),
        linear_L2=float(linear),fourier_L2=float(spectral),spectral_L2=float(spectral),
        regularization=float(linear+spectral),max_gradient=float(grad.abs().max()),
        raw_max_gradient=float(grad.abs().max()),objective_replay_error=oe,gradient_replay_error=ge)


def original_audit(state,x,y,mass,t,kappa=None):
    """Independent replay of an existing LR or OLD joint risk, no fitting."""
    lx=.0005*(1+float(t));lf=0.
    if x.shape[1]==231:
        require(kappa is not None,'RBD1 old RFF penalty needs original kappa');lx,lf=coefficients(t,kappa)
    else:require(x.shape[1]==167 and kappa is None,'RBD1 old LR risk signature')
    return _audit_original(state,x,y,mass,lx,lf)


def audit_rule(rule,state,data,lr,phi,t,kappa):
    x,y,mass=data['x'],data['y'],data['mass'];lx,lf=coefficients(t,kappa,rule)
    expanded=torch.cat([x,phi],1)
    value,raw,info=_audit_original(state,expanded,y,mass,lx,lf)
    if rule=='LOCK':
        require(torch.equal(state['weight'][:,:167],lr['weight'])
            and torch.equal(state['bias'],lr['bias']),'RBD1 LOCK original W/b must remain exactly frozen')
        free=raw[:,167:231]
        with torch.enable_grad():
            v=state['weight'][:,167:].detach().clone().requires_grad_()
            z=x@lr['weight'].T+lr['bias']+phi@v.T
            independently=(F.cross_entropy(z,y,reduction='none')*mass).sum()
            independently=independently+lx*lr['weight'].square().sum()+lf*v.square().sum()
            dg=torch.autograd.grad(independently,v)[0]
        ge=float((free-dg).abs().max());oe=abs(float(value)-float(independently.detach()))
        require(ge<1e-10 and oe<1e-10,'RBD1 independent LOCK free gradient/constant objective')
        info['gradient_replay_error']=max(info['gradient_replay_error'],ge)
        info['objective_replay_error']=max(info['objective_replay_error'],oe)
    else:
        require(rule=='RF167','RBD1 new rule audit');free=raw
    info.update(rule=rule,free_max_gradient=float(free.abs().max()),max_gradient=float(free.abs().max()),
        lambda_x=lx,lambda_F=lf,free_parameters=384 if rule=='LOCK' else 1392,
        effective_Newton_dimensions=384 if rule=='LOCK' else 1391,
        bias_regularized=False,linear_frozen=rule=='LOCK')
    return value,free,info


def free_from_state(rule,state):
    if rule=='LOCK':return state['weight'][:,167:].flatten()
    q=basis(state['weight'])
    return torch.cat([state['weight'].flatten(),q.T@state['bias']])


def state_from_free(rule,u,lr,common_bias=0.):
    if rule=='LOCK':return dict(weight=torch.cat([lr['weight'],u.reshape(6,64)],1),bias=lr['bias'])
    q=basis(u)
    return dict(weight=u[:1386].reshape(6,231),bias=q@u[1386:]+common_bias)


def packed_gradient(rule,gradient):
    if rule=='LOCK':return gradient.flatten()
    q=basis(gradient);return torch.cat([gradient[:,:231].flatten(),q.T@gradient[:,231]])


def hessian_free(rule,state,data,phi,t,kappa):
    x,y,mass=data['x'],data['y'],data['mass'];lx,lf=coefficients(t,kappa,rule)
    full=torch.cat([x,phi],1);p=(full@state['weight'].T+state['bias']).softmax(1)
    cov=torch.diag_embed(p)-p[:,:,None]*p[:,None,:]
    design=phi if rule=='LOCK' else full;d=design.shape[1];size=6*d
    h=torch.einsum('nij,na,nb,n->iajb',cov,design,design,mass).reshape(size,size)
    lam=design.new_full((d,),lf if rule=='LOCK' else lx)
    if rule=='RF167':lam[167:]=lf
    h.diagonal().add_((2*lam).repeat(6))
    if rule=='RF167':
        q=basis(x);wb=torch.einsum('nij,jk,na,n->iak',cov,q,design,mass).reshape(size,5)
        bb=torch.einsum('ij,njk,kl,n->il',q.T,cov,q,mass)
        h=torch.cat([torch.cat([h,wb],1),torch.cat([wb.T,bb],1)],0)
    require(float((h-h.T).abs().max())<1e-10,'RBD1 original free Hessian symmetry')
    return (h+h.T)/2


def newton(rule,state,data,lr,phi,t,kappa,log):
    common_bias=state['bias'].mean().detach();u=free_from_state(rule,state).detach();trace=[]
    for iteration in range(33):
        guard();state=state_from_free(rule,u,lr,common_bias)
        value,raw,info=audit_rule(rule,state,data,lr,phi,t,kappa)
        row=dict(update=iteration,**info);trace.append(row)
        if info['max_gradient']<=1e-5:
            log.update(newton_updates=iteration,newton_trace=trace);return state
        require(iteration<32,'RBD1 Newton update budget exhausted')
        h=hessian_free(rule,state,data,phi,t,kappa);g=packed_gradient(rule,raw)
        scale=max(1.,float(h.diag().abs().max()));direction=None;attempts=[]
        for ratio in [0.,1e-12,1e-10,1e-8,1e-6]:
            matrix=h+ratio*scale*torch.eye(len(h),device=h.device,dtype=h.dtype)
            chol,factor_info=torch.linalg.cholesky_ex(matrix);item=dict(ratio=ratio,info=int(factor_info));attempts.append(item)
            if int(factor_info):continue
            delta=-torch.cholesky_solve(g[:,None],chol).squeeze(1)
            residual=float((matrix@delta+g).abs().max()/g.abs().max().clamp_min(1e-30));gtd=float(g@delta)
            item.update(residual=residual,gtd=gtd)
            if residual<=1e-10 and gtd<0:direction=delta;break
        require(direction is not None,'RBD1 bounded Newton factor policy failed')
        accepted=False
        for j in range(25):
            guard();require(log['function_evaluations']<20000,'RBD1 Newton function budget')
            step=.5**j;candidate=u+step*direction
            if torch.equal(candidate,u):continue
            log['function_evaluations']+=1
            v,_,_=audit_rule(rule,state_from_free(rule,candidate,lr,common_bias),data,lr,phi,t,kappa)
            if float(v)<float(value) and float(v)<=float(value)+1e-4*step*gtd:
                u=candidate.detach();row.update(step=step,line_candidates=j+1,damping_attempts=attempts);accepted=True;break
        require(accepted,'RBD1 Newton line search failed')
    raise RuntimeError('RBD1 unreachable Newton state')


def step_backend():
    global _STEP
    if _STEP is None:
        with _STEP_LOCK:
            if _STEP is None:
                path=old_file(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py','RBD1 authenticated inherited local LBFGS step')
                tree=ast.parse(Path(path).read_text(encoding='utf-8-sig'));names={'_line_function','install_local_step'}
                selected=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name in names]
                require({v.name for v in selected}==names,'RBD1 exact local LBFGS extraction')
                namespace=dict(globals());namespace['SETTINGS']=dict(lr=1.,max_iter=4000,max_eval=20000,
                    history_size=100,tolerance_grad=1e-9,tolerance_change=1e-12,line_search_fn='strong_wolfe')
                exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),str(path),'exec'),namespace)
                _STEP=types.SimpleNamespace(SETTINGS=namespace['SETTINGS'],install_local_step=namespace['install_local_step'])
    return _STEP


def fit_rule(rule,data,lr,phi,t,kappa,context):
    guard();x,y,mass=_arrays(data,phi);lx,lf=coefficients(t,kappa,rule)
    start=time.perf_counter();ev0,ev1=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True);ev0.record()
    initial=initial_state(lr,x)
    if rule=='LOCK':
        a=phi;lam=phi.new_full((64,),lf);offset=x@lr['weight'].T+lr['bias']
        theta0=phi.new_zeros((6,64));constant=lx*lr['weight'].square().sum()
    else:
        require(rule=='RF167','RBD1 fitting rule')
        a=torch.cat([x,phi,torch.ones((len(x),1),device=x.device,dtype=x.dtype)],1)
        lam=x.new_full((232,),lx);lam[167:231]=lf;lam[231]=0
        offset=x.new_zeros((len(x),6));theta0=torch.cat([initial['weight'],initial['bias'][:,None]],1);constant=x.new_zeros(())
    gram=a.T@(a*mass[:,None])/6+torch.diag(2*lam)
    l=torch.linalg.cholesky(gram);ax=torch.linalg.solve_triangular(l,a.T,upper=False).T
    v=torch.nn.Parameter((theta0@l).detach().clone());backend=step_backend();opt=torch.optim.LBFGS([v],**backend.SETTINGS)
    record={};phase=False;calls=0;last=start
    def raw_theta():return torch.linalg.solve_triangular(l.T,v.T,upper=True).T
    def decode():
        a=raw_theta()
        return dict(weight=torch.cat([lr['weight'],a],1),bias=lr['bias']) if rule=='LOCK' else dict(weight=a[:,:231],bias=a[:,231])
    def loss():
        raw=raw_theta();z=ax@v.T+offset
        return (F.cross_entropy(z,y,reduction='none')*mass).sum()+(lam[None,:]*raw.square()).sum()+constant
    def convergence(flat):
        nonlocal phase
        chain=flat.reshape_as(v)@l.T
        if float(chain.abs().max())<=1e-5:
            _,g,_=audit_rule(rule,decode(),data,lr,phi,t,kappa)
            require(float((g-chain).abs().max())<1e-10,'RBD1 original free gradient chain')
            if float(g.abs().max())<=1e-5:return True
        if int(opt.state[v].get('n_iter',0))>=1024:phase=True;return True
        return False
    backend.install_local_step(opt,record,convergence)
    initial_value,_,initial_audit=audit_rule(rule,initial,data,lr,phi,t,kappa)
    require(abs(float(loss().detach())-float(initial_value))<1e-10,'RBD1 transformed warm start retains original objective')
    decoded=decode();initial_error=max(float((decoded[k]-initial[k]).abs().max()) for k in ('weight','bias'))
    require(initial_error<1e-10,'RBD1 theta0@L warm start inverse transform')
    def closure():
        nonlocal calls,last
        guard();calls+=1;opt.zero_grad();value=loss();require(bool(torch.isfinite(value)),'RBD1 finite CE/L2')
        value.backward();require(bool(torch.isfinite(v.grad).all()),'RBD1 finite transformed gradient')
        if time.perf_counter()-last>40:
            detail=dict(context);detail.update(rule=rule,calls=calls,iterations=int(opt.state[v].get('n_iter',0)))
            progress('RBD1_solver_heartbeat',**detail);last=time.perf_counter()
        return value
    opt.step(closure)
    state={k:z.detach() for k,z in decode().items()};_,_,auditlog=audit_rule(rule,state,data,lr,phi,t,kappa)
    iterations=int(opt.state[v].get('n_iter',0));evaluations=int(opt.state[v].get('func_evals',0))
    log=dict(context);log.update(rule=rule,t=float(t),kappa=float(kappa),dimensions=231,
        solver='RBD1-original-free-coordinate-NR2',initial_objective=float(initial_value),initial_risk=initial_audit,
        initialization='frozen-LR-plus-zero-V' if rule=='LOCK' else 'original-LR-embedded-theta0@L',
        warm_start_inverse_max_error=initial_error,lbfgs_updates=iterations,newton_updates=0,function_evaluations=evaluations,
        closure_calls=calls,lbfgs_exit=record,phase_checkpoint=phase,device='cuda:0',dtype='float64',
        lambda_x=lx,lambda_F=lf,fourier_penalty_multiplier=1 if rule=='LOCK' else 167,
        original_kappa_unchanged=True,bias_regularized=False,policy=dict(POLICY))
    require(record.get('reason') not in ['non_descent_failure','unchanged_parameter_failure'],'RBD1 LBFGS safety stop')
    if auditlog['max_gradient']>1e-5:
        require(phase and iterations==1024 and evaluations<20000,'RBD1 valid Newton transition')
        state=newton(rule,state,data,lr,phi,t,kappa,log)
    _,_,accepted=audit_rule(rule,state,data,lr,phi,t,kappa)
    require(accepted['max_gradient']<=1e-5 and accepted['objective']<=float(initial_value)+1e-10
        and iterations+log['newton_updates']<4000 and log['function_evaluations']<=20000,
        'RBD1 original acceptance gates')
    ev1.record();ev1.synchronize();z_linear=x@state['weight'][:,:167].T+state['bias'];z_fourier=phi@state['weight'][:,167:].T
    log.update(**accepted,accepted=True,seconds=time.perf_counter()-start,cuda_event_seconds=ev0.elapsed_time(ev1)/1000,
        row_count=len(x),linear_logit_RMS=float(z_linear.square().mean().sqrt()),fourier_logit_RMS=float(z_fourier.square().mean().sqrt()),
        cuda_allocated_MiB=torch.cuda.memory_allocated(x.device)/1048576,cuda_reserved_MiB=torch.cuda.memory_reserved(x.device)/1048576,
        cuda_process_peak_allocated_MiB=torch.cuda.max_memory_allocated(x.device)/1048576,
        cuda_process_peak_reserved_MiB=torch.cuda.max_memory_reserved(x.device)/1048576,peak_counters_reset=False)
    return {k:v.detach() for k,v in state.items()},log
