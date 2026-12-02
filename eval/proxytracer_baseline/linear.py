"""CUDA64 B1 logistic regression on explicitly standardized coordinates."""

from numbers import Integral
from time import perf_counter

import torch
from torch.nn import functional as F

from . import common as c


GRADIENT_LIMIT = 1e-5
REPLAY_LIMIT = 1e-10
SOLVER = dict(max_iter=1024, max_eval=4096, history_size=30, tolerance_grad=1e-11,
              tolerance_change=1e-15, line_search_fn='strong_wolfe')


def _cuda64(x, message):
    c.require(isinstance(x, torch.Tensor) and x.is_cuda and x.dtype == torch.float64
              and torch.isfinite(x).all(), message)


@torch.no_grad()
def fit_scaler(raw):
    """Fit B1's single registered scale to legal, semantically transformed rows."""
    c.guard()
    _cuda64(raw, 'finite CUDA64 scaler training rows')
    c.require(raw.ndim == 2 and raw.shape[0] > 0 and raw.shape[1] > 0,
              'nonempty scaler matrix')
    mu = raw.mean(0)
    std = raw.std(0, unbiased=False)
    scale = torch.where(std == 0, torch.ones_like(std), std.clamp_min(1e-3))
    return mu, scale


@torch.no_grad()
def standardize(raw, mu, scale):
    c.guard()
    for value in (raw, mu, scale):
        _cuda64(value, 'finite CUDA64 explicit standardization')
    c.require(raw.ndim == 2 and mu.shape == scale.shape == (raw.shape[1],)
              and raw.device == mu.device == scale.device and (scale > 0).all(),
              'same fitted training scale and dimensions')
    result = (raw-mu)/scale
    _cuda64(result, 'finite standardized coordinates')
    return result


def basis(classes, like):
    """Helmert contrasts remove common softmax-score translations."""
    row = torch.arange(classes, device=like.device)[:, None]
    index = row[:-1].T
    denominator = ((index+1)*(index+2)).to(like.dtype).sqrt()
    return ((row <= index).to(like.dtype)-(row == index+1)*(index+1))/denominator


def audit(z, y, mass, weight, bias, regularization):
    """Independent original-coordinate softmax derivative, plus AD replay."""
    logits = z @ weight.T+bias
    actual = (mass*(logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1))).sum()
    penalty = regularization*weight.square().sum()
    residual = (logits.softmax(1)-F.one_hot(y, len(bias)))*mass[:, None]
    grad_w = residual.T@z+2*regularization*weight
    grad_b = residual.sum(0)
    with torch.enable_grad():
        w = weight.detach().clone().requires_grad_()
        b = bias.detach().clone().requires_grad_()
        replay = (mass*F.cross_entropy(z@w.T+b, y, reduction='none')).sum()
        replay = replay+regularization*w.square().sum()
        w_grad, b_grad = torch.autograd.grad(replay, (w, b))
    return dict(objective=float(actual+penalty), data_CE=float(actual),
                regularization=float(penalty),
                max_gradient=max(float(grad_w.abs().max()), float(grad_b.abs().max())),
                objective_replay_error=abs(float(actual+penalty)-float(replay.detach())),
                gradient_replay_error=max(float((grad_w-w_grad).abs().max()),
                                          float((grad_b-b_grad).abs().max())))


