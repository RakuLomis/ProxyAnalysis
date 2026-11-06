"""Equivalent MFP1 reduced Hessian with bounded class-block temporaries.

Only the explicitly supplied private numerical module is adapted.  Its source,
objective, gradient, L2 policy, line search, Newton policy and acceptance gates
remain unchanged.  No readers or historical controllers are imported.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import inspect
from pathlib import Path
import time

import torch

VERSION = 'MFP1-class-block-equivalent-Hessian-v1'
ORIGINAL_HEAD_SHA256 = '9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5'


def _require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 bounded Hessian: ' + str(message))


def _source_sha():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _calculate(head, state, x, y, mass, features, eta, *, synthetic=False, guard=None):
    full, eta = head._inputs(x, y, mass, features, eta, synthetic=synthetic)
    theta = head._state(state, x, features)
    d, q = full.shape[1], head.contrast_basis(x)
    p = (full @ theta[:, :d].T + theta[:, d]).softmax(1)
    size = 6*d
    h = full.new_empty((size+5, size+5))
    lam = full.new_full((d,), head.LAMBDA_X)
    lam[167:] = eta
    projected_p = p @ q
    for k in range(6):
        if guard is not None:
            guard()
        ks = slice(k*d, (k+1)*d)
        for ell in range(k, 6):
            ls = slice(ell*d, (ell+1)*d)
            # Each temporary is Nxd, never Nxclass^2xd^2.  The full
            # parameter Hessian remains the same ~12 MiB dense matrix.
            covariance = p[:, k] * ((1. - p[:, ell]) if k == ell else -p[:, ell])
            block = full.T @ ((mass*covariance)[:, None] * full)
            if k == ell:
                block = (block+block.T)/2.
                block.diagonal().add_(2.*lam)
            h[ks, ls] = block
            if k != ell:
                h[ls, ks] = block.T
        # (diag(p)-pp')Q, computed per class without an N x6 x6 tensor.
        projected_covariance = p[:, k, None]*(q[k][None]-projected_p)
        cross = full.T @ (mass[:, None]*projected_covariance)
        h[ks, size:] = cross
        h[size:, ks] = cross.T
    probability_covariance = torch.diag(mass @ p)-p.T @ (mass[:, None]*p)
    bias = q.T @ probability_covariance @ q
    h[size:, size:] = (bias+bias.T)/2.
    head.require(bool(torch.isfinite(h).all()) and float((h-h.T).abs().max()) < 1e-10,
                 'finite symmetric original reduced Hessian')
    return h


def install(head, guard=None):
    """Replace only ``head.reduced_hessian`` in the caller's private module."""
    observed = hashlib.sha256(Path(head.__file__).read_bytes()).hexdigest()
    _require(observed == ORIGINAL_HEAD_SHA256, 'explicit original frozen head authority')
    current = getattr(head, '_mfp1_bounded_hessian_certificate', None)
    adapter_sha = _source_sha()
    if current is not None:
        _require(current.get('adapter_sha256') == adapter_sha
                 and getattr(head.reduced_hessian, '_mfp1_bounded_adapter', False),
                 'conflicting runtime Hessian adapter')
        return deepcopy(current)
    original = head.reduced_hessian
    objective, gradient = head._analytic, head.audit_details
    original_source = inspect.getsource(original)
    def reduced_hessian(state, x, y, mass, features, eta, *, synthetic=False):
        return _calculate(head, state, x, y, mass, features, eta,
                          synthetic=synthetic, guard=guard)
    reduced_hessian._mfp1_bounded_adapter = True
    reduced_hessian._mfp1_original_hessian = original
    head.reduced_hessian = reduced_hessian
    _require(head._analytic is objective and head.audit_details is gradient,
             'original objective and independent gradient implementations unchanged')
    certificate = dict(passed=True, version=VERSION, adapter_sha256=adapter_sha,
        original_head_sha256=observed,
        original_hessian_function_sha256=hashlib.sha256(original_source.encode()).hexdigest(),
        private_module=head.__name__, replaced_attribute='reduced_hessian',
        mathematical_change=False, objective_changed=False, gradient_changed=False,
        regularization_changed=False, bias_regularized=False, acceptance_gates_changed=False,
        global_Torch_optimizer_patched=False, original_parameter_order='six W/V rows, then five bias contrasts',
        temporary_policy='six-class upper block products; max Nxd weighted-design temporary',
        no_N_class2_d2_tensor=True)
    head._mfp1_bounded_hessian_certificate = certificate
    return deepcopy(certificate)


