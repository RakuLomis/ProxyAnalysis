"""Independent NumPy reference and bounded synthetic PVD1 identity checks.

No production files, models, packages, query values or generator are read.
Runtime/permission and atomic-closeout integration checks belong to the runner.
"""
from __future__ import annotations

import math
import numpy as np
import torch
import decomposition as maths


def numpy_reference(phi, mass, parent_ids, deployments, contents):
    """Independent weighted-loop implementation; no Torch or production code.

    Supports arbitrary positive masses and nonuniform numbers of views.
    Returns matrices, mean, sorted parent means and parent conditional traces.
    """
    x = np.asarray(phi, dtype=np.float64)
    mass = np.asarray(mass, dtype=np.float64)
    w = mass / np.sum(mass)
    parents = np.asarray(list(map(str, parent_ids)), dtype=object)
    deps = np.asarray(list(map(str, deployments)), dtype=object)
    content = np.asarray(list(map(str, contents)), dtype=object)
    identifiers = sorted(set(parents.tolist()))
    d = x.shape[1]
    mean = np.sum(x * w[:, None], axis=0)
    total = np.zeros((d, d), dtype=np.float64)
    for row in range(len(x)):
        residual = x[row] - mean
        total += w[row] * np.outer(residual, residual)
    parent_mean = []; parent_weight = []; parent_dep = []; parent_content = []
    within = np.zeros_like(total); between = np.zeros_like(total); conditional_traces = []
    for parent in identifiers:
        rows = np.flatnonzero(parents == parent)
        pi = np.sum(w[rows])
        mu_i = np.sum(w[rows, None] * x[rows], axis=0) / pi
        c_i = np.zeros_like(total)
        for row in rows:
            delta = x[row] - mu_i
            c_i += w[row] / pi * np.outer(delta, delta)
        within += pi * c_i
        between += pi * np.outer(mu_i - mean, mu_i - mean)
        parent_mean.append(mu_i); parent_weight.append(pi)
        parent_dep.append(deps[rows[0]]); parent_content.append(content[rows[0]])
        conditional_traces.append(np.trace(c_i))
    parent_mean = np.asarray(parent_mean)
    parent_weight = np.asarray(parent_weight)
    dep_means = {}; dep_mass = {}
    for dep in sorted(set(parent_dep)):
        subset = np.asarray([i for i, value in enumerate(parent_dep) if value == dep], dtype=int)
        pi = np.sum(parent_weight[subset])
        dep_mass[dep] = pi
        dep_means[dep] = np.sum(parent_weight[subset, None] * parent_mean[subset], axis=0) / pi
    dep_cov = np.zeros_like(total)
    for dep, dep_mean in dep_means.items():
        dep_cov += dep_mass[dep] * np.outer(dep_mean - mean, dep_mean - mean)
    content_cov = np.zeros_like(total); parent_cov = np.zeros_like(total)
    for dep, content_value in sorted(set(zip(parent_dep, parent_content))):
        subset = [i for i, key in enumerate(zip(parent_dep, parent_content)) if key == (dep, content_value)]
        pi = sum(parent_weight[i] for i in subset)
        group_mean = sum(parent_weight[i] * parent_mean[i] for i in subset) / pi
        delta = group_mean - dep_means[dep]
        content_cov += pi * np.outer(delta, delta)
        for i in subset:
            delta = parent_mean[i] - group_mean
            parent_cov += parent_weight[i] * np.outer(delta, delta)
    return dict(matrices=dict(total=total, between=between, within=within,
                              deployment=dep_cov, content_given_deployment=content_cov,
                              parent_given_deployment_content=parent_cov),
                mean=mean, parent_mean=parent_mean, parent_ids=identifiers,
                parent_within_trace=np.asarray(conditional_traces), parent_mass=parent_weight)


def _assert_close(actual, expected, label):
    actual = np.asarray(actual, dtype=np.float64); expected = np.asarray(expected, dtype=np.float64)
    error = float(np.max(np.abs(actual - expected))) if actual.size else 0.
    limit = 1e-10 * max(1., float(np.max(np.abs(expected))) if expected.size else 0.)
    if not error <= limit:
        raise AssertionError(f'PVD1 synthetic {label}: error={error}, limit={limit}')
    return error


