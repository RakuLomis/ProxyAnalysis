"""Authenticated read-only PSD1 training assets for RBD1; no H reader.

Only cached materials, classifiers and the original source selection curves are
opened.  No generator, coordinate fitting or old training runner is imported.
"""
from common import *
import hashlib
import features

_INDEX=None


def index():
    global _INDEX
    if _INDEX is None:
        registry=contract()['endpoints'];expected={(r['id'],m,s) for r in contract()['roles']
            for m in MATERIALS for s in (0,*SEEDS)}
        result={}
        for e in registry:
            arm=e['arm'];m=arm.rsplit('-',1)[0];seed=int(e['seed'] or 0)
            require(m in MATERIALS and arm==m+('-LR' if seed==0 else '-RFF'),
                'RBD1 same-material endpoint naming')
            key=(e['role_id'],m,seed);require(key not in result,'RBD1 duplicate endpoint authority');result[key]=e
        require(set(result)==expected and len(result)==2400,'RBD1 complete 1800 joint/600 LR inventory')
        _INDEX=result
    return _INDEX


def fingerprint(data,mu,scale,t):
    digest=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',mu),('scale',scale)]:
        digest.update(key.encode());digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(str(float(t)).encode());return digest.hexdigest()


def classifier_fingerprint(x,y,mass,mu,scale,t,kappa,seed):
    digest=hashlib.sha256()
    for key,value in [('x',x),('y',y),('mass',mass),('mu',mu),('scale',scale)]:
        digest.update(key.encode());digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(json.dumps(dict(t=float(t),kappa=kappa,seed=seed),sort_keys=True).encode())
    return digest.hexdigest()


def _read_bound(path,purpose):
    return read(old_file(path,purpose))


def _load(path,purpose):
    return load_tensor(path,purpose=purpose)


def _quality(data,material):
    x,y,mass=data['x'],data['y'],data['mass']
    expected=12352 if 'MARG' in material else 160 if material=='RR' else 640 if material=='S' else 832
    require(x.shape==(expected,167) and y.shape==mass.shape==(expected,)
        and x.is_cuda and y.is_cuda and mass.is_cuda and x.dtype==mass.dtype==torch.float64
        and y.dtype==torch.long and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
        and bool((mass>0).all()),'RBD1 exact original material dimensions/numerics '+material)
    total=abs(float(mass.sum())-1.)
    classes=float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())
    require(total<=1e-12 and classes<=1e-12,'RBD1 original unit/class quality '+material)
    return dict(rows=expected,total_mass_error=total,class_mass_error=classes)


