"""OSC1 synthetic-only independent CPU/CUDA acceptance; no data readers."""
from __future__ import annotations

import math
import time
import numpy as np
import torch

try:
    from . import origin_moments as om
    from . import calibration as cal
except ImportError:
    import origin_moments as om
    import calibration as cal


def require(value, message):
    if not bool(value):
        raise AssertionError('OSC1 synthetic ' + message)


def close(value, expected, message):
    if isinstance(value, torch.Tensor):
        value = value.detach().cpu().numpy()
    if isinstance(expected, torch.Tensor):
        expected = expected.detach().cpu().numpy()
    value, expected = np.asarray(value, float), np.asarray(expected, float)
    error = float(np.max(np.abs(value - expected)))
    require(error <= 1e-10 * max(1., float(np.max(np.abs(expected)))), message + ': ' + str(error))
    return error


def numpy_moments(x, mass, parents):
    w = np.asarray(mass, float) / np.sum(mass)
    x = np.asarray(x, float)
    mu = np.sum(w[:, None] * x, axis=0)
    total = np.zeros((x.shape[1], x.shape[1])); between = np.zeros_like(total); within = np.zeros_like(total)
    pm = []
    for parent in sorted(set(parents)):
        ix = np.flatnonzero(np.asarray(parents) == parent)
        p = float(w[ix].sum()); mean = np.sum(w[ix, None] * x[ix], axis=0) / p
        pm.append(mean); between += p * np.outer(mean - mu, mean - mu)
        for j in ix:
            within += w[j] * np.outer(x[j] - mean, x[j] - mean)
    for j in range(len(x)):
        total += w[j] * np.outer(x[j] - mu, x[j] - mu)
    return dict(mean=mu, parent_mean=np.asarray(pm), total=total, between=between, within=within)


