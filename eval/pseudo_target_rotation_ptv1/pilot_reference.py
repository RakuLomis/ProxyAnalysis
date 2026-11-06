"""Replay four original source endpoints without fitting or regenerating.

Use the original sealed S core, historical P-N views and saved K11/PERM M8
risks.  Historical source package order and coordinates remain byte-exact.
"""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import hashlib
from pathlib import Path
import time

try:
    from . import common as c, risk_math
except ImportError:
    import common as c
    import risk_math

ARMS = ('S', 'K00P', 'K11P', 'K11Pperm')


def _historical_base(cfg, role, pure):
    """Original RFD source core/identity/P-N read path used by KTA/GCA."""
    import torch

    class ReferenceReader(pure.TrainingReader):
        def __init__(self):
            self._root = c.ROOT
            self._guard = c.guard
            self._cache = OrderedDict()
            self._hashes = {}
            self._log = self._event

        def _check(self, name, digest):
            c.require(cfg['fixed'].get(c.canonical(name)) == digest,
                      'historical exact source core/identity/P-N capability')
            self._path(name)
            return c.checked(c.ROOT/name, digest, 'certified historical source training member')

        def _event(self, **event):
            c.event(**dict(event, PTV1_historical_reference=True,
                           H_reads=0, query_pre_reads=0, source_query_reads=0,
                           target_U_training_numeric_reads=0))

    loader = ReferenceReader()
    entry = cfg['entries'][role['id']]
    core = loader._tensor(entry['core'], role)
    mu, scale = core['mu'], core['scale']
    c.require(mu.shape == scale.shape == (167,) and mu.is_cuda and scale.is_cuda
              and mu.dtype == scale.dtype == torch.float64
              and bool(torch.isfinite(mu).all()) and bool(torch.isfinite(scale).all())
              and bool((scale > 0).all()), 'old exact CUDA64 source feature coordinates')
    post = loader._frame(entry['source_post_identity'], role, True)
    pre = loader._frame(entry['source_pre_identity'], role, True)
    target = loader._frame(entry['C_identity'], role, True)
    c.require(len(post) == len(pre) == 144 and len(target) == 48,
              'old independent source144 and targetC48 identity resources')
    members = [pure._member(row, i, 'source-post') for i, row in enumerate(post.to_dict('records'))]
    members += [pure._member(row, 144+i, 'plain-CORAL') for i, row in enumerate(post.to_dict('records'))]
    members += [pure._member(row, 288+i, 'target-C') for i, row in enumerate(target.to_dict('records'))]
    strong = pure._with_members(core['datasets']['S'], members)
    pure._quality(strong, 336)
    c.require(torch.equal(strong['y'], torch.tensor([m['class_id'] for m in members], device=mu.device)),
              'old S/CORAL/C row labels agree with original ordered identities')
    native = loader._native(role, entry['P_N'], pre, mu, scale)
    return strong, native, mu, scale


def _load_tensor(desc, purpose, role, arm=None):
    import torch
    p = c.checked(c.ROOT/c.canonical(desc['path']), desc['sha256'], purpose)
    c.guard()
    value = torch.load(p, map_location='cuda:0', weights_only=True)
    c.guard()
    c.event(operation='PTV1_historical_reference_tensor_decode', scope_id=role['id'],
            arm=arm, path=desc['path'], sha256=desc['sha256'], purpose=purpose,
            source_query_reads=0, H_reads=0, query_pre_reads=0,
            target_U_training_numeric_reads=0)
    return value


