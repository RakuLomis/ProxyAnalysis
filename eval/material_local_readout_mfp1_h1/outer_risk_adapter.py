"""MFP1-H1 outer-training-only risks and OFF references; no fitting or query reader.

Only certified mathematical asset/policy modules are imported, never their
controllers, common modules or numerical backends.  Payload reads are possible
only after configure() and exact outer-training-scope authorization in load_scope().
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
_ALLOWED_IDS = None
RISK_NAMES = ('S', 'P0', 'PW', 'GW')


def fingerprint(data):
    """Original MUR1 tau=0 hard-risk fingerprint, including regularization."""
    h = hashlib.sha256()
    for key in ('x', 'y', 'mass'):
        a = data[key].detach().cpu().contiguous().numpy()
        h.update(key.encode()); h.update(str((a.shape, str(a.dtype))).encode()); h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0., lambda_x=.0025, bias_regularized=False)))
    return h.hexdigest()


def _authorized_training_scope(cfg, scope):
    """Metadata registration of60 roles never grants60-role numerical access."""
    inventory.authorize_scope(cfg, scope)
    allowed = cfg.get('allowed_training_scope_ids')
    c.require(isinstance(allowed, list) and len(allowed) == len(set(allowed))
              and set(allowed) <= set(cfg['scope_registry']), 'explicit closed training scope allowance')
    if _ALLOWED_IDS is not None:
        c.require(frozenset(allowed) == _ALLOWED_IDS, 'configured numerical allowance cannot be expanded in place')
    c.require(scope['id'] in allowed, 'outer role is not numerically authorized in this pilot/full contract')
    c.require(scope['level'] == scope['kind'] == 'outer' and len(set(scope['sources'])) == 3
              and scope['target'] not in scope['sources'] and len(scope['train_contents']) == 24
              and len(scope['validation_contents']) == 6
              and not set(scope['train_contents']) & set(scope['validation_contents'])
              and len(scope['C_contents']) == 16 and len(scope['U_contents']) == 8
              and set(scope['C_contents']).isdisjoint(scope['U_contents'])
              and set(scope['C_contents']) | set(scope['U_contents']) == set(scope['train_contents']),
              'outer train24/C16/U8 and held6 content boundaries')
    return scope


def _bridge_metadata(value, scope):
    audit = value['audit']; rows = value['rows']
    c.require(audit.get('passed') is True and audit['scope_id'] == scope['id'] and audit['level'] == 'outer'
              and audit['source_parents'] == 288 and audit['views_per_parent'] == 8
              and audit.get('query_reads') == audit.get('H_reads') == audit.get('target_U_training_numeric_reads') == 0,
              'accepted outer288 source-parent bridge without H/query/target-U reads')
    c.require(len(rows) == 288 and len({r['pre_visit_token'] for r in rows}) == 288
              and len({r['post_visit_token'] for r in rows}) == 288
              and {r['post_row_index'] for r in rows} == set(range(288)), 'complete outer source-parent bijections')
    for row in rows:
        c.require(row['scope_id'] == scope['id'] and row['source_deployment'] in scope['sources']
                  and row['content_id'] in scope['train_contents'] and row['class_id'] in range(6)
                  and row['repetition'] in (1,2,3,4)
                  and len(row['p_view_rows']) == len(row['g_view_rows']) == 8,
                  'allowed source/content/class/repetition bridge identity')
    for name in ('p_view_rows', 'g_view_rows'):
        indices = [i for row in rows for i in row[name]]
        c.require(len(indices) == len(set(indices)) == 2304 and set(indices) == set(range(2304)),
                  'complete original '+name+' M8 partition')


def _mass_details(scope, risks):
    details = {}
    for name, data in risks.items():
        y, mass = data['y'], data['mass']; native = name != 'S'
        slices = {'X': (0,288), 'A': (288,576), 'T': (2880,2944) if native else (576,640)}
        if native: slices['N'] = (576,2880)
        cells = []
        c.require(abs(float(mass.sum())-1.) < 1e-12, 'original CE total mass1 '+name)
        for label in range(6):
            missing = label in scope['missing']
            expected = dict(X=.5 if missing else .25, A=.5 if missing else .25, T=0. if missing else .5)
            if native:
                expected['A'] *= .9; expected['N'] = .05 if missing else .025
            actual = {}
            for slot, (start, end) in slices.items():
                actual[slot] = float(mass[start:end][y[start:end] == label].sum())
                c.require(abs(actual[slot]-expected[slot]/6) < 1e-12,
                          'fixed original class/slot mass '+name+'/'+slot+'/'+str(label))
            c.require(abs(float(mass[y == label].sum())-1/6) < 1e-12, 'six equal class masses '+name)
            cells.append(dict(class_id=label,is_U=missing,slot_mass=actual,class_mass=float(mass[y == label].sum())))
        details[name] = dict(passed=True,rows=len(y),total_mass=float(mass.sum()),classes=cells,
                             generated_mass=float(mass[576:2880].sum()) if native else 0.,
                             CE_is_weighted_sum=True,extra_row_or_class_division=False)
    return details


def _policy_module(cfg):
    d = cfg['policy_code']['source_parent_bridge.py']
    inventory.authorize(cfg, d['path'], 'code')
    bridge = c.load_module('_mfp1_h1_certified_pure_parent_bridge', c.ROOT/d['path'], d['sha256'])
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
    module = types.ModuleType('_mfp1_h1_certified_pure_weight_policy')
    module.__file__ = str(path)
    module.scope_spec = bridge.scope_spec
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    c.require(module.VERSION == 'MUR1-bounded-parent-policy-v1' and module.KAPPA == .5
              and module.STD_THRESHOLD == 1e-12, 'unchanged bounded parent-weight mathematics')
    c.event(operation='MFP1-H1_private_certified_policy_loaded', path=d['path'], numerical=False,
            scope_spec_injected_from_certified_source=True, historical_controller_imported=False,
            historical_common_imported=False, numerical_backend_imported=False)
    return module


def configure(cfg):
    """Authenticate pure code and construct a closed outer60 reader; no tensors."""
    global _ASSETS, _POLICY, _READER, _CONFIG_SHA, _CONFIG, _REFERENCE_KEYS, _ALLOWED_IDS
    c.require(len(cfg['scopes']) == 60 and all(s['level'] == s['kind'] == 'outer' for s in cfg['scopes']),
              'outer60 capabilities only')
    c.require(cfg.get('actual_H_pre_allowed') is False and cfg.get('target_U_training_numeric_allowed') is False,
              'no H-pre or actual target-U numeric training capability')
    ident = hashlib.sha256(c.data_bytes(dict(scopes=cfg['scopes'], entries=cfg['entries'],
        assets=cfg['historical_assets_code'], policy_code=cfg['policy_code'], fixed=cfg['fixed'],
        references=cfg['model_refs'], selected=cfg['model_candidates'],
        choices=cfg['policy_choices'], bridges=cfg['bridge_descriptors'], allowed=cfg['allowed_training_scope_ids']))).hexdigest()
    if _CONFIG_SHA is not None:
        c.require(_CONFIG_SHA == ident, 'immutable configured source capability')
        return dict(passed=True, reconfigured=False, outer_scopes=60, tensor_payload_reads=0)
    d = cfg['historical_assets_code']; inventory.authorize(cfg, d['path'], 'code')
    _ASSETS = c.load_module('_mfp1_h1_certified_pure_rfd_assets', c.ROOT/d['path'], d['sha256'])
    _POLICY = _policy_module(cfg)
    for s in cfg['scopes']:
        sid = s['id']
        refs = list(cfg['model_refs'][sid].values()) + [d for d in cfg['model_candidates'][sid].values() if d is not None]
        _REFERENCE_KEYS[sid] = {(d['path'], d['sha256'], d['metadata_path'], d['metadata_sha256']) for d in refs}
    allowed=cfg['allowed_training_scope_ids']
    c.require(isinstance(allowed,list) and allowed and len(allowed)==len(set(allowed))
              and set(allowed)<=set(cfg['scope_registry']), 'explicit nonempty numerical training allowance')
    _ALLOWED_IDS=frozenset(allowed)
    _READER = _make_reader(cfg); _CONFIG_SHA = ident; _CONFIG = cfg
    return dict(passed=True, outer_scopes=60, frozen_policy_groups=20, tensor_payload_reads=0,
                historical_controllers_imported=False, historical_common_imported=False,
                historical_numerical_backend_imported=False, source_query_reader=False,
                training_reader='closed authenticated outer60 P/G native reader')


def _make_reader(cfg):
    base = _ASSETS.TrainingReader

    class OuterPGReader(base):
        def __init__(self):
            self._root = c.ROOT; self._guard = c.guard
            self._scopes = {s['id']: deepcopy(s) for s in cfg['scopes']}
            self._entries = deepcopy(cfg['entries']); self._fixed = deepcopy(cfg['fixed'])
            self._cache = OrderedDict(); self._hashes = {}
            c.require(len(self._scopes) == len(self._entries) == 60
                      and set(self._scopes) == set(self._entries), 'outer-training-only reader own constructor')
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
                _authorized_training_scope(cfg, self._scopes[sid])
                c.require(event.get('data_scope') == 'legal-training'
                          and event.get('operation') in ('RFD1_training_tensor', 'RFD1_native_M8')
                          and event.get('level', 'outer') == 'outer',
                          'only inherited legal source-training numerical events may infer absent counters')
                inventory.authorize(cfg, event.get('path'), 'training')
                for name in ('query_reads', 'H_reads', 'actual_H_reads', 'query_pre_reads',
                             'source_query_reads', 'target_U_training_numeric_reads'):
                    if name in event:
                        c.require(type(event[name]) is int and event[name] == 0,
                                  'inherited evaluation-read counter cannot be overwritten: '+name)
                    event.setdefault(name, 0)
                provenance = 'inferred-from-closed-outer-training-adapter-capability'
                c.require('counter_provenance' not in event or event['counter_provenance'] == provenance,
                          'inherited counter provenance conflict')
                event['counter_provenance'] = provenance
            return c.event(**event)

        def _check(self, key, expected):
            inventory.canonical(key)
            c.require(key in self._fixed and self._fixed[key] == expected, 'exact inherited source file capability')
            return c.checked(c.ROOT/key, expected, 'MFP1-H1 exact legal source-training or parameter member')

        def _tensor(self, desc, scope):
            _authorized_training_scope(cfg, scope); inventory.authorize(cfg, desc['path'], 'training')
            c.event(operation='MFP1-H1_authorized_training_tensor_open', path=desc['path'], scope_id=scope['id'],
                    numerical=True, data_scope='legal-training', payload_decoded=False, query_reads=0, H_reads=0,
                    actual_H_reads=0, query_pre_reads=0, source_query_reads=0, target_U_training_numeric_reads=0)
            return super()._tensor(desc, scope)

        def _frame(self, desc, scope, identity):
            _authorized_training_scope(cfg, scope); inventory.authorize(cfg, desc['path'], 'training')
            c.event(operation='MFP1-H1_authorized_training_arrow_open', path=desc['path'], scope_id=scope['id'],
                    numerical=not identity, data_scope='training-identity' if identity else 'legal-training',
                    source_filter_before_materialization=True, query_reads=0, H_reads=0,
                    actual_H_reads=0, query_pre_reads=0, source_query_reads=0, target_U_training_numeric_reads=0)
            return super()._frame(desc, scope, identity)

        def load_scope(self, scope):
            _authorized_training_scope(cfg, scope); c.guard(); sid = scope['id']
            if sid in self._cache:
                self._cache.move_to_end(sid); return self._cache[sid]
            entry = self._entries[sid]
            # The certified original S640 cache already owns mu and scale.
            # Reading core/canonical would decode unrelated aligned/generated
            # caches.  Only the explicitly registered strong bundle is opened.
            strong_container = self._tensor(entry['strong_bundle'], scope)
            c.require(isinstance(strong_container, dict)
                      and {'x','y','mass','mu','scale'} <= set(strong_container),
                      'certified standalone S640 training coordinate')
            c.event(operation='MFP1-H1_strong_bundle_decoded', path=entry['strong_bundle']['path'], scope_id=sid,
                    numerical=True, data_scope='legal-training', physical_keys=sorted(strong_container),
                    classification_dataset='S640', core_container_loaded=False, canonical_container_loaded=False,
                    source_query_reads=0, query_reads=0, H_reads=0, query_pre_reads=0,
                    target_U_training_numeric_reads=0)
            mu, scale = strong_container['mu'], strong_container['scale']
            c.require(mu.shape == scale.shape == (167,) and mu.dtype == scale.dtype == torch.float64
                      and mu.is_cuda and scale.is_cuda and bool(torch.isfinite(mu).all())
                      and bool(torch.isfinite(scale).all()) and bool((scale > 0).all()), 'original CUDA64 coordinate')
            post = self._frame(entry['source_post_identity'], scope, True)
            pre = self._frame(entry['source_pre_identity'], scope, True)
            cp = self._frame(entry['C_identity'], scope, True)
            c.require(len(post) == len(pre) == 288 and len(cp) == 64, 'original288 source and64 target-C identities')
            members = [_ASSETS._member(v, i, 'source-post') for i, v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v, 288+i, 'plain-CORAL') for i, v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v, 576+i, 'target-C') for i, v in enumerate(cp.to_dict('records'))]
            strong = _ASSETS._with_members(strong_container, members); _ASSETS._quality(strong, 640)
            c.require(torch.equal(strong['y'], torch.tensor([m['class_id'] for m in members], device=mu.device)),
                      'original S source/CORAL/C labels and row order')
            native = {k: self._native(scope, entry[k+'_N'], pre, mu, scale) for k in ('P', 'G')}
            lp = {k: _ASSETS._lp(scope, strong, native[k], mu, scale) for k in ('P', 'G')}
            value = dict(scope_id=sid, level='outer', canonical_LP=lp['P'], canonical_GLP=lp['G'],
                         canonical_S=strong, S=strong, P_N=native['P'], G_N=native['G'], post=strong,
                         mu=mu, scale=scale, audit=dict(passed=True, source_parents=288,
                         native_P_loaded=True, native_G_loaded=True, canonical_extra_container_loaded=False, core_container_loaded=False,
                         source_query_reads=0, H_reads=0, target_U_training_numeric_reads=0, new_generation=False))
            self._cache[sid] = value
            while len(self._cache) > 1: self._cache.popitem(last=False)
            return value

    return OuterPGReader()


def _bridge(scope, cfg, atoms):
    d = cfg['bridge_descriptors'][scope['id']]; inventory.authorize(cfg, d['path'], 'metadata')
    raw = c.auth_json(c.ROOT/d['path'], d['sha256'], 'sealed original source-parent identity bridge')
    _bridge_metadata(raw, scope)
    rows = deepcopy(raw['rows']); post = atoms['canonical_LP']['members'][:288]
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
    c.event(operation='MFP1-H1_source_parent_bridge_replayed', scope_id=scope['id'], path=d['path'],
            numerical=False, data_scope='training-identity', rows=288, P_and_G=True, query_reads=0, H_reads=0)
    return rows


def _reference(scope, descriptor, atoms, data, risk):
    d = descriptor; sid = scope['id']; _authorized_training_scope(_CONFIG, scope)
    key = tuple(d.get(k) for k in ('path', 'sha256', 'metadata_path', 'metadata_sha256'))
    c.require(key in _REFERENCE_KEYS[sid], 'exact same-source reference before any bytes')
    inventory.authorize(_CONFIG, d['path'], 'parameter')
    inventory.authorize(_CONFIG, d['metadata_path'], 'metadata')
    meta = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'accepted source OFF parameter sidecar')
    c.require(meta.get('optimizer', {}).get('accepted') is True and meta['sha256'] == d['sha256'],
              'accepted original parameter identity')
    c.require(d.get('tau', 0.) == 0. and meta.get('tau', 0.) == 0.,
              'only original hard-CE reference; KL-trained G11 cannot replace GW-OFF')
    path = c.checked(c.ROOT/d['path'], d['sha256'], 'accepted source OFF parameter')
    c.event(operation='MFP1-H1_authorized_source_parameter_open', scope_id=sid, risk=risk, path=d['path'],
            numerical=True, data_scope='model-parameters', payload_decoded=False, query_reads=0, H_reads=0,
            actual_H_reads=0, query_pre_reads=0, source_query_reads=0, target_U_training_numeric_reads=0)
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
    """Exactly the original MUR1 real-gate mass; return only352 real X/T rows."""
    y = lp['y']; mass = torch.zeros_like(lp['mass']); n = 288; begin = 2880
    for label in range(6):
        src = torch.nonzero(y[:n] == label, as_tuple=False).flatten()
        c.require(len(src) == 48, '48 source real visits per class')
        target = torch.nonzero(y[begin:] == label, as_tuple=False).flatten()+begin
        if label in scope['missing']:
            c.require(len(target) == 0, 'no pseudo-target-U training numeric row')
            mass[src] = (1/6)/len(src)
        else:
            c.require(len(target) == 16, '16 target-C real visits per represented class')
            mass[src] = (1/18)/len(src); mass[target] = (1/9)/len(target)
    mask = mass > 0; index = torch.nonzero(mask, as_tuple=False).flatten()
    ids = index.cpu().tolist(); selected = mass[mask]
    c.require(len(ids) == 352 and abs(float(selected.sum())-1.) < 1e-12
              and float((torch.nn.functional.one_hot(y[mask], 6).to(selected.dtype).T@selected-1/6).abs().max()) < 1e-12,
              'common352 real reference mass1 class1/6')
    return dict(x=lp['x'][mask], y=y[mask], mass=selected,
                members=[deepcopy(lp['members'][i]) for i in ids], original_row_indices=ids,
                audit=dict(passed=True, rows=352, source_real=288, target_C_real=64,
                           U_source_only=True, C_source_to_target_mass_ratio='1:2', query_reads=0, H_reads=0))


def load_scope(scope, cfg=None):
    """Return risks, native atoms, bridge, S4 teacher, OFF states and real reference.

    No model is fit.  Caller must independently audit each returned LR state at
    OFF under the unchanged risk before accepting a cached endpoint alias.
    """
    c.require(_READER is not None, 'configure before scope payload loading')
    cfg = _CONFIG if cfg is None else cfg
    c.require(cfg is _CONFIG or cfg == _CONFIG, 'same configured capability')
    _authorized_training_scope(cfg, scope); c.guard(); sid = scope['id']
    if sid in _CACHE:
        _CACHE.move_to_end(sid); return _CACHE[sid]
    c.event(operation='MFP1-H1_source_scope_payloads_authorized', scope_id=sid, numerical=False,
            capability='source-training-and-frozen-parameters-only', query_reads=0, H_reads=0)
    atoms = _READER.load_scope(scope); bridge = _bridge(scope, cfg, atoms)
    teacher, sref = _reference(scope, cfg['model_refs'][sid]['S4'], atoms, atoms['canonical_S'], 'S')
    key = str(scope['outer'])+'/'+scope['target']; choice = cfg['policy_choices'][key]
    pw, pd = _POLICY.build(scope, atoms['canonical_LP'], bridge, teacher,
                           kind='P', family='P_utility', psi=choice['P'])
    gw, gd = _POLICY.build(scope, atoms['canonical_GLP'], bridge, teacher,
                           kind='G', family='G_utility', psi=choice['G'])
    risks = dict(S=atoms['canonical_S'], P0=atoms['canonical_LP'], PW=pw, GW=gw)
    refs = {}
    for risk in RISK_NAMES:
        desc = cfg['model_candidates'][sid][risk]
        if desc is None:
            c.require(risk == 'GW' and choice['G'] != 0,
                      'only nonzero-weight Group hard LR may lack a compatible historical endpoint')
            refs[risk] = None
        else:
            if risk == 'S' and all(desc.get(k) == cfg['model_refs'][sid]['S4'].get(k)
                                  for k in ('path','sha256','metadata_path','metadata_sha256')):
                state, info = teacher, sref
            else:
                state, info = _reference(scope, desc, atoms, risks[risk], risk)
            refs[risk] = dict(state=state, metadata=info)
    c.require(len(risks['S']['x']) == 640 and all(len(risks[k]['x']) == 2944 for k in ('P0', 'PW', 'GW')),
              'unaltered original S640 and P/G2944 ordered risks')
    for risk in ('P0', 'PW', 'GW'):
        c.require(abs(float(risks[risk]['mass'][576:2880].sum())-1/30) < 1e-12, 'fixed total generated mass1/30')
    result = dict(scope_id=sid, risks=risks, atoms=atoms, bridge=bridge, teacher=teacher,
                  lr_references=refs, real_reference=_real_reference(scope, atoms['canonical_LP']),
                  weight_details=dict(PW=pd, GW=gd), mass_details=_mass_details(scope,risks),
                  teacher_reference=sref, policy_choice=deepcopy(choice),
                  audit=dict(passed=True, rows=dict(S=640, P0=2944, PW=2944, GW=2944),
                  original_risks_reconstructed=True, source_parents=288, real_reference_visits=352,
                  generated_total_mass=1/30, frozen_selected_directions=True, new_policy_selection=False,
                  source_query_reads=0, query_pre_reads=0, H_reads=0, target_U_training_numeric_reads=0,
                  new_fits=0, numerical_OFF_replay_required=True))
    _CACHE[sid] = result
    while len(_CACHE) > 1: _CACHE.popitem(last=False)
    return result


def clear_cache():
    _CACHE.clear()
    if _READER is not None: _READER._cache.clear()


def synthetic(device='cuda'):
    """Artificial row/slot/reference arithmetic only; no reader or real files."""
    c.require(device == 'cuda' and torch.cuda.is_available(), 'CUDA synthetic mass acceptance required')
    xlabels=torch.arange(6,device=device).repeat_interleave(48)
    tlabels=torch.arange(4,device=device).repeat_interleave(16)
    scope=dict(missing=[4,5])
    def risk(native):
        y=torch.cat([xlabels,xlabels,xlabels.repeat_interleave(8),tlabels]) if native else torch.cat([xlabels,xlabels,tlabels])
        mass=torch.empty(len(y),device=device,dtype=torch.float64)
        slots={'X':(0,288),'A':(288,576),'T':(2880,2944) if native else (576,640)}
        if native:slots['N']=(576,2880)
        for label in range(6):
            u=label in scope['missing'];parts=dict(X=.5 if u else .25,A=.5 if u else .25,T=0. if u else .5)
            if native:parts['A']*=.9;parts['N']=.05 if u else .025
            for slot,(start,end) in slots.items():
                mask=y[start:end]==label
                if bool(mask.any()):mass[start:end][mask]=(parts[slot]/6)/int(mask.sum())
        return dict(x=torch.zeros((len(y),167),device=device,dtype=torch.float64),y=y,mass=mass,
                    members=[dict(row_index=i,synthetic=True) for i in range(len(y))])
    s= risk(False);p=risk(True);risks=dict(S=s,P0=p,PW=p,GW=p)
    details=_mass_details(scope,risks);ref=_real_reference(scope,p)
    c.require(ref['x'].shape==(352,167) and len(ref['members'])==352,'352 artificial real X/T reference rows')
    c.require(abs(float(p['mass'][576:2880].sum())-1/30)<1e-12,'artificial generated CE mass1/30')
    return dict(passed=True,synthetic_only=True,device=device,rows={k:len(v['x']) for k,v in risks.items()},
                real_reference_rows=352,total_generated_mass=1/30,all_class_slot_masses_passed=all(d['passed'] for d in details.values()),
                real_payload_reads=0,model_reads=0,kernel_reads=0,H_reads=0,new_training=0)
