"""CC1 weighted 13-input Ridge, retaining the raw 12D predicted encoding."""
from common import *
import context as visit_conditions
from feasible_connection import encode, decode


def from_atomic(a):
    require(list(a) == ATOMIC, 'Atomic input order')
    x = a[FEATURES[:8]].copy()
    x['FR_packet_runs'] = a.R_packet_up + a.R_packet_down
    x['R_unique_zero_runs'] = a.R_unique_up + a.R_unique_down
    return x[FEATURES]


def masses(a):
    visit_conditions.validate_frame(a)
    sizes = a.groupby('local_visit', sort=False).local_visit.transform('size').to_numpy(float)
    counts = a[['content_token', 'local_visit']].drop_duplicates().groupby('content_token').size()
    require((counts == 4).all(), 'Four repeats in C center fit')
    w = tensor(1.0/(a.content_token.nunique()*4*sizes))
    require(abs(float(w.sum())-1) < 1e-12, 'Content/visit/connection mass')
    return w


def target(a, b, kind):
    require(kind in ['P', 'G'], 'Center relation kind')
    z = encode(b[ATOMIC])
    if kind == 'P':
        require(len(a) == len(b) and a[['content_token', 'local_visit']].reset_index(drop=True).equals(
            b[['content_token', 'local_visit']].reset_index(drop=True)), 'Paired center row alignment')
        return z
    require(set(a.content_token.astype(str)) == set(b.content_token.astype(str)), 'G content sets')
    w = masses(b)
    centers = {}
    for c in sorted(b.content_token.unique()):
        ix = np.flatnonzero(b.content_token.to_numpy() == c)
        centers[str(c)] = (w[ix, None]*z[ix]).sum(0)/w[ix].sum()
    return torch.stack([centers[str(c)] for c in a.content_token])


def inputs(a, with_context=True):
    q = torch.log1p(tensor(from_atomic(a[ATOMIC]).to_numpy(dtype=np.float64)))
    return torch.cat([q, visit_conditions.rows(a)], 1) if with_context else q


def fit(a, target, w=None, with_context=True):
    guard()
    visit_conditions.validate_frame(a)
    w = masses(a) if w is None else (w if isinstance(w, torch.Tensor) else tensor(w))
    require(w.is_cuda and w.dtype == torch.float64 and tuple(w.shape) == (len(a),), 'Center CUDA64 weights')
    require((w > 0).all() and abs(float(w.sum())-1) < 1e-12, 'Center positive normalized weights')
    z = encode(a[ATOMIC])
    y0 = target if isinstance(target, torch.Tensor) else tensor(target)
    require(y0.is_cuda and y0.dtype == torch.float64 and y0.shape == z.shape and torch.isfinite(y0).all(), 'Center target')
    q = inputs(a, with_context)
    mean = w @ q
    sd = ((q-mean).square()*w[:, None]).sum(0).sqrt()
    scale = torch.where(sd < 1e-10, torch.ones_like(sd), sd)
    zm = w @ z
    zs = ((z-zm).square()*w[:, None]).sum(0).sqrt()
    zscale = torch.where(zs < 1e-10, torch.ones_like(zs), zs)
    x = torch.cat([(q-mean)/scale, torch.ones((len(a), 1), device=device(), dtype=torch.float64)], 1)
    y = (y0-z)/zscale
    penalty = torch.eye(x.shape[1], device=device(), dtype=torch.float64)
    penalty[-1, -1] = 0
    lhs = x.T @ (x*w[:, None]) + penalty
    rhs = x.T @ (y*w[:, None])
    coef = torch.linalg.solve(lhs, rhs)
    residual = float((lhs@coef-rhs).abs().max()/rhs.abs().max().clamp_min(1))
    require(residual < 1e-10, 'CC1 Ridge original normal-equation residual')
    v = coef.detach().clone().requires_grad_()
    loss = ((x@v-y).square()*w[:, None]).sum() + v[:-1].square().sum()
    grad = torch.autograd.grad(loss, v)[0]
    analytic = 2*(lhs@coef-rhs)
    replay = float((grad-analytic).abs().max())
    maximum = float(grad.abs().max())
    require(replay < 1e-10 and maximum <= 1e-8, 'CC1 Ridge independent gradient')
    model = dict(mean=mean, scale=scale, zscale=zscale, coef=coef.detach(),
                 with_context=bool(with_context), input_dimensions=q.shape[1],
                 context_version=visit_conditions.CONTEXT_VERSION,
                 train_contents=sorted(str(c) for c in a.content_token.unique()))
    audit = dict(equation_residual=residual, gradient_max=maximum, gradient_replay_error=replay,
                 original_objective=float(loss.detach()), alpha=1., bias_penalized=False,
                 rows=len(a), contents=a.content_token.nunique(), visits=a.local_visit.nunique(),
                 input_dimensions=q.shape[1], design_dimensions=x.shape[1], parameters=coef.numel())
    return model, audit


