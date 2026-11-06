"""SR1 bounded posterior checks of saved fine LR solutions.

No readers, optimizer, line search, new mixing point or changed loss appears
here. Every point gets one fresh original-objective Hessian and at most one
undamped Newton *audit trial*. Old tensors are cloned and never overwritten.
"""
from __future__ import annotations
import math,time
import torch
import torch.nn.functional as F
import common as c
import convex_head as head
import numerics as n

VERSION='KSI1-SR1-one-Newton-posterior-check-v1'
POLICY=dict(maximum_Newton_trials_per_point=1,line_search=False,new_LBFGS_fits=0,
    objective_absolute_drift_limit=1e-10,gradient_growth_factor=10.,gradient_floor=1e-12,
    linear_relative_residual_limit=1e-10,derivative_absolute_error=1e-5,
    derivative_relative_error=1e-3,uncertainty_fraction=.25,steps=(.01,.02))


def _point(data,fine,guard):
    guard();before=n.state_copy(fine);x=data['x'];q=head.contrast_basis(x)
    value,raw,audit=head.audit_details(before,x,data['y'],data['mass'],n.empty(x),.0025)
    H=head.reduced_hessian(before,x,data['y'],data['mass'],n.empty(x),.0025)
    c.require(H.shape==(1007,1007),'SR1 retains original six-W/five-bias coordinates')
    L,info=torch.linalg.cholesky_ex(H)
    meta=dict(passed=False,fine_audit=audit,H_dimensions=1007,cholesky_info=int(info),
        hessian_symmetry_error=float((H-H.T).abs().max()),independent_gradient_replay=True,
        independent_Hessian_recomputed=True,new_LBFGS_fits=0,Newton_trials=0,
        same_objective=True,original_W_L2=.0025,bias_regularized=False,old_state_unchanged=True)
    if int(info):
        meta['status']='undamped_Hessian_not_factorable'
        return dict(state=None,metadata=meta,q=q,H=H,L=None)
    g=n.reduce_gradient(raw,q);direction=-torch.cholesky_solve(g[:,None],L).squeeze(1)
    absolute=float((H@direction+g).abs().max())
    relative=absolute/max(float(g.abs().max()),1e-30)
    c.require(relative<=POLICY['linear_relative_residual_limit'],'SR1 original Newton audit equation')
    candidate=n.add_delta(before,direction,q)
    same=all(torch.equal(before[key],candidate[key]) for key in ('weight','bias'))
    meta.update(Newton_trials=1,Newton_step_norm=float(direction.norm()),Newton_step_max=float(direction.abs().max()),
        linear_relative_residual=relative,linear_absolute_residual=absolute,same_float_snapshot=same)
    finite=all(bool(torch.isfinite(candidate[key]).all()) for key in ('weight','bias'))
    if not finite:
        meta['status']='nonfinite_audit_trial'
        return dict(state=None,metadata=meta,q=q,H=H,L=L)
    newvalue,newraw,newaudit=head.audit_details(candidate,x,data['y'],data['mass'],n.empty(x),.0025)
    change=abs(float(newvalue-value));gradient_limit=max(10.*audit['max_gradient'],1e-12)
    accepted=change<=1e-10 and newaudit['max_gradient']<=gradient_limit and newaudit['max_gradient']<=1e-5
    # A repeated snapshot is only labelled platform after both independently
    # recomputed residual and original Newton equation have been checked.
    meta.update(passed=accepted,trial_audit=newaudit,objective_absolute_drift=change,
        objective_drift_limit=1e-10,posterior_gradient_limit=gradient_limit,
        status=('floating_platform_verified' if same else 'posterior_trial_verified') if accepted else 'posterior_trial_unqualified',
        snapshot_equality_is_not_sole_evidence=True)
    c.require(all(torch.equal(fine[k],before[k]) for k in before),'SR1 never modifies the saved fine snapshot')
    return dict(state=candidate,metadata=meta,q=q,H=H,L=L)


def _directions(base,state,risks,H=None,L=None,guard=None):
    guard=guard or c.guard;guard();x=base['x'];q=head.contrast_basis(x)
    if H is None:
        H=head.reduced_hessian(state,x,base['y'],base['mass'],n.empty(x),.0025)
        L,info=torch.linalg.cholesky_ex(H)
    elif L is None:L,info=torch.linalg.cholesky_ex(H)
    else:info=H.new_tensor(0,dtype=torch.int32)
    if int(info):return dict(qualified=False,state=n.state_copy(state),q=q,v={},metadata=dict(cholesky_info=int(info)))
    ds={};vectors={};checks={}
    _,old=n.data_gradient(state,x[n.N],base['y'][n.N],base['mass'][n.N])
    for arm in n.NEW:
        data=risks[arm]
        _,new=n.data_gradient(state,data['x'][n.N],data['y'][n.N],data['mass'][n.N])
        d=n.reduce_gradient(new-old,q);v=-torch.cholesky_solve(d[:,None],L).squeeze(1)
        error=float((H@v+d).abs().max())
        residual=error/max(float(d.abs().max()),1e-30)
        c.require(residual<=1e-10,'SR1 posterior sensitivity uses original undamped Hessian')
        ds[arm]=d;vectors[arm]=v;checks[arm]=dict(linear_relative_residual=residual,linear_absolute_residual=error)
    return dict(qualified=True,state=n.state_copy(state),q=q,v=vectors,d=ds,metadata=dict(cholesky_info=0,directions=checks))


