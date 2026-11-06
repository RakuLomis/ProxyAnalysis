"""KTA1 fixed source L-P risks. No reader, optimizer or evaluation capability.

The asset reader owns every real payload read. This module accepts its closed
source120 result and only replaces the N numbers in the original ordered risk.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import torch
import torch.nn.functional as F
import common as c

ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
NEW_ARMS=('K10P','K01P','K11P','K11G','K11Pperm')
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
        'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback')
_CFG=None
_READER=None


def fingerprint(data):
    """Same hard tau0 CE/W-L2 fingerprint used by MFP1/MUR1."""
    h=hashlib.sha256()
    for key in ('x','y','mass'):
        a=data[key].detach().cpu().contiguous().numpy();h.update(key.encode())
        h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    return h.hexdigest()


def training_fingerprint(data,mu,scale):
    """Certified original RFD source1488 byte convention, including t=4."""
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',mu),('scale',scale)]:
        a=value.detach().cpu().contiguous().numpy();h.update(key.encode())
        h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(str(4.).encode());return h.hexdigest()


def configure(cfg):
    """Bind a reader's metadata contract without opening any numerical file."""
    global _CFG,_READER
    c.require(len(cfg['scopes'])==120 and all(s['kind']==s['level']=='source' for s in cfg['scopes']),
              'only registered120 source tasks')
    c.require(cfg.get('actual_H_allowed') is False and cfg.get('source_query_pre_allowed') is False
        and cfg.get('target_U_training_numeric_allowed') is False,'H/query-pre/target-U remain prohibited')
    import asset_reader
    result=asset_reader.configure(cfg);_CFG=cfg;_READER=asset_reader
    return dict(passed=True,asset_reader=result,risks=list(ARMS),M=8,t=4.,lambda_x=.0025,
        MUR_reweighting=False,LOCAL=False,payload_reads=0,new_fits=0)


def load_scope(scope,cfg=None):
    c.require(_READER is not None and _CFG is not None,'configure before payload request')
    cfg=_CFG if cfg is None else cfg
    c.require(cfg is _CFG or cfg==_CFG,'same immutable KTA1 source capability')
    allowed=cfg.get('allowed_training_scope_ids',cfg.get('pilot_ids',[]))
    registry={s['id']:s for s in cfg['scopes']}
    c.require(scope['id'] in allowed and registry[scope['id']]==scope and scope['level']==scope['kind']=='source',
        'exact currently authorized source task')
    c.science_authorized();c.guard();loaded=_READER.load_scope(scope)
    c.require(loaded['scope_id']==scope['id'],'loaded source task identity')
    loaded.setdefault('scope',deepcopy(scope));return loaded


def _scope(loaded):
    s=loaded.get('scope')
    if s is None and _CFG is not None:s=next(v for v in _CFG['scopes'] if v['id']==loaded['scope_id'])
    c.require(s is not None and s['id']==loaded['scope_id'] and s['level']==s['kind']=='source',
        'explicit closed source task for every risk')
    return s


def _quality(data,rows,synthetic=False):
    x,y,w=data['x'],data['y'],data['mass']
    c.require(x.dtype==w.dtype==torch.float64 and y.dtype==torch.long
        and x.shape==(rows,167) and y.shape==w.shape==(rows,) and x.device==y.device==w.device
        and (synthetic or x.is_cuda),'finite original CUDA64 risk shapes')
    c.require(torch.isfinite(x).all() and torch.isfinite(w).all() and (w>0).all()
        and ((y>=0)&(y<6)).all() and abs(float(w.sum())-1)<1e-12,
        'positive unrenormalized original CE mass')
    c.require(float((F.one_hot(y,6).to(w.dtype).T@w-1/6).abs().max())<1e-12,'six equal business masses')
    c.require(len(data.get('members',[]))==rows,'complete original ordered row provenance')
    c.require(all(int(m['class_id'])==int(label) for m,label in zip(data['members'],y.detach().cpu().tolist())),
        'numeric labels agree with immutable row identities')


