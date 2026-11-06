"""MFP1 fixed-design, original-coordinate block-L2 softmax NR2.

This module has no data readers or historical controller imports.  The local
LBFGS AST adaptations reproduce the accepted pure numerical definitions from
role_asymmetric_transfer_v1/solver_v4.py (see PROVENANCE).  Installed Torch and
its global optimizer class are never patched.  Every fit owns its optimizer,
callbacks, CUDA stream work, and original-coordinate acceptance checks.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import inspect
import math
from pathlib import Path
import textwrap
import threading
import time
import types

import torch
import torch.nn.functional as F
import torch.optim.lbfgs as installed

VERSION = 'MFP1-local-block-original-coordinate-NR2-v1'
POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)
SETTINGS = dict(lr=1., max_iter=4000, max_eval=20000, history_size=100,
                tolerance_grad=1e-9, tolerance_change=1e-12,
                line_search_fn='strong_wolfe')
LAMBDA_X = .0025
PROVENANCE = dict(
    adaptation='copied pure local LBFGS AST adaptation; no runtime legacy imports',
    source='eval/role_asymmetric_transfer_v1/solver_v4.py',
    source_sha256='6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a',
    functions=['_line_function', 'install_local_step'])
_FROZEN = None
_FREEZE_LOCK = threading.RLock()


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 convex head: ' + message)


def numeric_source_metadata():
    step = textwrap.dedent(inspect.getsource(inspect.unwrap(torch.optim.LBFGS.step)))
    line = textwrap.dedent(inspect.getsource(installed._strong_wolfe))
    return dict(version=VERSION, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                installed_step_sha256=hashlib.sha256(step.encode()).hexdigest(),
                installed_line_search_sha256=hashlib.sha256(line.encode()).hexdigest(),
                torch_version=str(torch.__version__), adaptation_provenance=dict(PROVENANCE),
                old_controller_imported=False, global_optimizer_patched=False)


def configure(expected_source_sha256, expected_installed_step_sha256=None):
    """Accept only a caller's already-frozen source identity, never self-approve."""
    global _FROZEN
    require(isinstance(expected_source_sha256, str) and len(expected_source_sha256) == 64,
            'explicit frozen module SHA256 required')
    observed = numeric_source_metadata()
    require(observed['source_sha256'] == expected_source_sha256,
            'new numerical module differs from caller frozen source')
    if expected_installed_step_sha256 is not None:
        require(observed['installed_step_sha256'] == expected_installed_step_sha256,
                'installed Torch step differs from frozen reference')
    with _FREEZE_LOCK:
        require(_FROZEN is None or _FROZEN == observed, 'immutable numerical source authority')
        _FROZEN = observed
    return dict(passed=True, **observed, policy=dict(POLICY))


def _authority(synthetic):
    if synthetic:
        return dict(synthetic=True, **numeric_source_metadata())
    require(_FROZEN is not None, 'configure certified numerical source before production fit')
    observed = numeric_source_metadata()
    require(observed == _FROZEN, 'numerical source changed after freeze')
    return dict(_FROZEN)


def _inputs(x, y, mass, features, eta, *, synthetic=False):
    require(all(torch.is_tensor(v) for v in (x, y, mass, features)), 'tensor coordinates required')
    require(x.ndim == features.ndim == 2 and x.shape[1] == 167 and
            features.shape[0] == len(x) and 0 <= features.shape[1] <= 36 and len(x) > 0,
            'x167 and at most36 fixed local features')
    require(x.dtype == mass.dtype == features.dtype == torch.float64 and y.dtype == torch.long
            and x.device == y.device == mass.device == features.device,
            'same-device float64 design/mass and long labels')
    require(synthetic or x.is_cuda, 'production has no CPU fitting fallback')
    require(y.shape == mass.shape == (len(x),) and bool(torch.isfinite(x).all()) and
            bool(torch.isfinite(features).all()) and bool(torch.isfinite(mass).all()) and
            bool((mass > 0).all()) and bool(((y >= 0) & (y < 6)).all()),
            'finite six-class training arrays and positive mass')
    require(abs(float(mass.sum()) - 1.) < 1e-12 and
            float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) < 1e-12,
            'mass sums1 and each class one sixth; no extra divisor')
    require(math.isfinite(float(eta)) and float(eta) > 0, 'positive original local-block L2')
    require(not any(v.requires_grad for v in (x, mass, features)),
            'fixed numerical design and mass, no trainable gate or input')
    return torch.cat([x, features], 1), float(eta)


