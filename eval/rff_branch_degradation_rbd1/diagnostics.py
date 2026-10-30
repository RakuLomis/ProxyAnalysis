"""RBD1 frozen, training-scope branch diagnostics. No fitting or H reader.

The compact row asset stores z00, delta-W scores and Fourier scores. Bias
changes and reference constants are endpoint-level immutable six-vectors.
Every four-corner score can therefore be reconstructed without a lossy
summary or duplicated constant. H diagnostics belong to the later evaluator.
"""
from common import *
import assets, features, solver

CORNERS=('B00','B10','B01','B11')
TOL=1e-10


def center_scores(value):
    return value-value.mean(-1,keepdim=True)


def logits_parts(x,phi,lr,joint):
    require(x.ndim==2 and x.shape[1]==167 and phi.shape==(len(x),64),
        'RBD1 frozen branch coordinates')
    w0,b0=lr['weight'],lr['bias'];wj,bj=joint['weight'][:,:167],joint['bias']
    vj=joint['weight'][:,167:]
    require(w0.shape==wj.shape==(6,167) and vj.shape==(6,64) and b0.shape==bj.shape==(6,),
        'RBD1 full six-class frozen parameters')
    z00=x@w0.T+b0
    dw=x@(wj-w0).T;db=bj-b0;fourier=phi@vj.T
    z10=x@wj.T+bj;z01=z00+fourier;z11=z10+fourier
    direct=torch.cat([x,phi],1)@joint['weight'].T+bj
    errors=dict(additive=float((z11-z00-dw-db-fourier).abs().max()),
        concatenated_forward=float((z11-direct).abs().max()))
    require(max(errors.values())<TOL,'RBD1 exact branch logit reconstruction')
    return dict(scores=dict(B00=z00,B10=z10,B01=z01,B11=z11),
        delta_weight=dw,delta_bias=db,fourier=fourier,errors=errors)


def row_quantities(parts,y,missing):
    """Labels are legal training labels or post-seal score-only labels."""
    n=len(y);idx=torch.arange(n,device=y.device);joint=parts['scores']['B11']
    competitors=joint.clone();competitors[idx,y]=-torch.inf
    k=competitors.argmax(1)  # first class is the deterministic tie rule
    own={};ce={};brier={};pred={};confidence={};fixed={}
    truth=F.one_hot(y,6).to(joint.dtype)
    for corner,score in parts['scores'].items():
        lp=score.log_softmax(1);p=lp.exp();other=score.clone();other[idx,y]=-torch.inf
        ce[corner]=-lp[idx,y];brier[corner]=(p-truth).square().sum(1)
        pred[corner]=score.argmax(1);confidence[corner]=p.max(1).values
        fixed[corner]=score[idx,y]-score[idx,k]
        own[corner]=score[idx,y]-other.max(1).values
    def margin(v):return v[idx,y]-v[idx,k]
    mw=margin(parts['delta_weight']);mf=margin(parts['fourier'])
    mb=parts['delta_bias'][y]-parts['delta_bias'][k]
    margin_error=float((fixed['B11']-fixed['B00']-mw-mb-mf).abs().max())
    aa=.5*((ce['B10']-ce['B00'])+(ce['B11']-ce['B01']))
    af=.5*((ce['B01']-ce['B00'])+(ce['B11']-ce['B10']))
    ce_error=float((aa+af-ce['B11']+ce['B00']).abs().max())
    require(max(margin_error,ce_error)<TOL,'RBD1 fixed-competitor margin/CE identities')
    cw=center_scores(parts['delta_weight']);cf=center_scores(parts['fourier'])
    cb=center_scores(parts['delta_bias'])[None,:].expand_as(cw)
    energy=dict(weight=cw.square().sum(1),bias=cb.square().sum(1),fourier=cf.square().sum(1),
        weight_bias=2*(cw*cb).sum(1),weight_fourier=2*(cw*cf).sum(1),bias_fourier=2*(cb*cf).sum(1))
    energy['total']=center_scores(joint-parts['scores']['B00']).square().sum(1)
    energy_error=float((sum(energy[v] for v in ['weight','bias','fourier','weight_bias','weight_fourier','bias_fourier'])
                        -energy['total']).abs().max())
    # Energy may have large units; report both original and relative error.
    relative_energy_error=energy_error/max(1.,float(energy['total'].abs().max()))
    require(relative_energy_error<TOL,'RBD1 centered branch energy cross-term identity')
    is_u=torch.isin(y,torch.as_tensor(missing,device=y.device,dtype=y.dtype))
    cids=[j for j in range(6) if j not in missing]
    cscore=joint[:,cids];kc=torch.as_tensor(cids,device=y.device,dtype=y.dtype)[cscore.argmax(1)]
    fixed_c={name:score[idx,y]-score[idx,kc] for name,score in parts['scores'].items()}
    cmw=parts['delta_weight'][idx,y]-parts['delta_weight'][idx,kc]
    cmb=parts['delta_bias'][y]-parts['delta_bias'][kc]
    cmf=parts['fourier'][idx,y]-parts['fourier'][idx,kc]
    c_margin_error=float((fixed_c['B11']-fixed_c['B00']-cmw-cmb-cmf).abs().max())
    require(c_margin_error<TOL,'RBD1 fixed joint-C competitor margin identity')
    correct0=pred['B00']==y;correctj=pred['B11']==y
    four_error=torch.where(correct0,torch.where(correctj,0,1),torch.where(correctj,2,3))
    return dict(ce=ce,brier=brier,prediction=pred,confidence=confidence,fixed_margin=fixed,
        actual_margin=own,competitor=k,C_competitor=kc,fixed_C_margin=fixed_c,is_U=is_u,
        margin_weight=mw,margin_bias=mb,margin_fourier=mf,
        C_margin_weight=cmw,C_margin_bias=cmb,C_margin_fourier=cmf,
        symmetric_CE_affine=aa,symmetric_CE_fourier=af,energy=energy,error_group=four_error,
        errors=dict(margin=margin_error,C_margin=c_margin_error,symmetric_CE=ce_error,relative_energy=relative_energy_error))


