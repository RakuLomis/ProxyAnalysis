"""Read-only RFD1 original-risk replay, independent of preparation insertion order.

This adapter never calls an optimizer or a persistence routine.  It reconstructs
the same ordered risks and original parameter audits as the scientific pipeline.
Only the historical fingerprint *list order* is ignored: complete dictionaries
are compared as a canonical multiset, with multiplicity preserved.  Ordered
tensor fingerprints, mathematical contexts and every other preparation field
remain strict.  The caller writes the new independent-process audit receipt.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import math
import time

import common as c


VERSION = 'RFD1-readonly-original-risk-replay-order-adapter-v1'
_FP_LIST = 'original_old_fingerprint_replays'
_TOL = 1e-10


def _canonical(value):
    return json.dumps(c.clean(value), sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False)


def _fingerprint_multiset(rows):
    c.require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
              'complete historical fingerprint dictionaries, not summaries')
    return Counter(_canonical(row) for row in rows)


def compare_preparation(saved, expected):
    """Exact metadata comparison except semantically unordered full FP records."""
    c.require(isinstance(saved, dict) and isinstance(expected, dict)
              and set(saved) == set(expected) and _FP_LIST in saved,
              'independent preparation complete schema')
    left = {key: value for key, value in saved.items() if key != _FP_LIST}
    right = {key: value for key, value in expected.items() if key != _FP_LIST}
    c.require(_canonical(left) == _canonical(right),
              'independent preparation all ordered risks, arms, scope and contract')
    c.require(_fingerprint_multiset(saved[_FP_LIST]) == _fingerprint_multiset(expected[_FP_LIST]),
              'independent original historical fingerprints, preserving every field and multiplicity')
    return dict(passed=True, historical_fingerprint_records=len(saved[_FP_LIST]),
                order_only_difference=saved[_FP_LIST] != expected[_FP_LIST],
                comparison='canonical multiset of complete dictionaries',
                risk_signatures_ordered_and_exact=True, all_other_fields_exact=True)


def _member(directory, receipt, name, purpose):
    path = directory / name
    key = c.rel(path)
    c.require(key in receipt['files'], 'scope receipt directly binds ' + name)
    return c.checked(path, receipt['files'][key], purpose)


def _number_close(a, b, purpose, tolerance=_TOL):
    c.require(isinstance(a, (int, float)) and not isinstance(a, bool)
              and isinstance(b, (int, float)) and not isinstance(b, bool)
              and math.isfinite(float(a)) and math.isfinite(float(b))
              and abs(float(a) - float(b)) < tolerance, purpose)
    return abs(float(a) - float(b))


def _record_map(rows, key, purpose):
    c.require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows), purpose)
    values = {key(row): row for row in rows}
    c.require(len(values) == len(rows), purpose + ': unique records')
    return values


def _compare_diagnostics(saved, actual):
    """Replay original atom/slot CE without changing its risk or tolerances."""
    errors = []
    for key in ('scope_id', 'level', 'arm', 'query_reads'):
        c.require(saved[key] == actual[key], 'same original atomic diagnostic ' + key)
    for key in ('data_CE', 'atomic_formula_CE', 'regularization'):
        errors.append(_number_close(saved[key], actual[key], 'original training diagnostic ' + key))
    c.require(float(actual['atomic_replay_error']) < _TOL,
              'original atomic formula and weighted risk replay tolerance')
    for name, key in [('slots', lambda row: row['slot']),
                      ('atomic_risks', lambda row: (row['atom'], row['class_id'],
                                                   bool(row.get('in_optimized_risk', False))))]:
        left = _record_map(saved[name], key, 'saved complete ' + name)
        right = _record_map(actual[name], key, 'replayed complete ' + name)
        c.require(set(left) == set(right), 'same complete original ' + name + ' identities')
        for ident in left:
            a, b = left[ident], right[ident]
            c.require(set(a) == set(b), 'same original ' + name + ' record fields')
            for field in a:
                x, y = a[field], b[field]
                if isinstance(x, float) or isinstance(y, float):
                    errors.append(_number_close(x, y, 'original ' + name + ' ' + field))
                else:
                    c.require(x == y, 'same original ' + name + ' ' + field)
    c.require(set(saved['weight_squared_norms']) == set(actual['weight_squared_norms']),
              'same original three weight blocks')
    for key in saved['weight_squared_norms']:
        errors.append(_number_close(saved['weight_squared_norms'][key], actual['weight_squared_norms'][key],
                                    'original weight block norm ' + key))
    return max(errors or [0.])


def _optimizer_policy(meta, audit, purpose):
    import readouts
    saved = meta['optimizer']
    c.require(saved['accepted'] is True and audit['accepted'] is True,
              purpose + ': accepted original risk')
    c.require(float(saved['t']) == 4. and saved['dimensions'] == 167,
              purpose + ': same t4 and x167')
    c.require(saved['lbfgs_updates'] <= readouts.POLICY['lbfgs_phase_updates']
              and saved['newton_updates'] <= readouts.POLICY['newton_max_updates']
              and saved['function_evaluations'] <= readouts.POLICY['max_eval'],
              purpose + ': unchanged numerical budget')
    c.require(audit['policy'] == readouts.POLICY and float(audit['lambda_x']) == .0025
              and audit['bias_regularized'] is False
              and float(audit['max_gradient']) <= readouts.POLICY['original_gradient_max']
              and float(audit['objective_replay_error']) < _TOL
              and float(audit['gradient_replay_error']) < _TOL,
              purpose + ': independent original-coordinate numerical gates')
    return _number_close(audit['objective'], saved['objective'], purpose + ': original saved objective')


def run_scope(scope, cfg, reader, manifest):
    """Authenticate and independently replay all21 endpoints; zero fits/writes."""
    import torch
    import pipeline
    import risk_builder
    import readouts

    started = time.perf_counter()
    c.guard()
    directory = c.OUT / 'scopes' / scope['id']
    marker = directory / 'complete.json'
    receipt = c.verify_receipt(marker)
    contract_hash = c.sha(c.OUT / 'contract.json')
    c.require(receipt['scope_id'] == scope['id'] and receipt['level'] == scope['level']
              and receipt['models'] == 21 and receipt['contract_sha256'] == contract_hash,
              'same accepted complete original scope before independent replay')
    saved_preparation = c.read(_member(directory, receipt, 'preparation.json',
                                      'independent registered preparation metadata'))
    saved_audit = c.read(_member(directory, receipt, 'material-audit.json',
                                'independent original material audit'))
    registry = c.read(_member(directory, receipt, 'registry.json',
                             'independent accepted original endpoint registry'))['endpoints']
    original_diagnostics = c.read(_member(directory, receipt, 'training-risks.json',
                                         'independent original atom and slot risks'))
    registered = _record_map(registry, lambda row: row['arm'], 'all21 original endpoints')
    diagnostic_map = _record_map(original_diagnostics, lambda row: row['arm'],
                                 'all21 original training diagnostics')
    c.require(set(registered) == set(diagnostic_map) == set(c.ARMS) and len(registered) == 21,
              'complete fixed21 scope registry and diagnostic matrix')

    atoms = reader.load_scope(scope)
    built = risk_builder.build(scope, atoms, manifest)
    risks = built['risks']
    c.require(set(risks) == set(c.ARMS) and _canonical(saved_audit) == _canonical(built['audit']),
              'exact original fixed21 risks and material audit')
    refs = atoms['refs']
    c.require(set(refs) <= set(c.ARMS), 'registered historical reference arms only')
    states, historical_entries = {}, {}
    for arm in refs:
        c.guard()
        state, entry = pipeline.verify_reference(scope, arm, risks[arm], atoms)
        states[arm], historical_entries[arm] = state, entry
    signatures = {arm: pipeline.signature(scope, arm, data, atoms)[0]
                  for arm, data in risks.items()}
    expected_preparation = dict(passed=True, scope_id=scope['id'], level=scope['level'],
        risk_signatures=signatures, old_reference_arms=sorted(refs), contract_sha256=contract_hash,
        expected_new_fits=21-len(refs),
        original_old_fingerprint_replays=[historical_entries[arm]['historical_fingerprint'] for arm in refs])
    preparation = compare_preparation(saved_preparation, expected_preparation)
    coordinate = torch.load(_member(directory, receipt, 'coordinates.pt',
                                    'independent sealed same-scope coordinates'),
                            map_location='cuda', weights_only=True)
    c.require(set(coordinate) == {'mu', 'scale'}
              and all(torch.equal(coordinate[key], atoms[key]) for key in ('mu', 'scale')),
              'same exact frozen training coordinate')
    prepared = time.perf_counter()

    audits, diagnostics, objective_errors, diagnostic_errors = [], [], [], []
    for arm in c.ARMS:
        c.guard()
        previous = registered[arm]
        c.require(previous['scope_id'] == scope['id'] and previous['level'] == scope['level']
                  and previous['accepted'] is True and bool(previous['new_scientific_model']) == (arm not in refs),
                  'original registry scope/arm and origin qualification')
        if arm in refs:
            state, entry = states[arm], historical_entries[arm]
            for key in ('path', 'sha256', 'metadata_path', 'metadata_sha256', 'historical_fingerprint'):
                c.require(_canonical(previous[key]) == _canonical(entry[key]),
                          'same original historical endpoint ' + key)
            meta = c.auth_json(c.ROOT / entry['metadata_path'], entry['metadata_sha256'],
                               'independent original historical optimizer metadata')
            audit = entry['risk_audit']
        else:
            path = directory / 'models' / (arm + '.pt')
            side = path.with_suffix('.json')
            endpoint_receipt = c.verify_receipt(path.with_suffix('.complete.json'))
            fingerprint, context = pipeline.signature(scope, arm, risks[arm], atoms)
            c.require(endpoint_receipt['scope_id'] == scope['id'] and endpoint_receipt['arm'] == arm
                      and endpoint_receipt['contract_sha256'] == contract_hash
                      and endpoint_receipt['fingerprint'] == fingerprint,
                      'same accepted owned endpoint and exact ordered-risk fingerprint')
            c.require(previous['path'] == c.rel(path) and previous['metadata_path'] == c.rel(side),
                      'owned original endpoint paths')
            for member, expected_hash in ((path, previous['sha256']), (side, previous['metadata_sha256'])):
                key = c.rel(member)
                c.require(receipt['files'].get(key) == expected_hash
                          and endpoint_receipt['files'].get(key) == expected_hash,
                          'scope and endpoint directly bind original owned member')
            meta = c.auth_json(side, previous['metadata_sha256'], 'independent original owned optimizer metadata')
            c.require(meta['scope_id'] == scope['id'] and meta['level'] == scope['level'] and meta['arm'] == arm
                      and meta['sha256'] == previous['sha256'] and meta['fingerprint'] == fingerprint
                      and _canonical(meta['context']) == _canonical(context)
                      and meta['contract_sha256'] == contract_hash,
                      'same original owned context, model identity and contract')
            parameter_path = c.checked(path, previous['sha256'], 'independent owned parameter replay')
            c.event(operation='independent_training_parameter_read', scope_id=scope['id'], level=scope['level'],
                    arm=arm, path=c.rel(path), numerical=False, model_parameters=True, data_scope='model-parameters')
            state = torch.load(parameter_path, map_location='cuda', weights_only=True)
            c.require(all(key in state and torch.equal(state[key], atoms[key]) for key in ('mu', 'scale')),
                      'owned model exact original coordinate')
            audit = readouts.audit(state, risks[arm])
            entry = dict(previous, risk_audit=audit, new_fit=False)
        objective_errors.append(_optimizer_policy(meta, audit, 'independent ' + arm))
        c.require(previous['training_rows'] == len(risks[arm]['x'])
                  and float(previous['t_readout']) == 4., 'same original risk row count and t4')
        diagnostic = pipeline.training_diagnostics(scope, arm, state, risks[arm], atoms,
                                                    manifest, built['row_slots'][arm])
        diagnostic_errors.append(_compare_diagnostics(diagnostic_map[arm], diagnostic))
        audits.append(dict(entry, new_fit=False, independent_readonly_replay=True))
        diagnostics.append(diagnostic)
    c.require(len(audits) == 21 and not any(row['new_fit'] for row in audits),
              'complete independent21 endpoints with zero fitting')
    elapsed = time.perf_counter()-started
    timing = dict(scope_id=scope['id'], level=scope['level'], prepare_seconds=prepared-started,
                  fit_and_diagnostic_wall_seconds=0., replay_and_diagnostic_wall_seconds=time.perf_counter()-prepared,
                  total_seconds=elapsed, new_fits=0, owned_scientific_models=21-len(refs),
                  old_reused=len(refs), expected_new_fits=0, models=21, query_reads=0)
    return dict(entries=audits, timing=timing, complete_path=marker,
                atomic_replay_error=max(float(row['atomic_replay_error']) for row in diagnostics),
                original_diagnostic_replay_error=max(diagnostic_errors or [0.]),
                original_objective_replay_error=max(objective_errors or [0.]),
                preparation_comparison=preparation,
                preparation_order_normalized=preparation['order_only_difference'],
                metadata_order_adapter_version=VERSION, new_fits=0, old_scope_writes=0,
                source_query_pre_reads=0, actual_H_pre_reads=0, target_U_training_numeric_reads=0)


def synthetic_metadata_order():
    """Artificial order-only acceptance plus exact risk/FP rejection; zero I/O."""
    import copy
    fingerprints = [dict(available=True, kind='producer-a', fingerprint='1'*64),
                    dict(available=True, kind='producer-b', fingerprint='2'*64),
                    dict(available=False, kind='legacy', current_ordered_risk='3'*64,
                         preserved_historical_limitation=True)]
    base = dict(passed=True, scope_id='synthetic', level='source',
                risk_signatures={'P': '4'*64, 'G': '5'*64}, old_reference_arms=['G', 'P', 'S'],
                contract_sha256='6'*64, expected_new_fits=18,
                original_old_fingerprint_replays=fingerprints)
    reordered = json.loads(json.dumps(base, sort_keys=True))
    reordered[_FP_LIST] = list(reversed(reordered[_FP_LIST]))
    accepted = compare_preparation(base, reordered)
    rejected = []
    for name, change in [
        ('ordered-risk-fingerprint', lambda value: value['risk_signatures'].__setitem__('P', 'a'*64)),
        ('old-complete-fingerprint', lambda value: value[_FP_LIST][0].__setitem__('fingerprint', 'b'*64)),
        ('fingerprint-multiplicity', lambda value: value[_FP_LIST].append(copy.deepcopy(value[_FP_LIST][0]))),
        ('old-fingerprint-field', lambda value: value[_FP_LIST][1].__setitem__('kind', 'other-producer')),
        ('contract', lambda value: value.__setitem__('contract_sha256', 'c'*64)),
        ('reference-arm', lambda value: value['old_reference_arms'].append('foreign')),
        ('unexpected-field', lambda value: value.__setitem__('extra', 'not-allowed')),
    ]:
        bad = copy.deepcopy(reordered);change(bad)
        try:
            compare_preparation(base, bad)
        except RuntimeError:
            rejected.append(name)
        else:
            raise RuntimeError('RFD1 independent synthetic invalid metadata accepted: ' + name)
    c.require(len(rejected) == 7 and accepted['order_only_difference'],
              'independent order-only positive case and all exact mismatch negatives')
    return dict(passed=True, version=VERSION, order_only_accepted=True, negative_cases=rejected,
                real_training_reads=0, query_reads=0, model_loads=0, optimizer_calls=0,
                file_writes=0, scientific_source_changed=False)
