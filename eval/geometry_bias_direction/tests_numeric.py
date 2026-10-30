"""Synthetic-only GBD1 convex-gradient, geometry and restricted-KKT tests."""
from common import *
import lowdim


def _relative(left, right, message):
    error = float((left-right).abs().max())
    scale = max(1., float(left.abs().max()), float(right.abs().max()))
    require(error <= 1e-10*scale, message)
    return error


def _numpy_audit(params, fixed, design, y, mass, regularization):
    v, f, d, ys, w, r = [a.detach().cpu().numpy() for a in
                          (params, fixed, design, y, mass, regularization)]
    logits = f+np.einsum('ncj,j->nc', d, v)
    maximum = logits.max(1, keepdims=True)
    logp = logits-maximum-np.log(np.exp(logits-maximum).sum(1, keepdims=True))
    p = np.exp(logp)
    value = -(w*logp[np.arange(len(ys)), ys]).sum()+.5*(r*v*v).sum()
    e = (p-np.eye(6)[ys])*w[:, None]
    gradient = np.einsum('nc,ncj->j', e, d)+r*v
    md = np.einsum('nc,ncj->nj', p, d)
    centered = d-md[:, None]
    hessian = np.einsum('n,nc,ncj,nck->jk', w, p, centered, centered)+np.diag(r)
    actual, ag, ah, _ = lowdim.objective_and_derivatives(params, fixed, design, y, mass, regularization)
    require(abs(float(actual)-float(value)) < 1e-10, 'GBD1 NumPy original objective')
    ge = _relative(ag, tensor(gradient), 'GBD1 NumPy gradient')
    he = _relative(ah, tensor(hessian), 'GBD1 NumPy Hessian')
    return dict(objective_error=abs(float(actual)-float(value)), gradient_error=ge, hessian_error=he)


