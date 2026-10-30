"""PSD1 deferred post-only inference and one-way scoring capabilities.

The pilot has no H reader.  This separately authorized module opens H-post
only after all 2,460 physical endpoints, source selections and frequency maps
are sealed.  H labels are opened only after all 59,040 predictions are sealed.
No fitting, rescaling, class-position intervention or pre input occurs here.
"""
if __package__:
    from .common import *
else:
    from common import *

FULL = OUT/'full'
CONTRACT_PATH = OUT/'manifests/full-recovery-contract.json'
ROLE_COUNT, VARIANTS_PER_ROLE, VISITS_PER_ROLE = 60, 41, 24
ENDPOINTS, ROWS, TRAINED, REUSED = 2460, 59040, 2040, 420
PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
PREDICTION_COLS = ['role_id','target','group','arm','seed','visit_id','prediction',
                   *SCORE_COLS,*LOGP_COLS,*PROB_COLS]
SCORED_COLS = [*PREDICTION_COLS,'content_id','label_id','is_U']
_BARRIER_CACHE = {}


def variants():
    """A seed-zero LR is one endpoint, not three fabricated repetitions."""
    return [(arm,0) for arm in LR_ARMS] + [(arm,int(seed)) for arm in RFF_ARMS for seed in SEEDS]


def _seed(value):
    if value is None: return 0
    return int(value)


def _contract():
    if __package__:
        from . import full_contract
    else:
        import full_contract
    cfg = full_contract.contract()
    require(cfg.get('full_authorized') is True and cfg.get('H_reads_allowed') is True,
            'PSD1 full deferred H authorization required')
    require(cfg.get('H_pre_allowed') is False and cfg.get('target_U_training_allowed') is False,
            'PSD1 H-pre and target-U training capabilities remain absent')
    require(cfg['arms']==ARMS and cfg.get('frequency_seeds')==list(SEEDS)
            and len(cfg['roles'])==ROLE_COUNT and len({r['id'] for r in cfg['roles']})==ROLE_COUNT,
            'PSD1 fixed full role/arm/seed inventory')
    require(len(LR_ARMS)==11 and len(RFF_ARMS)==10 and len(ARMS)==21
            and len(variants())==41 and len(set(variants()))==41,
            'PSD1 21 logical rules and 41 physical variants')
    return cfg


def _source(path,cfg,purpose):
    """A fixed producer member; this does not grant an arbitrary H reader."""
    path=Path(path);key=rel(path);lower=key.lower()
    require('h-pre' not in lower and 'target-u' not in lower,'PSD1 forbidden deferred input')
    require(key in cfg['fixed'],'PSD1 full input lacks authenticated producer: '+key)
    return checked(path,cfg['fixed'][key],purpose)


def _header(receipt,cfg,kind,contract_sha):
    require(kind in {'models','predictions'},'PSD1 registered global barrier kind')
    require(receipt.get('passed') is True and receipt.get('contract_sha256')==contract_sha,
            'PSD1 global barrier accepted and bound to full contract')
    require(receipt.get('roles')==ROLE_COUNT and receipt.get('arms')==len(ARMS)
            and receipt.get('endpoints')==ENDPOINTS
            and receipt.get('physical_variants',VARIANTS_PER_ROLE)==VARIANTS_PER_ROLE,
            'PSD1 complete 2,460-endpoint barrier')
    require(len(cfg['roles'])==ROLE_COUNT,'PSD1 complete global role registry')
    if kind=='models':
        require(receipt.get('trained_classifiers')==TRAINED and receipt.get('reused')==REUSED,
                'PSD1 every formal new/reused classifier precedes H')
        require(receipt.get('source_selection_classifiers')==2160 and receipt.get('source_tasks')==120,
                'PSD1 all legal source selections precede H')
    else:
        require(receipt.get('rows')==ROWS and receipt.get('H_labels_read') is False,
                'PSD1 all 59,040 predictions precede label scoring')


