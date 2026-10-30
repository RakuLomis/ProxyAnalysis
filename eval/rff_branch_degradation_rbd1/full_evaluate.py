"""RBD1 full, deferred H-post prediction and post-seal diagnostics.

The pilot common.forbidden remains intact.  This module grants only the exact
registered H-post/H-label capabilities after *RBD1's* new global barriers.
No fitting, preprocessing estimation or true-label routing occurs in predict.
"""
from common import *
import assets,features,diagnostics

FULL=OUT/'full'
REPCOLS=[f'x{i:03d}' for i in range(167)]
SCORES=[f'score{i}' for i in range(6)]
LOGPS=[f'logp{i}' for i in range(6)]
PROBS=[f'p{i}' for i in range(6)]
KEYS=['role_id','target','group','material','method','seed','visit_id']
PRED_COLS=[*KEYS,'prediction',*SCORES,*LOGPS,*PROBS]
SCORE_COLS=[*PRED_COLS,'content_id','label_id','is_U']
N_ROLES,N_VARIANTS,N_ROWS=60,124,178560
_BARRIERS={}


def variants():
    return ([(m,'B00',0) for m in MATERIALS]
        +[(m,method,int(s)) for m in MATERIALS for method in ('B10','B01','B11') for s in SEEDS]
        +[(m,rule,int(s)) for m in TRAIN_MATERIALS for rule in RULES for s in SEEDS])


def _cfg():
    import full_contract
    c=full_contract.contract()
    require(c.get('full_authorized') is True and len(c['roles'])==60,'RBD1 explicit full H authorization')
    require(c.get('H_pre_allowed',False) is False and c.get('target_U_training_allowed',False) is False,
        'RBD1 forbidden numerical capabilities remain absent')
    require(c['roles']==contract()['roles'],'RBD1 full exact original sixty role memberships')
    return c


def _contract_sha():
    import full_contract
    return sha(full_contract.PATH)


def _header(value,kind,contract_sha):
    require(kind in ('models','predictions') and value.get('passed') is True
        and value.get('contract_sha256')==contract_sha and value.get('roles')==60,
        'RBD1 accepted own global barrier and full contract')
    if kind=='models':
        require(value.get('new_models')==1440 and value.get('old_endpoints')==2400
            and value.get('nested_checks')==1800,'RBD1 full old/new/nested inventory before H')
    else:
        require(value.get('physical_variants')==124 and value.get('rows')==178560 and value.get('endpoints')==7440
            and value.get('H_labels_read') is False,'RBD1 all physical predictions precede labels')


def _bound(receipt,path,purpose):
    key=rel(path);require(key in receipt['files'],'RBD1 barrier lacks '+purpose+': '+key)
    return checked(path,receipt['files'][key],purpose)


def _new_registry(entries,cfg):
    expected={(r['id'],m,rule,int(s)) for r in cfg['roles']
        for m in TRAIN_MATERIALS for rule in RULES for s in SEEDS}
    actual=[(e['role_id'],e['material'],e['rule'],int(e['seed'])) for e in entries]
    require(len(entries)==1440 and len(set(actual))==1440 and set(actual)==expected,
        'RBD1 complete sixty-role new learning-rule matrix')
    for e in entries:
        require(isinstance(e.get('path'),str) and isinstance(e.get('sha256'),str)
            and len(e['sha256'])==64 and isinstance(e.get('metadata_path'),str),
            'RBD1 registered full endpoint identity')
    return dict(zip(actual,entries))


def _gate(kind,cfg=None):
    cfg=_cfg() if cfg is None else cfg
    path=FULL/(kind+'-complete.json');require(path.exists(),'RBD1 missing own global '+kind+' barrier')
    signature=(sha(path),_contract_sha())
    if kind in _BARRIERS and _BARRIERS[kind][0]==signature:return _BARRIERS[kind][1]
    receipt=sealed(path);_header(receipt,kind,signature[1])
    require(bool(receipt.get('files')),'RBD1 global barrier needs immutable members')
    if kind=='models':
        registry=_new_registry(receipt['new_endpoint_registry'],cfg)
        require(len(assets.index())==2400,'RBD1 all ten old materials and matched LR')
        for r in cfg['roles']:
            rid=r['id'];mp=OUT/'diagnostics'/rid/'complete.json';dp=sealed(_bound(receipt,mp,'old full-role diagnostics'))
            require(dp['role_id']==rid and dp['nested_checks']==30 and dp['all_nested_qualified']
                and dp['all_reconstruction_qualified'],'RBD1 all original risk/nested diagnoses completed')
            for p in (OUT/'diagnostics'/rid/'branch-constants.json',PSD/'materials'/rid/'basis.pt'):
                _bound(receipt,p,'frozen branch constants/frequency basis')
            for material in MATERIALS:
                for seed in (0,*SEEDS):
                    e=assets.index()[(rid,material,int(seed))]
                    require(receipt['files'].get(e['path'])==e['sha256'],
                        'RBD1 old model bound before H')
                    _bound(receipt,ROOT/e['metadata_path'],'old classifier metadata')
            for material in TRAIN_MATERIALS:
                for rule in RULES:
                    for seed in SEEDS:
                        e=registry[(rid,material,rule,int(seed))]
                        require(receipt['files'].get(e['path'])==e['sha256'],'RBD1 new model exact global digest')
                        _bound(receipt,ROOT/e['metadata_path'],'new classifier acceptance metadata')
        receipt['_registry']=registry
    else:
        require(receipt['models_complete_sha256']==sha(FULL/'models-complete.json'),
            'RBD1 predictions bind complete frozen models')
        _bound(receipt,FULL/'predictions/visits.parquet','all physical predictions')
        for r in cfg['roles']:
            _bound(receipt,FULL/'predictions'/r['id']/'complete.json','each role prediction closure')
    _BARRIERS[kind]=(signature,receipt)
    return receipt


