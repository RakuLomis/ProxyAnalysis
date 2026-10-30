"""WVI1 certified existing-cache-only reader; no generator or optimizer entry.

Training reads and post/label reads are separate capabilities. Query inputs are
opened only after this run's own model barrier; labels only after its predictions.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import os
import re
import time


BASE = 'outputs/spectral-transfer-validation-stv1/run-01'
REPORT_SHA = 'c587f12890da227897a64e03f8a0fc9ce8f4e06f2d1f0248fce9c2c6113d2e5e'
FULL_CONTRACT_SHA = 'b4e63d690a87540a30c1f334a5df604841bb6895958dcff59edb409d3f9747fe'
PVD_COMPLETE_SHA = '6fdc0d0609877ad7c39a4298028a3435da15a2adae3791a933db3172af0d1eb3'
MATERIALS = ('SRC-RP0', 'SRC-RG0')
REFERENCES = ('SRC-RP0', 'SRC-RG0', 'RR', 'S')
OWN = 'outputs/within-parent-spectral-intervention-wvi1/run-01'
POST_COLUMNS = ['visit_id', *['Z167-POS_x%03d' % i for i in range(167)]]
LABEL_COLUMNS = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']
SEEDS = (2026102701, 2026102702, 2026102703)
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')


def require(condition, message):
    if not bool(condition):
        raise RuntimeError(message)


def fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = ('\\\\?\\UNC\\' + value[2:]) if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def normalized_relative(root, path):
    root = fs(root).resolve()
    path = Path(path)
    target = fs(path if path.is_absolute() else root / path).resolve()
    try:
        return target.relative_to(root).as_posix()
    except ValueError as exc:
        raise RuntimeError('WVI1 path escapes workspace') from exc


def file_sha(path, guard=None):
    digest = hashlib.sha256()
    with fs(path).open('rb') as stream:
        while True:
            if guard is not None:
                guard()
            block = stream.read(2 * 1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _digest(value):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value),
            'WVI1 invalid producer SHA256')
    return value


def model_key(material, rule, seed):
    return '%s|%s|%d' % (material, rule, int(seed))


def _compact_endpoint(endpoint):
    """Keep original identity and scalar optimizer facts, not repeated history.

    Complete accepted history remains authenticated by metadata_path and
    metadata_sha256 and is read by load_reference before numerical reuse.
    Values are selected without recomputation, rounding or changed acceptance.
    """
    value = dict(endpoint)
    value['optimizer'] = {key: item for key,item in endpoint['optimizer'].items()
                          if item is None or isinstance(item, (str,int,float,bool))}
    require(value['optimizer'].get('accepted') is True and 'objective' in value['optimizer'],
            'WVI1 scalar optimizer summary retains acceptance and objective')
    value['optimizer_storage'] = 'scalar-summary; full-history-in-authenticated-metadata'
    return value


def build_inventory(root, event_callback=None, guard_callback=None):
    """Authenticate metadata and register expected numerical bytes, no decoding.

    SHA expectations come from a pinned completed report and its receipt chain.
    Numerical file content is checked immediately before a Reader decodes it.
    """
    root = fs(root).resolve()
    events = event_callback or (lambda record: None)
    guard = guard_callback or (lambda: None)
    inventory = {}

    def add(path, expected, authority, numerical=False, capability='training'):
        guard()
        key = normalized_relative(root, path)
        expected = _digest(expected)
        absolute = fs(root / key)
        require(absolute.is_file(), 'WVI1 required existing input missing: ' + key)
        descriptor = dict(path=key, sha256=expected, authority=authority,
                          numerical=bool(numerical), capability=capability, bytes=absolute.stat().st_size)
        if key in inventory:
            require(inventory[key]['sha256'] == expected,
                    'WVI1 conflicting producer digest: ' + key)
        else:
            inventory[key] = descriptor
        return dict(descriptor)

    def metadata(path, expected, authority):
        descriptor = add(path, expected, authority)
        require(file_sha(root / descriptor['path'], guard) == descriptor['sha256'],
                'WVI1 metadata SHA mismatch: ' + descriptor['path'])
        with fs(root / descriptor['path']).open('r', encoding='utf-8-sig') as stream:
            value = json.load(stream)
        events(dict(operation='metadata_read', numerical=False, purpose=authority,
                    path=descriptor['path'], sha256=descriptor['sha256'], accepted=True))
        return value

    def child(parent, path, authority):
        key = normalized_relative(root, path)
        require(key in parent.get('files', {}), 'WVI1 receipt missing direct member: ' + key)
        return metadata(key, parent['files'][key], authority)

    report = metadata(BASE + '/full/reports/complete.json', REPORT_SHA,
                      'pinned completed STV1 report receipt')
    require(report.get('passed') is True and report.get('full_experiment_complete') is True,
            'WVI1 STV1 report not complete')
    pvd = metadata('outputs/parent-view-spectral-dispersion-pvd1/run-01/complete.json', PVD_COMPLETE_SHA,
                   'pinned completed PVD1 diagnostic receipt')
    require(pvd.get('passed') is True and pvd.get('status') == 'complete'
            and pvd['completed_tasks'] == 120 and pvd['new_fits'] == pvd['new_generations'] == 0,
            'WVI1 prior PVD1 diagnostic complete without fitting or generation')
    full = metadata(BASE + '/full/contract.json', FULL_CONTRACT_SHA,
                    'pinned STV1 full scientific contract')
    require(any(x['path'] == BASE + '/full/contract.json' and x['sha256'] == FULL_CONTRACT_SHA
                for x in report['immutable_runtime_inputs']), 'WVI1 report/full contract anchor')
    require(full.get('actual_H_allowed') is False and full.get('target_U_training_allowed') is False
            and full.get('source_query_pre_allowed') is False,
            'WVI1 inherited forbidden capability flags')

    # Only query *receipt metadata* is traversed to reach the globally sealed models.
    # No prediction, query-feature, query-label or other query numeric path is registered.
    query_receipt = child(report, BASE + '/full/query-diagnostics/complete.json',
                          'completed STV1 query metadata authenticates prediction barrier')
    require(query_receipt.get('passed') is True
            and query_receipt['contract_sha256'] == FULL_CONTRACT_SHA,
            'WVI1 completed query receipt metadata identity')
    predictions = metadata(BASE + '/full/predictions-complete.json',
                           query_receipt['predictions_complete_sha256'],
                           'STV1 frozen prediction barrier metadata only')
    require(predictions.get('passed') is True and predictions['contract_sha256'] == FULL_CONTRACT_SHA,
            'WVI1 prediction barrier metadata identity')
    models = metadata(BASE + '/full/models-complete.json', predictions['models_complete_sha256'],
                      'STV1 complete models/formulas receipt')
    require(models.get('passed') is True and models['contract_sha256'] == FULL_CONTRACT_SHA
            and models['models'] == 3360 and models['source_tasks'] == 120,
            'WVI1 completed STV1 global model scope')

    tasks = full['source_tasks']
    byid = {task['id']: task for task in tasks}
    require(len(tasks) == len(byid) == 120 and len(full['pilot_source_ids']) == 12
            and set(full['pilot_source_ids']) <= set(byid)
            and tuple(full['seeds']) == SEEDS and full['M'] == 8,
            'WVI1 fixed source task and seed inventory')
    global_endpoints = {}
    for endpoint in models['endpoint_registry']:
        key = (endpoint['source_task_id'], endpoint['material'], endpoint['rule'], int(endpoint.get('seed') or 0))
        require(key not in global_endpoints, 'WVI1 duplicate globally sealed endpoint')
        global_endpoints[key] = endpoint
    require(len(global_endpoints) == 3360, 'WVI1 global endpoint coverage')

    anchors = full['source_anchors']
    for path, expected in anchors.items():
        descriptor = add(path, expected, 'STV1 certified pure original numerical implementation')
        require(file_sha(root/path, guard) == expected, 'WVI1 unchanged numerical source')
        events(dict(operation='source_hash', numerical=False, purpose=descriptor['authority'],
                    path=descriptor['path'], sha256=expected, accepted=True))
    old_prediction_path = BASE + '/full/predictions/visits.parquet'
    require(predictions['rows'] == 80640 and predictions.get('labels_read') is False
            and old_prediction_path in predictions['files'], 'WVI1 certified old label-free predictions')
    old_predictions = add(old_prediction_path, predictions['files'][old_prediction_path],
                          'STV1 frozen label-free predictions after own model gate', True, 'post')
    old_branches = []

    entries = {}
    for task in tasks:
        guard()
        tid = task['id']
        branch_path = BASE + '/full/predictions/' + tid + '/branches.parquet'
        require(branch_path in predictions['files'], 'WVI1 old unlabelled branch direct global member')
        old_branches.append(add(branch_path, predictions['files'][branch_path],
                                'STV1 frozen label-free branches after own model gate', True, 'post'))
        require(task['kind'] == 'source' and len(task['sources']) == 2
                and len(task['train_contents']) == 18 and len(task['U_contents']) == 6
                and len(task['missing']) == 2
                and not set(task['train_contents']) & set(task['validation_contents'])
                and task['query_deployment'] not in task['sources']
                and task['excluded_deployment'] not in [*task['sources'], task['query_deployment']],
                'WVI1 original source training isolation')
        prefix = BASE + '/materials/' + tid
        material_complete = child(models, prefix + '/complete.json', 'STV1 globally certified final training material')
        require(material_complete.get('passed') is True and material_complete['task_id'] == tid
                and material_complete['readout_t'] == 4.0 and material_complete['kappa'] == 1.0
                and set(material_complete['materials']) == {'SRC-RP0', 'SRC-RG0', 'RR', 'S'},
                'WVI1 exact final training material identity')
        bundle_side = child(material_complete, prefix + '/bundle.json', 'STV1 material direct sidecar')
        require(bundle_side['task_id'] == tid and bundle_side['readout_t'] == 4.0,
                'WVI1 final bundle sidecar identity')
        bundle_path = prefix + '/bundle.pt'
        require(bundle_side['sha256'] == material_complete['files'][bundle_path],
                'WVI1 bundle sidecar/direct member digest equality')
        bundle = add(bundle_path, material_complete['files'][bundle_path],
                     'STV1 final material receipt direct numerical member', True)

        moment_prefix = BASE + '/training-moments/' + tid
        moments = child(models, moment_prefix + '/complete.json', 'STV1 globally certified training moments')
        require(moments.get('passed') is True and moments['source_task_id'] == tid
                and moments['feature_rows'] == 72 and moments['score_rows'] == 168
                and moments.get('query_reads') == 0 and moments.get('actual_H_reads') == 0
                and moments.get('source_query_pre_reads') == 0
                and moments.get('target_U_training_numeric_reads') == 0,
                'WVI1 source-only training moment receipt identity')
        moment_descriptors = {}
        for name in ['training-feature-moments.parquet', 'training-score-moments.parquet']:
            path = moment_prefix + '/' + name
            require(path in moments['files'] and models['files'][path] == moments['files'][path],
                    'WVI1 global/direct training-moment digest equality')
            moment_descriptors[name] = add(path, moments['files'][path], 'STV1 frozen training moment matrix', True)
        registry_path = BASE + '/models/' + tid + '/registry.json'
        registry = child(moments, registry_path, 'STV1 frozen training-moment model registry')
        require(moments['model_registry_sha256'] == moments['files'][registry_path]
                and models['files'].get(registry_path) == moments['files'][registry_path]
                and len(registry['endpoints']) == 28, 'WVI1 model registry direct/global identity')
        selected = {}
        for endpoint in registry['endpoints']:
            if not (endpoint['material'] in REFERENCES and endpoint['rule'] == 'F'
                    or endpoint['material'] in MATERIALS and endpoint['rule'] == 'L'):
                continue
            seed = int(endpoint.get('seed') or 0)
            require(((endpoint['rule'] == 'L' and seed == 0) or (endpoint['rule'] == 'F' and seed in SEEDS))
                    and endpoint['source_task_id'] == tid and endpoint['accepted'] is True
                    and endpoint['optimizer']['accepted'] is True,
                    'WVI1 selected frozen endpoint qualification')
            global_endpoint = global_endpoints[(tid, endpoint['material'], endpoint['rule'], seed)]
            for field in ['path', 'sha256', 'metadata_path', 'metadata_sha256', 'fingerprint']:
                require(endpoint[field] == global_endpoint[field], 'WVI1 registry/global endpoint ' + field)
            require(models['files'].get(endpoint['path']) == endpoint['sha256']
                    and models['files'].get(endpoint['metadata_path']) == endpoint['metadata_sha256'],
                    'WVI1 frozen endpoint direct global digest')
            model_descriptor = add(endpoint['path'], endpoint['sha256'], 'STV1 frozen WVI1 reference parameter', True)
            side_descriptor = add(endpoint['metadata_path'], endpoint['metadata_sha256'], 'STV1 frozen endpoint sidecar')
            selected[model_key(endpoint['material'], endpoint['rule'], seed)] = dict(
                model=model_descriptor, metadata=side_descriptor, material=endpoint['material'],
                rule=endpoint['rule'], seed=seed, fingerprint=endpoint['fingerprint'],
                source_task_id=tid, design='O', endpoint=_compact_endpoint(endpoint))
        require(len(selected) == 14, 'WVI1 exactly fourteen required references per source task')
        query = {}
        for kind, columns in [('post', POST_COLUMNS), ('label', LABEL_COLUMNS)]:
            name = 'source-query-' + kind
            qentry = full['source_entries'][tid]['packages'][name]
            expected_side = qentry.get('metadata_sha256') or full['fixed'][qentry['metadata_path']]
            qmeta = metadata(qentry['metadata_path'], expected_side, 'STV1 certified query ' + kind + ' metadata only')
            require(qmeta['role_id'] == tid and qmeta['kind'] == name and qmeta['rows'] == 24
                    and qmeta['sha256'] == qentry['sha256'] and set(columns) <= set(qmeta['columns']),
                    'WVI1 exact original source query partition schema')
            require('/packages/source/' in qentry['path'] and Path(qentry['path']).name == name + '.parquet',
                    'WVI1 no inferred query/H path')
            query[kind] = dict(payload=add(qentry['path'], qentry['sha256'],
                                'original source-query-' + kind + ' under own gate', True,
                                'post' if kind == 'post' else 'label'),
                               metadata=inventory[qentry['metadata_path']], columns=columns, rows=24)
        entries[tid] = dict(bundle=bundle, bundle_complete=inventory[prefix + '/complete.json'],
                            bundle_metadata=inventory[prefix + '/bundle.json'],
                            moments_complete=inventory[moment_prefix + '/complete.json'],
                            registry=inventory[registry_path], models=selected,
                            feature_moments=moment_descriptors['training-feature-moments.parquet'],
                            score_moments=moment_descriptors['training-score-moments.parquet'],
                            training_fingerprints=moments['training_fingerprints'],
                            generation_inputs=material_complete['generation_inputs'], query=query)

    allowed = {key: value['sha256'] for key, value in inventory.items()
               if value['numerical'] and value['capability'] == 'training'}
    return dict(version='WVI1-certified-existing-inputs-v1', tasks=tasks,
                source_tasks=tasks, pilot_source_ids=full['pilot_source_ids'], seeds=list(SEEDS),
                materials=list(MATERIALS), labels=list(LABELS), entries=entries,
                numerical_allowlist=allowed, inventory=list(inventory.values()),
                source_anchors=anchors,
                reference_endpoints=[dict(source_task_id=value['source_task_id'],material=value['material'],
                                           design='O',rule=value['rule'],seed=value['seed'],
                                           path=value['model']['path'],sha256=value['model']['sha256'],
                                           metadata_path=value['metadata']['path'],metadata_sha256=value['metadata']['sha256'])
                                     for e in entries.values() for value in e['models'].values()],
                old_unlabelled_predictions=old_predictions, query_entries={t:e['query'] for t,e in entries.items()},
                old_unlabelled_branches=old_branches,
                roles=full['roles'], expected_query_contents=full['expected_query_contents'],
                expected_query_visits=288,
                anchors=dict(report_receipt=REPORT_SHA, full_contract=FULL_CONTRACT_SHA,
                             models_complete=predictions['models_complete_sha256'], pvd1_complete=PVD_COMPLETE_SHA),
                retained_historical_audit_gaps=full['retained_historical_audit_gaps'],
                no_new_generator=True, new_training_authorized=True,
                actual_H_allowed=False, source_query_numeric_allowed='after-own-model-and-prediction-gates',
                target_U_training_numeric_allowed=False)


class Reader:
    """Allowlisted, hash-before-decode reader with strict training identities."""

    def __init__(self, root, cfg, event_callback=None, guard_callback=None):
        self.root = fs(root).resolve()
        self.cfg = cfg
        self.event = event_callback or (lambda record: None)
        self.guard = guard_callback or (lambda: None)
        self.task_by_id = {task['id']: task for task in cfg['tasks']}
        self._last_bundle = None
        self._gates = {}

    def authorize(self, path):
        """Reject unknown numerical paths before stat, hash, or decoder access."""
        key = normalized_relative(self.root, path)
        if key not in self.cfg['numerical_allowlist']:
            self.event(dict(operation='numeric_rejected', path=key, numerical=False,
                            accepted=False, reason='not_in_frozen_training_allowlist'))
            raise RuntimeError('WVI1 numerical path not authorized: ' + key)
        return key

    def _verify(self, descriptor, numerical=False):
        self.guard()
        key = normalized_relative(self.root, descriptor['path'])
        if numerical:
            require(self.authorize(key) == key
                    and self.cfg['numerical_allowlist'][key] == descriptor['sha256'],
                    'WVI1 numerical descriptor/capability mismatch')
        require(fs(self.root / key).is_file(), 'WVI1 missing frozen input: ' + key)
        require(file_sha(self.root / key, self.guard) == descriptor['sha256'],
                'WVI1 frozen input SHA mismatch: ' + key)
        return fs(self.root / key)

    def _meta(self, descriptor, purpose):
        path = self._verify(descriptor)
        with path.open('r', encoding='utf-8-sig') as stream:
            value = json.load(stream)
        self.event(dict(operation='metadata_read', path=descriptor['path'], numerical=False,
                        sha256=descriptor['sha256'], purpose=purpose, accepted=True))
        return value

    def _tensor(self, descriptor, purpose):
        import torch
        started = time.perf_counter()
        path = self._verify(descriptor, numerical=True)
        self.guard()
        value = torch.load(path, map_location='cuda', weights_only=True)
        self.event(dict(operation='tensor_read', path=descriptor['path'], numerical=True,
                        sha256=descriptor['sha256'], purpose=purpose, accepted=True,
                        seconds=time.perf_counter() - started))
        self.guard()
        return value

    def _table(self, taskid, name, expected_rows):
        import pandas as pd
        descriptor = self.cfg['entries'][taskid][name]
        path = self._verify(descriptor, numerical=True)
        self.guard()
        value = pd.read_parquet(path)
        self.event(dict(operation='training_moments_read', path=descriptor['path'], numerical=True,
                        sha256=descriptor['sha256'], purpose=name, accepted=True, rows=len(value)))
        require(len(value) == expected_rows and set(value['source_task_id']) == {taskid}
                and set(value['cohort']) == {'training'} and set(value['class_id']) == set(range(6)),
                'WVI1 frozen training moment table scope')
        return value

    def load_bundle(self, taskid):
        import numpy as np
        import torch
        require(taskid in self.task_by_id and taskid in self.cfg['entries'], 'WVI1 unknown source task')
        task = self.task_by_id[taskid]
        entry = self.cfg['entries'][taskid]
        meta = self._meta(entry['bundle_metadata'], 'WVI1 final training material sidecar')
        require(meta['sha256'] == entry['bundle']['sha256'] and meta['task_id'] == taskid,
                'WVI1 bundle numerical/sidecar agreement')
        bundle = self._tensor(entry['bundle'], 'WVI1 frozen final source training material only')
        require(bundle['task_id'] == taskid and bundle['role_id'] == taskid
                and bundle['t'] == 4.0 and bundle['kappa'] == 1.0
                and bundle['generation_inputs'] == entry['generation_inputs'],
                'WVI1 decoded final material scope and origin')
        for field in ['mu', 'scale']:
            item = bundle[field]
            require(item.shape == (167,) and item.is_cuda and item.dtype == torch.float64
                    and bool(torch.isfinite(item).all()), 'WVI1 original source ' + field)
        require(bool((bundle['scale'] > 0).all()), 'WVI1 positive original source scale')
        basis = bundle['basis']
        require(basis['version'] == 'PSD1-discriminative-RFF-v1' and basis['scope_id'] == taskid
                and basis['pairs'] == 32 and basis['input_dimensions'] == 167,
                'WVI1 original frozen Fourier basis')
        for seed in SEEDS:
            omega = basis['seedmaps'][str(seed)]['omega']
            require(omega.shape == (32, 167) and omega.is_cuda and omega.dtype == torch.float64
                    and bool(torch.isfinite(omega).all()), 'WVI1 original frozen seed frequency')

        parent_sets = []
        for material in MATERIALS:
            self.guard()
            data = bundle['datasets'][material]
            x, y, mass = data['x'], data['y'], data['mass']
            require(x.shape == (432, 167) and y.shape == mass.shape == (432,)
                    and x.is_cuda and y.is_cuda and mass.is_cuda
                    and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long
                    and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
                    and bool((mass > 0).all()), 'WVI1 exact source material tensor schema')
            require(float((mass.sum() - 1).abs()) <= 1e-12
                    and float((torch.nn.functional.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) <= 1e-12
                    and float((mass[:48] - 1/72).abs().max()) <= 1e-12
                    and float((mass[48:] - 1/1152).abs().max()) <= 1e-12,
                    'WVI1 unchanged original row and class masses')
            require(data['t'] == 4.0 and data['arm'] == material
                    and torch.equal(data['mu'], bundle['mu']) and torch.equal(data['scale'], bundle['scale']),
                    'WVI1 source coordinate identity')
            digest = hashlib.sha256()
            for key, array in [('x', x), ('y', y), ('mass', mass), ('mu', bundle['mu']), ('scale', bundle['scale'])]:
                digest.update(key.encode())
                digest.update(array.detach().cpu().contiguous().numpy().tobytes())
            digest.update(str(float(data['t'])).encode())
            require(digest.hexdigest() == data['fingerprint'] == data['training_fingerprint']
                    == entry['training_fingerprints'][material], 'WVI1 original training fingerprint replay')
            members = data['members']
            require(len(members) == 432 and [int(row['row_index']) for row in members] == list(range(432)),
                    'WVI1 exact row-member mapping')
            require(all(row['slot_type'] == 'real-C' for row in members[:48])
                    and all(row['slot_type'] == 'generated-source-U' for row in members[48:]),
                    'WVI1 C/U original slot separation')
            y_cpu = y.detach().cpu().numpy()
            by_parent = {}
            for index, row in enumerate(members[48:], 48):
                require(row['source_task_id'] == taskid and row['parent_token'] == row['visit_token']
                        and row['source_deployment'] == row['protocol'] and row['source_deployment'] in task['sources']
                        and row['content_id'] in task['U_contents'] and int(row['class_id']) in task['missing']
                        and int(row['class_id']) == int(y_cpu[index])
                        and row['label_id'] == LABELS[int(y_cpu[index])] and int(row['flow_count']) > 0,
                        'WVI1 generated parent lineage')
                by_parent.setdefault(str(row['parent_token']), []).append(row)
            require(len(by_parent) == 48, 'WVI1 forty-eight source-U parents')
            support = {}
            for parent, rows in by_parent.items():
                require(sorted(int(row['view']) for row in rows) == list(range(8)), 'WVI1 exact M8 membership')
                for key in ['source_deployment', 'content_id', 'class_id', 'label_id', 'flow_count']:
                    require(len({row[key] for row in rows}) == 1, 'WVI1 mixed parent ' + key)
                first = rows[0]
                key = (first['source_deployment'], first['content_id'], int(first['class_id']))
                support[key] = support.get(key, 0) + 1
            require(len(support) == 12 and all(count == 4 for count in support.values())
                    and all(sum(int(row['class_id']) == label for row in members[48:]) == 192 for label in task['missing']),
                    'WVI1 3contents/2source deployments/4repeats/8views support')
            parent_sets.append({parent: (rows[0]['source_deployment'], rows[0]['content_id'], int(rows[0]['class_id']))
                                for parent, rows in by_parent.items()})
        require(parent_sets[0] == parent_sets[1], 'WVI1 P/G exact shared parent identity')
        for material, rows in [('RR', 96), ('S', 336)]:
            data = bundle['datasets'][material]
            x, y, mass = data['x'], data['y'], data['mass']
            require(x.shape == (rows, 167) and y.shape == mass.shape == (rows,)
                    and x.is_cuda and mass.is_cuda and y.is_cuda
                    and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long
                    and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
                    and bool((mass > 0).all()), 'WVI1 exact real reference training schema')
            require(float((mass.sum()-1).abs()) <= 1e-12
                    and float((torch.nn.functional.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) <= 1e-12,
                    'WVI1 real reference original class masses')
            digest = hashlib.sha256()
            for key, array in [('x',x),('y',y),('mass',mass),('mu',bundle['mu']),('scale',bundle['scale'])]:
                digest.update(key.encode()); digest.update(array.detach().cpu().contiguous().numpy().tobytes())
            digest.update(str(float(data['t'])).encode())
            require(digest.hexdigest() == data['fingerprint'] == data['training_fingerprint']
                    == entry['training_fingerprints'][material], 'WVI1 real reference training fingerprint')
        self._last_bundle = (taskid, bundle)
        return bundle

    def read_feature_moments(self, taskid):
        return self._table(taskid, 'feature_moments', 72)

    def read_score_moments(self, taskid):
        return self._table(taskid, 'score_moments', 168)

    def load_reference(self, taskid, material, rule, seed=0):
        import torch
        seed = int(seed or 0)
        key = model_key(material, rule, seed)
        require(taskid in self.task_by_id and key in self.cfg['entries'][taskid]['models'],
                'WVI1 model not in fixed frozen projection matrix')
        require(self._last_bundle is not None and self._last_bundle[0] == taskid,
                'WVI1 material coordinate must be authenticated before frozen model')
        bundle = self._last_bundle[1]
        descriptor = self.cfg['entries'][taskid]['models'][key]
        meta = self._meta(descriptor['metadata'], 'WVI1 frozen reference accepted endpoint metadata')
        require(meta['sha256'] == descriptor['model']['sha256']
                and meta['fingerprint'] == descriptor['fingerprint']
                and meta['optimizer']['accepted'] is True
                and meta['source_task_id'] == taskid and meta['material'] == material
                and meta['rule'] == rule and int(meta.get('seed') or 0) == seed
                and meta['t'] == 4.0 and meta['kappa'] == (None if rule == 'L' else 1.0)
                and meta['optimizer']['lambda_x'] == .0025
                and meta['optimizer']['lambda_F'] == (None if rule == 'L' else .0025)
                and meta['optimizer']['bias_regularized'] is False,
                'WVI1 frozen model metadata identity')
        state = self._tensor(descriptor['model'], 'WVI1 frozen reference parameter only')
        weight, bias = state['weight'], state['bias']
        require(weight.shape == (6, 167 if rule == 'L' else 231) and bias.shape == (6,)
                and weight.is_cuda and bias.is_cuda and weight.dtype == bias.dtype == torch.float64
                and bool(torch.isfinite(weight).all()) and bool(torch.isfinite(bias).all()),
                'WVI1 accepted original CUDA64 J/F parameter schema')
        for field in ['mu', 'scale']:
            if field in state:
                require(torch.equal(state[field], bundle[field]), 'WVI1 frozen model source ' + field)
        if rule == 'F' and 'omega' in state:
            require(torch.equal(state['omega'], bundle['basis']['seedmaps'][str(seed)]['omega']),
                    'WVI1 frozen model spectral frequency coordinate')
        return state

    load_model = load_reference

    def reference_entry(self, taskid, material, rule, seed=0):
        descriptor = self.cfg['entries'][taskid]['models'][model_key(material,rule,int(seed or 0))]
        return dict(descriptor['endpoint'], design='O', seed=int(seed or 0),
                    old_endpoint_id='::'.join([taskid,material,rule,str(int(seed or 0))]))

    def _gate(self, path, kind):
        """Validate own closed global matrix before any post or label decoding."""
        self.guard()
        require(kind in ('models','predictions'), 'WVI1 gate kind')
        key = normalized_relative(self.root, path)
        require(key == OWN + '/' + kind + '-complete.json', 'WVI1 only own global barrier path')
        contract_path = self.root/OWN/'contract.json'
        require(fs(contract_path).is_file() and fs(self.root/key).is_file(), 'WVI1 missing own contract/barrier')
        contract_sha = file_sha(contract_path,self.guard)
        digest = file_sha(self.root/key,self.guard)
        cache = self._gates.get(kind)
        if cache and cache[0] == (digest, contract_sha):
            return cache[1], digest
        with fs(self.root/key).open('r',encoding='utf-8-sig') as stream:
            receipt = json.load(stream)
        require(receipt.get('passed') is True and receipt['contract_sha256'] == contract_sha
                and receipt['source_tasks'] == 120 and receipt['models'] == 3840
                and set(receipt['source_task_ids']) == set(self.task_by_id), 'WVI1 exact own barrier scope')
        if kind == 'models':
            entries = receipt['endpoint_registry']
            expected = set()
            for tid in self.task_by_id:
                for material in MATERIALS:
                    expected.add((tid,material,'O','L',0))
                    for design in ('O','W50','W0','T50'):
                        for seed in SEEDS:
                            expected.add((tid,material,design,'F',seed))
                for material in ('RR','S'):
                    for seed in SEEDS:
                        expected.add((tid,material,'O','F',seed))
            observed = [(e['source_task_id'],e['material'],e['design'],e['rule'],int(e.get('seed') or 0)) for e in entries]
            require(len(observed) == 3840 and len(set(observed)) == 3840 and set(observed) == expected,
                    'WVI1 3840 exact own model endpoint identities')
            for endpoint in entries:
                require(receipt['files'].get(endpoint['path']) == endpoint['sha256']
                        and receipt['files'].get(endpoint['metadata_path']) == endpoint['metadata_sha256'],
                        'WVI1 endpoint model and metadata bound by own global barrier')
        else:
            _, models_digest = self._gate(self.root/OWN/'models-complete.json','models')
            require(receipt['rows'] == 92160 and receipt.get('labels_read') is False
                    and receipt['models_complete_sha256'] == models_digest,
                    'WVI1 all 92160 predictions precede labels')
        for member, expected_digest in receipt['files'].items():
            relative = normalized_relative(self.root,member)
            require(file_sha(self.root/relative,self.guard) == expected_digest, 'WVI1 own barrier member hash mismatch: '+relative)
        self.event(dict(operation='own_barrier_read',path=key,sha256=digest,numerical=False,
                        accepted=True,kind=kind,contract_sha256=contract_sha))
        self._gates[kind] = ((digest,contract_sha),receipt)
        return receipt,digest

    def _gated_table(self, descriptor, columns, models_barrier=None, predictions_barrier=None, operation='source_query_post'):
        import pyarrow.parquet as pq
        kind = 'predictions' if predictions_barrier is not None else 'models'
        barrier = predictions_barrier if predictions_barrier is not None else models_barrier
        _, barrier_sha = self._gate(barrier,kind)
        phase = 'label' if kind == 'predictions' else 'post'
        require(descriptor['capability'] == phase and descriptor['numerical'] is True,
                'WVI1 typed query capability mismatch')
        key = normalized_relative(self.root,descriptor['path'])
        known = self.cfg['old_unlabelled_predictions'] if operation == 'old_unlabelled_predictions' else None
        if operation == 'old_unlabelled_branches':
            known = next((value for value in self.cfg['old_unlabelled_branches'] if value['path']==key),None)
        elif operation.startswith('source_query_'):
            qkind = 'label' if phase == 'label' else 'post'
            known = next((entry[qkind]['payload'] for entry in self.cfg['query_entries'].values()
                          if entry[qkind]['payload']['path']==key),None)
        require(known is not None and known == descriptor, 'WVI1 query descriptor must be registered before execution')
        require(file_sha(self.root/key,self.guard) == descriptor['sha256'], 'WVI1 gated numerical SHA mismatch')
        table = pq.ParquetFile(fs(self.root/key))
        schema = table.schema_arrow.names
        if phase == 'post':
            require(not {'truth','is_U','label_id','y','content_id'}.intersection(schema),
                    'WVI1 post-derived table cannot contain truth/semantic fields')
        require(set(columns) <= set(schema), 'WVI1 typed query required columns')
        frame = table.read(columns=columns).to_pandas()
        self.event(dict(operation=operation,path=key,sha256=descriptor['sha256'],numerical=True,
                        purpose='WVI1 after-own-'+kind+'-barrier',accepted=True,rows=len(frame),columns=columns,
                        barrier=normalized_relative(self.root,barrier),barrier_sha256=barrier_sha))
        self.guard()
        return frame

    def load_query_post(self, taskid, models_barrier):
        import numpy as np
        require(taskid in self.task_by_id, 'WVI1 unknown source query task')
        entry = self.cfg['query_entries'][taskid]['post']
        frame = self._gated_table(entry['payload'],POST_COLUMNS,models_barrier=models_barrier)
        require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any(),
                'WVI1 source query post exact24 finite rows')
        frame = frame.rename(columns={name:'x%03d'%i for i,name in enumerate(POST_COLUMNS[1:])})
        require(list(frame)==['visit_id',*['x%03d'%i for i in range(167)]]
                and np.isfinite(frame.iloc[:,1:].to_numpy(float)).all(), 'WVI1 post-only 167 numerical inference schema')
        return frame

    def load_query_labels(self, taskid, predictions_barrier):
        import numpy as np
        require(taskid in self.task_by_id, 'WVI1 unknown source label task')
        task = self.task_by_id[taskid]
        entry = self.cfg['query_entries'][taskid]['label']
        frame = self._gated_table(entry['payload'],LABEL_COLUMNS,predictions_barrier=predictions_barrier,
                                  operation='source_query_label')
        y = frame.label_id.map(dict(zip(LABELS,range(6))))
        require(len(frame)==24 and frame.visit_id.is_unique and not frame.isna().any().any() and y.notna().all()
                and set(frame.content_id)==set(task['validation_contents'])
                and not set(frame.content_id)&set(task['train_contents'])
                and frame.groupby('content_id').size().eq(4).all()
                and set(frame.protocol)=={task['query_deployment']} and set(y)==set(range(6))
                and int(frame.is_U.sum())==8 and np.array_equal(frame.is_U.to_numpy(bool),np.isin(y,task['missing'])),
                'WVI1 postseal labels match source scope and six held contents')
        return frame

    def load_old_unlabelled_predictions(self, models_barrier):
        columns = ['endpoint_id','source_task_id','parent_role_id','role_target','query_deployment','group',
                   'material','rule','seed','visit_id','prediction',
                   *['score%d'%i for i in range(6)],*['logp%d'%i for i in range(6)],*['p%d'%i for i in range(6)]]
        frame = self._gated_table(self.cfg['old_unlabelled_predictions'],columns,models_barrier=models_barrier,
                                   operation='old_unlabelled_predictions')
        require(len(frame)==80640 and frame.endpoint_id.nunique()==3360 and frame.visit_id.nunique()==288
                and not frame.duplicated(['endpoint_id','visit_id']).any(), 'WVI1 exact old unlabelled reference prediction source')
        return frame

    def load_old_unlabelled_branches(self, models_barrier):
        import pandas as pd
        columns = ['endpoint_id','source_task_id','parent_role_id','role_target','query_deployment','group',
                   'material','rule','seed', 'visit_id',*['linear%d'%i for i in range(6)],*['Fourier%d'%i for i in range(6)]]
        frames = [self._gated_table(descriptor,columns,models_barrier=models_barrier,
                                    operation='old_unlabelled_branches') for descriptor in self.cfg['old_unlabelled_branches']]
        value = pd.concat(frames,ignore_index=True)
        require(len(value)==80640 and value.endpoint_id.nunique()==3360 and value.visit_id.nunique()==288
                and not value.duplicated(['endpoint_id','visit_id']).any(), 'WVI1 exact old unlabelled branch source')
        return value


def permission_synthetic():
    """Unknown input rejected without touching a file or invoking a decoder."""
    records = []
    reader = Reader(Path.cwd(), {'tasks': [], 'entries': {}, 'numerical_allowlist': {}}, records.append)
    rejected = []
    for path in ['outputs/forbidden/H/pre.pt', 'outputs/forbidden/source-query-post.parquet',
                 'outputs/forbidden/target-U-training.pt']:
        try:
            reader.authorize(path)
        except RuntimeError:
            rejected.append(path)
    require(len(rejected) == 3 and len(records) == 3
            and all(row['operation'] == 'numeric_rejected' for row in records),
            'WVI1 allowlist-before-decode permission synthetic')
    wrong_gate = False
    try:
        reader._gate(Path.cwd()/BASE/'full/models-complete.json','models')
    except RuntimeError:
        wrong_gate = True
    require(wrong_gate, 'WVI1 inherited completion cannot open current query gate')
    return dict(passed=True, rejected_paths=rejected, decoder_calls=0, generator_calls=0,
                historical_barrier_rejected=True)

