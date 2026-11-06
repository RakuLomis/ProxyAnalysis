"""GDA1 typed, source-only evaluation behind complete global barriers.

No outer scope, H observation, pre observation or historical score reader is
available. Model fitting and policy selection are deliberately absent.
"""
from __future__ import annotations
from copy import deepcopy
from io import BytesIO
from pathlib import PurePosixPath
import hashlib
import json
import re
import common as c

FULL=c.OUT/'full'
POS=['Z167-POS_x%03d'%j for j in range(167)]
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
FAMILIES=('CE','GP','GG','XI','GS')
PSIS=(-1,0,1)
PHYSICAL=('uniform',)+tuple(f+'-psi'+str(p) for f in FAMILIES for p in (-1,1))+('S4',)
LOGICAL=tuple(f+'-psi'+str(p) for f in FAMILIES for p in PSIS)+('S4',)
FORBIDDEN={'label_id','label','truth','true_class','y','is_U','content_id'}
MODEL_FIELDS=('scope_id','arm','path','sha256','metadata_path','metadata_sha256')


def canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,
              'exact evaluation path spelling')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and str(p)==name and not any(k in ('','.','..') for k in name.split('/')),
              'evaluation path traversal/alias rejected')
    return name


def _source(cfg):
    scopes=cfg['source_tasks'];registry={s['id']:s for s in scopes}
    c.require(len(scopes)==len(registry)==120 and all(s['level']=='source' and s['id'].startswith('source/') for s in scopes),
              'exact120 source evaluation scopes')
    c.require(tuple(cfg['labels'])==LABELS,'fixed six-class label order')
    return registry


def build(cfg):
    """Project authenticated original metadata only, never held payloads."""
    registry=_source(cfg);out=deepcopy(cfg);parent=cfg['inherited_training_contract']
    c.require(cfg['fixed'].get(parent['path'])==parent['sha256'],'source contract provenance already authenticated')
    old=c.auth_json(c.ROOT/parent['path'],parent['sha256'],'source-only future evaluation registration')
    original={s['id']:s for s in old['scopes'] if s['level']=='source'}
    c.require(set(original)==set(registry),'same120 original source evaluation definitions')
    entries={};fixed={}
    for sid,s in registry.items():
        c.guard();c.require(all(original[sid].get(k)==v for k,v in s.items()),'unchanged projected source scope')
        entries[sid]={}
        for kind in ('post','label'):
            d=deepcopy(old['evaluation_entries'][sid][kind])
            for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                canonical(d[pk]);c.require(old['evaluation_fixed'].get(d[pk])==d[hk], 'source evaluation exact inherited hash')
                fixed[d[pk]]=d[hk]
            c.require(d['kind']=='source-query-'+kind,'source-only typed package, no H route')
            columns=[d['source_id']]+(POS if kind=='post' else ['content_id','label_id','protocol','is_U'])
            c.require(d['columns']==columns,'narrow original source schema')
            md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'source future evaluation sidecar metadata only')
            c.require(md['role_id']==sid and md['kind']==d['kind'] and md['rows']==24 and md['sha256']==d['sha256']
                      and set(columns)<=set(md['columns']),'source sidecar identity and24 rows')
            if kind=='post':c.require(not FORBIDDEN&set(md['columns']),'post metadata physically excludes labels')
            d['ancestor_contract']=deepcopy(parent);entries[sid][kind]=d
    out.update(evaluation_entries=entries,evaluation_fixed=fixed,
        META_post_allowed='after_all1920_logical_source_models_sealed',
        META_label_allowed='after_all46080_logical_source_predictions_sealed',
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False,source_only_evaluation=True,
        legacy_prediction_reuse=dict(reused=False,source_endpoint_parameters_compatible=True,
            reason='Current recovery grants accepted source model references but no closed per-prediction input/coordinate equivalence certificate; replay same frozen classifiers after the source post barrier, without opening old predictions or scores.',
            extra_frozen_inference_rows_vs_reuse_estimate=8640,new_LR_fits=0))
    c.event(operation='GDA1_source_eval_metadata_registered',source_scopes=120,post_payload_reads=0,label_payload_reads=0,H_reads=0,
            source_only=True,old_prediction_payload_reads=0,old_scored_reads=0)
    return out