def reference(inventory, role, math, reader):
    """Return independently replayed endpoint metadata without persistence."""
    import torch
    started = time.perf_counter()
    c.science_authorized()
    c.guard()
    c.require(reader._INVENTORY is inventory, 'same P0-certified training reader inventory')
    reader._scope(role)
    sid = role['id']
    c.require(role['is_historical_direction'] and sid in inventory['old_ids']
              and sid in {r['id'] for r in inventory['pilot_old_roles']},
              'only fixed twelve original pilot directions may use old endpoint replay')
    cfg = inventory['inherited_metadata']['cfg']
    original = cfg['scope_registry'][sid]
    c.require(all(role.get(k) == v for k, v in original.items()),
              'all original scope fields preserved in historical direction')
    pure = math['legacy'].source_assets(cfg)
    strong, native, mu, scale = _historical_base(cfg, original, pure)
    material = inventory['inherited_metadata']['catalog']['materials'][sid]
    marker = material['complete']
    seal = c.auth_json(c.ROOT/c.canonical(marker['path']), marker['sha256'],
                       'old same-role actual M8 producer')
    c.require(seal['passed'] and seal['role_id'] == sid
              and seal['parent_fingerprints'] == material['parent_fingerprints']
              and seal['files'].get(c.canonical(material['values']['path'])) == material['values']['sha256'],
              'actual saved M8 role and risk fingerprints match direct producer')
    values = _load_tensor(material['values'], 'old saved K11/PERM training risks', role)
    raw_seconds = time.perf_counter()-started
    t = time.perf_counter()
    baseline = pure._lp(original, strong, native, mu, scale)
    risks = {'S':strong, 'K00P':baseline}
    for arm in ('K11P','K11Pperm'):
        saved = values[arm]
        c.require(torch.equal(saved['y'], baseline['y'])
                  and torch.equal(saved['mass'], baseline['mass'])
                  and torch.equal(saved['x'][:288], baseline['x'][:288])
                  and torch.equal(saved['x'][1440:], baseline['x'][1440:]),
                  'same old X/A/T values, labels and masses across P variants')
        risks[arm] = dict(baseline, x=saved['x'], y=baseline['y'], mass=baseline['mass'])
    for data in risks.values():
        risk_math._certify(data,mu,scale)
    risk_audit = risk_math.audit_risks(original,risks)
    assembly_seconds = time.perf_counter()-t
    endpoints = []
    for arm in ARMS:
        c.guard()
        data = risks[arm]
        entry = inventory['model_refs'][sid][arm]
        md = c.auth_json(c.ROOT/c.canonical(entry['metadata']['path']),entry['metadata']['sha256'],
                         'original accepted ordinary-CE endpoint metadata')
        c.require(md == entry['accepted_metadata'] and entry['scope_id'] == sid
                  and md['arm'] == arm and md['sha256'] == entry['model']['sha256']
                  and data['risk_fingerprint'] == md['risk_fingerprint'] == material['parent_fingerprints'][arm],
                  'original accepted model, exact old risk and actual M8 provenance')
        t = time.perf_counter()
        state = _load_tensor(entry['model'], 'original accepted ordinary-CE source parameters', role, arm)
        raw_seconds += time.perf_counter()-t
        c.require(torch.equal(state['mu'],mu) and torch.equal(state['scale'],scale),
                  'same original classifier and training feature coordinates')
        t = time.perf_counter()
        _, _, audit = math['head'].audit_details(state,data['x'],data['y'],data['mass'],
                            data['x'].new_empty((len(data['x']),0)),.0025)
        expected = md['risk_audit']['objective']
        objective_delta = abs(audit['objective']-expected)
        c.require(objective_delta < 1e-10 and audit['max_gradient'] <= 1e-5
                  and audit['objective_replay_error'] < 1e-10 and audit['gradient_replay_error'] < 1e-10,
                  'original risk objective, stationarity and independent replay gates')
        assembly_seconds += time.perf_counter()-t
        endpoints.append(dict(arm=arm, model=deepcopy(entry['model']), metadata=deepcopy(entry['metadata']),
                              reused_historical=True, original_risk_fingerprint=data['risk_fingerprint'],
                              training_fingerprint=data['training_fingerprint'],
                              replay=dict(passed=True, accepted=True, role_id=sid, arm=arm,
                                          risk_fingerprint=data['risk_fingerprint'],
                                          training_fingerprint=data['training_fingerprint'],
                                          row_count=audit['row_count'], max_gradient=audit['max_gradient'],
                                          objective_replay_error=audit['objective_replay_error'],
                                          gradient_replay_error=audit['gradient_replay_error'],
                                          expected_objective=expected,
                                          original_objective_abs_difference=objective_delta, audit=audit,
                                          model=deepcopy(entry['model']), metadata=deepcopy(entry['metadata']),
                                          material=deepcopy(material['complete']), original_risk_fingerprint=data['risk_fingerprint'],
                                          no_new_model_fit=True, no_new_generation=True,
                                          material_global_seal_gap_preserved=True)))
    return dict(passed=True, role_id=sid, is_historical_direction=True,
                query_deployment=role['query_deployment'], excluded_deployment=role['excluded_deployment'],
                stage_seconds=dict(raw_read=raw_seconds,operator_fit=0.,generation=0.,risk_assembly=assembly_seconds,
                                   lr_fit=0.,seal=0.,total=time.perf_counter()-started),
                endpoints=endpoints, risk_audit=risk_audit, new_fits=0, new_generation=0,
                source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)


def run(inventory, role, math, reader, attempt_dir):
    """Replay and seal a new per-role proof bound to the original endpoints."""
    start = time.perf_counter()
    result = reference(inventory,role,math,reader)
    seal_start = time.perf_counter()
    key = hashlib.sha256(role['id'].encode()).hexdigest()[:20]
    directory = Path(attempt_dir)/'references'/key
    for endpoint in result['endpoints']:
        c.guard()
        home = directory/endpoint['arm']
        proof_path = home/'replay.json'
        c.immutable(proof_path, endpoint['replay'])
        done = home/'complete.json'
        c.seal(done,[proof_path,c.ROOT/endpoint['model']['path'],c.ROOT/endpoint['metadata']['path']],
               role_id=role['id'],arm=endpoint['arm'],historical_reference_replay=True,
               original_risk_fingerprint=endpoint['original_risk_fingerprint'],
               new_fits=0,new_generation=0,query_reads=0)
        endpoint['complete'] = c.descriptor(done)
    result['stage_seconds']['seal'] = time.perf_counter()-seal_start
    result['stage_seconds']['total'] = time.perf_counter()-start
    return result
