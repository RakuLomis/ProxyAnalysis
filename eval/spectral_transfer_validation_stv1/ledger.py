"""STV1 A0--A4: authenticated, frozen RBD1 training-derivative ledgers.

No tensor/model/kernel decoder, feature forward, query reader or fitter lives
here. Vectors remain local to a role and frequency seed. Only scalar derived
quantities are aggregated across scopes.
"""
from common import *
import itertools
import json
import time
import numpy as np
import pandas as pd

TOL=1e-10
RATIO_ZERO=1e-12
MATERIAL_NAMES=['P-NONE','P-ID','P-MARG','R-NONE','R-ID','R-MARG','R-LIN-ID','R-GT-ID','RR','S']
IDENTITY=['role_id','target','group','material','seed','t','kappa']
ERROR_GROUPS={0:'both-correct',1:'LR-only-correct',2:'joint-only-correct',3:'both-wrong'}
SCORE_PREFIXES={'linear_base':'z00','delta_weight':'deltaW','Fourier':'Fourier'}
METRIC_FIELDS=['Fourier_margin','deltaW_margin','deltaBias_margin',
    'symmetric_CE_affine','symmetric_CE_fourier','C_Fourier_margin',
    'B00_ce','B10_ce','B01_ce','B11_ce','B00_brier','B11_brier',
    'B00_fixed_margin','B11_fixed_margin','B00_actual_margin','B11_actual_margin',
    'B00_confidence','B11_confidence']


def _vector(value,size,label):
    a=np.asarray(value,dtype=np.float64)
    require(a.shape==(size,) and np.isfinite(a).all(),'STV1 ledger finite '+label)
    return a


def _frame_vectors(frame,name,size):
    a=np.stack([_vector(v,size,name) for v in frame[name]])
    require(a.shape==(len(frame),size),'STV1 ledger vector stack '+name)
    return a


