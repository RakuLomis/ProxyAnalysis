"""Read-only PTP1 closeout diagnostics from sealed scores/training prototypes.

No fitting, generation, model forward pass, new bootstrap or raw H/pre access.
The U-restricted argmax below is explicitly an oracle score diagnostic, never
the six-class evaluation or a deployable classifier.
"""
from pathlib import Path
import hashlib
import json
import time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'outputs/paired-prototype-transfer-20261024/run-01'
OUT=ROOT/'outputs/paired-prototype-transfer-20261024/analysis-01'
READS={}

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return Path(p).relative_to(ROOT).as_posix()
def checked(p,h):
    assert sha(p)==h,rel(p)
    READS[rel(p)]=h
    return p
def seal(p):
    m=read(p);assert m['passed']
    READS[rel(p)]=sha(p)
    return m
def artifact(p):
    m=read(p.with_suffix('.json'));checked(p,m['sha256'])
    READS[rel(p.with_suffix('.json'))]=sha(p.with_suffix('.json'))
    return torch.load(p,map_location='cpu',weights_only=True)
def norm(a):return float(torch.linalg.vector_norm(a,dim=-1).mean())

def run():
    start=time.perf_counter();complete=read(BASE/'completion.json');assert complete['passed']
    protected=[BASE/'completion.json',BASE/'manifests/contract.json',ROOT/complete['report'],BASE/'verification.json']
    prior={rel(p):sha(p) for p in protected}
    assert prior[complete['report']]==complete['report_sha256']
    cfg=read(BASE/'manifests/contract.json');roles=cfg['roles'];assert len(roles)==60
    scoreseal=seal(BASE/'scores/complete.json')
    path=BASE/'scores/scored-visits.parquet';checked(path,scoreseal['files'][rel(path)])
    d=pd.read_parquet(path);assert len(d)==11520
    labels=['bing.com::search_results_view','developer.mozilla.org::document_view',
            'github.com::repository_view','wikipedia.org::article_view',
            'youtube.com::search_results_view','youtube.com::video_playback']
    margins=[];geometry=[]
    for r in roles:
        u=list(r['missing']);c=[y for y in range(6) if y not in u]
        role=d[d.role_id==r['id']]
        for arm,a in role.groupby('arm',sort=True):
            y=a.label_id.map(dict(zip(labels,range(6)))).to_numpy(int)
            z=a[['logit'+str(j) for j in range(6)]].to_numpy(float)
            mask=np.isin(y,u);zu=z[mask];yu=y[mask]
            margin=zu[:,u].max(1)-zu[:,c].max(1)
            restricted=np.asarray(u)[zu[:,u].argmax(1)]
            p=a.prediction.to_numpy(int)[mask]
            for k,(v,truth) in enumerate(zip(a.visit_id.to_numpy()[mask],yu)):
                margins.append(dict(role_id=r['id'],arm=arm,visit_id=v,target=r['target'],group=r['group'],
                    true_class=int(truth),prediction=int(p[k]),U_minus_C_max_logit=float(margin[k]),
                    correct=bool(p[k]==truth),oracle_U_restricted_correct=bool(restricted[k]==truth)))
        ps=seal(BASE/'prepared'/r['id']/'complete.json')
        p=BASE/'prepared'/r['id']/'bundle.pt';assert ps['files'][rel(p)]==read(p.with_suffix('.json'))['sha256']
        b=artifact(p);g=float(pd.read_parquet(BASE/'selection/gamma-selections.parquet',filters=[('role_id','=',r['id'])]).gamma.iloc[0])
        sigma=(1-g)*b['Sigma']+g*float(b['Sigma'].trace()/167)*torch.eye(167,dtype=torch.float64)
        ev=torch.linalg.eigvalsh(sigma);condition=float(ev[-1]/ev[0])
        p=BASE/'calibration'/r['id']/'complete.json';cs=seal(p)
        errorsp=p.parent/'errors.parquet';checked(errorsp,cs['files'][rel(errorsp)]);errors=pd.read_parquet(errorsp)
        for method,arm in [('P','P-Proto-Cal'),('G','G-Proto-Cal'),('Post','Post-Proto-Cal'),('Raw','RawPre-Proto-Cal')]:
            means=b['means'][arm]
            raw=(b['raw_source_means'][method]-b['mu'])/b['scale']
            delta=b['delta_raw'][method]/b['scale']
            err=errors[errors.method==method]
            ez=torch.tensor(err[['x'+str(j).zfill(3) for j in range(167)]].to_numpy(float),dtype=torch.float64)/b['scale']
            energies=(means*torch.linalg.solve(sigma,means.T).T).sum(1)
            geometry.append(dict(role_id=r['id'],method=method,gamma=g,condition=condition,
                C_center_norm=norm(means[c]),U_center_norm=norm(means[u]),
                U_before_shift_norm=norm(raw[u]),delta_standardized_norm=float(delta.norm()),
                C_Mahalanobis_norm=float(energies[c].sqrt().mean()),U_Mahalanobis_norm=float(energies[u].sqrt().mean()),
                mean_bias_U_minus_C=float(-.5*(energies[u].mean()-energies[c].mean())),
                C_OOF_error_before_norm=norm(ez),C_OOF_after_same_C_mean_removal_norm=norm(ez-delta),
                U_pair_distance=float((means[u[0]]-means[u[1]]).norm()),
                U_pair_distance_change=float(((means[u[0]]-means[u[1]])-(raw[u[0]]-raw[u[1]])).abs().max())))
    mf=pd.DataFrame(margins);gf=pd.DataFrame(geometry)
    ms=mf.groupby('arm').agg(U_rows=('correct','size'),U_correct=('correct','sum'),
        U_max_score_wins=('U_minus_C_max_logit',lambda x:int((x>0).sum())),
        U_C_margin_mean=('U_minus_C_max_logit','mean'),U_C_margin_median=('U_minus_C_max_logit','median'),
        oracle_U_restricted_correct=('oracle_U_restricted_correct','sum')).reset_index()
    gs=gf.groupby('method').mean(numeric_only=True).reset_index()
    assert all(sha(ROOT/k)==v for k,v in prior.items()),'Frozen experiment changed'
    OUT.mkdir(parents=True,exist_ok=True)
    for frame,name in [(mf,'U-logit-margins.parquet'),(ms,'U-logit-margins-summary.parquet'),
                       (gf,'prototype-geometry.parquet'),(gs,'prototype-geometry-summary.parquet')]:
        frame.to_parquet(OUT/name,index=False)
    result=dict(passed=True,read_only_experiment=True,new_training=0,new_generation=0,new_model_forward=0,new_bootstrap=0,
        H_input_reads=0,H_pre_reads=0,target_U_training_reads=0,
        oracle_U_restricted_scoring='diagnostic from sealed six-class logits; requires true U membership; not main metric',
        C_residual_diagnostic='OOF prediction errors after removal of the mean learned from the same C; not independent calibration validation',
        source_files=READS,original_protected_sha256=prior,
        derived_files={rel(p):sha(p) for p in OUT.glob('*.parquet')},
        seconds=time.perf_counter()-start)
    (OUT/'complete.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(ms.to_string(index=False));print(gs.to_string(index=False));print('seconds',result['seconds'])

if __name__=='__main__':run()
