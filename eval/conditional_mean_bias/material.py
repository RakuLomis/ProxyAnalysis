"""Class-constant translations of unshifted old M8; exact original C rows."""
from common import *
import bias_head
import raw_views

def base(r):
    b=artifact(GBD/'materials'/r['id']/'bundle.pt')
    require(b['role_id']==r['id'] and float(b['t'])==float(r['ptp_t']),'Old material role/t')
    packs={k:raw_views.full_views(r,k) for k in ['P','G']}
    return b,packs

def raw_rows(r,b,pack,relation):
    d=b['datasets'][relation]; members=pd.DataFrame(d['members']); y=d['y']
    take=np.flatnonzero(np.isin(y.cpu().numpy(),r['missing']))
    index=dict(zip(pack['meta'].visit_token.astype(str),range(len(pack['meta']))))
    rows=torch.stack([pack['features'][index[str(members.iloc[i]['parent_token'])],int(members.iloc[i]['view'])] for i in take])
    normalized=(rows-b['mu'])/b['scale']
    old_no_shift=d['x'][take]-b['delta_raw'][relation]/b['scale']
    replay=relative(normalized,old_no_shift,'Unshifted raw M8 vs old one-time delta removal')
    return d,members,take,normalized,replay

def build(r,arm,head,b,packs):
    relation=arm[0]; d,members,take,x0,replay=raw_rows(r,b,packs[relation],relation)
    x=d['x'].clone(); parent=packs[relation]['meta']; yp=truths(parent)
    shifts={}; logs={}
    for label in r['missing']:
        ix=np.flatnonzero(yp==label)
        require(len(ix)==48 and parent.iloc[ix].groupby('protocol').size().eq(16).all(),'48 equal source parents per U class')
        delta,a=bias_head.class_shift(head,packs[relation]['q'][ix])
        shifts[int(label)]=delta; logs[str(label)]=a
    local_y=d['y'][take].cpu().numpy()
    new=x0.clone()
    checks=[]
    for label in r['missing']:
        ii=np.flatnonzero(local_y==label); old=x0[ii]; shifted=old+shifts[label]
        new[ii]=shifted
        checks.append(dict(label=int(label),mean_shift_error=relative(shifted.mean(0)-old.mean(0),shifts[label],'Class mean shift'),
            centered_error=relative(shifted-shifted.mean(0),old-old.mean(0),'Class centered rows unchanged')))
    x[take]=new
    is_C=~torch.isin(d['y'],torch.tensor(r['missing'],device=device()))
    require(torch.equal(x[is_C],d['x'][is_C]),'Real C rows remain exactly unchanged')
    for parent_id,positions in members.iloc[take].groupby('parent_token',sort=False).indices.items():
        require(len(positions)==8,'Eight complete views per generated parent')
        relative(new[positions]-new[positions][0],x0[positions]-x0[positions][0],'Within-parent view differences unchanged')
    require(abs(float(d['mass'].sum())-1)<1e-12 and
            float((F.one_hot(d['y'],6).to(torch.float64).T@d['mass']-1/6).abs().max())<1e-12,'Fixed classifier mass')
    return dict(x=x,y=d['y'],mass=d['mass'],members=d['members'],mu=b['mu'],scale=b['scale'],t=b['t'],
        shifts=shifts,shift_logs=logs,audit=dict(passed=True,arm=arm,rows=len(x),C_rows=int(is_C.sum()),
            U_rows=len(take),old_delta_removed_once_replay=replay,C_exact=True,checks=checks,
            no_clipping=True,no_posthoc_normalization=True,no_physical_projection=True))
