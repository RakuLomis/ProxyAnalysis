"""Pure CUDA64 KTA1 four-layer diagnostics, with no filesystem reader or fit.

Finite empirical forecasts use CC1's M**2 V-statistic convention. Source and
target inputs can be scored against the same caller-supplied C-post bag; only
an explicitly certified target pair may enter paired connection errors.
"""
from __future__ import annotations
import math
import torch
import torch.nn.functional as F

BLOCKS={'H96':slice(0,96),'T11':slice(96,107),'Q60':slice(107,167)}
VERSION='KTA1-four-layer-empirical-M2-v1'


def require(ok,message):
    if not bool(ok):raise RuntimeError('KTA1 diagnostics: '+str(message))


def _tensor(value,ndim=None,synthetic=False):
    require(torch.is_tensor(value) and value.dtype==torch.float64 and (synthetic or value.is_cuda),
        'explicit CUDA64 caller-owned tensor')
    require((ndim is None or value.ndim==ndim) and bool(torch.isfinite(value).all()),'finite tensor dimensions')
    return value


def _mass(value,n,like):
    value=like.new_full((n,),1/n) if value is None else _tensor(value,1,synthetic=not like.is_cuda)
    require(value.shape==(n,) and value.device==like.device and (value>0).all()
        and abs(float(value.sum())-1)<1e-12,'caller-supplied strictly positive normalized mass')
    return value


def _scale(scale,d,like):
    scale=like.new_ones(d) if scale is None else _tensor(scale,1,synthetic=not like.is_cuda)
    require(scale.shape==(d,) and scale.device==like.device and (scale>0).all(),
        'frozen training-side positive coordinate scale')
    return scale


def _prefix(weights):
    # CUDA floating cumsum is rejected by some deterministic Torch releases.
    # This exact triangular linear map supplies the same fixed prefix operation.
    return torch.tril(weights.new_ones((len(weights),len(weights))))@weights


def empirical_quantiles(samples,levels,mass=None,*,synthetic=False):
    x=_tensor(samples,2,synthetic);m,d=x.shape;w=_mass(mass,m,x)
    q=x.new_tensor(levels);require(q.ndim==1 and ((q>=0)&(q<=1)).all(),'fixed quantile levels in[0,1]')
    ordered,index=x.sort(0);ww=w[index];cdf=_prefix(ww)
    locations=(cdf[None]>=q[:,None,None]).to(torch.int64).argmax(1)
    # q=1 can exceed a rounded cumulative total by less than an ulp.
    locations=torch.where((cdf[-1][None]<q[:,None]),locations.new_full(locations.shape,m-1),locations)
    return ordered.gather(0,locations)


def distribution_score(samples,truth,scale=None,sample_mass=None,truth_mass=None,*,synthetic=False):
    """Expected proper scores against [D] or an equal/weighted true C-post bag.

    CRPS/energy retain the forecast self-pair diagonal and M**2 denominator
    for uniform samples. Energy distance is additionally labelled as a bag
    discrepancy; unlike energy score it subtracts the true-bag self term.
    """
    x=_tensor(samples,2,synthetic);y=_tensor(truth,None,synthetic)
    if y.ndim==1:y=y[None]
    require(y.ndim==2 and y.shape[1]==x.shape[1] and y.device==x.device,'same-coordinate real truth bag')
    m,d=x.shape;j=len(y);require(m>0 and j>0 and d>0,'nonempty finite forecast and truth bag')
    w=_mass(sample_mass,m,x);v=_mass(truth_mass,j,y);s=_scale(scale,d,x)
    cross=(x[:,None]-y[None]).abs();first=(cross*w[:,None,None]*v[None,:,None]).sum((0,1))
    ordered,order=x.sort(0);ww=w[order];prefix=_prefix(ww)
    half_self=(ww*ordered*(2*prefix-ww-w.sum())).sum(0)
    crps=first-half_self
    z,t=x/s,y/s
    mode='donot_use_mm_for_euclid_dist'
    xy=torch.cdist(z,t,p=2,compute_mode=mode);xx=torch.cdist(z,z,p=2,compute_mode=mode)
    yy=torch.cdist(t,t,p=2,compute_mode=mode)
    ecross=(xy*w[:,None]*v[None]).sum();eself=(xx*w[:,None]*w[None]).sum()
    etrue=(yy*v[:,None]*v[None]).sum();energy=(ecross-.5*eself)/math.sqrt(d)
    mean=(w[:,None]*x).sum(0);real_mean=(v[:,None]*y).sum(0)
    coverage={}
    for level in (.8,.9):
        lo,hi=empirical_quantiles(x,[(1-level)/2,(1+level)/2],w,synthetic=synthetic)
        cv=(((y>=lo)&(y<=hi)).to(x.dtype)*v[:,None]).sum(0)
        coverage[str(int(round(level*100)))]=dict(coverage=float(cv.mean()),coverage_by_coordinate=cv.cpu().tolist(),
            width_standardized=float(((hi-lo)/s).mean()),lower=lo.cpu().tolist(),upper=hi.cpu().tolist())
    return dict(version=VERSION,M=m,true_bag_rows=j,dimensions=d,pair_denominator='M^2' if sample_mass is None else 'weighted_product_mass',
        empirical_distribution=True,continuous_density_claim=False,crps_mean_raw=float(crps.mean()),
        crps_mean_standardized=float((crps/s).mean()),crps_by_coordinate=crps.cpu().tolist(),energy=float(energy),
        energy_distance=float((2*ecross-eself-etrue)/math.sqrt(d)),
        mean_error_standardized=float(((mean-real_mean)/s).square().mean()),coverage=coverage)


