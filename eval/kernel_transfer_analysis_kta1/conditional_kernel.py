"""KTA1 conditional connection residuals; pure injected CC1 mathematics.

No file, configuration, controller, dataset or historical common module is
opened here. All legacy functions and already-authorized tensors are supplied
by the caller. The old center, q3 selection and raw12 codec remain unchanged.
"""
from __future__ import annotations
import hashlib
import math
import numpy as np
import pandas as pd
import pyarrow  # Preserve the registered native-library import order.
import torch

VERSION='KTA1-Q10-conditional-raw12-four-cell-v1'
GAMMA=1.
PAIR_COUNT=2048
BANDWIDTH_SEED=2026110201
QUERY_CHUNK=64
PERMUTATION_NAMESPACE='KTA1-within-donor-visit-whole12-binding-v1'


def require(value,message):
    if not bool(value):raise RuntimeError('KTA1 conditional kernel: '+str(message))


def _guard(guard):
    if guard is not None:guard()


def _module(legacy,key):
    if key=='codec':return legacy.get(key,legacy.get('feasible_connection'))
    require(key in legacy,'injected pure legacy module '+key)
    return legacy[key]


def _metadata(value):
    return value.detach().cpu().tolist()


def _ordered(frame,atomic):
    result=[]
    for visit,positions in frame.groupby('local_visit',sort=False).indices.items():
        current=frame.iloc[positions];values=current[list(atomic)].to_numpy(dtype=np.float64)
        order=np.lexsort(tuple(values[:,j] for j in range(len(atomic)-1,-1,-1)))
        current=current.iloc[order]
        signature=hashlib.sha256(current[list(atomic)].to_numpy(dtype=np.float64).tobytes()).hexdigest()
        result.append((signature,str(visit),np.asarray(positions)[order]))
    result.sort(key=lambda v:v[0])
    require(len(result)==4,'each training donor content has four independent side-local visits')
    return result


def _fit_bandwidth(q,lengths,guard=None):
    """2048 independent hierarchical pre-pairs, without retry or jitter."""
    require(q.ndim==4 and q.shape[-1]==10 and q.dtype==torch.float64,'padded standardized Q10')
    lens=lengths.detach().cpu().numpy().astype(np.int64)
    rng=np.random.default_rng(BANDWIDTH_SEED)
    c=rng.integers(0,len(q),size=(PAIR_COUNT,2));v=rng.integers(0,4,size=(PAIR_COUNT,2))
    j=np.floor(rng.random((PAIR_COUNT,2))*lens[c,v]).astype(np.int64)
    ix=lambda a:torch.as_tensor(a,device=q.device,dtype=torch.long)
    ends=q[ix(c),ix(v),ix(j)]
    squared=(ends[:,0]-ends[:,1]).square().sum(1)
    require(bool(torch.isfinite(squared).all()),'finite training-only hierarchical pair distances')
    first=q[0,0,0];constant=True
    for ci in range(len(q)):
        for vi in range(4):
            _guard(guard)
            if not bool((q[ci,vi,:int(lens[ci,vi])]==first).all()):constant=False
    positive=squared[squared>0]
    if constant:
        require(len(positive)==0,'constant Q10 has exactly zero pair distances');h2=None
    else:
        require(len(positive)>0,'bandwidth_unresolved: nonconstant training Q10 but no positive sampled pair; no resampling')
        h2=float(torch.quantile(positive,.5,interpolation='linear'))
        require(math.isfinite(h2) and h2>0,'positive finite median squared bandwidth')
    fingerprint=hashlib.sha256(np.stack([c,v,j],axis=-1).tobytes()).hexdigest()
    return h2,dict(passed=True,pairs=PAIR_COUNT,seed=BANDWIDTH_SEED,
        endpoint_sampling='independent content-uniform/visit-uniform/connection-uniform',
        cross_content_and_visit_pairs_allowed=True,positive_pairs=int(len(positive)),h_squared=h2,
        quantile='linear-median-of-strictly-positive-squared-distances',
        global_Q10_exact_constant=constant,uniform_exact_alias=constant,
        sampled_hierarchical_indices_sha256=fingerprint,new_draws_after_no_positive=0,
        coordinates='full-center-training-Q10-mean-scale-only',held_or_query_used=False)


