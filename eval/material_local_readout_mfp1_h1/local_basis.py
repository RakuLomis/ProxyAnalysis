"""MFP1 fixed post gates and finite-rank whitened local T11 design.

Production is CUDA float64 only.  Explicit ``synthetic=True`` enables CPU
mathematical tests and never enables readers or model fitting.
"""
from __future__ import annotations

import math
import numpy as np
import torch

try:
    from . import post_context
except ImportError:
    import post_context

VERSION = 'MFP1-fixed-local-total-experts-v1'
SEEDS = (2026110101, 2026110102, 2026110103)
MAX_ITER = 100
MOVE_TOL = 1e-10
RANK_TOL = 1e-10


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 local basis: ' + str(message))


def _guard(guard):
    if guard is not None:
        guard()


def _mass(x, mass):
    require(torch.is_tensor(mass) and mass.device == x.device
            and mass.dtype == torch.float64 and mass.shape == (len(x),)
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and abs(float(mass.sum()) - 1.) <= 1e-12,
            'positive normalized float64 reference mass on input device')


def _canonical(q, mass):
    # Canonical row order makes the seeded fit invariant to input encounter
    # order. Identical numerical points are merged for weighted kmeans++.
    unique, inverse = torch.unique(q, dim=0, sorted=True, return_inverse=True)
    weights = torch.zeros(len(unique), dtype=q.dtype, device=q.device)
    weights.scatter_add_(0, inverse, mass)
    return unique, weights


def _deterministic_cdf(weights):
    """CUDA64 prefix sums through a fixed triangular matrix product.

    CUDA cumsum is not admitted by strict deterministic mode on the project's
    Torch build.  This small (at most 192-row) reference calculation stays on
    its original device and uses the same exact-arithmetic prefix definition.
    No warn-only mode, host CDF, jitter, or sampling-policy change is involved.
    """
    require(weights.ndim == 1 and len(weights) > 0 and weights.dtype == torch.float64
            and bool(torch.isfinite(weights).all()) and bool((weights >= 0).all()),
            'finite nonnegative CUDA64 kmeans++ prefix input')
    index = torch.arange(len(weights), device=weights.device)
    lower = (index[:, None] >= index[None, :]).to(weights.dtype)
    return lower @ weights


def _weighted_choice(rng, weights):
    cdf = _deterministic_cdf(weights)
    total = float(cdf[-1])
    require(math.isfinite(total) and total > 0., 'positive kmeans++ sampling mass')
    draw = rng.random() * total
    index = int(torch.searchsorted(cdf, cdf.new_tensor(draw), right=True))
    return min(index, len(weights) - 1)


def _kmeans(q, mass, seed, guard):
    unique, weights = _canonical(q, mass)
    k = min(4, len(unique))
    if k == 1:
        return unique.detach(), dict(k=1, unique_inputs=1, iterations=0,
                                    converged=True, empty_reseeds=0)
    rng = np.random.Generator(np.random.PCG64(seed))
    centers = [unique[_weighted_choice(rng, weights)].clone()]
    while len(centers) < k:
        _guard(guard)
        d = (unique[:, None] - torch.stack(centers)[None]).square().sum(-1).amin(1)
        index = _weighted_choice(rng, weights * d)
        require(float(d[index]) > 0., 'distinct kmeans++ center')
        centers.append(unique[index].clone())
    centers = torch.stack(centers)
    reseeds, converged, movement = 0, False, None
    for iteration in range(1, MAX_ITER + 1):
        _guard(guard)
        distances = (unique[:, None] - centers[None]).square().sum(-1)
        assignment = distances.argmin(1)
        updated, occupied = [], []
        for j in range(k):
            take = assignment == j
            occupied.append(bool(take.any()))
            updated.append((weights[take, None] * unique[take]).sum(0) / weights[take].sum()
                           if occupied[-1] else centers[j].clone())
        new = torch.stack(updated)
        for j in range(k):
            if occupied[j]:
                continue
            other = new[torch.tensor(occupied, device=q.device, dtype=torch.bool)]
            require(len(other) > 0, 'at least one occupied cluster')
            d = (unique[:, None] - other[None]).square().sum(-1).amin(1)
            index = int((weights * d).argmax())
            require(float(d[index]) > 0., 'distinct empty-cluster replacement')
            new[j], occupied[j] = unique[index], True
            reseeds += 1
        movement = float((new - centers).abs().max())
        tolerance = MOVE_TOL * max(1., float(centers.abs().max()))
        centers = new
        if movement <= tolerance:
            converged = True
            break
    require(converged, 'kmeans did not converge within the fixed 100-step budget')
    # Sort center labels without changing fitted geometric gates.
    centers = torch.unique(centers, dim=0, sorted=True)
    require(len(centers) == k, 'fitted center collision is a numerical error')
    return centers.detach(), dict(k=k, unique_inputs=len(unique), iterations=iteration,
                                  converged=True, empty_reseeds=reseeds,
                                  movement=movement, movement_tolerance=tolerance)