def _base(loaded,kind):
    atoms=loaded.get('atoms',loaded)
    aliases={'S':('canonical_S','S'),'Raw':('canonical_Raw','Raw','canonical_raw'),
        'K00P':('canonical_LP','K00P','P0'),'K00G':('canonical_GLP','K00G','G0')}
    for container in (loaded.get('risks',{}),atoms,loaded):
        for key in aliases[kind]:
            if key in container:return container[key]
    if kind=='Raw':return raw_risk(loaded)
    raise RuntimeError('KTA1: missing authenticated original '+kind+' risk; never synthesize a historical baseline')


def raw_risk(loaded):
    """Current fixed Raw480 control from the authenticated source-pre summary.

    This constructs a new, explicitly counted baseline risk; it does not claim
    that a historical Raw model exists or reuse source-post labels by row.
    """
    scope=_scope(loaded);atoms=loaded.get('atoms',loaded);strong=_base(loaded,'S')
    cert=loaded['source_pre_summary_certificate'];frame=loaded['source_pre_summary']
    c.require(cert.get('passed') is True and cert.get('scope_id')==scope['id'] and cert.get('rows')==144
        and cert.get('authorized_training_only') is True and cert.get('path') and len(cert.get('sha256',''))==64,
        'authenticated source-pre summary capability, not a new self-hash whitelist')
    cols=['Z167-POS_x%03d'%i for i in range(167)]
    c.require(len(frame)==144 and frame.visit_token.is_unique and set(cols)<=set(frame)
        and set(frame.protocol)==set(scope['sources']) and set(frame.content_id)==set(scope['train_contents'])
        and frame.groupby(['protocol','content_id','label_id']).size().eq(4).all(),
        'independently ordered144 source-pre visits, exact legal content/source coverage')
    labels=frame.label_id.map(dict(zip(LABELS,range(6))))
    c.require(labels.notna().all(),'authenticated source-pre six-class label schema')
    mu,scale=atoms['mu'],atoms['scale'];raw=torch.as_tensor(frame[cols].to_numpy(dtype='float64'),device=mu.device)
    y=torch.as_tensor(labels.to_numpy(dtype='int64'),device=mu.device,dtype=torch.long);wp=mu.new_empty(144)
    records=frame.to_dict('records');members=[]
    for i,row in enumerate(records):members.append(dict(row,parent_token=str(row['visit_token']),
        source_deployment=str(row['protocol']),class_id=int(labels.iloc[i]),view=0,row_index=288+i,slot_type='raw-pre-small'))
    for label in range(6):
        share=1. if label in scope['missing'] else .5
        for dep in sorted(scope['sources']):
            ids=[i for i,m in enumerate(members) if m['class_id']==label and m['source_deployment']==dep]
            c.require(len(ids)==12,'original source-pre parents per business/deployment')
            wp[torch.tensor(ids,device=mu.device)]=share/(6*len(scope['sources'])*len(ids)*2)
    value=dict(x=torch.cat([strong['x'][:288],(raw-mu)/scale,strong['x'][288:]]),
        y=torch.cat([strong['y'][:288],y,strong['y'][288:]]),
        mass=torch.cat([strong['mass'][:144],.9*strong['mass'][144:288],.1*wp,strong['mass'][288:]]),
        members=deepcopy(strong['members'][:288])+members+deepcopy(strong['members'][288:]),
        mu=mu,scale=scale,t=4.,new_baseline_risk=True,historical_model_reuse_claimed=False,
        source_pre_summary_certificate=deepcopy(cert))
    for i,m in enumerate(value['members']):m['row_index']=i
    _quality(value,480,synthetic=not mu.is_cuda);return value


