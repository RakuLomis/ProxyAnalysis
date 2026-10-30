"""Replay original train design/gradients without any optimizer or model update."""
from pathlib import Path
import sys
import json
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'eval/protocol_quantile_drift'))
import common as C
from learning import baseline,slots
from numeric import audit

def main():
    C.configure();start=time.perf_counter();rows=[];scales=[]
    for i,r in enumerate(C.contract()['roles']):
        for rep in C.REPS:
            for inner in range(2):
                s=baseline(r,rep,inner)
                for t in C.TS:
                    p=C.OUT/'models/selection'/r['id']/f'{rep}-i{inner}-t{t:g}.pt'
                    check(p,s,t,'selection',rows)
        bag=slots(r)
        for arm,s in bag.items():
            p=C.OUT/'models/outer'/r['id']/(arm+'.pt');meta=C.read(p.with_suffix('.json'))
            check(p,s,meta['t'],'outer',rows)
        import torch
        a=C.artifact(C.OUT/'mappings'/r['id']/'P.pt');b=C.artifact(C.OUT/'mappings'/r['id']/'G.pt')
        scales.append(dict(role_id=r['id'],**{key:float((a[key]-b[key]).abs().max()) for key in ['mean','scale','zscale']}))
        if (i+1)%10==0:print('replayed roles',i+1,'models',len(rows),flush=True)
    df=C.pd.DataFrame(rows);out=C.OUT/'posthoc-analysis-20261019'
    df.to_parquet(out/'original-objective-replay.parquet',index=False)
    C.pd.DataFrame(scales).to_parquet(out/'P-G-preprocessing-replay.parquet',index=False)
    summary=dict(passed=True,models=len(df),optimizer_steps=0,model_writes=0,H_reads=0,
       objective_log_error_max=float(df.objective_log_error.max()),gradient_log_error_max=float(df.gradient_log_error.max()),
       max_gradient=float(df.max_gradient.max()),gradient_replay_error_max=float(df.gradient_replay_error.max()),
       seconds=time.perf_counter()-start,P_G_preprocessing_max={k:max(x[k] for x in scales) for k in ['mean','scale','zscale']})
    (out/'original-objective-replay.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))

def check(path,s,t,branch,rows):
    import torch
    m=C.artifact(path);old=C.read(path.with_suffix('.json'))['optimizer']
    C.require(torch.equal(m['mu'],s['mu']) and torch.equal(m['scale'],s['scale']),'Saved preprocessing replay')
    theta=torch.cat([m['weight'],m['bias'][:,None]],1)
    _,_,a=audit(theta,s['x'],s['y'],s['mass'],t)
    oe=abs(a['objective']-old['objective']);ge=abs(a['max_gradient']-old['max_gradient'])
    C.require(a['max_gradient']<=1e-5 and oe<1e-10 and ge<1e-10,'Saved objective/gradient replay')
    rows.append(dict(path=str(path.relative_to(ROOT)),branch=branch,t=t,**a,objective_log_error=oe,gradient_log_error=ge))

if __name__=='__main__':main()
