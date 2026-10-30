"""Registered synthetic and allowed-training-only engineering audits."""
from common import *
import unittest
from unittest.mock import patch
from capabilities import authorize,worker_capability
from gpu_representation import replay
from feasible_connection import encode,decode
from learning import baseline
from numeric import audit

def run():
    with stage('unit_engineering'):
        import tests_learning
        result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(tests_learning))
        require(result.wasSuccessful(),'Synthetic learning tests failed')
        from tests_kernel import run as kernel_tests
        kernel=kernel_tests()
        z=torch.zeros((64*41,12),device=device(),dtype=torch.float64)
        gen=torch.Generator(device=device()).manual_seed(SEED)
        z+=torch.randn(z.shape,device=device(),dtype=torch.float64,generator=gen)*3
        a,_=decode(z);gpu=replay(a.reshape(64,41,12))
        # Native zero-direction examples and fixed boundaries enter the same CPU/GPU replay.
        r=contract()['roles'][0];denied=[]
        probes=[lambda:authorize(r,'H-post','query'),lambda:authorize(r,'H-label','score'),
                lambda:authorize(r,'source-query-pre','source-generation-query'),
                lambda:worker_capability('G',r,'C-paired','paired'),
                lambda:worker_capability('G',r,'H-post','query')]
        for fn in probes:
            try:fn()
            except RuntimeError as exc:denied.append(str(exc))
            else:raise RuntimeError('Permission sentinel unexpectedly allowed')
        require(len(denied)==5,'Capability sentinel count')
        with worker('G'),patch('common.read',return_value={'kind':'P','sha256':'synthetic'}):
            try:artifact(OUT/'synthetic-forbidden-P.pt')
            except RuntimeError as exc:denied.append(str(exc))
            else:raise RuntimeError('G artifact capability unexpectedly allowed P residual')
        require(len(denied)==6,'Package and residual capability sentinels')
        write(OUT/'audits/unit-engineering.json',dict(passed=True,learning_tests=result.testsRun,kernel=kernel,GPU_aggregation=gpu,denied=denied,actual_H_reads=0,actual_U_reads=0))

def baseline_replay(r):
    """Old S on the same authorized training materials, never H predictions."""
    b=baseline(r);p=PQ2/'models/outer'/r['id']/'Z167-POS-S.pt'
    checked(p,contract()['fixed'][rel(p)],'frozen-S-training-only-replay');m=artifact(p)
    mu=float((m['mu']-b['mu']).abs().max());sd=float((m['scale']-b['scale']).abs().max())
    require(mu<=1e-14 and sd<=1e-14,'Frozen S standardization replay')
    theta=torch.cat([m['weight'],m['bias'][:,None]],1)
    from learning import role_t
    _,g,log=audit(theta,b['x'],b['y'],b['mass'],role_t(r))
    require(float(g.abs().max())<=1e-5,'Frozen S original train objective no longer accepted')
    # Also exercise GPU aggregation on native *source-pre* connection sets only.
    q=package(r,'source-pre-flow','source-flow');examples=[]
    for _,v in list(q.groupby('visit_token',sort=True))[:3]:examples.append(replay(tensor(v[ATOMIC])[None]))
    out=dict(passed=True,role_id=r['id'],mu_error=mu,scale_error=sd,optimizer=log,GPU_native_replay=examples)
    write(OUT/'audits/baseline-replay'/r['id']/'S.json',out);return out
