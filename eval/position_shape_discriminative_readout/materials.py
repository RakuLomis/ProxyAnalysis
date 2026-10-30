"""PSD1 pure location/shape materials and exact historical LR risk reuse.

P/R use the accepted GBD/MGD standardized arrays including old shifts. New
corrections remain source-business centered over 48 parents. MARG expands
whole donors before any nonlinear readout; no new generation is available.
"""
from common import *
import frozen_assets


def fingerprint(data, mu, scale, t):
    return frozen_assets.fingerprint(data, mu, scale, t)


def _quality(data):
    x,y,mass = data['x'],data['y'],data['mass']
    require(x.is_cuda and x.dtype == torch.float64 and x.ndim == 2 and x.shape[1] == 167
            and y.dtype == torch.long and mass.dtype == torch.float64 and
            len(x) == len(y) == len(mass) and bool(torch.isfinite(x).all()) and bool((mass>0).all()),
            'PSD1 finite CUDA64 material')
    total = abs(float(mass.sum())-1.)
    classes = float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())
    require(total <= 1e-12 and classes <= 1e-12,'PSD1 global/equal class risk mass')
    return total,classes


def _means(data):
    return torch.stack([(data['mass'][data['y']==label]@data['x'][data['y']==label]) /
                        data['mass'][data['y']==label].sum() for label in range(6)])


def _context(r, data):
    members = pd.DataFrame(data['members']).reset_index(drop=True)
    require(len(members)==832 and set(members.role_id)=={r['id']} and set(members.material)=={'P'},
            'PSD1 original PP member identity')
    require(np.array_equal(members.class_id.to_numpy(int),data['y'].detach().cpu().numpy()) and
            set(members.content_id)==set(r['train_contents']) and
            not set(members.content_id)&set(r['validation_contents']), 'PSD1 PP content/label isolation')
    is_u = members.class_id.isin(r['missing']).to_numpy()
    require(int(is_u.sum())==768 and int((~is_u).sum())==64,'PSD1 original C/U row partition')
    rows,records,parent_mass = [],[],[]
    for parent in sorted(members.loc[is_u,'parent_token'].astype(str).unique()):
        part = members.loc[is_u & members.parent_token.astype(str).eq(parent).to_numpy()].sort_values('view')
        require(len(part)==8 and part.view.tolist()==list(range(8)) and
                all(part[key].nunique()==1 for key in ['source_deployment','content_id','class_id','business_label']),
                'PSD1 complete original parent/eight views')
        ix=torch.as_tensor(part.index.to_numpy(),device=device(),dtype=torch.long)
        rows.append(ix);parent_mass.append(data['mass'][ix].sum());first=part.iloc[0]
        records.append(dict(parent_token=parent,protocol=str(first.source_deployment),
            content_id=str(first.content_id),class_id=int(first.class_id),label_id=str(first.business_label)))
    meta=pd.DataFrame(records);row_index=torch.stack(rows);pm=torch.stack(parent_mass)
    require(len(meta)==96 and row_index.shape==(96,8) and
            torch.unique(row_index).numel()==768 and set(meta.protocol)==set(r['sources']),
            'PSD1 exact source U parent coverage')
    for label in r['missing']:
        part=meta[meta.class_id.eq(label)]
        require(len(part)==48 and part.groupby('protocol').size().eq(16).all() and
                part.groupby(['protocol','content_id']).size().eq(4).all(),
                'PSD1 source-business 48-parent centering support')
    return dict(meta=meta,parent_mass=pm,row_index=row_index,C_rows=np.flatnonzero(~is_u),
                U_rows=np.flatnonzero(is_u),members=members,rows=832)