def contrast(k, like):
    """Deterministic Helmert columns Q: Q'Q=I, QQ'=I-11'/K."""
    q = like.new_zeros((k, max(0, k - 1)))
    for j in range(k - 1):
        norm = math.sqrt((j + 1) * (j + 2))
        q[:j + 1, j] = 1. / norm
        q[j + 1, j] = -(j + 1) / norm
    return q


def _validate_basis(x, basis, synthetic):
    post_context.validate(x, synthetic=synthetic)
    require(basis.get('version') == VERSION and basis.get('post_context_version') == post_context.VERSION,
            'basis and post-context versions')
    require(basis['q_mean'].device == x.device and basis['q_mean'].dtype == x.dtype,
            'basis device and dtype must match actual rows')


def gates(x, basis, *, synthetic=False):
    _validate_basis(x, basis, synthetic)
    q, _ = post_context.extract(x, synthetic=synthetic)
    if basis['k'] == 1:
        return x.new_ones((len(x), 1))
    q = (q - basis['q_mean']) / basis['q_scale']
    distances = (q[:, None] - basis['centers'][None]).square().sum(-1)
    p = torch.softmax(-distances / (2. * basis['bandwidth'] ** 2), dim=1)
    require(bool(torch.isfinite(p).all()), 'nonfinite gate probability')
    return p


def raw_features(x, basis, *, synthetic=False):
    p = gates(x, basis, synthetic=synthetic)
    _, t = post_context.extract(x, synthetic=synthetic)
    r = (p - basis['gate_mean']) @ basis['contrast']
    augmented = torch.cat((x.new_ones((len(x), 1)), t), dim=1)
    return (r[:, :, None] * augmented[:, None, :]).reshape(len(x), 12 * (basis['k'] - 1))


def _whitening(centered, mass, guard=None):
    """Same covariance eigensystem, computed without squaring its condition.

    For A=sqrt(w)*U_centered, covariance=A.T@A and d=s**2. Thin
    SVD preserves the registered covariance threshold and whitening operator;
    it avoids cancellation introduced by first forming the Gram matrix.
    """
    dimensions = centered.shape[1]
    if not dimensions:
        return dict(eigenvalues=centered.new_empty(0),
                    eigenvalue_keep=torch.empty(0, device=centered.device, dtype=torch.bool),
                    rank_threshold=RANK_TOL, whitener=centered.new_empty((0, 0)))
    _guard(guard)
    weighted = mass.sqrt()[:, None] * centered
    _, singular, vh = torch.linalg.svd(weighted, full_matrices=False)
    # Match the old ascending eigenvalue and deterministic sign convention.
    modes = singular.square().flip(0)
    vectors = vh.flip(0).T
    threshold = RANK_TOL * max(1., float(modes.max()))
    mode_keep = modes > threshold
    indices = vectors.abs().argmax(0)
    signs = torch.sign(vectors[indices, torch.arange(len(modes), device=centered.device)])
    vectors = vectors * signs[None]
    whitener = vectors[:, mode_keep] / modes[mode_keep].sqrt()[None]
    # Thin SVD omits an exact nullspace when rows<columns. Preserve the full
    # covariance eigenvalue metadata without constructing arbitrary null modes.
    omitted = dimensions - len(modes)
    eigenvalues = torch.cat((centered.new_zeros(omitted), modes))
    return dict(eigenvalues=eigenvalues.detach(), eigenvalue_keep=(eigenvalues > threshold).detach(),
                rank_threshold=threshold, whitener=whitener.detach())