def _state(state, x, features):
    require(isinstance(state, dict) and {'weight', 'bias'} <= set(state), 'weight/bias state')
    w, b = state['weight'], state['bias']
    v = state.get('local_weight')
    if v is None:
        v = x.new_zeros((6, features.shape[1]))
    require(w.shape == (6, 167) and v.shape == (6, features.shape[1]) and b.shape == (6,),
            'original W/V/b parameter shapes')
    require(all(t.device == x.device and t.dtype == x.dtype and bool(torch.isfinite(t).all())
                for t in (w, v, b)), 'finite same-device original parameters')
    return torch.cat([w, v, b[:, None]], 1)


def _unpack(theta):
    return dict(weight=theta[:, :167].detach(), local_weight=theta[:, 167:-1].detach(),
                bias=theta[:, -1].detach())


def predict(state, x, features):
    require(x.ndim == features.ndim == 2 and len(x) == len(features), 'prediction design rows')
    theta = _state(state, x, features)
    return x @ theta[:, :167].T + features @ theta[:, 167:-1].T + theta[:, -1]


def _analytic(theta, full, y, mass, eta):
    d = full.shape[1]
    z = full @ theta[:, :d].T + theta[:, d]
    ce = (mass * (z.logsumexp(1) - z.gather(1, y[:, None]).squeeze(1))).sum()
    lx = LAMBDA_X * theta[:, :167].square().sum()
    lv = eta * theta[:, 167:d].square().sum()
    error = (z.softmax(1) - F.one_hot(y, 6).to(full.dtype)) * mass[:, None]
    lam = full.new_full((d,), LAMBDA_X)
    lam[167:] = eta
    gradient = torch.cat([error.T @ full + 2 * lam[None, :] * theta[:, :d],
                          error.sum(0)[:, None]], 1)
    return ce + lx + lv, gradient, ce, lx, lv


def audit_details(state, x, y, mass, features, eta, *, synthetic=False):
    """Independent CE/L2 replay in full six-row W/V/b original coordinates."""
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    theta = _state(state, x, features)
    value, gradient, ce, lx, lv = _analytic(theta, full, y, mass, eta)
    with torch.enable_grad():
        w = state['weight'].detach().clone().requires_grad_()
        v = theta[:, 167:-1].detach().clone().requires_grad_()
        b = state['bias'].detach().clone().requires_grad_()
        alternate = (mass * F.cross_entropy(x @ w.T + features @ v.T + b,
                                            y, reduction='none')).sum()
        alternate = alternate + LAMBDA_X * w.square().sum() + eta * v.square().sum()
        gw, gv, gb = torch.autograd.grad(alternate, (w, v, b))
        independent = torch.cat([gw, gv, gb[:, None]], 1)
    oe = abs(float(value) - float(alternate.detach()))
    ge = float((gradient - independent).abs().max())
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(gradient).all()) and
            oe < POLICY['objective_replay_tolerance'] and
            ge < POLICY['gradient_replay_tolerance'], 'independent original-coordinate replay')
    return value.detach(), gradient.detach(), dict(
        objective=float(value), data_CE=float(ce), linear_L2=float(lx), local_L2=float(lv),
        regularization=float(lx+lv), max_gradient=float(gradient.abs().max()),
        objective_replay_error=oe, gradient_replay_error=ge, lambda_x=LAMBDA_X,
        lambda_local=eta, bias_regularized=False, row_count=len(x), dimensions=full.shape[1],
        local_dimensions=features.shape[1], original_gradient_shape=list(gradient.shape))


