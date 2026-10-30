"""TD1 score-only linear block interventions, with explicit off-manifold flags.

No feature mixtures are exported as training data.  Pure functions accept
CPU/CUDA tensors; the real TD1 runner supplies CUDA float64 inputs.
"""
import numpy as np
import torch

BLOCKS = {'H96': slice(0, 96), 'T11': slice(96, 107), 'Q60': slice(107, 167)}


def _require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def _tensor(x, device=None):
    if torch.is_tensor(x):
        return x.to(device=device or x.device, dtype=torch.float64)
    return torch.as_tensor(np.asarray(x), device=device, dtype=torch.float64)


def _features(real, generated, weight, scale):
    g = _tensor(generated)
    r, w, s = (_tensor(v, g.device) for v in [real, weight, scale])
    _require(g.ndim == 3 and g.shape[1] > 0 and g.shape[2] == 167
             and r.shape == (g.shape[0], 167), 'Expected [N,M,167] and [N,167] features')
    _require(w.shape == (6, 167) and s.shape == (167,) and (s > 0).all(),
             'Frozen six-class probe shape/scale')
    _require(all(torch.isfinite(v).all() for v in [g, r, w, s]), 'Nonfinite block input')
    return r, g, w, s


def _labels(y, n, device):
    raw = torch.as_tensor(y, device=device)
    labels = raw.to(dtype=torch.long)
    _require(labels.shape == (n,) and (raw == labels).all()
             and ((labels >= 0)&(labels < 6)).all(), 'Invalid six-class labels')
    return labels


def scaled_equal(left, right, *expanded, message='TD1 numerical identity'):
    """Registered 1e-10 * (1 + sum absolute expanded participating terms)."""
    a = _tensor(left)
    b = _tensor(right, a.device)
    terms = expanded if expanded else (a, b)
    scale = torch.zeros_like(a)
    for value in terms:
        scale = scale+_tensor(value, a.device).abs()
    tolerance = 1e-10*(1+scale)
    error = (a-b).abs()
    _require(torch.isfinite(error).all() and (error <= tolerance).all(), message)
    return dict(max_absolute_error=float(error.max()),
                max_error_over_tolerance=float((error/tolerance).max()))


def block_margins(real, generated, weight, scale, labels,
                  real_logits=None, generated_logits=None):
    """All five competitors; returns [N,M,5,3] signed block effects.

    The squared-error table contains signed cross moments, not causal shares.
    """
    r, g, w, s = _features(real, generated, weight, scale)
    y = _labels(labels, len(r), g.device)
    classes = torch.arange(6, device=g.device).expand(len(r), 6)
    competitors = classes[classes != y[:, None]].reshape(len(r), 5)
    difference = w[y, None, :]-w[competitors]
    standardized = (g-r[:, None, :])/s
    effects = torch.stack([
        torch.einsum('nmd,nkd->nmk', standardized[:, :, ix], difference[:, :, ix])
        for ix in BLOCKS.values()], -1)
    total = effects.sum(-1)
    if real_logits is not None and generated_logits is not None:
        rl, gl = _tensor(real_logits, g.device), _tensor(generated_logits, g.device)
        _require(rl.shape == (len(r), 6) and gl.shape == (*g.shape[:2], 6),
                 'Saved logit shape differs from block features')
        target = gl.gather(2, y[:, None, None].expand(-1, g.shape[1], 1)).squeeze(-1)
        wrong = gl.gather(2, competitors[:, None, :].expand(-1, g.shape[1], -1))
        real_margin = rl.gather(1, y[:, None])-rl.gather(1, competitors)
        direct = target[:, :, None]-wrong-real_margin[:, None, :]
    else:
        direct = torch.einsum('nmd,nkd->nmk', standardized, difference)
        real_margin = None
    margin_audit = scaled_equal(total, direct, direct, *effects.unbind(-1),
                               message='Five-competitor block margin replay')
    diagonal = effects.square().mean(1)
    cross = torch.stack([(effects[:, :, :, a]*effects[:, :, :, b]).mean(1)
                         for a, b in [(0, 1), (0, 2), (1, 2)]], -1)
    direct_square = direct.square().mean(1)
    reconstructed_square = diagonal.sum(-1)+2*cross.sum(-1)
    square_audit = scaled_equal(direct_square, reconstructed_square,
                               direct_square, *diagonal.unbind(-1), *(2*cross).unbind(-1),
                               message='Block square/cross moment replay')
    return dict(competitors=competitors, effects=effects, total=direct,
                real_margin=real_margin, diagonal_moments=diagonal,
                cross_moments=cross, square_error=direct_square,
                mean_effect=effects.mean(1), margin_audit=margin_audit,
                square_audit=square_audit)


def oracle_eight(real, generated, weight, bias, mu, scale, labels,
                 real_logits=None, generated_logits=None):
    """Eight fixed masks; bit 0/1/2 selects GENERATED H96/T11/Q60.

    The caller is a source-only score consumer.  This function returns logits
    and scoring values, not the hybrid feature arrays.
    """
    r, g, w, s = _features(real, generated, weight, scale)
    b, center = _tensor(bias, g.device), _tensor(mu, g.device)
    _require(b.shape == (6,) and center.shape == (167,)
             and torch.isfinite(b).all() and torch.isfinite(center).all(),
             'Frozen probe bias/mean changed')
    y = _labels(labels, len(r), g.device)
    logits = []
    for mask in range(8):
        hybrid = r[:, None, :].expand_as(g).clone()
        for bit, ix in enumerate(BLOCKS.values()):
            if mask & (1 << bit):
                hybrid[:, :, ix] = g[:, :, ix]
        z = ((hybrid-center)/s).reshape(-1, 167)@w.T+b
        logits.append(z.reshape(*g.shape[:2], 6))
    z = torch.stack(logits, 2)
    lp = z.log_softmax(-1)
    chosen = y[:, None, None, None].expand(-1, g.shape[1], 8, 1)
    ce = -lp.gather(-1, chosen).squeeze(-1)
    prediction = z.argmax(-1)
    audits = {}
    if real_logits is not None:
        expected = _tensor(real_logits, g.device)[:, None, :].expand(-1, g.shape[1], -1)
        audits['all_real_logits'] = scaled_equal(z[:, :, 0], expected,
                                                message='All-real oracle endpoint replay')
        target_ce = -expected.log_softmax(-1).gather(
            -1, y[:, None, None].expand(-1, g.shape[1], 1)).squeeze(-1)
        audits['all_real_CE'] = scaled_equal(ce[:, :, 0], target_ce,
                                            message='All-real oracle CE replay')
    if generated_logits is not None:
        expected = _tensor(generated_logits, g.device)
        audits['all_generated_logits'] = scaled_equal(z[:, :, 7], expected,
                                                     message='All-generated oracle endpoint replay')
        target_ce = -expected.log_softmax(-1).gather(
            -1, y[:, None, None].expand(-1, g.shape[1], 1)).squeeze(-1)
        audits['all_generated_CE'] = scaled_equal(ce[:, :, 7], target_ce,
                                                 message='All-generated oracle CE replay')
    return dict(logits=z, CE=ce, true_probability=(-ce).exp(), prediction=prediction,
                correct=prediction.eq(y[:, None, None]), audits=audits,
                flags=dict(source_score_only=True, uses_real_query_post=True,
                           may_be_off_manifold=True, not_training_material=True))
