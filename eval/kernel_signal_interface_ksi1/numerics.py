"""KSI1 fixed-risk diagnostics. No readers, sampling, policies or model selection."""
from __future__ import annotations
from collections import defaultdict
import math,time
import torch
import torch.nn.functional as F
import common as c
import convex_head as head

ARMS=('K00P','K11P','K11Pperm')
NEW=ARMS[1:]
ALPHA=1/30
N=slice(288,1440)
BLOCKS={'H96':slice(0,96),'T11':slice(96,107),'Q60':slice(107,167)}

def state_copy(state):return {k:v.detach().clone() for k,v in state.items() if torch.is_tensor(v)}
def empty(x):return x.new_empty((len(x),0))
def logits(state,x):return x@state['weight'].T+state['bias']
def reduce_gradient(g,q):return torch.cat([g[:,:167].flatten(),q.T@g[:,167]])
def reduce_state(state,q):return torch.cat([state['weight'].flatten(),q.T@state['bias']])
def decode(u,q,common=0.):return dict(weight=u[:1002].reshape(6,167),bias=q@u[1002:]+common,
    local_weight=u.new_empty((6,0)))
def add_delta(state,v,q):
    return dict(weight=state['weight']+v[:1002].reshape(6,167),bias=state['bias']+q@v[1002:],
        local_weight=v.new_empty((6,0)))
def norm_info(v):return dict(norm=float(v.norm()),max_abs=float(v.abs().max()))
def relative(a,b):return float((a-b).abs().max()/b.abs().max().clamp_min(1e-30))

def data_gradient(state,x,y,mass):
    z=logits(state,x);ce=F.cross_entropy(z,y,reduction='none')
    error=(z.softmax(1)-F.one_hot(y,6).to(x.dtype))*mass[:,None]
    g=torch.cat([error.T@x,error.sum(0)[:,None]],1)
    return (ce*mass).sum(),g

def total(state,data):
    value,g=data_gradient(state,data['x'],data['y'],data['mass'])
    l2=.0025*state['weight'].square().sum();g[:,:167]+=.005*state['weight']
    return value+l2,g

def _quality(pack):
    risks=pack['risks'];states=pack['states'];base=risks['K00P'];x=base['x']
    c.require(x.shape==(1488,167) and x.is_cuda and x.dtype==torch.float64,'fixed actual1488 CUDA64 risk')
    for arm in ARMS:
        d=risks[arm]
        c.require(d['x'].shape==x.shape and d['x'].device==x.device and d['x'].dtype==x.dtype,
            'same fixed original risk coordinates')
        c.require(torch.equal(d['y'],base['y']) and torch.equal(d['mass'],base['mass'])
            and torch.equal(d['x'][:288],x[:288]) and torch.equal(d['x'][1440:],x[1440:]),
            'only actual N values differ')
        c.require(abs(float(d['mass'].sum())-1)<1e-12 and abs(float(d['mass'][N].sum())-ALPHA)<1e-12,
            'original1/30 N mass, no rescaling')
        for k in range(6):c.require(abs(float(d['mass'][d['y']==k].sum())-1/6)<1e-12,'original class balance')
        for key in ('mu','scale'):
            if key in states[arm] and key in states['K00P']:
                c.require(torch.equal(states[arm][key],states['K00P'][key]),'same stored model '+key)
    return x

