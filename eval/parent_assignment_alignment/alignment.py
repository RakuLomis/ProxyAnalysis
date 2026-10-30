"""PAD1 score-only parent assignment algebra; no fit or data reader."""
from common import *

VERSION = 'PAD1-unshifted-M8-assignment-alignment-v1'
HEADS = ('PC-LIN', 'PC-LOCAL4', 'PC-FOURIER8')
BLOCKS = {'all': (0, 167), 'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}
ALPHAS = (0., .5, 1., 1.5, 2.)


def weights(values, mass=None):
    w = values.new_ones(len(values)) if mass is None else torch.as_tensor(
        mass, device=values.device, dtype=torch.float64)
    require(w.shape == (len(values),) and bool(torch.isfinite(w).all())
            and bool((w > 0).all()), 'PAD1 finite positive parent weights')
    return w / w.sum()


def _close(actual, expected, message):
    return relative(actual, expected, message, tol=1e-10)


def pair_costs(error, correction):
    require(error.shape == correction.shape and error.ndim == 2
            and error.shape[1] == 167 and bool(torch.isfinite(error).all())
            and bool(torch.isfinite(correction).all()), 'PAD1 finite parent cost vectors')
    return (error[:, None, :] - correction[None, :, :]).square().mean(2)


def _midrank(costs, identity):
    """Identity midrank, using a row-fixed tolerance anchored at its cost."""
    tolerance = 1e-12 * max(1., float(costs.abs().max()))
    reference = costs[identity]
    less = int((costs < reference - tolerance).sum())
    tied = int(((costs - reference).abs() <= tolerance).sum())
    return 1. + less + (tied - 1.) / 2., tied, tolerance


def audit_group(error, correction, raw_views, scale, mass=None):
    """Verify normalized equal-mass identities in the frozen output coordinates."""
    n = len(error)
    require(n in {4, 16} and raw_views.shape == (n, 8, 167)
            and scale.shape == (167,) and bool((scale > 0).all())
            and bool(torch.isfinite(raw_views).all()) and bool(torch.isfinite(scale).all()),
            'PAD1 complete four/sixteen-parent M8 group')
    w = weights(error, mass)
    _close(w, torch.full_like(w, 1. / n), 'PAD1 diagnostic equal parent mass')
    _close(w @ correction, correction.new_zeros(167), 'PAD1 diagnostic group-centered d')
    costs = pair_costs(error, correction)
    ix = torch.arange(n, device=error.device)
    perm = torch.roll(ix, 1)
    gain = (2 * (error * correction).sum(1) - correction.square().sum(1)) / 167
    _close(error.square().mean(1) - costs[ix, ix], gain, 'PAD1 parent gain energy identity')
    lhs = w @ (costs[ix, perm] - costs[ix, ix])
    rhs = 2. / 167 * (w[:, None] * error * (correction - correction[perm])).sum()
    _close(lhs, rhs, 'PAD1 complete-bijection energy cancellation')
    mean_error = w @ error
    centered = error - mean_error
    _close(w @ costs[ix, ix], mean_error.square().mean()
           + (w[:, None] * (centered - correction).square()).sum() / 167,
           'PAD1 uncentered/centered parent MSE decomposition')
    within = (raw_views - raw_views.mean(1, keepdim=True)) / scale
    view_costs = (error[:, None, None, :] - correction[None, :, None, :]
                  - within[:, None, :, :]).square().mean((2, 3))
    within_mse = within.square().mean((1, 2))
    _close(view_costs, costs + within_mse[:, None], 'PAD1 M8 mean-versus-view MSE identity')
    shift = torch.linspace(-.07, .11, 167, device=error.device, dtype=error.dtype)
    shifted = pair_costs(error - shift, correction)
    expected_change = (shift.square().sum() - 2 * (error @ shift)[:, None]
                       + 2 * (correction @ shift)[None, :]) / 167
    _close(shifted - costs, expected_change, 'PAD1 common-shift pair-cost expression')
    _close(w @ (shifted[ix, perm] - shifted[ix, ix]), lhs,
           'PAD1 common shift preserves complete assignment contrast')
    _close(w @ (shifted.mean(1) - shifted[ix, ix]),
           w @ (costs.mean(1) - costs[ix, ix]), 'PAD1 common shift preserves marginal contrast')
    energy = (w[:, None] * correction.square()).sum()
    inner = (w[:, None] * error * correction).sum()
    shifted_inner = (w[:, None] * (error - shift) * correction).sum()
    _close(inner, shifted_inner, 'PAD1 centered d preserves aggregate alpha numerator')
    curve = [dict(alpha=a, gain_MSE=float((2 * a * inner - a * a * energy) / 167))
             for a in ALPHAS]
    optimum = None if float(energy) == 0. else float(inner / energy)
    return dict(passed=True, parents=n, normalized_equal_weights=True,
        baseline_kind='unshifted_M8', full_C_delta_used=False,
        assignment_contrast_MSE=float(lhs), marginal_minus_ID_MSE=float(
            w @ (costs.mean(1) - costs[ix, ix])), gain_MSE=float(w @ gain),
        alpha_star_unrestricted=optimum,
        alpha_star_nonnegative=None if optimum is None else max(0., optimum),
        alpha_zero_energy_NA=optimum is None, alpha_curve=curve,
        within_view_MSE=float(w @ within_mse), common_translation_verified=True,
        translation_scope='squared-cost complete-assignment contrasts only; not CE or H-F1')


def optimal_assignment(costs, *, require_small_check=True):
    """Optional score-only Hungarian reference; never a material producer."""
    try:
        from scipy.optimize import linear_sum_assignment
    except ImportError:
        return dict(status='not_available', reason='scipy.optimize unavailable')
    import itertools
    values = costs.detach().cpu().numpy()
    row, donor = linear_sum_assignment(values)
    n = len(values)
    require(np.array_equal(row, np.arange(n)) and len(set(donor.tolist())) == n,
            'PAD1 score-only optimal assignment must be a complete bijection')
    optimum = float(values[row, donor].mean())
    identity = float(np.diag(values).mean())
    require(optimum <= identity + 1e-10 * max(1., abs(identity)), 'PAD1 oracle no worse than ID')
    if n == 4 and require_small_check:
        brute = min(float(values[np.arange(n), p].mean()) for p in itertools.permutations(range(n)))
        require(abs(brute - optimum) <= 1e-10 * max(1., abs(brute)), 'PAD1 four-parent oracle exhaustive replay')
    return dict(status='complete', donor_indices=donor.tolist(), cost_MSE=optimum,
        ID_minus_oracle_MSE=identity - optimum, score_only=True, training_material_emitted=False)


def evaluate_group(meta, error, correction, raw_views, scale, key, *, mass=None, oracle=False):
    meta = pd.DataFrame(meta).reset_index(drop=True)
    require(len(meta) == len(error) and {'local_visit', 'content_id'} <= set(meta)
            and meta.local_visit.astype(str).is_unique, 'PAD1 parent cost metadata identity')
    audit = audit_group(error, correction, raw_views, scale, mass)
    costs = pair_costs(error, correction)
    residual = error[:, None, :] - correction[None, :, :]
    raw_costs = (residual * scale).square().mean(2)
    n = len(meta)
    cost_rows, parent_rows = [], []
    for i in range(n):
        same = meta.content_id.astype(str).eq(str(meta.iloc[i].content_id)).to_numpy()
        same[i] = False
        cross = ~meta.content_id.astype(str).eq(str(meta.iloc[i].content_id)).to_numpy()
        nonself = np.arange(n) != i
        rank, ties, tolerance = _midrank(costs[i], i)
        e2, d2 = error[i].square().sum(), correction[i].square().sum()
        dot = error[i] @ correction[i]
        denom = float(e2.sqrt() * d2.sqrt())
        def average(mask):
            return float(costs[i, np.flatnonzero(mask)].mean()) if bool(mask.any()) else None
        parent_rows.append(dict(key, local_visit=str(meta.iloc[i].local_visit),
            content_id=str(meta.iloc[i].content_id), mass=1. / n,
            zero_cost_standard=float(e2 / 167), ID_cost_standard=float(costs[i, i]),
            same_content_nonself_cost_standard=average(same), cross_content_cost_standard=average(cross),
            all_nonself_cost_standard=average(nonself), marginal_cost_standard=float(costs[i].mean()),
            ID_rank=rank, ID_tied_candidates=ties, rank_tolerance=tolerance,
            error_energy=float(e2), correction_energy=float(d2), inner_product=float(dot),
            cosine=None if denom == 0. else float(dot) / denom,
            gain_MSE=float((2 * dot - d2) / 167), PP_absolute_status='NA_no_scope_PP_shift',
            baseline_kind='unshifted_M8'))
        for j in range(n):
            row = dict(key, recipient=str(meta.iloc[i].local_visit), donor=str(meta.iloc[j].local_visit),
                recipient_content=str(meta.iloc[i].content_id), donor_content=str(meta.iloc[j].content_id),
                identity=i == j, same_content=str(meta.iloc[i].content_id) == str(meta.iloc[j].content_id),
                cost_standard=float(costs[i, j]), cost_raw=float(raw_costs[i, j]),
                error_energy=float(e2), donor_energy=float(correction[j].square().sum()),
                inner_product=float(error[i] @ correction[j]), baseline_kind='unshifted_M8')
            for name, (lo, hi) in BLOCKS.items():
                row['cost_standard_' + name] = float(residual[i, j, lo:hi].square().mean())
                row['cost_raw_' + name] = float((residual[i, j, lo:hi] * scale[lo:hi]).square().mean())
            cost_rows.append(row)
    if oracle:
        audit['oracle'] = optimal_assignment(costs)
        if audit['oracle']['status'] == 'complete':
            shift = torch.linspace(-.07, .11, 167, device=error.device, dtype=error.dtype)
            shifted = optimal_assignment(pair_costs(error - shift, correction))
            require(abs(shifted['ID_minus_oracle_MSE'] - audit['oracle']['ID_minus_oracle_MSE'])
                    <= 1e-10 * max(1., abs(audit['oracle']['ID_minus_oracle_MSE'])),
                    'PAD1 common shift preserves ID versus optimal complete assignment')
    return cost_rows, parent_rows, dict(key, **audit)


def synthetic_test():
    """No file read, no fit, no real-data requirement; caller owns accounting."""
    records = []
    for n in (4, 16):
        x = torch.arange(n * 167, dtype=torch.float64).reshape(n, 167) / (n * 167)
        d = torch.sin(x * 7); d = d - d.mean(0)
        e = torch.cos(x * 5) + .3
        views = x[:, None, :] + torch.arange(8, dtype=torch.float64)[None, :, None] / 40
        scale = torch.linspace(.5, 2., 167, dtype=torch.float64)
        audit = audit_group(e, d, views, scale)
        zero = audit_group(e, torch.zeros_like(d), views, scale)
        require(zero['alpha_star_unrestricted'] is None, 'PAD1 zero-energy alpha must be NA')
        costs = pair_costs(e, d)
        result = optimal_assignment(costs)
        records.append(dict(parents=n, algebra_passed=audit['passed'], oracle=result['status']))
    return dict(passed=True, tests=records, data_reads=0, new_fits=0, H_reads=0,
                target_U_training_numeric_reads=0)
