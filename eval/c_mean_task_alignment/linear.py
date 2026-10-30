"""CMA1 same-objective NR2 adapter and exact frozen-model references."""
from common import *
from materials import check_slot, training_fingerprint
import ast
import threading
import types
import torch

_BACKEND = None
_LOCK_BACKEND = threading.Lock()


def _load_backend():
    global _BACKEND
    if _BACKEND is not None: return _BACKEND
    with _LOCK_BACKEND:
        if _BACKEND is not None: return _BACKEND
        path = ROOT/'eval/context_conditional_channel/numeric.py'
        solver = ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
        # Authorize and hash-verify the sealed old source without importing its common.
        old_read(OLD/'manifests/contract.json', 'frozen-NR2-contract')
        cfg = contract()
        registry = cfg.get('source_sha256', {}) | cfg.get('fixed', {})
        for p in (path, solver):
            expected = registry.get(rel(p))
            if expected is None:
                index = old_read(OLD/'manifests/contract.json', 'frozen-NR2-contract')
                expected = index.get('source_sha256', {}).get(rel(p), index.get('fixed', {}).get(rel(p)))
            require(expected is not None, 'CMA1 NR2 source must be registered')
            checked(p, expected, 'CMA1-same-target-NR2')
        tree = ast.parse(path.read_text(encoding='utf-8'))
        tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom) and n.module == 'common')]
        mod = types.ModuleType('CMA1_same_target_NR2'); mod.__dict__.update(globals())
        exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), mod.__dict__)
        local = None
        def step_backend():
            nonlocal local
            if local is None:
                t = ast.parse(solver.read_text(encoding='utf-8'))
                t.body = [n for n in t.body if not (isinstance(n, ast.ImportFrom) and n.module == 'common')]
                local = types.ModuleType('CMA1_same_target_LBFGS'); local.__dict__.update(mod.__dict__)
                exec(compile(ast.fix_missing_locations(t), str(solver), 'exec'), local.__dict__)
            return local
        mod.step_backend = step_backend; _BACKEND = mod
    return _BACKEND


def model_path(r, arm):
    require(r['kind'] in {'source', 'outer'} and arm in ['P-Align', 'P-GroupAlign', 'G-Align'],
            'CMA1 new model identity')
    return OUT/'models'/r['kind']/r['id']/(arm+'.pt')


def old_model_path(r, arm):
    if r['kind'] == 'source':
        alias = {'S': 'R', 'R': 'R', 'P': 'P', 'L-P': 'P', 'G': 'G', 'L-G': 'G'}
        require(arm in alias, 'CMA1 source reference identity')
        return TD1/'B/models'/r['id']/alias[arm]/'LR.pt'
    aliases = {'S': 'Z167-POS-S', 'Raw': 'Z167-POS-RawPre-small',
               'L-P': 'CC-P-V', 'P': 'CC-P-V', 'L-G': 'CC-G-V', 'G': 'CC-G-V'}
    require(r['kind'] == 'outer' and arm in aliases, 'CMA1 frozen outer identity')
    return (PQ2 if arm in ['S', 'Raw'] else OLD)/'models/outer'/r['id']/(aliases[arm]+'.pt')


def fit_linear(slot, t, context):
    check_slot(slot); guard()
    require(float(t) == float(slot['t']), 'CMA1 LR t differs from material')
    descriptor = dict(context); descriptor.setdefault('role_id', descriptor.get('id', 'CMA1'))
    descriptor.setdefault('arm', descriptor.get('material', 'LR'))
    model, audit = _load_backend().fit(slot['x'], slot['y'], slot['mass'], float(t), descriptor)
    model.update(mu=slot['mu'].detach().clone(), scale=slot['scale'].detach().clone())
    guard(); return model, audit


def audit_replay(model, slot, t=None):
    check_slot(slot); t = float(slot['t'] if t is None else t); guard()
    theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
    value, grad, audit = _load_backend().audit(theta, slot['x'], slot['y'], slot['mass'], t)
    require(audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] <= 1e-10
            and audit['gradient_replay_error'] <= 1e-10, 'CMA1 unchanged original LR acceptance')
    return value, grad, audit


