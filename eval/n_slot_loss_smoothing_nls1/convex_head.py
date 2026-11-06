"""NLS1 fixed-design, original-coordinate N-slot smoothed-loss NR2.

This module has no data readers or historical controller imports.  The local
LBFGS AST adaptations reproduce the accepted pure numerical definitions from
role_asymmetric_transfer_v1/solver_v4.py (see PROVENANCE).  Installed Torch and
its global optimizer class are never patched.  Every fit owns its optimizer,
callbacks, CUDA stream work, and original-coordinate acceptance checks.
"""
from __future__ import annotations

import ast
import contextvars
from collections import Counter
import hashlib
import inspect
import math
from pathlib import Path
import textwrap
import threading
import time
import types
import importlib.util

import torch
import torch.nn.functional as F
import torch.optim.lbfgs as installed

_OBJECTIVE_PATH = Path(__file__).with_name('objective.py')
_OBJECTIVE_SPEC = importlib.util.spec_from_file_location('_nls1_private_objective', _OBJECTIVE_PATH)
loss_objective = importlib.util.module_from_spec(_OBJECTIVE_SPEC)
_OBJECTIVE_SPEC.loader.exec_module(loss_objective)

VERSION = 'NLS1-N-slot-smoothed-original-coordinate-NR2-v1'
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
_TASK_LOSS = contextvars.ContextVar('NLS1_explicit_task_loss', default=None)


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('NLS1 convex head: ' + message)


def numeric_source_metadata():
    step = textwrap.dedent(inspect.getsource(inspect.unwrap(torch.optim.LBFGS.step)))
    line = textwrap.dedent(inspect.getsource(installed._strong_wolfe))
    return dict(version=VERSION, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                installed_step_sha256=hashlib.sha256(step.encode()).hexdigest(),
                installed_line_search_sha256=hashlib.sha256(line.encode()).hexdigest(),
                torch_version=str(torch.__version__), adaptation_provenance=dict(PROVENANCE),
                old_controller_imported=False, global_optimizer_patched=False,
                objective_source_sha256=loss_objective.source_sha(),
                NLS1_objective_version=loss_objective.VERSION,
                Hessian_policy='same-target six-class bounded block products')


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
            features.shape[0] == len(x) and features.shape[1] == 0 and len(x) > 0,
            'x167 and zero local features')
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


def _loss_spec(x, n_mask=None, n_loss_temperature=None):
    """Explicit call arguments override only this call; fit context is private."""
    current = _TASK_LOSS.get()
    if n_mask is None:
        require(current is not None, 'explicit certified N mask or active fit context required')
        n_mask = current[0]
    if n_loss_temperature is None:
        require(current is not None, 'explicit N loss temperature required')
        n_loss_temperature = current[1]
    t = loss_objective.temperature(n_mask, x, n_loss_temperature)
    return n_mask, float(n_loss_temperature), t


def _analytic(theta, full, y, mass, eta):
    mask,tau,_ = _loss_spec(full)
    value,gradient,info = loss_objective.value_gradient(
        _unpack(theta),full,y,mass,mask,tau)
    return value,gradient,value-info['regularization'],full.new_tensor(info['linear_L2']),full.new_zeros(())


def audit_details(state, x, y, mass, features, eta, *, synthetic=False,
                  n_mask=None, n_loss_temperature=None):
    """Independent native-CE AD replay of the new original-coordinate objective."""
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    theta = _state(state, x, features)
    mask,tau,_ = _loss_spec(x,n_mask,n_loss_temperature)
    value, gradient, info = loss_objective.value_gradient(state,x,y,mass,mask,tau)
    with torch.enable_grad():
        w = state['weight'].detach().clone().requires_grad_()
        b = state['bias'].detach().clone().requires_grad_()
        alternate = loss_objective.independent_value(dict(weight=w,bias=b),x,y,mass,mask,tau)
        gw, gb = torch.autograd.grad(alternate, (w, b))
        independent = torch.cat([gw, gb[:, None]], 1)
    oe = abs(float(value) - float(alternate.detach()))
    ge = float((gradient - independent).abs().max())
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(gradient).all()) and
            oe < POLICY['objective_replay_tolerance'] and
            ge < POLICY['gradient_replay_tolerance'], 'independent original-coordinate replay')
    return value.detach(), gradient.detach(), dict(info,
        objective_replay_error=oe, gradient_replay_error=ge, lambda_x=LAMBDA_X,
        lambda_local=eta, bias_regularized=False, row_count=len(x), dimensions=full.shape[1],
        local_dimensions=features.shape[1], original_gradient_shape=list(gradient.shape),
        objective_fingerprint=loss_objective.fingerprint(mask,mass,tau))


