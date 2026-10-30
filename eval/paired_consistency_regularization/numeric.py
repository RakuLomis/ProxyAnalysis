"""PCGR1 matrix-regularized NR2, audited in the original LR coordinates.

The zero-weight branch retains the PQ2 arithmetic.  Positive geometry only
changes the objective; the reversible coordinates never change its L2 policy.
"""
from common import *
import ast
import types

POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)
_STEP = None


def step_backend():
    global _STEP
    if _STEP is None:
        p = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
        checked(p, contract()['fixed'][rel(p)], 'sealed-LBFGS-step-backend')
        tree = ast.parse(p.read_text(encoding='utf-8'))
        tree.body = [n for n in tree.body if not
                     (isinstance(n, ast.ImportFrom) and n.module == 'common')]
        m = types.ModuleType('PCGR1_sealed_local_step')
        m.__dict__.update(globals())
        exec(compile(ast.fix_missing_locations(tree), str(p), 'exec'), m.__dict__)
        _STEP = m
    return _STEP


def basis():
    q = torch.zeros((6, 5), device=device(), dtype=torch.float64)
    for j in range(5):
        den = ((j+1)*(j+2))**.5
        q[:j+1, j] = 1/den
        q[j+1, j] = -(j+1)/den
    return q


def prepare_matrix(matrix, d, lambda2):
    """Validate once, retaining the supplied matrix and its independent factor.

    Tensor callers get a numerical square-root for *replay only*.  The target
    always uses the supplied matrix, never a spectrally clipped replacement.
    Production callers should supply {'matrix': M, 'factor': L} with LL.T=M.
    """
    require(np.isfinite(lambda2) and lambda2 >= 0, 'Invalid lambda2')
    if lambda2 == 0:
        return None
    require(matrix is not None, 'Positive lambda2 requires geometry')
    if isinstance(matrix, dict) and matrix.get('_PCGR1_prepared', False):
        require(matrix['matrix'].shape == (d, d), 'Prepared matrix dimension')
        return matrix
    m = matrix['matrix'] if isinstance(matrix, dict) else matrix
    require(torch.is_tensor(m) and m.is_cuda and m.dtype == torch.float64,
            'Geometry must be CUDA float64')
    require(tuple(m.shape) == (d, d) and torch.isfinite(m).all(), 'Geometry shape/finiteness')
    scale = max(1., float(m.abs().max()))
    require(float((m-m.T).abs().max()) <= 1e-10*scale, 'Geometry symmetry')
    factor = matrix.get('factor') if isinstance(matrix, dict) else None
    if factor is None:
        eigenvalues, vectors = torch.linalg.eigh(m)
        require(float(eigenvalues.min()) >= -1e-10*max(1., float(eigenvalues.max())), 'Geometry PSD')
        factor = vectors*eigenvalues.clamp_min(0).sqrt()[None, :]
    require(torch.is_tensor(factor) and factor.is_cuda and factor.dtype == torch.float64
            and factor.ndim == 2 and factor.shape[0] == d
            and torch.isfinite(factor).all(), 'Geometry factor schema')
    error = float((factor@factor.T-m).abs().max())
    require(error <= 1e-10*scale, 'Geometry factor replay')
    return dict(_PCGR1_prepared=True, matrix=m.detach(), factor=factor.detach(),
                factor_replay_error=error)


def geometry_value(weight, geometry, lambda2):
    if geometry is None:
        return weight.new_zeros(())
    centered = weight-weight.mean(0, keepdim=True)
    return (lambda2/5)*(centered*(centered@geometry['matrix'])).sum()


def geometry_gradient(weight, geometry, lambda2):
    if geometry is None:
        return torch.zeros_like(weight)
    return (2*lambda2/5)*(weight-weight.mean(0, keepdim=True))@geometry['matrix']