def h_package(r,kind):
    """Only exact partitioned post/label files after own global barrier."""
    require(kind in ('H-post','H-label'),'RBD1 only H-post and H-label capabilities exist')
    guard();cfg=_cfg();lookup={v['id']:v for v in cfg['roles']}
    require(r.get('id') in lookup and lookup[r['id']]==r,'RBD1 immutable H role')
    gate='models' if kind=='H-post' else 'predictions';_gate(gate,cfg)
    e=cfg['packages'][r['id']][kind];path=ROOT/e['path']
    side=ROOT/e['metadata_path'] if e.get('metadata_path') else path.with_suffix('.package.json')
    require(path.name==kind+'.parquet' and path.suffix=='.parquet','RBD1 exact registered H partition name')
    for p in (path,side):
        key=rel(p);require(key in cfg['fixed'],'RBD1 H package absent from authenticated full authority')
        checked(p,cfg['fixed'][key],'RBD1 narrow deferred '+kind)
    meta=read(side);columns=['visit_id',*(['Z167-POS_'+v for v in REPCOLS] if kind=='H-post' else ['content_id','label_id'])]
    require(meta['role_id']==r['id'] and meta['kind']==kind and meta['rows']==24
        and set(columns)<=set(meta['columns']) and meta['sha256']==e['sha256']==digest(cfg['fixed'][rel(path)]),
        'RBD1 deferred H exact schema and producer')
    frame=pq.ParquetFile(fs(path)).read(columns=columns).to_pandas()
    require(len(frame)==24 and frame.visit_id.is_unique and not frame[columns].isna().any().any(),
        'RBD1 complete twenty-four H visits')
    READS.append(dict(path=rel(path),purpose='RBD1-full-'+kind+'-after-own-global-barrier',role_id=r['id'],
        package=kind,columns=columns,rows=24,sha256=meta['sha256'],
        barrier=rel(FULL/(gate+'-complete.json')),barrier_sha256=sha(FULL/(gate+'-complete.json')),
        H_pre_reads=0,target_U_training_numeric_reads=0,post_only_inference=kind=='H-post'))
    if kind=='H-post':
        frame=frame.rename(columns=dict(zip(columns[1:],REPCOLS)))
        require(list(frame)==['visit_id',*REPCOLS] and np.isfinite(frame[REPCOLS].to_numpy(float)).all(),
            'RBD1 post-only finite numerical prediction input')
    else:
        require(set(frame.content_id)==set(r['validation_contents'])
            and not set(frame.content_id)&set(r['train_contents'])
            and frame.groupby('content_id').size().eq(4).all(),'RBD1 global held-content label support')
        labels=frame.label_id.map(dict(zip(LABELS,range(6))))
        require(labels.notna().all() and set(labels)==set(range(6)),'RBD1 original six H businesses')
        frame['is_U']=np.isin(labels.to_numpy(int),r['missing'])
        require(int(frame.is_U.sum())==8,'RBD1 true eight U held visits')
    return frame


def _as_prediction(scores,visits):
    require(scores.shape==(len(visits),6) and scores.is_cuda and scores.dtype==torch.float64
        and bool(torch.isfinite(scores).all()),'RBD1 finite six-class CUDA64 scores')
    lp=scores.log_softmax(1);prob=lp.exp();raw=scores.detach().cpu().numpy()
    lpa=lp.detach().cpu().numpy();pa=prob.detach().cpu().numpy()
    return pd.DataFrame(dict(visit_id=list(map(str,visits)),prediction=raw.argmax(1),
        **{k:raw[:,j] for j,k in enumerate(SCORES)},**{k:lpa[:,j] for j,k in enumerate(LOGPS)},
        **{k:pa[:,j] for j,k in enumerate(PROBS)}))