def audit(state, x, y, mass, features, eta, *, synthetic=False,n_mask=None,n_loss_temperature=None):
    _, _, info = audit_details(state, x, y, mass, features, eta, synthetic=synthetic,
                              n_mask=n_mask,n_loss_temperature=n_loss_temperature)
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


def reduced_hessian(state, x, y, mass, features, eta, *, synthetic=False,
                    n_mask=None,n_loss_temperature=None,guard=None):
    """New-target bounded class-block Hessian; W rows and five bias contrasts."""
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    theta = _state(state, x, features)
    d, q = full.shape[1], contrast_basis(x)
    mask,tau,t = _loss_spec(x,n_mask,n_loss_temperature)
    loss_objective._validate(state,x,y,mass,mask,tau)
    p = ((full @ theta[:, :d].T + theta[:, d])/t[:,None]).softmax(1)
    curvature_mass = mass/t
    size = 6*d
    h = full.new_empty((size+5,size+5))
    lam = full.new_full((d,), LAMBDA_X)
    projected_p = p@q
    for k in range(6):
        if guard is not None: guard()
        ks=slice(k*d,(k+1)*d)
        for ell in range(k,6):
            ls=slice(ell*d,(ell+1)*d)
            covariance=p[:,k]*((1.-p[:,ell]) if k==ell else -p[:,ell])
            block=full.T@((curvature_mass*covariance)[:,None]*full)
            if k==ell:
                block=(block+block.T)/2.;block.diagonal().add_(2*lam)
            h[ks,ls]=block
            if k!=ell:h[ls,ks]=block.T
        projected_covariance=p[:,k,None]*(q[k][None]-projected_p)
        cross=full.T@(curvature_mass[:,None]*projected_covariance)
        h[ks,size:]=cross;h[size:,ks]=cross.T
    pc=torch.diag(curvature_mass@p)-p.T@(curvature_mass[:,None]*p)
    bb=q.T@pc@q;h[size:,size:]=(bb+bb.T)/2.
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
        h = reduced_hessian(state, x, y, mass, features, eta, synthetic=synthetic,guard=guard)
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


def _fit_impl(x, y, mass, features, eta, guard=None, progress=None, initial=None, *, synthetic=False):
    """Fit only fixed tensors. Caller owns permissions, budget, and persistence."""
    guard = guard or (lambda: None)
    progress = progress or (lambda event, **detail: None)
    guard()
    authority = _authority(synthetic)
    full, eta = _inputs(x, y, mass, features, eta, synthetic=synthetic)
    mask,tau,row_temperature = _loss_spec(x)
    loss_objective._validate(_unpack(x.new_zeros((6,168))),x,y,mass,mask,tau)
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
    # Same reversible Cholesky policy, evaluated at this target's zero logits.
    gram = a.T @ (a*(mass/row_temperature)[:, None])/6 + torch.diag(2*lam)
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
        return (mass*row_temperature*F.cross_entropy(logits/row_temperature[:,None],y,reduction='none')).sum() + (lam[None, :]*raw.square()).sum()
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
            dtype='float64', synthetic=bool(synthetic),
            nls1_objective=loss_objective.fingerprint(mask,mass,tau),
            preconditioner='same reversible Cholesky policy at new-target zero-logit curvature',
            N_loss_temperature=tau,mask_identity_frozen_during_fit=True,
            per_fit_contextvars=True,no_shared_task_state=True)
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
        log['final_audit']=accepted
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


def fit(x,y,mass,features,eta,guard=None,progress=None,initial=None,*,synthetic=False,
        n_mask=None,n_loss_temperature=.25):
    """Isolated task context; no optimizer, loss or mask state is shared."""
    require(n_mask is not None,'explicit certified original N mask required')
    loss_objective.temperature(n_mask,x,n_loss_temperature)
    if not synthetic:
        require(x.shape==(1488,167) and int(n_mask.sum())==1152,
                'only original three-kernel N risks are new production fits')
        require(float(n_loss_temperature)==.25,'new production fit is the registered quarter-temperature candidate')
    # Clone the small explicit mask, so caller mutation cannot alter this fit.
    token=_TASK_LOSS.set((n_mask.detach().clone(),float(n_loss_temperature)))
    try:
        return _fit_impl(x,y,mass,features,eta,guard,progress,initial,synthetic=synthetic)
    finally:
        _TASK_LOSS.reset(token)


