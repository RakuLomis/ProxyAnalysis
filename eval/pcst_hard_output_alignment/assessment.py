"""Score sealed T forecasts on a common C3 truth, without fitting or I/O."""
from collections import defaultdict
from statistics import mean

import torch

from eval.paired_conditional_spectral_transport_pcst1 import common, spectrum
from eval.pcst_connection_crps_audit.diagnostics import (
    ARMS as FROZEN_ARMS, ATOL, RAW_AXES, RTOL, _joint_error, _phase_residual, _squared, crps_terms,
)
from . import physical


NEW_ARMS = ('PCST2-P', 'PCST2-Perm')
ARMS = FROZEN_ARMS + NEW_ARMS
SELECTED = tuple(RAW_AXES[k] for k in physical.SELECTED_ATOMS)
PAIRS = tuple((NEW_ARMS[0], control) for control in ('PCST-P', 'K00P', NEW_ARMS[1]))
REPLAY_FIELDS = ('physical_crps_raw', 'physical_crps_std', 'conditional_cf_mse', 'joint_cf_mse')
AXIS_EXTREMA = ('maximum_prediction', 'maximum_truth', 'maximum_raw_crps', 'C9_maximum_truth',
                'largest_connection_crps_share')


def _require(condition, detail):
    if not bool(condition):
        raise ValueError(f'HOA1 assessment: {detail}')


def _paired(a, b):
    return (a.keys == b.keys and torch.equal(a.parent, b.parent)
            and torch.equal(a.parent_content, b.parent_content)
            and len(a.groups) == len(b.groups)
            and all(torch.equal(x, y) for x, y in zip(a.groups, b.groups)))


def _content_tensor(values, groups, visits):
    return torch.stack([values[groups[j]].mean(0) for j in visits]).mean(0)


@torch.no_grad()
def compare(restored, candidates, codec, *, scope=None, guard=None, synthetic=False):
    """Return finite JSON-safe scores. Source authentication and pre-truth sealing are caller duties."""
    guard = guard or (lambda: None)
    _require(set(candidates) == set(NEW_ARMS) and set(restored.clouds) == set(FROZEN_ARMS),
             'complete registered T arm roster')
    if not synthetic:
        _require(restored.proof['exact_replay'] and restored.proof['truth_decoded'] is False
                 and restored.barrier, 'frozen replay before C3 scoring')
    held, pre, train = restored.truth, restored.groups, restored.train_post
    _require(_paired(held, pre) and _paired(train, restored.train_pre), 'same ordered paired members')
    split = restored.proof['split']
    role = (scope or {}).get('role', {})
    _require(not role or role['id'] == restored.proof['role_id'], 'consistent role metadata')
    names = restored.content_names
    membership = held.parent_content.tolist()
    _require(set(membership) == set(names) and len(set(names.values())) == len(names), 'held content roster')
    visits = {k: [i for i, member in enumerate(membership) if member == k] for k in names}
    _require(synthetic or len(names) == 3 and all(len(v) == 4 for v in visits.values())
             and len(train.keys) == 36 and len(set(train.parent_content.tolist())) == 9
             and set(split['held']) == set(names.values()) and len(split['train']) == 9
             and set(split['train']).isdisjoint(split['held']), 'C9 train and held C3 only')
    archived = {(r['arm'], r['content']): r['metrics'] for r in restored.old_T}
    _require(len(archived) == len(restored.old_T)
             and (synthetic and not archived or set(archived) == {(a, n) for a in FROZEN_ARMS
                                                                  for n in names.values()}),
             'unique archived original scores on these contents')

    mass = spectrum.hierarchy(train.parent, train.parent_content).connection_mass
    raw_scale = restored.raw_scale
    log_scale = spectrum.coordinates(train.values.log1p(), mass).scale
    _, selected_scale = physical.target_log_scale(train.values, mass)
    log_scale[list(physical.SELECTED_ATOMS)] = selected_scale
    train_high = train.values.amax(0)
    _require(torch.equal(raw_scale, spectrum.coordinates(train.values, mass).scale), 'frozen raw scales')
    coords, y = restored.coords, held.values
    for x in (y, held.encoded, pre.encoded, train.values, raw_scale, log_scale, coords.mean, coords.scale):
        spectrum.float64(x, synthetic=synthetic)
    truth_std = coords.transform(held.encoded)
    freqs = spectrum.frequency_bank(y.device, evaluation=True)
    pre_phase = spectrum.phase(coords.transform(pre.encoded), freqs)
    true_phase = spectrum.phase(truth_std, freqs)
    zero = y.eq(0)
    rows, replays = [], []
    for arm, cloud in (restored.clouds | candidates).items():
        guard()
        draw, latent = cloud.atoms, cloud.latent
        _require(draw.shape == latent.shape and draw.shape[1:] == y.shape
                 and (synthetic or len(draw) == 64), 'M64 and same ordered connections')
        for x in (draw, latent):
            spectrum.float64(x, synthetic=synthetic)
        hard = codec.encode(draw.reshape(-1, len(RAW_AXES))).reshape_as(latent)
        raw, absolute, spread, ordered = crps_terms(draw, y)
        log_raw = crps_terms(draw.log1p(), y.log1p(), centered_spread=True)[0]/log_scale
        enc_latent = crps_terms(coords.transform(latent), truth_std, centered_spread=True)[0]
        enc_hard = crps_terms(coords.transform(hard), truth_std, centered_spread=True)[0]
        diff = _phase_residual(hard, true_phase, coords, freqs)
        hard_joint = _joint_error(diff, pre_phase, held.groups)
        conditional = _squared(diff).mean(-1)
        zero_pred = draw.eq(0).to(draw.dtype).mean(0)
        axis_values = dict(physical_crps_raw=raw, physical_crps_std=raw/raw_scale,
                           hard_log_crps_std=log_raw, raw_absolute=absolute, raw_spread=spread,
                           truth_zero_rate=zero.to(draw.dtype), predicted_zero_rate=zero_pred,
                           truth_zero_predicted_positive=zero*(1-zero_pred),
                           truth_positive_predicted_zero=(~zero)*zero_pred,
                           predicted_above_C9_max=draw.gt(train_high).to(draw.dtype).mean(0),
                           truth_above_C9_max=y.gt(train_high).to(draw.dtype))
        axis_by_connection = torch.stack(tuple(axis_values.values()), dim=1)
        for key, name in sorted(names.items()):
            guard()
            content_token = common.digest(['RCA1-content', str(name)])[:16]
            members = visits[key]
            index = torch.cat([held.groups[j] for j in members])
            weights = torch.cat([raw.new_full((len(held.groups[j]),), 1 / (len(members)*len(held.groups[j])))
                                 for j in members])
            vectors = _content_tensor(axis_by_connection, held.groups, members).tolist()
            by_axis = {axis: {metric: values[k] for metric, values in zip(axis_values, vectors)}
                       for k, axis in enumerate(RAW_AXES)}
            max_values = torch.stack((ordered[-1, index].amax(0), y[index].amax(0),
                                      raw[index].amax(0), train_high)).tolist()
            contribution = weights[:, None]*raw[index]
            contribution_total = contribution.sum(0)
            share = torch.where(contribution_total > 0, contribution.amax(0)/contribution_total, 0.).tolist()
            for k, axis in enumerate(RAW_AXES):
                by_axis[axis].update(zip(AXIS_EXTREMA[:4], (values[k] for values in max_values)))
                by_axis[axis]['largest_connection_crps_share'] = share[k]
            result = {metric: mean(values) for metric, values in zip(axis_values, vectors)}
            result.update(selected_hard_log_crps_std=mean(by_axis[k]['hard_log_crps_std'] for k in SELECTED),
                          encoded_latent_crps=float(_content_tensor(enc_latent, held.groups, members).mean()),
                          encoded_hard_crps=float(_content_tensor(enc_hard, held.groups, members).mean()),
                          conditional_cf_mse=float(_content_tensor(conditional, held.groups, members)),
                          joint_cf_mse=float(hard_joint[members].mean()))
            old = archived.get((arm, name))
            if old is not None:
                _require(set(REPLAY_FIELDS) <= set(old), 'all four frozen replay score fields')
                errors = {field: abs(result[field] - old[field]) for field in REPLAY_FIELDS}
                _require(all(err <= ATOL + RTOL*abs(old[k]) for k, err in errors.items()),
                         f'old T score mismatch for {arm}, {content_token}: {errors}')
                replays.append(dict(arm=arm, content=content_token, absolute_error=errors))
            rows.append(dict(arm=arm, role_id=restored.proof['role_id'], target=role.get('target'),
                             scheme=split['scheme'], slot=split['slot'], path='T', content=content_token,
                             n_visits=len(members), n_connections=len(index), n_draws=len(draw),
                             metrics=result, axes=by_axis))
    return dict(rows=rows, old_score_replay=replays, raw_scale=raw_scale.tolist(), log_scale=log_scale.tolist(),
                scope_id=restored.proof.get('scope_id'), selected_axes=list(SELECTED))