def prediction_frame(model,query):
    """Numerical interface is post167+visit identity, never truth or routing."""
    require(set(query)=={'visit_id',*REPCOLS},'RBD1 frozen classifier rejects truth/pre/routing fields')
    require(model['weight'].shape==(6,231) and model['bias'].shape==(6,)
        and model['mu'].shape==model['scale'].shape==(167,) and model['omega'].shape==(32,167),
        'RBD1 unified new classifier coordinates')
    require(all(torch.is_tensor(model[k]) and model[k].is_cuda and model[k].dtype==torch.float64
        and bool(torch.isfinite(model[k]).all()) for k in ['weight','bias','mu','scale','omega'])
        and bool((model['scale']>0).all()),'RBD1 finite frozen CUDA64 inference parameters')
    x=(tensor(query[REPCOLS].to_numpy(float))-model['mu'])/model['scale']
    angle=x@model['omega'].T;phi=torch.cat([angle.cos(),angle.sin()],1)/math.sqrt(32)
    return _as_prediction(x@model['weight'][:,:167].T+phi@model['weight'][:,167:].T+model['bias'],query.visit_id)


def _old_predictions(cfg):
    e=cfg['old_predictions'];path=ROOT/e['path'];key=rel(path)
    require(key in cfg['fixed'] and e['sha256']==digest(cfg['fixed'][key]),'RBD1 certified old label-free predictions')
    checked(path,e['sha256'],'RBD1 original B00/B11 prediction cache')
    old=pd.read_parquet(fs(path))
    require(len(old)==59040 and not any(v in old for v in ['label_id','content_id','is_U','true_class']),
        'RBD1 reuse only original label-free numerical predictions')
    READS.append(dict(path=key,purpose='RBD1 old label-free B00/B11 after own model barrier',
        sha256=e['sha256'],rows=len(old),H_labels_read=False))
    old=old[old.arm.ne('L-P-OLD-LR')].copy();require(len(old)==57600,'RBD1 no invented old L-P-RFF')
    require(not old.duplicated(['role_id','arm','seed','visit_id']).any(),'RBD1 unique original prediction cache')
    return old


def _reuse_prediction(actual,old,r,material,method,seed):
    arm=material+('-LR' if method=='B00' else '-RFF')
    found=old[old.role_id.eq(r['id']) & old.arm.eq(arm) & old.seed.eq(int(seed))]
    require(len(found)==24 and set(found.visit_id)==set(actual.visit_id),'RBD1 same-role/material cached prediction membership')
    found=found.set_index('visit_id').loc[actual.visit_id].reset_index()
    a=actual[SCORES].to_numpy(float);b=found[SCORES].to_numpy(float)
    centered=(a-b)-(a-b).mean(1,keepdims=True)
    require(np.max(np.abs(centered))<1e-10
        and np.max(np.abs(actual[LOGPS].to_numpy(float)-found[LOGPS].to_numpy(float)))<1e-10
        and np.max(np.abs(actual[PROBS].to_numpy(float)-found[PROBS].to_numpy(float)))<1e-10
        and np.array_equal(actual.prediction.to_numpy(int),found.prediction.to_numpy(int)),
        'RBD1 old B00/B11 exact numerical prediction replay')
    return found[['visit_id','prediction',*SCORES,*LOGPS,*PROBS]].copy()


def _load_new(entry,receipt,r,p):
    path=ROOT/entry['path'];mp=ROOT/entry['metadata_path'];_bound(receipt,mp,'new original acceptance')
    meta=read(mp);op=meta['optimizer'];m,rule,seed=entry['material'],entry['rule'],int(entry['seed'])
    require(meta['sha256']==entry['sha256'] and meta['role_id']==r['id'] and meta['material']==m
        and meta['rule']==rule and int(meta['seed'])==seed and meta.get('engineering') is None
        and op['accepted'] and op['max_gradient']<=1e-5
        and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
        'RBD1 only accepted scientific new model may predict H')
    _bound(receipt,path,'new classifier frozen before H')
    READS.append(dict(path=rel(path),purpose='RBD1 full accepted new classifier',role_id=r['id'],
        sha256=entry['sha256'],material=m,rule=rule,seed=seed))
    with fs(path).open('rb') as h:state=torch.load(h,map_location=device(),weights_only=True)
    require(state['weight'].shape==(6,231) and state['bias'].shape==(6,)
        and state['rule']==rule and state['material']==m and int(state['seed'])==seed
        and torch.equal(state['mu'],p['mu']) and torch.equal(state['scale'],p['scale'])
        and torch.equal(state['omega'],p['basis']['seedmaps'][str(seed)]['omega'])
        and float(state['h'])==float(p['basis']['h']) and float(meta['t'])==float(p['t']),
        'RBD1 new inference no refitting or scale/map change')
    old=p['endpoints'][(m,0)];oldentry=p['endpoint_entries'][(m,0)]
    kappa=float(p['endpoint_meta'][(m,seed)]['kappa'])
    require(float(state['kappa_old'])==float(meta['kappa_old'])==kappa
        and meta['old_LR_path']==oldentry['path'] and meta['old_LR_sha256']==oldentry['sha256']
        and meta['training_material_fingerprint']==p['materials'][m]['fingerprint'],
        'RBD1 new model retains old kappa, matched LR and training material')
    if rule=='LOCK':require(torch.equal(state['weight'][:,:167],old['weight'])
        and torch.equal(state['bias'],old['bias']),'RBD1 LOCK truly freezes original W/b')
    return state


