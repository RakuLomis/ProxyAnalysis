"""CC1 same-target CUDA FP64 NR2; no scientific or acceptance-policy changes.

The mathematical path is the frozen PQ2 dimension-generic solver.  This local
copy binds budget, provenance and progress reporting to the CC1 namespace.
"""
from common import *
import ast
import threading
import types

POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10,
              gradient_replay_tolerance=1e-10)
_STEP = None
_STEP_LOCK = threading.Lock()


def step_backend():
    global _STEP
    if _STEP is None:
        with _STEP_LOCK:
            if _STEP is None:
                p = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
                if (OUT/'manifests/seal.json').exists():
                    c = contract()
                    expected = c.get('fixed', {}).get(rel(p), c.get('source_sha256', {}).get(rel(p)))
                    require(expected is not None, 'CC1 sealed LBFGS backend hash missing')
                    checked(p, expected, 'sealed-LBFGS-step-backend')
                tree = ast.parse(p.read_text(encoding='utf-8'))
                tree.body = [n for n in tree.body if not (
                    isinstance(n, ast.ImportFrom) and n.module == 'common')]
                module = types.ModuleType('CC1_sealed_local_step')
                module.__dict__.update(globals())
                exec(compile(ast.fix_missing_locations(tree), str(p), 'exec'), module.__dict__)
                _STEP = module
    return _STEP


def audit(theta, x, y, mass, t):
    d = x.shape[1]
    logits = x@theta[:, :d].T+theta[:, d]
    value = (mass*(logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1))).sum()
    value = value+.0005*(1+t)*theta[:, :d].square().sum()
    err = (logits.softmax(1)-F.one_hot(y, 6))*mass[:, None]
    gradient = torch.cat([err.T@x+.001*(1+t)*theta[:, :d], err.sum(0)[:, None]], 1)
    with torch.enable_grad():
        a = theta.detach().clone().requires_grad_()
        z = x@a[:, :d].T+a[:, d]
        independent = (F.cross_entropy(z, y, reduction='none')*mass).sum()
        independent = independent+.0005*(1+t)*a[:, :d].square().sum()
        ag = torch.autograd.grad(independent, a)[0]
    oe = abs(float(value)-float(independent.detach()))
    ge = float((gradient-ag).abs().max())
    require(oe < 1e-10 and ge < 1e-10, 'Original objective/gradient replay')
    return value.detach(), gradient.detach(), dict(
        objective=float(value), max_gradient=float(gradient.abs().max()),
        objective_replay_error=oe, gradient_replay_error=ge)


def basis():
    q = torch.zeros((6, 5), device=device(), dtype=torch.float64)
    for j in range(5):
        den = ((j+1)*(j+2))**.5
        q[:j+1, j] = 1/den
        q[j+1, j] = -(j+1)/den
    return q


def newton(theta, x, y, mass, t, log):
    d = x.shape[1]
    q = basis()
    kappa = theta[:, d].mean()
    size = 6*d
    u = torch.cat([theta[:, :d].flatten(), q.T@theta[:, d]])

    def decode(v):
        return torch.cat([v[:size].reshape(6, d), (q@v[size:]+kappa)[:, None]], 1)

    trace = []
    for iteration in range(33):
        guard()
        theta = decode(u)
        value, raw, a = audit(theta, x, y, mass, t)
        row = dict(update=iteration, **a)
        trace.append(row)
        if a['max_gradient'] <= 1e-5:
            log.update(newton_updates=iteration, newton_trace=trace)
            return theta
        require(iteration < 32, 'Newton update budget exhausted')
        p = (x@theta[:, :d].T+theta[:, d]).softmax(1)
        cov = torch.diag_embed(p)-p[:, :, None]*p[:, None, :]
        ww = torch.einsum('nij,na,nb,n->iajb', cov, x, x, mass).reshape(size, size)
        ww += torch.eye(size, device=device(), dtype=torch.float64)*(.001*(1+t))
        wb = torch.einsum('nij,jk,na,n->iak', cov, q, x, mass).reshape(size, 5)
        bb = torch.einsum('ij,njk,kl,n->il', q.T, cov, q, mass)
        h = torch.cat([torch.cat([ww, wb], 1), torch.cat([wb.T, bb], 1)], 0)
        require(float((h-h.T).abs().max()) < 1e-10, 'Hessian symmetry')
        h = (h+h.T)/2
        g = torch.cat([raw[:, :d].flatten(), q.T@raw[:, d]])
        scale = max(1., float(h.diag().abs().max()))
        direction = None
        attempts = []
        for ratio in [0., 1e-12, 1e-10, 1e-8, 1e-6]:
            matrix = h+ratio*scale*torch.eye(len(h), device=device(), dtype=torch.float64)
            chol, info = torch.linalg.cholesky_ex(matrix)
            attempt = dict(ratio=ratio, info=int(info))
            attempts.append(attempt)
            if int(info):
                continue
            delta = -torch.cholesky_solve(g[:, None], chol).squeeze(1)
            residual = float((matrix@delta+g).abs().max()/g.abs().max().clamp_min(1e-30))
            gtd = float(g@delta)
            attempt.update(residual=residual, gtd=gtd)
            if residual <= 1e-10 and gtd < 0:
                direction = delta
                break
        require(direction is not None, 'Bounded Newton factor policy failed')
        accepted = False
        for j in range(25):
            guard()
            require(log['function_evaluations'] < 20000, 'Newton function budget')
            step = .5**j
            candidate = u+step*direction
            if torch.equal(candidate, u):
                continue
            log['function_evaluations'] += 1
            v, _, _ = audit(decode(candidate), x, y, mass, t)
            if float(v) < float(value) and float(v) <= float(value)+1e-4*step*gtd:
                u = candidate.detach()
                row.update(step=step, line_candidates=j+1, damping_attempts=attempts)
                accepted = True
                break
        require(accepted, 'Newton line search failed')
    raise RuntimeError('Newton unreachable')


