"""MPB1 independent synthetic numerical acceptance, never a model fit."""
from __future__ import annotations

import time
import numpy as np
import torch
import torch.nn.functional as F

try:
    from . import materials
except ImportError:
    import materials


def require(value,message):
    if not bool(value):raise AssertionError('MPB1 synthetic '+message)


def close(value,expected,message):
    if isinstance(value,torch.Tensor):value=value.detach().cpu().numpy()
    if isinstance(expected,torch.Tensor):expected=expected.detach().cpu().numpy()
    value,expected=np.asarray(value,float),np.asarray(expected,float)
    error=float(np.max(np.abs(value-expected)))
    require(error<=1e-10*max(1.,float(np.max(np.abs(expected)))),message+': '+str(error))
    return error


def fixture(missing=(2,4),device='cuda'):
    rng=np.random.default_rng(2026103004+sum(missing))
    def tensor(value,dtype=torch.float64):return torch.as_tensor(value,device=device,dtype=dtype)
    covered=[label for label in range(6) if label not in missing]
    task=dict(id='source/MPB1-synthetic-'+''.join(map(str,missing)),kind='source',sources=['source-A','source-B'],
              missing=list(missing),U_contents=['U%d-c%d'%(label,c) for label in missing for c in range(3)],
              C_contents=['C%d-c%d'%(label,c) for label in covered for c in range(3)],
              validation_contents=['held%d'%i for i in range(6)])
    task['train_contents']=task['C_contents']+task['U_contents']
    sy=np.repeat(np.arange(6),24);order=rng.permutation(144);sy=sy[order]
    main=rng.normal(size=(144,167))+sy[:,None]*.3
    aux=main*.8+rng.normal(size=(144,167))*.1+.2
    cy=np.repeat(covered,12);cx=rng.normal(size=(48,167))+cy[:,None]*.25
    wm=np.where(np.isin(sy,missing),1/288,1/576)
    strong=dict(x=tensor(np.r_[main,aux,cx]),y=tensor(np.r_[sy,sy,cy],torch.long),
                mass=tensor(np.r_[wm,wm,np.full(48,1/144)]))
    take=np.isin(sy,missing);ru=aux[take]+.037;uy=sy[take]
    rr=dict(x=tensor(np.r_[cx,ru]),y=tensor(np.r_[cy,uy],torch.long),
            mass=tensor(np.r_[np.full(48,1/72),np.full(48,1/144)]))
    datasets={'RR':rr,'S':strong}
    for name,sigma in [('SRC-RP0',.6),('SRC-RG0',1.1)]:
        gx=np.repeat(ru,8,axis=0)+rng.normal(size=(384,167))*sigma
        gy=np.repeat(uy,8)
        for label in missing:
            q=gy==label;gx[q]+=ru[uy==label].mean(0)-gx[q].mean(0)
        order=rng.permutation(384);gx=gx[order];gy=gy[order]
        datasets[name]=dict(x=tensor(np.r_[cx,gx]),y=tensor(np.r_[cy,gy],torch.long),
                            mass=tensor(np.r_[np.full(48,1/72),np.full(384,1/1152)]))
    return task,datasets


def numpy_risk(data,weight,bias):
    x=data['x'].detach().cpu().numpy();y=data['y'].detach().cpu().numpy();mass=data['mass'].detach().cpu().numpy()
    z=x@weight+bias;z-=z.max(1,keepdims=True);logp=z-np.log(np.exp(z).sum(1,keepdims=True));p=np.exp(logp)
    error=(p-np.eye(6)[y])*mass[:,None]
    objective=float(-mass@logp[np.arange(len(y)),y]+.0025*np.sum(weight**2))
    return objective,x.T@error+.005*weight,error.sum(0)


