"""Physical tail and coverage details for the already-sealed HOA1 T forecasts."""
from collections import defaultdict
from statistics import mean

import torch

from eval.paired_conditional_spectral_transport_pcst1 import common, spectrum
from eval.pcst_connection_crps_audit.diagnostics import _quantiles, crps_terms
from .assessment import ARMS, FROZEN_ARMS, NEW_ARMS, PAIRS, RAW_AXES


WEIGHTING = 'equal contents, equal parents within content, equal connections within parent, equal draws within connection'
PERCENTILES = (.5, .95, .99)
TAIL_MASSES = (.01, .05)


def _cumulative_mass(values):
    # Torch 2.5 has no deterministic CUDA cumsum. Transfer only the
    # diagnostic weights, leaving hard forecasts and score math on CUDA.
    return values.cpu().cumsum(0).to(values.device)


def _weighted_quantiles(values, mass, probabilities):
    """Return empirical left inverse CDFs per column; rows carry positive mass."""
    order, rank = values.sort(dim=0)
    cumulative = _cumulative_mass(mass[rank])
    cumulative = cumulative / cumulative[-1]
    probability = values.new_tensor(probabilities)[:, None].expand(-1, values.shape[1])
    index = torch.searchsorted(cumulative.T.contiguous(), probability.T.contiguous()).T
    return order.gather(0, index)


def _tail_shares(nonnegative, mass, fractions):
    """Share of mean CRPS carried by the worst exact fractions of connection mass."""
    ordered, rank = nonnegative.sort(dim=0, descending=True)
    weights = mass[rank]
    weights = weights / weights.sum(0)
    starts = _cumulative_mass(weights)-weights
    total = (ordered*weights).sum(0)
    shares = []
    for fraction in fractions:
        used = torch.minimum((fraction-starts).clamp_min(0.), weights)
        shares.append(torch.where(total > 0, (ordered*used).sum(0)/total, 0.))
    largest = (nonnegative*mass[:, None]).amax(0)
    shares.append(torch.where(total > 0, largest/total, 0.))
    return torch.stack(shares)


def _numbers(values, keys):
    return {axis: dict(zip(keys, col)) for axis, col in zip(RAW_AXES, values.T.tolist())}