def spectral_tables(frame,missing):
    """Pure moment/geometry algebra on an already authenticated derivative."""
    required=set(IDENTITY+['class_id','label_id','delta_x','delta_phi',
        'centered_spectral_score_shift','generated_phi_mean','reference_phi_mean',
        'generated_centered_phi_variance','reference_centered_phi_variance',
        'generated_centered_phi_covariance_trace','reference_centered_phi_covariance_trace',
        'centered_phi_covariance_RMSE','delta_x_RMS','delta_phi_RMS',
        'centered_spectral_score_RMS','reference_kind','OOF','true_target_U_used'])
    require(required<=set(frame),'STV1 complete frozen spectral schema')
    require(not frame.OOF.astype(bool).any() and not frame.true_target_U_used.astype(bool).any(),
        'STV1 ledger is training-only, never target-U/query truth')
    require(not frame.duplicated(['role_id','material','seed','class_id']).any(),
        'STV1 unique class spectral ledger identity')
    x=_frame_vectors(frame,'delta_x',167);d=_frame_vectors(frame,'delta_phi',64)
    score=_frame_vectors(frame,'centered_spectral_score_shift',6)
    a=_frame_vectors(frame,'generated_phi_mean',64);b=_frame_vectors(frame,'reference_phi_mean',64)
    va=_frame_vectors(frame,'generated_centered_phi_variance',64)
    vb=_frame_vectors(frame,'reference_centered_phi_variance',64)
    ta=frame.generated_centered_phi_covariance_trace.to_numpy(float)
    tb=frame.reference_centered_phi_covariance_trace.to_numpy(float)
    errors=dict(mean_difference=float(np.abs(d-(a-b)).max()),
        generated_unit_norm_covariance=float(np.abs(ta-(1-(a*a).sum(1))).max()),
        reference_unit_norm_covariance=float(np.abs(tb-(1-(b*b).sum(1))).max()),
        generated_variance_trace=float(np.abs(ta-va.sum(1)).max()),
        reference_variance_trace=float(np.abs(tb-vb.sum(1)).max()),
        delta_phi_RMS=float(np.abs(64*frame.delta_phi_RMS.to_numpy(float)**2-(d*d).sum(1)).max()),
        delta_x_RMS=float(np.abs(167*frame.delta_x_RMS.to_numpy(float)**2-(x*x).sum(1)).max()),
        projected_score_RMS=float(np.abs(6*frame.centered_spectral_score_RMS.to_numpy(float)**2-(score*score).sum(1)).max()),
        projected_score_common_component=float(np.abs(score.mean(1)).max()))
    require(all(v<TOL for v in errors.values()),'STV1 saved moment identities: '+json.dumps(errors))
    require(np.min(ta)>=-TOL and np.min(tb)>=-TOL and np.min(va)>=-TOL and np.min(vb)>=-TOL,
        'STV1 finite nonnegative frozen covariance diagonals')
    identity=frame[IDENTITY+['class_id','label_id','reference_kind','OOF','true_target_U_used']].copy()
    identity['scope']=np.where(frame.class_id.isin(missing),'U','C')
    expected=np.where(frame.class_id.isin(missing),'adapted-source-U-post','real-target-C-post')
    require(np.array_equal(frame.reference_kind.to_numpy(str),expected),'STV1 frozen reference identities')
    location=identity.copy()
    for name in ['delta_x_RMS','delta_phi_RMS','centered_spectral_score_RMS']:
        location[name]=frame[name].to_numpy(float)
    location['finite_RFF_mean_distance_squared']=(d*d).sum(1)
    location['original_J_projected_shift_norm']=np.linalg.norm(score,axis=1)
    location['delta_x']=list(x);location['delta_phi']=list(d)
    location['original_J_projected_shift']=list(score)
    within=identity.copy()
    for name in ['generated_centered_phi_covariance_trace','reference_centered_phi_covariance_trace',
                 'centered_phi_covariance_RMSE']:
        within[name]=frame[name].to_numpy(float)
    within['trace_difference']=ta-tb
    within['variance_diagonal_RMS_difference']=np.sqrt(((va-vb)**2).mean(1))
    within['generated_variance_diagonal']=list(va);within['reference_variance_diagonal']=list(vb)
    centers=[]
    for key,group in frame.groupby(['role_id','material','seed'],sort=True):
        group=group.sort_values('class_id');require(group.class_id.tolist()==list(range(6)),
            'STV1 exactly six class centers per local coordinate')
        g=_frame_vectors(group,'generated_phi_mean',64);r=_frame_vectors(group,'reference_phi_mean',64)
        dx=_frame_vectors(group,'delta_x',167);dp=g-r
        common=group.iloc[0][IDENTITY].to_dict()
        for first,second in itertools.combinations(range(6),2):
            ag=g[first]-g[second];br=r[first]-r[second]
            gd=float(np.linalg.norm(ag));rd=float(np.linalg.norm(br))
            centers.append(dict(common,class_first=first,class_second=second,
                label_first=str(group.iloc[first].label_id),label_second=str(group.iloc[second].label_id),
                generated_phi_center_distance=gd,reference_phi_center_distance=rd,
                distance_difference=gd-rd,
                relative_distance_change=(gd-rd)/rd if rd>RATIO_ZERO else np.nan,
                ratio_status='defined' if rd>RATIO_ZERO else 'NA_reference_distance_at_most_1e-12',
                phi_relative_center_deformation_norm=float(np.linalg.norm(dp[first]-dp[second])),
                x_relative_center_deformation_norm=float(np.linalg.norm(dx[first]-dx[second])),
                absolute_x_class_distance_available=False,
                highlighted_pair=(first,second) in {(1,3),(4,5)},OOF=False,
                interpretation='within-training-content class-center geometry; fixed finite RFF'))
    return location,within,pd.DataFrame(centers),errors