def _parent_d(base,new,state,q):
    members=base.get('members',[])
    if len(members)!=1488:
        return None,[],dict(qualified=False,reason='complete original member bridge unavailable')
    keys=[];groups={};labels={}
    for row in range(288,1440):
        m=members[row];p=m.get('parent_token')
        if p is None:return None,[],dict(qualified=False,reason='parent_token missing; numeric diagnostics only')
        p=str(p)
        if p not in groups:keys.append(p);groups[p]=[];labels[p]=m
        groups[p].append(row)
    c.require(len(keys)==144 and all(len(v)==8 for v in groups.values()),'144 original parents, each eight views')
    metadata=[];lookup={p:i for i,p in enumerate(keys)}
    index=torch.tensor([lookup[str(members[row]['parent_token'])] for row in range(288,1440)],
        device=base['x'].device,dtype=torch.long)
    gather=F.one_hot(index,144).T.to(base['x'].dtype)
    yy=F.one_hot(base['y'][N],6).to(base['x'].dtype)
    eo=(logits(state,base['x'][N]).softmax(1)-yy)*base['mass'][N,None]
    en=(logits(state,new['x'][N]).softmax(1)-yy)*new['mass'][N,None]
    gw=en[:,:,None]*new['x'][N,None,:]-eo[:,:,None]*base['x'][N,None,:]
    row=torch.cat([gw.flatten(1),(en-eo)@q],1)
    values=gather@row
    for p in keys:
        ids=groups[p];m=labels[p];metadata.append(dict(parent_token=p,class_id=int(base['y'][ids[0]]),
            content_id=m.get('content_id'),source_deployment=m.get('source_deployment',m.get('protocol')),
            views=8,mass=float(base['mass'][torch.tensor(ids,device=base['x'].device)].sum())))
    return values,metadata,dict(qualified=True,parents=144,views=8)

def response(base,state,risks,guard=None,synthetic=False):
    guard=guard or c.guard;guard();x=base['x'];q=head.contrast_basis(x)
    value,raw,audit=head.audit_details(state,x,base['y'],base['mass'],empty(x),.0025,synthetic=synthetic)
    H=head.reduced_hessian(state,x,base['y'],base['mass'],empty(x),.0025,synthetic=synthetic)
    c.require(H.shape==(1007,1007),'original six W rows plus five bias contrasts')
    # Independent AD-HVP in the exact reduced coordinates, including original W ridge.
    direction=torch.sin(torch.arange(1,1008,device=x.device,dtype=x.dtype));direction/=direction.norm()
    u=reduce_state(state,q).detach().requires_grad_();common=state['bias'].mean().detach()
    def objective(v):
        ss=decode(v,q,common);z=logits(ss,x)
        return (base['mass']*F.cross_entropy(z,base['y'],reduction='none')).sum()+.0025*ss['weight'].square().sum()
    with torch.enable_grad():
        g=torch.autograd.grad(objective(u),u,create_graph=True)[0]
        hv=torch.autograd.grad(g@direction,u)[0]
    herror=float((H@direction-hv).abs().max());hgerror=relative(H@direction,hv)
    c.require(herror<1e-10 and hgerror<1e-10,'independent original-objective Hessian-vector replay')
    L,info=torch.linalg.cholesky_ex(H)
    meta=dict(passed=True,objective=float(value),base_audit=audit,H_dimensions=1007,HVP_abs_error=herror,
        HVP_relative_error=hgerror,hessian_symmetry_error=float((H-H.T).abs().max()),
        cholesky_info=int(info),linear_qualified=int(info)==0,jitter=0.,original_L2=.0025,bias_regularized=False)
    r0=reduce_gradient(raw,q);ds={};parents={};parentmeta={};directioninfo={}
    for arm in NEW:
        guard();new=risks[arm]
        oldloss,og=data_gradient(state,x[N],base['y'][N],base['mass'][N])
        newloss,ng=data_gradient(state,new['x'][N],new['y'][N],new['mass'][N])
        d=reduce_gradient(ng-og,q)
        _,ogn=data_gradient(state,x[N],base['y'][N],base['mass'][N]/ALPHA)
        _,ngn=data_gradient(state,new['x'][N],new['y'][N],new['mass'][N]/ALPHA)
        ae=float((d-ALPHA*reduce_gradient(ngn-ogn,q)).abs().max())
        c.require(ae<1e-12,'raw original N mass equals normalized N times1/30, only once')
        dp,pm,pa=_parent_d(base,new,state,q)
        if dp is not None:c.require(float((dp.sum(0)-d).abs().max())<1e-10,'parent gradients sum to full material change')
        ds[arm]=d;parents[arm]=dp;parentmeta[arm]=pm
        directioninfo[arm]=dict(N_old_loss=float(oldloss),N_new_loss=float(newloss),delta_N_loss=float(newloss-oldloss),
            d=norm_info(d),alpha_equivalence_error=ae,parent_audit=pa)
    vectors={};u0=None
    if int(info)==0:
        rhs=torch.stack([-ds[a] for a in NEW]+[-r0],1)
        sol=torch.cholesky_solve(rhs,L);absolute=(H@sol-rhs).abs().amax(0)
        residual=absolute/rhs.abs().amax(0).clamp_min(1e-30)
        c.require(bool((residual<=1e-10).all()),'original undamped linear equations residual')
        for j,a in enumerate(NEW):
            vectors[a]=sol[:,j];directioninfo[a].update(v=norm_info(sol[:,j]),
                linear_residual=float(residual[j]),linear_absolute_residual=float(absolute[j]))
        u0=sol[:,-1];meta.update(residual_correction=norm_info(u0),residual_correction_equation=float(residual[-1]))
    meta['directions']=directioninfo
    return dict(H=H,L=L if int(info)==0 else None,q=q,ds=ds,v=vectors,u0=u0,parent_d=parents,
        parent_metadata=parentmeta,metadata=meta,state=state_copy(state))