def training_check(pack,training,refs,guard=None):
    guard=guard or c.guard;started=time.perf_counter();n._quality(pack)
    risks=pack['risks'];base=risks['K00P'];center=_point(base,refs['center']['fine'],guard)
    fine_response=_directions(base,refs['center']['fine'],risks,center['H'],center['L'],guard)
    verified_response=None
    if center['state'] is not None:
        verified_response=_directions(base,center['state'],risks,guard=guard)
    oldH=refs['center_response']['H']
    center['metadata']['saved_fine_Hessian_replay_error']=float((center['H']-oldH).abs().max())
    c.require(center['metadata']['saved_fine_Hessian_replay_error']<=1e-10,'SR1 fresh fine Hessian equals original saved definition')
    points={};pointmeta=[dict(point='center',**center['metadata'])]
    for arm in n.NEW:
        points[arm]={}
        for s in (.01,.02,.04):
            data=n.mixed_risk(base,risks[arm],s)
            checked=_point(data,refs['points'][arm][str(s)]['fine'],guard)
            points[arm][str(s)]=dict(state=checked['state'],metadata=checked['metadata'])
            pointmeta.append(dict(point=arm+'@'+str(s),arm=arm,s=s,**checked['metadata']))
    return dict(metadata=dict(passed=True,version=VERSION,role_id=pack['role']['id'],policy=dict(POLICY),
        points=pointmeta,point_count=7,posterior_points_verified=sum(x['passed'] for x in pointmeta),
        max_Newton_trials_per_point=1,new_LBFGS_fits=0,new_business_candidates=0,
        source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        seconds=time.perf_counter()-started,all_old_states_preserved=True),
        center=dict(state=center['state'],metadata=center['metadata']),points=points,
        fine_response=fine_response,verified_response=verified_response)


def _values(state,query):
    if state is None:return None
    z=n.logits(state,query['x']);ce=F.cross_entropy(z,query['y'],reduction='none')
    u=query['is_U'].bool();masks=dict(all=torch.ones_like(u),U=u,C=~u)
    return dict(CE={key:float(ce[mask].mean()) for key,mask in masks.items()},logits=z)


def _implicit(response,query):
    if response is None or not response['qualified']:return None
    x,y=query['x'],query['y'];u=query['is_U'].bool();masks=dict(all=torch.ones_like(u),U=u,C=~u)
    values={arm:{} for arm in n.NEW}
    for name,mask in masks.items():
        w=x.new_zeros(len(x));w[mask]=1/int(mask.sum())
        _,g=n.data_gradient(response['state'],x,y,w);qg=n.reduce_gradient(g,response['q'])
        for arm in n.NEW:values[arm][name]=float(qg@response['v'][arm])
    return values


def _post_fd(f0,f1,f2,v0,v1,v2,h):
    df=(-3*f0+4*f1-f2)/(2*h)
    dv=(-3*v0+4*v1-v2)/(2*h)
    envelope=(3*abs(f0-v0)+4*abs(f1-v1)+abs(f2-v2))/(2*h)
    return df,dv,envelope