def run(cuda=True):
    started = time.perf_counter()
    require(not cuda or torch.cuda.is_available(), 'CUDA available')
    device = torch.device('cuda' if cuda else 'cpu')
    rng = np.random.default_rng(2026102904)
    checks = []; errors = []
    def tensor(value, dtype=torch.float64):
        return torch.as_tensor(value, device=device, dtype=dtype)
    parents = ['a']*3 + ['b']*8 + ['c']*2 + ['d']*4
    x_np = rng.normal(size=(17, 167)); mass_np = rng.uniform(.2, 2., 17)
    x, mass = tensor(x_np), tensor(mass_np)
    actual, reference = om.moments(x, mass, parents), numpy_moments(x_np, mass_np, parents)
    for key in reference:
        errors.append(close(actual[key], reference[key], 'weighted NumPy ' + key))
    blocks = om.summarize_blocks(x, mass, parents)
    errors.append(close(sum(blocks[b]['T_T'] for b in ('H96', 'T11', 'Q60')), actual['T_T'], 'block trace sum'))
    checks.append('unequal-weight-unequal-M-independent-NumPy-and-blocks')
    cases = [(4., 6., 8., 1., math.sqrt(2./3.), 'within_only'),
             (4., 6., 2., math.sqrt(.5), 0., 'parent_and_within'),
             (4., 6., 10., 1., 1., 'identity_no_shrink'),
             (4., 6., 12., 1., 1., 'identity_no_shrink'),
             (0., 6., 3., 1., math.sqrt(.5), 'within_only'),
             (4., 0., 1., .5, 0., 'parent_and_within'),
             (0., 0., 1., 1., 1., 'identity_no_shrink'),
             (1e-14, 1e-14, 0., 1., 1., 'identity_both_near_zero'),
             (1., 1e-13, 1.+5e-14, 1., None, 'within_only')]
    for B, W, R, aB, aW, branch in cases:
        policy = cal.fit_policy(B, W, R)
        errors.append(close(policy['alpha_B'], aB, 'policy alpha B'))
        if aW is not None:
            errors.append(close(policy['alpha_W'], aW, 'policy alpha W'))
        require(policy['branch'] == branch, 'policy branch')
        result = cal.transform_class(x, mass, parents, policy)
        for design, value in result['values'].items():
            independent = numpy_moments(value.cpu().numpy(), mass_np, parents)
            errors.append(close(independent['mean'], reference['mean'], design + ' NumPy mean'))
        errors.append(close(result['diagnostics'][1]['T_T'], result['diagnostics'][2]['T_T'], 'BW/TC U trace'))
        if policy['identity']:
            require(result['values']['BW'] is x and result['values']['TC'] is x, 'exact original tensor alias')
    checks.append('BW-branches-identity-near-zero-expansion-and-TC')
    for description, xx, mm, pp in [('M1', x[:4], mass[:4], list('abcd')),
                                    ('single-parent', x, mass, ['p']*len(x)),
                                    ('constant', x.new_ones((8, 167))*3., x.new_ones(8), ['a']*4+['b']*4)]:
        base = om.moments(xx, mm, pp)
        policy = cal.fit_policy(3., 4., 2.)
        value = cal.transform_class(xx, mm, pp, policy)
        require(value['BW_TC_trace_error'] <= 1e-10 * max(1., base['T_T']), description)
    checks.append('M1-single-parent-constant')
    # C labels have distinct means deliberately; class centering must remove them.
    generated = {}; real = {}
    for label in range(4):
        gx = x[:16] + 100.*label; rx = x[:4] + 100.*label
        generated[label] = dict(x=gx, mass=mass[:16], parent_ids=['p%d' % (i//4) for i in range(16)])
        real[label] = dict(x=rx, mass=mass[:4], parent_ids=['anonymous%d' % i for i in range(4)])
    fitted = cal.fit_c(generated, real)
    shifted = cal.fit_c({k:dict(v, x=v['x'] - 100.*k) for k,v in generated.items()},
                        {k:dict(v, x=v['x'] - 100.*k) for k,v in real.items()})
    for key in ('B_C', 'W_C', 'R_C', 'alpha_B', 'alpha_W'):
        errors.append(close(fitted['policy'][key], shifted['policy'][key], 'business centering ' + key))
    checks.append('C-business-equal-centering-no-cross-side-parent-join')
    # Data wrapper: preserve true C bytes, original objects, labels and masses.
    dx = tensor(rng.normal(size=(36, 167))); dy = tensor([2,3,4,5]+[0]*16+[1]*16, torch.long)
    dm = tensor(rng.uniform(.1, 2., 36)); original = dx.clone()
    members = [dict(class_id=int(dy[i]), parent_token='p%d' % (i//4)) for i in range(36)]
    data = dict(x=dx, y=dy, mass=dm, members=members)
    result = cal.transform_dataset(data, [0,1], cal.fit_policy(3., 4., 2.))
    for design, value in result['datasets'].items():
        require(torch.equal(value['x'][:4], dx[:4]), design + ' C byte identity')
        require(value['y'] is dy and value['mass'] is dm and value['members'] is members,
                design + ' other original objects retained')
    require(torch.equal(dx, original), 'no in-place input mutation')
    checks.append('dataset-C-and-quality-identity-input-not-mutated')
    rejected = 0
    for B, W, R in [(-1., 2., 1.), (1., float('nan'), 1.), (1., 2., float('inf'))]:
        try:
            cal.fit_policy(B, W, R)
        except RuntimeError:
            rejected += 1
    require(rejected == 3, 'invalid traces rejected')
    checks.append('NaN-Inf-negative-traces-hard-error')
    if cuda:
        torch.cuda.synchronize()
    return dict(passed=True, device=str(device), dtype='float64', synthetic_only=True,
                checks=checks, checks_count=len(checks), max_error=max(errors),
                no_data_reads=True, no_training=True, seconds=time.perf_counter()-started)


if __name__ == '__main__':
    import json
    print(json.dumps(dict(cpu=run(cuda=False), cuda=run(cuda=True)), ensure_ascii=False))
