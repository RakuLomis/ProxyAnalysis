"""P and content-anonymous G share weighted C-only conditional center/decoder."""
from common import *
from feasible_connection import encode,decode
from representation import aggregate,from_atomic

def masses(d):
    sizes=d.groupby('local_visit').local_visit.transform('size').to_numpy(float)
    counts=d[['content_token','local_visit']].drop_duplicates().groupby('content_token').size()
    require((counts==4).all(),'Four repeats in C fit')
    w=1/(d.content_token.nunique()*4*sizes)
    require(abs(w.sum()-1)<1e-12,'C content/visit/flow mass'); return tensor(w)

def fit(a,target,w):
    guard()
    z=encode(a); q=torch.log1p(tensor(from_atomic(a).to_numpy()))
    mean=w@q; sd=((q-mean).square()*w[:,None]).sum(0).sqrt(); sd=torch.where(sd<1e-10,1.,sd)
    zm=w@z; zs=((z-zm).square()*w[:,None]).sum(0).sqrt(); zs=torch.where(zs<1e-10,1.,zs)
    x=torch.cat([(q-mean)/sd,torch.ones((len(q),1),device=device(),dtype=torch.float64)],1)
    y=(target-z)/zs; penalty=torch.eye(11,device=device(),dtype=torch.float64); penalty[-1,-1]=0
    lhs=x.T@(x*w[:,None])+penalty; rhs=x.T@(y*w[:,None]); coef=torch.linalg.solve(lhs,rhs)
    residual=float((lhs@coef-rhs).abs().max()/rhs.abs().max().clamp_min(1))
    require(residual<1e-10,'Ridge original normal equation residual')
    # Independent AD gradient and direct expansion of weighted quadratic objective.
    v=coef.detach().clone().requires_grad_(); loss=((x@v-y).square()*w[:,None]).sum()+v[:-1].square().sum()
    gradient=torch.autograd.grad(loss,v)[0]; analytic=2*(lhs@coef-rhs)
    ge=float((gradient-analytic).abs().max()); maximum=float(gradient.abs().max())
    require(ge<1e-10 and maximum<=1e-8,'Ridge independent objective gradient')
    return dict(mean=mean,scale=sd,zscale=zs,coef=coef.detach()),dict(equation_residual=residual,gradient_max=maximum,gradient_replay_error=ge)

def predict(m,a):
    q=torch.log1p(tensor(from_atomic(a).to_numpy())); z=encode(a)
    x=torch.cat([(q-m['mean'])/m['scale'],torch.ones((len(a),1),device=device(),dtype=torch.float64)],1)
    return decode(z+(x@m['coef'])*m['zscale'])

def train_frames(r,kind):
    if kind=='P':
        p=package(r,'C-paired','paired'); a=p[['content_token','local_visit']].copy()
        a[ATOMIC]=p[['pre_'+f for f in ATOMIC]].to_numpy()
        b=p[['content_token','local_visit']].copy(); b[ATOMIC]=p[['post_'+f for f in ATOMIC]].to_numpy()
    else:
        a=package(r,'C-group-pre','group'); b=package(r,'C-group-post','group')
    return a,b

def target(a,b,kind):
    z=encode(b[ATOMIC])
    if kind=='P':return z
    w=masses(b); center={}
    for c in sorted(b.content_token.unique()):
        ix=np.flatnonzero(b.content_token==c); ww=w[ix]/w[ix].sum(); center[c]=ww@z[ix]
    return torch.stack([center[c] for c in a.content_token])
