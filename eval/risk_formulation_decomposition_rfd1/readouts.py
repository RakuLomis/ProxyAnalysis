"""RFD1 original-risk CUDA64 LR, without readers or historical controllers.

Only authenticated PSD1 numerical definitions are executed in a private,
explicit namespace. The historical local LBFGS implementation is extracted
from its certified source by that backend. Data/endpoint authorization and
persistence remain the caller's responsibility; no old model is loaded here.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import inspect
import math
from pathlib import Path
import threading
import time
import types

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim.lbfgs as installed


POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)
SOURCES = ('eval/position_shape_discriminative_readout/numeric.py',
           'eval/rff_branch_degradation_rbd1/solver.py',
           'eval/role_asymmetric_transfer_v1/solver_v4.py')
ROW_COUNTS = (288, 336, 544, 640, 672, 720, 1312, 1408, 1440, 1488, 2848, 2944)
_CONFIG = None
_BACKEND = None
_LOCK = threading.RLock()


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1 readout: ' + message)


def _guard():
    require(_CONFIG is not None, 'configure certified runtime before numerical work')
    _CONFIG['guard']()


def _sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            _guard()
            value.update(block)
    return value.hexdigest()


def configure(root, expected_source_hashes, guard, progress):
    """Authenticate fixed source authority; never discover/approve new hashes."""
    global _CONFIG, _BACKEND
    require(callable(guard) and callable(progress), 'explicit budget/progress hooks required')
    expected = {}
    for name in SOURCES:
        require(name in expected_source_hashes, 'missing inherited source authority: ' + name)
        raw = expected_source_hashes[name]
        raw = raw['sha256'] if isinstance(raw, dict) else raw
        require(isinstance(raw, str) and len(raw) == 64 and all(c in '0123456789abcdef' for c in raw),
                'canonical SHA256 source authority')
        expected[name] = raw
    with _LOCK:
        previous = _CONFIG
        _CONFIG = dict(root=Path(root).resolve(), expected=expected, guard=guard, progress=progress)
        try:
            for name in SOURCES:
                require(_sha(_CONFIG['root'] / name) == expected[name], 'certified source mismatch: ' + name)
        except BaseException:
            _CONFIG = previous
            raise
        _BACKEND = None
    return dict(passed=True, certified_sources=dict(expected),
                executed_numeric_source=SOURCES[0],
                local_step_source=SOURCES[2], unused_authenticated_source=SOURCES[1],
                old_controllers_imported=False, old_common_imported=False,
                policy=dict(POLICY), objective='sum(mass*CE)+.0025*sum(W**2)',
                bias_regularized=False, row_counts=list(ROW_COUNTS))


def _source(path, purpose='MPB1 certified pure numerical source'):
    _guard()
    path = Path(path).resolve()
    root = _CONFIG['root']
    require(path.is_relative_to(root), 'numerical source escapes workspace')
    name = path.relative_to(root).as_posix()
    require(name in SOURCES, 'unregistered numerical source')
    require(_sha(path) == _CONFIG['expected'][name], 'certified source changed: ' + name)
    return path


def _progress(event, **info):
    _CONFIG['progress'](event, **info)


def _backend():
    global _BACKEND
    _guard()
    with _LOCK:
        if _BACKEND is None:
            path = _source(_CONFIG['root'] / SOURCES[0])
            tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
            tree.body = [node for node in tree.body if not (
                isinstance(node, ast.ImportFrom) and node.module == 'common')]
            namespace = dict(__name__='_mpb1_private_original_NR2', __file__=str(path),
                             ROOT=_CONFIG['root'], Path=Path, torch=torch, F=F, np=np,
                             math=math, time=time, types=types, threading=threading,
                             inspect=inspect, ast=ast, Counter=Counter, installed=installed,
                             require=require, guard=_guard, progress=_progress,
                             old_file=_source, fs=lambda p: Path(p),
                             device=lambda: torch.device('cuda:0'), KAPPAS=(.25, 1., 4.))
            exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), namespace)
            require(namespace['POLICY'] == POLICY, 'original NR2 policy unchanged')
            _BACKEND = types.SimpleNamespace(**namespace)
    return _BACKEND


def validate(data):
    """Only fit coordinates, six-class labels and original row mass are used."""
    require(isinstance(data, dict) and all(k in data for k in ('x', 'y', 'mass')),
            'x/y/mass training risk dictionary')
    x, y, mass = data['x'], data['y'], data['mass']
    require(all(isinstance(a, torch.Tensor) for a in (x, y, mass)), 'tensor risk arrays')
    require(x.ndim == 2 and x.shape[1] == 167 and len(x) in ROW_COUNTS,
            'registered RFD1 source/outer positive-row x167 risk')
    require(x.is_cuda and y.is_cuda and mass.is_cuda and x.device == y.device == mass.device
            and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long,
            'same-device CUDA float64 x/mass and long labels')
    require(y.shape == mass.shape == (len(x),) and bool(torch.isfinite(x).all())
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and bool(((y >= 0) & (y < 6)).all()), 'finite positive six-class risk')
    require(abs(float(mass.sum()) - 1.) < 1e-12 and
            float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) < 1e-12,
            'unit total mass, each class one sixth, no extra row divisor')
    return x, y, mass


def _state(state, x):
    require(isinstance(state, dict) and 'weight' in state and 'bias' in state, 'weight/bias state')
    w, b = state['weight'], state['bias']
    require(isinstance(w, torch.Tensor) and isinstance(b, torch.Tensor)
            and w.shape == (6, 167) and b.shape == (6,)
            and w.device == b.device == x.device and w.dtype == b.dtype == x.dtype
            and bool(torch.isfinite(w).all()) and bool(torch.isfinite(b).all()),
            'original finite CUDA64 six-class parameter coordinates')
    return w, b


def audit_details(state, data, t=4.):
    """Return original objective/gradient/log, including independent AD replay.

    This diagnostic permits nonstationary synthetic states; use ``audit`` to
    enforce the unchanged fitted-endpoint stationarity gate.
    """
    _guard()
    require(float(t) in (1., 4.), 'registered native legacy or fixed outer t')
    lam=.0005*(1+float(t))
    x, y, mass = validate(data)
    w, b = _state(state, x)
    z = x @ w.T + b
    ce = (mass * (z.logsumexp(1) - z.gather(1, y[:, None]).squeeze(1))).sum()
    regularization = lam * w.square().sum()
    objective = ce + regularization
    residual = (z.softmax(1) - F.one_hot(y, 6).to(x.dtype)) * mass[:, None]
    gradient = torch.cat([residual.T @ x + 2*lam * w, residual.sum(0)[:, None]], 1)
    with torch.enable_grad():
        aw = w.detach().clone().requires_grad_()
        ab = b.detach().clone().requires_grad_()
        alternate = (F.cross_entropy(x @ aw.T + ab, y, reduction='none') * mass).sum()
        alternate = alternate + lam * aw.square().sum()
        gw, gb = torch.autograd.grad(alternate, (aw, ab))
        ag = torch.cat([gw, gb[:, None]], 1)
    oe = abs(float(objective) - float(alternate.detach()))
    ge = float((gradient - ag).abs().max())
    require(oe < 1e-10 and ge < 1e-10 and bool(torch.isfinite(objective))
            and bool(torch.isfinite(gradient).all()), 'independent original CE/L2/gradient replay')
    # Third replay uses the authenticated historical mathematical objective.
    original = _backend()
    packed = torch.cat([w, b[:, None]], 1)
    old_value, old_gradient, old_log = original.audit(packed, x, y, mass, float(t), None)
    be = abs(float(objective) - float(old_value))
    bg = float((gradient - old_gradient).abs().max())
    require(be < 1e-10 and bg < 1e-10, 'certified backend agrees with independent original risk')
    log = dict(objective=float(objective), data_CE=float(ce), regularization=float(regularization),
               max_gradient=float(gradient.abs().max()), objective_replay_error=max(oe, be),
               gradient_replay_error=max(ge, bg), independent_autograd_objective_error=oe,
               independent_autograd_gradient_error=ge, certified_objective_error=be,
               certified_gradient_error=bg, row_count=len(x), dimensions=167, classes=6,
               lambda_x=lam, lambda_F=None, bias_regularized=False,
               t=float(t), kappa=None, device=str(x.device), dtype='float64')
    return objective.detach(), gradient.detach(), log


def audit(state, data, t=4.):
    _, _, log = audit_details(state, data, t)
    require(log['max_gradient'] <= 1e-5, 'unchanged original-coordinate stationarity qualification')
    return dict(log, accepted=True, policy=dict(POLICY))


def fit(data, context=None):
    """Original zero-start LR and reversible preconditioning; no new penalty."""
    _guard()
    x, y, mass = validate(data)
    numeric = _backend()
    info = dict(context or {})
    info.update(experiment='RFD1', objective='sum(mass*CE)+.0025*sum(W**2)',
                original_row_count=len(x), dependency_versions_changed=False)
    with torch.enable_grad():
        state, old_log = numeric.fit(x, y, mass, 4., info, kappa=None)
    accepted = audit(state, data)
    require(old_log['accepted'] is True and old_log['lbfgs_updates'] <= 1024
            and old_log['newton_updates'] <= 32 and old_log['function_evaluations'] <= 20000
            and abs(old_log['objective'] - accepted['objective']) < 1e-10,
            'unchanged original-risk finite NR2 acceptance')
    log = dict(old_log, independent_MPB1_replay=accepted,
               source_sha256=dict(_CONFIG['expected']), mathematical_objective_unchanged=True)
    # Data-coordinate tensors remain owned by the caller; only parameters leave
    # this pure solver. No inference-only privileged fields are synthesized.
    return {k: v.detach() for k, v in state.items()}, log


@torch.no_grad()
def predict(state, x):
    _guard()
    require(isinstance(x, torch.Tensor) and x.is_cuda and x.dtype == torch.float64
            and x.ndim == 2 and x.shape[1] == 167 and bool(torch.isfinite(x).all()),
            'post-only finite CUDA64 x167 inference input')
    w, b = _state(state, x)
    value = x @ w.T + b
    require(value.shape == (len(x), 6) and bool(torch.isfinite(value).all()), 'finite six-class logits')
    return value
