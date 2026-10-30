"""OSC1 weighted original-coordinate population moments; no I/O or fitting.

These are empirical finite-M moments, not latent conditional variances. All
coordinates must already share the caller's fixed training standardization.
"""
from __future__ import annotations

import numpy as np
import torch

TOLERANCE = 1e-10
TRACE_FLOOR = 1e-12
BLOCKS = {'x167': (0, 167), 'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}


def require(condition, message):
    if not bool(condition):
        raise RuntimeError('OSC1 ' + message)


def max_error(value, reference):
    return float((value - reference).abs().max())


def gate(value, reference, message, tolerance=TOLERANCE):
    error = max_error(value, reference)
    limit = tolerance * max(1., float(reference.abs().max()))
    require(error <= limit, message + ': error=' + str(error) + ', limit=' + str(limit))
    return error


@torch.no_grad()
def moments(x, mass, parent_ids):
    """Exact weighted total/between-parent/within-parent covariance.

    Repeated rows retain their mass; arbitrary strictly positive row weights
    and unequal numbers of views per parent are supported. Parent identifiers
    only form groups, and never enter numerical classification coordinates.
    """
    require(isinstance(x, torch.Tensor) and isinstance(mass, torch.Tensor), 'tensor moments')
    require(x.ndim == 2 and len(x) > 0 and x.shape[1] > 0, 'nonempty feature matrix')
    require(mass.shape == (len(x),) and x.dtype == mass.dtype == torch.float64
            and x.device == mass.device, 'same-device float64 moment inputs')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
            and bool((mass > 0).all()), 'finite features and strictly positive masses')
    require(len(parent_ids) == len(x), 'one parent identifier per row')
    parents = list(map(str, parent_ids))
    require(all(parents), 'nonempty parent identifiers')
    ordered = sorted(set(parents))
    lookup = {parent: index for index, parent in enumerate(ordered)}
    codes_np = np.asarray([lookup[parent] for parent in parents], dtype=np.int64)
    codes = torch.as_tensor(codes_np, device=x.device, dtype=torch.long)
    membership = torch.nn.functional.one_hot(codes, len(ordered)).T.to(dtype=x.dtype)
    normalized = mass / mass.sum()
    parent_mass = membership @ normalized
    parent_mean = (membership @ (normalized[:, None] * x)) / parent_mass[:, None]
    mean = normalized @ x
    parent_rows = parent_mean[codes]
    total_delta, parent_delta, within_delta = x - mean, parent_mean - mean, x - parent_rows
    total = total_delta.T @ (normalized[:, None] * total_delta)
    between = parent_delta.T @ (parent_mass[:, None] * parent_delta)
    within = within_delta.T @ (normalized[:, None] * within_delta)
    reconstruction_error = gate(total, between + within, 'total = between + within')
    require(all(bool(torch.isfinite(v).all()) for v in (mean, total, between, within)),
            'finite empirical moments')
    for name, matrix in [('total', total), ('between', between), ('within', within)]:
        gate(matrix, matrix.T, name + ' covariance symmetry')
        require(float(matrix.diag().min()) >= -TOLERANCE * max(1., float(matrix.abs().max())),
                name + ' nonnegative covariance diagonal')
    return dict(mean=mean, parent_mean=parent_mean, parent_rows=parent_rows,
                parent_mass=parent_mass, parent_ids=ordered, parent_codes=codes,
                total=total, between=between, within=within,
                T_T=float(total.trace()), T_B=float(between.trace()), T_W=float(within.trace()),
                normalized_mass=normalized, reconstruction_error=reconstruction_error,
                coordinate='original-standardized', population_normalization=True,
                finite_view_empirical=True)


@torch.no_grad()
def summarize_blocks(x, mass, parent_ids, blocks=None):
    """Separate original-coordinate block moments, never spectral moments."""
    blocks = BLOCKS if blocks is None else blocks
    result = {}
    for name, bounds in blocks.items():
        start, stop = map(int, bounds)
        require(0 <= start < stop <= x.shape[1], 'valid block slice ' + str(name))
        result[str(name)] = moments(x[:, start:stop], mass, parent_ids)
    return result
