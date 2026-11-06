"""PTV1 metadata-only source-direction registry and component availability.

No Arrow/Torch import, numerical payload decoder, fitting or generation path is
present.  A recipe names previously authenticated narrow package producers and
the new exact protocol/content projection; it does not claim that new package,
kernel compatibility, core coordinates or M8 have already been materialized.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import PurePosixPath
import time

try:
    from . import common as c
    from . import scopes
except ImportError:
    import common as c
    import scopes

NLS = c.ROOT / 'outputs/n-slot-loss-smoothing-nls1/run-01/full'
CC = c.ROOT / 'outputs/context-conditional-channel-20261019/run-01'
FINAL_SHA = '798381e39ad17883a5339bd98c6d68a52f6244c91d3c6b13a80d278d97b6956a'
PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
ARMS = ('S', 'K00P', 'K11P', 'K11Pperm')
TRAIN_PACKAGES = ('source-pre', 'source-post', 'C-post', 'C-paired',
                  'C-group-pre', 'C-group-post', 'source-pre-flow')
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')


def canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'canonical inherited workspace-relative source descriptor')
    path = PurePosixPath(name)
    c.require(not path.is_absolute() and path.as_posix() == name
              and all(part not in ('.', '..') for part in path.parts), 'no source descriptor aliases')
    return name


def _json(desc, purpose):
    return c.auth_json(c.ROOT/canonical(desc['path']), desc['sha256'], purpose)


def _direct(parent, path, purpose):
    name = canonical(c.rel(path))
    c.require(name in parent['files'], 'direct historical producer member ' + name)
    return c.auth_json(path, parent['files'][name], purpose)


def _token(content):
    return hashlib.sha256(('pq-content:'+str(content)).encode()).hexdigest()


def _context(role):
    return int(role['outer']), str(role['group']), int(role['inner_index'])


def _content_equal(a, b, field):
    return sorted(map(str, a[field])) == sorted(map(str, b[field]))


def _original_role(role):
    c.require(role['kind'] == role['level'] == 'source'
              and role['target'] == role['query_deployment']
              and role['excluded_deployment'] == role['role_target']
              and set([role['excluded_deployment'], role['target'], *role['sources']]) == set(PROTOCOLS)
              and len(role['sources']) == 2 and len(set(role['sources'])) == 2
              and role['excluded_deployment'] not in [role['target'], *role['sources']]
              and role['target'] not in role['sources'], 'actual excluded, pseudo-target and two sources are distinct')
    train, query = set(role['train_contents']), set(role['validation_contents'])
    covered, missing = set(role['C_contents']), set(role['U_contents'])
    c.require(len(train) == 18 and len(query) == 6 and not train & query
              and len(covered) == 12 and len(missing) == 6
              and not covered & missing and covered | missing == train,
              'unchanged source144/C48/query24 whole-content resources')


def _package(cfg, sid, name):
    d = deepcopy(cfg['packages'][sid][name])
    c.require(d['role_id'] == sid and d['kind'] == name
              and cfg['fixed'].get(canonical(d['path'])) == d['sha256']
              and cfg['fixed'].get(canonical(d['metadata_path'])) == d['metadata_sha256'],
              'training package was already authenticated by prior inventory')
    md = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'original narrow training package sidecar')
    c.require(md['role_id'] == sid and md['kind'] == name and md['sha256'] == d['sha256']
              and md['columns'] == d['columns'] and md['rows'] == d['expected_rows'],
              'same immutable narrow package producer and schema')
    return d


def _evaluation(cfg, sid, kind):
    d = deepcopy(cfg['evaluation_entries'][sid][kind])
    expected = 'source-query-' + ('post' if kind == 'post' else 'label')
    c.require(d['kind'] == expected and d['level'] == 'source' and d['expected_rows'] == 24
              and cfg['evaluation_fixed'].get(canonical(d['path'])) == d['sha256']
              and cfg['evaluation_fixed'].get(canonical(d['metadata_path'])) == d['metadata_sha256'],
              'old post/label capability already in inherited evaluation index')
    md = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'original source-query package metadata only')
    c.require(md['role_id'] == sid and md['kind'] == expected and md['sha256'] == d['sha256']
              and md['rows'] == 24, 'same original query producer and row count')
    return d


def _choose(candidates, purpose):
    c.require(bool(candidates), 'missing certified component producer: '+purpose)
    return sorted(candidates, key=lambda r:r['id'])[0]


def stage():
    """Authenticate old120 and describe expanded360; zero numerical reads."""
    c.guard()
    start = time.perf_counter()
    c.checked(NLS/'final-review-complete.json', FINAL_SHA, 'fixed accepted NLS1 final anchor')
    final = c.verify_receipt(NLS/'final-review-complete.json')
    c.require(final['passed'] and final['source_full_completed'] and not final['actual_H_completed'],
              'completed source-only historical predecessor')
    complete = _direct(final, NLS/'complete.json', 'old NLS1 complete metadata')
    c.require(complete['passed'] and complete['source_full_experiment_completed']
              and not complete['actual_H_completed'], 'old source120 completion')
    models = _direct(complete, NLS/'models-complete.json', 'old global model reference seal')
    registry = _direct(models, NLS/'model-registry.json', 'old accepted source endpoint registry')
    inv = _direct(complete, NLS/'inventory.json', 'old source120 training and evaluation metadata')
    c.require(models['passed'] and models['source_only'] and models['logical_endpoints'] == 840,
              'unchanged full prior reference matrix')
    old = deepcopy(inv['roles'])
    old_by_id = {r['id']:r for r in old}
    cfg = inv['cfg']
    c.require(len(old) == len(old_by_id) == 120 and tuple(cfg['labels']) == LABELS,
              'original120 roles and canonical six businesses')
    for role in old:
        _original_role(role)
        c.require(cfg['scope_registry'][role['id']] == role, 'same inherited original scope identity')
    expanded = scopes.expand_roles(deepcopy(old))
    if isinstance(expanded, dict):
        roles = expanded.get('roles', expanded.get('source_tasks'))
    else:
        roles = expanded
    c.require(isinstance(roles, list), 'scope expansion returns explicit registered roles')
    roles = deepcopy(roles)
    by_id = {r['id']:r for r in roles}
    c.require(len(roles) == len(by_id) == 360 and set(old_by_id) <= set(by_id),
              'exact360 distinct roles including all original120 IDs')
    preserved = ('target','query_deployment','excluded_deployment','role_target','sources','missing',
                 'train_contents','C_contents','U_contents','validation_contents','outer','group','inner_index')
    for sid, original in old_by_id.items():
        c.require(all(by_id[sid][key] == original[key] for key in preserved),
                  'all original120 scope fields and ID remain exact')
    for role in roles:
        _original_role(role)
        template = _choose([r for r in old if _context(r) == _context(role)
                            and r['excluded_deployment'] == role['excluded_deployment']], 'same original content template')
        c.require(all(role[k] == template[k] for k in
                      ('missing','train_contents','C_contents','U_contents','validation_contents')),
                  'only pseudo-target/source partition changes, no content or label changes')
    new = [r for r in roles if r['id'] not in old_by_id]
    pilots = [r for r in roles if r['outer'] == 0 and r['inner_index'] == 1]
    pilot_old = [r for r in pilots if r['id'] in old_by_id]
    pilot_new = [r for r in pilots if r['id'] not in old_by_id]
    c.require(len(new) == 240 and len(pilots) == 36 and len(pilot_old) == 12 and len(pilot_new) == 24,
              'fixed f0/i1 four excluded x three pseudo-target x three masks pilot')
    # Certify only ordinary CE endpoints.  A1 metadata remains in the old seal
    # but is not a PTV1 candidate and cannot acquire a numerical read route.
    model_refs = {sid:{} for sid in old_by_id}
    rename = {'S':'S', 'K00P_A0':'K00P', 'K11P_A0':'K11P', 'K11Pperm_A0':'K11Pperm'}
    reference_entries = [e for e in registry['endpoints'] if e['arm'] in rename]
    c.require(len(reference_entries) == 480, 'old120 x four fixed ordinary-CE references')
    for entry in reference_entries:
        c.guard()
        sid, name = entry['scope_id'], rename[entry['arm']]
        c.require(sid in old_by_id, 'only original source model scopes')
        for key in ('model','metadata'):
            d = entry[key]
            c.require(models['files'].get(canonical(d['path'])) == d['sha256'], 'direct old parameter/metadata model membership')
        md = _json(entry['metadata'], 'old accepted ordinary-CE parameter sidecar')
        audit = md['risk_audit']
        c.require(md['passed'] and md['accepted'] and md['scope_id'] == sid and md['arm'] == name
                  and md['sha256'] == entry['model']['sha256'] and md['lambda_x'] == .0025
                  and md['t'] == 4. and md['tau'] == 0 and md['bias_regularized'] is False
                  and audit['accepted'] and audit['row_count'] == (336 if name == 'S' else 1488)
                  and audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] < 1e-10
                  and audit['gradient_replay_error'] < 1e-10, 'unchanged ordinary-CE model and numerical acceptance')
        for key in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
            c.require(md[key] == 0, 'old parameter training permission unchanged '+key)
        model_refs[sid][name] = dict(entry, ptv1_arm=name, accepted_metadata=md,
                                    reuse_requires_numeric_risk_replay=True)
    c.require(all(set(v) == set(ARMS) for v in model_refs.values()), 'all old480 references covered')
    packages, query_packages, kernels = {}, {}, {}
    for role in old:
        sid = role['id']
        packages[sid] = {name:_package(cfg,sid,name) for name in TRAIN_PACKAGES}
        query_packages[sid] = {kind:_evaluation(cfg,sid,kind) for kind in ('post','label')}
        d = deepcopy(cfg['kernel_assets'][sid]['P'])
        c.require(cfg['fixed'].get(canonical(d['complete_path'])) == d['complete_sha256'],
                  'old C-only kernel receipt inherited from authenticated metadata')
        seal = c.auth_json(c.ROOT/d['complete_path'], d['complete_sha256'], 'old full-C P kernel producer metadata')
        c.require(seal['passed'] and seal['kind'] == 'P' and seal.get('task_id',seal.get('role_id')) == sid
                  and seal['files'].get(canonical(d['path'])) == d['sha256']
                  and seal['input_sha256'] == d['input_sha256'], 'old kernel direct pool and input-fingerprint binding')
        c.require(sorted(d['train_tokens']) == sorted(_token(x) for x in role['C_contents']),
                  'old C kernel covers exactly twelve allowed C contents')
        kernels[sid] = d
    recipe_book, kernel_book, query_book = {}, {}, {}
    availability = []
    for role in roles:
        sid = role['id']
        c.guard()
        old_context = [r for r in old if _context(r) == _context(role)]
        target_producer = _choose([r for r in old_context if r['target'] == role['target']
                                   and _content_equal(r,role,'C_contents')], 'same pseudo-target C12 component')
        tid = target_producer['id']
        recipes = {}
        for name in TRAIN_PACKAGES:
            parts = []
            if name.startswith('source-'):
                for protocol in role['sources']:
                    producer = _choose([r for r in old_context if protocol in r['sources']
                                        and _content_equal(r,role,'train_contents')], 'lawful one-protocol source bag')
                    parts.append(dict(producer_role_id=producer['id'], descriptor=deepcopy(packages[producer['id']][name]),
                                      protocols=[protocol], contents=deepcopy(role['train_contents']),
                                      filter_before_numeric_materialization=True,
                                      expected_visits=72, expected_rows=None if name=='source-pre-flow' else 72))
                transform = 'project each certified source protocol independently, concatenate, retain complete visits'
                expected_rows = None if name == 'source-pre-flow' else 144
                expected_visits = 144
                numeric_sort = ['protocol','visit_token'] if name != 'source-pre-flow' else None
            else:
                anonymous = name in ('C-paired','C-group-pre','C-group-post')
                parts.append(dict(producer_role_id=tid, descriptor=deepcopy(packages[tid][name]),
                                  protocols=None if anonymous else [role['target']],
                                  producer_target_proof=role['target'],
                                  contents=deepcopy(role['C_contents']),
                                  content_tokens=sorted(_token(x) for x in role['C_contents']) if anonymous else None,
                                  filter_before_numeric_materialization=True, expected_visits=48,
                                  expected_rows=packages[tid][name]['expected_rows']))
                transform = 'same target and exact C12; preserve original paired or side-local anonymous identities'
                expected_rows = packages[tid][name]['expected_rows']
                expected_visits = 48
                numeric_sort = None
            expected_path = CC/'packages'/sid/(name+'.parquet')
            recipes[name] = dict(consumer_role_id=sid, package=name, parts=parts, transform=transform,
                                 expected_rows=expected_rows, expected_visits=expected_visits,
                                 canonical_summary_sort=numeric_sort, source_sides_stay_independent=True,
                                 no_source_pre_post_pair_join=True, recipe_only=True,
                                 new_numeric_package_materialized=False,
                                 new_exact_historical_path=c.rel(expected_path),
                                 new_exact_historical_payload_exists=c.fs(expected_path).is_file())
        recipe_book[sid] = recipes
        kernel_book[sid] = dict(consumer_role_id=sid, producer_role_id=tid, kind='P',
                                target=role['target'], train_contents=deepcopy(role['C_contents']),
                                descriptor=deepcopy(kernels[tid]),
                                metadata_scope_compatible=True, numeric_input_fingerprint_verified=False,
                                reuse_pending_exact_C_input_fingerprint=True,
                                full_and_LOCO_centers_may_be_shared=True,
                                candidate_only_not_parameter_acceptance=True)
        qproducer = _choose([r for r in old_context if r['target'] == role['query_deployment']
                            and r['missing'] == role['missing']
                            and _content_equal(r,role,'validation_contents')], 'same pseudo-target query post/label')
        query_book[sid] = dict(consumer_role_id=sid, producer_role_id=qproducer['id'],
                              query_deployment=role['query_deployment'],
                              validation_contents=deepcopy(role['validation_contents']),
                              post=deepcopy(query_packages[qproducer['id']]['post']),
                              label=deepcopy(query_packages[qproducer['id']]['label']), expected_rows=24,
                              metadata_only=True, prediction_reads=0, query_numeric_decodes=0,
                              post_requires_all_model_seal=True, label_requires_all_prediction_seal=True)
        if sid not in old_by_id:
            availability.append(dict(role_id=sid, role_target=role['role_target'], query_deployment=role['query_deployment'],
                                      same_source_pair_exists_in_old120=any(r['sources']==role['sources']
                                          and _content_equal(r,role,'train_contents') for r in old),
                                      exact_new_training_paths_found=sum(bool(v['new_exact_historical_payload_exists']) for v in recipes.values()),
                                      target_C_kernel_candidate=tid, query_post_label_candidate=qproducer['id'],
                                      new_core_and_classifier_coordinates_required=True,
                                      new_M8_required=True, whole_old_role_reuse=False))
    nls_eval = _direct(complete, NLS/'evaluation/complete.json', 'old complete source-only score metadata')
    scored_inputs = _direct(nls_eval, NLS/'evaluation/scored-inputs-complete.json', 'old scored-input direct producer')
    score_name = c.rel(NLS/'evaluation/scored-predictions.parquet')
    c.require(scored_inputs['passed'] and scored_inputs['source_only'] and scored_inputs['rows'] == 20160
              and score_name in scored_inputs['files'], 'old original score table metadata only')
    scored = dict(path=score_name, sha256=scored_inputs['files'][score_name], source_rows=20160,
                  scope_ids=sorted(old_by_id), arms=sorted(rename), arm_rename=rename,
                  expected_selected_rows=11520, selected_role_endpoints=480,
                  old_prediction_values_decoded=False, requires_new_prediction_seal=True,
                  producer=dict(path=c.rel(NLS/'evaluation/scored-inputs-complete.json'),
                                sha256=nls_eval['files'][c.rel(NLS/'evaluation/scored-inputs-complete.json')]))
    result = dict(passed=True, experiment='PTV1', stage='P0-metadata-only', roles=roles,
                  source_tasks=roles, old_roles=old, new_roles=new, old_ids=sorted(old_by_id),
                  new_ids=sorted(r['id'] for r in new), pilot_roles=pilots, pilot_old_roles=pilot_old,
                  pilot_new_roles=pilot_new, model_refs=model_refs, old_scored_descriptor=scored,
                  package_recipes=recipe_book, kernel_candidates=kernel_book, query_candidates=query_book,
                  availability=availability,
                  inherited_metadata=dict(cfg=deepcopy(cfg), catalog=deepcopy(inv['catalog'])),
                  counts=dict(source_tasks=360, original_source_tasks=120, additional_tasks=240,
                              old_model_references=480, new_LR_required=960,
                              pilot_tasks=36, pilot_old_tasks=12, pilot_new_tasks=24,
                              pilot_new_LR_required=96, new_M8_roles=240, new_M8_arm_roles=720,
                              old_prediction_rows=11520, new_prediction_rows=23040,
                              total_prediction_rows=34560,
                              new_exact_historical_training_payloads_found=sum(r['exact_new_training_paths_found'] for r in availability),
                              C_kernel_component_candidates=240, query_component_candidates=240,
                              metadata_only_no_new_capture_needed=True),
                  no_new_core_or_scale_reuse_claim=True, no_new_kernel_parameter_acceptance=True,
                  known_audit_gaps=dict(material_global_seal_gap_preserved=True,
                                        historical_CMA1_access_audit_complete=cfg['historical_CMA1_access_audit_complete']),
                  permissions=dict(model_tensor_decodes=0, material_tensor_decodes=0,
                                   training_numeric_reads=0, query_post_numeric_reads=0,
                                   query_label_decodes=0, H_reads=0, query_pre_reads=0,
                                   target_U_training_numeric_reads=0, new_generation=0, new_fits=0),
                  origin=dict(final_review=c.descriptor(NLS/'final-review-complete.json'),
                              complete=c.descriptor(NLS/'complete.json'),
                              model_seal=c.descriptor(NLS/'models-complete.json'),
                              registry=c.descriptor(NLS/'model-registry.json'),
                              inventory=c.descriptor(NLS/'inventory.json'),
                              source_registry_code=c.descriptor(c.ROOT/'eval/context_conditional_channel/registry.py'),
                              seconds=time.perf_counter()-start,
                              old_result_files_unchanged=True, missing_paths_do_not_imply_recapture=True))
    c.event(operation='PTV1_P0_metadata_components', source_tasks=360, old_tasks=120, additional_tasks=240,
            old_models=480, new_LR_required=960, numerical_payload_decodes=0,
            query_numeric_reads=0, new_generation=0, new_fits=0)
    return result
