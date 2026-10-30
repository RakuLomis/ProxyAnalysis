"""CMB1 fixed-design, EDF-matched multioutput Ridge in original risk units."""
from common import *
import context_basis


VERSION = 'CMB1-EDF-SVD-bias-head-v1'


def _relative(actual, expected):
    if actual.numel() == 0:
        return 0.
    return float((actual - expected).abs().max() / expected.abs().max().clamp_min(1.))


def _penalty(singular, n, p):
    if singular.numel() == 0 or float(singular.max()) == 0:
        return 0., dict(rank=0, edf_nonintercept=0., edf_target=0., edf_error=0.,
                        rank_tolerance=0., bisections=0, upper_expansions=0)
    tolerance = max(n, p) * torch.finfo(torch.float64).eps * float(singular.max())
    rank = int((singular > tolerance).sum())
    require(rank >= 1, 'CMB1 nonzero design has numerical positive rank')
    target = 2. if rank > 2 else rank / 2.
    nu = singular.square()
    maximum = float(nu.max())
    normalized = nu / maximum
    def edf(value):
        return float((normalized / (normalized + value)).sum())
    lo, hi = 0., 1.
    expansions = 0
    while edf(hi) > target and expansions < 64:
        hi *= 2.
        expansions += 1
    require(edf(hi) <= target, 'CMB1 EDF root upper budget')
    value = hi
    for iteration in range(1, 161):
        value = (lo + hi) / 2.
        current = edf(value)
        if abs(current - target) <= 1e-10:
            break
        if current > target:
            lo = value
        else:
            hi = value
    current = edf(value)
    require(abs(current - target) <= 1e-10 and value > 0., 'CMB1 EDF accuracy budget')
    penalty = value * maximum
    require(np.isfinite(penalty) and penalty > 0., 'CMB1 finite positive original lambda')
    return penalty, dict(rank=rank, edf_nonintercept=current, edf_target=target,
                         edf_error=abs(current-target), rank_tolerance=tolerance,
                         bisections=iteration, upper_expansions=expansions,
                         nu=nu.detach().cpu().tolist())


def _audit(psi, error, w, eta, theta, penalty):
    centered = error - eta
    gram = psi.T @ (w[:, None] * psi)
    rhs = psi.T @ (w[:, None] * centered)
    normal = gram @ theta + penalty * theta
    residual = _relative(normal, rhs)
    require(residual <= 1e-10, 'CMB1 head original normal-equation residual')
    t = theta.detach().clone().requires_grad_()
    e = eta.detach().clone().requires_grad_()
    difference = e + psi @ t - error
    objective = (difference.square() * w[:, None]).sum() + penalty * t.square().sum()
    gt, ge = torch.autograd.grad(objective, (t, e))
    analytic_t = 2. * (normal - rhs)
    analytic_e = 2. * (w[:, None] * (eta + psi @ theta - error)).sum(0)
    replay = max(_relative(gt, analytic_t), _relative(ge, analytic_e))
    maximum = max(float(gt.abs().max()) if gt.numel() else 0., float(ge.abs().max()))
    require(maximum <= 1e-8 and replay <= 1e-10, 'CMB1 head original gradient gate')
    mean_error = _relative(w @ (eta + psi @ theta), w @ error)
    require(mean_error <= 1e-10, 'CMB1 head weighted mean/intercept')
    return dict(equation_relative_error=residual, gradient_max=maximum,
                gradient_replay_error=replay, mean_relative_error=mean_error,
                original_objective=float(objective.detach()),
                squared_error=float(((eta + psi @ theta-error).square()*w[:, None]).sum()),
                L2=float(penalty*theta.square().sum()))


