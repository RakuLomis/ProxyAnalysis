"""Exact solution feedback for a weighted, fixed hard-view Z167 bank."""

from dataclasses import dataclass
import math
from time import perf_counter
from typing import Callable

import torch
import torch.nn.functional as F


LAMBDA = .0025
FINE_GRADIENT_MAX = 1e-10
MAX_POLISH_STEPS = 3
LINEAR_RESIDUAL_MAX = 1e-10
MIXED_REPLAY_MAX = 1e-10
DIFFERENCE_STEPS = (1e-3, 3e-4)
DIFFERENCE_ATOL = 5e-7
DIFFERENCE_RTOL = 2e-3
SIGNAL_FLOOR = 1e-8


@dataclass(frozen=True)
class RoleRisk:
    """One sealed training design, one held-post risk, one differentiable mass rule."""

    x: torch.Tensor
    y: torch.Tensor
    mass_fn: Callable[[torch.Tensor], torch.Tensor]
    query_x: torch.Tensor
    query_y: torch.Tensor
    query_mass: torch.Tensor


@dataclass(frozen=True)
class Evaluation:
    value: float
    gradient: torch.Tensor | None
    state: dict
    audit: dict


def _require(condition, message):
    if not bool(condition):
        raise RuntimeError('HTG1 feedback: ' + message)


def _validate(role, eta, synthetic):
    x, y, qx, qy, qm = role.x, role.y, role.query_x, role.query_y, role.query_mass
    _require(eta.ndim == 1 and len(eta) > 0 and torch.isfinite(eta).all()
             and (x.is_cuda or synthetic), 'a finite gate vector and CUDA64 production')
    _require(x.ndim == qx.ndim == 2 and x.shape[1] == qx.shape[1] == 167
             and len(x) > 0 and len(qx) > 0 and y.shape == (len(x),)
             and qy.shape == qm.shape == (len(qx),), 'fixed Z167 and aligned six-class labels')
    _require(all(a.device == x.device for a in (y, qx, qy, qm, eta))
             and x.dtype == qx.dtype == qm.dtype == eta.dtype == torch.float64
             and y.dtype == qy.dtype == torch.long, 'shared device and original numerical coordinates')
    _require(not any(a.requires_grad for a in (x, qx, qm))
             and torch.isfinite(qx).all() and torch.isfinite(qm).all()
             and (qm > 0).all() and abs(float(qm.sum())-1.) < 1e-12
             and ((0 <= qy) & (qy < 6)).all() and qy.unique().numel() == 6,
             'held query fixed, six businesses and unit risk mass')


def _raw_risk(state, role, mass):
    logits = role.x @ state['weight'].T + state['bias']
    return mass @ F.cross_entropy(logits, role.y, reduction='none') + LAMBDA*state['weight'].square().sum()


def _held_risk(state, role):
    logits = role.query_x @ state['weight'].T + state['bias']
    return role.query_mass @ F.cross_entropy(logits, role.query_y, reduction='none')


def _reduced(raw, q):
    return torch.cat((raw[:, :-1].reshape(-1), q.T @ raw[:, -1]))


def _solve(hessian, rhs):
    factor, info = torch.linalg.cholesky_ex(hessian)
    _require(int(info) == 0, 'reduced Hessian is not positive definite')
    answer = torch.cholesky_solve(rhs[:, None], factor).flatten()
    residual = (hessian @ answer-rhs).norm()
    norm = rhs.norm()
    ratio = float(residual/norm) if float(norm) else float(residual)
    _require(torch.isfinite(answer).all() and ratio <= LINEAR_RESIDUAL_MAX,
             'Hessian system failed its relative residual gate')
    return answer, ratio


def _polish(state, role, mass, features, head, q, guard, synthetic):
    """Refine only the same registered CE+L2 optimum for stable differencing."""
    steps = []
    for index in range(MAX_POLISH_STEPS+1):
        guard()
        value, raw, audit = head.audit_details(state, role.x, role.y, mass, features, LAMBDA,
                                              synthetic=synthetic)
        if audit['max_gradient'] <= FINE_GRADIENT_MAX:
            return state, audit, steps
        _require(index < MAX_POLISH_STEPS, 'fine original-coordinate stationarity gate failed')
        hessian = head.reduced_hessian(state, role.x, role.y, mass, features, LAMBDA, synthetic=synthetic)
        update, residual = _solve(hessian, -_reduced(raw, q))
        expected = float(_reduced(raw, q) @ update)
        _require(math.isfinite(expected) and expected < 0., 'invalid Newton polish direction')
        candidate = dict(state, weight=state['weight']+update[:-5].reshape_as(state['weight']),
                         bias=state['bias']+q @ update[-5:])
        new_value = float(_raw_risk(candidate, role, mass))
        _require(math.isfinite(new_value) and new_value <= float(value)+1e-12,
                 'same-objective full Newton polish did not descend')
        steps.append(dict(gradient=audit['max_gradient'], objective=float(value), objective_after=new_value,
                          linear_residual=residual))
        state = candidate
    raise RuntimeError('HTG1 feedback: unreachable refinement state')


