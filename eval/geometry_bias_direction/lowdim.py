"""GBD1 finite CUDA64 convex B1/B5/SB6 solvers in their original coordinates.

No dataset loading, fitted scale, extra regularizer, bias bound, logit clip,
or test-driven parameter selection occurs here.  Damping changes only a Newton
direction.  Scientific values and acceptance always use the undamped target.
"""
from common import *


POLICY = dict(accepted_updates=128, function_evaluations=2000,
              armijo_candidates=25, armijo_constant=1e-4,
              damping_ratios=[0., 1e-12, 1e-10, 1e-8, 1e-6],
              original_gradient_max=1e-5, objective_replay_tolerance=1e-10,
              gradient_replay_tolerance=1e-10, hessian_relative_tolerance=1e-10)


def basis():
    """The existing six-class, five-contrast Helmert basis."""
    q = torch.zeros((6, 5), device=device(), dtype=torch.float64)
    for j in range(5):
        den = math.sqrt((j+1)*(j+2))
        q[:j+1, j] = 1/den
        q[j+1, j] = -(j+1)/den
    return q


def _training(fixed, y, mass):
    require(torch.is_tensor(fixed) and fixed.is_cuda and fixed.dtype == torch.float64
            and fixed.ndim == 2 and fixed.shape[1] == 6
            and bool(torch.isfinite(fixed).all()), 'GBD1 finite CUDA64 fixed scores')
    require(torch.is_tensor(y) and y.device == fixed.device and y.dtype == torch.long
            and y.shape == (len(fixed),) and bool(((y >= 0)&(y < 6)).all()),
            'GBD1 low-dimensional training labels')
    require(torch.is_tensor(mass) and mass.device == fixed.device
            and mass.dtype == torch.float64 and mass.shape == (len(fixed),)
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and abs(float(mass.sum())-1) <= 1e-12, 'GBD1 lowdim row mass')
    class_mass = F.one_hot(y, 6).to(mass.dtype).T@mass
    require(float((class_mass-1/6).abs().max()) <= 1e-12,
            'GBD1 lowdim class mass must equal one sixth')


def _logits(params, fixed, design):
    return fixed+torch.einsum('ncj,j->nc', design, params)


def _value(params, fixed, design, y, mass, regularization):
    z = _logits(params, fixed, design)
    ce = (mass*(z.logsumexp(1)-z.gather(1, y[:, None]).squeeze(1))).sum()
    l2 = .5*(regularization*params.square()).sum()
    value = ce+l2
    require(bool(torch.isfinite(value)), 'GBD1 lowdim nonfinite original objective')
    return value


def objective_and_derivatives(params, fixed, design, y, mass, regularization=None):
    """Original affine-logit CE, gradient and Hessian; no transformed L2.

    ``design[n,c,j]`` is the fixed derivative of logit c with respect to
    parameter j.  ``regularization[j]`` is the Hessian diagonal of an optional
    quadratic: the objective adds .5*sum(regularization*params**2).
    """
    if regularization is None:
        regularization = torch.zeros_like(params)
    z = _logits(params, fixed, design)
    ce = (mass*(z.logsumexp(1)-z.gather(1, y[:, None]).squeeze(1))).sum()
    l2 = .5*(regularization*params.square()).sum()
    p = z.softmax(1)
    err = (p-F.one_hot(y, 6))*mass[:, None]
    gradient = torch.einsum('nc,ncj->j', err, design)+regularization*params
    mean_design = torch.einsum('nc,ncj->nj', p, design)
    centered = design-mean_design[:, None, :]
    # Weighted centered outer products are the exact softmax covariance form,
    # avoiding subtraction of two large Gram matrices when p is saturated.
    hessian = torch.einsum('n,nc,ncj,nck->jk', mass, p, centered, centered)
    hessian = hessian+torch.diag(regularization)
    value = ce+l2
    require(bool(torch.isfinite(value)) and bool(torch.isfinite(gradient).all())
            and bool(torch.isfinite(hessian).all()), 'GBD1 nonfinite lowdim derivatives')
    details = dict(objective=float(value), CE=float(ce), L2=float(l2),
                   bias_gradient=err.sum(0).detach(),
                   predicted_class_mass=(mass[:, None]*p).sum(0).detach())
    return value.detach(), gradient.detach(), hessian.detach(), details


