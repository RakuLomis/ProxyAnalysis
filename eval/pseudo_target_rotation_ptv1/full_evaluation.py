"""Sealed source-only PTV1 inference and scoring inputs.

The global model barrier precedes any new query-post read. Labels and the
historical scored table are released by the complete new-logit barrier.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import time

try:
    from . import common as c
except ImportError:
    import common as c

ARMS = ('S','K00P','K11P','K11Pperm')
POS = ['Z167-POS_x%03d' % j for j in range(167)]
LOGITS = ['logit_%d' % j for j in range(6)]
PROBS = ['prob_%d' % j for j in range(6)]
LABELS = ('bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback')
IDENTITY = ['scope_id','arm','visit_id']
TRUTH = ['visit_id','content_id','label_id','protocol','is_U']
RAW = IDENTITY+TRUTH[1:]+LOGITS
OLD_MAP = {'S':'S','K00P_A0':'K00P','K11P_A0':'K11P','K11Pperm_A0':'K11Pperm'}
NLS = c.ROOT/'outputs/n-slot-loss-smoothing-nls1/run-01/full'


def _json(desc, purpose):
    return c.auth_json(c.ROOT/c.canonical(desc['path']),desc['sha256'],purpose)


def _member(seal, path):
    name = c.rel(path)
    c.require(name in seal['files'], 'sealed direct member '+name)
    return dict(path=name,sha256=seal['files'][name])


def _models(inventory, descriptor, attempt):
    c.guard()
    c.require(descriptor['path']==c.rel(attempt/'models-complete.json'), 'same-attempt global model barrier')
    c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'complete1440 model barrier')
    seal = c.verify_receipt(attempt/'models-complete.json')
    c.require(seal['experiment']=='PTV1' and seal['phase']=='P2-models-complete'
              and seal['role_count']==360 and seal['logical_endpoint_count']==1440
              and seal['full_round_authorized'] is True, 'all1440 source endpoints sealed before query post')
    contract_d = _member(seal,attempt/'contract.json')
    c.require(contract_d==seal['contract'],'explicit full contract is a direct model-seal member')
    contract = _json(contract_d,'same-attempt authorized full contract')
    c.require(contract['passed'] and contract['experiment']=='PTV1' and contract['phase']=='P2-P3'
              and contract['full_round_authorized'] is True and tuple(contract['arms'])==ARMS
              and contract['hard_seconds']==14400. and contract['forecast_gate_seconds']==11520.
              and contract['reserve_seconds']==300., 'explicit approved full experiment limits and arms')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(contract[key] is False, 'closed full contract permission '+key)
    c.require(contract['source_query_decode_allowed'] is False
              and contract['source_query_enabled_after_models_seal'] is True
              and contract['labels_enabled_after_predictions_seal'] is True,
              'only global model and prediction barriers grant the distinct query stages')
    p0 = _json(contract['seals']['P0'],'authenticated P0 producer for this full contract')
    inv_d = _member(p0,c.OUT/'P0/inventory.json')
    c.require(p0['passed'] and p0['metadata_only'] and _json(inv_d,'same P0 inventory')==inventory,
              'all consumer scope and query producer recipes come from the sealed P0 inventory')
    registry = _json(_member(seal,attempt/'model-registry.json'),'complete source model registry')
    c.require(registry['passed'] and registry['role_count']==360 and registry['logical_endpoint_count']==1440
              and registry['contract']==seal['contract'], 'same model and contract producer')
    roles = {role['id']:role for role in inventory['roles']}
    c.require(len(roles)==360 and len(registry['records'])==1440, 'registered360 role matrix')
    pilot,remaining=set(contract['pilot_role_ids']),set(contract['remaining_role_ids'])
    c.require(len(contract['all_role_ids'])==360 and set(contract['all_role_ids'])==set(roles)
              and len(pilot)==36 and pilot=={r['id'] for r in inventory['pilot_roles']}
              and len(remaining)==324 and not pilot & remaining and pilot|remaining==set(roles),
              'full contract preserves exactly36 prior and324 remaining source roles')
    entries = {}
    for e in registry['records']:
        c.guard()
        sid,arm=e['scope_id'],e['arm']
        c.require(sid in roles and arm in ARMS and (sid,arm) not in entries,
                  'one endpoint per registered role and fixed arm')
        historical=roles[sid]['is_historical_direction']
        c.require(e['historical']==historical, 'original vs rotated provenance agrees with registry')
        completion=_json(e['complete'],'accepted endpoint receipt')
        c.require(completion['passed'] and completion['role_id']==sid and completion['arm']==arm,
                  'same accepted endpoint identity')
        for key in ('model','metadata'):
            d=e[key]
            c.require(completion['files'].get(c.canonical(d['path']))==d['sha256'],
                      'endpoint receipt directly binds '+key)
            c.checked(c.ROOT/d['path'],d['sha256'],'complete endpoint bytes before query '+key)
        if historical:
            old=inventory['model_refs'][sid][arm]
            c.require(e['model']==old['model'] and e['metadata']==old['metadata'],
                      'historical endpoints are the exact original accepted bytes')
        entries[sid,arm]=e
    c.require(set(entries)=={(sid,arm) for sid in roles for arm in ARMS},'complete exact matrix, no unregistered endpoint')
    return entries,seal['contract']


def _query_scope(role, producer, candidate):
    c.require(not role['is_historical_direction'] and role['kind']==role['level']=='source'
              and role['target']==role['query_deployment']
              and role['excluded_deployment'] not in [role['target'],*role['sources']]
              and role['target'] not in role['sources'], 'only new source pseudo-target query scope')
    c.require(candidate['consumer_role_id']==role['id'] and candidate['producer_role_id']==producer['id']
              and producer['kind']==producer['level']=='source'
              and candidate['query_deployment']==producer['target']==role['query_deployment']
              and set(candidate['validation_contents'])==set(producer['validation_contents'])==set(role['validation_contents'])
              and producer['missing']==role['missing'] and candidate['expected_rows']==24
              and len(role['validation_contents'])==6
              and not set(role['validation_contents']) & set(role['train_contents']),
              'same authenticated producer deployment, held contents and business mask')


def _read_query(inventory, role, kind, barrier, access):
    import pyarrow.dataset as ds
    c.guard()
    c.require(kind in ('post','label'),'closed source-query post or label projection')
    c.require(access.get('post_barrier' if kind=='post' else 'label_barrier')==barrier,
              'the verified global phase barrier must precede this query projection')
    candidate=inventory['query_candidates'][role['id']]
    producer=access['producer_registry'].get(candidate['producer_role_id'])
    c.require(producer is not None,'query package producer is in original source registry')
    _query_scope(role,producer,candidate)
    cfg=inventory['inherited_metadata']['cfg'];d=candidate[kind]
    expected_kind='source-query-'+kind
    expected=([d['source_id']]+POS) if kind=='post' else TRUTH
    c.require(d==cfg['evaluation_entries'][producer['id']][kind]
              and d['kind']==expected_kind and d['level']=='source' and d['expected_rows']==24
              and d['columns']==expected, 'same authenticated narrow original descriptor and projection')
    for p,h in (('path','sha256'),('metadata_path','metadata_sha256')):
        c.require(cfg['evaluation_fixed'].get(c.canonical(d[p]))==d[h],
                  'exact inherited narrow source-query capability')
    md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'original query package producer sidecar')
    c.require(md['role_id']==producer['id'] and md['kind']==expected_kind
              and md['rows']==24 and md['sha256']==d['sha256'], 'same original sidecar producer and payload hash')
    path=c.checked(c.ROOT/d['path'],d['sha256'],'authorized source-query '+kind)
    c.guard();frame=ds.dataset(str(path),format='parquet').to_table(columns=expected).to_pandas();c.guard()
    if kind=='post' and d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
    c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any(),
              '24 complete distinct query identities')
    frame['visit_id']=frame.visit_id.astype(str)
    if kind=='label':_truth(role,frame)
    access['source_query_'+kind+'_reads']+=1
    c.event(operation='PTV1_source_query_'+kind,consumer_role_id=role['id'],producer_role_id=producer['id'],
            query_deployment=role['query_deployment'],rows=24,path=d['path'],sha256=d['sha256'],
            barrier=barrier,columns=expected,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return frame


def _truth(role, frame):
    import numpy as np
    y=frame.label_id.map(dict(zip(LABELS,range(6))))
    c.require(frame.visit_id.is_unique and len(frame)==24 and set(frame.protocol)=={role['query_deployment']}
              and set(frame.content_id)==set(role['validation_contents'])
              and set(frame.label_id)==set(LABELS) and y.notna().all()
              and frame.groupby('content_id',observed=True).size().eq(4).all()
              and frame.groupby('label_id',observed=True).size().eq(4).all()
              and np.array_equal(frame.is_U.to_numpy(bool),np.isin(y.to_numpy(),role['missing'])),
              'exact held identities and original role mask, not inferred from predictions')


def _predict(role, frame, entries, math, access):
    import numpy as np
    import torch
    raw=torch.as_tensor(frame[POS].to_numpy(np.float64),device='cuda',dtype=torch.float64)
    c.require(bool(torch.isfinite(raw).all()), 'finite raw source-query post')
    rows=[];coordinates=None
    with torch.inference_mode():
        for arm in ARMS:
            c.guard();d=entries[role['id'],arm]['model']
            p=c.checked(c.ROOT/c.canonical(d['path']),d['sha256'],'same accepted rotated classifier')
            state=torch.load(p,map_location='cuda:0',weights_only=True)
            access['model_tensor_reads']+=1
            mu,scale=state['mu'],state['scale']
            c.require(mu.shape==scale.shape==(167,) and mu.is_cuda and scale.is_cuda
                      and mu.dtype==scale.dtype==torch.float64 and bool(torch.isfinite(mu).all())
                      and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),
                      'accepted unchanged role feature coordinates')
            if coordinates is None:coordinates=(mu,scale)
            else:c.require(torch.equal(mu,coordinates[0]) and torch.equal(scale,coordinates[1]),'same four-arm role coordinates')
            x=(raw-mu)/scale
            z=math['head'].predict(state,x,x.new_empty((len(x),0)))
            c.require(z.shape==(24,6) and z.is_cuda and z.dtype==torch.float64 and bool(torch.isfinite(z).all()),
                      'ordinary six-class post-only CUDA64 logits')
            access['new_inference_batches']+=1
            for visit,value in zip(frame.visit_id,z.cpu().tolist()):
                rows.append(dict(scope_id=role['id'],arm=arm,visit_id=visit,**dict(zip(LOGITS,value))))
    return rows


def _parquet(path, frame):
    stream=BytesIO();frame.to_parquet(stream,index=False,engine='pyarrow',compression='zstd');c.atomic(path,stream.getvalue())


def _merge_truth(logits, truth):
    keys=['scope_id','visit_id']
    c.require(not truth.duplicated(keys).any(), 'one held label per role visit')
    result=logits.merge(truth,on=keys,validate='many_to_one',how='left',indicator=True)
    c.require(len(result)==len(logits) and result['_merge'].eq('both').all()
              and not result[RAW].isna().any().any(), 'one sealed label for every sealed prediction')
    c.require(len(truth)==len(logits[keys].drop_duplicates()), 'no unused query labels')
    return result[RAW]


def _old_scores(inventory, prediction_barrier, access):
    import pandas as pd
    import pyarrow.dataset as ds
    c.require(access.get('label_barrier')==prediction_barrier,
              'verified complete new-prediction seal before original scored values')
    d=inventory['old_scored_descriptor']
    c.require(d['requires_new_prediction_seal'] and d['expected_selected_rows']==11520
              and d['arm_rename']==OLD_MAP and set(d['scope_ids'])==set(inventory['old_ids']),
              'exact historical reference matrix selection')
    producer=_json(d['producer'],'original sealed historical scores producer')
    c.require(producer['passed'] and producer['source_only'] and producer['rows']==20160
              and producer['files'].get(c.canonical(d['path']))==d['sha256'],
              'old scoring inputs directly bind exact original prediction values')
    p=c.checked(c.ROOT/d['path'],d['sha256'],'old selected four-arm source scored table')
    names=RAW+['true_class','prediction','CE','Brier',*PROBS]
    frame=ds.dataset(str(p),format='parquet').to_table(columns=names,
        filter=ds.field('scope_id').isin(d['scope_ids']) & ds.field('arm').isin(list(OLD_MAP))).to_pandas()
    c.require(len(frame)==11520 and not frame.duplicated(IDENTITY).any()
              and set(frame.arm)==set(OLD_MAP) and set(frame.scope_id)==set(inventory['old_ids'])
              and frame.groupby(['scope_id','arm'],observed=True).size().eq(24).all(),
              'exact original120 x four x24 score rows')
    frame['original_arm']=frame.arm;frame['arm']=frame.arm.map(OLD_MAP)
    old_roles={r['id']:r for r in inventory['old_roles']}
    for sid,rows in frame.groupby('scope_id',observed=True):
        _truth(old_roles[sid],rows[TRUTH].drop_duplicates())
    access['old_scored_prediction_decodes']+=1
    c.event(operation='PTV1_old_scored_reuse',rows=11520,path=d['path'],sha256=d['sha256'],
            predictions_barrier=prediction_barrier,new_model_inference=0,actual_H_reads=0,
            query_pre_reads=0,target_U_training_numeric_reads=0)
    origin=_json(inventory['origin']['complete'],'original NLS1 source completion')
    ev=_json(_member(origin,NLS/'evaluation/complete.json'),'original NLS1 evaluation seal')
    metrics_d=_member(ev,NLS/'evaluation/primary_metrics.csv')
    metrics=pd.read_csv(c.checked(c.ROOT/metrics_d['path'],metrics_d['sha256'],'original source120 primary metrics'))
    metrics=metrics[metrics.arm.isin(OLD_MAP)].copy();metrics['arm']=metrics.arm.map(OLD_MAP)
    c.require(len(metrics)==4 and set(metrics.arm)==set(ARMS),'original four-arm primary metric reference')
    return frame,metrics,metrics_d


def run(inventory, models_descriptor, math, attempt_dir):
    """Authenticate, infer, seal, decode truth, and return raw combined frame."""
    import pandas as pd
    import torch
    started=time.perf_counter();attempt=Path(attempt_dir)
    c.require(torch.cuda.is_available(),'production evaluation requires CUDA64')
    c.require(not c.fs(attempt/'new-predictions.parquet').exists(),'fresh evaluation path, preserve prior results')
    access=dict(producer_registry={r['id']:r for r in inventory['old_roles']},source_query_post_reads=0,
        source_query_label_reads=0,model_tensor_reads=0,new_inference_batches=0,old_scored_prediction_decodes=0,
        actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    entries,contract=_models(inventory,models_descriptor,attempt)
    access['post_barrier']=models_descriptor
    roles=inventory['new_roles']
    c.require(len(roles)==240 and len({r['id'] for r in roles})==240,'exact additional240 registered roles')
    rows=[]
    for number,role in enumerate(roles,1):
        c.guard();post=_read_query(inventory,role,'post',models_descriptor,access)
        rows.extend(_predict(role,post,entries,math,access))
        if number%24==0:c.progress('PTV1-query-post-predictions',roles=number,total=240)
    logits=pd.DataFrame(rows,columns=IDENTITY+LOGITS)
    c.require(len(logits)==23040 and not logits.duplicated(IDENTITY).any()
              and logits.groupby(['scope_id','arm'],observed=True).size().eq(24).all(),
              'all23040 new label-free predictions')
    payload=attempt/'new-predictions.parquet';_parquet(payload,logits)
    marker=attempt/'predictions-complete.json'
    c.seal(marker,[payload,attempt/'models-complete.json',c.ROOT/contract['path']],experiment='PTV1',
        phase='P3-predictions-complete',new_prediction_rows=23040,source_roles=240,
        labels_read=False,old_predictions_decoded=False,models_complete=models_descriptor)
    pred=c.descriptor(marker)
    c.verify_receipt(marker)
    access['label_barrier']=pred
    c.event(operation='PTV1_predictions_sealed_before_truth',predictions_barrier=pred,rows=23040)
    truth=pd.concat([_read_query(inventory,r,'label',pred,access).assign(scope_id=r['id']) for r in roles],ignore_index=True)
    new=_merge_truth(logits,truth)
    old,metrics,metrics_d=_old_scores(inventory,pred,access)
    merged=pd.concat([old[RAW],new],ignore_index=True)
    c.require(len(merged)==34560 and not merged.duplicated(IDENTITY).any(), 'complete common scoring inputs')
    historic=merged[merged.scope_id.isin(inventory['old_ids'])].sort_values(IDENTITY).reset_index(drop=True)
    original=old[RAW].sort_values(IDENTITY).reset_index(drop=True)
    pd.testing.assert_frame_equal(historic,original,check_exact=True,check_dtype=False)
    archive=attempt/'old-scored-reuse.parquet';_parquet(archive,old)
    final=attempt/'merged-scoring-inputs.parquet';_parquet(final,merged)
    replay=dict(passed=True,old_score_source=inventory['old_scored_descriptor'],old_score_archive=c.descriptor(archive),
        old_primary_metrics=metrics_d,old_rows=11520,new_rows=23040,total_rows=34560,
        exact_raw_identity_truth_and_logit_reuse=True,old_score_fields_preserved=['true_class','prediction','CE','Brier',*PROBS],
        historical_rows_have_no_new_inference=True,predictions_complete=pred)
    replay_path=attempt/'old-score-replay.json';c.immutable(replay_path,replay)
    done=attempt/'scored-inputs-complete.json'
    c.seal(done,[final,archive,replay_path,marker],experiment='PTV1',phase='P4-scoring-inputs-complete',
        total_rows=34560,new_rows=23040,old_rows=11520,source_roles=360,
        actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    access.pop('producer_registry')
    access.pop('post_barrier');access.pop('label_barrier')
    return dict(frame=merged,predictions_complete=pred,merged_complete=c.descriptor(done),old_metrics=metrics,
                old_scored=old,old_primary_metrics_descriptor=metrics_d,replay=replay,access=access,
                seconds=time.perf_counter()-started)


def engineering():
    """Synthetic verification of role identity and sealed-logit/truth joining."""
    import pandas as pd
    role=dict(id='consumer',kind='source',level='source',target='p',query_deployment='p',
              is_historical_direction=False,excluded_deployment='e',sources=['a','b'],
              validation_contents=list('uvwxyz'),train_contents=list('abcdef'),missing=[0,1])
    producer=dict(id='producer',kind='source',level='source',target='p',
                  validation_contents=list('uvwxyz'),missing=[0,1])
    candidate=dict(consumer_role_id='consumer',producer_role_id='producer',query_deployment='p',
                   validation_contents=list('uvwxyz'),expected_rows=24)
    _query_scope(role,producer,candidate)
    try:_query_scope(role,dict(producer,target='e'),candidate)
    except RuntimeError:wrong_target_rejected=True
    else:wrong_target_rejected=False
    z=pd.DataFrame([dict(scope_id='consumer',arm=a,visit_id='v',**dict(zip(LOGITS,range(6)))) for a in ARMS])
    y=pd.DataFrame([dict(scope_id='consumer',visit_id='v',content_id='u',label_id=LABELS[0],protocol='p',is_U=True)])
    result=_merge_truth(z,y)
    c.require(wrong_target_rejected and list(result)==RAW and len(result)==4,'same scope, no label during logit construction')
    return dict(passed=True,synthetic_only=True,role_scope_guard=True,wrong_target_rejected=True,
                exact_logit_label_identity_join=True,real_reads=0,new_inference=0)
