"""GCA1 metadata certification and closed, frozen source-training reads.

No optimizer, generator, query feature or query-pre capability is exposed.
The only numeric scope is the original fixed12 source roles.  Native K00
rows are reconstructed by the previously certified pure RFD1 arithmetic and
must reproduce the old model's exact x/y/mass risk fingerprint.  K11/PERM
are the original saved M8 values, never newly generated arrays.
"""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import hashlib
from pathlib import PurePosixPath
import time

try:
    from . import common as c
except ImportError:
    import common as c

BASE = c.ROOT / 'outputs/n-slot-loss-smoothing-nls1/run-01/full'
FINAL_SHA = '798381e39ad17883a5339bd98c6d68a52f6244c91d3c6b13a80d278d97b6956a'
ARMS = ('K00P', 'K11P', 'K11Pperm')
LABELS = (
    'bing.com::search_results_view',
    'developer.mozilla.org::document_view',
    'github.com::repository_view',
    'wikipedia.org::article_view',
    'youtube.com::search_results_view',
    'youtube.com::video_playback',
)
_STAGE = None
_READER = None
_LAST = None
_COUNTS = dict(training_tensor_reads=0, training_identity_reads=0,
               native_M8_reads=0, material_tensor_reads=0, model_tensor_reads=0,
               training_role_reads=0, A1_model_tensor_reads=0,
               source_query_post_reads=0, source_query_label_reads=0,
               existing_prediction_reads=0, H_reads=0, query_pre_reads=0,
               target_U_training_numeric_reads=0, new_generation=0, new_fits=0)


def access_snapshot():
    return deepcopy(_COUNTS)


def canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'canonical workspace-relative training capability')
    p = PurePosixPath(name)
    c.require(not p.is_absolute() and p.as_posix() == name
              and all(v not in ('.', '..') for v in p.parts), 'no aliased training capability')
    return name


def _receipt(path, expected=None):
    if expected is not None:
        c.checked(path, expected, 'certified prior completed producer')
    return c.verify_receipt(path)


def _direct(receipt, path):
    name = canonical(c.rel(path))
    c.require(name in receipt['files'], 'direct prior producer membership ' + name)
    return c.auth_json(path, receipt['files'][name], 'certified prior metadata')


def _descriptor_json(d, purpose):
    return c.auth_json(c.ROOT / canonical(d['path']), d['sha256'], purpose)


def _forbidden_zero(md, names):
    for name in names:
        c.require(md.get(name) == 0, 'unchanged prior permission counter ' + name)


