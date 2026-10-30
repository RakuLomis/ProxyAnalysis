"""Certified unchanged CC1 dimension-generic NR2 target for GBD1 FULL-LR."""
from common import *
import ast
import threading
import types


POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10,
              gradient_replay_tolerance=1e-10)
_MODULE = None
_LOCK = threading.RLock()


def _load():
    global _MODULE
    if _MODULE is not None:
        return _MODULE
    with _LOCK:
        if _MODULE is not None:
            return _MODULE
        path = ROOT/'eval/context_conditional_channel/numeric.py'
        old_file(path, 'GBD1-certified-unchanged-CC1-LR-objective')
        tree = ast.parse(path.read_text(encoding='utf-8'))
        tree.body = [node for node in tree.body if not (
            isinstance(node, ast.ImportFrom) and node.module == 'common')]
        module = types.ModuleType('GBD1_certified_CC1_numeric')
        module.__dict__.update(globals())
        exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), module.__dict__)
        require(module.POLICY == POLICY, 'GBD1 unchanged NR2 policy mismatch')
        backend_cache = {}

        def step_backend():
            if 'module' not in backend_cache:
                with _LOCK:
                    if 'module' not in backend_cache:
                        backend = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
                        old_file(backend, 'GBD1-certified-LBFGS-local-step')
                        bt = ast.parse(backend.read_text(encoding='utf-8'))
                        bt.body = [node for node in bt.body if not (
                            isinstance(node, ast.ImportFrom) and node.module == 'common')]
                        bm = types.ModuleType('GBD1_certified_local_LBFGS_step')
                        bm.__dict__.update(module.__dict__)
                        exec(compile(ast.fix_missing_locations(bt), str(backend), 'exec'), bm.__dict__)
                        backend_cache['module'] = bm
            return backend_cache['module']

        module.step_backend = step_backend
        _MODULE = module
        return module


def audit(theta, x, y, mass, t):
    return _load().audit(theta, x, y, mass, float(t))


def fit(x, y, mass, t, context):
    require(float(t) in (0., .25, 1., 4.), 'GBD1 inherited LR regularization t')
    model, log = _load().fit(x, y, mass, float(t), context)
    log.update(runtime_namespace='GBD1', objective_source='CC1-certified-unchanged',
               numeric_source='eval/context_conditional_channel/numeric.py',
               local_step_source='eval/role_asymmetric_transfer_v1/solver_v4.py')
    return model, log
