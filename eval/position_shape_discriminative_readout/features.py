"""PSD1 fixed discriminative Fourier features in the final post coordinates.

The basis is fitted once from the caller's authorized real training post rows.
No labels, generated rows, query observations, or file readers are used here.
"""
from common import *
import hashlib


VERSION = 'PSD1-discriminative-RFF-v1'
NAMESPACE = 'PSD1-discriminative-RFF'
PAIRS, INPUT_DIMENSIONS, FEATURE_DIMENSIONS = 32, 167, 64


def _input(x):
    require(torch.is_tensor(x) and x.is_cuda and x.dtype == torch.float64
            and x.ndim == 2 and x.shape[1] == INPUT_DIMENSIONS
            and bool(torch.isfinite(x).all()), 'PSD1 RFF requires finite CUDA64 post167')


def _seed_matrix(seed):
    """A named CPU PCG64 stream, identical for this seed in every scope."""
    seed = int(seed)
    require(seed in tuple(map(int, SEEDS)), 'PSD1 unregistered RFF seed')
    named = hashlib.sha256((NAMESPACE+'|'+str(seed)).encode('utf-8')).digest()
    stream_seed = int.from_bytes(named[:16], 'little')
    z = np.random.Generator(np.random.PCG64(stream_seed)).standard_normal((PAIRS, INPUT_DIMENSIONS))
    return z, stream_seed


def build(reference_x, scope_id):
    """Fit positive-distance lower-median bandwidth from real training post.

    ``reference_x`` is already standardized with the scope's post-only scale.
    Each true visit is present once; the caller certifies its members.  The
    scalar scope id is audit metadata and does not change a frequency seed.
    """
    guard(); _input(reference_x)
    require(len(reference_x) > 1 and isinstance(scope_id, str) and scope_id,
            'PSD1 bandwidth reference/scope missing')
    distances = torch.pdist(reference_x).square()
    positive = distances[distances > 0]
    require(len(positive) > 0 and bool(torch.isfinite(positive).all()),
            'PSD1 bandwidth has no finite strictly positive pair distance')
    # torch.median chooses the lower order statistic for an even number.
    h2 = float(positive.median())
    require(math.isfinite(h2) and h2 > 0, 'PSD1 invalid bandwidth')
    h = math.sqrt(h2)
    maps = {}
    for seed in SEEDS:
        z, stream_seed = _seed_matrix(seed)
        zt = torch.as_tensor(z, device=reference_x.device, dtype=torch.float64)
        omega = zt/h
        require(bool(torch.isfinite(omega).all()), 'PSD1 nonfinite Fourier frequencies')
        maps[str(int(seed))] = dict(seed=int(seed), stream_seed=stream_seed,
            Z=zt, omega=omega, Omega=omega,
            Z_sha256=hashlib.sha256(np.ascontiguousarray(z).tobytes()).hexdigest())
    return dict(version=VERSION, namespace=NAMESPACE, scope_id=scope_id,
        h2=h2, h=h, seedmaps=maps, pairs=PAIRS, input_dimensions=INPUT_DIMENSIONS,
        Fourier_dimensions=FEATURE_DIMENSIONS, dimensions=INPUT_DIMENSIONS+FEATURE_DIMENSIONS,
        reference_rows=len(reference_x), total_pairs=int(distances.numel()),
        positive_pairs=int(positive.numel()), exact_zero_pairs=int((distances == 0).sum()),
        median_policy='lower-median-of-strictly-positive-squared-pdist',
        fitted_from='authorized-unadapted-real-training-source-post-plus-C-post',
        generated_reference_rows=0, label_dependent=False,
        input_centering_or_rescaling=False, frequency_pairs_searched=False)


def fourier(x, basis, seed):
    _input(x)
    require(basis.get('version') == VERSION and basis.get('pairs') == PAIRS
            and basis.get('input_dimensions') == INPUT_DIMENSIONS,
            'PSD1 Fourier basis version/dimension mismatch')
    entry = basis['seedmaps'].get(str(int(seed)))
    require(entry is not None and int(seed) in tuple(map(int, SEEDS)),
            'PSD1 unavailable fixed frequency map')
    omega = entry['omega']
    require(omega.shape == (PAIRS, INPUT_DIMENSIONS)
            and omega.device == x.device and omega.dtype == x.dtype
            and bool(torch.isfinite(omega).all()), 'PSD1 frequency tensor coordinate mismatch')
    angle = x@omega.T
    value = torch.cat([angle.cos(), angle.sin()], dim=1)/math.sqrt(PAIRS)
    require(value.shape == (len(x), FEATURE_DIMENSIONS)
            and bool(torch.isfinite(value).all()), 'PSD1 invalid Fourier output')
    return value


def map_features(x, basis, seed):
    """Map each final material row; callers must not average inputs first."""
    return torch.cat([x, fourier(x, basis, seed)], dim=1)


def feature_audit(x, basis, seed):
    """Independent CPU formula checks a caller-provided legal row sample."""
    value = map_features(x, basis, seed)
    raw = x.detach().cpu().numpy()
    omega = basis['seedmaps'][str(int(seed))]['omega'].detach().cpu().numpy()
    angle = raw@omega.T
    independent = np.concatenate([raw, np.cos(angle)/math.sqrt(PAIRS),
                                   np.sin(angle)/math.sqrt(PAIRS)], axis=1)
    error = float(np.max(np.abs(value.detach().cpu().numpy()-independent)))
    norm_error = float((value[:, INPUT_DIMENSIONS:].square().sum(1)-1).abs().max())
    require(error < 1e-10 and norm_error < 1e-12,
            'PSD1 independent RFF forward/norm identity failed')
    return dict(passed=True, rows=len(x), seed=int(seed), dimensions=value.shape[1],
        independent_numpy_max_error=error, Fourier_unit_norm_squared_error=norm_error,
        direct_post_block_exact=bool(torch.equal(value[:, :INPUT_DIMENSIONS], x)))
