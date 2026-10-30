"""Pure finite-ensemble diagnostics; no package reads, fitting or density claims.

All pair terms use the registered V statistic (including the diagonal, M**2
denominator).  The object scored is the finite empirical forecast itself.
Functions accept NumPy arrays or CPU/CUDA tensors and compute in float64.
"""
import math
import numpy as np
import torch
import torch.nn.functional as F

BLOCKS = {'H96': slice(0, 96), 'T11': slice(96, 107), 'Q60': slice(107, 167)}


def _check(ok, message):
    if not bool(ok):
        raise ValueError(message)


def _tensor(value, device=None):
    if torch.is_tensor(value):
        return value.to(device=device or value.device, dtype=torch.float64)
    return torch.as_tensor(np.asarray(value), device=device, dtype=torch.float64)


def _inputs(samples, truth, scale=None):
    x = _tensor(samples)
    y = _tensor(truth, x.device)
    _check(x.ndim == 2 and len(x) > 0 and y.shape == x.shape[1:],
           'Expected [M,D] forecast and [D] truth')
    _check(torch.isfinite(x).all() and torch.isfinite(y).all(), 'Nonfinite forecast/truth')
    s = torch.ones_like(y) if scale is None else _tensor(scale, x.device)
    _check(s.shape == y.shape and torch.isfinite(s).all() and (s > 0).all(),
           'Scale must be fixed, finite, positive and [D]')
    return x, y, s


def crps(samples, truth):
    """Per-coordinate empirical CRPS, exactly the M**2 V-statistic definition."""
    x, y, _ = _inputs(samples, truth)
    m = len(x)
    ordered = x.sort(dim=0).values
    coeff = 2*torch.arange(1, m+1, device=x.device, dtype=x.dtype)-m-1
    half_pair_mean = (coeff[:, None]*ordered).sum(0)/(m*m)
    return (x-y).abs().mean(0)-half_pair_mean


def energy_score(samples, truth, scale=None):
    """Euclidean distance after training-scale normalization and /sqrt(D)."""
    x, y, s = _inputs(samples, truth, scale)
    z = x/s
    target = y/s
    first = torch.linalg.vector_norm(z-target, dim=1).mean()
    # Avoid GEMM distance cancellation creating a nonzero diagonal.
    pair = torch.cdist(z, z, p=2, compute_mode='donot_use_mm_for_euclid_dist').mean()
    return (first-.5*pair)/math.sqrt(x.shape[1])


def empirical_quantiles(samples, levels):
    """Generalized inverse empirical CDF; no interpolation between atoms."""
    x = _tensor(samples)
    q = _tensor(levels, x.device)
    _check(x.ndim == 2 and len(x) > 0 and q.ndim == 1,
           'Quantile expects [M,D] and a level vector')
    _check(torch.isfinite(x).all() and torch.isfinite(q).all() and
           ((q >= 0)&(q <= 1)).all(), 'Invalid quantile input')
    cdf = torch.arange(1, len(x)+1, device=x.device, dtype=x.dtype)/len(x)
    index = torch.searchsorted(cdf, q, right=False).clamp_max(len(x)-1)
    return x.sort(dim=0).values[index]


def interval_diagnostics(samples, truth, scale=None, levels=(.8, .9)):
    x, y, s = _inputs(samples, truth, scale)
    result = {}
    for level in levels:
        _check(0 < level < 1, 'Coverage level outside (0,1)')
        a = (1-level)/2
        lower, upper = empirical_quantiles(x, [a, 1-a])
        cover = (y >= lower)&(y <= upper)
        result[f'{int(round(level*100))}'] = dict(
            coverage=float(cover.to(x.dtype).mean()),
            width_standardized=float(((upper-lower)/s).mean()),
            coverage_by_coordinate=cover.cpu().tolist(),
            lower=lower.cpu().tolist(), upper=upper.cpu().tolist())
    return result


def score_representation(samples, truth, scale):
    """Fixed Z167-POS blocks; returns JSON-compatible descriptive statistics."""
    x, y, s = _inputs(samples, truth, scale)
    _check(x.shape[1] == 167, 'Frozen representation must have 167 coordinates')
    result = dict(M=len(x), dimensions=167, pair_denominator='M^2',
                  empirical_distribution=True)
    for name, ix in {'ALL167': slice(0, 167), **BLOCKS}.items():
        xx, yy, ss = x[:, ix], y[ix], s[ix]
        cs = crps(xx, yy)
        result[name] = dict(
            crps_mean_raw=float(cs.mean()),
            crps_mean_standardized=float((cs/ss).mean()),
            energy=float(energy_score(xx, yy, ss)),
            mean_error_standardized=float((((xx.mean(0)-yy)/ss).square()).mean()),
            crps_by_coordinate=cs.cpu().tolist(),
            coverage=interval_diagnostics(xx, yy, ss))
    return result


def variance_covariance(samples):
    """Population covariance of the finite forecast, not an iid uncertainty CI."""
    x = _tensor(samples)
    _check(x.ndim == 2 and len(x) > 0 and torch.isfinite(x).all(),
           'Covariance expects finite [M,D]')
    centered = x-x.mean(0)
    covariance = centered.T@centered/len(x)
    return dict(M=len(x), mean=x.mean(0).cpu().tolist(),
                variance=covariance.diag().cpu().tolist(),
                covariance=covariance.cpu().tolist(), denominator='M')


def task_distortion(real_logits, generated_logits, label=None):
    """A caller-owned frozen probe; optional labels only after scoring seal.

    This function never evaluates a classifier, obtains a label or selects a
    generator.  It only summarizes explicitly supplied logits.
    """
    z = _tensor(generated_logits)
    real = _tensor(real_logits, z.device)
    _check(z.ndim == 2 and z.shape[1] == 6 and len(z) > 0 and real.shape == (6,),
           'Probe requires [M,6] and [6] logits')
    _check(torch.isfinite(z).all() and torch.isfinite(real).all(), 'Nonfinite probe logits')
    centered = z-z.mean(1, keepdim=True)
    rc = real-real.mean()
    result = dict(
        expected_centered_logit_error=(centered.mean(0)-rc).cpu().tolist(),
        centered_logit_MSE=float((centered-rc).square().mean()),
        mean_probability=(z.softmax(1).mean(0)).cpu().tolist(),
        real_probability=real.softmax(0).cpu().tolist())
    if label is not None:
        label = int(label)
        _check(0 <= label < 6, 'Invalid six-class label')
        competitors = [j for j in range(6) if j != label]
        margins = z[:, label, None]-z[:, competitors]
        rm = real[label]-real[competitors]
        ce = -z.log_softmax(1)[:, label]
        real_ce = -real.log_softmax(0)[label]
        result.update(label=label, competitors=competitors,
                      expected_margin=margins.mean(0).cpu().tolist(),
                      real_margin=rm.cpu().tolist(),
                      expected_margin_error=(margins.mean(0)-rm).cpu().tolist(),
                      margin_MSE=float((margins-rm).square().mean()),
                      expected_CE=float(ce.mean()), real_CE=float(real_ce),
                      signed_CE_gap=float(ce.mean()-real_ce),
                      absolute_expected_CE_gap=float((ce.mean()-real_ce).abs()),
                      expected_absolute_CE_gap=float((ce-real_ce).abs().mean()))
    return result