def _synthetic_arrays(device, rows, rank, seed):
    generator = torch.Generator(device='cpu').manual_seed(seed)
    x = torch.randn((rows, 167), generator=generator, dtype=torch.float64)*.2
    features = torch.randn((rows, rank), generator=generator, dtype=torch.float64)*.3
    y = torch.arange(rows, dtype=torch.long) % 6
    mass = torch.ones(rows, dtype=torch.float64)/rows
    theta = torch.randn((6, 168+rank), generator=generator, dtype=torch.float64)*.025
    return tuple(v.to(device) for v in (x, y, mass, features, theta))


def _independent_hvp(head, x, y, mass, features, theta, eta):
    full = torch.cat((x, features), 1)
    d = full.shape[1]
    q = head.contrast_basis(x)
    packed = torch.cat((theta[:, :d].flatten(), q.T @ theta[:, d])).detach().requires_grad_()
    fixed_bias_mean = theta[:, d].mean()
    def objective(u):
        weight = u[:-5].reshape(6, d)
        bias = q @ u[-5:] + fixed_bias_mean
        logits = full @ weight.T + bias
        ce = (mass*torch.nn.functional.cross_entropy(logits, y, reduction='none')).sum()
        return ce + .0025*weight[:, :167].square().sum() + eta*weight[:, 167:].square().sum()
    direction = torch.cos(torch.arange(len(packed), device=x.device, dtype=x.dtype))
    direction = direction/direction.norm()
    grad = torch.autograd.grad(objective(packed), packed, create_graph=True)[0]
    hvp = torch.autograd.grad((grad*direction).sum(), packed)[0]
    return direction.detach(), hvp.detach()


def synthetic(head, device='cuda', guard=None):
    """Generated CUDA64 only; compare old Hessian and independent CE AD HVP."""
    started = time.perf_counter()
    device = torch.device(device)
    _require(device.type == 'cuda', 'this registered engineering selftest requires CUDA64')
    _require(torch.are_deterministic_algorithms_enabled()
             and not torch.is_deterministic_algorithms_warn_only_enabled(),
             'strict deterministic policy stays enabled')
    current = head.reduced_hessian
    original = getattr(current, '_mfp1_original_hessian', current)
    certificate = install(head, guard)
    cases = []
    for rank, eta in ((0, .0025), (3, .025), (36, .25)):
        if guard is not None:
            guard()
        x, y, mass, features, theta = _synthetic_arrays(device, 12, rank, 2026110107+rank)
        state = head._unpack(theta)
        reference = original(state, x, y, mass, features, eta, synthetic=True)
        bounded = head.reduced_hessian(state, x, y, mass, features, eta, synthetic=True)
        error = float((reference-bounded).abs().max())
        direction, hvp = _independent_hvp(head, x, y, mass, features, theta, eta)
        hvp_error = float((bounded@direction-hvp).abs().max())
        symmetric_error = float((bounded-bounded.T).abs().max())
        _, info = torch.linalg.cholesky_ex(bounded)
        _require(error < 1e-10 and hvp_error < 1e-10 and symmetric_error < 1e-10
                 and int(info) == 0, 'old-Hessian/independent-HVP/symmetry/PSD gates')
        cases.append(dict(rank=rank, eta=eta, rows=12, old_hessian_max_error=error,
            independent_HVP_max_error=hvp_error, symmetry_error=symmetric_error,
            positive_definite_cholesky=True))
        del reference, bounded, x, y, mass, features, theta, state, direction, hvp
    if guard is not None:
        guard()
    # This is generated data, not a real endpoint fit.  It directly exercises
    # the dimensions that previously induced a >17 GiB einsum intermediate.
    x, y, mass, features, theta = _synthetic_arrays(device, 1488, 35, 2026110150)
    state = head._unpack(theta)
    torch.cuda.synchronize(device)
    baseline = torch.cuda.memory_allocated(device)
    torch.cuda.reset_peak_memory_stats(device)
    bounded = head.reduced_hessian(state, x, y, mass, features, .0025, synthetic=True)
    torch.cuda.synchronize(device)
    peak_extra = torch.cuda.max_memory_allocated(device)-baseline
    direction, hvp = _independent_hvp(head, x, y, mass, features, theta, .0025)
    error = float((bounded@direction-hvp).abs().max())
    _require(error < 1e-10 and peak_extra < 128*1024*1024,
             '1488-row generated HVP and bounded temporary engineering gate')
    large = dict(rows=1488, rank=35, dimensions=202, reduced_parameters=1217,
        independent_HVP_max_error=error, peak_extra_allocated_MiB=peak_extra/1048576,
        old_einsum_N_class2_d2_MiB=1488*36*202*202*8/1048576,
        no_old_large_Hessian_called=True)
    return dict(passed=True, synthetic_only=True, device=str(device), float64=True,
        strict_deterministic=True, adapter=certificate, cases=cases, large=large,
        seconds=time.perf_counter()-started, real_payload_reads=0, real_fits=0,
        query_reads=0, H_reads=0, objective_and_gradient_unchanged=True)