def prepare_role(r):
    guard(); require(r['kind']=='outer' and len(r['sources'])==3,'PSD1 formal training role')
    # Both producer payloads are certified by existing completion inventories.
    gbd=artifact(GBD/'materials'/r['id']/'bundle.pt')
    mgd=artifact(MGD/'materials'/r['id']/'bundle.pt')
    require(gbd['role_id']==mgd['role_id']==r['id'] and
            float(gbd['t'])==float(mgd['t'])==float(r['ptp_t']), 'PSD1 historical role/t alignment')
    mu,scale,t=gbd['mu'],gbd['scale'],float(gbd['t'])
    require(torch.equal(mu,mgd['mu']) and torch.equal(scale,mgd['scale']) and
            mu.shape==scale.shape==(167,) and bool((scale>0).all()),'PSD1 exact common historical scale')
    datasets={'P-NONE':dict(gbd['datasets']['P']),'R-NONE':dict(mgd['datasets']['RP']),
              'RR':dict(gbd['datasets']['Post'])}
    for name,oldname in [('P-NONE','PP'),('RR','RR')]:
        old=mgd['datasets'][oldname];new=datasets[name]
        require(all(torch.equal(old[key],new[key]) for key in ('x','y','mass')),
                'PSD1 GBD/MGD exact inherited data '+name)
    base=datasets['P-NONE'];context=_context(r,base)
    centers={name:_means(data) for name,data in datasets.items()}
    for name,data in datasets.items():
        _quality(data);fp=fingerprint(data,mu,scale,t)
        require(fp==data['fingerprint'],'PSD1 unchanged producer training fingerprint '+name)
        data.update(mu=mu,scale=scale,t=t,arm=name,training_fingerprint=fp,
                    audit=dict(passed=True,role_id=r['id'],arm=name,rows=len(data['x']),
                               inherited_exact=True,new_generation=0))
    for label in r['missing']:
        take=base['y']==label
        relative(datasets['R-NONE']['x'][take]-centers['RR'][label],
                 base['x'][take]-centers['P-NONE'][label], 'PSD1 exact RP centered material')
    cix=torch.as_tensor(context['C_rows'],device=device(),dtype=torch.long)
    require(torch.equal(base['x'][cix],datasets['R-NONE']['x'][cix]),'PSD1 unchanged RP C rows')
    shared=frozen_assets.training_post(r)
    relative(shared['mu'],mu,'PSD1 common real-post mu replay')
    relative(shared['scale'],scale,'PSD1 common real-post scale replay')
    require(torch.equal(shared['mu'],mu) and torch.equal(shared['scale'],scale),
            'PSD1 exact canonical S/GBD scale required before old endpoint reuse')
    sd=dict(x=shared['x'],y=shared['y'],mass=shared['mass'],mu=mu,scale=scale,t=t,
            members=shared['members'],arm='S')
    _quality(sd);sd['fingerprint']=fingerprint(sd,mu,scale,t)
    sd['training_fingerprint']=sd['fingerprint'];sd['audit']=dict(passed=True,rows=640,
        same_original_CC1_S_slots=True,original_mass_rule=True,new_generation=0)
    datasets['S']=sd
    heads,head_audit=frozen_assets.load_frozen_heads(r)
    require(torch.equal(head_audit['mu'],mu) and torch.equal(head_audit['scale'],scale),
            'PSD1 frozen correction uses exact output coordinate')
    infos=frozen_assets.cached_corrections(r,context,heads)
    return dict(role_id=r['id'],mu=mu,scale=scale,t=t,datasets=datasets,context=context,
                head_infos=infos,heads=heads,head_audit=head_audit,post=shared,
                reference_x=shared['reference_x'],centers=centers,material_cache={},new_generation=0)