def _list(value):return value.detach().cpu().tolist()
def _array(value):return value.detach().cpu().numpy()


def _endpoint_meta(p,material,seed):
    return p['endpoint_meta'][(material,int(seed))]


def _kappa(p,material,seed):
    state=p['endpoints'][(material,int(seed))];meta=_endpoint_meta(p,material,seed)
    v=meta.get('kappa',meta.get('optimizer',{}).get('kappa',state.get('kappa')))
    require(v is not None and float(v) in KAPPAS,'RBD1 original frozen kappa')
    return float(v)


def _ce(logits,y,mass):
    return (mass*(logits.logsumexp(1)-logits.gather(1,y[:,None]).squeeze(1))).sum()


def nested_audit(r,p,material,seed,phi):
    d=p['materials'][material];x,y,mass=d['x'],d['y'],d['mass'];t=float(p['t'])
    lr=p['endpoints'][(material,0)];joint=p['endpoints'][(material,int(seed))]
    kappa=_kappa(p,material,seed);expanded=torch.cat([x,phi],1)
    v0=torch.zeros_like(joint['weight'][:,167:])
    embed=dict(weight=torch.cat([lr['weight'],v0],1),bias=lr['bias'])
    j0,g0,a0=solver.original_audit(lr,x,y,mass,t)
    je,ge,ae=solver.original_audit(embed,expanded,y,mass,t,kappa)
    jj,gj,aj=solver.original_audit(joint,expanded,y,mass,t,kappa)
    z0=x@lr['weight'].T+lr['bias'];ze=expanded@embed['weight'].T+embed['bias']
    e0log=float((center_scores(z0)-center_scores(ze)).abs().max())
    e0prob=float((z0.softmax(1)-ze.softmax(1)).abs().max())
    e0ce=abs(float(_ce(z0,y,mass)-_ce(ze,y,mass)))
    e0arg=bool(torch.equal(z0.argmax(1),ze.argmax(1)))
    e1=abs(float(j0-je));delta=float(jj-je)
    old0=_endpoint_meta(p,material,0)['optimizer'];oldj=_endpoint_meta(p,material,seed)['optimizer']
    metadata0=abs(float(j0)-float(old0['objective']));metadataj=abs(float(jj)-float(oldj['objective']))
    lam=.0005*(1+t);lamf=lam*kappa/167
    linear_l2=lam*joint['weight'][:,:167].square().sum()
    fourier_l2=lamf*joint['weight'][:,167:].square().sum()
    scale_prediction_error=float((phi@joint['weight'][:,167:].T-(2*phi)@(joint['weight'][:,167:]/2).T).abs().max())
    scale_penalty_error=abs(float(fourier_l2-4*lamf*(joint['weight'][:,167:]/2).square().sum()))
    theta_j=torch.cat([joint['weight'],joint['bias'][:,None]],1)
    theta_e=torch.cat([embed['weight'],embed['bias'][:,None]],1)
    distance=theta_j-theta_e
    convex_rhs=float((gj*distance).sum());gradient_distance=float(gj.abs().max()*distance.abs().sum())
    record=dict(role_id=r['id'],target=r['target'],group=r['group'],material=material,seed=int(seed),
        rows=len(x),t=t,kappa=kappa,lambda_x=lam,lambda_F=lamf,
        J_LR=float(j0),J_embed=float(je),J_joint=float(jj),joint_minus_embed=delta,
        LR_CE=float(_ce(z0,y,mass)),embed_CE=float(_ce(ze,y,mass)),
        joint_CE=float(_ce(expanded@joint['weight'].T+joint['bias'],y,mass)),
        LR_linear_L2=float(lam*lr['weight'].square().sum()),joint_linear_L2=float(linear_l2),
        joint_Fourier_L2=float(fourier_l2),LR_gradient=float(g0.abs().max()),
        joint_linear_gradient=float(gj[:,:167].abs().max()),joint_Fourier_gradient=float(gj[:,167:231].abs().max()),
        joint_bias_gradient=float(gj[:,-1].abs().max()),
        E0_centered_logit_error=e0log,E0_probability_error=e0prob,E0_CE_error=e0ce,E0_argmax_exact=e0arg,
        E1_objective_error=e1,E2_allowance=TOL,E2_pass=delta<=TOL,
        original_LR_objective_difference=metadata0,original_joint_objective_difference=metadataj,
        LR_objective_replay_error=a0['objective_replay_error'],LR_gradient_replay_error=a0['gradient_replay_error'],
        joint_objective_replay_error=aj['objective_replay_error'],joint_gradient_replay_error=aj['gradient_replay_error'],
        scaling_prediction_error=scale_prediction_error,scaling_penalty_error=scale_penalty_error,
        convex_gradient_inner_product=convex_rhs,gradient_distance_bound=gradient_distance,
        convexity_slack=convex_rhs-delta,training_scope_only=True,new_fit=False,H_reads=0)
    record['E0_pass']=max(e0log,e0prob,e0ce)<TOL and e0arg
    record['E1_pass']=e1<TOL
    record['original_risk_pass']=max(metadata0,metadataj)<TOL and max(float(g0.abs().max()),float(gj.abs().max()))<=1e-5
    record['scaling_pass']=max(scale_prediction_error,scale_penalty_error)<TOL
    record['passed']=all(record[k] for k in ['E0_pass','E1_pass','E2_pass','original_risk_pass','scaling_pass'])
    return record


