"""Artificial-only KTA1 conditional kernel and legacy random-path checks.

The private AST fixture reads only four mathematical source files. It never
imports legacy common/controllers or opens data/model artifacts. It is not
the production source-authentication loader used by the caller.
"""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import ast
import hashlib
import json
from pathlib import Path
import types
import numpy as np
import pandas as pd
import pyarrow
import torch
import torch.nn.functional as F
import conditional_kernel as kernel

ATOMIC=[f'{v}_{d}' for v in ('W','P','U','E','R_unique','R_packet') for d in ('up','down')]
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']


def require(value,message):
    if not bool(value):raise AssertionError(message)


def _legacy():
    source=Path(__file__).absolute().parents[1]/'context_conditional_channel'
    exports=dict(torch=torch,F=F,np=np,pd=pd,hashlib=hashlib,json=json,Path=Path,
        ATOMIC=ATOMIC,FEATURES=FEATURES,require=require,guard=lambda:None,
        device=lambda:torch.device('cuda'),tensor=lambda v:torch.as_tensor(
            v.to_numpy(dtype=np.float64) if isinstance(v,(pd.DataFrame,pd.Series)) else v,
            device='cuda',dtype=torch.float64))
    def load(name,extra=None):
        path=source/(name+'.py');tree=ast.parse(path.read_text(encoding='utf8'))
        tree.body=[n for n in tree.body if not((isinstance(n,ast.ImportFrom) and n.module in
            ('common','context','center','feasible_connection')) or (isinstance(n,ast.Import)
                and any(a.name in ('context','center','feasible_connection') for a in n.names)))]
        module=types.ModuleType('synthetic_private_'+name);module.__dict__.update(exports)
        if extra:module.__dict__.update(extra)
        exec(compile(tree,str(path),'exec'),module.__dict__);return module
    context=load('context');codec=load('feasible_connection')
    center=load('center',dict(visit_conditions=context,encode=codec.encode,decode=codec.decode))
    sampler=load('sampler',dict(visit_conditions=context,predict_latent=center.predict_latent,decode=codec.decode))
    return dict(context=context,codec=codec,center=center,sampler=sampler)


def _atoms(ci,vi,j,post=False):
    r=1+(ci+vi+j)%3;ru=np.array([r,r],float);rp=ru+((ci+j)%2)
    e=ru+np.array([2+j,3+vi]);u=e+np.array([20+ci*4+j,15+vi*3+j])
    p=np.maximum(e,rp)+np.array([3+vi,4+j]);w=np.maximum(u,p)+np.array([40+ci*5+j,30+vi*4+j])
    if post:w=w+np.array([5+(j%2)*7,3+ci]);u=u+np.array([2,1]);w=np.maximum(w,u)
    return np.concatenate([w,p,u,e,ru,rp])


def _frames():
    pre=[];post=[]
    for ci in range(9):
        for vi in range(4):
            for j in range(3+(ci+vi)%3):
                base=dict(content_token='synthetic-c'+str(ci),local_visit=f'synthetic-c{ci}-v{vi}')
                pre.append(dict(base,**dict(zip(ATOMIC,_atoms(ci,vi,j)))))
                post.append(dict(base,**dict(zip(ATOMIC,_atoms(ci,vi,j,True)))))
    return pd.DataFrame(pre),pd.DataFrame(post)


