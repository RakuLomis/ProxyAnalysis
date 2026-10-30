"""Post-seal descriptive mechanisms only; never model selection or fitting."""
from common import *


def run():
    sealed(OUT/'predictions/scoring-input-complete.json',47520,field='rows')
    d=pd.read_parquet(OUT/'predictions/scored-visits.parquet')
    y=truths(d); z=d[[f'score{j}' for j in range(6)]].to_numpy(float)
    competing=z.copy(); competing[np.arange(len(d)),y]=-np.inf
    out=d[['role_id','target','group','arm','visit_id','content_id','label_id','prediction']].copy()
    out['is_U']=[int(a) in MASKS[g] for a,g in zip(y,d.group)]
    out['true_margin']=z[np.arange(len(d)),y]-competing.max(1)
    out['max_U_score']=[z[i,MASKS[g]].max() for i,g in enumerate(d.group)]
    out['max_C_score']=[z[i,[c for c in range(6) if c not in MASKS[g]]].max() for i,g in enumerate(d.group)]
    out['U_minus_C_margin']=out.max_U_score-out.max_C_score
    out['correct']=d.prediction.to_numpy(int)==y
    p=OUT/'diagnostics/decision-margins.parquet'; save(out,p); files=[p]
    cols=['true_margin','U_minus_C_margin','correct']
    summary=out.groupby(['arm','is_U'],sort=False)[cols].mean().reset_index()
    p=OUT/'diagnostics/decision-margin-summary.parquet'; save(summary,p); files.append(p)
    base=out[out.arm=='P-ONE']; shifts=[]
    for arm in ['P-CONTENT','P-01','P-10','P-GAUSS','P-EMP']:
        a=out[out.arm==arm].merge(base,on=['role_id','visit_id'],suffixes=('_new','_old'),validate='one_to_one')
        for column in ['max_U_score','max_C_score','true_margin','U_minus_C_margin']:
            a[column+'_change']=a[column+'_new']-a[column+'_old']
        shifts.append(a[['role_id','visit_id','target_new','group_new','content_id_new','label_id_new','is_U_new',
                         'max_U_score_change','max_C_score_change','true_margin_change','U_minus_C_margin_change']].assign(arm=arm))
    a=pd.concat(shifts,ignore_index=True)
    require(np.abs(a.loc[a.arm=='P-01','max_C_score_change']).max()<=1e-10,'P-01 C branch score invariance')
    require(np.abs(a.loc[a.arm=='P-10','max_U_score_change']).max()<=1e-10,'P-10 U branch score invariance')
    p=OUT/'diagnostics/C-U-score-shifts.parquet'; save(a,p); files.append(p)
    summaries=a.groupby(['arm','is_U_new'],sort=False)[[v for v in a if v.endswith('_change')]].mean().reset_index()
    p=OUT/'diagnostics/C-U-score-shift-summary.parquet'; save(summaries,p); files.append(p)
    local=pd.read_parquet(OUT/'diagnostics/local-support.parquet')
    truth=d[['role_id','visit_id','label_id']].drop_duplicates(['role_id','visit_id'])
    truth['true_class']=truths(truth)
    local=local.merge(truth,on=['role_id','visit_id'],validate='many_to_one')
    local=local[local.class_id==local.true_class].copy()
    local['is_U']=[int(y) in MASKS[g] for y,g in zip(local.true_class,local.group)]
    cols=['one_distance','nearest_content_distance','content_entropy','content_maxresp','EMP_entropy','EMP_maxresp']
    p=OUT/'diagnostics/true-class-support-summary.parquet'
    save(local.groupby(['material','is_U'],sort=False)[cols].mean().reset_index(),p); files.append(p)
    seal(OUT/'diagnostics/complete.json',files,new_training=0,source_or_H_feature_reads=0,predictions_frozen=True)
