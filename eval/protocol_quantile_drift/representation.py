"""Single-side quantiles: inverse empirical CDF, no interpolation or side joining."""
from common import *
LEVELS=np.array([.10,.25,.50,.75,.90,1.])

def quantile(v,m):
    require(len(v)>0 and np.isfinite(v).all() and np.isfinite(m).all() and (m>=0).all() and m.sum()>0,'Invalid quantile')
    order=np.argsort(v,kind='stable'); v=np.asarray(v)[order]; m=np.asarray(m)[order]
    # Merge ties before cumulative addition, including zero-mass ties.
    unique,ix=np.unique(v,return_index=True); mass=np.add.reduceat(m,ix).astype(np.float64)
    keep=mass>0; unique,mass=unique[keep],mass[keep]
    cdf=np.cumsum(mass); cdf/=cdf[-1]; cdf[-1]=1.
    return unique[np.searchsorted(cdf,LEVELS,side='left')]

def summarize(a):
    require(list(a)==FEATURES and len(a)>0,'Numeric-only ten-feature schema')
    v=a.to_numpy(dtype=np.float64)
    require(np.isfinite(v).all() and (v>=0).all() and (v==np.floor(v)).all(),'Invalid observed integer')
    u=a.U_up.to_numpy(float)+a.U_down.to_numpy(float)
    require((u>0).all(),'Empty unique-byte connection')
    h=[]
    for j in range(10):
        edges=[1,256,1024,4096,16384,65536,262144,1048576] if j<4 else [1,2,3,4,8,16,32,64,128]
        h.extend(np.bincount(np.searchsorted(edges,v[:,j],side='right'),minlength=len(edges)+1)/len(v))
    lv=np.log1p(v); e=np.concatenate([quantile(lv[:,j],np.ones(len(v))) for j in range(10)])
    b=np.concatenate([quantile(lv[:,j],u) for j in range(10)])
    totals=np.r_[np.log1p(v.sum(0)),np.log1p(len(v))]
    h=np.asarray(h)
    return {'H96':h,'H107':np.r_[h,totals],'Q71-E':np.r_[e,totals],
            'Q71-B':np.r_[b,totals],'Q131':np.r_[e,b,totals]}

def from_atomic(a):
    require(list(a)==ATOMIC,'Atomic schema')
    b=a[[f for f in FEATURES[:8]]].copy()
    b['FR_packet_runs']=a.R_packet_up+a.R_packet_down
    b['R_unique_zero_runs']=a.R_unique_up+a.R_unique_down
    return b[FEATURES]

def aggregate(d):
    rows=[]
    for key,g in d.groupby('visit_token',sort=True):
        info=g.iloc[0]; row={k:info[k] for k in ['visit_token','content_id','protocol','label_id'] if k in g}
        vals=summarize(from_atomic(g[ATOMIC]))
        for rep,cols in COLS.items(): row.update({rep+'_'+k:v for k,v in zip(cols,vals[rep])})
        row.update(dict(zip(HIST,vals['H96']))); rows.append(row)
    return pd.DataFrame(rows)

def columns(rep): return [rep+'_'+c for c in COLS[rep]]