def geometry_tables(summary,columns,eigen):
    """Use saved eigenvalues; never reconstruct missing eigenvectors/Gram."""
    keys=IDENTITY+['cohort','block','centering']
    require(set(keys+['rank','rank_cutoff','participation_rank','trace','columns','rows'])<=set(summary),
        'STV1 complete saved Gram summary')
    require(set(IDENTITY+['cohort','block','column','weighted_mean','weighted_SD'])<=set(columns)
        and set(keys+['index','eigenvalue'])<=set(eigen),'STV1 saved geometry columns/spectra')
    ckeys=IDENTITY+['cohort','block'];cr=[]
    for key,g in columns.groupby(ckeys,sort=True):
        mean=g.weighted_mean.to_numpy(float);sd=g.weighted_SD.to_numpy(float)
        require(np.isfinite(mean).all() and np.isfinite(sd).all() and np.min(sd)>=0,
            'STV1 finite saved column moments')
        cr.append(dict(zip(ckeys,key),weighted_mean_norm=float(np.linalg.norm(mean)),
            column_SD_min=float(sd.min()),column_SD_max=float(sd.max()),
            column_SD_RMS=float(np.sqrt(np.mean(sd*sd))),saved_columns=len(g)))
    spectra=[]
    for key,g in eigen.groupby(keys,sort=True):
        g=g.sort_values('index');v=g.eigenvalue.to_numpy(float)
        require(np.isfinite(v).all() and g['index'].tolist()==list(range(len(v))),
            'STV1 saved Gram eigenvalue indexing')
        trace=float(v.sum());positive=np.maximum(v,0);pt=float(positive.sum());ss=float((v*v).sum())
        spectra.append(dict(zip(keys,key),eigenvalue_count=len(v),replayed_trace=trace,
            replayed_participation_rank=trace*trace/ss if ss>0 else 0.,
            top1_positive_trace_fraction=float(positive[-1]/pt) if pt>0 else np.nan,
            top5_positive_trace_fraction=float(positive[-5:].sum()/pt) if pt>0 else np.nan,
            full_eigenvalues_saved=True,eigenvectors_available=False))
    merged=summary.merge(pd.DataFrame(spectra),on=keys,validate='one_to_one')
    merged=merged.merge(pd.DataFrame(cr),on=ckeys,validate='many_to_one')
    require(len(merged)==len(summary),'STV1 geometry join completeness')
    te=float(np.abs(merged['trace']-merged.replayed_trace).max())
    pe=float(np.abs(merged.participation_rank-merged.replayed_participation_rank).max())
    require(te<=TOL*np.maximum(1.,np.abs(merged['trace'])).max() and pe<TOL,
        'STV1 saved Gram spectral summary replay')
    merged['geometry_dataset']=np.where(merged.cohort.eq('R-reference'),'RR_shared_training_reference',merged.material)
    merged['not_feature_covariance_eigenvectors']=True
    return merged,dict(trace_error=te,participation_rank_error=pe)


def _center(a):return a-a.mean(axis=1,keepdims=True)


