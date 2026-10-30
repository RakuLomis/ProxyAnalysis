"""Permission-free synthetic twelve-arm/full-six-class statistic replay."""
from common import *
def run():
    rng=np.random.default_rng(2026102601)
    cube=rng.integers(0,5,(4,3,12,30,6,6),dtype=np.int64)
    mult=np.zeros((19,30),dtype=np.int64)
    for y in range(6):
        chosen=rng.choice(np.arange(5*y,5*y+5),size=(19,5),replace=True)
        for j in range(5):np.add.at(mult,(np.arange(19),chosen[:,j]),1)
    c=tensor(cube);m=tensor(mult);cm=torch.einsum('bc,pgacij->bpgaij',m,c)
    diagonal=torch.diagonal(cm,dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
    f=torch.where(den>0,2*diagonal/den,torch.zeros_like(diagonal))
    got=torch.stack([f[:,:,g].index_select(-1,tensor(v,torch.long)).mean(-1)
                     for g,v in enumerate(MASKS.values())],2).mean((1,2)).cpu().numpy()
    expected=np.zeros((19,12))
    for b in range(19):
        for p in range(4):
            for g,labels in enumerate(MASKS.values()):
                for a in range(12):
                    mat=np.einsum('c,cij->ij',mult[b],cube[p,g,a])
                    expected[b,a]+=sum(2*mat[k,k]/(mat[k].sum()+mat[:,k].sum()) for k in labels)/24.
    error=float(np.max(np.abs(got-expected)));require(error<=1e-10,'PCV twelve-arm CUDA/NumPy full matrix estimand')
    require(len(PRIMARY)==9 and len(ARMS)==12 and len(set(ARMS))==12,'PCV fixed arm and primary counts')
    for a,z in PRIMARY:
        value=got[:,ARMS.index(a)]-got[:,ARMS.index(z)]
        require(np.isfinite(value).all(),'Synthetic primary contrast finite')
    return dict(passed=True,arms=12,primary_family=9,draws=19,seed=20261026,
        maximum_replay_error=error,formal_draws=10000,formal_tail=.05/18,
        H_reads=0,new_training=0,synthetic_only=True)