def _validate_registry(registry,cfg):
    expected={(r['id'],arm,seed) for r in cfg['roles'] for arm,seed in variants()}
    actual=[(e.get('role_id',e.get('rid')),e.get('arm'),_seed(e.get('seed'))) for e in registry]
    require(len(registry)==ENDPOINTS and len(set(actual))==ENDPOINTS and set(actual)==expected,
            'PSD1 full 60-role x 41-variant endpoint registry')
    require(sum(e.get('reused') is True for e in registry)==REUSED,
            'PSD1 exactly 420 frozen historical endpoints')
    for entry in registry:
        require(entry['arm'] in ARMS and isinstance(entry.get('path'),str)
                and isinstance(entry.get('sha256'),str) and len(entry['sha256'])==64,
                'PSD1 registered endpoint identity and digest')
        require(entry.get('reused') is (entry['arm'] in OLD_LR_ARMS),
                'PSD1 seven historical rules and34 new physical variants remain distinct')
        if entry['arm'] in LR_ARMS:
            require(_seed(entry.get('seed'))==0,'PSD1 LR has only the physical seed-zero endpoint')
        else:
            require(_seed(entry.get('seed')) in SEEDS and entry.get('reused') is not True,
                    'PSD1 RFF endpoint uses a registered real seed')
    return {(e.get('role_id',e.get('rid')),e['arm'],_seed(e.get('seed'))):e for e in registry}


def _bound(receipt,path,message):
    path=Path(path);key=rel(path)
    require(key in receipt['files'],'PSD1 global seal missing '+message+': '+key)
    return checked(path,receipt['files'][key],message)


def _coordinate_paths(entry):
    rid=entry.get('role_id',entry.get('rid'))
    path=ROOT/entry['coordinate_path'] if entry.get('coordinate_path') else GBD/'materials'/rid/'bundle.pt'
    side=ROOT/entry['coordinate_metadata'] if entry.get('coordinate_metadata') else path.with_suffix('.json')
    return path,side


def _barrier(kind,cfg):
    """Validate immutable global metadata once; each used payload is rechecked."""
    marker=FULL/(kind+'-complete.json')
    require(marker.exists(),'PSD1 missing full '+kind+' barrier')
    signature=(sha(marker),sha(CONTRACT_PATH))
    cached=_BARRIER_CACHE.get(kind)
    if cached is not None and cached[0]==signature:
        return cached[1]
    receipt=sealed(marker)
    _header(receipt,cfg,kind,signature[1])
    require(bool(receipt.get('files')),'PSD1 barrier requires immutable member inventory')
    if kind=='models':
        registry=_validate_registry(receipt.get('endpoint_registry',[]),cfg)
        for r in cfg['roles']:
            source=OUT/'selection'/r['id']/'complete.json'
            _bound(receipt,source,'role-local source selection complete')
            selected=sealed(source)
            require(selected.get('passed') is True and selected.get('role_id')==r['id']
                    and selected.get('models')==36 and selected.get('rows')==864,
                    'PSD1 role source selection must be complete before H')
            choices=OUT/'selection'/r['id']/'choices.json'
            require(rel(choices) in selected['files'],
                    'PSD1 selected kappa file must be a direct source selection member')
            basis=OUT/'materials'/r['id']/'basis.pt'
            _bound(receipt,basis,'frozen role frequency basis')
            _bound(receipt,basis.with_suffix('.json'),'frozen frequency metadata')
            for arm,seed in variants():
                e=registry[(r['id'],arm,seed)]
                require(receipt['files'].get(e['path'])==e['sha256'],
                        'PSD1 endpoint payload bound to global seal')
                side=e.get('metadata_path',e.get('metadata'))
                require(isinstance(side,str) and side in receipt['files'],
                        'PSD1 endpoint original metadata bound to global seal')
                if e.get('reused'):
                    old=cfg['reuse_endpoints'][r['id']][arm]
                    require(e['path']==old['path'] and e['sha256']==old['sha256'],
                            'PSD1 reused endpoint exactly matches certified original')
                    certificate=ROOT/e['reuse_certificate']
                    _bound(receipt,certificate,'original-risk reuse certificate')
                    coord,cside=_coordinate_paths(e)
                    _bound(receipt,coord,'historical frozen preprocessing')
                    _bound(receipt,cside,'historical preprocessing metadata')
    else:
        require(receipt.get('models_complete_sha256')==sha(FULL/'models-complete.json'),
                'PSD1 global predictions bind complete models')
        _bound(receipt,FULL/'predictions/visits.parquet','all physical predictions')
        for r in cfg['roles']:
            _bound(receipt,FULL/'predictions'/r['id']/'complete.json','role predictions complete')
    _BARRIER_CACHE[kind]=(signature,receipt)
    return receipt


