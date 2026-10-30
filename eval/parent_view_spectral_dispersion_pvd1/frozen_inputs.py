"""PVD1 certified existing-cache-only reader; no generator or optimizer entry.

Only completed STV1 training materials, training moments, and their frozen J/F
parameters are decoded.  Receipt traversal reads metadata, never query payloads.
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
MATERIALS = ('SRC-RP0', 'SRC-RG0')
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
        raise RuntimeError('PVD1 path escapes workspace') from exc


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
            'PVD1 invalid producer SHA256')
    return value


def model_key(material, rule, seed):
    return '%s|%s|%d' % (material, rule, int(seed))


def build_inventory(root, event_callback=None, guard_callback=None):
    """Authenticate metadata and register expected numerical bytes, no decoding.

    SHA expectations come from a pinned completed report and its receipt chain.
    Numerical file content is checked immediately before a Reader decodes it.
    """
    root = fs(root).resolve()
    events = event_callback or (lambda record: None)
    guard = guard_callback or (lambda: None)
    inventory = {}

    def add(path, expected, authority, numerical=False):
        guard()
        key = normalized_relative(root, path)
        expected = _digest(expected)
        absolute = fs(root / key)
        require(absolute.is_file(), 'PVD1 required existing input missing: ' + key)
        descriptor = dict(path=key, sha256=expected, authority=authority,
                          numerical=bool(numerical), bytes=absolute.stat().st_size)
        if key in inventory:
            require(inventory[key]['sha256'] == expected,
                    'PVD1 conflicting producer digest: ' + key)
        else:
            inventory[key] = descriptor
        return dict(descriptor)

    def metadata(path, expected, authority):
        descriptor = add(path, expected, authority)
        require(file_sha(root / descriptor['path'], guard) == descriptor['sha256'],
                'PVD1 metadata SHA mismatch: ' + descriptor['path'])
        with fs(root / descriptor['path']).open('r', encoding='utf-8-sig') as stream:
            value = json.load(stream)
        events(dict(operation='metadata_read', numerical=False, purpose=authority,
                    path=descriptor['path'], sha256=descriptor['sha256'], accepted=True))
        return value

    def child(parent, path, authority):
        key = normalized_relative(root, path)
        require(key in parent.get('files', {}), 'PVD1 receipt missing direct member: ' + key)
        return metadata(key, parent['files'][key], authority)

    report = metadata(BASE + '/full/reports/complete.json', REPORT_SHA,
                      'pinned completed STV1 report receipt')
    require(report.get('passed') is True and report.get('full_experiment_complete') is True,
            'PVD1 STV1 report not complete')
    full = metadata(BASE + '/full/contract.json', FULL_CONTRACT_SHA,
                    'pinned STV1 full scientific contract')
    require(any(x['path'] == BASE + '/full/contract.json' and x['sha256'] == FULL_CONTRACT_SHA
                for x in report['immutable_runtime_inputs']), 'PVD1 report/full contract anchor')
    require(full.get('actual_H_allowed') is False and full.get('target_U_training_allowed') is False
            and full.get('source_query_pre_allowed') is False,
            'PVD1 inherited forbidden capability flags')

    # Only query *receipt metadata* is traversed to reach the globally sealed models.
    # No prediction, query-feature, query-label or other query numeric path is registered.
    query_receipt = child(report, BASE + '/full/query-diagnostics/complete.json',
                          'completed STV1 query metadata authenticates prediction barrier')
    require(query_receipt.get('passed') is True
            and query_receipt['contract_sha256'] == FULL_CONTRACT_SHA,
            'PVD1 completed query receipt metadata identity')
    predictions = metadata(BASE + '/full/predictions-complete.json',
                           query_receipt['predictions_complete_sha256'],
                           'STV1 frozen prediction barrier metadata only')
    require(predictions.get('passed') is True and predictions['contract_sha256'] == FULL_CONTRACT_SHA,
            'PVD1 prediction barrier metadata identity')
    models = metadata(BASE + '/full/models-complete.json', predictions['models_complete_sha256'],
                      'STV1 complete models/formulas receipt')
    require(models.get('passed') is True and models['contract_sha256'] == FULL_CONTRACT_SHA
            and models['models'] == 3360 and models['source_tasks'] == 120,
            'PVD1 completed STV1 global model scope')

    tasks = full['source_tasks']
    byid = {task['id']: task for task in tasks}
    require(len(tasks) == len(byid) == 120 and len(full['pilot_source_ids']) == 12
            and set(full['pilot_source_ids']) <= set(byid)
            and tuple(full['seeds']) == SEEDS and full['M'] == 8,
            'PVD1 fixed source task and seed inventory')
    global_endpoints = {}
    for endpoint in models['endpoint_registry']:
        key = (endpoint['source_task_id'], endpoint['material'], endpoint['rule'], int(endpoint.get('seed') or 0))
        require(key not in global_endpoints, 'PVD1 duplicate globally sealed endpoint')
        global_endpoints[key] = endpoint
    require(len(global_endpoints) == 3360, 'PVD1 global endpoint coverage')

    entries = {}
    for task in tasks:
        guard()
        tid = task['id']
        require(task['kind'] == 'source' and len(task['sources']) == 2
                and len(task['train_contents']) == 18 and len(task['U_contents']) == 6
                and len(task['missing']) == 2
                and not set(task['train_contents']) & set(task['validation_contents'])
                and task['query_deployment'] not in task['sources']
                and task['excluded_deployment'] not in [*task['sources'], task['query_deployment']],
                'PVD1 original source training isolation')
        prefix = BASE + '/materials/' + tid
        material_complete = child(models, prefix + '/complete.json', 'STV1 globally certified final training material')
        require(material_complete.get('passed') is True and material_complete['task_id'] == tid
                and material_complete['readout_t'] == 4.0 and material_complete['kappa'] == 1.0
                and set(material_complete['materials']) == {'SRC-RP0', 'SRC-RG0', 'RR', 'S'},
                'PVD1 exact final training material identity')
        bundle_side = child(material_complete, prefix + '/bundle.json', 'STV1 material direct sidecar')
        require(bundle_side['task_id'] == tid and bundle_side['readout_t'] == 4.0,
                'PVD1 final bundle sidecar identity')
        bundle_path = prefix + '/bundle.pt'
        require(bundle_side['sha256'] == material_complete['files'][bundle_path],
                'PVD1 bundle sidecar/direct member digest equality')
        bundle = add(bundle_path, material_complete['files'][bundle_path],
                     'STV1 final material receipt direct numerical member', True)

        moment_prefix = BASE + '/training-moments/' + tid
        moments = child(models, moment_prefix + '/complete.json', 'STV1 globally certified training moments')
        require(moments.get('passed') is True and moments['source_task_id'] == tid
                and moments['feature_rows'] == 72 and moments['score_rows'] == 168
                and moments.get('query_reads') == 0 and moments.get('actual_H_reads') == 0
                and moments.get('source_query_pre_reads') == 0
                and moments.get('target_U_training_numeric_reads') == 0,
                'PVD1 source-only training moment receipt identity')
        moment_descriptors = {}
        for name in ['training-feature-moments.parquet', 'training-score-moments.parquet']:
            path = moment_prefix + '/' + name
            require(path in moments['files'] and models['files'][path] == moments['files'][path],
                    'PVD1 global/direct training-moment digest equality')
            moment_descriptors[name] = add(path, moments['files'][path], 'STV1 frozen training moment matrix', True)
        registry_path = BASE + '/models/' + tid + '/registry.json'
        registry = child(moments, registry_path, 'STV1 frozen training-moment model registry')
        require(moments['model_registry_sha256'] == moments['files'][registry_path]
                and models['files'].get(registry_path) == moments['files'][registry_path]
                and len(registry['endpoints']) == 28, 'PVD1 model registry direct/global identity')
        selected = {}
        for endpoint in registry['endpoints']:
            if endpoint['material'] not in MATERIALS or endpoint['rule'] not in ('J', 'F'):
                continue
            seed = int(endpoint['seed'])
            require(seed in SEEDS and endpoint['source_task_id'] == tid and endpoint['accepted'] is True
                    and endpoint['optimizer']['accepted'] is True,
                    'PVD1 selected frozen endpoint qualification')
            global_endpoint = global_endpoints[(tid, endpoint['material'], endpoint['rule'], seed)]
            for field in ['path', 'sha256', 'metadata_path', 'metadata_sha256', 'fingerprint']:
                require(endpoint[field] == global_endpoint[field], 'PVD1 registry/global endpoint ' + field)
            require(models['files'].get(endpoint['path']) == endpoint['sha256']
                    and models['files'].get(endpoint['metadata_path']) == endpoint['metadata_sha256'],
                    'PVD1 frozen endpoint direct global digest')
            model_descriptor = add(endpoint['path'], endpoint['sha256'], 'STV1 frozen generated-material J/F parameter', True)
            side_descriptor = add(endpoint['metadata_path'], endpoint['metadata_sha256'], 'STV1 frozen endpoint sidecar')
            selected[model_key(endpoint['material'], endpoint['rule'], seed)] = dict(
                model=model_descriptor, metadata=side_descriptor, material=endpoint['material'],
                rule=endpoint['rule'], seed=seed, fingerprint=endpoint['fingerprint'],
                source_task_id=tid)
        require(len(selected) == 12, 'PVD1 exactly twelve required J/F models per source task')
        entries[tid] = dict(bundle=bundle, bundle_complete=inventory[prefix + '/complete.json'],
                            bundle_metadata=inventory[prefix + '/bundle.json'],
                            moments_complete=inventory[moment_prefix + '/complete.json'],
                            registry=inventory[registry_path], models=selected,
                            feature_moments=moment_descriptors['training-feature-moments.parquet'],
                            score_moments=moment_descriptors['training-score-moments.parquet'],
                            training_fingerprints=moments['training_fingerprints'],
                            generation_inputs=material_complete['generation_inputs'])

    allowed = {key: value['sha256'] for key, value in inventory.items() if value['numerical']}
    return dict(version='PVD1-certified-existing-training-inputs-v1', tasks=tasks,
                source_tasks=tasks, pilot_source_ids=full['pilot_source_ids'], seeds=list(SEEDS),
                materials=list(MATERIALS), labels=list(LABELS), entries=entries,
                numerical_allowlist=allowed, inventory=list(inventory.values()),
                anchors=dict(report_receipt=REPORT_SHA, full_contract=FULL_CONTRACT_SHA,
                             models_complete=predictions['models_complete_sha256']),
                retained_historical_audit_gaps=full['retained_historical_audit_gaps'],
                no_new_generator=True, no_new_training=True,
                actual_H_allowed=False, source_query_numeric_allowed=False,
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

    def authorize(self, path):
        """Reject unknown numerical paths before stat, hash, or decoder access."""
        key = normalized_relative(self.root, path)
        if key not in self.cfg['numerical_allowlist']:
            self.event(dict(operation='numeric_rejected', path=key, numerical=False,
                            accepted=False, reason='not_in_frozen_training_allowlist'))
            raise RuntimeError('PVD1 numerical path not authorized: ' + key)
        return key

    def _verify(self, descriptor, numerical=False):
        self.guard()
        key = normalized_relative(self.root, descriptor['path'])
        if numerical:
            require(self.authorize(key) == key
                    and self.cfg['numerical_allowlist'][key] == descriptor['sha256'],
                    'PVD1 numerical descriptor/capability mismatch')
        require(fs(self.root / key).is_file(), 'PVD1 missing frozen input: ' + key)
        require(file_sha(self.root / key, self.guard) == descriptor['sha256'],
                'PVD1 frozen input SHA mismatch: ' + key)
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
                'PVD1 frozen training moment table scope')
        return value

    def load_bundle(self, taskid):
        import numpy as np
        import torch
        require(taskid in self.task_by_id and taskid in self.cfg['entries'], 'PVD1 unknown source task')
        task = self.task_by_id[taskid]
        entry = self.cfg['entries'][taskid]
        meta = self._meta(entry['bundle_metadata'], 'PVD1 final training material sidecar')
        require(meta['sha256'] == entry['bundle']['sha256'] and meta['task_id'] == taskid,
                'PVD1 bundle numerical/sidecar agreement')
        bundle = self._tensor(entry['bundle'], 'PVD1 frozen final source training material only')
        require(bundle['task_id'] == taskid and bundle['role_id'] == taskid
                and bundle['t'] == 4.0 and bundle['kappa'] == 1.0
                and bundle['generation_inputs'] == entry['generation_inputs'],
                'PVD1 decoded final material scope and origin')
        for field in ['mu', 'scale']:
            item = bundle[field]
            require(item.shape == (167,) and item.is_cuda and item.dtype == torch.float64
                    and bool(torch.isfinite(item).all()), 'PVD1 original source ' + field)
        require(bool((bundle['scale'] > 0).all()), 'PVD1 positive original source scale')
        basis = bundle['basis']
        require(basis['version'] == 'PSD1-discriminative-RFF-v1' and basis['scope_id'] == taskid
                and basis['pairs'] == 32 and basis['input_dimensions'] == 167,
                'PVD1 original frozen Fourier basis')
        for seed in SEEDS:
            omega = basis['seedmaps'][str(seed)]['omega']
            require(omega.shape == (32, 167) and omega.is_cuda and omega.dtype == torch.float64
                    and bool(torch.isfinite(omega).all()), 'PVD1 original frozen seed frequency')

        parent_sets = []
        for material in MATERIALS:
            self.guard()
            data = bundle['datasets'][material]
            x, y, mass = data['x'], data['y'], data['mass']
            require(x.shape == (432, 167) and y.shape == mass.shape == (432,)
                    and x.is_cuda and y.is_cuda and mass.is_cuda
                    and x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long
                    and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
                    and bool((mass > 0).all()), 'PVD1 exact source material tensor schema')
            require(float((mass.sum() - 1).abs()) <= 1e-12
                    and float((torch.nn.functional.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) <= 1e-12
                    and float((mass[:48] - 1/72).abs().max()) <= 1e-12
                    and float((mass[48:] - 1/1152).abs().max()) <= 1e-12,
                    'PVD1 unchanged original row and class masses')
            require(data['t'] == 4.0 and data['arm'] == material
                    and torch.equal(data['mu'], bundle['mu']) and torch.equal(data['scale'], bundle['scale']),
                    'PVD1 source coordinate identity')
            digest = hashlib.sha256()
            for key, array in [('x', x), ('y', y), ('mass', mass), ('mu', bundle['mu']), ('scale', bundle['scale'])]:
                digest.update(key.encode())
                digest.update(array.detach().cpu().contiguous().numpy().tobytes())
            digest.update(str(float(data['t'])).encode())
            require(digest.hexdigest() == data['fingerprint'] == data['training_fingerprint']
                    == entry['training_fingerprints'][material], 'PVD1 original training fingerprint replay')
            members = data['members']
            require(len(members) == 432 and [int(row['row_index']) for row in members] == list(range(432)),
                    'PVD1 exact row-member mapping')
            require(all(row['slot_type'] == 'real-C' for row in members[:48])
                    and all(row['slot_type'] == 'generated-source-U' for row in members[48:]),
                    'PVD1 C/U original slot separation')
            y_cpu = y.detach().cpu().numpy()
            by_parent = {}
            for index, row in enumerate(members[48:], 48):
                require(row['source_task_id'] == taskid and row['parent_token'] == row['visit_token']
                        and row['source_deployment'] == row['protocol'] and row['source_deployment'] in task['sources']
                        and row['content_id'] in task['U_contents'] and int(row['class_id']) in task['missing']
                        and int(row['class_id']) == int(y_cpu[index])
                        and row['label_id'] == LABELS[int(y_cpu[index])] and int(row['flow_count']) > 0,
                        'PVD1 generated parent lineage')
                by_parent.setdefault(str(row['parent_token']), []).append(row)
            require(len(by_parent) == 48, 'PVD1 forty-eight source-U parents')
            support = {}
            for parent, rows in by_parent.items():
                require(sorted(int(row['view']) for row in rows) == list(range(8)), 'PVD1 exact M8 membership')
                for key in ['source_deployment', 'content_id', 'class_id', 'label_id', 'flow_count']:
                    require(len({row[key] for row in rows}) == 1, 'PVD1 mixed parent ' + key)
                first = rows[0]
                key = (first['source_deployment'], first['content_id'], int(first['class_id']))
                support[key] = support.get(key, 0) + 1
            require(len(support) == 12 and all(count == 4 for count in support.values())
                    and all(sum(int(row['class_id']) == label for row in members[48:]) == 192 for label in task['missing']),
                    'PVD1 3contents/2source deployments/4repeats/8views support')
            parent_sets.append({parent: (rows[0]['source_deployment'], rows[0]['content_id'], int(rows[0]['class_id']))
                                for parent, rows in by_parent.items()})
        require(parent_sets[0] == parent_sets[1], 'PVD1 P/G exact shared parent identity')
        self._last_bundle = (taskid, bundle)
        return bundle

    def read_feature_moments(self, taskid):
        return self._table(taskid, 'feature_moments', 72)

    def read_score_moments(self, taskid):
        return self._table(taskid, 'score_moments', 168)

    def load_model(self, taskid, material, rule, seed):
        import torch
        key = model_key(material, rule, seed)
        require(taskid in self.task_by_id and key in self.cfg['entries'][taskid]['models'],
                'PVD1 model not in fixed frozen projection matrix')
        require(self._last_bundle is not None and self._last_bundle[0] == taskid,
                'PVD1 material coordinate must be authenticated before frozen model')
        bundle = self._last_bundle[1]
        descriptor = self.cfg['entries'][taskid]['models'][key]
        meta = self._meta(descriptor['metadata'], 'PVD1 frozen J/F accepted endpoint metadata')
        require(meta['sha256'] == descriptor['model']['sha256']
                and meta['fingerprint'] == descriptor['fingerprint']
                and meta['optimizer']['accepted'] is True
                and meta['source_task_id'] == taskid and meta['material'] == material
                and meta['rule'] == rule and int(meta['seed']) == int(seed)
                and meta['t'] == 4.0 and meta['kappa'] == 1.0,
                'PVD1 frozen model metadata identity')
        state = self._tensor(descriptor['model'], 'PVD1 frozen J/F spectral weight only')
        weight, bias = state['weight'], state['bias']
        require(weight.shape == (6, 231) and bias.shape == (6,)
                and weight.is_cuda and bias.is_cuda and weight.dtype == bias.dtype == torch.float64
                and bool(torch.isfinite(weight).all()) and bool(torch.isfinite(bias).all()),
                'PVD1 accepted original CUDA64 J/F parameter schema')
        for field in ['mu', 'scale']:
            if field in state:
                require(torch.equal(state[field], bundle[field]), 'PVD1 frozen model source ' + field)
        if 'omega' in state:
            require(torch.equal(state['omega'], bundle['basis']['seedmaps'][str(seed)]['omega']),
                    'PVD1 frozen model spectral frequency coordinate')
        return state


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
            'PVD1 allowlist-before-decode permission synthetic')
    return dict(passed=True, rejected_paths=rejected, decoder_calls=0, generator_calls=0)
