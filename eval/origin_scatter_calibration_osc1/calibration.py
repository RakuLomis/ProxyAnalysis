"""OSC1 C-only BW policy and original-coordinate training interventions.

No file readers, generator calls, query inputs, or classifier fitting. The
caller is responsible for authenticated C-LOCO assets and a common coordinate.
"""
from __future__ import annotations

import math
import torch

try:
    from .origin_moments import moments, require, gate, TRACE_FLOOR, TOLERANCE
except ImportError:
    from origin_moments import moments, require, gate, TRACE_FLOOR, TOLERANCE


def fit_policy(B_C, W_C, R_C):
    """Maximize alpha_B under the frozen shrink-only trace policy.

    The preference for preserving B is a policy, not an identified latent
    variance allocation. Returned Python scalars are suitable for JSON seals.
    """
    values = [float(v) for v in (B_C, W_C, R_C)]
    require(all(math.isfinite(v) for v in values), 'finite C traces')
    near = TRACE_FLOOR * max(1., *(abs(v) for v in values))
    rounding = []
    for index, value in enumerate(values):
        require(value >= -near, 'negative C covariance trace beyond roundoff')
        if value < 0:
            rounding.append(dict(field=('B_C', 'W_C', 'R_C')[index], original=value, rounded=0.))
            values[index] = 0.
    B, W, R = values
    total = B + W
    target = min(R, total)
    expansion = R > total
    # Exact no-shrink identity takes precedence even when W is tiny.
    if R >= total:
        aB, aW, branch, identity = 1., 1., 'identity_no_shrink', True
    elif B <= near and W <= near:
        aB, aW, branch, identity = 1., 1., 'identity_both_near_zero', True
    elif target >= B and W > 0:
        # Preserve an actually positive W, however small. Treating it as zero
        # here could produce sqrt(target / B) > 1 at the trace boundary.
        aB, aW, branch, identity = 1., math.sqrt((target - B) / W), 'within_only', False
    else:
        require(B > 0 and target < B, 'parent-shrink branch has positive B')
        aB, aW, branch, identity = math.sqrt(target / B), 0., 'parent_and_within', False
    require(0. <= aW <= aB <= 1., 'ordered bounded BW coefficients')
    actual = aB * aB * B + aW * aW * W
    error = abs(actual - target)
    require(error <= TOLERANCE * max(1., abs(target)), 'C policy trace reconstruction')
    return dict(version='OSC1-BW-preserve-B-v1', B_C=B, W_C=W, R_C=R,
                requested_C_trace=target, achieved_C_trace=actual,
                policy_trace_error=error, alpha_B=aB, alpha_W=aW,
                identity=identity, branch=branch, near_zero_threshold=near,
                B_near_zero=B <= near, W_near_zero=W <= near,
                expansion_not_tested=expansion,
                missing_scatter_not_generated=bool(identity and R > total + near),
                rounding=rounding)


@torch.no_grad()
def fit_c(generated, real, *, expected_classes=4):
    """Business-equal C moments from independently supplied true marginals.

    Each dictionary is class -> {x, mass, parent_ids}. Real must be the actual
    C-post marginal, never a content-mean-repeated anonymous teacher target.
    Parent identity sets need not match across sides; no cross-side join occurs.
    """
    require(set(generated) == set(real) and len(generated) == expected_classes,
            'same complete C business set')
    rows = []
    for label in sorted(generated, key=str):
        gm, rm = generated[label], real[label]
        require(gm['x'].shape[1] == rm['x'].shape[1]
                and gm['x'].device == rm['x'].device, 'common C coordinate and device')
        g = moments(gm['x'], gm['mass'], gm['parent_ids'])
        r = moments(rm['x'], rm['mass'], rm['parent_ids'])
        rows.append(dict(class_id=label, B=g['T_B'], W=g['T_W'], R=r['T_T'],
                         generated_rows=len(gm['x']), real_rows=len(rm['x'])))
    n = len(rows)
    policy = fit_policy(sum(v['B'] for v in rows) / n,
                        sum(v['W'] for v in rows) / n,
                        sum(v['R'] for v in rows) / n)
    return dict(policy=policy, classes=rows, class_weight=1. / n,
                real_reference='actual-C-post-marginal', cross_side_parent_join=False)


