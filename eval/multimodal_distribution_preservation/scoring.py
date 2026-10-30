"""Fixed-distribution MPD1 scorers.  Inputs are caller-authorized CUDA64 tensors.

No loader, query identity, label lookup, fit, clipping, or data-dependent tuning
belongs in this module.  All priors are six equal classes; masses are *within*
class and consequently sum to one for each class, not for the entire support.
"""
from common import *


def _matrix(value, name):
    require(torch.is_tensor(value) and value.is_cuda and value.dtype == torch.float64
            and value.ndim == 2 and bool(torch.isfinite(value).all()),
            'MPD1 '+name+' must be a finite CUDA float64 matrix')
    return value


def validate_support(support):
    z = _matrix(support['values'], 'support values')
    mass, labels = support['mass'], support['labels']
    require(torch.is_tensor(mass) and mass.device == z.device
            and mass.dtype == torch.float64 and mass.shape == (len(z),)
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all()),
            'MPD1 support masses must be positive CUDA64 values')
    require(torch.is_tensor(labels) and labels.device == z.device
            and labels.dtype == torch.long and labels.shape == (len(z),)
            and bool(((labels >= 0)&(labels < 6)).all()), 'MPD1 support labels')
    sums = torch.stack([mass[labels == y].sum() for y in range(6)])
    require(float((sums-1).abs().max()) <= 1e-12,
            'MPD1 support masses must sum to one within every class')
    return z, mass, labels


def whiten(X, L):
    """Rows X become X L^{-T}, for the original covariance Sigma=L L^T."""
    X, L = _matrix(X, 'whitening input'), _matrix(L, 'Cholesky factor')
    require(L.shape == (X.shape[1], X.shape[1]) and L.device == X.device
            and bool((L.diagonal() > 0).all()), 'MPD1 whitening dimension/factor')
    result = torch.linalg.solve_triangular(L, X.T, upper=False).T
    require(bool(torch.isfinite(result).all()), 'MPD1 nonfinite whitening output')
    return result


def distance(X, Z):
    """Squared distances, without norm/dot cancellation or clipping."""
    X, Z = _matrix(X, 'distance queries'), _matrix(Z, 'distance supports')
    require(X.shape[1] == Z.shape[1] and X.device == Z.device,
            'MPD1 distance coordinates differ')
    result = (X[:, None, :]-Z[None, :, :]).square().sum(-1)
    require(bool(torch.isfinite(result).all()), 'MPD1 nonfinite squared distance')
    return result


def kernel_scores(query, support_dict, h=1, diagnostic=False):
    """Return [query,6] log responses plus log(1/6), optionally diagnostics.

    Every class has its own normalized mixture; kernel underflow cannot affect
    the stable logsumexp score.  Responsibilities do not use query true labels.
    """
    query = _matrix(query, 'kernel queries')
    z, mass, labels = validate_support(support_dict)
    h = float(h)
    require(math.isfinite(h) and h > 0, 'MPD1 bandwidth must be finite and positive')
    require(query.shape[1] == z.shape[1] and query.device == z.device,
            'MPD1 kernel query/support coordinates differ')
    scores, entropies, maxima, minima = [], [], [], []
    for y in range(6):
        take = labels == y
        d2 = distance(query, z[take])
        component = mass[take].log()[None, :]-d2/(2*h*h)
        log_response = torch.logsumexp(component, dim=1)
        scores.append(log_response+math.log(1/6))
        if diagnostic:
            log_resp = component-log_response[:, None]
            resp = log_resp.exp()
            entropies.append(-(resp*log_resp).sum(1))
            maxima.append(resp.amax(1))
            minima.append(d2.amin(1))
    result = torch.stack(scores, dim=1)
    require(bool(torch.isfinite(result).all()), 'MPD1 nonfinite kernel log scores')
    if not diagnostic:
        return result
    details = dict(entropy=torch.stack(entropies, 1),
                   maxresp=torch.stack(maxima, 1),
                   min_distance=torch.stack(minima, 1))
    require(all(bool(torch.isfinite(v).all()) for v in details.values()),
            'MPD1 nonfinite kernel responsibility diagnostics')
    return result, details


def gauss_from_content(support):
    """The moment-matched N(mean, I+B) for the h=1 CONTENT mixture.

    The low-rank factor has one column per content, including its square-root
    mass.  It matches the smoothed CONTENT distribution, *not* the EMP moments.
    """
    z, mass, labels = validate_support(support)
    means, factors, choleskys, determinants = [], [], [], []
    for y in range(6):
        take = labels == y
        values, pi = z[take], mass[take]
        mean = pi@values
        factor = (values-mean).T*pi.sqrt()[None, :]
        small = torch.eye(len(values), dtype=z.dtype, device=z.device)+factor.T@factor
        chol, info = torch.linalg.cholesky_ex(small)
        require(int(info) == 0, 'MPD1 GAUSS small Cholesky failed; no jitter')
        logdet = 2*chol.diagonal().log().sum()
        means.append(mean)
        factors.append(factor)
        choleskys.append(chol)
        determinants.append(logdet)
    return dict(means=torch.stack(means), factors=factors, small_cholesky=choleskys,
                logdet=torch.stack(determinants), bandwidth=1.,
                covariance_definition='I+weighted-between-content-population-covariance')


def gaussian_scores(query, gauss, dense=False):
    """Score the moment Gaussian, with its mandatory class-specific logdet.

    Woodbury quadratic uses ||v-Ut||^2+||t||^2, t=(I+U^TU)^{-1}U^Tv,
    rather than subtracting two nearly equal large positive terms.  This is the
    same quadratic, but nonnegative by construction without numerical clipping.
    """
    query = _matrix(query, 'Gaussian queries')
    means = _matrix(gauss['means'], 'Gaussian means')
    require(means.shape == (6, query.shape[1]) and means.device == query.device
            and float(gauss['bandwidth']) == 1., 'MPD1 Gaussian metric mismatch')
    result = []
    for y in range(6):
        residual = query-means[y]
        factor = gauss['factors'][y]
        if dense:
            cov = torch.eye(query.shape[1], dtype=query.dtype, device=query.device)
            cov = cov+factor@factor.T
            chol, info = torch.linalg.cholesky_ex(cov)
            require(int(info) == 0, 'MPD1 GAUSS dense Cholesky failed; no jitter')
            whitened = torch.linalg.solve_triangular(chol, residual.T, upper=False).T
            quadratic = whitened.square().sum(1)
            logdet = 2*chol.diagonal().log().sum()
        else:
            rhs = residual@factor
            t = torch.cholesky_solve(rhs.T, gauss['small_cholesky'][y]).T
            quadratic = (residual-t@factor.T).square().sum(1)+t.square().sum(1)
            logdet = gauss['logdet'][y]
        result.append(-.5*(quadratic+logdet)+math.log(1/6))
    result = torch.stack(result, 1)
    require(bool(torch.isfinite(result).all()), 'MPD1 Gaussian nonfinite scores')
    return result