def prepare(pool,donor_pre_frame,legacy,guard=None):
    """Append training pre conditions to an accepted raw12 residual pool.

    ``legacy`` supplies center/context/sampler/codec and optionally
    residual_pool. No old controller/common import is performed by this file.
    """
    _guard(guard);require(isinstance(legacy,dict),'explicit injected pure module dictionary')
    for key in ('center','context','sampler'):require(_module(legacy,key) is not None,'legacy '+key)
    require(_module(legacy,'codec') is not None,'injected raw12 codec')
    require(pool['kind'] in ('P','G'),'P or anonymous G pool')
    sampler=_module(legacy,'sampler');center=_module(legacy,'center');atomic=list(sampler.ATOMIC)
    require(len(atomic)==12 and isinstance(donor_pre_frame,pd.DataFrame),'raw12 training pre dataframe')
    frame=donor_pre_frame.reset_index(drop=True)
    _module(legacy,'context').validate_frame(frame)
    require(set(frame.content_token.astype(str))==set(pool['contents'])
        and len(pool['contents'])>=9,'same accepted training content set, minimum9')
    model=pool['full_model'];raw=center.inputs(frame,True)
    require(raw.ndim==2 and raw.shape==(len(frame),13) and raw.dtype==torch.float64
        and bool(torch.isfinite(raw).all()) and model['mean'].shape==model['scale'].shape==(13,),
        'original ten connection plus three visit input coordinates')
    require(bool((model['scale'][:10]>0).all()),'positive original full-scope connection scale')
    normalized=(raw[:,:10]-model['mean'][:10])/model['scale'][:10]
    require(bool(torch.isfinite(normalized).all()),'finite full-scope standardized pre Q10')
    values=pool['pre_values'];lengths=pool['pre_lengths']
    require(values.ndim==4 and values.shape[:2]==(len(pool['contents']),4) and values.shape[-1]==12
        and values.dtype==torch.float64 and values.device==raw.device
        and lengths.shape==values.shape[:2] and bool((lengths>0).all()),'accepted padded raw12 pre side pool')
    conditions=raw.new_zeros((*values.shape[:3],10));seen=[]
    for ci,content in enumerate(pool['contents']):
        ix=np.flatnonzero(frame.content_token.astype(str).to_numpy()==str(content));current=frame.iloc[ix].reset_index(drop=True)
        ordered=_ordered(current,atomic)
        expected=pool.get('visits',[None]*len(pool['contents']))[ci]
        if expected is not None:require(str(expected['content_token'])==str(content),'same canonical donor content order')
        for vi,(signature,visit,positions) in enumerate(ordered):
            _guard(guard);n=len(positions)
            require(n==int(lengths[ci,vi]),'donor condition and residual connection lengths exactly agree')
            if expected is not None:
                old=expected['pre_visits'][vi]
                require(old['pre_signature']==signature and old['pre_connections']==n,
                    'same numeric side-local donor visit and connection ordering')
            idx=torch.as_tensor(ix[positions],device=raw.device,dtype=torch.long)
            conditions[ci,vi,:n]=normalized[idx]
            seen.extend(map(int,ix[positions]))
    require(sorted(seen)==list(range(len(frame))),'one training pre condition for every original donor row')
    h2,bandwidth=_fit_bandwidth(conditions,lengths,guard)
    permutations={};permutation_records=[]
    if pool['kind']=='P':
        for ci in range(len(pool['contents'])):
            for vi in range(4):
                generator=sampler._generator(pool['input_sha256'],PERMUTATION_NAMESPACE,ci,vi)
                n=int(lengths[ci,vi]);permutation=torch.randperm(n,generator=generator,device=raw.device)
                require(torch.equal(permutation.sort().values,torch.arange(n,device=raw.device)),
                    'PERM preserves the entire raw12 residual multiset')
                permutations[ci,vi]=permutation
                permutation_records.append(dict(content_index=ci,visit_index=vi,connections=n,
                    permutation_sha256=hashlib.sha256(permutation.cpu().numpy().tobytes()).hexdigest()))
    audit=dict(passed=True,version=VERSION,kind=pool['kind'],pool_sha256=pool['input_sha256'],
        donor_conditions_rows=len(frame),donor_contents=len(pool['contents']),four_visits_per_content=True,
        condition_dimensions=10,visit_context_dimensions=3,connection_scale='full-center-first10',
        residual_units='raw-12D-encoding',donor_LOCO_scales_not_mixed=True,
        gamma=GAMMA,bandwidth=bandwidth,permutations=permutation_records,
        post_matched_by_condition=False,G_post_independent_uniform=pool['kind']=='G',
        paired_pool_read_by_G=False,held_or_query_in_bandwidth=False)
    return dict(pool=pool,conditions=conditions,h_squared=h2,uniform_alias=h2 is None,
        permutations=permutations,legacy=legacy,audit=audit)