def _partition(frame,r):
    expected=set(variants());actual=set(frame[['material','method','seed']].itertuples(index=False,name=None))
    require(len(frame)==2976 and actual==expected and len(expected)==124
        and frame.groupby(['material','method','seed']).size().eq(24).all()
        and frame.visit_id.nunique()==24 and not frame.duplicated(['material','method','seed','visit_id']).any(),
        'RBD1 complete role 124 physical variants x24')
    require(set(frame.role_id)=={r['id']} and set(frame.target)=={r['target']} and set(frame.group)=={r['group']},
        'RBD1 prediction role metadata remains separate from classifier input')


def predict():
    guard();cfg=_cfg();barrier=_gate('models',cfg);marker=FULL/'predictions-complete.json'
    if marker.exists():return _gate('predictions',cfg)
    old=_old_predictions(cfg);parts=[];files=[FULL/'models-complete.json'];reused=0;fresh=0
    for r in cfg['roles']:
        guard();rid=r['id'];root=FULL/'predictions'/rid;done=root/'complete.json'
        if done.exists():
            rec=sealed(done);require(rec['rows']==2976 and rec['branch_rows']==720 and rec['new_branch_rows']==576
                and rec['models_complete_sha256']==sha(FULL/'models-complete.json'),
                'RBD1 cached H predictions exactly compatible')
            frame=pd.read_parquet(fs(root/'visits.parquet'));_partition(frame,r)
        else:
            p=assets.load_role(r);query=h_package(r,'H-post')
            x=(tensor(query[REPCOLS].to_numpy(float))-p['mu'])/p['scale']
            phis={int(s):features.fourier(x,p['basis'],s) for s in SEEDS}
            constants=OUT/'diagnostics'/rid/'branch-constants.json';_bound(barrier,constants,'original branch constants')
            saved=read(constants);cm={(v['material'],int(v['seed'])):v for v in saved['endpoints']}
            rows=[];branches=[];new_branches=[];new_constants=[]
            def add(material,method,seed,value):
                v=value.copy();v['role_id']=rid;v['target']=r['target'];v['group']=r['group']
                v['material']=material;v['method']=method;v['seed']=int(seed);rows.append(v[PRED_COLS])
            for material in MATERIALS:
                lr=p['endpoints'][(material,0)]
                base=_as_prediction(x@lr['weight'].T+lr['bias'],query.visit_id)
                add(material,'B00',0,_reuse_prediction(base,old,r,material,'B00',0))
                for seed in SEEDS:
                    joint=p['endpoints'][(material,int(seed))]
                    scores=diagnostics.logits_parts(x,phis[int(seed)],lr,joint)
                    const=cm[(material,int(seed))]
                    require(torch.equal(scores['delta_bias'],tensor(const['delta_bias']))
                        and float((joint['weight'][:,167:]@tensor(const['mPhi'])-tensor(const['Fourier_constant'])).abs().max())<1e-10,
                        'RBD1 H branch constants are the sealed training constants')
                    for method in ('B10','B01','B11'):
                        value=_as_prediction(scores['scores'][method],query.visit_id)
                        if method=='B11':value=_reuse_prediction(value,old,r,material,method,int(seed))
                        add(material,method,seed,value)
                    compact=dict(role_id=rid,target=r['target'],group=r['group'],material=material,seed=int(seed),
                        visit_id=list(map(str,query.visit_id)),row_index=np.arange(24))
                    for prefix,z in [('z00',scores['scores']['B00']),('deltaW',scores['delta_weight']),('Fourier',scores['fourier'])]:
                        a=z.detach().cpu().numpy();compact.update({prefix+str(j):a[:,j] for j in range(6)})
                    branches.append(pd.DataFrame(compact))
            for material in TRAIN_MATERIALS:
                for rule in RULES:
                    for seed in SEEDS:
                        entry=barrier['_registry'][(rid,material,rule,int(seed))]
                        state=_load_new(entry,barrier,r,p);value=prediction_frame(state,query)
                        linear=x@state['weight'][:,:167].T+state['bias']
                        spectral_score=phis[int(seed)]@state['weight'][:,167:].T
                        require(np.max(np.abs((linear+spectral_score).detach().cpu().numpy()-value[SCORES].to_numpy(float)))<1e-10,
                            'RBD1 new classifier branch reconstruction before labels')
                        compact_new=dict(role_id=rid,target=r['target'],group=r['group'],material=material,method=rule,
                            seed=int(seed),visit_id=list(map(str,query.visit_id)),row_index=np.arange(24))
                        for prefix,z in [('linear',linear),('Fourier',spectral_score)]:
                            array=z.detach().cpu().numpy();compact_new.update({prefix+str(j):array[:,j] for j in range(6)})
                        new_branches.append(pd.DataFrame(compact_new))
                        op=read(ROOT/entry['metadata_path'])['optimizer'];norm=float(state['weight'][:,167:].square().sum())
                        require(float(op['lambda_F'])>0 and abs(float(op['fourier_L2'])-float(op['lambda_F'])*norm)<1e-10,
                            'RBD1 new spectral norm bound to accepted original penalty')
                        new_constants.append(dict(material=material,method=rule,seed=int(seed),V_frobenius_squared=norm,
                            lambda_F=float(op['lambda_F']),fourier_L2=float(op['fourier_L2']),
                            metadata_V_frobenius_squared=float(op['fourier_L2'])/float(op['lambda_F']),
                            model_path=entry['path'],model_sha256=entry['sha256'],metadata_path=entry['metadata_path'],
                            metadata_sha256=entry['metadata_sha256']))
                        add(material,rule,seed,value)
            frame=pd.concat(rows,ignore_index=True);_partition(frame,r)
            compact=pd.concat(branches,ignore_index=True)
            require(len(compact)==720 and not any(v in compact for v in ['label_id','is_U','content_id']),
                'RBD1 label-free compact frozen branch rows')
            newcompact=pd.concat(new_branches,ignore_index=True)
            require(len(newcompact)==576 and not any(v in newcompact for v in ['label_id','content_id','is_U']),
                'RBD1 new model branch observations remain label-free')
            a=root/'visits.parquet';b=root/'branches.parquet';nb=root/'new-branches.parquet';nc=root/'new-branch-constants.json'
            save(frame,a);save(compact,b);save(newcompact,nb)
            write(nc,dict(passed=True,role_id=rid,endpoints=new_constants,models=24,H_labels_read=False,
                spectral_norm_source='accepted metadata penalty and frozen model',diagnostic_only=True))
            seal(done,[a,b,constants,nb,nc],role_id=rid,rows=2976,physical_variants=124,branch_rows=720,new_branch_rows=576,
                reused_predictions=960,new_predictions=2016,models_complete_sha256=sha(FULL/'models-complete.json'),
                contract_sha256=_contract_sha(),H_labels_read=False,H_pre_reads=0,target_U_training_numeric_reads=0)
        parts.append(frame);files.extend([done,root/'visits.parquet',root/'branches.parquet',
            root/'new-branches.parquet',root/'new-branch-constants.json',
            OUT/'diagnostics'/rid/'branch-constants.json']);reused+=960;fresh+=2016
        progress('RBD1_full_H_prediction_role_complete',role_id=rid,rows=len(frame),new_training=0,H_labels_read=False)
    frame=pd.concat(parts,ignore_index=True)
    require(len(frame)==178560 and frame.visit_id.nunique()==480 and reused==57600 and fresh==120960,
        'RBD1 complete physical prediction inventory and old exact reuse')
    payload=FULL/'predictions/visits.parquet';save(frame,payload);files.append(payload)
    seal(marker,files,roles=60,physical_variants=124,endpoints=7440,logical_rules=48,rows=178560,reused_old_predictions=57600,
        new_predictions=120960,new_frozen_predictions=86400,new_learning_predictions=34560,
        compact_branch_rows=43200,new_branch_rows=34560,models_complete_sha256=sha(FULL/'models-complete.json'),
        contract_sha256=_contract_sha(),H_labels_read=False,H_pre_reads=0,target_U_training_numeric_reads=0,
        new_training=0,probabilities_averaged=False)
    return _gate('predictions',cfg)


