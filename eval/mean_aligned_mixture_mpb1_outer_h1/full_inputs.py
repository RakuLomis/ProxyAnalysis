"""MPB1-H1 closed outer H-post/label interfaces behind global barriers.

This module does not import a historical controller, load a model or kernel,
train, infer, score or open any pre/native/target-U training capability. The
owned prediction gate decodes identity columns only. Labels are opened only
after the entire 60-role, seven-arm prediction set is independently verified.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath

OWN = 'outputs/mean-aligned-mixture-mpb1-h1/run-01/full'
H_ROOT = 'outputs/protocol-positive-quantile-drift-20261019/run-01/packages'
ARMS = ('F-P','F-RR','F-G','S-4','L-P-4','S-legacy','L-P-legacy')
LABELS = ('bing.com::search_results_view','developer.mozilla.org::document_view',
          'github.com::repository_view','wikipedia.org::article_view',
          'youtube.com::search_results_view','youtube.com::video_playback')
POS = ['Z167-POS_x%03d' % i for i in range(167)]
POST_COLUMNS = ['visit_id'] + POS
LABEL_COLUMNS = ['visit_id','content_id','label_id','protocol','is_U']
FORBIDDEN_PREDICTION_COLUMNS = {'truth','label','label_id','y','is_U','content_id','true_class'}


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1-H1 FullReader: ' + message)


def fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def _digest(value):
    require(isinstance(value,str) and len(value)==64 and all(v in '0123456789abcdef' for v in value),
            'canonical certified SHA256 required')
    return value


def _rid(endpoint):
    value = endpoint.get('role_id',endpoint.get('task_id'))
    require(isinstance(value,str) and bool(value),'endpoint outer role identity')
    if 'role_id' in endpoint and 'task_id' in endpoint:
        require(endpoint['role_id']==endpoint['task_id'],'conflicting role/task aliases')
    return value


def expected_identities(role_ids):
    ids = list(role_ids)
    require(len(ids)==len(set(ids))==60,'exact sixty unique outer roles')
    return {(rid,arm) for rid in ids for arm in ARMS}


def validate_scope_header(receipt, role_ids, contract_sha):
    ids = list(role_ids)
    require(receipt.get('passed') is True and receipt.get('contract_sha256')==_digest(contract_sha),
            'accepted owned full-contract global receipt')
    require(receipt.get('roles')==60 and receipt.get('models')==420 and
            len(receipt.get('role_ids',[]))==60 and set(receipt['role_ids'])==set(ids),
            'complete sixty-role /420-logical-model receipt')
    expected_identities(ids)


def validate_model_registry(receipt, role_ids):
    expected = expected_identities(role_ids)
    entries = receipt.get('endpoint_registry')
    require(isinstance(entries,list),'global endpoint registry required')
    actual = [(_rid(e),e.get('arm')) for e in entries]
    require(len(actual)==len(set(actual))==420 and set(actual)==expected,
            'all seven arms for all sixty outer roles exactly once')
    files = receipt.get('files')
    require(isinstance(files,dict) and bool(files),'global direct member hashes')
    for endpoint in entries:
        require(endpoint.get('accepted') is True,'unaccepted model before H-post')
        for name in ('risk_audit','optimizer'):
            if name in endpoint:
                require(endpoint[name].get('accepted') is True,'unaccepted numerical model audit')
        for path_key,sha_key in (('path','sha256'),('metadata_path','metadata_sha256')):
            require(isinstance(endpoint.get(path_key),str) and
                    files.get(endpoint[path_key])==_digest(endpoint.get(sha_key)),
                    'parameter/sidecar must be exact direct global members')
    return expected


def validate_prediction_header(receipt, role_ids, contract_sha, model_sha):
    validate_scope_header(receipt,role_ids,contract_sha)
    require(receipt.get('rows')==10080 and receipt.get('labels_read') is False and
            receipt.get('models_complete_sha256')==_digest(model_sha),
            'all10080 frozen unlabeled predictions bind all420 models')


def validate_prediction_files(receipt):
    entries,files = receipt.get('prediction_files'),receipt.get('files')
    require(isinstance(entries,list) and len(entries)==60 and isinstance(files,dict),
            'exact sixty owned prediction partitions')
    names = []
    for entry in entries:
        name = entry.get('path') if isinstance(entry,dict) else entry
        require(isinstance(name,str) and '\\' not in name,'canonical prediction path')
        parts = PurePosixPath(name)
        require(not parts.is_absolute() and '..' not in parts.parts and
                name.startswith(OWN+'/') and name.endswith('.parquet'),
                'only direct owned/full prediction partitions')
        expected = _digest(files.get(name))
        if isinstance(entry,dict) and 'sha256' in entry:
            require(entry['sha256']==expected,'prediction descriptor/global SHA mismatch')
        names.append(name)
    require(len(names)==len(set(names)),'duplicate prediction partition')
    return names


def validate_prediction_identities(frame, role_ids):
    key = 'role_id' if 'role_id' in frame else 'task_id'
    require({key,'arm','visit_id'}<=set(frame),'sealed prediction identity schema')
    if 'role_id' in frame and 'task_id' in frame:
        require(frame.role_id.eq(frame.task_id).all(),'prediction role/task aliases')
    require(len(frame)==10080 and not frame[[key,'arm','visit_id']].isna().any().any() and
            not frame.duplicated([key,'arm','visit_id']).any(),'all10080 unique complete prediction identities')
    require(set(frame[[key,'arm']].itertuples(index=False,name=None))==expected_identities(role_ids),
            'all420 endpoint identities before any H label')
    counts = frame.groupby([key,'arm'],sort=False).size()
    require(len(counts)==420 and counts.eq(24).all(),'24 H visits per logical model')
    result = {}
    for rid,part in frame.groupby(key,sort=False):
        ids = set(part.visit_id.astype(str))
        require(len(ids)==24 and all(ids),'24 nonempty visit keys per outer role')
        require(all(set(g.visit_id.astype(str))==ids for _,g in part.groupby('arm',sort=False)),
                'all seven arms use identical H visits')
        result[rid] = ids
    return result


def validate_post_frame(frame):
    import numpy as np
    require(list(frame)==POST_COLUMNS and len(frame)==24 and frame.visit_id.is_unique and
            not frame.isna().any().any() and all(frame.visit_id.astype(str)) and
            np.isfinite(frame[POS].to_numpy(dtype=np.float64)).all(),
            'strict24-row post-only finite raw167 input')


def validate_label_frame(frame,role,visits):
    import numpy as np
    truth = frame.label_id.map(dict(zip(LABELS,range(6))))
    require(list(frame)==LABEL_COLUMNS and len(frame)==24 and frame.visit_id.is_unique and
            not frame.isna().any().any() and truth.notna().all() and
            set(frame.content_id)==set(role['validation_contents']) and
            set(frame.content_id).isdisjoint(role['train_contents']) and
            frame.groupby('content_id').size().eq(4).all() and
            frame.groupby('label_id').size().eq(4).all() and
            set(frame.protocol)=={role['target']} and set(truth)==set(range(6)) and
            int(frame.is_U.sum())==8 and
            np.array_equal(frame.is_U.to_numpy(bool),np.isin(truth.to_numpy(int),role['missing'])) and
            set(frame.visit_id.astype(str))==visits,
            'complete six-class held content/visit/C-U scoring identity')


class FullReader:
    def __init__(self,root,cfg,guard,log):
        require(callable(guard) and callable(log),'guard() and log(**kw) required')
        self._root = fs(root).resolve(); self._guard,self._log = guard,log
        self._roles = {r['id']:deepcopy(r) for r in cfg['roles']}
        require(len(cfg['roles'])==len(self._roles)==60,'closed sixty-role registry')
        for role in self._roles.values():
            require(role['kind']=='outer' and len(role['sources'])==3 and
                    role['target'] not in role['sources'] and len(role['train_contents'])==24 and
                    len(role['validation_contents'])==6 and len(role['C_contents'])==16 and
                    len(role['U_contents'])==8 and not set(role['train_contents'])&set(role['validation_contents']),
                    'original global-content/deployment outer scope')
        require(tuple(cfg.get('arms',ARMS))==ARMS and tuple(cfg.get('labels',LABELS))==LABELS,
                'fixed seven-arm /six-business matrix')
        self._queries = deepcopy(cfg['query_entries'])
        require(set(self._queries)==set(self._roles),'typed held partitions for all sixty roles')
        self._namespace = fs(self._root/OWN).resolve()
        self._contract_path = self._namespace/'contract.json'
        self._expected_contract_sha = cfg.get('full_contract_sha256')
        self._hashes,self._jsons,self._gates = {},{},{}
        self._post_visits,self._prediction_visits = {},{}

    def _path(self,value):
        path = Path(value)
        result = fs(path if path.is_absolute() else self._root/path).resolve()
        require(result.is_relative_to(self._root),'path escaped authorized workspace')
        return result

    def _relative(self,value):
        return self._path(value).relative_to(self._root).as_posix()

    def _hash(self,value,expected=None):
        self._guard();path=self._path(value)
        require(path.is_file(),'missing immutable gate/member '+self._relative(path))
        key = self._relative(path); stat=path.stat();stamp=(stat.st_size,stat.st_mtime_ns)
        if key in self._hashes:
            old,actual=self._hashes[key]
            require(stamp==old,'accepted immutable member changed '+key)
        else:
            result=hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda:stream.read(1024*1024),b''):
                    self._guard();result.update(block)
            actual=result.hexdigest()
            now=path.stat();require(stamp==(now.st_size,now.st_mtime_ns),'member changed while hashing')
            self._hashes[key]=(stamp,actual)
            self._log(operation='H1_full_input_hash',path=key,sha256=actual,
                      numerical=False,numeric=False,data_scope='barrier-or-authorized-member')
        if expected is not None:
            require(actual==_digest(expected),'member SHA differs from expected authority '+key)
        return actual

    def _json(self,value,expected=None):
        path=self._path(value);digest=self._hash(path,expected);key=self._relative(path)
        if key not in self._jsons:
            result=json.loads(path.read_text(encoding='utf-8-sig'))
            require(isinstance(result,dict),'JSON metadata object')
            self._jsons[key]=result
            self._log(operation='H1_full_metadata',path=key,sha256=digest,
                      numerical=False,numeric=False,data_scope='barrier-metadata')
        return self._jsons[key],digest

    def _contract(self):
        value,digest=self._json(self._contract_path,self._expected_contract_sha)
        require(value.get('full_authorized') is True and
                value.get('actual_H_allowed') in (True,'after-global-model-seal') and
                value.get('H_pre_allowed') is False and value.get('target_U_training_allowed') is False,
                'independent explicit full-H-post/label authorization; no pre/target-U permission')
        resource=value
        if 'roles' not in resource or 'query_entries' not in resource:
            require('resource_contract' in value and 'resource_contract_sha256' in value,
                    'immutable resource contract descriptor')
            resource,_=self._json(value['resource_contract'],value['resource_contract_sha256'])
        require({r['id']:r for r in resource['roles']}==self._roles and
                resource['query_entries']==self._queries and tuple(value.get('arms',ARMS))==ARMS,
                'full authorization matches exact original registry and held descriptors')
        for key in ('expected_models','expected_logical_models'):
            if key in value:require(value[key]==420,'full contract420-model matrix')
        if 'expected_predictions' in value:require(value['expected_predictions']==10080,'full contract10080 predictions')
        return digest

    def _prediction_members(self,receipt):
        import pandas as pd
        import pyarrow.parquet as pq
        frames=[];total=0
        for name in validate_prediction_files(receipt):
            path=self._path(name)
            require(path.is_relative_to(self._namespace),'owned prediction partition only')
            self._hash(path,receipt['files'][name])
            table=pq.ParquetFile(path);columns=set(table.schema_arrow.names)
            require(not FORBIDDEN_PREDICTION_COLUMNS&columns,'unscored predictions contain semantic labels')
            key='role_id' if 'role_id' in columns else 'task_id'
            require({key,'arm','visit_id'}<=columns and table.metadata.num_rows==168,
                    'one outer role and seven24-visit arms per prediction file')
            wanted=[key,'arm','visit_id']
            if {'role_id','task_id'}<=columns:wanted.append('task_id')
            frame=table.read(columns=wanted).to_pandas()
            require(frame[key].nunique(dropna=False)==1,'one role per prediction partition')
            frames.append(frame);total+=len(frame)
            self._log(operation='H1_own_prediction_identity_projection',path=name,columns=wanted,rows=len(frame),
                      numerical=False,numeric=False,data_scope='own-prediction-identity')
        require(total==10080,'complete prediction metadata row accounting')
        self._prediction_visits=validate_prediction_identities(pd.concat(frames,ignore_index=True),self._roles)
        for rid,ids in self._post_visits.items():
            require(ids==self._prediction_visits[rid],'sealed prediction IDs differ from observed H-post IDs')

    def _gate(self,value,kind):
        require(kind in ('models','predictions'),'only owned global model/prediction barriers')
        wanted=self._namespace/(kind+'-complete.json')
        require(self._path(value)==wanted,'exact owned/full global barrier path')
        contract_sha=self._contract();receipt,digest=self._json(wanted)
        cache=(digest,contract_sha)
        if kind in self._gates:
            require(self._gates[kind][0]==cache,'accepted global barrier changed')
            return receipt,digest
        validate_scope_header(receipt,self._roles,contract_sha)
        if kind=='models':validate_model_registry(receipt,self._roles)
        else:
            _,model_sha=self._gate(self._namespace/'models-complete.json','models')
            validate_prediction_header(receipt,self._roles,contract_sha,model_sha)
        for member,expected in receipt['files'].items():
            self._hash(member,expected)
        if kind=='predictions':self._prediction_members(receipt)
        self._gates[kind]=(cache,receipt)
        self._log(operation='H1_global_barrier_accepted',kind=kind,path=self._relative(wanted),sha256=digest,
            contract_sha256=contract_sha,roles=60,models=420,numerical=False,numeric=False,data_scope='global-barrier')
        return receipt,digest

    def validate_models_barrier(self,path):
        return self._gate(path,'models')

    def validate_predictions_barrier(self,path):
        return self._gate(path,'predictions')

    def _role(self,value):
        rid=value if isinstance(value,str) else value['id']
        require(rid in self._roles,'unknown outer role')
        role=self._roles[rid]
        if not isinstance(value,str):require(value==role,'caller changed original outer role')
        return rid,role

    def _table(self,value,kind,barrier):
        import pandas as pd
        import pyarrow.parquet as pq
        rid,role=self._role(value)
        _,barrier_sha=self._gate(barrier,'models' if kind=='post' else 'predictions')
        name='H-post' if kind=='post' else 'H-label';entry=self._queries[rid][name]
        expected_path=H_ROOT+'/'+rid+'/'+name+'.parquet'
        require(entry['path']==expected_path and entry.get('expected_rows',24)==24,
                'exact certified PQ2 held partition, never a pre/native/train route')
        side,_=self._json(entry['metadata_path'],entry['metadata_sha256'])
        require(side['role_id']==rid and side['kind']==name and side['rows']==24 and
                side['sha256']==entry['sha256'],'certified held partition producer metadata')
        source_id='visit_id' if 'visit_id' in side['columns'] else 'visit_token'
        wanted=[source_id]+(POS if kind=='post' else ['content_id','label_id'])
        require(set(wanted)<=set(side['columns']),'minimal typed held projection schema')
        path=self._path(entry['path']);self._hash(path,entry['sha256'])
        table=pq.ParquetFile(path)
        require(table.metadata.num_rows==24 and set(wanted)<=set(table.schema_arrow.names),
                'unchanged24-row held partition footer/schema')
        if kind=='post':
            require(not FORBIDDEN_PREDICTION_COLUMNS&set(table.schema_arrow.names),
                    'post input physically segregated from labels')
        self._guard();frame=table.read(columns=wanted).to_pandas();self._guard()
        if source_id=='visit_token':frame=frame.rename(columns={'visit_token':'visit_id'})
        self._log(operation='H1_actual_H_post' if kind=='post' else 'H1_actual_H_label',role_id=rid,
            path=entry['path'],sha256=entry['sha256'],rows=len(frame),columns=wanted,
            barrier=self._relative(barrier),barrier_sha256=barrier_sha,
            numerical=True,numeric=True,data_scope='actual-H-post' if kind=='post' else 'actual-H-label',
            actual_H_pre_reads=0,target_U_training_numeric_reads=0)
        return rid,role,frame

    def load_post(self,role,model_marker):
        rid,_,frame=self._table(role,'post',model_marker)
        validate_post_frame(frame)
        ids=set(frame.visit_id.astype(str))
        if rid in self._post_visits:require(self._post_visits[rid]==ids,'H-post visit IDs changed')
        self._post_visits[rid]=ids
        return frame

    def load_labels(self,role,pred_marker):
        rid,definition,frame=self._table(role,'label',pred_marker)
        frame['protocol']=definition['target']
        truth=frame.label_id.map(dict(zip(LABELS,range(6))))
        require(truth.notna().all(),'original six business names only')
        frame['is_U']=truth.isin(definition['missing'])
        frame=frame[LABEL_COLUMNS]
        validate_label_frame(frame,definition,self._prediction_visits[rid])
        return frame


def synthetic():
    """Artificial metadata/identity acceptance only; zero production reads."""
    import numpy as np
    import pandas as pd
    ids=['outer-synthetic-%02d'%i for i in range(60)]
    contract_sha,model_sha='0'*64,'1'*64
    model=dict(passed=True,contract_sha256=contract_sha,roles=60,models=420,role_ids=ids,
               endpoint_registry=[],files={})
    for rid,arm in sorted(expected_identities(ids)):
        base=OWN+'/synthetic/'+rid+'/'+arm
        item=dict(role_id=rid,arm=arm,path=base+'.pt',sha256='2'*64,
            metadata_path=base+'.json',metadata_sha256='3'*64,accepted=True,risk_audit=dict(accepted=True))
        model['endpoint_registry'].append(item)
        model['files'].update({item['path']:item['sha256'],item['metadata_path']:item['metadata_sha256']})
    validate_scope_header(model,ids,contract_sha);validate_model_registry(model,ids)
    prediction=dict(passed=True,contract_sha256=contract_sha,roles=60,models=420,role_ids=ids,
        rows=10080,labels_read=False,models_complete_sha256=model_sha,prediction_files=[],files={})
    for i in range(60):
        name=OWN+'/predictions/synthetic-%02d.parquet'%i
        prediction['prediction_files'].append(dict(path=name,sha256='4'*64));prediction['files'][name]='4'*64
    validate_prediction_header(prediction,ids,contract_sha,model_sha);validate_prediction_files(prediction)
    rows=pd.DataFrame([dict(role_id=rid,arm=arm,visit_id=rid+'/v%02d'%v)
                       for rid in ids for arm in ARMS for v in range(24)])
    visits=validate_prediction_identities(rows,ids)
    negatives=0
    def rejected(fn):
        nonlocal negatives
        try:fn()
        except RuntimeError:negatives+=1;return
        raise RuntimeError('H1 FullReader synthetic invalid input accepted')
    for change in ('partial','duplicate','unaccepted','parameter-SHA','sidecar-SHA'):
        bad=deepcopy(model)
        if change=='partial':bad['endpoint_registry'].pop()
        if change=='duplicate':bad['endpoint_registry'][-1]=deepcopy(bad['endpoint_registry'][0])
        if change=='unaccepted':bad['endpoint_registry'][0]['accepted']=False
        if change=='parameter-SHA':bad['endpoint_registry'][0]['sha256']='5'*64
        if change=='sidecar-SHA':del bad['files'][bad['endpoint_registry'][0]['metadata_path']]
        rejected(lambda bad=bad:validate_model_registry(bad,ids))
    for key,value in [('rows',10079),('labels_read',True),('models_complete_sha256','5'*64)]:
        bad=dict(prediction,**{key:value});rejected(lambda bad=bad:validate_prediction_header(bad,ids,contract_sha,model_sha))
    rejected(lambda:validate_scope_header(dict(model,contract_sha256='5'*64),ids,contract_sha))
    for change in ('partial','duplicate','foreign','missing-SHA','descriptor-SHA'):
        bad=deepcopy(prediction)
        if change=='partial':bad['prediction_files'].pop()
        if change=='duplicate':bad['prediction_files'][-1]=deepcopy(bad['prediction_files'][0])
        if change=='foreign':bad['prediction_files'][0]['path']='outputs/foreign/query.parquet'
        if change=='missing-SHA':del bad['files'][bad['prediction_files'][0]['path']]
        if change=='descriptor-SHA':bad['prediction_files'][0]['sha256']='5'*64
        rejected(lambda bad=bad:validate_prediction_files(bad))
    rejected(lambda:validate_prediction_identities(rows.iloc[:-1],ids))
    bad=rows.copy();bad.iloc[-1]=bad.iloc[-2];rejected(lambda:validate_prediction_identities(bad,ids))
    bad=rows.copy();bad.loc[0,'arm']='foreign';rejected(lambda:validate_prediction_identities(bad,ids))
    bad=rows.copy();bad.loc[0,'visit_id']='foreign';rejected(lambda:validate_prediction_identities(bad,ids))
    post=pd.DataFrame(np.zeros((24,167)),columns=POS);post.insert(0,'visit_id',['v%02d'%i for i in range(24)])
    validate_post_frame(post)
    rejected(lambda:validate_post_frame(post.assign(label_id='forbidden')))
    bad=post.copy();bad.iloc[0,1]=np.inf;rejected(lambda:validate_post_frame(bad))
    role=dict(target='synthetic-target',train_contents=['train'],validation_contents=['q%d'%i for i in range(6)],missing=[1,5])
    labels=pd.DataFrame([dict(visit_id='v%02d'%(k*4+i),content_id='q%d'%k,label_id=LABELS[k],
        protocol=role['target'],is_U=k in role['missing']) for k in range(6) for i in range(4)])
    validate_label_frame(labels,role,set(post.visit_id))
    bad=labels.copy();bad.loc[0,'is_U']=True;rejected(lambda:validate_label_frame(bad,role,set(post.visit_id)))
    bad=labels.copy();bad.loc[0,'content_id']='train';rejected(lambda:validate_label_frame(bad,role,set(post.visit_id)))
    require(negatives==22 and len(visits)==60,'complete synthetic gate negatives and role accounting')
    return dict(passed=True,roles=60,models=420,rows=10080,arms=list(ARMS),negative_cases=negatives,
        production_reads=0,model_loads=0,kernel_loads=0,H_reads=0,new_training=0,
        complete_global_barriers=True,identity_only_prediction_projection=True,
        H_label_protocol_and_is_U_derived_only_after_labels_barrier=True)