def predict_latent(model, a):
    guard()
    q = inputs(a, model.get('with_context', model['mean'].numel() == 13))
    require(q.shape[1] == model['mean'].numel(), 'Center model input dimensions')
    x = torch.cat([(q-model['mean'])/model['scale'],
                   torch.ones((len(a), 1), device=device(), dtype=torch.float64)], 1)
    result = encode(a[ATOMIC]) + (x@model['coef'])*model['zscale']
    require(torch.isfinite(result).all(), 'Nonfinite raw predicted encoding')
    return result


def predict(model, a):
    return decode(predict_latent(model, a))


def fit_loco_batch(a, b, kind, held_contents=None):
    """One CUDA batch for full plus content-LOCO centers, with per-fold scales.

    Each held-content row has strictly zero mass in its fold. The independent
    objective/gradient audit below slices the original effective rows, not the
    padded batch. Optional held_contents permits immutable partial-cache reuse.
    """
    guard()
    visit_conditions.validate_frame(a)
    full_contents = sorted(str(v) for v in a.content_token.unique())
    holds = [None, *full_contents] if held_contents is None else list(held_contents)
    require(len(holds) > 0 and len(set(holds)) == len(holds), 'Distinct batched center scopes')
    require(all(h is None or h in full_contents for h in holds), 'Unknown held content')
    q = inputs(a, True)
    z = encode(a[ATOMIC])
    desired = target(a, b, kind)
    base_weight = masses(a)
    content = a.content_token.astype(str).to_numpy()
    valid = torch.stack([torch.ones(len(a), device=device(), dtype=torch.bool) if h is None
                         else torch.tensor(content != h, device=device(), dtype=torch.bool) for h in holds])
    weights = base_weight[None]*valid
    weights = weights/weights.sum(1, keepdim=True)
    mean = weights @ q
    sd = ((q[None]-mean[:, None]).square()*weights[..., None]).sum(1).sqrt()
    scale = torch.where(sd < 1e-10, torch.ones_like(sd), sd)
    zm = weights @ z
    zs = ((z[None]-zm[:, None]).square()*weights[..., None]).sum(1).sqrt()
    zscale = torch.where(zs < 1e-10, torch.ones_like(zs), zs)
    x = torch.cat([(q[None]-mean[:, None])/scale[:, None],
                   torch.ones((len(holds), len(a), 1), device=device(), dtype=torch.float64)], 2)
    y = (desired-z)[None]/zscale[:, None]
    penalty = torch.eye(x.shape[2], device=device(), dtype=torch.float64)
    penalty[-1, -1] = 0
    lhs = x.transpose(1, 2) @ (x*weights[..., None]) + penalty[None]
    rhs = x.transpose(1, 2) @ (y*weights[..., None])
    coefficients = torch.linalg.solve(lhs, rhs)
    models, audits = {}, {}
    for i, held in enumerate(holds):
        guard()
        mask = valid[i]
        xx, yy, ww = x[i, mask], y[i, mask], weights[i, mask]
        coefficient = coefficients[i].detach()
        residual = float((lhs[i]@coefficient-rhs[i]).abs().max()/rhs[i].abs().max().clamp_min(1))
        require(residual < 1e-10, 'Batched Ridge original normal-equation residual')
        v = coefficient.clone().requires_grad_()
        objective = ((xx@v-yy).square()*ww[:, None]).sum() + v[:-1].square().sum()
        gradient = torch.autograd.grad(objective, v)[0]
        analytic = 2*(lhs[i]@coefficient-rhs[i])
        replay = float((gradient-analytic).abs().max())
        maximum = float(gradient.abs().max())
        require(replay < 1e-10 and maximum <= 1e-8, 'Batched original-effective-row Ridge gradient')
        models[held] = dict(mean=mean[i].detach(), scale=scale[i].detach(), zscale=zscale[i].detach(),
            coef=coefficient, with_context=True, input_dimensions=13,
            context_version=visit_conditions.CONTEXT_VERSION,
            train_contents=[c for c in full_contents if c != held])
        audits[held] = dict(equation_residual=residual, gradient_max=maximum,
            gradient_replay_error=replay, original_objective=float(objective.detach()), alpha=1.,
            bias_penalized=False, rows=int(mask.sum()), contents=len(full_contents)-(held is not None),
            visits=4*(len(full_contents)-(held is not None)), input_dimensions=13,
            design_dimensions=14, parameters=coefficient.numel(), batched=True,
            zero_mass_padding_rows=int((~mask).sum()), independent_audit_effective_rows=True)
    return models, audits