def _score_branch_block(r,material,seed,block,truth,v,scored,oldmeta):
    """Pure in-memory H diagnostic wrapper; no files, capability or fitting.

    The outer scorer has already sealed predictions and joined permitted truth.
    The synthetic engineering test executes this exact same block path.
    """
    rid=r['id'];seed=int(seed)
    metrics=[];risks=[];paths=[];centered_paths=[]
    centers=[];errors=[];margins=[];activities=[];spectral=[]
    labels_map=dict(zip(LABELS,range(6)))
    block=block.sort_values('row_index').merge(truth,on='visit_id',validate='one_to_one',sort=False)
    require(len(block)==24 and block.row_index.tolist()==list(range(24)),'RBD1 score branch/truth exact visit join')
    y=tensor(block.label_id.map(labels_map).to_numpy(int),torch.long)
    z00=tensor(block[['z00'+str(j) for j in range(6)]].to_numpy(float))
    dw=tensor(block[['deltaW'+str(j) for j in range(6)]].to_numpy(float))
    ff=tensor(block[['Fourier'+str(j) for j in range(6)]].to_numpy(float));db=tensor(v['delta_bias'])
    scores=dict(B00=z00,B10=z00+dw+db,B01=z00+ff,B11=z00+dw+db+ff)
    parts=dict(scores=scores,delta_weight=dw,delta_bias=db,fourier=ff)
    q=diagnostics.row_quantities(parts,y,r['missing'])
    for method,z in scores.items():
        actual=scored[scored.role_id.eq(rid)&scored.material.eq(material)&scored.method.eq(method)
            &scored.seed.eq(0 if method=='B00' else seed)].set_index('visit_id').loc[block.visit_id]
        difference=z.detach().cpu().numpy()-actual[SCORES].to_numpy(float)
        require(np.max(np.abs(difference-difference.mean(1,keepdims=True)))<1e-10
            and np.array_equal(actual.prediction.to_numpy(int),q['prediction'][method].detach().cpu().numpy()),
            'RBD1 frozen branch reconstruction equals sealed H prediction')
    identity=dict(role_id=rid,target=r['target'],group=r['group'],material=material,seed=seed,
        t=float(r['ptp_t']),kappa=float(oldmeta['kappa']),cohort='H-post')
    # _row_assets uses x only for its length; z00 is an explicit length
    # carrier here, never input to a classifier or feature extractor.
    d=dict(x=z00,y=y,mass=torch.ones(24,device=device(),dtype=torch.float64)/24)
    _,row=diagnostics._row_assets(parts,q,d,identity)
    for name in ['visit_id','content_id','label_id','is_U']:row[name]=block[name].to_numpy()
    for name,value in identity.items():row[name]=value
    metrics.append(row)
    rr,pp=diagnostics._cohort_metrics(parts,q,d,block,r,identity,v['penalties']);risks.extend(rr);paths.extend(pp)
    fc=tensor(v['Fourier_constant']);centered=dict(delta_weight=dw,delta_bias=db+fc,fourier=ff-fc,
        scores=dict(B00=z00,B10=z00+dw+db+fc,B01=z00+ff-fc,B11=z00+dw+db+fc+ff-fc))
    error=float((centered['scores']['B11']-scores['B11']).abs().max())
    require(error<1e-10 and torch.equal(centered['scores']['B11'].argmax(1),scores['B11'].argmax(1)),
        'RBD1 H fixed reference recentering leaves full classifier unchanged')
    qc=diagnostics.row_quantities(centered,y,r['missing'])
    _,pc=diagnostics._cohort_metrics(centered,qc,d,block,r,identity,v['penalties']);centered_paths.extend(pc)
    centers.append(dict(identity,rows=24,max_full_score_error=error,diagnostic_only=True,
        full_prediction_unchanged=True,reference='frozen equal352 real training parents'))
    row_scope=[('all',np.ones(24,dtype=bool)),('U',block.is_U.to_numpy(bool)),('C',~block.is_U.to_numpy(bool))]
    for scope,take in row_scope:
        for group in range(4):
            selected=take&row.old_error_group.eq(group).to_numpy();n=int(selected.sum())
            value=dict(identity,scope=scope,old_error_group=group,visits=n,
                error_group_label=['both-correct','LR-only-correct','joint-only-correct','both-wrong'][group])
            for method in diagnostics.CORNERS:
                for field in ['ce','brier','fixed_margin','actual_margin']:
                    value[method+'_'+field]=float(row.loc[selected,method+'_'+field].mean()) if n else None
            for field in ['symmetric_CE_affine','symmetric_CE_Fourier','deltaW_margin','deltaBias_margin','Fourier_margin']:
                value[field]=float(row.loc[selected,field].mean()) if n else None
            errors.append(value)
            margins.append({k:value[k] for k in [*identity,'scope','old_error_group','visits',
                'deltaW_margin','deltaBias_margin','Fourier_margin','symmetric_CE_affine','symmetric_CE_Fourier']})
        take_gpu=tensor(take,torch.bool)
        energy={k:float(vv[take_gpu].mean()) for k,vv in q['energy'].items()}
        activities.append(dict(identity,scope=scope,visits=int(take.sum()),
            **{'energy_'+k:vv for k,vv in energy.items()},diagnostic_only=True))
    for label in range(6):
        select=y==label;mean=ff[select].mean(0);center=diagnostics.center_scores(mean)
        spectral.append(dict(identity,class_id=label,label_id=LABELS[label],visits=int(select.sum()),
            mean_Fourier_logits=mean.detach().cpu().tolist(),
            centered_mean_Fourier_logits=center.detach().cpu().tolist(),
            reference_constant=fc.detach().cpu().tolist(),
            mean_reference_centered_Fourier_logits=(mean-fc).detach().cpu().tolist(),diagnostic_only=True))

    return dict(row_metrics=metrics[0],risks=risks,paths=paths,centered_paths=centered_paths,
        centers=centers,errors=errors,margins=margins,activities=activities,spectral=spectral)