def _task_gradient(role, eta, mass, state, features, head, q, synthetic, check_mixed):
    q_logits = role.query_x @ state['weight'].T + state['bias']
    q_error = (q_logits.softmax(1) - F.one_hot(role.query_y, 6)) * role.query_mass[:, None]
    rhs = _reduced(torch.cat((q_error.T @ role.query_x, q_error.sum(0)[:, None]), 1), q)
    hessian = head.reduced_hessian(state, role.x, role.y, mass.detach(), features, LAMBDA,
                                  synthetic=synthetic)
    adjoint, linear_residual = _solve(hessian, rhs)
    vw, vb = adjoint[:-5].reshape_as(state['weight']), q @ adjoint[-5:]
    logits = role.x @ state['weight'].T + state['bias']
    row_error = logits.softmax(1) - F.one_hot(role.y, 6)
    row_vjp = (row_error * (role.x @ vw.T + vb)).sum(1)
    gradient = -torch.autograd.grad(mass @ row_vjp.detach(), eta, retain_graph=check_mixed)[0]
    _require(torch.isfinite(gradient).all(), 'nonfinite implicit gradient')
    mixed_error = None
    if check_mixed:
        weights = state['weight'].detach().requires_grad_()
        bias = state['bias'].detach().requires_grad_()
        loss = mass @ F.cross_entropy(role.x @ weights.T + bias, role.y, reduction='none')
        partial_w, partial_b = torch.autograd.grad(loss, (weights, bias), create_graph=True)
        independent = -torch.autograd.grad((partial_w*vw).sum() + partial_b @ vb, eta)[0]
        mixed_error = float((gradient-independent).abs().max())
        _require(mixed_error <= MIXED_REPLAY_MAX, 'analytic and independent AD mixed VJP disagree')
    return gradient.detach(), dict(hessian_size=len(rhs), linear_residual=linear_residual,
                                   mixed_replay_error=mixed_error, gradient_norm=float(gradient.norm()))


def evaluate(role, eta, head, *, gradient=True, guard=None, initial=None, synthetic=False,
             check_mixed=True):
    """Compute held-post CE and its implicit derivative at a fully fitted LR."""
    started = perf_counter()
    guard = guard or (lambda: None)
    _validate(role, eta, synthetic)
    with torch.enable_grad():
        eta = eta.detach().clone().requires_grad_(gradient)
        mass = role.mass_fn(eta)
    _require(not gradient or mass.requires_grad, 'gate has no differentiable mass path')
    _require(head.LAMBDA_X == LAMBDA, 'original weight penalty changed')
    features = role.x.new_empty((len(role.x), 0))
    state, solver = head.fit(role.x, role.y, mass.detach(), features, LAMBDA, guard=guard,
                             initial=initial, synthetic=synthetic)
    q = head.contrast_basis(role.x)
    state, audit, polish = _polish(state, role, mass.detach(), features, head, q, guard, synthetic)
    value = float(_held_risk(state, role))
    _require(math.isfinite(value), 'nonfinite held-post risk')
    implicit, derivative = None, None
    if gradient:
        guard()
        with torch.enable_grad():
            implicit, derivative = _task_gradient(role, eta, mass, state, features, head, q,
                                                  synthetic, check_mixed)
    return Evaluation(value, implicit, state, dict(audit, passed=True, held_risk=value, solver=solver,
                                                    polish=polish, derivative=derivative,
                                                    seconds=perf_counter()-started))


def evaluate_group(roles, eta, head, *, gradient=True, guard=None, initial=None, synthetic=False,
                   check_mixed=False):
    """Apply one gate to several fixed roles and average their held risks equally."""
    roles = tuple(roles)
    _require(roles and (initial is None or len(initial) == len(roles)), 'nonempty group and aligned starts')
    rows = [evaluate(role, eta, head, gradient=gradient, guard=guard,
                     initial=None if initial is None else initial[i], synthetic=synthetic,
                     check_mixed=check_mixed) for i, role in enumerate(roles)]
    mean = sum(row.value for row in rows)/len(rows)
    derivative = torch.stack([row.gradient for row in rows]).mean(0) if gradient else None
    return mean, derivative, rows


def finite_difference(role, eta, direction, head, *, steps=DIFFERENCE_STEPS, guard=None,
                      initial=None, synthetic=False, center=None):
    """Independently re-fit both signed perturbations for each preregistered step."""
    _require(direction.shape == eta.shape and direction.device == eta.device and direction.dtype == eta.dtype
             and torch.isfinite(direction).all() and float(direction.norm()) > 0., 'valid difference direction')
    direction = direction.detach()/direction.norm()
    _require(len(steps) == 2 and all(math.isfinite(h) and h > 0 for h in steps)
             and steps[0] > steps[1], 'two decreasing finite-difference scales')
    if center is None:
        center = evaluate(role, eta, head, guard=guard, initial=initial, synthetic=synthetic)
    _require(center.gradient is not None, 'center derivative required')
    expected = float(center.gradient @ direction)
    rows = []
    for step in steps:
        plus, minus = (evaluate(role, eta+sign*step*direction, head, gradient=False, guard=guard,
                                initial=initial, synthetic=synthetic) for sign in (1., -1.))
        numerical = (plus.value-minus.value)/(2*step)
        error = abs(numerical-expected)
        tolerance = DIFFERENCE_ATOL + DIFFERENCE_RTOL*max(abs(numerical), abs(expected))
        rows.append(dict(step=step, plus=plus.value, minus=minus.value, numerical=numerical,
                         error=error, tolerance=tolerance, passed=error <= tolerance,
                         informative=max(abs(numerical), abs(expected)) >= SIGNAL_FLOOR,
                         plus_audit=plus.audit, minus_audit=minus.audit))
    return dict(passed=all(row['passed'] for row in rows), informative=all(row['informative'] for row in rows),
                derivative=expected, direction=direction.tolist(), rows=rows, center_audit=center.audit)