def _uniform_draw(pool,selected,N,sampler,key,purpose,visit,m):
    """Use actual legacy draw and independently recover its shared uniforms."""
    method=pool['kind']+'-V';generator=sampler._generator(key,method,purpose,str(visit),'view',m)
    value,index=sampler._draw(pool,selected,N,True,generator)
    generator=sampler._generator(key,method,purpose,str(visit),'view',m)
    c=selected[torch.randint(len(selected),(1,),device=value.device,generator=generator)]
    v=torch.randint(4,(1,),device=value.device,generator=generator)
    u=torch.rand(N,device=value.device,dtype=torch.float64,generator=generator)
    j=(u*pool['pre_lengths'][c,v]).floor().long()
    require(bool((index[:,0]==c).all()) and bool((index[:,1]==v).all()) and torch.equal(index[:,3],j),
        'legacy exact content/visit/uniform connection random path')
    if pool['kind']=='G':
        w=torch.randint(4,(1,),device=value.device,generator=generator)
        k=(torch.rand(N,device=value.device,dtype=torch.float64,generator=generator)*pool['post_lengths'][c,w]).floor().long()
        require(bool((index[:,2]==w).all()) and torch.equal(index[:,4],k),'G post remains independent uniform legacy draw')
    return value,index,u


def _cdf(weights):
    """Deterministic CUDA inclusive scan; no unsupported cumsum fallback.

    Positive sums use a fixed parallel tree. Cummax repairs only floating-point
    prefix inversions; the independently verified increment error remains below
    1e-12. This numerical CDF construction never clips a generated quantity.
    """
    result=weights.clone();step=1
    while step<result.shape[1]:
        result=torch.cat([result[:,:step],result[:,step:]+result[:,:-step]],dim=1)
        step*=2
    monotone=torch.cummax(result,dim=1).values
    require(float((monotone-result).abs().max())<1e-12,'prefix monotonicity roundoff is below fixed numerical tolerance')
    cdf=monotone/monotone[:,-1:]
    increments=torch.cat([cdf[:,:1],cdf[:,1:]-cdf[:,:-1]],dim=1)
    require(float((increments-weights).abs().max())<1e-12 and bool((cdf[:,-1]==1).all()),
        'deterministic inverse-CDF probabilities independently reproduce normalized weights')
    return cdf


