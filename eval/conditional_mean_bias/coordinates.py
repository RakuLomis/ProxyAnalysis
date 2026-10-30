"""Same PTP post-standardization/CORAL, only on the caller's legal scope."""
from common import *
from capabilities import post_visits

def root(a,power):
    ev,v=torch.linalg.eigh((a+a.T)/2)
    require((ev>0).all(),'CMB1 CORAL SPD')
    return (v*ev.pow(power))@v.T

def fit(source,cp):
    raw,cr=tensor(source[REPCOLS]),tensor(cp[REPCOLS])
    train=torch.cat([raw,cr]); mu=train.mean(0); sd=train.std(0,unbiased=False)
    scale=torch.where(sd<=1e-12,1.,sd); x,cx=(raw-mu)/scale,(cr-mu)/scale
    eye=torch.eye(167,device=device(),dtype=torch.float64)
    bm=cx.mean(0); bc=(cx-bm).T@(cx-bm)/(len(cx)-1); right=root(bc+eye,.5)
    sy,cy=truths(source),truths(cp); labels=sorted(set(cy.tolist()))
    require(len(labels) in {3,4},'CMB1 outer/held-business C class support')
    maps={}
    for proto in sorted(source.protocol.unique()):
        ix=np.flatnonzero(source.protocol.eq(proto).to_numpy()); active=np.isin(sy[ix],labels)
        a=x[ix][active]; am=a.mean(0); ac=(a-am).T@(a-am)/(len(a)-1)
        maps[str(proto)]=dict(source_mean=am,target_mean=bm,matrix=root(ac+eye,-.5)@right)
    return dict(mu=mu,scale=scale,coral=maps)

def coral(s,frame):
    x=(tensor(frame[REPCOLS])-s['mu'])/s['scale']; result=torch.empty_like(x)
    for proto in sorted(frame.protocol.unique()):
        ix=np.flatnonzero(frame.protocol.eq(proto).to_numpy()); m=s['coral'][str(proto)]
        result[ix]=(x[ix]-m['source_mean'])@m['matrix']+m['target_mean']
    return result

def load(r,scope):
    directory=OUT/'coordinates'/scope['id']
    if (directory/'complete.json').exists():
        sealed(directory/'complete.json'); s=artifact(directory/'state.pt')
        s['source']=pd.DataFrame(s['source']); s['cp']=pd.DataFrame(s['cp']); return s
    allowed=sorted(set(r['train_contents'])-set(scope['held_contents']))
    source=post_visits(r,'source-post',allowed,purpose='coordinate-train')
    cp=post_visits(r,'C-post',scope['train_contents'],purpose='coordinate-train')
    require(len(cp)==4*len(scope['train_contents']) and len(source)==12*len(allowed),'Coordinate role/parent count')
    s=fit(source,cp)
    if scope['kind']=='final':
        b=artifact(GBD/'materials'/r['id']/'bundle.pt')
        require(torch.equal(s['mu'],b['mu']) and torch.equal(s['scale'],b['scale']),
                'Final CMB1 output coordinates exactly inherit original post scale')
    payload=dict(**s,source=source.to_dict('list'),cp=cp.to_dict('list'))
    p=directory/'state.pt'; put(p,payload,role_id=r['id'],scope_id=scope['id'])
    audit=directory/'audit.json'; write(audit,dict(passed=True,role_id=r['id'],scope_id=scope['id'],
        train_contents=scope['train_contents'],excluded=scope['held_contents'],source_rows=len(source),C_rows=len(cp),
        source_businesses=sorted(set(truths(source).tolist())),C_businesses=sorted(set(truths(cp).tolist())),
        full_C_delta_used=False,held_training_reads=0))
    seal(directory/'complete.json',[p,p.with_suffix('.json'),audit],role_id=r['id'],scope_id=scope['id'])
    s.update(source=source,cp=cp); return s