def run_training(pack,guard=None):
    guard=guard or c.guard;start=time.perf_counter();_quality(pack)
    risks,states=pack['risks'],pack['states'];cross=[];slots=[]
    for model in ARMS:
        guard();state=states[model]
        audit=head.audit(state,risks[model]['x'],risks[model]['y'],risks[model]['mass'],empty(risks[model]['x']),.0025)
        for material in ARMS:
            d=risks[material];value,g=total(state,d);nce,ng=data_gradient(state,d['x'][N],d['y'][N],d['mass'][N])
            cross.append(dict(model=model,material=material,objective=float(value),N_CE=float(nce),
                weighted_data_CE=float(value-.0025*state['weight'].square().sum()),
                total_gradient=norm_info(g),N_gradient=norm_info(ng)))
        own=risks[model];totalg=own['x'].new_zeros((6,168))
        for name,sl in {'X':slice(0,144),'A':slice(144,288),'N':N,'T':slice(1440,1488)}.items():
            loss,g=data_gradient(state,own['x'][sl],own['y'][sl],own['mass'][sl]);totalg+=g
            blocks={k:norm_info(g[:,:167][:,ix]) for k,ix in BLOCKS.items()};blocks['bias']=norm_info(g[:,167])
            slots.append(dict(model=model,slot=name,mass=float(own['mass'][sl].sum()),CE=float(loss),gradient=norm_info(g),blocks=blocks))
        totalg[:,:167]+=.005*state['weight'];_,direct=total(state,own)
        c.require(float((totalg-direct).abs().max())<1e-10,'X/A/N/T plus original L2 gradient sum')
    out=response(risks['K00P'],states['K00P'],risks,guard)
    out['metadata'].update(cross_losses=cross,slot_gradients=slots,seconds=time.perf_counter()-start,
        new_business_model_fits=0,new_query_reads=0,actual_H_reads=0,query_pre_reads=0)
    return out

def mixed_risk(base,new,s):
    c.require(s in (0.,.01,.02,.04,1.),'fixed nonnegative mixing points')
    if s==0:return base
    if s==1:return new
    common=slice(1440,1488)
    x=torch.cat([base['x'][:288],base['x'][N],new['x'][N],base['x'][common]])
    y=torch.cat([base['y'][:288],base['y'][N],new['y'][N],base['y'][common]])
    w=torch.cat([base['mass'][:288],(1-s)*base['mass'][N],s*new['mass'][N],base['mass'][common]])
    c.require(x.shape==(2640,167) and bool((w>0).all()) and abs(float(w.sum())-1)<1e-12,'2640 lawful mixed rows')
    c.require(float((F.one_hot(y,6).to(w.dtype).T@w-1/6).abs().max())<1e-12,'full risk class masses unchanged')
    return dict(x=x,y=y,mass=w)

