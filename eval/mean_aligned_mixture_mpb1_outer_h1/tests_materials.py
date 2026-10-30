"""Independent synthetic outer-risk tests; no file reads or model training."""
from __future__ import annotations

from copy import deepcopy
import time

import numpy as np
import torch
import torch.nn.functional as F

try:
    from . import materials
except ImportError:
    import materials


PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
MASKS = {'G0': (2, 4), 'G1': (0, 3), 'G2': (1, 5)}


def require(ok, message):
    if not bool(ok):
        raise AssertionError('MPB1-H1 synthetic materials: ' + message)


def close(value, expected, message):
    if isinstance(value, torch.Tensor): value = value.detach().cpu().numpy()
    if isinstance(expected, torch.Tensor): expected = expected.detach().cpu().numpy()
    value, expected = np.asarray(value, float), np.asarray(expected, float)
    error = float(np.max(np.abs(value-expected)))
    require(error <= 1e-10*max(1., float(np.max(np.abs(expected)))), message + ': ' + str(error))
    return error


def roles():
    result = []
    for fold in range(5):
        train = ['class%d-content%d' % (label, c) for label in range(6) for c in range(5) if c != fold]
        held = ['class%d-content%d' % (label, fold) for label in range(6)]
        for target in PROTOCOLS:
            for mask, missing in MASKS.items():
                result.append(dict(id='main/f%d/%s/%s/outer' % (fold, target, mask), kind='outer',
                    outer=fold, target=target, sources=[p for p in PROTOCOLS if p != target],
                    group=mask, missing=list(missing), train_contents=train, validation_contents=held,
                    C_contents=[c for c in train if int(c[5]) not in missing],
                    U_contents=[c for c in train if int(c[5]) in missing]))
    return result


def fixture(role=None, device='cuda'):
    role = role or roles()[0]
    rng = np.random.default_rng(2026103008 + sum(role['missing']) + role['outer'])
    missing = role['missing']
    def tensor(value, dtype=torch.float64):
        return torch.as_tensor(value, device=device, dtype=dtype)
    source = []
    for protocol in role['sources']:
        for label in range(6):
            for content in [c for c in role['train_contents'] if int(c[5]) == label]:
                for rep in range(4):
                    source.append(dict(parent_token=protocol+'/'+content+'/r%d' % rep,
                        source_deployment=protocol, content_id=content, class_id=label,
                        view=-1, role_id=role['id'], material='source'))
    source = [source[i] for i in rng.permutation(len(source))]
    sy = np.asarray([m['class_id'] for m in source])
    main = rng.normal(size=(288, 167)) + .2*sy[:, None]
    aux = .8*main + .1*rng.normal(size=(288, 167)) + .1
    target = []
    for content in role['C_contents']:
        for rep in range(4):
            target.append(dict(parent_token=role['target']+'/'+content+'/r%d' % rep,
                source_deployment=role['target'], content_id=content, class_id=int(content[5]),
                view=-1, role_id=role['id'], material='C'))
    cy = np.asarray([m['class_id'] for m in target])
    cx = rng.normal(size=(64, 167)) + .25*cy[:, None]
    mass = np.where(np.isin(sy, missing), 1/576, 1/1152)
    strong = dict(x=tensor(np.r_[main, aux, cx]), y=tensor(np.r_[sy, sy, cy], torch.long),
        mass=tensor(np.r_[mass, mass, np.full(64, 1/192)]), members=deepcopy(source+source+target))
    take = np.flatnonzero(np.isin(sy, missing))
    # Explicit nonzero Post-delta distinguishes RR-U from S's plain CORAL-U.
    ru = aux[take] + np.linspace(-.035, .045, 167)
    uy = sy[take]
    umembers = [source[i] for i in take]
    rr = dict(x=tensor(np.r_[cx, ru]), y=tensor(np.r_[cy, uy], torch.long),
        mass=tensor(np.r_[np.full(64, 1/96), np.full(96, 1/288)]), members=deepcopy(target+umembers))
    datasets = {'RR': rr, 'S': strong}
    for name, sigma in [('RP', .6), ('RG', 1.1)]:
        gx = np.repeat(ru, 8, axis=0) + sigma*rng.normal(size=(768, 167))
        gy = np.repeat(uy, 8)
        members = [dict(deepcopy(parent), view=view) for parent in umembers for view in range(8)]
        for label in missing:
            selected = gy == label
            gx[selected] += ru[uy == label].mean(0) - gx[selected].mean(0)
        order = rng.permutation(768)
        datasets[name] = dict(x=tensor(np.r_[cx, gx[order]]), y=tensor(np.r_[cy, gy[order]], torch.long),
            mass=tensor(np.r_[np.full(64, 1/96), np.full(768, 1/2304)]),
            members=deepcopy(target+[members[i] for i in order]))
    return deepcopy(role), datasets


