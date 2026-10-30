"""Replay immutable PQ1 final models; never fit a new final mapping."""
from common import *
from mapping import train_frames,target,masses,predict
from feasible_connection import encode
from representation import from_atomic,aggregate


def verify_model(m,a,b,kind):
    w=masses(a); z=encode(a[ATOMIC]); q=torch.log1p(tensor(from_atomic(a[ATOMIC]).to_numpy()))
    mu=w@q; sd=((q-mu).square()*w[:,None]).sum(0).sqrt(); sd=torch.where(sd<1e-10,1.,sd)
    zm=w@z; zs=((z-zm).square()*w[:,None]).sum(0).sqrt(); zs=torch.where(zs<1e-10,1.,zs)
    errors={k:float((v-m[k]).abs().max()) for k,v in [('mean',mu),('scale',sd),('zscale',zs)]}
    require(max(errors.values())<1e-12,'Frozen mapper preprocessing changed')
    x=torch.cat([(q-m['mean'])/m['scale'],torch.ones((len(q),1),device=device(),dtype=torch.float64)],1)
    y=(target(a,b,kind)-z)/m['zscale']; penalty=torch.eye(11,device=device(),dtype=torch.float64); penalty[-1,-1]=0
    lhs=x.T@(x*w[:,None])+penalty; rhs=x.T@(y*w[:,None])
    grad=2*(lhs@m['coef']-rhs); residual=float((grad/2).abs().max()/rhs.abs().max().clamp_min(1))
    require(residual<1e-10 and float(grad.abs().max())<=1e-8,'Frozen mapper original target replay')
    return dict(preprocessing_errors=errors,gradient_max=float(grad.abs().max()),equation_residual=residual,new_final_fits=0)


def run_role(r):
    path=OUT/'views'/r['id']/'complete.json'
    if path.exists(): return read(path)
    logs=[]
    for kind in ['P','G']:
        a,b=train_frames(r,kind); p=OLD/'mappings'/r['id']/(kind+'.pt')
        checked(p,contract()['fixed'][rel(p)],'frozen-final-mapper'); m=artifact(p)
        log=verify_model(m,a,b,kind)
        source=package(r,'source-pre-flow','source-flow'); estimate,audit=predict(m,source[ATOMIC])
        frame=source[['visit_token','content_id','protocol','label_id']].copy(); frame[ATOMIC]=estimate.cpu().numpy()
        ap=OUT/'views'/r['id']/(kind+'-atomic.parquet'); save(frame,ap)
        v=aggregate(frame); require(len(v)==288,'Generated membership changed')
        vp=OUT/'views'/r['id']/(kind+'.parquet'); save(v,vp)
        write(vp.with_suffix('.json'),dict(sha256=sha(vp),kind=kind,decoder=audit,mapper_sha256=sha(p),atomic_sha256=sha(ap),**log))
        logs.append(dict(kind=kind,**log,decoder=audit))
    report=dict(passed=True,reused_models=2,new_final_fits=0,logs=logs)
    write(path,report); return report
