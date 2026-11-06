"""Frozen training-side comparisons only; no query, fitting or readers."""
import math,time
import torch
import torch.nn.functional as F
import common as c

BLOCKS={'H96':slice(0,96),'T11':slice(96,107),'Q60':slice(107,167)}

def norm(value):return dict(norm=float(value.norm()),max_abs=float(value.abs().max()))

def n_gradient(state,data,n_mask,tau):
    x,y,mass=data['x'][n_mask],data['y'][n_mask],data['mass'][n_mask]
    z=x@state['weight'].T+state['bias'];p=(z/tau).softmax(1)
    error=(p-F.one_hot(y,6).to(x.dtype))*mass[:,None]
    raw=torch.cat([error.T@x,error.sum(0)[:,None]],1)
    loss=(mass*tau*F.cross_entropy(z/tau,y,reduction='none')).sum()
    competitors=(z/tau).clone();competitors.scatter_(1,y[:,None],float('-inf'))
    r=competitors.softmax(1);entropy=-(r*r.clamp_min(1e-300).log()).sum(1)
    correct=z.argmax(1).eq(y);partitions=[]
    for name,take in (('all',torch.ones_like(correct)),('correct',correct),('wrong',~correct)):
        w=mass[take];den=float(w.sum())
        partitions.append(dict(subset=name,rows=int(take.sum()),mass=den,
            weighted_loss=float((mass*tau*F.cross_entropy(z/tau,y,reduction='none'))[take].sum()),
            wrong_class_conditional_entropy=None if den==0 else float((w*entropy[take]).sum()/w.sum())))
    return loss,raw,dict(temperature=tau,N_rows=len(x),N_mass=float(mass.sum()),loss=float(loss),gradient=norm(raw),
        blocks={**{k:norm(raw[:,:167][:,s]) for k,s in BLOCKS.items()},'bias':norm(raw[:,167])},partitions=partitions)

def gradient_comparison(pack):
    start=time.perf_counter();rows=[];state=pack['states']['K00P'];mask=pack['n_mask']
    for kernel in ('K00P','K11P','K11Pperm'):
        c.guard();data=pack['risks'][kernel];l0,g0,m0=n_gradient(state,data,mask,1.)
        l1,g1,m1=n_gradient(state,data,mask,.25);a,b=float(g0.norm()),float(g1.norm())
        cosine=None if min(a,b)<=1e-12 else float((g0.flatten()@g1.flatten())/(g0.norm()*g1.norm()))
        c.require(cosine is None or abs(cosine)<=1+1e-12,'finite training-only gradient cosine')
        rows.append(dict(kernel=kernel,receiver='frozen-K00P',ordinary=m0,low_temperature=m1,
            gradient_difference=norm(g1-g0),gradient_cosine=cosine,weak_norm=min(a,b)<=1e-12,
            nominal_N_mass_unchanged=True,causal_direction_claim=False))
    return dict(passed=True,role_id=pack['role']['id'],gradient_comparison=rows,seconds=time.perf_counter()-start,
        source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_fits=0)

def summarize_audit(value,raw,audit):
    return {**audit,'objective':float(value),'raw_gradient_norm':float(raw.norm())}

def audit(head,state,data,mask,tau):
    v,g,info=head.audit_details(state,data['x'],data['y'],data['mass'],data['x'].new_empty((len(data['x']),0)),.0025,
        n_mask=mask,n_loss_temperature=tau)
    return summarize_audit(v,g,info)

def aliases(pack,head,objective):
    c.guard();rows={};mask=pack['n_mask'];mask_sha=objective.mask_sha256(mask)
    entries=pack['provenance']['models']
    for kernel in ('K00P','K11P','K11Pperm'):
        data=pack['risks'][kernel];state=pack['states'][kernel]
        info=audit(head,state,data,mask,1.);original=pack['model_metadata'][kernel]['risk_audit']
        error=abs(info['objective']-original['objective'])
        c.require(error<1e-10 and info['max_gradient']<=1e-5,'A0 original objective/gradient equivalence')
        entry=entries[kernel]
        rows[kernel]=dict(material_fingerprint=entry['risk_fingerprint'],N_mask_sha256=mask_sha,
            source_model=dict(path=entry['path'],sha256=entry['sha256']),
            source_metadata=dict(path=entry['metadata_path'],sha256=entry['metadata_sha256']),
            audit=info,original_objective_error=error,new_fits=0)
    sdata,sstate,smask=pack['S_risk'],pack['S_state'],pack['S_n_mask']
    s0=audit(head,sstate,sdata,smask,1.);s1=audit(head,sstate,sdata,smask,.25)
    c.require(s0['objective']==s1['objective'] and s0['max_gradient']==s1['max_gradient']
        and not bool(smask.any()),'S has no N and exact two-temperature alias')
    return dict(passed=True,role_id=pack['role']['id'],A0_aliases=3,S_alias=True,kernels=rows,
        S=dict(ordinary=s0,low_temperature=s1,exact_alias=True,new_fits=0),mask_audit=pack['mask_audit'],
        query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)

def synthetic():
    x=torch.zeros((6,167),device='cuda',dtype=torch.float64);y=torch.arange(6,device='cuda')
    mass=torch.full((6,),1/180,device='cuda',dtype=torch.float64);mask=torch.ones(6,device='cuda',dtype=torch.bool)
    data=dict(x=x,y=y,mass=mass);state=dict(weight=x.new_zeros((6,167)),bias=x.new_zeros(6))
    l0,g0,r0=n_gradient(state,data,mask,1.);l1,g1,r1=n_gradient(state,data,mask,.25)
    c.require(torch.equal(g0,g1) and abs(float(l0-l1)-math.log(6)/40)<1e-14,
        'neutral logits keep gradient; raw objective offset is not efficacy')
    return dict(passed=True,synthetic_only=True,CUDA64=True,zero_logit_gradient_same=True,loss_offset_explicit=True,
        source_query_reads=0,H_reads=0,real_feature_reads=0,new_fits=0)