def _refine(data,state,guard,updates_used=0,evaluations_used=0):
    """At most two undamped same-objective Newton corrections; no threshold relaxation."""
    start=state_copy(state);current=state_copy(state);q=head.contrast_basis(data['x']);trace=[];calls=0
    limit=min(2,max(0,32-int(updates_used)))
    for k in range(limit):
        guard();value,raw,audit=head.audit_details(current,data['x'],data['y'],data['mass'],empty(data['x']),.0025)
        row=dict(correction=k,objective=float(value),original_gradient=audit['max_gradient']);trace.append(row)
        if audit['max_gradient']<=1e-13:row['reason']='floating_residual_platform';break
        H=head.reduced_hessian(current,data['x'],data['y'],data['mass'],empty(data['x']),.0025)
        L,info=torch.linalg.cholesky_ex(H)
        if int(info):row['reason']='no_undamped_Cholesky';break
        g=reduce_gradient(raw,q);v=-torch.cholesky_solve(g[:,None],L).squeeze(1)
        residual=float((H@v+g).abs().max()/g.abs().max().clamp_min(1e-30))
        c.require(residual<=1e-10,'diagnostic Newton exact original Hessian equation')
        gtd=float(g@v);accepted=False
        for j in range(25):
            guard()
            if evaluations_used+calls>=20000:break
            candidate=add_delta(current,v*(.5**j),q)
            vv,gg,aa=head.audit_details(candidate,data['x'],data['y'],data['mass'],empty(data['x']),.0025);calls+=1
            if float(vv)<float(value) and float(vv)<=float(value)+1e-4*(.5**j)*gtd:
                current=state_copy(candidate);row.update(step=.5**j,after_gradient=aa['max_gradient'],after_objective=float(vv))
                accepted=True;break
        if not accepted:row['reason']='no_strict_original_objective_descent_within_fixed_correction';break
    final=head.audit(current,data['x'],data['y'],data['mass'],empty(data['x']),.0025)
    return dict(coarse=start,fine=current,metadata=dict(passed=True,fixed_correction_limit=2,trace=trace,
        additional_function_evaluations=calls,final_audit=final,old_parameter_overwritten=False))

def run_references(pack,training,guard=None,progress=None):
    guard=guard or c.guard;progress=progress or (lambda *a,**k:None);start=time.perf_counter()
    base=pack['risks']['K00P'];center=_refine(base,pack['states']['K00P'],guard)
    refined=response(base,center['fine'],pack['risks'],guard);points={};jobs=1
    for arm in NEW:
        points[arm]={}
        for s in (.01,.02,.04):
            guard();data=mixed_risk(base,pack['risks'][arm],s)
            state,solver=head.fit(data['x'],data['y'],data['mass'],empty(data['x']),.0025,
                guard=guard,progress=progress,initial=pack['states']['K00P'])
            item=_refine(data,state,guard,solver['newton_updates'],solver['function_evaluations'])
            item['metadata'].update(s=s,rows=2640,solver=solver)
            c.require(int(solver['lbfgs_updates'])+int(solver['newton_updates'])+
                sum('step'in t for t in item['metadata']['trace'])<4000,'refinement within original iteration budget')
            points[arm][str(s)]=item;jobs+=1
    return dict(center=center,center_response=refined,points=points,metadata=dict(passed=True,
        numerical_validation_jobs=jobs,reference_tasks=jobs,mixed_point_fits=6,center_tasks=1,seconds=time.perf_counter()-start,
        new_business_candidates=0,negative_s_used=False))

def _query_values(state,x,y,mask):
    z=logits(state,x);ce=F.cross_entropy(z,y,reduction='none');p=z.softmax(1)
    return dict(logits=z,CE={name:float(ce[ix].mean()) for name,ix in mask.items()},p=p)

