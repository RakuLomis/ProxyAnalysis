"""Static scientific figures from TD1 output tables only; no model/data readers."""
from common import *

def plot_results():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    outputs=[]
    p=OUT/'A/summary.parquet'
    if p.exists():
        d=pd.read_parquet(p); a=d[(d.summary_level=='C-U')&(d.subset=='U')].sort_values('method')
        fig,ax=plt.subplots(figsize=(11,4.6)); ix=np.arange(len(a))
        ax.bar(ix,a.B,label='Mean-logit displacement B',color='#4877b8')
        ax.bar(ix,a.J,bottom=a.B,label='Jensen cost J',color='#df9155')
        ax.set_xticks(ix,a.method,rotation=35,ha='right');ax.set_ylabel('Signed CE difference (source U)')
        ax.axhline(0,color='black',lw=.7);ax.legend();fig.tight_layout()
        path=writable(DOC/'figures/A-CE-decomposition-U.png');fig.savefig(path,dpi=180)
        fig.savefig(path.with_suffix('.svg'));plt.close(fig);outputs.append(path)
    p=OUT/'C/scores/primary.json'
    if p.exists():
        d=pd.DataFrame(read(p)['comparisons']); fig,ax=plt.subplots(figsize=(8,4.5))
        y=np.arange(len(d)); ax.errorbar(d.point*100,y,xerr=np.vstack([(d.point-d.lower)*100,(d.upper-d.point)*100]),
                                     fmt='o',color='#386da0',capsize=3)
        ax.set_yticks(y,d.comparison);ax.axvline(0,color='black',lw=.8)
        ax.set_xlabel('F1_U difference (percentage points), family-adjusted intervals')
        fig.tight_layout();path=writable(DOC/'figures/C-primary-comparisons.png');fig.savefig(path,dpi=180)
        fig.savefig(path.with_suffix('.svg'));plt.close(fig);outputs.append(path)
    return outputs