def synthetic(guard=None,*,fit_fixture=True):
    """Independent CUDA64 formula/HVP/CE replay; generated fixtures only."""
    guard=guard or (lambda:None);start=time.perf_counter();guard()
    require(torch.cuda.is_available(),'NLS1 generated CUDA64 acceptance')
    objective_proof=loss_objective.synthetic(guard)
    gen=torch.Generator().manual_seed(2026110420)
    x=(torch.randn((12,167),generator=gen,dtype=torch.float64)*.2).to('cuda')
    y=torch.arange(12,device=x.device)%6;n_mask=torch.arange(12,device=x.device)<6
    mass=x.new_empty(12);mass[:6]=(1/30)/6;mass[6:]=(29/30)/6
    features=x.new_empty((12,0))
    state=dict(weight=(torch.randn((6,167),generator=gen,dtype=torch.float64)*.03).to('cuda'),
               bias=(torch.randn((6,),generator=gen,dtype=torch.float64)*.03).to('cuda'),
               local_weight=x.new_empty((6,0)))
    q=contrast_basis(x);size=1002;cases=[]
    for tau in (1.,.25):
        guard()
        value,gradient,info=audit_details(state,x,y,mass,features,.0025,
            synthetic=True,n_mask=n_mask,n_loss_temperature=tau)
        H=reduced_hessian(state,x,y,mass,features,.0025,synthetic=True,
                          n_mask=n_mask,n_loss_temperature=tau,guard=guard)
        packed=torch.cat([state['weight'].flatten(),q.T@state['bias']]).detach().requires_grad_()
        bias_mean=state['bias'].mean()
        t=loss_objective.temperature(n_mask,x,tau)
        # Independent AD formula stays outside analytic objective/Hessian paths.
        def func(u):
            w=u[:size].reshape(6,167);b=q@u[size:]+bias_mean
            z=x@w.T+b
            return (mass*t*F.cross_entropy(z/t[:,None],y,reduction='none')).sum()+.0025*w.square().sum()
        direction=torch.cos(torch.arange(1007,device=x.device,dtype=x.dtype));direction/=direction.norm()
        g=torch.autograd.grad(func(packed),packed,create_graph=True)[0]
        hv=torch.autograd.grad(g@direction,packed)[0]
        closed_g=torch.cat([gradient[:,:167].flatten(),q.T@gradient[:,167]])
        ge=float((g-closed_g).abs().max());he=float((H@direction-hv).abs().max())
        se=float((H-H.T).abs().max());_,chinfo=torch.linalg.cholesky_ex(H)
        require(ge<1e-10 and he<1e-10 and se<1e-10 and int(chinfo)==0,
                'new-target original gradient/HVP/symmetry/reduced Cholesky')
        if tau==1.:
            ordinary=(mass*F.cross_entropy(x@state['weight'].T+state['bias'],y,reduction='none')).sum()+.0025*state['weight'].square().sum()
            require(abs(float(value-ordinary))<1e-10,'original CE target exactly recovered at tau one')
        cases.append(dict(tau=tau,original_AD_gradient_error=ge,HVP_error=he,
            symmetry_error=se,positive_definite=True,dimensions=1007))
    # Nested explicit contexts do not leak or overwrite an outer caller's spec.
    require(_TASK_LOSS.get() is None,'no unowned task context at synthetic entry')
    outer=_TASK_LOSS.set((n_mask,1.))
    try:
        _,tau,_=_loss_spec(x);require(tau==1.,'outer loss specification')
        inner=_TASK_LOSS.set((n_mask,.25))
        try:
            _,tau,_=_loss_spec(x);require(tau==.25,'inner loss specification')
        finally:_TASK_LOSS.reset(inner)
        _,tau,_=_loss_spec(x);require(tau==1.,'outer loss context restored')
    finally:_TASK_LOSS.reset(outer)
    fit_info=None
    if fit_fixture:
        fitted,log=fit(x,y,mass,features,.0025,guard=guard,synthetic=True,
                       n_mask=n_mask,n_loss_temperature=.25)
        final=audit(fitted,x,y,mass,features,.0025,synthetic=True,
                    n_mask=n_mask,n_loss_temperature=.25)
        require(final['max_gradient']<=1e-5 and _TASK_LOSS.get() is None,
                'generated fit passed original-coordinate gate and released task context')
        fit_info=dict(synthetic_fixture_only=True,accepted=True,seconds=log['seconds'],
            lbfgs_updates=log['lbfgs_updates'],newton_updates=log['newton_updates'],
            function_evaluations=log['function_evaluations'],max_gradient=final['max_gradient'],
            objective_replay_error=final['objective_replay_error'],gradient_replay_error=final['gradient_replay_error'])
    return dict(passed=True,synthetic_only=True,CUDA64=True,real_data_reads=0,real_model_fits=0,
        objective=objective_proof,cases=cases,per_fit_context_isolated=True,features=0,
        bounded_class_block_Hessian=True,bias_ridge_added=False,original_policy=dict(POLICY),
        generated_fit=fit_info,seconds=time.perf_counter()-start)