def geometry(x,phi,mass,identity):
    """Weighted feature moments and full Gram spectra; diagnostic rank only."""
    require(abs(float(mass.sum())-1)<1e-12,'RBD1 geometry original normalized mass')
    summaries=[];columns=[];spectra=[]
    for block,values in [('linear',x),('Fourier',phi),('joined',torch.cat([x,phi],1))]:
        mean=mass@values;deviation=values-mean;sd=(mass@deviation.square()).sqrt()
        # One host transfer per vector, rather than one CUDA synchronization
        # for each of the 462 feature columns in this descriptive table.
        mean_cpu=_array(mean);sd_cpu=_array(sd)
        columns.extend([dict(identity,block=block,column=j,weighted_mean=float(mean_cpu[j]),weighted_SD=float(sd_cpu[j]))
                        for j in range(values.shape[1])])
        for centering,z in [('raw',values),('centered',deviation)]:
            gram=z.T@(mass[:,None]*z);gram=(gram+gram.T)/2
            eigen=torch.linalg.eigvalsh(gram)
            require(bool(torch.isfinite(eigen).all()),'RBD1 finite feature Gram spectrum')
            largest=max(0.,float(eigen.max()));cutoff=torch.finfo(x.dtype).eps*max(z.shape)*largest
            rank=int((eigen>cutoff).sum());squares=float(eigen.square().sum());trace=float(eigen.sum())
            participation=trace*trace/squares if squares>0 else 0.
            summaries.append(dict(identity,block=block,centering=centering,rows=len(x),columns=z.shape[1],
                rank=rank,rank_cutoff=cutoff,participation_rank=participation,trace=trace,
                eigenvalue_min=float(eigen.min()),eigenvalue_max=float(eigen.max()),
                rank_rule='eps64*max(n,d)*lambda_max; diagnostic only'))
            spectra.extend([dict(identity,block=block,centering=centering,index=j,eigenvalue=float(v))
                            for j,v in enumerate(eigen.detach().cpu().tolist())])
    return summaries,columns,spectra