def _new_branch_activity_block(r,material,method,seed,block,truth,constant,scored):
    """Pure post-seal activity description for one new model; no selection."""
    block=block.sort_values('row_index').merge(truth,on='visit_id',validate='one_to_one',sort=False)
    require(len(block)==24 and block.row_index.tolist()==list(range(24)),
        'RBD1 new branch activity same twenty-four visits')
    linear=tensor(block[['linear'+str(j) for j in range(6)]].to_numpy(float))
    spectral=tensor(block[['Fourier'+str(j) for j in range(6)]].to_numpy(float));total=linear+spectral
    actual=scored[scored.role_id.eq(r['id'])&scored.material.eq(material)&scored.method.eq(method)
        &scored.seed.eq(int(seed))].set_index('visit_id').loc[block.visit_id]
    delta=total.detach().cpu().numpy()-actual[SCORES].to_numpy(float)
    require(np.max(np.abs(delta-delta.mean(1,keepdims=True)))<1e-10
        and np.array_equal(total.argmax(1).cpu().numpy(),actual.prediction.to_numpy(int)),
        'RBD1 new branch sum equals sealed classifier predictions')
    lc=diagnostics.center_scores(linear);fc=diagnostics.center_scores(spectral);tc=diagnostics.center_scores(total)
    records=[]
    for scope,take in [('all',np.ones(24,dtype=bool)),('U',block.is_U.to_numpy(bool)),('C',~block.is_U.to_numpy(bool))]:
        select=tensor(take,torch.bool);l,f,t=lc[select],fc[select],tc[select]
        le=float(l.square().sum(1).mean());fe=float(f.square().sum(1).mean());te=float(t.square().sum(1).mean())
        cross=float((2*l*f).sum(1).mean());err=abs(le+fe+cross-te)/max(1.,te)
        require(err<1e-10,'RBD1 new centered branch energy/cross-term identity')
        records.append(dict(role_id=r['id'],target=r['target'],group=r['group'],material=material,method=method,
            seed=int(seed),cohort='H-post',scope=scope,visits=int(take.sum()),
            linear_energy=le,Fourier_energy=fe,total_energy=te,linear_Fourier_cross=cross,
            linear_RMS=math.sqrt(le/6),Fourier_RMS=math.sqrt(fe/6),total_RMS=math.sqrt(te/6),
            RMS_definition='sqrt(mean over selected visits and six centered classes of score squared)',
            Fourier_to_total_energy_ratio=fe/te if te>0 else None,
            ratio_is_not_additive_share=True,energy_reconstruction_relative_error=err,
            V_frobenius_squared=constant['V_frobenius_squared'],lambda_F=constant['lambda_F'],
            fourier_L2=constant['fourier_L2'],metadata_path=constant['metadata_path'],
            metadata_sha256=constant['metadata_sha256'],
            Fourier_parameter_exact_zero=constant['V_frobenius_squared']==0.,
            Fourier_centered_score_exact_zero=bool(torch.equal(f,torch.zeros_like(f))),
            linear_centered_score_exact_zero=bool(torch.equal(l,torch.zeros_like(l))),
            total_centered_score_exact_zero=te==0.,diagnostic_only=True,no_activity_gate=True))
    return records


