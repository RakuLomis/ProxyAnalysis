"""Read-only transmission diagnostics of previously sealed six-class logits.

No model, feature, training, generation or query-pre reader is present here.
The caller authenticates the old prediction table before passing it in.
"""
from __future__ import annotations
from io import BytesIO
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import common as c

ARMS=('K00P','K11P','K11Pperm')
COMPARISONS=(('K11P','K00P'),('K11Pperm','K00P'),('K11P','K11Pperm'))
LOGITS=['logit_%d'%j for j in range(6)]
PROBS=['prob_%d'%j for j in range(6)]
TRANSITIONS=('correct_to_correct','wrong_to_wrong','wrong_to_correct','correct_to_wrong')

def _roles(cfg,pilot_roles):
    values=cfg.get('source_tasks',cfg.get('scopes',[]))
    registry=cfg.get('scope_registry',{r['id']:r for r in values})
    ids=[r['id'] if isinstance(r,dict) else str(r) for r in pilot_roles]
    c.require(len(ids)==len(set(ids)) and ids and set(ids)<=set(registry),'explicit registered unique pilot roles')
    return ids,registry

def _compute(frame):
    z=frame[LOGITS].to_numpy(np.float64);y=frame.true_class.to_numpy(np.int64)
    c.require(np.isfinite(z).all() and np.isin(y,np.arange(6)).all(),'finite existing six-class logits and truth')
    shifted=z-z.max(1,keepdims=True);exp=np.exp(shifted);p=exp/exp.sum(1,keepdims=True)
    pred=z.argmax(1);ce=np.log(exp.sum(1))-shifted[np.arange(len(y)),y]
    brier=((p-np.eye(6)[y])**2).sum(1)
    other=z.copy();other[np.arange(len(y)),y]=-np.inf;competitor=other.argmax(1)
    margin=z[np.arange(len(y)),y]-other.max(1)
    for col,expected in (('CE',ce),('Brier',brier),('true_margin',margin),('true_probability',p[np.arange(len(y)),y])):
        if col in frame:c.require(np.max(np.abs(frame[col].to_numpy(float)-expected))<1e-10,'same frozen '+col)
    if 'prediction' in frame:c.require(np.array_equal(frame.prediction.to_numpy(int),pred),'original first-argmax tie rule')
    if set(PROBS)<=set(frame):c.require(np.max(np.abs(frame[PROBS].to_numpy(float)-p))<1e-10,'same frozen probabilities')
    out=frame.copy();out['prediction']=pred;out['CE']=ce;out['Brier']=brier;out['true_margin']=margin
    out['true_probability']=p[np.arange(len(y)),y];out['competitor']=competitor
    out['correct']=pred==y;out['zero_margin']=margin==0
    return out

def _aggregate(part,fields=None):
    gain=part.CE_improvement.to_numpy(float);positive=np.maximum(gain,0);harm=np.maximum(-gain,0)
    return dict(fields or {},events=len(part),repaired=int(part.transition.eq('wrong_to_correct').sum()),
        new_error=int(part.transition.eq('correct_to_wrong').sum()),
        wrong_to_wrong_changed=int((part.transition.eq('wrong_to_wrong')&part.prediction_changed).sum()),
        prediction_changed=int(part.prediction_changed.sum()),
        margin_improved_without_repair=int(part.margin_improved_without_repair.sum()),
        reference_zero_margin=int(part.reference_zero_margin.sum()),candidate_zero_margin=int(part.candidate_zero_margin.sum()),
        mean_delta_CE=float(part.delta_CE.mean()),mean_delta_Brier=float(part.delta_Brier.mean()),
        mean_delta_margin=float(part.delta_margin.mean()),mean_delta_true_probability=float(part.delta_true_probability.mean()),
        gross_CE_improvement_sum=float(positive.sum()),gross_CE_damage_sum=float(harm.sum()),
        net_CE_improvement_sum=float(gain.sum()),net_CE_improvement_mean=float(gain.mean()),
        unit='role-visit-event; descriptive only')

