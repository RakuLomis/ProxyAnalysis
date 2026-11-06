"""MFP1 source-only risks and OFF references; no fitting or query reader.

Only certified mathematical asset/policy modules are imported, never their
controllers, common modules or numerical backends.  Payload reads are possible
only after configure() and exact source-scope authorization in load_scope().
"""
from __future__ import annotations

import ast
from collections import OrderedDict
from copy import deepcopy
import hashlib
from pathlib import Path
import types
import torch
import common as c
import inventory

_ASSETS = None
_POLICY = None
_READER = None
_CONFIG_SHA = None
_CONFIG = None
_REFERENCE_KEYS = {}
_CACHE = OrderedDict()
RISK_NAMES = ('S', 'P0', 'PW', 'GW')


def fingerprint(data):
    """Original MUR1 tau=0 hard-risk fingerprint, including regularization."""
    h = hashlib.sha256()
    for key in ('x', 'y', 'mass'):
        a = data[key].detach().cpu().contiguous().numpy()
        h.update(key.encode()); h.update(str((a.shape, str(a.dtype))).encode()); h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0., lambda_x=.0025, bias_regularized=False)))
    return h.hexdigest()


def _policy_module(cfg):
    d = cfg['policy_code']['source_parent_bridge.py']
    inventory.authorize(cfg, d['path'], 'code')
    bridge = c.load_module('_mfp1_certified_pure_parent_bridge', c.ROOT/d['path'], d['sha256'])
    d = cfg['policy_code']['weight_policy.py']
    inventory.authorize(cfg, d['path'], 'code')
    path = c.checked(c.ROOT/d['path'], d['sha256'], 'certified original bounded MUR1 weight mathematics')
    tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
    removed = []
    for node in tree.body:
        if isinstance(node, ast.Try):
            imports = [v for v in ast.walk(node) if isinstance(v, ast.ImportFrom)]
            if imports and all(v.module in ('source_parent_bridge',) for v in imports):
                removed.append(node)
    c.require(len(removed) == 1, 'single certified policy bridge import replaced with private identical scope_spec')
    tree.body = [node for node in tree.body if node not in removed]
    module = types.ModuleType('_mfp1_certified_pure_weight_policy')
    module.__file__ = str(path)
    module.scope_spec = bridge.scope_spec
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    c.require(module.VERSION == 'MUR1-bounded-parent-policy-v1' and module.KAPPA == .5
              and module.STD_THRESHOLD == 1e-12, 'unchanged bounded parent-weight mathematics')
    c.event(operation='MFP1_private_certified_policy_loaded', path=d['path'], numerical=False,
            scope_spec_injected_from_certified_source=True, historical_controller_imported=False,
            historical_common_imported=False, numerical_backend_imported=False)
    return module


def configure(cfg):
    """Authenticate pure code and construct a closed source120 reader; no tensors."""
    global _ASSETS, _POLICY, _READER, _CONFIG_SHA, _CONFIG, _REFERENCE_KEYS
    c.require(len(cfg['scopes']) == 120 and all(s['level'] == s['kind'] == 'source' for s in cfg['scopes']),
              'source120 capabilities only')
    ident = hashlib.sha256(c.data_bytes(dict(scopes=cfg['scopes'], entries=cfg['entries'],
        assets=cfg['historical_assets_code'], policy_code=cfg['policy_code'], fixed=cfg['fixed'],
        references=cfg['model_refs'], selected=cfg['selected_model_refs'],
        choices=cfg['policy_choices'], bridges=cfg['bridge_descriptors']))).hexdigest()
    if _CONFIG_SHA is not None:
        c.require(_CONFIG_SHA == ident, 'immutable configured source capability')
        return dict(passed=True, reconfigured=False, source_scopes=120, tensor_payload_reads=0)
    d = cfg['historical_assets_code']; inventory.authorize(cfg, d['path'], 'code')
    _ASSETS = c.load_module('_mfp1_certified_pure_rfd_assets', c.ROOT/d['path'], d['sha256'])
    _POLICY = _policy_module(cfg)
    for s in cfg['scopes']:
        sid = s['id']
        refs = list(cfg['model_refs'][sid].values()) + list(cfg['selected_model_refs'][sid].values())
        _REFERENCE_KEYS[sid] = {(d['path'], d['sha256'], d['metadata_path'], d['metadata_sha256']) for d in refs}
    _READER = _make_reader(cfg); _CONFIG_SHA = ident; _CONFIG = cfg
    return dict(passed=True, source_scopes=120, frozen_policy_groups=20, tensor_payload_reads=0,
                historical_controllers_imported=False, historical_common_imported=False,
                historical_numerical_backend_imported=False, source_query_reader=False,
                training_reader='closed authenticated source120 P/G native reader')