def stage():
    """Certify all120 metadata scopes and840 endpoint references, no decoding."""
    global _STAGE
    started = time.perf_counter()
    c.guard()
    authority = c.science_authorized()
    c.require(authority['new_fits'] == authority['new_generation'] == authority['query_forward_passes'] == 0,
              'frozen diagnostic authority only')
    final = _receipt(BASE / 'final-review-complete.json', FINAL_SHA)
    c.require(final['source_full_completed'] is True and final['actual_H_completed'] is False,
              'prior NLS1 source experiment completed without H')
    complete = _direct(final, BASE / 'complete.json')
    _receipt(BASE / 'complete.json')
    c.require(complete['execution_passed'] is True and complete['source_full_experiment_completed'] is True
              and complete['actual_H_completed'] is False and complete['accepted_A1'] == 360,
              'complete old source120 experiment, no automatic new authority')
    inv = _direct(complete, BASE / 'inventory.json')
    models = _direct(complete, BASE / 'models-complete.json')
    _receipt(BASE / 'models-complete.json')
    registry = _direct(models, BASE / 'model-registry.json')
    c.require(models['source_only'] is True and models['new_models'] == 360
              and models['old_refs'] == 480 and models['logical_endpoints'] == 840,
              'all840 original endpoint references')
    roles = deepcopy(inv['roles'])
    ids = [r['id'] for r in roles]
    pilots = list(inv['pilot_ids'])
    c.require(len(ids) == len(set(ids)) == 120 and len(pilots) == len(set(pilots)) == 12,
              'all120 unique source metadata roles and original12 pilot scopes')
    c.require(pilots == [r['id'] for r in roles if r['outer'] == 0 and r['inner_index'] == 1],
              'fixed original f0/inner1, no outcome-dependent selection')
    c.require(tuple(inv['cfg']['labels']) == LABELS, 'canonical six business labels')
    for role in roles:
        c.require(role['kind'] == role['level'] == 'source'
                  and inv['cfg']['scope_registry'][role['id']] == role
                  and len(role['sources']) == 2 and len(role['train_contents']) == 18
                  and len(role['C_contents']) == 12 and len(role['validation_contents']) == 6
                  and not set(role['train_contents']) & set(role['validation_contents']),
                  'source144/C48/query24 metadata isolation')
    entries = registry['endpoints']
    expected = {(sid, a) for sid in ids for a in
                ('K00P_A0', 'K11P_A0', 'K11Pperm_A0', 'K00P_A1', 'K11P_A1', 'K11Pperm_A1', 'S')}
    c.require(len(entries) == 840 and {(e['scope_id'], e['arm']) for e in entries} == expected,
              'all seven pipelines, exact original source120 matrix')
    old_models, a1_models, metadata = {}, {}, {}
    for entry in entries:
        c.guard()
        sid, arm = entry['scope_id'], entry['arm']
        for key in ('metadata', 'model'):
            d = entry[key]
            c.require(models['files'].get(canonical(d['path'])) == d['sha256'],
                      'global old model seal directly binds ' + key)
        md = _descriptor_json(entry['metadata'], 'old endpoint metadata only')
        c.require(md['passed'] and md['accepted'] and md['scope_id'] == sid,
                  'same accepted old scope and parameter metadata')
        if arm.endswith('_A1'):
            kernel = arm[:-3]
            fp = inv['catalog']['materials'][sid]['parent_fingerprints'][kernel]
            c.require(md['kernel'] == kernel and md['model'] == entry['model']
                      and md['n_loss_temperature'] == .25 and md['other_temperature'] == 1.
                      and md['inference_temperature'] == 1. and md['outer_temperature_prefactor'] is True
                      and md['lambda_W'] == .0025 and md['bias_regularized'] is False
                      and md['row_count'] == 1488 and md['dimensions'] == 167
                      and md['material_fingerprint'] == fp,
                      'unchanged A1 temperature, original material and regularization')
            audit = md['audit']
            _forbidden_zero(md, ('source_query_reads', 'H_reads', 'query_pre_reads',
                                'target_U_training_numeric_reads', 'old_predictions_decoded', 'new_generation'))
            a1_models.setdefault(sid, {})[kernel] = deepcopy(entry)
        else:
            kernel = 'S' if arm == 'S' else arm[:-3]
            c.require(md['arm'] == kernel and md['sha256'] == entry['model']['sha256']
                      and md['lambda_x'] == .0025 and md['t'] == 4. and md['tau'] == 0
                      and md['bias_regularized'] is False,
                      'unchanged old A0/S parameter and objective identity')
            audit = md['risk_audit']
            c.require(audit['row_count'] == (336 if kernel == 'S' else 1488), 'old risk row count')
            _forbidden_zero(md, ('H_reads', 'query_pre_reads', 'source_query_reads',
                                'target_U_training_numeric_reads'))
            if kernel != 'S':
                c.require(md['risk_fingerprint'] == inv['catalog']['materials'][sid]['parent_fingerprints'][kernel],
                          'same old model to actual saved M8 fingerprint bridge')
                old_models.setdefault(sid, {})[kernel] = deepcopy(entry)
        c.require(audit['accepted'] and audit['max_gradient'] <= 1e-5
                  and audit['objective_replay_error'] < 1e-10 and audit['gradient_replay_error'] < 1e-10,
                  'unchanged endpoint numerical acceptance')
        metadata[(sid, arm)] = md
    c.require(all(set(old_models[sid]) == set(a1_models[sid]) == set(ARMS) for sid in ids),
              'complete三核A0/A1 metadata coverage')
    # These exact descriptors were already bound by the prior inventory.  Do
    # not create new whitelists from live payload SHA or retrofit old seals.
    cfg = deepcopy(inv['cfg'])
    for flag in ('actual_H_allowed', 'actual_H_pre_allowed', 'source_query_pre_allowed',
                 'target_U_training_numeric_allowed'):
        c.require(cfg[flag] is False, 'old closed scope ' + flag)
    # Preserve the inherited inventory as provenance, but never carry its old
    # full-training authority forward as this pilot's numerical permission.
    cfg.pop('source_full_authorization', None)
    cfg.update(allowed_training_scope_ids=pilots, full_round_authorized=False,
               source_query_allowed=False, execution_stage='gca1-source-pilot')
    helper = cfg['historical_assets_code']
    c.require(cfg['fixed'].get(canonical(helper['path'])) == helper['sha256'],
              'inherited pure source-reader code descriptor')
    c.checked(c.ROOT / helper['path'], helper['sha256'], 'pure RFD source training helper')
    material_catalog = deepcopy(inv['catalog']['materials'])
    for sid in ids:
        entry = cfg['entries'][sid]
        c.require(entry['level'] == 'source' and entry['native_t'] == 4., 'original source coordinate policy')
        for name in ('core', 'source_post_identity', 'source_pre_identity', 'C_identity', 'P_N'):
            desc = entry[name]
            c.require(cfg['fixed'].get(canonical(desc['path'])) == desc['sha256'],
                      'training descendant already certified in prior inventory')
            if 'metadata_path' in desc:
                c.require(cfg['fixed'].get(canonical(desc['metadata_path'])) == desc['metadata_sha256'],
                          'identity/native original sidecar already certified')
        material = material_catalog[sid]
        seal = _descriptor_json(material['complete'], 'old same-role material receipt metadata')
        c.require(seal['passed'] and seal['role_id'] == sid
                  and seal['files'].get(canonical(material['values']['path'])) == material['values']['sha256']
                  and seal['parent_fingerprints'] == material['parent_fingerprints'],
                  'preserved per-role M8 producer chain; no retroactive global material seal')
    predictions = _direct(complete, BASE / 'predictions-complete.json')
    evaluation = _direct(complete, BASE / 'evaluation/complete.json')
    c.require(predictions['new_prediction_rows'] == 8640 and predictions['labels_read'] is False,
              'historical new predictions sealed without labels')
    certified_prediction_files = {name: digest for name, digest in evaluation['files'].items()
                                  if name.endswith(('.csv', '.parquet', '.json'))}
    c.require(c.rel(BASE / 'evaluation/probability_margin_ledger.csv') in certified_prediction_files,
              'existing complete query probability ledger is a sealed metadata descendant')
    # metadata tuple keys are not JSON-friendly; expose an unambiguous string key.
    model_metadata = {sid + '|' + arm: value for (sid, arm), value in metadata.items()}
    result = dict(passed=True, roles=roles, pilot_roles=[deepcopy(r) for r in roles if r['id'] in pilots],
                  pilot_ids=pilots, allowed_ids=pilots, cfg=cfg, catalog=deepcopy(inv['catalog']),
                  old_models=old_models, A1_models=a1_models, model_metadata=model_metadata,
                  material_catalog=material_catalog, certified_prediction_files=certified_prediction_files,
                  origin=dict(final_review=c.descriptor(BASE / 'final-review-complete.json'),
                              complete=c.descriptor(BASE / 'complete.json'),
                              model_seal=c.descriptor(BASE / 'models-complete.json'),
                              registry=c.descriptor(BASE / 'model-registry.json'),
                              inventory=c.descriptor(BASE / 'inventory.json'),
                              source_scopes=120, old_endpoint_metadata=840,
                              allowed_numeric_training_scopes=12, old_stops_preserved=True,
                              material_global_seal_gap_preserved=True, model_tensor_decodes=0,
                              material_tensor_decodes=0, query_prediction_decodes=0,
                              seconds=time.perf_counter() - started))
    _STAGE = result
    c.event(operation='GCA1_all_metadata_certified', roles=120, endpoint_metadata=840,
            numeric_training_scopes=12, numeric_payload_decodes=0, query_feature_reads=0)
    return result