def independent_audit(params, fixed, design, y, mass, regularization=None):
    """Analytic derivatives versus an independent autodiff CE implementation."""
    if regularization is None:
        regularization = torch.zeros_like(params)
    value, gradient, hessian, details = objective_and_derivatives(
        params, fixed, design, y, mass, regularization)
    with torch.enable_grad():
        a = params.detach().clone().requires_grad_()
        def target(v):
            z = fixed+(design*v[None, None, :]).sum(2)
            return (mass*F.cross_entropy(z, y, reduction='none')).sum() \
                +.5*(regularization*v.square()).sum()
        ref = target(a)
        ag = torch.autograd.grad(ref, a)[0]
        ah = torch.autograd.functional.hessian(target, a)
    oe = abs(float(value)-float(ref.detach()))
    ge = float((gradient-ag).abs().max())
    he = float((hessian-ah).abs().max())
    hs = max(1., float(hessian.abs().max()), float(ah.abs().max()))
    require(oe < 1e-10 and ge < 1e-10 and he <= 1e-10*hs,
            'GBD1 original lowdim objective/gradient/Hessian replay')
    return dict(objective_replay_error=oe, gradient_replay_error=ge,
                hessian_absolute_error=he, hessian_scale=hs,
                hessian_relative_error=he/hs, **details)


def _gate(params, gradient, details, kind):
    threshold = POLICY['original_gradient_max']
    bg = float(details['bias_gradient'].abs().max())
    if kind == 'B1':
        scalar = abs(float(gradient[0]))
        return scalar <= threshold, dict(group_gradient=float(gradient[0]),
            acceptance_residual=scalar, original_bias_gradient_max=bg,
            acceptance_policy='B1-scalar-only-not-unconstrained-six-bias')
    if kind == 'B5':
        return bg <= threshold, dict(acceptance_residual=bg,
            original_bias_gradient_max=bg, acceptance_policy='B5-original-six-bias')
    amplitude, ga = float(params[0]), float(gradient[0])
    require(amplitude >= 0, 'GBD1 SB6 explicit amplitude feasibility')
    boundary = amplitude == 0.
    projected = abs(amplitude-max(0., amplitude-ga))
    kkt = max(0., -ga) if boundary else abs(ga)
    residual = max(bg, kkt, projected)
    return residual <= threshold, dict(amplitude=amplitude,
        amplitude_gradient=ga, amplitude_boundary=boundary,
        amplitude_projected_residual=projected, amplitude_KKT_residual=kkt,
        original_bias_gradient_max=bg, acceptance_residual=residual,
        acceptance_policy='SB6-original-interior-or-exact-boundary-KKT')