@torch.no_grad()
def fit(x_ref, mass, seed, guard=None, *, synthetic=False):
    post_context.validate(x_ref, synthetic=synthetic)
    _mass(x_ref, mass)
    require(not isinstance(seed, bool) and seed in SEEDS, 'registered fixed gate seed')
    _guard(guard)
    q, _ = post_context.extract(x_ref, synthetic=synthetic)
    constant = (q == q[0]).all(0)
    mean = torch.where(constant, q[0], mass @ q)
    sd = ((q - mean).square() * mass[:, None]).sum(0).sqrt()
    scale = torch.where(sd < 1e-10, torch.ones_like(sd), sd)
    normalized = (q - mean) / scale
    centers, km = _kmeans(normalized, mass, int(seed), guard)
    k = len(centers)
    bandwidth = None
    positive_pairs, total_pairs = 0, len(q) * (len(q) - 1) // 2
    if k > 1:
        distances = torch.pdist(normalized)
        positive = distances[distances > 0.]
        require(len(positive) > 0 and bool(torch.isfinite(positive).all()),
                'K>1 needs finite positive reference pair distances')
        bandwidth = float(torch.quantile(positive, .5, interpolation='linear'))
        positive_pairs = len(positive)
        require(math.isfinite(bandwidth) and bandwidth > 0., 'positive finite gate bandwidth')
    basis = dict(version=VERSION, post_context_version=post_context.VERSION, seed=int(seed),
                 k=k, q_indices=list(post_context.Q_INDICES), t11_slice=list(post_context.T_SLICE),
                 q_mean=mean.detach(), q_scale=scale.detach(), q_sd=sd.detach(),
                 q_constant=constant.detach(), q_scale_replaced=(sd < 1e-10).detach(),
                 q_min=q.amin(0).detach(), q_max=q.amax(0).detach(),
                 centers=centers, bandwidth=bandwidth,
                 contrast=contrast(k, x_ref).detach(), kmeans=km,
                 reference_rows=len(x_ref), positive_pairs=positive_pairs, total_pairs=total_pairs,
                 bandwidth_policy='linear-quantile(.5)-positive-euclidean-reference-pairs',
                 synthetic_only=bool(synthetic))
    p = gates(x_ref, basis, synthetic=synthetic)
    basis['gate_mean'] = (mass @ p).detach()
    u = raw_features(x_ref, basis, synthetic=synthetic)
    local_mean = mass @ u
    centered = u - local_mean
    whitening = _whitening(centered, mass, guard)
    eigenvalues, keep = whitening['eigenvalues'], whitening['eigenvalue_keep']
    threshold, whitener = whitening['rank_threshold'], whitening['whitener']
    rank = int(keep.sum())
    basis.update(local_mean=local_mean.detach(), whitener=whitener.detach(),
                 eigenvalues=eigenvalues.detach(), eigenvalue_keep=keep.detach(),
                 rank_threshold=threshold, rank=rank, dimensions=rank,
                 numerical_factorization='weighted-design-thin-SVD',
                 raw_dimensions=u.shape[1], final_dimensions=167 + rank,
                 alias_LR=rank == 0, alias_reason='K1' if k == 1 else ('zero_rank' if rank == 0 else None))
    _guard(guard)
    return basis


def transform(x, basis, *, synthetic=False):
    """Return only psi; the caller retains the original 167 columns exactly."""
    u = raw_features(x, basis, synthetic=synthetic)
    result = (u - basis['local_mean']) @ basis['whitener']
    require(bool(torch.isfinite(result).all()), 'nonfinite local features')
    return result


@torch.no_grad()
def audit(x_ref, mass, basis, *, synthetic=False):
    """Reference algebra, whitening, and independent NumPy formula replay."""
    _validate_basis(x_ref, basis, synthetic)
    _mass(x_ref, mass)
    p = gates(x_ref, basis, synthetic=synthetic)
    psi = transform(x_ref, basis, synthetic=synthetic)
    k, rank = basis['k'], basis['rank']
    q = basis['contrast']
    eye = torch.eye(max(0, k - 1), dtype=x_ref.dtype, device=x_ref.device)
    contrast_error = float((q.T @ q - eye).abs().max()) if k > 1 else 0.
    projector = torch.eye(k, dtype=x_ref.dtype, device=x_ref.device) - x_ref.new_ones((k, k)) / k
    contrast_projector_error = float((q @ q.T - projector).abs().max())
    mass_error = float((p.sum(1) - 1.).abs().max())
    mean_error = float((mass @ psi).abs().max()) if rank else 0.
    covariance_error = float((psi.T @ (mass[:, None] * psi) - torch.eye(
        rank, device=x_ref.device, dtype=x_ref.dtype)).abs().max()) if rank else 0.
    xn = x_ref.detach().cpu().numpy()
    array = lambda key: basis[key].detach().cpu().numpy()
    if k == 1:
        pn = np.ones((len(xn), 1))
    else:
        qn = (xn[:, list(post_context.Q_INDICES)] - array('q_mean')) / array('q_scale')
        logits = -np.sum((qn[:, None] - array('centers')[None]) ** 2, axis=2) / (2. * basis['bandwidth'] ** 2)
        ex = np.exp(logits - logits.max(axis=1, keepdims=True))
        pn = ex / ex.sum(axis=1, keepdims=True)
    rn = (pn - array('gate_mean')) @ array('contrast')
    an = np.concatenate((np.ones((len(xn), 1)), xn[:, 96:107]), axis=1)
    un = (rn[:, :, None] * an[:, None, :]).reshape(len(xn), 12 * (k - 1))
    expected = (un - array('local_mean')) @ array('whitener')
    replay_error = float(np.max(np.abs(expected - psi.cpu().numpy()))) if rank else 0.
    require(contrast_error < 1e-12 and contrast_projector_error < 1e-12 and mass_error < 1e-12,
            'gate/contrast algebra audit')
    require(mean_error < 1e-9 and covariance_error < 1e-8 and replay_error < 1e-8,
            'reference centering/whitening and independent NumPy audit')
    return dict(passed=True, seed=basis['seed'], k=k, rank=rank,
                numerical_factorization=basis['numerical_factorization'],
                raw_dimensions=basis['raw_dimensions'], alias_LR=basis['alias_LR'],
                gate_mass_error=mass_error, contrast_error=contrast_error,
                contrast_projector_error=contrast_projector_error,
                centered_mean_error=mean_error, whitened_covariance_error=covariance_error,
                independent_numpy_max_error=replay_error,
                kmeans=basis['kmeans'], rank_threshold=basis['rank_threshold'])
