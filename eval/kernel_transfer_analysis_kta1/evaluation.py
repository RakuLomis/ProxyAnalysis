"""KTA1 source-post evaluation behind global model and prediction barriers.

No pre/H/target-U reader, training, calibration, selection, or historical
prediction reader exists here. Source-query producer metadata is inherited
from the already certified MFP -> MUR -> CC1 provenance chain.
"""
from __future__ import annotations
from collections import Counter
from copy import deepcopy
from io import BytesIO
import hashlib
import math
from pathlib import PurePosixPath
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import common as c

ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
NEW=('K10P','K01P','K11P','K11G','K11Pperm')
REFERENCES=('K00P','S','Raw','K11G','K11Pperm')
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
POS=['Z167-POS_x%03d'%j for j in range(167)]
LOGITS=['logit_%d'%j for j in range(6)]
PROBS=['prob_%d'%j for j in range(6)]
FORBIDDEN_POST={'label_id','label','truth','true_class','y','is_U','content_id'}
BOOTSTRAP_SEED=2026110207
DRAWS=10000
COUNTERS=dict(post_package_reads=0,label_package_reads=0,query_pre_reads=0,H_reads=0,target_U_training_numeric_reads=0)
METRICS=('F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'accuracy_U','accuracy_C','accuracy_all')


def canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical source-query path')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and str(p)==name and all(k not in ('','.','..') for k in name.split('/')),
        'no query path aliases/traversal')
    return name


def _scopes(cfg):
    values=cfg['source_tasks'];registry={s['id']:s for s in values}
    c.require(len(registry)==len(values)==120 and tuple(cfg['labels'])==LABELS,'closed120 source/equal-six labels')
    for s in values:
        c.require(s['level']==s['kind']=='source' and s['id'].startswith('source/')
            and s['target']==s['query_deployment'] and len(s['validation_contents'])==6
            and not set(s['validation_contents'])&set(s['train_contents'])
            and not set(s['validation_contents'])&set(s['C_contents'])
            and s['target'] not in s['sources'] and s['excluded_deployment'] not in [s['target'],*s['sources']],
            'global content holdout and source deployment scope')
    return registry


def build_capability(cfg):
    """Return metadata-only query fields for the new immutable full contract."""
    registry=_scopes(cfg);records=[];cache={}
    def meta(name,digest,ancestry):
        canonical(name);c.require(name.endswith('.json'),'query capability authenticates metadata only')
        key=(name,digest)
        if key not in cache:
            cache[key]=c.auth_json(c.ROOT/name,digest,'KTA1 source-query inherited metadata')
            c.event(operation='KTA1_source_query_metadata',path=name,sha256=digest,ancestry=ancestry,
                numerical=False,payload_reads=0,H_reads=0,query_pre_reads=0)
        records.append(dict(path=name,sha256=digest,ancestry=ancestry,payload_decoded=False));return cache[key]
    # This path and digest were authenticated by KTA1 P0, not observed from a payload.
    mfp='outputs/material-local-readout-mfp1/run-03/inventory.json'
    c.require(mfp in cfg['fixed'],'original source-only MFP inventory is already certified')
    inherited=meta(mfp,cfg['fixed'][mfp],dict(parent='KTA1 authenticated inventory',field='fixed'))
    ancestor=deepcopy(inherited['inherited_training_contract'])
    c.require(inherited['fixed'].get(ancestor['path'])==ancestor['sha256'],'MFP directly authorizes MUR training contract')
    old=meta(ancestor['path'],ancestor['sha256'],dict(parent=mfp,field='inherited_training_contract'))
    original={s['id']:s for s in old['scopes'] if s.get('level')=='source'}
    c.require(set(original)==set(registry),'same120 original source-query scopes')
    entries={};fixed={}
    for sid,scope in registry.items():
        c.guard();entries[sid]={}
        for k in ('target','sources','C_contents','U_contents','train_contents','validation_contents','missing'):
            c.require(original[sid][k]==scope[k],'unchanged source scope '+k)
        for kind in ('post','label'):
            d=deepcopy(old['evaluation_entries'][sid][kind]);prefix='outputs/context-conditional-channel-20261019/run-01/packages/'+sid+'/'
            c.require(d['kind']=='source-query-'+kind and d['level']=='source' and d['expected_rows']==24
                and d['path']==prefix+'source-query-'+kind+'.parquet'
                and d['metadata_path']==prefix+'source-query-'+kind+'.package.json','typed CC1 source-query partition only')
            for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                canonical(d[pk]);c.require(old['evaluation_fixed'].get(d[pk])==d[hk],'inherited fixed source-query SHA')
                c.require(d[pk] not in fixed or fixed[d[pk]]==d[hk],'consistent source query digest');fixed[d[pk]]=d[hk]
            resource=meta(d['parent_resource'],d['parent_resource_sha256'],
                dict(parent=ancestor['path'],field='evaluation_entries/'+sid+'/'+kind+'/parent_resource'))
            producer=resource['query_entries'][sid][kind]
            columns=[d['source_id']]+(POS if kind=='post' else ['content_id','label_id','protocol','is_U'])
            c.require(producer['rows']==24 and producer['payload']['capability']==kind
                and producer['payload']['numerical'] is True and producer['metadata']['numerical'] is False
                and producer['payload']['path']==d['path'] and producer['payload']['sha256']==d['sha256']
                and producer['metadata']['path']==d['metadata_path'] and producer['metadata']['sha256']==d['metadata_sha256']
                and producer['columns']==d['columns']==columns,'direct producer package binding')
            md=meta(d['metadata_path'],d['metadata_sha256'],dict(parent=d['parent_resource'],field='query_entries/'+sid+'/'+kind+'/metadata'))
            c.require(md['role_id']==sid and md['kind']==d['kind'] and md['rows']==24
                and md['sha256']==d['sha256'] and set(columns)<=set(md['columns']),'source-query sidecar identity')
            if kind=='post':c.require(not FORBIDDEN_POST&set(md['columns']),'post physically excludes labels/content')
            d['ancestor_contract']=ancestor;entries[sid][kind]=d
    return dict(evaluation_entries=entries,evaluation_fixed=fixed,evaluation_authority_inventory=records,
        source_query_metadata_audit=dict(passed=True,source_scopes=120,packages=240,payload_reads=0,
            H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0),
        source_evaluation_policy=dict(arms=list(ARMS),post_after_models=1080,label_after_predictions=25920,
            bootstrap_seed=BOOTSTRAP_SEED,draws=DRAWS,independent_contents=18,independent_visits=288,
            primary_aggregation='pool full-six confusion within query-deployment x mask; equal12cells',
            secondary_aggregation='pool2inner per policy-group x mask;equal60cells;historical comparison only',
            family_comparisons=5,individual_coverage=.99,source_only=True))