def native_from_parents(loaded,kind,views):
    """Map caller-owned raw[M8,167] parent views into old native row order."""
    c.require(kind in ('P','G'),'registered native relation')
    atoms=loaded.get('atoms',loaded);native=atoms[kind+'_N'];mu,scale=atoms['mu'],atoms['scale']
    members=native['members'];keys=[(str(m['parent_token']),int(m['view'])) for m in members]
    c.require(len(keys)==len(set(keys))==1152 and set(v for _,v in keys)==set(range(8)),
        'original144 parents with eight original view slots')
    parents={p for p,_ in keys};c.require(len(parents)==144
        and all({v for p,v in keys if p==parent}==set(range(8)) for parent in parents),
        'each original native parent has exactly eight views')
    if isinstance(views,dict) and 'features' in views:
        c.require(views.get('row_keys')==keys or views.get('row_keys')==[list(v) for v in keys],
            'explicit new raw-feature row order equals original native registry')
        raw=views['features']
    else:
        c.require(isinstance(views,dict) and set(views)=={p for p,_ in keys},'complete exact native parent key set')
        for parent,value in views.items():
            c.require(torch.is_tensor(value) and value.shape==(8,167) and value.dtype==torch.float64
                and value.device==mu.device and torch.isfinite(value).all(),'raw eight-view parent output')
        raw=torch.stack([views[parent][view] for parent,view in keys])
    c.require(torch.is_tensor(raw) and raw.shape==(1152,167) and raw.dtype==torch.float64
        and raw.device==mu.device and torch.isfinite(raw).all(),'finite new raw native features; no clipping or scale refit')
    c.require(mu.shape==scale.shape==(167,) and (scale>0).all(),'original fixed feature coordinates')
    return (raw-mu)/scale


def build_risks(loaded,new_views,*,synthetic=False):
    """Return nine original risks; only the five new N value arrays can change.

    new_views maps each NEW_ARM to parent->raw[M8,167] or
    {features:raw[1152,167],row_keys:[(native_parent,view),...]}. No labels,
    masses, CORAL or preprocessing are accepted through this interface.
    """
    scope=_scope(loaded);atoms=loaded.get('atoms',loaded)
    c.require(set(new_views)==set(NEW_ARMS),'all five predeclared new views; no best-arm selection')
    risks={arm:_base(loaded,arm) for arm in ('S','Raw','K00P','K00G')}
    for arm,data in risks.items():_quality(data,336 if arm=='S' else 480 if arm=='Raw' else 1488,synthetic)
    for arm in NEW_ARMS:
        kind='G' if arm=='K11G' else 'P';base=risks['K00'+kind]
        x=native_from_parents(loaded,kind,new_views[arm]);value=dict(base)
        value.update(x=torch.cat([base['x'][:288],x,base['x'][1440:]]),
            members=deepcopy(base['members']),t=4.,mu=atoms['mu'],scale=atoms['scale'])
        # y/mass are the original tensor objects, not a nominal reconstruction.
        c.require(value['y'] is base['y'] and value['mass'] is base['mass']
            and torch.equal(value['x'][:288],base['x'][:288]) and torch.equal(value['x'][1440:],base['x'][1440:]),
            'only N numbers changed; all X/A/T, labels and sample mass exact')
        value['training_fingerprint']=training_fingerprint(value,atoms['mu'],atoms['scale']);risks[arm]=value
    audit_risks(scope,risks,synthetic=synthetic)
    return risks


def audit_risks(scope,risks,*,synthetic=False):
    c.require(set(risks)==set(ARMS),'fixed nine-arm complete risk matrix')
    rows=[]
    for arm in ARMS:
        data=risks[arm];native=arm!='S';n_end=432 if arm=='Raw' else 1440
        _quality(data,336 if arm=='S' else 480 if arm=='Raw' else 1488,synthetic)
        y,w=data['y'],data['mass'];slices={'X':(0,144),'A':(144,288),
            'T':(n_end,n_end+48) if native else (288,336)}
        if native:slices['N']=(288,n_end)
        cells=[]
        for label in range(6):
            missing=label in scope['missing'];expected=dict(X=.5 if missing else .25,A=.5 if missing else .25,
                T=0. if missing else .5)
            if native:expected['A']*=.9;expected['N']=.05 if missing else .025
            actual={slot:float(w[a:b][y[a:b]==label].sum()) for slot,(a,b) in slices.items()}
            c.require(all(abs(actual[k]-expected[k]/6)<1e-12 for k in slices),'original business/slot mass '+arm)
            cells.append(dict(class_id=label,is_U=missing,slot_mass=actual))
        generated=float(w[288:n_end].sum()) if native else 0.
        c.require(not native or abs(generated-1/30)<1e-12,'N total risk remains1/30')
        rows.append(dict(arm=arm,rows=len(y),total_mass=float(w.sum()),generated_mass=generated,classes=cells,
            fingerprint=fingerprint(data),weighted_CE_sum=True,extra_division=False,t=4.,lambda_x=.0025,
            bias_regularized=False,MUR_policy=False,LOCAL=False))
    return dict(passed=True,scope_id=scope['id'],arms=rows,new_fits=0,H_reads=0,query_pre_reads=0,
        target_U_training_numeric_reads=0)


