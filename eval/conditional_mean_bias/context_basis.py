"""CMB1 fixed q3 designs. No target, business or identity enters routing."""
from common import *
import hashlib
import math


KINDS = ('CONST', 'LIN', 'LOCAL4', 'FOURIER8')
SEED_BASIS = 20261025
VERSION = 'CMB1-q3-fixed-basis-v1'


def _array(x):
    x = tensor(x)
    require(x.is_cuda and x.dtype == torch.float64 and bool(torch.isfinite(x).all()),
            'CMB1 basis requires finite CUDA float64')
    return x


def _inputs(q_raw, mass=None):
    q = _array(q_raw)
    require(q.ndim == 2 and q.shape[1] == 3 and len(q) > 0, 'CMB1 q3 shape')
    if mass is None:
        return q
    w = _array(mass)
    require(w.shape == (len(q),) and bool((w > 0).all()) and
            abs(float(w.sum()) - 1.) <= 1e-12, 'CMB1 positive normalized visit weights')
    return q, w


def context(q_raw, mass):
    q, w = _inputs(q_raw, mass)
    constant = (q == q[0]).all(0)
    mean = w @ q
    # Exact input constants have an exact mean. Do not let reduction rounding
    # create a fictitious weak direction or clip a genuinely varying input.
    mean = torch.where(constant, q[0], mean)
    sd = ((q - mean).square() * w[:, None]).sum(0).sqrt()
    scale = torch.where(sd < 1e-10, torch.ones_like(sd), sd)
    return dict(mean=mean.detach(), scale=scale.detach(), sd=sd.detach(),
                constant=constant.detach(), scale_replaced=(sd < 1e-10).detach(),
                minimum=q.amin(0).detach(), maximum=q.amax(0).detach(),
                rows=len(q), coordinates=['log1p_F', 'log1p_total_U', 'zero_U_down_fraction'])


def raw_context(frame):
    """Return visit keys and raw q3 in side-local frame encounter order."""
    require(isinstance(frame, pd.DataFrame) and
            {'local_visit', 'U_up', 'U_down'}.issubset(frame.columns), 'CMB1 raw context frame')
    keys, values = [], []
    for key, positions in frame.groupby('local_visit', sort=False).indices.items():
        u = _array(frame.iloc[positions][['U_up', 'U_down']].to_numpy(dtype=np.float64))
        require(bool((u >= 0).all()), 'CMB1 raw pre unique bytes nonnegative')
        keys.append(str(key))
        values.append(torch.stack([torch.log1p(tensor(float(len(u)))), torch.log1p(u.sum()),
                                  (u[:, 1] == 0).to(torch.float64).mean()]))
    require(len(keys) > 0, 'CMB1 raw context empty')
    return keys, torch.stack(values)


def _seed(namespace):
    return int.from_bytes(hashlib.sha256((str(SEED_BASIS) + '|' + namespace).encode()).digest()[:8], 'little')


def _normal():
    # One frozen standard-normal matrix. A scope only changes its bandwidth.
    return tensor(np.random.default_rng(_seed('FOURIER-input')).standard_normal((8, 3)))


def _canonical(q, w):
    a = q.detach().cpu().numpy()
    order = np.lexsort((a[:, 2], a[:, 1], a[:, 0]))
    ix = torch.as_tensor(order, device=q.device, dtype=torch.long)
    return q[ix], w[ix]


def _choice(rng, weight):
    a = weight.detach().cpu().numpy()
    require(np.isfinite(a).all() and np.all(a >= 0) and float(a.sum()) > 0,
            'CMB1 weighted kmeans choice')
    cdf = np.cumsum(a, dtype=np.float64)
    value = float(rng.random()) * float(cdf[-1])
    return min(int(np.searchsorted(cdf, value, side='right')), len(a) - 1)


def _kmeans(q, w):
    q, w = _canonical(q, w)
    unique = torch.unique_consecutive(q, dim=0)
    k = min(4, len(unique))
    require(k >= 1, 'CMB1 positive kmeans centers')
    rng = np.random.default_rng(_seed('LOCAL-init'))
    chosen = [_choice(rng, w)]
    centers = [q[chosen[0]].clone()]
    while len(centers) < k:
        d = (q[:, None] - torch.stack(centers)[None]).square().sum(-1).amin(1)
        selected = _choice(rng, w * d)
        require(float(d[selected]) > 0, 'CMB1 kmeans++ distinct numeric center')
        centers.append(q[selected].clone())
        chosen.append(selected)
    c = torch.stack(centers)
    converged, empty_reseeds = False, 0
    for iteration in range(1, 101):
        guard()
        distances = (q[:, None] - c[None]).square().sum(-1)
        assignment = distances.argmin(1)
        rows, occupied = [], []
        for j in range(k):
            mask = assignment == j
            if bool(mask.any()):
                rows.append((q[mask] * w[mask, None]).sum(0) / w[mask].sum())
                occupied.append(True)
            else:
                rows.append(c[j].clone())
                occupied.append(False)
        new = torch.stack(rows)
        for j in range(k):
            if occupied[j]:
                continue
            other = torch.stack([new[l] for l in range(k) if l != j and occupied[l]])
            require(len(other) > 0, 'CMB1 kmeans all centers empty')
            distance = (q[:, None] - other[None]).square().sum(-1).amin(1)
            score = distance * w
            ix = int(score.argmax())  # first canonical row on a tie
            require(float(distance[ix]) > 0, 'CMB1 empty cluster has no distinct replacement')
            new[j] = q[ix]
            occupied[j] = True
            empty_reseeds += 1
        movement = float((new - c).abs().max())
        threshold = 1e-10 * max(1., float(c.abs().max()))
        c = new
        if movement <= threshold:
            converged = True
            break
    c, _ = _canonical(c, torch.ones(k, device=q.device, dtype=torch.float64) / k)
    return c.detach(), dict(centers=k, unique_inputs=len(unique), iterations=iteration,
                           converged=converged, empty_reseeds=empty_reseeds,
                           max_iterations=100, seed=SEED_BASIS, initialization='weighted-kmeans++-single')