def h_package(r,kind):
    """The sole actual-H reader: exact post/labels after their global barrier."""
    require(kind in {'H-post','H-label'},'PSD1 only H-post/H-label capabilities exist')
    guard();cfg=_contract();registered={v['id']:v for v in cfg['roles']}
    require(r.get('id') in registered and r==registered[r['id']],
            'PSD1 caller modified registered H role')
    barrier_kind='models' if kind=='H-post' else 'predictions'
    _barrier(barrier_kind,cfg)
    entry=cfg.get('packages',{}).get(r['id'],{}).get(kind)
    require(isinstance(entry,dict) and entry.get('path') and entry.get('metadata_path'),
            'PSD1 exact H package authority required')
    path,side=ROOT/entry['path'],ROOT/entry['metadata_path']
    require(path.name==kind+'.parquet','PSD1 explicit partitioned H package name')
    meta=read(_source(side,cfg,'PSD1 deferred H metadata'))
    columns=['visit_id',*(['Z167-POS_'+v for v in REPCOLS] if kind=='H-post' else ['content_id','label_id'])]
    require(meta.get('role_id')==r['id'] and meta.get('kind')==kind and meta.get('rows')==24
            and set(columns)<=set(meta['columns']) and meta['sha256']==cfg['fixed'][rel(path)]
            and meta['sha256']==entry['sha256'], 'PSD1 deferred H exact schema/role/digest')
    _source(path,cfg,'PSD1 deferred '+kind)
    frame=ds.dataset(str(fs(path))).to_table(columns=columns).to_pandas()
    require(len(frame)==VISITS_PER_ROLE and frame.visit_id.is_unique
            and not frame[columns].isna().any().any(),'PSD1 H 24 distinct finite member identities')
    # common.audit_read intentionally rejects H in the pilot.  This append is
    # narrow and follows the checked full contract and the appropriate seal.
    READS.append(dict(path=rel(path),purpose='PSD1-full-'+kind+'-after-global-barrier',
        role_id=r['id'],package=kind,side='post' if kind=='H-post' else 'metadata',
        columns=columns,rows=24,contents=sorted(r['validation_contents']),
        immutable_role_partition=True,filtered_before_numeric=True,
        barrier=rel(FULL/(barrier_kind+'-complete.json')),
        barrier_sha256=sha(FULL/(barrier_kind+'-complete.json')),sha256=meta['sha256'],
        H_pre_reads=0,target_U_training_numeric_reads=0))
    if kind=='H-post':
        frame=frame.rename(columns=dict(zip(columns[1:],REPCOLS)))
        require(list(frame)==['visit_id',*REPCOLS]
                and np.isfinite(frame[REPCOLS].to_numpy(dtype=np.float64)).all(),
                'PSD1 inference receives only post numerical coordinates')
    else:
        y=truths(frame)
        require(set(frame.content_id)==set(r['validation_contents'])
                and not set(frame.content_id)&set(r['train_contents'])
                and frame.groupby('content_id').size().eq(4).all()
                and set(y)==set(range(6)),'PSD1 H global held-content/label membership')
        frame['is_U']=np.isin(y,r['missing'])
        require(int(frame.is_U.sum())==8,'PSD1 eight true U visits per role')
    return frame


def _load_tensor(path,receipt,purpose,**meta):
    path=_bound(receipt,path,purpose)
    audit_read(path,'PSD1-full-'+purpose,sha256=receipt['files'][rel(path)],
               barrier=rel(FULL/'models-complete.json'),**meta)
    with fs(path).open('rb') as handle:
        return torch.load(handle,map_location=device(),weights_only=True)


def _role_basis(rid,receipt,cache):
    key=('basis',rid)
    if key not in cache:
        path=OUT/'materials'/rid/'basis.pt';side=path.with_suffix('.json')
        _bound(receipt,side,'role frequency metadata')
        meta=read(side)
        require(meta['sha256']==receipt['files'][rel(path)] and meta['role_id']==rid,
                'PSD1 frozen frequency role/hash')
        basis=_load_tensor(path,receipt,'frozen-frequency-map',role_id=rid)
        require(basis.get('pairs')==32 and basis.get('dimensions')==231
                and set(basis['seedmaps'])=={str(s) for s in SEEDS},
                'PSD1 frozen three-seed32-pair basis')
        cache[key]=basis
    return cache[key]