def probe_risk(scope,atoms,held_content,held_business,*,synthetic=False):
    """Real-post-only leave-content/leave-target-business six-class probe data.

    No fit occurs. Only X144 and T48 from the already authorized source risk
    are used; A/N never enter the probe or its scale. Exclusion is checked from
    original members before any numeric indexing or summary calculation.
    """
    strong=atoms.get('canonical_S',atoms.get('S'));c.require(strong is not None,'authenticated original S risk')
    _quality(strong,336,synthetic);members=strong['members'];held_business=int(held_business)
    c.require(held_content in scope['C_contents'] and held_business not in scope['missing'],
        'probe held content/business comes from legal C only')
    sx=[i for i in range(144) if members[i]['content_id']!=held_content]
    tx=[i for i in range(288,336) if members[i]['class_id']!=held_business]
    c.require(len(sx)==136 and len(tx)==36 and all(members[i]['class_id']==held_business
        for i in range(144) if i not in sx),'exclude one content in all two source deployments and entire target business')
    ids=sx+tx;selected=[members[i] for i in ids]
    c.require(all(m['content_id']!=held_content for m in selected)
        and all(m['class_id']!=held_business for m in selected[len(sx):]),'held identities absent before scale construction')
    ix=torch.tensor(ids,device=strong['x'].device,dtype=torch.long)
    raw=strong['x'][ix]*atoms['scale']+atoms['mu'];y=strong['y'][ix]
    mu=raw.mean(0);sd=raw.std(0,unbiased=False);scale=torch.where(sd<=1e-12,torch.ones_like(sd),sd)
    mass=torch.zeros_like(y,dtype=torch.float64);target_offset=len(sx)
    for label in range(6):
        src=[i for i,m in enumerate(selected[:target_offset]) if m['class_id']==label]
        tar=[target_offset+i for i,m in enumerate(selected[target_offset:]) if m['class_id']==label]
        c.require(src,'all six source business boundaries remain represented')
        source_share=1. if not tar else .5
        for dep in sorted(scope['sources']):
            local=[i for i in src if selected[i]['source_deployment']==dep]
            c.require(local,'every source deployment retains each business')
            mass[torch.tensor(local,device=y.device)]=source_share/(6*len(scope['sources'])*len(local))
        if tar:mass[torch.tensor(tar,device=y.device)]=.5/(6*len(tar))
    value=dict(x=(raw-mu)/scale,y=y,mass=mass,mu=mu,scale=scale,t=4.,members=deepcopy(selected))
    _quality(value,172,synthetic)
    value['audit']=dict(passed=True,scope_id=scope['id'],held_content=held_content,held_business=held_business,
        source_rows=136,target_C_rows=36,rows=172,whole_source_content_excluded=True,target_business_excluded=True,
        six_class_source_support=True,no_A_or_N=True,probe_only=True,H_reads=0,query_pre_reads=0,
        target_U_training_numeric_reads=0)
    return value


