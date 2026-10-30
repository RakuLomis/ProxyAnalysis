"""Synthetic-only CUDA checks for the PCGR1 complete objective and NR2 terms."""
from common import *
import ast
import types
import numeric


def synthetic():
    generator = torch.Generator(device=device()).manual_seed(20261024)
    x = torch.randn((48, 7), device=device(), dtype=torch.float64, generator=generator)
    y = torch.arange(48, device=device()) % 6
    mass = torch.full((48,), 1/48, device=device(), dtype=torch.float64)
    theta = torch.randn((6, 8), device=device(), dtype=torch.float64, generator=generator)*.07
    factor = torch.randn((7, 4), device=device(), dtype=torch.float64, generator=generator)
    factor *= (7/float(factor.square().sum()))**.5
    return x, y, mass, theta, dict(matrix=factor@factor.T, factor=factor)


def objective(theta, x, y, mass, t, geometry=None, lambda2=0.):
    d = x.shape[1]
    value = (F.cross_entropy(x@theta[:, :d].T+theta[:, d], y, reduction='none')*mass).sum()
    value = value+.0005*(1+t)*theta[:, :d].square().sum()
    if lambda2:
        w = theta[:, :d]-theta[:, :d].mean(0, keepdim=True)
        value = value+(lambda2/5)*(w@geometry['factor']).square().sum()
    return value


def test_basis():
    q = numeric.basis()
    p = torch.eye(6, device=device(), dtype=torch.float64)-torch.ones((6, 6), device=device(), dtype=torch.float64)/6
    error = max(float((q.T@q-torch.eye(5, device=device(), dtype=torch.float64)).abs().max()),
                float((q@q.T-p).abs().max()))
    require(error < 1e-14, 'Synthetic contrast basis')
    return dict(max_error=error)


def test_legacy_zero_exact():
    x, y, mass, theta, geometry = synthetic()
    source = ROOT/'eval/protocol_positive_quantile_drift/numeric.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom) and n.module == 'common')]
    old = types.ModuleType('PCGR1_legacy_numeric_synthetic_only')
    old.__dict__.update(globals())
    exec(compile(ast.fix_missing_locations(tree), str(source), 'exec'), old.__dict__)
    value0, gradient0, _ = old.audit(theta, x, y, mass, 4.)
    value1, gradient1, _ = numeric.audit(theta, x, y, mass, 4., geometry, 0.)
    require(torch.equal(value0, value1) and torch.equal(gradient0, gradient1), 'lambda2=0 changed old objective/gradient')
    return dict(objective_equal=True, gradient_equal=True,
                legacy_source_sha256=sha(source), no_model_or_data_read=True)


def test_gradient_and_finite_difference():
    x, y, mass, theta, geometry = synthetic()
    theta = theta.requires_grad_()
    independent = objective(theta, x, y, mass, 4., geometry, .25)
    automatic = torch.autograd.grad(independent, theta)[0]
    value, analytic, audit = numeric.audit(theta.detach(), x, y, mass, 4., geometry, .25)
    require(float((automatic-analytic).abs().max()) < 1e-10, 'Synthetic full gradient')
    direction = torch.sin(torch.arange(theta.numel(), device=device(), dtype=torch.float64)+1).reshape_as(theta)
    direction = direction/direction.norm()
    expected = float((analytic*direction).sum())
    rows = []
    for h in [1e-4, 1e-5]:
        observed = float((objective(theta.detach()+h*direction, x, y, mass, 4., geometry, .25)
                          -objective(theta.detach()-h*direction, x, y, mass, 4., geometry, .25))/(2*h))
        error = abs(observed-expected)
        require(error <= 1e-8, 'Synthetic central gradient difference')
        rows.append(dict(h=h, expected=expected, observed=observed, absolute_error=error))
    return dict(audit=audit, differences=rows)


