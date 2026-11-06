"""MUR1 finite META development selection; no held-H input capability."""
from __future__ import annotations
import hashlib
import re
import common as c

FAMILIES=('P','G','D')
PSIS=(-1,0,1)
ARMS=tuple('META-'+f+'-psi'+str(p) for f in FAMILIES for p in PSIS)
TIES=(0,-1,1)


def _selection(cfg,frame):
    import numpy as np
    import pandas as pd
    c.require(isinstance(frame,pd.DataFrame),'META scored frame')
    needed={'scope_id','arm','visit_id','true_class','is_U','CE','prediction','group'}
    c.require(needed<=set(frame) and len(frame)==25920 and not frame[list(needed)].isna().any().any(),
              'complete120scope9candidate24visit META feedback')
    scopes={s['id']:s for s in cfg['source_tasks']}
    c.require(len(scopes)==120 and set(frame.scope_id)==set(scopes) and set(frame.arm)==set(ARMS) and
              not frame.duplicated(['scope_id','arm','visit_id']).any() and
              frame.groupby(['scope_id','arm']).size().eq(24).all() and
              np.isfinite(frame.CE.to_numpy(float)).all(),'exact unique finite META selection coverage')
    for sid,part in frame.groupby('scope_id',sort=False):
        s=scopes[sid]
        c.require(set(part.group)=={s['group']} and
                  all(set(g.true_class)==set(range(6)) and g.groupby('true_class').size().eq(4).all()
                      for _,g in part.groupby('arm',sort=False)), 'unaltered mask and class-balanced query support')
        c.require(np.array_equal(part.is_U.to_numpy(bool),np.isin(part.true_class.to_numpy(int),s['missing'])),
                  'META mask membership matches original scope')
    groups=cfg['policy_groups'];c.require(len(groups)==20,'20 isolated outerfold/actual-target policy groups')
    selections={};audits=[]
    for key,ids in groups.items():
        c.guard();c.require(len(ids)==len(set(ids))==6 and set(ids)<=set(scopes),'six fixed META scopes per policy group')
        definitions=[scopes[sid] for sid in ids]
        c.require(all(str(s['outer'])+'/'+s['excluded_deployment']==key for s in definitions),
                  'no crossfold or actual-target policy feedback')
        masks={s['group'] for s in definitions};c.require(len(masks)==3 and
                  all(sum(s['group']==g for s in definitions)==2 for g in masks),'two inner queries per each of three masks')
        selections[key]={}
        for family in FAMILIES:
            candidate_scores={};detail=[]
            for psi in PSIS:
                arm='META-'+family+'-psi'+str(psi);candidate=frame[frame.scope_id.isin(ids)&frame.arm.eq(arm)]
                mask_scores=[]
                for mask in sorted(masks):
                    part=candidate[candidate.group.eq(mask)]
                    c.require(len(part)==48 and part.groupby('true_class').size().eq(8).all(),
                              'pool two inner queries before equal-class CE')
                    byclass=part.groupby('true_class').CE.mean().reindex(range(6))
                    risk=float(byclass.mean());u=part.is_U.to_numpy(bool)
                    cu=float(byclass.loc[part.loc[u,'true_class'].unique()].mean())
                    cc=float(byclass.loc[part.loc[~u,'true_class'].unique()].mean())
                    c.require(abs(risk-(cu/3+2*cc/3))<1e-12,'full-six-class selection risk equals1/3U+2/3C')
                    cm=np.bincount(part.true_class.to_numpy(int)*6+part.prediction.to_numpy(int),minlength=36).reshape(6,6)
                    tp=np.diag(cm);den=cm.sum(0)+cm.sum(1);f1=np.divide(2*tp,den,out=np.zeros(6,dtype=float),where=den>0)
                    missing=scopes[part.scope_id.iloc[0]]['missing']
                    detail.append(dict(policy_group=key,family=family,psi=psi,mask=mask,CE_six=risk,CE_U=cu,CE_C=cc,
                        F1_U=float(f1[missing].mean()),F1_C=float(f1[[j for j in range(6) if j not in missing]].mean()),
                        confusion=cm.tolist(),rows=48,development_only=True))
                    mask_scores.append(risk)
                candidate_scores[psi]=sum(mask_scores)/3
            minimum=min(candidate_scores.values());tied=[p for p in TIES if candidate_scores[p]-minimum<=1e-12]
            chosen=tied[0];selections[key][family]=chosen
            audits.append(dict(policy_group=key,family=family,selected_psi=chosen,
                candidate_scores={str(p):candidate_scores[p] for p in PSIS},tie_tolerance=1e-12,
                tie_preference=list(TIES),source_task_ids=list(ids),mask_details=detail,
                independent_success_evidence=False,H_used=False))
    return selections,audits


def select(cfg,scored_meta):
    import full_eval
    marker=c.OUT/'full/meta/scoring/complete.json';receipt=c.verify_receipt(marker)
    c.require(receipt.get('rows')==25920 and receipt.get('labels_after_all_predictions') is True,
              'META labels and scoring globally sealed before selection')
    c.require(full_eval._frame_signature(scored_meta)==receipt['scored_frame_sha256'],
              'selection consumes the exact sealed META scoring content')
    selections,audits=_selection(cfg,scored_meta)
    path=c.OUT/'full/policy/selection.json'
    value=dict(passed=True,choices=selections,audits=audits,groups=20,selection_fits=0,
        source_scoring_complete=c.rel(marker),source_scoring_complete_sha256=c.sha(marker),
        fixed_metric='pool_inner_then_equal_classes_then_equal_masks_CE',META_is_development_only=True,H_reads=0)
    c.immutable(path,value)
    c.seal(c.OUT/'full/policy/complete.json',[path,marker],groups=20,families=3,
           policies=60,H_reads=0,independent_source_success_claim=False)
    return selections


def synthetic():
    import pandas as pd
    tasks=[];groups={};rows=[]
    for fold in range(5):
        for deployment in ('ss','vl','tr','vm'):
            key=str(fold)+'/'+deployment;groups[key]=[]
            for mask in range(3):
                for inner in range(2):
                    sid=f'source/{fold}/{deployment}/G{mask}/i{inner}'
                    s=dict(id=sid,outer=fold,excluded_deployment=deployment,group='G'+str(mask),missing=[2*mask,2*mask+1])
                    tasks.append(s);groups[key].append(sid)
                    for family in FAMILIES:
                        for psi in PSIS:
                            # P favors+1, G favors-1, D ties and must choose0.
                            ce=1.-(.1*psi if family=='P' else -.1*psi if family=='G' else 0.)
                            for truth in range(6):
                                for repetition in range(4):
                                    rows.append(dict(scope_id=sid,arm='META-'+family+'-psi'+str(psi),
                                        visit_id=f'{inner}/{truth}/{repetition}',true_class=truth,is_U=truth in s['missing'],
                                        CE=ce,prediction=truth,group=s['group']))
    result,audits=_selection(dict(source_tasks=tasks,policy_groups=groups),pd.DataFrame(rows))
    c.require(len(result)==20 and all(v==dict(P=1,G=-1,D=0) for v in result.values()),'finite selection and deterministic tie synthetic')
    return dict(passed=True,policy_groups=20,meta_rows=25920,production_reads=0,H_reads=0,new_fits=0)
