"""Selective MUR1 source-only authority projection for MUD1.

Old receipts are interpreted as signed directory indexes, never recursively
verified.  Only explicitly selected META branches are opened.  No table, model,
raw query package, or outer-result payload is read while building this inventory.
"""
from __future__ import annotations

import copy
import re
from pathlib import Path, PurePosixPath

try:
    from . import common as c
except ImportError:
    import common as c

PREFIX = 'outputs/material-utility-reference-mur1/run-01/full/'
SOURCE_KEYS = ('id', 'level', 'kind', 'outer', 'inner_index', 'excluded_deployment',
               'role_target', 'query_deployment', 'target', 'group', 'missing',
               'sources', 'train_contents', 'validation_contents', 'C_contents',
               'U_contents', 'parent_role_id', 't_effective')


def canonical_name(name):
    """Pure spelling check, performed before any filesystem access."""
    if not isinstance(name, str) or not name or '\\' in name or ':' in name:
        raise PermissionError('MUD1 input must use its exact registered workspace-relative spelling')
    p = PurePosixPath(name)
    if p.is_absolute() or str(p) != name or any(x in ('', '.', '..') for x in name.split('/')):
        raise PermissionError('MUD1 input path alias/traversal rejected')
    return name


def authorize_path(whitelist, name, operation):
    name = canonical_name(name)
    if name not in whitelist:
        raise PermissionError('MUD1 input is not explicitly registered')
    descriptor = whitelist[name]
    if operation not in descriptor.get('operations', ()):
        raise PermissionError('MUD1 input operation is not registered')
    expected = descriptor.get('sha256')
    if not isinstance(expected, str) or re.fullmatch('[0-9a-f]{64}', expected) is None:
        raise PermissionError('MUD1 explicit input digest required')
    return descriptor


def register(whitelist, name, digest, operation, purpose, ancestry=None):
    name = canonical_name(name)
    c.require(re.fullmatch('[0-9a-f]{64}', str(digest)) is not None, 'registered exact SHA')
    value = dict(path=name, sha256=digest, operations=[operation], purpose=purpose,
                 ancestry=ancestry)
    if name in whitelist:
        c.require(whitelist[name] == value, 'input capability cannot be redefined')
    whitelist[name] = value
    return value


def _metadata(whitelist, name):
    d = authorize_path(whitelist, name, 'metadata')
    c.guard()
    value = c.auth_json(c.ROOT / name, d['sha256'], d['purpose'])
    c.event(operation='source_authority_metadata_read', path=name, numerical=False,
            data_scope='source-registration-metadata', recursive_traversal=False)
    return value


def _child(whitelist, parent_name, parent, suffix, purpose):
    name = PREFIX + suffix
    c.require(name in parent.get('files', {}), 'direct selected receipt member: ' + suffix)
    register(whitelist, name, parent['files'][name], 'metadata', purpose,
             dict(parent=parent_name, member_kind='direct'))
    return _metadata(whitelist, name)


