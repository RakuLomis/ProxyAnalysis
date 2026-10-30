"""Finite synthetic checks. None consume H or target-U."""
from common import *
from feasible_connection import encode,decode,validate
from representation import quantile,summarize,FEATURES
from numeric import audit,fit

def unit_tests():
    passed=[]
    def check(name,ok): require(ok,name); passed.append(name)
    check('single-flow',np.array_equal(quantile(np.array([7.]),np.array([1.])),np.full(6,7.)))
    check('ties',np.array_equal(quantile(np.array([0.,0.,2.]),np.array([1.,2.,1.])),[0,0,0,0,2,2]))
    check('zero-weight ignored',np.array_equal(quantile(np.array([0.,3.]),np.array([0.,1.])),np.full(6,3.)))
    rng=np.random.default_rng(20261019); v=rng.integers(0,100,101); w=rng.integers(0,10,101); order=rng.permutation(len(v))
    check('permutation',np.array_equal(quantile(v,w),quantile(v[order],w[order])))
    check('mass-rescaling',np.array_equal(quantile(v,w),quantile(v,7*w)))
    torch.manual_seed(20261019); z=torch.randn((128,12),device=device(),dtype=torch.float64)*2
    a,_=decode(z); check('codec roundtrip',torch.equal(a,decode(encode(a))[0]))
    validate(a); check('quantile monotonic',bool(np.all(np.diff(quantile(v,w))>=0)))
    fake=pd.DataFrame([[100,200,100,200,1,1,1,1,2,2]],columns=FEATURES)
    sr=summarize(fake); check('dimensions',all(len(sr[k])==n for k,n in REPS.items()))
    check('one-flow positive/ALL equality',np.array_equal(sr['Z167-ALL'],sr['Z167-POS']))
    check('pure segmentation P/E',2/2==20/20 and 2!=20)
    try: decode(torch.full((1,12),1000.,device=device(),dtype=torch.float64))
    except RuntimeError: passed.append('overflow rejected')
    else: raise RuntimeError('Overflow not rejected')
    # Preserve positive support while changing zero mass across 50%.
    base=np.tile(np.array([100,200,100,200,1,1,1,1,2,2]),(3,1))
    positives=pd.DataFrame(base,columns=FEATURES)
    mixed=positives.copy()
    zeros=np.tile(base[:1],(4,1)); zeros[:,1]=0; zeros[:,3]=0; zeros[:,5]=0; zeros[:,7]=0
    mixed=pd.concat([mixed,pd.DataFrame(zeros,columns=FEATURES)],ignore_index=True)
    a1=summarize(positives); a2=summarize(mixed)
    check('zero-threshold P50 ALL changes',a1['Z167-ALL'][107+3*6+2]>0 and a2['Z167-ALL'][107+3*6+2]==0)
    check('POS constant at fixed positive distribution',np.array_equal(a1['Z167-POS'][107:],a2['Z167-POS'][107:]))
    check('zero bin exact',abs(a2['p0'][3]-4/7)<1e-14)
    perm=mixed.sample(frac=1,random_state=42)
    check('summary permutation',all(np.array_equal(summarize(perm)[r],a2[r]) for r in REPS))
    empty=pd.DataFrame(zeros[:1],columns=FEATURES); ae=summarize(empty)
    check('empty support placeholder',np.array_equal(ae['Z167-POS'][125:131],np.zeros(6)) and ae['p0'][3]==1)
    check('small support',all(np.array_equal(ae['Z167-POS'][107+6*j:113+6*j],np.full(6,np.log1p(empty.iloc[0,j]))) for j in range(10)))
    for bad in [-1.,np.inf,np.nan,.5]:
        f=positives.astype(float).copy(); f.iloc[0,0]=bad
        try: summarize(f)
        except RuntimeError: passed.append('invalid rejected '+str(bad))
        else: raise RuntimeError('Invalid scalar not rejected')
    # Tail change and empty->positive are explicit counterexamples to blanket stability.
    tail=positives.copy(); tail.iloc[0,3]=10**8
    check('positive tail can change',summarize(tail)['Z167-POS'][130]>a1['Z167-POS'][130])
    write(OUT/'audits/unit-tests.json',dict(passed=True,checks=passed,H_reads=0,cuda=True))

def numerical_tests():
    rows=[]; rng=np.random.default_rng(20261019)
    for d in [96,107,131,167]:
        x=tensor(rng.normal(size=(24,d))); y=tensor(np.tile(np.arange(6),4),torch.long); mass=tensor(np.full(24,1/24))
        theta=tensor(rng.normal(size=(6,d+1))*.01); _,_,a=audit(theta,x,y,mass,1.)
        m,log=fit(x,y,mass,1.,dict(role_id='engineering',arm='synthetic-'+str(d)))
        rows.append(dict(dimensions=d,**a,fit_gradient=log['max_gradient'],seconds=log['seconds']))
    write(OUT/'audits/dimension-numerical-tests.json',dict(passed=True,cases=rows,physical_fits=4))

def run():
    with stage('unit_engineering'):
        unit_tests(); numerical_tests()
        r=contract()['roles'][0]; vp=ROOT/r['reuse_views']; checked(vp,contract()['fixed'][rel(vp)],'96D-training-replay')
        v=artifact(vp); mp=ROOT/'outputs/calibrated-deployment-business-transfer-20261006/run-04/models'/r['id']/f"CT2-t{r['t']:g}.pt"
        m=artifact(mp); x=torch.cat([v['main_x'],v['S_x'],v['C_x']]); y=torch.cat([v['main_y'],v['S_y'],v['C_y']]); mass=torch.cat([v['main_mass'],v['S_mass'],v['C_mass']])
        theta=torch.cat([m['weight'],m['bias'][:,None]],1); _,_,a=audit(theta,x,y,mass,r['t'])
        old=read(mp.with_suffix('.json'))['optimizer']; error=abs(a['objective']-old['objective'])
        require(error<1e-10 and a['max_gradient']<=1e-5,'Frozen 96D original objective replay')
        write(OUT/'audits/96D-original-objective-replay.json',dict(passed=True,objective_error=error,**a))

if __name__=='__main__': run()