def _scope(role, stage):
    c.guard()
    c.science_authorized()
    c.require(stage is not None and stage is _STAGE and role['id'] in stage['allowed_ids']
              and stage['cfg']['scope_registry'].get(role['id']) == role
              and role['kind'] == role['level'] == 'source',
              'only exact fixed12 currently authorized training roles')


def _reader(stage):
    global _READER
    if _READER is not None:
        return _READER
    cfg = stage['cfg']
    desc = cfg['historical_assets_code']
    pure = c.load_module('_gca1_certified_pure_source_assets', c.ROOT / desc['path'], desc['sha256'])

    class ClosedReader(pure.TrainingReader):
        def __init__(self):
            self._root = c.ROOT
            self._guard = c.guard
            self._scopes = {r['id']: deepcopy(r) for r in stage['pilot_roles']}
            self._entries = {r['id']: deepcopy(cfg['entries'][r['id']]) for r in stage['pilot_roles']}
            self._fixed = cfg['fixed']
            self._cache = OrderedDict()
            self._hashes = {}
            self._log = self._event

        def _check(self, name, digest):
            canonical(name)
            c.require(self._fixed.get(name) == digest, 'exact certified source-training descendant')
            # The inherited path guard rejects source-query, H and target-U.
            self._path(name)
            return c.checked(c.ROOT / name, digest, 'fixed12 permitted source-training member')

        def _event(self, **event):
            if event.get('operation') == 'RFD1_training_tensor':
                _COUNTS['training_tensor_reads'] += 1
            elif event.get('operation') == 'RFD1_training_identity':
                _COUNTS['training_identity_reads'] += 1
            elif event.get('operation') == 'RFD1_native_M8':
                _COUNTS['native_M8_reads'] += 1
            c.event(**dict(event, GCA1_read_only=True, H_reads=0, query_pre_reads=0,
                           source_query_reads=0, target_U_training_numeric_reads=0))

        def legal_base(self, role):
            _scope(role, stage)
            e = self._entries[role['id']]
            core = self._tensor(e['core'], role)
            mu, scale = core['mu'], core['scale']
            import torch
            c.require(mu.shape == scale.shape == (167,) and mu.is_cuda and scale.is_cuda
                      and mu.dtype == scale.dtype == torch.float64 and bool(torch.isfinite(mu).all())
                      and bool(torch.isfinite(scale).all()) and bool((scale > 0).all()),
                      'unchanged original CUDA64 source coordinates')
            post = self._frame(e['source_post_identity'], role, True)
            pre = self._frame(e['source_pre_identity'], role, True)
            target = self._frame(e['C_identity'], role, True)
            c.require(len(post) == len(pre) == 144 and len(target) == 48, 'source144/C48 identities')
            members = [pure._member(row, i, 'source-post') for i, row in enumerate(post.to_dict('records'))]
            members += [pure._member(row, 144+i, 'plain-CORAL') for i, row in enumerate(post.to_dict('records'))]
            members += [pure._member(row, 288+i, 'target-C') for i, row in enumerate(target.to_dict('records'))]
            strong = pure._with_members(core['datasets']['S'], members)
            pure._quality(strong, 336)
            c.require(torch.equal(strong['y'], torch.tensor([m['class_id'] for m in members], device=mu.device)),
                      'same original real/CORAL/C row-order label identity')
            native = self._native(role, e['P_N'], pre, mu, scale)
            # Only the original P native is read; no G native, RawPre, flow or
            # kernel payload is needed by this diagnostic.
            base = pure._lp(role, strong, native, mu, scale)
            return base, mu, scale

    _READER = ClosedReader()
    return _READER