def build_material(r, prepared, arm):
    guard();require(prepared['role_id']==r['id'],'PSD1 material role identity')
    if arm.endswith('-LR'):arm=arm[:-3]
    elif arm.endswith('-RFF'):arm=arm[:-4]
    if arm in {'P-NONE','R-NONE','RR','S'}:return prepared['datasets'][arm]
    require(arm in {'P-ID','R-ID','P-MARG','R-MARG','R-LIN-ID','R-GT-ID'},
            'PSD1 fixed position-shape material arm')
    cache=prepared['material_cache']
    if arm in cache:return cache[arm]
    background='P-NONE' if arm.startswith('P-') else 'R-NONE'
    base=prepared['datasets'][background];ctx=prepared['context'];meta=ctx['meta']
    rows=ctx['row_index'];crows=torch.as_tensor(ctx['C_rows'],device=device(),dtype=torch.long)
    head='P-LIN' if arm=='R-LIN-ID' else ('P-LOCAL4-GroupTarget' if arm=='R-GT-ID' else 'P-LOCAL4')
    correction=prepared['head_infos'][head]['d'];pm=ctx['parent_mass']
    require(correction.shape==(96,167) and bool(torch.isfinite(correction).all()),
            'PSD1 whole standardized parent correction')
    center_error=0.
    for label,part in meta.groupby('class_id',sort=True):
        ix=torch.as_tensor(part.index.to_numpy(),device=device(),dtype=torch.long)
        require(len(ix)==48,'PSD1 never recenter the sixteen-parent block')
        w=pm[ix]/pm[ix].sum()
        center_error=max(center_error,relative(w@correction[ix],torch.zeros_like(correction[0]),
                                              'PSD1 correction business mean zero'))
    original=base['x'][rows];within=0.
    if 'MARG' in arm:
        donor_for={}
        for _,part in meta.groupby(['class_id','protocol'],sort=True):
            indices=torch.as_tensor(part.index.to_numpy(),device=device(),dtype=torch.long)
            require(len(indices)==16,'PSD1 MARG fixed same-business/source donor block')
            for recipient in indices.detach().cpu().tolist():donor_for[recipient]=indices
        chunks=[];ys=[];masses=[];recipients=[];donors=[];views=[];original_rows=[]
        for recipient in range(96):
            donor=donor_for[recipient]
            chunk=original[recipient][None,:,:]+correction[donor,None,:]
            chunks.append(chunk.reshape(128,167));ys.append(base['y'][rows[recipient]].repeat(16))
            masses.append(base['mass'][rows[recipient]].repeat(16)/16)
            within=max(within,relative(chunk-chunk[:,:1],
                (original[recipient]-original[recipient,:1])[None].expand(16,8,167),
                'PSD1 MARG preserves recipient-donor eight-view differences'))
            recipients.extend([recipient]*128);donors.extend(donor[:,None].expand(16,8).reshape(-1).detach().cpu().tolist())
            views.extend(list(range(8))*16);original_rows.extend(rows[recipient].repeat(16).detach().cpu().tolist())
        x=torch.cat([base['x'][crows],*chunks]);y=torch.cat([base['y'][crows],*ys])
        mass=torch.cat([base['mass'][crows],*masses]);new_c=torch.arange(64,device=device())
        require(x.shape==(12352,167) and float((mass[64:]-1/36864).abs().max())<=1e-12,
                'PSD1 MARG explicit original global quality')
        members=dict(format='PSD1-expanded-recipient-donor-view-v1',background=background,
            parent_tokens=meta.parent_token.tolist(),recipient=recipients,donor=donors,view=views,
            original_row=original_rows,C_original_rows=ctx['C_rows'].tolist())
    else:
        x=base['x'].clone();x[rows.reshape(-1)]=(original+correction[:,None,:]).reshape(768,167)
        y,mass,new_c=base['y'],base['mass'],crows
        within=relative(x[rows]-x[rows][:,:1],original-original[:,:1],
                        'PSD1 ID eight-view differences')
        members=base['members']
    data=dict(x=x,y=y,mass=mass,members=members,mu=prepared['mu'],scale=prepared['scale'],
              t=prepared['t'],arm=arm)
    total_error,class_error=_quality(data)
    require(torch.equal(x[new_c],base['x'][crows]) and torch.equal(y[new_c],base['y'][crows])
            and torch.equal(mass[new_c],base['mass'][crows]),'PSD1 C exact features/labels/mass')
    mean_error=relative(_means(data),_means(base),'PSD1 background six-class means retained')
    fp=fingerprint(data,prepared['mu'],prepared['scale'],prepared['t'])
    data.update(fingerprint=fp,training_fingerprint=fp,parent_d=correction,
        audit=dict(passed=True,role_id=r['id'],arm=arm,background=background,head=head,rows=len(x),
            C_rows=64,U_rows=len(x)-64,alpha=1.,C_exact=True,total_mass_error=total_error,
            class_mass_error=class_error,mean_relative_error=mean_error,
            within_parent_difference_error=within,centered_correction_error=center_error,
            centering='source-business-48-parents',no_clipping=True,no_normalization=True,
            no_new_generation=True,MARG_self_fraction=1/16 if 'MARG' in arm else None,
            correction_source=prepared['head_infos'][head]['cached_source'],
            correction_source_sha256=prepared['head_infos'][head]['cached_source_sha256']))
    cache[arm]=data;return data


