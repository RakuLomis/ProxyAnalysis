"""Bounded HTG1 policy optimization for one sealed six-task META group."""

from dataclasses import dataclass
import math

import torch

from . import feedback, material


SHRINKAGE = .01
PHYSICAL_GROWTH = .05
UPDATE_LIMIT = 3
STEP_LENGTHS = (.5, .25)
ARMIJO = 1e-4
PHYSICAL_MIN_DROP = 1e-9
TASK_MIN_DROP = 1e-6
SIGNAL_FLOOR = 1e-12


@dataclass(frozen=True)
class Scope:
    risk: feedback.RoleRisk
    energy: material.EnergyTerms
    base: torch.Tensor
    features: torch.Tensor


@dataclass(frozen=True)
class Policy:
    physical_eta: torch.Tensor
    task_eta: torch.Tensor
    audit: dict


def from_prepared(preparation, query, arm):
    """Build a numerical role from already admitted META and physical inputs."""
    from .pilot_tasks import task_risk

    base, features = preparation['physical_gates'][arm]
    return Scope(task_risk(preparation, query, arm), preparation['physical_terms'][arm], base, features)


def _require(condition, message):
    if not bool(condition):
        raise RuntimeError('HTG1 policy: ' + message)


def _physical(scopes, eta):
    return torch.stack([material.physical_score(scope.energy,
                        material.gate_probabilities(scope.base, scope.features, eta))
                        for scope in scopes]).mean()


def _physical_objective(scopes, eta):
    score = _physical(scopes, eta)
    return score + SHRINKAGE*eta.square().sum(), score


def _step_direction(gradient):
    norm = float(gradient.norm())
    _require(math.isfinite(norm), 'finite policy descent direction')
    return gradient/norm if norm > SIGNAL_FLOOR else None, norm


def _descends(current, candidate, step, norm, min_drop):
    return candidate <= current - max(ARMIJO*step*norm, min_drop)


def _fit_physical(scopes, zero, guard):
    eta = zero
    trace = []
    stop = 'update_limit'
    initial = float(_physical(scopes, zero))
    for index in range(UPDATE_LIMIT):
        guard()
        with torch.enable_grad():
            parameter = eta.detach().requires_grad_()
            loss, score = _physical_objective(scopes, parameter)
            gradient = torch.autograd.grad(loss, parameter)[0].detach()
        current = float(loss.detach())
        direction, norm = _step_direction(gradient)
        entry = dict(update=index+1, objective=current, physical_score=float(score.detach()),
                     gradient_norm=norm, proposals=[])
        trace.append(entry)
        if direction is None:
            stop = 'physical_gradient_below_floor'
            break
        for step in STEP_LENGTHS:
            guard()
            candidate = eta-step*direction
            candidate_loss, candidate_score = _physical_objective(scopes, candidate)
            value, physical = float(candidate_loss), float(candidate_score)
            _require(math.isfinite(value) and math.isfinite(physical), 'finite physical objective')
            accepted = _descends(current, value, step, norm, PHYSICAL_MIN_DROP)
            entry['proposals'].append(dict(step=step, objective=value, physical_score=physical,
                                           accepted=accepted))
            if accepted:
                eta = candidate
                break
        else:
            stop = 'no_accepted_physical_update'
            break
    terminal = float(_physical(scopes, eta))
    _require(math.isfinite(initial) and math.isfinite(terminal) and terminal >= 0.,
             'nonnegative finite exact hard energy score')
    audit = dict(initial_score=initial, final_score=terminal, stop=stop,
                 accepted_updates=sum(p['accepted'] for row in trace for p in row['proposals']),
                 trace=trace)
    return eta, audit


def _current_derivative(scopes, eta, solved, head, guard, synthetic):
    """Differentiate an accepted solution on its identical fixed design and masses."""
    results, audits = [], []
    for scope, point in zip(scopes, solved, strict=True):
        guard()
        role = scope.risk
        with torch.enable_grad():
            parameter = eta.detach().requires_grad_()
            mass = role.mass_fn(parameter)
            features = role.x.new_empty((len(role.x), 0))
            q = head.contrast_basis(role.x)
            derivative, details = feedback._task_gradient(role, parameter, mass, point.state,
                                                           features, head, q, synthetic, False)
        results.append(derivative)
        audits.append(details)
    return torch.stack(results).mean(0), audits


def _task_objective(value, eta, physical_eta):
    return value + SHRINKAGE*float((eta-physical_eta).square().sum())