def representation_score(samples,truth,scale,sample_mass=None,truth_mass=None,*,synthetic=False):
    x=_tensor(samples,2,synthetic);require(x.shape[1]==167,'frozen Z167-POS representation')
    y=_tensor(truth,None,synthetic);s=_scale(scale,167,x)
    return {name:distribution_score(x[:,ix],y[...,ix],s[ix],sample_mass,truth_mass,synthetic=synthetic)
        for name,ix in {'ALL167':slice(0,167),**BLOCKS}.items()}


def input_support(training,query,mean,scale,*,synthetic=False):
    """No fit: report 13 input-coordinate support in supplied training scale."""
    train=_tensor(training,2,synthetic);q=_tensor(query,2,synthetic)
    mean=_tensor(mean,1,synthetic);scale=_tensor(scale,1,synthetic)
    require(train.shape[1]==q.shape[1]==13 and mean.shape==scale.shape==(13,),'ten connection plus three visit coordinates')
    require(train.device==q.device==mean.device==scale.device and (scale>0).all(),'same frozen center training scale')
    z=(train-mean)/scale;v=(q-mean)/scale;lo,hi=z.amin(0),z.amax(0)
    distance=torch.cdist(v,z,compute_mode='donot_use_mm_for_euclid_dist').square()
    nearest=distance.min(1).values
    below=v<lo;above=v>hi
    return dict(training_rows=len(train),query_rows=len(q),dimensions=13,
        standardized_query=v.cpu().tolist(),below_training_range=below.cpu().tolist(),above_training_range=above.cpu().tolist(),
        any_outside_fraction=float((below|above).any(1).double().mean()),nearest_squared_distance=nearest.cpu().tolist(),
        connection10_outside_fraction=float((below[:,:10]|above[:,:10]).any(1).double().mean()),
        visit3_outside_fraction=float((below[:,10:]|above[:,10:]).any(1).double().mean()),
        post_or_label_used_for_support=False)


def connection_encoding_score(latent,truth_encoded,scale,connection_mass=None,*,target_pair_certificate,synthetic=False):
    """Paired errors are forbidden on the source-input path."""
    require(target_pair_certificate.get('passed') is True and target_pair_certificate.get('input_path')=='T'
        and target_pair_certificate.get('same_connection_pair') is True
        and target_pair_certificate.get('held_content_excluded') is True,
        'strict target-C same-connection offline scoring certificate')
    x=_tensor(latent,3,synthetic);truth=_tensor(truth_encoded,2,synthetic)
    require(x.shape[1:]==truth.shape and truth.shape[1]==12,'M by same-target-connection by12')
    w=_mass(connection_mass,len(truth),truth);scale=_scale(scale,12,truth)
    rows=[distribution_score(x[:,i],truth[i],scale,synthetic=synthetic) for i in range(len(truth))]
    result=dict(M=len(x),connections=len(truth),dimensions=12,input_path='T',same_connection_pair=True,
        connection_equal_within_visit=connection_mass is None)
    for key in ('crps_mean_raw','crps_mean_standardized','energy','mean_error_standardized'):
        result[key]=sum(float(w[i])*r[key] for i,r in enumerate(rows))
    result['coverage']={level:dict(coverage=sum(float(w[i])*r['coverage'][level]['coverage'] for i,r in enumerate(rows)),
        width_standardized=sum(float(w[i])*r['coverage'][level]['width_standardized'] for i,r in enumerate(rows))) for level in ('80','90')}
    result['per_connection']=rows;return result