def _identity(frame,expected,rows):
    required={'scope_id','arm','visit_id'}
    c.require(required<=set(frame) and len(frame)==rows and not frame[list(required)].isna().any().any()
              and not frame.duplicated(['scope_id','arm','visit_id']).any()
              and set(frame[['scope_id','arm']].itertuples(index=False,name=None))==expected
              and frame.groupby(['scope_id','arm']).size().eq(24).all(),'complete unique source prediction grid')
    visits={}
    for sid,part in frame.groupby('scope_id',sort=False):
        ids=set(part.visit_id.astype(str));c.require(len(ids)==24 and all(ids),'twenty-four unique query visits')
        c.require(all(set(p.visit_id.astype(str))==ids for _,p in part.groupby('arm',sort=False)),'same scope visits across all arms')
        visits[sid]=ids
    return visits


class Barriers:
    def __init__(self,cfg):
        self.scopes=_source(cfg)
        self.expected={(sid,a) for sid in self.scopes for a in LOGICAL}
        self.physical={(sid,a) for sid in self.scopes for a in PHYSICAL}
        self.models=False;self.predictions=False;self.visits={}
    def seal_models(self,entries):
        entries=list(entries);keys={(e['scope_id'],e['arm']) for e in entries}
        c.require(len(entries)==len(keys)==1440 and keys==self.physical
                  and all(e['accepted'] and e['risk_audit']['accepted'] for e in entries),'all1440 physical source model definitions')
        self.models=True
    def allow_post(self):c.require(self.models,'source post locked before all models')
    def seal_predictions(self,frame):
        self.allow_post();self.visits=_identity(frame,self.expected,46080);self.predictions=True
    def allow_labels(self):c.require(self.models and self.predictions,'source labels locked before all predictions')


class EvaluationReader:
    def __init__(self,cfg,barriers):
        c.require(cfg.get('full_source_authorized') is True and cfg.get('actual_H_allowed') is False
                  and cfg.get('source_query_pre_allowed') is False and cfg.get('target_U_training_numeric_allowed') is False,
                  'explicit source-only full authorization')
        self.cfg=cfg;self.scopes=_source(cfg);self.entries=deepcopy(cfg['evaluation_entries']);self.barriers=barriers
        c.require(set(self.entries)==set(self.scopes),'closed source-only typed query capability')
        contract=c.read(FULL/'contract.json')
        c.require(contract.get('full_source_authorized') is True and contract['evaluation_entries']==self.entries,
                  'evaluation capability equals frozen full-source contract')
    def _scope(self,scope):
        sid=scope if isinstance(scope,str) else scope['id']
        c.require(sid in self.scopes and (isinstance(scope,str) or scope==self.scopes[sid]),'exact registered source scope before open')
        return sid,self.scopes[sid]
    def _table(self,scope,kind):
        import pyarrow.dataset as ds
        sid,s=self._scope(scope)
        if kind=='post':self.barriers.allow_post()
        else:self.barriers.allow_labels()
        d=self.entries[sid][kind]
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
            canonical(d[pk]);c.require(self.cfg['evaluation_fixed'].get(d[pk])==d[hk],'registered evaluation operation before hash/open')
        c.require(d['kind']=='source-query-'+kind,'no H or pre kind capability')
        md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'gated source evaluation sidecar')
        c.require(md['role_id']==sid and md['kind']==d['kind'] and md['rows']==24 and md['sha256']==d['sha256']
                  and set(d['columns'])<=set(md['columns']),'gated source producer unchanged')
        path=c.checked(c.ROOT/d['path'],d['sha256'],'authorized source '+kind+' after global gate')
        dataset=ds.dataset(str(path),format='parquet')
        c.require(dataset.count_rows()==24 and set(d['columns'])<=set(dataset.schema.names),'exact24-row source partition')
        if kind=='post':
            c.require(not FORBIDDEN&set(md['columns']) and not FORBIDDEN&set(dataset.schema.names),'post physical schema contains no truth')
            predicate=ds.field(d['source_id']).is_valid()
        else:predicate=ds.field('content_id').isin(s['validation_contents'])&(ds.field('protocol')==s['query_deployment'])
        c.guard();frame=dataset.to_table(columns=d['columns'],filter=predicate).to_pandas();c.guard()
        if d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
        c.event(operation='GDA1_source_query_'+kind,scope_id=sid,path=d['path'],sha256=d['sha256'],columns=d['columns'],rows=len(frame),
                numerical=True,data_scope='META-'+kind,global_models_sealed=self.barriers.models,
                global_predictions_sealed=self.barriers.predictions,filtered_before_materialization=True,
                query_pre_reads=0,H_reads=0,target_U_training_numeric_reads=0)
        return sid,s,frame
    def post(self,scope):
        import numpy as np
        import torch
        sid,s,frame=self._table(scope,'post')
        c.require(list(frame)==['visit_id']+POS and len(frame)==24 and frame.visit_id.is_unique
                  and not frame.isna().any().any() and np.isfinite(frame[POS].to_numpy(float)).all(),'strict raw167 post input')
        c.require(torch.cuda.is_available(),'CUDA64 source inference required')
        return dict(x=torch.tensor(frame[POS].to_numpy(dtype=np.float64),device='cuda',dtype=torch.float64),visit_ids=frame.visit_id.astype(str).tolist())
    def labels(self,scope,visits):
        import numpy as np
        sid,s=self._scope(scope);self.barriers.allow_labels()
        c.require(len(visits)==len(set(visits))==24 and set(visits)==self.barriers.visits[sid],'labels bind sealed prediction identities')
        sid,s,frame=self._table(scope,'label');frame=frame[['visit_id','content_id','label_id','protocol','is_U']]
        y=frame.label_id.map(dict(zip(self.cfg['labels'],range(6))))
        c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any()
                  and set(frame.visit_id.astype(str))==set(visits) and set(frame.content_id)==set(s['validation_contents'])
                  and set(frame.content_id).isdisjoint(s['train_contents']) and set(frame.protocol)=={s['query_deployment']}
                  and y.notna().all() and frame.groupby('label_id').size().eq(4).all()
                  and frame.groupby('content_id').size().eq(4).all() and int(frame.is_U.sum())==8
                  and np.array_equal(frame.is_U.to_numpy(bool),np.isin(y.to_numpy(int),s['missing'])),
                  'complete six-class source query labels and held content split')
        return frame