def frozen_model(r, arm, slot=None):
    """No silent refit: a reference must pass its original training objective."""
    from materials import base_materials
    path = old_model_path(r, arm)
    info = old_read(path.with_suffix('.json'), 'frozen-LR-metadata')
    require(info.get('optimizer', {}).get('accepted') is True, 'CMA1 old LR was not accepted')
    model = old_artifact(path, 'frozen-LR')
    if slot is None:
        key = ({'S': 'R', 'R': 'R', 'P': 'P', 'L-P': 'P', 'G': 'G', 'L-G': 'G'}[arm]
               if r['kind'] == 'source' else {'P': 'L-P', 'G': 'L-G'}.get(arm, arm))
        slot = base_materials(r)[key]
    require(torch.equal(slot['mu'], model['mu']) and torch.equal(slot['scale'], model['scale']),
            'CMA1 old LR coordinates are not exactly compatible')
    fingerprint = training_fingerprint(slot)
    # TD1's cached B LR uses train.slot_fingerprint (five tensors, no t),
    # unlike CC1 and the new CMA1 fingerprint.  Verify its original convention
    # and its separately stored t instead of incorrectly rejecting exact data.
    expected_old_fingerprint = training_fingerprint(slot, include_t=False) if r['kind'] == 'source' else fingerprint
    require(float(info['t']) == float(slot['t']), 'CMA1 old LR frozen t mismatch')
    if r['kind'] == 'source' or 'training_fingerprint' in info:
        require(info.get('training_fingerprint') == expected_old_fingerprint,
                'CMA1 old LR training fingerprint changed')
    value, _, audit = audit_replay(model, slot)
    require(abs(float(value)-float(info['optimizer']['objective'])) <= 1e-10,
            'CMA1 frozen objective differs from old sealed log')
    out = OUT/'compatibility'/r['kind']/r['id']/(arm+'.json')
    obj = dict(passed=True, role_id=r['id'], arm=arm, old_path=rel(path), old_sha256=info['sha256'],
        training_fingerprint=fingerprint, original_training_fingerprint=info.get('training_fingerprint'),
        t=slot['t'], objective=float(value), refitted=False,
        audit=audit)
    if out.exists(): require(read(out) == obj, 'CMA1 immutable compatibility audit changed')
    else: write(out, obj)
    return model


def predict(model, raw):
    guard(); require(raw.is_cuda and raw.dtype == torch.float64, 'CMA1 LR inference CUDA FP64')
    return ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']


def load_endpoint(r, arm):
    """Load a sealed physical endpoint or an exact, explicitly recorded alias."""
    if arm not in ['P-Align', 'P-GroupAlign', 'G-Align']:
        return old_artifact(old_model_path(r, arm), 'frozen-LR-inference')
    path = model_path(r, arm); info = read(path.with_suffix('.json'))
    require(info.get('role_id') == r['id'] and info.get('arm') == arm,
            'CMA1 endpoint routing changed')
    if info.get('alias') is True:
        require(not path.exists(), 'CMA1 alias cannot conceal a physical new endpoint')
        old = ROOT/info['alias_path']
        expected_arm = ('P' if arm in ['P-Align', 'P-GroupAlign'] else 'G') if r['kind'] == 'source' else (
            'L-P' if arm in ['P-Align', 'P-GroupAlign'] else 'L-G')
        require(old.resolve() == old_model_path(r, expected_arm).resolve(),
                'CMA1 zero-shift alias points to the wrong frozen arm')
        meta = old_read(old.with_suffix('.json'), 'zero-alias-model-metadata')
        require(info['sha256'] == meta['sha256'], 'CMA1 zero alias model hash changed')
        return old_artifact(old, 'zero-alias-inference')
    require(info.get('optimizer', {}).get('accepted') is True, 'CMA1 new endpoint is not accepted')
    return artifact(path)


def save_endpoint(r, arm, slot, model, audit, **metadata):
    path = model_path(r, arm)
    put(path, model, role_id=r['id'], kind=r['kind'], arm=arm, t=float(slot['t']),
        training_fingerprint=training_fingerprint(slot), optimizer=audit, **metadata)
    return path
