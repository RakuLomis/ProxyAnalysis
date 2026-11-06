"""GCA1 full-source frozen reader, reusing certified pilot algorithms.

The scientific pilot remains the original12 roles.  A private adapter registry
contains120 roles solely because the frozen pilot reader's internal constructor
uses its technical ``pilot_roles`` key as a registry.  Public metadata keeps the
two scopes distinct.  No old controller or training entry point is invoked.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import PurePosixPath
import time

try:
    from . import common as c
except ImportError:
    import common as c

PILOT = c.ROOT / 'outputs/generated-competition-alignment-gca1/run-01'
NLS = c.ROOT / 'outputs/n-slot-loss-smoothing-nls1/run-01/full'
PILOT_FINAL_SHA = 'ea599f079d6aff9ddac4e3b112016267bb07cadd05d5484fc2ad593645501ef2'
ARMS = ('K00P', 'K11P', 'K11Pperm')
_STAGE = None
_INTERNAL = None
_BASE = None
_TRAINING_BARRIER = None
_SCORED = None
_COUNTS = dict(existing_prediction_decodes=0, source_query_post_reads=0,
               source_query_label_reads=0, query_feature_reads=0,
               query_forward_passes=0, query_pre_reads=0, H_reads=0,
               target_U_training_numeric_reads=0, new_fits=0, new_generation=0)


def canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'canonical workspace-relative full-source capability')
    path = PurePosixPath(name)
    c.require(not path.is_absolute() and path.as_posix() == name
              and all(part not in ('.', '..') for part in path.parts), 'no capability path aliases')
    return name


def _receipt(path, digest=None):
    if digest is not None:
        c.checked(path, digest, 'certified completed source producer')
    return c.verify_receipt(path)


def _direct(parent, path, purpose='certified direct metadata member'):
    name = canonical(c.rel(path))
    c.require(name in parent['files'], 'direct producer membership ' + name)
    return c.auth_json(path, parent['files'][name], purpose)


def _json(desc, purpose):
    return c.auth_json(c.ROOT / canonical(desc['path']), desc['sha256'], purpose)


def _authority(ids=None):
    value = c.science_authorized()
    c.require(value.get('scope') == 'source120-frozen-full'
              and value.get('source_tasks') == 120 and value.get('full_round_authorized') is True
              and value.get('new_fits') == value.get('new_generation') == 0,
              'new independent source120 frozen-full authority')
    c.require(c.OUT.absolute() == (PILOT / 'full').absolute(), 'new full namespace only')
    for key in ('actual_H_allowed', 'actual_H_pre_allowed', 'source_query_pre_allowed',
                'target_U_training_numeric_allowed'):
        c.require(value.get(key) is False, 'closed full-source capability ' + key)
    if ids is not None:
        c.require(len(ids) == len(set(ids)) == 120, 'exact120 certified original source IDs')
        # The immutable source120 contract authorizes the previously sealed
        # registry as a whole; do not fabricate a duplicate ID whitelist.
        if 'allowed_source_training_ids' in value:
            c.require(set(value['allowed_source_training_ids']) == set(ids)
                      and len(value['allowed_source_training_ids']) == 120,
                      'optional explicit source IDs agree with the certified registry')
    return value


def stage():
    """Reuse sealed all120 metadata and independently certify twelve reuses."""
    global _STAGE, _INTERNAL, _BASE
    c.guard()
    started = time.perf_counter()
    _authority()
    final = _receipt(PILOT / 'pilot-final-review-complete.json', PILOT_FINAL_SHA)
    c.require(final['passed'] and final['pilot_completed'] and final['accepted_roles'] == 12
              and final['source_query_decoded'] is False and final['full_round_authorized'] is False,
              'original completed pilot remains a pilot, no retroactive full authority')
    pilot = _direct(final, PILOT / 'pilot-complete.json')
    _receipt(PILOT / 'pilot-complete.json')
    c.require(pilot['passed'] and pilot['pilot_only'] and pilot['fixed12_completed']
              and pilot['new_fits'] == pilot['query_reads'] == 0,
              'accepted original training-only frozen pilot')
    inventory = _direct(pilot, PILOT / 'pilot-inventory.json')
    summary = _direct(pilot, PILOT / 'pilot-summary.json')
    execution = _direct(pilot, PILOT / 'execution.json')
    c.require(summary['passed'] and summary['fixed12_completed'] and len(summary['records']) == 12
              and summary['new_fits'] == summary['new_generation'] == summary['query_forward_passes'] == 0
              and summary['source_query_reads'] == 0, 'twelve completed compatible pilot scopes')
    independent = _direct(final, PILOT / 'independent-verification-complete.json')
    _receipt(PILOT / 'independent-verification-complete.json')
    c.require(independent['passed'] and independent['independent_verification'] is True,
              'pilot independently verified before full reuse')
    roles = deepcopy(inventory['roles'])
    ids = [role['id'] for role in roles]
    pilots = list(inventory['pilot_ids'])
    c.require(len(ids) == len(set(ids)) == 120 and len(pilots) == len(set(pilots)) == 12
              and pilots == [r['id'] for r in roles if r['outer'] == 0 and r['inner_index'] == 1],
              'same source120 and exact original12 scientific pilot roles')
    _authority(ids)
    cfg = deepcopy(inventory['cfg'])
    for role in roles:
        c.require(role['level'] == role['kind'] == 'source' and cfg['scope_registry'][role['id']] == role
                  and len(role['sources']) == 2 and len(role['train_contents']) == 18
                  and len(role['C_contents']) == 12 and len(role['validation_contents']) == 6
                  and not set(role['train_contents']) & set(role['validation_contents']),
                  'unchanged source144/C48/query24 scope metadata')
    # Reauthenticate the prior source model metadata, not live self-authored
    # whitelists.  verify_receipt may hash opaque parameters; it never decodes.
    origin = inventory['origin']
    nls_complete = _json(origin['complete'], 'prior NLS1 completed source root')
    c.require(nls_complete['passed'] and nls_complete['source_full_experiment_completed']
              and nls_complete['actual_H_completed'] is False, 'prior source-only completion')
    nls_models = _json(origin['model_seal'], 'prior all840 model reference seal')
    c.require(nls_complete['files'].get(origin['model_seal']['path']) == origin['model_seal']['sha256'],
              'prior complete directly binds all-model seal')
    registry = _json(origin['registry'], 'prior source endpoint registry')
    c.require(nls_models['files'].get(origin['registry']['path']) == origin['registry']['sha256']
              and nls_models['source_only'] and nls_models['logical_endpoints'] == 840,
              'prior global parameter seal directly binds endpoint registry')
    expected = {(sid, arm) for sid in ids for arm in
                ('K00P_A0', 'K11P_A0', 'K11Pperm_A0', 'K00P_A1', 'K11P_A1', 'K11Pperm_A1', 'S')}
    c.require(len(registry['endpoints']) == 840
              and {(e['scope_id'], e['arm']) for e in registry['endpoints']} == expected,
              'all original840 source metadata endpoints, no selected subset')
    for entry in registry['endpoints']:
        c.guard()
        for key in ('model', 'metadata'):
            desc = entry[key]
            c.require(nls_models['files'].get(canonical(desc['path'])) == desc['sha256'],
                      'registered direct parameter and sidecar member')
        md = _json(entry['metadata'], 'unchanged accepted A0/A1/S metadata')
        c.require(md == inventory['model_metadata'][entry['scope_id'] + '|' + entry['arm']],
                  'exact previously authenticated model metadata reuse')
    for sid in ids:
        material = inventory['material_catalog'][sid]
        complete = _json(material['complete'], 'old per-role actual M8 completion metadata')
        c.require(complete['passed'] and complete['role_id'] == sid
                  and complete['parent_fingerprints'] == material['parent_fingerprints']
                  and complete['files'].get(canonical(material['values']['path'])) == material['values']['sha256'],
                  'same actual saved M8 producer and old risk-fingerprint bridge')
    reuse = []
    for record in summary['records']:
        c.guard()
        desc = record['complete']
        c.require(pilot['files'].get(canonical(desc['path'])) == desc['sha256'], 'pilot directly binds reused role completion')
        seal = _receipt(c.ROOT / desc['path'], desc['sha256'])
        sid = record['role_id']
        c.require(sid in pilots and seal['role_id'] == sid and seal['passed']
                  and seal['rows'] == 5760 and seal['parents'] == 720 and seal['pairs'] == 450
                  and seal['new_fits'] == seal['query_reads'] == 0,
                  'same qualified pilot role and diagnostic record counts')
        rs = _direct(seal, (c.ROOT / desc['path']).parent / 'summary.json')
        c.require(rs['provenance']['original_risks_replayed'] and rs['provenance']['actual_M8_reused']
                  and rs['provenance']['material_global_seal_gap_preserved'] is True
                  and rs['forward_calls'] == 5 and rs['query_forwards'] == rs['new_fits'] == rs['new_generation'] == 0,
                  'unchanged frozen five-combination method and preserved audit gap')
        for arm in ARMS:
            c.require(rs['risk_fingerprints'][arm] == inventory['model_metadata'][sid+'|'+arm+'_A0']['risk_fingerprint'],
                      'reused diagnostics bind the same original model risk')
        reuse.append(dict(role_id=sid, complete=deepcopy(desc), rows=5760, parents=720,
                          pairs=450, reused_pilot=True))
    c.require({r['role_id'] for r in reuse} == set(pilots), 'all original12 reuses, no duplication')
    frozen_path = c.ROOT / execution['snapshot'] / 'assets.py'
    _BASE = c.load_module('_gca1_full_frozen_pilot_assets', frozen_path, execution['files']['assets.py'])
    cfg.update(allowed_training_scope_ids=ids, full_round_authorized=True,
               source_query_allowed=False, execution_stage='gca1-source120-frozen-full')
    result = deepcopy(inventory)
    result.update(passed=True, roles=roles,
                  pilot_roles=[deepcopy(r) for r in roles if r['id'] in pilots], pilot_ids=pilots,
                  allowed_ids=ids, numeric_roles=roles, cfg=cfg,
                  reuse_records=reuse, reuse_role_records=reuse, reused_role_records=reuse)
    # This adapter key is an implementation registry, not a redefinition of the
    # scientific pilot.  Public result.pilot_roles above always remains twelve.
    _INTERNAL = dict(result, pilot_roles=roles)
    _BASE._STAGE = _INTERNAL
    _BASE._READER = None
    _BASE._LAST = None
    nls_eval = _direct(nls_complete, NLS / 'evaluation/complete.json')
    scored_inputs = _direct(nls_eval, NLS / 'evaluation/scored-inputs-complete.json')
    score_path = NLS / 'evaluation/scored-predictions.parquet'
    score_name = canonical(c.rel(score_path))
    c.require(scored_inputs['passed'] and scored_inputs['source_only'] and scored_inputs['rows'] == 20160
              and score_name in scored_inputs['files'], 'exact original source-only20160 scored predictions')
    result['scored_prediction'] = dict(path=score_name, sha256=scored_inputs['files'][score_name])
    result['scored_inputs_complete'] = dict(path=c.rel(NLS/'evaluation/scored-inputs-complete.json'),
                                           sha256=nls_eval['files'][c.rel(NLS/'evaluation/scored-inputs-complete.json')])
    result['origin'] = dict(pilot_final=c.descriptor(PILOT/'pilot-final-review-complete.json'),
                           pilot_complete=c.descriptor(PILOT/'pilot-complete.json'),
                           pilot_inventory=c.descriptor(PILOT/'pilot-inventory.json'),
                           frozen_assets=dict(path=c.rel(frozen_path), sha256=execution['files']['assets.py']),
                           source_scopes=120, original_pilot_scopes=12, reused_roles=12, new_roles=108,
                           endpoint_metadata=840, model_tensor_decodes=0, material_tensor_decodes=0,
                           scored_prediction_decodes=0, original_stops_preserved=True,
                           material_global_seal_gap_preserved=True,
                           internal_reader_key_is_registry_not_scientific_pilot=True,
                           seconds=time.perf_counter()-started)
    _STAGE = result
    c.event(operation='GCA1_full_metadata_and_reuse', source_scopes=120, original_pilot=12,
            reused_roles=12, new_roles=108, model_tensor_decodes=0, scored_prediction_decodes=0)
    return result


def load_role(role, stage=None):
    stage = _STAGE if stage is None else stage
    c.guard()
    c.require(stage is _STAGE and stage is not None and _INTERNAL is not None
              and role['id'] in stage['allowed_ids'] and stage['cfg']['scope_registry'][role['id']] == role,
              'only exact newly authorized source120 training role')
    _authority(stage['allowed_ids'])
    return _BASE.load_role(role, _INTERNAL)


def clear_cache():
    if _BASE is not None:
        _BASE.clear_cache()


def access_snapshot():
    base = {} if _BASE is None else _BASE.access_snapshot()
    return dict(base, **deepcopy(_COUNTS))


def certified_scored_frame(stage, training_complete_descriptor):
    """Decode old source logits/truth only after all120 training scopes seal."""
    global _TRAINING_BARRIER, _SCORED
    c.guard()
    c.require(stage is _STAGE and stage is not None, 'same certified full metadata inventory')
    _authority(stage['allowed_ids'])
    desc = training_complete_descriptor
    path = c.OUT / 'training-complete.json'
    c.require(isinstance(desc, dict) and canonical(desc['path']) == c.rel(path),
              'exact current full all-training barrier')
    c.checked(path, desc['sha256'], 'global full training-only diagnostic barrier')
    if _TRAINING_BARRIER is None:
        seal = _receipt(path, desc['sha256'])
        c.require(seal['passed'] and seal['source_roles'] == seal['role_records'] == 120
                  and seal['reused_pilot'] == 12 and seal['new_roles'] == 108
                  and seal['query_prediction_decodes'] == seal['new_fits'] == 0,
                  'all120 source training diagnostics sealed before old query decode')
        registry = _direct(seal, c.OUT / 'training-registry.json')
        records = registry['records']
        c.require(registry['passed'] and len(records) == 120
                  and {r['role_id'] for r in records} == set(stage['allowed_ids'])
                  and sum(bool(r['reused_pilot']) for r in records) == 12,
                  'complete120 new/reused role registry before source query')
        for record in records:
            d = record['complete']
            c.require(seal['files'].get(canonical(d['path'])) == d['sha256'],
                      'global all-training barrier directly binds each role completion')
            old = _receipt(c.ROOT / d['path'], d['sha256'])
            c.require(old['passed'] and old['role_id'] == record['role_id']
                      and old['rows'] == record['rows'] == 5760
                      and old['parents'] == record['parents'] == 720
                      and old['pairs'] == record['pairs'] == 450
                      and old['query_reads'] == old['new_fits'] == 0,
                      'each original120 role completed the identical training-only diagnostic')
        _TRAINING_BARRIER = deepcopy(desc)
    else:
        c.require(_TRAINING_BARRIER == desc, 'same immutable all120 training barrier')
    if _SCORED is None:
        import pyarrow.dataset as ds
        d = stage['scored_prediction']
        p = c.checked(c.ROOT/canonical(d['path']), d['sha256'], 'original sealed20160 source logits and truth')
        # Explicit projection prevents any feature/parameter columns entering
        # this reader, even if a future file schema were accidentally widened.
        columns = ['scope_id', 'arm', 'visit_id', 'content_id', 'label_id', 'protocol', 'is_U', 'true_class',
                   'prediction', 'CE', 'Brier', 'correct', 'confidence', 'true_probability', 'true_margin', 'competitor']
        columns += ['logit_'+str(j) for j in range(6)] + ['prob_'+str(j) for j in range(6)]
        frame = ds.dataset(str(p), format='parquet').to_table(columns=columns).to_pandas()
        c.require(len(frame) == 20160 and frame.scope_id.nunique() == 120
                  and set(frame.scope_id) == set(stage['allowed_ids'])
                  and set(frame.arm) == {'K00P_A0','K11P_A0','K11Pperm_A0','K00P_A1','K11P_A1','K11Pperm_A1','S'}
                  and not frame.duplicated(['scope_id','arm','visit_id']).any()
                  and frame.groupby(['scope_id','arm'], observed=True).size().eq(24).all(),
                  'exact same source20160 scored predictions, no new model inference')
        c.require(frame.content_id.nunique() == 18 and frame.visit_id.nunique() == 288,
                  'original18 query contents and288 visits, not independent role events')
        for sid, part in frame.groupby('scope_id', sort=False, observed=True):
            role = stage['cfg']['scope_registry'][sid]
            c.require(set(part.content_id) == set(role['validation_contents'])
                      and not set(part.content_id) & set(role['train_contents'])
                      and set(part.protocol) == {role['query_deployment']},
                      'same whole held contents and actual query deployment')
        _COUNTS['existing_prediction_decodes'] += 1
        _SCORED = frame
        c.event(operation='GCA1_full_existing_scored_decode', path=d['path'], sha256=d['sha256'],
                rows=20160, source_roles=120, all_training_barrier=desc,
                query_feature_reads=0, query_forward_passes=0, H_reads=0,
                query_pre_reads=0, target_U_training_numeric_reads=0, new_fits=0, new_generation=0)
    return _SCORED.copy()


def engineering():
    rejected = 0
    for value in ('../escape', '/absolute', 'F:/outside', 'bad\\alias'):
        try:
            canonical(value)
        except RuntimeError:
            rejected += 1
    c.require(rejected == 4, 'full-source capability path rejections')
    return dict(passed=True, synthetic_only=True, path_rejections=4,
                numerical_scope=120, original_scientific_pilot=12,
                query_features_reader=False, existing_scored_requires_all120_training=True,
                new_fits=0, new_generation=0, query_forward_passes=0)