def _load_endpoint(entry,receipt,cfg,cache):
    rid=entry.get('role_id',entry.get('rid'));arm=entry['arm'];seed=_seed(entry.get('seed'))
    path=ROOT/entry['path'];side=ROOT/entry.get('metadata_path',entry.get('metadata'))
    _bound(receipt,side,'classifier original metadata')
    meta=read(side);op=meta.get('optimizer',{})
    expected_d=167 if arm in LR_ARMS else 231
    require(meta.get('sha256')==entry['sha256'] and meta.get('role_id')==rid
            and op.get('accepted') is True and op.get('dimensions')==expected_d
            and op.get('max_gradient',float('inf'))<=1e-5
            and op.get('objective_replay_error',float('inf'))<1e-10
            and op.get('gradient_replay_error',float('inf'))<1e-10,
            'PSD1 only original-risk accepted parameters may predict H')
    require(math.isfinite(float(op['t']))
            and ('t' not in meta or float(meta['t'])==float(op['t']))
            and ('t' not in entry or float(entry['t'])==float(op['t'])),
            'PSD1 original endpoint classification regularization/risk retained')
    model=_load_tensor(path,receipt,'sealed-classifier',role_id=rid,arm=arm,seed=seed)
    if entry.get('reused'):
        certificate=read(_bound(receipt,ROOT/entry['reuse_certificate'],'original-risk reuse certificate'))
        require(certificate.get('passed') is True and certificate.get('role_id')==rid
                and certificate.get('arm')==arm and certificate.get('source_path')==entry['path']
                and certificate.get('source_sha256')==entry['sha256'] and certificate.get('metadata')==meta
                and certificate.get('training_unchanged') is True,
                'PSD1 exact frozen historical LR alias/certificate')
        coord,cside=_coordinate_paths(entry);key=('coordinate',rel(coord))
        if key not in cache:
            _bound(receipt,cside,'historical coordinate metadata');cm=read(cside)
            require(cm.get('sha256')==receipt['files'][rel(coord)] and cm.get('role_id')==rid,
                    'PSD1 original frozen coordinate role/hash')
            original=_load_tensor(coord,receipt,'historical-frozen-preprocessing',role_id=rid,
                complete_tensor_loaded=True,used_fields=['mu','scale'],refitted=False)
            cache[key]={k:original[k] for k in ['mu','scale']};del original
        for k,v in cache[key].items():
            if k in model:require(torch.equal(model[k],v),'PSD1 historical preprocessing unchanged')
        model=dict(model,**cache[key])
    else:
        require(meta.get('arm')==arm and _seed(meta.get('seed'))==seed,
                'PSD1 new full endpoint arm/seed identity')
    if arm in RFF_ARMS:
        basis=_role_basis(rid,receipt,cache)
        require(seed in SEEDS and model.get('seed')==seed and int(model.get('Fourier_dimensions',0))==64
                and torch.equal(model['omega'],basis['seedmaps'][str(seed)]['omega'])
                and float(model['h'])==float(basis['h']),
                'PSD1 inference uses the exactly trained frozen frequency map')
        key=('choices',rid)
        if key not in cache:
            source=OUT/'selection'/rid/'complete.json'
            _bound(receipt,source,'role-local source selection complete')
            selected=sealed(source);choice_path=source.parent/'choices.json'
            require(rel(choice_path) in selected['files'],
                    'PSD1 frozen choice source lacks direct producer authority')
            checked(choice_path,selected['files'][rel(choice_path)],'PSD1 immutable source-only kappa selection')
            choice_meta=read(choice_path)
            require(choice_meta.get('passed') is True and choice_meta.get('role_id')==rid
                    and choice_meta['choices']==selected['choices'],
                    'PSD1 selected kappa metadata exactly matches its sealed source decision')
            cache[key]=choice_meta['choices']
        choices=cache[key]
        expected=choices['kappa_RR'] if arm=='RR-RFF' else choices['kappa_S'] if arm=='S-RFF' else choices['kappa_shared']
        require(float(model['kappa'])==float(meta['kappa'])==float(expected)
                and (entry.get('kappa') is None or float(entry['kappa'])==float(expected)),
                'PSD1 frozen role-local kappa selection; no H selection')
    return model


