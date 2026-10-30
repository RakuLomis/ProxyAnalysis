"""OSC1 fixed CUDA64 L/F risks and authenticated pure NR2 numerical reuse.

This module does not read training packages, queries, labels, or model tensors.
Callers supply authenticated tensors and own persistence/barrier handling.  Only
the three explicitly pinned historical numerical sources may be executed.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import threading
import types

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim.lbfgs as installed

import common


T = 4.
KAPPA = 1.
SEEDS = (2026102701, 2026102702, 2026102703)
POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)
SOURCES = ('eval/position_shape_discriminative_readout/numeric.py',
           'eval/rff_branch_degradation_rbd1/solver.py',
           'eval/role_asymmetric_transfer_v1/solver_v4.py')
_BACKENDS = {}
_BACKEND_LOCK = threading.RLock()


def require(value, message):
    if not bool(value):
        raise RuntimeError('OSC1 readout: ' + message)


def _guard():
    callback = getattr(common, 'guard', None)
    require(callable(callback), 'an active OSC1 budget guard is required')
    callback()


def _sha(path):
    h = hashlib.sha256()
    with common.fs(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            _guard()
            h.update(block)
    return h.hexdigest()


def _source(cfg, relative, purpose):
    require(relative in SOURCES, 'only registered pure numerical sources')
    anchor = cfg['source_anchors'][relative]
    expected = anchor['sha256'] if isinstance(anchor, dict) else anchor
    path = Path(common.ROOT) / relative
    callback = getattr(common, 'old_file', None)
    if callable(callback):
        path = Path(callback(path, purpose))
    require(_sha(path) == expected, 'source authority mismatch: ' + relative)
    return path


def backends(cfg):
    """Source-certified private namespaces, without any old controller import."""
    identity = tuple((p, json.dumps(cfg['source_anchors'][p], sort_keys=True)) for p in SOURCES)
    with _BACKEND_LOCK:
        if identity not in _BACKENDS:
            def old_file(path, purpose='OSC1 authenticated original local LBFGS source'):
                relative = common.rel(path)
                return _source(cfg, relative, purpose)

            loaded = []
            for relative in SOURCES[:2]:
                path = _source(cfg, relative, 'OSC1 pure original-coordinate NR2 source')
                tree = ast.parse(common.fs(path).read_text(encoding='utf-8-sig'), filename=str(path))
                tree.body = [node for node in tree.body if not (
                    isinstance(node, ast.ImportFrom) and node.module == 'common')]
                namespace = dict(common.__dict__)
                namespace.update(__name__='_osc1_private_' + path.parent.name,
                                 __file__=str(path), ROOT=common.ROOT, Path=Path,
                                 torch=torch, F=F, np=np, math=math, Counter=Counter,
                                 installed=installed, require=require, guard=_guard,
                                 device=lambda: torch.device('cuda:0'), old_file=old_file,
                                 KAPPAS=(.25, 1., 4.))
                require(callable(namespace.get('progress')), 'runtime progress callback required')
                exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), namespace)
                require(namespace['POLICY'] == POLICY, 'unchanged NR2 numerical policy')
                loaded.append(types.SimpleNamespace(**namespace))
            require(loaded[1].coefficients(T, KAPPA, 'RF167') == (.0025, .0025),
                    'unchanged effective original-coordinate regularization')
            _BACKENDS[identity] = tuple(loaded)
    return _BACKENDS[identity]


def validate(data):
    x, y, mass = data['x'], data['y'], data['mass']
    require(x.ndim == 2 and x.shape[1] == 167 and len(x) in (96, 336, 432),
            'registered source risk shape')
    require(x.is_cuda and y.is_cuda and mass.is_cuda and x.device == y.device == mass.device
            and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long,
            'CUDA float64 inputs/masses and long labels')
    require(y.shape == mass.shape == (len(x),) and bool(torch.isfinite(x).all())
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and bool(((y >= 0) & (y < 6)).all()), 'finite six-class original risk arrays')
    require(abs(float(mass.sum()) - 1.) < 1e-12 and
            float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) < 1e-12,
            'original total and per-class masses; no extra row divisor')


def fourier(x, basis, seed):
    """Recompute the original frozen map on the actual modified x167 rows."""
    require(x.is_cuda and x.dtype == torch.float64 and x.ndim == 2 and x.shape[1] == 167
            and bool(torch.isfinite(x).all()), 'CUDA64 actual x167 for Phi')
    require(basis.get('version') == 'PSD1-discriminative-RFF-v1'
            and basis.get('pairs') == 32 and basis.get('input_dimensions') == 167,
            'frozen original RFF definition')
    require(int(seed) in SEEDS, 'original three frequency seeds')
    omega = basis['seedmaps'][str(int(seed))]['omega']
    require(omega.shape == (32, 167) and omega.is_cuda and omega.device == x.device
            and omega.dtype == x.dtype and bool(torch.isfinite(omega).all()),
            'original frozen frequency tensor')
    angle = x @ omega.T
    phi = torch.cat([angle.cos(), angle.sin()], 1) / math.sqrt(32.)
    require(bool(torch.isfinite(phi).all()) and
            float((phi.square().sum(1) - 1.).abs().max()) <= 1e-12,
            'finite original unit-norm Phi')
    return phi


def _state(state, dimensions, like):
    weight, bias = state['weight'], state['bias']
    require(weight.shape == (6, dimensions) and bias.shape == (6,)
            and weight.dtype == bias.dtype == like.dtype and weight.device == bias.device == like.device
            and bool(torch.isfinite(weight).all()) and bool(torch.isfinite(bias).all()),
            'original six-class CUDA64 finite parameter schema')
    return weight, bias


def independent_risk(rule, state, data, phi=None):
    """Independent analytic CE/L2 and separately expressed autograd replay."""
    require(rule in ('L', 'F'), 'only fixed L/F readouts')
    validate(data)
    x, y, mass = data['x'], data['y'], data['mass']
    if rule == 'F':
        require(phi is not None and phi.shape == (len(x), 64) and phi.dtype == x.dtype
                and phi.device == x.device and bool(torch.isfinite(phi).all()), 'explicit actual Phi')
    design = x if rule == 'L' else torch.cat([x, phi], 1)
    weight, bias = _state(state, design.shape[1], x)
    logits = design @ weight.T + bias
    ce = (mass * (logits.logsumexp(1) - logits.gather(1, y[:, None]).squeeze(1))).sum()
    linear = .0025 * weight[:, :167].square().sum()
    spectral = x.new_zeros(()) if rule == 'L' else .0025 * weight[:, 167:].square().sum()
    objective = ce + linear + spectral
    residual = (logits.softmax(1) - F.one_hot(y, 6).to(x.dtype)) * mass[:, None]
    gradient = torch.cat([residual.T @ design + .005 * weight, residual.sum(0)[:, None]], 1)
    with torch.enable_grad():
        w = weight.detach().clone().requires_grad_()
        b = bias.detach().clone().requires_grad_()
        z = x @ w[:, :167].T + b
        if rule == 'F':
            z = z + phi @ w[:, 167:].T
        alternate = (F.cross_entropy(z, y, reduction='none') * mass).sum()
        alternate = alternate + .0025 * w[:, :167].square().sum()
        if rule == 'F':
            alternate = alternate + .0025 * w[:, 167:].square().sum()
        gw, gb = torch.autograd.grad(alternate, (w, b))
        ag = torch.cat([gw, gb[:, None]], 1)
    oe = abs(float(objective) - float(alternate.detach()))
    ge = float((gradient - ag).abs().max())
    require(oe < 1e-10 and ge < 1e-10 and bool(torch.isfinite(objective))
            and bool(torch.isfinite(gradient).all()), 'independent original CE/L2/gradient replay')
    return objective.detach(), gradient.detach(), dict(
        objective=float(objective), data_CE=float(ce), linear_L2=float(linear),
        fourier_L2=float(spectral), regularization=float(linear + spectral),
        max_gradient=float(gradient.abs().max()), objective_replay_error=oe,
        gradient_replay_error=ge, lambda_x=.0025,
        lambda_F=None if rule == 'L' else .0025, bias_regularized=False)


def audit_state(rule, state, data, bundle, cfg, seed=None):
    validate(data)
    require(rule in ('L', 'F') and ((rule == 'L' and seed in (None, 0))
            or (rule == 'F' and int(seed) in SEEDS)), 'fixed rule/seed')
    numeric, adapted = backends(cfg)
    phi = None if rule == 'L' else fourier(data['x'], bundle['basis'], seed)
    if rule == 'L':
        weight, bias = _state(state, 167, data['x'])
        value, gradient, accepted = numeric.audit(torch.cat([weight, bias[:, None]], 1),
                                                 data['x'], data['y'], data['mass'], T, None)
    else:
        value, gradient, accepted = adapted.audit_rule('RF167', state, data, None, phi, T, KAPPA)
    own_value, own_gradient, own = independent_risk(rule, state, data, phi)
    oe = abs(float(value) - float(own_value))
    ge = float((gradient - own_gradient).abs().max())
    require(oe < 1e-10 and ge < 1e-10 and accepted['max_gradient'] <= 1e-5,
            'certified/independent original risk acceptance')
    return dict(accepted, accepted=True, rule=rule, t=T,
                kappa=None if rule == 'L' else KAPPA,
                lambda_x=.0025, lambda_F=None if rule == 'L' else .0025,
                bias_regularized=False, independent_objective_error=oe,
                independent_gradient_error=ge, independent_autograd_objective_error=own['objective_replay_error'],
                independent_autograd_gradient_error=own['gradient_replay_error'])


def signature(data, bundle, rule, seed=None, context=None):
    """Actual changed risk bytes plus fixed scope/policy, never the old x digest."""
    require(rule in ('L', 'F'), 'signature fixed rule')
    h = hashlib.sha256()
    for key, value in [('x', data['x']), ('y', data['y']), ('mass', data['mass']),
                       ('mu', bundle['mu']), ('scale', bundle['scale'])]:
        h.update(key.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    if rule == 'F':
        h.update(bundle['basis']['seedmaps'][str(int(seed))]['omega'].detach().cpu().contiguous().numpy().tobytes())
    spec = dict(version='OSC1-fixed-original-risk-v1', rule=rule,
                seed=0 if rule == 'L' else int(seed), t=T,
                kappa=None if rule == 'L' else KAPPA, lambda_x=.0025,
                lambda_F=None if rule == 'L' else .0025, policy=POLICY,
                parent_members=data.get('members'), context=context or {})
    h.update(json.dumps(spec, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
    return h.hexdigest()


def historical_signature(data, bundle, rule, seed=None):
    """Reconstruct STV1's registered original L/F fingerprint independently."""
    require(rule in ('L', 'F'), 'historical signature fixed rule')
    h = hashlib.sha256()
    for key, value in [('x', data['x']), ('y', data['y']), ('mass', data['mass']),
                       ('mu', bundle['mu']), ('scale', bundle['scale'])]:
        h.update(key.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    spec = dict(version='STV1-readout-v1', rule=rule, t=T, kappa=None if rule == 'L' else KAPPA,
                seed=None if rule == 'L' else int(seed), lambda_x=.0025,
                lambda_F=None if rule == 'L' else .0025,
                h2=float(bundle['basis']['h2']), policy=POLICY)
    if rule == 'F':
        h.update(bundle['basis']['seedmaps'][str(int(seed))]['omega'].detach().cpu().contiguous().numpy().tobytes())
    h.update(json.dumps(spec, sort_keys=True).encode())
    return h.hexdigest()


def verify_reuse(entry, state, data, bundle, cfg, rule, seed=None):
    """Verify frozen metadata and supplied state; never decode a model file."""
    _guard()
    require(entry.get('accepted') is True and entry['rule'] == rule
            and int(entry.get('seed') or 0) == int(seed or 0), 'accepted frozen endpoint identity')
    require(_sha(Path(common.ROOT) / entry['path']) == entry['sha256'],
            'frozen model payload digest before supplied-state reuse')
    meta_path = Path(common.ROOT) / entry['metadata_path']
    require(_sha(meta_path) == entry['metadata_sha256'], 'frozen endpoint metadata digest')
    meta = json.loads(common.fs(meta_path).read_text(encoding='utf-8-sig'))
    require(meta['sha256'] == entry['sha256'] and meta['fingerprint'] == entry['fingerprint']
            and meta['fingerprint'] == historical_signature(data, bundle, rule, seed)
            and meta['rule'] == rule and int(meta.get('seed') or 0) == int(seed or 0)
            and meta['source_task_id'] == entry['source_task_id']
            and meta['material'] == entry['material'] and meta['t'] == T
            and meta['kappa'] == (None if rule == 'L' else KAPPA), 'original scope/risk fingerprint')
    opt = meta['optimizer']
    require(opt['accepted'] is True and opt['lambda_x'] == .0025
            and opt['lambda_F'] == (None if rule == 'L' else .0025)
            and opt['bias_regularized'] is False and opt['max_gradient'] <= 1e-5,
            'historical original objective/numerical qualification')
    for field in ('mu', 'scale'):
        if field in state:
            require(torch.equal(state[field], bundle[field]), 'frozen coordinate ' + field)
    if rule == 'F' and 'omega' in state:
        require(torch.equal(state['omega'], bundle['basis']['seedmaps'][str(int(seed))]['omega']),
                'frozen inference frequency coordinate')
    accepted = audit_state(rule, state, data, bundle, cfg, seed)
    require(abs(accepted['objective'] - opt['objective']) < 1e-10, 'historical risk replay')
    return dict(accepted, reused_old=True, new_fit=False, fingerprint=entry['fingerprint'],
                model_sha256=entry['sha256'], metadata_sha256=entry['metadata_sha256'])


def fit_endpoint(task, material, design, rule, data, bundle, cfg, seed=None,
                 lr_state=None, context=None):
    """Return state/log/audit. The OSC1 workflow owns immutable persistence."""
    _guard()
    callback = getattr(common, 'admission', None)
    if callable(callback):
        callback()
    require(task['kind'] == 'source' and set(task['train_contents']).isdisjoint(task['validation_contents']),
            'legal fixed source task')
    require(material in ('P', 'G', 'SRC-RP0', 'SRC-RG0') and design in ('BW', 'TC')
            and rule in ('L', 'F') and len(data['x']) == 432, 'only registered new source risks')
    require((rule == 'L' and seed in (None, 0)) or (rule == 'F' and int(seed) in SEEDS), 'new endpoint seed')
    validate(data)
    numeric, adapted = backends(cfg)
    detail = dict(context or {}, source_task_id=task['id'], material=material, design=design,
                  rule=rule, seed=0 if rule == 'L' else int(seed), experiment='OSC1',
                  actual_H_reads=0, source_query_reads=0, source_query_pre_reads=0,
                  target_U_training_numeric_reads=0)
    with torch.enable_grad():
        if rule == 'L':
            state, log = numeric.fit(data['x'], data['y'], data['mass'], T, detail, None)
        else:
            require(lr_state is not None, 'F warm start requires same-material accepted L')
            audit_state('L', lr_state, data, bundle, cfg)
            phi = fourier(data['x'], bundle['basis'], seed)
            state, log = adapted.fit_rule('RF167', data, lr_state, phi, T, KAPPA, detail)
    accepted = audit_state(rule, state, data, bundle, cfg, seed)
    require(log['accepted'] is True and log['lbfgs_updates'] <= 1024
            and log['newton_updates'] <= 32 and log['function_evaluations'] <= 20000
            and abs(log['objective'] - accepted['objective']) < 1e-10, 'unchanged finite NR2 acceptance')
    return state, dict(log, OSC1_independent_replay=accepted, generator_changed=False,
                       inference_transform='original-post-only'), accepted
