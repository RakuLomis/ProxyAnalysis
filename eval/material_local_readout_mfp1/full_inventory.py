"""MFP1 full-source query metadata, following certified producer pointers.

No query payload, historical prediction, model or kernel is opened here.
The new permission is source-development post/labels behind global barriers;
it never imports the historical mixed source/H evaluation implementation.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import PurePosixPath
import hashlib
import common as c
import full_runtime as budget_runtime

ARMS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)
KAPPAS = (1, 10, 100)
POS = ['Z167-POS_x%03d'%i for i in range(167)]
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
FORBIDDEN_POST = {'label_id', 'label', 'truth', 'true_class', 'y', 'is_U', 'content_id'}


def canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'canonical source-query path required')
    p = PurePosixPath(name)
    c.require(not p.is_absolute() and str(p) == name
              and not any(k in ('', '.', '..') for k in name.split('/')), 'source-query alias/traversal rejected')
    return name


def _scopes(cfg):
    values = cfg['source_tasks']; registry = {s['id']: s for s in values}
    c.require(len(registry) == len(values) == 120 and tuple(cfg['labels']) == LABELS,
              'full-source120 fixed labels')
    for sid, scope in registry.items():
        c.require(sid.startswith('source/') and scope['level'] == scope['kind'] == 'source'
                  and scope['target'] == scope['query_deployment'] and scope['target'] not in scope['sources']
                  and scope['excluded_deployment'] not in [scope['target'], *scope['sources']]
                  and len(scope['validation_contents']) == 6
                  and not set(scope['validation_contents']) & set(scope['train_contents']),
                  'registered pseudo-target and globally held source contents')
    return registry


def build(base_cfg, full_contract):
    """Authenticate metadata only; caller seals returned cfg in full contract.

    Required contract handoff: pilot_complete and pilot_verification are exact
    {path,sha256} descriptors established by the authorized recovery controller.
    They are not inferred from freshly observed hashes by this module.
    """
    registry = _scopes(base_cfg); records = []; cache = {}
    c.require(full_contract.get('full_source_authorized') is True
              and full_contract.get('actual_H_allowed') is False
              and full_contract.get('source_query_pre_allowed') is False
              and full_contract.get('target_U_training_numeric_allowed') is False,
              'explicit full-source authorization without H/pre/target-U capability')
    budget_policy=budget_runtime.approved_budget(full_contract)
    c.require(tuple(full_contract.get('seeds', SEEDS)) == SEEDS
              and tuple(full_contract.get('kappas', KAPPAS)) == KAPPAS,
              'fixed three seeds and three local regularizers')

    def meta(name, digest, ancestry):
        canonical(name); c.require(name.endswith('.json'), 'metadata builder opens JSON only')
        key = (name, digest)
        if key not in cache:
            cache[key] = c.auth_json(c.ROOT/name, digest, 'MFP1 full-source metadata ancestry')
            c.event(operation='MFP1_full_source_metadata_read', path=name, sha256=digest,
                    ancestry=ancestry, numerical=False, data_scope='source-provenance-metadata',
                    payload_decoded=False, query_payload_reads=0, H_reads=0)
        records.append(dict(path=name, sha256=digest, ancestry=ancestry, numerical=False))
        return cache[key]

    pilot_desc = deepcopy(full_contract['pilot_complete'])
    pilot = meta(pilot_desc['path'], pilot_desc['sha256'], 'authorized full recovery pilot-complete descriptor')
    c.require(pilot.get('passed') is True and pilot.get('unique_endpoints') == 72
              and pilot.get('source_only') is True and pilot.get('H_reads') == 0,
              'accepted source-only72-endpoint pilot')
    verifier_desc = deepcopy(full_contract['pilot_verification'])
    verifier = meta(verifier_desc['path'], verifier_desc['sha256'], 'authorized independent pilot verification descriptor')
    c.require(verifier.get('passed') is True and verifier.get('parent') == pilot_desc['path']
              and verifier.get('scientific_candidates') == 72 and verifier.get('pilot_scopes') == 4
              and verifier.get('reference_endpoints') == 16 and verifier.get('tensor_decodes') == 0,
              'independent standard-library pilot closure matches accepted source run')
    pilot_base = str(PurePosixPath(pilot_desc['path']).parent)
    for leaf in ('contract.json', 'inventory.json', 'P2-acceptance.json', 'P2-endpoint-registry.json', 'P2-reference-registry.json'):
        name = pilot_base+'/'+leaf
        c.require(name in pilot['files'], 'accepted pilot directly binds '+leaf)
        value = meta(name, pilot['files'][name], dict(parent=pilot_desc['path'], field='files/'+name))
        if leaf == 'inventory.json':
            c.require(value == base_cfg, 'new full source starts from exact authenticated pilot inventory')
        elif leaf == 'P2-acceptance.json':
            c.require(value.get('passed') is True and value.get('unique_candidate_endpoints') == 72,
                      'pilot numerical/permission/engineering acceptance')
        elif leaf == 'P2-endpoint-registry.json':
            c.require(len(value['endpoints']) == 72 and all(e.get('accepted') is True for e in value['endpoints']),
                      'accepted72 historical local endpoints metadata')
        elif leaf == 'P2-reference-registry.json':
            c.require(len(value['references']) == 16 and all(e.get('accepted') is True for e in value['references']),
                      'accepted16 historical OFF references metadata')

    parent = deepcopy(base_cfg['inherited_training_contract'])
    c.require(base_cfg['fixed'].get(parent['path']) == parent['sha256'], 'already authenticated MUR full training contract')
    old = meta(parent['path'], parent['sha256'], dict(parent='pilot source inventory', field='inherited_training_contract'))
    original = {s['id']: s for s in old['scopes'] if s.get('level') == 'source'}
    c.require(set(original) == set(registry), 'same120 original source-query registrations')
    entries = {}; fixed = {}; producer_records = {}; resources = {}
    for sid, scope in registry.items():
        c.guard(); c.require(all(original[sid].get(k) == v for k, v in scope.items()), 'unchanged projected source scope')
        entries[sid] = {}
        for kind in ('post', 'label'):
            d = deepcopy(old['evaluation_entries'][sid][kind])
            c.require(d['kind'] == 'source-query-'+kind and d['level'] == 'source'
                      and d['expected_rows'] == 24, 'typed24-row source-only query descriptor')
            prefix = 'outputs/context-conditional-channel-20261019/run-01/packages/'+sid+'/'
            c.require(d['path'] == prefix+'source-query-'+kind+'.parquet'
                      and d['metadata_path'] == prefix+'source-query-'+kind+'.package.json',
                      'exact registered CC1 source partition; no H/pre sibling')
            for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
                canonical(d[pk]); c.require(old['evaluation_fixed'].get(d[pk]) == d[hk], 'inherited held-member exact digest')
                c.require(d[pk] not in fixed or fixed[d[pk]] == d[hk], 'no source-query SHA conflict')
                fixed[d[pk]] = d[hk]
            resource_path = canonical(d['parent_resource']); resource_sha = d['parent_resource_sha256']
            if resource_path not in resources:
                resources[resource_path] = meta(resource_path, resource_sha,
                    dict(parent=parent['path'], field='evaluation_entries/'+sid+'/'+kind+'/parent_resource'))
            resource = resources[resource_path]
            producer = resource['query_entries'][sid][kind]
            c.require(producer['rows'] == 24 and producer['payload']['capability'] == kind
                      and producer['payload']['numerical'] is True
                      and producer['metadata']['numerical'] is False
                      and producer['payload']['path'] == d['path'] and producer['payload']['sha256'] == d['sha256']
                      and producer['metadata']['path'] == d['metadata_path']
                      and producer['metadata']['sha256'] == d['metadata_sha256'],
                      'closed original producer index directly binds source package and sidecar')
            md = meta(d['metadata_path'], d['metadata_sha256'],
                      dict(parent=resource_path, field='query_entries/'+sid+'/'+kind+'/metadata'))
            columns = [d['source_id']] + (POS if kind == 'post' else ['content_id', 'label_id', 'protocol', 'is_U'])
            c.require(d['columns'] == columns and producer['columns'] == columns
                      and md['role_id'] == sid and md['kind'] == d['kind'] and md['rows'] == 24
                      and md['sha256'] == d['sha256'] and set(columns) <= set(md['columns']),
                      'CC1 producer metadata agrees with closed resource and source-query projection')
            if kind == 'post': c.require(not FORBIDDEN_POST & set(md['columns']), 'post physical metadata excludes labels')
            d['ancestor_contract'] = parent
            d['producer_index'] = dict(path=resource_path, sha256=resource_sha)
            entries[sid][kind] = d
            producer_records[sid+'/'+kind] = dict(package=d['path'], sha256=d['sha256'],
                metadata=d['metadata_path'], metadata_sha256=d['metadata_sha256'],
                source_contract=parent, producer_index=d['producer_index'], payload_opened=False)

    out = deepcopy(base_cfg)
    out.update(full_source_authorized=True, full_authorized=True, authorized_stages=['source-full-training', 'source-post', 'source-score'],
        evaluation_entries=entries, evaluation_fixed=fixed, evaluation_authority_inventory=records,
        source_package_provenance=producer_records, source_only_evaluation=True,
        expected_local_endpoints=4320, expected_OFF_endpoints=480, expected_total_endpoints=4800,
        expected_predictions=115200, evaluation_rows_per_scope=24, seeds=list(SEEDS), kappas=list(KAPPAS),
        pilot_complete=pilot_desc, pilot_verification=verifier_desc,
        source_query_allowed='after_all4320_local_and480_OFF_models_sealed',
        META_post_allowed='after_all4800_source_models_sealed',
        META_label_allowed='after_all115200_source_predictions_sealed',
        actual_H_allowed=False, actual_H_pre_allowed=False, H_label_allowed=False,
        source_query_pre_allowed=False, target_U_training_numeric_allowed=False,
        historical_predictions_allowed=False, historical_scores_allowed=False,
        no_waiting_time_charged=True, inherited_activity_seconds=full_contract['inherited_activity_seconds'],
        full_namespace=budget_policy['namespace'],
        budget_authorization=deepcopy(full_contract.get('budget_authorization')),
        full_source_budget=dict(hard_seconds=budget_policy['hard_seconds'],
            forecast_gate_seconds=budget_policy['forecast_gate_seconds']),
        source_query_metadata_audit=dict(passed=True, source_scopes=120, packages=240,
            producer_index_authenticated=True, payload_reads=0, label_payload_reads=0, post_payload_reads=0,
            model_or_kernel_reads=0, query_pre_reads=0, H_reads=0, target_U_training_numeric_reads=0))
    out['query_capability_sha256'] = hashlib.sha256(c.data_bytes(dict(
        source_tasks=out['source_tasks'], labels=out['labels'], evaluation_entries=entries,
        evaluation_fixed=fixed, pilot_complete=pilot_desc, pilot_verification=verifier_desc))).hexdigest()
    c.event(operation='MFP1_full_source_query_metadata_registered', numerical=False, source_scopes=120,
            package_descriptors=240, post_payload_reads=0, label_payload_reads=0,
            model_reads=0, kernel_reads=0, query_pre_reads=0, H_reads=0, target_U_training_numeric_reads=0)
    return out
