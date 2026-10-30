"""Synthetic independent native/fixed original-risk checks; no real inputs."""
from __future__ import annotations
import torch
import readouts

def run():
    require=readouts.require
    generator=torch.Generator(device='cuda').manual_seed(2026103001)
    reports=[]
    for n in (544,640,1312,2944):
        x=torch.randn((n,167),generator=generator,device='cuda',dtype=torch.float64)*.08
        y=torch.arange(n,device='cuda')%6
        counts=torch.bincount(y,minlength=6)
        mass=1/(6*counts[y].to(torch.float64))
        data=dict(x=x,y=y,mass=mass)
        state=dict(weight=torch.randn((6,167),generator=generator,device='cuda',dtype=torch.float64)*.01,
                   bias=torch.randn(6,generator=generator,device='cuda',dtype=torch.float64)*.01)
        _,_,a=readouts.audit_details(state,data,4.)
        _,_,b=readouts.audit_details(state,data,1.)
        delta=.0015*float(state['weight'].square().sum())
        require(abs(a['objective']-b['objective']-delta)<1e-12,'native/fixed exact regularization units')
        require(a['lambda_x']==.0025 and b['lambda_x']==.001,'native versus fixed t distinguished')
        reports.append(dict(rows=n,fixed_t=a,native_t=b))
    rejected=[]
    wrong=dict(data);wrong['mass']=mass/n
    try:readouts.validate(wrong)
    except RuntimeError:rejected.append('extra row divisor')
    try:readouts.audit_details(state,data,3.)
    except RuntimeError:rejected.append('unregistered t')
    require(len(rejected)==2,'negative risk controls rejected')
    return dict(passed=True,synthetic=True,new_real_training=False,checks=reports,rejected=rejected)