def _pool(pre,post,kind,legacy):
    center=legacy['center'];codec=legacy['codec'];context=legacy['context']
    q=center.inputs(pre,True);w=center.masses(pre);mean=w@q
    sd=((q-mean).square()*w[:,None]).sum(0).sqrt();scale=torch.where(sd<1e-10,torch.ones_like(sd),sd)
    model=dict(mean=mean,scale=scale,zscale=q.new_ones(12),coef=q.new_zeros((14,12)),
        with_context=True,train_contents=sorted(pre.content_token.unique()))
    prediction=center.predict_latent(model,pre);encoded=codec.encode(torch.as_tensor(post[ATOMIC].to_numpy(),device='cuda',dtype=torch.float64))
    contents=sorted(pre.content_token.unique());maximum=max(pre.groupby('local_visit').size())
    values=q.new_zeros((9,4,maximum,12));lengths=torch.zeros((9,4),device='cuda',dtype=torch.long)
    means=q.new_empty((9,4,12));postvalues=torch.zeros_like(values);postmeans=torch.empty_like(means);visits=[]
    for ci,content in enumerate(contents):
        positions=np.flatnonzero(pre.content_token.eq(content).to_numpy());part=pre.iloc[positions].reset_index(drop=True)
        rows=[]
        for vi,(signature,visit,ii) in enumerate(kernel._ordered(part,ATOMIC)):
            ix=torch.as_tensor(positions[ii],device='cuda');n=len(ii)
            vals=encoded[ix]-prediction[ix] if kind=='P' else prediction[ix]
            values[ci,vi,:n]=vals;lengths[ci,vi]=n;means[ci,vi]=vals.mean(0)
            rows.append(dict(pre_signature=signature,pre_visit=visit,pre_connections=n))
            # Anonymous G post visits have a deliberately unrelated order.
            jj=(vi+2)%4;postvalues[ci,jj,:n]=encoded[ix];postmeans[ci,jj]=encoded[ix].mean(0)
        visits.append(dict(content_token=content,pre_visits=rows))
    pool=dict(kind=kind,input_sha256='synthetic-'+kind,full_model=model,context=context.fit_scope(pre),
        contents=contents,pre_values=values,pre_lengths=lengths,pre_means=means,visits=visits)
    if kind=='P':pool['content_means']=means.mean(1)
    else:
        postlengths=lengths.roll(2,1)
        pool.update(post_values=postvalues,post_lengths=postlengths,post_means=postmeans,
            content_means=postmeans.mean(1)-means.mean(1))
    return pool


def _numpy_b1(prepared,current,legacy,permute=False):
    pool=prepared['pool'];selected,_b0,_audit=legacy['sampler'].local_parameters(pool,current)
    q=legacy['center'].inputs(current,True)[:,:10]
    q=((q-pool['full_model']['mean'][:10])/pool['full_model']['scale'][:10]).cpu().numpy()
    result=np.zeros((len(q),12))
    for ci in selected.cpu().tolist():
        for vi in range(4):
            n=int(pool['pre_lengths'][ci,vi]);donor=prepared['conditions'][ci,vi,:n].cpu().numpy()
            vals=pool['pre_values'][ci,vi,:n].cpu().numpy()
            if permute:vals=vals[prepared['permutations'][ci,vi].cpu().numpy()]
            z=-np.sum((q[:,None]-donor[None])**2,axis=2)/(2*prepared['h_squared'])
            p=np.exp(z-z.max(1,keepdims=True));p/=p.sum(1,keepdims=True)
            moment=p@vals
            if pool['kind']=='G':moment=pool['post_means'][ci].mean(0).cpu().numpy()-moment
            result+=moment/32
    return result


