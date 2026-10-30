"""New training M8 only, through the frozen source CC1 mathematical kernel."""
from common import *
import source_assets
import legacy_sampling


FLOW_COLUMNS=['visit_token','protocol','content_id','label_id',*ATOMIC]


def input_signature(task,prepared,kind):
    entries=prepared['entry']
    source=dict(task_id=task['id'],kind=kind,views=8,purpose='classification-train',
        prepared_sha256=entries['prepared']['sha256'],
        pre_flow_sha256=entries['packages']['source-pre-flow']['sha256'],
        pool_sha256=entries['kernels'][kind]['pool']['sha256'],
        U_contents=sorted(task['U_contents']),seed=20261019,
        code={k:v['sha256'] for k,v in contract()['sampling_sources'].items()})
    return hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def training_frame(task,prepared):
    guard();e=prepared['entry']['packages']['source-pre-flow']
    checked(ROOT/e['metadata_path'],e['metadata_sha256'],'STV1 source pre-flow package metadata')
    meta=read(ROOT/e['metadata_path'])
    require(meta['kind']=='source-pre-flow' and meta['role_id']==task['id']
        and meta['sha256']==e['sha256'] and set(FLOW_COLUMNS)<=set(meta['columns']),
        'STV1 authenticated training-flow identity/schema')
    frame=read_authenticated_parquet(ROOT/e['path'],e['sha256'],FLOW_COLUMNS,'STV1 source training pre-flow only')
    require(len(frame)==meta['rows'] and len(frame)>0 and not frame[FLOW_COLUMNS].isna().any().any(),
        'STV1 exact complete source training-flow rows')
    parents=frame[['visit_token','protocol','content_id','label_id']].drop_duplicates()
    require(len(parents)==144 and parents.visit_token.is_unique and set(parents.protocol)==set(task['sources'])
        and set(parents.content_id)==set(task['train_contents'])
        and not set(parents.content_id)&set(task['validation_contents']), 'STV1 training pre-flow 144 legal parents')
    require(parents.groupby(['protocol','content_id']).size().eq(4).all(),
        'STV1 four training repeats per source content and deployment')
    q=frame[frame.content_id.isin(task['U_contents'])].copy().reset_index(drop=True)
    yp=q.label_id.map(dict(zip(LABELS,range(6))))
    require(yp.notna().all() and set(yp.astype(int))==set(task['missing']) and q.visit_token.nunique()==48,
        'STV1 only 48 legal source-U parents may generate M8')
    require(q.groupby('visit_token').content_id.nunique().eq(1).all()
        and q.groupby('visit_token').label_id.nunique().eq(1).all(),'STV1 whole visit training identity')
    q['local_visit']=q.visit_token
    q['content_token']=q.content_id.map(lambda v:hashlib.sha256(('pq-content:'+str(v)).encode()).hexdigest())
    return q


def make(task,prepared,kind,frame=None):
    guard();require(kind in {'P','G'},'STV1 fixed paired/group source training generation')
    directory=OUT/'materials'/task['id']/'training-views'/kind;marker=directory/'complete.json'
    signature=input_signature(task,prepared,kind)
    if fs(marker).exists():
        done=sealed(marker);require(done['task_id']==task['id'] and done['kind']==kind and done['views']==8
            and done['purpose']=='classification-train' and done['input_signature']==signature,
            'STV1 compatible training-view cache')
        value=load_authenticated_tensor(directory/'views.pt',done['files'][rel(directory/'views.pt')],
            'STV1 accepted training-view cache')
        require(value['input_signature']==signature and torch.equal(value['mu'],prepared['mu']) and torch.equal(value['scale'],prepared['scale']),
            'STV1 training views retain the source coordinate')
        return value
    started=time.perf_counter();maths=legacy_sampling.load();q=training_frame(task,prepared) if frame is None else frame
    frozen=source_assets.pool(task,prepared,kind);rows=[];labels=[];raw=[];metadata=[];audits=[];flow_count=0
    replay=None
    for visit,part in q.groupby('local_visit',sort=True):
        guard();part=part.reset_index(drop=True);first=part.iloc[0]
        atomic,audit=maths.sampler.generate(frozen,part,'CC-'+kind+'-V',8,'classification-train',task['id'])
        value,aggregation=maths.aggregate.summarize_views(atomic)
        if replay is None:replay=maths.aggregate.replay(atomic)
        require(value.shape==(8,167) and bool(torch.isfinite(value).all()),'STV1 source M8 finite POS167')
        raw.append(value);rows.append((value-prepared['mu'])/prepared['scale'])
        label=LABELS.index(str(first.label_id));labels.extend([label]*8)
        for view in range(8):metadata.append(dict(parent_token=str(visit),visit_token=str(visit),
            source_deployment=str(first.protocol),protocol=str(first.protocol),content_id=str(first.content_id),
            label_id=str(first.label_id),class_id=label,view=view,flow_count=len(part),source_task_id=task['id']))
        audits.append(dict(parent_token=str(visit),connections=len(part),sampler=audit));flow_count+=len(part)
    x=torch.cat(rows);raw_x=torch.cat(raw);y=tensor(labels,torch.long)
    require(x.shape==(384,167) and y.shape==(384,) and len(metadata)==384,
        'STV1 complete 48 training parents/eight views')
    value=dict(task_id=task['id'],kind=kind,input_signature=signature,x=x,raw_x=raw_x,y=y,members=metadata,
        mu=prepared['mu'],scale=prepared['scale'],views=8,purpose='classification-train',
        audit=dict(passed=True,parents=48,access_views=384,source_input_connections=flow_count,
            decoded_connection_instances=8*flow_count,new_kernel_fits=0,new_training_generation=True,
            source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0,
            source_code_sha256=maths.source_sha256,aggregation_replay=replay,seconds=time.perf_counter()-started))
    payload=directory/'views.pt';put(payload,value,task_id=task['id'],kind=kind,rows=384,views=8,
        purpose='classification-train',input_signature=signature,new_kernel_fits=0)
    ap=directory/'generation-audit.json';write(ap,dict(value['audit'],visits=audits))
    seal(marker,[payload,payload.with_suffix('.json'),ap],task_id=task['id'],kind=kind,views=8,
        purpose='classification-train',parents=48,access_views=384,input_signature=signature,new_kernel_fits=0)
    return value