@torch.no_grad()
def detail(restored, candidates, *, scope=None, guard=None, synthetic=False):
    """Score one T split in memory. The caller authenticates sources and enforces the read barrier."""
    guard = guard or (lambda: None)
    spectrum.require(set(restored.clouds) == set(FROZEN_ARMS) and set(candidates) == set(NEW_ARMS),
                     'HOA1 detail has all five T arms')
    if not synthetic:
        spectrum.require(restored.barrier and restored.proof['exact_replay']
                         and restored.proof['truth_decoded'] is False, 'HOA1 detail follows sealed T replay')
    truth, pre = restored.truth, restored.groups
    spectrum.require(truth.keys == pre.keys and torch.equal(truth.parent, pre.parent)
                     and torch.equal(truth.parent_content, pre.parent_content), 'HOA1 detail same ordered T members')
    scale = restored.raw_scale
    y = truth.values
    for values in (y, scale):
        spectrum.float64(values, synthetic=synthetic)
    spectrum.require(y.ndim == 2 and scale.shape == (len(RAW_AXES),) and y.shape[-1] == len(RAW_AXES)
                     and (scale > 0).all(), 'HOA1 detail physical coordinate scale')
    split = restored.proof['split']
    role = (scope or {}).get('role', {})
    spectrum.require(not role or role['id'] == restored.proof['role_id'], 'HOA1 detail role metadata')
    names = restored.content_names
    content_index = truth.parent_content[truth.parent]
    spectrum.require(set(content_index.tolist()) == set(names) and len(set(names.values())) == len(names),
                     'HOA1 detail content roster')
    masses = spectrum.hierarchy(truth.parent, truth.parent_content).connection_mass
    clouds = restored.clouds | candidates
    metrics = {}
    for arm in ARMS:
        guard()
        draw = clouds[arm].atoms
        spectrum.float64(draw, synthetic=synthetic)
        spectrum.require(draw.ndim == 3 and draw.shape[1:] == y.shape and (synthetic or len(draw) == 64),
                         'HOA1 detail uses fixed M64 and same connection order')
        crps, absolute, spread, ordered = crps_terms(draw, y)
        # Keep the original score for medians and comparisons. Numerical noise
        # around zero is removed solely for nonnegative tail contributions.
        tolerance = 1e-12*(absolute+spread).clamp_min(1.)
        spectrum.require((crps >= -tolerance).all(), 'HOA1 detail nonnegative CRPS up to rounding')
        q05, q25, q75, q95 = _quantiles(ordered, (.05, .25, .75, .95))
        cover = torch.stack(((y >= q25) & (y <= q75), (y >= q05) & (y <= q95))).to(y.dtype)
        metrics[arm] = crps, cover
    rows, contrasts = [], []
    for key, name in sorted(names.items()):
        guard()
        ix = (content_index == key).nonzero().flatten()
        mass = masses[ix]
        mass = mass/mass.sum()
        content = common.digest(['RCA1-content', str(name)])[:16]
        row_key = dict(scope_id=restored.proof.get('scope_id'), role_id=restored.proof['role_id'],
                       target=role.get('target'), scheme=split['scheme'], slot=split['slot'],
                       content=content, n_connections=len(ix),
                       n_visits=int((truth.parent_content == key).sum()))
        y_content = y[ix]
        observed = _weighted_quantiles(y_content, mass, PERCENTILES[1:])
        for arm in ARMS:
            guard()
            draw = clouds[arm].atoms[:, ix]
            crps, cover = metrics[arm]
            scores = crps[ix]
            median, = _weighted_quantiles(scores, mass, PERCENTILES[:1])
            cover_prob = (cover[:, ix]*mass[None, :, None]).sum(1)
            predictive_mass = mass.repeat(len(draw))/len(draw)
            tail = _weighted_quantiles(draw.reshape(-1, len(RAW_AXES)), predictive_mass, PERCENTILES[1:])
            score_tail = _tail_shares(scores.clamp_min(0.), mass, TAIL_MASSES)
            values = torch.cat((median[None], (median/scale)[None], cover_prob, tail, observed, score_tail), dim=0)
            fields = ('weighted_median_crps_raw', 'weighted_median_crps_std', 'coverage50', 'coverage90',
                      'forecast_p95_raw', 'forecast_p99_raw', 'truth_p95_raw', 'truth_p99_raw',
                      'top_1pct_crps_share', 'top_5pct_crps_share', 'largest_connection_crps_share')
            rows.append(dict(row_key, arm=arm, axes=_numbers(values, fields)))
        for arm, control in PAIRS:
            differences = (metrics[arm][0][ix] - metrics[control][0][ix])/scale
            all_axes = differences.mean(-1)
            values = torch.cat((differences, all_axes[:, None]), dim=-1)
            # Equal is numerical equality of the replayed scores; no tolerance
            # or equivalence margin is imposed on these descriptive fractions.
            shares = torch.stack([mass @ match.to(y.dtype) for match in (values < 0, values == 0, values > 0)])
            keys = ('better_weight', 'equal_weight', 'worse_weight')
            contrasts.append(dict(row_key, arm=arm, control=control, axes=_numbers(shares[:, :-1], keys),
                                  mean_standardized_across_axes=dict(zip(keys, shares[:, -1].tolist()))))
    return dict(scope_id=restored.proof.get('scope_id'), weighting=WEIGHTING,
                forecast_quantiles='inverse CDF of weighted M64 draws pooled within held content',
                coverage='inclusive central linear-interpolated M64 interval per connection',
                zero_crps_tail_share=0., rows=rows, contrasts=contrasts)


def summarize(details):
    """Average the within-content summaries, without presenting averaged quantiles as pooled quantiles."""
    output = defaultdict(list)
    seen = set()
    for item in details:
        for row in item['rows']:
            member = (row['scope_id'], row['content'], row['arm'])
            spectrum.require(member not in seen, 'HOA1 distinct distribution-summary rows')
            seen.add(member)
            strata = [('ALL', None), (row['scheme'], None)]
            if row['target'] is not None:
                strata.append((row['scheme'], row['target']))
            for scheme, target in strata:
                output[scheme, target, row['arm']].append(row)
    return [dict(scheme=scheme, target=target, arm=arm, cells=len(rows),
                 axes={axis: {k: mean(r['axes'][axis][k] for r in rows) for k in rows[0]['axes'][axis]}
                       for axis in RAW_AXES}) for (scheme, target, arm), rows in output.items()]