def numpy_risk(data, weight, bias):
    x, y, mass = (data[k].detach().cpu().numpy() for k in ('x', 'y', 'mass'))
    z = x@weight+bias; z -= z.max(1, keepdims=True)
    logp = z-np.log(np.exp(z).sum(1, keepdims=True))
    error = (np.exp(logp)-np.eye(6)[y])*mass[:, None]
    objective = float(-mass@logp[np.arange(len(y)), y] + .0025*np.sum(weight**2))
    return objective, x.T@error+.005*weight, error.sum(0)


def _run(cuda=True):
    started = time.perf_counter()
    registry = roles()
    require(len(registry) == len({r['id'] for r in registry}) == 60, 'fivefold/fourdeployment/three-mask role registry')
    require(all(len(r['train_contents']) == 24 and len(r['C_contents']) == 16
                and len(r['U_contents']) == 8 and len(r['validation_contents']) == 6 for r in registry),
            'all60 outer scope definitions')
    require(not cuda or torch.cuda.is_available(), 'CUDA available')
    if not cuda:
        role, data = fixture(device='cpu')
        try: materials.build(role, data)
        except RuntimeError: pass
        else: raise AssertionError('production outer build must reject CPU')
        return dict(passed=True, synthetic_only=True, registered_outer_roles=60,
                    production_requires_CUDA=True, no_data_reads=True, no_training=True,
                    seconds=time.perf_counter()-started)
    errors, audits = [], []
    for mask in MASKS:
        definition = next(r for r in registry if r['outer'] == 0 and r['target'] == 'shadowsocks' and r['group'] == mask)
        role, data = fixture(definition)
        before = {name:{key:value[key].clone() for key in ('x', 'y', 'mass')} for name,value in data.items()}
        before_members = {name:deepcopy(value['members']) for name,value in data.items()}
        result = materials.build(role, data)
        require(tuple(result['risks']) == materials.ARMS, 'fixed three new-risk order')
        full_ix = np.flatnonzero(~np.isin(data['S']['y'].cpu().numpy(), role['missing']))
        full = {key:data['S'][key][torch.as_tensor(full_ix, device='cuda')] for key in ('x', 'y', 'mass')}
        for arm, source in [('F-RR', None), ('F-P', 'RP'), ('F-G', 'RG')]:
            risk = result['risks'][arm]
            for key in ('x', 'y', 'mass'):
                suffix = data['RR'][key][64:]
                if source is not None:
                    suffix = torch.cat([suffix*.5 if key == 'mass' else suffix,
                        data[source][key][64:] * (.5 if key == 'mass' else 1)])
                errors.append(close(risk[key], torch.cat([full[key], suffix]), arm+' exact frozen slots '+key))
            require(len(risk['members']) == len(risk['x']), 'alloutput rows carry audit provenance')
            errors.append(close(risk['mass'][:448].sum(), 2/3, 'Full-C quality2/3'))
            errors.append(close([m['sample_mass'] for m in risk['members']], risk['mass'], 'member quality ledger'))
        for name,value in data.items():
            require(all(torch.equal(value[key], before[name][key]) for key in ('x', 'y', 'mass'))
                    and value['members'] == before_members[name], 'alloriginal tensors/memberdicts remain unchanged')
        within = 0.
        for arm, source in [('F-P', 'RP'), ('F-G', 'RG')]:
            groups = {}
            for i, member in enumerate(data[source]['members'][64:]):
                groups.setdefault(member['parent_token'], []).append(i)
            for positions in groups.values():
                ix = torch.as_tensor(positions, device='cuda')
                actual = result['risks'][arm]['x'][544+ix]
                original = data[source]['x'][64+ix]
                within = max(within, float(((actual-actual[:1])-(original-original[:1])).abs().max()))
            errors.append(close(result['risks'][arm]['mass'][448:544], np.full(96, 1/576), 'halfRR-U mass'))
            errors.append(close(result['risks'][arm]['mass'][544:], np.full(768, 1/4608), 'halfM8-U mass'))
        require(within == 0., 'parentM8 differences remain exactly unchanged')
        audits.append(dict(mask=mask, generated_parents=96, M8=8, within_parent_difference_error=within,
            max_U_mean_error=max(v['mixture_RR_mean_error'] for v in result['audit']['U_class_means']),
            max_C_mean_error=max(v['mixture_identity_error'] for v in result['audit']['C_class_means'])))
    # Independent original1312/544 risk value and derivative replay, without fit.
    rng = np.random.default_rng(2026103011)
    wn, bn = rng.normal(size=(167, 6))*.03, rng.normal(size=6)*.01
    weight = torch.tensor(wn, device='cuda', requires_grad=True)
    bias = torch.tensor(bn, device='cuda', requires_grad=True)
    for arm in ('F-RR', 'F-P', 'F-G'):
        risk = result['risks'][arm]
        objective = (risk['mass']*F.cross_entropy(risk['x']@weight+bias, risk['y'], reduction='none')).sum()+.0025*weight.square().sum()
        gw, gb = torch.autograd.grad(objective, (weight, bias))
        nj, nw, nb = numpy_risk(risk, wn, bn)
        errors += [close(objective, nj, arm+' weighted objective'), close(gw, nw, arm+' weight gradient'),
                   close(gb, nb, arm+' unpenalized bias gradient')]
    def data_ce(ds, start=0, stop=None):
        z = ds['x'][start:stop]@weight.detach()+bias.detach()
        return float((ds['mass'][start:stop]*F.cross_entropy(z, ds['y'][start:stop], reduction='none')).sum())
    for arm, source in [('F-P', 'RP'), ('F-G', 'RG')]:
        risk = result['risks'][arm]
        expected = data_ce(risk, 0, 448)+.5*data_ce(data['RR'], 64)+.5*data_ce(data[source], 64)
        errors.append(close(data_ce(risk), expected, arm+' ordinary halfRR/halfM8 risk formula'))
    invalid = []
    def case(name, mutate):
        candidate = {key:dict(value) for key,value in data.items()}
        mutate(candidate)
        invalid.append((name, candidate))
    case('doubled-target-C-quality', lambda d:d['S'].update(mass=d['S']['mass'].clone()))
    invalid[-1][1]['S']['mass'][576:] *= 2
    case('changed-P-C-feature', lambda d:d['RP'].update(x=d['RP']['x'].clone()))
    invalid[-1][1]['RP']['x'][0, 0] += .1
    case('unaligned-G-U-location', lambda d:d['RG'].update(x=d['RG']['x'].clone()))
    invalid[-1][1]['RG']['x'][64:] += .2
    case('duplicate-parent-view', lambda d:d['RP'].update(members=deepcopy(d['RP']['members'])))
    # Duplicate a view within a genuine parent despite noncontiguous row order.
    parent = invalid[-1][1]['RP']['members'][64]['parent_token']
    ix = [i for i,m in enumerate(invalid[-1][1]['RP']['members']) if i >= 64 and m['parent_token'] == parent]
    invalid[-1][1]['RP']['members'][ix[1]]['view'] = invalid[-1][1]['RP']['members'][ix[0]]['view']
    case('source-inner-shape', lambda d:d['RR'].update(x=d['RR']['x'][:96], y=d['RR']['y'][:96], mass=d['RR']['mass'][:96]))
    case('nonfinite-value', lambda d:d['RG'].update(x=d['RG']['x'].clone()))
    invalid[-1][1]['RG']['x'][80, 0] = float('nan')
    case('float32-value', lambda d:d['RP'].update(x=d['RP']['x'].float()))
    rejected = []
    for name,candidate in invalid:
        try: materials.build(role, candidate)
        except RuntimeError: rejected.append(name)
    for name,bad_role in [('inner-role-not-outer',dict(role,kind='source')),
                          ('H-content-in-training',dict(role,validation_contents=[role['train_contents'][0]]+role['validation_contents'][1:]))]:
        try: materials.build(bad_role, data)
        except RuntimeError: rejected.append(name)
    require(len(rejected) == 9, 'allquality/location/lineage/shape/scope negatives rejected')
    torch.cuda.synchronize()
    return dict(passed=True, synthetic_only=True, registered_outer_roles=60, numeric_mask_fixtures=3,
        source_visits=288, target_C_visits=64, U_parents=96, M8=8, generated_U_rows=768,
        rows=materials.OUTPUT_ROWS, beta=.5, max_error=max(errors), masks=audits,
        original_inputs_unchanged=True, original_members_unchanged=True,
        risk_only_half_RR_half_generated=True, numpy_risk_and_autograd_replay=True,
        rejected_cases=rejected, no_data_reads=True, no_training=True,
        seconds=time.perf_counter()-started)


def run(cuda=True):
    previous = torch.are_deterministic_algorithms_enabled()
    warn = torch.is_deterministic_algorithms_warn_only_enabled()
    torch.use_deterministic_algorithms(True, warn_only=False)
    try: return _run(cuda)
    finally: torch.use_deterministic_algorithms(previous, warn_only=warn)
