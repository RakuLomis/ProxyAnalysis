"""Explain the fixed median-zero cases using already exported side-only features."""
from pathlib import Path
import pandas as pd
import numpy as np
import json
ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'outputs/protocol-quantile-drift-20261019/run-01'
OUT=RUN/'posthoc-analysis-20261019'
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']

def main():
    rows=[];outliers=pd.read_parquet(OUT/'confidence-outliers.parquet')
    index=6*FEATURES.index('U_down')+2 # The third probability is P50, not P75.
    for _,v in outliers[outliers.target=='shadowsocks'].head(2).iterrows():
        q=pd.read_parquet(RUN/'packages'/v.role_id/'H-post.parquet').set_index('visit_id').loc[v.visit_id]
        train=pd.concat([pd.read_parquet(RUN/'packages'/v.role_id/'source-post.parquet'),pd.read_parquet(RUN/'packages'/v.role_id/'C-post.parquet')])
        f=int(round(np.expm1(q['Q131_x130'])));equal=f'Q131_x{index:03d}';byte=f'Q131_x{index+60:03d}'
        assert q[equal]==0 and q.h03_00>=.5
        rows.append(dict(content_id=v.content_id,role_id=v.role_id,F=f,zero_U_down_fraction=float(q.h03_00),zero_W_down_fraction=float(q.h01_00),
           zero_U_down_connections=int(round(f*q.h03_00)),training_zero_U_down_fraction_max=float(train.h03_00.max()),
           equal_log1p_U_down_p50=float(q[equal]),byte_log1p_U_down_p50=float(q[byte]),
           training_equal_log1p_U_down_p50_min=float(train[equal].min()),CE_P=float(v.CE_P),CE_old=float(v['CE_H96-P-small'])))
    d=pd.DataFrame(rows);d.to_parquet(OUT/'zero-direction-outliers.parquet',index=False)
    (OUT/'zero-direction-outliers.md').write_text(d.to_markdown(index=False,floatfmt='.6f')+'\n',encoding='utf-8')
    (OUT/'zero-direction-verification.json').write_text(json.dumps(dict(passed=True,post_only=True,optimizer_steps=0,cases=len(d),feature_index=index),indent=2)+'\n',encoding='utf-8')
    print(d.to_string(index=False))

if __name__=='__main__':main()