def _condition(prepared,q,selected,indices,uniforms,permute,guard):
    """Analytic b1 and conditional draws, bounded by64 query connections."""
    pool=prepared['pool'];kind=pool['kind'];M,N=uniforms.shape;h2=prepared['h_squared']
    require(h2 is not None,'nondegenerate conditional probabilities')
    b1=q.new_zeros((N,12));epsilon=q.new_empty((M,N,12))
    squared_mass=q.new_zeros(N);maximum_weight=q.new_zeros(N);nearest=q.new_full((N,),float('inf'))
    mass_error=0.;hierarchy=len(selected)*4
    for cvalue in selected.detach().cpu().tolist():
        ci=int(cvalue)
        for vi in range(4):
            _guard(guard);n=int(pool['pre_lengths'][ci,vi]);donor=prepared['conditions'][ci,vi,:n]
            values=pool['pre_values'][ci,vi,:n]
            if permute:values=values[prepared['permutations'][ci,vi]]
            matched=torch.nonzero((indices[:,0,0]==ci)&(indices[:,0,1]==vi),as_tuple=False).flatten()
            postmean=pool['post_means'][ci].mean(0) if kind=='G' else None
            for start in range(0,N,QUERY_CHUNK):
                _guard(guard);stop=min(N,start+QUERY_CHUNK)
                distance=torch.cdist(q[start:stop],donor,p=2,compute_mode='donot_use_mm_for_euclid_dist').square()
                weights=torch.softmax(-distance/(2*h2),dim=1)
                require(bool(torch.isfinite(weights).all()),'finite normalized Q10 connection probabilities')
                mass_error=max(mass_error,float((weights.sum(1)-1).abs().max()))
                expected=weights@values
                if kind=='G':expected=postmean-expected
                b1[start:stop]+=expected/hierarchy
                squared_mass[start:stop]+=weights.square().sum(1)/(hierarchy**2)
                maximum_weight[start:stop]=torch.maximum(maximum_weight[start:stop],weights.amax(1)/hierarchy)
                nearest[start:stop]=torch.minimum(nearest[start:stop],distance.amin(1))
                if len(matched):
                    cdf=_cdf(weights)
                    target=uniforms[matched,start:stop].T.contiguous()
                    j=torch.searchsorted(cdf.contiguous(),target,right=True).T
                    require(bool(((j>=0)&(j<n)).all()),'inverse CDF selects valid donor connection, no rejection')
                    draw=values[j]
                    if kind=='G':
                        w=indices[matched,start:stop,2];k=indices[matched,start:stop,4]
                        draw=pool['post_values'][ci,w,k]-draw
                    epsilon[matched,start:stop]=draw
    require(mass_error<1e-12 and bool(torch.isfinite(b1).all()) and bool(torch.isfinite(epsilon).all()),
        'complete analytic b1 and complete whole-vector conditional sampling')
    return b1,epsilon,dict(probability_sum_max_error=mass_error,
        donor_joint_ESS=1/squared_mass,maximum_joint_weight=maximum_weight,
        nearest_squared_Q10_distance=nearest,hierarchical_donor_visits=hierarchy)


def _variant(variant,kind,permute):
    text=str(variant).upper().replace('-','').replace('_','')
    if text.endswith('PERM'):text=text[:-4];permute=True
    if text.endswith(('P','G')):
        require(text[-1]==kind,'variant cannot cross P/G pool capability');text=text[:-1]
    require(text in ('K00','K10','K01','K11'),'registered four-cell kernel')
    require(not permute or (kind=='P' and text=='K11'),'PERM only registered for full P conditional kernel')
    require(kind=='P' or text in ('K00','K11'),'G main matrix contains only K00/K11')
    return text,bool(permute)