def score_tables(raw,metrics,members,endpoint,identity):
    """Aggregate actual saved six-score rows; no model or feature forward."""
    require(raw.row_index.tolist()==list(range(len(raw))) and metrics.row_index.tolist()==raw.row_index.tolist()
        and members.row_index.tolist()==raw.row_index.tolist(),'STV1 exact frozen score/member order')
    require({'class_id','sample_mass','parent_token','content_id','is_U'}<=set(members),
        'STV1 inherited member quality/identity')
    mass=members.sample_mass.to_numpy(float);classes=members.class_id.to_numpy(int)
    require(np.isfinite(mass).all() and np.min(mass)>0 and abs(float(mass.sum())-1)<1e-12,
        'STV1 inherited full-risk normalized mass')
    require(np.array_equal(metrics.is_U.to_numpy(bool),members.is_U.to_numpy(bool)),
        'STV1 score/member scope agreement')
    require(set(metrics.old_error_group.unique())<={0,1,2,3},'STV1 original error groups')
    arrays={name:_center(raw[[prefix+str(j) for j in range(6)]].to_numpy(float))
            for name,prefix in SCORE_PREFIXES.items()}
    require(all(np.isfinite(a).all() for a in arrays.values()),'STV1 finite saved score blocks')
    bias=_vector(endpoint['delta_bias'],6,'saved delta bias');bias=bias-bias.mean()
    const=_vector(endpoint['centered_Fourier_constant'],6,'saved centered Fourier constant')
    records=[];groups=[]
    selected=[('all','all',np.ones(len(raw),bool)),
              ('scope','U',members.is_U.to_numpy(bool)),('scope','C',~members.is_U.to_numpy(bool))]
    selected += [('business',str(y),classes==y) for y in range(6)]
    for scope,value,take in selected:
        if not take.any():continue
        w=mass[take];total=float(w.sum());w=w/total
        basic=dict(identity,partition=scope,partition_value=value,rows=int(take.sum()),
            parent_visits=int(members.loc[take,'parent_token'].nunique()),
            contents=int(members.loc[take,'content_id'].nunique()),original_mass=total,
            OOF=False,model='original_J_only',new_forward=False)
        result=dict(basic,delta_bias_centered=bias.tolist(),fixed_reference_Fourier_constant=const.tolist())
        for name,allvalues in arrays.items():
            a=allvalues[take];mean=w@a;deviation=a-mean;cov=deviation.T@(w[:,None]*deviation)
            result[name+'_mean']=mean.tolist();result[name+'_covariance']=cov.reshape(-1).tolist()
            result[name+'_covariance_trace']=float(np.trace(cov))
            result[name+'_energy']=float(w@np.sum(a*a,axis=1))
            result[name+'_RMS']=float(np.sqrt(result[name+'_energy']/6))
            require(abs(result[name+'_energy']-np.trace(cov)-float(mean@mean))<TOL*max(1.,result[name+'_energy']),
                'STV1 score covariance/mean energy identity')
        result['Fourier_variable_mean_after_reference']= (np.asarray(result['Fourier_mean'])-const).tolist()
        result['delta_weight_bias_cross']=float(2*(np.asarray(result['delta_weight_mean'])@bias))
        result['Fourier_bias_cross']=float(2*(np.asarray(result['Fourier_mean'])@bias))
        result['delta_weight_Fourier_cross']=float(2*np.sum(w[:,None]*arrays['delta_weight'][take]*arrays['Fourier'][take]))
        result['delta_bias_energy']=float(bias@bias)
        for field in METRIC_FIELDS:
            if field in metrics:result[field]=float(w@metrics.loc[take,field].to_numpy(float))
        records.append(result)
        for error,ename in ERROR_GROUPS.items():
            mask=take&metrics.old_error_group.eq(error).to_numpy()
            if not mask.any():continue
            ew=mass[mask];et=float(ew.sum());ew=ew/et
            item=dict(basic,error_group=error,error_group_name=ename,rows=int(mask.sum()),
                parent_visits=int(members.loc[mask,'parent_token'].nunique()),
                contents=int(members.loc[mask,'content_id'].nunique()),
                error_group_original_mass=et,conditional_mass_fraction=et/total)
            item['Fourier_centered_score_mean']=(ew@arrays['Fourier'][mask]).tolist()
            item['Fourier_RMS']=float(np.sqrt(ew@np.sum(arrays['Fourier'][mask]**2,axis=1)/6))
            for field in METRIC_FIELDS:
                if field in metrics:item[field]=float(ew@metrics.loc[mask,field].to_numpy(float))
            groups.append(item)
    return pd.DataFrame(records),pd.DataFrame(groups)


