"""PVD1 weighted empirical covariance identities; no model fitting or file access.

Weights are normalized within the supplied business.  Neither Bessel correction
nor an estimate of infinite-view sampler variance is applied.
"""
from __future__ import annotations

from collections import defaultdict
import numpy as np
import torch

TOLERANCE = 1e-10
TRACE_FLOOR = 1e-12
MATRIX_NAMES = ('total', 'between', 'within', 'deployment',
                'content_given_deployment', 'parent_given_deployment_content')


def _require(condition, message):
    if not bool(condition):
        raise ValueError('PVD1 ' + message)


def _membership(values, ordered, like):
    lookup = {key: index for index, key in enumerate(ordered)}
    codes = np.asarray([lookup[value] for value in values], dtype=np.int64)
    membership = np.zeros((len(ordered), len(values)), dtype=np.float64)
    membership[codes, np.arange(len(values))] = 1.
    return (torch.as_tensor(membership, dtype=like.dtype, device=like.device),
            torch.as_tensor(codes, dtype=torch.long, device=like.device))


def _cov(delta, mass):
    return delta.T @ (mass[:, None] * delta)


def _matrix_checks(matrices, reference_name='total'):
    names = list(matrices)
    stack = torch.stack([matrices[key] for key in names])
    _require(stack.dtype == torch.float64 and bool(torch.isfinite(stack).all()),
             'finite float64 covariance matrices')
    symmetry = (stack - stack.transpose(1, 2)).abs().amax(dim=(1, 2))
    # Symmetrization is only used by the eigensolver audit.  Original matrices
    # remain untouched in returned and saved scientific output.
    eigenvalues = torch.linalg.eigvalsh((stack + stack.transpose(1, 2)) / 2.)
    scales = torch.maximum(torch.ones_like(symmetry), stack.abs().amax(dim=(1, 2)))
    spectral_scales = torch.maximum(torch.ones_like(symmetry), eigenvalues.abs().amax(1))
    diagnostic = torch.stack([symmetry, eigenvalues.amin(1),
                              scales * TOLERANCE, spectral_scales * TOLERANCE], 1).cpu().numpy()
    output = {}
    for name, (asymmetry, minimum, symmetry_limit, psd_limit) in zip(names, diagnostic):
        output[name + '_symmetry_error'] = float(asymmetry)
        output[name + '_min_eigenvalue'] = float(minimum)
        output[name + '_symmetry_limit'] = float(symmetry_limit)
        output[name + '_psd_limit'] = float(psd_limit)
        _require(asymmetry <= symmetry_limit, name + ' symmetry gate')
        _require(minimum >= -psd_limit, name + ' PSD gate')
    total = matrices[reference_name]
    reference_scale = max(1., float(total.abs().max().cpu()))
    residual = total - matrices['between'] - matrices['within']
    error = float(residual.abs().max().cpu())
    output.update(reconstruction_max_abs_error=error,
                  reconstruction_limit=TOLERANCE * reference_scale,
                  reconstruction_trace_error=abs(float(residual.trace().cpu())))
    _require(error <= output['reconstruction_limit'], 'covariance reconstruction gate')
    return output