def summarize(results):
    """Use equal role×split×content cells and paired differences on the same exact roster."""
    panel = defaultdict(dict)
    for result in results:
        for row in result['rows']:
            key = tuple(row[k] for k in ('role_id', 'target', 'scheme', 'slot', 'content'))
            _require(row['arm'] not in panel[key], f'duplicate paired cell {key}')
            panel[key][row['arm']] = row
    strata = defaultdict(list)
    for key, rows in panel.items():
        _require(set(rows) == set(ARMS), f'incomplete paired cell {key}')
        strata[('ALL', None)].append(rows)
        strata[(key[2], None)].append(rows)
        if key[1] is not None:
            strata[(key[2], key[1])].append(rows)
    summary = []
    for (scheme, target), cells in strata.items():
        first = cells[0][ARMS[0]]
        metrics = tuple(first['metrics'])
        arm_means = {arm: {k: mean(cell[arm]['metrics'][k] for cell in cells) for k in metrics} for arm in ARMS}
        axis_means = {arm: {a: {k: mean(cell[arm]['axes'][a][k] for cell in cells)
                                for k in first['axes'][a]} for a in RAW_AXES} for arm in ARMS}
        axis_extrema = {arm: {a: {k: max(cell[arm]['axes'][a][k] for cell in cells)
                                  for k in AXIS_EXTREMA} for a in RAW_AXES} for arm in ARMS}
        contrasts = []
        for arm, control in PAIRS:
            def delta(metric, axis=None):
                if axis is None:
                    diff = [c[arm]['metrics'][metric]-c[control]['metrics'][metric] for c in cells]
                else:
                    diff = [c[arm]['axes'][axis][metric]-c[control]['axes'][axis][metric] for c in cells]
                return dict(mean=mean(diff), lower_fraction=mean(d < 0 for d in diff))

            contrasts.append(dict(arm=arm, control=control,
                                  metrics={k: delta(k) for k in metrics},
                                  axes={a: {k: delta(k, a) for k in first['axes'][a]} for a in RAW_AXES}))
        summary.append(dict(scheme=scheme, target=target, paired_cells=len(cells),
                            independent_contents=len({cell[ARMS[0]]['content'] for cell in cells}),
                            arm_means=arm_means, axis_means=axis_means, axis_extrema=axis_extrema,
                            contrasts=contrasts))
    return summary