def _cohort_metrics(parts,q,d,member,r,identity,penalties):
    """All conditional means explicitly normalize their own inherited mass."""
    w=d['mass'];y=d['y'];n=len(y);records=[]
    selections=[('all','all',torch.ones(n,device=y.device,dtype=torch.bool)),
        ('scope','U',q['is_U']),('scope','C',~q['is_U'])]
    for label in range(6):selections.append(('business',str(label),y==label))
    if 'slot_type' in member:
        for slot in sorted(member.slot_type.astype(str).unique()):
            mask=tensor(member.slot_type.astype(str).eq(slot).to_numpy(),torch.bool)
            selections.append(('slot',slot,mask))
    for category,value,take in selections:
        if not bool(take.any()):continue
        mass=w[take];total=mass.sum();norm=mass/total;truth=y[take]
        for corner in CORNERS:
            prob_ce=q['ce'][corner][take];correct=q['prediction'][corner][take]==truth
            pred_u=torch.isin(q['prediction'][corner][take],tensor(r['missing'],torch.long))
            true_u=q['is_U'][take]
            records.append(dict(identity,partition=category,partition_value=value,corner=corner,
                rows=int(take.sum()),mass=float(total),CE=float(norm@prob_ce),
                global_CE_component=float(mass@prob_ce),Brier=float(norm@q['brier'][corner][take]),
                accuracy=float(norm@correct.to(w.dtype)),confidence=float(norm@q['confidence'][corner][take]),
                fixed_margin=float(norm@q['fixed_margin'][corner][take]),
                actual_margin=float(norm@q['actual_margin'][corner][take]),
                U_to_C_mass=float((mass*(true_u&~pred_u).to(w.dtype)).sum()),
                C_to_U_mass=float((mass*(~true_u&pred_u).to(w.dtype)).sum()),
                linear_L2=penalties[corner]['linear_L2'],Fourier_L2=penalties[corner]['Fourier_L2'],
                penalty_is_model_global_not_conditional=True,
                total_objective=float(norm@prob_ce)+sum(penalties[corner].values())))
    paths=[]
    for category,value,take in selections:
        if not bool(take.any()):continue
        norm=w[take]/w[take].sum()
        vals={corner:float(norm@q['ce'][corner][take]) for corner in CORNERS}
        aa=.5*((vals['B10']-vals['B00'])+(vals['B11']-vals['B01']))
        af=.5*((vals['B01']-vals['B00'])+(vals['B11']-vals['B10']))
        error=abs(aa+af-vals['B11']+vals['B00'])
        require(error<TOL,'RBD1 grouped symmetric CE identity')
        paths.append(dict(identity,partition=category,partition_value=value,**{v+'_CE':vals[v] for v in CORNERS},
            affine_contribution=aa,Fourier_contribution=af,total_CE_change=vals['B11']-vals['B00'],
            identity_error=error,causal_interpretation=False))
    return records,paths


