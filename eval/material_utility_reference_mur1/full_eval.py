"""MUR1 separately gated META development and held-H post-only evaluation."""
from __future__ import annotations
from copy import deepcopy
from io import BytesIO
import re
import common as c

POS=['Z167-POS_x%03d'%j for j in range(167)]
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
META_ARMS=tuple('META-'+f+'-psi'+str(p) for f in ('P','G','D') for p in (-1,0,1))
OUTER_ARMS=('P00','P10','P01','P11','G00','G11','PD11','PS11','S4')
FORBIDDEN_POST={'label_id','label','truth','true_class','y','is_U','content_id'}
SPEC={'meta':dict(scopes=120,models=1080,rows=25920,scope_level='source'),
      'outer':dict(scopes=60,models=540,rows=12960,scope_level='outer')}


def _level(level):
    level='meta' if level=='source' else level
    c.require(level in SPEC,'typed META or outer level');return level


def _scopes(cfg,level):
    level=_level(level);return [s for s in cfg['scopes'] if s['level']==SPEC[level]['scope_level']]


def _arms(level):return META_ARMS if _level(level)=='meta' else OUTER_ARMS


def _scope_level(scope):return 'meta' if scope['level']=='source' else 'outer'


def build(cfg):
    """Metadata-only inheritance; never grant old scored/prediction capability."""
    out=deepcopy(cfg);parent=cfg['inherited_training_contract']
    c.require(cfg['fixed'].get(parent['path'])==parent['sha256'],'already certified RFD1 full contract')
    old=c.auth_json(c.ROOT/parent['path'],parent['sha256'],'MUR1 inherited typed evaluation metadata')
    original={s['id']:s for s in old['scopes']};entries={};fixed={}
    c.require(len(cfg['scopes'])==180 and tuple(cfg['labels'])==LABELS,'fixed180scope six-business order')
    for scope in cfg['scopes']:
        c.guard();sid=scope['id'];c.require(scope==original.get(sid),'original evaluation content/deployment scope')
        entries[sid]={}
        for kind in ('post','label'):
            d=deepcopy(old['evaluation_entries'][sid][kind])
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.require(old['evaluation_fixed'].get(d[pk])==d[hk],'inherited exact typed held member')
                fixed[d[pk]]=d[hk]
            md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'MUR1 future typed evaluation sidecar only')
            expected_kind=('source-query-' if scope['level']=='source' else 'H-')+kind
            columns=[d['source_id']]+(POS if kind=='post' else ['content_id','label_id'])
            if kind=='label' and scope['level']=='source':columns+=['protocol','is_U']
            c.require(md['role_id']==sid and md['kind']==expected_kind and md['rows']==24 and
                      md['sha256']==d['sha256'] and set(columns)<=set(md['columns']) and d['columns']==columns,
                      'exact original typed24-row held schema and digest')
            if kind=='post':c.require(not FORBIDDEN_POST&set(md['columns']),'physically separate post and label packages')
            d.update(parent_RFD1_contract=parent['path'],parent_RFD1_contract_sha256=parent['sha256'])
            entries[sid][kind]=d
    out.update(evaluation_entries=entries,evaluation_fixed=fixed,
        META_post_allowed='after_all1080_META_models_sealed',META_label_allowed='after_all25920_META_predictions_sealed',
        actual_H_allowed='after_all540_outer_models_sealed',H_label_allowed='after_all12960_outer_predictions_sealed',
        actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
        historical_predictions_allowed=False,historical_oracle_allowed=False)
    return out


class Barriers:
    """The META and outer stage states never unlock one another."""
    def __init__(self,cfg):
        self.expected={};self.models={};self.predictions={};self.visits={}
        for level in SPEC:
            scopes=_scopes(cfg,level);c.require(len(scopes)==SPEC[level]['scopes'],'exact level scope count')
            self.expected[level]={(s['id'],a) for s in scopes for a in _arms(level)}
            self.models[level]=False;self.predictions[level]=False;self.visits[level]={}
    def seal_models(self,level,entries):
        level=_level(level);entries=list(entries)
        pairs=[(e['scope_id'],e['arm']) if isinstance(e,dict) else tuple(e) for e in entries]
        c.require(len(pairs)==len(set(pairs))==SPEC[level]['models'] and set(pairs)==self.expected[level],
                  'all exact level models before post access')
        if entries and isinstance(entries[0],dict):
            c.require(all(e.get('accepted') is True and e.get('risk_audit',{}).get('accepted') is True for e in entries),
                      'qualified model endpoints before post access')
        self.models[level]=True
    def allow_post(self,level):c.require(self.models[_level(level)],'level post locked before all level models')
    def seal_predictions(self,level,frame):
        level=_level(level);self.allow_post(level);visits=_prediction_identities(frame,self.expected[level],SPEC[level]['rows'])
        self.visits[level]=visits;self.predictions[level]=True
    def allow_labels(self,level):
        level=_level(level);c.require(self.models[level] and self.predictions[level],
                                     'level labels locked before all level predictions')