def _fit_task(scopes, physical_eta, physical_audit, head, guard, synthetic):
    eta = physical_eta
    physical = physical_audit['final_score']
    ceiling = physical*(1.+PHYSICAL_GROWTH)
    roles = [scope.risk for scope in scopes]
    value, _, points = feedback.evaluate_group(roles, eta, head, gradient=False, guard=guard,
                                                synthetic=synthetic)
    initial = value
    current = _task_objective(value, eta, physical_eta)
    lr_points = 1
    endpoints = [dict(kind='physical_start', task_risk=value, objective=current, physical_score=physical,
                      roles=[point.audit for point in points])]
    trace, stop = [], 'update_limit'
    for index in range(UPDATE_LIMIT):
        guard()
        derivative, audits = _current_derivative(scopes, eta, points, head, guard, synthetic)
        derivative += 2*SHRINKAGE*(eta-physical_eta)
        direction, norm = _step_direction(derivative)
        entry = dict(update=index+1, objective=current, task_risk=value, physical_score=physical,
                     gradient_norm=norm, derivatives=audits, proposals=[])
        trace.append(entry)
        if direction is None:
            stop = 'task_gradient_below_floor'
            break
        for step in STEP_LENGTHS:
            guard()
            candidate = eta-step*direction
            candidate_physical = float(_physical(scopes, candidate))
            _require(math.isfinite(candidate_physical) and candidate_physical >= 0.,
                     'finite nonnegative candidate energy score')
            proposal = dict(step=step, physical_score=candidate_physical, accepted=False)
            entry['proposals'].append(proposal)
            if candidate_physical > ceiling:
                proposal.update(reason='physical_guard', solved=False)
                continue
            candidate_risk, _, fits = feedback.evaluate_group(
                roles, candidate, head, gradient=False, guard=guard,
                initial=[point.state for point in points], synthetic=synthetic)
            lr_points += 1
            objective = _task_objective(candidate_risk, candidate, physical_eta)
            accepted = _descends(current, objective, step, norm, TASK_MIN_DROP)
            endpoints.append(dict(kind='trial', task_risk=candidate_risk, objective=objective,
                                  physical_score=candidate_physical, roles=[fit.audit for fit in fits]))
            proposal.update(task_risk=candidate_risk, objective=objective, solved=True, accepted=accepted,
                            reason='accepted' if accepted else 'insufficient_task_descent')
            if accepted:
                eta, points, value = candidate, fits, candidate_risk
                current, physical = objective, candidate_physical
                break
        else:
            stop = 'no_accepted_task_update'
            break
    accepted = sum(p['accepted'] for row in trace for p in row['proposals'])
    _require(lr_points <= 1+UPDATE_LIMIT*len(STEP_LENGTHS) and len(endpoints) == lr_points
             and accepted <= UPDATE_LIMIT and physical <= ceiling,
             'registered finite budget and original hard physical guard')
    _require(accepted > 0 or torch.equal(eta, physical_eta), 'zero accepted steps use exact Phys policy')
    return eta, dict(initial_task_risk=initial, final_task_risk=value, final_objective=current,
                     physical_ceiling=ceiling, final_physical_score=physical, stop=stop,
                     accepted_updates=accepted, exact_physical_fallback=accepted == 0,
                     lr_points=lr_points, lr_fits=len(roles)*lr_points,
                     adjoint_solves=len(roles)*len(trace), endpoints=endpoints, trace=trace)


def fit_policy(scopes, head, *, guard=None, synthetic=False):
    """Fit Phys and Task in order, with no I/O and identical support per arm."""
    scopes = tuple(scopes)
    _require(scopes and (synthetic or len(scopes) == 6), 'six legal META scopes per production group')
    guard = guard or (lambda: None)
    zero = scopes[0].base.new_zeros(material.PARAMETERS)
    physical, physical_audit = _fit_physical(scopes, zero, guard)
    task, task_audit = _fit_task(scopes, physical, physical_audit, head, guard, synthetic)
    probabilities = [material.gate_probabilities(scope.base, scope.features, task) for scope in scopes]
    baseline = [material.gate_probabilities(scope.base, scope.features, physical) for scope in scopes]
    max_shift = max(float((after-before).abs().max()) for after, before in zip(probabilities, baseline))
    return Policy(physical.detach(), task.detach(), dict(passed=True, scopes=len(scopes),
                  finite_updates=True, physical=physical_audit, task=task_audit,
                  max_physical_panel_probability_shift=max_shift,
                  policy=dict(shrinkage=SHRINKAGE, growth=PHYSICAL_GROWTH, max_updates=UPDATE_LIMIT,
                              steps=list(STEP_LENGTHS), armijo=ARMIJO, physical_min_drop=PHYSICAL_MIN_DROP,
                              task_min_drop=TASK_MIN_DROP, signal_floor=SIGNAL_FLOOR)))