def _row_assets(parts,q,d,identity):
    n=len(d['x']);idx=np.arange(n)
    compact=dict(row_index=idx)
    for name,values in [('z00',parts['scores']['B00']),('deltaW',parts['delta_weight']),('Fourier',parts['fourier'])]:
        arr=_array(values)
        compact.update({name+str(j):arr[:,j] for j in range(6)})
    metrics=dict(row_index=idx,competitor=_array(q['competitor']),C_competitor=_array(q['C_competitor']),
        is_U=_array(q['is_U']),old_error_group=_array(q['error_group']),
        deltaW_margin=_array(q['margin_weight']),deltaBias_margin=_array(q['margin_bias']),
        Fourier_margin=_array(q['margin_fourier']),symmetric_CE_affine=_array(q['symmetric_CE_affine']),
        symmetric_CE_Fourier=_array(q['symmetric_CE_fourier']),
        C_deltaW_margin=_array(q['C_margin_weight']),C_deltaBias_margin=_array(q['C_margin_bias']),
        C_Fourier_margin=_array(q['C_margin_fourier']))
    for field in ['ce','brier','prediction','confidence','fixed_margin','fixed_C_margin','actual_margin']:
        metrics.update({corner+'_'+field:_array(value) for corner,value in q[field].items()})
    metrics.update({'energy_'+k:_array(v) for k,v in q['energy'].items()})
    return pd.DataFrame(compact),pd.DataFrame(metrics)


def _group_rows(member,rowmetrics,d,identity):
    value=member[['parent_token','content_id']].copy().reset_index(drop=True)
    value['mass']=_array(d['mass']);metrics=rowmetrics.copy();metrics['mass']=value['mass']
    nominal={'row_index','competitor','C_competitor','old_error_group','is_U','mass'}
    names=[c for c in metrics if c not in nominal and not c.endswith('_prediction')
           and pd.api.types.is_numeric_dtype(metrics[c])]
    for group in range(4):
        key='old_error_group_'+str(group)+'_fraction'
        metrics[key]=metrics.old_error_group.eq(group).astype(float);names.append(key)
    for name in names:value[name]=metrics[name].to_numpy()*value.mass
    outputs=[]
    for level in ['parent_token','content_id']:
        grouped=value.groupby(level,sort=True,dropna=False)[['mass',*names]].sum().reset_index()
        for name in names:grouped[name]=grouped[name]/grouped.mass
        grouped['level']=level;grouped=grouped.rename(columns={level:'identity_key'})
        for k,v in identity.items():grouped[k]=v
        outputs.append(grouped)
    return pd.concat(outputs,ignore_index=True)


def _spectral_shift(data,reference,phi,reference_phi,joint,identity):
    records=[]
    for y in range(6):
        a=data['y']==y;b=reference['y']==y
        require(bool(a.any()) and bool(b.any()),'RBD1 all classes present in within-training material reference')
        wa=data['mass'][a];wa=wa/wa.sum();wb=reference['mass'][b];wb=wb/wb.sum()
        ma=wa@data['x'][a];mb=wb@reference['x'][b]
        pa=wa@phi[a];pb=wb@reference_phi[b];delta_phi=pa-pb
        sa=phi[a]-pa;sb=reference_phi[b]-pb
        ca=sa.T@(wa[:,None]*sa);cb=sb.T@(wb[:,None]*sb)
        delta_score=center_scores(joint['weight'][:,167:]@delta_phi)
        records.append(dict(identity,class_id=y,label_id=LABELS[y],
            delta_x=_list(ma-mb),delta_phi=_list(delta_phi),centered_spectral_score_shift=_list(delta_score),
            delta_x_RMS=float((ma-mb).square().mean().sqrt()),delta_phi_RMS=float(delta_phi.square().mean().sqrt()),
            centered_spectral_score_RMS=float(delta_score.square().mean().sqrt()),
            generated_phi_mean=_list(pa),reference_phi_mean=_list(pb),
            generated_centered_phi_variance=_list(ca.diag()),reference_centered_phi_variance=_list(cb.diag()),
            generated_centered_phi_covariance_trace=float(ca.trace()),reference_centered_phi_covariance_trace=float(cb.trace()),
            centered_phi_covariance_RMSE=float((ca-cb).square().mean().sqrt()),
            reference_kind='real-target-C-post' if y not in identity['missing'] else 'adapted-source-U-post',
            true_target_U_used=False,OOF=False))
    return records