def run(cuda=True):
    """Execute a deterministic synthetic suite, returning JSON-safe results."""
    if cuda and not torch.cuda.is_available():
        raise RuntimeError('PVD1 CUDA synthetic acceptance requires available CUDA')
    device = torch.device('cuda' if cuda else 'cpu')
    rng = np.random.default_rng(2026102804)
    checks = []

    def apply(x, mass, parent, dep, content, unit=False):
        return maths.decompose(torch.as_tensor(x, dtype=torch.float64, device=device),
                               torch.as_tensor(mass, dtype=torch.float64, device=device),
                               parent, dep, content, unit_phi=unit)

    def reference_check(name, x, mass, parent, dep, content, unit=False):
        actual = apply(x, mass, parent, dep, content, unit)
        expected = numpy_reference(x, mass, parent, dep, content)
        errors = [_assert_close(actual['matrices'][key].cpu().numpy(), value, name + '/' + key)
                  for key, value in expected['matrices'].items()]
        errors.append(_assert_close(actual['mean'].cpu().numpy(), expected['mean'], name + '/mean'))
        errors.append(_assert_close(actual['parent_mean'].cpu().numpy(), expected['parent_mean'], name + '/parent_mean'))
        errors.append(_assert_close([row['within_trace'] for row in actual['parent_records']],
                                    expected['parent_within_trace'], name + '/parent_within_trace'))
        checks.append(dict(name=name, passed=True, max_reference_error=max(errors)))
        return actual

    n = 16
    parent = [f'p{i // 4}' for i in range(n)]
    dep = [f'd{i // 8}' for i in range(n)]
    content = [f'c{(i // 4) % 2}' for i in range(n)]
    mass = np.full(n, 1. / n)
    x = np.full((n, 7), 2.)
    result = reference_check('constant', x, mass, parent, dep, content)
    _assert_close([result['summary'][key] for key in ['T_T', 'T_B', 'T_W']], np.zeros(3), 'constant traces')
    if result['summary']['rho_B'] is not None or result['summary']['rho_W'] is not None:
        raise AssertionError('PVD1 zero trace ratios must be None')

    x = np.repeat(rng.normal(size=(4, 7)), 4, axis=0)
    result = reference_check('within-zero', x, mass, parent, dep, content)
    _assert_close(result['matrices']['within'].cpu().numpy(), np.zeros((7, 7)), 'within-zero')

    variation = rng.normal(size=(2, 7))
    block = np.stack([variation[0], -variation[0], variation[1], -variation[1]])
    x = np.tile(block, (4, 1))
    result = reference_check('between-zero', x, mass, parent, dep, content)
    _assert_close(result['matrices']['between'].cpu().numpy(), np.zeros((7, 7)), 'between-zero')

    # Nonuniform parent weights and nonuniform conditional view weights.
    x = rng.normal(size=(n, 9)); mass_unequal = rng.uniform(.1, 3., size=n)
    result = reference_check('unequal-weights', x, mass_unequal, parent, dep, content)
    perm = rng.permutation(n)
    permuted = apply(x[perm], mass_unequal[perm], [parent[i] for i in perm],
                     [dep[i] for i in perm], [content[i] for i in perm])
    errors = []
    for key in maths.MATRIX_NAMES:
        errors.append(_assert_close(permuted['matrices'][key].cpu().numpy(),
                                    result['matrices'][key].cpu().numpy(), 'permutation/' + key))
    checks.append(dict(name='parent-and-view-permutation', passed=True, max_reference_error=max(errors)))
    copies = 3
    repeated = apply(np.repeat(x, copies, axis=0), np.repeat(mass_unequal / copies, copies),
                     np.repeat(parent, copies), np.repeat(dep, copies), np.repeat(content, copies))
    errors = [_assert_close(repeated['matrices'][key].cpu().numpy(), result['matrices'][key].cpu().numpy(),
                             'replication/' + key) for key in maths.MATRIX_NAMES]
    checks.append(dict(name='replication-with-divided-mass', passed=True, max_reference_error=max(errors)))

    p_single = [f'p{i}' for i in range(n)]
    result = reference_check('single-view', x, mass_unequal, p_single, dep, content)
    _assert_close(result['matrices']['within'].cpu().numpy(), np.zeros((9, 9)), 'single-view within')

    # Production-shaped nested metadata: two deployments x three contents x
    # four repeats x eight synthetic views, with independent random features.
    parent_large = []; dep_large = []; content_large = []
    for dd in range(2):
        for cc in range(3):
            for repeat in range(4):
                for view in range(8):
                    parent_large.append(f'd{dd}/c{cc}/r{repeat}')
                    dep_large.append(f'd{dd}'); content_large.append(f'c{cc}')
    x_large = rng.normal(size=(192, 167)); omega = rng.normal(size=(32, 167)) / math.sqrt(167.)
    phi = np.concatenate([np.cos(x_large @ omega.T), np.sin(x_large @ omega.T)], axis=1) / math.sqrt(32.)
    result = reference_check('unit-RFF-and-production-shaped-nesting', phi, np.full(192, 1. / 1152.),
                             parent_large, dep_large, content_large, True)
    if result['summary']['parents'] != 24 or len(result['deployment_records']) != 2:
        raise AssertionError('PVD1 synthetic production-shaped support')
    for row in result['deployment_records']:
        if row['parents'] != 12 or row['contents'] != 3:
            raise AssertionError('PVD1 deployment-stratified support')

    A = rng.normal(size=(6, 64)); A -= A.mean(0, keepdims=True)
    projected = maths.project(result, torch.as_tensor(A, dtype=torch.float64, device=device))
    direct = apply(phi @ A.T, np.full(192, 1. / 1152.), parent_large, dep_large, content_large)
    errors = [_assert_close(projected['matrices'][key].cpu().numpy(), direct['matrices'][key].cpu().numpy(),
                             'fixed-projection/' + key) for key in maths.MATRIX_NAMES]
    checks.append(dict(name='fixed-linear-projection', passed=True, max_reference_error=max(errors)))
    zero = maths.project(result, torch.zeros((6, 64), device=device, dtype=torch.float64))
    if zero['summary']['rho_W'] is not None:
        raise AssertionError('PVD1 zero projected trace ratio must be None')
    checks.append(dict(name='zero-projection-NA', passed=True, max_reference_error=0.))

    # Independent CPU Torch execution compares all matrices with CUDA64.
    cpu = maths.decompose(torch.as_tensor(phi, dtype=torch.float64), torch.full((192,), 1. / 1152., dtype=torch.float64),
                          parent_large, dep_large, content_large)
    errors = [_assert_close(cpu['matrices'][key].numpy(), result['matrices'][key].cpu().numpy(),
                             'CPU-CUDA/' + key) for key in maths.MATRIX_NAMES]
    checks.append(dict(name='CPU-CUDA64-independent-replay' if cuda else 'CPU64-replay',
                       passed=True, max_reference_error=max(errors)))

    x_nonlin = np.asarray([0., math.pi])
    mean_phi = np.mean(np.stack([np.cos(x_nonlin), np.sin(x_nonlin)], 1), 0)
    phi_mean = np.asarray([np.cos(x_nonlin.mean()), np.sin(x_nonlin.mean())])
    nonlinear_distance = float(np.linalg.norm(mean_phi - phi_mean))
    if nonlinear_distance <= .5:
        raise AssertionError('PVD1 synthetic nonlinearity counterexample failed')
    checks.append(dict(name='mean-of-Phi-not-Phi-of-mean', passed=True,
                       difference_norm=nonlinear_distance))

    invalid_count = 0
    for kind in ('negative-mass', 'nonfinite-feature', 'conflicting-parent', 'nonunit-Phi'):
        bad_x = phi.copy(); bad_mass = np.full(192, 1. / 1152.); bad_dep = list(dep_large)
        if kind == 'negative-mass': bad_mass[0] = -1.
        if kind == 'nonfinite-feature': bad_x[0, 0] = np.nan
        if kind == 'conflicting-parent': bad_dep[0] = 'other-deployment'
        if kind == 'nonunit-Phi': bad_x[0] *= 2.
        try:
            apply(bad_x, bad_mass, parent_large, bad_dep, content_large, True)
        except ValueError:
            invalid_count += 1
        else:
            raise AssertionError('PVD1 failed to reject ' + kind)
    checks.append(dict(name='invalid-input-rejections', passed=True, rejected=invalid_count))
    return dict(passed=True, device=str(device), dtype='float64', production_reads=0,
                new_models=0, new_generations=0, cases=len(checks), checks=checks,
                maximum_independent_error=max(item.get('max_reference_error', 0.) for item in checks),
                runtime_and_permissions_checks='performed by runner integration tests')
