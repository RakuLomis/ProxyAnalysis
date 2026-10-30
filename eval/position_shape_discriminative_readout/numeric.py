"""PSD1 original-coordinate NR2 with explicit linear/Fourier block penalties.

The inherited LR objective is unchanged for d=167, kappa=None.  For d=231,
the newly registered Fourier block uses lambda_F=lambda_x*kappa/167.
Every numerical path uses this same original-coordinate diagonal.  Only the
accepted local LBFGS step installer is extracted from the old backend.
"""
from common import *
import ast
import inspect
import textwrap
import types
import threading
import time
from collections import Counter
import torch.optim.lbfgs as installed


POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)
_STEP = None
_STEP_LOCK = threading.Lock()


def penalties(dimensions, t, kappa=None, *, like=None):
    """Return original W's L2 coefficients, excluding the unpenalized bias."""
    t = float(t); dimensions = int(dimensions)
    require(t in (0., .25, 1., 4.), 'PSD1 unregistered inherited t')
    require((dimensions == 167 and kappa is None)
            or (dimensions == 231 and kappa is not None and float(kappa) in tuple(map(float, KAPPAS))),
            'PSD1 linear/Fourier dimension or kappa mismatch')
    lam = .0005*(1+t)
    kwargs = dict(device=device(), dtype=torch.float64) if like is None else dict(
        device=like.device, dtype=like.dtype)
    values = torch.full((dimensions,), lam, **kwargs)
    if dimensions == 231:
        values[167:] = lam*float(kappa)/167.
    return values


def step_backend():
    global _STEP
    if _STEP is None:
        with _STEP_LOCK:
            if _STEP is None:
                path = old_file(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py',
                                'PSD1 authenticated original local LBFGS step only')
                tree = ast.parse(fs(path).read_text(encoding='utf-8-sig'))
                names = {'_line_function', 'install_local_step'}
                selected = [node for node in tree.body
                            if isinstance(node, ast.FunctionDef) and node.name in names]
                require({node.name for node in selected} == names,
                        'PSD1 local LBFGS source extraction mismatch')
                namespace = dict(globals())
                namespace['SETTINGS'] = dict(lr=1., max_iter=POLICY['max_iter'],
                    max_eval=POLICY['max_eval'], history_size=100, tolerance_grad=1e-9,
                    tolerance_change=1e-12, line_search_fn='strong_wolfe')
                exec(compile(ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])),
                             str(path), 'exec'), namespace)
                _STEP = types.SimpleNamespace(SETTINGS=namespace['SETTINGS'],
                    install_local_step=namespace['install_local_step'])
    return _STEP


def objective(theta, x, y, mass, t, kappa=None):
    """Stable analytic risk used independently by line and derivative checks."""
    d = x.shape[1]
    lam = penalties(d, t, kappa, like=x)
    logits = x@theta[:, :d].T+theta[:, d]
    ce = (mass*(logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1))).sum()
    return ce+(lam[None, :]*theta[:, :d].square()).sum()


def audit(theta, x, y, mass, t, kappa=None):
    d = x.shape[1]
    require(theta.shape == (6, d+1), 'PSD1 original parameter dimensions')
    lam = penalties(d, t, kappa, like=x)
    logits = x@theta[:, :d].T+theta[:, d]
    value = (mass*(logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1))).sum()
    regularization = (lam[None, :]*theta[:, :d].square()).sum()
    value = value+regularization
    err = (logits.softmax(1)-F.one_hot(y, 6))*mass[:, None]
    gradient = torch.cat([err.T@x+2*lam[None, :]*theta[:, :d], err.sum(0)[:, None]], 1)
    with torch.enable_grad():
        a = theta.detach().clone().requires_grad_()
        z = x@a[:, :d].T+a[:, d]
        # Explicit separate block expression is independent of the analytic
        # diagonal assembly.  No transformed-parameter penalty is substituted.
        independent = (F.cross_entropy(z, y, reduction='none')*mass).sum()
        independent = independent+.0005*(1+float(t))*a[:, :167].square().sum()
        if d == 231:
            independent = independent+.0005*(1+float(t))*float(kappa)/167*a[:, 167:d].square().sum()
        ag = torch.autograd.grad(independent, a)[0]
    oe = abs(float(value)-float(independent.detach()))
    ge = float((gradient-ag).abs().max())
    require(oe < 1e-10 and ge < 1e-10, 'PSD1 original block objective/gradient replay')
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(gradient).all()),
            'PSD1 nonfinite original objective/gradient')
    return value.detach(), gradient.detach(), dict(objective=float(value),
        max_gradient=float(gradient.abs().max()), objective_replay_error=oe,
        gradient_replay_error=ge, regularization=float(regularization))


