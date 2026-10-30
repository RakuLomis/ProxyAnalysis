"""Frozen post-only margin decomposition; no fit or alteration of predictions."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'eval/protocol_quantile_drift'))
import common as C
from representation import columns
import torch

def feature_name(i):
    if i<120:
        branch='equal' if i<60 else 'byte';j=i%60
        return f'{branch}:{C.FEATURES[j//6]}:p{[10,25,50,75,90,100][j%6]}'
    return 'total:'+C.FEATURES[i-120] if i<130 else 'total:F'

def main():
    C.configure();out=C.OUT/'posthoc-analysis-20261019';d=pd.read_parquet(C.OUT/'scores/scored-visits.parquet')
    labels=dict(zip(C.LABELS,range(6)));d['y']=d.label_id.map(labels)
    d['U']=[y in C.MASKS[g] for y,g in zip(d.y,d.group)]
    d['loss']=[-row[f'logp{int(row.y)}'] for _,row in d.iterrows()]
    p=d[(d.arm=='Q131-P-small')&d.U];refs={}
    for b in ['H96-P-small','Q131-G-small','Q131-S']:
        refs[b]=d[d.arm==b].set_index(['role_id','visit_id'])
    old=refs['H96-P-small'].loc[p.set_index(['role_id','visit_id']).index].loss.to_numpy()
    p=p.copy();p['CE_delta_old']=p.loss.to_numpy()-old
    selected=p.sort_values('CE_delta_old',ascending=False).head(8)
    records=[];contributions=[];roles={r['id']:r for r in C.contract()['roles']}
    for _,row in selected.iterrows():
        r=roles[row.role_id];q=C.package(r,'H-post','query').set_index('visit_id').loc[[row.visit_id]]
        m=C.artifact(C.OUT/'models/outer'/r['id']/'Q131-P-small.pt')
        x=(C.tensor(q[columns('Q131')])-m['mu'])/m['scale']
        z=x@m['weight'].T+m['bias'];lp=z.log_softmax(1)
        C.require(abs(float(-lp[0,int(row.y)])-row.loss)<1e-10,'Frozen probability replay')
        train=pd.concat([C.package(r,'source-post','train'),C.package(r,'C-post','train')],ignore_index=True)
        raw=train[columns('Q131')].to_numpy();v=q[columns('Q131')].to_numpy()[0]
        outside=(v<raw.min(0))|(v>raw.max(0));pred=int(row.prediction);truth=int(row.y)
        pieces=(m['weight'][pred]-m['weight'][truth])*x[0]
        bias=float(m['bias'][pred]-m['bias'][truth]);margin=float(z[0,pred]-z[0,truth])
        C.require(abs(float(pieces.sum())+bias-margin)<1e-10,'Margin contribution replay')
        xx=x[0].detach().cpu().numpy();vals=pieces.detach().cpu().numpy();ix=np.argsort(vals)[::-1][:10]
        rec=dict(role_id=row.role_id,visit_id=row.visit_id,target=row.target,content_id=row.content_id,truth=C.LABELS[truth],prediction=C.LABELS[pred],
                 CE_P=float(row.loss),true_probability=float(lp[0,truth].exp()),confidence=float(z.softmax(1).max()),CE_delta_old=float(row.CE_delta_old),
                 max_abs_standardized=float(abs(xx).max()),largest_standardized_feature=feature_name(int(abs(xx).argmax())),
                 outside_training_post_coordinate_ranges=int(outside.sum()),wrong_minus_true_logit=margin,bias_contribution=bias)
        for b,ref in refs.items():rec['CE_'+b]=float(ref.loc[(row.role_id,row.visit_id)].loss)
        records.append(rec)
        for i in ix:contributions.append(dict(role_id=row.role_id,visit_id=row.visit_id,feature=feature_name(int(i)),standardized=float(xx[i]),
            margin_contribution=float(vals[i]),outside_training_range=bool(outside[i]),raw_value=float(v[i]),train_min=float(raw[:,i].min()),train_max=float(raw[:,i].max())))
    pd.DataFrame(records).to_parquet(out/'confidence-outliers.parquet',index=False)
    pd.DataFrame(contributions).to_parquet(out/'outlier-margin-contributions.parquet',index=False)
    (out/'confidence-outliers.md').write_text(pd.DataFrame(records).drop(columns=['role_id','visit_id']).to_markdown(index=False,floatfmt='.6f')+'\n',encoding='utf-8')
    (out/'outlier-margin-contributions.md').write_text(pd.DataFrame(contributions).to_markdown(index=False,floatfmt='.6f')+'\n',encoding='utf-8')
    (out/'confidence-outliers-verification.json').write_text(json.dumps(dict(passed=True,post_only=True,optimizer_steps=0,models_updated=0,cases=8,source_code_sha256=C.sha(Path(__file__))),indent=2)+'\n',encoding='utf-8')
    print(pd.DataFrame(records).drop(columns=['role_id','visit_id']).to_string(index=False));print(pd.DataFrame(contributions).head(20).to_string(index=False))

if __name__=='__main__':main()
