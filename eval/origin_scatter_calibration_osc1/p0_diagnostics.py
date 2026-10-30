"""OSC1 P0 original-coordinate ledger on authenticated training bundles only.

This module never reads a query, pre package, C generator, label file, or model.
The supplied reader controls all historical numerical access. Existing scopes
are accepted only through their direct-member seals and input signatures.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

try:
    from . import origin_moments as om
except ImportError:
    import origin_moments as om


VERSION = 'OSC1-P0-original-training-moments-v1'
MATERIALS = ('SRC-RP0', 'SRC-RG0', 'RR', 'S')
BLOCKS = om.BLOCKS


def _signature(task, cfg, common):
    entry = cfg['entries'][task['id']]
    value = dict(version=VERSION, task=task, bundle=entry['bundle'],
                 training_fingerprints=entry['training_fingerprints'],
                 code_sha256=common.sha(Path(__file__)),
                 moment_code_sha256=common.sha(Path(om.__file__)),
                 blocks=BLOCKS, materials=list(MATERIALS))
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def _safe_task(task_id):
    return hashlib.sha256(str(task_id).encode('utf-8')).hexdigest()[:24]


def _block_rows(task, material, label, state, rr, row_count, class_mass, parent_definition, labels):
    identity = dict(source_task_id=task['id'], parent_role_id=task['parent_role_id'],
                    role_target=task['role_target'], query_deployment=task['query_deployment'],
                    group=task['group'], material=material, class_id=int(label),
                    label_id=str(labels[int(label)]) if labels else str(label),
                    scope='U' if int(label) in task['missing'] else 'C',
                    cohort='training', coordinate='original-standardized',
                    rows=int(row_count), original_class_mass=float(class_mass),
                    parent_groups=len(state['parent_ids']), parent_definition=parent_definition,
                    finite_M_empirical=True, population_normalization=True)
    cross = {}
    names = ('H96', 'T11', 'Q60')
    for i, left in enumerate(names):
        a, b = BLOCKS[left]
        for right in names[i+1:]:
            c, d = BLOCKS[right]
            for key in ('total', 'between', 'within'):
                cross['cross_%s_%s_%s_frobenius' % (left, right, key)] = float(
                    torch.linalg.matrix_norm(state[key][a:b, c:d], ord='fro'))
    result = []
    for block, (start, stop) in BLOCKS.items():
        difference = state['mean'][start:stop] - rr['mean'][start:stop]
        total = state['total'][start:stop, start:stop]
        between = state['between'][start:stop, start:stop]
        within = state['within'][start:stop, start:stop]
        T, B, W = float(total.trace()), float(between.trace()), float(within.trace())
        row = dict(identity, block=block, dimensions=stop-start, T_T=T, T_B=B, T_W=W,
                   rho_W=None if T <= om.TRACE_FLOOR*max(1., abs(T)) else W/T,
                   mean_RR_RMS=float(difference.square().mean().sqrt()),
                   mean_RR_distance_squared=float(difference.square().sum()),
                   covariance_RR_frobenius=float(torch.linalg.matrix_norm(
                       total-rr['total'][start:stop, start:stop], ord='fro')),
                   reconstruction_max_error=float((total-between-within).abs().max()),
                   minimum_variance=float(total.diag().min()),
                   maximum_variance=float(total.diag().max()),
                   phi_trace=None, phi_moments_not_estimated=True)
        # Cross-block entries belong to the complete coordinate, not a single
        # physical subblock; keep nulls in subblock rows instead of duplicating.
        row.update({key: value if block == 'x167' else None for key, value in cross.items()})
        result.append(row)
    return result


def _task(task, cfg, reader, common):
    common.guard()
    tid = task['id']
    signature = _signature(task, cfg, common)
    directory = common.OUT / 'P0/tasks' / _safe_task(tid)
    marker = directory / 'complete.json'
    table = directory / 'origin-moments.parquet'
    payload = directory / 'original-matrices.pt'
    if common.fs(marker).exists():
        done = common.sealed(marker)
        common.require(done['version'] == VERSION and done['source_task_id'] == tid
                       and done['input_signature'] == signature and done['rows'] == 96,
                       'OSC1 P0 resumed scope signature mismatch')
        return dict(marker=marker, table=table, receipt=done, reused=True)
    started = time.perf_counter()
    bundle = reader.load_bundle(tid)
    data_by_material = bundle['datasets']
    states = {}; counts = {}; parent_definitions = {}
    for material in MATERIALS:
        common.guard()
        data = data_by_material[material]
        x, y, mass = data['x'], data['y'], data['mass']
        common.require(x.shape[1] == 167 and y.shape == mass.shape == (len(x),),
                       'OSC1 P0 original training risk schema')
        states[material] = {}
        for label in range(6):
            common.guard()
            take = torch.nonzero(y == label, as_tuple=False).flatten()
            common.require(len(take) > 0, 'OSC1 P0 all six training businesses')
            generated = material in ('SRC-RP0', 'SRC-RG0') and label in task['missing']
            if generated:
                members = data['members']
                rows = [members[int(index)] for index in take.detach().cpu().tolist()]
                common.require(all(int(row['class_id']) == label and row['slot_type'] == 'generated-source-U'
                                   for row in rows), 'OSC1 P0 registered generated-U rows only')
                parents = [str(row['parent_token']) for row in rows]
                common.require(len(take) == 192 and len(set(parents)) == 24,
                               'OSC1 P0 U business twenty-four M8 parent visits')
                definition = 'registered-generated-parent-M8'
            else:
                # Real-C rows have one observed training row. S includes
                # original and CORAL views: no invented physical M8 pairing.
                parents = ['training-row-' + str(int(index)) for index in take.detach().cpu().tolist()]
                definition = 'one-computational-row-per-group-not-latent-parent-variance'
            state = om.moments(x[take], mass[take], parents)
            states[material][label] = state
            counts[(material, label)] = (len(take), float(mass[take].sum()))
            parent_definitions[(material, label)] = definition
    labels = cfg.get('labels')
    if not isinstance(labels, (tuple, list)) or len(labels) != 6:
        labels = None
    table_rows = []; matrix_payload = {}
    for material in MATERIALS:
        matrix_payload[material] = {}
        for label in range(6):
            state = states[material][label]
            n, class_mass = counts[(material, label)]
            table_rows.extend(_block_rows(task, material, label, state, states['RR'][label],
                                         n, class_mass, parent_definitions[(material, label)], labels))
            # Full 167-dimensional matrices are sufficient to derive every
            # physical block and cross-block; no duplicate block tensors.
            matrix_payload[material][str(label)] = {
                key: state[key].detach().cpu() for key in ('mean', 'total', 'between', 'within')}
    common.require(len(table_rows) == 96, 'OSC1 P0 complete task ledger')
    matrix_payload = dict(version=VERSION, source_task_id=tid, input_signature=signature,
                          coordinate='original-standardized', blocks=BLOCKS, moments=matrix_payload,
                          mu=bundle['mu'].detach().cpu(), scale=bundle['scale'].detach().cpu(),
                          actual_H_reads=0, query_reads=0, query_pre_reads=0,
                          target_U_training_numeric_reads=0, new_fits=0, new_generations=0)
    common.save_frame(pd.DataFrame(table_rows), table)
    common.save_tensor(matrix_payload, payload)
    common.guard()
    done = common.seal(marker, [table, payload], passed=True, version=VERSION,
                       source_task_id=tid, input_signature=signature, rows=96,
                       coordinate='original-standardized', seconds=time.perf_counter()-started,
                       population_normalization=True, full_covariances=True,
                       phi_moments_not_estimated=True, actual_H_reads=0, query_reads=0,
                       target_U_training_numeric_reads=0, new_fits=0, new_generations=0)
    return dict(marker=marker, table=table, receipt=done, reused=False)


def run(cfg, reader, common):
    """Produce all 120 lawful training scopes; no model fitting or query I/O."""
    common.guard()
    tasks = cfg['source_tasks']
    common.require(len(tasks) == 120 and len({task['id'] for task in tasks}) == 120,
                   'OSC1 P0 fixed 120 source tasks')
    directory = common.OUT / 'P0'
    table = directory / 'origin-training-moments.parquet'
    marker = directory / 'origin-training-moments-complete.json'
    signatures = {task['id']: _signature(task, cfg, common) for task in tasks}
    if common.fs(marker).exists():
        done = common.sealed(marker)
        common.require(done['version'] == VERSION and done['input_signatures'] == signatures
                       and done['source_tasks'] == 120 and done['rows'] == 11520,
                       'OSC1 P0 global ledger signature mismatch')
        return dict(done, marker=common.rel(marker), dataframe_path=common.rel(table), resumed=True)
    started = time.perf_counter()
    scopes = []; frames = []
    for index, task in enumerate(tasks):
        common.guard()
        item = _task(task, cfg, reader, common)
        scopes.append(item)
        common.audit_read(operation='owned_derived_table_read', numerical=True, accepted=True,
                          path=common.rel(item['table']), purpose='OSC1 P0 original training ledger aggregation')
        frames.append(pd.read_parquet(common.fs(item['table'])))
        common.progress('OSC1_P0_original_moments_scope', index=index+1, total=120,
                        source_task_id=task['id'], resumed=item['reused'], activity_seconds=common.activity())
    frame = pd.concat(frames, ignore_index=True)
    common.require(len(frame) == 11520 and frame.source_task_id.nunique() == 120,
                   'OSC1 P0 whole training ledger support')
    common.save_frame(frame, table)
    common.guard()
    done = common.seal(marker, [table] + [item['marker'] for item in scopes],
                       version=VERSION, passed=True, source_tasks=120, rows=len(frame),
                       input_signatures=signatures, coordinate='original-standardized',
                       scopes_reused=sum(item['reused'] for item in scopes),
                       seconds=time.perf_counter()-started, no_training=True,
                       no_generator_calls=True, actual_H_reads=0, query_reads=0,
                       query_pre_reads=0, target_U_training_numeric_reads=0)
    return dict(done, marker=common.rel(marker), dataframe_path=common.rel(table), resumed=False)