class BoundReader:
    def __init__(self,role,entry):
        self.role=role;self.receipt_path=ROOT/entry['complete']
        require(self.receipt_path.resolve()==(RBD/'diagnostics'/role['id']/'complete.json').resolve(),
            'STV1 ledger exact original training-role root')
        checked(self.receipt_path,entry['complete_sha256'],'STV1 RBD role ledger seal')
        self.receipt=read(self.receipt_path);require(self.receipt.get('passed') and self.receipt['role_id']==role['id'],
            'STV1 accepted role ledger authority')
        self.root=self.receipt_path.parent;self.reads=[]

    def path(self,suffix):
        p=self.root/suffix;key=rel(p)
        require(p.resolve().is_relative_to(self.root.resolve()) and key in self.receipt['files'],
            'STV1 ledger requires direct certified derivative')
        parts=Path(suffix).parts
        top={'class-spectral-shift.parquet','feature-geometry-summary.parquet',
            'feature-geometry-columns.parquet','feature-geometry-eigenvalues.parquet',
            'risk-components.parquet','symmetric-CE-paths.parquet','branch-constants.json'}
        allowed=len(parts)==1 and parts[0] in top
        allowed=allowed or (len(parts)==2 and parts[0]=='members'
            and parts[1] in [m+'.parquet' for m in MATERIAL_NAMES+['R-reference']])
        allowed=allowed or (len(parts)==5 and parts[0]=='rows' and parts[1] in MATERIAL_NAMES
            and parts[2] in ['seed2026102701','seed2026102702','seed2026102703']
            and parts[3] in ['training','R-reference']
            and parts[4] in ['branch-score-rows.parquet','row-metrics.parquet'])
        require(allowed,'STV1 exact training ledger derivative allowlist')
        require('query' not in key.lower() and '/full/' not in key.lower(),
            'STV1 no query/H/full path in training ledger')
        checked(p,self.receipt['files'][key],'STV1 frozen training derivative')
        self.reads.append(dict(path=key,sha256=self.receipt['files'][key],purpose='existing_training_ledger'))
        return p

    def frame(self,suffix):return pd.read_parquet(fs(self.path(suffix)))
    def json(self,suffix):return read(self.path(suffix))


def _numeric_summary(frame,keys,fields):
    fields=[f for f in fields if f in frame]
    data=frame[keys+fields].copy()
    return data.groupby(keys,sort=True,dropna=False)[fields].agg(['mean','min','median','max']).reset_index().pipe(
        lambda d:d.set_axis(['_'.join(str(v) for v in c if v) if isinstance(c,tuple) else c for c in d.columns],axis=1))


def _table(frame,columns=None,max_rows=100):
    columns=[c for c in (columns or list(frame)) if c in frame];x=frame[columns].head(max_rows)
    def fmt(v):
        if isinstance(v,(float,np.floating)):return 'NA' if not np.isfinite(v) else f'{v:.6g}'
        return str(v).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']+
        ['| '+' | '.join(fmt(v) for v in row)+' |' for row in x.itertuples(index=False,name=None)])