def _make_reader(cfg):
    base = _ASSETS.TrainingReader

    class SourcePGReader(base):
        def __init__(self):
            self._root = c.ROOT; self._guard = c.guard
            self._scopes = {s['id']: deepcopy(s) for s in cfg['scopes']}
            self._entries = deepcopy(cfg['entries']); self._fixed = deepcopy(cfg['fixed'])
            self._cache = OrderedDict(); self._hashes = {}
            c.require(len(self._scopes) == len(self._entries) == 120
                      and set(self._scopes) == set(self._entries), 'source-only reader own constructor')
            self._log = self._legacy_event

        def _legacy_event(self, **event):
            """Type future inherited access events; never repair historical logs.

            The zero counters express the closed reader capability, rather than
            counters measured by the historical helper.  Existing nonzero or
            malformed counters are rejected and cannot be overwritten.
            """
            if event.get('numerical') is True:
                sid = event.get('scope_id')
                c.require(sid in self._scopes, 'inherited numerical event has registered source scope')
                inventory.authorize_scope(cfg, self._scopes[sid])
                c.require(event.get('data_scope') == 'legal-training'
                          and event.get('operation') in ('RFD1_training_tensor', 'RFD1_native_M8')
                          and event.get('level', 'source') == 'source',
                          'only inherited legal source-training numerical events may infer absent counters')
                inventory.authorize(cfg, event.get('path'), 'training')
                for name in ('query_reads', 'H_reads'):
                    if name in event:
                        c.require(type(event[name]) is int and event[name] == 0,
                                  'inherited evaluation-read counter cannot be overwritten: '+name)
                    event.setdefault(name, 0)
                provenance = 'inferred-from-closed-source-adapter-capability'
                c.require('counter_provenance' not in event or event['counter_provenance'] == provenance,
                          'inherited counter provenance conflict')
                event['counter_provenance'] = provenance
            return c.event(**event)

        def _check(self, key, expected):
            inventory.canonical(key)
            c.require(key in self._fixed and self._fixed[key] == expected, 'exact inherited source file capability')
            return c.checked(c.ROOT/key, expected, 'MFP1 exact legal source-training or parameter member')

        def _tensor(self, desc, scope):
            inventory.authorize_scope(cfg, scope); inventory.authorize(cfg, desc['path'], 'training')
            c.event(operation='MFP1_authorized_training_tensor_open', path=desc['path'], scope_id=scope['id'],
                    numerical=True, data_scope='legal-training', payload_decoded=False, query_reads=0, H_reads=0)
            return super()._tensor(desc, scope)

        def _frame(self, desc, scope, identity):
            inventory.authorize_scope(cfg, scope); inventory.authorize(cfg, desc['path'], 'training')
            c.event(operation='MFP1_authorized_training_arrow_open', path=desc['path'], scope_id=scope['id'],
                    numerical=not identity, data_scope='training-identity' if identity else 'legal-training',
                    source_filter_before_materialization=True, query_reads=0, H_reads=0)
            return super()._frame(desc, scope, identity)

        def load_scope(self, scope):
            inventory.authorize_scope(cfg, scope); c.guard(); sid = scope['id']
            if sid in self._cache:
                self._cache.move_to_end(sid); return self._cache[sid]
            entry = self._entries[sid]; core = self._tensor(entry['core'], scope)
            c.require(isinstance(core, dict) and isinstance(core.get('datasets'), dict)
                      and 'S' in core['datasets'], 'certified legal source-training core')
            c.event(operation='MFP1_legal_core_container_decoded', path=entry['core']['path'], scope_id=sid,
                    numerical=True, data_scope='legal-training', physical_dataset_keys=sorted(core['datasets']),
                    classification_dataset_keys=['S'], canonical_extra_container_loaded=False,
                    query_reads=0, H_reads=0, target_U_training_numeric_reads=0)
            mu, scale = core['mu'], core['scale']
            c.require(mu.shape == scale.shape == (167,) and mu.dtype == scale.dtype == torch.float64
                      and mu.is_cuda and scale.is_cuda and bool(torch.isfinite(mu).all())
                      and bool(torch.isfinite(scale).all()) and bool((scale > 0).all()), 'original CUDA64 coordinate')
            post = self._frame(entry['source_post_identity'], scope, True)
            pre = self._frame(entry['source_pre_identity'], scope, True)
            cp = self._frame(entry['C_identity'], scope, True)
            c.require(len(post) == len(pre) == 144 and len(cp) == 48, 'original144 source and48 target-C identities')
            members = [_ASSETS._member(v, i, 'source-post') for i, v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v, 144+i, 'plain-CORAL') for i, v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v, 288+i, 'target-C') for i, v in enumerate(cp.to_dict('records'))]
            strong = _ASSETS._with_members(core['datasets']['S'], members); _ASSETS._quality(strong, 336)
            c.require(torch.equal(strong['y'], torch.tensor([m['class_id'] for m in members], device=mu.device)),
                      'original S source/CORAL/C labels and row order')
            native = {k: self._native(scope, entry[k+'_N'], pre, mu, scale) for k in ('P', 'G')}
            lp = {k: _ASSETS._lp(scope, strong, native[k], mu, scale) for k in ('P', 'G')}
            value = dict(scope_id=sid, level='source', canonical_LP=lp['P'], canonical_GLP=lp['G'],
                         canonical_S=strong, S=strong, P_N=native['P'], G_N=native['G'], post=strong,
                         mu=mu, scale=scale, audit=dict(passed=True, source_parents=144,
                         native_P_loaded=True, native_G_loaded=True, canonical_extra_container_loaded=False,
                         source_query_reads=0, H_reads=0, target_U_training_numeric_reads=0, new_generation=False))
            self._cache[sid] = value
            while len(self._cache) > 1: self._cache.popitem(last=False)
            return value

    return SourcePGReader()