def _entry(r, arm):
    entry=contract()['reuse_endpoints'][r['id']][arm]
    path=ROOT/entry['path'];metadata=ROOT/(entry.get('metadata_path') or entry.get('metadata') or str(path.with_suffix('.json')))
    info=read(old_file(metadata,'PSD1 historical LR sidecar'))
    checked(path,entry['sha256'],'PSD1 historical LR parameter hash')
    return entry,path,info


def old_endpoints(r, prepared):
    """Replay all seven original numerical risks; never refit old parameters."""
    import numeric
    result={}
    for arm in OLD_LR_ARMS:
        guard();entry,path,meta=_entry(r,arm);state=artifact(path)
        require(meta['role_id']==r['id'] and meta['sha256']==entry['sha256'] and
                meta['optimizer']['accepted'] and meta['optimizer']['dimensions']==167 and
                float(meta['optimizer']['t'])==prepared['t'],'PSD1 historical LR identity/acceptance/t')
        if arm=='L-P-OLD-LR':
            data=frozen_assets.small_slot(r,prepared['post'])
            require(data['training_fingerprint']==meta['training_fingerprint'],
                    'PSD1 L-P exact original CC1 risk fingerprint')
            fp=data['training_fingerprint']
        else:
            data=build_material(r,prepared,arm)
            fp=data['fingerprint']
            field='training_fingerprint' if 'training_fingerprint' in meta else ('fingerprint' if 'fingerprint' in meta else None)
            if field:require(meta[field]==fp,'PSD1 reused LR exact original risk fingerprint '+arm)
        state=dict(state)
        if 'mu' not in state:state.update(mu=prepared['mu'],scale=prepared['scale'])
        require(torch.equal(state['mu'],prepared['mu']) and torch.equal(state['scale'],prepared['scale']),
                'PSD1 historical LR original coordinates unchanged')
        theta=torch.cat([state['weight'],state['bias'][:,None]],1)
        _,_,replay=numeric.audit(theta,data['x'],data['y'],data['mass'],prepared['t'])
        saved=meta['optimizer'];difference=abs(replay['objective']-saved['objective'])
        require(replay['max_gradient']<=1e-5 and replay['objective_replay_error']<1e-10 and
                replay['gradient_replay_error']<1e-10 and difference<1e-10,
                'PSD1 historical LR original weighted CE/L2 replay '+arm)
        require(saved['lbfgs_updates']<=1024 and saved['newton_updates']<=32 and
                saved['function_evaluations']<=20000,'PSD1 old NR2 numerical policy')
        result[arm]=dict(state=state,metadata=meta,source_path=rel(path),source_sha256=entry['sha256'],
            replay=dict(passed=True,**replay,objective_value_difference=difference,fingerprint=fp,new_fit=False))
    return result


