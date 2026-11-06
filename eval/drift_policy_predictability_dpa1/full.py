"""DPA1 full replay with disjoint development, confirmation and matrix gates."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import datetime as dt
from io import BytesIO
import json
from pathlib import Path
import time
import traceback

import common as c
import pilot


PILOT = c.OUT / 'pilot/p0-01'
PILOT_SHA = 'b35b59e31d68637ee17cdbcbd5f849036b4187a341a85c6fb84bc7cef26f710f'
PILOT_CHARGE = 589.6973154221196
ACTIVE_START = '2026-11-05T22:05:20+08:00'
LIMIT, FORECAST_GATE, RESERVE = 3600., 2880., 300.
ATTEMPT = c.OUT / 'full/f1-01'


class FullClock(c.PilotClock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = time.time() - dt.datetime.fromisoformat(ACTIVE_START).timestamp()
        c.require(self.prelaunch >= 0., 'registered full activity anchor precedes launch')
        self.start = time.monotonic()
        self.tick = self.start
        self.stage = 'full-provenance'
        self.closing = False
        self.phases = []
        self.planned = None
        self.state_remaining = {True: 108, False: 216}
        self.state_work_seconds = 0.

    def activity(self):
        return PILOT_CHARGE + self.prelaunch + time.monotonic() - self.start

    def estimate(self):
        if self.planned is None:
            return None
        overhead_elapsed = self.activity() - PILOT_CHARGE - self.state_work_seconds
        overhead = max(0., self.planned['overhead'] - overhead_elapsed)
        return self.activity() + overhead + RESERVE + sum(self.state_remaining[k] * self.planned[k]
                                                            for k in self.state_remaining)

    def checkpoint(self, stage=None):
        if stage is not None:
            self.stage = stage
        row = dict(experiment='DPA1', attempt=self.attempt.name, stage=self.stage,
                   activity_seconds=self.activity(), inherited_seconds=PILOT_CHARGE,
                   hard_seconds=LIMIT, forecast_gate_seconds=FORECAST_GATE, reserve_seconds=RESERVE,
                   conservative_cumulative_seconds=self.estimate(), closing=self.closing,
                   remaining_historical_states=self.state_remaining[True],
                   remaining_rotated_states=self.state_remaining[False], full_round_authorized=True)
        c.write(c.OUT / 'budget/full-latest.json', row)
        c.write(self.attempt / 'progress.json', row)
        return row

    def guard(self):
        if self.activity() >= (LIMIT if self.closing else LIMIT - RESERVE):
            raise TimeoutError('DPA1 full cumulative activity boundary')
        if self.closing:
            return
        estimate = self.estimate()
        if estimate is not None and estimate > FORECAST_GATE:
            raise TimeoutError(f'DPA1 projected cumulative {estimate:.1f}s exceeds the 2880s gate')
        if c.fs(c.OUT / 'control/stop-request.json').exists():
            raise InterruptedError('DPA1 safe stop requested')
        if time.monotonic() - self.tick >= 10:
            self.tick = time.monotonic()
            self.checkpoint()


def direct(parent, path, purpose):
    return pilot.direct(parent, path, purpose)


def bind(attempt, contract, inputs, phase, **fields):
    path = attempt / (fields.pop('marker') + '.json')
    files = [contract, *inputs]
    c.seal(path, files, experiment='DPA1', phase=phase, contract=c.descriptor(contract), **fields)
    c.verify_receipt(path)
    return c.descriptor(path)


def _inherit(attempt, clock):
    import assets
    import scopes

    anchor_path = PILOT / 'complete.json'
    anchor = c.auth_json(anchor_path, PILOT_SHA, 'approved DPA1 fixed36 closeout')
    c.verify_receipt(anchor_path)
    c.require(anchor['fixed_roles'] == 36 and anchor['permissions'] == pilot.PERMISSIONS
              and 0 <= PILOT_CHARGE - anchor['cumulative_activity_seconds'] < 1.,
              'exact prior bounded charge and closed pilot capabilities')
    forecast = direct(anchor, PILOT / 'full-budget-forecast.json', 'pilot measured forecast')
    c.require(forecast['recommended_hard_seconds'] == LIMIT and forecast['recommended_forecast_gate_seconds'] == FORECAST_GATE,
              'approved complete-round budget')
    clock.planned = {key: 2*forecast['observed'][label]['maximum_seconds']
                     for key, label in ((True, 'historical'), (False, 'rotated'))}
    clock.planned['overhead'] = sum(v for name, v in forecast['planned_overhead'].items()
                                   if name != 'closeout_reserve_seconds')
    clock.guard()
    state_p = PILOT / 'state-complete.json'
    state_seal = c.verify_receipt(state_p)
    p0 = c.verify_receipt(PILOT / 'P0-complete.json')
    inventory, registry, ancestry = pilot.sources()
    sc = direct(p0, PILOT / 'scope-registry.json', 'exact original pilot scope registry')
    scopes.audit(sc, inventory)
    previous_assets = direct(p0, PILOT / 'material-lineage.json', 'exact pilot lineage')
    new_assets = assets.stage(inventory, registry)
    c.require(new_assets['ancestry'] == previous_assets['ancestry'] and new_assets['roles'] == previous_assets['roles']
              and new_assets['pilot_ids'] == previous_assets['pilot_ids'], 'unchanged material and role provenance')
    for sid, entry in new_assets['entries'].items():
        c.require({k: v for k, v in entry.items() if k != 'available'} ==
                  {k: v for k, v in previous_assets['entries'][sid].items() if k != 'available'},
                  'same qualified lineage descriptor ' + sid)
    active = 'rotated240' if new_assets['missing_historical_ids'] else 'full360'
    admitted = set(sc['scopes'][active]['matrix_ids'])
    c.require(all(new_assets['entries'][sid]['available'] for sid in admitted), 'chosen frozen scope has complete artifacts')
    old_states = direct(state_seal, PILOT / 'state-registry.json', 'reused pilot states')
    old_parents = direct(state_seal, PILOT / 'q3-support-ledger.json', 'reused pilot parent support')
    old_cells = direct(state_seal, PILOT / 'q3-cells.json', 'reused pilot U coverage cells')
    reused = set(sc['pilot_ids']) & admitted
    c.require({row['role_id'] for row in old_states} == set(sc['pilot_ids']), 'exact fixed36 endpoint reuse')
    clock.state_remaining[True] = sum(new_assets['roles'][s]['is_historical_direction'] for s in admitted-reused)
    clock.state_remaining[False] = len(admitted-reused)-clock.state_remaining[True]
    contract = attempt / 'contract.json'
    c.immutable(contract, dict(passed=True, experiment='DPA1', phase='DPA1-full', full_round_authorized=True,
        approval_question_item_id='call_78541c0ddf96408cbdcced04f50ea6b2', selected_scope=active,
        hard_seconds=LIMIT, forecast_gate_seconds=FORECAST_GATE, reserve_seconds=RESERVE,
        inherited_seconds=PILOT_CHARGE, active_started_at=ACTIVE_START, pilot_complete=c.descriptor(anchor_path),
        pilot_state_complete=c.descriptor(state_p), scope_ids=sorted(admitted), reused_pilot_ids=sorted(reused),
        actual_H_allowed=False, actual_H_pre_allowed=False, source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False, stage_gated_source_outcomes=True,
        source_query_outcomes_allowed_after_gate=True, plan=c.descriptor(c.PLAN), ancestry=ancestry,
        threshold=.5, development_minimum_F1_U_delta=.005, C_cost_overall=.01, C_cost_by_deployment=.02,
        no_new_fits=True, no_new_inference=True))
    c.immutable(attempt / 'scope-registry.json', sc)
    c.immutable(attempt / 'material-lineage.json', new_assets)
    c.immutable(attempt / 'source-provenance.json', ancestry)
    files = []
    names = ('full.py', 'outcomes.py', 'analysis.py', 'full_report.py', 'upstream.py',
             'metrics.py', 'assets.py', 'scopes.py', 'q3.py', 'common.py', 'pilot.py')
    original = {Path(k).name: h for k, h in p0['files'].items() if '/source-snapshot/' in k}
    for name in names:
        source = c.CODE / name
        if name in original:
            c.checked(source, original[name], 'frozen pilot code for exact reuse')
        copy = attempt / 'source-snapshot' / name
        content = c.fs(source).read_bytes()
        if c.fs(copy).exists():
            c.require(c.fs(copy).read_bytes() == content, 'existing source snapshot exact')
        else:
            c.atomic(copy, content)
        files.append(copy)
    execution = bind(attempt, contract, files, 'DPA1-execution', marker='execution-complete', selected_scope=active)
    return dict(contract=contract, inventory=inventory, registry=registry, ancestry=ancestry, scopes=sc,
                assets=new_assets, selected=active, admitted=admitted, reused=reused,
                old_states=old_states, old_parents=old_parents, old_cells=old_cells, execution=execution)


def _verify_state_ledgers(attempt, admitted):
    states = c.read(attempt / 'state-registry.json')
    parents = c.read(attempt / 'q3-support-ledger.json')
    cells = c.read(attempt / 'q3-cells.json')
    c.require(len(states) == len(admitted) and {x['role_id'] for x in states} == admitted
              and len(parents) == 144*len(states) and len(cells) == 4*len(states), 'complete state readback shape')
    c.require(len({(r['role_id'], r['parent_token']) for r in parents}) == len(parents), 'unique state parent membership')
    tally = defaultdict(Counter)
    role_counts = Counter(row['role_id'] for row in parents)
    for row in parents:
        if row['is_U']:
            tally[row['role_id'], row['source_deployment'], row['class_id']][row['in_range']] += 1
    cell_keys = {(row['role_id'], row['source_deployment'], row['class_id']) for row in cells}
    c.require(len(cell_keys) == len(cells) and cell_keys == set(tally), 'readback exact authorized U cells')
    lowest = defaultdict(list)
    for cell in cells:
        key = (cell['role_id'], cell['source_deployment'], cell['class_id'])
        n = tally[key][True]
        c.require(tally[key].total() == 12 and n == cell['in_range'] and n/12 == cell['coverage'], 'exact pooled Q3 cell')
        lowest[key[0]].append(n)
    for row in states:
        sid = row['role_id']
        counts = lowest[sid]
        c.require(role_counts[sid] == 144 and len(counts) == 4 and row['min_in_range'] == min(counts)
                  and row['gate_enabled'] == (min(counts) >= 6) and row['support_score'] == min(counts)/12,
                  'each sealed gate matches the independently pooled parents')
    return dict(passed=True, roles=len(states), parents=len(parents), U_cells=len(cells),
                exact_choice_replay=True, source_outcomes_decoded=0)


def _states(attempt, prep, clock):
    import assets
    import q3

    selected, admitted, reused = prep['selected'], prep['admitted'], prep['reused']
    contract = prep['contract']
    reader = assets.configure(prep['assets'], sorted(admitted-reused))
    by_id = prep['assets']['roles']
    records = [dict(row, reused_pilot_state=True) for row in prep['old_states'] if row['role_id'] in reused]
    parents = [row for row in prep['old_parents'] if row['role_id'] in reused]
    cells = [row for row in prep['old_cells'] if row['role_id'] in reused]
    labels = prep['assets']['content_labels']
    for sid in sorted(admitted-reused):
        c.guard()
        start = time.perf_counter()
        role = by_id[sid]
        result = q3.build(role, content_labels=labels, **reader.read(role))
        state = result['state']
        duration = time.perf_counter() - start
        c.require(state['passed'] and state['role_id'] == sid, 'accepted full state identity')
        records.append(dict(state, wall_seconds=duration, reused_pilot_state=False))
        parents.extend(result['parents'])
        cells.extend(result['cells'])
        old = role['is_historical_direction']
        clock.state_remaining[old] -= 1
        clock.state_work_seconds += duration
        if (len(records)-len(reused)) % 36 == 0:
            c.progress('DPA1-full-states', complete=len(records), total=len(admitted), source_outcome_decodes=0)
    c.require(clock.state_remaining == {True: 0, False: 0}, 'all admitted states completed')
    records.sort(key=lambda row: row['role_id'])
    files = []
    for name, value in [('state-registry.json', records), ('q3-support-ledger.json', parents), ('q3-cells.json', cells)]:
        path = attempt / name
        c.immutable(path, value)
        files.append(path)
    check = _verify_state_ledgers(attempt, admitted)
    c.immutable(attempt / 'state-readback.json', check)
    seal = bind(attempt, contract, [*files, attempt / 'scope-registry.json', attempt / 'material-lineage.json',
                attempt / 'state-readback.json', c.ROOT / prep['execution']['path'], PILOT / 'state-complete.json'],
                'DPA1-states-complete', marker='state-complete', selected_scope=selected, role_count=len(records),
                source_query_outcomes_decoded=0)
    return records, seal


def _write_parquet(path, frame):
    c.require(not c.fs(path).exists(), 'new outcome artifact path ' + c.rel(path))
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False, engine='pyarrow', compression='zstd')
    c.atomic(path, buffer.getvalue())
    return path


def _gate(attempt, prep, reader, state, phase, deployment=None, prerequisites=None):
    prerequisites = {} if prerequisites is None else prerequisites
    suffix = phase if deployment is None else phase+'-'+deployment
    capability = reader.capabilities(phase, deployment)
    path = attempt / f'outcome-capabilities-{suffix}.json'
    c.immutable(path, capability)
    marker = bind(attempt, prep['contract'], [path, c.ROOT/state['path'],
        *(c.ROOT/item['path'] for item in prerequisites.values())],
        'DPA1-outcomes-'+phase, marker='outcome-access-'+suffix, selected_scope=prep['selected'],
        state_complete=state, meta_holdout_deployment=deployment, prerequisites=prerequisites)
    return capability, marker


def _selection(path, choices, prep, *, rules=None):
    registry = {(row['scope_id'], row['arm']): row['model'] for row in prep['registry']['records']}
    roles = prep['assets']['roles']
    rows = []
    for sid, use in sorted(choices.items()):
        endpoint = 'K11P' if use else 'K00P'
        perm = 'K11Pperm' if use else 'K00P'
        target = roles[sid]['query_deployment']
        rows.append(dict(scope_id=sid, gate_enabled=use, endpoint_arm=endpoint,
                         endpoint=registry[sid, endpoint], perm_endpoint=registry[sid, perm],
                         query_deployment=target, selected_rule=None if rules is None else rules[target],
                         source_archive=prep['ancestry']['future_scored_archive']))
    c.immutable(path, rows)
    return path


def _tables(tables, prefix, section):
    import pandas as pd

    for key, value in section.items():
        if isinstance(value, pd.DataFrame):
            tables[prefix+'-'+key] = value


def _strict(attempt, prep, state, states, reader, legacy, tables, clock):
    import analysis
    import metrics

    masks = {row['group']: row['missing'] for row in prep['inventory']['roles']}
    by_id = prep['assets']['roles']
    dev_files = []
    developments = []
    rules = {}
    selected = prep['scopes']['scopes'][prep['selected']]['strict']
    with clock.phase('P1-strict-development'):
        for deployment, group in sorted(selected['by_deployment'].items()):
            capability, barrier = _gate(attempt, prep, reader, state, 'development', deployment)
            ids = capability['role_contents']
            frame = reader.read('development', barrier, deployment)
            directory = attempt / 'strict' / 'development' / deployment
            payload = _write_parquet(directory / 'cropped-feedback.parquet', frame)
            aliases = metrics.alias_predictions(frame, [by_id[sid] for sid in ids],
                                                {sid: states[sid] for sid in ids}, contents=ids)
            result = analysis.development(aliases, masks, legacy)
            c.require(result['meta_holdout_deployment'] == deployment, 'exact held deployment selector')
            rules[deployment] = result['selected_policy']
            record = {key: result[key] for key in ('selected_policy', 'meta_holdout_deployment', 'delta_F1_U',
                      'utility_threshold', 'passes_utility_gate', 'F1_C_cost_pass')}
            record.update(performance=result['performance'].to_dict('records'), costs=result['costs'].to_dict('records'),
                          support=group['development_support'])
            path = directory / 'decision.json'
            c.immutable(path, record)
            marker = directory / 'complete.json'
            c.seal(marker, [path, payload, c.ROOT/barrier['path']], experiment='DPA1',
                   phase='DPA1-one-deployment-development', meta_holdout_deployment=deployment,
                   selected_scope=prep['selected'], state_complete=state)
            dev_files.append(marker)
            developments.append(record)
            _tables(tables, 'strict-dev-'+deployment, result)
            c.progress('DPA1-development-sealed', deployment=deployment, sealed=len(dev_files), total=4)
        c.require(len(dev_files) == len(rules) == 4, 'all four separate development procedures')
        confirm_ids = reader.capabilities('confirmation')['role_contents']
        choices = {sid: states[sid] and rules[by_id[sid]['query_deployment']] == 'Gate-K11' for sid in confirm_ids}
        rules_path = attempt / 'strict-rules.json'
        c.immutable(rules_path, developments)
        choice_path = _selection(attempt / 'strict-choices.json', choices, prep, rules=rules)
        choice_seal = bind(attempt, prep['contract'], [rules_path, choice_path, *dev_files, c.ROOT/state['path']],
                           'DPA1-strict-choices', marker='strict-choices-complete', selected_scope=prep['selected'],
                           state_complete=state, roles=len(choices), held_deployments=4,
                           confirmation_outcomes_decoded=0)
    with clock.phase('P1-strict-confirmation'):
        capability, barrier = _gate(attempt, prep, reader, state, 'confirmation',
                                    prerequisites={'strict_choices':choice_seal})
        frame = reader.read('confirmation', barrier)
        aliases = metrics.alias_predictions(frame, [by_id[sid] for sid in confirm_ids], choices, contents=confirm_ids)
        result = analysis.confirmation(aliases, masks, legacy)
        support = dict(selected['confirmation_support'], actual_distinct_contents=result['summary']['independent_contents'],
                       actual_distinct_visits=result['summary']['physical_visits'])
        c.require(support['expected_distinct_visits'] == support['actual_distinct_visits'] == 96
                  and support['expected_distinct_contents'] == support['actual_distinct_contents'] == 6,
                  'strict support measured by physical identity')
        confirmation = dict(performance=result['performance'].to_dict('records'),
            comparisons=result['comparisons'].to_dict('records'), deployments=result['deployment_comparisons'].to_dict('records'),
            support=support, selected_enabled_roles=result['summary']['enabled_roles'], descriptive_only=True)
        proof_path = attempt / 'strict-confirmation.json'
        c.immutable(proof_path, confirmation)
        payload = _write_parquet(attempt / 'strict-confirmation-aliased.parquet', aliases)
        strict_seal = bind(attempt, prep['contract'], [proof_path, payload, c.ROOT/barrier['path'],
            c.ROOT/choice_seal['path']], 'DPA1-strict-complete', marker='strict-complete',
            selected_scope=prep['selected'], state_complete=state, descriptive_only=True,
            confirmation_roles=support['roles'], independent_contents=6, distinct_visits=96)
        _tables(tables, 'strict-confirmation', result)
    return dict(development=developments, confirmation=confirmation), strict_seal, choice_seal


def _replay_original(frame, prep, legacy, masks):
    full = c.auth_json(c.ROOT/prep['ancestry']['PTV1_statistics']['path'], prep['ancestry']['PTV1_statistics']['sha256'],
                       'original sealed PTV1 statistics for exact replay')
    summary = direct(full, c.FULL / 'statistics/summary.json', 'original PTV1 scores after matrix authorization')
    rows = []
    for (arm, _, _, mask), rows_in_cell in frame.groupby(['arm','excluded_deployment','query_deployment','group'], observed=True):
        values, _, _ = legacy._cell(rows_in_cell, masks[mask])
        rows.append((arm, values))
    originals = summary['performance' if prep['selected']=='full360' else 'additional_performance']
    errors = []
    for item in originals:
        scope = [values for arm, values in rows if arm == item['arm']]
        c.require(len(scope) == (36 if prep['selected']=='full360' else 24), 'same original estimator cell support')
        for metric in legacy.METRICS:
            errors.append(abs(sum(values[metric] for values in scope)/len(scope)-item[metric]))
    c.require(len(errors) == 4*len(legacy.METRICS) and max(errors) < 1e-12, 'original four-arm score replay')
    return dict(passed=True, arms=4, metrics=len(errors), max_absolute_difference=max(errors),
                original_summary_sha256=full['files'][c.rel(c.FULL/'statistics/summary.json')])


def _matrix(attempt, prep, state, states, reader, legacy, tables, strict_seal, matrix_choices):
    import analysis
    import metrics

    capability, gate = _gate(attempt, prep, reader, state, 'matrix',
        prerequisites={'strict_complete':strict_seal, 'matrix_choices':matrix_choices})
    frame = reader.read('matrix', gate)
    roles = [prep['assets']['roles'][sid] for sid in capability['role_contents']]
    masks = {role['group']: role['missing'] for role in roles}
    aliases = metrics.alias_predictions(frame, roles, states)
    replay = _replay_original(frame, prep, legacy, masks)
    inference = metrics.inference(aliases, masks, legacy)
    details = analysis.retrospective(aliases, states, masks, legacy, pooled=(inference['cells'], inference['performance']))
    matrix = dict(performance=inference['performance'].to_dict('records'), comparisons=inference['comparisons'],
                  bootstrap=inference['bootstrap'], signal_summary=details['signal_summary'],
                  costs=details['costs'].to_dict('records'), summary=details['summary'], baseline_replay=replay,
                  source_rows=len(frame), scored_policy_rows=len(aliases),
                  direction_comparisons=details['direction_comparisons'].to_dict('records'),
                  deployment_comparisons=details['deployment_comparisons'].to_dict('records'),
                  flips=details['flips'].to_dict('records'))
    _tables(tables, 'matrix', details)
    path = attempt / 'matrix-results.json'
    c.immutable(path, matrix)
    payload = _write_parquet(attempt / 'matrix-aliased-predictions.parquet', aliases)
    marker = bind(attempt, prep['contract'], [path, payload, c.ROOT/gate['path'], c.ROOT/matrix_choices['path'],
        c.ROOT/strict_seal['path']], 'DPA1-matrix-complete', marker='matrix-complete', selected_scope=prep['selected'],
        state_complete=state, roles=len(roles), source_rows=len(frame), scored_policy_rows=len(aliases))
    return matrix, marker


def _check_access(attempt, reader):
    log = [json.loads(row) for row in c.fs(c.OUT/'access-log.jsonl').read_text(encoding='utf8').splitlines()]
    current = [row for row in log if row['session_id'] == c.SESSION]
    events = [row for row in current if row.get('operation')=='DPA1_scoped_source_query_decode_complete']
    c.require(len(events)==6 and [row['phase'] for row in events] == ['development']*4+['confirmation','matrix']
              and len(reader.opened)==6, 'observed independent development, confirmation and matrix access order')
    for row in events:
        c.require(all(row[key] == 0 for key in ('actual_H_reads','actual_H_pre_reads','query_pre_reads',
            'target_U_training_numeric_reads','new_predictions')), 'no forbidden outcome access')
    c.immutable(attempt/'outcome-access-audit.json',dict(passed=True, events=events, scoped_projections=6,
        development_read_rows=sum(row['rows'] for row in events if row['phase']=='development'),
        confirmation_read_rows=events[4]['rows'], matrix_read_rows=events[5]['rows'],
        original_query_files_read=0, upstream_source_C_reads_separate=True))
    return dict(pilot.PERMISSIONS, source_query_prediction_decodes=6, source_query_label_decodes=6,
                scoped_archive_projections=6, prediction_alias_only=True,
                development_read_rows=sum(row['rows'] for row in events if row['phase']=='development'),
                confirmation_read_rows=events[4]['rows'], matrix_read_rows=events[5]['rows'])


def run(attempt):
    clock = FullClock(attempt)
    c.initialize(clock)
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    states = None
    try:
        with clock.phase('P0-reuse-and-freeze'):
            prep = _inherit(attempt, clock)
        with clock.phase('P0-integration-check'):
            import pandas as pd
            import pyarrow
            import torch
            import metrics
            import outcomes
            import full_report

            c.require(torch.cuda.is_available(), 'DPA1 CUDA64 statistical backend')
            torch.set_num_threads(1)
            legacy = metrics.reference_statistics()
            c.immutable(attempt/'outcome-reader-engineering.json', outcomes.engineering())
        with clock.phase('P0-complete-training-states'):
            records, states = _states(attempt, prep, clock)
            choices = {row['role_id']: row['gate_enabled'] for row in records}
            choice_path = _selection(attempt/'matrix-choices.json', choices, prep)
            matrix_choices = bind(attempt, prep['contract'], [choice_path, c.ROOT/states['path']],
                'DPA1-matrix-choices', marker='matrix-choices-complete', selected_scope=prep['selected'],
                state_complete=states, roles=len(choices), source_outcomes_decoded=0)
        c.progress('DPA1-all-states-sealed', roles=len(choices), reused=len(prep['reused']),
                   enabled=sum(choices.values()), state_complete=states)
        reader = outcomes.configure(prep['inventory'], prep['scopes'], prep['selected'], c.descriptor(prep['contract']), states)
        tables = {}
        strict, strict_seal, strict_choices = _strict(attempt, prep, states, choices, reader, legacy, tables, clock)
        with clock.phase('P2-fixed-matrix'):
            matrix, matrix_seal = _matrix(attempt, prep, states, choices, reader, legacy, tables, strict_seal, matrix_choices)
        with clock.phase('P3-upstream-compatibility'):
            import upstream

            c.require(matrix_seal['path'] == c.rel(attempt/'matrix-complete.json'), 'upstream diagnostics follow frozen evaluation')
            upstream_data = upstream.run(prep['inventory'], prep['selected'], attempt)
            upper = upstream_data['summary']
            if upstream_data.get('table') is not None:
                tables['upstream-historical-C-LOBO'] = upstream_data['table']
            upper_path = attempt/'upstream-compatibility.json'
            c.immutable(upper_path, dict(summary=upper, sources=upstream_data.get('sources', {})))
        with clock.phase('P3-verification-and-report'):
            permissions = _check_access(attempt, reader)
            counts = dict(roles=len(records), reused_pilot_roles=len(prep['reused']), new_state_roles=len(records)-len(prep['reused']),
                          gate_enabled=sum(choices.values()), gate_disabled=len(choices)-sum(choices.values()),
                          parents=len(records)*144, historical_roles=sum(row['is_historical_direction'] for row in records),
                          material_branches=dict(Counter(row['producer']['branch'] for row in records)))
            scope = prep['scopes']['scopes'][prep['selected']]
            summary = dict(experiment='DPA1', status='completed', selected_scope=prep['selected'], counts=counts,
                scope_support=dict(matrix=scope['matrix_support'], strict=scope['strict']['confirmation_support']),
                strict=strict, matrix=matrix, upstream=upper, permissions=permissions, timings=clock.phases.copy(),
                budget=clock.checkpoint(), inherited_audit_gaps=prep['inventory']['known_audit_gaps'],
                seals=dict(execution=prep['execution'], states=states, matrix_choices=matrix_choices,
                           strict_choices=strict_choices, strict=strict_seal, matrix=matrix_seal,
                           upstream=c.descriptor(upper_path), access=c.descriptor(attempt/'outcome-access-audit.json')),
                runtime=dict(pandas=pd.__version__, arrow=pyarrow.__version__, torch=torch.__version__,
                             device=torch.cuda.get_device_name(0), dtype='float64'))
            report = full_report.run(summary, attempt, tables)
            c.require(report['passed'], 'complete DPA1 report and tables')
        clock.closing = True
        audit = attempt/'access-log.snapshot.jsonl'
        c.atomic(audit, c.fs(c.OUT/'access-log.jsonl').read_bytes())
        files = [c.ROOT/v['path'] for v in summary['seals'].values()]
        final = bind(attempt, prep['contract'], [*files, audit, c.ROOT/report['complete']['path']],
            'DPA1-full-completed', marker='complete', completed=True, selected_scope=prep['selected'],
            cumulative_activity_seconds=clock.activity(), report=report['report'], summary=report['summary'])
        clock.checkpoint('full-completed')
        c.progress('DPA1-full-completed', seal=final, report=report['report'])
        return True
    except BaseException as exc:
        stage = clock.stage
        clock.closing = True
        c.immutable(attempt/'stop.json', dict(passed=False, phase=stage, type=type(exc).__name__, reason=str(exc),
            traceback=traceback.format_exc(), cumulative_activity_seconds=clock.activity(), state_complete=states))
        clock.checkpoint('full-stopped')
        c.progress('DPA1-full-stopped', reason=str(exc), phase=stage)
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    raise SystemExit(0 if run(ATTEMPT) else 1)
