"""CUDA64 weighted multinomial LR for registered ProxyTracer post views."""

from numbers import Integral
from time import perf_counter

import torch
from torch.nn import functional as F


LAMBDA = .0025
GRADIENT_LIMIT = 1e-5
REPLAY_LIMIT = 1e-10
SOLVER = dict(max_iter=1024, max_eval=4096, history_size=30, tolerance_grad=1e-11,
              tolerance_change=1e-15, line_search_fn='strong_wolfe')


def _require(condition, message):
    if not bool(condition):
        raise RuntimeError('ProxyTracer stage1 LR: ' + message)


def _cuda64(x, message):
    _require(x.is_cuda and x.dtype == torch.float64 and torch.isfinite(x).all(), message)


def _basis(classes, like):
    """Helmert contrasts remove the shared class-score direction."""
    row = torch.arange(classes, device=like.device)[:, None]
    index = row[:-1].T
    denominator = ((index + 1) * (index + 2)).to(like.dtype).sqrt()
    return ((row <= index).to(like.dtype) - (row == index + 1) * (index + 1)) / denominator


def _audit(x, y, mass, weight, bias):
    logits = x @ weight.T + bias
    actual = (mass * (logits.logsumexp(1) - logits.gather(1, y[:, None]).squeeze(1))).sum()
    penalty = LAMBDA * weight.square().sum()
    residual = (logits.softmax(1) - F.one_hot(y, len(bias))) * mass[:, None]
    grad_w = residual.T @ x + 2 * LAMBDA * weight
    grad_b = residual.sum(0)
    with torch.enable_grad():
        w = weight.detach().clone().requires_grad_()
        b = bias.detach().clone().requires_grad_()
        replay = (mass * F.cross_entropy(x @ w.T + b, y, reduction='none')).sum()
        replay = replay + LAMBDA * w.square().sum()
        w_replay, b_replay = torch.autograd.grad(replay, (w, b))
    return dict(objective=float(actual + penalty), data_CE=float(actual), regularization=float(penalty),
                max_gradient=max(float(grad_w.abs().max()), float(grad_b.abs().max())),
                objective_replay_error=abs(float(actual + penalty) - float(replay.detach())),
                gradient_replay_error=max(float((grad_w - w_replay).abs().max()),
                                          float((grad_b - b_replay).abs().max())))


def fit(x, y, mass, classes):
    """Fit a post-only classifier. Inputs are training rows in raw feature units."""
    started = perf_counter()
    _require(isinstance(classes, Integral) and not isinstance(classes, bool) and classes >= 2,
             'registered class count is an integer of at least two')
    classes = int(classes)
    _cuda64(x, 'finite CUDA float64 training features required')
    _cuda64(mass, 'finite CUDA float64 sample mass required')
    _require(x.ndim == 2 and x.shape[0] >= classes and x.shape[1] > 0
             and y.shape == mass.shape == (len(x),) and x.device == y.device == mass.device
             and y.dtype == torch.long and ((0 <= y) & (y < classes)).all()
             and (mass > 0).all(), 'registered training dimensions, labels and positive mass')
    class_mass = F.one_hot(y, classes).to(mass.dtype).T @ mass
    _require(abs(float(mass.sum()) - 1) < 1e-12 and
             float((class_mass - 1 / classes).abs().max()) < 1e-12, 'mass and class-mass replay')

    x = x.detach()
    mass = mass.detach()
    mu = x.mean(0)
    sd = x.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    z = (x - mu) / scale
    _cuda64(z, 'finite standardized training features required')

    # Whiten the local curvature using training post only. Decode the parameter
    # before applying L2 so the effective penalty is unchanged by preconditioning.
    design = torch.cat((z, z.new_ones((len(z), 1))), 1)
    ridge = z.new_full((design.shape[1],), 2 * LAMBDA)
    ridge[-1] = 0.
    curvature = design.T @ (mass[:, None] * design) / classes + torch.diag(ridge)
    factor = torch.linalg.cholesky(curvature)
    conditioned = torch.linalg.solve_triangular(factor, design.T, upper=False).T
    contrasts = _basis(classes, z)
    parameter = torch.nn.Parameter(z.new_zeros((classes - 1, design.shape[1])))
    optimizer = torch.optim.LBFGS([parameter], **SOLVER)
    calls = 0

    def decode():
        original = torch.linalg.solve_triangular(factor.T, parameter.T, upper=True).T
        return contrasts @ original

    def closure():
        nonlocal calls
        calls += 1
        optimizer.zero_grad()
        logits = (conditioned @ parameter.T) @ contrasts.T
        loss = (mass * F.cross_entropy(logits, y, reduction='none')).sum()
        loss = loss + LAMBDA * decode()[:, :-1].square().sum()
        _require(torch.isfinite(loss), 'finite training objective')
        loss.backward()
        _require(torch.isfinite(parameter.grad).all(), 'finite training gradient')
        return loss

    with torch.enable_grad():
        initial = float(optimizer.step(closure).detach())
    theta = decode().detach()
    weight, bias = theta[:, :-1].contiguous(), theta[:, -1].contiguous()
    _cuda64(theta, 'finite model coefficients required')
    audit = _audit(z, y, mass, weight, bias)
    _require(audit['max_gradient'] <= GRADIENT_LIMIT
             and audit['objective_replay_error'] < REPLAY_LIMIT
             and audit['gradient_replay_error'] < REPLAY_LIMIT
             and audit['objective'] <= initial + REPLAY_LIMIT,
             'original-coordinate objective, replay and gradient gates')
    _require(float(theta.sum(0).abs().max()) < REPLAY_LIMIT, 'class contrast replay')
    iterations = int(optimizer.state[parameter]['n_iter'])
    evaluations = int(optimizer.state[parameter]['func_evals'])
    _require(calls == evaluations and evaluations <= SOLVER['max_eval'], 'optimizer evaluation accounting')
    audit.update(accepted=True, classes=classes, dimensions=x.shape[1], row_count=len(x),
                 lambda_x=LAMBDA, bias_regularized=False, initial_objective=initial,
                 solver='CUDA64 contrast-LBFGS', iterations=iterations, function_evaluations=evaluations,
                 class_mass=class_mass.tolist(), seconds=perf_counter()-started)
    return dict(weight=weight, bias=bias, mu=mu, scale=scale), audit


@torch.no_grad()
def predict(state, x):
    """Score post rows with the sealed training scale and parameters."""
    weight, bias, mu, scale = (state[key] for key in ('weight', 'bias', 'mu', 'scale'))
    for tensor in (x, weight, bias, mu, scale):
        _cuda64(tensor, 'finite CUDA float64 prediction state and post input required')
    _require(x.ndim == weight.ndim == 2 and x.shape[1] == weight.shape[1] > 0
             and bias.shape == (len(weight),) and mu.shape == scale.shape == (weight.shape[1],)
             and all(tensor.device == x.device for tensor in (weight, bias, mu, scale))
             and (scale > 0).all(), 'prediction shapes, device and training scale')
    logits = ((x - mu) / scale) @ weight.T + bias
    _cuda64(logits, 'finite logits required')
    return logits
