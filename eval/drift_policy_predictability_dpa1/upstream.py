"""Optional historical KTA1 target-C LOBO score reuse after DPA1 scoring."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import common as c


KTA = c.ROOT / 'outputs/kernel-transfer-analysis-kta1/run-01/full-r6'
KTA_SHA = 'b929989fe891f34b77096c64083d4d384278d46c933d4cfcc0236e1c2a97f071'
KTA_IDENTITY = '2771b93ff923a666d53649ea886adc7933d5f77afeef3338ae29677bc4fb7754'
ARMS = ('K00P', 'K11P')
MAX_OPTIONAL_SECONDS = 240.
FORBIDDEN = ('H_reads', 'source_query_reads', 'query_pre_reads', 'target_U_training_numeric_reads')


def _member(parent, path):
    name = c.rel(path) if isinstance(path, Path) else c.canonical(path)
    c.require(name in parent['files'], 'KTA1 direct receipt member ' + name)
    return dict(path=name, sha256=parent['files'][name])


def _read(desc, purpose):
    return c.auth_json(c.ROOT/c.canonical(desc['path']), desc['sha256'], purpose)


def _one(parent, name):
    entries = [path for path in parent['files'] if path.endswith('/'+name)]
    c.require(len(entries) == 1, 'unique KTA1 direct receipt member '+name)
    return _member(parent, entries[0])


def _scoring_gate(attempt, selected):
    path = attempt/'matrix-complete.json'
    receipt = c.read(path)
    contract = _read(_member(receipt, attempt/'contract.json'), 'DPA1 post-matrix optional evidence authority')
    c.require(receipt['passed'] and receipt['experiment'] == 'DPA1'
              and receipt['phase'] == 'DPA1-matrix-complete' and receipt['selected_scope'] == selected
              and receipt['contract'] == _member(receipt, attempt/'contract.json')
              and contract['full_round_authorized'] and contract['selected_scope'] == selected
              and not any(contract[key] for key in ('actual_H_allowed', 'actual_H_pre_allowed',
                           'source_query_pre_allowed', 'target_U_training_numeric_allowed')),
              'optional old C evidence requires completed DPA1 matrix in this attempt')
    return c.descriptor(path)


def _prepare(inventory):
    root_desc = dict(path=c.rel(KTA/'complete.json'), sha256=KTA_SHA)
    root = _read(root_desc, 'completed original KTA1 source-transfer experiment')
    c.require(root['passed'] and root['source_full_experiment_completed'] and not root['actual_H_completed'],
              'KTA1 source-only complete original study')
    ledger_desc = _member(root, KTA/'transfer/complete.json')
    ledger = _read(ledger_desc, 'sealed original KTA1 source-transfer ledger')
    inventory_desc = _member(root, KTA/'inventory.json')
    original = _read(inventory_desc, 'original 120 C membership and LOBO DAG')
    register_desc = _member(ledger, KTA/'transfer/registry.json')
    register = _read(register_desc, 'original KTA1 transfer role and result receipts')
    definition = _read(_member(ledger, KTA/'transfer/definition.json'), 'original KTA1 T/S M64 definition')
    c.require(ledger['complete_source_transfer_ledger'] and definition['M'] == 64
              and all(m['scientific_identity'] == KTA_IDENTITY for m in (ledger, register, definition))
              and all(register[name] == 0 for name in FORBIDDEN), 'original complete source-only M64 transfer')
    origins = {r['id']: r for r in original['source_tasks']}
    historical = {r['id']: r for r in inventory['roles'] if r['is_historical_direction']}
    keys = ('target', 'sources', 'train_contents', 'C_contents', 'U_contents', 'validation_contents', 'missing')
    c.require(len(origins) == 120 and set(origins) == set(historical)
              and all(all(origins[sid][key] == role[key] for key in keys)
                      for sid, role in historical.items()), 'exact same old roles and legal C memberships')
    heads = {head['id']: head for sid in origins for head in original['scope_dag'][sid]['heads']
             if head['family'] == 'LOBO'}
    head_paths = {hashlib.sha256(hid.encode()).hexdigest()[:24]: hid for hid in heads}
    contents = {(r['role_id'], r['head_id'], r['content']):r for r in register['contents']}
    probes = {(r['role_id'], r['content']):r for r in register['probes']}
    pools = {(r['role_id'], r['head_id']):r for r in register['pools'] if r['kind'] == 'P'}
    c.require(len(heads) == 480 and len(contents) == 2880 and len(probes) == 1440 and len(pools) == 960,
              'complete original LOBO and strict probe metadata census')
    entries = []
    for hd in register['heads']:
        hid = head_paths.get(Path(hd['path']).stem)
        if hid is None:
            continue
        c.guard()
        c.require(_member(ledger, hd['path']) == hd, 'sealed exact LOBO head')
        marker = _read(hd, 'original KTA1 LOBO role head')
        head = heads[hid]
        sid = marker['role_id']
        role = origins[sid]
        c.require(marker['passed'] and marker['head'] == head and marker['scientific_identity'] == KTA_IDENTITY
                  and head['target'] == role['target'] and len(head['train_contents']) == 9
                  and len(head['held_contents']) == 3
                  and not set(head['train_contents']) & set(head['held_contents'])
                  and set(head['train_contents'] + head['held_contents']) == set(role['C_contents']),
                  'same target, C12, C9 donor scope and three held contents')
        pool = pools[sid, hid]
        prep, rec = pool['preparation'], pool['record']
        c.require(rec['passed'] and rec['role_id'] == sid and rec['train_contents'] == head['train_contents']
                  and rec['audit']['train_contents'] == head['train_tokens']
                  and prep['gamma'] == 1. and prep['donor_contents'] == 9
                  and prep['held_or_query_in_bandwidth'] is False and prep['bandwidth']['seed'] == 2026110201,
                  'same legal P kernel and frozen training-only bandwidth seed')
        c.require({v['content'] for v in marker['content_entries']} == set(head['held_contents']),
                  'all original held contents are directly recorded')
        for row in marker['content_entries']:
            content = row['content']
            c.require(row == contents[sid, hid, content], 'sealed head and transfer registry agree')
            entries.append((row, head, role, probes[sid, content]))
    c.require(len(entries) == 1440 and Counter(v[0]['role_id'] for v in entries) ==
              {sid:12 for sid in origins}, 'all twelve legal held C contents in each of 120 roles')
    sources = dict(KTA1_complete=root_desc, transfer_complete=ledger_desc,
                   original_inventory=inventory_desc, transfer_registry=register_desc)
    return entries, sources


def _score_descriptor(row, head, role, probe):
    marker = _read(dict(path=row['complete_path'], sha256=row['complete_sha256']),
                   'original KTA1 held-C content receipt')
    content = row['content']
    sid = role['id']
    c.require(marker['passed'] and marker['role_id'] == sid and marker['head_id'] == head['id']
              and marker['content'] == content and marker['scientific_identity'] == KTA_IDENTITY
              and all(marker[key] == 0 for key in FORBIDDEN), 'exact legal target-C held score producer')
    barrier = _read(_one(marker, 'predictions-complete.json'), 'old T/S forecast-before-truth barrier')
    c.require(barrier['passed'] and barrier['labels_read'] is False
              and barrier['all_forecasts_committed_before_truth'] and barrier['M_per_parent'] == 64
              and barrier['held_contents'] == [content] and barrier['scientific_identity'] == KTA_IDENTITY,
              'original truth opened after the relevant forecasts were sealed')
    forecast_desc = _one(barrier, 'forecast-identities.json')
    c.require(forecast_desc == _one(marker, 'forecast-identities.json'), 'one original forecast identity')
    forecast = _read(forecast_desc, 'old T kernel seed, role and strict scaler provenance')
    strict = probe['scope_audit']
    c.require(forecast['passed'] and forecast['role_id'] == sid and forecast['head'] == head
              and forecast['content'] == content and forecast['source_only'] and forecast['M'] == 64
              and forecast['seed_key'] == sid+'|'+content+'|KTA1-transfer'
              and forecast['purpose_by_path']['T'] == 'KTA1-transfer-M64-T'
              and all(forecast['identities']['T::'+arm]['features']['shape'] == [4,64,167] for arm in ARMS)
              and forecast['probe']['accepted'] and forecast['probe']['sha256'] == probe['entry']['sha256']
              and forecast['probe']['risk_fingerprint'] == probe['entry']['risk_fingerprint']
              and strict['passed'] and strict['held_content'] == content and strict['target_C_rows'] == 36
              and strict['source_rows'] == 136 and strict['whole_source_content_excluded']
              and strict['target_business_excluded'] and strict['full_C_scaler_reused'] is False,
              'same historical strict probe scale, role-keyed draws and held content')
    result = _member(marker, row['results_path'])
    c.require(result['sha256'] == row['results_sha256'], 'one exact frozen KTA1 held-C score file')
    return result


def _score(desc, row, head, role):
    # One read is sufficient for both byte authentication and decoding.
    raw = c.fs(c.ROOT/c.canonical(desc['path'])).read_bytes()
    c.require(hashlib.sha256(raw).hexdigest() == desc['sha256'], 'frozen KTA1 score SHA')
    result = json.loads(raw)
    c.require(result['passed'] and result['scientific_identity'] == KTA_IDENTITY
              and result['parent_equal'] and result['content_equal_downstream']
              and result['prediction_SHA_unchanged_after_truth'], 'original recorded score semantics')
    paired = {p['variant']: p for p in result['records'] if p['path'] == 'T' and p['variant'] in ARMS}
    c.require(set(paired) == set(ARMS) and all(p['role_id'] == role['id'] and p['head_id'] == head['id']
                  and p['family'] == 'LOBO' and p['content'] == row['content']
                  and p['query_deployment'] == role['target'] and p['M_per_parent'] == 64
                  and p['parents'] == 4 and p['parent_equal'] for p in paired.values()),
              'exact two T-arm scores on one common legal held content')
    s = {arm: float(paired[arm]['representation']['ALL167']['crps_mean_standardized']) for arm in ARMS}
    c.require(all(0 <= value < float('inf') for value in s.values()), 'finite held-C standardized CRPS')
    return dict(role_id=role['id'], content_id=row['content'], query_deployment=role['target'],
                excluded_deployment=role['excluded_deployment'], group=role['group'], head_id=head['id'],
                K00P_ALL167_standardized_CRPS=s['K00P'], K11P_ALL167_standardized_CRPS=s['K11P'],
                K11P_minus_K00P=s['K11P']-s['K00P'], producer_sha256=desc['sha256'])


def run(inventory, selected, attempt):
    import pandas as pd

    gate = _scoring_gate(attempt, selected)
    if selected != 'full360':
        return dict(summary=dict(available=False, reason='备选范围仅含轮换角色，原 KTA1 严格尺度及角色种子无法跨角色复用。'),
                    table=None, sources=dict(matrix_complete=gate))
    start = time.monotonic()
    entries, sources = _prepare(inventory)
    sources['matrix_complete'] = gate
    c.event(operation='DPA1_KTA1_T_LOBO_archive_start', candidate_records=len(entries), scope='historical120')
    rows = []
    for row, head, role, probe in entries:
        c.guard()
        if time.monotonic()-start >= MAX_OPTIONAL_SECONDS:
            return dict(summary=dict(available=False, score_records_verified=len(rows),
                reason='可选上游历史账本达到固定局部处理时限，完整对照留作缺项。'),
                table=None, sources=sources)
        desc = _score_descriptor(row, head, role, probe)
        rows.append(_score(desc, row, head, role))
    table = pd.DataFrame(rows)
    equal = table.groupby('content_id', observed=True).K11P_minus_K00P.mean()
    c.require(len(table) == 1440 and len(equal) > 0 and not table.duplicated(['role_id','content_id']).any(),
              'complete one-row-per-historical-role-and-held-content ledger')
    c.event(operation='DPA1_KTA1_T_LOBO_archive_complete', scored_records=len(table), physical_model_reads=0,
            source_query_reads=0, H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
    summary = dict(available=True, historical_roles=120, rotated_roles_available=0,
                   held_role_content_rows=len(table), distinct_held_contents=len(equal),
                   content_equal_K11P_minus_K00P_CRPS=float(equal.mean()),
                   seconds=time.monotonic()-start, target_C_only=True, used_for_selection=False,
                   score='T path, LOBO, ALL167 standardized CRPS, M64')
    return dict(summary=summary, table=table, sources=sources)
