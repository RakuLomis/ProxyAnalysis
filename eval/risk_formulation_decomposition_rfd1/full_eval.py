"""RFD1 typed held-post/label capabilities after owned global barriers.

Only metadata is read by build().  Numerical evaluation decoding is separate
from the closed training reader, and never opens pre or target-U training.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import common as c

SOURCE='outputs/mean-aligned-mixture-mpb1/run-01/contract.json'
OUTER='outputs/mean-aligned-mixture-mpb1-h1/run-01/contract.json'
POS=['Z167-POS_x%03d'%i for i in range(167)]
POST_COLUMNS=['visit_id']+POS
LABEL_COLUMNS=['visit_id','content_id','label_id','protocol','is_U']
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
FORBIDDEN_POST={'label_id','label','truth','y','is_U','content_id','true_class'}


def require(ok,message):
    if not bool(ok):raise RuntimeError('RFD1 evaluation: '+message)


def build(cfg):
    """Extend exact old resource descriptors; do not hash/decode held payloads."""
    result=deepcopy(cfg);fixed=deepcopy(cfg['fixed']);authorities=[]
    require(len(cfg['scopes'])==len({s['id'] for s in cfg['scopes']})==180,'registered180 evaluation scopes')
    resources={}
    for level,path in [('source',SOURCE),('outer',OUTER)]:
        require(path in fixed,'resource already in RFD1 inherited authority')
        resources[level]=c.auth_json(c.ROOT/path,fixed[path],'RFD1 evaluation resource metadata')
    historical={}
    for level,anchor in [('source','MPB1'),('outer','H1')]:
        authority=cfg['source_anchors'][anchor];base=str(Path(authority['path']).parent).replace('\\','/')
        require(fixed.get(authority['path'])==authority['sha256'],'completed historical replay authority already inherited')
        done=c.auth_json(c.ROOT/authority['path'],authority['sha256'],'historical replay completed metadata only')
        require(done['passed'] and done['status']=='complete','completed historical replay producer')
        def historical_receipt(name):
            key=base+'/'+name;expected=done['files'][key]
            if isinstance(expected,dict):expected=expected['sha256']
            require(key not in fixed or fixed[key]==expected,'historical receipt expected SHA agreement')
            fixed[key]=expected
            value=c.auth_json(c.ROOT/key,expected,'historical '+name+' replay metadata only')
            require(value['passed'],'accepted historical replay receipt')
            return dict(path=key,sha256=expected),value
        pred_desc,pred=historical_receipt('predictions-complete.json')
        score_desc,score=historical_receipt('scoring/complete.json')
        stats_desc,stats=historical_receipt('statistics/complete.json')
        require(score['labels_after_all_predictions'] is True and pred['labels_read'] is False and
                score['files'][pred_desc['path']]==pred_desc['sha256'],'historical replay original prediction-label order')
        scored_path=base+'/scoring/scored.parquet';summary_path=base+'/statistics/summary.json'
        prediction_members=[]
        for item in pred['prediction_files']:
            key=item['path'] if isinstance(item,dict) else item;expected=pred['files'][key]
            if isinstance(expected,dict):expected=expected['sha256']
            require(key.startswith(base+'/predictions/') and key.endswith('.parquet'),'historical prediction scope')
            prediction_members.append(dict(path=key,sha256=expected));fixed[key]=expected
        require(len(prediction_members)==(120 if level=='source' else 60),'historical complete prediction partition count')
        scored=dict(path=scored_path,sha256=score['files'][scored_path])
        summary=dict(path=summary_path,sha256=stats['files'][summary_path])
        fixed[scored_path]=scored['sha256'];fixed[summary_path]=summary['sha256']
        historical[level]=dict(parent_complete=authority,predictions_complete=pred_desc,
            scoring_complete=score_desc,statistics_complete=stats_desc,prediction_files=prediction_members,
            scored=scored,statistics_summary=summary,rows=score['rows'],
            allowed_only_after_new_scoring_seal=True,payloads_decoded=False)
    entries={}
    for scope in cfg['scopes']:
        c.guard();sid=scope['id'];level=scope['level'];parent=resources[level]
        registered=parent['source_tasks'] if level=='source' else parent['roles']
        original=next((v for v in registered if v['id']==sid),None)
        require(original is not None and scope==dict(original,level=level),'unchanged authenticated evaluation scope')
        entry={}
        for kind in ('post','label'):
            inherited=parent['query_entries'][sid][kind if level=='source' else 'H-'+kind]
            if level=='source':
                payload,metadata=inherited['payload'],inherited['metadata']
                require(payload['capability']==kind and payload['numerical'] is True and inherited['rows']==24,
                        'original typed source query descriptor')
                path,expected=payload['path'],payload['sha256'];side,sidehash=metadata['path'],metadata['sha256']
                expected_kind='source-query-'+kind
                require('/packages/'+sid+'/' in path and path.endswith('/'+expected_kind+'.parquet'),
                        'exact original source-query scope partition')
            else:
                path,expected=inherited['path'],inherited['sha256']
                side,sidehash=inherited['metadata_path'],inherited['metadata_sha256'];expected_kind='H-'+kind
                require(path=='outputs/protocol-positive-quantile-drift-20261019/run-01/packages/'+sid+'/'+expected_kind+'.parquet'
                        and inherited['expected_rows']==24,'exact original outer held partition')
            md=c.auth_json(c.ROOT/side,sidehash,'RFD1 future evaluation sidecar only')
            require(md['role_id']==sid and md['kind']==expected_kind and md['rows']==24 and md['sha256']==expected,
                    'held producer role/type/rows/SHA metadata')
            source_id='visit_id' if 'visit_id' in md['columns'] else 'visit_token'
            columns=[source_id]+(POS if kind=='post' else ['content_id','label_id'])
            if level=='source' and kind=='label':columns+=['protocol','is_U']
            require(set(columns)<=set(md['columns']),'minimal held capability schema')
            if kind=='post':require(not FORBIDDEN_POST&set(md['columns']),'post package physically lacks semantic labels')
            for p,h in [(path,expected),(side,sidehash)]:
                require(p not in fixed or fixed[p]==h,'conflicting inherited evaluation SHA')
                fixed[p]=h
            entry[kind]=dict(path=path,sha256=expected,metadata_path=side,metadata_sha256=sidehash,
                source_id=source_id,columns=columns,expected_rows=24,kind=expected_kind,level=level,
                parent_resource=SOURCE if level=='source' else OUTER,
                parent_resource_sha256=fixed[SOURCE if level=='source' else OUTER])
            authorities.append(dict(scope_id=sid,level=level,kind=kind,path=path,sha256=expected,
                metadata_path=side,metadata_sha256=sidehash,numerical_decoded=False,
                parent_resource=entry[kind]['parent_resource'],parent_resource_sha256=entry[kind]['parent_resource_sha256']))
        entries[sid]=entry
    require(sum(s['level']=='source' for s in cfg['scopes'])==120 and
            sum(s['level']=='outer' for s in cfg['scopes'])==60,'source120 plusouter60')
    result.update(evaluation_entries=entries,evaluation_fixed=fixed,evaluation_authority_inventory=authorities,
        historical_replay=historical,
        expected_models=3780,expected_predictions=90720,evaluation_rows_per_scope=24,
        source_query_post_allowed='after-global-model-seal',actual_H_allowed='after-global-model-seal',
        H_pre_allowed=False,query_pre_allowed=False,target_U_training_allowed=False)
    return result


def validate_post_frame(frame):
    import numpy as np
    require(list(frame)==POST_COLUMNS and len(frame)==24 and frame.visit_id.is_unique and
            not frame.isna().any().any() and all(frame.visit_id.astype(str)) and
            np.isfinite(frame[POS].to_numpy(dtype=np.float64)).all(),'24-row finite raw167 post-only input')


def validate_label_frame(frame,scope,visits):
    import numpy as np
    truth=frame.label_id.map(dict(zip(LABELS,range(6))))
    deployment=scope['query_deployment'] if scope['level']=='source' else scope['target']
    require(list(frame)==LABEL_COLUMNS and len(frame)==24 and frame.visit_id.is_unique and
            not frame.isna().any().any() and truth.notna().all() and set(truth)==set(range(6)) and
            set(frame.content_id)==set(scope['validation_contents']) and
            set(frame.content_id).isdisjoint(scope['train_contents']) and
            frame.groupby('content_id').size().eq(4).all() and frame.groupby('label_id').size().eq(4).all() and
            set(frame.protocol)=={deployment} and frame.is_U.isin([True,False]).all() and
            int(frame.is_U.sum())==8 and np.array_equal(frame.is_U.to_numpy(bool),np.isin(truth.to_numpy(int),scope['missing'])) and
            set(frame.visit_id.astype(str))==set(visits),'complete held-content six-class identity and C/U labels')


class EvaluationReader:
    """Two typed methods only; caller's exact global barriers are mandatory."""
    def __init__(self,root,cfg,guard,log,barriers):
        require(callable(guard) and callable(log),'guard() and log(**kw) callbacks')
        self._root=Path(root).resolve();self._guard,self._log=guard,log;self._barriers=barriers
        self._scopes={s['id']:deepcopy(s) for s in cfg['scopes']};self._entries=deepcopy(cfg['evaluation_entries'])
        require(len(self._scopes)==len(self._entries)==180 and set(self._scopes)==set(self._entries),'closed180 scope capabilities')
        expected={(sid,arm) for sid in self._scopes for arm in cfg['arms']}
        require(len(expected)==3780 and barriers.expected==expected and callable(barriers.allow_post) and
                callable(barriers.allow_labels),'exact global180scope21arm barrier binding')
        require(cfg.get('full_authorized') is True and cfg.get('H_pre_allowed') is False and
                cfg.get('query_pre_allowed') is False and cfg.get('target_U_training_allowed') is False,
                'new full evaluation authorization; forbidden pre/U remain closed')
        require(tuple(cfg['labels'])==LABELS,'original six-business order')
        self._hashes={};self._post_visits={};self._label_scopes=set()

    def _path(self,key):
        require(isinstance(key,str) and not Path(key).is_absolute() and '..' not in Path(key).parts,'canonical held path')
        require(not any(x in key.lower() for x in ['/h-pre','/source-query-pre','/target-u','/kernels/','/native/']),
                'forbidden pre/target-U/kernel/native route')
        path=self._root/key;require(path.resolve().is_relative_to(self._root),'held path inside workspace')
        return c.fs(path)

    def _checked(self,key,expected):
        self._guard();path=self._path(key);stat=path.stat();stamp=(stat.st_size,stat.st_mtime_ns)
        if key in self._hashes:
            old,digest=self._hashes[key];require(old==stamp,'immutable held member changed')
        else:
            require(isinstance(expected,str) and len(expected)==64,'explicit inherited expected digest')
            h=hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b''):self._guard();h.update(chunk)
            digest=h.hexdigest();after=path.stat();require(stamp==(after.st_size,after.st_mtime_ns),'held member changed during authentication')
            self._hashes[key]=(stamp,digest)
        require(digest==expected,'held member differs from inherited expected SHA')
        return path

    def _scope(self,value):
        sid=value if isinstance(value,str) else value['id'];require(sid in self._scopes,'unregistered evaluation scope')
        scope=self._scopes[sid];require(isinstance(value,str) or value==scope,'evaluation scope altered')
        return sid,scope

    def _table(self,value,kind):
        import pyarrow.dataset as ds
        sid,scope=self._scope(value)
        if kind=='post':self._barriers.allow_post()
        else:self._barriers.allow_labels();require(sid in self._post_visits,'labels require same observed post visit set')
        self._guard();entry=self._entries[sid][kind]
        side=json.loads(self._checked(entry['metadata_path'],entry['metadata_sha256']).read_text(encoding='utf-8-sig'))
        require(side['role_id']==sid and side['kind']==entry['kind'] and side['rows']==24 and
                side['sha256']==entry['sha256'] and set(entry['columns'])<=set(side['columns']),
                'same authenticated typed evaluation producer')
        if kind=='post':require(not FORBIDDEN_POST&set(side['columns']),'post capability cannot contain labels')
        path=self._checked(entry['path'],entry['sha256']);dataset=ds.dataset(str(path),format='parquet')
        require(dataset.count_rows()==24 and set(entry['columns'])<=set(dataset.schema.names),
                'physical24-row partition and minimal Arrow projection schema')
        if kind=='post':
            require(not FORBIDDEN_POST&set(dataset.schema.names),'physically separate post and label partitions')
            # These pre-existing scope-specific 24-row post partitions do not
            # carry content/protocol columns. Never open labels to make a filter.
            predicate=ds.field(entry['source_id']).is_valid()
            filter_kind='exact-authenticated-scope-partition-and-nonnull-visit-id'
        else:
            predicate=ds.field('content_id').isin(scope['validation_contents'])
            if scope['level']=='source':predicate=predicate&(ds.field('protocol')==scope['query_deployment'])
            filter_kind='held-content-and-source-protocol' if scope['level']=='source' else 'held-content-exact-target-partition'
        self._guard();frame=dataset.to_table(columns=entry['columns'],filter=predicate).to_pandas();self._guard()
        if entry['source_id']!='visit_id':frame=frame.rename(columns={entry['source_id']:'visit_id'})
        scope_name=('source-query-'+kind) if scope['level']=='source' else ('actual-H-'+kind)
        self._log(operation='RFD1_evaluation_'+kind,scope_id=sid,level=scope['level'],path=entry['path'],
            sha256=entry['sha256'],columns=entry['columns'],rows=len(frame),numerical=True,numeric=True,
            data_scope=scope_name,filtered_before_materialization=True,predicate=filter_kind,
            global_models_sealed=bool(self._barriers.models),global_predictions_sealed=bool(self._barriers.predictions),
            H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        return sid,scope,frame

    def post(self,scope):
        import numpy as np
        import torch
        sid,definition,frame=self._table(scope,'post');validate_post_frame(frame)
        visits=frame.visit_id.astype(str).tolist();ids=set(visits)
        if sid in self._post_visits:require(self._post_visits[sid]==ids,'held post visits changed')
        self._post_visits[sid]=ids
        require(torch.cuda.is_available(),'CUDA64 evaluation; no CPU numerical fallback')
        x=torch.tensor(frame[POS].to_numpy(dtype=np.float64),device='cuda:0',dtype=torch.float64)
        require(tuple(x.shape)==(24,167) and bool(torch.isfinite(x).all()),'post CUDA64 raw167 shape')
        return dict(x=x,members=[dict(visit_id=v) for v in visits],visit_ids=visits)

    def labels(self,scope):
        sid,definition,frame=self._table(scope,'label')
        if definition['level']=='outer':
            frame['protocol']=definition['target'];truth=frame.label_id.map(dict(zip(LABELS,range(6))))
            require(truth.notna().all(),'registered six business label vocabulary');frame['is_U']=truth.isin(definition['missing'])
        frame=frame[LABEL_COLUMNS];validate_label_frame(frame,definition,self._post_visits[sid])
        self._label_scopes.add(sid);return frame


def synthetic():
    """Artificial capabilities/identity/numeric shapes; no production I/O."""
    import numpy as np
    import pandas as pd
    frame=pd.DataFrame(np.ones((24,167)),columns=POS);frame.insert(0,'visit_id',['v%d'%i for i in range(24)])
    validate_post_frame(frame)
    failures=[]
    for name,bad in [('label_in_post',frame.assign(label_id='forbidden')),('nonfinite',frame.copy()),
                     ('duplicate_visit',frame.copy()),('missing_row',frame.iloc[:-1].copy())]:
        if name=='nonfinite':bad.loc[0,POS[0]]=np.inf
        if name=='duplicate_visit':bad.loc[1,'visit_id']=bad.loc[0,'visit_id']
        try:validate_post_frame(bad)
        except RuntimeError:failures.append(name)
    require(len(failures)==4,'reject semantic/numeric/identity/shape faults')
    scope=dict(level='source',query_deployment='pseudo',validation_contents=['c%d'%i for i in range(6)],
               train_contents=['other'],missing=[0,5])
    labels=pd.DataFrame(dict(visit_id=frame.visit_id,content_id=['c%d'%(i//4) for i in range(24)],
        label_id=[LABELS[i//4] for i in range(24)],protocol='pseudo',is_U=[i//4 in (0,5) for i in range(24)]))
    validate_label_frame(labels,scope,set(frame.visit_id))
    class Gate:
        models=False;predictions=False
        def allow_post(self):require(self.models,'closed model gate')
        def allow_labels(self):require(self.models and self.predictions,'closed prediction gate')
    gate=Gate();locked=[]
    for name in ('allow_post','allow_labels'):
        try:getattr(gate,name)()
        except RuntimeError:locked.append(name)
    gate.models=True;gate.allow_post()
    try:gate.allow_labels()
    except RuntimeError:locked.append('labels_after_models_only')
    gate.predictions=True;gate.allow_labels()
    require(len(locked)==3,'strict model then prediction gates')
    public={name for name in vars(EvaluationReader) if not name.startswith('_')}
    require(public=={'post','labels'},'only two typed evaluation capabilities')
    return dict(passed=True,production_reads=0,H_reads=0,query_reads=0,post_columns=168,post_rows=24,
        failure_cases=failures,barrier_lock_cases=locked,public_capabilities=sorted(public))
