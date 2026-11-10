"""Paired T-path score audits with separate physical and encoded coordinates."""
from __future__ import annotations

import math

import numpy as np
import torch

from eval.paired_conditional_spectral_transport_pcst1 import spectrum


ATOL = 1e-10
RTOL = 1e-10
RAW_AXES = tuple(f'{axis}_{side}' for axis in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet')
                 for side in ('up', 'down'))
ENCODED_AXES = (
    'log_unique_runs_total', 'asinh_unique_runs_direction_difference',
    'log_event_slack_up', 'log_event_slack_down', 'log_unique_byte_slack_up',
    'log_unique_byte_slack_down', 'packet_runs_direction_difference',
    'log_packet_run_pair_slack', 'log_packet_slack_up', 'log_packet_slack_down',
    'log_wire_byte_slack_up', 'log_wire_byte_slack_down',
)
EXP_AXES = (0, 2, 3, 4, 5, 7, 8, 9, 10, 11)
ARMS = ('K00P', 'PCST-P', 'PCST-Perm')


def _require(condition, message):
    if not bool(condition):
        raise ValueError(f'RCA1: {message}')


def _numpy(tensor):
    return tensor.detach().contiguous().cpu().numpy()


def _difference(observed, reference, label):
    delta = (observed-reference).abs()
    limit = ATOL + RTOL * reference.abs()
    _require((delta <= limit).all(),
             f'{label} failed, max absolute discrepancy {float(delta.max()):.8g}')
    return float(delta.max())


def _quantiles(ordered, probabilities):
    rows = []
    for probability in probabilities:
        index = (len(ordered)-1)*probability
        lower = int(index)
        upper = min(lower+1, len(ordered)-1)
        rows.append(ordered[lower].lerp(ordered[upper], index-lower))
    return rows


def crps_terms(draw, truth, *, centered_spread=False):
    """Return empirical CRPS, its two terms, and sorted finite forecasts."""
    _require(draw.ndim == 3 and draw.shape[1:] == truth.shape and len(draw) > 1,
             'aligned M × N × coordinate prediction and single paired truth')
    n = len(draw)
    rank = torch.arange(n, dtype=draw.dtype, device=draw.device)[:, None, None]
    ordered = draw.sort(dim=0).values
    spread_draws = ordered-ordered[0] if centered_spread else ordered
    spread = ((2*rank - n + 1)*spread_draws).sum(0)/(n*n)
    absolute = (draw-truth).abs().mean(0)
    value = absolute-spread
    _require(torch.isfinite(value).all() and torch.isfinite(absolute).all()
             and torch.isfinite(spread).all(), 'finite empirical scores and terms')
    return value, absolute, spread, ordered


def direct_crps(draw, truth):
    """Independent M² reference, used on small fixed slices only."""
    absolute = (draw-truth).abs().mean(0)
    spread = (draw[:, None]-draw[None, :]).abs().mean((0, 1))/2
    return absolute-spread, absolute, spread


