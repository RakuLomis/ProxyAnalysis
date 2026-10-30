"""Synthetic-only STV1 fixed-readout mathematics and CUDA throughput checks.

No actual training material, kernel, query or H input is accessed. Execute only
inside the parent activity clock. Synthetic fits are engineering work, not new
scientific endpoints and must be accounted separately by the caller.
"""
from common import *
import readouts


def _packed(theta,q):
    return torch.cat([theta[:,:-1].flatten(),q.T@theta[:,-1]])


def _decode(u,d,q,common_bias=0.):
    n=6*d;return torch.cat([u[:n].reshape(6,d),(q@u[n:]+common_bias)[:,None]],1)


def _independent(u,d,q,design,y,mass,lx,lf,common_bias=0.):
    theta=_decode(u,d,q,common_bias);z=design@theta[:,:d].T+theta[:,d]
    loss=(F.cross_entropy(z,y,reduction='none')*mass).sum()+lx*theta[:,:167].square().sum()
    if d==231:loss=loss+lf*theta[:,167:231].square().sum()
    return loss


def run(concurrency=True):
    guard();started=time.perf_counter();numeric,adapted=readouts.backends()
    gen=torch.Generator(device=device()).manual_seed(2026102804)
    x=torch.randn((48,167),generator=gen,device=device(),dtype=torch.float64)*.15
    y=torch.arange(48,device=device(),dtype=torch.long)%6;mass=x.new_full((48,),1/48)
    omega=torch.randn((32,167),generator=gen,device=device(),dtype=x.dtype)*.2
    basis=dict(version='PSD1-discriminative-RFF-v1',pairs=32,input_dimensions=167,h2=25.,h=5.,
        seedmaps={str(int(seed)):dict(omega=omega.clone(),Z_sha256='synthetic-only-not-real') for seed in SEEDS})
    prepared=dict(mu=x.new_zeros(167),scale=x.new_ones(167),basis=basis,parent_t=1.)
    frozen_inputs={name:value.detach().clone() for name,value in dict(x=x,y=y,mass=mass,omega=omega).items()}
    phi=readouts.fourier(x,basis,SEEDS[0]);full=torch.cat([x,phi],1)
    independent=np.concatenate([np.cos(x.cpu().numpy()@omega.cpu().numpy().T),
                                np.sin(x.cpu().numpy()@omega.cpu().numpy().T)],1)/math.sqrt(32.)
    feature_error=float(np.abs(phi.cpu().numpy()-independent).max())
    require(feature_error<1e-10,'STV1 independent frozen feature forward')
    data=dict(x=x,y=y,mass=mass);q=numeric.basis(x)
    require(float((q.T@q-torch.eye(5,device=x.device,dtype=x.dtype)).abs().max())<1e-12,
        'STV1 orthonormal unpenalized bias contrast')
    math_rows=[]
    for rule in readouts.FIXED_RULES:
        d=167 if rule=='L' else 231;design=x if rule=='L' else full
        theta=torch.randn((6,d+1),generator=gen,device=device(),dtype=x.dtype)*.025
        common_bias=theta[:,-1].mean().detach();u=_packed(theta,q).detach().requires_grad_()
        lx=.0025;lf=.0025/(167. if rule=='J' else 1.)
        value=_independent(u,d,q,design,y,mass,lx,lf,common_bias)
        ag=torch.autograd.grad(value,u,create_graph=True)[0]
        state=_decode(u.detach(),d,q,common_bias)
        if rule=='F':
            model=dict(weight=state[:,:d],bias=state[:,d])
            objective,raw,audit=adapted.audit_rule('RF167',model,data,None,phi,4.,1.)
            hessian=adapted.hessian_free('RF167',model,data,phi,4.,1.)
        else:
            objective,raw,audit=numeric.audit(state,design,y,mass,4.,None if rule=='L' else 1.)
            hessian=numeric.reduced_hessian(state,design,y,mass,4.,None if rule=='L' else 1.)
        analytic=torch.cat([raw[:,:d].flatten(),q.T@raw[:,d]])
        gradient_error=float((analytic-ag.detach()).abs().max())
        objective_error=abs(float(value)-float(objective))
        direction=torch.randn(u.shape,generator=gen,device=x.device,dtype=x.dtype);direction/=direction.norm()
        h=1e-4
        finite=float((_independent(u.detach()+h*direction,d,q,design,y,mass,lx,lf,common_bias)
            -_independent(u.detach()-h*direction,d,q,design,y,mass,lx,lf,common_bias))/(2*h))
        fd_error=abs(finite-float(analytic@direction))
        hv=torch.autograd.grad((ag*direction).sum(),u)[0]
        hvp_error=float((hessian@direction-hv).abs().max())
        require(objective_error<1e-10 and gradient_error<1e-10 and fd_error<1e-8 and hvp_error<1e-10,
            'STV1 synthetic risk/gradient/FD/HVP agreement')
        require(len(hessian)==(1007 if rule=='L' else 1391),'STV1 full W / five bias Hessian dimensions')
        math_rows.append(dict(rule=rule,objective_error=objective_error,gradient_error=gradient_error,
            directional_FD_error=fd_error,HVP_error=hvp_error,Hessian_dimensions=len(hessian)))
    # Initial V=0 must preserve the LR logits and original L2 exactly.
    lr=dict(weight=torch.randn((6,167),generator=gen,device=x.device,dtype=x.dtype)*.02,
        bias=torch.randn((6,),generator=gen,device=x.device,dtype=x.dtype)*.02)
    embedded=adapted.initial_state(lr,x)
    zero_error=float((full@embedded['weight'].T+embedded['bias']-(x@lr['weight'].T+lr['bias'])).abs().max())
    jl,_,_=numeric.audit(torch.cat([lr['weight'],lr['bias'][:,None]],1),x,y,mass,4.)
    je,_,_=numeric.audit(torch.cat([embedded['weight'],embedded['bias'][:,None]],1),full,y,mass,4.,1.)
    require(zero_error<1e-12 and abs(float(jl-je))<1e-10,'STV1 same-material LR feasible embedding')
    random=dict(weight=torch.randn((6,231),generator=gen,device=x.device,dtype=x.dtype)*.02,bias=lr['bias'])
    jo,_,_=adapted.original_audit(random,full,y,mass,4.,1.)
    jf,_,_=adapted.audit_rule('RF167',random,data,None,phi,4.,1.)
    penalty_identity=abs(float(jf-jo)-166*(.0025/167)*float(random['weight'][:,167:].square().sum()))
    require(penalty_identity<1e-10,'STV1 F original fixed 167x spectral penalty identity')
    scaled=dict(weight=torch.cat([random['weight'][:,:167],random['weight'][:,167:]/2],1),bias=random['bias'])
    z0=full@random['weight'].T+random['bias'];z1=torch.cat([x,phi*2],1)@scaled['weight'].T+scaled['bias']
    scaling_error=float((z0-z1).abs().max())
    scaling_penalty_error=abs(float((.0025/167)*random['weight'][:,167:].square().sum()
        -(4*.0025/167)*scaled['weight'][:,167:].square().sum()))
    require(scaling_error<1e-10 and scaling_penalty_error<1e-10,'STV1 phi scale/weight/penalty equivalence')
    fitted_lr,llog=numeric.fit(x,y,mass,4.,dict(scope='STV1-synthetic',rule='L',scientific_endpoint=False))
    fitted_j,jlog=numeric.fit(full,y,mass,4.,dict(scope='STV1-synthetic',rule='J',scientific_endpoint=False),1.)
    fitted_f,flog=adapted.fit_rule('RF167',data,fitted_lr,phi,4.,1.,
        dict(scope='STV1-synthetic',rule='F',scientific_endpoint=False))
    require(all(v['accepted'] and v['max_gradient']<=1e-5 for v in [llog,jlog,flog]),
        'STV1 synthetic full finite NR2 fits')
    # Deliberately exercise a nonstationary Newton point without changing the
    # production acceptance policy or the regularized objective.
    nlog=dict(function_evaluations=0)
    nt=adapted.newton('RF167',adapted.initial_state(lr,x),data,lr,phi,4.,1.,nlog)
    _,_,na=adapted.audit_rule('RF167',nt,data,lr,phi,4.,1.)
    require(nlog['newton_updates']>0 and na['max_gradient']<=1e-5,
        'STV1 synthetic bounded Newton finishing path')
    throughput=[];extra_fits=0
    if concurrency:
        # Four identical predeclared engineering jobs; each mode sees the same
        # arrays and objectives, and never observes a query or label outside y.
        definitions=[('L',None),('J',SEEDS[0]),('F',SEEDS[0]),('J',SEEDS[1])]
        def job(rule):
            if rule=='L':return numeric.fit(x,y,mass,4.,dict(scope='synthetic-throughput',scientific_endpoint=False))
            if rule=='J':return numeric.fit(full,y,mass,4.,dict(scope='synthetic-throughput',scientific_endpoint=False),1.)
            return adapted.fit_rule('RF167',data,fitted_lr,phi,4.,1.,dict(scope='synthetic-throughput',scientific_endpoint=False))
        serial=None
        for workers in (1,2,4,8):
            started_mode=time.perf_counter();result=readouts._parallel([lambda r=r:job(r) for r,_ in definitions],workers)
            seconds=time.perf_counter()-started_mode;extra_fits+=len(definitions)
            logits=[]
            for (rule,_),(state,log) in zip(definitions,result):
                require(log['accepted'] and log['max_gradient']<=1e-5,'STV1 concurrent original acceptance')
                logits.append((x if rule=='L' else full)@state['weight'].T+state['bias'])
            if serial is None:serial=[z.detach().clone() for z in logits]
            errors=[float((a-b).abs().max()) for a,b in zip(serial,logits)]
            exact=[bool(torch.equal(a.argmax(1),b.argmax(1))) for a,b in zip(serial,logits)]
            require(max(errors)<1e-10 and all(exact),'STV1 serial/concurrent exact inference replay')
            throughput.append(dict(workers=workers,streams=workers,synthetic_fits=len(definitions),
                seconds=seconds,models_per_second=len(definitions)/seconds,max_logit_error=max(errors),argmax_exact=all(exact)))
    require(all(torch.equal(value,frozen_inputs[name]) for name,value in dict(x=x,y=y,mass=mass,omega=omega).items())
        and prepared['parent_t']==1.,'STV1 frozen material/basis/history must not be modified by fitting')
    return dict(passed=True,synthetic_only=True,seconds=time.perf_counter()-started,
        mathematical_checks=math_rows,frozen_feature_numpy_max_error=feature_error,
        zero_V_logit_error=zero_error,LR_embed_objective_error=abs(float(jl-je)),
        RF167_penalty_identity_error=penalty_identity,feature_scaling_logit_error=scaling_error,
        feature_scaling_penalty_error=scaling_penalty_error,
        fixed_inputs_and_historical_parent_t_unchanged=True,
        synthetic_NR2_fits=3+extra_fits,synthetic_Newton_exercises=1,
        fit_audits=dict(L=llog,J=jlog,F=flog),Newton_updates=nlog['newton_updates'],
        Newton_final_gradient=na['max_gradient'],throughput=throughput,
        actual_H_reads=0,target_U_training_numeric_reads=0,source_query_reads=0,production_data_reads=0)