def _figures(location,centers,geometry):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    folder=DOC/'figures';fs(folder).mkdir(parents=True,exist_ok=True);files=[]
    materials=MATERIAL_NAMES
    u=location[location.scope.eq('U')]
    fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    for ax,column in zip(axes,['finite_RFF_mean_distance_squared','original_J_projected_shift_norm']):
        agg=u.groupby('material')[column].mean().reindex(materials)
        ax.bar(np.arange(len(agg)),agg);ax.set_xticks(np.arange(len(agg)),agg.index,rotation=60,ha='right')
        ax.set_ylabel(column);ax.grid(axis='y',alpha=.2)
    fig.tight_layout();p=folder/'existing-spectral-shifts.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    picked=['R-NONE','R-ID','R-GT-ID','R-MARG'];fig,axes=plt.subplots(1,4,figsize=(14,3.7))
    limit=float(centers.distance_difference.abs().max());limit=max(limit,1e-12)
    for ax,material in zip(axes,picked):
        values=centers[centers.material.eq(material)].groupby(['class_first','class_second']).distance_difference.mean()
        matrix=np.zeros((6,6))
        for (i,j),v in values.items():matrix[i,j]=matrix[j,i]=v
        im=ax.imshow(matrix,cmap='coolwarm',vmin=-limit,vmax=limit);ax.set_title(material)
        ax.set_xticks(range(6),['Bing','MDN','GitHub','Wiki','YT-S','YT-V'],rotation=60,ha='right')
        ax.set_yticks(range(6),['Bing','MDN','GitHub','Wiki','YT-S','YT-V'])
    fig.colorbar(im,ax=list(axes),shrink=.7,label='Mean within-scope center-distance change')
    fig.subplots_adjust(bottom=.25,right=.87,wspace=.55)
    p=folder/'existing-class-center-geometry.png';fig.savefig(fs(p),dpi=180,bbox_inches='tight');plt.close(fig);files.append(p)
    return files