def audit(state, x, y, mass, features, eta, *, synthetic=False):
    _, _, info = audit_details(state, x, y, mass, features, eta, synthetic=synthetic)
    require(info['max_gradient'] <= POLICY['original_gradient_max'],
            'original-coordinate stationarity qualification')
    return dict(info, accepted=True, policy=dict(POLICY))


def contrast_basis(like):
    q = like.new_zeros((6, 5))
    for j in range(5):
        den = math.sqrt((j+1)*(j+2))
        q[:j+1, j] = 1/den
        q[j+1, j] = -(j+1)/den
    return q


def reduced_hessian(state, x, y, mass, features, eta, *, synthetic=False):
    """Full penalized W/V rows and five bias contrasts; no bias ridge."""
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    theta = _state(state, x, features)
    d, q = full.shape[1], contrast_basis(x)
    p = (full @ theta[:, :d].T + theta[:, d]).softmax(1)
    cov = torch.diag_embed(p) - p[:, :, None] * p[:, None, :]
    size = 6*d
    ww = torch.einsum('nij,na,nb,n->iajb', cov, full, full, mass).reshape(size, size)
    lam = full.new_full((d,), LAMBDA_X)
    lam[167:] = eta
    ww.diagonal().add_((2*lam).repeat(6))
    wb = torch.einsum('nij,jk,na,n->iak', cov, q, full, mass).reshape(size, 5)
    bb = torch.einsum('ij,njk,kl,n->il', q.T, cov, q, mass)
    h = torch.cat([torch.cat([ww, wb], 1), torch.cat([wb.T, bb], 1)], 0)
    require(bool(torch.isfinite(h).all()) and float((h-h.T).abs().max()) < 1e-10,
            'finite symmetric original reduced Hessian')
    return (h+h.T)/2