def _bridge(scope, cfg, atoms):
    d = cfg['bridge_descriptors'][scope['id']]; inventory.authorize(cfg, d['path'], 'metadata')
    raw = c.auth_json(c.ROOT/d['path'], d['sha256'], 'sealed original source-parent identity bridge')
    inventory._bridge(raw, scope)
    rows = deepcopy(raw['rows']); post = atoms['canonical_LP']['members'][:144]
    maps = {k: {(str(v['parent_token']), int(v['view'])): i for i, v in enumerate(atoms[k+'_N']['members'])}
            for k in ('P', 'G')}
    for row in rows:
        j = int(row['post_row_index']); member = post[j]
        c.require(str(member['parent_token']) == row['post_visit_token']
                  and member['class_id'] == row['class_id'] and member['content_id'] == row['content_id']
                  and member['source_deployment'] == row['source_deployment'], 'exact same-parent source-X bridge')
        for kind in ('P', 'G'):
            native = atoms[kind+'_N']['members']; indices = [maps[kind][row['pre_visit_token'], view] for view in range(8)]
            c.require(indices == row[kind.lower()+'_view_rows'], 'original '+kind+' parent/view row mapping')
            for i in indices:
                m = native[i]
                c.require(m['class_id'] == row['class_id'] and m['content_id'] == row['content_id']
                          and m['source_deployment'] == row['source_deployment'], 'own '+kind+' native lineage')
    c.event(operation='MFP1_source_parent_bridge_replayed', scope_id=scope['id'], path=d['path'],
            numerical=False, data_scope='training-identity', rows=144, P_and_G=True, query_reads=0, H_reads=0)
    return rows