def _tensor(desc, purpose):
    import torch
    path = c.checked(c.ROOT / canonical(desc['path']), desc['sha256'], purpose)
    c.guard()
    value = torch.load(path, map_location='cuda:0', weights_only=True)
    c.guard()
    return value


def _fingerprint(data):
    value = hashlib.sha256()
    for key in ('x', 'y', 'mass'):
        a = data[key].detach().cpu().contiguous().numpy()
        value.update(key.encode())
        value.update(str((a.shape, str(a.dtype))).encode())
        value.update(a.tobytes())
    value.update(c.data_bytes(dict(tau=0., lambda_x=.0025, bias_regularized=False)))
    return value.hexdigest()


def _member_mask(members):
    c.require(len(members) == 1488, 'complete original risk members')
    mask, parents, slots = [], {}, {}
    for i, row in enumerate(members):
        c.require(row['row_index'] == i, 'same original ordered row identity')
        slot = row['slot_type']
        c.require(slot in ('source-post', 'plain-CORAL', 'native-P', 'target-C'), 'closed old slot kinds')
        slots[slot] = slots.get(slot, 0) + 1
        take = slot == 'native-P'
        mask.append(take)
        if take:
            parents.setdefault(str(row['parent_token']), []).append(int(row['view']))
    c.require(mask == [288 <= i < 1440 for i in range(1488)]
              and slots == {'source-post': 144, 'plain-CORAL': 144, 'native-P': 1152, 'target-C': 48}
              and len(parents) == 144 and all(sorted(v) == list(range(8)) for v in parents.values()),
              'ledger-derived native N1152, original144 complete M8 parents')
    return mask, dict(passed=True, rows=1488, N_rows=1152, parents=144, views=8,
                      member_mask_verified=True, range_equal=True)