def run():
    guard()
    g = torch.Generator(device=device()).manual_seed(20261024)
    rand = lambda shape: torch.randn(shape, generator=g, device=device(), dtype=torch.float64)
    n, d = 36, 5
    y = torch.arange(6, device=device(), dtype=torch.long).repeat_interleave(6)
    mass = torch.full((n,), 1/n, device=device(), dtype=torch.float64)
    Q = lowdim.basis()
    projector = torch.eye(6, device=device(), dtype=torch.float64)-torch.ones((6, 6), device=device(), dtype=torch.float64)/6
    basis_error = _relative(Q@Q.T, projector, 'GBD1 class gauge')
    means = rand((6, d)); x = means[y]+.1*rand((n, d))
    W = means-means.mean(0)
    b0 = -.5*W.square().sum(1); b0 = b0-b0.mean()
    fixed = x@W.T+b0
    design = Q[None].expand(n, -1, -1)
    params = .2*rand((5,))
    reg = torch.zeros_like(params)
    analytic = lowdim.independent_audit(params, fixed, design, y, mass, reg)
    numpy = _numpy_audit(params, fixed, design, y, mass, reg)
    bias, blog = lowdim.fit_bias(fixed, y, mass, dict(test='synthetic-B5'))
    z = fixed+bias['beta']
    bias_quality = float(((mass[:, None]*z.softmax(1)).sum(0)-1/6).abs().max())
    require(bias_quality <= 1e-5, 'GBD1 fitted bias prediction mass')

    # B1 is restricted: a six-bias gradient need not vanish at its optimum.
    vector = tensor([2/3, -1/3, -1/3, 2/3, -1/3, -1/3])
    offsets = tensor([3., -1., 1., -2., 2., -3.])
    q1 = offsets[None].expand(n, -1)
    group, glog = lowdim.fit_bias(q1, y, mass, dict(test='synthetic-B1'), vector=vector)
    shifted = q1+group['beta']
    require(glog['acceptance_residual'] <= 1e-5, 'GBD1 B1 scalar convergence')
    require(glog['original_bias_gradient_max'] > 1e-5,
            'GBD1 B1 test must distinguish restricted and full-bias gradients')
    for i, j in ((0, 3), (1, 2), (2, 4), (4, 5)):
        _relative(shifted[:, i]-shifted[:, j], q1[:, i]-q1[:, j], 'GBD1 B1 within-group margin')
    _relative((shifted[:, 0]-shifted[:, 1])-(q1[:, 0]-q1[:, 1]),
              torch.full((n,), group['group_shift'], device=device(), dtype=torch.float64),
              'GBD1 B1 group margin shift')

    sb, slog = lowdim.fit_scale(x, y, mass, W, b0, bias['beta'], 4., dict(test='synthetic-SB6-interior'))
    require(sb['a'] > 0 and not slog['amplitude_boundary'], 'GBD1 synthetic interior SB6')
    reverse = -W
    rb = torch.zeros(6, device=device(), dtype=torch.float64)
    wrong = x@reverse.T
    wb, _ = lowdim.fit_bias(wrong, y, mass, dict(test='synthetic-reverse-B5'))
    boundary, boundary_log = lowdim.fit_scale(x, y, mass, reverse, rb, wb['beta'], 4., dict(test='synthetic-SB6-boundary'))
    require(boundary['a'] == 0 and boundary_log['amplitude_boundary']
            and boundary_log['amplitude_gradient'] >= -1e-5,
            'GBD1 synthetic exact boundary SB6 KKT')
    zero = torch.zeros_like(W)
    empty, empty_log = lowdim.fit_scale(x, y, mass, zero, rb, rb, 4., dict(test='synthetic-SB6-zero-W0'))
    require(empty['a'] == 0 and not empty_log['amplitude_identifiable'], 'GBD1 zero-W0 canonical amplitude')

    # A small positive a does not qualify merely because its projected residual
    # is small; the original interior derivative must also pass.
    fake = tensor([1e-6, 0, 0, 0, 0, 0])
    fake_gradient = tensor([100., 0, 0, 0, 0, 0])
    passed, _ = lowdim._gate(fake, fake_gradient, dict(bias_gradient=rb), 'SB6')
    require(not passed, 'GBD1 small-positive amplitude false KKT acceptance')

    # Saturated class offsets are legal, not clipped or bias-limited.
    extreme = fixed+tensor([1000., -700., 300., -200., 800., -1200.])[None]
    eb, elog = lowdim.fit_bias(extreme, y, mass, dict(test='synthetic-extreme-offset-B5'))
    require(elog['original_bias_gradient_max'] <= 1e-5
            and float(eb['beta'].abs().max()) > 100, 'GBD1 extreme bias recovery without clipping')

    # SPD geometry and trace matching use the inverse trace, not inverse mean.
    matrix = rand((d, d)); sigma = matrix@matrix.T+.5*torch.eye(d, device=device(), dtype=torch.float64)
    L = torch.linalg.cholesky(sigma)
    inverse_factor = torch.linalg.solve_triangular(L, torch.eye(d, device=device(), dtype=torch.float64), upper=False)
    kappa = inverse_factor.square().sum()/d
    direct_inverse = torch.linalg.solve(sigma, torch.eye(d, device=device(), dtype=torch.float64))
    trace_error = abs(float(kappa)-float(direct_inverse.trace()/d))
    require(trace_error <= 1e-10, 'GBD1 trace-matched E metric')
    white_x = torch.linalg.solve_triangular(L, x.T, upper=False).T
    white_m = torch.linalg.solve_triangular(L, means.T, upper=False).T
    log_prior = math.log(1/6)
    distance = -.5*(white_x[:, None]-white_m[None]).square().sum(-1)+log_prior
    weights = torch.linalg.solve(sigma, means.T).T
    affine = x@weights.T-.5*(means*weights).sum(1)+log_prior
    gauge_error = _relative(distance+.5*white_x.square().sum(1, keepdim=True), affine,
                            'GBD1 ONE common query term')
    translation = rand((d,))
    shifted_x = torch.linalg.solve_triangular(L, (x+translation).T, upper=False).T
    shifted_m = torch.linalg.solve_triangular(L, (means+translation).T, upper=False).T
    moved = -.5*(shifted_x[:, None]-shifted_m[None]).square().sum(-1)+log_prior
    translation_error = _relative(distance.softmax(1), moved.softmax(1), 'GBD1 common translation probability')
    return dict(passed=True, dataset_reads=0, model_reads=0, classifier_real_fits=0,
                CUDA=True, dtype='float64', synthetic_fits=7, basis_error=basis_error,
                analytic_audit=analytic, numpy_audit=numpy, bias_mass_error=bias_quality,
                B5_updates=blog['accepted_updates'], B1_updates=glog['accepted_updates'],
                SB6_interior_a=sb['a'], SB6_boundary_a=boundary['a'],
                SB6_boundary_gradient=boundary_log['amplitude_gradient'],
                extreme_B5_updates=elog['accepted_updates'],
                trace_match_error=trace_error, ONE_gauge_error=gauge_error,
                translation_probability_error=translation_error,
                tests=['bias-gradient-Hessian-autodiff-NumPy', 'B1-restricted-only',
                       'B1-intragroup-margin', 'B5-class-mass', 'SB6-interior',
                       'SB6-exact-boundary', 'SB6-zero-W0', 'SB6-no-near-boundary-false-pass',
                       'extreme-offset-unbounded-bias', 'E-inverse-trace', 'ONE-query-term',
                       'common-translation'])