def signature(frame):
    h=hashlib.sha256(c.data_bytes(dict(columns=list(frame),dtypes=[str(v) for v in frame.dtypes])))
    h.update(pd.util.hash_pandas_object(frame,index=False).to_numpy().tobytes());return h.hexdigest()


class Barriers:
    def __init__(self,cfg,*,synthetic=False):
        self.cfg=cfg;self.scopes=_scopes(cfg);self.synthetic=synthetic
        self.expected={(sid,arm) for sid in self.scopes for arm in ARMS}
        self.models=False;self.predictions=False;self.model_descriptor=None;self.prediction_descriptor=None;self.visits={}
    def seal_models(self,entries,descriptor=None):
        keys=[(e['scope_id'],e['arm']) for e in entries]
        c.require(len(keys)==len(set(keys))==1080 and set(keys)==self.expected,'all1080 exact source endpoints before query')
        c.require(all(e.get('accepted') is True and e.get('risk_audit',{}).get('accepted') is True for e in entries),
            'all source classifiers satisfy original numerical gates')
        if not self.synthetic:
            c.require(isinstance(descriptor,dict) and {'path','sha256'}<=set(descriptor),'explicit global source model barrier')
            path=canonical(descriptor['path']);c.require(path.startswith(c.rel(c.OUT)+'/'),'new owned full-source model barrier')
            md=c.auth_json(c.ROOT/path,descriptor['sha256'],'global KTA1 source models')
            c.require(md.get('passed') is True and md.get('source_only') is True
                and md.get('contract_sha256')==c.sha(c.OUT/'contract.json'),'source-only model barrier contract')
            candidates=[name for name in md['files'] if PurePosixPath(name).name=='endpoint-registry.json']
            c.require(len(candidates)==1,'global source seal directly binds one endpoint registry')
            registered=c.auth_json(c.ROOT/candidates[0],md['files'][candidates[0]],'sealed1080 source endpoint registry')['endpoints']
            key=lambda e:(e['scope_id'],e['arm'],e['path'],e['sha256'],e['metadata_path'],e['metadata_sha256'])
            c.require({key(e) for e in registered}=={key(e) for e in entries} and len(registered)==1080,'same global endpoint registry')
            for e in entries:
                for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                    name=canonical(e[pk]);c.require(md['files'].get(name)==e[hk],'parameter and sidecar directly bound by model seal')
                    c.checked(c.ROOT/name,e[hk],'opaque sealed source endpoint')
            self.model_descriptor=deepcopy(descriptor)
        else:self.model_descriptor=dict(path='synthetic/model.json',sha256='0'*64)
        self.models=True
    def allow_post(self):c.require(self.models,'source post locked until all1080 models sealed')
    def seal_predictions(self,frame,descriptor=None):
        self.allow_post();identity=['scope_id','arm','visit_id']
        c.require(set(identity+LOGITS)==set(frame) and not frame.isna().any().any()
            and len(frame)==25920 and not frame.duplicated(identity).any(),'all25920 label-free predictions')
        c.require(set(frame[['scope_id','arm']].itertuples(index=False,name=None))==self.expected
            and frame.groupby(['scope_id','arm']).size().eq(24).all(),'24 visits for every source model')
        for sid,part in frame.groupby('scope_id',sort=False):
            visits=set(part.visit_id.astype(str));c.require(len(visits)==24
                and all(set(v.visit_id.astype(str))==visits for _,v in part.groupby('arm',sort=False)),
                'same24 query visits across all nine classifiers')
            self.visits[sid]=visits
        if not self.synthetic:
            md=c.auth_json(c.ROOT/canonical(descriptor['path']),descriptor['sha256'],'global KTA1 source predictions')
            c.require(md['passed'] is True and md['labels_read'] is False and md['rows']==25920
                and md['prediction_frame_sha256']==signature(frame)
                and md['models_complete_sha256']==self.model_descriptor['sha256']
                and md['files'].get(self.model_descriptor['path'])==self.model_descriptor['sha256'],
                'model-bound global prediction identity before truth')
            self.prediction_descriptor=deepcopy(descriptor)
        else:self.prediction_descriptor=dict(path='synthetic/prediction.json',sha256='1'*64)
        self.predictions=True
    def allow_labels(self):c.require(self.models and self.predictions,'source labels locked until all25920 predictions sealed')