def derive(frame,cfg,pilot_roles):
    ids,registry=_roles(cfg,pilot_roles)
    required={'scope_id','arm','visit_id','content_id','true_class','is_U',*LOGITS}
    c.require(required<=set(frame),'authenticated scored-prediction schema')
    f=frame[frame.scope_id.isin(ids)&frame.arm.isin(ARMS)].copy()
    c.require(len(f)==len(ids)*24*3 and not f.duplicated(['scope_id','arm','visit_id']).any(),
        'exact24 visits for each of three frozen models per registered pilot')
    c.require(set(f.arm)==set(ARMS) and set(f.scope_id)==set(ids),'complete frozen diagnostic endpoint set')
    for sid,part in f.groupby('scope_id',sort=False):
        c.require(part.groupby('arm').size().eq(24).all(),'all24 existing query rows per arm')
        meta=registry[sid];f.loc[f.scope_id.eq(sid),'query_deployment']=meta.get('query_deployment',meta.get('target'))
        f.loc[f.scope_id.eq(sid),'role_target']=meta.get('role_target',meta.get('excluded_deployment',''))
        f.loc[f.scope_id.eq(sid),'mask']=str(meta.get('group',meta.get('mask','')))
        for arm in ARMS:
            one=part[part.arm.eq(arm)]
            c.require(one.visit_id.nunique()==24 and one.content_id.nunique()==6
                and one.groupby('content_id').size().eq(4).all(),'same six held contents andfour repetitions')
            if 'validation_contents' in meta:c.require(set(one.content_id)==set(meta['validation_contents']),'registered held contents')
            c.require(np.array_equal(one.is_U.to_numpy(bool),np.isin(one.true_class.to_numpy(int),meta['missing'])),
                'actual role missing-business flags')
            c.require(int(one.is_U.sum())==8,'eight U andsixteen C query rows')
    f=_compute(f);records=[]
    idcols=['scope_id','visit_id','content_id','true_class','is_U','query_deployment','role_target','mask']
    if 'label_id' in f:idcols.append('label_id')
    for candidate,reference in COMPARISONS:
        left=f[f.arm.eq(reference)].set_index(['scope_id','visit_id']).sort_index()
        right=f[f.arm.eq(candidate)].set_index(['scope_id','visit_id']).sort_index()
        c.require(left.index.equals(right.index),'same held parents across candidate/reference')
        for name in ('content_id','true_class','is_U','query_deployment'):
            c.require(np.array_equal(left[name].to_numpy(),right[name].to_numpy()),'same paired diagnostic identity '+name)
        l=left.reset_index();r=right.reset_index();out=l[idcols].copy()
        out['candidate']=candidate;out['reference']=reference
        for col in ('prediction','competitor','CE','Brier','true_probability','true_margin','correct','zero_margin'):
            out['reference_'+col]=l[col].to_numpy();out['candidate_'+col]=r[col].to_numpy()
        lc=l.correct.to_numpy(bool);rc=r.correct.to_numpy(bool)
        out['transition']=np.select([lc&rc,~lc&~rc,~lc&rc,lc&~rc],TRANSITIONS,default='invalid')
        out['prediction_changed']=out.reference_prediction.ne(out.candidate_prediction)
        out['competitor_changed']=out.reference_competitor.ne(out.candidate_competitor)
        out['delta_CE']=r.CE.to_numpy()-l.CE.to_numpy();out['CE_improvement']=-out.delta_CE
        out['delta_Brier']=r.Brier.to_numpy()-l.Brier.to_numpy()
        out['delta_margin']=r.true_margin.to_numpy()-l.true_margin.to_numpy()
        out['delta_true_probability']=r.true_probability.to_numpy()-l.true_probability.to_numpy()
        rz=r[LOGITS].to_numpy(float);rr=np.arange(len(r));yy=r.true_class.to_numpy(int);cc=l.competitor.to_numpy(int)
        out['candidate_margin_against_reference_competitor']=rz[rr,yy]-rz[rr,cc]
        out['fixed_competitor_margin_delta']=out.candidate_margin_against_reference_competitor-out.reference_true_margin
        out['margin_improved_without_repair']=(~lc)&(~rc)&out.delta_margin.gt(0)
        out['strict_margin_cross_up']=out.reference_true_margin.lt(0)&out.candidate_true_margin.gt(0)
        out['strict_margin_cross_down']=out.reference_true_margin.gt(0)&out.candidate_true_margin.lt(0)
        for suffix,predcol in (('reference','reference_prediction'),('candidate','candidate_prediction')):
            out[suffix+'_prediction_is_U']=[int(p) in registry[sid]['missing'] for sid,p in zip(out.scope_id,out[predcol])]
        records.append(out)
    transmission=pd.concat(records,ignore_index=True);summaries=[];transition_rows=[];flows=[]
    for (cand,ref),part in transmission.groupby(['candidate','reference'],sort=False):
        for subset,selected in (('all',part),('U',part[part.is_U]),('C',part[~part.is_U])):
            total_gain=float(np.maximum(selected.CE_improvement.to_numpy(float),0).sum())
            total_harm=float(np.maximum(-selected.CE_improvement.to_numpy(float),0).sum())
            summaries.append(_aggregate(selected,dict(candidate=cand,reference=ref,subset=subset)))
            for state in TRANSITIONS:
                cell=selected[selected.transition.eq(state)]
                row=dict(candidate=cand,reference=ref,subset=subset,transition=state,events=len(cell))
                for key in ('gross_CE_improvement_sum','gross_CE_damage_sum','net_CE_improvement_sum'):
                    row[key]=_aggregate(cell)[key] if len(cell) else 0.
                row['share_of_subset_gross_improvement']=row['gross_CE_improvement_sum']/total_gain if total_gain>0 else None
                row['share_of_subset_gross_damage']=row['gross_CE_damage_sum']/total_harm if total_harm>0 else None
                row['gross_improvement_denominator']=total_gain;row['gross_damage_denominator']=total_harm
                transition_rows.append(row)
        for direction in ('reference','candidate'):
            pred_u=part[direction+'_prediction_is_U'].to_numpy(bool);truth_u=part.is_U.to_numpy(bool)
            wrong=~part[direction+'_correct'].to_numpy(bool)
            flows.append(dict(candidate=cand,reference=ref,endpoint=direction,events=len(part),
                U_to_C=int((truth_u&~pred_u).sum()),C_to_U=int((~truth_u&pred_u).sum()),
                U_to_other_U=int((truth_u&pred_u&wrong).sum()),C_to_other_C=int((~truth_u&~pred_u&wrong).sum())))
    partitions={}
    for dimension in ('scope_id','content_id','query_deployment','true_class','mask'):
        rows=[]
        for key,part in transmission.groupby(['candidate','reference',dimension,'is_U'],dropna=False,sort=False):
            cand,ref,value,is_u=key;rows.append(_aggregate(part,dict(candidate=cand,reference=ref,
                **{dimension:value},is_U=bool(is_u))))
        partitions[dimension]=pd.DataFrame(rows)
    summary=dict(passed=True,roles=len(ids),source_prediction_rows=len(f),comparison_rows=len(transmission),
        role_visit_events_per_comparison=len(ids)*24,distinct_visit_keys=int(f.visit_id.nunique()),
        distinct_content_keys=int(f.content_id.nunique()),arms=list(ARMS),comparisons=summaries,
        source_only=True,original_predictions_not_replaced=True,new_models=0,new_model_inference=0,
        new_bootstrap=0,original_argmax_ties_preserved=True,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        independent_sample_claim=False,unit='Repeated role-visit events; distinct contents/visits reported separately')
    return dict(summary=summary,transmission=transmission,transitions=pd.DataFrame(transition_rows),
        flows=pd.DataFrame(flows),partitions=partitions)