def _save(path,frame):
    stream=BytesIO();frame.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())


def frame_signature(frame):
    import pandas as pd
    h=hashlib.sha256(c.data_bytes(dict(columns=list(frame),dtypes=[str(x) for x in frame.dtypes])))
    h.update(pd.util.hash_pandas_object(frame,index=False).to_numpy().tobytes());return h.hexdigest()


def _entries_key(entries):return {tuple(e[k] for k in MODEL_FIELDS) for e in entries}


def _model_gate(cfg,entries=None):
    barriers=Barriers(cfg);marker=FULL/'meta/models-complete.json';registry_path=FULL/'meta/endpoint-registry.json'
    if entries is None:
        c.require(c.fs(marker).exists(),'all-source model seal required before evaluation')
        old=c.read(marker);d=old['endpoint_registry']
        c.require(d['path']==c.rel(registry_path) and old['files'].get(d['path'])==d['sha256'],'direct model registry binding')
        entries=c.auth_json(registry_path,d['sha256'],'globally sealed source endpoint registry')['endpoints']
    entries=list(entries);barriers.seal_models(entries)
    allowed={c.rel(FULL/'contract.json'),c.rel(registry_path)}
    for e in entries:
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
            canonical(e[pk]);name=e[pk]
            if not (c.ROOT/name).absolute().is_relative_to(c.OUT):
                c.require(cfg['fixed'].get(name)==e[hk],'historical model is an exact registered source reference')
            else:c.require('/scopes/'+e['scope_id']+'/' in name,'own model belongs to same source scope')
            allowed.add(name)
    coords=cfg.get('coordinate_descriptors',{})
    c.require(set(coords)==set(barriers.scopes),'all120 source coordinate certificates')
    for sid,d in coords.items():
        for pk in ('path','complete'):
            canonical(d[pk]);c.require((c.ROOT/d[pk]).absolute().is_relative_to(c.OUT),'own source coordinate capability')
            allowed.add(d[pk])
    if not c.fs(marker).exists():
        c.immutable(registry_path,dict(endpoints=entries))
        files=[FULL/'contract.json',registry_path]
        for e in entries:
            for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                c.checked(c.ROOT/e[pk],e[hk],'all-source accepted classifier before global gate');files.append(c.ROOT/e[pk])
        for d in coords.values():
            c.checked(c.ROOT/d['path'],d['sha256'],'sealed source coordinates')
            c.checked(c.ROOT/d['complete'],d['complete_sha256'],'coordinate certificate')
            files.extend([c.ROOT/d['path'],c.ROOT/d['complete']])
        c.seal(marker,files,models=1920,physical_models=1440,source_scopes=120,
               contract_sha256=c.sha(FULL/'contract.json'),source_only=True,
               endpoint_registry=dict(path=c.rel(registry_path),sha256=c.sha(registry_path)),H_reads=0)
    receipt=c.read(marker)
    c.require(receipt.get('passed') is True and receipt.get('models')==1920 and receipt.get('physical_models')==1440
              and receipt.get('source_only') is True and receipt.get('contract_sha256')==c.sha(FULL/'contract.json'),'current full-source model barrier')
    c.require(set(receipt['files'])==allowed,'model receipt only grants exact selected source members')
    for name,h in receipt['files'].items():c.checked(c.ROOT/name,h,'globally sealed source model member')
    saved=c.read(registry_path)['endpoints'];c.require(len(saved)==1440 and _entries_key(saved)==_entries_key(entries),'same global source model registry')
    for e in entries:
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
            c.require(receipt['files'].get(e[pk])==e[hk],'accepted classifier directly bound by global model gate')
    return receipt,entries,barriers