@torch.no_grad()
def decompose(phi, mass, parent_ids, deployments, contents, *, unit_phi=True):
    """Return exact empirical total/between/within and nested covariance tables.

    phi and mass must share a CPU or CUDA float64 device.  Metadata is a list
    per input row.  A parent may have any positive number of rows, permitting
    independent unequal-weight and M=1 synthetic checks.  The production
    caller separately enforces the frozen 24-parent x 8-view business support.
    """
    _require(isinstance(phi, torch.Tensor) and isinstance(mass, torch.Tensor),
             'tensor feature and mass inputs')
    _require(phi.ndim == 2 and len(phi) > 0 and phi.shape[1] > 0,
             'nonempty matrix features')
    n, dimension = phi.shape
    _require(mass.shape == (n,) and phi.dtype == mass.dtype == torch.float64
             and phi.device == mass.device, 'same-device float64 features and mass')
    _require(bool(torch.isfinite(phi).all()) and bool(torch.isfinite(mass).all())
             and bool((mass > 0).all()), 'finite features and strictly positive masses')
    parent_ids = list(map(str, parent_ids)); deployments = list(map(str, deployments)); contents = list(map(str, contents))
    _require(len(parent_ids) == len(deployments) == len(contents) == n, 'row metadata length')
    _require(all(parent_ids) and all(deployments) and all(contents), 'nonempty metadata identifiers')
    ordered = sorted(set(parent_ids))
    parent_metadata = {}
    counts = defaultdict(int)
    for parent, deployment, content in zip(parent_ids, deployments, contents):
        identity = (deployment, content)
        _require(parent not in parent_metadata or parent_metadata[parent] == identity,
                 'one content and source deployment per parent')
        parent_metadata[parent] = identity; counts[parent] += 1
    membership, codes = _membership(parent_ids, ordered, phi)
    w = mass / mass.sum()
    parent_mass = membership @ w
    parent_mean = (membership @ (w[:, None] * phi)) / parent_mass[:, None]
    mean = w @ phi
    between_delta = parent_mean - mean
    within_delta = phi - parent_mean[codes]
    total = _cov(phi - mean, w)
    between = _cov(between_delta, parent_mass)
    within = _cov(within_delta, w)

    parent_deployments = [parent_metadata[key][0] for key in ordered]
    parent_contents = [parent_metadata[key][1] for key in ordered]
    deployment_ids = sorted(set(parent_deployments))
    deployment_membership, deployment_codes = _membership(parent_deployments, deployment_ids, phi)
    deployment_mass = deployment_membership @ parent_mass
    deployment_mean = (deployment_membership @ (parent_mass[:, None] * parent_mean)) / deployment_mass[:, None]
    content_groups = list(zip(parent_deployments, parent_contents))
    content_ids = sorted(set(content_groups))
    content_membership, content_codes = _membership(content_groups, content_ids, phi)
    content_mass = content_membership @ parent_mass
    content_mean = (content_membership @ (parent_mass[:, None] * parent_mean)) / content_mass[:, None]
    dep_lookup = {deployment: index for index, deployment in enumerate(deployment_ids)}
    content_dep_codes = torch.as_tensor([dep_lookup[key[0]] for key in content_ids], dtype=torch.long, device=phi.device)
    deployment = _cov(deployment_mean - mean, deployment_mass)
    content_given_deployment = _cov(content_mean - deployment_mean[content_dep_codes], content_mass)
    parent_given_deployment_content = _cov(parent_mean - content_mean[content_codes], parent_mass)
    matrices = dict(total=total, between=between, within=within, deployment=deployment,
                    content_given_deployment=content_given_deployment,
                    parent_given_deployment_content=parent_given_deployment_content)
    checks = _matrix_checks(matrices)
    nested_error = float((between - deployment - content_given_deployment - parent_given_deployment_content).abs().max().cpu())
    _require(nested_error <= TOLERANCE * max(1., float(between.abs().max().cpu())), 'nested covariance reconstruction gate')

    norm_squared = phi.square().sum(1)
    norm_error = float((norm_squared - 1).abs().max().cpu())
    parent_mean_norm = parent_mean.square().sum(1)
    trace_t = total.trace(); trace_b = between.trace(); trace_w = within.trace()
    unit_t = abs(float((trace_t - (1 - mean.square().sum())).cpu()))
    unit_w = abs(float((trace_w - (parent_mass @ (1 - parent_mean_norm))).cpu()))
    unit_b = abs(float((trace_b - (parent_mass @ parent_mean_norm - mean.square().sum())).cpu()))
    if unit_phi:
        _require(norm_error <= 1e-12, 'unit phi norm gate')
        _require(max(unit_t, unit_w, unit_b) <= TOLERANCE, 'unit phi trace identities')

    within_squared = within_delta.square().sum(1)
    parent_within_contribution = membership @ (w * within_squared)
    parent_within_trace = parent_within_contribution / parent_mass
    parent_distance = between_delta.square().sum(1)
    parent_between_contribution = parent_mass * parent_distance
    parent_values = torch.cat([parent_mass[:, None], parent_within_trace[:, None],
                               parent_between_contribution[:, None], parent_within_contribution[:, None],
                               parent_distance[:, None], parent_mean], 1).cpu().numpy()
    parent_records = []
    for parent, values in zip(ordered, parent_values):
        dep, content = parent_metadata[parent]
        parent_records.append(dict(parent_token=parent, source_deployment=dep, content_id=content,
                                   views=int(counts[parent]), mass=float(values[0]),
                                   within_trace=float(values[1]), between_contribution=float(values[2]),
                                   within_contribution=float(values[3]), distance_to_business_squared=float(values[4]),
                                   mean_phi=values[5:].tolist()))

    # Fixed deployment-stratified trace summaries, obtained from the same
    # parent means and within deviations without additional feature forwards.
    within_by_parent = parent_within_trace
    dep_within = (deployment_membership @ (parent_mass * within_by_parent)) / deployment_mass
    dep_between_squared = (parent_mean - deployment_mean[deployment_codes]).square().sum(1)
    dep_between = (deployment_membership @ (parent_mass * dep_between_squared)) / deployment_mass
    dep_values = torch.stack([deployment_mass, dep_between, dep_within], 1).cpu().numpy()
    deployment_records = []
    for dep, values in zip(deployment_ids, dep_values):
        tt = float(values[1] + values[2])
        deployment_records.append(dict(source_deployment=dep, mass=float(values[0]),
                                       parents=parent_deployments.count(dep),
                                       contents=len({content for deployment_value, content in content_groups if deployment_value == dep}),
                                       T_B=float(values[1]), T_W=float(values[2]), T_T=tt,
                                       rho_B=float(values[1] / tt) if tt > TRACE_FLOOR else None,
                                       rho_W=float(values[2] / tt) if tt > TRACE_FLOOR else None))
    numeric = torch.stack([trace_t, trace_b, trace_w, deployment.trace(),
                           content_given_deployment.trace(), parent_given_deployment_content.trace()]).cpu().numpy()
    tt, tb, tw, td, tc, tp = map(float, numeric)
    parent_within_np = parent_values[:, 1]
    summary = dict(T_T=tt, T_B=tb, T_W=tw,
                   rho_B=tb / tt if tt > TRACE_FLOOR else None,
                   rho_W=tw / tt if tt > TRACE_FLOOR else None,
                   trace_near_zero=bool(tt <= TRACE_FLOOR), ratio_threshold=TRACE_FLOOR,
                   T_deployment=td, T_content_given_deployment=tc,
                   T_parent_given_deployment_content=tp,
                   rows=n, dimension=dimension, parents=len(ordered),
                   deployments=len(deployment_ids), contents=len(set(contents)),
                   original_mass=float(mass.sum().cpu()), normalized_mass_error=abs(float(w.sum().cpu()) - 1.),
                   parent_views_min=min(counts.values()), parent_views_max=max(counts.values()),
                   parent_within_Q25=float(np.quantile(parent_within_np, .25)),
                   parent_within_median=float(np.median(parent_within_np)),
                   parent_within_Q75=float(np.quantile(parent_within_np, .75)),
                   parent_within_Q90=float(np.quantile(parent_within_np, .90)),
                   parent_within_max=float(parent_within_np.max()),
                   nested_reconstruction_max_abs_error=nested_error,
                   phi_unit_norm_error=norm_error if unit_phi else None,
                   unit_trace_total_error=unit_t if unit_phi else None,
                   unit_trace_within_error=unit_w if unit_phi else None,
                   unit_trace_between_error=unit_b if unit_phi else None,
                   passed=True, **checks)
    return dict(matrices=matrices, mean=mean, parent_mean=parent_mean, parent_ids=ordered,
                parent_records=parent_records, deployment_records=deployment_records, summary=summary)


