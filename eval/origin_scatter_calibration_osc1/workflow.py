"""OSC1 fixed source-pilot material/model workflow, without query capability.

Every task verifies its sixteen frozen L/F references before fitting the four
new material risks.  Each material's accepted L precedes its three F fits.
Complete receipts, rather than the mere existence of a tensor, permit resume.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
from pathlib import Path
import threading
import time

import pandas as pd
import torch

import common
import calibration
import readouts

MATERIALS = ('SRC-RP0', 'SRC-RG0')
KINDS = {'SRC-RP0': 'P', 'SRC-RG0': 'G'}
DESIGNS = ('BW', 'TC')
SEEDS = (2026102701, 2026102702, 2026102703)


def require(ok, message):
    common.require(ok, 'OSC1 workflow: ' + message)


def optimizer_summary(value):
    """Avoid embedding repeated line-search histories in task registries."""
    fields = ('accepted', 'objective', 'max_gradient', 'raw_max_gradient',
              'objective_replay_error', 'gradient_replay_error', 'lbfgs_updates',
              'newton_updates', 'function_evaluations', 'seconds', 'cuda_event_seconds',
              'lambda_x', 'lambda_F', 'bias_regularized', 'solver', 'data_CE',
              'linear_L2', 'fourier_L2', 'regularization')
    return {key: value[key] for key in fields if key in value}


def endpoint_id(task_id, material, design, rule, seed):
    return '::'.join((str(task_id), material, design, rule, str(int(seed or 0))))


def reference_specs():
    return [(material, rule, seed)
            for material in ('SRC-RP0', 'SRC-RG0', 'RR', 'S')
            for rule, seeds in (('L', (0,)), ('F', SEEDS)) for seed in seeds]


def parallel(jobs, workers=4):
    """Bounded independent CUDA streams, preserving each fit's exact risk."""
    if not jobs:
        return []
    streams = [torch.cuda.Stream() for _ in range(min(workers, len(jobs)))]
    locks = [threading.Lock() for _ in streams]
    parent_stream = torch.cuda.current_stream()

    def invoke(index, job):
        slot = index % len(streams)
        with locks[slot], torch.cuda.stream(streams[slot]):
            streams[slot].wait_stream(parent_stream)
            result = job()
            streams[slot].synchronize()
            return result

    results, failure = [], None
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(streams),
                                              thread_name_prefix='OSC1-F') as pool:
        futures = [pool.submit(invoke, index, job) for index, job in enumerate(jobs)]
        for future in futures:
            try:
                results.append(future.result())
            except BaseException as exc:
                failure = failure or exc
                for pending in futures:
                    pending.cancel()
    if failure is not None:
        raise failure
    return results


def _policy(value):
    result = value['policy'] if 'policy' in value else value
    require('alpha_B' in result and 'alpha_W' in result, 'sealed C policy coefficients')
    return result


def _contract_sha():
    path = common.OUT / 'contract.json'
    require(common.fs(path).is_file(), 'immutable run contract must precede task')
    return common.sha(path)


def _entry_identity(task, material, design, rule, seed):
    return dict(endpoint_id=endpoint_id(task['id'], material, design, rule, seed),
                source_task_id=task['id'], parent_role_id=task['parent_role_id'],
                role_target=task['role_target'], query_deployment=task['query_deployment'],
                group=task['group'], material=material, design=design, rule=rule,
                seed=int(seed or 0))


def _read_owned(path, expected, log, purpose):
    common.checked(path, expected, purpose)
    state = torch.load(common.fs(path), map_location='cuda', weights_only=True)
    log(dict(operation='owned_model_read', numerical=True, accepted=True,
             path=common.rel(path), sha256=expected, purpose=purpose))
    return state


def _entry_from_receipt(marker, expected_signature, contract_sha):
    done = common.sealed(marker)
    require(done.get('passed') is True and done['contract_sha256'] == contract_sha
            and done['fingerprint'] == expected_signature,
            'owned endpoint immutable source/risk receipt')
    entry = done['endpoint']
    require(entry['accepted'] is True and entry['fingerprint'] == expected_signature,
            'sealed owned endpoint qualification')
    return entry


def _dataset_identity(original, transformed):
    """Exact data equality is required for a no-fit alias, not trace proximity."""
    return all(torch.equal(original[key], transformed[key]) for key in ('x', 'y', 'mass'))