def basis(like=None):
    kwargs = dict(device=device(), dtype=torch.float64) if like is None else dict(
        device=like.device, dtype=like.dtype)
    q = torch.zeros((6, 5), **kwargs)
    for j in range(5):
        den = ((j+1)*(j+2))**.5
        q[:j+1, j] = 1/den
        q[j+1, j] = -(j+1)/den
    return q


def reduced_hessian(theta, x, y, mass, t, kappa=None):
    """Six full penalized W rows plus five orthogonal, unpenalized biases."""
    d = x.shape[1]; size = 6*d; q = basis(x)
    p = (x@theta[:, :d].T+theta[:, d]).softmax(1)
    cov = torch.diag_embed(p)-p[:, :, None]*p[:, None, :]
    ww = torch.einsum('nij,na,nb,n->iajb', cov, x, x, mass).reshape(size, size)
    # Flatten order is class then feature, identical to the packed W.
    ww.diagonal().add_((2*penalties(d, t, kappa, like=x)).repeat(6))
    wb = torch.einsum('nij,jk,na,n->iak', cov, q, x, mass).reshape(size, 5)
    bb = torch.einsum('ij,njk,kl,n->il', q.T, cov, q, mass)
    h = torch.cat([torch.cat([ww, wb], 1), torch.cat([wb.T, bb], 1)], 0)
    require(float((h-h.T).abs().max()) < 1e-10, 'PSD1 original Hessian symmetry')
    return (h+h.T)/2


def newton(theta, x, y, mass, t, log, kappa=None):
    d = x.shape[1]; q = basis(x)
    common_bias = theta[:, d].mean(); size = 6*d
    u = torch.cat([theta[:, :d].flatten(), q.T@theta[:, d]])
    def decode(v):
        return torch.cat([v[:size].reshape(6, d), (q@v[size:]+common_bias)[:, None]], 1)
    trace = []
    for iteration in range(33):
        guard()
        theta = decode(u)
        value, raw, a = audit(theta, x, y, mass, t, kappa)
        row = dict(update=iteration, **a); trace.append(row)
        if a['max_gradient'] <= 1e-5:
            log.update(newton_updates=iteration, newton_trace=trace)
            return theta
        require(iteration < 32, 'PSD1 Newton update budget exhausted')
        h = reduced_hessian(theta, x, y, mass, t, kappa)
        g = torch.cat([raw[:, :d].flatten(), q.T@raw[:, d]])
        scale = max(1., float(h.diag().abs().max()))
        direction = None; attempts = []
        for ratio in [0., 1e-12, 1e-10, 1e-8, 1e-6]:
            matrix = h+ratio*scale*torch.eye(len(h), device=x.device, dtype=x.dtype)
            chol, info = torch.linalg.cholesky_ex(matrix)
            attempt = dict(ratio=ratio, info=int(info)); attempts.append(attempt)
            if int(info):
                continue
            delta = -torch.cholesky_solve(g[:, None], chol).squeeze(1)
            residual = float((matrix@delta+g).abs().max()/g.abs().max().clamp_min(1e-30))
            gtd = float(g@delta); attempt.update(residual=residual, gtd=gtd)
            if residual <= 1e-10 and gtd < 0:
                direction = delta; break
        require(direction is not None, 'PSD1 bounded Newton factor policy failed')
        accepted = False
        for j in range(25):
            guard()
            require(log['function_evaluations'] < 20000, 'PSD1 Newton function budget')
            step = .5**j; candidate = u+step*direction
            if torch.equal(candidate, u):
                continue
            log['function_evaluations'] += 1
            v, _, _ = audit(decode(candidate), x, y, mass, t, kappa)
            if float(v) < float(value) and float(v) <= float(value)+1e-4*step*gtd:
                u = candidate.detach()
                row.update(step=step, line_candidates=j+1, damping_attempts=attempts)
                accepted = True; break
        require(accepted, 'PSD1 Newton line search failed')
    raise RuntimeError('PSD1 Newton unreachable')