def _prediction_identities(frame,expected,rows):
    needed={'scope_id','arm','visit_id'}
    c.require(needed<=set(frame) and len(frame)==rows and not frame[list(needed)].isna().any().any() and
              not frame.duplicated(['scope_id','arm','visit_id']).any() and
              set(frame[['scope_id','arm']].itertuples(index=False,name=None))==expected and
              frame.groupby(['scope_id','arm']).size().eq(24).all(),'complete unique24-visit prediction matrix')
    visits={}
    for sid,part in frame.groupby('scope_id',sort=False):
        ids=set(part.visit_id.astype(str));c.require(len(ids)==24 and all(ids) and
            all(set(g.visit_id.astype(str))==ids for _,g in part.groupby('arm',sort=False)),
            'common24 visits for all same-scope arms')
        visits[sid]=ids
    return visits


class EvaluationReader:
    def __init__(self,cfg,barriers):
        c.require(cfg.get('full_authorized') is True and cfg.get('actual_H_pre_allowed') is False and
                  cfg.get('source_query_pre_allowed') is False and cfg.get('target_U_training_numeric_allowed') is False,
                  'explicit full authorization without pre/target-U capability')
        self._scopes={s['id']:deepcopy(s) for s in cfg['scopes']};self._entries=deepcopy(cfg['evaluation_entries'])
        self._barriers=barriers
        c.require(set(self._scopes)==set(self._entries) and len(self._scopes)==180,'closed180 typed capabilities')
        frozen=c.read(c.OUT/'full/contract.json')
        c.require(frozen.get('full_authorized') is True and frozen['evaluation_entries']==self._entries and
                  {s['id']:s for s in frozen['scopes']}==self._scopes,
                  'reader capabilities equal the immutable full contract')
        for level in SPEC:
            c.require(barriers.expected[level]=={(s['id'],a) for s in _scopes(cfg,level) for a in _arms(level)},
                      'reader binds exact level barrier registry')
    def _scope(self,scope):
        sid=scope if isinstance(scope,str) else scope['id'];c.require(sid in self._scopes,'registered evaluation scope')
        definition=self._scopes[sid];c.require(isinstance(scope,str) or scope==definition,'unchanged evaluation scope')
        return sid,definition
    def _table(self,scope,kind):
        import pyarrow.dataset as ds
        sid,s=self._scope(scope);level=_scope_level(s)
        if kind=='post':self._barriers.allow_post(level)
        else:self._barriers.allow_labels(level)
        d=self._entries[sid][kind]
        c.require(not any(v in d['path'].lower() for v in ['/h-pre','/source-query-pre','/target-u','/kernels/']),
                  'forbidden pre/U/kernel route')
        md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'typed evaluation metadata after gate')
        c.require(md['role_id']==sid and md['kind']==d['kind'] and md['rows']==24 and
                  md['sha256']==d['sha256'] and set(d['columns'])<=set(md['columns']),
                  'unchanged original post/label producer')
        path=c.checked(c.ROOT/d['path'],d['sha256'],'authorized typed held payload after its global gate')
        dataset=ds.dataset(str(path),format='parquet')
        c.require(dataset.count_rows()==24 and set(d['columns'])<=set(dataset.schema.names),'physical24-row partition and narrow projection')
        if kind=='post':
            c.require(not FORBIDDEN_POST&set(md['columns']) and not FORBIDDEN_POST&set(dataset.schema.names),
                      'post capability physically excludes labels')
            predicate=ds.field(d['source_id']).is_valid();description='exact_scope_partition_and_nonnull_visit'
        else:
            predicate=ds.field('content_id').isin(s['validation_contents']);description='held_content_in_exact_scope_partition'
            if level=='meta':predicate=predicate&(ds.field('protocol')==s['query_deployment'])
        c.guard();frame=dataset.to_table(columns=d['columns'],filter=predicate).to_pandas();c.guard()
        if d['source_id']!='visit_id':frame=frame.rename(columns={d['source_id']:'visit_id'})
        c.event(operation='MUR1_evaluation_'+kind,scope_id=sid,level=level,path=d['path'],sha256=d['sha256'],
            columns=d['columns'],rows=len(frame),numerical=True,numeric=True,
            data_scope=('META-' if level=='meta' else 'actual-H-')+kind,
            global_models_sealed=self._barriers.models[level],global_predictions_sealed=self._barriers.predictions[level],
            filtered_before_materialization=True,predicate=description,H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        return sid,s,frame
    def post(self,scope):
        import numpy as np
        import torch
        sid,s,frame=self._table(scope,'post')
        c.require(list(frame)==['visit_id']+POS and len(frame)==24 and frame.visit_id.is_unique and
                  not frame.isna().any().any() and all(frame.visit_id.astype(str)) and
                  np.isfinite(frame[POS].to_numpy(dtype=np.float64)).all(),'strict24-row raw167 post input')
        c.require(torch.cuda.is_available(),'CUDA64 post inference required')
        return dict(x=torch.tensor(frame[POS].to_numpy(dtype=np.float64),device='cuda',dtype=torch.float64),
                    visit_ids=frame.visit_id.astype(str).tolist(),members=[dict(visit_id=str(v)) for v in frame.visit_id])
    def labels(self,scope,visits):
        import numpy as np
        sid,s=self._scope(scope);level=_scope_level(s);self._barriers.allow_labels(level)
        c.require(len(visits)==len(set(visits))==24 and set(visits)==self._barriers.visits[level][sid],
                  'labels bind exactly the globally sealed prediction visits')
        sid,s,frame=self._table(scope,'label')
        if level=='outer':
            frame['protocol']=s['target'];truth=frame.label_id.map(dict(zip(LABELS,range(6))))
            frame['is_U']=truth.isin(s['missing'])
        frame=frame[['visit_id','content_id','label_id','protocol','is_U']]
        truth=frame.label_id.map(dict(zip(LABELS,range(6))));deployment=s.get('query_deployment',s['target'])
        c.require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any() and
                  set(frame.visit_id.astype(str))==set(visits) and set(frame.content_id)==set(s['validation_contents']) and
                  set(frame.content_id).isdisjoint(s['train_contents']) and set(frame.protocol)=={deployment} and
                  truth.notna().all() and set(truth)==set(range(6)) and frame.groupby('label_id').size().eq(4).all() and
                  frame.groupby('content_id').size().eq(4).all() and frame.is_U.isin([True,False]).all() and
                  int(frame.is_U.sum())==8 and np.array_equal(frame.is_U.to_numpy(bool),np.isin(truth.to_numpy(int),s['missing'])),
                  'complete six-class held identity, content and mask labels')
        return frame