def validate_registration(tasks, groups, labels):
    c.require(len(labels) == len(set(labels)) == 6, 'fixed six labels')
    c.require(len(tasks) == 120, 'exact source120 tasks')
    by_id = {s['id']: s for s in tasks}
    c.require(len(by_id) == 120, 'unique source scope IDs')
    for s in tasks:
        c.require(s['level'] == 'source' and s['kind'] == 'source'
                  and s['id'].startswith('source/'), 'source-only registry')
        c.require(type(s['outer']) is int and s['outer'] in range(5), 'outer fold metadata')
        c.require(type(s['inner_index']) is int and s['inner_index'] in (0, 1), 'two source inner splits')
        c.require(s['group'] in ('G0', 'G1', 'G2'), 'three fixed business masks')
        c.require(len(s['missing']) == len(set(s['missing'])) == 2
                  and all(type(x) is int and 0 <= x < 6 for x in s['missing']), 'two missing classes')
        c.require(s['query_deployment'] == s['target'], 'query is pseudo target deployment')
        c.require(s['excluded_deployment'] == s['role_target']
                  and s['excluded_deployment'] not in [s['query_deployment']] + s['sources'],
                  'actual excluded deployment absent from source fitting/query')
        c.require(len(s['sources']) == len(set(s['sources'])) == 2
                  and s['query_deployment'] not in s['sources'], 'two training source deployments')
        train, valid = set(s['train_contents']), set(s['validation_contents'])
        c.require(len(train) == 18 and len(valid) == 6 and train.isdisjoint(valid), 'content separation18/6')
        cc, uu = set(s['C_contents']), set(s['U_contents'])
        c.require(len(cc) == 12 and len(uu) == 6 and cc.isdisjoint(uu) and cc | uu == train,
                  'registered C/U training content metadata partition')
    c.require(isinstance(groups, dict) and len(groups) == 20, 'twenty policy groups')
    covered = []
    for group, ids in groups.items():
        c.require(len(ids) == len(set(ids)) == 6 and all(sid in by_id for sid in ids), 'six source tasks per group')
        ss = [by_id[sid] for sid in ids]
        c.require(all(str(s['outer']) + '/' + s['excluded_deployment'] == group for s in ss), 'policy-group identity')
        c.require({(s['group'], s['inner_index']) for s in ss}
                  == {(g, i) for g in ('G0', 'G1', 'G2') for i in (0, 1)}, '3mask x2inner group')
        c.require(len({s['query_deployment'] for s in ss}) == 1, 'fixed pseudo deployment within group')
        covered.extend(ids)
    c.require(len(covered) == len(set(covered)) == 120 and set(covered) == set(by_id), 'exact policy-group cover')
    return by_id


