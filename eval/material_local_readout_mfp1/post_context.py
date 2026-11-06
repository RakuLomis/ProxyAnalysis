"""MFP1 POST-Q4 from the *supplied* standardized post167 row.

No readers, parent joins, fitted scales, or historical controllers live here.
CPU execution requires the explicit synthetic-only flag.
"""
from __future__ import annotations

import torch

VERSION = 'MFP1-post-q4-v1'
INPUT_DIMENSIONS = 167
Q_INDICES = (106, 98, 99, 27)
T_SLICE = (96, 107)
Q_NAMES = ('log1p_F', 'log1p_sum_U_up', 'log1p_sum_U_down', 'U_down_zero_bin')
STATISTICS = ('W_up', 'W_down', 'U_up', 'U_down', 'P_up', 'P_down',
              'E_up', 'E_down', 'FR_packet_runs', 'R_unique_zero_runs')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 post context: ' + str(message))


def validate(x, *, synthetic=False):
    require(torch.is_tensor(x) and x.dtype == torch.float64 and x.ndim == 2
            and x.shape[1] == INPUT_DIMENSIONS and len(x) > 0,
            'finite nonempty float64 post167 matrix required')
    require(x.is_cuda or (synthetic and x.device.type == 'cpu'),
            'production requires CUDA; CPU is synthetic-only')
    require(bool(torch.isfinite(x).all()), 'NaN/Inf input is a numerical error')
    return x


def extract(x, *, synthetic=False):
    """Return Q4 and T11 of each actual row; never clip or replace a view."""
    validate(x, synthetic=synthetic)
    return x[:, Q_INDICES], x[:, T_SLICE[0]:T_SLICE[1]]


def mapping_audit(statistic_names, histogram_names, representation_columns=None):
    """Independently derive positions from an authenticated producer schema.

    The caller obtains these ordinary lists through its META authority.  This
    function never imports the old producer, loads tensors, or approves paths.
    """
    stats = tuple(statistic_names)
    require(stats == STATISTICS, 'ten-statistic order differs from Z167-POS')
    expected_hist = [f'h{j:02d}_{b:02d}' for j in range(10)
                     for b in range(9 if j < 4 else 10)]
    require(list(histogram_names) == expected_hist and len(expected_hist) == 96,
            'H96 bin order/length differs from producer schema')
    total_positions = {name: len(expected_hist) + i for i, name in enumerate(stats)}
    zero_position = sum(9 if i < 4 else 10 for i in range(stats.index('U_down')))
    derived = (len(expected_hist) + len(stats), total_positions['U_up'],
               total_positions['U_down'], zero_position)
    require(derived == Q_INDICES and (len(expected_hist), derived[0] + 1) == T_SLICE,
            'independently derived POST-Q4/T11 positions differ')
    if representation_columns is not None:
        columns = list(representation_columns)
        raw = [f'x{i:03d}' for i in range(INPUT_DIMENSIONS)]
        require(columns == raw or columns == ['Z167-POS_' + name for name in raw],
                'Z167-POS coordinate order differs')
    return dict(passed=True, version=VERSION, q_indices=list(derived),
                q_names=list(Q_NAMES), t11_slice=list(T_SLICE),
                source='caller-authenticated producer schema', hardcode_only=False)


def reference_mass(labels, is_target, *, synthetic=False):
    """Balanced real X/T reference: C source:target=1:2; U source-only."""
    require(torch.is_tensor(labels) and labels.dtype == torch.long and labels.ndim == 1,
            'reference labels must be a long vector')
    require(torch.is_tensor(is_target) and is_target.dtype == torch.bool
            and is_target.shape == labels.shape and is_target.device == labels.device,
            'reference target mask shape/device/type')
    require(labels.is_cuda or (synthetic and labels.device.type == 'cpu'),
            'production reference masses require CUDA')
    require(len(labels) > 0 and bool(((labels >= 0) & (labels < 6)).all()), 'six-class labels')
    mass = torch.zeros(len(labels), dtype=torch.float64, device=labels.device)
    c_classes = []
    for label in range(6):
        source = (labels == label) & ~is_target
        target = (labels == label) & is_target
        require(bool(source.any()), 'every class needs real source reference rows')
        if bool(target.any()):
            c_classes.append(label)
            mass[source] = (1. / 18.) / int(source.sum())
            mass[target] = (1. / 9.) / int(target.sum())
        else:
            mass[source] = (1. / 6.) / int(source.sum())
    require(len(c_classes) == 4, 'exactly four C classes and two source-only U classes')
    require(abs(float(mass.sum()) - 1.) <= 1e-12 and bool((mass > 0).all()),
            'reference positive total mass one')
    return mass