def run_task(task, cfg, reader, clock, log, policies, bundle=None):
    """Complete one of the fixed twelve pilot tasks, with no query reading.

    ``policies`` maps P/G to fit_c's result or its nested policy dictionary.
    C-LOCO creation is owned by the caller; this function consumes its sealed
    deterministic policy and the already authenticated training bundle only.
    Returns the task completion receipt, compact registry, timing and fit counts.
    """
    common.guard()
    require(task['kind'] == 'source' and set(task['train_contents']).isdisjoint(task['validation_contents']),
            'registered fixed legal source task')
    require(task['id'] in cfg['entries'] and set(policies) == {'P', 'G'}, 'complete P/G policy scope')
    require(tuple(map(int, cfg.get('seeds', SEEDS))) == SEEDS, 'three frozen original frequency seeds')
    tid = task['id']
    contract_sha = _contract_sha()
    policies_sha = hashlib.sha256(json.dumps(common.canonical(policies), sort_keys=True,
                                             separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    directory = common.OUT / 'models' / tid
    task_marker = directory / 'complete.json'
    if common.fs(task_marker).exists():
        done = common.sealed(task_marker)
        require(done['passed'] and done['contract_sha256'] == contract_sha and done['models'] == 32
                and done['policies_sha256'] == policies_sha,
                'same-contract completed task')
        registry = common.read(directory / 'registry.json')['endpoints']
        require(len(registry) == 32 and len({e['endpoint_id'] for e in registry}) == 32,
                'recovered complete task registry')
        return dict(done, registry=registry, resumed_complete=True, new_fits_this_session=0)

    started = time.perf_counter()
    timing = dict(source_task_id=tid)
    t0 = time.perf_counter()
    bundle = reader.load_bundle(tid) if bundle is None else bundle
    require(all(name in bundle['datasets'] for name in ('SRC-RP0', 'SRC-RG0', 'RR', 'S')),
            'complete authenticated original materials')
    timing['bundle_seconds'] = time.perf_counter() - t0

    # Verify all old endpoints before any new classifier fitting.
    t0 = time.perf_counter()
    old_entries, old_states, replays = [], {}, []
    for material, rule, seed in reference_specs():
        common.guard()
        state = reader.load_reference(tid, material, rule, seed)
        old = reader.reference_entry(tid, material, rule, seed)
        old.setdefault('accepted', True)
        audit = readouts.verify_reuse(old, state, bundle['datasets'][material], bundle,
                                      cfg, rule, None if rule == 'L' else seed)
        identity = _entry_identity(task, material, 'O', rule, seed)
        entry = dict(old, **identity)
        entry.update(new_fit=False, reused_old=True, accepted=True,
                     optimizer=optimizer_summary(old['optimizer']))
        old_entries.append(entry)
        old_states[(material, rule, seed)] = state
        replays.append(dict(audit, source_task_id=tid, material=material, rule=rule, seed=seed))
    require(len(old_entries) == 16, 'sixteen frozen references independently replayed')
    timing['reference_replay_seconds'] = time.perf_counter() - t0

    # Freeze the actual modified x matrices and C-estimated policy before fitting.
    t0 = time.perf_counter()
    built, diagnostics = {}, []
    for material in MATERIALS:
        original = bundle['datasets'][material]
        result = calibration.transform_dataset(original, task['missing'], _policy(policies[KINDS[material]]))
        for design in DESIGNS:
            data = result['datasets'][design]
            identity = dict(source_task_id=tid, material=material, design=design)
            data['original_training_fingerprint'] = original.get('training_fingerprint', original.get('fingerprint'))
            data['fingerprint'] = readouts.signature(data, bundle, 'L', context=identity)
            data['training_fingerprint'] = data['fingerprint']
            built[(material, design)] = data
        diagnostics.extend(dict(source_task_id=tid, material=material, **row)
                           for row in result['diagnostics'])
    mat_directory = common.OUT / 'materials' / tid
    mat_marker = mat_directory / 'complete.json'
    policies_file = mat_directory / 'policies.json'
    if common.fs(mat_marker).exists():
        record = common.sealed(mat_marker)
        require(record['contract_sha256'] == contract_sha and record['source_task_id'] == tid
                and common.read(policies_file) == common.canonical(policies),
                'same-scope policies and material receipt')
        for material, design in built:
            require(record['training_fingerprints'][material + '|' + design]
                    == built[(material, design)]['fingerprint'], 'regenerated original-risk identity')
    else:
        require(not common.fs(mat_directory / 'training-materials.pt').exists(),
                'unsealed training materials must be preserved and inspected')
        common.save_tensor({material + '|' + design: data for (material, design), data in built.items()},
                           mat_directory / 'training-materials.pt')
        common.write(policies_file, policies)
        common.save_frame(pd.DataFrame(diagnostics), mat_directory / 'geometry.parquet')
        common.seal(mat_marker, [mat_directory / name for name in
                    ('training-materials.pt', 'policies.json', 'geometry.parquet')],
                    passed=True, source_task_id=tid, contract_sha256=contract_sha,
                    source_material_receipt=cfg['entries'][tid]['bundle_complete']['sha256'],
                    training_fingerprints={m + '|' + d: data['fingerprint'] for (m, d), data in built.items()},
                    C_rows_unchanged=True, labels_and_mass_unchanged=True, query_reads=0,
                    no_new_generator=True, models_fitted=False)
    timing['material_build_and_seal_seconds'] = time.perf_counter() - t0
    mat_digest = common.sha(mat_marker)
    old_by_key = {(e['material'], e['rule'], e['seed']): e for e in old_entries}
    current_new_count = 0
    count_lock = threading.Lock()

    def fit_one(material, design, rule, seed, lr_state=None):
        nonlocal current_new_count
        common.guard()
        data = built[(material, design)]
        identity = _entry_identity(task, material, design, rule, seed)
        fingerprint = readouts.signature(data, bundle, rule, None if rule == 'L' else seed,
                                         context=identity)
        path = directory / material / design / (rule + '-seed' + str(seed) + '.pt')
        side = path.with_suffix('.json')
        marker = path.with_suffix('.complete.json')
        if common.fs(marker).exists():
            entry = _entry_from_receipt(marker, fingerprint, contract_sha)
            state = _read_owned(common.ROOT / entry['path'], entry['sha256'], log,
                                'OSC1 accepted same-risk recovered endpoint')
            audit = readouts.audit_state(rule, state, data, bundle, cfg, None if rule == 'L' else seed)
            require(abs(audit['objective'] - entry['optimizer']['objective']) < 1e-10,
                    'owned endpoint recovered original risk')
            return entry, state
        require(not common.fs(path).exists() and not common.fs(side).exists(),
                'unsealed endpoint is not silently reused or overwritten')

        if _dataset_identity(bundle['datasets'][material], data):
            previous = old_by_key[(material, rule, seed)]
            state = old_states[(material, rule, seed)]
            audit = readouts.audit_state(rule, state, data, bundle, cfg, None if rule == 'L' else seed)
            require(abs(audit['objective'] - previous['optimizer']['objective']) < 1e-10,
                    'exact identity alias retains complete original risk')
            alias = path.with_suffix('.alias.json')
            meta = dict(identity, fingerprint=fingerprint, accepted=True, new_fit=False,
                        exact_identity_alias=True, source_endpoint=previous,
                        sha256=previous['sha256'], optimizer=optimizer_summary(previous['optimizer']),
                        independent_replay=audit, contract_sha256=contract_sha,
                        training_material_receipt_sha256=mat_digest)
            common.write(alias, meta)
            entry = dict(identity, path=previous['path'], sha256=previous['sha256'],
                         metadata_path=common.rel(alias), metadata_sha256=common.sha(alias),
                         fingerprint=fingerprint, accepted=True, new_fit=False, reused_old=True,
                         exact_identity_alias=True, optimizer=optimizer_summary(previous['optimizer']))
            common.seal(marker, [alias, common.ROOT / previous['path'],
                                common.ROOT / previous['metadata_path']],
                        passed=True, fingerprint=fingerprint, contract_sha256=contract_sha,
                        endpoint=entry, new_fit=False, exact_identity_alias=True)
            return entry, state

        state, optimizer, audit = readouts.fit_endpoint(
            task, material, design, rule, data, bundle, cfg,
            None if rule == 'L' else seed, lr_state=lr_state, context=identity)
        state = dict(state, mu=bundle['mu'], scale=bundle['scale'], t=4.,
                     kappa=None if rule == 'L' else 1., training_design=design,
                     inference_transform='original-post-only')
        if rule == 'F':
            state.update(omega=bundle['basis']['seedmaps'][str(seed)]['omega'], seed=seed)
        common.save_tensor(state, path)
        meta = dict(identity, sha256=common.sha(path), fingerprint=fingerprint,
                    optimizer=optimizer, independent_replay=audit,
                    contract_sha256=contract_sha, training_material_receipt_sha256=mat_digest,
                    t=4., kappa=None if rule == 'L' else 1., lambda_x=.0025,
                    lambda_F=None if rule == 'L' else .0025, new_fit=True,
                    generator_changed=False, inference_transform='original-post-only')
        common.write(side, meta)
        entry = dict(identity, path=common.rel(path), sha256=meta['sha256'],
                     metadata_path=common.rel(side), metadata_sha256=common.sha(side),
                     fingerprint=fingerprint, accepted=True, new_fit=True, reused_old=False,
                     optimizer=optimizer_summary(optimizer))
        common.seal(marker, [path, side], passed=True, fingerprint=fingerprint,
                    contract_sha256=contract_sha, endpoint=entry, new_fit=True,
                    training_material_receipt_sha256=mat_digest)
        log(dict(operation='new_scientific_fit', path=entry['path'], sha256=entry['sha256'],
                 endpoint_id=identity['endpoint_id'], numerical=False, accepted=True,
                 rule=rule, source_task_id=tid, material=material, design=design))
        with count_lock:
            current_new_count += 1
        return entry, state

    # The four L fits are a fixed dependency layer; F may then run independently.
    t0 = time.perf_counter()
    new_entries, lr_states = [], {}
    for material in MATERIALS:
        for design in DESIGNS:
            entry, state = fit_one(material, design, 'L', 0)
            new_entries.append(entry)
            lr_states[(material, design)] = state
    timing['new_L_seconds'] = time.perf_counter() - t0
    jobs = [lambda m=m, d=d, s=s: fit_one(m, d, 'F', s, lr_states[(m, d)])
            for m in MATERIALS for d in DESIGNS for s in SEEDS]
    t0 = time.perf_counter()
    new_entries.extend(entry for entry, _ in parallel(jobs, 4))
    timing['new_F_seconds'] = time.perf_counter() - t0
    registry = old_entries + new_entries
    require(len(registry) == 32 and len({e['endpoint_id'] for e in registry}) == 32,
            'complete thirty-two fixed source endpoints')
    scientific_new = sum(bool(e['new_fit']) for e in new_entries)
    aliases = sum(bool(e.get('exact_identity_alias')) for e in new_entries)
    timing.update(scope_seconds=time.perf_counter() - started, old_references=16,
                  logical_new_endpoints=16, scientific_new_fits=scientific_new,
                  exact_identity_aliases=aliases, new_fits_this_session=current_new_count,
                  query_reads=0, source_query_pre_reads=0, actual_H_reads=0)
    common.save_frame(pd.DataFrame(replays), directory / 'reference-replay.parquet')
    common.write(directory / 'registry.json', dict(passed=True, source_task_id=tid,
                                                  endpoints=registry))
    common.write(directory / 'timing.json', timing)
    files = [directory / name for name in ('registry.json', 'timing.json', 'reference-replay.parquet')]
    files.append(mat_marker)
    files.extend(common.ROOT / name for name in common.read(mat_marker)['files'])
    for entry in registry:
        files.extend([common.ROOT / entry['path'], common.ROOT / entry['metadata_path']])
    files.extend((directory / material / design / (rule + '-seed' + str(seed) + '.complete.json'))
                 for material in MATERIALS for design in DESIGNS
                 for rule, seeds in (('L', (0,)), ('F', SEEDS)) for seed in seeds)
    done = common.seal(task_marker, files, passed=True, source_task_id=tid, models=32,
                       new_fits=scientific_new, reused_old=16, exact_identity_aliases=aliases,
                       contract_sha256=contract_sha, timing=timing,
                       policies_sha256=policies_sha,
                       query_reads=0, actual_H_reads=0, generator_changed=False)
    if callable(getattr(log, 'flush', None)):
        log.flush()
    common.progress('OSC1_source_task_complete', source_task_id=tid, models=32,
                    new_fits_this_session=current_new_count, exact_identity_aliases=aliases)
    return dict(done, registry=registry, new_fits_this_session=current_new_count)