def build():
    """Authenticate metadata ancestors and export the narrow source capability."""
    manifest = c.read(c.MANIFEST)
    c.require(manifest['experiment'] == 'MUD1', 'MUD1 registered manifest')
    whitelist = {}
    root = manifest['authority_root']
    register(whitelist, root['path'], root['sha256'], 'metadata', 'MUR1 final receipt selected-branch index')
    final = _metadata(whitelist, root['path'])
    c.require(final.get('passed') is True and final.get('status') == 'complete', 'completed old MUR1 receipt')
    contract_name, science_name = PREFIX + 'contract.json', PREFIX + 'science-complete.json'
    contract = _child(whitelist, root['path'], final, 'contract.json', 'trusted source registration projector')
    science = _child(whitelist, root['path'], final, 'science-complete.json', 'select META branch receipts only')
    c.require(science.get('passed') is True, 'old scientific receipt accepted')
    inventory_name = PREFIX + 'inventory.json'
    register(whitelist, inventory_name, contract['inventory_sha256'], 'metadata',
             'source-only inventory metadata projection', dict(parent=contract_name, field='inventory_sha256'))
    inherited = _metadata(whitelist, inventory_name)
    # No outer scopes, evaluation_entries, fixed-file map, model references, or
    # H capabilities cross this trusted metadata projection boundary.
    tasks = [{k: copy.deepcopy(s[k]) for k in SOURCE_KEYS if k in s}
             for s in contract['scopes'] if s.get('level') == 'source']
    inherited_tasks = [{k: copy.deepcopy(s[k]) for k in SOURCE_KEYS if k in s}
                       for s in inherited['source_tasks']]
    c.require(tasks == inherited_tasks, 'contract/inventory source registration agreement')
    labels = copy.deepcopy(inherited['labels'])
    groups = copy.deepcopy(contract['policy_groups'])
    c.require(groups == inherited['policy_groups'] and labels == manifest['labels'], 'fixed registration agreement')
    registry = validate_registration(tasks, groups, labels)
    model = _child(whitelist, science_name, science, 'meta/models-complete.json', 'META model-seal header only')
    pred = _child(whitelist, science_name, science, 'meta/predictions-complete.json', 'META prediction-seal header only')
    scored = _child(whitelist, science_name, science, 'meta/scoring/complete.json', 'META scored-source receipt')
    policy = _child(whitelist, science_name, science, 'policy/complete.json', 'existing source-only policy receipt')
    contract_sha = whitelist[contract_name]['sha256']
    for marker in (model, pred):
        c.require(marker.get('passed') is True and marker.get('level') == 'meta'
                  and marker.get('models') == 1080 and marker.get('contract_sha256') == contract_sha,
                  'source model/prediction seal header identity')
    c.require(pred.get('rows') == scored.get('rows') == 25920 and pred.get('labels_read') is False,
              'all source predictions sealed before labels')
    c.require(pred.get('models_complete_sha256') == whitelist[PREFIX + 'meta/models-complete.json']['sha256'],
              'source predictions bind source model seal')
    c.require(scored.get('passed') is True and scored.get('level') == 'meta'
              and scored.get('labels_after_all_predictions') is True
              and scored.get('predictions_complete_sha256') == whitelist[PREFIX + 'meta/predictions-complete.json']['sha256']
              and all(scored.get(k) == 0 for k in ('H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')),
              'source score receipt and zero forbidden original reads')
    c.require(policy.get('passed') is True and policy.get('groups') == 20 and policy.get('families') == 3
              and policy.get('policies') == 60 and policy.get('H_reads') == 0
              and policy.get('independent_source_success_claim') is False,
              'existing source-development policy receipt')
    c.require(policy['files'].get(PREFIX + 'meta/scoring/complete.json')
              == whitelist[PREFIX + 'meta/scoring/complete.json']['sha256'], 'policy binds source score receipt')
    known = manifest['known_derived_inputs']
    descriptors = {}
    for key, ancestor, operation in (('META_scored', scored, 'scored'), ('policy_selection', policy, 'selection')):
        spec = known[key]
        c.require(ancestor['files'].get(spec['path']) == spec['sha256'], 'manifest agrees with direct source descendant')
        descriptors[key] = register(whitelist, spec['path'], spec['sha256'], operation,
                                    'frozen source-only derived ' + key,
                                    dict(parent=PREFIX + ('meta/scoring/complete.json' if key == 'META_scored' else 'policy/complete.json'), member_kind='direct'))
    rank = known['prior_ranking_diagnostic']
    descriptors['ranking'] = register(whitelist, rank['path'], rank['sha256'], 'ranking',
                                       'explicit manifest-pinned existing ranking diagnostic',
                                       dict(parent='MUD1 manifest', member_kind='independently_pinned_postrun_input'))
    pilot = [s['id'] for s in tasks if s['outer'] == 0]
    c.require(len(pilot) == 24, 'fixed f0 engineering pilot covers both inner splits')
    return dict(experiment='MUD1', version=manifest['version'], labels=labels,
                source_tasks=tasks, scopes=copy.deepcopy(tasks), scope_registry=registry,
                policy_groups=groups, all_scope_ids=list(registry), pilot_scope_ids=pilot,
                META_scored=descriptors['META_scored'], selection=descriptors['policy_selection'],
                choices_descriptor=descriptors['policy_selection'], ranking=descriptors['ranking'],
                ranking_descriptor=descriptors['ranking'], whitelist=whitelist,
                projection_columns=manifest['projection_columns'],
                unprojected_columns=manifest['all_physical_schema_additional_known_unprojected_columns'],
                physical_rows=25920, counts=manifest['counts'], manifest=manifest,
                manifest_sha256=c.sha(c.MANIFEST), authority_root=copy.deepcopy(root),
                authority_inventory=dict(path=inventory_name, sha256=whitelist[inventory_name]['sha256']),
                original_full_table_authentication='expected_file_SHA256',
                projected_frame_signature_is_original_signature=False,
                actual_H_allowed=False, raw_META_allowed=False, query_pre_allowed=False,
                target_U_training_numeric_allowed=False, training=False)