def _reference(scope, descriptor, atoms, data, risk):
    d = descriptor; sid = scope['id']; inventory.authorize_scope(_CONFIG, scope)
    key = tuple(d.get(k) for k in ('path', 'sha256', 'metadata_path', 'metadata_sha256'))
    c.require(key in _REFERENCE_KEYS[sid], 'exact same-source reference before any bytes')
    inventory.authorize(_CONFIG, d['path'], 'parameter')
    inventory.authorize(_CONFIG, d['metadata_path'], 'metadata')
    meta = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'accepted source OFF parameter sidecar')
    c.require(meta.get('optimizer', {}).get('accepted') is True and meta['sha256'] == d['sha256'],
              'accepted original parameter identity')
    path = c.checked(c.ROOT/d['path'], d['sha256'], 'accepted source OFF parameter')
    c.event(operation='MFP1_authorized_source_parameter_open', scope_id=sid, risk=risk, path=d['path'],
            numerical=True, data_scope='model-parameters', payload_decoded=False, query_reads=0, H_reads=0)
    state = torch.load(path, map_location='cuda:0', weights_only=True)
    for name in ('mu', 'scale'):
        if name in state: c.require(torch.equal(state[name], atoms[name]), 'OFF coordinate identity '+name)
    c.require(state['weight'].shape == (6, 167) and state['bias'].shape == (6,)
              and state['weight'].dtype == state['bias'].dtype == torch.float64
              and state['weight'].is_cuda and state['bias'].is_cuda
              and bool(torch.isfinite(state['weight']).all()) and bool(torch.isfinite(state['bias']).all()),
              'finite original CUDA64 six-class OFF parameters')
    fp = fingerprint(data)
    for item in (d, meta):
        if 'risk_fingerprint' in item: c.require(item['risk_fingerprint'] == fp, 'exact original ordered hard-risk fingerprint')
    objective = d.get('risk_audit', {}).get('objective', meta['optimizer']['objective'])
    info = dict(scope_id=sid, risk=risk, path=d['path'], sha256=d['sha256'],
                metadata_path=d['metadata_path'], metadata_sha256=d['metadata_sha256'],
                expected_objective=float(objective), risk_fingerprint=fp, historical_optimizer=deepcopy(meta['optimizer']),
                metadata_and_coordinate_passed=True, numerical_OFF_replay_required=True, new_fit=False)
    return state, info


def _real_reference(scope, lp):
    """Exactly the original MUR1 real-gate mass; return only192 real X/T rows."""
    y = lp['y']; mass = torch.zeros_like(lp['mass']); n = 144; begin = 1440
    for label in range(6):
        src = torch.nonzero(y[:n] == label, as_tuple=False).flatten()
        c.require(len(src) == 24, '24 source real visits per class')
        target = torch.nonzero(y[begin:] == label, as_tuple=False).flatten()+begin
        if label in scope['missing']:
            c.require(len(target) == 0, 'no pseudo-target-U training numeric row')
            mass[src] = (1/6)/len(src)
        else:
            c.require(len(target) == 12, '12 target-C real visits per represented class')
            mass[src] = (1/18)/len(src); mass[target] = (1/9)/len(target)
    mask = mass > 0; index = torch.nonzero(mask, as_tuple=False).flatten()
    ids = index.cpu().tolist(); selected = mass[mask]
    c.require(len(ids) == 192 and abs(float(selected.sum())-1.) < 1e-12
              and float((torch.nn.functional.one_hot(y[mask], 6).to(selected.dtype).T@selected-1/6).abs().max()) < 1e-12,
              'common192 real reference mass1 class1/6')
    return dict(x=lp['x'][mask], y=y[mask], mass=selected,
                members=[deepcopy(lp['members'][i]) for i in ids], original_row_indices=ids,
                audit=dict(passed=True, rows=192, source_real=144, target_C_real=48,
                           U_source_only=True, C_source_to_target_mass_ratio='1:2', query_reads=0, H_reads=0))