def fit(x, y, mass, t, context):
    guard()
    require(x.is_cuda and x.dtype == torch.float64, 'CUDA float64 fit')
    require(torch.isfinite(x).all() and (mass > 0).all()
            and abs(float(mass.sum())-1) < 1e-12, 'Invalid training array/mass')
    require(float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) < 1e-12,
            'Class mass changed')
    d = x.shape[1]
    started = time.perf_counter()
    a = torch.cat([x, torch.ones((len(x), 1), device=device(), dtype=torch.float64)], 1)
    h = a.T@(a*mass[:, None])/6+torch.diag(torch.cat([
        torch.full((d,), .001*(1+t), device=device(), dtype=torch.float64),
        torch.zeros(1, device=device(), dtype=torch.float64)]))
    l = torch.linalg.cholesky(h)
    ax = torch.linalg.solve_triangular(l, a.T, upper=False).T
    v = torch.nn.Parameter(torch.zeros((6, d+1), device=device(), dtype=torch.float64))
    backend = step_backend()
    opt = torch.optim.LBFGS([v], **backend.SETTINGS)
    record = {}
    phase = False
    calls = 0
    last = started

    def decode():
        return torch.linalg.solve_triangular(l.T, v.T, upper=True).T

    def loss():
        return (F.cross_entropy(ax@v.T, y, reduction='none')*mass).sum() \
            +.0005*(1+t)*decode()[:, :d].square().sum()

    def convergence(flat):
        nonlocal phase
        chain = flat.reshape(6, d+1)@l.T
        if float(chain.abs().max()) <= 1e-5:
            _, g, _ = audit(decode(), x, y, mass, t)
            require(float((g-chain).abs().max()) < 1e-10, 'Original gradient chain')
            if float(g.abs().max()) <= 1e-5:
                return True
        if int(opt.state[v].get('n_iter', 0)) >= 1024:
            phase = True
            return True
        return False

    backend.install_local_step(opt, record, convergence)
    initial = float(loss().detach())

    def closure():
        nonlocal calls, last
        guard()
        calls += 1
        opt.zero_grad()
        value = loss()
        require(torch.isfinite(value), 'Nonfinite CE')
        value.backward()
        require(torch.isfinite(v.grad).all(), 'Nonfinite gradient')
        if time.perf_counter()-last > 40:
            progress('LR_heartbeat', **context, calls=calls,
                     iterations=int(opt.state[v].get('n_iter', 0)))
            last = time.perf_counter()
        return value

    opt.step(closure)
    theta = decode().detach()
    _, g, auditlog = audit(theta, x, y, mass, t)
    iterations = int(opt.state[v].get('n_iter', 0))
    evaluations = int(opt.state[v].get('func_evals', 0))
    log = dict(**context, t=t, dimensions=d, solver='CC1-same-target-NR2',
               initial_objective=initial, lbfgs_updates=iterations, newton_updates=0,
               function_evaluations=evaluations, closure_calls=calls,
               lbfgs_exit=record, phase_checkpoint=phase, device='cuda:0', dtype='float64')
    require(record.get('reason') not in ['non_descent_failure', 'unchanged_parameter_failure'],
            'LBFGS safety stop')
    if auditlog['max_gradient'] > 1e-5:
        require(phase and iterations == 1024 and evaluations < 20000,
                'Invalid Newton transition')
        theta = newton(theta, x, y, mass, t, log)
    _, _, a = audit(theta, x, y, mass, t)
    require(a['max_gradient'] <= 1e-5 and a['objective'] <= initial+1e-10
            and iterations+log['newton_updates'] < 4000, 'Original acceptance gates failed')
    log.update(**a, accepted=True, seconds=time.perf_counter()-started)
    return dict(weight=theta[:, :d], bias=theta[:, d]), log
