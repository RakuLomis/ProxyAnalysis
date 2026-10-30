"""Same three-slot objective and source-content-only finite selection."""
from common import *
from representation import columns
from numeric import fit

def weights(source,cp,missing):
    ys,yc=truths(source),truths(cp); wm=np.zeros(len(source)); wc=np.zeros(len(cp))
    for y in range(6):
        share=1 if y in missing else .5
        for proto in source.protocol.unique():
            ix=np.flatnonzero((ys==y)&source.protocol.eq(proto).to_numpy()); require(len(ix)>0,'Missing source class')
            wm[ix]=share/(6*source.protocol.nunique()*len(ix)*2)
        if y not in missing:
            ix=np.flatnonzero(yc==y); require(len(ix)>0,'Missing C class'); wc[ix]=.5/(6*len(ix))
    mass=tensor(np.r_[wm,wm,wc]); y=tensor(np.r_[ys,ys,yc],torch.long)
    require(abs(float(mass.sum())-1)<1e-12 and float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,'Mass replay')
    return mass,y

def root(matrix,power):
    ev,v=torch.linalg.eigh((matrix+matrix.T)/2); require((ev>0).all(),'CORAL covariance SPD')
    return (v*ev.pow(power))@v.T

def baseline(r,rep,inner=None):
    source=package(r,'source-post','train'); cp=package(r,'C-post','train'); cols=columns(rep)
    if inner is not None:
        val=r['inner_validation_contents'][inner]
        source=source[~source.content_id.isin(val)].reset_index(drop=True); cp=cp[~cp.content_id.isin(val)].reset_index(drop=True)
        require(len(source)==216 and len(cp)==48,'Inner membership')
    raw=tensor(source[cols]); cr=tensor(cp[cols]); train=torch.cat([raw,cr]); mu=train.mean(0)
    sd=train.std(0,unbiased=False); scale=torch.where(sd<=1e-12,1.,sd)
    x=(raw-mu)/scale; cx=(cr-mu)/scale; aux=x.clone(); eye=torch.eye(len(mu),device=device(),dtype=torch.float64)
    bm=cx.mean(0); bc=(cx-bm).T@(cx-bm)/(len(cx)-1); right=root(bc+eye,.5)
    for proto in sorted(source.protocol.unique()):
        ix=np.flatnonzero(source.protocol==proto); match=~np.isin(truths(source.iloc[ix]),r['missing'])
        a=x[ix][match]; am=a.mean(0); ac=(a-am).T@(a-am)/(len(a)-1)
        matrix=root(ac+eye,-.5)@right; aux[ix]=(x[ix]-am)@matrix+bm
    mass,y=weights(source,cp,r['missing'])
    return dict(x=torch.cat([x,aux,cx]),y=y,mass=mass,mu=mu,scale=scale,main=x,aux=aux,C=cx,source=source,cp=cp)

def model_fit(path,s,t,context):
    if path.exists(): return artifact(path),read(path.with_suffix('.json'))['optimizer']
    try:
        m,log=fit(s['x'],s['y'],s['mass'],t,context)
        m.update(mu=s['mu'],scale=s['scale']); put(path,m,optimizer=log,**context,t=t); return m,log
    except BaseException as e:
        write(OUT/'fit-failures'/context['role_id']/(context['arm']+'.json'),dict(error=str(e),t=t,**context)); raise

def selection(r):
    p=OUT/'selection'/r['id']/'choices.json'
    if p.exists(): return read(p)['choices']
    choices={}
    for rep in REPS:
        scores={t:[] for t in TS}
        for inner in range(2):
            s=baseline(r,rep,inner); q=package(r,f'inner-query-{inner}','select')
            require(len(q)==72,'Equal source selection support')
            raw=tensor(q[columns(rep)]); y=tensor(truths(q),torch.long)
            for t in TS:
                path=OUT/'models/selection'/r['id']/f'{rep}-i{inner}-t{t:g}.pt'
                m,log=model_fit(path,s,t,dict(role_id=r['id'],arm=f'{rep}-i{inner}'))
                with torch.no_grad():
                    z=((raw-m['mu'])/m['scale'])@m['weight'].T+m['bias']; ce=float(F.cross_entropy(z,y))
                scores[t].append(ce)
        means={t:float(np.mean(v)) for t,v in scores.items()}; best=min(means.values())
        chosen=min(t for t in TS if means[t]<=best+1e-12); choices[rep]=dict(t=chosen,candidates=means)
    write(p,dict(choices=choices,target_U_reads=0,H_reads=0)); return choices

def slots(r):
    result={}
    pre=package(r,'source-pre','train')
    for rep in REPS:
        b=baseline(r,rep); result[rep+'-S']=b; n=len(b['source'])
        pm,py=weights(pre,b['cp'],r['missing'])
        require(len(pre)==288,'Source pre coverage')
        for kind in ['RawPre','P','G']:
            if kind=='RawPre': d=pre
            else:
                p=OUT/'views'/r['id']/(kind+'.parquet'); checked(p,read(p.with_suffix('.json'))['sha256'],'generated-view')
                d=pd.read_parquet(p).set_index('visit_token').loc[pre.visit_token].reset_index()
                require(d[['protocol','label_id','content_id']].equals(pre[['protocol','label_id','content_id']]),'Pre label/view association')
            px=(tensor(d[columns(rep)])-b['mu'])/b['scale']
            ss=dict(x=torch.cat([b['main'],b['aux'],px,b['C']]),
                y=torch.cat([b['y'][:n],b['y'][n:2*n],py[n:2*n],b['y'][2*n:]]),
                mass=torch.cat([b['mass'][:n],.9*b['mass'][n:2*n],.1*pm[n:2*n],b['mass'][2*n:]]),
                mu=b['mu'],scale=b['scale'])
            require(abs(float(ss['mass'].sum())-1)<1e-12,'Small total mass')
            result[rep+'-'+kind+'-small']=ss
    return result

def train_role(r):
    choices=selection(r); bag=slots(r); logs=[]
    for arm,s in bag.items():
        rep=next(k for k in REPS if arm.startswith(k+'-'))
        t=choices[rep]['t']; p=OUT/'models/outer'/r['id']/(arm+'.pt')
        m,log=model_fit(p,s,t,dict(role_id=r['id'],arm=arm)); logs.append(log)
    write(OUT/'models/outer'/r['id']/'complete.json',dict(passed=True,models=8,inner_models=16,H_reads=0))
    return logs