def _diagnostic_score(scored,cfg):
    """Use sealed branch vectors, never reread H-post or a model tensor."""
    marker=FULL/'H-diagnostics-complete.json'
    if marker.exists():return sealed(marker)
    root=FULL/'H-diagnostics';metrics=[];risks=[];paths=[];centered_paths=[]
    centers=[];errors=[];margins=[];activities=[];spectral=[];new_activity=[]
    labels_map=dict(zip(LABELS,range(6)));barrier=_gate('predictions',cfg)
    for r in cfg['roles']:
        guard();rid=r['id'];bp=FULL/'predictions'/rid/'branches.parquet'
        compact=pd.read_parquet(fs(_bound(barrier,bp,'label-free H branch components')))
        cp=OUT/'diagnostics'/rid/'branch-constants.json';constant=read(_bound(barrier,cp,'training branch constants'))
        cm={(v['material'],int(v['seed'])):v for v in constant['endpoints']}
        truth=scored[scored.role_id.eq(rid)][['visit_id','content_id','label_id','is_U']].drop_duplicates()
        require(len(truth)==24,'RBD1 one held truth row per visit for H diagnostics')
        for (material,seed),block in compact.groupby(['material','seed'],sort=False):
            guard();seed=int(seed);v=cm[(material,seed)]
            oldmeta=read(old_file(ROOT/assets.index()[(rid,material,seed)]['metadata_path'],'RBD1 diagnostic old kappa metadata'))
            answer=_score_branch_block(r,material,seed,block,truth,v,scored,oldmeta)
            metrics.append(answer['row_metrics'])
            for target,name in [(risks,'risks'),(paths,'paths'),(centered_paths,'centered_paths'),
                    (centers,'centers'),(errors,'errors'),(margins,'margins'),(activities,'activities'),(spectral,'spectral')]:
                target.extend(answer[name])
        nbp=FULL/'predictions'/rid/'new-branches.parquet'
        newcompact=pd.read_parquet(fs(_bound(barrier,nbp,'label-free new model branch components')))
        ncp=FULL/'predictions'/rid/'new-branch-constants.json'
        nc=read(_bound(barrier,ncp,'new model accepted spectral norm constants'))
        ncm={(v['material'],v['method'],int(v['seed'])):v for v in nc['endpoints']}
        require(len(newcompact)==576 and len(ncm)==24,'RBD1 all new model branch observations')
        for (material,method,seed),block in newcompact.groupby(['material','method','seed'],sort=False):
            guard();key=(material,method,int(seed))
            new_activity.extend(_new_branch_activity_block(r,material,method,int(seed),block,truth,ncm[key],scored))
    frame=pd.concat(metrics,ignore_index=True)
    require(len(frame)==43200 and frame.role_id.nunique()==60,'RBD1 H diagnostic all1800 old joint models x24')
    outputs=[('row-metrics',frame),('risk-components',pd.DataFrame(risks)),
        ('symmetric-CE-paths',pd.DataFrame(paths)),('centered-symmetric-CE-paths',pd.DataFrame(centered_paths)),
        ('reference-centering-audit',pd.DataFrame(centers)),('error-group-summary',pd.DataFrame(errors)),
        ('error-grid',pd.DataFrame(errors)),('margin-contributions',pd.DataFrame(margins)),
        ('branch-activity',pd.DataFrame(activities)),('spectral-logit-summary',pd.DataFrame(spectral)),
        ('new-model-branch-activity',pd.DataFrame(new_activity))]
    require(len(new_activity)==4320,'RBD1 1440 new model endpoints x all/U/C activity descriptions')
    files=[]
    for name,value in outputs:
        path=root/(name+'.parquet');save(value,path);files.append(path)
    seal(marker,files,roles=60,old_RFF_endpoints=1800,rows=43200,new_model_branch_rows=34560,new_model_activity_rows=4320,
        contract_sha256=_contract_sha(),
        predictions_complete_sha256=sha(FULL/'predictions-complete.json'),
        scoring_input_complete_sha256=sha(FULL/'scoring-input-complete.json'),
        all_four_error_groups_retained=True,no_H_post_reread=True,no_new_fit=True,
        H_pre_reads=0,target_U_training_numeric_reads=0,diagnostic_only=True)
    return sealed(marker)


