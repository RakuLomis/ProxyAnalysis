"""Synthetic-only MFP1 basis tests; no historical artifacts or data readers."""
from __future__ import annotations

import time
import os
# Required before the first Torch/CUDA initialization, including standalone use.
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
# The project has a documented native-DLL import-order requirement.  This
# synthetic entry point follows the same pandas/Arrow-before-Torch order.
import pandas
import pyarrow
import numpy as np
import torch

try:
    from . import local_basis as lb
    from . import post_context as pc
except ImportError:
    import local_basis as lb
    import post_context as pc


def _check(ok, message):
    if not bool(ok):
        raise AssertionError('MFP1 synthetic basis: ' + str(message))


def _reference(device):
    rng = np.random.default_rng(2026110100)
    x = torch.as_tensor(rng.normal(size=(192, 167)), dtype=torch.float64, device=device)
    labels = torch.cat((torch.arange(6, device=device).repeat_interleave(24),
                        torch.arange(4, device=device).repeat_interleave(12))).long()
    target = torch.arange(192, device=device) >= 144
    mass = pc.reference_mass(labels, target, synthetic=True)
    return x, labels, target, mass


def run(device='cpu', guard=None):
    """Pure generated tensors only, on CPU or CUDA; caller charges wall time."""
    started = time.perf_counter()
    device = torch.device(device)
    torch.use_deterministic_algorithms(True)
    _check(torch.are_deterministic_algorithms_enabled()
           and not torch.is_deterministic_algorithms_warn_only_enabled(),
           'strict deterministic mode remains enabled')
    if device.type == 'cuda':
        _check(os.environ.get('CUBLAS_WORKSPACE_CONFIG') == ':4096:8',
               'registered deterministic cuBLAS workspace configuration')
    if guard is not None:
        guard()
    x, labels, target, mass = _reference(device)
    # Independent CPU arithmetic verifies the device-resident prefix definition;
    # it is a synthetic audit, never a production sampling fallback.
    rng_prefix = np.random.default_rng(2026110104)
    prefix_values = rng_prefix.random(192)
    prefix_tensor = torch.as_tensor(prefix_values, dtype=torch.float64, device=device)
    actual_cdf = lb._deterministic_cdf(prefix_tensor)
    expected_cdf = np.cumsum(prefix_values, dtype=np.float64)
    prefix_error = float(np.max(np.abs(actual_cdf.cpu().numpy()-expected_cdf)) /
                         max(1., float(np.max(np.abs(expected_cdf)))))
    _check(actual_cdf.device == prefix_tensor.device and prefix_error < 1e-12,
           'deterministic same-device prefix agrees with NumPy cumulative sum')
    class FixedDraw:
        def __init__(self, value): self.value = value
        def random(self): return self.value
    endpoint_weights = np.array([0., .125, .125, 0., .25, .5], dtype=np.float64)
    endpoint_tensor = torch.as_tensor(endpoint_weights, dtype=torch.float64, device=device)
    endpoint_cdf = np.cumsum(endpoint_weights)
    endpoint_draws = (0., np.nextafter(.125, 0.), .125, np.nextafter(.125, 1.),
                      .25, .5, np.nextafter(1., 0.))
    endpoint_checks = []
    for value in endpoint_draws:
        actual = lb._weighted_choice(FixedDraw(value), endpoint_tensor)
        expected = min(int(np.searchsorted(endpoint_cdf, value*endpoint_cdf[-1], side='right')), 5)
        _check(actual == expected, 'right-open CDF endpoint and zero-mass selection convention')
        endpoint_checks.append(dict(draw=value, actual=actual, expected=expected))
    schema = pc.mapping_audit(pc.STATISTICS,
                             [f'h{j:02d}_{b:02d}' for j in range(10)
                              for b in range(9 if j < 4 else 10)],
                             [f'Z167-POS_x{i:03d}' for i in range(167)])
    for label in range(6):
        _check(abs(float(mass[labels == label].sum()) - 1/6) < 1e-12, 'balanced class reference')
        if label < 4:
            _check(abs(float(mass[(labels == label) & target].sum()) - 1/9) < 1e-12,
                   'C target reference two thirds')
    audits = []
    for seed in lb.SEEDS:
        basis = lb.fit(x, mass, seed, guard, synthetic=True)
        audits.append(lb.audit(x, mass, basis, synthetic=True))
        _check(basis['rank'] <= 36 and basis['raw_dimensions'] == 36, 'finite local dimensions')
        before = x.clone()
        psi = lb.transform(x, basis, synthetic=True)
        design = torch.cat((x, psi), 1)
        _check(torch.equal(x, before) and torch.equal(design[:, :167], x), 'original coordinates unchanged')

    basis = lb.fit(x, mass, lb.SEEDS[0], guard, synthetic=True)
    replay = lb.fit(x, mass, lb.SEEDS[0], guard, synthetic=True)
    _check(torch.equal(basis['centers'], replay['centers']), 'seeded centers exact repeat')
    _check(torch.equal(lb.transform(x, basis, synthetic=True),
                       lb.transform(x, replay, synthetic=True)), 'seeded features exact repeat')
    # A changed actual input view must change its gates, without any parent ID.
    views = x[:2].clone()
    views[1] = views[0]
    views[1, 106] += 5.
    p = lb.gates(views, basis, synthetic=True)
    _check(float((p[0] - p[1]).abs().max()) > 1e-8, 'actual-view gate sentinel')
    _check(not torch.equal(lb.transform(views, basis, synthetic=True)[0],
                           lb.transform(views, basis, synthetic=True)[1]), 'actual-view local sentinel')

    # Helmert/expert-tensor expansion equals the flattened fixed design.
    rng = np.random.default_rng(1101)
    coefficients = torch.as_tensor(rng.normal(size=(basis['raw_dimensions'], 6)),
                                    device=device, dtype=torch.float64)
    p = lb.gates(x, basis, synthetic=True)
    r = (p - basis['gate_mean']) @ basis['contrast']
    t = torch.cat((x.new_ones((len(x), 1)), x[:, 96:107]), 1)
    independent = torch.einsum('ni,nj,ijc->nc', r, t, coefficients.reshape(3, 12, 6))
    direct = lb.raw_features(x, basis, synthetic=True) @ coefficients
    expert_error = float((independent - direct).abs().max())
    _check(expert_error < 1e-12, 'local expert and flattened design identity')

    constant_q = x.clone()
    constant_q[:, list(pc.Q_INDICES)] = x.new_tensor([3., -2., 5., .25])
    collapsed = lb.fit(constant_q, mass, lb.SEEDS[0], guard, synthetic=True)
    _check(collapsed['k'] == 1 and collapsed['rank'] == 0 and collapsed['alias_LR']
           and collapsed['bandwidth'] is None, 'K1 exact LR alias without bandwidth')
    _check(lb.transform(constant_q, collapsed, synthetic=True).shape == (192, 0), 'K1 empty local block')
    _check(torch.equal(lb.gates(x, collapsed, synthetic=True), x.new_ones((192, 1))),
           'K1 convention holds for unseen input as registered')
    collapsed_audit = lb.audit(constant_q, mass, collapsed, synthetic=True)

    partial = x.clone()
    partial[:, 27] = .375
    partial[:, 106] = -5.
    partial_basis = lb.fit(partial, mass, lb.SEEDS[0], guard, synthetic=True)
    _check(bool(partial_basis['q_constant'][0]) and bool(partial_basis['q_constant'][3])
           and float(partial_basis['q_mean'][0]) == -5.
           and float(partial_basis['q_mean'][3]) == .375
           and float(partial_basis['q_scale'][0]) == 1., 'exact constants and scale replacement')
    partial_audit = lb.audit(partial, mass, partial_basis, synthetic=True)

    # Only three distinct full rows: centered design rank cannot exceed two.
    low = x[:3].repeat_interleave(64, 0)
    low_basis = lb.fit(low, mass, lb.SEEDS[0], guard, synthetic=True)
    _check(low_basis['k'] == 3 and 0 < low_basis['rank'] <= 2,
           'finite-rank whitening drops unsupported directions')
    low_audit = lb.audit(low, mass, low_basis, synthetic=True)

    # A realistic Gram pathology: a retained covariance condition number near
    # 1e9 and a separate below-threshold mode.  Both the rank threshold and the
    # covariance audit remain unchanged; only the numerical factorization does.
    rng_condition = np.random.default_rng(2026110105)
    left = rng_condition.normal(size=(192, 36))
    left -= left.mean(axis=0, keepdims=True)
    left, _ = np.linalg.qr(left, mode='reduced')
    right, _ = np.linalg.qr(rng_condition.normal(size=(36, 36)))
    prescribed = np.r_[1e-11, np.geomspace(1e-9, 1., 35)]
    ill = np.sqrt(192.) * ((left * np.sqrt(prescribed)[None, :]) @ right.T)
    ill = torch.as_tensor(ill, device=device, dtype=torch.float64)
    equal = ill.new_full((192,), 1/192.)
    ill -= (equal @ ill)[None, :]
    white = lb._whitening(ill, equal, guard)
    kept = white['eigenvalues'][white['eigenvalue_keep']]
    _check(len(kept) == 35 and float(kept.min()) > white['rank_threshold'],
           'fixed threshold retains the small valid modes and drops the null-like mode')
    weighted_psi = ill @ white['whitener']
    covariance_error = float((weighted_psi.T @ (equal[:, None]*weighted_psi)
                              - torch.eye(35, device=device, dtype=torch.float64)).abs().max())
    _check(covariance_error < 1e-8, 'ill-conditioned retained modes satisfy the original whitening audit')
    ill_conditioned = dict(passed=True, numerical_factorization='weighted-design-thin-SVD',
        rank=35, original_dimensions=36, retained_condition_number=float(kept.max()/kept.min()),
        minimum_retained_eigenvalue=float(kept.min()), threshold=white['rank_threshold'],
        covariance_error=covariance_error, fixed_threshold=True)

    invalid = x.clone()
    invalid[0, 0] = float('nan')
    rejected = False
    try:
        lb.transform(invalid, basis, synthetic=True)
    except RuntimeError:
        rejected = True
    _check(rejected, 'NaN is rejected rather than falling back')
    if device.type == 'cpu':
        rejected = False
        try:
            lb.fit(x, mass, lb.SEEDS[0])
        except RuntimeError:
            rejected = True
        _check(rejected, 'production refuses CPU')
    if guard is not None:
        guard()
    return dict(passed=True, synthetic_only=True, device=str(device), seconds=time.perf_counter()-started,
                strict_deterministic=True, warn_only=False,
                CUBLAS_WORKSPACE_CONFIG=os.environ.get('CUBLAS_WORKSPACE_CONFIG'),
                deterministic_CDF_numpy_relative_error=prefix_error,
                deterministic_CDF_endpoint_checks=endpoint_checks,
                schema=schema, seeds=audits, expert_expansion_error=expert_error,
                actual_view_sentinel=True, K1=collapsed_audit, partial_constant=partial_audit,
                finite_rank=low_audit, ill_conditioned_whitening=ill_conditioned,
                invalid_rejected=True, deterministic_replay=True)


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cpu')
    args = parser.parse_args()
    print(json.dumps(run(args.device), ensure_ascii=False, indent=2))