def members_frame(r,data,context):
    """Expand metadata in exact x order; MARG remains recipient-owned."""
    materials=context.get('materials',context);raw=data['members'];material=data.get('arm','unknown')
    if isinstance(raw,list):
        frame=pd.DataFrame(raw).copy().reset_index(drop=True)
    else:
        require(isinstance(raw,dict) and raw.get('format')=='PSD1-expanded-recipient-donor-view-v1',
            'RBD1 known compressed MARG metadata')
        background=raw['background'];require(background in ('P-NONE','R-NONE'),'RBD1 MARG background')
        base=members_frame(r,materials[background],materials)
        original=np.asarray(raw['original_row'],dtype=int)
        ci=np.asarray(raw['C_original_rows'],dtype=int)
        recipient=np.asarray(raw['recipient'],dtype=int);donor=np.asarray(raw['donor'],dtype=int)
        view=np.asarray(raw['view'],dtype=int);parents=list(map(str,raw['parent_tokens']))
        require(len(ci)==64 and len(original)==len(recipient)==len(donor)==len(view)==12288
            and len(parents)==96 and len(set(parents))==96 and len(data['x'])==12352,
            'RBD1 complete MARG compressed row support')
        require(np.all((original>=0)&(original<len(base))) and np.all((ci>=0)&(ci<len(base)))
            and np.all((recipient>=0)&(recipient<96)) and np.all((donor>=0)&(donor<96)),
            'RBD1 MARG row indices valid')
        cpart=base.iloc[ci].copy();upart=base.iloc[original].copy()
        require(np.array_equal(upart.parent_token.astype(str),np.array(parents)[recipient])
            and np.array_equal(upart.view.to_numpy(int),view),'RBD1 MARG recipient/original row order')
        first=base.groupby('parent_token',sort=False).first()
        parent_meta=first.loc[parents]
        require(np.array_equal(parent_meta.class_id.to_numpy(int)[recipient],parent_meta.class_id.to_numpy(int)[donor])
            and np.array_equal(parent_meta.source_deployment.astype(str).to_numpy()[recipient],
                parent_meta.source_deployment.astype(str).to_numpy()[donor]),'RBD1 legal same-business/deployment MARG donors')
        upart['recipient_index']=recipient;upart['donor_index']=donor
        upart['recipient_parent_token']=np.array(parents)[recipient]
        upart['donor_parent_token']=np.array(parents)[donor]
        upart['original_row']=original
        cpart['recipient_index']=-1;cpart['donor_index']=-1
        cpart['recipient_parent_token']=cpart.parent_token;cpart['donor_parent_token']=None;cpart['original_row']=ci
        frame=pd.concat([cpart,upart],ignore_index=True)
        baseline=materials[background]['mass']
        require(torch.equal(data['mass'][:64],baseline[tensor(ci,torch.long)])
            and float((data['mass'][64:]-baseline[tensor(original,torch.long)]/16).abs().max())<1e-12,
            'RBD1 MARG preserves expanded recipient/global quality')
    aliases={'protocol':'source_deployment','label_id':'business_label','visit_token':'parent_token'}
    for old,new in aliases.items():
        if new not in frame and old in frame:frame[new]=frame[old]
    # The original GBD/MPD lineage has no slot_type column.  Its registered
    # material and class/deployment identity determine this diagnostic label;
    # do not pretend the name was a field saved by the historical producer.
    if 'slot_type' not in frame:
        require('class_id' in frame,'RBD1 original class metadata needed for slot description')
        u_mask=frame.class_id.isin(r['missing']).to_numpy()
        require(material!='S','RBD1 original S slots must be explicitly saved')
        frame['slot_type']=np.where(u_mask,'adapted-source-U' if material=='RR' else 'generated-U','real-C')
        frame['slot_type_origin']='derived-from-certified-material-and-class-deployment'
    elif 'slot_type_origin' not in frame:
        frame['slot_type_origin']='saved-producer-metadata'
    mandatory=['parent_token','source_deployment','content_id','business_label','class_id','view','slot_type']
    require(len(frame)==len(data['x']) and all(k in frame for k in mandatory)
        and not frame[mandatory].isna().any().any(),'RBD1 complete ordered material row metadata '+material)
    require(set(frame.content_id)==set(r['train_contents'])
        and not set(frame.content_id)&set(r['validation_contents']),'RBD1 global held-content exclusion '+material)
    require(np.array_equal(frame.class_id.to_numpy(int),data['y'].detach().cpu().numpy())
        and np.array_equal(frame.business_label.map(dict(zip(LABELS,range(6)))).to_numpy(int),frame.class_id.to_numpy(int)),
        'RBD1 material label and row identity '+material)
    require(set(frame.source_deployment)<=set(r['sources'])|{r['target']},'RBD1 training deployment support')
    u=frame.class_id.isin(r['missing'])
    require(set(frame.loc[u,'source_deployment'])==set(r['sources'])
        and not frame.loc[u,'source_deployment'].eq(r['target']).any(),'RBD1 target-U training identity denied')
    frame['row_index']=np.arange(len(frame));frame['role_id']=r['id']
    if 'material' in frame:frame['original_material']=frame['material']
    frame['material']=material;frame['label_id']=frame.business_label
    frame['is_U']=u.to_numpy(bool);frame['sample_mass']=data['mass'].detach().cpu().numpy()
    return frame.reset_index(drop=True)