def generate(prepared,query_frame,variant='K11',M=8,purpose='training',key='',gamma=GAMMA,
             permute=False,guard=None,return_details=False,_return_components=False):
    """Generate raw12 atoms; optional tensor details are never put in JSON audit.

    Returns ``(atomic,audit)`` or ``(atomic,audit,details)``. Caller performs
    Z167 aggregation with its separately authenticated pure representation code.
    """
    _guard(guard);require(type(M) is int and M in (8,64),'fixed M8 training/M64 empirical diagnostics')
    require(float(gamma) in (0.,1.) and math.isfinite(float(gamma)),'fixed gamma1, gamma0 engineering replay only')
    pool=prepared['pool'];legacy=prepared['legacy'];sampler=_module(legacy,'sampler')
    center=_module(legacy,'center');codec=_module(legacy,'codec');kind=pool['kind']
    variant,permute=_variant(variant,kind,permute)
    frame=query_frame.reset_index(drop=True);_module(legacy,'context').validate_frame(frame)
    predicted=center.predict_latent(pool['full_model'],frame)
    require(predicted.shape==(len(frame),12) and predicted.dtype==torch.float64,'unchanged original raw12 center')
    queryinputs=center.inputs(frame,True);q=(queryinputs[:,:10]-pool['full_model']['mean'][:10])/pool['full_model']['scale'][:10]
    require(bool(torch.isfinite(q).all()),'finite query pre conditions')
    baseline_alias=variant=='K00' or float(gamma)==0. or prepared['uniform_alias']
    if baseline_alias:
        old_atomic,old_audit=sampler.generate(pool,frame,kind+'-V',M,purpose,key)
        if not return_details:
            return old_atomic,dict(passed=True,version=VERSION,variant=variant,kind=kind,
                gamma=float(gamma),M=M,exact_legacy_alias=True,legacy=old_audit,
                alias_reason='K00' if variant=='K00' else ('gamma0' if gamma==0 else 'constant_Q10'),
                posthoc_clipping=False,retries=0)
    atomic=predicted.new_empty((M,len(frame),12));latent_all=torch.empty_like(atomic)
    epsilon0_all=torch.empty_like(atomic) if _return_components else None
    epsilon1_all=torch.empty_like(atomic) if _return_components else None
    b0_all=predicted.new_empty((len(frame),12));b1_all=torch.empty_like(b0_all)
    supports=[];decoder=[];visit_audits=[]
    for visit,positions in frame.groupby('local_visit',sort=True).indices.items():
        _guard(guard);original=np.asarray(positions);values=frame.iloc[original][sampler.ATOMIC].to_numpy(dtype=np.float64)
        order=np.lexsort(tuple(values[:,j] for j in range(11,-1,-1)));ix=original[order]
        current=frame.iloc[ix];selected,b0,old_local=sampler.local_parameters(pool,current);N=len(ix)
        require(len(selected)==8 and b0.shape==(12,),'unchanged q3 eight-content selection and local b0')
        zeros=[];indices=[];uniforms=[]
        for m in range(M):
            value,index,u=_uniform_draw(pool,selected,N,sampler,key,purpose,visit,m)
            zeros.append(value);indices.append(index);uniforms.append(u)
        epsilon0=torch.stack(zeros);indices=torch.stack(indices);uniforms=torch.stack(uniforms)
        if baseline_alias:
            b1=b0[None].expand(N,12);epsilon1=epsilon0;support=dict(hierarchical_donor_visits=32)
        else:
            b1,epsilon1,support=_condition(prepared,q[ix],selected,indices,uniforms,permute,guard)
        bzero=b0[None].expand(N,12);delta=b1-bzero;base=predicted[ix]
        if baseline_alias:latent=base[None]+(epsilon0-b0)
        elif variant=='K10':latent=base[None]+delta[None]+(epsilon0-b0)
        elif variant=='K01':latent=base[None]+(epsilon1-b1[None])
        else:latent=base[None]+delta[None]+(epsilon1-b1[None])
        if not baseline_alias and variant=='K11':
            error=float((latent-(base[None]+(epsilon1-b0))).abs().max())
            require(error<1e-10,'full K11 equals old-center plus uncentered conditional residual')
        decoded,decodeaudit=codec.decode(latent.reshape(M*N,12))
        atomic[:,ix]=decoded.reshape(M,N,12);latent_all[:,ix]=latent;b0_all[ix]=bzero;b1_all[ix]=b1
        if _return_components:epsilon0_all[:,ix]=epsilon0;epsilon1_all[:,ix]=epsilon1
        supports.append(dict(visit=str(visit),positions=ix.tolist(),**support))
        decoder.append(dict(visit=str(visit),**decodeaudit))
        visit_audits.append(dict(visit=str(visit),connections=N,q3_selection=old_local,
            selected_contents=_metadata(selected),donor_visit_shared=True,
            conditional_mean_shift_rms=float(delta.square().mean().sqrt()),
            donor_index_sha256=hashlib.sha256(indices.cpu().numpy().tobytes()).hexdigest(),
            G_post_draw_index_sha256=hashlib.sha256(indices[:,:,[0,2,4]].cpu().numpy().tobytes()).hexdigest()
                if kind=='G' else None,
            sampled_conditional_connection_boundaries_are_not_semantic_stages=True))
    if baseline_alias:
        require(torch.equal(atomic,old_atomic),'K00/gamma0/degenerate old random path and codec exact tensor replay')
        atomic=old_atomic
    require(bool(torch.isfinite(atomic).all()),'finite decoded conditional atom cloud')
    audit=dict(passed=True,version=VERSION,variant=variant,kind=kind,gamma=float(gamma),M=M,
        pool_sha256=pool['input_sha256'],bandwidth=prepared['audit']['bandwidth'],
        analytic_b1=not baseline_alias,conditional_center_is_not_M8_sample_mean=True,
        b1_semantics='analytic-new-Q10-conditional-mean' if not baseline_alias else 'uniform-kernel-b0;new-conditional-b1-not-evaluated',
        exact_legacy_alias=baseline_alias,permuted_binding=permute,whole12_vectors=True,
        G_post_independent_uniform=kind=='G',post_distance_matching=False,
        original_full_center_unchanged=True,centering_units='raw-12D-encoding',
        decoded_mean_preservation_claim=False,query_chunk=QUERY_CHUNK,
        visits=visit_audits,decoder=decoder,retries=0,posthoc_clipping=False)
    details=dict(latent=latent_all,atomic=atomic,predicted=predicted,b0=b0_all,b1=b1_all,
        delta=b1_all-b0_all,visit_support=supports,decoder=decoder,
        scope=dict(pool_sha256=pool['input_sha256'],train_contents=list(pool['contents']),
                   held_or_query_used_for_fitting=False))
    if _return_components:details.update(epsilon0=epsilon0_all,epsilon1=epsilon1_all)
    return (atomic,audit,details) if return_details else (atomic,audit)