def _coordinates(scope,cfg,models):
    import torch
    d=cfg['coordinate_descriptors'][scope['id']]
    c.require(models['files'].get(d['complete'])==d['complete_sha256'] and models['files'].get(d['path'])==d['sha256'],
              'coordinate certificate directly bound by global model gate')
    cert=c.auth_json(c.ROOT/d['complete'],d['complete_sha256'],'source coordinate certificate')
    c.require(cert['passed'] and cert['files'].get(d['path'])==d['sha256'],'direct source coordinate member')
    value=torch.load(c.checked(c.ROOT/d['path'],d['sha256'],'frozen source inference coordinate'),map_location='cuda',weights_only=True)
    c.require(value['mu'].shape==value['scale'].shape==(167,) and value['mu'].dtype==value['scale'].dtype==torch.float64
              and value['mu'].is_cuda and value['scale'].is_cuda and bool(torch.isfinite(value['mu']).all())
              and bool(torch.isfinite(value['scale']).all()) and bool((value['scale']>0).all()),'frozen CUDA64 source coordinate')
    c.event(operation='GDA1_inference_coordinate',scope_id=scope['id'],path=d['path'],numerical=True,data_scope='model-parameters',H_reads=0)
    return value


def infer_all(cfg,entries=None):
    import numpy as np
    import pandas as pd
    import torch
    models,entries,barriers=_model_gate(cfg,entries);reader=EvaluationReader(cfg,barriers)
    marker=FULL/'meta/predictions-complete.json';parts=[];files=[];actual_forward_rows=0
    if c.fs(marker).exists():
        r=c.read(marker);c.require(r['passed'] and r['rows']==46080 and r['labels_read'] is False
            and r['models_complete_sha256']==c.sha(FULL/'meta/models-complete.json'),'compatible own source predictions')
        for name in r['prediction_files']:
            canonical(name);c.require(name.startswith(c.rel(FULL/'meta/predictions')+'/') and name in r['files'],'own prediction member')
            c.checked(c.ROOT/name,r['files'][name],'sealed own label-free source prediction')
            parts.append(pd.read_parquet(c.fs(c.ROOT/name)))
        frame=pd.concat(parts,ignore_index=True)
        c.require(not FORBIDDEN&set(frame) and frame_signature(frame)==r['prediction_frame_sha256'],'same owned prediction content')
        barriers.seal_predictions(frame);return frame
    c.immutable(FULL/'meta/prediction-reuse-policy.json',cfg['legacy_prediction_reuse'])
    for index,scope in enumerate(cfg['source_tasks']):
        c.guard();sid=scope['id'];coordinate=_coordinates(scope,cfg,models);raw=reader.post(scope)
        x=(raw['x']-coordinate['mu'])/coordinate['scale'];visits=raw['visit_ids'];cache={};results={}
        source_entries=[e for e in entries if e['scope_id']==sid]
        for entry in source_entries:
            key=(entry['path'],entry['sha256'])
            if key not in cache:
                c.require(models['files'].get(entry['path'])==entry['sha256'],'inference parameter global membership')
                path=c.checked(c.ROOT/entry['path'],entry['sha256'],'accepted frozen source classifier')
                side=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'accepted frozen source classifier metadata')
                c.require(side['optimizer']['accepted'],'accepted source optimizer before inference')
                state=torch.load(path,map_location='cuda',weights_only=True)
                for k in ('mu','scale'):
                    if k in state:c.require(torch.equal(state[k],coordinate[k]),'same coordinate for frozen model')
                w,b=state['weight'],state['bias']
                c.require(w.shape==(6,167) and b.shape==(6,) and w.dtype==b.dtype==torch.float64 and w.is_cuda and b.is_cuda,'CUDA64 six-class source LR')
                with torch.no_grad():z=x@w.T+b;lp=z.log_softmax(1);p=lp.exp();prediction=z.argmax(1)
                c.require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(lp).all()),'finite frozen source logits')
                cache[key]=(z.cpu().numpy(),lp.cpu().numpy(),p.cpu().numpy(),prediction.cpu().numpy())
                c.event(operation='GDA1_inference_classifier',scope_id=sid,arm=entry['arm'],path=entry['path'],numerical=True,data_scope='model-parameters',H_reads=0)
            results[entry['arm']]=cache[key]
        actual_forward_rows+=24*len(cache)
        frames=[]
        for arm in LOGICAL:
            if arm=='S4':family='S4';psi=0;physical='S4'
            else:
                match=re.fullmatch(r'(CE|GP|GG|XI|GS)-psi(-1|0|1)',arm);family=match[1];psi=int(match[2]);physical='uniform' if psi==0 else arm
            z,lp,p,pred=results[physical]
            row=dict(level='source',scope_id=sid,role_id=sid,arm=arm,family=family,psi=psi,visit_id=visits,
                query_deployment=scope['query_deployment'],role_target=scope['role_target'],excluded_deployment=scope['excluded_deployment'],
                group=scope['group'],outer=scope['outer'],inner_index=scope['inner_index'],prediction=pred,
                **{'score'+str(j):z[:,j] for j in range(6)},**{'logp'+str(j):lp[:,j] for j in range(6)},**{'p'+str(j):p[:,j] for j in range(6)})
            frames.append(pd.DataFrame(row))
        frame=pd.concat(frames,ignore_index=True);c.require(len(frame)==384 and not FORBIDDEN&set(frame),'sixteen label-free logical source arms')
        path=FULL/'meta/predictions'/sid/'predictions.parquet';_save(path,frame);parts.append(frame);files.append(path)
        if (index+1)%12==0:c.progress('GDA1-source-post-inference',scopes=index+1,total=120,logical_rows=(index+1)*384)
    frame=pd.concat(parts,ignore_index=True);barriers.seal_predictions(frame)
    c.seal(marker,[FULL/'meta/models-complete.json',FULL/'meta/prediction-reuse-policy.json',*files],models=1920,physical_models=1440,rows=46080,
        source_scopes=120,labels_read=False,H_reads=0,source_only=True,models_complete_sha256=c.sha(FULL/'meta/models-complete.json'),
        contract_sha256=c.sha(FULL/'contract.json'),prediction_files=[c.rel(p) for p in files],prediction_frame_sha256=frame_signature(frame),
        legacy_prediction_rows_reused=0,physical_frozen_inference_rows=actual_forward_rows,
        physical_model_definition_rows=34560,zero_direction_logical_alias_rows=11520,
        additional_parameter_alias_rows=34560-actual_forward_rows)
    return frame


