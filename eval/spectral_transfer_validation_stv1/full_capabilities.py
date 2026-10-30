"""STV1 own full barriers: real source-query post, then labels. No pre/H reader."""
from common import *

FULL=OUT/'full'
POST_COLUMNS=['visit_id',*['Z167-POS_'+v for v in REPCOLS]]
LABEL_COLUMNS=['visit_id','content_id','label_id','protocol','is_U']
_GATES={}


def _cfg():
    import full_contract
    cfg=full_contract.contract()
    require(cfg.get('full_authorized') is True and len(cfg['source_tasks'])==120,
        'STV1 full source-query authorization required')
    require(not cfg.get('actual_H_allowed',False) and not cfg.get('source_query_pre_allowed',False)
        and not cfg.get('target_U_training_allowed',False),'STV1 forbidden capabilities remain absent')
    return cfg


def contract_digest():
    import full_contract
    return sha(full_contract.PATH)


def variants():
    return [(m,'L',0) for m in MATERIALS]+[(m,r,int(s)) for m in MATERIALS for r in ('J','F') for s in SEEDS]


def endpoint_key(entry):
    return (entry['source_task_id'],entry['material'],entry['rule'],int(entry.get('seed') or 0))


def endpoint_id(entry):
    return '::'.join(map(str,endpoint_key(entry)))


def registry(receipt,cfg):
    entries=receipt.get('endpoint_registry',[])
    expected={(s['id'],m,r,k) for s in cfg['source_tasks'] for m,r,k in variants()}
    keys=[endpoint_key(e) for e in entries]
    require(len(entries)==3360 and len(set(keys))==3360 and set(keys)==expected,
        'STV1 full fixed 120-source 28-endpoint registry')
    for e in entries:
        require(isinstance(e.get('sha256'),str) and len(e['sha256'])==64
            and receipt['files'].get(e['path'])==e['sha256']
            and e['metadata_path'] in receipt['files'],'STV1 model globally bound before query')
    return dict(zip(keys,entries))


def bound(receipt,path,purpose):
    key=rel(path);require(key in receipt['files'],'STV1 global barrier missing '+purpose+': '+key)
    return checked(path,receipt['files'][key],purpose)


def gate(kind,cfg=None):
    require(kind in ('models','predictions'),'STV1 only full model/prediction gates')
    cfg=_cfg() if cfg is None else cfg;path=FULL/(kind+'-complete.json')
    require(fs(path).exists(),'STV1 missing own full '+kind+' barrier')
    signature=(sha(path),contract_digest())
    if _GATES.get(kind,(None,None))[0]==signature:return _GATES[kind][1]
    receipt=sealed(path)
    require(receipt.get('passed') is True and receipt.get('contract_sha256')==signature[1]
        and receipt.get('models')==3360 and receipt.get('source_tasks')==120,
        'STV1 accepted full global barrier and contract')
    require(set(receipt.get('source_task_ids',[]))=={s['id'] for s in cfg['source_tasks']},
        'STV1 complete source scope membership before query')
    if kind=='models':
        registry(receipt,cfg)
        for s in cfg['source_tasks']:
            bound(receipt,OUT/'models'/s['id']/'registry.json','source model registry')
            bound(receipt,OUT/'training-moments'/s['id']/'complete.json','frozen training-moment formula/results')
    else:
        require(receipt.get('rows')==80640 and receipt.get('labels_read') is False
            and receipt.get('models_complete_sha256')==sha(FULL/'models-complete.json'),
            'STV1 all 80640 predictions precede any labels')
        bound(receipt,FULL/'predictions/visits.parquet','complete physical prediction payload')
    _GATES[kind]=(signature,receipt)
    return receipt


def registered_source(task,cfg):
    tasks={s['id']:s for s in cfg['source_tasks']};parents={r['id']:r for r in cfg['roles']}
    require(task.get('kind')=='source' and task.get('id') in tasks and task==tasks[task['id']],
        'STV1 exact registered source scope')
    parent=parents[task['parent_role_id']]
    require(set(task['train_contents']).isdisjoint(task['validation_contents'])
        and set(task['train_contents'])|set(task['validation_contents'])==set(parent['train_contents'])
        and not set(parent['validation_contents'])&(set(task['train_contents'])|set(task['validation_contents']))
        and task['excluded_deployment']==parent['target']
        and task['query_deployment'] not in task['sources']
        and task['excluded_deployment'] not in [*task['sources'],task['query_deployment']],
        'STV1 source train/query contents and deployment permissions')
    return parent


def query(task,kind):
    """A narrow existing producer read. Numeric common loader stays unchanged."""
    guard();require(kind in ('post','label'),'STV1 no query-pre, H or target-U reader')
    cfg=_cfg();registered_source(task,cfg)
    barrier='models' if kind=='post' else 'predictions';gate(barrier,cfg)
    name='source-query-'+kind;entry=cfg['source_entries'][task['id']]['packages'][name]
    path=ROOT/entry['path'];side=ROOT/entry['metadata_path']
    require(path.name==name+'.parquet' and '/packages/source/' in rel(path),
        'STV1 exact historical source query partition, no inferred path')
    expected=entry.get('metadata_sha256')
    if expected is None:expected=cfg['fixed'][rel(side)]
    checked(side,expected,'STV1 certified query sidecar');meta=read(side)
    columns=POST_COLUMNS if kind=='post' else LABEL_COLUMNS
    require(meta['role_id']==task['id'] and meta['kind']==name and meta['rows']==24
        and meta['sha256']==entry['sha256'] and set(columns)<=set(meta['columns']),
        'STV1 exact source query producer/schema')
    checked(path,entry['sha256'],'STV1 source-query-'+kind+' after own global barrier')
    frame=pq.ParquetFile(fs(path)).read(columns=columns).to_pandas()
    require(len(frame)==24 and frame.visit_id.is_unique and not frame[columns].isna().any().any(),
        'STV1 twenty-four distinct finite source-query visits')
    if kind=='post':
        frame=frame.rename(columns=dict(zip(POST_COLUMNS[1:],REPCOLS)))
        require(list(frame)==['visit_id',*REPCOLS] and np.isfinite(frame[REPCOLS].to_numpy(float)).all(),
            'STV1 post inference receives no label/content/mask/pre')
    else:
        y=truths(frame)
        require(set(frame.content_id)==set(task['validation_contents'])
            and not set(frame.content_id)&set(task['train_contents'])
            and frame.groupby('content_id').size().eq(4).all()
            and set(frame.protocol)=={task['query_deployment']}
            and set(y)==set(range(6)) and int(frame.is_U.sum())==8
            and np.array_equal(frame.is_U.to_numpy(bool),np.isin(y,task['missing'])),
            'STV1 source query labels match held contents, actual deployment and U8/C16')
    READS.append(dict(path=rel(path),purpose='STV1-source-query-'+kind+'-after-own-global-'+barrier,
        source_task_id=task['id'],query_deployment=task['query_deployment'],rows=24,columns=columns,
        sha256=entry['sha256'],barrier=rel(FULL/(barrier+'-complete.json')),
        barrier_sha256=sha(FULL/(barrier+'-complete.json')),actual_H_reads=0,source_query_pre_reads=0,
        target_U_training_numeric_reads=0))
    return frame