def generate_bundle(prepared,query_frame,M=8,purpose='training',key='',gamma=GAMMA,
                    guard=None,return_details=False):
    """Share original residual draws and analytic means across all four P cells.

    No variant is derived from another variant's rounded atoms or latent minus
    delta. The common epsilon0/epsilon1 and b0/b1 are inserted directly into
    each registered formula before independent codec decoding. PERM and G are
    separate calls because their residual distributions are different.
    """
    require(prepared['pool']['kind']=='P','four-cell shared bundle belongs to P only')
    a11,l11,d=generate(prepared,query_frame,'K11P',M,purpose,key,gamma=gamma,
        guard=guard,return_details=True,_return_components=True)
    clean={k:v for k,v in d.items() if k not in ('epsilon0','epsilon1')}
    result={};base=d['predicted'][None];b0=d['b0'][None];b1=d['b1'][None];delta=d['delta'][None]
    for variant in ('K00','K10','K01','K11'):
        _guard(guard)
        if l11['exact_legacy_alias']:
            atomic=a11;latent=d['latent'];audit=dict(l11,variant=variant)
        elif variant=='K11':atomic=a11;latent=d['latent'];audit=dict(l11)
        else:
            if variant=='K00':latent=base+(d['epsilon0']-b0)
            elif variant=='K10':latent=base+delta+(d['epsilon0']-b0)
            else:latent=base+(d['epsilon1']-b1)
            flat,decoder=_module(prepared['legacy'],'codec').decode(latent.reshape(-1,12))
            atomic=flat.reshape_as(a11);audit=dict(l11,variant=variant,
                exact_legacy_alias=variant=='K00',shared_draw_bundle=True,
                decoder=[dict(whole_query=True,**decoder)])
        detail=dict(clean,latent=latent,atomic=atomic)
        result[variant+'P']=(atomic,audit,detail) if return_details else (atomic,audit)
    return result
