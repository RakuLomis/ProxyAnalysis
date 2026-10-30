"""Batched POS167 aggregation; same empirical inverse CDF, no interpolation."""
from common import *
from feasible_connection import validate
from representation import LEVELS,summarize,from_atomic

def summarize_views(a):
    require(a.is_cuda and a.dtype==torch.float64 and a.ndim==3 and a.shape[-1]==12,'[M,F,12] CUDA64')
    validate(a);m,n,_=a.shape;require(n>0,'Nonempty visit')
    v=torch.cat([a[...,[0,1,4,5,2,3,6,7]],a[...,10:12].sum(-1,keepdim=True),a[...,8:10].sum(-1,keepdim=True)],-1)
    h=[];quant=[];p0=[];support=[]
    levels=tensor(LEVELS)
    for j in range(10):
        edges=tensor([1,256,1024,4096,16384,65536,262144,1048576] if j<4 else [1,2,3,4,8,16,32,64,128])
        vv=v[...,j].contiguous();idx=torch.bucketize(vv,edges,right=True)
        hh=(idx[...,None]==torch.arange(len(edges)+1,device=device())).sum(1).to(torch.float64)/n;h.append(hh)
        nz=(vv>0).sum(1);support.append(nz);p0.append((vv==0).sum(1).to(torch.float64)/n)
        # Positives sort first. Comparing the same j/n CDF avoids changed rounding at p*n integer boundaries.
        sv=torch.sort(torch.where(vv>0,vv,torch.full_like(vv,float('inf'))),dim=1).values
        cdf=torch.arange(1,n+1,device=device(),dtype=torch.float64)[None,:]/nz.clamp_min(1)[:,None]
        ranks=(cdf[:,:,None]<levels[None,None,:]).sum(1).clamp_max(n-1)
        qq=torch.log1p(torch.gather(sv,1,ranks));qq=torch.where(nz[:,None]>0,qq,0.);quant.append(qq)
    hh=torch.cat(h,1);tot=torch.cat([torch.log1p(v.sum(1)),torch.full((m,1),float(np.log1p(n)),device=device(),dtype=torch.float64)],1)
    result=torch.cat([hh,tot,torch.cat(quant,1)],1)
    require(result.shape==(m,167) and torch.isfinite(result).all(),'POS aggregate invalid')
    return result,dict(p0=torch.stack(p0,1),F_pos=torch.stack(support,1),totals=tot,F=n)

def replay(a):
    got,_=summarize_views(a);ref=[]
    for row in a.detach().cpu().numpy():ref.append(summarize(from_atomic(pd.DataFrame(row,columns=ATOMIC)))['Z167-POS'])
    err=float((got-tensor(ref)).abs().max());require(err<=1e-14,'GPU POS aggregation mismatch')
    return dict(passed=True,max_error=err,views=len(a),connections_per_view=a.shape[1])
