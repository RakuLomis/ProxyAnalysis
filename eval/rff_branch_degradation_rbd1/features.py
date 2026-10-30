"""RBD1 replay of the *frozen* PSD1 Fourier map; no fitting capability."""
from common import *
import hashlib

VERSION='PSD1-discriminative-RFF-v1'
NAMESPACE='PSD1-discriminative-RFF'
PAIRS,INPUT_DIMENSIONS,FEATURE_DIMENSIONS=32,167,64


def _input(x):
    require(torch.is_tensor(x) and x.is_cuda and x.dtype==torch.float64 and x.ndim==2
        and x.shape[1]==167 and bool(torch.isfinite(x).all()),'RBD1 finite CUDA64 post167 required')


def verify_basis(basis,role_id=None):
    require(basis.get('version')==VERSION and basis.get('namespace')==NAMESPACE
        and basis.get('pairs')==32 and basis.get('input_dimensions')==167
        and basis.get('Fourier_dimensions')==64 and basis.get('dimensions')==231,
        'RBD1 original PSD1 feature version/dimensions')
    require(role_id is None or basis['scope_id']==role_id,'RBD1 basis role identity')
    h=float(basis['h']);h2=float(basis['h2'])
    require(math.isfinite(h) and h>0 and math.isfinite(h2) and h2>0
        and abs(h*h-h2)<=1e-12*max(1.,h2),'RBD1 original positive frozen bandwidth')
    require(set(basis['seedmaps'])=={str(s) for s in SEEDS},'RBD1 all fixed frequency seeds')
    require(basis.get('input_centering_or_rescaling') is False
        and basis.get('generated_reference_rows')==0 and basis.get('label_dependent') is False,
        'RBD1 frozen original feature policy')
    for seed in SEEDS:
        e=basis['seedmaps'][str(seed)];z=e['Z'];omega=e['omega']
        require(z.shape==omega.shape==(32,167) and z.is_cuda and omega.is_cuda
            and z.dtype==omega.dtype==torch.float64 and bool(torch.isfinite(omega).all()),
            'RBD1 frozen frequency numerical shape')
        require(torch.equal(omega,z/h) and ('Omega' not in e or torch.equal(omega,e['Omega'])),
            'RBD1 frozen Omega=Z/h identity')
        named=hashlib.sha256((NAMESPACE+'|'+str(int(seed))).encode('utf-8')).digest()
        stream_seed=int.from_bytes(named[:16],'little')
        independent=np.random.Generator(np.random.PCG64(stream_seed)).standard_normal((32,167))
        require(int(e['seed'])==seed and int(e['stream_seed'])==stream_seed
            and np.array_equal(z.detach().cpu().numpy(),independent)
            and hashlib.sha256(np.ascontiguousarray(independent).tobytes()).hexdigest()==e['Z_sha256'],
            'RBD1 named PCG64 frozen basis replay')
    return dict(passed=True,role_id=role_id,pairs=32,seeds=list(SEEDS),h=h,h2=h2,
        refitted=False,phase=False,centering=False,column_order='cos32-then-sin32',amplitude='1/sqrt(32)')


def fourier(x,basis,seed):
    _input(x)
    require(basis.get('version')==VERSION and basis.get('pairs')==32
        and basis.get('input_dimensions')==167,'RBD1 frozen feature definition')
    seed=int(seed);require(seed in SEEDS and str(seed) in basis['seedmaps'],'RBD1 registered frequency seed')
    omega=basis['seedmaps'][str(seed)]['omega']
    require(omega.shape==(32,167) and omega.device==x.device and omega.dtype==x.dtype
        and bool(torch.isfinite(omega).all()),'RBD1 original frequency coordinate')
    angle=x@omega.T
    result=torch.cat([angle.cos(),angle.sin()],dim=1)/math.sqrt(32)
    require(result.shape==(len(x),64) and bool(torch.isfinite(result).all()),'RBD1 finite frozen phi')
    return result


def map_features(x,basis,seed):
    return torch.cat([x,fourier(x,basis,seed)],dim=1)


def feature_audit(x,basis,seed):
    value=map_features(x,basis,seed);raw=x.detach().cpu().numpy()
    omega=basis['seedmaps'][str(int(seed))]['omega'].detach().cpu().numpy()
    angle=raw@omega.T
    independent=np.concatenate([raw,np.cos(angle)/math.sqrt(32),np.sin(angle)/math.sqrt(32)],axis=1)
    error=float(np.abs(value.detach().cpu().numpy()-independent).max())
    norm=float((value[:,167:].square().sum(1)-1).abs().max())
    require(error<1e-10 and norm<1e-12 and torch.equal(value[:,:167],x),'RBD1 independent phi/norm/direct-block audit')
    return dict(passed=True,rows=len(x),seed=int(seed),dimensions=231,
        independent_numpy_max_error=error,Fourier_unit_norm_squared_error=norm,direct_post_block_exact=True)