def prediction_frame(model,query):
    """Fixed numerical interface; accepts no truth, pre or C/U routing input."""
    require(set(query.columns)=={'visit_id',*REPCOLS},'PSD1 classifier query must contain post only')
    require(set(model)>={'weight','bias','mu','scale'},'PSD1 frozen model preprocessing required')
    dimensions=int(model['weight'].shape[1])
    require(dimensions in (167,231) and model['weight'].shape==(6,dimensions)
            and model['bias'].shape==(6,) and model['mu'].shape==model['scale'].shape==(167,),
            'PSD1 six-class167/231 endpoint shapes')
    names=['weight','bias','mu','scale']+(['omega'] if dimensions==231 else [])
    require(all(torch.is_tensor(model[k]) and model[k].is_cuda and model[k].dtype==torch.float64
                and bool(torch.isfinite(model[k]).all()) for k in names)
            and bool((model['scale']>0).all()),'PSD1 finite CUDA64 inference tensors/scale')
    raw=tensor(query[REPCOLS].to_numpy(dtype=np.float64))
    with torch.no_grad():
        x=(raw-model['mu'])/model['scale']
        if dimensions==231:
            require(model['omega'].shape==(32,167),'PSD1 exactly32 frozen frequency pairs')
            angles=x@model['omega'].T
            phi=torch.cat([angles.cos(),angles.sin()],1)/math.sqrt(32)
            x=torch.cat([x,phi],1)
        logits=x@model['weight'].T+model['bias'];logp=logits.log_softmax(1);prob=logp.exp()
    require(all(bool(torch.isfinite(v).all()) for v in [x,logits,logp,prob])
            and float((prob.sum(1)-1).abs().max())<=1e-12,'PSD1 finite post-only probability output')
    result=pd.DataFrame(logits.cpu().numpy(),columns=SCORE_COLS)
    result[LOGP_COLS]=logp.cpu().numpy();result[PROB_COLS]=prob.cpu().numpy()
    result['prediction']=logits.argmax(1).cpu().numpy()
    result['visit_id']=query.visit_id.astype(str).to_numpy()
    return result


def _partition(frame,r):
    require(list(frame.columns)==PREDICTION_COLS and len(frame)==VARIANTS_PER_ROLE*VISITS_PER_ROLE,
            'PSD1 complete984-row role prediction partition')
    require(not frame.duplicated(['arm','seed','visit_id']).any()
            and set(zip(frame.arm,frame.seed.astype(int)))==set(variants())
            and frame.groupby(['arm','seed']).size().eq(24).all(),
            'PSD1 unique 41 complete24-visit prediction variants')
    require(set(frame.role_id)=={r['id']} and set(frame.target)=={r['target']}
            and set(frame.group)=={r['group']} and frame.visit_id.nunique()==24,
            'PSD1 prediction role and visit identity')
    values=frame[[*SCORE_COLS,*LOGP_COLS,*PROB_COLS]].to_numpy(dtype=np.float64)
    require(np.isfinite(values).all() and np.all((frame.prediction>=0)&(frame.prediction<6))
            and np.array_equal(frame.prediction.to_numpy(),frame[SCORE_COLS].to_numpy().argmax(1))
            and np.max(np.abs(frame[PROB_COLS].sum(1).to_numpy()-1))<=1e-12,
            'PSD1 complete finite scored/probability predictions')


def predict():
    guard();cfg=_contract();receipt=_barrier('models',cfg)
    if (FULL/'predictions-complete.json').exists():return _barrier('predictions',cfg)
    registry=_validate_registry(receipt['endpoint_registry'],cfg)
    frames=[];markers=[]
    for index,r in enumerate(cfg['roles'],1):
        guard();directory=FULL/'predictions'/r['id'];marker=directory/'complete.json'
        if marker.exists():
            m=sealed(marker)
            require(m.get('role_id')==r['id'] and m.get('rows')==984
                    and m.get('models_complete_sha256')==sha(FULL/'models-complete.json')
                    and m.get('H_labels_read') is False,'PSD1 compatible immutable role predictions')
            frame=pd.read_parquet(fs(directory/'visits.parquet'))
        else:
            query=h_package(r,'H-post');parts=[];cache={}
            for arm,seed in variants():
                model=_load_endpoint(registry[(r['id'],arm,seed)],receipt,cfg,cache)
                actual=prediction_frame(model,query)
                actual['role_id']=r['id'];actual['target']=r['target'];actual['group']=r['group']
                actual['arm']=arm;actual['seed']=int(seed)
                parts.append(actual[PREDICTION_COLS]);del model
            frame=pd.concat(parts,ignore_index=True);_partition(frame,r)
            payload=directory/'visits.parquet';save(frame,payload)
            seal(marker,[payload],role_id=r['id'],rows=984,arms=21,physical_variants=41,
                 models_complete_sha256=sha(FULL/'models-complete.json'),H_labels_read=False,
                 H_pre_reads=0,target_U_training_numeric_reads=0)
        _partition(frame,r);frames.append(frame);markers.append(marker)
        progress('PSD1_full_H_post_role_complete',completed=index,total=ROLE_COUNT,
                 prediction_rows=index*984,full_experiment_started=True)
    combined=pd.concat(frames,ignore_index=True)
    require(len(combined)==ROWS and not combined.duplicated(['role_id','arm','seed','visit_id']).any(),
            'PSD1 all59040 unique physical post-only predictions')
    payload=FULL/'predictions/visits.parquet';save(combined,payload)
    seal(FULL/'predictions-complete.json',[payload,*markers],roles=60,arms=21,physical_variants=41,
        endpoints=2460,rows=59040,contract_sha256=sha(CONTRACT_PATH),
        models_complete_sha256=sha(FULL/'models-complete.json'),H_labels_read=False,
        H_pre_reads=0,target_U_training_numeric_reads=0,probabilities_averaged=False,new_optimization=False)
    return _barrier('predictions',cfg)