def score_all(cfg,predframe=None):
    import numpy as np
    import pandas as pd
    _models,_entries,barriers=_model_gate(cfg)
    marker=FULL/'meta/predictions-complete.json';receipt=c.read(marker)
    c.require(receipt['passed'] and receipt['rows']==46080 and receipt['labels_read'] is False
        and receipt['models_complete_sha256']==c.sha(FULL/'meta/models-complete.json'),'all source predictions globally sealed before labels')
    if predframe is None:
        parts=[]
        for name in receipt['prediction_files']:
            canonical(name);c.require(name.startswith(c.rel(FULL/'meta/predictions')+'/'),'own source prediction path')
            c.checked(c.ROOT/name,receipt['files'][name],'own sealed source prediction')
            parts.append(pd.read_parquet(c.fs(c.ROOT/name)))
        predframe=pd.concat(parts,ignore_index=True)
    c.require(frame_signature(predframe)==receipt['prediction_frame_sha256'],'score consumes exact globally sealed source predictions')
    barriers.seal_predictions(predframe);barriers.allow_labels();done=FULL/'meta/scoring/complete.json'
    if c.fs(done).exists():
        old=c.read(done);path=FULL/'meta/scoring/scored.parquet'
        c.require(old['passed'] and old['rows']==46080 and old['predictions_complete_sha256']==c.sha(marker),'same source scoring seal')
        c.checked(path,old['files'][c.rel(path)],'own existing frozen source score')
        frame=pd.read_parquet(c.fs(path));c.require(frame_signature(frame)==old['scored_frame_sha256'],'owned score frame identity');return frame
    reader=EvaluationReader(cfg,barriers);parts=[]
    for scope in cfg['source_tasks']:
        frame=reader.labels(scope,sorted(barriers.visits[scope['id']])).copy();frame['scope_id']=scope['id'];parts.append(frame)
    truth=pd.concat(parts,ignore_index=True);c.require(len(truth)==2880 and not truth.duplicated(['scope_id','visit_id']).any(),'complete source labels')
    scored=predframe.merge(truth,on=['scope_id','visit_id'],how='left',validate='many_to_one')
    c.require(len(scored)==46080 and scored.label_id.notna().all(),'all logical source predictions labeled after seal')
    y=scored.label_id.map(dict(zip(cfg['labels'],range(6)))).to_numpy(int);ix=np.arange(len(scored))
    z=scored[['score'+str(j) for j in range(6)]].to_numpy(float);lp=scored[['logp'+str(j) for j in range(6)]].to_numpy(float);p=scored[['p'+str(j) for j in range(6)]].to_numpy(float)
    other=z.copy();other[ix,y]=-np.inf;competitor=other.argmax(1);sort=np.sort(z,axis=1)
    scored['true_class']=y;scored['truth']=y;scored['correct']=scored.prediction.to_numpy(int)==y
    scored['CE']=-lp[ix,y];scored['Brier']=((p-np.eye(6)[y])**2).sum(1)
    scored['confidence']=p.max(1);scored['true_probability']=p[ix,y];scored['true_margin']=z[ix,y]-z[ix,competitor]
    scored['top_two_margin']=sort[:,-1]-sort[:,-2];scored['entropy']=-(p*lp).sum(1)
    scopes=_source(cfg);scored['predicted_U']=[int(a) in scopes[sid]['missing'] for sid,a in zip(scored.scope_id,scored.prediction)]
    c.require(np.isfinite(scored[['CE','Brier','confidence','true_margin']].to_numpy(float)).all(),'finite source losses/margins')
    c.require(scored.content_id.nunique()==18 and scored.visit_id.nunique()==288,'18 contents/288 unique source query visits, not logical rows')
    path=FULL/'meta/scoring/scored.parquet';_save(path,scored)
    c.seal(done,[path,marker],rows=46080,source_only=True,labels_after_all_predictions=True,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        predictions_complete_sha256=c.sha(marker),scored_frame_sha256=frame_signature(scored))
    return scored


