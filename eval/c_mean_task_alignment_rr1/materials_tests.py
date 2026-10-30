"""Synthetic-only RR1 material batching tests; caller owns activity budget.

Import/compile does not execute CUDA or consume any real data. run() must be
called explicitly by the guarded RR1 engineering stage.
"""
from common import *
import materials
from collections import Counter


def run():
    from kernel_adapter import adapter
    from latent_cloud import summarize
    guard();a=adapter();sizes=[1,2,3,7,33,64,65]
    clouds=[];descriptors=[]
    for i,n in enumerate(sizes):
        raw=tensor([[10000.,20000.,10.,12.,8000.,19000.,8.,10.,2.,2.,3.,3.]]).repeat(n,1)
        if i%2:raw[0]=tensor([100.,2000.,1.,8.,0.,1500.,0.,6.,0.,1.,1.,1.])
        if i==4:
            raw[:,0]=2**51;raw[:,4]=2**51-1024
        z=a.encode(raw)[None].repeat(M_TRAIN,1,1)
        decoded,_=a.decode(z.reshape(-1,12))
        features0,_=a.summarize_views(decoded.reshape(M_TRAIN,n,12))
        cloud=dict(latent=z,zscale=torch.ones(12,device=device(),dtype=torch.float64)*(1+i/10),
                   views=M_TRAIN,connections=n,features0=features0,
                   audit=dict(synthetic_only=True,visits=[dict(
                       donor_index_sha256='synthetic-dummy-not-a-real-donor-hash')]))
        clouds.append(cloud);descriptors.append(dict(visit_token='v'+str(i),protocol='synthetic',
            content_id='content'+str(i),label_id=LABELS[i%6]))
    deltas=torch.stack([torch.zeros(12,device=device(),dtype=torch.float64),
        tensor([.125 if j%2 else -.0625 for j in range(12)])])
    chunks=materials._blocks(clouds,2)
    require(sorted(i for block in chunks for i in block)==list(range(len(clouds))),
            'RR1 synthetic bucket coverage')
    maximum=0.;rows=[];counts=Counter();seen=[]
    actual=torch.empty((2,len(clouds),M_TRAIN,167),device=device(),dtype=torch.float64)
    for indices,value,audits,_ in materials._summaries(clouds,deltas):
        actual[:,indices]=value;seen.extend(indices)
        cpu=value.cpu().numpy();frames=materials._block_frames(cpu,indices,descriptors,NEW_ARMS[:2])
        for arm,d in frames.items():
            require(len(d)==len(indices)*M_TRAIN and not d.duplicated(['visit_token','view']).any(),
                    'RR1 synthetic metadata row/view association')
        for audit in audits:
            require(audit['feasible'] is True,'RR1 synthetic decoder audit missing')
            counts.update({k:int(v) for k,v in audit.items() if isinstance(v,int) and not isinstance(v,bool)})
        rows.append(dict(indices=indices,rows=len(indices)*M_TRAIN,audits=audits))
    for k,d in enumerate(deltas):
        for i,c in enumerate(clouds):
            reference=summarize(c,d)
            error=float((reference-actual[k,i]).abs().max());maximum=max(maximum,error)
            require(torch.equal(reference,actual[k,i]),'RR1 synthetic batching changed exact FP64 aggregate')
    # A synthetic post-readout row order differing from visit sort is restored.
    pre=pd.DataFrame(list(reversed(descriptors)))
    ordered=[]
    for i,desc in enumerate(descriptors):
        d=pd.DataFrame(actual[0,i].cpu().numpy(),columns=POS)
        for key,value in desc.items():d[key]=value
        d['view']=np.arange(M_TRAIN);ordered.append(d)
    d=materials._ordered_views(pd.concat(ordered,ignore_index=True),pre)
    require(d.visit_token.tolist()==np.repeat(pre.visit_token.to_numpy(),M_TRAIN).tolist(),
            'RR1 synthetic independent source row order changed')
    require(materials._role_signature(dict(id='a',C=['x'])) !=
            materials._role_signature(dict(id='a',C=['u'])),
            'RR1 cache role signature cannot distinguish a changed C scope')
    return dict(passed=True,synthetic_only=True,visits=len(clouds),F=sizes,M=M_TRAIN,
        candidate_corrections=2,aggregate_exact=True,maximum_feature_error=maximum,
        buckets=rows,decoder_counts=dict(counts),padding_excluded=True,
        zero_direction_case=True,large_integer_sum_fallback=True,
        real_training_reads=0,query_reads=0,H_reads=0,new_LR_fits=0)