def _model_gate(level,cfg,entries,barriers):
    level=_level(level);base=c.OUT/'full'/level;marker=base/'models-complete.json'
    receipt=c.verify_receipt(marker);c.require(receipt.get('passed') and receipt.get('models')==SPEC[level]['models'],
                                               'all level models globally sealed')
    c.require(receipt.get('contract_sha256')==c.sha(c.OUT/'full/contract.json'),'level model gate binds current full contract')
    selected=[e for e in entries if e['scope_id'] in {s['id'] for s in _scopes(cfg,level)}]
    pairs=[(e['scope_id'],e['arm']) for e in selected]
    c.require(len(pairs)==len(set(pairs))==SPEC[level]['models'] and set(pairs)==barriers.expected[level],
              'provided inference entries match complete level identities')
    registered=receipt['endpoint_registry']
    if isinstance(registered,dict):
        c.require(receipt['files'].get(registered['path'])==registered['sha256'],'global endpoint registry direct digest')
        registered=c.auth_json(c.ROOT/registered['path'],registered['sha256'],'globally sealed endpoint registry')['endpoints']
    c.require(isinstance(registered,list),'complete global endpoint registry')
    fields=('scope_id','arm','path','sha256','metadata_path','metadata_sha256')
    c.require(len(registered)==SPEC[level]['models'] and
              {tuple(e[k] for k in fields) for e in registered}=={tuple(e[k] for k in fields) for e in selected},
              'provided inference registry equals the sealed models')
    for e in selected:
        c.require(e['accepted'] and e['risk_audit']['accepted'],'qualified inference model')
        for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
            c.require(receipt['files'].get(e[pk])==e[hk],'global gate directly binds model/sidecar SHA')
    barriers.seal_models(level,selected)
    return receipt,selected