def codec_trace(latent,atomic,encode,decode,truth_atomic=None,*,synthetic=False):
    """Record transformations; these heterogeneous errors are not additive."""
    z=_tensor(latent,3,synthetic);a=_tensor(atomic,3,synthetic)
    require(z.shape==a.shape and z.shape[-1]==12,'same M byN by12 latent/atomic ledger')
    encoded=encode(a.reshape(-1,12)).reshape_as(z)
    require(torch.isfinite(encoded).all(),'finite post-codec encoding')
    delta=encoded-z
    result=dict(M=len(z),connections=z.shape[1],raw_latent_to_reencoded_MSE=float(delta.square().mean()),
        raw_latent_to_reencoded_max=float(delta.abs().max()),
        raw_latent_to_reencoded_MSE_by_coordinate=delta.square().mean((0,1)).cpu().tolist(),
        integer_atomic=bool((a==a.round()).all()),not_an_additive_causal_decomposition=True)
    if truth_atomic is not None:
        truth=_tensor(truth_atomic,2,synthetic);roundtrip=decode(encode(truth))
        if isinstance(roundtrip,tuple):roundtrip=roundtrip[0]
        require(roundtrip.shape==truth.shape and torch.isfinite(roundtrip).all(),'real-atom codec roundtrip shape')
        result['real_codec_roundtrip']=dict(exact=bool(torch.equal(roundtrip,truth)),max_abs=float((roundtrip-truth).abs().max()))
    return result


def task_projection(probe,generated,truth,scale=None,*,label=None,sample_mass=None,truth_mass=None,synthetic=False):
    """Frozen qualified probe only; no fitting, selection or test-pre read."""
    audit=probe.get('scope_audit',probe.get('audit',{}))
    require(audit.get('passed') is True and audit.get('whole_source_content_excluded') is True
        and audit.get('target_business_excluded') is True,'shared strict content-out/target-business-out probe')
    state=probe.get('state',probe);x=_tensor(generated,2,synthetic);y=_tensor(truth,None,synthetic)
    if y.ndim==1:y=y[None]
    require(x.shape[1]==y.shape[1]==167,'same Z167 post representation')
    weight,bias,mu,sd=(state[k] for k in ('weight','bias','mu','scale'))
    for value in (weight,bias,mu,sd):
        _tensor(value,None,synthetic);require(value.device==x.device,'probe and query have same CUDA device')
    require(weight.shape==(6,167) and bias.shape==(6,) and mu.shape==sd.shape==(167,),'fixed six-class linear probe')
    require((sd>0).all() and all(torch.isfinite(v).all() for v in (weight,bias,mu,sd)),'finite frozen probe coordinates')
    sx=(x-mu)/sd;sy=(y-mu)/sd;z=sx@weight.T+bias;r=sy@weight.T+bias
    w=_mass(sample_mass,len(x),x);v=_mass(truth_mass,len(y),y)
    mz=w@z;mr=v@r;centered=z-z.mean(1,keepdim=True);rc=r-r.mean(1,keepdim=True)
    result=dict(expected_centered_score_error=((w@centered)-(v@rc)).cpu().tolist(),
        mean_centered_score_MSE=float(((w@centered)-(v@rc)).square().mean()),
        mean_score_population_variance=float(((centered-w@centered).square()*w[:,None]).sum(0).mean()),
        same_probe_for_all_kernel_and_input_paths=True,teacher_fitted_here=False)
    if label is not None:
        label=int(label);require(0<=label<6,'six-class score-only truth')
        ce=-z.log_softmax(1)[:,label];rce=-r.log_softmax(1)[:,label]
        mean_ce=-mz.log_softmax(0)[label];real_ce=v@rce;expected=w@ce
        B=mean_ce-real_ce;J=expected-mean_ce
        require(float(J)>=-1e-12 and abs(float(B+J-(expected-real_ce)))<1e-10,'original CE mean/Jensen algebra')
        competitor=mr.clone();competitor[label]=-torch.inf;competitor=int(competitor.argmax())
        margin=(z[:,label]-z[:,competitor]);real_margin=(r[:,label]-r[:,competitor])
        result.update(label=label,fixed_competitor=competitor,expected_CE=float(expected),real_CE=float(real_ce),
            signed_CE_gap=float(expected-real_ce),mean_position_B=float(B),Jensen_J=float(J),
            expected_margin=float(w@margin),real_margin=float(v@real_margin),
            generated_correct_mass=float(w[z.argmax(1)==label].sum()),real_correct_mass=float(v[r.argmax(1)==label].sum()))
        for block,ix in BLOCKS.items():
            change=(w@sx[:,ix]-v@sy[:,ix])@weight[:,ix].T
            result[block+'_margin_shift']=float(change[label]-change[competitor])
    return result