def _newton_direction(hessian, gradient, params, kind):
    scale = max(1., float(hessian.diagonal().abs().max()))
    symmetry = float((hessian-hessian.T).abs().max())
    require(symmetry <= 1e-10*scale, 'GBD1 lowdim Hessian symmetry')
    hessian = (hessian+hessian.T)/2
    attempts, candidates = [], []
    for ratio in POLICY['damping_ratios']:
        matrix = hessian+ratio*scale*torch.eye(len(params), device=params.device,
                                             dtype=params.dtype)
        chol, info = torch.linalg.cholesky_ex(matrix)
        attempt = dict(ratio=ratio, factor_info=int(info), chosen=False, qualified=False)
        attempts.append(attempt)
        if int(info):
            continue
        direction = -torch.cholesky_solve(gradient[:, None], chol).squeeze(1)
        active = kind == 'SB6' and float(params[0]+direction[0]) < 0
        if active:
            # Minimize the same Newton quadratic on the explicit a_new=0 face.
            direction[0] = -params[0]
            small = matrix[1:, 1:]
            bc, bi = torch.linalg.cholesky_ex(small)
            attempt['boundary_factor_info'] = int(bi)
            if int(bi):
                continue
            rhs = -gradient[1:]-matrix[1:, 0]*direction[0]
            direction[1:] = torch.cholesky_solve(rhs[:, None], bc).squeeze(1)
            residual_vector = matrix[1:]@direction+gradient[1:]
            residual = float(residual_vector.abs().max()
                             / torch.maximum(gradient[1:].abs().max(), rhs.abs().max()).clamp_min(1e-30))
        else:
            residual = float((matrix@direction+gradient).abs().max()
                             / gradient.abs().max().clamp_min(1e-30))
        gtd = float(gradient@direction)
        attempt.update(linear_residual=residual, gtd=gtd, active_amplitude_face=active)
        if residual <= 1e-10 and gtd < 0 and bool(torch.isfinite(direction).all()):
            norm_squared = float(direction.square().sum())
            attempt.update(qualified=True, direction_norm_squared=norm_squared)
            candidates.append((norm_squared, len(attempts)-1, direction, gtd))
    if candidates:
        # All five registered damping candidates are assessed before choosing.
        # This changes only the descent direction, not the objective, accepted
        # parameter domain, line-search budget, or original-coordinate gates.
        _, index, direction, gtd = min(candidates, key=lambda row: (row[0], row[1]))
        attempts[index]['chosen'] = True
        return direction, gtd, attempts
    raise RuntimeError('GBD1 finite lowdim Newton direction policy exhausted: '+str(attempts))


def _optimize(initial, fixed, design, y, mass, regularization, kind, context):
    guard()
    started = time.perf_counter()
    params = initial.detach().clone()
    initial_audit = independent_audit(params, fixed, design, y, mass, regularization)
    initial_objective = float(initial_audit['objective'])
    evaluations, accepted = 0, 0
    trace = []
    while True:
        guard()
        require(evaluations < POLICY['function_evaluations'], 'GBD1 lowdim objective budget exhausted')
        value, gradient, hessian, detail = objective_and_derivatives(
            params, fixed, design, y, mass, regularization)
        evaluations += 1
        passed, gate = _gate(params, gradient, detail, kind)
        row = dict(update=accepted, function_evaluations=evaluations,
                   objective=detail['objective'], CE=detail['CE'], L2=detail['L2'], **gate)
        trace.append(row)
        if passed:
            final_audit = independent_audit(params, fixed, design, y, mass, regularization)
            require(float(value) <= initial_objective+1e-10,
                    'GBD1 converged lowdim objective exceeds embedded initialization')
            log = dict(context or {}, accepted=True, solver='GBD1-finite-analytic-Newton',
                       kind=kind, accepted_updates=accepted, function_evaluations=evaluations,
                       iterations=accepted, evals=evaluations,
                       max_gradient=gate['acceptance_residual'],
                       initial_objective=initial_objective, objective=float(value),
                       CE=detail['CE'], L2=detail['L2'], seconds=time.perf_counter()-started,
                       trace=trace, initial_audit=initial_audit, final_audit=final_audit,
                       predicted_class_mass=detail['predicted_class_mass'].cpu().tolist(),
                       original_bias_gradient=detail['bias_gradient'].cpu().tolist(),
                       device=str(params.device), dtype='float64', policy=dict(POLICY), **gate)
            return params, log
        require(accepted < POLICY['accepted_updates'], 'GBD1 lowdim accepted-update budget exhausted')
        direction, gtd, attempts = _newton_direction(hessian, gradient, params, kind)
        success = False
        for j in range(POLICY['armijo_candidates']):
            guard()
            require(evaluations < POLICY['function_evaluations'], 'GBD1 lowdim objective budget exhausted')
            step = .5**j
            candidate = params+step*direction
            if kind == 'SB6':
                require(float(candidate[0]) >= 0, 'GBD1 SB6 infeasible trial amplitude')
            if torch.equal(candidate, params):
                continue
            trial = _value(candidate, fixed, design, y, mass, regularization)
            evaluations += 1
            if float(trial) < float(value) and float(trial) <= float(value)+POLICY['armijo_constant']*step*gtd:
                params = candidate.detach()
                accepted += 1
                row.update(step=step, line_candidates=j+1, damping_attempts=attempts)
                success = True
                break
        require(success, 'GBD1 lowdim Armijo candidate budget exhausted')