def _coordinates(scope,cfg,models):
    import torch
    sid=scope['id'];descriptor=cfg.get('coordinate_descriptors',{}).get(sid)
    if descriptor:
        complete=descriptor['complete'];expected=descriptor['complete_sha256']
        c.require(models['files'].get(complete)==expected,'coordinate certificate direct global model membership')
        cert=c.auth_json(c.ROOT/complete,expected,'sealed scope coordinate certificate')
        c.require(cert['passed'] and cert['files'].get(descriptor['path'])==descriptor['sha256'],'exact coordinate member')
        key,h=descriptor['path'],descriptor['sha256']
    else:
        # A known scope receipt must itself be a direct global model member.
        candidates=[c.OUT/'full/scopes'/sid/'complete.json',c.OUT/'scopes'/sid/'complete.json']
        found=[]
        for candidate in candidates:
            name=c.rel(candidate)
            if name not in models['files']:continue
            cert=c.auth_json(candidate,models['files'][name],'globally bound same-scope coordinate receipt')
            c.require(cert['passed'],'accepted coordinate producer')
            for key,h in cert['files'].items():
                if key.endswith('/'+sid+'/coordinates.pt'):found.append((key,h))
        c.require(found and len(set(found))==1,'unambiguous certified same-scope coordinate descriptor required')
        key,h=found[0]
    path=c.checked(c.ROOT/key,h,'accepted scope inference coordinates')
    c.event(operation='MUR1_frozen_coordinate_read',scope_id=sid,path=key,numerical=False,data_scope='model-parameters')
    value=torch.load(path,map_location='cuda',weights_only=True)
    c.require(value['mu'].shape==value['scale'].shape==(167,) and value['mu'].dtype==value['scale'].dtype==torch.float64 and
              bool(torch.isfinite(value['mu']).all()) and bool(torch.isfinite(value['scale']).all()) and
              bool((value['scale']>0).all()),'original finite positive167 coordinates')
    return value


def _save_frame(path,frame):
    stream=BytesIO();frame.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())


def _frame_signature(frame):
    import hashlib
    import pandas as pd
    value=hashlib.sha256(c.data_bytes(dict(columns=list(frame),dtypes=[str(v) for v in frame.dtypes])))
    value.update(pd.util.hash_pandas_object(frame,index=False).to_numpy().tobytes())
    return value.hexdigest()