def _csv(path,frame):c.atomic(path,frame.to_csv(index=False).encode('utf-8-sig'))

def run(frame,cfg,pilot_roles):
    c.guard();value=derive(frame,cfg,pilot_roles);directory=c.OUT/'P1';c.ensure_directory(directory)
    files=[];p=directory/'prediction-transmission.parquet';stream=BytesIO()
    pq.write_table(pa.Table.from_pandas(value['transmission'],preserve_index=False),stream,compression='zstd')
    c.atomic(p,stream.getvalue());files.append(p)
    for name,key in (('CE-change-by-transition.csv','transitions'),('competition-flows.csv','flows')):
        p=directory/name;_csv(p,value[key]);files.append(p)
    crossing_cols=['candidate','reference','scope_id','visit_id','content_id','is_U','reference_true_margin',
        'candidate_true_margin','delta_margin','transition','strict_margin_cross_up','strict_margin_cross_down',
        'reference_zero_margin','candidate_zero_margin','margin_improved_without_repair','competitor_changed',
        'fixed_competitor_margin_delta']
    p=directory/'margin-crossings.csv';_csv(p,value['transmission'][crossing_cols]);files.append(p)
    for name,table in value['partitions'].items():
        p=directory/('by-'+name+'.csv');_csv(p,table);files.append(p)
    p=directory/'summary.json';c.immutable(p,value['summary']);files.append(p)
    marker=directory/'complete.json';c.seal(marker,files,frozen_prediction_diagnostics=True,new_training=0,
        new_inference=0,new_bootstrap=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return dict(passed=True,summary=value['summary'],complete=c.descriptor(marker),rows=value['summary']['source_prediction_rows'])

def engineering():
    roles=[];rows=[]
    for ri in range(2):
        sid='source/synthetic/r'+str(ri);role=dict(id=sid,query_deployment='synthetic',missing=[0,1],
            validation_contents=['c'+str(y) for y in range(6)],group='G0',role_target='excluded')
        roles.append(role)
        for arm in ARMS:
            for y in range(6):
                for rep in range(4):
                    z=np.zeros(6);z[y]=1.
                    if rep==0:z[:]=0. # true class0 correctat tie, others wrong, marginzero.
                    elif rep==1:
                        z[(y+1)%6]=1.3
                        if arm=='K11P':z[y]=1.8
                    elif rep==2 and arm=='K11Pperm':z[(y+1)%6]=1.5
                    rows.append(dict(scope_id=sid,arm=arm,visit_id=sid+'/'+str(y)+'/'+str(rep),content_id='c'+str(y),
                        true_class=y,is_U=y in (0,1),**dict(zip(LOGITS,z))))
    cfg=dict(source_tasks=roles,scope_registry={r['id']:r for r in roles});result=derive(pd.DataFrame(rows),cfg,roles)
    c.require(result['summary']['comparison_rows']==144 and result['summary']['source_prediction_rows']==144,'synthetic3x2x24 rows')
    t=result['transmission'];ties=t[t.reference_zero_margin]
    c.require(len(ties)>0 and bool(ties[ties.true_class.eq(0)].reference_correct.all())
        and not bool(ties[~ties.true_class.eq(0)].reference_correct.any()),'argmax at zero margin is not margin>0 correctness')
    for _,part in t.groupby(['candidate','reference']):
        c.require(abs(float(part.CE_improvement.sum())+float(part.delta_CE.sum()))<1e-12,'gross/net CE identity')
    c.require(int(t.transition.eq('wrong_to_correct').sum())>0 and int(t.transition.eq('correct_to_wrong').sum())>0,
        'both repair and damage retained')
    c.require(result['flows'].events.eq(48).all(),'syntheticcompetition counts useall6 classes')
    return dict(passed=True,synthetic_only=True,frozen_six_class_logits=True,argmax_ties=True,
        repair_damage_and_gross_net=True,complete_competition=True,no_tensor_or_dataset_reads=True,new_fits=0)