def probe_from_frames(scope,source,target,held_content,held_business,*,device='cuda'):
    """Strict raw-filtered variant: reader projects held rows out before load.

    It never reuses any full-C scale, CORAL or fitted teacher. This function
    accepts only already filtered caller-owned source/target post frames.
    """
    c.require(device=='cuda' and torch.cuda.is_available(),'strict probe CUDA64 only')
    c.require(scope['kind']==scope['level']=='source' and held_content in scope['C_contents']
        and held_business not in scope['missing'],'legal source-task held C content/business')
    cols=['Z167-POS_x%03d'%i for i in range(167)]
    for frame in (source,target):
        c.require(set(cols+['visit_token','protocol','content_id','label_id'])<=set(frame)
            and frame.visit_token.is_unique and not frame[cols].isna().any().any(),
            'raw filtered post schema and unique whole visits')
    sy=source.label_id.map(dict(zip(LABELS,range(6))))
    ty=target.label_id.map(dict(zip(LABELS,range(6))))
    c.require(sy.notna().all() and ty.notna().all() and len(source)==136 and len(target)==36
        and set(source.protocol)==set(scope['sources']) and set(target.protocol)=={scope['target']}
        and set(source.content_id)==set(scope['train_contents'])-{held_content}
        and set(target.content_id)<=set(scope['C_contents'])-{held_content}
        and held_business not in set(ty) and not set(ty)&set(scope['missing'])
        and set(ty)==set(range(6))-set(scope['missing'])-{held_business}
        and source.groupby(['protocol','content_id']).size().eq(4).all()
        and target.groupby('content_id').size().eq(4).all(),
        'source held content and entire target held business excluded before summaries')
    c.require(set(sy)==set(range(6)) and target.content_id.nunique()==9,'all source classes and three remaining target businesses')
    raw=torch.cat([torch.as_tensor(source[cols].to_numpy(dtype='float64'),device=device),
                   torch.as_tensor(target[cols].to_numpy(dtype='float64'),device=device)])
    y=torch.tensor(sy.to_list()+ty.to_list(),device=device,dtype=torch.long)
    members=[]
    for frame in (source,target):
        for row in frame.to_dict('records'):members.append(dict(parent_token=str(row['visit_token']),
            source_deployment=str(row['protocol']),content_id=str(row['content_id']),class_id=LABELS.index(row['label_id']),view=-1))
    mu=raw.mean(0);sd=raw.std(0,unbiased=False);scale=torch.where(sd<=1e-12,torch.ones_like(sd),sd)
    mass=torch.zeros(len(raw),device=device,dtype=torch.float64)
    for label in range(6):
        src=[i for i,m in enumerate(members[:136]) if m['class_id']==label]
        tar=[136+i for i,m in enumerate(members[136:]) if m['class_id']==label]
        c.require(src,'six-class source support must survive probe holdout')
        share=.5 if tar else 1.
        for dep in sorted(scope['sources']):
            ids=[i for i in src if members[i]['source_deployment']==dep]
            c.require(ids,'each source retains this business')
            mass[torch.tensor(ids,device=device)]=share/(6*len(scope['sources'])*len(ids))
        if tar:mass[torch.tensor(tar,device=device)]=.5/(6*len(tar))
    value=dict(x=(raw-mu)/scale,y=y,mass=mass,mu=mu,scale=scale,t=4.,members=members)
    _quality(value,172)
    value['audit']=dict(passed=True,scope_id=scope['id'],held_content=held_content,held_business=int(held_business),
        source_rows=136,target_C_rows=36,rows=172,whole_source_content_excluded=True,target_business_excluded=True,
        six_class_source_support=True,no_A_or_N=True,raw_filtered_before_summary=True,full_C_scaler_reused=False,
        probe_only=True,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    return value


def clear_cache():
    if _READER is not None and hasattr(_READER,'clear_cache'):_READER.clear_cache()


def engineering(device='cuda'):
    """Artificial row/slot arithmetic and perturbation isolation; no reader."""
    c.require(device=='cuda' and torch.cuda.is_available(),'CUDA engineering acceptance required')
    missing=[2,4];sources=['synthetic-a','synthetic-b'];contents=[f'synthetic-y{y}-c{j}' for y in range(6) for j in range(3)]
    sm=[]
    for dep in sources:
        for y in range(6):
            for j in range(3):
                for rep in range(4):sm.append(dict(parent_token=f'{dep}-{y}-{j}-{rep}',content_id=f'synthetic-y{y}-c{j}',
                    source_deployment=dep,class_id=y,view=-1))
    tm=[dict(parent_token=f'target-{y}-{j}-{rep}',content_id=f'synthetic-y{y}-c{j}',source_deployment='synthetic-target',
             class_id=y,view=-1) for y in range(6) if y not in missing for j in range(3) for rep in range(4)]
    scope=dict(id='synthetic-source-risk',kind='source',level='source',sources=sources,target='synthetic-target',missing=missing,
        train_contents=contents,C_contents=[f'synthetic-y{y}-c{j}' for y in range(6) if y not in missing for j in range(3)])
    g=torch.Generator(device=device).manual_seed(2026110202);mu=torch.zeros(167,device=device,dtype=torch.float64);scale=torch.ones_like(mu)
    def dataset(members,mass):
        return dict(x=torch.randn((len(members),167),device=device,dtype=torch.float64,generator=g),
            y=torch.tensor([m['class_id'] for m in members],device=device,dtype=torch.long),
            mass=torch.tensor(mass,device=device,dtype=torch.float64),members=deepcopy(members),mu=mu,scale=scale,t=4.)
    sw=[(1. if m['class_id'] in missing else .5)/288 for m in sm]
    strong=dataset(sm+sm+tm,sw+sw+[.5/(6*12)]*48)
    nm=[dict(m,view=view) for m in sm for view in range(8)]
    atoms=dict(mu=mu,scale=scale,canonical_S=strong)
    for kind in ('P','G'):
        native=dataset(nm,[1/1152]*1152);atoms[kind+'_N']=native
        atoms['canonical_LP' if kind=='P' else 'canonical_GLP']=dict(
            x=torch.cat([strong['x'][:288],native['x'],strong['x'][288:]]),
            y=torch.cat([strong['y'][:288],native['y'],strong['y'][288:]]),
            mass=torch.cat([strong['mass'][:144],.9*strong['mass'][144:288],
                (.1*strong['mass'][:144]/8).repeat_interleave(8),strong['mass'][288:]]),
            members=deepcopy(strong['members'][:288]+nm+strong['members'][288:]),mu=mu,scale=scale,t=4.)
    atoms['canonical_Raw']=dict(x=torch.cat([strong['x'][:288],strong['x'][:144],strong['x'][288:]]),
        y=torch.cat([strong['y'][:288],strong['y'][:144],strong['y'][288:]]),
        mass=torch.cat([strong['mass'][:144],.9*strong['mass'][144:288],.1*strong['mass'][:144],strong['mass'][288:]]),
        members=deepcopy(strong['members'][:288]+sm+strong['members'][288:]),mu=mu,scale=scale,t=4.)
    loaded=dict(scope_id=scope['id'],scope=scope,atoms=atoms)
    new={}
    for arm in NEW_ARMS:
        native=atoms[('G' if arm=='K11G' else 'P')+'_N']
        new[arm]={m['parent_token']:native['x'][i:i+8].clone()+.001 for i,m in enumerate(native['members']) if m['view']==0}
    risks=build_risks(loaded,new);audit=audit_risks(scope,risks)
    probe=probe_risk(scope,atoms,'synthetic-y0-c0',0)
    c.require(len(probe['x'])==172 and len(risks['Raw']['x'])==480,'probe172 and Raw480 fixed definitions')
    c.require(all(risks[a]['mass'] is atoms['canonical_GLP' if a=='K11G' else 'canonical_LP']['mass'] for a in NEW_ARMS),
        'all new risks retain original mass tensor objects')
    return dict(passed=True,synthetic_only=True,risks=9,new_variants=5,source_real=144,target_C_real=48,
        scientific_rows=dict(S=336,Raw=480,P_G=1488),generated_mass=1/30,classes_balanced=True,
        only_N_values_changed=True,probe_rows=172,probe_scope=probe['audit'],H_reads=0,query_pre_reads=0,new_fits=0)
