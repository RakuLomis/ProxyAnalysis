"""MGD1 binding of the certified, unchanged original NR2 LR problem."""
from common import *
import ast
import types

POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
            newton_max_updates=32,original_gradient_max=1e-5,
            objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_MODULE=None
_LOAD_LOCK=threading.RLock()

def _load():
    global _MODULE
    if _MODULE is not None: return _MODULE
    with _LOAD_LOCK:
        p=old_file(ROOT/'eval/context_conditional_channel/numeric.py','certified unchanged NR2 target')
        tree=ast.parse(p.read_text(encoding='utf-8'))
        tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
        module=types.ModuleType('MGD1_certified_numeric'); module.__dict__.update(globals())
        exec(compile(ast.fix_missing_locations(tree),str(p),'exec'),module.__dict__)
        require(module.POLICY==POLICY,'Unchanged NR2 policy')
        cache={}
        def step_backend():
            if 'module' not in cache:
                b=old_file(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py','certified local LBFGS step')
                bt=ast.parse(b.read_text(encoding='utf-8'))
                bt.body=[n for n in bt.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
                bm=types.ModuleType('MGD1_certified_step'); bm.__dict__.update(module.__dict__)
                exec(compile(ast.fix_missing_locations(bt),str(b),'exec'),bm.__dict__); cache['module']=bm
            return cache['module']
        module.step_backend=step_backend; _MODULE=module
        return module

def audit(theta,x,y,mass,t): return _load().audit(theta,x,y,mass,float(t))
def fit(x,y,mass,t,context):
    require(float(t) in (0.,.25,1.,4.),'Inherited LR regularization')
    model,log=_load().fit(x,y,mass,float(t),context)
    log.update(runtime_namespace='MGD1',objective_source='certified-original-CC1',unchanged_numeric_policy=True)
    return model,log