def query_eval(query,pack,training,refs=None,guard=None):
    guard=guard or c.guard;guard();x,y=query['x'],query['y'];is_u=query['is_U'].bool()
    c.require(x.shape==(24,167) and int(is_u.sum())==8 and x.is_cuda and x.dtype==torch.float64,'source24 post-only query')
    masks={'all':torch.ones_like(is_u),'U':is_u,'C':~is_u};state=pack['states']['K00P'];q=training['q']
    old=_query_values(state,x,y,masks);rows=[];summaries=[];parents=[];blocks=[];fd=[];qgrad={}
    for name,mask in masks.items():
        w=x.new_zeros(24);w[mask]=1/int(mask.sum());_,g=data_gradient(state,x,y,w);qgrad[name]=reduce_gradient(g,q)
    c.require(float((qgrad['all']-qgrad['U']/3-qgrad['C']*2/3).abs().max())<1e-10,'query all/U/C gradient mass relation')
    eye=torch.eye(6,device=x.device,dtype=x.dtype);P=eye-eye.new_ones((6,6))/6
    true=y[:,None];comp=old['logits'].clone();comp.scatter_(1,true,float('-inf'));competitor=comp.argmax(1)
    margin0=old['logits'].gather(1,true).squeeze(1)-comp.max(1).values
    stored=query.get('preserved_logits',{})
    for arm in ARMS:
        if arm in stored:c.require(float((logits(pack['states'][arm],x)-stored[arm]).abs().max())<1e-10,'frozen query logits exact replay '+arm)
    if not training['metadata']['linear_qualified']:
        return dict(passed=True,derivative_qualified=False,reason='original Hessian not positive factorable',rows=[],summaries=[])
    adjoint=torch.cholesky_solve(torch.stack([qgrad[k] for k in masks],1),training['L'])
    for arm in NEW:
        guard();v=training['v'][arm];dl=x@v[:1002].reshape(6,167).T+q@v[1002:]
        dp=old['p']*(dl-(old['p']*dl).sum(1,keepdim=True))
        dce=(old['p']*dl).sum(1)-dl.gather(1,true).squeeze(1)
        mdir=dl.gather(1,true).squeeze(1)-dl.gather(1,competitor[:,None]).squeeze(1)
        final=_query_values(pack['states'][arm],x,y,masks);actual=(final['logits']-old['logits'])@P
        approx=dl@P;den=float(actual.norm());cos=None if den==0 or float(approx.norm())==0 else float((actual*approx).sum()/(actual.norm()*approx.norm()))
        for j,(name,mask) in enumerate(masks.items()):
            predicted=float(qgrad[name]@v);c.require(abs(predicted-float(dce[mask].mean()))<1e-10,'qTv equals per-query CE chain')
            summaries.append(dict(arm=arm,subset=name,predicted_CE_derivative=predicted,
                actual_full_CE_change=final['CE'][name]-old['CE'][name],
                baseline_residual_CE_direction=float(qgrad[name]@training['u0']),
                logit_relative_full_replacement_error=None if den==0 else float((approx-actual).norm())/den,
                logit_full_replacement_cosine=cos,local_not_F1_derivative=True))
            pd=training['parent_d'][arm]
            if pd is not None:
                vv=-(pd@adjoint[:,j]);c.require(abs(float(vv.sum())-predicted)<1e-10,'parent adjoint contributions add to qTv')
                for meta,value in zip(training['parent_metadata'][arm],vv):parents.append(dict(meta,arm=arm,subset=name,CE_contribution=float(value)))
            dd=training['ds'][arm];weighted=-(adjoint[:,j]*dd);contribution={}
            for block,ix in BLOCKS.items():contribution[block]=float(weighted[:1002].reshape(6,167)[:,ix].sum())
            contribution['bias']=float(weighted[1002:].sum());c.require(abs(sum(contribution.values())-predicted)<1e-10,'full-H coupled block sum')
            blocks.append(dict(arm=arm,subset=name,**contribution,not_feature_deletion_causal_effect=True))
        for i in range(24):
            rows.append(dict(arm=arm,index=i,is_U=bool(is_u[i]),y=int(y[i]),old_prediction=int(old['logits'][i].argmax()),
                actual_prediction=int(final['logits'][i].argmax()),linear_prediction=int((old['logits'][i]+dl[i]).argmax()),
                old_margin=float(margin0[i]),fixed_competitor_margin_derivative=float(mdir[i]),
                true_probability_derivative=float(dp[i,y[i]]),CE_derivative=float(dce[i]),
                actual_CE_change=float(F.cross_entropy(final['logits'][i:i+1],y[i:i+1])-F.cross_entropy(old['logits'][i:i+1],y[i:i+1]))))
    if refs is not None:
        center=refs['center'];fine0=_query_values(center['fine'],x,y,masks);coarse0=_query_values(center['coarse'],x,y,masks)
        rp=refs['center_response'];rg={}
        for name,mask in masks.items():
            w=x.new_zeros(24);w[mask]=1/int(mask.sum());_,g=data_gradient(center['fine'],x,y,w);rg[name]=reduce_gradient(g,rp['q'])
        for arm in NEW:
            points={s:{level:_query_values(item[level],x,y,masks) for level in ('coarse','fine')}
                for s,item in refs['points'][arm].items()}
            for h in (.01,.02):
                one,two=points[str(h)],points[str(2*h)]
                for name in masks:
                    d=(-3*fine0['CE'][name]+4*one['fine']['CE'][name]-two['fine']['CE'][name])/(2*h)
                    uncertainty=(3*abs(coarse0['CE'][name]-fine0['CE'][name])+
                        4*abs(one['coarse']['CE'][name]-one['fine']['CE'][name])+
                        abs(two['coarse']['CE'][name]-two['fine']['CE'][name]))/(2*h)
                    implicit=float(rg[name]@rp['v'][arm]) if rp['metadata']['linear_qualified'] else None
                    original=float(qgrad[name]@training['v'][arm]);limit=1e-5+1e-3*max(abs(d),abs(implicit or 0))
                    ok=implicit is not None and abs(d-implicit)<=limit and uncertainty<=limit/4
                    weak=max(abs(d),abs(implicit or 0))<=max(4*uncertainty,1e-12)
                    fd.append(dict(arm=arm,subset=name,h=h,forward_second_order_difference=d,
                        implicit_at_refined_center=implicit,implicit_at_original_center=original,
                        center_derivative_shift=None if implicit is None else implicit-original,
                        original_refined_center_stable=implicit is not None and abs(implicit-original)<=limit,
                        fine_coarse_uncertainty=uncertainty,allowed_error=limit,
                        derivative_passed=ok,weak_or_unresolved=weak,
                        status='weak_or_unresolved' if weak else ('qualified' if ok else 'numerically_unqualified')))
    numerical_pass=all(v['derivative_passed'] for v in fd) if fd else None
    original_pass=all(v['derivative_passed'] and v['original_refined_center_stable']
        and not v['weak_or_unresolved'] for v in fd) if fd else None
    return dict(passed=True,derivative_qualified=original_pass is True,
        FD_numerical_passed=numerical_pass,original_direction_qualified=original_pass,
        rows=rows,summaries=summaries,parent_contributions=parents,block_contributions=blocks,
        finite_checks=fd,new_business_fits=0,actual_H_reads=0,query_pre_reads=0,
        source_query_post_used_only_after_training_response_seal=True)