def fit_bias(q, y, mass, context, vector=None):
    """B5 (vector=None) or B1 (the fixed six-vector) on unchanged row weights."""
    _training(q, y, mass)
    centered = q-q.mean(1, keepdim=True)
    if vector is None:
        contrast, kind = basis(), 'B5'
    else:
        require(torch.is_tensor(vector) and vector.device == q.device
                and vector.dtype == torch.float64 and vector.shape == (6,)
                and bool(torch.isfinite(vector).all())
                and abs(float(vector.sum())) <= 1e-12,
                'GBD1 B1 vector must be finite zero-sum CUDA64')
        contrast, kind = vector[:, None], 'B1'
    design = contrast[None].expand(len(q), -1, -1)
    initial = torch.zeros(contrast.shape[1], device=q.device, dtype=q.dtype)
    params, log = _optimize(initial, centered, design, y, mass,
                            torch.zeros_like(initial), kind, context)
    beta = contrast@params
    require(abs(float(beta.sum())) <= 1e-10*max(1., float(beta.abs().max())),
            'GBD1 fitted beta zero-sum gauge')
    log.update(fixed_score_common_component_removed=True,
               beta=beta.cpu().tolist(), free_parameters=len(params))
    model = dict(beta=beta.detach())
    if vector is not None:
        model['group_shift'] = float(params[0])
    return model, log


def fit_scale(x, y, mass, W0, b0, beta, t, context):
    """SB6: jointly fit nonnegative amplitude and free five-contrast bias."""
    require(torch.is_tensor(x) and x.is_cuda and x.dtype == torch.float64
            and x.ndim == 2 and bool(torch.isfinite(x).all()), 'GBD1 SB6 original x')
    require(W0.shape == (6, x.shape[1]) and W0.device == x.device
            and W0.dtype == x.dtype and bool(torch.isfinite(W0).all()), 'GBD1 SB6 W0')
    require(float(W0.mean(0).abs().max()) <= 1e-10*max(1., float(W0.abs().max())),
            'GBD1 SB6 W0 must exclude the common class direction')
    for value in (b0, beta):
        require(value.shape == (6,) and value.device == x.device and value.dtype == x.dtype
                and bool(torch.isfinite(value).all())
                and abs(float(value.sum())) <= 1e-10*max(1., float(value.abs().max())),
                'GBD1 SB6 zero-sum CUDA64 bias initialization')
    require(float(t) in (0., .25, 1., 4.), 'GBD1 inherited regularization t')
    k = x@W0.T
    _training(k, y, mass)
    Q = basis()
    design = torch.cat([k[:, :, None], Q[None].expand(len(x), -1, -1)], 2)
    fixed = torch.zeros_like(k)
    initial_bias = b0+beta
    norm2 = W0.square().sum()
    initial_a = 0. if float(norm2) == 0. else 1.
    initial = torch.cat([tensor([initial_a]), Q.T@initial_bias])
    regularization = torch.zeros_like(initial)
    regularization[0] = .001*(1+float(t))*norm2
    params, log = _optimize(initial, fixed, design, y, mass, regularization,
                            'SB6', context)
    amplitude = float(params[0])
    bias = Q@params[1:]
    log.update(a=amplitude, W0_norm_squared=float(norm2), t=float(t),
               lambda_r=.0005*(1+float(t)), free_parameters=6,
               amplitude_identifiable=float(norm2) != 0.,
               initialization='a=1,b=b0+beta_B5;exact-zero-W0-uses-a=0')
    return dict(a=amplitude, bias=bias.detach()), log