def infer_all(level,cfg,entries,barriers):
    import numpy as np
    import pandas as pd
    import torch
    level=_level(level);spec=SPEC[level];base=c.OUT/'full'/level
    models,entries=_model_gate(level,cfg,entries,barriers);marker=base/'predictions-complete.json'
    if c.fs(marker).exists():
        previous=c.verify_receipt(marker)
        c.require(previous['rows']==spec['rows'] and previous['labels_read'] is False and
                  previous['models_complete_sha256']==c.sha(base/'models-complete.json'),'compatible sealed predictions')
        parts=[pd.read_parquet(c.fs(c.ROOT/p)) for p in previous['prediction_files']]
        frame=pd.concat(parts,ignore_index=True);c.require(not FORBIDDEN_POST&set(frame),'sealed prediction remains label free')
        c.require(_frame_signature(frame)==previous['prediction_frame_sha256'],'sealed prediction frame content replay')
        barriers.seal_predictions(level,frame);return frame
    reader=EvaluationReader(cfg,barriers);parts=[];files=[]
    for index,scope in enumerate(_scopes(cfg,level)):
        c.guard();sid=scope['id'];coords=_coordinates(scope,cfg,models);raw=reader.post(scope)
        x=(raw['x']-coords['mu'])/coords['scale'];visits=raw['visit_ids'];cache={};scope_parts=[]
        for entry in [e for e in entries if e['scope_id']==sid]:
            key=(entry['path'],entry['sha256'])
            if key not in cache:
                path=c.checked(c.ROOT/entry['path'],entry['sha256'],'globally sealed frozen inference classifier')
                side=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'accepted model sidecar before inference')
                c.require(side['optimizer']['accepted'],'accepted frozen classifier metadata')
                state=torch.load(path,map_location='cuda',weights_only=True)
                for k in ('mu','scale'):
                    if k in state:c.require(torch.equal(state[k],coords[k]),'same frozen model and inference coordinate '+k)
                w,b=state['weight'],state['bias']
                c.require(w.shape==(6,167) and b.shape==(6,) and w.dtype==b.dtype==torch.float64 and
                          w.is_cuda and b.is_cuda,'same six-class CUDA64 linear classifier')
                with torch.no_grad():
                    z=x@w.T+b;lp=z.log_softmax(1);p=lp.exp();pred=z.argmax(1)
                c.require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(lp).all()),'finite frozen inference outputs')
                cache[key]=(z.cpu().numpy(),lp.cpu().numpy(),p.cpu().numpy(),pred.cpu().numpy())
                c.event(operation='MUR1_frozen_inference_parameter',scope_id=sid,arm=entry['arm'],path=entry['path'],
                        numerical=False,data_scope='model-parameters')
            z,lp,p,pred=cache[key]
            row=dict(level=scope['level'],scope_id=sid,role_id=sid,arm=entry['arm'],visit_id=visits,
                query_deployment=scope.get('query_deployment',scope['target']),
                role_target=scope.get('role_target',scope.get('excluded_deployment',scope['target'])),
                group=scope['group'],outer=scope['outer'],prediction=pred,
                **{'score'+str(j):z[:,j] for j in range(6)},**{'logp'+str(j):lp[:,j] for j in range(6)},
                **{'p'+str(j):p[:,j] for j in range(6)})
            if level=='meta':
                match=re.fullmatch(r'META-([PGD])-psi(-1|0|1)',entry['arm']);c.require(match is not None,'META arm grammar')
                row.update(family=match.group(1),psi=int(match.group(2)),inner_index=scope['inner_index'],
                           excluded_deployment=scope['excluded_deployment'],source_task_id=sid)
            scope_parts.append(pd.DataFrame(row))
        frame=pd.concat(scope_parts,ignore_index=True);c.require(len(frame)==216 and not FORBIDDEN_POST&set(frame),'nine label-free models per24post visits')
        path=base/'predictions'/sid/'predictions.parquet';_save_frame(path,frame);files.append(path);parts.append(frame)
        if (index+1)%12==0:c.progress('MUR1-'+level+'-post-predictions',scopes=index+1,total=spec['scopes'],rows=(index+1)*216)
    frame=pd.concat(parts,ignore_index=True);_prediction_identities(frame,barriers.expected[level],spec['rows'])
    c.seal(marker,[base/'models-complete.json',*files],level=level,models=spec['models'],rows=spec['rows'],labels_read=False,
        prediction_files=[c.rel(p) for p in files],models_complete_sha256=c.sha(base/'models-complete.json'),
        contract_sha256=c.sha(c.OUT/'full/contract.json'),prediction_frame_sha256=_frame_signature(frame))
    barriers.seal_predictions(level,frame);return frame


