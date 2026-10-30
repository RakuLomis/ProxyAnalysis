"""Original certified NR2 target and solver, bound to CMB1 budget/namespace."""
from common import *
POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_MODULE=None
def _load():
    global _MODULE
    if _MODULE is not None: return _MODULE
    p=old_file(ROOT/'eval/context_conditional_channel/numeric.py','Original NR2')
    tree=ast.parse(p.read_text(encoding='utf-8'))
    tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
    m=types.ModuleType('CMB1_original_numeric'); m.__dict__.update(globals())
    exec(compile(ast.fix_missing_locations(tree),str(p),'exec'),m.__dict__)
    require(m.POLICY==POLICY,'CMB1 unchanged NR2 policy')
    cache={}
    def backend():
        if 'module' not in cache:
            b=old_file(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py','Original local LBFGS step')
            bt=ast.parse(b.read_text(encoding='utf-8'))
            bt.body=[n for n in bt.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
            bm=types.ModuleType('CMB1_local_step'); bm.__dict__.update(m.__dict__)
            exec(compile(ast.fix_missing_locations(bt),str(b),'exec'),bm.__dict__); cache['module']=bm
        return cache['module']
    m.step_backend=backend; _MODULE=m; return m
def audit(theta,x,y,mass,t): return _load().audit(theta,x,y,mass,float(t))
def fit(x,y,mass,t,context):
    require(float(t) in (0.,.25,1.,4.),'Inherited classifier t')
    model,log=_load().fit(x,y,mass,float(t),context)
    log.update(runtime_namespace='CMB1',unchanged_numeric_policy=True)
    return model,log