def score():
    guard();cfg=_contract();_barrier('predictions',cfg)
    marker=FULL/'scoring-input-complete.json'
    if marker.exists():
        existing=sealed(marker)
        require(existing.get('rows')==ROWS and existing.get('endpoints')==ENDPOINTS
                and existing.get('predictions_complete_sha256')==sha(FULL/'predictions-complete.json')
                and existing.get('contract_sha256')==sha(CONTRACT_PATH),
                'PSD1 compatible scored input seal')
        return existing
    pred=pd.read_parquet(fs(FULL/'predictions/visits.parquet'))
    require(len(pred)==ROWS and 'content_id' not in pred and 'label_id' not in pred,
            'PSD1 label-free global prediction payload')
    parts=[]
    for r in cfg['roles']:
        guard();current=pred[pred.role_id.eq(r['id'])].copy();_partition(current,r)
        truth=h_package(r,'H-label')
        joined=current.merge(truth,on='visit_id',how='left',validate='many_to_one')
        require(len(joined)==984 and not joined[['content_id','label_id','is_U']].isna().any().any()
                and joined.groupby(['arm','seed']).is_U.sum().eq(8).all(),
                'PSD1 all predictions score against their own24 held visits')
        parts.append(joined[SCORED_COLS])
    scored=pd.concat(parts,ignore_index=True)
    require(len(scored)==ROWS and scored.is_U.dtype==bool,'PSD1 complete scored seed/label registry')
    payload=FULL/'scored/visits.parquet';save(scored,payload)
    seal(marker,[payload],roles=60,arms=21,physical_variants=41,endpoints=2460,rows=59040,
        contract_sha256=sha(CONTRACT_PATH),predictions_complete_sha256=sha(FULL/'predictions-complete.json'),
        H_pre_reads=0,target_U_training_numeric_reads=0,training_or_selection_after_H=False)
    return read(marker)


def run():
    predict();return score()


def synthetic_test():
    """Pure registry/header/capability negatives; no packages or files opened."""
    roles=[dict(id='synthetic-role-'+str(i)) for i in range(60)]
    cfg=dict(roles=roles)
    registry=[]
    for r in roles:
        for arm,seed in variants():
            registry.append(dict(role_id=r['id'],arm=arm,seed=seed,reused=arm in OLD_LR_ARMS,
                path='synthetic/'+r['id']+'/'+arm+'.pt',sha256='a'*64))
    _validate_registry(registry,cfg)
    negative=[]
    for name,value in [('missing-one',registry[:-1]),('duplicate-one',registry[:-1]+registry[:1])]:
        try:_validate_registry(value,cfg)
        except RuntimeError:negative.append(name)
        else:raise RuntimeError('PSD1 bad registry accepted: '+name)
    malformed=[dict(v) for v in registry]
    malformed[-1]['seed']=0
    try:_validate_registry(malformed,cfg)
    except RuntimeError:negative.append('RFF-seed-zero')
    else:raise RuntimeError('PSD1 RFF zero seed accepted')
    header=dict(passed=True,roles=60,arms=21,physical_variants=41,endpoints=2460,
                trained_classifiers=2040,reused=420,source_selection_classifiers=2160,
                source_tasks=120,contract_sha256='b'*64)
    _header(header,cfg,'models','b'*64)
    for field in ['trained_classifiers','source_selection_classifiers','endpoints']:
        bad=dict(header);bad[field]-=1
        try:_header(bad,cfg,'models','b'*64)
        except RuntimeError:negative.append('incomplete-'+field)
        else:raise RuntimeError('PSD1 incomplete header accepted '+field)
    for kind in ['H-pre','target-U','query-pre']:
        try:h_package({},kind)
        except RuntimeError:negative.append(kind)
        else:raise RuntimeError('PSD1 forbidden H capability accepted '+kind)
    return dict(passed=True,roles=60,logical_rules=21,physical_variants=41,endpoints=2460,
        rows=59040,negative_checks=negative,new_fits=0,H_reads=0,target_U_training_numeric_reads=0)


