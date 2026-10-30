"""Exactly the PQ2 post-only three slots, with scope-local frozen coordinates."""
from common import *

def weights(source,cp,missing):
    ys,yc=truths(source),truths(cp)
    wm,wc=np.zeros(len(source)),np.zeros(len(cp))
    for y in range(6):
        share=1 if y in missing else .5
        for proto in source.protocol.unique():
            ix=np.flatnonzero((ys==y)&source.protocol.eq(proto).to_numpy())
            require(len(ix)>0,'Missing source class')
            wm[ix]=share/(6*source.protocol.nunique()*len(ix)*2)
        if y not in missing:
            ix=np.flatnonzero(yc==y); require(len(ix)>0,'Missing C class')
            wc[ix]=.5/(6*len(ix))
    mass=tensor(np.r_[wm,wm,wc]); y=tensor(np.r_[ys,ys,yc],torch.long)
    require(abs(float(mass.sum())-1)<1e-12 and
            float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,'Mass replay')
    require(bool((mass>0).all()),'Nonpositive training mass')
    return mass,y

def root(matrix,power):
    ev,v=torch.linalg.eigh((matrix+matrix.T)/2)
    require(bool((ev>0).all()),'CORAL covariance SPD')
    return (v*ev.pow(power))@v.T

_CACHE={}
def load(r,scope='outer'):
    key=(r['id'],scope)
    if key in _CACHE: return _CACHE[key]
    source=source_package(r,'source-post',scope,'baseline')
    cp=source_package(r,'C-post',scope,'baseline')
    raw,cr=tensor(source[REPCOLS]),tensor(cp[REPCOLS])
    train=torch.cat([raw,cr]); mu=train.mean(0); sd=train.std(0,unbiased=False)
    scale=torch.where(sd<=1e-12,1.,sd)
    x,cx=(raw-mu)/scale,(cr-mu)/scale
    aux=x.clone(); eye=torch.eye(167,device=device(),dtype=torch.float64)
    bm=cx.mean(0); bc=(cx-bm).T@(cx-bm)/(len(cx)-1); right=root(bc+eye,.5)
    for proto in sorted(source.protocol.unique()):
        ix=np.flatnonzero(source.protocol==proto)
        match=~np.isin(truths(source.iloc[ix]),r['missing'])
        a=x[ix][match]; am=a.mean(0); ac=(a-am).T@(a-am)/(len(a)-1)
        matrix=root(ac+eye,-.5)@right
        aux[ix]=(x[ix]-am)@matrix+bm
    mass,y=weights(source,cp,r['missing'])
    result=dict(x=torch.cat([x,aux,cx]),y=y,mass=mass,mu=mu,scale=scale,
                source=source,cp=cp,main=x,aux=aux,C=cx)
    result['fingerprint']=fingerprint(result)
    p=OUT/'materials'/r['id']/scope/'manifest.json'
    info=dict(role_id=r['id'],scope=scope,training_rows=len(result['x']),
              actual_training_visits=len(source)+len(cp),class_mass=(F.one_hot(y,6).to(mass.dtype).T@mass).cpu().tolist(),
              fingerprint=result['fingerprint'],source_contents=contents(r,scope),
              C_contents=contents(r,scope,'C'),H_numeric_reads=0,U_numeric_reads=0)
    if p.exists(): require(read(p)==info,'Material manifest changed')
    else: write(p,info)
    _CACHE[key]=result
    return result

def fingerprint(s):
    h=hashlib.sha256()
    for key in ['x','y','mass','mu','scale']:
        a=s[key].detach().cpu().contiguous().numpy()
        h.update(key.encode()); h.update(str((a.shape,str(a.dtype))).encode()); h.update(a.tobytes())
    return h.hexdigest()

def predict(model,raw):
    require(torch.is_tensor(raw) and raw.is_cuda and raw.dtype==torch.float64,'Post tensor interface')
    require(raw.ndim==2 and raw.shape[1]==167,'Post schema')
    return ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']

def clear():
    _CACHE.clear(); _PACKAGES=__import__('common')._PACKAGES; _PACKAGES.clear()