def query_check(query,pack,training,refs,checked,guard=None):
    guard=guard or c.guard;started=time.perf_counter();guard()
    x=query['x'];c.require(x.shape==(24,167) and x.is_cuda and x.dtype==torch.float64
        and int(query['is_U'].sum())==8,'SR1 original source24, U8/C16 query only')
    fi=_implicit(checked['fine_response'],query);vi=_implicit(checked['verified_response'],query)
    f0=_values(refs['center']['fine'],query);v0=_values(checked['center']['state'],query)
    old={(row['arm'],row['subset'],float(row['h'])):row for row in query.get('old_finite_checks',[])}
    checks=[];fine_points={};verified_points={}
    for arm in n.NEW:
        fine_points[arm]={s:_values(refs['points'][arm][s]['fine'],query) for s in refs['points'][arm]}
        verified_points[arm]={s:_values(checked['points'][arm][s]['state'],query) for s in checked['points'][arm]}
        for h in (.01,.02):
            for subset in ('all','U','C'):
                guard();previous=old.get((arm,subset,h));pointok=all(p['metadata']['passed'] for p in
                    (checked['center'],checked['points'][arm][str(h)],checked['points'][arm][str(2*h)]))
                row=dict(arm=arm,subset=subset,h=h,posterior_point_audits_passed=pointok,
                    old_record_present=previous is not None,old_qualification_preserved=True,
                    old_final_passed=None if previous is None else previous['derivative_passed'],
                    old_weak_or_unresolved=None if previous is None else previous['weak_or_unresolved'],
                    old_coarse_fine_uncertainty=None if previous is None else previous['fine_coarse_uncertainty'])
                vv1,vv2=verified_points[arm][str(h)],verified_points[arm][str(2*h)]
                if fi is None or vi is None or v0 is None or vv1 is None or vv2 is None:
                    row.update(fine_derivative_qualified=False,status='posterior_point_or_Hessian_unavailable')
                    checks.append(row);continue
                df,dv,envelope=_post_fd(f0['CE'][subset],fine_points[arm][str(h)]['CE'][subset],
                    fine_points[arm][str(2*h)]['CE'][subset],v0['CE'][subset],vv1['CE'][subset],vv2['CE'][subset],h)
                implicit_f,implicit_v=fi[arm][subset],vi[arm][subset]
                reconstructed_limit=1e-5+1e-3*max(abs(df),abs(implicit_f))
                limit=previous['allowed_error'] if previous is not None else reconstructed_limit
                if previous is not None:
                    c.require(abs(reconstructed_limit-limit)<1e-10,'SR1 inherited exact derivative error allowance')
                    c.require(abs(df-previous['forward_second_order_difference'])<1e-10,'SR1 original fine FD replay')
                    c.require(abs(implicit_f-previous['implicit_at_refined_center'])<1e-10,'SR1 independent fine derivative replay')
                finepass=abs(df-implicit_f)<=limit;verifiedpass=abs(dv-implicit_v)<=limit
                uncertainty_pass=envelope<=limit/4;stable=abs(implicit_f-implicit_v)<=limit
                weak=max(abs(df),abs(dv),abs(implicit_f),abs(implicit_v))<=max(4*envelope,1e-12)
                old_stable=None if previous is None else previous['original_refined_center_stable']
                passed=pointok and finepass and verifiedpass and uncertainty_pass and stable and not weak
                row.update(fine_FD=df,verified_FD=dv,implicit_fine=implicit_f,implicit_verified=implicit_v,
                    allowed_error=limit,allowance_source='old_frozen_record' if previous is not None else 'unchanged_formula',
                    reconstructed_allowance_error=abs(limit-reconstructed_limit),
                    fine_FD_absolute_error=abs(df-implicit_f),verified_FD_absolute_error=abs(dv-implicit_v),
                    fine_FD_error_passed=finepass,verified_FD_error_passed=verifiedpass,
                    fine_verified_empirical_uncertainty=envelope,uncertainty_passed=uncertainty_pass,
                    fine_verified_derivative_change=implicit_v-implicit_f,fine_verified_derivative_stable=stable,
                    posterior_weak_or_unresolved=weak,original_frozen_to_fine_stable=old_stable,
                    fine_derivative_qualified=passed,
                    original_frozen_direction_qualified=passed and old_stable is True,
                    status='weak_or_unresolved' if weak else ('qualified_at_fine_point' if passed else 'unqualified_at_registered_steps'))
                checks.append(row)
    truncation=[]
    for arm in n.NEW:
        for subset in ('all','U','C'):
            a=next(r for r in checks if (r['arm'],r['subset'],r['h'])==(arm,subset,.01))
            b=next(r for r in checks if (r['arm'],r['subset'],r['h'])==(arm,subset,.02))
            if 'fine_FD' not in a or 'fine_FD' not in b:continue
            e1,e2=a['fine_FD_absolute_error'],b['fine_FD_absolute_error']
            rich=(4*a['fine_FD']-b['fine_FD'])/3
            truncation.append(dict(arm=arm,subset=subset,error_ratio_h02_over_h01=None if e1<=1e-30 else e2/e1,
                Richardson_description=rich,Richardson_absolute_error=abs(rich-a['implicit_fine']),
                used_for_qualification=False,new_h_or_refits=0,descriptive_only=True))
    original_total=len(checks);qualified=sum(r.get('fine_derivative_qualified',False) for r in checks)
    return dict(passed=True,version=VERSION,role_id=pack['role']['id'],finite_checks=checks,truncation=truncation,
        count=original_total,fine_derivative_qualified=qualified==original_total==12,
        qualified_at_fine_count=qualified,
        qualified_at_original_frozen_count=sum(r.get('original_frozen_direction_qualified',False) for r in checks),
        point_audits=checked['metadata']['points'],old_qualification_records_not_rewritten=True,
        original_classification_models_unchanged=True,empirical_check_not_certified_error_bound=True,
        new_LBFGS_fits=0,new_mixing_points=0,source_query_post_only_offline=True,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,seconds=time.perf_counter()-started)