def _endpoint(r,material,seed,data,basis,mu,scale,t,choices,coordinate_cache):
    e=index()[(r['id'],material,int(seed))];path=ROOT/e['path'];mp=ROOT/e['metadata_path']
    old_file(mp,'RBD1 exact original classifier metadata');checked(mp,e['metadata_sha256'],'RBD1 endpoint metadata seal')
    meta=read(mp);op=meta['optimizer'];d=167 if seed==0 else 231
    require(meta['sha256']==e['sha256'] and meta['role_id']==r['id'] and op['accepted']
        and op['dimensions']==d and float(op['t'])==t and op['max_gradient']<=1e-5
        and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
        'RBD1 accepted original-risk classifier identity')
    state=_load(path,'RBD1 frozen original classifier')
    state=dict(state)
    if e.get('reused'):
        cert_path=ROOT/e['reuse_certificate'];cert=_read_bound(cert_path,'RBD1 original exact-risk reuse certificate')
        require(cert['passed'] and cert['source_path']==e['path'] and cert['source_sha256']==e['sha256']
            and cert['metadata']==meta and cert['training_unchanged'],'RBD1 inherited exact classifier reuse')
        cp=ROOT/e['coordinate_path'];key=str(cp)
        if key not in coordinate_cache:
            cm=_read_bound(ROOT/e['coordinate_metadata'],'RBD1 inherited coordinate metadata')
            require(cm['sha256']==e['coordinate_sha256'] and cm['role_id']==r['id'],'RBD1 coordinate producer identity')
            original=_load(cp,'RBD1 frozen original mu/scale only')
            coordinate_cache[key]={k:original[k] for k in ('mu','scale')};del original
        for key,value in coordinate_cache[str(cp)].items():
            if key in state:require(torch.equal(state[key],value),'RBD1 frozen classifier coordinate consistency')
            state[key]=value
    require(state['weight'].shape==(6,d) and state['bias'].shape==(6,)
        and torch.equal(state['mu'],mu) and torch.equal(state['scale'],scale)
        and all(state[k].is_cuda and state[k].dtype==torch.float64 and bool(torch.isfinite(state[k]).all())
            for k in ('weight','bias','mu','scale')),'RBD1 original six-row classifier shape/coordinate')
    material_fp=fingerprint(data,mu,scale,t)
    if e.get('reused'):
        field='training_fingerprint' if 'training_fingerprint' in meta else 'fingerprint' if 'fingerprint' in meta else None
        if field:require(meta[field]==material_fp,'RBD1 historical LR ordered risk fingerprint '+material)
    else:
        kappa=None if seed==0 else float(choices['kappa_RR'] if material=='RR' else choices['kappa_S'] if material=='S' else choices['kappa_shared'])
        xp=data['x'] if seed==0 else features.map_features(data['x'],basis,seed)
        fp=classifier_fingerprint(xp,data['y'],data['mass'],mu,scale,t,kappa,None if seed==0 else int(seed))
        require(meta['fingerprint']==fp and meta['material_fingerprint']==material_fp,
            'RBD1 original workflow classifier/material ordered fingerprint')
        if seed:
            require(int(state['seed'])==int(seed) and float(state['kappa'])==float(meta['kappa'])==kappa
                and float(state['h'])==float(basis['h'])
                and torch.equal(state['omega'],basis['seedmaps'][str(seed)]['omega'])
                and state['map_version']==features.VERSION and state['Fourier_dimensions']==64,
                'RBD1 frozen map and role-local selected kappa')
    return state,meta,e


def load_role(r):
    guard();cfg=contract();registered=next(v for v in cfg['roles'] if v['id']==r['id'])
    require(r==registered,'RBD1 immutable exact role membership')
    directory=PSD/'materials'/r['id'];marker=directory/'complete.json'
    old_file(marker,'RBD1 frozen ten-material closure');seal_meta=sealed(marker)
    require(seal_meta['materials']==10,'RBD1 ten-material role closure')
    data={m:_load(directory/(m+'.pt'),'RBD1 original cached training material '+m) for m in MATERIALS}
    mu,scale=data['P-NONE']['mu'],data['P-NONE']['scale'];t=float(r['ptp_t'])
    require(mu.shape==scale.shape==(167,) and bool((scale>0).all()) and float(data['P-NONE']['t'])==t,
        'RBD1 inherited exact canonical coordinate')
    quality=[]
    for name,d in data.items():
        q=_quality(d,name);actual=fingerprint(d,mu,scale,t)
        side=_read_bound(directory/(name+'.json'),'RBD1 exact ordered material fingerprint')
        require(actual==d['fingerprint']==side['fingerprint'] and side['role_id']==r['id']
            and side['material']==name and torch.equal(d['mu'],mu) and torch.equal(d['scale'],scale),
            'RBD1 unchanged cached material '+name)
        require(float(d['t'])==t,'RBD1 material original t');d['arm']=name
        quality.append(dict(material=name,fingerprint=actual,**q))
    basis=_load(directory/'basis.pt','RBD1 original fixed frequency basis')
    basis_audit=features.verify_basis(basis,r['id'])
    choice_path=PSD/'selection'/r['id']/'choices.json';choice_meta=_read_bound(choice_path,'RBD1 original role-local kappa choices')
    choices=choice_meta['choices'];require(choice_meta['passed'] and choice_meta['role_id']==r['id']
        and float(choice_meta['parent_t'])==t and set(choices)=={'kappa_shared','kappa_RR','kappa_S'}
        and all(float(v) in KAPPAS for v in choices.values()),'RBD1 unchanged source-only choices')
    context=dict(materials=data);members={name:members_frame(r,d,context) for name,d in data.items()}
    s=members['S'];take=s.slot_type.isin(['real-source','real-C']).to_numpy()
    require(int(take.sum())==352 and s.loc[take,'parent_token'].is_unique
        and s.loc[take,'slot_type'].value_counts().to_dict()=={'real-source':288,'real-C':64},
        'RBD1 352 equally weighted real training parents for diagnostic mPhi')
    reference_x=data['S']['x'][tensor(np.flatnonzero(take),torch.long)]
    require(basis['reference_rows']==352,'RBD1 frozen basis same real-parent reference scope')
    endpoints={};metadata={};entries={};coord={}
    for name in MATERIALS:
        for seed in (0,*SEEDS):
            state,meta,e=_endpoint(r,name,seed,data[name],basis,mu,scale,t,choices,coord)
            endpoints[(name,seed)]=state;metadata[(name,seed)]=meta;entries[(name,seed)]=e
    return dict(role_id=r['id'],role=r,r=r,t=t,mu=mu,scale=scale,basis=basis,materials=data,
        endpoints=endpoints,endpoint_meta=metadata,endpoint_entries=entries,members=members,
        reference_x=reference_x,reference_members=s.loc[take].reset_index(drop=True),
        choices=choices,choice_meta=choice_meta,quality=quality,basis_audit=basis_audit,
        new_generation=0,coordinate_refitted=False,H_reads=0,target_U_training_numeric_reads=0)