def load_role(role, stage=None):
    """Read fixed12 legal training material and three frozen A0 states only."""
    global _LAST
    stage = _STAGE if stage is None else stage
    _scope(role, stage)
    if _LAST is not None and _LAST['role']['id'] == role['id']:
        return _LAST
    import torch
    sid = role['id']
    base, mu, scale = _reader(stage).legal_base(role)
    md = stage['material_catalog'][sid]
    seal = _descriptor_json(md['complete'], 'same original role material producer')
    c.require(seal['role_id'] == sid and seal['files'].get(md['values']['path']) == md['values']['sha256'],
              'same certified saved M8 member')
    values = _tensor(md['values'], 'frozen actual M8 risk arrays')
    _COUNTS['material_tensor_reads'] += 1
    risks = {'K00P': base}
    for arm in ARMS[1:]:
        saved = values[arm]
        c.require(torch.equal(saved['y'], base['y']) and torch.equal(saved['mass'], base['mass'])
                  and torch.equal(saved['x'][:288], base['x'][:288])
                  and torch.equal(saved['x'][1440:], base['x'][1440:]),
                  'only original N values differ; no regenerated real/CORAL/C values')
        risks[arm] = dict(base, x=saved['x'], y=base['y'], mass=base['mass'])
    states, fps = {}, {}
    for arm, data in risks.items():
        c.require(data['x'].shape == (1488, 167) and data['x'].is_cuda
                  and data['x'].dtype == torch.float64 and bool(torch.isfinite(data['x']).all())
                  and data['mass'].dtype == torch.float64 and bool((data['mass'] > 0).all())
                  and abs(float(data['mass'].sum()) - 1.) < 1e-12,
                  'same finite CUDA64 original risk and unrenormalized positive mass')
        c.require(float((torch.nn.functional.one_hot(data['y'], 6).to(data['mass'].dtype).T
                         @ data['mass'] - 1/6).abs().max()) < 1e-12, 'same six equal business masses')
        fingerprint = _fingerprint(data)
        old_md = stage['model_metadata'][sid + '|' + arm + '_A0']
        c.require(fingerprint == old_md['risk_fingerprint'] == md['parent_fingerprints'][arm],
                  'exact same actual x/y/mass original model risk fingerprint')
        fps[arm] = fingerprint
        entry = stage['old_models'][sid][arm]
        state = _tensor(entry['model'], 'frozen accepted source A0 LR parameter')
        _COUNTS['model_tensor_reads'] += 1
        c.require(state['weight'].shape == (6, 167) and state['bias'].shape == (6,)
                  and state['weight'].is_cuda and state['weight'].dtype == torch.float64
                  and state['bias'].is_cuda and state['bias'].dtype == torch.float64
                  and bool(torch.isfinite(state['weight']).all()) and bool(torch.isfinite(state['bias']).all())
                  and torch.equal(state['mu'], mu) and torch.equal(state['scale'], scale),
                  'same original six-class A0 source coordinate and parameter shape')
        states[arm] = state
    mask, audit = _member_mask(base['members'])
    n_mask = torch.tensor(mask, device=mu.device, dtype=torch.bool)
    n_mass = float(base['mass'][n_mask].sum())
    c.require(abs(n_mass - 1/30) < 1e-12, 'same original generated mass1/30')
    audit['N_mass'] = n_mass
    _COUNTS['training_role_reads'] += 1
    result = dict(role=deepcopy(role), risks=risks, states=states, states_A0=states,
                  mu=mu, scale=scale, members=deepcopy(base['members']), n_mask=n_mask,
                  mask=n_mask, mask_audit=audit, risk_fingerprints=fps,
                  provenance=dict(passed=True, original_risks_replayed=True, actual_M8_reused=True,
                                  material=deepcopy(md), models=deepcopy(stage['old_models'][sid]),
                                  material_global_seal_gap_preserved=True,
                                  new_generation=0, new_fits=0, query_feature_reads=0,
                                  A1_parameters_decoded=False),
                  model_metadata={arm:stage['model_metadata'][sid+'|'+arm+'_A0'] for arm in ARMS})
    c.event(operation='GCA1_fixed_source_training_role', scope_id=sid, rows=1488,
            N_rows=1152, N_mass=n_mass, original_risk_fingerprints=fps,
            source_query_reads=0, H_reads=0, query_pre_reads=0,
            target_U_training_numeric_reads=0, new_fits=0, new_generation=0)
    _LAST = result
    return result