def score():
    guard();cfg=_cfg();_gate('predictions',cfg);marker=FULL/'scoring-input-complete.json'
    if marker.exists():
        rec=sealed(marker);require(rec['rows']==178560 and rec['predictions_complete_sha256']==sha(FULL/'predictions-complete.json'),
            'RBD1 compatible sealed scored derivative')
        scored=pd.read_parquet(fs(FULL/'scored/visits.parquet'))
    else:
        pred=pd.read_parquet(fs(FULL/'predictions/visits.parquet'));parts=[]
        require(len(pred)==178560 and not any(c in pred for c in ['label_id','content_id','is_U']),
            'RBD1 label-free all predictions before scoring')
        for r in cfg['roles']:
            guard();frame=pred[pred.role_id.eq(r['id'])].copy();_partition(frame,r)
            truth=h_package(r,'H-label');joined=frame.merge(truth,on='visit_id',how='left',validate='many_to_one')
            require(len(joined)==2976 and not joined[['label_id','content_id','is_U']].isna().any().any()
                and joined.groupby(['material','method','seed']).is_U.sum().eq(8).all(),
                'RBD1 complete own-label scoring join')
            parts.append(joined[SCORE_COLS])
        scored=pd.concat(parts,ignore_index=True);payload=FULL/'scored/visits.parquet';save(scored,payload)
        seal(marker,[payload],roles=60,physical_variants=124,endpoints=7440,logical_rules=48,rows=178560,
            contract_sha256=_contract_sha(),predictions_complete_sha256=sha(FULL/'predictions-complete.json'),
            H_pre_reads=0,target_U_training_numeric_reads=0,training_or_selection_after_H=False)
    _diagnostic_score(scored,cfg)
    return sealed(marker)


def run():
    predict();return score()


def synthetic_tests():
    from tests_full_evaluate import run as tests
    return tests()