def source_curves():
    """Replay existing RR/S candidate curves only; do not fit missing models."""
    guard();cfg=contract();parts=[];audits=[];na=[]
    for r in cfg['roles']:
        root=PSD/'selection'/r['id'];m=_read_bound(root/'complete.json','RBD1 existing source selection closure')
        sealed(root/'complete.json')
        choice=_read_bound(root/'choices.json','RBD1 frozen source choice')
        path=old_file(root/'scores.parquet','RBD1 existing two-task reference risk curves')
        frame=pd.read_parquet(path)
        require(m['passed'] and m['models']==36 and m['rows']==864 and len(frame)==36
            and set(frame.role_id)=={r['id']} and set(frame.reference)=={'RR','S'}
            and set(frame.seed)==set(SEEDS) and set(frame.kappa)==set(KAPPAS)
            and frame.source_task_id.nunique()==2 and frame.query_rows.eq(24).all()
            and frame.U_query_rows.eq(8).all(),'RBD1 original full source candidate curve inventory')
        require(set(frame.source_task_id)==set(m['source_task_ids'])==set(choice['source_task_ids']),
            'RBD1 exact owned source-task identity')
        source_registry={v['id']:v for v in cfg.get('source_tasks',[])}
        for sid,group in frame.groupby('source_task_id'):
            if source_registry:
                task=source_registry[sid]
                require(task['parent_role_id']==r['id'] and set(task['validation_contents']).isdisjoint(task['train_contents'])
                    and set(task['validation_contents']).isdisjoint(r['validation_contents'])
                    and set(task['train_contents']).isdisjoint(r['validation_contents'])
                    and set(group.query_deployment)=={task['query_deployment']},'RBD1 existing source query content exclusion')
        score=frame.groupby(['reference','kappa']).U_CE.mean()
        refs={ref:{float(k):float(score.loc[(ref,float(k))]) for k in KAPPAS} for ref in ('RR','S')}
        joint={float(k):.5*(refs['RR'][float(k)]+refs['S'][float(k)]) for k in KAPPAS}
        def choose(values):
            best=min(values.values());return max(k for k,v in values.items() if v<=best+1e-12)
        expected=dict(kappa_shared=choose(joint),kappa_RR=choose(refs['RR']),kappa_S=choose(refs['S']))
        require(expected==choice['choices']==m['choices'],'RBD1 exact original kappa selection and tie replay')
        error=max([abs(joint[k]-float(choice['scores_shared'][str(k)])) for k in joint]
            +[abs(refs[ref][k]-float(choice['scores_reference'][ref][str(k)])) for ref in refs for k in refs[ref]])
        require(error<1e-10,'RBD1 original source CE curve replay')
        frame=frame.copy();frame['selected_kappa_shared']=expected['kappa_shared']
        frame['selected_kappa_reference']=frame.reference.map({'RR':expected['kappa_RR'],'S':expected['kappa_S']})
        frame['reference_selected']=frame.kappa.eq(frame.selected_kappa_reference)
        frame['shared_selected']=frame.kappa.eq(frame.selected_kappa_shared);parts.append(frame)
        audits.append(dict(role_id=r['id'],max_curve_error=error,**expected))
        for material in MATERIALS:
            na.append(dict(role_id=r['id'],material=material,scope='source-query-four-corner',
                status='NA_not_produced',reason='No same-scope source LR; generated source classifiers were not produced'
                    if material not in ('RR','S') else 'Source RR/S RFF exist but corresponding source LR was not produced'))
    output=pd.concat(parts,ignore_index=True);audit=pd.DataFrame(audits);na_frame=pd.DataFrame(na)
    require(len(output)==2160 and len(audit)==60,'RBD1 source curves complete metadata scope')
    return dict(scores=output,audits=audit,NA=na_frame,new_fits=0,actual_H_reads=0,target_U_training_numeric_reads=0)