def run(contract):
    guard();start=time.perf_counter();marker=OUT/'ledger/complete.json'
    if fs(marker).exists():return sealed(marker)
    roles=contract['roles'];require(len(roles)==60 and len(contract['ledger_inputs'])==60,'STV1 all sixty original ledger scopes')
    collections={n:[] for n in ['spectral-location-ledger','spectral-within-class-ledger','class-center-geometry',
        'feature-geometry-summary','frozen-J-projected-shift-ledger','frozen-J-error-group-ledger',
        'frozen-risk-ledger','frozen-CE-path-ledger']}
    errors=[];access=[];scope=[];files=[]
    for index,role in enumerate(roles,1):
        guard();reader=BoundReader(role,contract['ledger_inputs'][role['id']])
        shift=reader.frame('class-spectral-shift.parquet')
        require(len(shift)==180 and set(shift.material)==set(MATERIAL_NAMES)
            and set(shift.role_id)=={role['id']},'STV1 180 class spectral rows per role')
        loc,within,centers,err=spectral_tables(shift,role['missing']);errors.append(dict(role_id=role['id'],**err))
        geom,ge=geometry_tables(reader.frame('feature-geometry-summary.parquet'),
            reader.frame('feature-geometry-columns.parquet'),reader.frame('feature-geometry-eigenvalues.parquet'))
        errors[-1].update(ge)
        collections['spectral-location-ledger'].append(loc);collections['spectral-within-class-ledger'].append(within)
        collections['class-center-geometry'].append(centers);collections['feature-geometry-summary'].append(geom)
        constants=reader.json('branch-constants.json')
        require(constants['passed'] and constants['role_id']==role['id'],'STV1 frozen branch constant source')
        constants={(v['material'],int(v['seed'])):v for v in constants['endpoints']}
        require(len(constants)==30,'STV1 thirty original J endpoints per role')
        reference=reader.frame('members/R-reference.parquet')
        projection_error=0.
        for material in MATERIAL_NAMES:
            guard();member=reader.frame('members/'+material+'.parquet')
            selected=shift[shift.material.eq(material)]
            for seed in sorted(selected.seed.unique()):
                identity=selected[selected.seed.eq(seed)].iloc[0][IDENTITY].to_dict()
                class_score_means={}
                for cohort,members in [('training',member),('R-reference',reference)]:
                    prefix='rows/'+material+'/seed'+str(int(seed))+'/'+cohort+'/'
                    raw=reader.frame(prefix+'branch-score-rows.parquet');metrics=reader.frame(prefix+'row-metrics.parquet')
                    scores,eg=score_tables(raw,metrics,members,constants[(material,int(seed))],dict(identity,cohort=cohort))
                    collections['frozen-J-projected-shift-ledger'].append(scores)
                    collections['frozen-J-error-group-ledger'].append(eg)
                    values=scores[scores.partition.eq('business')].set_index('partition_value').loc[list(map(str,range(6)))]
                    class_score_means[cohort]=np.stack(values.Fourier_mean)
                expected=_frame_vectors(selected[selected.seed.eq(seed)].sort_values('class_id'),
                    'centered_spectral_score_shift',6)
                actual=class_score_means['training']-class_score_means['R-reference']
                projection_error=max(projection_error,float(np.abs(actual-expected).max()))
                require(projection_error<TOL,'STV1 saved row Fourier means reproduce original J projected shift')
        errors[-1]['saved_score_projected_shift_error']=projection_error
        collections['frozen-risk-ledger'].append(reader.frame('risk-components.parquet'))
        collections['frozen-CE-path-ledger'].append(reader.frame('symmetric-CE-paths.parquet'))
        access.extend(reader.reads);scope.append(dict(role_id=role['id'],target=role['target'],group=role['group'],
            class_spectral_rows=180,center_pairs=len(centers),source_complete=rel(reader.receipt_path),
            source_complete_sha256=sha(reader.receipt_path),OOF=False,true_target_U_used=False,
            C_reference='real training target C',U_reference='adapted training source U',
            new_fits=0,new_forward=0,actual_H_reads=0,source_query_reads=0))
        progress('STV1_existing_ledger_role_complete',roles=index,total_roles=60,role_id=role['id'],new_training=0)
    data={name:pd.concat(parts,ignore_index=True) for name,parts in collections.items()}
    require(len(data['spectral-location-ledger'])==10800 and len(data['class-center-geometry'])==27000,
        'STV1 complete original spectral ledger dimensions')
    input_path=OUT/'ledger/ledger-input-authentication.json'
    write(input_path,dict(passed=True,roles=60,reads=access,moment_checks=errors,
        only_opaque_derivative_reads=True,model_tensor_decodes=0,kernel_tensor_decodes=0,
        actual_H_reads=0,source_query_reads=0,target_U_training_numeric_reads=0,new_training=0,new_forward=0))
    files.append(input_path)
    scope_path=OUT/'ledger/ledger-scope-registry.parquet';save(pd.DataFrame(scope),scope_path);files.append(scope_path)
    location=data['spectral-location-ledger'];center=data['class-center-geometry'];geometry=data['feature-geometry-summary']
    summary=_numeric_summary(location,['target','group','material','scope'],
        ['delta_x_RMS','delta_phi_RMS','finite_RFF_mean_distance_squared','original_J_projected_shift_norm'])
    data['spectral-location-summary']=summary
    data['spectral-location-business-summary']=_numeric_summary(location,['target','material','class_id','label_id','scope'],
        ['delta_x_RMS','delta_phi_RMS','finite_RFF_mean_distance_squared','original_J_projected_shift_norm'])
    comparisons=[]
    keys=['role_id','seed','class_id']
    left=location[location.material.eq('R-ID')]
    for other in ['R-NONE','R-GT-ID','R-MARG']:
        right=location[location.material.eq(other)]
        joined=left.merge(right,on=keys,suffixes=('_R_ID','_reference'),validate='one_to_one')
        out=joined[keys].copy();out['reference_material']=other
        for col in ['target','group','scope','label_id']:out[col]=joined[col+'_R_ID']
        for col in ['delta_x_RMS','delta_phi_RMS','finite_RFF_mean_distance_squared','original_J_projected_shift_norm']:
            out[col+'_difference']=joined[col+'_R_ID']-joined[col+'_reference']
        comparisons.append(out)
    data['R-ID-within-scope-contrasts']=pd.concat(comparisons,ignore_index=True)
    for name,frame in data.items():
        p=OUT/'ledger'/(name+'.parquet');save(frame,p);files.append(p)
        # CSV exports avoid duplicating the full vector/covariance arrays.
        scalar=[c for c in frame if not len(frame) or not isinstance(frame[c].iloc[0],(np.ndarray,list,tuple,dict))]
        p=DOC/'tables'/(name+'.csv');textfile(p,frame[scalar].to_csv(index=False));files.append(p)
    figures=_figures(location,center,geometry);files.extend(figures)
    views=location[location.scope.eq('U')].groupby('material')[['delta_x_RMS','delta_phi_RMS',
        'finite_RFF_mean_distance_squared','original_J_projected_shift_norm']].mean().reindex(MATERIAL_NAMES).reset_index()
    top=location[location.scope.eq('U')].groupby(['material','label_id'])[['finite_RFF_mean_distance_squared',
        'original_J_projected_shift_norm']].mean().reset_index()
    lines=['# STV1阶段A：既有谱空间账本','',
        '状态：60角色的冻结训练派生账本已完成；没有新训练、生成或前向，没有读取实际H、query或目标U训练数值。','',
        '## 1. 数据与方法','',
        '来源为RBD1已封存60角色×10材料×三seed×六业务，共10800条谱偏移。'
        '所有向量只在各自role／seed坐标内计算；跨作用域仅汇总标量。'
        'RR的C为真实训练C，U为适配训练源U，全部OOF=False；此处不是生成→独立真实query验证。','',
        '## 2. 五张账本与核验','',
        _table(pd.DataFrame([dict(table=name,rows=len(frame)) for name,frame in data.items()])),'',
        '代数核验包括两均值差、单位范数phi的trace恒等式、RMS和平方范数、保存Gram谱及实际六分数能量。'
        '阈值沿用原1e-10作实现重放，不设新业务放行门。误差完整保存于ledger-input-authentication.json。','',
        '## 3. U业务总体描述','',_table(views),'',
        '上述平均数为各角色／seed／业务局部标量的等权描述；不是把不同Ω下的64维均值向量混合。'
        '原167维业务均值锁定不保证phi均值锁定。有限RFF均值距离不是精确RBF距离或信息量。','',
        '## 4. 业务分项','',_table(top,max_rows=100),'',
        '## 5. 类间几何与类内变化','',
        '保留六业务15对、每role/material/seed完整计算，共27000业务对。'
        '只保存可识别的x相对中心变形，不补造缺失的绝对x中心。phi原完整协方差及特征向量没有保存，'
        '方差对角／trace／协方差差RMSE不能恢复任意VΣVᵀ。','',
        '![局部谱偏移](figures/existing-spectral-shifts.png)','',
        '![类中心距离差](figures/existing-class-center-geometry.png)','',
        '## 6. 模型投影与解释边界','',
        '实际六分数逐行已保存，因而可在原质量上计算原J谱分数空间的完整6×6协方差。'
        '保留全部正确／错误四格与margin、CE路径，不只看LR独对/J独错。'
        '这些投影属于旧J，不能称为LOCK/RF167投影；分支能量或补偿不是因果责任份额。','',
        '## 7. 下一步','',
        '本阶段只解释训练材料／同训练内容RR之间的关系。真正的源内生成训练→内容外真实query用途仍待阶段B；'
        '本账本不按偏移大小删除固定材料，也不决定新读出是否获业务资格。'
        '全部原结果和停止记录保留。完整来源、原质量、逐业务及原分数投影见新ledger目录。','']
    report_path=DOC/'existing-spectral-ledger-report.md';textfile(report_path,'\n'.join(lines));files.append(report_path)
    seal(marker,files,roles=60,class_spectral_rows=10800,class_center_pairs=27000,
        moment_max_errors={key:max(e[key] for e in errors) for key in errors[0] if key!='role_id'},
        report=rel(report_path),report_sha256=sha(report_path),seconds=time.perf_counter()-start,
        new_training=0,new_generation=0,new_forward=0,actual_H_reads=0,source_query_reads=0,
        target_U_training_numeric_reads=0,OOF=False,only_existing_training_derivatives=True)
    return sealed(marker)