def run(legacy=None):
    require(torch.cuda.is_available(),'synthetic CUDA64 engineering has no production CPU fallback')
    torch.use_deterministic_algorithms(True);torch.backends.cuda.matmul.allow_tf32=False
    legacy=_legacy() if legacy is None else legacy
    pre,post=_frames();query=pre[pre.local_visit.eq('synthetic-c0-v0')].reset_index(drop=True)
    records=[]
    for kind in ('P','G'):
        pool=_pool(pre,post,kind,legacy);prepared=kernel.prepare(pool,pre,legacy)
        old,old_audit=legacy['sampler'].generate(pool,query,kind+'-V',8,'synthetic','fixed')
        baseline,audit,details=kernel.generate(prepared,query,'K00'+kind,8,'synthetic','fixed',return_details=True)
        require(torch.equal(old,baseline),'old K00 exact random path')
        variants=('K10','K01','K11') if kind=='P' else ('K11',)
        generated={}
        for variant in variants:
            a,log,d=kernel.generate(prepared,query,variant+kind,8,'synthetic','fixed',return_details=True)
            generated[variant]=d
            expected=_numpy_b1(prepared,query,legacy)
            error=float(np.max(np.abs(expected-d['b1'].cpu().numpy())))
            require(error<1e-10,'independent NumPy full-content/visit/connection analytic b1')
            alias,zero=kernel.generate(prepared,query,variant+kind,8,'synthetic','fixed',gamma=0)
            require(torch.equal(alias,old) and zero['exact_legacy_alias'],'gamma0 exact old draw and codec')
            records.append(dict(kind=kind,variant=variant,b1_numpy_max_error=error,atomic_finite=True))
        if kind=='P':
            d10,d01,d11=[generated[v] for v in ('K10','K01','K11')]
            require(float(((d10['latent']-details['latent'])-d10['delta'][None]).abs().max())<1e-10,'K10 center-only finite-view identity')
            require(float(((d11['latent']-d01['latent'])-d11['delta'][None]).abs().max())<1e-10,'K11-minus-K01 same center delta')
            require(float((d11['latent']-d10['latent']-d01['latent']+details['latent']).abs().max())<1e-10,'four-cell latent interaction algebra')
            bundle=kernel.generate_bundle(prepared,query,8,'synthetic','fixed',return_details=True)
            for variant in ('K00','K10','K01','K11'):
                aa,ll,dd=kernel.generate(prepared,query,variant+'P',8,'synthetic','fixed',return_details=True)
                ba,bl,bd=bundle[variant+'P']
                require(torch.equal(aa,ba) and float((dd['latent']-bd['latent']).abs().max())<1e-10,
                    'shared epsilon bundle equals separate registered formulas before codec')
            a,log,d=kernel.generate(prepared,query,'K11Pperm',64,'synthetic','fixed',return_details=True)
            require(float(np.max(np.abs(_numpy_b1(prepared,query,legacy,True)-d['b1'].cpu().numpy())))<1e-10,
                'PERM re-estimates full analytic conditional center')
            require(all(torch.equal(ix.sort().values,torch.arange(len(ix),device=ix.device)) for ix in prepared['permutations'].values()),
                'PERM whole12 vector multiset identity')
        else:
            _a,_l,d=kernel.generate(prepared,query,'K11G',64,'synthetic','fixed',return_details=True)
            require(_l['G_post_independent_uniform'] and not _l['post_distance_matching'],'G anonymous post remains independent uniform')
            try:kernel.generate(prepared,query,'K11P',8)
            except RuntimeError:pass
            else:raise AssertionError('G pool crossed into P capability')
    constant=torch.zeros((9,4,3,10),device='cuda',dtype=torch.float64)
    h,audit=kernel._fit_bandwidth(constant,torch.full((9,4),3,device='cuda',dtype=torch.long))
    require(h is None and audit['uniform_exact_alias'],'fully constant training conditions exact uniform alias')
    # A distinct CPU implementation cross-checks bandwidth pair sampling on
    # invented numbers only; no file/payload is opened.
    q=torch.arange(9*4*3*10,device='cuda',dtype=torch.float64).reshape(9,4,3,10)/100
    n=torch.full((9,4),3,device='cuda',dtype=torch.long);h,audit=kernel._fit_bandwidth(q,n)
    hc,ac=kernel._fit_bandwidth(q.cpu(),n.cpu())
    require(abs(h-hc)<1e-10 and audit['sampled_hierarchical_indices_sha256']==ac['sampled_hierarchical_indices_sha256'],
        'CPU/CUDA hierarchical bandwidth and random identities')
    return dict(passed=True,synthetic_only=True,device='cuda.float64',records=records,
        legacy_K00_gamma0_exact=True,analytic_mean_independent_enumeration=True,
        four_cell_latent_identities=True,G_anonymous_independent_post=True,
        shared_bundle_matches_individual=True,
        PERM_whole_vector_multisets=True,bandwidth_CPU_CUDA_match=True,
        real_data_reads=0,real_model_reads=0,H_reads=0,new_real_training=0)


if __name__=='__main__':print(json.dumps(run(),indent=2))
