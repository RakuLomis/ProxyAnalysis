"""H107 plus equal ALL/POS quantiles. Each side owns its zero mask."""
from common import *
LEVELS=np.array([.10,.25,.50,.75,.90,1.])


def quantile(v,m):
    require(len(v)>0 and np.isfinite(v).all() and np.isfinite(m).all() and (m>=0).all() and m.sum()>0,'Invalid quantile')
    order=np.argsort(v,kind='stable'); v=np.asarray(v)[order]; m=np.asarray(m)[order]
    unique,ix=np.unique(v,return_index=True); mass=np.add.reduceat(m,ix).astype(np.float64)
    keep=mass>0; unique,mass=unique[keep],mass[keep]
    cdf=np.cumsum(mass); cdf/=cdf[-1]; cdf[-1]=1.
    return unique[np.searchsorted(cdf,LEVELS,side='left')]


def summarize(a):
    require(list(a)==FEATURES and len(a)>0,'Ten-feature schema')
    v=a.to_numpy(dtype=np.float64)
    require(np.isfinite(v).all() and (v>=0).all() and (v==np.floor(v)).all(),'Invalid native integer')
    u=a.U_up.to_numpy(float)+a.U_down.to_numpy(float); require((u>0).all(),'Empty connection')
    h=[]; p0=[]; support=[]; e=[]; ep=[]; b=[]
    lv=np.log1p(v)
    for j in range(10):
        edges=[1,256,1024,4096,16384,65536,262144,1048576] if j<4 else [1,2,3,4,8,16,32,64,128]
        hh=np.bincount(np.searchsorted(edges,v[:,j],side='right'),minlength=len(edges)+1)/len(v)
        nz=v[:,j]>0; n=int(nz.sum()); zero=float((~nz).mean())
        require(abs(hh[0]-zero)<=1e-14,'Histogram zero bin changed')
        h.extend(hh); p0.append(zero); support.append(n)
        e.extend(quantile(lv[:,j],np.ones(len(v))))
        ep.extend(quantile(lv[nz,j],np.ones(n)) if n else np.zeros(6))
        b.extend(quantile(lv[:,j],u))
    h=np.asarray(h); e=np.asarray(e); ep=np.asarray(ep); b=np.asarray(b)
    totals=np.r_[np.log1p(v.sum(0)),np.log1p(len(v))]; h107=np.r_[h,totals]
    return {'H96':h,'H107':h107,'Q71-E':np.r_[e,totals],'Q131':np.r_[e,b,totals],
            'Z167-ALL':np.r_[h107,e],'Z167-POS':np.r_[h107,ep],
            'p0':np.asarray(p0),'F_pos':np.asarray(support),'F':len(v)}


def from_atomic(a):
    require(list(a)==ATOMIC,'Atomic schema')
    b=a[FEATURES[:8]].copy()
    b['FR_packet_runs']=a.R_packet_up+a.R_packet_down
    b['R_unique_zero_runs']=a.R_unique_up+a.R_unique_down
    return b[FEATURES]


def columns(rep): return [rep+'_'+c for c in COLS[rep]]


def aggregate(d):
    rows=[]
    for key,g in d.groupby('visit_token',sort=True):
        info=g.iloc[0]; row={k:info[k] for k in ['visit_token','content_id','protocol','label_id'] if k in g}
        vals=summarize(from_atomic(g[ATOMIC])); row.update(dict(zip(HIST,vals['H96'])))
        for rep in REPS: row.update(dict(zip(columns(rep),vals[rep])))
        rows.append(row)
    return pd.DataFrame(rows)
