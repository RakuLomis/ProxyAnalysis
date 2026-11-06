"""Independent MFP1 source-only full closure checks, without Torch.

All reads are JSON/JSONL metadata or opaque SHA streams.  This module does not
decode predictions, rerun a classifier, refit a model, select parameters, or
recompute scores/statistics.  Missing evidence is a failure, not a default pass.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath

try:
    from . import common as c
    from . import full_reuse as reuse
    from . import full_runtime as budget_runtime
except ImportError:
    import common as c
    import full_reuse as reuse
    import full_runtime as budget_runtime

ARMS, SEEDS, KAPPAS = reuse.ARMS, reuse.SEEDS, reuse.KAPPAS


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 independent full verification: ' + str(message))


def _descriptor(parent, key, basenames, required=True):
    value = parent.get(key)
    if value is not None:
        name = value['path'] if isinstance(value, dict) else value
        name = reuse.canonical(name)
        require(name in parent['files'], 'descriptor is a direct sealed member ' + key)
        if isinstance(value, dict) and 'sha256' in value:
            require(value['sha256'] == parent['files'][name], 'descriptor hash ' + key)
        return name
    matches = [name for name in parent['files'] if PurePosixPath(name).name in basenames]
    if not matches and not required:
        return None
    require(len(matches) == 1, 'unique sealed metadata descriptor ' + key)
    return matches[0]


def _json_member(parent, name, guard=None):
    require(name in parent['files'], 'direct JSON member')
    reuse.checked(name, parent['files'][name], guard)
    return reuse.json_read(name)


def _source_scope(cfg, sid):
    scope = cfg['scope_registry'].get(sid)
    require(scope is not None and scope.get('kind') == 'source' and scope.get('level') == 'source',
            'registered source-only scope')
    require(set(scope['train_contents']).isdisjoint(scope['validation_contents']),
            'global content separation remains intact')
    return scope


def _original_risk(entry):
    value = entry.get('material_risk_fingerprint', entry.get('original_risk_fingerprint'))
    if value is None and (entry.get('kappa') == 'OFF' or entry.get('readout') == 'OFF'):
        value = entry.get('risk_fingerprint')
    require(isinstance(value, str) and len(value) == 64, 'material risk fingerprint present')
    return value


def _endpoint(entry, cfg, guard=None, contract_sha=None):
    sid, arm = entry.get('scope_id'), entry.get('arm')
    _source_scope(cfg, sid)
    require(arm in ARMS and entry.get('accepted') is True and entry.get('full_authorized') is True,
            'accepted registered fully authorized arm')
    off = entry.get('kappa') == 'OFF' or entry.get('readout') == 'OFF' or entry.get('kind') == 'OFF'
    if off:
        key = (sid, arm, None, 'OFF')
    else:
        require(entry.get('seed') in SEEDS and entry.get('kappa') in KAPPAS, 'fixed local seed/kappa')
        key = (sid, arm, entry['seed'], entry['kappa'])
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        reuse.checked(entry[pk], entry[hk], guard)
    meta = reuse.json_read(entry['metadata_path'])
    require(meta.get('sha256') == entry['sha256'] and meta.get('scope_id') == sid,
            'source parameter sidecar directly binds bytes and scope')
    require(meta.get('accepted') is True and meta.get('full_source_authorized') is True
            and meta.get('full_contract_sha256') == contract_sha
            and meta.get('tau') == 0. and meta.get('lambda_x') == .0025
            and meta.get('bias_regularized') is False,
            'explicit current full contract and unchanged scientific objective')
    reuse._numeric(entry['risk_audit'])
    require(meta.get('risk_audit') == entry['risk_audit'], 'exact sidecar numerical-audit readback')
    material_fp = _original_risk(entry)
    require(meta.get('material_risk_fingerprint') == material_fp,
            'material risk is bound in current full sidecar')
    coordinate = entry.get('coordinate_descriptor')
    require(isinstance(coordinate, dict) and coordinate == meta.get('coordinate_descriptor'),
            'same frozen preprocessing coordinate descriptor')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        reuse.checked(coordinate[pk], coordinate[hk], guard)
    cmeta = reuse.json_read(coordinate['metadata_path'])
    require(cmeta.get('passed') is True and cmeta.get('scope_id') == sid
            and cmeta.get('sha256') == coordinate['sha256']
            and cmeta.get('full_contract_sha256') == contract_sha,
            'preprocessing source scope, bytes and full contract')
    marker = reuse.receipt(entry['complete_path'], guard=guard)
    require(marker.get('scope_id') == sid and marker.get('risk_fingerprint') == entry['risk_fingerprint']
            and marker.get('full_contract_sha256') == contract_sha,
            'complete marker exact scope, objective and full contract')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        require(marker['files'].get(entry[pk]) == entry[hk], 'parameter/sidecar directly sealed')
    if off:
        require(entry.get('seed') == 0 and entry.get('kappa') == 0 and entry.get('readout') == 'OFF',
                'registered OFF seed0/kappa0 convention')
        require(entry['risk_audit'].get('local_dimensions') == 0
                and entry['risk_audit'].get('dimensions') == 167, 'exact OFF local-zero model')
        expected = meta.get('original_expected_objective')
        require(isinstance(expected, (int, float)) and math.isfinite(expected)
                and abs(entry['risk_audit']['objective'] - expected) < 1e-10,
                'OFF frozen original objective replay')
        for pk, hk in (('path', 'sha256'), ('original_metadata_path', 'original_metadata_sha256')):
            name, digest = (entry[pk], entry[hk]) if pk == 'path' else (meta[pk], meta[hk])
            require(cfg['fixed'].get(name) == digest, 'OFF exact inherited source parameter/metadata')
            reuse.checked(name, digest, guard)
        if 'risk_fingerprint' in meta:
            require(meta['risk_fingerprint'] == material_fp, 'OFF existing original risk identity')
        return dict(key=key, material_fp=material_fp, new_fit=False,
                    rank=0, model=entry['path'], basis=None)
    require(meta.get('arm') == arm and meta.get('seed') == entry['seed']
            and meta.get('kappa') == entry['kappa'] and meta.get('risk_fingerprint') == entry['risk_fingerprint']
            and meta.get('material_risk_fingerprint') == material_fp,
            'local sidecar exact model and original hard-risk identity')
    brecord = meta.get('basis_record')
    require(isinstance(brecord, dict), 'local basis record bound in full sidecar')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256'),
                   ('basis_path', 'basis_sha256'), ('basis_metadata_path', 'basis_metadata_sha256')):
        require(marker['files'].get(entry[pk]) == entry[hk], 'local direct files member ' + pk)
        reuse.checked(entry[pk], entry[hk], guard)
        if pk.startswith('basis_'):
            require(brecord.get(pk) == entry[pk] and brecord.get(hk) == entry[hk], 'nested original basis descriptor')
    bmeta = reuse.json_read(entry['basis_metadata_path'])
    require(bmeta.get('passed') is True and bmeta.get('scope_id') == sid
            and bmeta.get('seed') == entry['seed'] and bmeta.get('sha256') == entry['basis_sha256'],
            'local source basis direct sidecar')
    rank = bmeta.get('rank')
    require(isinstance(rank, int) and 0 <= rank <= 36, 'finite local rank')
    eta = .0025 * entry['kappa']
    require(entry.get('eta') == eta and meta.get('eta') == eta,
            'unchanged local coefficient and units')
    definition = dict(original_hard_risk=material_fp, basis_sha256=entry['basis_sha256'], eta=float(eta),
                      objective='MFP1-CE-original-W-L2-local-V-L2-v1', zero_initialization=True)
    raw = (json.dumps(definition, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    require(hashlib.sha256(raw).hexdigest() == entry['risk_fingerprint'], 'independent full objective fingerprint')
    return dict(key=key, material_fp=material_fp, new_fit=entry.get('new_fit') is True,
                rank=rank, model=entry['path'], basis=entry['basis_path'])


def verify_models(parent, cfg=None, guard=None):
    """Can run before query access: verify the global 4800-endpoint barrier."""
    name = c.rel(parent) if Path(parent).is_absolute() else reuse.canonical(str(parent))
    receipt = reuse.receipt(name, guard=guard)
    require(receipt.get('local_endpoints') == 4320 and receipt.get('off_endpoints') == 480
            and receipt.get('total') == 4800, 'global 4320/480/4800 model barrier counts')
    registry_name = _descriptor(receipt, 'registry_path', ('endpoint-registry.json', 'model-registry.json'))
    registry = _json_member(receipt, registry_name, guard)
    if cfg is None:
        invname = _descriptor(receipt, 'inventory_path', ('inventory.json',))
        cfg = _json_member(receipt, invname, guard)
    require(len(cfg.get('scope_registry', {})) == 120, 'closed full 120-source registry')
    scopes = set(cfg['scope_registry'])
    for sid in scopes:
        _source_scope(cfg, sid)
    entries = registry.get('endpoints')
    require(isinstance(entries, list) and len(entries) == 4800, '4800 logical scientific model endpoints')
    for entry in entries:
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256'),
                       ('basis_path', 'basis_sha256'), ('basis_metadata_path', 'basis_metadata_sha256')):
            if pk in entry:
                require(receipt['files'].get(entry[pk]) == entry[hk], 'direct global parameter/basis membership')
        coordinates = entry['coordinate_descriptor']
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            require(receipt['files'].get(coordinates[pk]) == coordinates[hk], 'direct global preprocessing membership')
    contract_sha = receipt.get('contract_sha256')
    require(isinstance(contract_sha, str) and len(contract_sha) == 64, 'explicit global full-contract SHA')
    audited = [_endpoint(entry, cfg, guard, contract_sha) for entry in entries]
    keys = [a['key'] for a in audited]
    expected = {(sid, arm, seed, k) for sid in scopes for arm in ARMS for seed in SEEDS for k in KAPPAS}
    expected |= {(sid, arm, None, 'OFF') for sid in scopes for arm in ARMS}
    require(len(set(keys)) == len(keys) and set(keys) == expected, 'exact 4320 local plus 480 OFF matrix')
    for sid in scopes:
        for arm in ARMS:
            fingerprints = {a['material_fp'] for a in audited if a['key'][:2] == (sid, arm)}
            require(len(fingerprints) == 1, 'same original risk across OFF/seed/penalty')
    bases = {(a['key'][0], a['key'][2], a['basis']) for a in audited if a['basis'] is not None}
    require(len(bases) == 360, 'one common local basis per 120 scopes and three seeds')
    return dict(passed=True, models_complete_path=name, models_complete_sha256=reuse.sha(name, guard),
                registry_path=registry_name, source_scopes=120, logical_models=4800,
                local_candidates=4320, OFF_references=480, basis_count=360,
                current_new_fit_flags=sum(a['new_fit'] for a in audited),
                distinct_parameter_paths=len({a['model'] for a in audited}),
                local_rank_counts=dict(Counter(a['rank'] for a in audited if a['basis'] is not None)),
                metadata_only=True, tensor_decodes=0, fitting=0, predictions=0)


def _selections(value, cfg):
    choices, rows = value.get('choices'), value.get('audits')
    require(value.get('passed') is True and isinstance(choices, dict) and len(choices) == 20
            and isinstance(rows, list) and len(rows) == 80, '20 policy groups by four risk selection audits')
    groups = {}
    for sid, scope in cfg['scope_registry'].items():
        group = str(scope['outer']) + '/' + scope['excluded_deployment']
        groups.setdefault(group, set()).add(sid)
    require(set(choices) == set(groups) and all(len(ids) == 6 for ids in groups.values()),
            'selection uses the 20 registered groups of six source tasks')
    expected = {(group, arm) for group in groups for arm in ARMS}
    found = set()
    for group in choices:
        require(set(choices[group]) == set(ARMS), 'all four risks have equal selection opportunity')
    for row in rows:
        key = (row['policy_group'], row['arm'])
        require(key in expected and key not in found, 'unique legal policy-group/arm selection')
        selected = row.get('selected_kappa')
        require(selected in (0, 1, 10, 100) and choices[key[0]][key[1]] == selected,
                'choice and audit agree on the fixed OFF0/three-kappa library')
        scores = row.get('candidate_scores')
        require(isinstance(scores, dict) and set(scores) == {'0', '1', '10', '100'}
                and all(isinstance(v, (int, float)) and math.isfinite(v) for v in scores.values()),
                'four finite predeclared candidate scores')
        best = min(scores.values())
        chosen = next(k for k in (0, 100, 10, 1) if scores[str(k)] - best <= 1e-12)
        require(selected == chosen and row.get('tie_tolerance') == 1e-12
                and row.get('tie_preference') == [0, 100, 10, 1], 'unchanged finite selection/tie rule')
        require(set(row.get('scope_ids', [])) == groups[key[0]]
                and row.get('independent_success_evidence') is False,
                'selection is legal source development, not independent evidence')
        details = row.get('mask_details')
        require(isinstance(details, list) and len(details) == 12,
                'four candidates by three masks are fully reported')
        detail_keys = set()
        for detail in details:
            kappa, mask = detail['kappa'], detail['mask']
            require(kappa in (0, 1, 10, 100) and mask in ('G0', 'G1', 'G2')
                    and (kappa, mask) not in detail_keys, 'unique candidate/mask CE details')
            seed_scores = detail.get('seed_CE_values')
            require(isinstance(seed_scores, list) and len(seed_scores) == (1 if kappa == 0 else 3)
                    and all(isinstance(v, (int, float)) and math.isfinite(v) for v in seed_scores)
                    and detail.get('query_events_per_seed') == 48
                    and detail.get('metric_is_development_only') is True,
                    'pool two inners and average all three local seeds; no seed choice')
            detail_keys.add((kappa, mask))
        found.add(key)
    require(found == expected and value.get('policy_groups') == 20 and value.get('seed_selection') is False
            and value.get('independent_success_evidence') is False and value.get('OFF_in_library') is True
            and value.get('actual_H_reads') == 0, 'all 80 source-development policies, no H or selected seed')
    return dict(groups=80, kappa_counts=dict(Counter(str(k) for row in choices.values() for k in row.values())))


def _permissions(value, log_events, cfg):
    require(value.get('passed') is True, 'positive full permission closure')
    for key in ('actual_H_reads', 'actual_H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads'):
        require(key in value and value[key] == 0, 'forbidden read counter ' + key)
    require(value.get('models_sealed_before_query') is True and value.get('predictions_sealed_before_labels') is True,
            'global model/query/prediction/label barriers')
    events = value.get('numeric_events')
    require(isinstance(events, list) and len(events) > 0, 'explicit typed numerical events')
    scopes = set(cfg['scope_registry'])
    for event in events:
        require(event.get('scope_id') in scopes and event.get('H_reads') == 0,
                'all numeric payload opens remain inside registered source scopes')
        if event.get('data_scope') == 'source-query-post':
            require(event.get('global_models_sealed') is True and event.get('global_predictions_sealed') is False,
                    'source post was only read after all models, before label access')
        if event.get('data_scope') == 'source-query-label':
            require(event.get('global_models_sealed') is True and event.get('global_predictions_sealed') is True,
                    'source labels were only read after all predictions')
        for key in ('query_pre_reads', 'target_U_training_numeric_reads', 'actual_H_pre_reads'):
            if key in event:
                require(event[key] == 0, 'forbidden typed read counter')
    model_barriers = [e['sequence'] for e in log_events if e.get('operation') == 'MFP1_global_source_models_sealed']
    prediction_barriers = [e['sequence'] for e in log_events
                           if e.get('operation') == 'MFP1_all_source_predictions_barrier_passed'
                           and e.get('synthetic') is False]
    require(len(model_barriers) == len(prediction_barriers) == 1,
            'exactly one real global model and prediction barrier in sealed logs')
    for kind, field, earlier, later in (
            ('source-query-post', 'source_query_post_reads', model_barriers[0], prediction_barriers[0]),
            ('source-query-label', 'source_query_label_reads', prediction_barriers[0], None)):
        observed = [e for e in log_events if e.get('numerical') is True and e.get('data_scope') == kind]
        reported = [e for e in events if e.get('data_scope') == kind]
        require(len(observed) == len(reported) == value.get(field) == 120
                and {e['scope_id'] for e in observed} == scopes,
                'exactly one typed source query ' + kind + ' per 120 scopes')
        require(all(e['sequence'] > earlier and (later is None or e['sequence'] < later) for e in observed),
                'independent sealed-log causal barrier order ' + kind)
    require(value.get('old_stops_and_audit_gaps_preserved') is True, 'old stops/audit limits retained')
    return dict(passed=True, models_before_query=True, predictions_before_labels=True,
                H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)


def verify_budget(cfg,budget,proof,namespace):
    """Pure sealed-metadata check of the namespace-specific user budget."""
    declaration=dict(cfg.get('full_source_budget',{}),full_namespace=cfg.get('full_namespace'),
        budget_authorization=cfg.get('budget_authorization'))
    policy=budget_runtime.approved_budget(declaration,namespace)
    activity=budget.get('activity_seconds')
    inherited=max(float(proof['inherited_activity_seconds']),float(cfg.get('inherited_activity_seconds',0)))
    require(isinstance(activity,(int,float)) and math.isfinite(activity)
        and inherited<=activity<=policy['hard_seconds'],
        'cumulative authorized cap includes all authenticated prior activity')
    require(budget.get('hard_seconds')==policy['hard_seconds']
        and budget.get('forecast_gate_seconds')==policy['forecast_gate_seconds'],
        'sealed budget matches explicit namespace-specific user authorization')
    if namespace=='full-r2':
        require(cfg.get('inherited_activity_seconds')==budget_runtime.R2_INHERITED_ACTIVITY,
            'latest full-r1 closed activity is preserved in current full inventory')
    elif namespace=='full-r3':
        require(cfg.get('inherited_activity_seconds')==budget_runtime.R3_INHERITED_ACTIVITY,
            'latest full-r2 closed activity is preserved in warning-policy inventory')
    if budget.get('forecast_mode') is not None:
        require(budget['forecast_mode']==policy['forecast_mode'],
            'sealed budget snapshot retains the authenticated forecast mode')
    if budget.get('full_namespace') is not None:
        require(budget['full_namespace']==namespace,'budget snapshot namespace agrees with final receipt')
    return dict(passed=True,activity_seconds=activity,inherited_activity_seconds=inherited,**policy)

def verify(parent=None, guard=None):
    """Final read-only verification; no prediction/score/statistic replay."""
    parent = parent or c.OUT / os.environ.get('MFP1_FULL_NAMESPACE','full') / 'complete.json'
    name = c.rel(parent) if Path(parent).is_absolute() else reuse.canonical(str(parent))
    final = reuse.receipt(name, guard=guard)
    modelname = _descriptor(final, 'models_complete_path', ('models-complete.json',))
    predname = _descriptor(final, 'predictions_complete_path', ('predictions-complete.json',))
    scorename = _descriptor(final, 'scores_complete_path', ('scores-complete.json',))
    invname = _descriptor(final, 'inventory_path', ('inventory.json',))
    selectionname = _descriptor(final, 'selection_path', ('selections.json',))
    permissionname = _descriptor(final, 'permissions_path', ('permissions.json',))
    budgetname = _descriptor(final, 'budget_path', ('budget-snapshot.json',))
    cfg = _json_member(final, invname, guard)
    proof = reuse.certify_pilot(cfg, guard)
    models = verify_models(modelname, cfg, guard)
    models_sha = models['models_complete_sha256']
    predictions = reuse.receipt(predname, guard=guard)
    predsha = reuse.sha(predname, guard)
    require(predictions.get('models_complete_sha256') == models_sha
            and predictions.get('rows') == 115200 and predictions.get('labels_read') is False
            and predictions.get('source_only') is True,
            'all frozen 4800 endpoints by 24 legal query visits')
    scores = reuse.receipt(scorename, guard=guard)
    require(scores.get('predictions_complete_sha256') == predsha
            and scores.get('rows') == 115200 and scores.get('logical_endpoints') == 4800
            and scores.get('source_only') is True and scores.get('actual_H_reads') == 0,
            'scores belong to frozen source predictions')
    summary_names = [n for n in scores['files'] if n.endswith('/statistics/summary.json')]
    require(len(summary_names) == 1, 'one frozen source statistics summary')
    summary = _json_member(scores, summary_names[0], guard)
    require(summary.get('passed') is True and summary.get('evaluation_level') == 'complete_source_development'
            and summary.get('source_selection_is_development') is True
            and summary.get('confirmatory_intervals_computed') is False
            and summary.get('source_query_contents') == 18
            and summary.get('source_query_distinct_visits') == 288
            and summary.get('actual_H_reads') == 0, 'complete source development retains its sampling boundary')
    selections = _selections(_json_member(final, selectionname, guard), cfg)
    log_names = [n for n in final['files'] if '/logs/' in n and n.endswith('.jsonl')]
    require(len(log_names) > 0, 'closed typed audit log')
    log_events = []
    for logname in log_names:
        with c.fs(c.ROOT/reuse.canonical(logname)).open('r', encoding='utf-8-sig') as stream:
            log_events.extend(json.loads(line) for line in stream)
    permissions = _permissions(_json_member(final, permissionname, guard), log_events, cfg)
    budget = _json_member(final, budgetname, guard)
    namespace=PurePosixPath(name).parent.name
    budget_check=verify_budget(cfg,budget,proof,namespace)
    activity=budget_check['activity_seconds']
    require(final.get('actual_H_allowed') is False and final.get('source_only') is True
            and final.get('full_source_authorized') is True,
            'source development is not actual H evaluation')
    return dict(passed=True, verification='independent-full-source-metadata-and-opaque-SHA',
                final_receipt=name, logical_models=4800, local_candidates=4320, OFF_references=480,
                source_scopes=120, logical_prediction_rows=115200, selections=selections,
                cumulative_activity_seconds=activity, hard_seconds=budget_check['hard_seconds'],
                gate_seconds=budget_check['forecast_gate_seconds'],budget_authority=budget_check,
                pilot_proof=proof, permissions=permissions, metadata_only=True,
                tensor_decodes=0, new_model_fits=0, new_predictions=0, rescoring=0,
                old_results_stops_and_audit_gaps_preserved=True, actual_H_evaluation=False)


def synthetic():
    """Pure artificial metadata/schema tests; no file or tensor/query reads."""
    from copy import deepcopy
    registry, groups = {}, {}
    for fold in range(5):
        for deployment in ('ss', 'vless', 'trojan', 'vmess'):
            group = str(fold)+'/'+deployment
            groups[group] = []
            for mask in ('G0', 'G1', 'G2'):
                for inner in (0, 1):
                    sid = f'source/artificial/{fold}/{deployment}/{mask}/{inner}'
                    registry[sid] = dict(id=sid, outer=fold, excluded_deployment=deployment,
                        group=mask, inner_index=inner, kind='source', level='source',
                        train_contents=['train'], validation_contents=['held'])
                    groups[group].append(sid)
    cfg = dict(scope_registry=registry)
    choices, audits = {}, []
    for group, ids in groups.items():
        choices[group] = {arm: 0 for arm in ARMS}
        for arm in ARMS:
            scores = {'0': .5, '1': .7, '10': .6, '100': .55}
            details = [dict(kappa=k, mask=m, seed_CE_values=[scores[str(k)]]*(1 if k == 0 else 3),
                            query_events_per_seed=48, metric_is_development_only=True)
                       for k in (0, 1, 10, 100) for m in ('G0', 'G1', 'G2')]
            audits.append(dict(policy_group=group, arm=arm, selected_kappa=0,
                candidate_scores=scores, tie_tolerance=1e-12, tie_preference=[0, 100, 10, 1],
                scope_ids=ids, independent_success_evidence=False, mask_details=details))
    selected = dict(passed=True, choices=choices, audits=audits, policy_groups=20,
        seed_selection=False, independent_success_evidence=False, OFF_in_library=True, actual_H_reads=0)
    selection_result = _selections(selected, cfg)
    logs = [dict(operation='MFP1_global_source_models_sealed', sequence=100),
            dict(operation='MFP1_all_source_predictions_barrier_passed', synthetic=False, sequence=500)]
    events = []
    for index, sid in enumerate(registry):
        for kind, start in (('post', 101), ('label', 501)):
            events.append(dict(sequence=start+index, scope_id=sid, numerical=True,
                data_scope='source-query-'+kind, H_reads=0, query_pre_reads=0,
                target_U_training_numeric_reads=0, actual_H_pre_reads=0,
                global_models_sealed=True, global_predictions_sealed=kind == 'label'))
    permission = dict(passed=True, actual_H_reads=0, actual_H_pre_reads=0,
        query_pre_reads=0, target_U_training_numeric_reads=0,
        models_sealed_before_query=True, predictions_sealed_before_labels=True,
        numeric_events=events, source_query_post_reads=120, source_query_label_reads=120,
        old_stops_and_audit_gaps_preserved=True)
    permission_result = _permissions(permission, logs+events, cfg)
    rejected = []
    wrong = deepcopy(selected); wrong['choices'][next(iter(groups))]['PW'] = 100
    try:
        _selections(wrong, cfg)
    except RuntimeError:
        rejected.append('choice-and-audit-disagreement')
    else:
        raise AssertionError('inconsistent selection unexpectedly accepted')
    wrong = deepcopy(permission); wrong['actual_H_reads'] = 1
    try:
        _permissions(wrong, logs+events, cfg)
    except RuntimeError:
        rejected.append('forbidden-H-counter')
    else:
        raise AssertionError('forbidden H read unexpectedly accepted')
    wrong_logs = deepcopy(logs+events); wrong_logs[2]['sequence'] = 99
    try:
        _permissions(permission, wrong_logs, cfg)
    except RuntimeError:
        rejected.append('query-before-global-model-seal')
    else:
        raise AssertionError('premature query unexpectedly accepted')
    require(len(rejected) == 3, 'all artificial failure canaries rejected')
    budget_synthetic=budget_runtime.synthetic_budget()
    authorization=dict(explicit_user_authorized=True,namespace='full-r2',hard_seconds=54000,
        forecast_gate_seconds=43200,source_only=True)
    budget_cfg=dict(full_namespace='full-r2',budget_authorization=authorization,
        full_source_budget=dict(hard_seconds=54000,forecast_gate_seconds=43200),
        inherited_activity_seconds=budget_runtime.R2_INHERITED_ACTIVITY)
    budget=dict(activity_seconds=6000.,hard_seconds=54000,forecast_gate_seconds=43200,
        full_namespace='full-r2')
    budget_verified=verify_budget(budget_cfg,budget,dict(inherited_activity_seconds=2252.7),'full-r2')
    legacy_verified=verify_budget(dict(full_source_budget=dict(hard_seconds=43200,forecast_gate_seconds=34560)),
        dict(activity_seconds=6000.,hard_seconds=43200,forecast_gate_seconds=34560),
        dict(inherited_activity_seconds=2252.7),'full-r1')
    authorization3=dict(explicit_user_authorized=True,namespace='full-r3',hard_seconds=54000,
        forecast_gate_seconds=43200,source_only=True,forecast_mode='warning_only')
    cfg3=dict(full_namespace='full-r3',budget_authorization=authorization3,
        full_source_budget=dict(hard_seconds=54000,forecast_gate_seconds=43200),
        inherited_activity_seconds=budget_runtime.R3_INHERITED_ACTIVITY)
    snapshot3=dict(activity_seconds=7000.,hard_seconds=54000,forecast_gate_seconds=43200,
        full_namespace='full-r3',forecast_mode='warning_only')
    warning_verified=verify_budget(cfg3,snapshot3,dict(inherited_activity_seconds=2252.7),'full-r3')
    bad=deepcopy(budget);bad['activity_seconds']=54001.
    try:verify_budget(budget_cfg,bad,dict(inherited_activity_seconds=2252.7),'full-r2')
    except RuntimeError:rejected.append('authorized-hard-cap-exceeded')
    else:raise AssertionError('hard-cap excess unexpectedly accepted')
    return dict(passed=True, synthetic_only=True, scopes=120, selections=selection_result,
                permissions=permission_result, rejected=rejected, file_opens=0,
                budget_authority=budget_synthetic,new_budget_verified=budget_verified,
                legacy_budget_verified=legacy_verified,warning_budget_verified=warning_verified,
                tensor_decodes=0, new_training=0, query_reads=0, H_reads=0)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args()
    print(json.dumps(synthetic() if args.synthetic else verify(), ensure_ascii=False, indent=2))