def audit(theta, x, y, mass, t, matrix=None, lambda2=0.0):
    d = x.shape[1]
    geometry = prepare_matrix(matrix, d, lambda2)
    logits = x@theta[:, :d].T+theta[:, d]
    value = (mass*(logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1))).sum()+.0005*(1+t)*theta[:, :d].square().sum()
    err = (logits.softmax(1)-F.one_hot(y, 6))*mass[:, None]
    gradient = torch.cat([err.T@x+.001*(1+t)*theta[:, :d], err.sum(0)[:, None]], 1)
    penalty = geometry_value(theta[:, :d], geometry, lambda2)
    if geometry is not None:
        value = value+penalty
        gradient[:, :d] += geometry_gradient(theta[:, :d], geometry, lambda2)
    with torch.enable_grad():
        a = theta.detach().clone().requires_grad_()
        z = x@a[:, :d].T+a[:, d]
        independent = (F.cross_entropy(z, y, reduction='none')*mass).sum()+.0005*(1+t)*a[:, :d].square().sum()
        factor_penalty = independent.new_zeros(())
        if geometry is not None:
            centered = a[:, :d]-a[:, :d].mean(0, keepdim=True)
            factor_penalty = (lambda2/5)*(centered@geometry['factor']).square().sum()
            independent = independent+factor_penalty
        ag = torch.autograd.grad(independent, a)[0]
    oe = abs(float(value)-float(independent.detach()))
    ge = float((gradient-ag).abs().max())
    require(oe < 1e-10 and ge < 1e-10, 'Original objective/gradient replay')
    return value.detach(), gradient.detach(), dict(
        objective=float(value), max_gradient=float(gradient.abs().max()),
        objective_replay_error=oe, gradient_replay_error=ge,
        geometry_penalty=float(penalty), factor_penalty=float(factor_penalty.detach()),
        geometry_factor_replay_error=geometry['factor_replay_error'] if geometry else 0.)


def hessian(theta, x, mass, t, matrix=None, lambda2=0.0):
    """Original W and five identifiable bias coordinates; no bias penalty."""
    d = x.shape[1]
    size = 6*d
    q = basis()
    geometry = prepare_matrix(matrix, d, lambda2)
    p = (x@theta[:, :d].T+theta[:, d]).softmax(1)
    cov = torch.diag_embed(p)-p[:, :, None]*p[:, None, :]
    ww = torch.einsum('nij,na,nb,n->iajb', cov, x, x, mass).reshape(size, size)
    ww += torch.eye(size, device=device(), dtype=torch.float64)*(.001*(1+t))
    if geometry is not None:
        p6 = torch.eye(6, device=device(), dtype=torch.float64)-torch.ones((6, 6), device=device(), dtype=torch.float64)/6
        ww += (2*lambda2/5)*torch.kron(p6.contiguous(), geometry['matrix'].contiguous())
    wb = torch.einsum('nij,jk,na,n->iak', cov, q, x, mass).reshape(size, 5)
    bb = torch.einsum('ij,njk,kl,n->il', q.T, cov, q, mass)
    h = torch.cat([torch.cat([ww, wb], 1), torch.cat([wb.T, bb], 1)], 0)
    require(float((h-h.T).abs().max()) < 1e-10, 'Hessian symmetry')
    return (h+h.T)/2


def newton(theta, x, y, mass, t, log, matrix=None, lambda2=0.0):
    d = x.shape[1]
    q = basis()
    kappa = theta[:, d].mean()
    size = 6*d
    geometry = prepare_matrix(matrix, d, lambda2)
    u = torch.cat([theta[:, :d].flatten(), q.T@theta[:, d]])
    def decode(v):
        return torch.cat([v[:size].reshape(6, d), (q@v[size:]+kappa)[:, None]], 1)
    trace = []
    for iteration in range(33):
        guard()
        theta = decode(u)
        value, raw, a = audit(theta, x, y, mass, t, geometry, lambda2)
        row = dict(update=iteration, **a)
        trace.append(row)
        if a['max_gradient'] <= 1e-5:
            log.update(newton_updates=iteration, newton_trace=trace)
            return theta
        require(iteration < 32, 'Newton update budget exhausted')
        h = hessian(theta, x, mass, t, geometry, lambda2)
        g = torch.cat([raw[:, :d].flatten(), q.T@raw[:, d]])
        scale = max(1., float(h.diag().abs().max()))
        direction = None
        attempts = []
        for ratio in [0., 1e-12, 1e-10, 1e-8, 1e-6]:
            system = h+ratio*scale*torch.eye(len(h), device=device(), dtype=torch.float64)
            chol, info = torch.linalg.cholesky_ex(system)
            attempt = dict(ratio=ratio, info=int(info))
            attempts.append(attempt)
            if int(info):
                continue
            delta = -torch.cholesky_solve(g[:, None], chol).squeeze(1)
            residual = float((system@delta+g).abs().max()/g.abs().max().clamp_min(1e-30))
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
            v, _, _ = audit(decode(candidate), x, y, mass, t, geometry, lambda2)
            if float(v) < float(value) and float(v) <= float(value)+1e-4*step*gtd:
                u = candidate.detach()
                row.update(step=step, line_candidates=j+1, damping_attempts=attempts)
                accepted = True
                break
        require(accepted, 'Newton line search failed')
    raise RuntimeError('Newton unreachable')