@torch.no_grad()
def transform_class(x, mass, parent_ids, policy):
    """Apply BW and its U-business trace-matched TC using generated rows only."""
    aB, aW = float(policy['alpha_B']), float(policy['alpha_W'])
    require(math.isfinite(aB) and math.isfinite(aW) and 0. <= aW <= aB <= 1.,
            'finite ordered BW policy')
    base = moments(x, mass, parent_ids)
    mean, parent_rows = base['mean'], base['parent_rows']
    identity = aB == aW == 1.
    bw = x if identity else mean + aB * (parent_rows - mean) + aW * (x - parent_rows)
    tt, tb, tw = base['T_T'], base['T_B'], base['T_W']
    near = TRACE_FLOOR * max(1., abs(tt), abs(tb), abs(tw))
    near_total = tt <= near
    gamma = 1. if identity or near_total else math.sqrt((aB*aB*tb + aW*aW*tw) / tt)
    require(0. <= gamma <= 1. + TOLERANCE, 'bounded TC factor')
    if gamma > 1.:
        require(gamma - 1. <= TRACE_FLOOR, 'TC upper bound only roundoff')
        gamma = 1.
    tc = x if gamma == 1. else mean + gamma * (x - mean)
    values = dict(O=x, BW=bw, TC=tc)
    diagnostics = []
    moment_results = {}
    for design, value in values.items():
        result = moments(value, mass, parent_ids)
        moment_results[design] = result
        expected_B = (1. if design == 'O' else aB*aB if design == 'BW' else gamma*gamma) * base['between']
        expected_W = (1. if design == 'O' else aW*aW if design == 'BW' else gamma*gamma) * base['within']
        errors = dict(mean=gate(result['mean'], mean, design + ' business mean'),
                      between=gate(result['between'], expected_B, design + ' B scaling'),
                      within=gate(result['within'], expected_W, design + ' W scaling'))
        square_norm = float(result['normalized_mass'] @ value.square().sum(1))
        expected_norm = result['T_T'] + float(mean.square().sum())
        require(abs(square_norm - expected_norm) <= TOLERANCE * max(1., abs(expected_norm)),
                design + ' population second-moment identity')
        diagnostics.append(dict(design=design, alpha_B=aB, alpha_W=aW, gamma=gamma,
                                T_T=result['T_T'], T_B=result['T_B'], T_W=result['T_W'],
                                mean_square_norm=square_norm, max_error=max(errors.values()),
                                identity_alias=value is x, errors=errors))
    matched_error = abs(moment_results['BW']['T_T'] - moment_results['TC']['T_T'])
    require(matched_error <= TOLERANCE * max(1., abs(tt)), 'BW/TC equal U-business total trace')
    return dict(values=values, diagnostics=diagnostics, base=base, gamma=gamma,
                BW_TC_trace_error=matched_error, near_zero_total=near_total)


@torch.no_grad()
def transform_dataset(data, missing, policy):
    """Change only generated-U x rows; retain y/mass/members and real-C bytes.

    Row membership dictionaries must include class_id and parent_token for U.
    Original input arrays are never modified. The caller recomputes Phi(x).
    """
    x, y, mass = data['x'], data['y'], data['mass']
    require(x.ndim == 2 and x.shape[1] == 167 and y.shape == mass.shape == (len(x),),
            'original x167 dataset schema')
    require(y.dtype == torch.long and y.device == x.device and mass.device == x.device,
            'same-device labels and features')
    members = data['members']
    require(len(members) == len(x) and len(set(map(int, missing))) == 2,
            'two missing businesses and full row membership')
    u_mask = torch.isin(y, torch.as_tensor(list(missing), device=y.device, dtype=y.dtype))
    outputs = {design: x.clone() for design in ('BW', 'TC')}
    diagnostics = []
    for label in sorted(map(int, missing)):
        indices = torch.nonzero(y == label, as_tuple=False).flatten()
        require(len(indices) > 0, 'nonempty U business')
        rows = [members[int(i)] for i in indices.detach().cpu().tolist()]
        require(all(int(row['class_id']) == label and str(row.get('parent_token', '')) for row in rows),
                'U business metadata and parent identity')
        parents = [str(row['parent_token']) for row in rows]
        result = transform_class(x[indices], mass[indices], parents, policy)
        for design in outputs:
            outputs[design][indices] = result['values'][design]
        diagnostics.extend([dict(class_id=label, **row) for row in result['diagnostics']])
    datasets = {}
    for design, value in outputs.items():
        require(torch.equal(value[~u_mask], x[~u_mask]), design + ' true C rows byte-identical')
        datasets[design] = dict(data, x=value)
    return dict(datasets=datasets, diagnostics=diagnostics, C_rows_unchanged=True,
                labels_and_mass_unchanged=True, recompute_frozen_phi_required=True)