training_verify=training_check
query_evaluate=query_check


def synthetic(guard=None):
    guard=guard or c.guard;guard();c.require(torch.cuda.is_available(),'SR1 CUDA64 engineering path')
    device='cuda';dtype=torch.float64
    x=torch.zeros((6,167),device=device,dtype=dtype);y=torch.arange(6,device=device)
    w=torch.full((6,),1/6,device=device,dtype=dtype)
    state=dict(weight=torch.zeros((6,167),device=device,dtype=dtype),bias=torch.zeros(6,device=device,dtype=dtype),
        local_weight=torch.empty((6,0),device=device,dtype=dtype))
    data=dict(x=x,y=y,mass=w);before=n.state_copy(state)
    p=_point(data,state,guard)
    c.require(p['metadata']['passed'] and p['metadata']['independent_Hessian_recomputed']
        and p['metadata']['Newton_trials']==1,'SR1 exact stationary platform independently verified')
    c.require(all(torch.equal(before[k],state[k]) for k in before),'synthetic old state immutable')
    H=torch.diag(torch.cat([x.new_full((1002,),.005),x.new_full((5,),1/6)]))
    c.require(float((H-p['H']).abs().max())<1e-12,'SR1 independent zero-feature Hessian')
    d1,d2,e=_post_fd(1.,1.+.03+4*.01**2,1.+.06+4*.02**2,
        1.+1e-14,1.+.03+4*.01**2+1e-14,1.+.06+4*.02**2+1e-14,.01)
    c.require(abs(d1-3)<1e-10 and abs(d2-3)<1e-10 and e<1e-10,'SR1 forward derivatives and posterior variation')
    c.require(abs(e-(3e-14+4e-14+1e-14)/.02)<1e-12,'SR1 forward stencil includes center weight3')
    bad=n.state_copy(state);bad['bias'][0]=.01
    rejected=_point(data,bad,guard)
    c.require(not rejected['metadata']['passed'],'a visibly nonstationary point cannot pass posterior check')
    # A full synthetic seven-point/query path with an exactly zero material
    # effect must remain unresolved instead of being renamed a success.
    yp=torch.arange(6,device=device).repeat_interleave(24);yn=yp.repeat_interleave(8)
    yy=torch.cat([yp,yp,yn,torch.arange(4,device=device).repeat_interleave(12)])
    up=yp>=4
    masses=torch.cat([(.25+.25*up.to(dtype))/(6*24),(.225+.225*up.to(dtype))/(6*24),
        (.025+.025*(yn>=4).to(dtype))/(6*192),torch.full((48,),.5/(6*12),device=device,dtype=dtype)])
    xx=x.new_zeros((1488,167));base=dict(x=xx,y=yy,mass=masses)
    risks={a:base for a in n.ARMS};states={a:n.state_copy(state) for a in n.ARMS}
    pack=dict(role=dict(id='synthetic-SR1'),risks=risks,states=states)
    hh=head.reduced_hessian(state,xx,yy,masses,n.empty(xx),.0025)
    refs=dict(center=dict(fine=n.state_copy(state)),center_response=dict(H=hh),
        points={a:{str(s):dict(fine=n.state_copy(state)) for s in (.01,.02,.04)} for a in n.NEW})
    verified=training_check(pack,{},refs,guard)
    yq=torch.arange(6,device=device).repeat_interleave(4)
    query=dict(x=x.new_zeros((24,167)),y=yq,is_U=yq>=4)
    diagnosed=query_check(query,pack,{},refs,verified,guard)
    c.require(verified['metadata']['point_count']==7 and len(diagnosed['finite_checks'])==12
        and all(row['posterior_weak_or_unresolved'] for row in diagnosed['finite_checks'])
        and diagnosed['qualified_at_fine_count']==0,'SR1 query mask/full stencil and weak effects not passed')
    c.require(len(diagnosed['truncation'])==6 and all(row['used_for_qualification'] is False
        for row in diagnosed['truncation']),'Richardson never changes the registered qualification')
    return dict(passed=True,synthetic_only=True,CUDA64=True,original_Hessian_and_platform=True,
        old_state_not_changed=True,one_Newton_trial=True,no_line_search=True,new_LBFGS_fits=0,
        original_derivative_error_gates=True,forward_stencil_center_weight3=True,
        nonstationary_point_rejected=True,query24_U8_C16_and12checks=True,weak_signal_not_qualified=True,
        Richardson_descriptive_only=True,no_real_payload_reads=True)