def synthetic_prediction_test():
    """CUDA64 frozen LR/RFF forward vs independent NumPy; no fitting or H."""
    require(torch.cuda.is_available(),'PSD1 CUDA synthetic prediction test')
    gen=torch.Generator(device=device()).manual_seed(20261027)
    raw=torch.randn((7,167),generator=gen,device=device(),dtype=torch.float64)
    query=pd.DataFrame(raw.cpu().numpy(),columns=REPCOLS);query['visit_id']=['synthetic-'+str(i) for i in range(7)]
    query=query[['visit_id',*REPCOLS]]
    mu=torch.randn((167,),generator=gen,device=device(),dtype=torch.float64)*.1
    scale=torch.rand((167,),generator=gen,device=device(),dtype=torch.float64)+.5
    weight=torch.randn((6,167),generator=gen,device=device(),dtype=torch.float64)*.03
    bias=torch.randn((6,),generator=gen,device=device(),dtype=torch.float64)*.1
    omega=torch.randn((32,167),generator=gen,device=device(),dtype=torch.float64)*.2
    fw=torch.randn((6,64),generator=gen,device=device(),dtype=torch.float64)*.04
    models=[dict(weight=weight,bias=bias,mu=mu,scale=scale),
            dict(weight=torch.cat([weight,fw],1),bias=bias,mu=mu,scale=scale,omega=omega)]
    records=[]
    for model in models:
        actual=prediction_frame(model,query);x=(raw.cpu().numpy()-mu.cpu().numpy())/scale.cpu().numpy()
        if model['weight'].shape[1]==231:
            angle=x@omega.cpu().numpy().T
            x=np.concatenate([x,np.cos(angle)/np.sqrt(32),np.sin(angle)/np.sqrt(32)],axis=1)
        expected=x@model['weight'].cpu().numpy().T+bias.cpu().numpy()
        centered=expected-expected.max(1,keepdims=True)
        logp=centered-np.log(np.exp(centered).sum(1,keepdims=True))
        score_error=float(np.abs(actual[SCORE_COLS].to_numpy()-expected).max())
        logp_error=float(np.abs(actual[LOGP_COLS].to_numpy()-logp).max())
        require(score_error<1e-10 and logp_error<1e-10
                and np.array_equal(actual.prediction.to_numpy(),expected.argmax(1)),
                'PSD1 frozen post-only forward vs NumPy')
        records.append(dict(dimensions=model['weight'].shape[1],score_error=score_error,logp_error=logp_error))
    zero=dict(models[1]);zero['weight']=torch.cat([weight,torch.zeros_like(fw)],1)
    a=prediction_frame(models[0],query);b=prediction_frame(zero,query)
    zero_error=float(np.abs(a[SCORE_COLS].to_numpy()-b[SCORE_COLS].to_numpy()).max())
    require(zero_error<1e-12,'PSD1 zero-Fourier-W prediction exactly recovers LR')
    bad=query.assign(label_id='forbidden')
    try:prediction_frame(models[0],bad)
    except RuntimeError:pass
    else:raise RuntimeError('PSD1 classifier accepted a truth-bearing query')
    badmodel=dict(models[1]);badmodel['omega']=omega[:31]
    try:prediction_frame(badmodel,query)
    except RuntimeError:pass
    else:raise RuntimeError('PSD1 malformed Fourier map accepted')
    return dict(passed=True,synthetic_only=True,forward_checks=records,zero_Fourier_score_error=zero_error,
        truth_column_rejected=True,malformed_omega_rejected=True,device='cuda:0',dtype='float64',
        new_fits=0,H_reads=0,target_U_training_numeric_reads=0)