def _line_function(record):
    """Unchanged historical observation of installed strong-Wolfe returns."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(installed._strong_wolfe)))
    class Observe(ast.NodeTransformer):
        def visit_Return(self, node):
            return [ast.Expr(ast.Call(ast.Name('_ct_line_record', ast.Load()),
                    [ast.Call(ast.Name('locals', ast.Load()), [], [])], [])), node]
    tree = Observe().visit(tree)
    ast.fix_missing_locations(tree)
    namespace = dict(installed._strong_wolfe.__globals__)
    def hook(local):
        step, loss, g, gtd = local['t'], local['f_new'], local['g_new'], local['gtd']
        armijo = bool(loss <= local['f'] + local['c1']*step*gtd)
        curvature = bool(abs(float(g.dot(local['d']))) <= -local['c2']*float(gtd))
        bracket = local.get('bracket', [])
        width = float(abs(bracket[1]-bracket[0])*local['d_norm']) if len(bracket) == 2 else None
        reason = 'wolfe_satisfied' if local['done'] else (
            'max_ls' if local['ls_iter'] >= local['max_ls'] else 'bracket_tolerance')
        record['line_searches'].append(dict(reason=reason, armijo=armijo, curvature=curvature,
            iterations=int(local['ls_iter']), evaluations=int(local['ls_func_evals']),
            step=float(step), bracket_width_times_direction=width))
    namespace['_ct_line_record'] = hook
    exec(compile(tree, '<MFP1-local-observed-strong-wolfe>', 'exec'), namespace)
    return namespace['_strong_wolfe']


def _install_local_step(opt, record, converge):
    """Same original-gradient and finite-budget stop semantics as accepted NR2."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(inspect.unwrap(torch.optim.LBFGS.step))))
    tree.body[0].decorator_list = []
    replaced = Counter()
    class Rewrite(ast.NodeTransformer):
        def visit_If(self, node):
            self.generic_visit(node)
            test = ast.unparse(node.test)
            if test == 'opt_cond':
                node.test = ast.parse('_ct_converged(flat_grad)', mode='eval').body
                replaced['optimal'] += 1
            elif test == 'gtd > -tolerance_change':
                node.test = ast.parse('_ct_bad_direction(gtd)', mode='eval').body
                replaced['direction'] += 1
            elif test in ('d.mul(t).abs().max() <= tolerance_change',
                          'abs(loss - prev_loss) < tolerance_change'):
                node.body = [ast.Expr(ast.Call(ast.Name('_ct_small_event', ast.Load()),
                                              [ast.Constant(test)], []))]
                replaced['small'] += 1
            for j, item in enumerate(node.body):
                if isinstance(item, (ast.Break, ast.Return)):
                    node.body.insert(j, ast.Expr(ast.Call(ast.Name('_ct_stop', ast.Load()),
                        [ast.Constant(test), ast.Call(ast.Name('locals', ast.Load()), [], [])], [])))
                    break
            return node
        def visit_Expr(self, node):
            if ast.unparse(node) == 'self._add_grad(t, d)':
                replaced['updated'] += 1
                return [node, ast.parse('if _ct_stagnated():\n    break').body[0]]
            return node
    tree = Rewrite().visit(tree)
    ast.fix_missing_locations(tree)
    require(dict(replaced) == dict(optimal=2, direction=1, small=2, updated=2),
            'installed LBFGS AST differs from accepted reference')
    namespace = dict(inspect.unwrap(torch.optim.LBFGS.step).__globals__)
    record.setdefault('line_searches', [])
    record.setdefault('small_events', {})
    previous = opt._params[0].detach().clone()
    same = 0
    def converged(flat):
        ok = converge(flat)
        if ok:
            record['reason'] = 'original_gradient_converged'
        return ok
    def small(name):
        record['small_events'][name] = record['small_events'].get(name, 0) + 1
    def bad_direction(gtd):
        value = float(gtd)
        if not math.isfinite(value) or value >= 0:
            record['reason'] = 'non_descent_failure'
            return True
        if value > -SETTINGS['tolerance_change']:
            small('negative_small_gtd')
        return False
    def stagnant():
        nonlocal previous, same
        current = opt._params[0].detach()
        same = same+1 if torch.equal(current, previous) else 0
        previous = current.clone()
        record['unchanged_updates'] = same
        if same >= 3:
            record['reason'] = 'unchanged_parameter_failure'
            return True
        return False
    def stop(test, local):
        record['condition'] = test
        if test == 'n_iter == max_iter':
            record['reason'] = 'iteration_budget'
        elif test == 'current_evals >= max_eval':
            record['reason'] = 'evaluation_budget'
        for key in ('n_iter', 'current_evals', 'max_iter', 'max_eval', 'loss', 'prev_loss', 'gtd', 't'):
            value = local.get(key)
            if value is not None:
                record[key] = float(value.detach()) if torch.is_tensor(value) else value
    namespace.update(_ct_converged=converged, _ct_bad_direction=bad_direction,
                     _ct_small_event=small, _ct_stagnated=stagnant, _ct_stop=stop,
                     _strong_wolfe=_line_function(record))
    exec(compile(tree, '<MFP1-original-gradient-aware-LBFGS>', 'exec'), namespace)
    opt.step = types.MethodType(torch.no_grad()(namespace['step']), opt)
    return dict(replaced)


