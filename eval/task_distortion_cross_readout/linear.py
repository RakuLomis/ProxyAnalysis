"""Read-only algorithm adapter: unchanged CC1 NR2 in TD1's runtime namespace."""
from common import *
import ast
import threading
import types

_BACKEND = None
_BACKEND_LOCK = threading.Lock()


def _source_backend():
    global _BACKEND
    if _BACKEND is None:
        with _BACKEND_LOCK:
            if _BACKEND is None:
                path = ROOT/'eval/context_conditional_channel/numeric.py'
                registry = assets()
                relative = path.resolve().relative_to(ROOT).as_posix()
                require(relative in registry, 'TD1 NR2 reference source not registered')
                checked(path, registry[relative], 'TD1-frozen-NR2-reference')
                solver = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
                solverrelative = solver.resolve().relative_to(ROOT).as_posix()
                require(solverrelative in registry, 'TD1 original LBFGS source not registered')
                checked(solver, registry[solverrelative], 'TD1-frozen-LBFGS-reference')
                tree = ast.parse(path.read_text(encoding='utf-8'))
                tree.body = [node for node in tree.body if not (
                    isinstance(node, ast.ImportFrom) and node.module == 'common')]
                namespace = types.ModuleType('TD1_frozen_NR2')
                namespace.__dict__.update(globals())
                exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), namespace.__dict__)
                # Only the reference-source lookup changes.  The original NR2
                # fit, objective, gradient, Hessian, budgets and gates above are
                # left untouched.  Old step_backend expected a CC1-shaped
                # contract; TD1 keeps its references in a sealed asset index.
                local_step = None
                step_lock = threading.Lock()
                def step_backend():
                    nonlocal local_step
                    if local_step is None:
                        with step_lock:
                            if local_step is None:
                                checked(solver, registry[solverrelative], 'TD1-local-LBFGS-reference')
                                step_tree = ast.parse(solver.read_text(encoding='utf-8'))
                                step_tree.body = [node for node in step_tree.body if not (
                                    isinstance(node, ast.ImportFrom) and node.module == 'common')]
                                module = types.ModuleType('TD1_sealed_local_LBFGS')
                                module.__dict__.update(namespace.__dict__)
                                exec(compile(ast.fix_missing_locations(step_tree), str(solver), 'exec'), module.__dict__)
                                local_step = module
                    return local_step
                namespace.step_backend = step_backend
                _BACKEND = namespace
    return _BACKEND


def fit_linear(slot, t, context):
    """Training tensors only; original CE/L2, numerical gates and new TD1 guard."""
    from models import check_slot
    check_slot(slot)
    guard()
    descriptor = dict(context)
    descriptor.setdefault('role_id', descriptor.get('id', 'TD1-linear'))
    descriptor.setdefault('arm', descriptor.get('material', 'LR'))
    model, audit = _source_backend().fit(slot['x'], slot['y'], slot['mass'], float(t), descriptor)
    model.update(mu=slot['mu'].detach().clone(), scale=slot['scale'].detach().clone())
    guard()
    return model, audit


def audit_replay(model, slot, t):
    guard()
    theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
    value, gradient, audit = _source_backend().audit(theta, slot['x'], slot['y'], slot['mass'], float(t))
    require(audit['max_gradient'] <= 1e-5, 'TD1 LR original coordinate acceptance')
    return value, gradient, audit


def predict(model, raw):
    guard()
    require(raw.is_cuda and raw.dtype == torch.float64, 'TD1 LR CUDA64 inference')
    return ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