def engineering(device='cuda'):
    """Invented CUDA tensors; compare M**2 scores with direct CPU enumeration."""
    require(device=='cuda' and torch.cuda.is_available(),'CUDA required for KTA1 numerical synthetic acceptance')
    g=torch.Generator(device=device).manual_seed(2026110201)
    x=torch.randn((64,12),device=device,dtype=torch.float64,generator=g)
    y=torch.randn((4,12),device=device,dtype=torch.float64,generator=g)
    score=distribution_score(x,y);xn,yn=x.cpu(),y.cpu()
    first=(xn[:,None]-yn[None]).abs().mean((0,1));pair=(xn[:,None]-xn[None]).abs().mean((0,1))
    error=max(abs(score['crps_by_coordinate'][i]-float((first-.5*pair)[i])) for i in range(12))
    require(error<1e-12,'finite uniform M64 CRPS versus independent full CPU M**2 enumeration')
    unequal=x.new_tensor([.1,.2,.3,.4]);weighted=distribution_score(x[:4],y,truth_mass=unequal,sample_mass=unequal)
    expected=((xn[:4,None]-yn[None]).abs()*unequal.cpu()[:,None,None]*unequal.cpu()[None,:,None]).sum((0,1))
    expected-=.5*((xn[:4,None]-xn[None,:4]).abs()*unequal.cpu()[:,None,None]*unequal.cpu()[None,:,None]).sum((0,1))
    error_w=max(abs(weighted['crps_by_coordinate'][i]-float(expected[i])) for i in range(12))
    require(error_w<1e-12,'weighted product-mass CRPS independent enumeration')
    energy_cpu=(torch.cdist(xn,yn,compute_mode='donot_use_mm_for_euclid_dist').mean()
        -.5*torch.cdist(xn,xn,compute_mode='donot_use_mm_for_euclid_dist').mean())/math.sqrt(12)
    energy_error=abs(score['energy']-float(energy_cpu));require(energy_error<1e-12,'CPU M64 energy V-statistic replay')
    q=empirical_quantiles(x,[.05,.95]);ordered=x.sort(0).values
    require(torch.equal(q,ordered[torch.tensor([3,60],device=x.device)]),'same generalized-inverse M64 quantiles as CC1')
    a=torch.arange(48,device=device,dtype=torch.float64).reshape(1,4,12)
    codec=codec_trace(a,a,lambda v:v,lambda v:(v,{}),a[0])
    require(codec['real_codec_roundtrip']['exact'] and codec['raw_latent_to_reencoded_max']==0,'synthetic codec layer identity')
    features=torch.randn((64,167),device=device,dtype=torch.float64,generator=g)
    real=torch.randn((4,167),device=device,dtype=torch.float64,generator=g)
    probe=dict(weight=torch.randn((6,167),device=device,dtype=torch.float64,generator=g),
        bias=torch.zeros(6,device=device,dtype=torch.float64),mu=torch.zeros(167,device=device,dtype=torch.float64),
        scale=torch.ones(167,device=device,dtype=torch.float64),audit=dict(passed=True,
        whole_source_content_excluded=True,target_business_excluded=True))
    projected=task_projection(probe,features,real,label=2)
    block_error=abs(sum(projected[k+'_margin_shift'] for k in BLOCKS)
        -(projected['expected_margin']-projected['real_margin']))
    require(block_error<1e-10,'H/T/Q score changes sum for one shared fixed competitor')
    rejected=False
    try:connection_encoding_score(x[:,None],y[:1],x.new_ones(12),target_pair_certificate=dict(passed=True,input_path='S'),synthetic=False)
    except RuntimeError:rejected=True
    require(rejected,'source-input path cannot request paired-connection errors')
    return dict(passed=True,synthetic_only=True,M=64,CRPS_max_error=error,weighted_CRPS_max_error=error_w,
        energy_max_error=energy_error,quantile_exact=True,codec_identity_passed=True,task_block_max_error=block_error,
        M2_not_M_Mminus1=True,source_pair_misuse_rejected=True,H_reads=0,query_pre_reads=0,new_fits=0)