def fit(q_raw, error, mass, kind, context='', basis=None):
    guard()
    q, w = context_basis._inputs(q_raw, mass)
    y = tensor(error)
    require(y.ndim == 2 and y.shape[0] == len(q) and y.shape[1] == 167 and
            bool(torch.isfinite(y).all()), 'CMB1 head 167-dimensional finite error target')
    if basis is None:
        basis, psi = context_basis.fit(q, w, kind)
    else:
        require(basis['kind'] == str(kind).upper() and torch.equal(q, basis['training_q'])
                and torch.equal(w, basis['mass']), 'CMB1 shared design scope/q/mass identity')
        psi = context_basis.transform(basis, q)
    eta = w @ y
    if psi.shape[1] == 0:
        penalty, info = _penalty(psi.new_empty(0), len(q), 0)
        theta = psi.new_empty((0, y.shape[1]))
        singular = psi.new_empty(0)
    else:
        a = w.sqrt()[:, None] * psi
        u, singular, vh = torch.linalg.svd(a, full_matrices=False)
        penalty, info = _penalty(singular, len(q), psi.shape[1])
        weighted = w.sqrt()[:, None] * (y - eta)
        # Every positive singular direction is retained. No jitter or changed
        # penalty is used, even when forming a Gram matrix would lose a mode.
        factor = singular / (singular.square() + penalty)
        theta = vh.T @ (factor[:, None] * (u.T @ weighted))
        # A column proved exactly constant has zero design and its unique
        # positive-ridge optimum coefficient is exactly zero.
        theta[basis['feature_constant']] = 0.
    require(bool(torch.isfinite(theta).all()), 'CMB1 nonfinite bias coefficients')
    audit = _audit(psi, y, w, eta, theta, penalty)
    condition = None
    if len(singular):
        minimum = float(singular.min().square()) if len(singular) == psi.shape[1] else 0.
        condition = float((singular.max().square()+penalty) / (minimum+penalty))
    model = dict(version=VERSION, kind=str(kind).upper(), basis=basis,
                 eta=eta.detach(), theta=theta.detach(), penalty=penalty,
                 lambda_value=penalty, context=str(context))
    log = dict(passed=True, version=VERSION, kind=str(kind).upper(), context=str(context),
               rows=len(q), outputs=167, design_columns=psi.shape[1],
               parameters=int(eta.numel()+theta.numel()), bias_penalized=False,
               penalty=penalty, edf_total=1.+info['edf_nonintercept'],
               singular_values=singular.detach().cpu().tolist(),
               regularized_gram_condition=condition,
               alias_CONST=basis['alias_CONST'], **info, **audit)
    return model, log


def predict(model, q_raw):
    require(model['version'] == VERSION, 'CMB1 bias head version')
    psi = context_basis.transform(model['basis'], q_raw)
    result = model['eta'] + psi @ model['theta']
    require(bool(torch.isfinite(result).all()), 'CMB1 nonfinite bias predictions')
    return result


def audit_pgt(pair, group, q_raw, post, content_ids, mass):
    """Same P design/penalty, only within-content post identity removed."""
    q, w = context_basis._inputs(q_raw, mass)
    require(pair['kind'] == group['kind'] and pair['penalty'] == group['penalty'],
            'CMB1 P/PGT same kind and lambda')
    for name in ['training_q', 'feature_center', 'mass']:
        require(torch.equal(pair['basis'][name], group['basis'][name]), 'CMB1 P/PGT shared '+name)
    psi = context_basis.transform(pair['basis'], q)
    b = tensor(post)
    require(b.shape == (len(q), 167), 'CMB1 PGT post dimensions')
    ids = np.asarray(content_ids).astype(str)
    require(ids.shape == (len(q),), 'CMB1 PGT content shape')
    means = torch.empty_like(b)
    for content in sorted(set(ids.tolist())):
        ix = np.flatnonzero(ids == content)
        index = torch.as_tensor(ix, device=b.device, dtype=torch.long)
        center = (w[index, None]*b[index]).sum(0)/w[index].sum()
        # Explicit full-shaped source avoids CUDA advanced-index broadcasting
        # of one 167-vector into multiple rows (PyTorch Indexing.cu assert).
        source = center.unsqueeze(0).expand(len(ix), b.shape[1]).contiguous()
        means.index_copy_(0, index, source)
    rhs = psi.T @ (w[:, None] * (b-means))
    gram = psi.T @ (w[:, None]*psi)
    difference = pair['theta']-group['theta']
    equation_error = _relative(gram @ difference + pair['penalty']*difference, rhs)
    intercept_error = _relative(pair['eta'], group['eta'])
    require(equation_error <= 1e-10 and intercept_error <= 1e-10, 'CMB1 PGT exact identity audit')
    return dict(passed=True, equation_relative_error=equation_error,
                intercept_relative_error=intercept_error, identity_rows=len(q))


def class_shift(model, q_raw, mass=None):
    q = tensor(q_raw)
    w = torch.ones(len(q), device=q.device, dtype=torch.float64)/len(q) if mass is None else tensor(mass)
    require(w.shape == (len(q),) and abs(float(w.sum())-1.) <= 1e-12, 'CMB1 class shift quality')
    psi = context_basis.transform(model['basis'], q)
    direct = w @ predict(model, q)
    averaged = model['eta'] + (w @ psi) @ model['theta']
    error = _relative(direct, averaged)
    require(error <= 1e-10, 'CMB1 predict-then-average identity')
    return direct, dict(mean_basis=(w @ psi).detach(), identity_error=error,
                        mean_raw_context=(w @ q).detach(), parent_visits=len(q))