@torch.no_grad()
def project(result_or_matrices, A):
    """Project an existing split into frozen centered Fourier-score units."""
    matrices = result_or_matrices.get('matrices', result_or_matrices)
    _require(set(MATRIX_NAMES) <= set(matrices), 'projection covariance inventory')
    reference = matrices['total']
    _require(isinstance(A, torch.Tensor) and A.ndim == 2 and A.shape[1] == reference.shape[0]
             and A.device == reference.device and A.dtype == torch.float64
             and bool(torch.isfinite(A).all()), 'finite same-coordinate projection matrix')
    projected = {key: A @ matrices[key] @ A.T for key in MATRIX_NAMES}
    checks = _matrix_checks(projected)
    traces = torch.stack([projected[key].trace() for key in MATRIX_NAMES]).cpu().numpy()
    tt, tb, tw, td, tc, tp = map(float, traces)
    summary = dict(T_T=tt, T_B=tb, T_W=tw,
                   rho_B=tb / tt if tt > TRACE_FLOOR else None,
                   rho_W=tw / tt if tt > TRACE_FLOOR else None,
                   trace_near_zero=bool(tt <= TRACE_FLOOR),
                   T_deployment=td, T_content_given_deployment=tc,
                   T_parent_given_deployment_content=tp,
                   dimension=A.shape[0], ratio_threshold=TRACE_FLOOR, passed=True, **checks)
    nested_error = float((projected['between'] - projected['deployment']
                          - projected['content_given_deployment'] - projected['parent_given_deployment_content']).abs().max().cpu())
    _require(nested_error <= TOLERANCE * max(1., float(projected['between'].abs().max().cpu())),
             'projected nested covariance reconstruction gate')
    summary['nested_reconstruction_max_abs_error'] = nested_error
    return dict(matrices=projected, summary=summary)