def _direct_check(draw, truth, values, label):
    rows = sorted({0, truth.shape[0]//2, truth.shape[0]-1})
    axes = sorted({0, truth.shape[1]//2, truth.shape[1]-1})
    observed = [item[rows][:, axes] for item in values]
    expected = direct_crps(draw[:, rows][:, :, axes], truth[rows][:, axes])
    return max(_difference(a, b, f'{label}:{term}') for term, a, b in
               zip(('crps', 'absolute', 'spread'), observed, expected))


def _hierarchy(parents):
    """Independent CPU membership ledger, verified against the original weights."""
    parent, parent_content = _numpy(parents.parent), _numpy(parents.parent_content)
    _require(len(parent) == len(parents.values) and len(parent_content) == len(parents.keys),
             'one index per connection and parent')
    n_parents = len(parent_content)
    _require((parent >= 0).all() and (parent < n_parents).all(), 'parent index range')
    counts = np.bincount(parent, minlength=n_parents)
    _require((counts > 0).all(), 'every parent has at least one connection')
    _, inverse, content_counts = np.unique(parent_content, return_inverse=True, return_counts=True)
    visit_mass = 1.0/(len(content_counts)*content_counts[inverse])
    mass = visit_mass[parent]/counts[parent]
    original = spectrum.hierarchy(parents.parent, parents.parent_content)
    _require(np.allclose(mass, _numpy(original.connection_mass), rtol=0, atol=2e-16)
             and math.isclose(float(mass.sum()), 1., rel_tol=0, abs_tol=1e-13),
             'independent hierarchy agrees with frozen weights')
    return parent, parent_content, mass, original


def _scale_ledger(values, weights, expected, axes, space, *, expected_mean=None):
    mean = weights @ values
    std = (weights @ (values-mean).square()).sqrt()
    fallback = std <= spectrum.SCALE_FLOOR
    effective = torch.where(fallback, 1., std)
    _require(torch.equal(effective, expected)
             and (expected_mean is None or torch.equal(mean, expected_mean)),
             f'{space} exact frozen training coordinates')
    raw = _numpy(values)
    mass = _numpy(weights)
    normalized = mass/mass.sum()
    origin = raw[0]
    centered = raw-origin
    centered_mean = normalized @ centered
    stable_std = np.sqrt(normalized @ np.square(centered-centered_mean))
    lower, upper = raw.min(axis=0), raw.max(axis=0)
    stable_fallback = stable_std <= spectrum.SCALE_FLOOR
    stable_effective = np.where(stable_fallback, 1., stable_std)
    old_mean, old_std = _numpy(mean), _numpy(std)
    old_effective, old_fallback = _numpy(effective), _numpy(fallback)
    return [dict(space=space, coordinate=k, axis=axis, train_min=float(lower[k]),
                 train_max=float(upper[k]), old_mean=float(old_mean[k]),
                 original_std=float(old_std[k]), original_scale=float(old_effective[k]),
                 original_fallback=bool(old_fallback[k]), stable_mean=float(origin[k]+centered_mean[k]),
                 stable_std=float(stable_std[k]), stable_scale=float(stable_effective[k]),
                 stable_fallback=bool(stable_fallback[k]), exact_constant=bool(lower[k] == upper[k]),
                 original_near_constant=bool(old_std[k] <= 1e-9),
                 independent_scale_close=bool(np.isclose(old_effective[k], stable_effective[k],
                                                         rtol=RTOL, atol=ATOL)))
            for k, axis in enumerate(axes)]


def _decode_trace(z, expected):
    """Observe every original branch and require identical final integer atoms."""
    exponent = z[..., list(EXP_AXES)].exp()
    limit = 2**53 - 1
    _require(torch.isfinite(exponent).all() and (exponent <= limit).all(), 'frozen exponential bound')
    value = exponent.floor()
    n0 = value[..., 0]
    nu = n0.clamp_min(1)
    bound = 1-torch.remainder(1-nu, 2)
    latent_limit = torch.asinh(bound)
    dul = torch.maximum(-latent_limit, torch.minimum(latent_limit, z[..., 1]))
    du_raw = torch.sinh(dul)
    du = -bound + 2*((du_raw+bound)/2).round()
    ru = torch.stack([(nu+du)/2, (nu-du)/2], -1)
    e = torch.where(ru == 0, 0, ru + value[..., 1:3])
    u = torch.where(ru == 0, 0, e + value[..., 3:5])
    dp_rounded = z[..., 6].round()
    dp = dp_rounded.clamp(-1, 1)
    up_need, down_need = 2*ru[..., 0]-dp, 2*ru[..., 1]+dp
    n = torch.maximum(torch.ones_like(dp), torch.maximum(up_need, down_need))
    parity = torch.remainder(dp-n, 2)
    npacket = n + parity + 2*value[..., 5]
    rp = torch.stack([(npacket+dp)/2, (npacket-dp)/2], -1)
    p = torch.where(rp == 0, 0, torch.maximum(e, rp) + value[..., 6:8])
    w = torch.where(p == 0, 0, torch.maximum(u, p) + value[..., 8:10])
    observed = torch.cat([w, p, u, e, ru, rp], -1)
    _require(torch.equal(observed, expected), 'observed decoder exactly reproduces frozen hard atoms')

    branches = {
        'N_floor': n0 < 1,
        'D_unique_bound': z[..., 1].abs() > latent_limit,
        'D_unique_even_total': bound == 0,
        'D_unique_rounded': du != du_raw,
        'D_packet_bound': z[..., 6].abs() > 1,
        'D_packet_rounded': dp_rounded != z[..., 6],
        'D_packet_clamped_after_round': dp != dp_rounded,
        'packet_parity_increment': parity != 0,
        'exp_floor_any': (value != exponent).any(-1),
        'exp_near_integer_limit': (exponent >= limit/2).any(-1),
        'packet_run_pair_slack_positive': value[..., 5] > 0,
    }
    for i, side in enumerate(('up', 'down')):
        branches.update({
            f'zero_unique_direction_{side}': ru[..., i] == 0,
            f'zero_packet_direction_{side}': rp[..., i] == 0,
            f'packet_run_exceeds_event_{side}': rp[..., i] > e[..., i],
            f'packet_exceeds_unique_byte_{side}': p[..., i] > u[..., i],
            f'event_slack_positive_{side}': (value[..., 1+i] > 0) & (ru[..., i] > 0),
            f'unique_byte_slack_positive_{side}': (value[..., 3+i] > 0) & (ru[..., i] > 0),
            f'packet_slack_positive_{side}': (value[..., 6+i] > 0) & (rp[..., i] > 0),
            f'wire_byte_slack_positive_{side}': (value[..., 8+i] > 0) & (p[..., i] > 0),
        })
    totals = {key: int(branches[key].sum()) for key in ('N_floor', 'D_unique_bound', 'D_packet_bound')}
    totals['zero_unique_directions'] = int((ru == 0).sum())
    totals['zero_packet_directions'] = int((rp == 0).sum())
    totals['connections'] = expected.shape[0]*expected.shape[1]
    return branches, exponent, value, totals


def _branch_ledger(branches, exponent, floor, mass, raw_std, decode_delta, arm):
    names = tuple(branches)
    flags = torch.stack(list(branches.values()), dim=-1)
    rates = _numpy(flags.to(torch.float64).mean(0))
    flat = flags.reshape(-1, len(names)).to(torch.float64)
    joints = _numpy((flat.T @ flat).to(torch.int64))
    raw = _numpy(raw_std.mean(-1))
    decode = _numpy(decode_delta.mean(-1))

    def average(x, w):
        return float(np.dot(x, w)/w.sum()) if w.sum() > 0 else None

    rows = []
    for i, name in enumerate(names):
        active, inactive = mass*rates[:, i], mass*(1-rates[:, i])
        rows.append(dict(arm=arm, branch=name, draw_count=int(joints[i, i]),
                         total_draws=len(flat), weighted_rate=float(active.sum()),
                         raw_crps_std_when_active=average(raw, active),
                         raw_crps_std_when_inactive=average(raw, inactive),
                         encoded_delta_when_active=average(decode, active),
                         encoded_delta_when_inactive=average(decode, inactive)))
    exp = exponent.reshape(-1, len(EXP_AXES))
    q99, = _quantiles(exp.sort(dim=0).values, (.99,))
    fractional = (exponent-floor).mean((0, 1))
    exponents = [dict(arm=arm, coordinate=k, axis=ENCODED_AXES[k],
                      exp_max=float(exp[:, j].max()), exp_p99=float(q99[j]),
                      floor_difference_mean=float(fractional[j]))
                 for j, k in enumerate(EXP_AXES)]
    return rows, dict(names=names, counts=joints.tolist()), rates, exponents


def _positive_summary(draw, train_high):
    positive = draw > 0
    counts = positive.sum(0)
    ordered = torch.where(positive, draw, float('inf')).sort(dim=0).values
    values = {}
    for name, q in (('min', 0.), ('q50', .5), ('q90', .9), ('q99', .99), ('max', 1.)):
        rank = torch.ceil(q*counts).to(torch.long).clamp_min(1)-1
        selected = ordered.gather(0, rank[None]).squeeze(0)
        values[f'raw_positive_{name}'] = torch.where(counts > 0, selected, float('nan'))
    values['raw_zero_probability'] = (draw == 0).to(draw.dtype).mean(0)
    values['raw_above_train_max_probability'] = (draw > train_high).to(draw.dtype).mean(0)
    return values


def _phase_residual(draw, truth_phase, coords, frequencies):
    return spectrum.phase(coords.transform(draw), frequencies).mean(0)-truth_phase


def _squared(value):
    return value.real.square()+value.imag.square()


def _joint_error(diff, pre_phase, groups):
    u, v = spectrum.paired_indices(diff.device)
    joint = pre_phase[:, u]*diff[:, v]
    return torch.stack([_squared(joint[rows].mean(0)).mean() for rows in groups])


def analyze(*, clouds, held, train_pre, train_post, coords, raw_scale, codec, old_scores,
            content_names, held_pre=None, guard=None, synthetic=False):
    """Analyze one qualified replay. The caller owns all reads and output writes."""
    guard = guard or (lambda: None)
    _require(set(clouds) == set(ARMS), 'all original methods in the same replay')
    parent, parent_content, mass, _ = _hierarchy(held)
    ptrain, ctrain, _, train_mass = _hierarchy(train_post)
    _require(np.array_equal(ptrain, _numpy(train_pre.parent))
             and np.array_equal(ctrain, _numpy(train_pre.parent_content))
             and tuple(train_pre.keys) == tuple(train_post.keys), 'paired C9 coordinate material')
    content = parent_content[parent]
    _require(set(content_names) == set(parent_content)
             and len(set(content_names.values())) == len(content_names), 'one original key per held content')
    _require(synthetic or len(content_names) == 3 and len(parent_content) == 12
             and all((parent_content == key).sum() == 4 for key in content_names)
             and len(set(ctrain)) == 9 and len(ctrain) == 36,
             'full C9 train and C3 held hierarchy')
    if not isinstance(old_scores, dict):
        old_scores = {arm: {row['content']: row['metrics'] for row in old_scores if row['arm'] == arm}
                      for arm in ARMS}
    _require(set(old_scores) == set(ARMS)
             and all(set(v) == set(content_names.values()) for v in old_scores.values()), 'complete old T score roster')
    for x in (held.values, held.encoded, train_pre.encoded, train_post.encoded, train_post.values,
              raw_scale, coords.mean, coords.scale):
        spectrum.float64(x, synthetic=synthetic)
    raw_ledger = _scale_ledger(train_post.values, train_mass.connection_mass, raw_scale, RAW_AXES, 'raw')
    encoded_mass = torch.cat((train_mass.connection_mass, train_mass.connection_mass)) * .5
    encoded_ledger = _scale_ledger(torch.cat((train_pre.encoded, train_post.encoded)), encoded_mass,
                                   coords.scale, ENCODED_AXES, 'encoded', expected_mean=coords.mean)
    train_high = train_post.values.amax(0)
    y = held.values
    yz = coords.transform(held.encoded)
    frequencies = spectrum.frequency_bank(y.device, evaluation=True)
    truth_phase = spectrum.phase(yz, frequencies)
    pre_phase = None
    if held_pre is not None:
        _require(tuple(held_pre.keys) == tuple(held.keys) and torch.equal(held_pre.parent, held.parent)
                 and torch.equal(held_pre.parent_content, held.parent_content), 'same authenticated held pre ordering')
        pre_phase = spectrum.phase(coords.transform(held_pre.encoded), frequencies)
    outputs, replay, branch_rows, joints, branch_rates, exp_rows = {}, [], [], {}, {}, []
    parent_spectra = {}
    for arm in ARMS:
        guard()
        cloud = clouds[arm]
        draw, latent = cloud.atoms, cloud.latent
        _require(draw.shape == latent.shape and draw.shape[1:] == y.shape
                 and (synthetic or len(draw) == 64), 'same ordered M64 atom and latent arrays')
        spectrum.float64(draw, synthetic=synthetic)
        spectrum.float64(latent, synthetic=synthetic)
        raw, absolute, spread, ordered = crps_terms(draw, y)
        raw_check = _direct_check(draw, y, (raw, absolute, spread), f'{arm}:raw')
        hard_z = codec.encode(draw.reshape(-1, len(RAW_AXES))).reshape_as(latent)
        latent_std, hard_std = coords.transform(latent), coords.transform(hard_z)
        lscore, labs, lspr, lsort = crps_terms(latent_std, yz, centered_spread=True)
        hscore, habs, hspr, hsort = crps_terms(hard_std, yz, centered_spread=True)
        latent_check = _direct_check(latent_std, yz, (lscore, labs, lspr), f'{arm}:latent')
        hard_check = _direct_check(hard_std, yz, (hscore, habs, hspr), f'{arm}:hard')
        raw_std = raw/raw_scale
        decode_delta = hscore-lscore
        branches, exp, floor, decoder_audit = _decode_trace(latent, draw)
        rows, joints[arm], branch_rates[arm], exponent_rows = _branch_ledger(
            branches, exp, floor, mass, raw_std, decode_delta, arm)
        branch_rows.extend(rows)
        exp_rows.extend(exponent_rows)
        q05, q25, q50, q75, q95 = _quantiles(ordered, (.05, .25, .5, .75, .95))
        l50, = _quantiles(lsort, (.5,))
        h50, = _quantiles(hsort, (.5,))
        latent_residual = _phase_residual(latent, truth_phase, coords, frequencies)
        hard_residual = _phase_residual(hard_z, truth_phase, coords, frequencies)
        if pre_phase is not None:
            parent_spectra[arm] = dict(
                latent_joint_cf_mse=_numpy(_joint_error(latent_residual, pre_phase, held.groups)),
                hard_joint_cf_mse=_numpy(_joint_error(hard_residual, pre_phase, held.groups)))
        arrays = dict(raw_crps=raw, raw_absolute=absolute, raw_spread=spread, raw_crps_std=raw_std,
                      raw_prediction_min=ordered[0], raw_prediction_max=ordered[-1],
                      raw_signed_median_error=q50-y, raw_width50=q75-q25, raw_width90=q95-q05,
                      raw_cover50=(y >= q25) & (y <= q75), raw_cover90=(y >= q05) & (y <= q95),
                      encoded_latent_crps=lscore, encoded_hard_crps=hscore, encoded_decode_delta=decode_delta,
                      encoded_latent_absolute=labs, encoded_latent_spread=lspr,
                      encoded_hard_absolute=habs, encoded_hard_spread=hspr,
                      encoded_latent_signed_median_error=l50-yz, encoded_hard_signed_median_error=h50-yz,
                      latent_conditional_cf_mse=_squared(latent_residual).mean(-1),
                      hard_conditional_cf_mse=_squared(hard_residual).mean(-1),
                      **_positive_summary(draw, train_high))
        outputs[arm] = {key: _numpy(value) for key, value in arrays.items()}
        for key, name in sorted(content_names.items()):
            visits = np.flatnonzero(parent_content == key)
            expected = old_scores[arm][name]
            # Frozen operations average connections and then the coordinates.
            observed_raw = sum(float(raw[held.groups[v]].mean()) for v in visits)/len(visits)
            observed_std = sum(float(raw_std[held.groups[v]].mean()) for v in visits)/len(visits)
            ref_raw, ref_std = expected['physical_crps_raw'], expected['physical_crps_std']
            errors = [abs(observed_raw-ref_raw), abs(observed_std-ref_std)]
            _require(errors[0] <= ATOL+RTOL*abs(ref_raw) and errors[1] <= ATOL+RTOL*abs(ref_std),
                     f'old role×content raw/std scores for {arm} and {name} failed: {errors}')
            replay.append(dict(arm=arm, content=name, physical_crps_raw=observed_raw,
                               physical_crps_std=observed_std, raw_abs_error=errors[0], std_abs_error=errors[1],
                               direct_raw_max_abs_error=raw_check, direct_latent_max_abs_error=latent_check,
                               direct_hard_max_abs_error=hard_check, **decoder_audit))
    return dict(arms=outputs, raw_truth=_numpy(y), parent=parent, parent_content=parent_content,
                content=content, connection_mass=mass, content_names=content_names,
                parent_keys=held.keys, scales=raw_ledger+encoded_ledger, branches=branch_rows,
                branch_joint=joints, branch_rates=branch_rates, exponents=exp_rows, replay=replay,
                parent_spectra=parent_spectra)
