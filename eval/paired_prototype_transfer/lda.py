"""PTP1 shared-metric prototype classifier; post-only CUDA FP64 inference."""
from common import *
import weakref

_FACTORS = {}


def factor(sigma):
    """One shared Cholesky for multiple prototype arms with the same tensor."""
    key = (str(sigma.device), str(sigma.dtype), sigma.data_ptr(), sigma._version,
           tuple(sigma.shape))
    cached = _FACTORS.get(key)
    if cached is not None and cached[0]() is sigma:
        return cached[1], cached[2], True
    require(sigma.is_cuda and sigma.dtype == torch.float64
            and sigma.ndim == 2 and sigma.shape[0] == sigma.shape[1]
            and bool(torch.isfinite(sigma).all()), 'PTP1 LDA invalid covariance')
    error = float((sigma-sigma.T).abs().max())
    require(error <= 1e-10*max(1., float(sigma.abs().max())),
            'PTP1 LDA covariance symmetry gate')
    require(float(sigma.trace()/len(sigma)) > 1e-12,
            'PTP1 LDA degenerate metric')
    chol, info = torch.linalg.cholesky_ex(sigma)
    require(int(info) == 0, 'PTP1 LDA Cholesky failed; no jitter permitted')
    detail = dict(cholesky_info=int(info), covariance_symmetry_error=error)
    _FACTORS[key] = (weakref.ref(sigma), chol, detail)
    if len(_FACTORS) > 24:
        for old in list(_FACTORS)[:-16]:
            _FACTORS.pop(old, None)
    return chol, detail, False


def _score_check(means, sigma, weight, bias, chol):
    # A fixed set covers the centers and off-center positions; this is an
    # algebraic check, not fitting, query selection, or a posterior calibration.
    probes = torch.cat([means, -means, torch.zeros_like(means[:1])])
    affine = probes@weight.T+bias
    delta = probes[:, None]-means[None]
    rhs = delta.reshape(-1, means.shape[1]).T
    inverse = torch.cholesky_solve(rhs, chol).T.reshape(delta.shape)
    distance = -.5*(delta*inverse).sum(-1)+math.log(1/6)
    affine_centered = affine-affine.mean(1, keepdim=True)
    distance_centered = distance-distance.mean(1, keepdim=True)
    error = float((affine_centered-distance_centered).abs().max())
    scale = max(1., float(affine.abs().max()), float(distance.abs().max()))
    require(error <= 1e-10*scale, 'PTP1 LDA affine/Mahalanobis score replay')
    p = affine.softmax(1)
    probability_error = float((p.sum(1)-1).abs().max())
    require(bool(torch.isfinite(p).all()) and probability_error <= 1e-12,
            'PTP1 LDA probability gate')
    return dict(score_replay_error=error, score_scale=scale,
                score_replay_tolerance=1e-10*scale,
                probability_sum_error=probability_error, algebraic_probe_rows=len(probes))


def fit(means, sigma_gamma, mu, scale, context=None):
    """Return (model, audit), retaining exact shared coordinates and metric."""
    guard()
    require(means.is_cuda and means.dtype == torch.float64 and means.ndim == 2
            and means.shape[0] == 6 and bool(torch.isfinite(means).all()),
            'PTP1 LDA means must be six finite CUDA float64 centers')
    require(sigma_gamma.shape == (means.shape[1], means.shape[1])
            and mu.shape == scale.shape == (means.shape[1],)
            and mu.is_cuda and scale.is_cuda and mu.dtype == scale.dtype == torch.float64
            and bool(torch.isfinite(mu).all()) and bool(torch.isfinite(scale).all())
            and bool((scale > 0).all()), 'PTP1 LDA coordinate/metric mismatch')
    chol, detail, reused = factor(sigma_gamma)
    weight = torch.cholesky_solve(means.T, chol).T
    residual = sigma_gamma@weight.T-means.T
    relative = residual.abs().amax(0)/means.abs().amax(1).clamp_min(1e-30)
    require(float(relative.max()) <= 1e-10, 'PTP1 LDA linear solve residual')
    bias = -.5*(means*weight).sum(1)+math.log(1/6)
    require(bool(torch.isfinite(weight).all()) and bool(torch.isfinite(bias).all()),
            'PTP1 LDA nonfinite affine parameters')
    replay = _score_check(means, sigma_gamma, weight, bias, chol)
    audit = dict(context or {}, accepted=True, dimensions=means.shape[1],
                 classes=6, class_prior=1/6, device=str(means.device), dtype='float64',
                 relative_infinity_residual_max=float(relative.max()),
                 per_class_relative_infinity_residual=relative.detach().cpu().tolist(),
                 shared_cholesky_reused=reused, **detail, **replay)
    model = dict(weight=weight.detach(), bias=bias.detach(),
                 mu=mu.detach(), scale=scale.detach(), means=means.detach(),
                 covariance=sigma_gamma.detach())
    return model, audit


def predict(model, raw):
    """Only a caller-authorized post tensor enters prediction; no metadata."""
    require(torch.is_tensor(raw) and raw.is_cuda and raw.dtype == torch.float64
            and raw.ndim == 2 and raw.shape[1] == len(model['mu'])
            and bool(torch.isfinite(raw).all()), 'PTP1 inference expects finite CUDA64 post')
    z = ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
    p = z.softmax(1)
    require(bool(torch.isfinite(z).all()) and bool(torch.isfinite(p).all())
            and float((p.sum(1)-1).abs().max()) <= 1e-12,
            'PTP1 inference probability gate')
    return z
