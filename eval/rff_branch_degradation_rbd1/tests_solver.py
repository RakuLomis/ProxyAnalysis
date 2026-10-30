"""Synthetic-only CUDA64 checks; called only inside the parent's activity clock."""
from common import *
import solver


def _objective(rule,u,data,lr,phi,t,kappa,common_bias):
    state=solver.state_from_free(rule,u,lr,common_bias);lx,lf=solver.coefficients(t,kappa,rule)
    full=torch.cat([data['x'],phi],1);z=full@state['weight'].T+state['bias']
    return (F.cross_entropy(z,data['y'],reduction='none')*data['mass']).sum()+lx*state['weight'][:,:167].square().sum()+lf*state['weight'][:,167:].square().sum()


def run():
    guard();g=torch.Generator(device=device()).manual_seed(2026102801)
    x=torch.randn((48,167),generator=g,device=device(),dtype=torch.float64)*.2
    y=torch.arange(48,device=device(),dtype=torch.long)%6;mass=x.new_full((48,),1/48)
    omega=torch.randn((32,167),generator=g,device=device(),dtype=x.dtype)*.2
    angle=x@omega.T;phi=torch.cat([angle.cos(),angle.sin()],1)/math.sqrt(32)
    lr=dict(weight=torch.randn((6,167),generator=g,device=device(),dtype=x.dtype)*.01,
        bias=torch.linspace(-.5,.5,6,device=device(),dtype=x.dtype))
    data=dict(x=x,y=y,mass=mass);t=4.;kappa=1.;records=[]
    initial=solver.initial_state(lr,x);full=torch.cat([x,phi],1)
    zero_error=float((full@initial['weight'].T+initial['bias']-(x@lr['weight'].T+lr['bias'])).abs().max())
    require(zero_error<1e-12,'RBD1 synthetic zero-V recovers old LR')
    q=solver.basis(x);q_error=max(float((q.T@q-torch.eye(5,device=x.device,dtype=x.dtype)).abs().max()),
        float((q@q.T-(torch.eye(6,device=x.device,dtype=x.dtype)-x.new_ones((6,6))/6)).abs().max()))
    require(q_error<1e-12,'RBD1 original orthogonal bias contrast basis')
    arbitrary=dict(weight=torch.cat([lr['weight'],torch.randn((6,64),generator=g,device=device(),dtype=x.dtype)*.05],1),bias=lr['bias'])
    old,_,_=solver.original_audit(arbitrary,full,y,mass,t,kappa)
    rf,_,_=solver.audit_rule('RF167',arbitrary,data,lr,phi,t,kappa)
    lx,lf=solver.coefficients(t,kappa);penalty_error=abs(float(rf-old)-166*lf*float(arbitrary['weight'][:,167:].square().sum()))
    require(penalty_error<1e-10,'RBD1 RF167 fixed-parameter penalty difference')
    for rule in ('LOCK','RF167'):
        u=solver.free_from_state(rule,arbitrary).detach().clone().requires_grad_();common_bias=lr['bias'].mean()
        value=_objective(rule,u,data,lr,phi,t,kappa,common_bias);ag=torch.autograd.grad(value,u,create_graph=True)[0]
        state=solver.state_from_free(rule,u.detach(),lr,common_bias);_,raw,audit=solver.audit_rule(rule,state,data,lr,phi,t,kappa)
        gradient=solver.packed_gradient(rule,raw);gradient_error=float((gradient-ag.detach()).abs().max())
        require(gradient_error<1e-10,'RBD1 synthetic independent packed free derivative')
        direction=torch.randn(u.shape,generator=g,device=device(),dtype=x.dtype);direction=direction/direction.norm()
        h=1e-4
        finite=float((_objective(rule,u.detach()+h*direction,data,lr,phi,t,kappa,common_bias)
            -_objective(rule,u.detach()-h*direction,data,lr,phi,t,kappa,common_bias))/(2*h))
        fd_error=abs(finite-float(gradient@direction));require(fd_error<1e-8,'RBD1 synthetic directional finite difference')
        hv=torch.autograd.grad((ag*direction).sum(),u)[0].detach();hessian=solver.hessian_free(rule,state,data,phi,t,kappa)
        hv_error=float((hessian@direction-hv).abs().max());require(hv_error<1e-10,'RBD1 synthetic independent Hessian-vector product')
        require(hessian.shape==((384,384) if rule=='LOCK' else (1391,1391)),'RBD1 free Hessian dimensions')
        fitted,log=solver.fit_rule(rule,data,lr,phi,t,kappa,dict(scope='synthetic',scientific_endpoint=False))
        require(log['accepted'] and log['max_gradient']<=1e-5,'RBD1 synthetic NR2 complete fit')
        newton_log=dict(function_evaluations=0);nt=solver.newton(rule,initial,data,lr,phi,t,kappa,newton_log)
        _,_,na=solver.audit_rule(rule,nt,data,lr,phi,t,kappa)
        require(newton_log['newton_updates']>0 and na['max_gradient']<=1e-5,'RBD1 synthetic finite Newton path exercised')
        if rule=='LOCK':require(torch.equal(fitted['weight'][:,:167],lr['weight']) and torch.equal(fitted['bias'],lr['bias']),
            'RBD1 synthetic exact LOCK freeze')
        records.append(dict(rule=rule,gradient_error=gradient_error,directional_FD_error=fd_error,HVP_error=hv_error,
            Hessian_dimensions=len(hessian),fit=log,explicit_Newton_updates=newton_log['newton_updates'],
            explicit_Newton_final_max_gradient=na['max_gradient']))
    return dict(passed=True,synthetic_only=True,actual_H_reads=0,target_U_training_numeric_reads=0,
        zero_V_logit_error=zero_error,bias_basis_max_error=q_error,RF167_penalty_identity_error=penalty_error,
        synthetic_NR2_fits=2,synthetic_Newton_replays=2,rules=records)