def _newton(state, x, y, mass, features, eta, log, guard, synthetic):
    full = torch.cat([x, features], 1)
    d, q = full.shape[1], contrast_basis(x)
    theta = _state(state, x, features)
    common_bias = theta[:, d].mean().detach()
    size = 6*d
    u = torch.cat([theta[:, :d].flatten(), q.T @ theta[:, d]]).detach()
    def decode(v):
        return _unpack(torch.cat([v[:size].reshape(6, d),
                                  (q @ v[size:] + common_bias)[:, None]], 1))
    trace = []
    for iteration in range(POLICY['newton_max_updates']+1):
        guard()
        state = decode(u)
        value, raw, info = audit_details(state, x, y, mass, features, eta, synthetic=synthetic)
        row = dict(update=iteration, **info)
        trace.append(row)
        if info['max_gradient'] <= POLICY['original_gradient_max']:
            log.update(newton_updates=iteration, newton_trace=trace)
            return state
        require(iteration < POLICY['newton_max_updates'], 'Newton update budget exhausted')
        h = reduced_hessian(state, x, y, mass, features, eta, synthetic=synthetic)
        g = torch.cat([raw[:, :d].flatten(), q.T @ raw[:, d]])
        scale = max(1., float(h.diag().abs().max()))
        direction, attempts = None, []
        for ratio in (0., 1e-12, 1e-10, 1e-8, 1e-6):
            guard()
            matrix = h + ratio*scale*torch.eye(len(h), device=x.device, dtype=x.dtype)
            chol, info = torch.linalg.cholesky_ex(matrix)
            item = dict(ratio=ratio, info=int(info))
            attempts.append(item)
            if int(info):
                continue
            delta = -torch.cholesky_solve(g[:, None], chol).squeeze(1)
            residual = float((matrix @ delta+g).abs().max()/g.abs().max().clamp_min(1e-30))
            gtd = float(g @ delta)
            item.update(residual=residual, gtd=gtd)
            if residual <= 1e-10 and gtd < 0:
                direction = delta
                break
        require(direction is not None, 'bounded Newton factor policy failed')
        accepted = False
        for j in range(25):
            guard()
            require(log['function_evaluations'] < POLICY['max_eval'], 'Newton function evaluation budget')
            step = .5**j
            candidate = u + step*direction
            if torch.equal(candidate, u):
                continue
            log['function_evaluations'] += 1
            v, _, _ = audit_details(decode(candidate), x, y, mass, features, eta, synthetic=synthetic)
            if float(v) < float(value) and float(v) <= float(value)+1e-4*step*gtd:
                u = candidate.detach()
                row.update(step=step, line_candidates=j+1, damping_attempts=attempts)
                accepted = True
                break
        require(accepted, 'Newton line search failed')
    raise RuntimeError('MFP1 unreachable Newton state')


