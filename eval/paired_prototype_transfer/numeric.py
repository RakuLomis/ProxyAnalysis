"""Certified extraction of the unchanged CC1 dimension-generic NR2 LR.

No historical runtime is imported or mutated.  Both source files are checked
against the PTP1 frozen contract before executing their pure numerical code.
Only the runtime binding and provenance label belong to the new namespace.
"""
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
        certified_old(path, 'PTP1-frozen-CC1-original-LR-objective')
        tree = ast.parse(path.read_text(encoding='utf-8'))
        tree.body = [node for node in tree.body
                     if not (isinstance(node, ast.ImportFrom) and node.module == 'common')]
        module = types.ModuleType('PTP1_certified_CC1_numeric')
        module.__dict__.update(globals())
        exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), module.__dict__)
        require(module.POLICY == POLICY, 'PTP1 unchanged NR2 policy mismatch')
        backend_cache = {}

        def step_backend():
            if 'module' not in backend_cache:
                with _LOCK:
                    if 'module' not in backend_cache:
                        backend = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
                        certified_old(backend, 'PTP1-frozen-original-gradient-LBFGS-step')
                        bt = ast.parse(backend.read_text(encoding='utf-8'))
                        bt.body = [node for node in bt.body
                                   if not (isinstance(node, ast.ImportFrom)
                                           and node.module == 'common')]
                        bm = types.ModuleType('PTP1_certified_local_LBFGS_step')
                        bm.__dict__.update(module.__dict__)
                        exec(compile(ast.fix_missing_locations(bt), str(backend), 'exec'),
                             bm.__dict__)
                        backend_cache['module'] = bm
            return backend_cache['module']

        module.step_backend = step_backend
        _MODULE = module
        return module


def audit(theta, x, y, mass, t):
    return _load().audit(theta, x, y, mass, t)


def fit(x, y, mass, t, context):
    """Use weighted CE + .0005(1+t)||W||²; no bias penalty or whitening."""
    require(float(t) in (0., .25, 1., 4.), 'PTP1 unregistered inherited LR regularization')
    module = _load()
    model, log = module.fit(x, y, mass, float(t), context)
    log.update(runtime_namespace='PTP1', objective_source='CC1-certified-unchanged',
               numeric_source='eval/context_conditional_channel/numeric.py',
               local_step_source='eval/role_asymmetric_transfer_v1/solver_v4.py')
    return model, log