def clear_cache():
    global _LAST
    _LAST = None
    if _READER is not None:
        _READER._cache.clear()


def engineering():
    """Pure metadata fixtures: no tensors, native arrays or query payloads."""
    rejected = 0
    for name in ('../escape', '/absolute', 'F:/outside', 'bad\\alias'):
        try:
            canonical(name)
        except RuntimeError:
            rejected += 1
    c.require(rejected == 4, 'noncanonical capability paths rejected')
    members = []
    for slot, count in (('source-post',144), ('plain-CORAL',144), ('native-P',1152), ('target-C',48)):
        for j in range(count):
            members.append(dict(row_index=len(members), slot_type=slot,
                                parent_token='p' + str(j//8), view=j%8))
    _, audit = _member_mask(members)
    wrong = deepcopy(members)
    wrong[0]['slot_type'] = 'native-P'
    try:
        _member_mask(wrong)
    except RuntimeError:
        rejected_slot = True
    else:
        rejected_slot = False
    c.require(rejected_slot, 'wrong native slot cannot silently use hardcoded range')
    return dict(passed=True, synthetic_only=True, no_tensor_decodes=True,
                path_rejections=4, N_member_audit=audit, wrong_slot_rejected=True,
                new_fits=0, new_generation=0, query_feature_reader=False, A1_parameter_reader=False)
