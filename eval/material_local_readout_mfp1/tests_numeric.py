"""Bounded synthetic-only original-coordinate and NR2 engineering checks.

No data/controller imports or asset reads. CPU arithmetic requires the explicit
synthetic=True flag. Production CUDA smoke is separate and optional to callers.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import math
import time
import torch
import torch.nn.functional as F

try:
    from . import convex_head as h
except ImportError:
    import convex_head as h


def arrays(device='cuda', rows=24, rank=3):
    generator = torch.Generator(device='cpu').manual_seed(2026110101)
    x = torch.randn((rows, 167), generator=generator, dtype=torch.float64)*.2
    y = torch.arange(rows, dtype=torch.long) % 6
    x[:, :6] += F.one_hot(y, 6)*.7
    features = torch.randn((rows, rank), generator=generator, dtype=torch.float64)*.3
    mass = torch.ones(rows, dtype=torch.float64)/rows
    return tuple(a.to(device) for a in (x, y, mass, features))


def mathematical(device='cuda'):
    x, y, mass, local = arrays(device, rows=12, rank=2)
    theta = torch.linspace(-.03, .04, 6*170, device=device, dtype=torch.float64).reshape(6, 170)
    state = h._unpack(theta)
    value, gradient, info = h.audit_details(state, x, y, mass, local, .025, synthetic=True)
    full = torch.cat([x, local], 1)
    q = h.contrast_basis(x)
    packed = torch.cat([theta[:, :-1].flatten(), q.T @ theta[:, -1]]).detach().requires_grad_()
    bias_mean = theta[:, -1].mean()
    def independent(u):
        w = u[:-5].reshape(6, 169)
        b = q @ u[-5:] + bias_mean
        return (mass*F.cross_entropy(full @ w.T+b, y, reduction='none')).sum() + \
            .0025*w[:, :167].square().sum() + .025*w[:, 167:].square().sum()
    auto_gradient = torch.autograd.grad(independent(packed), packed)[0]
    projected = torch.cat([gradient[:, :-1].flatten(), q.T @ gradient[:, -1]])
    h.require(float((auto_gradient-projected).abs().max()) < 1e-10,
              'synthetic projected independent gradient')
    # Independent Hessian-vector AD is enough to exercise every dense block;
    # avoid allocating an AD Hessian by one backward per ~1000 parameter.
    direction = torch.cos(torch.arange(len(packed), dtype=x.dtype, device=x.device))
    direction = direction/direction.norm()
    g2 = torch.autograd.grad(independent(packed), packed, create_graph=True)[0]
    hv = torch.autograd.grad((g2*direction).sum(), packed)[0]
    matrix = h.reduced_hessian(state, x, y, mass, local, .025, synthetic=True)
    hv_error = float((matrix @ direction-hv).abs().max())
    h.require(hv_error < 1e-10, 'synthetic Hessian-vector independent autograd')
    shifted = dict(state, bias=state['bias']+1.125)
    sv, sg, _ = h.audit_details(shifted, x, y, mass, local, .025, synthetic=True)
    h.require(abs(float(sv-value)) < 1e-10 and float((sg-gradient).abs().max()) < 1e-10,
              'common-bias gauge has no hidden regularizer')
    absent = x.new_empty((len(x), 0))
    base = dict(weight=state['weight'], bias=state['bias'])
    _, _, empty_info = h.audit_details(base, x, y, mass, absent, .025, synthetic=True)
    h.require(empty_info['local_L2'] == 0. and
              torch.equal(h.predict(base, x, absent), x @ base['weight'].T + base['bias']),
              'zero-rank/OFF original LR objective and logits')
    bad = mass*2
    try:
        h.audit_details(state, x, y, bad, local, .025, synthetic=True)
    except RuntimeError:
        pass
    else:
        raise AssertionError('risk mass was silently normalized')
    return dict(passed=True, objective=info['objective'], objective_replay_error=info['objective_replay_error'],
                gradient_replay_error=info['gradient_replay_error'], Hessian_vector_error=hv_error,
                gauge_removed_without_bias_regularization=True, zero_rank_LR_identity=True,
                invalid_mass_rejected=True, production_reads=0, device=str(x.device))


def cuda_smoke(guard=None):
    h.require(torch.cuda.is_available(), 'CUDA smoke requires a CUDA device')
    guard = guard or (lambda: None)
    started = time.perf_counter()
    x, y, mass, local = arrays('cuda', rows=24, rank=3)
    guard()
    first, log = h.fit(x, y, mass, local, .025, guard=guard, synthetic=True)
    h.require(log['accepted'] and log['max_gradient'] <= 1e-5,
              'synthetic CUDA fit original numerical gates')
    # A stationary warm-start must be accepted without silently changing L2.
    repeated, log2 = h.fit(x, y, mass, local, .025, guard=guard, initial=first, synthetic=True)
    probability_error = float((h.predict(first, x, local).softmax(1) -
                               h.predict(repeated, x, local).softmax(1)).abs().max())
    h.require(abs(log['objective']-log2['objective']) < 1e-10 and probability_error < 1e-10,
              'accepted endpoint exact stationary replay')
    return dict(passed=True, first=log, replay=log2, probability_replay_error=probability_error,
                seconds=time.perf_counter()-started, production_reads=0, synthetic_fits=2)


def concurrency(guard=None):
    """Two unique bounded synthetic fits; no global stream/optimizer mutation."""
    h.require(torch.cuda.is_available(), 'concurrency test requires CUDA')
    guard = guard or (lambda: None)
    source = arrays('cuda', rows=24, rank=2)
    ready = torch.cuda.Event()
    ready.record()
    streams = [torch.cuda.Stream() for _ in range(2)]
    def worker(index):
        stream = streams[index]
        with torch.cuda.stream(stream):
            stream.wait_event(ready)
            x, y, mass, features = source
            state, info = h.fit(x, y, mass, features, .025, guard=guard, synthetic=True)
            logits = h.predict(state, x, features)
            stream.synchronize()
            return logits.detach(), info
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, range(2)))
    maximum = float((results[0][0]-results[1][0]).abs().max())
    objective_error = abs(results[0][1]['objective']-results[1][1]['objective'])
    h.require(maximum < 1e-10 and objective_error < 1e-10,
              'isolated two-stream synthetic replay matches original coordinates')
    return dict(passed=True, logits_max_error=maximum, objective_error=objective_error,
                streams=2, synthetic_fits=2, production_reads=0)


def newton_smoke(guard=None):
    """Exercise the actual bounded second-order cleanup, not just its Hessian."""
    h.require(torch.cuda.is_available(), 'Newton smoke requires CUDA')
    guard = guard or (lambda: None)
    x, y, mass, features = arrays('cuda', rows=12, rank=2)
    initial = dict(weight=x.new_zeros((6, 167)), local_weight=x.new_zeros((6, 2)),
                   bias=x.new_full((6,), .75))
    log = dict(function_evaluations=0)
    state = h._newton(initial, x, y, mass, features, .025, log, guard, True)
    accepted = h.audit(state, x, y, mass, features, .025, synthetic=True)
    h.require(abs(float(state['bias'].mean())-.75) < 1e-12,
              'Newton removes bias freedom without changing its common offset')
    h.require(log['newton_updates'] <= 32 and log['function_evaluations'] <= 20000,
              'unchanged finite Newton policy')
    return dict(passed=True, newton_updates=log['newton_updates'],
                function_evaluations=log['function_evaluations'],
                original_max_gradient=accepted['max_gradient'],
                common_bias_preserved=True, synthetic_fits=1, production_reads=0)


def run(*, fit_cuda=False, concurrent=False, guard=None):
    guard = guard or (lambda: None)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    guard()
    result = dict(mathematical=mathematical(device), synthetic_fits=0, production_reads=0)
    if fit_cuda:
        result['cuda_smoke'] = cuda_smoke(guard)
        result['synthetic_fits'] += 2
    if concurrent:
        result['concurrency'] = concurrency(guard)
        result['synthetic_fits'] += 2
    result['passed'] = True
    return result