def _run(cuda=True):
    started=time.perf_counter()
    require(not cuda or torch.cuda.is_available(),'CUDA available')
    if not cuda:
        task,data=fixture(device='cpu')
        try:materials.build(task,data)
        except RuntimeError:pass
        else:raise AssertionError('production build must reject CPU tensors')
        return dict(passed=True,synthetic_only=True,device='cpu',production_requires_CUDA=True,
                    deterministic_algorithms=True,no_data_reads=True,no_training=True,seconds=time.perf_counter()-started)
    errors=[];audits=[];last=None
    for missing in ((2,4),(0,3),(1,5)):
        task,data=fixture(missing)
        before={name:{key:ds[key].clone() for key in ('x','y','mass')} for name,ds in data.items()}
        result=materials.build(task,data);last=(task,data,result)
        require(tuple(result['datasets'])==materials.ARMS,'fixed seven-arm order')
        require(result['datasets']['T-RR'] is data['RR'] and result['datasets']['S'] is data['S'],'exact old risk aliases')
        cfull=np.flatnonzero(~np.isin(data['S']['y'].cpu().numpy(),missing))
        for prefix,nC in [('T',48),('F',240)]:
            cx=data['RR']['x'][:48].cpu().numpy() if prefix=='T' else data['S']['x'][cfull].cpu().numpy()
            cy=data['RR']['y'][:48].cpu().numpy() if prefix=='T' else data['S']['y'][cfull].cpu().numpy()
            cm=data['RR']['mass'][:48].cpu().numpy() if prefix=='T' else data['S']['mass'][cfull].cpu().numpy()
            for kind,source in [('RR',None),('P','SRC-RP0'),('G','SRC-RG0')]:
                ru=data['RR']['x'][48:].cpu().numpy();ry=data['RR']['y'][48:].cpu().numpy();rm=data['RR']['mass'][48:].cpu().numpy()
                ux=ru if source is None else np.r_[ru,data[source]['x'][48:].cpu().numpy()]
                uy=ry if source is None else np.r_[ry,data[source]['y'][48:].cpu().numpy()]
                um=rm if source is None else np.r_[rm*.5,data[source]['mass'][48:].cpu().numpy()*.5]
                value=result['datasets'][prefix+'-'+kind]
                errors.append(close(value['x'],np.r_[cx,ux],prefix+'-'+kind+' NumPy feature slots'))
                errors.append(close(value['y'],np.r_[cy,uy],prefix+'-'+kind+' NumPy labels'))
                errors.append(close(value['mass'],np.r_[cm,um],prefix+'-'+kind+' NumPy quality'))
                require(abs(float(value['mass'][:nC].sum())-2/3)<=1e-12,'unchanged total C quality two-thirds')
        for name,ds in data.items():
            for key in ('x','y','mass'):require(torch.equal(ds[key],before[name][key]),'original data never mutated')
        for row in result['audit']['C_class_means']:
            target=np.asarray(row['thin_mean']);parts={v['source']:np.asarray(v['mean']) for v in row['components']}
            expected=.25*parts['source-raw']+.25*parts['source-CORAL']+.5*parts['target-C']
            errors.append(close(row['full_mean'],expected,'C .25/.25/.5 means'))
            errors.append(close(row['full_minus_thin'],expected-target,'C location shift'))
        audits.append(dict(mask=list(missing),Crows240=True,Ubytes_unchanged=True,
                           maximum_C_mean_error=max(r['mixture_identity_error'] for r in result['audit']['C_class_means']),
                           maximum_U_mean_error=max(r['mixture_RR_mean_error'] for r in result['audit']['U_class_means'])))
    # Direct analytic NumPy vs autodiff replay of the 672-row six-class risk.
    task,data,result=last;d=result['datasets']['F-P'];rng=np.random.default_rng(2026103009)
    wn=rng.normal(size=(167,6))*.03;bn=rng.normal(size=6)*.01
    weight=torch.tensor(wn,device='cuda',dtype=torch.float64,requires_grad=True)
    bias=torch.tensor(bn,device='cuda',dtype=torch.float64,requires_grad=True)
    objective=(d['mass']*F.cross_entropy(d['x']@weight+bias,d['y'],reduction='none')).sum()+.0025*weight.square().sum()
    gw,gb=torch.autograd.grad(objective,(weight,bias));nj,nw,nb=numpy_risk(d,wn,bn)
    errors.extend([close(objective,nj,'672-row original weighted objective'),close(gw,nw,'672-row weight gradient'),
                   close(gb,nb,'672-row unpenalized bias gradient')])
    def risk(ds):return float((ds['mass']*F.cross_entropy(ds['x']@weight.detach()+bias.detach(),ds['y'],reduction='none')).sum()+.0025*weight.detach().square().sum())
    errors.append(close(risk(result['datasets']['T-P']),.5*risk(data['RR'])+.5*risk(data['SRC-RP0']),
                        'thin ordinary half RR half P complete risk'))
    errors.append(close(risk(result['datasets']['T-G']),.5*risk(data['RR'])+.5*risk(data['SRC-RG0']),
                        'thin ordinary half RR half G complete risk'))
    rejected=[]
    invalid=dict(data);invalid['S']=dict(data['S'],mass=data['S']['mass'].clone());invalid['S']['mass'][288:]*=2
    cases=[('append-C-quality-without-rescaling',invalid)]
    invalid=dict(data);invalid['SRC-RP0']=dict(data['SRC-RP0'],x=data['SRC-RP0']['x'].clone());invalid['SRC-RP0']['x'][0,0]+=.1
    cases.append(('changed-C-features',invalid))
    invalid=dict(data);invalid['SRC-RG0']=dict(data['SRC-RG0'],x=data['SRC-RG0']['x'].clone());invalid['SRC-RG0']['x'][48:]+=.2
    cases.append(('unregistered-U-class-location',invalid))
    for name,ds in cases:
        try:materials.build(task,ds)
        except RuntimeError:rejected.append(name)
    require(len(rejected)==len(cases),'invalid quality/coordinates rejected')
    torch.cuda.synchronize()
    return dict(passed=True,synthetic_only=True,device='cuda',beta=.5,deterministic_algorithms=True,
                max_error=max(errors),masks=audits,rows=result['audit']['rows'],rejected_cases=rejected,
                gradient_672_replayed=True,RR_and_S_exact_aliases=True,
                no_data_reads=True,no_training=True,seconds=time.perf_counter()-started)


def run(cuda=True):
    prior=torch.are_deterministic_algorithms_enabled();warn=torch.is_deterministic_algorithms_warn_only_enabled()
    torch.use_deterministic_algorithms(True,warn_only=False)
    try:return _run(cuda)
    finally:torch.use_deterministic_algorithms(prior,warn_only=warn)


if __name__=='__main__':
    import json
    print(json.dumps(dict(cpu=run(False),cuda=run(True)),ensure_ascii=False))
