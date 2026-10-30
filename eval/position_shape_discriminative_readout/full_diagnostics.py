"""PSD1 exact training-material diagnostics, never target-U/H truth.

The R reference is real target-C plus legally adapted source-U post.  These
are descriptive training distributions, not an OOF target generalization test.
Missing scope-safe absolute positions remain explicitly unavailable.
"""
from common import *
import features

FULL=OUT/'full'
MATERIALS=BASE_MATERIALS+['RR','S']

def _class(x,y,mass,label):
    take=y==label; values=x[take]; weights=mass[take]; weights=weights/weights.sum()
    mean=weights@values; centered=values-mean
    covariance=centered.T@(weights[:,None]*centered)
    return values,weights,mean,covariance

def _cf(values,weights,omega,centered):
    if centered: values=values-weights@values
    angles=values@omega.T
    return torch.cat([weights@angles.cos(),weights@angles.sin()])

def _cf_basis(reference):
    seed=int.from_bytes(hashlib.sha256(b'20261026|CF-output').digest()[:8],'little')
    directions=tensor(np.random.default_rng(seed).standard_normal((8,167)))
    directions=directions/directions.square().sum(1,keepdim=True).sqrt()
    projection=reference@directions.T
    sd=(projection-projection.mean(0)).square().mean(0).sqrt()
    scale=torch.where(sd<=1e-12,torch.ones_like(sd),sd)
    return (directions[:,None,:]*tensor([.25,1.,4.])[None,:,None]/scale[:,None,None]).reshape(24,167)

def role(r):
    root=FULL/'diagnostics'/r['id'];marker=root/'complete.json'
    if marker.exists():
        m=sealed(marker);require(m['role_id']==r['id'] and m['materials']==10,'PSD1 cached material diagnosis');return m
    guard(); directory=OUT/'materials'/r['id']; certified=sealed(directory/'complete.json')
    require(certified['materials']==10,'PSD1 ten exact material inputs')
    data={name:artifact(directory/(name+'.pt')) for name in MATERIALS}
    basis=artifact(directory/'basis.pt');rr=data['RR'];take_c=~torch.isin(rr['y'],tensor(r['missing'],torch.long))
    omega=_cf_basis(rr['x'][take_c]);classes={}
    for name,d in data.items():
        require(d['x'].shape[1]==167 and abs(float(d['mass'].sum())-1)<1e-12,'PSD1 diagnostic original coordinates')
        classes[name]={y:_class(d['x'],d['y'],d['mass'],y) for y in range(6)}
    shape=[];matrix=[];cf_pairs=[]
    for name in MATERIALS:
        guard()
        for y in range(6):
            x,w,mean,cov=classes[name][y];rx,rw,rm,rcov=classes['RR'][y]
            fullcf=_cf(x,w,omega,False);rcf=_cf(rx,rw,omega,False)
            centcf=_cf(x,w,omega,True);rcentcf=_cf(rx,rw,omega,True)
            delta=mean-rm
            shape.append(dict(role_id=r['id'],target=r['target'],group=r['group'],material=name,class_id=y,
                label_id=LABELS[y],is_U=y in r['missing'],rows=len(x),reference_rows=len(rx),
                reference_kind='adapted-real-source-U-post' if y in r['missing'] else 'real-target-C-post',
                mean_RMSE=float(delta.square().mean().sqrt()),covariance_trace=float(cov.trace()),
                reference_covariance_trace=float(rcov.trace()),covariance_RMSE=float((cov-rcov).square().mean().sqrt()),
                full_CF_RMSE=float((fullcf-rcf).square().sum().div(24).sqrt()),
                centered_CF_RMSE=float((centcf-rcentcf).square().sum().div(24).sqrt()),
                CF_frequency_pairs=24,coordinate='actual-final-training-post-standardized',
                target_U_truth_used=False,OOF=False))
        for seed in SEEDS:
            generated={};reference={};generated_c={};reference_c={}
            for y in range(6):
                x,w,m,_=classes[name][y];rx,rw,rm,_=classes['RR'][y]
                generated[y]=w@features.fourier(x,basis,seed)
                reference[y]=rw@features.fourier(rx,basis,seed)
                generated_c[y]=w@features.fourier(x-m,basis,seed)
                reference_c[y]=rw@features.fourier(rx-rm,basis,seed)
            for y in range(6):
                own=float((generated[y]-reference[y]).square().sum())
                other=min(float((generated[y]-reference[z]).square().sum()) for z in range(6) if z!=y)
                for z in range(6):
                    matrix.append(dict(role_id=r['id'],target=r['target'],group=r['group'],material=name,seed=seed,
                        generated_class=y,reference_class=z,same_class=y==z,
                        MMD_Phi_squared=float((generated[y]-reference[z]).square().sum()),
                        centered_MMD_Phi_squared=float((generated_c[y]-reference_c[z]).square().sum()),
                        nearest_other_squared=other,own_squared=own,other_minus_own=other-own,
                        reference_kind='adapted-real-source-U-post' if z in r['missing'] else 'real-target-C-post',
                        finite_kernel=True,Gaussian_MMD_exact=False,OOF=False,target_U_truth_used=False))
    shape_path=root/'shape.parquet';matrix_path=root/'class-distances.parquet'
    save(pd.DataFrame(shape),shape_path);save(pd.DataFrame(matrix),matrix_path)
    description=root/'scope.json';write(description,dict(passed=True,role_id=r['id'],materials=MATERIALS,
        data_kind='actual-final-training-materials-versus-legal-R-reference',OOF=False,
        target_U_training_numeric_reads=0,H_reads=0,CF_pairs=24,RFF_pairs=32,seeds=list(SEEDS),
        strict_PP_RP_OOF_absolute_status='NA_no_scope_position_asset',new_generation=0,
        warning='R means partly match by construction; U reference is source post, not true target-U post.'))
    seal(marker,[shape_path,matrix_path,description],role_id=r['id'],materials=10,shape_rows=60,distance_rows=1080,
         H_reads=0,target_U_training_numeric_reads=0,new_generation=0)
    return read(marker)

def seal_all():
    marker=FULL/'diagnostics-complete.json'
    if marker.exists():return sealed(marker)
    import full_contract
    files=[]
    for r in full_contract.contract()['roles']:
        path=FULL/'diagnostics'/r['id']/'complete.json';m=sealed(path)
        require(m['materials']==10 and m['shape_rows']==60 and m['distance_rows']==1080,'PSD1 complete training diagnosis')
        files.append(path)
    for name in ['scope-position-availability.json','scope-position-availability.parquet','scope-position-summary.json']:
        path=OUT/'manifests'/name
        if path.exists():files.append(path)
    seal(marker,files,roles=60,shape_rows=3600,distance_rows=64800,OOF_position_scopes=480,
        OOF_absolute_PP_RP_available=False,H_reads=0,target_U_training_numeric_reads=0,new_generation=0)
    return read(marker)