def fit(x, y, mass, features, eta, guard=None, progress=None, initial=None, *, synthetic=False):
    """Fit only fixed tensors. Caller owns permissions, budget, and persistence."""
    guard = guard or (lambda: None)
    progress = progress or (lambda event, **detail: None)
    guard()
    authority = _authority(synthetic)
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    started = time.perf_counter()
    ev0 = ev1 = None
    if x.is_cuda:
        ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        ev0.record()
    d = full.shape[1]
    zero = full.new_zeros((6, d+1))
    theta0 = zero if initial is None else _state(initial, x, features).detach().clone()
    lam = full.new_full((d+1,), LAMBDA_X)
    lam[167:d] = eta
    lam[d] = 0
    a = torch.cat([full, torch.ones_like(mass)[:, None]], 1)
    gram = a.T @ (a*mass[:, None])/6 + torch.diag(2*lam)
    l = torch.linalg.cholesky(gram)
    ax = torch.linalg.solve_triangular(l, a.T, upper=False).T
    parameter = torch.nn.Parameter((theta0 @ l).detach().clone())
    opt = torch.optim.LBFGS([parameter], **SETTINGS)
    record, phase, calls, last = {}, False, 0, started
    def raw_theta():
        return torch.linalg.solve_triangular(l.T, parameter.T, upper=True).T
    def state_now():
        return _unpack(raw_theta())
    def loss():
        raw = raw_theta()
        logits = ax @ parameter.T
        return (mass*F.cross_entropy(logits, y, reduction='none')).sum() + (lam[None, :]*raw.square()).sum()
    def convergence(flat):
        nonlocal phase
        chain = flat.reshape_as(parameter) @ l.T
        require(bool(torch.isfinite(chain).all()), 'finite original chain gradient')
        if float(chain.abs().max()) <= POLICY['original_gradient_max']:
            _, g, _ = audit_details(state_now(), x, y, mass, features, eta, synthetic=synthetic)
            require(float((g-chain).abs().max()) < POLICY['gradient_replay_tolerance'],
                    'original-coordinate transformed gradient chain')
            if float(g.abs().max()) <= POLICY['original_gradient_max']:
                return True
        if int(opt.state[parameter].get('n_iter', 0)) >= POLICY['lbfgs_phase_updates']:
            phase = True
            return True
        return False
    replacements = _install_local_step(opt, record, convergence)
    initial_value, _, initial_audit = audit_details(_unpack(theta0), x, y, mass, features, eta,
                                                     synthetic=synthetic)
    inverse_error = float((raw_theta().detach()-theta0).abs().max())
    require(inverse_error < 1e-10 and abs(float(loss().detach())-float(initial_value)) < 1e-10,
            'reversible preconditioned initialization and original objective')
    def closure():
        nonlocal calls, last
        guard()
        calls += 1
        require(calls <= POLICY['max_eval'], 'explicit total closure evaluation budget')
        opt.zero_grad()
        value = loss()
        require(bool(torch.isfinite(value)), 'finite transformed original risk')
        value.backward()
        require(bool(torch.isfinite(parameter.grad).all()), 'finite transformed gradient')
        if time.perf_counter()-last > 40:
            progress('MFP1_NR2_heartbeat', evaluations=calls,
                     iterations=int(opt.state[parameter].get('n_iter', 0)), dimensions=d, eta=eta)
            last = time.perf_counter()
        return value
    try:
        with torch.enable_grad():
            opt.step(closure)
        state = state_now()
        _, _, first_audit = audit_details(state, x, y, mass, features, eta, synthetic=synthetic)
        iterations = int(opt.state[parameter].get('n_iter', 0))
        evaluations = int(opt.state[parameter].get('func_evals', 0))
        log = dict(version=VERSION, solver='MFP1-original-coordinate-block-NR2',
            initial_objective=float(initial_value), initial_audit=initial_audit,
            initialization='zero' if initial is None else 'caller-frozen-initial-theta0@L',
            warm_start_inverse_max_error=inverse_error, lbfgs_updates=iterations,
            newton_updates=0, function_evaluations=evaluations, closure_calls=calls,
            lbfgs_exit=record, phase_checkpoint=phase, numerical_source=authority,
            local_AST_replacements=replacements, policy=dict(POLICY), device=str(x.device),
            dtype='float64', synthetic=bool(synthetic))
        require(record.get('reason') not in ('non_descent_failure', 'unchanged_parameter_failure'),
                'local LBFGS safety stop')
        if first_audit['max_gradient'] > POLICY['original_gradient_max']:
            require(phase and iterations == POLICY['lbfgs_phase_updates'] and
                    evaluations < POLICY['max_eval'], 'valid unchanged-policy Newton transition')
            state = _newton(state, x, y, mass, features, eta, log, guard, synthetic)
        accepted = audit(state, x, y, mass, features, eta, synthetic=synthetic)
        require(accepted['objective'] <= float(initial_value)+1e-10 and
                iterations+log['newton_updates'] < POLICY['max_iter'] and
                log['function_evaluations'] <= POLICY['max_eval'], 'original objective and finite budgets')
        if x.is_cuda:
            ev1.record()
            ev1.synchronize()
        log.update(**{k: v for k, v in accepted.items() if k != 'policy'},
                   seconds=time.perf_counter()-started,
                   cuda_event_seconds=None if ev0 is None else ev0.elapsed_time(ev1)/1000,
                   original_W_V_bias_coordinates=True, reversible_preconditioning=True,
                   shared_global_optimizer_patch=False, bias_gauge_removed_only_in_Newton=True)
        return {k: v.detach() for k, v in state.items()}, log
    except BaseException as exc:
        # No persistence is performed here. Caller can seal this diagnostic and
        # the original stop without treating a failed solve as a valid endpoint.
        try:
            exc.mfp1_numeric_failure = dict(accepted=False, seconds=time.perf_counter()-started,
                closure_calls=calls, lbfgs_exit=record, policy=dict(POLICY),
                source=authority, message=str(exc))
        except Exception:
            pass
        raise
