"""Read-only ER4 endpoint reuse proofs; no native import or tensor loading.

The independent stdlib preverification authenticates the complete old seal.
This module checks the saved numerical/material receipts, not a new solve or
an independent replay of the original training matrices.  Every old stop and
historical audit limitation remains valid.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math


OLD_REL = 'outputs/task-risk-consistency-control-20261022/engineering-repair-04'
OLD_SEAL = '444d343a37f8ca1807792e1c710e149775f7ceaf4a889b4da70d97b53dd40bec'
SLOTS = ['source-real', 'source-CORAL', 'source-generated', 'C-real']
MASSES = [1/3, .3, 1/30, 1/3]


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _near(c, values, expected, tolerance=1e-12):
    c.require(len(values) == len(expected) and all(_finite(a) and abs(a-b) < tolerance
              for a, b in zip(values, expected)), 'ER4 reuse weight/count policy mismatch')


def _hash_json(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def _proof(c, proof, r, fold, K, candidate_id, repeat):
    expected = dict(role_id=r['id'], kind=r['kind'], fold=fold, K=K,
                    candidate_id=candidate_id, repeat=repeat, t=4.,
                    dimensions=167, device='cuda:0', dtype='float64',
                    solver='CC1-same-target-NR2', arm='TRC1-student', accepted=True)
    c.require(all(proof.get(k) == v for k, v in expected.items()),
              'ER4 accepted solver identity/policy changed')
    for key, gate in [('max_gradient', 1e-5), ('objective_replay_error', 1e-10),
                      ('gradient_replay_error', 1e-10)]:
        c.require(_finite(proof.get(key)) and 0 <= proof[key] <= gate,
                  'ER4 saved solver fails unchanged original acceptance: '+key)
    c.require(_finite(proof.get('objective')) and _finite(proof.get('seconds'))
              and proof['seconds'] >= 0 and 0 <= proof['newton_updates'] <= 32,
              'ER4 saved original objective/solver cost malformed')
    # These are recorded backend limits, not a new numerical qualification.
    exit_info = proof['lbfgs_exit']
    c.require(exit_info['max_iter'] == 4000 and exit_info['max_eval'] == 20000,
              'ER4 LBFGS declared limits changed')


def _scope(c, scope, stats, slotstats, r, fold):
    f = r['C_folds'][fold]
    held = sorted(f['held_contents'])
    train = sorted(set(r['train_contents'])-set(held))
    Ctrain = sorted(f['train_contents'])
    source_n, Cn, n0, nc0 = (120, 36, 144, 48) if r['kind'] == 'source' else (240, 48, 288, 64)
    expected = dict(version='TRC1-global-C-fold-matched-small-v1', role_id=r['id'],
        kind=r['kind'], fold_index=fold, held_contents=held, source_contents=train,
        C_train_contents=Ctrain, source_deployments=sorted(r['sources']),
        C_deployment=r['target'], original_source_visits=n0, original_C_visits=nc0,
        retained_source_visits=source_n, retained_C_visits=Cn,
        held_metadata_rows=4*len(held), global_content_exclusion=True,
        query_numeric_reads=0, held_numeric_reads=0, target_U_training_numeric_reads=0,
        preprocessing='remaining real source-post + remaining C-post, population std',
        constant_scale_rule='std<=1e-12 -> 1', CORAL_ridge=1., t=4.,
        regularization=.0025, old_full_role_coordinates_reused=False)
    c.require(all(scope.get(k) == v for k, v in expected.items()),
              'ER4 fold/material coordinate or membership policy mismatch')
    no_fingerprint = {k: v for k, v in scope.items() if k != 'fingerprint'}
    c.require(scope['fingerprint'] == _hash_json(no_fingerprint),
              'ER4 scope fingerprint does not match its sealed fields')
    for key in ['source_post_metadata_sha256', 'source_pre_metadata_sha256',
                'source_pre_flow_metadata_sha256', 'source_pre_flow_consumed_sha256',
                'C_train_metadata_sha256', 'held_metadata_sha256', 'mu_sha256', 'scale_sha256']:
        c.require(isinstance(scope.get(key), str) and len(scope[key]) == 64,
                  'ER4 original metadata/coordinate fingerprint missing: '+key)
    counts = scope['source_counts']
    c.require(sum(v['visits'] for v in counts) == source_n and
              {v['protocol'] for v in counts} == set(r['sources']) and
              all(v['visits'] > 0 and v['visits'] % 4 == 0 for v in counts),
              'ER4 original source four-repeat composition mismatch')
    for protocol in r['sources']:
        c.require({v['label_id'] for v in counts if v['protocol'] == protocol} == set(c.LABELS),
                  'ER4 original source six-class support mismatch')
    Ccounts = scope['C_counts']
    c.require(sum(v['visits'] for v in Ccounts) == Cn and
              {v['protocol'] for v in Ccounts} == {r['target']} and
              {v['label_id'] for v in Ccounts} == {c.LABELS[i] for i in range(6) if i not in r['missing']},
              'ER4 original C labels/deployment mismatch')
    rows = source_n*10+Cn
    expected_stats = dict(rows=rows, M=8, beta=.1, t=4., real_source_visits=source_n,
                          C_visits=Cn, slot_names=SLOTS, slot_rows=[source_n, source_n, 8*source_n, Cn])
    for current in [stats, slotstats]:
        c.require(all(current.get(k) == v for k, v in expected_stats.items()),
                  'ER4 original small-slot statistics mismatch')
        _near(c, current['slot_masses'], MASSES)
        _near(c, current['class_masses'], [1/6]*6)
    _near(c, slotstats['observed_slot_masses'], MASSES)
    _near(c, slotstats['observed_class_masses'], [1/6]*6)
    return rows, source_n, Cn


def _journal_barriers(c, old, keys, fit_records):
    """Replay only old saved event ordering, not old held numeric payloads."""
    path = old/'audits/execution-boundaries.jsonl'
    c.require(c.rel(path) in c._ASSETS, 'ER4 order journal lacks inherited hash authority')
    c.checked(path, c._ASSETS[c.rel(path)], 'ER4-reused-held-barrier-order-proof')
    states = {key: dict(fits=[], seals=[], held=False) for key in keys}
    with path.open('r', encoding='utf-8') as stream:
        for line in stream:
            c.guard()
            event = json.loads(line)
            if event.get('event') == 'fit_completed':
                key = (event['role_id'], event['fold'], event['K'])
                if key in states:
                    c.require(not states[key]['held'], 'ER4 old fit happened after held release')
                    fit_id = event['fit_id']
                    c.require(0 <= fit_id < len(fit_records) and
                              fit_records[fit_id]['optimizer'] == event['optimizer'],
                              'ER4 saved fit journal and accepted record disagree')
                    states[key]['fits'].append(fit_id)
            if event.get('event') != 'access_event' or not isinstance(event.get('active_scope'), dict):
                continue
            active = event['active_scope']
            key = (active['role_id'], active['fold'], active['K'])
            if key not in states:
                continue
            state = states[key]
            if event.get('purpose') == 'new-candidate-model-seal':
                c.require(not active['released'] and not state['held'] and len(state['fits']) == 4,
                          'ER4 original seal did not follow four accepted fits')
                state['seals'].append(event['path'])
            elif event.get('purpose') == 'held-C-risk':
                c.require(active['released'] and len(state['fits']) == 4 and len(set(state['seals'])) == 3,
                          'ER4 original held risk lacks prior model seal barrier')
                c.require(not state['held'], 'ER4 old held C risk unexpectedly reopened')
                state['held'] = True
    c.require(all(v['held'] and len(v['fits']) == 4 for v in states.values()),
              'ER4 original held order proof incomplete')
    return dict(passed=True, scopes=len(states), record_source=c.rel(path),
                fits_before_main_model_seals=True, main_model_seals_before_held=True,
                old_access_audit_limitations_not_retroactively_repaired=True)


def restore_reuse(c):
    """Authenticate and register exactly44 old fold receipts/176 accepted fits.

    Returns a dict with receipts, counts, inventory_result and old_p0_seconds.
    Metadata and old input bytes are read-only. Tensor deserialization is never
    used; the original SHA-verified payloads remain at their immutable paths.
    """
    c.require(c._PHASE == 'P0' and c._ACTIVE is None and not c._FIT_RECORDS
              and not c._SCOPE_STATES, 'ER4 reuse must precede any new fitting')
    reg = c.read_json(c.OUT/'supervision/registration.json')
    seal_path = c.OUT/'preverification/seal.json'
    c.checked(seal_path, reg['preverification_seal_sha256'], 'parent-authenticated-preverification-seal')
    preseal = c._json(seal_path)
    c.require(preseal.get('passed') is True, 'Independent ER4 preverification seal not accepted')
    for name in ['verification.json', 'reuse-manifest.json']:
        path = c.OUT/'preverification'/name
        c.require(c.rel(path) in preseal['files'], 'Preverification output not sealed: '+name)
        c.checked(path, preseal['files'][c.rel(path)], 'preverified-ER4-reuse-control')
    verification = c.read_json(c.OUT/'preverification/verification.json')
    manifest = c.read_json(c.OUT/'preverification/reuse-manifest.json')
    coverage = manifest['coverage']
    c.require(verification.get('passed') is True and manifest.get('passed') is True and
              manifest['old_output_root'] == OLD_REL and
              manifest['old_artifact_seal_sha256'] == OLD_SEAL and
              all(coverage.get(k) == v for k, v in dict(completed_receipts=44,
                  accepted_fits=176, P0_pool_checks=720, remaining_receipts=20,
                  remaining_fits=80, normalized_repeat_complete=False, P2_complete=False).items()),
              'Independent old seal coverage/root mismatch')
    c._register(manifest['files'])
    old = c.ROOT/OLD_REL
    old_contract = c.read_json(old/'manifests/contract.json')
    scientific = ['roles', 'source_tasks', 'candidates', 'pilot_candidate_ids', 't', 'M',
        'seed', 'beta', 'sample_mass', 'source_cloud_key', 'source_cloud_purpose', 'rho',
        'normalization_floor', 'tie', 'repeat_score_gate', 'pilot_fit_max',
        'original_gradient_max', 'objective_replay_tolerance', 'gradient_replay_tolerance',
        'parent_contract_sha256']
    c.require(all(old_contract[k] == c.contract()[k] for k in scientific),
              'ER4 science/data/acceptance contract is not compatible')
    # Original authenticated consumed source dependencies must still match.
    access = c.read_json(old/'audits/access-events.json')
    dependencies = {name: value for name, value in access['files'].items()
                    if not (c.ROOT/name).resolve().is_relative_to(old)}
    c._register(dependencies)
    for name, digest in sorted(dependencies.items()):
        c.checked(c.ROOT/name, digest, 'ER4-reuse-consumed-input-current-byte-revalidation')
    inventory = c.read_json(old/'P0/inventory.json')
    P0 = c.read_json(old/'P0/complete.json')
    counts = inventory['counts']
    c.require(inventory['passed'] and P0['passed'] and P0['counts'] == counts and
              counts['pool_checks'] == 720 and counts['fold_pools'] == 576 and
              counts['full_C_pools'] == 144 and counts['scopes'] == 72,
              'ER4 complete P0 proof/counts mismatch')
    pilots = c.read_json(old/'P0/pilot-scopes.json')
    c.require(pilots['passed'] and not pilots['business_score_gate'] and
              not pilots['source_query_used_for_selection'], 'ER4 engineering scope selection changed')
    all_roles = {r['id']: r for r in c.contract()['source_tasks']+c.contract()['roles']}
    ordered_pilots = pilots['source_tasks']+pilots['roles']
    c.require(len(ordered_pilots) == 8 and all(all_roles[r['id']] == r for r in ordered_pilots),
              'ER4 fixed pilot role objects not compatible')
    expected_keys = [(r['id'], f, K) for r in ordered_pilots for f in range(4) for K in ['P', 'G']]
    receipts = c.read_json(old/'P1/receipts.json')
    records = c.read_json(old/'closeout/fit-records.json')['records']
    c.require(len(receipts) == 44 and len(records) == 176 and
              [(v['role_id'], v['fold'], v['K']) for v in receipts] == expected_keys[:44] and
              [v['fit_id'] for v in records] == list(range(176)),
              'ER4 exact completed prefix or fit identity mismatch')
    by_fit = {(v['role_id'], v['fold'], v['K'], v['candidate_id'], v['repeat']): v for v in records}
    c.require(len(by_fit) == 176, 'ER4 duplicated fit identity')
    rows = []
    for receipt in receipts:
        c.guard()
        rid, fold, K = receipt['role_id'], receipt['fold'], receipt['K']
        r = all_roles[rid]
        directory = old/'P1/tasks'/rid/K/f'fold-{fold}'
        saved_receipt = c.read_json(directory/'engineering-receipt.json')
        c.require(saved_receipt == receipt and receipt['passed'] and receipt['physical_fits'] == 4
                  and receipt['main_candidates'] == 3 and receipt['independent_zero_repeats'] == 1
                  and receipt['selected_delta'] is None and receipt['query_reads'] == receipt['H_reads'] == 0
                  and not receipt['held_before_model_seal'] and not receipt['G_target_identity_bridge']
                  and not receipt['anonymous_constant_added_to_M'] and receipt['fixed_zero_teacher']
                  and receipt['frozen_batch_serial_max_error'] <= 1e-10,
                  'ER4 receipt acceptance/barrier mismatch')
        scope = c.read_json(directory/'scope.json')
        stats = c.read_json(directory/'smallstats.json')
        slotstats = c.read_json(directory/'slot-smallstats.json')
        nrows, source_n, Cn = _scope(c, scope, stats, slotstats, r, fold)
        c.require(receipt['source_rows'] == nrows and receipt['source_parents'] == source_n
                  and receipt['source_connections'] == scope['retained_source_flow_rows']
                  and receipt['held_contents'] == len(r['C_folds'][fold]['held_contents'])
                  and receipt['held_visits'] == 4*receipt['held_contents'],
                  'ER4 receipt/material counts mismatch')
        key = 'TRC1-fold-v1|'+rid+'|fold='+str(fold)
        cloud = c.read_json(directory/'source-cloud-audits.json')
        c.require(receipt['source_cloud_key'] == cloud['key'] == key and
                  receipt['source_cloud_purpose'] == cloud['purpose'] == 'classification-train' and
                  len(cloud['ordered_visits']) == source_n and
                  len({v['local_visit'] for v in cloud['ordered_visits']}) == source_n,
                  'ER4 source cloud key/parent coverage mismatch')
        for index, visit in enumerate(cloud['ordered_visits']):
            c.require(visit['parent_order'] == index and visit['key'] == key and
                      visit['purpose'] == 'classification-train' and visit['views'] == 8 and
                      visit['zero_replay']['passed'] and visit['audit']['M'] == 8 and
                      visit['audit']['seed'] == c.SEED and
                      visit['audit']['shared_query_input'] == 'pre-only',
                      'ER4 source cloud M8/sampler/source-only policy mismatch')
        material = c.read_json(directory/'material-manifest.json')
        c.require(material['role_id'] == rid and material['fold'] == fold and material['K'] == K
                  and material['all_main_candidates_share_zero_row_fingerprint']
                  and material['independent_repeat_reuses_zero_material_not_model'],
                  'ER4 original material manifest identity mismatch')
        for item in material['files']:
            c.require(c._ASSETS.get(item['path']) == item['sha256'],
                      'ER4 material hash not in authenticated preverification')
        main = receipt['main_records']
        c.require([v['candidate_id'] for v in main] == [0, 1, 2], 'ER4 primary candidate order changed')
        zero_row = main[0]['row_fingerprint']
        for model in main+[receipt['repeat_record']]:
            i, repeat = model['candidate_id'], model['repeat']
            c.require(i in [0, 1, 2] and (not repeat or i == 0), 'ER4 unexpected repeat candidate')
            fit = by_fit[(rid, fold, K, i, repeat)]
            meta = c.read_json(c.ROOT/model['sidecar'])
            proof = model['optimizer']
            _proof(c, proof, r, fold, K, i, repeat)
            c.require(fit['state'] == 'accepted' and fit['rows'] == nrows and fit['t'] == 4.
                      and fit['optimizer'] == proof == meta['optimizer'] and
                      fit['training_fingerprint'] == meta['training_fingerprint'] == model['training_fingerprint']
                      and meta['row_fingerprint'] == model['row_fingerprint'] == zero_row and
                      meta['role_id'] == rid and meta['fold'] == fold and meta['K'] == K and
                      meta['candidate_id'] == i and meta['repeat'] == repeat and
                      meta['delta'] == model['delta'] == c.contract()['candidates'][i]['delta'] and
                      not meta['held_used_for_fit'] and meta['t'] == 4. and meta['source_training_key'] == key
                      and meta['sha256'] == model['sha256'] == c._ASSETS.get(model['path']),
                      'ER4 accepted endpoint/scales/material fingerprints disagree')
            materials = c.read_json(directory/f'candidate-{i}-materials.json')
            provenance = materials['provenance']
            c.require(materials['training_fingerprint'] == meta['training_fingerprint'] and
                      materials['row_fingerprint'] == zero_row and materials['row_metadata_identical_to_zero'] and
                      provenance['global_scope_fingerprint'] == scope['fingerprint'] and
                      provenance['training_fingerprint'] == meta['training_fingerprint'] and
                      provenance['row_fingerprint'] == zero_row and provenance['relation'] == K and
                      provenance['t'] == 4. and provenance['M'] == 8 and provenance['beta'] == .1 and
                      provenance['held_numeric_reads'] == provenance['source_query_reads'] ==
                      provenance['H_reads'] == provenance['target_U_training_numeric_reads'] == 0,
                      'ER4 original candidate provenance mismatch')
        barrier = c.read_json(old/'pilot/held-barriers'/rid/f'fold-{fold}'/K/'complete.json')
        c.require(barrier['passed'] and barrier['models_before_held'] and barrier['role_id'] == rid
                  and barrier['fold'] == fold and barrier['K'] == K and
                  barrier['files'] == {v['path']: v['sha256'] for v in main},
                  'ER4 held release barrier receipt mismatch')
        c.require([v['candidate_id'] for v in receipt['scores']] == [0, 1, 2] and
                  all(v['held_label_usage'] == 'CE only after fold models seal' and
                      v['M_teacher_frozen_candidate_id'] == 0 and v['M'] == 8 and
                      not v['target_U_training_scored'] and
                      v['exact_target_bridge'] == (K == 'P') and
                      v['target_mode'] == ('same-visit' if K == 'P' else 'anonymous-content-mean') and
                      not v['anonymous_constant_in_normalizer'] and
                      not v['anonymous_constant_in_selection']
                      for v in receipt['scores']),
                  'ER4 saved held scoring target/label usage mismatch')
        rows.append(dict(role_id=rid, fold=fold, K=K, accepted_fits=4,
            source_rows=nrows, source_parents=source_n, C_train_visits=Cn,
            training_fingerprints=[v['training_fingerprint'] for v in main],
            row_fingerprint=zero_row, scope_fingerprint=scope['fingerprint'],
            mu_sha256=scope['mu_sha256'], scale_sha256=scope['scale_sha256'],
            numerical_proofs_accepted=True, old_models_deserialized=False,
            original_matrix_recomputed=False))
    order = _journal_barriers(c, old, expected_keys[:44], records)
    # Restore lifecycle evidence only after every compatibility check succeeds.
    c._FIT_RECORDS.extend(dict(deepcopy(v), origin='authenticated-ER4-reuse',
        origin_root=OLD_REL, original_fit_id=v['fit_id'], refitted_in_this_continuation=False)
        for v in records)
    for rid, fold, K in expected_keys[:44]:
        c._SCOPE_STATES[(rid, fold, K)] = dict(role_id=rid, fold=fold, K=K, released=True,
            origin='authenticated-ER4-reuse')
    c._ACTIVE = None
    result = dict(passed=True, reused_receipts=44, reused_accepted_fits=176,
        new_fits_during_reuse=0, remaining_receipts=20, remaining_fits=80,
        P0_pool_checks_reused=720, P0_pool_tensors_reloaded=0,
        current_dependency_files_revalidated=len(dependencies), scope_checks=rows,
        held_barrier_order=order, old_H_U_query_payloads_read=0,
        old_model_tensor_deserializations=0, original_matrix_recomputations=0,
        restore_not_a_new_numerical_replay=True, original_stops_unchanged=True,
        historical_access_audit_gap_preserved=True)
    c.write(c.OUT/'reuse/compatibility-verification.json', result)
    c.write(c.OUT/'reuse/old-receipts.json', receipts)
    c.write(c.OUT/'audits/fit-events.json', c._FIT_RECORDS)
    c.write(c.OUT/'reuse/old-P0-inventory.json', inventory)
    c.trace('ER4_compatibility_reuse_completed', receipts=44, fits=176,
            remaining_fits=80, old_p0_pool_checks=720, new_tensor_loads=0)
    inventory_result = dict(inventory)
    inventory_result['pilot_scopes'] = ordered_pilots
    return dict(receipts=deepcopy(receipts), counts=deepcopy(counts),
        inventory_result=inventory_result, old_p0_seconds=float(P0['timings']['total_seconds']),
        remaining_keys=expected_keys[44:], compatibility=result)