def test_hessian_vector():
    x, y, mass, theta, geometry = synthetic()
    q = numeric.basis()
    d = x.shape[1]
    size = 6*d
    u = torch.cat([theta[:, :d].flatten(), q.T@theta[:, d]]).requires_grad_()
    def decoded(v):
        return torch.cat([v[:size].reshape(6, d), (q@v[size:])[:, None]], 1)
    value = objective(decoded(u), x, y, mass, 4., geometry, .25)
    gradient = torch.autograd.grad(value, u, create_graph=True)[0]
    direction = torch.cos(torch.arange(len(u), device=device(), dtype=torch.float64)+.3)
    direction /= direction.norm()
    automatic = torch.autograd.grad((gradient*direction).sum(), u)[0]
    hessian = numeric.hessian(decoded(u).detach(), x, mass, 4., geometry, .25)
    error = float((hessian@direction-automatic).abs().max())
    require(error < 1e-10, 'Synthetic Hessian-vector replay')
    return dict(max_error=error, symmetry_error=float((hessian-hessian.T).abs().max()))


def test_class_and_bias_geometry():
    x, y, mass, theta, geometry = synthetic()
    prepared = numeric.prepare_matrix(geometry, x.shape[1], .25)
    w = theta[:, :-1]
    common = torch.linspace(-.4, .6, x.shape[1], device=device(), dtype=torch.float64)[None, :]
    penalty = numeric.geometry_value(w, prepared, .25)
    shifted = numeric.geometry_value(w+common, prepared, .25)
    require(abs(float(penalty-shifted)) < 1e-12, 'Geometry common class shift')
    h0 = numeric.hessian(theta, x, mass, 4.)
    h1 = numeric.hessian(theta, x, mass, 4., geometry, .25)
    size = 6*x.shape[1]
    require(torch.equal(h0[size:, :], h1[size:, :]) and torch.equal(h0[:, size:], h1[:, size:]), 'Geometry penalizes bias')
    return dict(class_shift_error=abs(float(penalty-shifted)), bias_hessian_equal=True)


def test_preconditioned_chain():
    x, y, mass, theta, geometry = synthetic()
    d = x.shape[1]
    a = torch.cat([x, torch.ones((len(x), 1), device=device(), dtype=torch.float64)], 1)
    h = a.T@(a*mass[:, None])/6+torch.diag(torch.cat([
        torch.full((d,), .005, device=device(), dtype=torch.float64),
        torch.zeros(1, device=device(), dtype=torch.float64)]))
    h[:d, :d] += .1*geometry['matrix']
    l = torch.linalg.cholesky(h)
    u = (theta@l).detach().requires_grad_()
    decoded = torch.linalg.solve_triangular(l.T, u.T, upper=True).T
    value = objective(decoded, x, y, mass, 4., geometry, .25)
    gu = torch.autograd.grad(value, u)[0]
    _, g, _ = numeric.audit(theta, x, y, mass, 4., geometry, .25)
    error = float((gu@l.T-g).abs().max())
    require(error < 1e-10, 'Synthetic reversible original gradient chain')
    return dict(max_error=error)


def test_zero_matrix_and_bad_geometry():
    x, y, mass, theta, geometry = synthetic()
    d = x.shape[1]
    zero = dict(matrix=torch.zeros((d, d), device=device(), dtype=torch.float64),
                factor=torch.zeros((d, 0), device=device(), dtype=torch.float64))
    a, ga, _ = numeric.audit(theta, x, y, mass, 4.)
    b, gb, _ = numeric.audit(theta, x, y, mass, 4., zero, .25)
    require(torch.equal(a, b) and torch.equal(ga, gb), 'Zero matrix not same original target')
    rejected = 0
    for bad, strength in [(None, .25), (geometry, -.1),
                          (dict(matrix=geometry['matrix'], factor=geometry['factor']*2), .25)]:
        try:
            numeric.prepare_matrix(bad, d, strength)
        except RuntimeError:
            rejected += 1
    require(rejected == 3, 'Invalid geometry not rejected')
    return dict(zero_objective_equal=True, zero_gradient_equal=True, bad_cases_rejected=rejected)


def run():
    require(torch.cuda.is_available(), 'Synthetic numeric tests require CUDA')
    results = []
    for test in [test_basis, test_legacy_zero_exact, test_gradient_and_finite_difference,
                 test_hessian_vector, test_class_and_bias_geometry,
                 test_preconditioned_chain, test_zero_matrix_and_bad_geometry]:
        result = test()
        results.append(dict(test=test.__name__, passed=True, **result))
    return dict(device=str(device()), dtype='float64', test_count=len(results),
                all_passed=True, synthetic_only=True, results=results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