def run_role(r,p):
    """Complete one old role's train/reference diagnostics, or stop at E0-2."""
    guard();root=OUT/'diagnostics'/r['id'];marker=root/'complete.json'
    if marker.exists():return sealed(marker)
    require(p['role_id']==r['id'],'RBD1 diagnostic role identity')
    rr=p['materials']['RR'];nested=[];paths=[];risks=[];cepaths=[];geom=[];cols=[];eigen=[];shifts=[]
    constants=[];rowcounts=0;maxima=dict(additive=0.,concatenated_forward=0.,margin=0.,C_margin=0.,symmetric_CE=0.,relative_energy=0.,centered_rewrite=0.)
    reference_phi={int(seed):features.fourier(p['reference_x'],p['basis'],seed) for seed in SEEDS}
    rrphi={int(seed):features.fourier(rr['x'],p['basis'],seed) for seed in SEEDS}
    reference_members=assets.members_frame(r,rr,p)
    rr_member_path=root/'members/R-reference.parquet';save(reference_members,rr_member_path);paths.append(rr_member_path)
    for material in MATERIALS:
        guard();data=p['materials'][material];lr=p['endpoints'][(material,0)]
        member=assets.members_frame(r,data,p)
        require(len(member)==len(data['x']) and np.array_equal(member.class_id.to_numpy(int),_array(data['y'])),
            'RBD1 diagnostic exact metadata/row alignment')
        member_path=root/'members'/(material+'.parquet');save(member,member_path);paths.append(member_path)
        for seed in SEEDS:
            guard();seed=int(seed);joint=p['endpoints'][(material,seed)];kappa=_kappa(p,material,seed)
            phi=features.fourier(data['x'],p['basis'],seed)
            audit=nested_audit(r,p,material,seed,phi);nested.append(audit)
            nested_path=root/'nested-objective-audit.parquet';save(pd.DataFrame(nested),nested_path)
            if not audit['passed']:
                failure=root/'nested-stop.json';write(failure,dict(passed=False,role_id=r['id'],material=material,
                    seed=seed,audit=audit,old_results_unchanged=True,reason='RBD1 E0/E1/E2 or original-risk qualification failed',
                    no_new_fit=True,H_reads=0))
                raise RuntimeError('RBD1 nested audit did not qualify '+r['id']+' '+material+' '+str(seed))
            mean_phi=reference_phi[seed].mean(0);lam=.0005*(1+float(p['t']));lamf=lam*kappa/167
            w0=lr['weight'];wj=joint['weight'][:,:167];vj=joint['weight'][:,167:]
            penalty=dict(B00=dict(linear_L2=float(lam*w0.square().sum()),Fourier_L2=0.),
                B10=dict(linear_L2=float(lam*wj.square().sum()),Fourier_L2=0.),
                B01=dict(linear_L2=float(lam*w0.square().sum()),Fourier_L2=float(lamf*vj.square().sum())),
                B11=dict(linear_L2=float(lam*wj.square().sum()),Fourier_L2=float(lamf*vj.square().sum())))
            constants.append(dict(material=material,seed=seed,delta_bias=_list(joint['bias']-lr['bias']),
                mPhi=_list(mean_phi),Fourier_constant=_list(vj@mean_phi),
                centered_Fourier_constant=_list(center_scores(vj@mean_phi)),
                reference_kind='352 equally weighted real training parents; excludes CORAL copies',
                original_feature_centering=False,penalties=penalty))
            base_identity=dict(role_id=r['id'],target=r['target'],group=r['group'],material=material,
                seed=seed,t=float(p['t']),kappa=kappa)
            for cohort,d,ph,members in [('training',data,phi,member),('R-reference',rr,rrphi[seed],reference_members)]:
                guard();identity=dict(base_identity,cohort=cohort)
                parts=logits_parts(d['x'],ph,lr,joint);q=row_quantities(parts,d['y'],r['missing'])
                rewrite=d['x']@wj.T+(ph-mean_phi)@vj.T+joint['bias']+vj@mean_phi
                rewrite_error=float((rewrite-parts['scores']['B11']).abs().max())
                require(rewrite_error<TOL,'RBD1 fixed-reference feature recentering leaves model unchanged')
                for k,v in dict(parts['errors'],**q['errors'],centered_rewrite=rewrite_error).items():maxima[k]=max(maxima[k],v)
                metrics,paths_ce=_cohort_metrics(parts,q,d,members,r,identity,penalty)
                risks.extend(metrics);cepaths.extend(paths_ce)
                raw,rowmetrics=_row_assets(parts,q,d,identity)
                directory=root/'rows'/material/('seed'+str(seed))/cohort
                a=directory/'branch-score-rows.parquet';b=directory/'row-metrics.parquet';c=directory/'parent-content-summary.parquet'
                save(raw,a);save(rowmetrics,b);save(_group_rows(members,rowmetrics,d,identity),c);paths.extend([a,b,c])
                rowcounts+=len(raw)
                # Full feature spectra are emitted once for each distinct cohort/material/seed.
                # R-reference is shared by all ten model materials and needs only one copy.
                if cohort=='training' or material==MATERIALS[0]:
                    g,cc,ee=geometry(d['x'],ph,d['mass'],identity);geom.extend(g);cols.extend(cc);eigen.extend(ee)
            shifts.extend(_spectral_shift(data,rr,phi,rrphi[seed],joint,dict(base_identity,missing=list(r['missing']))))
        progress('RBD1_frozen_material_complete',role_id=r['id'],material=material,new_fits=0,H_reads=0)
    for name,frame in [('nested-objective-audit',pd.DataFrame(nested)),('risk-components',pd.DataFrame(risks)),
        ('symmetric-CE-paths',pd.DataFrame(cepaths)),('feature-geometry-summary',pd.DataFrame(geom)),
        ('feature-geometry-columns',pd.DataFrame(cols)),('feature-geometry-eigenvalues',pd.DataFrame(eigen)),
        ('class-spectral-shift',pd.DataFrame(shifts))]:
        path=root/(name+'.parquet');save(frame,path)
        if path not in paths:paths.append(path)
    constant_path=root/'branch-constants.json';write(constant_path,dict(passed=True,role_id=r['id'],endpoints=constants,
        error_group_labels={0:'both-correct',1:'LR-only-correct',2:'joint-only-correct',3:'both-wrong'},
        reconstruction='B00=z00; B10=z00+deltaW+delta_bias; B01=z00+Fourier; B11=B10+Fourier',
        constants_join_keys=['material','seed'],row_join_keys=['row_index'],new_fit=False,H_reads=0))
    paths.append(constant_path)
    scope=root/'scope.json';write(scope,dict(passed=True,role_id=r['id'],materials=list(MATERIALS),
        cohorts=['original-training-risk','same-training-content legal R reference'],OOF=False,
        true_target_U_used=False,H_reads=0,new_fit=False,seed_count=3,reference_real_parents=352,
        global_E2_gate='joint_minus_embed <= 1e-10; new audit, not guaranteed by prior stationarity gate',
        centered_reference_diagnostic_only=True,raw_score_rows=rowcounts,
        compact_float64_rows=True,full_six_vectors_retained=True,constant_bias_stored_once=True,
        diagnostic_max_errors=maxima,missing_source_models='NA_not_produced'))
    paths.append(scope)
    seal(marker,paths,role_id=r['id'],materials=10,RFF_endpoints=30,LR_endpoints=10,
        nested_checks=30,raw_score_rows=rowcounts,new_fits=0,H_reads=0,target_U_training_numeric_reads=0,
        all_nested_qualified=True,all_reconstruction_qualified=True)
    return sealed(marker)