def independent_MARG_risk_replay(r, prepared, arm, transform=None, kappa=None):
    """Fixed-parameter expanded CE/gradient versus independent donor enumeration.

    The expectation side never reads the expanded x/y/mass. Optional transform
    is applied only after each recipient/donor has been formed, so this check
    also covers nonlinear RFF without averaging its inputs or outputs.
    """
    guard();require(arm in {'P-MARG','R-MARG'},'PSD1 independent MARG policy')
    data=build_material(r,prepared,arm);base=prepared['datasets']['P-NONE' if arm.startswith('P-') else 'R-NONE']
    ctx=prepared['context'];rows=ctx['row_index'];meta=ctx['meta']
    correction=prepared['head_infos']['P-LOCAL4']['d']
    mapping=(lambda value:value) if transform is None else transform
    allx=mapping(data['x']);width=allx.shape[1]
    require(width in (167,231) and bool(torch.isfinite(allx).all()),'PSD1 MARG replay coordinate')
    coefficients=torch.linspace(-.003,.004,6*(width+1),device=device(),dtype=torch.float64).reshape(6,width+1)
    lx=.0005*(1+prepared['t']);penalty=torch.full((width,),lx,device=device(),dtype=torch.float64)
    if width==231:
        require(kappa is not None and float(kappa) in KAPPAS,'PSD1 replay registered RFF penalty')
        penalty[167:]=lx*float(kappa)/167
    else:require(kappa is None,'PSD1 LR replay has no RFF penalty')
    z=allx@coefficients[:,:width].T+coefficients[:,width]
    ce=(data['mass']*(z.logsumexp(1)-z.gather(1,data['y'][:,None]).squeeze(1))).sum()
    err=(z.softmax(1)-F.one_hot(data['y'],6))*data['mass'][:,None]
    actual_gradient=torch.cat([err.T@allx+2*penalty[None,:]*coefficients[:,:width],err.sum(0)[:,None]],1)
    regularizer=(penalty[None,:]*coefficients[:,:width].square()).sum()
    expected_ce=allx.new_zeros(());expected_gradient=torch.zeros_like(coefficients)
    crows=torch.as_tensor(ctx['C_rows'],device=device(),dtype=torch.long)
    chunks=[(base['x'][crows],base['y'][crows],base['mass'][crows])]
    group_for={}
    for _,part in meta.groupby(['class_id','protocol'],sort=True):
        indices=torch.as_tensor(part.index.to_numpy(),device=device(),dtype=torch.long)
        require(len(indices)==16,'PSD1 enumerated sixteen donor support')
        for recipient in indices.detach().cpu().tolist():group_for[recipient]=indices
    for recipient in range(96):
        donors=group_for[recipient]
        value=base['x'][rows[recipient]][None,:,:]+correction[donors,None,:]
        chunks.append((value.reshape(128,167),base['y'][rows[recipient]].repeat(16),
                       base['mass'][rows[recipient]].repeat(16)/16))
    for raw,y,mass in chunks:
        x=mapping(raw);logits=x@coefficients[:,:width].T+coefficients[:,width]
        expected_ce+=(F.cross_entropy(logits,y,reduction='none')*mass).sum()
        e=(logits.softmax(1)-F.one_hot(y,6))*mass[:,None]
        expected_gradient[:,:width]+=e.T@x;expected_gradient[:,width]+=e.sum(0)
    expected_gradient[:,:width]+=2*penalty[None,:]*coefficients[:,:width]
    objective_error=abs(float(ce+regularizer)-float(expected_ce+regularizer))
    gradient_error=float((actual_gradient-expected_gradient).abs().max())
    require(objective_error<1e-10 and gradient_error<1e-10,
            'PSD1 MARG expanded versus enumerated weighted risk')
    return dict(passed=True,role_id=r['id'],arm=arm,dimensions=width,kappa=kappa,
        expanded_rows=len(allx),recipient_parent_count=96,donors_per_parent=16,
        objective=float(ce+regularizer),expected_objective=float(expected_ce+regularizer),
        CE=float(ce),L2=float(regularizer),objective_replay_error=objective_error,
        gradient_replay_error=gradient_error,enumeration_before_nonlinear=True,
        L2_added_once=True,new_fits=0,actual_H_reads=0)