def fit(z, y, mass, classes, regularization):
    """Solve CE_w+lambda||W||²; z is already standardized exactly once.

    Returns ({weight,bias}, audit). No pre values, hidden scaler fitting, or bias
    regularization occur here. The caller owns and seals its (mu,scale).
    """
    c.guard()
    started = perf_counter()
    c.require(isinstance(classes, Integral) and not isinstance(classes, bool) and classes >= 2,
              'registered integer class count')
    classes = int(classes)
    c.require(float(regularization) in c.LR_LAMBDAS, 'predeclared LR regularization')
    regularization = float(regularization)
    _cuda64(z, 'finite CUDA64 standardized training rows')
    _cuda64(mass, 'finite CUDA64 training mass')
    c.require(z.ndim == 2 and len(z) >= classes and z.shape[1] > 0
              and y.shape == mass.shape == (len(z),) and y.device == mass.device == z.device
              and y.dtype == torch.long and ((0 <= y) & (y < classes)).all()
              and (mass > 0).all(), 'valid standardized LR problem')
    class_mass = F.one_hot(y, classes).to(mass.dtype).T@mass
    c.require(abs(float(mass.sum())-1) < 1e-12
              and float((class_mass-1/classes).abs().max()) < 1e-12,
              'normalized equal-class training mass')
    z, mass = z.detach(), mass.detach()
    design = torch.cat((z, z.new_ones((len(z), 1))), 1)
    ridge = z.new_full((design.shape[1],), 2*regularization)
    ridge[-1] = 0.
    curvature = design.T@(mass[:, None]*design)/classes+torch.diag(ridge)
    factor = torch.linalg.cholesky(curvature)
    conditioned = torch.linalg.solve_triangular(factor, design.T, upper=False).T
    contrasts = basis(classes, z)
    parameter = torch.nn.Parameter(z.new_zeros((classes-1, design.shape[1])))
    optimizer = torch.optim.LBFGS([parameter], **SOLVER)
    calls = 0

    def decode():
        original = torch.linalg.solve_triangular(factor.T, parameter.T, upper=True).T
        return contrasts@original

    def closure():
        nonlocal calls
        c.guard()
        calls += 1
        optimizer.zero_grad()
        logits = (conditioned@parameter.T)@contrasts.T
        loss = (mass*F.cross_entropy(logits, y, reduction='none')).sum()
        loss = loss+regularization*decode()[:, :-1].square().sum()
        c.require(torch.isfinite(loss), 'finite LR objective')
        loss.backward()
        c.require(torch.isfinite(parameter.grad).all(), 'finite LR gradient')
        return loss

    with torch.enable_grad():
        initial = float(optimizer.step(closure).detach())
    theta = decode().detach()
    weight, bias = theta[:, :-1].contiguous(), theta[:, -1].contiguous()
    _cuda64(theta, 'finite original-coordinate LR parameters')
    result = audit(z, y, mass, weight, bias, regularization)
    c.require(result['max_gradient'] <= GRADIENT_LIMIT
              and result['objective_replay_error'] < REPLAY_LIMIT
              and result['gradient_replay_error'] < REPLAY_LIMIT
              and result['objective'] <= initial+REPLAY_LIMIT,
              'original-coordinate LR objective and gradient gates')
    c.require(float(theta.sum(0).abs().max()) < REPLAY_LIMIT, 'common class component removed')
    iterations = int(optimizer.state[parameter]['n_iter'])
    evaluations = int(optimizer.state[parameter]['func_evals'])
    c.require(calls == evaluations and evaluations <= SOLVER['max_eval'],
              'LR evaluation accounting and registered budget')
    result.update(accepted=True, classes=classes, dimensions=z.shape[1], row_count=len(z),
                  lambda_x=regularization, penalty_convention='lambda*sum(weight^2)',
                  bias_regularized=False, input_coordinates='caller-standardized-once',
                  internally_refitted_scaler=False, initial_objective=initial,
                  solver='CUDA64 contrast-Cholesky-LBFGS', solver_budget=dict(SOLVER),
                  iterations=iterations, function_evaluations=evaluations,
                  class_mass=class_mass.tolist(), seconds=perf_counter()-started)
    return dict(weight=weight, bias=bias), result


@torch.no_grad()
def predict(state, z):
    """Score already standardized post only; no scaler or other side is read."""
    c.guard()
    w, b = state['weight'], state['bias']
    for value in (z, w, b):
        _cuda64(value, 'finite CUDA64 post prediction')
    c.require(z.ndim == w.ndim == 2 and z.shape[1] == w.shape[1]
              and b.shape == (len(w),) and z.device == w.device == b.device,
              'same explicit standardized LR coordinate and K')
    logits = z@w.T+b
    _cuda64(logits, 'finite frozen LR logits')
    return logits
