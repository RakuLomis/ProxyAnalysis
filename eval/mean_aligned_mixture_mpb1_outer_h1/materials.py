"""MPB1-H1 fixed outer-risk construction; no I/O, fitting or scope discovery.

Input rows already occupy the one certified historical training coordinate.
This module never computes a scale, alters an old mean, resamples M8, or joins
source-pre and source-post identities.  The 1/2 mixture is a risk mixture.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy

import torch
import torch.nn.functional as F


ARMS = ('F-RR', 'F-P', 'F-G')
INPUT_ROWS = {'RR': 160, 'S': 640, 'RP': 832, 'RG': 832}
OUTPUT_ROWS = {'F-RR': 544, 'F-P': 1312, 'F-G': 1312}
BETA = .5
TOLERANCE = 1e-10
MASS_TOLERANCE = 1e-12


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1-H1 materials: ' + message)


def _close(value, expected, message, tolerance=TOLERANCE):
    error = float((value - expected).abs().max())
    require(error <= tolerance * max(1., float(expected.abs().max())), message)
    return error


def _quality(data, count):
    require(isinstance(data, dict) and {'x', 'y', 'mass'} <= set(data), 'risk arrays missing')
    x, y, mass = (data[k] for k in ('x', 'y', 'mass'))
    require(all(isinstance(v, torch.Tensor) for v in (x, y, mass)) and x.is_cuda
            and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long
            and x.device == y.device == mass.device and x.shape == (count, 167)
            and y.shape == mass.shape == (count,) and bool(torch.isfinite(x).all())
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and bool(((y >= 0) & (y < 6)).all()), 'finite CUDA64 x167/long labels/positive mass')
    total = abs(float(mass.sum()) - 1.)
    classes = F.one_hot(y, 6).to(mass.dtype).T @ mass
    error = float((classes - 1/6).abs().max())
    require(total <= MASS_TOLERANCE and error <= MASS_TOLERANCE,
            'unit total and six equal class masses')
    return dict(rows=count, total_mass_error=total, class_mass_error=error,
                class_mass=classes.detach().cpu().tolist())


def _slice(data, index):
    return {k: data[k][index] for k in ('x', 'y', 'mass')}


def _take_u(y, missing):
    return torch.isin(y, torch.tensor(missing, dtype=y.dtype, device=y.device))


def _mean(data, label):
    take = data['y'] == int(label)
    require(bool(take.any()), 'class mean needs nonempty support')
    weight = data['mass'][take]
    return (weight / weight.sum()) @ data['x'][take]


def _members(data, name, indices, role, offset=0):
    old = data.get('members')
    require(old is None or isinstance(old, list) and len(old) == len(data['x']),
            'optional original member rows must cover the entire input')
    result = []
    for j, index in enumerate(indices):
        value = {} if old is None else deepcopy(old[int(index)])
        require(isinstance(value, dict), 'member metadata must be a dictionary')
        value.update(row_index=offset+j, role_id=role['id'], source_material=name,
                     source_row_index=int(index))
        result.append(value)
    return result


def _m8(data, name, role):
    members = data.get('members')
    require(isinstance(members, list) and len(members) == 832,
            name + ' requires the certified original832 member identities')
    groups = defaultdict(list)
    ys = data['y'].detach().cpu().tolist()
    for index in range(64, 832):
        member = members[index]
        require(isinstance(member, dict)
                and {'parent_token', 'source_deployment', 'content_id', 'class_id', 'view'} <= set(member),
                name + ' complete inherited parent/view metadata')
        require(member['class_id'] == ys[index] and member['class_id'] in role['missing']
                and member['source_deployment'] in role['sources']
                and member['content_id'] in role['U_contents']
                and ('role_id' not in member or member['role_id'] == role['id']),
                name + ' generated members are legal source-U training rows')
        parent = str(member['parent_token'])
        require(bool(parent), name + ' nonempty source parent identity')
        groups[parent].append(index)
    require(len(groups) == 96, name + ' exact96 source-U parents')
    counts = defaultdict(int)
    content_classes = defaultdict(set)
    for parent, indices in groups.items():
        rows = [members[i] for i in indices]
        require(len(rows) == 8 and sorted(row['view'] for row in rows) == list(range(8))
                and all(len({row[key] for row in rows}) == 1
                        for key in ('source_deployment', 'content_id', 'class_id')),
                name + ' intact eight views with common parent attributes')
        counts[(rows[0]['source_deployment'], rows[0]['content_id'])] += 1
        content_classes[rows[0]['content_id']].add(rows[0]['class_id'])
    require(set(counts) == {(source, content) for source in role['sources'] for content in role['U_contents']}
            and all(count == 4 for count in counts.values()),
            name + ' each source/content retains exactly four parent visits')
    require(all(len(labels) == 1 for labels in content_classes.values())
            and all(sum(labels == {label} for labels in content_classes.values()) == 4
                    for label in role['missing']), name + ' four complete contents per U class')
    return groups


@torch.no_grad()
def build(role, datasets):
    """Build F-RR544/F-P1312/F-G1312 from frozen outer RR/S/RP/RG.

    Returns ``dict(risks=..., audit=...)``. Original inputs remain untouched;
    members are provenance only and are never included in numerical features.
    """
    require(set(INPUT_ROWS) <= set(datasets), 'complete frozen RR/S/RP/RG inputs')
    require(role['kind'] == 'outer' and len(role['sources']) == len(set(role['sources'])) == 3
            and role.get('target') not in role['sources']
            and len(role['missing']) == len(set(role['missing'])) == 2
            and set(role['missing']) <= set(range(6)), 'original outer three-source/two-U role')
    require(len(role['train_contents']) == len(set(role['train_contents'])) == 24
            and len(role['C_contents']) == len(set(role['C_contents'])) == 16
            and len(role['U_contents']) == len(set(role['U_contents'])) == 8
            and set(role['C_contents']).isdisjoint(role['U_contents'])
            and set(role['C_contents']) | set(role['U_contents']) == set(role['train_contents'])
            and len(role['validation_contents']) == len(set(role['validation_contents'])) == 6
            and set(role['train_contents']).isdisjoint(role['validation_contents']),
            'complete24 training contents and disjoint six held contents')
    inputs = {name: _quality(datasets[name], rows) for name, rows in INPUT_ROWS.items()}
    rr, strong, pair, group = (datasets[n] for n in ('RR', 'S', 'RP', 'RG'))
    require(all(data['x'].device == rr['x'].device for data in (strong, pair, group)),
            'one original coordinate device')
    for key in ('mu', 'scale'):
        values = [data[key] for data in (rr, strong, pair, group) if key in data]
        require(not values or all(isinstance(value, torch.Tensor) and value.shape == (167,)
                and value.device == rr['x'].device and value.dtype == torch.float64
                and bool(torch.isfinite(value).all()) and (key != 'scale' or bool((value > 0).all()))
                and torch.equal(value, values[0]) for value in values),
                'input frozen coordinate mismatch: ' + key)
    missing = tuple(map(int, role['missing']))
    covered = tuple(label for label in range(6) if label not in missing)
    require(not bool(_take_u(rr['y'][:64], missing).any())
            and bool(_take_u(rr['y'][64:], missing).all()), 'RR C64 then source-U96')
    thin, real_u = _slice(rr, slice(0, 64)), _slice(rr, slice(64, 160))
    _close(thin['mass'], thin['mass'].new_full((64,), 1/96), 'RR target C mass', MASS_TOLERANCE)
    _close(real_u['mass'], real_u['mass'].new_full((96,), 1/288), 'RR source U mass', MASS_TOLERANCE)
    require(torch.equal(strong['y'][:288], strong['y'][288:576]), 'S main/CORAL labels/order')
    expected_source_mass = torch.where(_take_u(strong['y'][:288], missing),
                                      strong['mass'].new_tensor(1/576), strong['mass'].new_tensor(1/1152))
    for start in (0, 288):
        _close(strong['mass'][start:start+288], expected_source_mass,
               'unaltered original S source/CORAL quality', MASS_TOLERANCE)
    _close(strong['mass'][576:], strong['mass'].new_full((64,), 1/192),
           'unaltered original S target C quality', MASS_TOLERANCE)
    require(torch.equal(strong['x'][576:], thin['x']) and torch.equal(strong['y'][576:], thin['y']),
            'RR and S share exactly the same target C feature/label order')
    cindices = torch.nonzero(~_take_u(strong['y'], missing), as_tuple=False).flatten()
    require(len(cindices) == 448, 'Full-C448 original S C rows')
    full = _slice(strong, cindices)
    parts = {}
    for name, start, stop, count in [('source-raw', 0, 288, 192),
                                    ('source-CORAL', 288, 576, 192), ('target-C', 576, 640, 64)]:
        index = torch.nonzero(~_take_u(strong['y'][start:stop], missing), as_tuple=False).flatten()+start
        require(len(index) == count, 'Full-C original ' + name + ' support')
        parts[name] = _slice(strong, index)
    for label in covered:
        require(int((parts['source-raw']['y'] == label).sum()) == 48
                and int((parts['source-CORAL']['y'] == label).sum()) == 48
                and int((thin['y'] == label).sum()) == 16, 'each C class source48/CORAL48/target16')
    for label in missing:
        require(int((real_u['y'] == label).sum()) == 48, 'each U class has48 real source parents')
    m8 = {name: _m8(datasets[name], name, role) for name in ('RP', 'RG')}
    u = {'RR': real_u}
    u_means = []
    for name, original in [('P', pair), ('G', group)]:
        require(all(torch.equal(original[key][:64], thin[key]) for key in ('x', 'y', 'mass')),
                name + ' original target C64 unchanged')
        require(bool(_take_u(original['y'][64:], missing).all()), name + ' generated suffix contains only U')
        _close(original['mass'][64:], original['mass'].new_full((768,), 1/2304),
               name + ' original generated quality', MASS_TOLERANCE)
        generated = _slice(original, slice(64, 832))
        u[name] = dict(x=torch.cat([real_u['x'], generated['x']]),
                       y=torch.cat([real_u['y'], generated['y']]),
                       mass=torch.cat([BETA*real_u['mass'], (1-BETA)*generated['mass']]))
        for label in missing:
            require(int((generated['y'] == label).sum()) == 384, name + ' each U class48 parents/M8')
            real_mean, generated_mean, mixed_mean = (_mean(value, label) for value in (real_u, generated, u[name]))
            error = _close(generated_mean, real_mean, name + ' frozen U is already aligned to RR')
            mixed_error = _close(mixed_mean, real_mean, name + ' mixture retains RR class location')
            u_means.append(dict(kind=name, class_id=label, RR_mean=real_mean.detach().cpu().tolist(),
                generated_mean=generated_mean.detach().cpu().tolist(), mixture_mean=mixed_mean.detach().cpu().tolist(),
                generated_RR_mean_error=error, mixture_RR_mean_error=mixed_error))
    risks = {}
    crows = cindices.detach().cpu().tolist()
    for kind in ('RR', 'P', 'G'):
        risk = {key: torch.cat([full[key], u[kind][key]]) for key in ('x', 'y', 'mass')}
        members = _members(strong, 'S', crows, role)
        members += _members(rr, 'RR', range(64, 160), role, len(members))
        if kind != 'RR':
            original = pair if kind == 'P' else group
            members += _members(original, 'RP' if kind == 'P' else 'RG', range(64, 832), role, len(members))
        require(len(members) == len(risk['x']), 'complete output row provenance')
        masses, classes = risk['mass'].detach().cpu().tolist(), risk['y'].detach().cpu().tolist()
        for index, member in enumerate(members):
            if 'within_class_mass' in member:
                member['source_within_class_mass'] = member['within_class_mass']
            if 'slot_type' in member:
                member['source_slot_type'] = member['slot_type']
            member.update(class_id=classes[index], sample_mass=masses[index],
                          within_class_mass=6*masses[index],
                          slot_type=('C-source' if index < 192 else 'C-CORAL' if index < 384
                                     else 'C-target' if index < 448 else 'U-RR' if index < 544
                                     else 'U-generated'))
        risk['members'] = members
        risks['F-'+kind] = risk
    quality = {arm: _quality(risks[arm], count) for arm, count in OUTPUT_ROWS.items()}
    require(all(torch.equal(risks[arm][key][:448], full[key])
                for arm in ARMS for key in ('x', 'y', 'mass')), 'all three arms share unchanged Full-C448')
    means = []
    for label in covered:
        values = {name: _mean(data, label) for name, data in parts.items()}
        expected = .25*values['source-raw'] + .25*values['source-CORAL'] + .5*values['target-C']
        actual = _mean(full, label)
        error = _close(actual, expected, 'Full-C class location .25/.25/.5')
        difference = actual-values['target-C']
        means.append(dict(class_id=label, full_mean=actual.detach().cpu().tolist(),
            target_mean=values['target-C'].detach().cpu().tolist(),
            full_minus_target=difference.detach().cpu().tolist(), full_minus_thin_RMS=float(difference.square().mean().sqrt()),
            full_minus_thin_norm=float(difference.norm()), mixture_identity_error=error,
            components=[dict(source=name, mean=value.detach().cpu().tolist()) for name, value in values.items()]))
    return dict(risks=risks, audit=dict(passed=True, role_id=role['id'], beta=BETA,
        input_rows=INPUT_ROWS, rows=OUTPUT_ROWS, quality=quality, original_quality=inputs,
        full_C_rows=448, full_C_source_raw=192, full_C_source_CORAL=192, full_C_target=64,
        RR_U_parents=96, generated_U_parents=96, M8_views_per_parent=8, generated_U_rows=768,
        C_class_means=means, U_class_means=u_means, m8_parent_counts={name:len(value) for name,value in m8.items()},
        original_coordinate_unchanged=True, original_inputs_mutated=False, new_generation=0,
        new_source_pre_post_identity_join=False, pointwise_RR_P_interpolation=False,
        risk_only_half_RR_half_generated=True, source_post_training_visits=288, target_C_training_visits=64,
        actual_H_reads=0, target_U_training_numeric_reads=0))