def synthetic_test():
    """Independent constructed parent/view cohort; no historical payload read."""
    guard();missing=[2,4];protocols=['source-a','source-b','source-c']
    role=dict(id='PSD1-synthetic',kind='outer',target='target',sources=protocols,missing=missing,
        train_contents=[f'c{y}-{i}' for y in range(6) for i in range(4)],validation_contents=['synthetic-held'],ptp_t=1.)
    records=[];labels=[]
    for label in [y for y in range(6) if y not in missing]:
        for content in range(4):
            for repeat in range(4):
                records.append(dict(parent_token=f'C-{label}-{content}-{repeat}',source_deployment='target',
                    content_id=f'c{label}-{content}',business_label=LABELS[label],class_id=label,
                    view=-1,role_id=role['id'],material='P'));labels.append(label)
    for label in missing:
        for protocol in protocols:
            for content in range(4):
                for repeat in range(4):
                    parent=f'U-{label}-{protocol}-{content}-{repeat}'
                    for view in range(8):
                        records.append(dict(parent_token=parent,source_deployment=protocol,content_id=f'c{label}-{content}',
                            business_label=LABELS[label],class_id=label,view=view,role_id=role['id'],material='P'))
                        labels.append(label)
    y=tensor(labels,torch.long);mass=torch.where(torch.isin(y,tensor(missing,torch.long)),
        tensor(1/2304),tensor(1/96))
    values=torch.arange(832*167,device=device(),dtype=torch.float64).reshape(832,167)
    x=torch.sin(values/101.)+values/100000.;mu=torch.zeros(167,device=device(),dtype=torch.float64)
    scale=torch.ones_like(mu);base=dict(x=x,y=y,mass=mass,members=records,mu=mu,scale=scale,t=1.)
    base['fingerprint']=fingerprint(base,mu,scale,1.)
    context=_context(role,base);rx=x.clone()
    for label in missing:rx[y==label]+=(label+1)/7
    shifted=dict(base,x=rx);shifted['fingerprint']=fingerprint(shifted,mu,scale,1.)
    d=torch.zeros((96,167),device=device(),dtype=torch.float64)
    vector=torch.arange(167,device=device(),dtype=torch.float64)/1000
    for label,part in context['meta'].groupby('class_id',sort=True):
        ix=torch.as_tensor(part.index.to_numpy(),device=device(),dtype=torch.long)
        d[ix]=(torch.arange(48,device=device(),dtype=torch.float64)-23.5)[:,None]*vector[None,:]
    info=dict(d=d,cached_source='synthetic-only',cached_source_sha256='not-a-historical-claim')
    prepared=dict(role_id=role['id'],mu=mu,scale=scale,t=1.,datasets={'P-NONE':base,'R-NONE':shifted},
        context=context,head_infos={name:info for name in frozen_assets.HEADS},material_cache={})
    audits=[]
    require(build_material(role,prepared,'P-NONE')['x'] is x,'PSD1 synthetic NONE aliases original bytes')
    for arm in ['P-ID','R-ID','P-MARG','R-MARG','R-LIN-ID','R-GT-ID']:
        audits.append(build_material(role,prepared,arm)['audit'])
    zero=dict(prepared,head_infos={name:dict(info,d=torch.zeros_like(d)) for name in frozen_assets.HEADS},material_cache={})
    require(torch.equal(build_material(role,zero,'P-ID')['x'],x),
            'PSD1 centered CONST/zero correction exact replay')
    risks=[independent_MARG_risk_replay(role,prepared,arm) for arm in ['P-MARG','R-MARG']]
    return dict(passed=True,constructed_rows=832,parents=96,audits=audits,independent_MARG=risks,
                CONST_exact=True,NONE_exact=True,new_fits=0,historical_payload_reads=0,actual_H_reads=0)