def score(level,cfg,barriers,predframe):
    import numpy as np
    import pandas as pd
    level=_level(level);spec=SPEC[level];base=c.OUT/'full'/level;pred_marker=base/'predictions-complete.json'
    pred_receipt=c.verify_receipt(pred_marker)
    c.require(pred_receipt['rows']==spec['rows'] and pred_receipt['labels_read'] is False,'all level predictions sealed before labels')
    c.require(_frame_signature(predframe)==pred_receipt['prediction_frame_sha256'],'score consumes the exact sealed prediction content')
    barriers.seal_predictions(level,predframe);barriers.allow_labels(level)
    marker=base/'scoring/complete.json'
    if c.fs(marker).exists():
        accepted=c.verify_receipt(marker)
        c.require(accepted['rows']==spec['rows'] and accepted['labels_after_all_predictions'] is True and
                  accepted['predictions_complete_sha256']==c.sha(pred_marker),'same previously sealed scoring')
        frame=pd.read_parquet(c.fs(base/'scoring/scored.parquet'))
        c.require(_frame_signature(frame)==accepted['scored_frame_sha256'],'sealed scoring frame content replay')
        return frame
    reader=EvaluationReader(cfg,barriers);truth=[]
    for scope in _scopes(cfg,level):
        sid=scope['id'];visits=sorted(barriers.visits[level][sid]);frame=reader.labels(scope,visits).copy()
        frame['scope_id']=sid;truth.append(frame)
    labels=pd.concat(truth,ignore_index=True)
    c.require(len(labels)==spec['scopes']*24 and not labels.duplicated(['scope_id','visit_id']).any(),'exact level labels after global prediction seal')
    scored=predframe.merge(labels,on=['scope_id','visit_id'],how='left',validate='many_to_one')
    c.require(len(scored)==spec['rows'] and scored.label_id.notna().all(),'complete label join')
    y=scored.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(int);ix=np.arange(len(scored))
    z=scored[['score'+str(j) for j in range(6)]].to_numpy(float)
    lp=scored[['logp'+str(j) for j in range(6)]].to_numpy(float);p=scored[['p'+str(j) for j in range(6)]].to_numpy(float)
    competitors=z.copy();competitors[ix,y]=-np.inf;other=competitors.argmax(1);sorted_z=np.sort(z,axis=1)
    scored['true_class']=y;scored['truth']=y;scored['correct']=scored.prediction.to_numpy(int)==y
    scored['CE']=-lp[ix,y];scored['Brier']=((p-np.eye(6)[y])**2).sum(1)
    scored['confidence']=p.max(1);scored['true_probability']=p[ix,y]
    scored['true_margin']=z[ix,y]-z[ix,other];scored['top_two_margin']=sorted_z[:,-1]-sorted_z[:,-2]
    scored['entropy']=-(p*lp).sum(1)
    scope_map={s['id']:s for s in _scopes(cfg,level)}
    scored['predicted_U']=[int(a) in scope_map[sid]['missing'] for sid,a in zip(scored.scope_id,scored.prediction)]
    c.require(np.isfinite(scored[['CE','Brier','confidence','true_margin']].to_numpy(float)).all(),'finite scored proper losses and margins')
    path=base/'scoring/scored.parquet';_save_frame(path,scored)
    c.seal(marker,[path,pred_marker],level=level,rows=spec['rows'],labels_after_all_predictions=True,
           predictions_complete_sha256=c.sha(pred_marker),scored_frame_sha256=_frame_signature(scored),
           H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return scored


def synthetic():
    import pandas as pd
    scopes=[]
    for level,n in [('source',120),('outer',60)]:
        scopes.extend(dict(id=level+'/'+str(i),level=level) for i in range(n))
    cfg=dict(scopes=scopes);barriers=Barriers(cfg);refused=[]
    for level in SPEC:
        for operation in ('post','labels'):
            try:getattr(barriers,'allow_'+operation)(level)
            except RuntimeError:refused.append(level+'-'+operation)
    entries=[dict(scope_id=sid,arm=arm,accepted=True,risk_audit=dict(accepted=True)) for sid,arm in barriers.expected['meta']]
    barriers.seal_models('meta',entries);barriers.allow_post('meta')
    try:barriers.allow_post('outer')
    except RuntimeError:refused.append('META-does-not-unlock-H')
    frame=pd.DataFrame([dict(scope_id=sid,arm=arm,visit_id='v'+str(i)) for sid,arm in barriers.expected['meta'] for i in range(24)])
    barriers.seal_predictions('meta',frame);barriers.allow_labels('meta')
    try:barriers.seal_predictions('meta',frame.iloc[:-1])
    except RuntimeError:refused.append('missing-prediction')
    try:barriers.seal_models('outer',[(sid,arm) for sid,arm in barriers.expected['outer']][:-1])
    except RuntimeError:refused.append('missing-outer-model')
    c.require(len(refused)==7,'strict separate META/H model and prediction barriers')
    return dict(passed=True,rejected=refused,META_models=1080,META_predictions=25920,
        outer_models=540,outer_predictions=12960,production_reads=0,H_reads=0,new_fits=0)