def load_scope(scope, cfg=None):
    """Return risks, native atoms, bridge, S4 teacher, OFF states and real reference.

    No model is fit.  Caller must independently audit each returned LR state at
    OFF under the unchanged risk before accepting a cached endpoint alias.
    """
    c.require(_READER is not None, 'configure before scope payload loading')
    cfg = _CONFIG if cfg is None else cfg
    c.require(cfg is _CONFIG or cfg == _CONFIG, 'same configured capability')
    inventory.authorize_scope(cfg, scope); c.guard(); sid = scope['id']
    if sid in _CACHE:
        _CACHE.move_to_end(sid); return _CACHE[sid]
    c.event(operation='MFP1_source_scope_payloads_authorized', scope_id=sid, numerical=False,
            capability='source-training-and-frozen-parameters-only', query_reads=0, H_reads=0)
    atoms = _READER.load_scope(scope); bridge = _bridge(scope, cfg, atoms)
    teacher, sref = _reference(scope, cfg['model_refs'][sid]['S4'], atoms, atoms['canonical_S'], 'S')
    key = str(scope['outer'])+'/'+scope['excluded_deployment']; choice = cfg['policy_choices'][key]
    pw, pd = _POLICY.build(scope, atoms['canonical_LP'], bridge, teacher,
                           kind='P', family='P_utility', psi=choice['P'])
    gw, gd = _POLICY.build(scope, atoms['canonical_GLP'], bridge, teacher,
                           kind='G', family='G_utility', psi=choice['G'])
    risks = dict(S=atoms['canonical_S'], P0=atoms['canonical_LP'], PW=pw, GW=gw)
    refs = {'S': dict(state=teacher, metadata=sref)}
    for risk, desc in (('P0', cfg['model_refs'][sid]['P00']),
                       ('PW', cfg['selected_model_refs'][sid]['P']), ('GW', cfg['selected_model_refs'][sid]['G'])):
        state, info = _reference(scope, desc, atoms, risks[risk], risk)
        refs[risk] = dict(state=state, metadata=info)
    c.require(len(risks['S']['x']) == 336 and all(len(risks[k]['x']) == 1488 for k in ('P0', 'PW', 'GW')),
              'unaltered original S336 and P/G1488 ordered risks')
    for risk in ('P0', 'PW', 'GW'):
        c.require(abs(float(risks[risk]['mass'][288:1440].sum())-1/30) < 1e-12, 'fixed total generated mass1/30')
    result = dict(scope_id=sid, risks=risks, atoms=atoms, bridge=bridge, teacher=teacher,
                  lr_references=refs, real_reference=_real_reference(scope, atoms['canonical_LP']),
                  weight_details=dict(PW=pd, GW=gd), policy_choice=deepcopy(choice),
                  audit=dict(passed=True, rows=dict(S=336, P0=1488, PW=1488, GW=1488),
                  original_risks_reconstructed=True, source_parents=144, real_reference_visits=192,
                  generated_total_mass=1/30, frozen_selected_directions=True, new_policy_selection=False,
                  source_query_reads=0, query_pre_reads=0, H_reads=0, target_U_training_numeric_reads=0,
                  new_fits=0, numerical_OFF_replay_required=True))
    _CACHE[sid] = result
    while len(_CACHE) > 1: _CACHE.popitem(last=False)
    return result


def clear_cache():
    _CACHE.clear()
    if _READER is not None: _READER._cache.clear()