def _bandwidth(q):
    if len(q) < 2:
        return None
    rows = torch.triu_indices(len(q), len(q), offset=1, device=q.device)
    d = (q[rows[0]] - q[rows[1]]).square().sum(1).sqrt()
    d = d[d > 0]
    if len(d) == 0:
        return None
    # numpy/torch quantile's midpoint convention for an even count, not the
    # lower-middle statistic returned by torch.median.
    return float(torch.quantile(d, .5))


def _uncentered(basis, q_raw):
    q_raw = _inputs(q_raw)
    q = (q_raw - basis['context']['mean']) / basis['context']['scale']
    kind = basis['kind']
    if kind == 'CONST' or basis['alias_CONST']:
        return q[:, :0]
    if kind == 'LIN':
        return q
    if kind == 'LOCAL4':
        d = (q[:, None] - basis['centers'][None]).square().sum(-1)
        gate = torch.softmax(-d / (2. * basis['bandwidth'] ** 2), 1)
        return torch.cat([q, gate], 1)
    if kind == 'FOURIER8':
        angle = q @ basis['omega'].T
        spectral = torch.stack([torch.cos(angle), torch.sin(angle)], -1).reshape(len(q), 16)
        return torch.cat([q, spectral / math.sqrt(8.)], 1)
    raise RuntimeError('Unknown CMB1 basis kind: ' + str(kind))


def fit(q_raw, mass, kind):
    guard()
    kind = str(kind).upper()
    require(kind in KINDS, 'CMB1 fixed basis family')
    q_raw, w = _inputs(q_raw, mass)
    ctx = context(q_raw, w)
    q = (q_raw - ctx['mean']) / ctx['scale']
    h = _bandwidth(q) if kind in {'LOCAL4', 'FOURIER8'} else None
    alias = kind == 'CONST' or bool((q_raw == q_raw[0]).all())
    basis = dict(version=VERSION, kind=kind, context=ctx, alias_CONST=alias,
                 bandwidth=h, mass=w.detach().clone(), training_q=q_raw.detach().clone())
    if kind == 'LOCAL4' and not alias:
        require(h is not None and h > 0, 'CMB1 LOCAL bandwidth')
        basis['centers'], basis['kmeans'] = _kmeans(q, w)
    if kind == 'FOURIER8' and not alias:
        require(h is not None and h > 0, 'CMB1 Fourier bandwidth')
        base = _normal()
        basis['omega_base'], basis['omega'] = base.detach(), (base / h).detach()
        basis['omega_base_sha256'] = hashlib.sha256(base.detach().cpu().numpy().tobytes()).hexdigest()
        basis['frequency_seed'] = SEED_BASIS
    raw = _uncentered(basis, q_raw)
    constant = (raw == raw[0]).all(0)
    center = w @ raw
    center = torch.where(constant, raw[0], center)
    basis['feature_center'] = center.detach()
    basis['feature_constant'] = constant.detach()
    psi = raw - center
    if len(constant):
        psi[:, constant] = 0.
    require(bool(torch.isfinite(psi).all()) and float((w @ psi).abs().max()) <= 1e-10
            if psi.shape[1] else True, 'CMB1 basis weighted centering')
    basis['dimensions'] = psi.shape[1]
    return basis, psi.detach()


def transform(basis, q_raw):
    require(basis['version'] == VERSION, 'CMB1 basis version')
    raw = _uncentered(basis, q_raw)
    psi = raw - basis['feature_center']
    # Constant training columns have zero fitted coefficients. Leave query
    # inputs untouched: source extrapolation is not clipped to C support.
    require(bool(torch.isfinite(psi).all()), 'CMB1 nonfinite transformed basis')
    return psi


def support(basis, q_raw):
    q = _inputs(q_raw)
    z = (q - basis['context']['mean']) / basis['context']['scale']
    train = (basis['training_q'] - basis['context']['mean']) / basis['context']['scale']
    result = dict(below=(q < basis['context']['minimum']), above=(q > basis['context']['maximum']),
                  nearest_training_distance=(z[:, None] - train[None]).square().sum(-1).amin(1).sqrt())
    if basis['kind'] == 'LOCAL4' and not basis['alias_CONST']:
        d = (z[:, None] - basis['centers'][None]).square().sum(-1)
        result['gates'] = torch.softmax(-d / (2. * basis['bandwidth'] ** 2), 1)
    return result