def fit(x, y, mass, t, context, matrix=None, lambda2=0.0):
    guard()
    require(x.is_cuda and x.dtype == torch.float64, 'CUDA float64 fit')
    require(torch.isfinite(x).all() and (mass > 0).all() and abs(float(mass.sum())-1) < 1e-12, 'Invalid training array/mass')
    require(float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) < 1e-12, 'Class mass changed')
    require(np.isfinite(t) and t >= 0, 'Invalid original L2 t')
    d = x.shape[1]
    geometry = prepare_matrix(matrix, d, lambda2)
    started = time.perf_counter()
    a = torch.cat([x, torch.ones((len(x), 1), device=device(), dtype=torch.float64)], 1)
    h = a.T@(a*mass[:, None])/6+torch.diag(torch.cat([torch.full((d,), .001*(1+t), device=device(), dtype=torch.float64), torch.zeros(1, device=device(), dtype=torch.float64)]))
    if geometry is not None:
        h[:d, :d] += (2*lambda2/5)*geometry['matrix']
    l = torch.linalg.cholesky(h)
    ax = torch.linalg.solve_triangular(l, a.T, upper=False).T
    v = torch.nn.Parameter(torch.zeros((6, d+1), device=device(), dtype=torch.float64))
    b = step_backend()
    opt = torch.optim.LBFGS([v], **b.SETTINGS)
    record = {}
    phase = False
    calls = 0
    last = started
    def decode():
        return torch.linalg.solve_triangular(l.T, v.T, upper=True).T
    def loss():
        theta = decode()
        result = (F.cross_entropy(ax@v.T, y, reduction='none')*mass).sum()+.0005*(1+t)*theta[:, :d].square().sum()
        if geometry is not None:
            result = result+geometry_value(theta[:, :d], geometry, lambda2)
        return result
    def convergence(flat):
        nonlocal phase
        chain = flat.reshape(6, d+1)@l.T
        if float(chain.abs().max()) <= 1e-5:
            _, g, _ = audit(decode(), x, y, mass, t, geometry, lambda2)
            require(float((g-chain).abs().max()) < 1e-10, 'Original gradient chain')
            if float(g.abs().max()) <= 1e-5:
                return True
        if int(opt.state[v].get('n_iter', 0)) >= 1024:
            phase = True
            return True
        return False
    b.install_local_step(opt, record, convergence)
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
    _, _, auditlog = audit(theta, x, y, mass, t, geometry, lambda2)
    iterations = int(opt.state[v].get('n_iter', 0))
    evaluations = int(opt.state[v].get('func_evals', 0))
    log = dict(context)
    log.update(t=t, lambda2=lambda2, dimensions=d,
               solver='PCGR1-matrix-NR2', initial_objective=initial,
               lbfgs_updates=iterations, newton_updates=0,
               function_evaluations=evaluations, closure_calls=calls,
               lbfgs_exit=record, phase_checkpoint=phase,
               preconditioner='shared-invertible-feature-Cholesky',
               preconditioner_geometry_coefficient=(2*lambda2/5 if geometry else 0.),
               device='cuda:0', dtype='float64')
    require(record.get('reason') not in ['non_descent_failure', 'unchanged_parameter_failure'], 'LBFGS safety stop')
    if auditlog['max_gradient'] > 1e-5:
        require(phase and iterations == 1024 and evaluations < 20000, 'Invalid Newton transition')
        theta = newton(theta, x, y, mass, t, log, geometry, lambda2)
    _, _, accepted = audit(theta, x, y, mass, t, geometry, lambda2)
    require(accepted['max_gradient'] <= 1e-5 and accepted['objective'] <= initial+1e-10
            and iterations+log['newton_updates'] < 4000, 'Original acceptance gates failed')
    log.update(**accepted, accepted=True, seconds=time.perf_counter()-started)
    return dict(weight=theta[:, :d], bias=theta[:, d]), log
