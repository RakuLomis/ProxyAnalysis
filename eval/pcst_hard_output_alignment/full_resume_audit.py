"""Verify the immutable a02 F2 audit separately from resumed F3–F5 reads."""
from collections import Counter
import json
from pathlib import Path

from . import full_registry as reg


c = reg.c
A02_STOP_SHA = '7e7fe196f8c7b5c9f344dab5d0aca6d8f4337daad61742f2d89cad5c98378af3'
A02_LOG_SHA = 'ea5fc58b9db0c26ed1667b3f08b8e2976fc5c5a83d0b30171ce0dd7c5196b80e'
A02_CONTRACT_SHA = '296dd544d728973593264400d1ec94c3c6cee93a053556cd3d2473f3e2e14fc4'
A02_SOURCE_SHA = '80432bcdbe7bf052196aa362cfc37eb35788dd179e74c20521b86f20f1da709e'
DENIED = ('actual_H_reads', 'H_reads', 'actual_H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
QUERY_FLAGS = ('query_reads', 'query_post_reads', 'query_label_reads', 'source_query_reads',
               'source_query_post_reads', 'source_query_numeric_reads')
F2_ONLY_OPERATIONS = frozenset((
    'HOA1_candidates_sealed_before_truth', 'RCA1_held_C_post_after_replay',
    'PCST1_C_pre_projection', 'PCST1_held_C_post_after_forecast', 'HOA1_F2_held_C_post_after_forecast',
))
ATOMIC = tuple(f'{axis}_{d}' for axis in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet') for d in ('up', 'down'))
HELD_COLUMNS = ['content_token', 'local_visit', *(f'post_{name}' for name in ATOMIC)]


def _desc(path, sha):
    return dict(path=c.rel(path), sha256=sha)


def _log(desc):
    path = c.checked(reg.path(desc), desc['sha256'], 'immutable a02 raw access trace')
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def _session(rows):
    ids = {row['session_id'] for row in rows}
    pids = {row['process_id'] for row in rows}
    c.require(len(ids) == len(pids) == 1 and [row['sequence'] for row in rows] == list(range(1, len(rows)+1)),
              'complete contiguous audit from one original process session')
    c.require(all(not any(row.get(k, 0) for k in DENIED) for row in rows),
              'actual H, query-pre and target U training numerical reads remain closed')
    return ids.pop(), pids.pop()


def _prior(a02, state, source_ids, reused_T_ids):
    a02 = Path(a02).absolute()
    c.require(a02 == reg.OUT/'formal/a02', 'expected exact stopped formal attempt')
    stop_desc = _desc(a02/'stop.json', A02_STOP_SHA)
    access_desc = _desc(a02/'stop-access-log.jsonl', A02_LOG_SHA)
    contract_desc = _desc(a02/'contract.json', A02_CONTRACT_SHA)
    source_desc = _desc(a02/'source-complete.json', A02_SOURCE_SHA)
    stop = reg.read(stop_desc, 'original formal F2 reporting-only stop')
    contract = reg.read(contract_desc, 'original a02 execution contract')
    frozen = reg.read(source_desc, 'original a02 immutable executed source')
    c.require(stop['passed'] is False and stop['stage'] == 'F2-upstream'
              and stop['error_type'] == 'KeyError'
              and stop['error'] == "('346a7ff03beacbd8115683bc', 'fcd95f947a470e86')"
              and '_business_and_tail' in stop['traceback'],
              'recognized a02 stop after materialization and before aggregate completion')
    roles = state['ptv_inventory']['roles']
    c.require(contract['experiment'] == reg.EXPERIMENT and contract['full_authorized'] is True
              and contract['source'] == source_desc and frozen['passed'] and frozen['experiment'] == reg.EXPERIMENT
              and len(contract['role_ids']) == 360 and set(contract['role_ids']) == {r['id'] for r in roles}
              and contract['scope_ids'] == [scope['scope_id'] for scope in state['scopes']]
              and contract['S_scope_ids'] == list(dict.fromkeys(contract['S_scope_ids']))
              and set(contract['S_scope_ids']) == set(source_ids) and len(source_ids) == 72
              and set(reused_T_ids) == set(reg.roster(state)['reused_T'] + reg.roster(state)['first_scopes'])
              and len(set(reused_T_ids)) == 20 and not any(contract['prohibited'].values()),
              'original 360 role, 288 T and 72 S capabilities and closeout semantics')
    rows = _log(access_desc)
    session, process = _session(rows)
    c.require(all(not any(row.get(k, 0) for k in QUERY_FLAGS)
                  and not any(term in row['operation'].lower() for term in ('query', 'labels', 'scored_projection'))
                  for row in rows), 'a02 F2 did not open any query input, labels or scoring interface')
    return rows, dict(stop=stop_desc, access_log=access_desc, contract=contract_desc, source=source_desc,
                      original_cumulative_seconds=stop['cumulative_seconds'], session_id=session,
                      process_id=process, native_event_count=len(rows))


def _forecast_receipt(proof, desc, expected_path):
    c.require(reg.path(desc) == expected_path, 'forecast receipt lies in its own a02 scope')
    seal = proof.receipt(desc)
    c.require(seal['truth_decoded'] is False, 'original forecast receipt predates held post read')
    return seal


def _verify_F2(rows, a02, scopes, source_ids, reused):
    scope_map = {(item['role']['id'], item['split']['scheme'], item['split']['slot']): item for item in scopes}
    by_role = {item['role']['id']: item['role'] for item in scopes}
    train_sets = {rid: set() for rid in by_role}
    for (rid, _, _), scope in scope_map.items():
        train_sets[rid].add(tuple(sorted(scope['split']['train'])))
    c.require(len(scope_map) == 288 and len(by_role) == 36, 'exact original F2 scope map')
    c.require(set(source_ids) <= {item['scope_id'] for item in scopes}, 'only registered S-path scopes')
    proof, pending, held, counts = reg.Reader(), {}, set(), Counter()
    for row in rows:
        op = row['operation']
        if op == 'PTV1_training_component_projection':
            rid, package = row['consumer_role_id'], row['package']
            role = by_role[rid]
            contents = tuple(sorted(row['filter_contents']))
            c.require(row['filtered_before_numeric_materialization'] and (
                (package == 'C-paired' and contents in train_sets[rid]) or
                (package == 'source-pre-flow' and contents == tuple(sorted(role['train_contents']))
                 and set(row['filter_protocols']) <= set(role['sources']))),
                'a02 numeric training projection only from registered C9 or source pre')
            counts[package] += 1
        elif op == 'PCST1_C_pre_projection':
            c.require(row['role_id'] in by_role and row['content_count'] == 3 and row['visits'] == 12
                      and row['filtered_before_numeric'] and row['columns'] == [
                          'content_token', 'local_visit', *(f'pre_{name}' for name in ATOMIC)],
                      'a02 held C3 pre-only projection')
            counts['C3_pre'] += 1
        elif op == 'HOA1_candidates_sealed_before_truth':
            key = row['role_id'], row['split'], row['slot']
            scope = scope_map[key]
            sid = scope['scope_id']
            detail_only = sid in reused
            use_s = sid in source_ids and not detail_only
            c.require(key not in pending and sid == row['scope_id'] and row.get('detail_only', False) is detail_only
                      and row['paths'] == (['T', 'S'] if use_s else ['T']), 'a02 exact T/S candidate roster')
            home = a02/'upstream'/('distribution-supplements' if detail_only else 'scopes')/sid
            marker = 'reference-forecast-complete.json' if detail_only else 'candidate-complete.json'
            seal = _forecast_receipt(proof, row['receipt'], home/marker)
            c.require(seal['scope_id'] == sid, 'a02 candidate forecast belongs to exact scope')
            if not detail_only:
                forecast = c.bound(seal, home/'candidate-forecasts.json', 'a02 original candidate fingerprints')
                c.require(forecast['scope_id'] == sid and forecast['role_id'] == key[0]
                          and forecast['split'] == scope['split'] and forecast['truth_decoded'] is False
                          and forecast['draws'] == 64 and set(forecast['forecasts']) == set(row['paths']),
                          'a02 same hard M64 forecasts were sealed before data access')
            pending[key] = (row, detail_only, home)
            counts['forecast_supplement' if detail_only else 'forecast_fresh'] += 1
        elif op == 'RCA1_held_C_post_after_replay':
            key = row['role_id'], row['split'], row['slot']
            scope = scope_map[key]
            earlier, detail_only, home = pending[key]
            registered = scope['held_pre_source']
            c.require(key not in held and earlier['sequence'] < row['sequence']
                      and row['numeric'] is True and row['purpose'] == 'frozen-connection-score-only'
                      and row['same_paired_row_order'] and row['columns'] == HELD_COLUMNS
                      and set(row['held_contents']) == set(scope['split']['held'])
                      and all(row[k] == registered[k] for k in ('path', 'sha256', 'rows')),
                      'a02 exact registered C3 post narrow columns after prediction')
            seal = _forecast_receipt(proof, row['barrier'], home/'reference-forecast-complete.json')
            c.require(seal['scope_id'] == scope['scope_id']
                      and ((detail_only and row['barrier'] == earlier['receipt'] and seal['detail_only'])
                           or (not detail_only and seal['candidates'] == earlier['receipt'])),
                      'a02 original C3-post receipt binds the preceding new forecast')
            accepted = c.bound(seal, home/'reference-forecast-proof.json', 'a02 exact old forecast replay proof')
            c.require(accepted['scope_id'] == scope['scope_id'] and accepted['role_id'] == key[0]
                      and accepted['split'] == scope['split'] and accepted['truth_decoded'] is False
                      and accepted['exact_replay'] and accepted['original'] == scope['forecast_complete'],
                      'a02 original registered truth path and reference forecasts preserved')
            held.add(key)
            counts['held_C3_post'] += 1
        elif row.get('numeric') is True or op in F2_ONLY_OPERATIONS:
            raise RuntimeError(f'Unexpected a02 F2 numeric operation: {op}')
    c.require(set(pending) == held == set(scope_map)
              and counts['forecast_fresh'] == 268 and counts['forecast_supplement'] == 20
              and counts['held_C3_post'] == counts['C3_pre'] == 288,
              'complete one-to-one chronology for all 288 F2 held-C reads')
    return dict(counts, bound_forecast_receipts=len(proof.receipts), source_query_reads=0)


def verify_prior(a02, state, source_ids, reused_T_ids):
    """Authenticate existing a02 receipts and chronology without reading raw or model values."""
    rows, evidence = _prior(a02, state, source_ids, reused_T_ids)
    timeline = _verify_F2(rows, Path(a02), state['scopes'], set(source_ids), set(reused_T_ids))
    return dict(passed=True, **evidence, F2=timeline, no_raw_numeric_decodes=True)


def audit(prior, events, roles, state, source_ids, evaluation):
    """Use native audits first, then replay existing rules on a derived ordered view."""
    from . import formal, full_evaluation

    prior_rows, evidence = _prior(reg.path(prior['stop']).parent, state, source_ids, evaluation['reused_T_ids'])
    c.require(prior['passed'] and prior['no_raw_numeric_decodes']
              and all(prior[k] == value for k, value in evidence.items()) and prior['F2']['held_C3_post'] == 288,
              'same independently verified a02 lineage at resumed closeout')
    session, process = _session(events)
    c.require(session != evidence['session_id'] and all(row['operation'] not in F2_ONLY_OPERATIONS for row in events),
              'current session does not reopen any F2 held-C or forecast path')
    role_lookup = {r['id']: r for r in roles}
    for row in events:
        if row['operation'] == 'PTV1_training_component_projection' and row['package'] == 'C-paired':
            role = role_lookup[row['consumer_role_id']]
            c.require(set(row['filter_contents']) == set(role['C_contents']),
                      'current numerical training admits exact C12 only')
    current = full_evaluation.audit_access(events, evaluation, list(role_lookup))
    joined = [dict(row, native_sequence=row['sequence'], sequence=j)
              for j, row in enumerate([*prior_rows, *events], start=1)]
    result = formal._audit(joined, roles, state['scopes'], source_ids, evaluation, state)
    c.require(all(result[key] == value for key, value in current.items()),
              'original joined audit agrees with native current query chronology')
    return dict(result, prior_F2=prior,
                current=dict(session_id=session, process_id=process, native_event_count=len(events),
                             held_C3_post_reads=0, query_chronology=current),
                derived_audit_order=dict(kind='session concatenation with copied native_sequence',
                                         prior_offset=0, current_offset=len(prior_rows),
                                         original_traces_rewritten=False))