def synthetic(guard=None):
    """Artificial CUDA arrays verify exact risk weights, gauges and response."""
    guard=guard or c.guard;start=time.perf_counter();c.require(torch.cuda.is_available(),'CUDA synthetic response check')
    device='cuda:0';dtype=torch.float64
    yp=torch.arange(6,device=device).repeat_interleave(24)
    yn=yp.repeat_interleave(8);yt=torch.arange(4,device=device).repeat_interleave(12)
    y=torch.cat([yp,yp,yn,yt]);u=yp>=4
    wx=(.25+.25*u.to(dtype))/(6*24)
    wa=(.225+.225*u.to(dtype))/(6*24)
    wn=(.025+.025*(yn>=4).to(dtype))/(6*192)
    wt=torch.full((48,),.5/(6*12),device=device,dtype=dtype);w=torch.cat([wx,wa,wn,wt])
    x=torch.zeros((1488,167),device=device,dtype=dtype)
    members=[dict(class_id=int(v),parent_token='common-'+str(i),view=0) for i,v in enumerate(y.cpu().tolist())]
    for p in range(144):
        for m in range(8):members[288+8*p+m]=dict(class_id=int(yp[p]),parent_token='p'+str(p),view=m,
            content_id='synthetic-'+str(p//4),source_deployment='artificial')
    base=dict(x=x,y=y,mass=w,members=members);risks={'K00P':base}
    for arm,amount in (('K11P',.05),('K11Pperm',-.03)):
        xx=x.clone();xx[N,0]=amount*(yn.to(dtype)-2.5)
        risks[arm]=dict(base,x=xx)
    state=dict(weight=torch.zeros((6,167),device=device,dtype=dtype),bias=torch.zeros(6,device=device,dtype=dtype),
        local_weight=torch.empty((6,0),device=device,dtype=dtype))
    c.require(abs(float(w.sum())-1)<1e-12 and abs(float(wn.sum())-ALPHA)<1e-12,'synthetic full/N mass')
    for s in (0.,.01,.02,.04,1.):
        mix=mixed_risk(base,risks['K11P'],s)
        value,g=total(state,mix)
        ov,og=total(state,base);nv,ng=total(state,risks['K11P'])
        c.require(abs(float(value-((1-s)*ov+s*nv)))<1e-12
            and float((g-((1-s)*og+s*ng)).abs().max())<1e-12,'mix objective and original gradient endpoints/interior')
    c.require(mixed_risk(base,risks['K11P'],0.) is base and mixed_risk(base,risks['K11P'],1.) is risks['K11P'],
        'exact endpoint risk objects, no zero rows')
    result=response(base,state,risks,guard,synthetic=True)
    c.require(result['metadata']['linear_qualified'] and result['H'].shape==(1007,1007),'synthetic original gauge')
    expected=torch.diag(torch.cat([torch.full((1002,),.005,device=device,dtype=dtype),
        torch.full((5,),1/6,device=device,dtype=dtype)]))
    c.require(float((result['H']-expected).abs().max())<1e-12,'independent zero-feature analytical Hessian')
    for arm in NEW:
        c.require(float((result['H']@result['v'][arm]+result['ds'][arm]).abs().max())<1e-12,'linear response exact residual')
    # Right second-order formula on an independent polynomial, no negative mass.
    f=lambda s:2.+3*s+4*s*s
    c.require(all(abs((-3*f(0)+4*f(h)-f(2*h))/(2*h)-3)<1e-10 for h in (.01,.02)),
        'two fixed right-sided derivative formulas')
    # Complete query-chain / adjoint / finite-difference protocol smoke test.
    yq=torch.arange(6,device=device).repeat_interleave(4);xq=x.new_zeros((24,167));xq[:,0]=yq.to(dtype)-2.5
    states={a:state_copy(state) for a in ARMS}
    query=dict(x=xq,y=yq,is_U=yq>=4,preserved_logits={a:logits(state,xq) for a in ARMS})
    # These artificial parameter paths test the differential algebra, not an LR solver.
    refs=dict(center=dict(coarse=state_copy(state),fine=state_copy(state)),center_response=result,
        points={a:{str(s):dict(coarse=add_delta(state,result['v'][a]*s,result['q']),
            fine=add_delta(state,result['v'][a]*s,result['q'])) for s in (.01,.02,.04)} for a in NEW})
    qq=query_eval(query,dict(risks=risks,states=states),result,refs,guard)
    c.require(len(qq['rows'])==48 and len(qq['finite_checks'])==12 and len(qq['block_contributions'])==6
        and len(qq['parent_contributions'])==864,'complete synthetic query U8/C16, two directions and both steps')
    c.require(qq['FD_numerical_passed'] is True and all(v['original_refined_center_stable'] for v in qq['finite_checks']),
        'query CE chain/adjoint and finite difference formula independently pass')
    return dict(passed=True,synthetic_only=True,device=device,H_dimensions=1007,
        original_mass_and_alpha_once=True,mixed2640_and_exact_endpoints=True,independent_Hessian_and_HVP=True,
        parent_gradient_addition=True,right_sided_difference=True,negative_s_used=False,
        query24_U8_C16=True,query_chain_adjoint_and_blocks=True,query_FD_protocol=True,
        new_real_fits=0,source_query_reads=0,H_reads=0,seconds=time.perf_counter()-start)