class Reader:
    def __init__(self,cfg,barrier):
        self.cfg=cfg;self.barrier=barrier;self.scopes=_scopes(cfg)
        c.require(not barrier.synthetic and cfg.get('actual_H_allowed') is False
            and cfg.get('actual_H_pre_allowed') is False and cfg.get('source_query_pre_allowed') is False
            and cfg.get('target_U_training_numeric_allowed') is False,'source post/label only authority')
        contract=c.read(c.OUT/'contract.json')
        c.require(contract.get('evaluation_entries')==cfg['evaluation_entries']
            and contract.get('evaluation_fixed')==cfg['evaluation_fixed'],'query capabilities frozen before training')
    def table(self,sid,kind):
        c.require(kind in ('post','label') and sid in self.scopes,'registered source post/label operation')
        if kind=='post':self.barrier.allow_post()
        else:self.barrier.allow_labels()
        d=self.cfg['evaluation_entries'][sid][kind];scope=self.scopes[sid]
        prefix='outputs/context-conditional-channel-20261019/run-01/packages/'+sid+'/'
        c.require(d['path']==prefix+'source-query-'+kind+'.parquet' and d['kind']=='source-query-'+kind
            and d['level']=='source','no H/pre/target-U sibling')
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
            canonical(d[pk]);c.require(self.cfg['evaluation_fixed'].get(d[pk])==d[hk],'frozen exact query capability')
        md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'source query sidecar')
        c.require(md['role_id']==sid and md['kind']==d['kind'] and md['sha256']==d['sha256'] and md['rows']==24,'query producer identity')
        import pyarrow.dataset as ds
        source=c.checked(c.ROOT/d['path'],d['sha256'],'source '+kind+' after global seal')
        dataset=ds.dataset(str(source),format='parquet')
        c.require(dataset.count_rows()==24 and set(d['columns'])<=set(dataset.schema.names),'narrow24-row query package')
        if kind=='post':
            c.require(d['columns']==[d['source_id']]+POS and not FORBIDDEN_POST&set(dataset.schema.names),'physical post-only input')
            predicate=ds.field(d['source_id']).is_valid()
        else:
            c.require(d['columns']==[d['source_id'],'content_id','label_id','protocol','is_U'],'score-only labels')
            predicate=ds.field('content_id').isin(scope['validation_contents'])&(ds.field('protocol')==scope['query_deployment'])
        c.guard();frame=dataset.to_table(columns=d['columns'],filter=predicate).to_pandas();c.guard()
        if d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
        c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any(),'complete unique query visit projection')
        COUNTERS[kind+'_package_reads']+=1
        c.event(operation='KTA1_source_query_'+kind,scope_id=sid,path=d['path'],sha256=d['sha256'],
            rows=24,columns=d['columns'],models_sealed=self.barrier.models,predictions_sealed=self.barrier.predictions,
            numerical=True,filtered_before_numeric=True,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        return frame
    def post(self,sid):
        import torch
        frame=self.table(sid,'post');a=frame[POS].to_numpy(dtype=np.float64)
        c.require(np.isfinite(a).all() and torch.cuda.is_available(),'finite raw167, CUDA inference')
        return torch.as_tensor(a,device='cuda',dtype=torch.float64),frame.visit_id.astype(str).tolist()
    def labels(self,sid,visits):
        self.barrier.allow_labels();frame=self.table(sid,'label');scope=self.scopes[sid]
        frame.visit_id=frame.visit_id.astype(str);y=frame.label_id.map(dict(zip(LABELS,range(6))))
        c.require(set(visits)==self.barrier.visits[sid]==set(frame.visit_id) and y.notna().all()
            and set(frame.content_id)==set(scope['validation_contents']) and not set(frame.content_id)&set(scope['train_contents'])
            and set(frame.protocol)=={scope['query_deployment']} and frame.groupby('content_id').size().eq(4).all()
            and frame.groupby('label_id').size().eq(4).all() and np.array_equal(frame.is_U.to_numpy(bool),np.isin(y,scope['missing'])),
            'six globally held contents/four repeats and correct source mask')
        return frame.set_index('visit_id').loc[visits].reset_index()


def _parquet(path,frame):
    c.require(not c.fs(path).exists(),'new owned evaluation partition only')
    stream=BytesIO();pq.write_table(pa.Table.from_pandas(frame,preserve_index=False),stream,compression='zstd');c.atomic(path,stream.getvalue())


def _array(path,value):
    stream=BytesIO();np.save(stream,np.asarray(value),allow_pickle=False);c.atomic(path,stream.getvalue())


def _stage_progress(stage,done,total):
    c.require(0<=done<=total and total>0,'explicit evaluation progress fraction')
    if stage=='source-query-post-prediction':value=120*done/total
    elif stage=='source-query-label-score':value=120+120*done/total
    elif stage=='source-evaluation-complete':
        c.require(done==total,'evaluation closeout is complete');value=360
    else:raise RuntimeError('KTA1 unknown source evaluation progress stage '+str(stage))
    return 'evaluation_closeout',int(value),360


def _progress(stage,done,total,elapsed=0.):
    c.guard()
    budget_stage,budget_done,budget_total=_stage_progress(stage,done,total)
    if hasattr(c._clock,'update'):c._clock.update(budget_stage,budget_done,budget_total,elapsed)
    c.progress(stage,completed=done,total=total,elapsed_seconds=elapsed,
        budget_stage=budget_stage,budget_completed=budget_done,budget_total=budget_total)


def run(cfg,endpoints,model_barrier):
    """Predict all source post, seal, then read labels and score; never fit."""
    import torch
    import time
    values=endpoints['endpoints'] if isinstance(endpoints,dict) else list(endpoints)
    barrier=Barriers(cfg);barrier.seal_models(values,model_barrier);reader=Reader(cfg,barrier)
    directory=c.OUT/'evaluation';prediction_files=[];frames=[];start=time.perf_counter()
    for i,scope in enumerate(cfg['source_tasks']):
        c.guard();sid=scope['id'];x,visits=reader.post(sid);parts=[]
        for arm in ARMS:
            e=next(v for v in values if v['scope_id']==sid and v['arm']==arm)
            state=torch.load(c.checked(c.ROOT/e['path'],e['sha256'],'globally sealed source classifier'),map_location='cuda:0',weights_only=True)
            for key,shape in (('weight',(6,167)),('bias',(6,)),('mu',(167,)),('scale',(167,))):
                z=state[key];c.require(z.shape==shape and z.dtype==torch.float64 and z.is_cuda and torch.isfinite(z).all(),'frozen CUDA64 '+key)
            c.require('local_weight' not in state or state['local_weight'].shape==(6,0),
                'KTA1 fixed167 classifier has no unconsumed local/RFF branch')
            c.require((state['scale']>0).all(),'same training scale; no test normalization')
            with torch.no_grad():logits=((x-state['mu'])/state['scale'])@state['weight'].T+state['bias']
            c.require(logits.shape==(24,6) and torch.isfinite(logits).all(),'finite source logits')
            part=pd.DataFrame(logits.cpu().numpy(),columns=LOGITS);part.insert(0,'visit_id',visits)
            part.insert(0,'arm',arm);part.insert(0,'scope_id',sid);parts.append(part)
        frame=pd.concat(parts,ignore_index=True);path=directory/'predictions'/('scope-%03d.parquet'%i)
        _parquet(path,frame);prediction_files.append(path);frames.append(frame)
        _progress('source-query-post-prediction',i+1,120,time.perf_counter()-start)
    predictions=pd.concat(frames,ignore_index=True);marker=directory/'predictions/complete.json'
    c.seal(marker,[c.ROOT/model_barrier['path'],*prediction_files],rows=len(predictions),labels_read=False,
        source_only=True,models_complete_sha256=model_barrier['sha256'],prediction_frame_sha256=signature(predictions),
        query_pre_reads=0,H_reads=0,target_U_training_numeric_reads=0)
    barrier.seal_predictions(predictions,c.descriptor(marker))
    labels=[]
    for i,scope in enumerate(cfg['source_tasks']):
        c.guard();sid=scope['id'];visits=predictions[predictions.scope_id.eq(sid)&predictions.arm.eq('S')].visit_id.tolist()
        truth=reader.labels(sid,visits);truth.insert(0,'scope_id',sid);labels.append(truth)
        _progress('source-query-label-score',i+1,120,time.perf_counter()-start)
    truth=pd.concat(labels,ignore_index=True);label_path=directory/'label-readback.parquet';_parquet(label_path,truth)
    scored=score(predictions.merge(truth,on=['scope_id','visit_id'],validate='many_to_one'),cfg)
    scored_path=directory/'scored-predictions.parquet';_parquet(scored_path,scored)
    output=evaluate(scored,cfg,guard=c.guard)
    files=[marker,label_path,scored_path]
    for name,frame in output['tables'].items():
        path=directory/'tables'/(name+'.csv');c.atomic(path,frame.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'));files.append(path)
    for name,value in output['arrays'].items():
        path=directory/'statistics'/(name+'.npy');_array(path,value);files.append(path)
    summary=directory/'summary.json';c.immutable(summary,output['summary']);files.append(summary)
    access=directory/'access-summary.json';c.immutable(access,dict(passed=True,**COUNTERS,actual_H_reads=0,source_only=True));files.append(access)
    receipt=directory/'complete.json';c.seal(receipt,files,source_only=True,rows=len(scored),
        independent_contents=18,distinct_query_visits=288,full_outer_completed=False,
        source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0)
    _progress('source-evaluation-complete',360,360,time.perf_counter()-start)
    return dict(passed=True,summary=output['summary'],prediction_receipt=c.descriptor(marker),evaluation_receipt=c.descriptor(receipt))


def score(frame,cfg):
    """Pure post-seal CPU scoring of explicit complete labelled predictions."""
    registry=_scopes(cfg);out=frame.copy()
    c.require(len(out)==25920 and set(out.arm)==set(ARMS) and set(out.scope_id)==set(registry)
        and not out.duplicated(['scope_id','arm','visit_id']).any(),'complete nine-arm source scoring')
    out['true_class']=out.label_id.map(dict(zip(LABELS,range(6))));c.require(out.true_class.notna().all(),'canonical business truth')
    out['true_class']=out.true_class.astype(np.int64)
    out['query_deployment']=out.scope_id.map({sid:s['query_deployment'] for sid,s in registry.items()})
    out['role_target']=out.scope_id.map({sid:s.get('role_target',s['excluded_deployment']) for sid,s in registry.items()})
    out['group']=out.scope_id.map({sid:s['group'] for sid,s in registry.items()})
    out['policy_group']=out.scope_id.map({sid:str(s['outer'])+'/'+s['excluded_deployment'] for sid,s in registry.items()})
    for sid,part in out.groupby('scope_id',sort=False):
        s=registry[sid];unique=part[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        c.require(len(unique)==24 and unique.visit_id.is_unique and set(unique.content_id)==set(s['validation_contents'])
            and not set(unique.content_id)&set(s['train_contents']) and unique.groupby('content_id').size().eq(4).all()
            and unique.groupby('label_id').size().eq(4).all() and set(part.protocol)=={s['query_deployment']}
            and np.array_equal(part.is_U.to_numpy(bool),np.isin(part.true_class,s['missing'])),'whole held parents/content and mask')
    z=out[LOGITS].to_numpy(np.float64);c.require(np.isfinite(z).all(),'finite source logits')
    shift=z-z.max(1,keepdims=True);exp=np.exp(shift);p=exp/exp.sum(1,keepdims=True);y=out.true_class.to_numpy()
    out['prediction']=z.argmax(1);out['CE']=np.log(exp.sum(1))-shift[np.arange(len(y)),y]
    out['Brier']=np.square(p-np.eye(6)[y]).sum(1);out['correct']=out.prediction.eq(out.true_class)
    out['confidence']=p.max(1);out['true_probability']=p[np.arange(len(y)),y]
    other=z.copy();other[np.arange(len(y)),y]=-np.inf;out['true_margin']=z[np.arange(len(y)),y]-other.max(1)
    for j in range(6):out[PROBS[j]]=p[:,j]
    canonical_rows=out[out.arm.eq('S')]
    c.require(canonical_rows.content_id.nunique()==18 and canonical_rows.visit_id.nunique()==288,'18 actual content clusters/288 visits')
    return out


def _f1(matrix):
    denominator=matrix.sum(-2)+matrix.sum(-1);diagonal=np.diagonal(matrix,axis1=-2,axis2=-1)
    return np.divide(2*diagonal,denominator,out=np.zeros_like(diagonal,dtype=float),where=denominator>0)


def _cell(part,missing):
    y=part.true_class.to_numpy(np.int64);pred=part.prediction.to_numpy(np.int64)
    matrix=np.bincount(y*6+pred,minlength=36).reshape(6,6);f=_f1(matrix);u=part.is_U.to_numpy(bool)
    cal=[k for k in range(6) if k not in missing]
    metrics=dict(F1_U=float(f[list(missing)].mean()),F1_C=float(f[cal].mean()),F1_all=float(f.mean()))
    for prefix,column in (('CE','CE'),('Brier','Brier'),('accuracy','correct')):
        value=part[column].to_numpy(float)
        metrics.update({prefix+'_U':float(value[u].mean()),prefix+'_C':float(value[~u].mean()),prefix+'_all':float(value.mean())})
    metrics.update(U_to_C=int((u&np.isin(pred,cal)).sum()),C_to_U=int((~u&np.isin(pred,missing)).sum()),
        U_events=int(u.sum()),C_events=int((~u).sum()),U_errors=int((u&~part.correct.to_numpy(bool)).sum()),
        C_errors=int((~u&~part.correct.to_numpy(bool)).sum()))
    return metrics,matrix,f


def _estimand(cube,missing):
    # [arms,12 cells,content,6,6]; full-six competition precedes U selection.
    matrix=cube.sum(2);f=_f1(matrix)
    return np.stack([f[:,i,list(missing[i])].mean(1) for i in range(12)],axis=1).mean(1)


def bootstrap(cube,content_classes,missing,*,guard=None,draws=DRAWS,seed=BOOTSTRAP_SEED,synthetic=False):
    import torch
    c.require(torch.cuda.is_available(),'production statistics use CUDA64')
    rng=np.random.default_rng(seed);classes=np.asarray(content_classes);n=len(classes)
    c.require(n==18 and all(np.sum(classes==k)==3 for k in range(6)),'18 content clusters, three per business')
    mult=np.zeros((draws,n),np.int64)
    for k in range(6):
        ix=np.flatnonzero(classes==k);pick=ix[rng.integers(0,3,size=(draws,3))]
        for row in range(draws):mult[row]+=np.bincount(pick[row],minlength=n)
    c.require(np.all(mult.sum(1)==18),'whole shared business-stratified content counts')
    g=torch.as_tensor(cube,device='cuda',dtype=torch.float64);flat=g.permute(2,0,1,3,4).reshape(n,-1)
    selected=torch.as_tensor([[1. if j in v else 0. for j in range(6)] for v in missing],device='cuda',dtype=torch.float64)
    result=[]
    for first in range(0,draws,128):
        if guard:guard()
        mm=torch.as_tensor(mult[first:first+128],device='cuda',dtype=torch.float64)
        cm=(mm@flat).reshape(-1,len(ARMS),12,6,6)
        denom=cm.sum(-2)+cm.sum(-1);diag=cm.diagonal(dim1=-2,dim2=-1)
        f=torch.where(denom>0,2*diag/denom,torch.zeros_like(denom))
        value=((f*selected[None,None]).sum(-1)/2).mean(-1)
        result.append(value.cpu().numpy())
    samples=np.concatenate(result);point=_estimand(cube,missing)
    chosen=np.unique(np.linspace(0,draws-1,min(64,draws),dtype=np.int64));replayed=[]
    for row in chosen:
        replayed.append(_estimand(cube*mult[row][None,None,:,None,None],missing))
    error=float(np.max(np.abs(samples[chosen]-np.asarray(replayed))))
    c.require(error<1e-12,'independent CPU content-bootstrap replay at64 fixed draws')
    return dict(multiplicities=mult,samples=samples,point=point,
        acceptance=dict(passed=True,CUDA64=True,CPU_fixed_draws=len(chosen),max_abs_error=error,
            seed=seed,draws=draws,content_stratified=True,shared_across_all_arms=True,unit='global content',
            probabilities_ensembled=False,conditional_on_frozen_models=True))


def evaluate(scored,cfg,guard=None,*,draws=DRAWS):
    """Fixed nine-arm descriptive tables plus five source-family intervals."""
    registry=_scopes(cfg);masks={s['group']:tuple(map(int,s['missing'])) for s in registry.values()}
    cell_rows=[];business_rows=[];confusions=[];secondary_rows=[]
    for (arm,dep,mask),part in scored.groupby(['arm','query_deployment','group'],sort=True,observed=True):
        c.require(len(part)==240 and part.scope_id.nunique()==10 and part.true_class.value_counts().reindex(range(6)).eq(40).all(),
            'primary source deployment/mask cell pools10 source tasks')
        metrics,matrix,perclass=_cell(part,masks[mask]);base=dict(arm=arm,query_deployment=dep,mask=mask)
        cell_rows.append(dict(base,**metrics))
        for truth in range(6):
            bp=part[part.true_class.eq(truth)]
            business_rows.append(dict(base,class_id=truth,business=LABELS[truth],subset='U' if truth in masks[mask] else 'C',
                F1=float(perclass[truth]),CE=float(bp.CE.mean()),Brier=float(bp.Brier.mean()),events=len(bp),correct=int(bp.correct.sum())))
            for prediction in range(6):confusions.append(dict(base,true_class=truth,prediction=prediction,count=int(matrix[truth,prediction])))
    for (arm,group,mask),part in scored.groupby(['arm','policy_group','group'],sort=True,observed=True):
        c.require(len(part)==48 and part.scope_id.nunique()==2,'secondary pools two inner query tasks')
        metric,_,_=_cell(part,masks[mask]);secondary_rows.append(dict(arm=arm,policy_group=group,mask=mask,**metric))
    cells=pd.DataFrame(cell_rows);secondary=pd.DataFrame(secondary_rows)
    c.require(len(cells)==108 and len(secondary)==540,'all9x12 primary/all9x60 secondary cells')
    overall=cells.groupby('arm',sort=False,observed=True)[list(METRICS)].mean().reset_index()
    dep=cells.groupby(['arm','query_deployment'],sort=False,observed=True)[list(METRICS)].mean().reset_index()
    overall['worst_deployment_F1_U']=overall.arm.map(dep.groupby('arm',observed=True).F1_U.min())
    contents=sorted(scored.content_id.unique());bycontent=scored[['content_id','true_class']].drop_duplicates()
    c.require(len(contents)==len(bycontent)==18,'one business for every independent content')
    content_classes=bycontent.set_index('content_id').loc[contents].true_class.to_numpy(np.int64)
    cellkeys=sorted(set(zip(scored.query_deployment,scored.group)));indices={v:i for i,v in enumerate(contents)}
    cube=np.zeros((9,12,18,6,6),np.int64)
    for (arm,depname,mask,content),part in scored.groupby(['arm','query_deployment','group','content_id'],observed=True,sort=False):
        matrix=np.bincount(part.true_class.to_numpy(np.int64)*6+part.prediction.to_numpy(np.int64),minlength=36).reshape(6,6)
        cube[ARMS.index(arm),cellkeys.index((depname,mask)),indices[content]]=matrix
    missing=[masks[mask] for _,mask in cellkeys]
    boot=bootstrap(cube,content_classes,missing,guard=guard,draws=draws)
    point=overall.set_index('arm').loc[list(ARMS)].F1_U.to_numpy()
    c.require(float(np.max(np.abs(boot['point']-point)))<1e-12,'CM cube point matches12-cell primary estimator')
    comparisons=[];flips=[];changed=[];contrasts=[]
    indexed=overall.set_index('arm')
    for reference in REFERENCES:
        candidate='K11P';a=ARMS.index(candidate);b=ARMS.index(reference);sample=boot['samples'][:,a]-boot['samples'][:,b]
        interval=np.quantile(sample,[.005,.995],method='linear');delta=float(point[a]-point[b]);contrasts.append(sample)
        comparisons.append(dict(candidate=candidate,reference=reference,delta_F1_U=delta,lower99=float(interval[0]),upper99=float(interval[1]),
            individual_coverage=.99,family_comparisons=5,family_nominal_coverage=.95,
            supported_positive=bool(interval[0]>0),draws=draws,content_clusters=18,conditional_on_fixed_models=True,
            **{'delta_'+k:float(indexed.loc[candidate,k]-indexed.loc[reference,k]) for k in METRICS if k!='F1_U'}))
        cand=scored[scored.arm.eq(candidate)];ref=scored[scored.arm.eq(reference)]
        keys=['scope_id','visit_id'];merged=cand.merge(ref[keys+['prediction','correct','CE','Brier','confidence']],on=keys,suffixes=('','_ref'),validate='one_to_one')
        merged['repair']=~merged.correct_ref&merged.correct;merged['new_error']=merged.correct_ref&~merged.correct
        merged['changed_class']=merged.prediction.ne(merged.prediction_ref)
        merged['both_wrong']=~merged.correct&~merged.correct_ref
        merged['candidate']=candidate;merged['reference']=reference
        for subset,take in [('all',merged),('U',merged[merged.is_U]),('C',merged[~merged.is_U])]:
            flips.append(dict(candidate=candidate,reference=reference,subset=subset,events=len(take),
                repaired=int(take.repair.sum()),new_error=int(take.new_error.sum()),both_wrong=int(take.both_wrong.sum()),
                wrong_to_wrong_changed=int((take.both_wrong&take.changed_class).sum()),
                delta_CE=float((take.CE-take.CE_ref).mean()),delta_Brier=float((take.Brier-take.Brier_ref).mean())))
        changed.append(merged[merged.changed_class])
    costs=[]
    for ref in ('K00P','S'):
        d=float(indexed.loc['K11P','F1_C']-indexed.loc[ref,'F1_C']);costs.append(dict(candidate='K11P',reference=ref,level='overall',delta_F1_C=d,allowed_loss=.01,passed=d>=-.01))
        for deployment,part in dep.groupby('query_deployment',sort=True):
            p=part.set_index('arm');d=float(p.loc['K11P','F1_C']-p.loc[ref,'F1_C'])
            costs.append(dict(candidate='K11P',reference=ref,level=deployment,delta_F1_C=d,allowed_loss=.02,passed=d>=-.02))
    interaction=[]
    for metric in METRICS:
        interaction.append(dict(metric=metric,mean_only=float(indexed.loc['K10P',metric]-indexed.loc['K00P',metric]),
            shape_only=float(indexed.loc['K01P',metric]-indexed.loc['K00P',metric]),
            full=float(indexed.loc['K11P',metric]-indexed.loc['K00P',metric]),
            interaction=float(indexed.loc['K11P',metric]-indexed.loc['K10P',metric]-indexed.loc['K01P',metric]+indexed.loc['K00P',metric]),
            descriptive=True,does_not_select_primary=True))
    changes=pd.concat(changed,ignore_index=True)
    def flip_group(keys):
        if not len(changes):return pd.DataFrame(columns=['candidate','reference',*keys,'repaired','new_error','changed'])
        return changes.groupby(['candidate','reference',*keys],observed=True,sort=False).agg(
            repaired=('repair','sum'),new_error=('new_error','sum'),changed=('changed_class','size')).reset_index()
    confidence=scored.groupby(['arm','is_U','correct'],observed=True).agg(events=('confidence','size'),
        mean_confidence=('confidence','mean'),mean_CE=('CE','mean'),mean_Brier=('Brier','mean')).reset_index()
    tables=dict(primary_metrics=overall,primary_deployment_mask_metrics=cells,deployment_metrics=dep,
        business_metrics=pd.DataFrame(business_rows),confusion_deployment_mask=pd.DataFrame(confusions),
        secondary_policy_mask_metrics=secondary,secondary_overall_metrics=secondary.groupby('arm',observed=True)[list(METRICS)].mean().reset_index(),
        primary_comparisons=pd.DataFrame(comparisons),C_cost=pd.DataFrame(costs),mean_shape_decomposition=pd.DataFrame(interaction),
        error_flip_summary=pd.DataFrame(flips),changed_predictions=changes,error_flips_content=flip_group(['content_id','query_deployment','is_U']),
        error_flips_business=flip_group(['true_class','is_U']),error_flips_deployment=flip_group(['query_deployment','is_U']),
        confidence_by_correctness=confidence)
    summary=dict(passed=True,source_only=True,source_tasks=120,models=1080,prediction_rows=25920,
        independent_contents=18,independent_visits=288,role_events_per_arm=2880,
        primary_aggregation='pool full-six CM within query-deployment x mask, equal12cells',
        secondary_aggregation='pool two inner queries perpolicy/mask,equal60cells;historical comparison only',
        actual_H_completed=False,query_pre_reads=0,target_U_training_numeric_reads=0,
        main_candidate='K11P',five_primary_comparisons=list(REFERENCES),performance=overall.to_dict('records'),
        comparisons=comparisons,C_practice_cost=costs,bootstrap=boot['acceptance'],
        source_intervals_separate_from_outer_family=True,old_results_not_replaced=True)
    return dict(summary=summary,tables=tables,arrays=dict(confusion_content_cube=cube,
        shared_content_multiplicities=boot['multiplicities'],bootstrap_F1_U=boot['samples'],point_F1_U=boot['point'],
        primary_comparison_draws=np.column_stack(contrasts)))


def engineering():
    """Artificial barriers/formula/CUDA statistics; never opens a query."""
    import torch
    c.require(torch.cuda.is_available(),'CUDA engineering required')
    # Only pure mapping is tested: do not replace the live run clock.
    class FakeBudget:
        def __init__(self):self.progress=[]
        def update(self,stage,done,total,seconds):
            assert stage=='evaluation_closeout' and total==360 and 0<=done<=total
            self.progress.append(done)
    fake=FakeBudget()
    for stage,done,total in [('source-query-post-prediction',0,120),('source-query-post-prediction',120,120),
        ('source-query-label-score',1,120),('source-query-label-score',120,120),('source-evaluation-complete',360,360)]:
        key,current,maximum=_stage_progress(stage,done,total);fake.update(key,current,maximum,0.)
    c.require(fake.progress==[0,120,121,240,360],'evaluation progress is cumulative in the registered budget stage')
    definitions=[];content_labels={}
    names=['p0','p1','p2','p3'];contents=[[f'b{k}c{j}' for j in range(3)] for k in range(6)]
    masks={'G0':(2,4),'G1':(0,3),'G2':(1,5)}
    for k,cc in enumerate(contents):
        for ccid in cc:content_labels[ccid]=k
    for outer in range(5):
        for ex in range(4):
            target=names[(ex+1)%4];sources=[v for v in names if v not in (names[ex],target)]
            for g,missing in masks.items():
                for inner in range(2):
                    held=[contents[k][(outer+inner)%3] for k in range(6)]
                    train=[v for row in contents for v in row if v not in held]
                    definitions.append(dict(id=f'source/artificial/f{outer}/{names[ex]}/{g}/i{inner}',level='source',kind='source',
                        outer=outer,excluded_deployment=names[ex],role_target=names[ex],query_deployment=target,target=target,
                        sources=sources,group=g,missing=list(missing),validation_contents=held,train_contents=train,C_contents=train))
    cfg=dict(source_tasks=definitions,labels=list(LABELS));barrier=Barriers(cfg,synthetic=True);rejected=[]
    def reject(name,fn):
        try:fn()
        except (RuntimeError,KeyError):rejected.append(name)
        else:raise AssertionError(name+' unexpectedly passed')
    reject('post-before-models',barrier.allow_post);reject('labels-before-predictions',barrier.allow_labels)
    endpoints=[dict(scope_id=s['id'],arm=arm,accepted=True,risk_audit=dict(accepted=True)) for s in definitions for arm in ARMS]
    reject('one-model-missing',lambda:barrier.seal_models(endpoints[:-1]));barrier.seal_models(endpoints)
    records=[]
    for scope in definitions:
        for content in scope['validation_contents']:
            y=content_labels[content]
            for rep in range(4):
                visit=hashlib.sha256((scope['target']+content+str(rep)).encode()).hexdigest()
                for arm in ARMS:
                    # Heterogeneous outer/class error rates make pooled F1 and
                    # mean-policy F1 different; this detects estimator swaps.
                    pred=y if rep<((scope['outer']+2*y)%5) or arm=='K11P' else (y+1)%6
                    z=np.full(6,-.25);z[pred]=1
                    records.append(dict(scope_id=scope['id'],arm=arm,visit_id=visit,
                        content_id=content,label_id=LABELS[y],protocol=scope['target'],is_U=y in scope['missing'],**dict(zip(LOGITS,z))))
    frame=pd.DataFrame(records);prediction=frame[['scope_id','arm','visit_id',*LOGITS]]
    reject('one-prediction-missing',lambda:barrier.seal_predictions(prediction.iloc[:-1]));barrier.seal_predictions(prediction);barrier.allow_labels()
    scored=score(frame,cfg);result=evaluate(scored,cfg,draws=128)
    c.require(len(result['summary']['comparisons'])==5 and result['summary']['bootstrap']['max_abs_error']<1e-12,'synthetic full estimate and source family')
    primary=result['tables']['primary_metrics'].set_index('arm')
    secondary=result['tables']['secondary_overall_metrics'].set_index('arm')
    difference=float((primary.F1_U-secondary.F1_U).abs().max())
    c.require(difference>1e-4,'fixture distinguishes pooled12cell primary from60policy mean F1')
    # Independent sklearn-free F1 fixture: off-diagonal errors count in both classes.
    matrix=np.array([[8,2,0,0,0,0],[1,9,0,0,0,0],*[([0]*k+[10]+[0]*(5-k)) for k in range(2,6)]])
    c.require(abs(_f1(matrix)[0]-16/19)<1e-15 and abs(_f1(matrix)[1]-18/21)<1e-15,'full competition F1 formula')
    for bad in ('../outside','F:/outside','outputs\\alias','/absolute','outputs//alias'):
        reject('path-'+bad,lambda b=bad:canonical(b))
    return dict(passed=True,synthetic_only=True,rejected=rejected,source_tasks=120,arms=9,
        model_endpoints=1080,predictions=25920,bootstrap_draws=128,
        bootstrap_CPU_CUDA_error=result['summary']['bootstrap']['max_abs_error'],
        primary_secondary_F1_difference=difference,
        bounded_evaluation_progress_mapping=True,
        primary12cell_estimator=True,source_query_reads=0,H_reads=0,query_pre_reads=0,new_training=0)
