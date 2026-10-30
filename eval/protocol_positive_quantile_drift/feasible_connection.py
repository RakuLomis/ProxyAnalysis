"""New 12D necessary-summary codec. This is not a TCP/session generator."""
from common import *
LIMIT=2**53-1

def parts(a):
    a=tensor(a) if not isinstance(a,torch.Tensor) else a
    require(a.is_cuda and a.dtype==torch.float64 and a.shape[-1]==12,'CUDA float64 atomic schema')
    return a,[a[...,2*j:2*j+2] for j in range(6)]

def validate(a):
    a,(w,p,u,e,ru,rp)=parts(a)
    require(torch.isfinite(a).all() and (a>=0).all() and (a==a.round()).all() and (a<=LIMIT).all(),'Atomic integer/range')
    require(((ru<=e)&(e<=u)&(u<=w)&(e<=p)&(p<=w)&(rp<=p)&(ru<=rp)).all(),'Necessary within-side relation failed')
    require(((ru==0)==(e==0)).all() and ((e==0)==(u==0)).all(),'Unique zero-direction inconsistency')
    require(((rp==0)==(p==0)).all() and ((p==0)==(w==0)).all(),'Packet zero-direction inconsistency')
    for r in [ru,rp]: require((r.sum(-1)>=1).all() and ((r[...,0]-r[...,1]).abs()<=1).all(),'Direction alternation')
    return a

def minimum(ru,dp):
    n=torch.maximum(torch.ones_like(dp),torch.maximum(2*ru[...,0]-dp,2*ru[...,1]+dp))
    return n+torch.remainder(dp-n,2)

def encode(a):
    a=validate(a); _,(w,p,u,e,ru,rp)=parts(a)
    nu=ru.sum(-1,keepdim=True); du=ru[...,0:1]-ru[...,1:2]
    dp=rp[...,0]-rp[...,1]; k=(rp.sum(-1)-minimum(ru,dp))/2
    return torch.cat([torch.log(nu+.5),torch.asinh(du),torch.log(e-ru+.5),torch.log(u-e+.5),
                      dp[...,None],torch.log(k[...,None]+.5),torch.log(p-torch.maximum(e,rp)+.5),
                      torch.log(w-torch.maximum(u,p)+.5)],-1)

def decode(z):
    z=tensor(z) if not isinstance(z,torch.Tensor) else z
    require(z.is_cuda and z.dtype==torch.float64 and torch.isfinite(z).all() and z.shape[-1]==12,'Invalid codec input')
    j=[0,2,3,4,5,7,8,9,10,11]; value=torch.exp(z[...,j])
    require(torch.isfinite(value).all() and (value<=LIMIT).all(),'Exp/count overflow; no clipping or retry')
    value=value.floor(); n0=value[...,0]; nu=n0.clamp_min(1)
    bound=1-torch.remainder(1-nu,2); latent_limit=torch.asinh(bound)
    dul=torch.maximum(-latent_limit,torch.minimum(latent_limit,z[...,1])); du_raw=torch.sinh(dul)
    du=-bound+2*((du_raw+bound)/2).round()
    ru=torch.stack([(nu+du)/2,(nu-du)/2],-1)
    e=torch.where(ru==0,0,ru+value[...,1:3]); u=torch.where(ru==0,0,e+value[...,3:5])
    dp=z[...,6].round().clamp(-1,1); npacket=minimum(ru,dp)+2*value[...,5]
    rp=torch.stack([(npacket+dp)/2,(npacket-dp)/2],-1)
    p=torch.where(rp==0,0,torch.maximum(e,rp)+value[...,6:8])
    w=torch.where(p==0,0,torch.maximum(u,p)+value[...,8:10])
    a=torch.cat([w,p,u,e,ru,rp],-1); validate(a)
    audit={'N_floor':int((n0<1).sum()),'D_unique_bound':int((z[...,1].abs()>latent_limit).sum()),
           'D_packet_bound':int((z[...,6].abs()>1).sum()),'zero_unique_directions':int((ru==0).sum()),
           'zero_packet_directions':int((rp==0).sum()),'connections':len(a)}
    return a,audit