def synthetic():
    """No-file barrier and identity rejection checks on artificial metadata."""
    import pandas as pd
    scopes=[dict(id='source/artificial/'+str(i),level='source') for i in range(120)]
    cfg=dict(source_tasks=scopes,labels=list(LABELS));b=Barriers(cfg);rejected=[]
    for name,fn in [('post-before-models',b.allow_post),('labels-before-predictions',b.allow_labels)]:
        try:fn()
        except RuntimeError:rejected.append(name)
        else:raise AssertionError(name+' unexpectedly allowed')
    entries=[dict(scope_id=sid,arm=arm,accepted=True,risk_audit=dict(accepted=True)) for sid,arm in b.physical]
    try:b.seal_models(entries[:-1])
    except RuntimeError:rejected.append('missing-model')
    else:raise AssertionError('missing model allowed')
    b.seal_models(entries);b.allow_post()
    try:b.allow_labels()
    except RuntimeError:rejected.append('labels-after-models-before-predictions')
    else:raise AssertionError('premature labels allowed')
    frame=pd.DataFrame([dict(scope_id=sid,arm=arm,visit_id='v'+str(i)) for sid,arm in b.expected for i in range(24)])
    b.seal_predictions(frame);b.allow_labels()
    try:b.seal_predictions(frame.iloc[:-1])
    except RuntimeError:rejected.append('missing-prediction')
    else:raise AssertionError('missing prediction allowed')
    for bad in ('../outside','F:/outside','outputs\\alias','/absolute','outputs//double'):
        try:canonical(bad)
        except RuntimeError:rejected.append('path-'+bad)
        else:raise AssertionError('path alias allowed')
    return dict(passed=True,artificial_only=True,logical_models=1920,physical_models=1440,prediction_rows=46080,rejected=rejected,
                actual_payload_reads=0,model_loads=0,new_training=0,query_reads=0,H_reads=0)
