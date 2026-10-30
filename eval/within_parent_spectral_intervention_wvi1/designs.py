"""Exact frozen-feature WVI1 interventions; never generate traffic or train.

Only generated-source-U Fourier rows are changed.  x/y/mass and all C rows
remain owned by the caller and are never modified by this module.
"""
from __future__ import annotations

import hashlib
import json
import math
import numpy as np
import torch

DESIGNS = ('O', 'W50', 'W0', 'T50')
SEEDS = (2026102701, 2026102702, 2026102703)
TOLERANCE = 1e-10
TRACE_FLOOR = 1e-12


def require(value, message):
    if not bool(value):
        raise RuntimeError('WVI1 ' + message)


def array_digest(value):
    return hashlib.sha256(value.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def frozen_phi(x, basis, seed):
    require(x.ndim == 2 and x.shape[1] == 167 and x.is_cuda and x.dtype == torch.float64
            and bool(torch.isfinite(x).all()), 'original CUDA64 x167')
    require(basis['version'] == 'PSD1-discriminative-RFF-v1' and basis['pairs'] == 32
            and basis['input_dimensions'] == 167 and int(seed) in SEEDS, 'original RFF schema')
    omega = basis['seedmaps'][str(int(seed))]['omega']
    require(omega.shape == (32, 167) and omega.is_cuda and omega.dtype == x.dtype
            and bool(torch.isfinite(omega).all()), 'original frequency coordinates')
    angle = x @ omega.T
    phi = torch.cat([angle.cos(), angle.sin()], 1) / math.sqrt(32.)
    require(bool(torch.isfinite(phi).all())
            and float((phi.square().sum(1)-1).abs().max()) <= 1e-12, 'original unit Phi gate')
    return phi


def moments(phi, mass, parents):
    """Population weighted total/B/W without Bessel correction or fitting."""
    require(phi.ndim == 2 and mass.shape == (len(phi),) and len(parents) == len(phi)
            and phi.dtype == mass.dtype == torch.float64 and phi.device == mass.device,
            'same-coordinate moment arrays')
    require(bool(torch.isfinite(phi).all()) and bool(torch.isfinite(mass).all())
            and bool((mass > 0).all()), 'finite original positive masses')
    parent_ids = sorted(set(map(str, parents)))
    lookup = {p: i for i,p in enumerate(parent_ids)}
    codes_np = np.asarray([lookup[str(p)] for p in parents], dtype=np.int64)
    membership_np = np.zeros((len(parent_ids), len(phi)), dtype=np.float64)
    membership_np[codes_np, np.arange(len(phi))] = 1.
    membership = torch.as_tensor(membership_np, device=phi.device, dtype=phi.dtype)
    codes = torch.as_tensor(codes_np, device=phi.device, dtype=torch.long)
    w = mass / mass.sum()
    parent_mass = membership @ w
    pm = (membership @ (w[:, None] * phi)) / parent_mass[:, None]
    mean = w @ phi
    parent_rows = pm[codes]
    def covariance(delta, weights):
        return delta.T @ (weights[:, None] * delta)
    total = covariance(phi-mean, w)
    between = covariance(pm-mean, parent_mass)
    within = covariance(phi-parent_rows, w)
    return dict(mean=mean, parent_mean=pm, parent_rows=parent_rows, parent_mass=parent_mass,
                parent_ids=parent_ids, total=total, between=between, within=within,
                T_T=float(total.trace()), T_B=float(between.trace()), T_W=float(within.trace()),
                normalized_mass=w)


def _error(a, b):
    return float((a-b).abs().max())


def _gate(error, reference, message):
    limit = TOLERANCE * max(1., float(reference.abs().max()))
    require(error <= limit, message)
    return limit


def transform_class(phi, mass, parent_ids):
    """Generic CPU/CUDA64 class transform, also used by synthetic acceptance."""
    base = moments(phi, mass, parent_ids)
    pm, mean = base['parent_rows'], base['mean']
    half = pm + .5*(phi-pm)
    zero = pm.clone()
    tt, tb, tw = base['T_T'], base['T_B'], base['T_W']
    near_zero = tt <= TRACE_FLOOR
    if near_zero:
        gamma = 1.
        trace_control = phi
    else:
        require(tt > 0 and tb >= -TOLERANCE and tw >= -TOLERANCE,
                'finite nonnegative covariance traces')
        ratio = (tb+.25*tw)/tt
        require(0. <= ratio <= 1.+TOLERANCE, 'trace-matched gamma range')
        gamma = math.sqrt(ratio)
        trace_control = mean + gamma*(phi-mean)
    values = dict(O=phi, W50=half, W0=zero, T50=trace_control)
    diagnostics = []
    maximum = 0.
    for design, value in values.items():
        current = moments(value, mass, parent_ids)
        mean_error = _error(current['mean'], mean)
        _gate(mean_error, mean, design+' business mean preservation')
        total_identity = _error(current['total'], current['between']+current['within'])
        _gate(total_identity, current['total'], design+' covariance identity')
        parent_error = _error(current['parent_mean'], base['parent_mean'])
        between_error = None
        within_error = None
        if design in ('O', 'W50', 'W0'):
            alpha = {'O': 1., 'W50': .5, 'W0': 0.}[design]
            between_error = _error(current['between'], base['between'])
            within_error = _error(current['within'], alpha*alpha*base['within'])
            _gate(parent_error, base['parent_mean'], design+' parent mean preservation')
            _gate(between_error, base['between'], design+' between covariance preservation')
            _gate(within_error, base['within'], design+' within covariance scaling')
        else:
            between_error = _error(current['between'], gamma*gamma*base['between'])
            within_error = _error(current['within'], gamma*gamma*base['within'])
            _gate(between_error, base['between'], 'T50 between covariance scaling')
            _gate(within_error, base['within'], 'T50 within covariance scaling')
        mean_norm_squared = float(current['normalized_mass'] @ value.square().sum(1))
        norm_identity = abs(mean_norm_squared-(current['T_T']+float(current['mean'].square().sum())))
        _gate(norm_identity, current['total'], design+' second-moment identity')
        observed = [mean_error, total_identity, between_error, within_error, norm_identity]
        if design != 'T50':
            observed.append(parent_error)
        maximum = max(maximum, *observed)
        diagnostics.append(dict(design=design, gamma=gamma if design=='T50' else None,
            near_zero_total_trace=bool(near_zero), T_T=current['T_T'], T_B=current['T_B'], T_W=current['T_W'],
            business_mean_error=mean_error, parent_mean_change=parent_error,
            parent_mean_error=parent_error if design!='T50' else None,
            between_covariance_error=between_error, within_covariance_error=within_error,
            reconstruction_error=total_identity, mean_phi_square_norm=mean_norm_squared,
            second_moment_identity_error=norm_identity,
            max_phi_norm=float(value.square().sum(1).sqrt().max())))
    half_moments = moments(half, mass, parent_ids)
    trace_moments = moments(trace_control, mass, parent_ids)
    match_error = abs(half_moments['T_T']-trace_moments['T_T'])
    _gate(match_error, half_moments['total'], 'W50/T50 matched total covariance trace')
    return dict(values=values, diagnostics=diagnostics, gamma=gamma, near_zero=near_zero,
                maximum_error=maximum, matched_total_trace_error=match_error, base=base)


@torch.no_grad()
def build(task, bundle, material, seed):
    """Build all four immutable 432-row training designs from one final M8."""
    require(material in ('SRC-RP0','SRC-RG0') and int(seed) in SEEDS, 'fixed material/seed')
    require(task['kind']=='source' and bundle['task_id']==task['id']
            and bundle['basis']['scope_id']==task['id'], 'source-only training scope')
    data = bundle['datasets'][material]
    x,y,mass = data['x'],data['y'],data['mass']
    require(x.shape==(432,167) and y.shape==mass.shape==(432,), 'original full training material shape')
    require(x.dtype==mass.dtype==torch.float64 and x.is_cuda and mass.is_cuda
            and y.dtype==torch.long and y.is_cuda, 'original CUDA64/long training arrays')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all()) and bool((mass>0).all())
            and abs(float(mass.sum())-1)<1e-12, 'finite original training arrays/mass')
    require(float((torch.nn.functional.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12
            and float((mass[:48]-1/72).abs().max())<1e-12
            and float((mass[48:]-1/1152).abs().max())<1e-12, 'unchanged original class/slot mass')
    before = {key:array_digest(data[key]) for key in ('x','y','mass')}
    member_before = hashlib.sha256(json.dumps(data['members'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    members=data['members']
    require(len(members)==432 and [int(row['row_index']) for row in members]==list(range(432))
            and all(row['slot_type']=='real-C' for row in members[:48])
            and all(row['slot_type']=='generated-source-U' for row in members[48:]), 'exact final row members')
    original=frozen_phi(x,bundle['basis'],int(seed))
    output = dict(O=original, W50=original.clone(), W0=original.clone(), T50=original.clone())
    diagnostics=[]; gammas={}; max_error=0.; max_match=0.
    y_cpu=y.cpu().numpy()
    require(not np.isin(y_cpu[:48],task['missing']).any()
            and np.isin(y_cpu[48:],task['missing']).all(), 'C/source-U exact label slots')
    for label in task['missing']:
        rows=[int(r['row_index']) for r in members[48:] if int(r['class_id'])==int(label)]
        require(len(rows)==192, 'two complete generated source-U businesses')
        chosen=[members[i] for i in rows]
        parents=[str(r['parent_token']) for r in chosen]
        require(len(set(parents))==24 and all(y_cpu[i]==int(label) for i in rows), '24 same-label parents')
        for p in set(parents):
            group=[r for r in chosen if str(r['parent_token'])==p]
            require(sorted(int(r['view']) for r in group)==list(range(8)), 'each parent original eight views')
            require(all(r['source_task_id']==task['id'] and r['content_id'] in task['U_contents']
                        and r['source_deployment'] in task['sources'] for r in group), 'only legal source parents')
            require(all(len({str(r[key]) for r in group})==1
                        for key in ('content_id','source_deployment','class_id')), 'no mixed parent scope')
        indices=torch.as_tensor(rows,device=x.device,dtype=torch.long)
        result=transform_class(original[indices],mass[indices],parents)
        for design in DESIGNS:
            if design!='O':
                output[design][indices]=result['values'][design]
        gammas[str(int(label))]=result['gamma']
        max_error=max(max_error,result['maximum_error']);max_match=max(max_match,result['matched_total_trace_error'])
        normalized=mass[indices]/mass[indices].sum()
        centered_x=x[indices]-(normalized@x[indices])
        base_phi=result['base']['mean']
        original_cross=centered_x.T@(normalized[:,None]*(original[indices]-base_phi))
        for record in result['diagnostics']:
            design=record['design'];value=output[design][indices]
            cross=centered_x.T@(normalized[:,None]*(value-base_phi))
            diagnostics.append(dict(source_task_id=task['id'],material=material,seed=int(seed),class_id=int(label),
                parents=24,views=192,original_T_T=result['base']['T_T'],original_T_B=result['base']['T_B'],
                original_T_W=result['base']['T_W'],x_phi_cross_covariance_change_RMS=float((cross-original_cross).square().mean().sqrt()),
                **record))
    require(output['O'] is original and torch.equal(output['O'],original), 'O exact alias')
    for design,value in output.items():
        require(value.shape==(432,64) and value.is_cuda and value.dtype==torch.float64
                and bool(torch.isfinite(value).all()), 'finite exact training design '+design)
        require(torch.equal(value[:48],original[:48]), 'real-C spectrum remains byte exact '+design)
        require(float(value.square().sum(1).max()) <= (1.+1e-12)**2, 'convex spectral norm upper bound '+design)
    after={key:array_digest(data[key]) for key in before}
    member_after=hashlib.sha256(json.dumps(data['members'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    require(before==after and member_before==member_after,'original arrays and member order remain byte exact')
    return dict(**output, audit=dict(passed=True,source_task_id=task['id'],material=material,seed=int(seed),
        original_array_sha256=before,member_sha256=member_before,original_rows=432,generated_rows=384,
        C_rows_unchanged=True,O_identity=True,original_phi_norm_error=float((original.square().sum(1)-1).abs().max()),
        maximum_algebra_error=max_error,matched_total_trace_error=max_match,
        gamma_by_class=gammas,
        no_new_generation=True,no_model_fit=True),diagnostics=diagnostics,gamma_by_class=gammas)
