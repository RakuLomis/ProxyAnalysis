"""NLS1 source-post and truth capabilities separated by global seals.

No training, kernel, generator, H or query-pre reader. Query-post opens only
after all840 parameter references are globally sealed. Labels and historical
scored predictions open only after all8640 new predictions are sealed.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import PurePosixPath
import common as c

POS=['Z167-POS_x%03d'%j for j in range(167)]
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
    'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback')
BASEARMS=('K00P','K11P','K11Pperm','S')
_STAGE=None
_MODEL=None
_PREDICTION=None
_COUNTERS=dict(source_query_post_reads=0,source_query_label_reads=0,historical_scored_prediction_decodes=0,
    H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_generation=0,new_model_fits=0)


def access_snapshot():return deepcopy(_COUNTERS)


def _canonical(name):
    c.require(isinstance(name,str) and name and ':' not in name and '\\' not in name,
        'canonical relative source evaluation capability')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and p.as_posix()==name and all(v not in ('.','..') for v in p.parts),
        'no escaped or aliased source evaluation capability')
    return name


def configure(stage):
    global _STAGE
    c.require(_STAGE is None,'source evaluation capability configured once')
    c.require(len(stage['roles'])==120 and len(stage['old_references'])==480
        and stage['cfg']['source_query_allowed'] is False
        and all(stage['cfg'][k] is False for k in ('actual_H_allowed','actual_H_pre_allowed',
            'source_query_pre_allowed','target_U_training_numeric_allowed')),
        'closed120 source evaluation metadata, no inherited unrestricted query reader')
    _STAGE=stage
    return dict(passed=True,source_scopes=120,post_requires_all_models=True,
        truth_and_old_predictions_require_all_new_predictions=True,H_reader=False,query_pre_reader=False)


def _scope(role):
    c.require(_STAGE is not None and role['kind']==role['level']=='source'
        and _STAGE['cfg']['scope_registry'].get(role['id'])==role,'exact original source role only')
    c.science_authorized();c.guard()


def _descriptor(value,path):
    c.require(isinstance(value,dict) and set(('path','sha256'))<=set(value)
        and _canonical(value['path'])==c.rel(path),'explicit same-namespace global barrier')
    c.checked(path,value['sha256'],'same committed source evaluation barrier')
    return value


def _models(barrier):
    global _MODEL
    path=c.OUT/'models-complete.json';_descriptor(barrier,path)
    if _MODEL is None:
        seal=c.verify_receipt(path)
        c.require(seal['passed'] and seal['source_only'] is True and seal['new_models']==360
            and seal['old_refs']==480 and seal['logical_endpoints']==840,
            'all360 new and480 old parameter references committed before query post')
        name=c.rel(c.OUT/'model-registry.json');c.require(name in seal['files'],'model registry directly bound')
        registry=c.auth_json(c.ROOT/name,seal['files'][name],'complete840 source model registry')
        endpoints=registry['endpoints'];c.require(len(endpoints)==840
            and len(registry['new_endpoints'])==360 and len(registry['old_references'])==480,
            'exact complete new and old source matrices')
        wanted={(r['id'],arm) for r in _STAGE['roles'] for arm in
            ('K00P_A0','K11P_A0','K11Pperm_A0','K00P_A1','K11P_A1','K11Pperm_A1','S')}
        c.require({(e['scope_id'],e['arm']) for e in endpoints}==wanted,
            'all120 source roles, exactly seven registered pipelines')
        for e in endpoints:
            for key in ('model','metadata'):
                d=e[key];c.require(seal['files'].get(_canonical(d['path']))==d['sha256'],
                    'global model barrier binds each exact endpoint member')
        _MODEL=dict(descriptor=deepcopy(barrier),value=seal)
    else:c.require(_MODEL['descriptor']==barrier,'immutable same global model barrier')
    return _MODEL


def _predictions(barrier):
    global _PREDICTION
    c.require(_STAGE is not None,'configured source evaluation metadata')
    path=c.OUT/'predictions-complete.json';_descriptor(barrier,path)
    if _PREDICTION is None:
        seal=c.verify_receipt(path)
        c.require(seal['passed'] and seal['new_prediction_rows']==8640 and seal['source_roles']==120
            and seal['labels_read'] is False,'all8640 new predictions sealed before any labels or old scored rows')
        modelpath=c.OUT/'models-complete.json';modelname=c.rel(modelpath)
        c.require(seal['files'].get(modelname)==seal['models_complete_sha256'],
            'prediction seal binds the complete parameter barrier')
        _models(dict(path=modelname,sha256=seal['models_complete_sha256']))
        newname=c.rel(c.OUT/'new-predictions.parquet')
        c.require(newname in seal['files'],'all new predictions directly committed')
        _PREDICTION=dict(descriptor=deepcopy(barrier),value=seal)
    else:c.require(_PREDICTION['descriptor']==barrier,'immutable same all-prediction barrier')
    return _PREDICTION


def _package(role,kind):
    d=deepcopy(_STAGE['cfg']['evaluation_entries'][role['id']][kind]);cfg=_STAGE['cfg']
    expected='source-query-'+('post' if kind=='post' else 'label')
    prefix='outputs/context-conditional-channel-20261019/run-01/packages/'+role['id']+'/'
    columns=[d['source_id']]+POS if kind=='post' else ['visit_id','content_id','label_id','protocol','is_U']
    c.require(d['path']==prefix+expected+'.parquet' and d['kind']==expected and d['level']=='source'
        and d['expected_rows']==24 and d['columns']==columns,'typed exact source query package')
    for key,hkey in (('path','sha256'),('metadata_path','metadata_sha256')):
        c.require(cfg['evaluation_fixed'].get(_canonical(d[key]))==d[hkey],
            'package authenticated by inherited original source metadata index')
    md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'original narrow source query producer')
    c.require(md['role_id']==role['id'] and md['kind']==d['kind'] and md['sha256']==d['sha256']
        and md['rows']==24,'same exact source query producer and member count')
    return d


def querypost(role,modelbarrier,coordinates=None):
    """Return24 post features and visit IDs, never labels or old predictions."""
    _scope(role);_models(modelbarrier);d=_package(role,'post')
    import pyarrow.dataset as ds
    import torch
    path=c.checked(c.ROOT/d['path'],d['sha256'],'source post only after complete model barrier')
    frame=ds.dataset(str(path),format='parquet').to_table(columns=d['columns']).to_pandas()
    if d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
    c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any(),
        'exact24 source query post observations, no truth projection')
    raw=torch.as_tensor(frame[POS].to_numpy(dtype='float64'),device='cuda',dtype=torch.float64)
    c.require(torch.isfinite(raw).all(),'finite CUDA64 source post values')
    x=None
    if coordinates is not None:
        mu,scale=coordinates['mu'],coordinates['scale']
        c.require(mu.shape==scale.shape==(167,) and mu.is_cuda and scale.is_cuda
            and mu.dtype==scale.dtype==torch.float64 and bool(torch.isfinite(mu).all())
            and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'original frozen source feature coordinates')
        x=(raw-mu)/scale
    _COUNTERS['source_query_post_reads']+=1
    c.event(operation='NLS1_source_query_post',role_id=role['id'],path=d['path'],sha256=d['sha256'],
        rows=24,labels_read=False,old_predictions_decoded=False,model_barrier=modelbarrier,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return dict(x=x,raw_post=raw,raw=raw,visit_ids=frame.visit_id.astype(str).tolist(),
        role=deepcopy(role),post_descriptor=d,labels_read=False)


def labels(role,predbarrier):
    _scope(role);_predictions(predbarrier);d=_package(role,'label')
    import pyarrow.dataset as ds
    path=c.checked(c.ROOT/d['path'],d['sha256'],'source query labels after all new predictions sealed')
    frame=ds.dataset(str(path),format='parquet').to_table(columns=d['columns']).to_pandas()
    c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any()
        and set(frame.content_id)==set(role['validation_contents'])
        and not set(frame.content_id)&set(role['train_contents'])
        and set(frame.protocol)=={role['query_deployment']},'whole held source content and actual pseudo-target identity')
    frame['true_class']=frame.label_id.map(dict(zip(LABELS,range(6))))
    c.require(frame.true_class.notna().all() and frame.is_U.astype(bool).sum()==8
        and ((frame.true_class.isin(role['missing']))==frame.is_U.astype(bool)).all(),
        'same six-class source labels and U8/C16 identity')
    _COUNTERS['source_query_label_reads']+=1
    c.event(operation='NLS1_source_query_label',role_id=role['id'],path=d['path'],sha256=d['sha256'],rows=24,
        all_new_predictions_sealed=True,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return frame


def old_predictions(predbarrier):
    c.require(_STAGE is not None,'configured source evaluation metadata');c.science_authorized();c.guard()
    _predictions(predbarrier)
    catalog=_STAGE['catalog'];d=catalog['scored_predictions'];producer=catalog['previous_evaluation']
    receipt=c.auth_json(c.ROOT/producer['path'],producer['sha256'],'original completed KTA1 scored prediction producer')
    c.require(receipt['passed'] and receipt['files'].get(_canonical(d['path']))==d['sha256'],
        'old scored rows directly bound by original producer, no new self whitelist')
    import pyarrow.dataset as ds
    path=c.checked(c.ROOT/d['path'],d['sha256'],'historical scored source predictions after all new predictions sealed')
    ids=[r['id'] for r in _STAGE['roles']]
    frame=ds.dataset(str(path),format='parquet').to_table(filter=ds.field('scope_id').isin(ids)
        & ds.field('arm').isin(BASEARMS)).to_pandas()
    c.require(len(frame)==11520 and not frame.duplicated(['scope_id','arm','visit_id']).any()
        and set(frame.scope_id)==set(ids) and set(frame.arm)==set(BASEARMS)
        and frame.groupby(['scope_id','arm']).size().eq(24).all(),'same four baseline arms and120x24 source queries')
    frame['kernel']=frame.arm
    frame['arm']=frame.arm.map({a:a+'_A0' for a in BASEARMS if a!='S'}|{'S':'S'})
    _COUNTERS['historical_scored_prediction_decodes']+=1
    c.event(operation='NLS1_old_scored_source_reuse',path=d['path'],sha256=d['sha256'],rows=11520,
        all_new_predictions_sealed=True,new_model_inference=False,H_reads=0,query_pre_reads=0,
        target_U_training_numeric_reads=0)
    return frame


def engineering():
    rejected=0
    for name in ('../escape','/absolute','F:/drive','bad\\alias'):
        try:_canonical(name)
        except RuntimeError:rejected+=1
    c.require(rejected==4,'narrow source evaluation rejects noncanonical capabilities')
    return dict(passed=True,synthetic_only=True,path_rejections=4,
        model_count_required=840,new_models_required=360,old_models_required=480,
        predictions_required_before_truth=8640,source_roles_required=120,feature_reads=0,
        label_reads=0,old_scored_decodes=0,query_pre_reader=False,H_reader=False)