def fit(x, y, mass, t, context, kappa=None):
    guard()
    require(x.is_cuda and x.dtype == torch.float64 and x.ndim == 2,
            'PSD1 requires CUDA float64 fitting')
    require(y.is_cuda and y.dtype == torch.long and mass.is_cuda and mass.dtype == torch.float64
            and y.shape == mass.shape == (len(x),) and bool(torch.isfinite(x).all())
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and abs(float(mass.sum())-1) < 1e-12, 'PSD1 invalid training array/mass')
    require(float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) < 1e-12,
            'PSD1 class mass changed')
    d = x.shape[1]; lam = penalties(d, t, kappa, like=x)
    started = time.perf_counter()
    ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    ev0.record()
    a = torch.cat([x, torch.ones((len(x), 1), device=x.device, dtype=x.dtype)], 1)
    gram = a.T@(a*mass[:, None])/6+torch.diag(torch.cat([2*lam, lam.new_zeros(1)]))
    l = torch.linalg.cholesky(gram)
    ax = torch.linalg.solve_triangular(l, a.T, upper=False).T
    v = torch.nn.Parameter(torch.zeros((6, d+1), device=x.device, dtype=x.dtype))
    backend = step_backend(); opt = torch.optim.LBFGS([v], **backend.SETTINGS)
    record = {}; phase = False; calls = 0; last = started
    def decode():
        return torch.linalg.solve_triangular(l.T, v.T, upper=True).T
    def loss():
        return (F.cross_entropy(ax@v.T, y, reduction='none')*mass).sum() \
            +(lam[None, :]*decode()[:, :d].square()).sum()
    def convergence(flat):
        nonlocal phase
        chain = flat.reshape(6, d+1)@l.T
        if float(chain.abs().max()) <= 1e-5:
            _, g, _ = audit(decode(), x, y, mass, t, kappa)
            require(float((g-chain).abs().max()) < 1e-10, 'PSD1 original gradient chain')
            if float(g.abs().max()) <= 1e-5:
                return True
        if int(opt.state[v].get('n_iter', 0)) >= 1024:
            phase = True; return True
        return False
    backend.install_local_step(opt, record, convergence)
    initial = float(loss().detach())
    def closure():
        nonlocal calls, last
        guard(); calls += 1; opt.zero_grad(); value = loss()
        require(bool(torch.isfinite(value)), 'PSD1 nonfinite CE')
        value.backward()
        require(bool(torch.isfinite(v.grad).all()), 'PSD1 nonfinite transformed gradient')
        if time.perf_counter()-last > 40:
            detail = dict(context); detail.update(calls=calls,
                iterations=int(opt.state[v].get('n_iter', 0)), kappa=kappa)
            progress('PSD1_LR_heartbeat', **detail); last = time.perf_counter()
        return value
    opt.step(closure)
    theta = decode().detach(); _, _, auditlog = audit(theta, x, y, mass, t, kappa)
    iterations = int(opt.state[v].get('n_iter', 0))
    evaluations = int(opt.state[v].get('func_evals', 0))
    log = dict(context)
    log.update(t=float(t), kappa=None if kappa is None else float(kappa), dimensions=d,
        solver='PSD1-original-coordinate-block-NR2', initial_objective=initial,
        lbfgs_updates=iterations, newton_updates=0, function_evaluations=evaluations,
        closure_calls=calls, lbfgs_exit=record, phase_checkpoint=phase,
        device='cuda:0', dtype='float64', lambda_x=float(lam[0]),
        lambda_F=None if kappa is None else float(lam[167]),
        bias_regularized=False, initialization='zero', policy=dict(POLICY))
    require(record.get('reason') not in ['non_descent_failure', 'unchanged_parameter_failure'],
            'PSD1 LBFGS safety stop')
    if auditlog['max_gradient'] > 1e-5:
        require(phase and iterations == 1024 and evaluations < 20000,
                'PSD1 invalid Newton transition')
        theta = newton(theta, x, y, mass, t, log, kappa)
    _, _, accepted = audit(theta, x, y, mass, t, kappa)
    require(accepted['max_gradient'] <= 1e-5 and accepted['objective'] <= initial+1e-10
            and iterations+log['newton_updates'] < 4000, 'PSD1 original acceptance gates failed')
    ev1.record(); ev1.synchronize()
    log.update(**accepted, accepted=True, seconds=time.perf_counter()-started,
               cuda_event_seconds=ev0.elapsed_time(ev1)/1000., row_count=len(x),
               cuda_allocated_MiB=torch.cuda.memory_allocated(x.device)/1048576,
               cuda_reserved_MiB=torch.cuda.memory_reserved(x.device)/1048576,
               cuda_process_peak_allocated_MiB=torch.cuda.max_memory_allocated(x.device)/1048576,
               cuda_process_peak_reserved_MiB=torch.cuda.max_memory_reserved(x.device)/1048576,
               peak_counters_reset=False)
    return dict(weight=theta[:, :d], bias=theta[:, d]), log
