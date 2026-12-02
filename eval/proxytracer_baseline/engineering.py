"""Independent scalar/gradient/scaler and CUDA64 LR engineering checks."""

from time import perf_counter

import numpy as np

from . import common as c


def check_mass(y, mass, classes):
    """Check normalized class-equivalent CE units without changing its scale."""
    import torch
    c.require(y.is_cuda and mass.is_cuda and y.dtype == torch.long and mass.dtype == torch.float64,
              'CUDA64 registered sample mass')
    actual = torch.nn.functional.one_hot(y, classes).to(mass.dtype).T@mass
    c.require((mass > 0).all() and abs(float(mass.sum())-1.) < 1e-12
              and float((actual-1/classes).abs().max()) < 1e-12,
              'positive unit total and equal-class sample mass')
    return dict(passed=True, rows=len(y), total=float(mass.sum()), classes=actual.tolist(),
                extra_row_or_class_divisor=False)


def run():
    """Synthetic only: import pandas/Arrow before Torch via the known runtime."""
    started = perf_counter()
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    torch, runtime = numeric_runtime()
    from . import linear
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    tensor = lambda data: torch.as_tensor(data, device='cuda:0', dtype=torch.float64)

    # Constant coordinates use 1, near-constants use the declared 1e-3 floor.
    raw = tensor([[7., .0001, 1.], [7., -.0001, 3.]])
    mu, scale = linear.fit_scaler(raw)
    c.require(torch.equal(mu, tensor([7., 0., 2.]))
              and torch.equal(scale, tensor([1., .001, 1.])), 'registered B1 scaler floor')
    z = linear.standardize(raw, mu, scale)
    c.require(torch.equal(z, tensor([[0., .1, -1.], [0., -.1, 1.]])),
              'semantic-transformed inputs standardized exactly once')

    # Numpy stable CE and explicit derivatives are independent of Torch CE/AD.
    zn = np.asarray([[1., 2.], [-2., 1.], [.5, -1.], [1., -.5]])
    wn = np.asarray([[.2, -.3], [-.4, .5]])
    bn, yn, mn = np.asarray([.1, -.2]), np.asarray([0, 1, 0, 1]), np.full(4, .25)
    lam = .0025
    ln = zn@wn.T+bn
    ls = ln-ln.max(1, keepdims=True)
    pn = np.exp(ls)/np.exp(ls).sum(1, keepdims=True)
    data = float(np.sum(mn*-np.log(pn[np.arange(4), yn])))
    expected = data+lam*float(np.square(wn).sum())
    residual = (pn-np.eye(2)[yn])*mn[:, None]
    gw, gb = residual.T@zn+2*lam*wn, residual.sum(0)
    tz, tw, tb, tm = map(tensor, (zn, wn, bn, mn))
    ty = torch.as_tensor(yn, device='cuda:0', dtype=torch.long)
    a = linear.audit(tz, ty, tm, tw, tb, lam)
    c.require(abs(a['objective']-expected) < 1e-12
              and abs(a['data_CE']-data) < 1e-12
              and a['objective_replay_error'] < 1e-12
              and a['gradient_replay_error'] < 1e-12,
              'independent objective convention and AD replay')
    w = tw.detach().clone().requires_grad_()
    b = tb.detach().clone().requires_grad_()
    objective = (tm*torch.nn.functional.cross_entropy(tz@w.T+b, ty, reduction='none')).sum()
    objective = objective+lam*w.square().sum()
    dw, db = torch.autograd.grad(objective, (w, b))
    c.require(float((dw-tensor(gw)).abs().max()) < 1e-12
              and float((db-tensor(gb)).abs().max()) < 1e-12,
              'numpy analytical derivative agrees with AD independently')
    shifted = linear.audit(tz, ty, tm, tw, tb+17., lam)
    c.require(abs(shifted['objective']-expected) < 1e-12,
              'bias not penalized; common class translation does not alter objective')

    solves = []
    for rows, dimensions, classes in ((60, 6, 5), (60, 178, 30),
                                      (240, 6, 30), (240, 178, 5)):
        c.guard()
        generator = torch.Generator(device='cuda:0').manual_seed(20261112+dimensions+classes+rows)
        x = torch.randn((rows, dimensions), device='cuda:0', dtype=torch.float64, generator=generator)
        x[:, 0] = 1.
        fitted_mu, fitted_scale = linear.fit_scaler(x)
        sx = linear.standardize(x, fitted_mu, fitted_scale)
        y = torch.arange(rows, device='cuda:0') % classes
        mass = torch.full((rows,), 1/rows, device='cuda:0', dtype=torch.float64)
        check_mass(y, mass, classes)
        q = linear.basis(classes, sx)
        c.require(float((q.T@q-torch.eye(classes-1, device='cuda:0', dtype=torch.float64)).abs().max()) < 1e-12
                  and float(q.sum(0).abs().max()) < 1e-12, 'orthonormal class contrasts')
        for regularization in c.LR_LAMBDAS:
            state, audit = linear.fit(sx, y, mass, classes, regularization)
            logits = linear.predict(state, sx)
            c.require(torch.isfinite(logits).all()
                      and abs(audit['lambda_x']-regularization) < 1e-15
                      and not audit['internally_refitted_scaler'] and audit['accepted'],
                      'same declared original-coordinate fit and inference')
            solves.append(dict(audit, requested_lambda=regularization))
    return dict(passed=True, synthetic_only=True, training_source_reads=0, outer_test_reads=0,
                scaler=dict(passed=True, constant_scale=1., nonconstant_floor=.001,
                            internally_refitted_scaler=False),
                independent_derivative=dict(passed=True, numpy_reference=True, bias_unpenalized=True,
                                            absolute_tolerance=1e-12),
                lr_cases=solves, runtime=runtime, seconds=perf_counter()-started)


if __name__ == '__main__':
    print(run())
