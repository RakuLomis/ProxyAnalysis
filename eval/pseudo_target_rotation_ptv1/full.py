"""PTV1 complete 360-role run with model, prediction and scoring barriers."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import traceback

import common as c


PILOT = c.OUT / 'pilot/p1-01'
PILOT_SHA = 'c155606b80bbfa6c12e4ca8921a20dd1651fc1f12c943ea5ac85d8cf4209a8fb'
INHERITED = 2262.1160354937892
ACTIVE_STARTED_AT = '2026-11-05T16:20:00+08:00'
LIMIT, FORECAST_GATE, RESERVE = 14400., 11520., 300.
ARMS = ('S', 'K00P', 'K11P', 'K11Pperm')
FORBIDDEN = ('actual_H_reads', 'H_reads', 'actual_H_pre_reads', 'query_pre_reads',
             'source_query_pre_reads', 'target_U_training_numeric_reads')


class FullClock:
    def __init__(self, attempt):
        self.attempt = attempt
        self.limit = LIMIT
        self.reserve = RESERVE
        self.closing = False
        self.base = INHERITED + time.time() - dt.datetime.fromisoformat(ACTIVE_STARTED_AT).timestamp()
        self.started = time.monotonic()
        self.tick = self.started
        self.stage = 'authorization-and-readback'
        self.remaining = {True: 108, False: 216}
        self.rate = None
        self.observed = {True: [], False: []}
        self.evaluation_started = None
        self.phases = []

    def activity(self):
        return self.base + time.monotonic() - self.started

    def estimate(self):
        if self.rate is None:
            return None
        evaluation_elapsed = 0. if self.evaluation_started is None else time.monotonic() - self.evaluation_started
        pending = max(0., 1200. - evaluation_elapsed) + RESERVE
        for historical, count in self.remaining.items():
            values = sorted(self.observed[historical])
            observed_tail = values[math.ceil(.9 * len(values)) - 1] if len(values) >= 6 else 0.
            pending += 1.25 * count * max(self.rate[historical], observed_tail)
        return self.activity() + pending

    def checkpoint(self, stage=None):
        if stage is not None:
            self.stage = stage
        value = dict(experiment='PTV1', attempt=self.attempt.name, stage=self.stage, pid=os.getpid(),
                     activity_seconds=self.activity(), inherited_seconds=INHERITED,
                     hard_seconds=LIMIT, forecast_gate_seconds=FORECAST_GATE, reserve_seconds=RESERVE,
                     conservative_cumulative_seconds=self.estimate(), closing=self.closing,
                     remaining_historical_roles=self.remaining[True], remaining_new_roles=self.remaining[False],
                     full_round_authorized=True, updated_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        c.write(self.attempt / 'progress.json', value)
        c.write(c.OUT / 'budget/full-latest.json', value)
        return value

    def guard(self):
        available = LIMIT if self.closing else LIMIT - RESERVE
        if self.activity() >= available:
            raise TimeoutError('PTV1 cumulative activity reached the budget boundary')
        if self.closing:
            return
        if c.fs(c.OUT / 'control/stop-request.json').exists():
            raise InterruptedError('PTV1 safe stop requested')
        if time.monotonic() - self.tick >= 10:
            self.tick = time.monotonic()
            self.checkpoint()
            self.check_forecast()

    def check_forecast(self):
        estimate = self.estimate()
        if estimate is not None and estimate > FORECAST_GATE:
            raise TimeoutError(f'PTV1 conservative cumulative estimate {estimate:.1f}s exceeds {FORECAST_GATE:.0f}s')

    @contextmanager
    def phase(self, stage):
        self.checkpoint(stage)
        self.guard()
        start = time.perf_counter()
        c.event(operation='full_phase_start', phase=stage)
        try:
            yield
        finally:
            row = dict(stage=stage, seconds=time.perf_counter() - start)
            self.phases.append(row)
            c.event(operation='full_phase_end', **row)
            self.checkpoint()


def _load_pilot():
    marker = PILOT / 'pilot-closeout-complete.json'
    c.checked(marker, PILOT_SHA, 'PTV1 accepted pilot anchor')
    seal = c.verify_receipt(marker)
    c.require(seal['execution_passed'] and seal['verified_roles'] == 36 and seal['verified_endpoints'] == 144,
              'fixed pilot completed with 144 verified endpoints')

    def direct(name):
        path = PILOT / name
        return c.auth_json(path, seal['files'][c.rel(path)], 'PTV1 direct pilot closeout member')

    proof = direct('closeout-verification.json')
    forecast = direct('full-budget-forecast.json')
    c.require(proof['pilot_complete'] and proof['historical_endpoints'] == 48 and proof['new_endpoints'] == 96,
              'exact 48 old and 96 new pilot endpoints')
    c.require(0 <= INHERITED - proof['activity_seconds'] < 1 and forecast['available'] and
              forecast['recommended_hard_hours'] == 4 and forecast['recommended_forecast_gate_hours'] == 3.2,
              'exact completed prior charge and approved forecast source')
    p0 = c.OUT / 'P0/complete.json'
    preparation = c.OUT / 'preparation/complete.json'
    c.require(all(c.descriptor(path) in proof['source_seals'] for path in (p0, preparation)),
              'existing pilot source chain binds P0 and preparation')
    for source in proof['source_seals']:
        c.checked(c.ROOT / c.canonical(source['path']), source['sha256'], 'pilot source member readback')
    p0_seal = c.verify_receipt(p0)
    inv_path = c.OUT / 'P0/inventory.json'
    inventory = c.auth_json(inv_path, p0_seal['files'][c.rel(inv_path)], 'same 360 role P0 inventory')
    bindings = dict(preparation=c.descriptor(preparation), P0=c.descriptor(p0), pilot=c.descriptor(marker),
                    forecast=c.descriptor(PILOT / 'full-budget-forecast.json'))
    return inventory, proof, forecast, bindings


def _contract(attempt, inventory, bindings):
    all_roles = sorted(r['id'] for r in inventory['roles'])
    pilot = sorted(r['id'] for r in inventory['pilot_roles'])
    remaining = sorted(set(all_roles) - set(pilot))
    c.require(len(all_roles) == 360 and len(pilot) == 36 and len(remaining) == 324, 'exact frozen role cardinality')
    path = attempt / 'contract.json'
    c.immutable(path, dict(passed=True, experiment='PTV1', phase='P2-P3', full_round_authorized=True,
        approval_question_item_id='call_53ef67d01ec744ad87923f93ed9b000d',
        hard_seconds=LIMIT, forecast_gate_seconds=FORECAST_GATE, reserve_seconds=RESERVE,
        inherited_seconds=INHERITED, active_started_at=ACTIVE_STARTED_AT, all_role_ids=all_roles,
        pilot_role_ids=pilot, remaining_role_ids=remaining, arms=list(ARMS),
        actual_H_allowed=False, actual_H_pre_allowed=False, source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False, source_query_decode_allowed=False,
        source_query_enabled_after_models_seal=True, labels_enabled_after_predictions_seal=True, seals=bindings))
    return path


def _freeze_sources(attempt, contract):
    session = attempt / 'sessions' / c._SESSION
    sources = {}
    for name in ('full.py', 'full_training.py', 'full_evaluation.py', 'full_report.py', 'statistics.py'):
        source = c.CODE / name
        snapshot = session / 'source' / name
        c.atomic(snapshot, c.fs(source).read_bytes())
        c.require(c.sha(source) == c.sha(snapshot), 'exact source snapshot ' + name)
        sources[name] = c.descriptor(snapshot)
    execution = session / 'execution.json'
    c.seal(execution, [contract, *(c.ROOT / d['path'] for d in sources.values())],
           experiment='PTV1', phase='P2-P3', sources=sources)
    return execution


def _assert_sources(execution):
    state = c.verify_receipt(execution)
    for name, item in state['sources'].items():
        c.checked(c.CODE / name, item['sha256'], 'same running full-round source')


def _validated_endpoint(scope_id, arm, endpoint, historical, reused):
    refs = {key: endpoint[key] for key in ('model', 'metadata', 'complete')}
    seal = c.auth_json(c.ROOT / c.canonical(refs['complete']['path']), refs['complete']['sha256'],
                       'complete role endpoint before global model barrier')
    c.require(seal['passed'] and seal['role_id'] == scope_id and seal['arm'] == arm, 'sealed endpoint identity')
    for item in (refs['model'], refs['metadata']):
        c.require(seal['files'].get(item['path']) == item['sha256'], 'direct model and metadata binding')
        c.checked(c.ROOT / c.canonical(item['path']), item['sha256'], 'opaque accepted endpoint content')
    md = c.read(c.ROOT / refs['metadata']['path'])
    audit = md['risk_audit']
    c.require(md['accepted'] and md.get('scope_id', md.get('role_id')) == scope_id and md['arm'] == arm
              and md['lambda_x'] == .0025 and md['t'] == 4 and md.get('tau', 0) == 0
              and md['bias_regularized'] is False and md['sha256'] == refs['model']['sha256']
              and audit['accepted'] and audit['row_count'] == (336 if arm == 'S' else 1488)
              and 0 <= audit['max_gradient'] <= 1e-5 and 0 <= audit['objective_replay_error'] < 1e-10
              and 0 <= audit['gradient_replay_error'] < 1e-10, 'ordinary CE accepted risk with original gates')
    if historical:
        replay = next((name for name in seal['files'] if name.endswith('/replay.json')), None)
        c.require(replay is not None, 'historical reference has original risk replay')
        current = c.auth_json(c.ROOT / c.canonical(replay), seal['files'][replay], 'historical original risk replay proof')
        c.require(current['accepted'] and current['risk_fingerprint'] == md['risk_fingerprint'] and
                  0 <= current['original_objective_abs_difference'] < 1e-10, 'historical risk replay identity')
    return dict(scope_id=scope_id, arm=arm, historical=historical, pilot_reused=reused,
                risk_fingerprint=md['risk_fingerprint'], **refs)


def _model_barrier(attempt, contract, execution, inventory, proof, fresh):
    roles = {r['id']: r for r in inventory['roles']}
    pilot_ids = {r['id'] for r in inventory['pilot_roles']}
    rows = []
    for item in proof['endpoints']:
        sid = item['scope_id']
        c.require(sid in pilot_ids and roles[sid]['is_historical_direction'] == item['historical'], 'same pilot role')
        rows.append(_validated_endpoint(sid, item['arm'], item, item['historical'], True))
    for record in fresh:
        sid = record['role_id']
        old = roles[sid]['is_historical_direction']
        c.require(sid not in pilot_ids and old == record['is_historical_direction'], 'same remaining role')
        for item in record['endpoints']:
            rows.append(_validated_endpoint(sid, item['arm'], item, old, False))
    identities = {(item['scope_id'], item['arm']) for item in rows}
    c.require(len(rows) == len(identities) == 1440 and identities == {(sid, arm) for sid in roles for arm in ARMS},
              'one unique endpoint for each of 360 × 4 models')
    c.require(sum(r['historical'] for r in rows) == 480 and sum(r['pilot_reused'] for r in rows) == 144,
              'expected historical and pilot reference counts')
    rows.sort(key=lambda item: (item['scope_id'], ARMS.index(item['arm'])))
    registry = attempt / 'model-registry.json'
    binding = c.descriptor(contract)
    c.immutable(registry, dict(passed=True, records=rows, role_count=360, logical_endpoint_count=1440, contract=binding))
    barrier = attempt / 'models-complete.json'
    if c.fs(barrier).exists():
        previous = c.verify_receipt(barrier)
        c.require(previous['contract'] == binding and previous['logical_endpoint_count'] == 1440
                  and previous['files'][c.rel(registry)] == c.sha(registry), 'compatible existing model barrier')
    else:
        c.seal(barrier, [registry, contract, execution, PILOT / 'pilot-closeout-complete.json'],
               experiment='PTV1', phase='P2-models-complete', role_count=360, logical_endpoint_count=1440,
               full_round_authorized=True, contract=binding)
    return c.descriptor(barrier)


def _record_path(attempt, role_id):
    return attempt / 'records' / c.canonical(role_id) / 'record.json'


@contextmanager
def _single_runner(attempt):
    import msvcrt
    c.ensure_directory(attempt)
    with c.fs(attempt / 'worker.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def run(attempt):
    with _single_runner(attempt):
        clock = FullClock(attempt)
        c.initialize(clock)
        monitor = None
        runner = None
        models = None
        evaluation = None
        report = None
        current = None
        try:
            with clock.phase('P2-authentication'):
                inventory, proof, forecast, bindings = _load_pilot()
                contract = _contract(attempt, inventory, bindings)
                execution = _freeze_sources(attempt, contract)
                clock.rate = {old: max(forecast[key][-1]['p90_seconds'], forecast[key][-1]['slowest_direction_mean_seconds'])
                              for old, key in ((True, 'historical_stage_costs'), (False, 'new_stage_costs'))}
                clock.check_forecast()
                os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
                import pandas
                import pyarrow
                import torch
                import full_training
                import full_evaluation
                import full_report
                from engineering import _GPU

                c.require(torch.cuda.is_available(), 'full PTV1 requires CUDA')
                torch.set_num_threads(1)
                torch.use_deterministic_algorithms(True)
                torch.cuda.reset_peak_memory_stats()
                monitor = _GPU()
                monitor.start()
                runner = full_training.configure(inventory, contract, c.sha(contract), attempt)
                runtime = dict(python=sys.version.split()[0], pandas=pandas.__version__, arrow=pyarrow.__version__,
                               torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name())
            pilot_ids = {r['id'] for r in inventory['pilot_roles']}
            remainder = sorted((r for r in inventory['roles'] if r['id'] not in pilot_ids),
                               key=lambda r: (not r['is_historical_direction'], r['id']))
            fresh = []
            pool = None
            with clock.phase('P2-remaining-training'):
                for role in remainder:
                    clock.guard()
                    current = role['id']
                    path = _record_path(attempt, current)
                    old = role['is_historical_direction']
                    if c.fs(path).exists():
                        record = c.read(path)
                        for endpoint in record['endpoints']:
                            _validated_endpoint(current, endpoint['arm'], endpoint, old, False)
                    else:
                        if not old and pool is None:
                            pool = runner.make_pool()
                        record = runner.run(role, pool=pool)
                        c.require(record['passed'] and record['role_id'] == current and len(record['endpoints']) == 4,
                                  'all arms passed before advancing')
                        c.immutable(path, record)
                    fresh.append(record)
                    clock.observed[old].append(record['stage_seconds']['total'])
                    clock.remaining[old] -= 1
                    progress = clock.checkpoint()
                    c.progress('full-role-complete', role_id=current, historical=old,
                               role_seconds=record['stage_seconds']['total'], remaining_new=clock.remaining[False],
                               remaining_historical=clock.remaining[True], activity_seconds=progress['activity_seconds'],
                               conservative_cumulative_seconds=progress['conservative_cumulative_seconds'])
                    clock.check_forecast()
                current = None
                runner.close()
            clock.evaluation_started = time.monotonic()
            with clock.phase('P2-model-barrier'):
                _assert_sources(execution)
                models = _model_barrier(attempt, contract, execution, inventory, proof, fresh)
                c.progress('full-model-barrier-complete', role_count=360, logical_endpoint_count=1440, seal=models)
            with clock.phase('P2-source-query-evaluation'):
                evaluation = full_evaluation.run(inventory, models, runner.math, attempt)
                c.progress('full-source-query-complete', merged_complete=evaluation['merged_complete'])
            with clock.phase('P3-statistics-and-report'):
                gpu = monitor.finish()
                monitor = None
                gpu.update(interpretation='PTV1 production training and source-query inference',
                           peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                           peak_reserved_bytes=torch.cuda.max_memory_reserved())
                summary = dict(permissions=evaluation['access'], models_complete=models,
                    predictions_complete=evaluation['predictions_complete'],
                    evaluation_input_complete=evaluation['merged_complete'],
                    training_counts=dict(logical_endpoints=1440, pilot_endpoints=144, historical_endpoints=480,
                                         new_LR=864, historical_replays=432),
                    timings=dict(phases=clock.phases.copy(), roles=[dict(role_id=r['role_id'],
                        stage_seconds=r['stage_seconds']) for r in fresh]), gpu=gpu, budget=clock.checkpoint(),
                    barriers=dict(model_before_query=True, prediction_before_labels=True), old_replay=evaluation['replay'],
                    runtime=runtime)
                report = full_report.run(inventory, evaluation['frame'], attempt, summary)
            clock.closing = True
            _assert_sources(execution)
            c.require(report['passed'], 'independent statistics and report seal')
            c.require(all(evaluation['access'].get(key, 0) == 0 for key in FORBIDDEN)
                      and all(event.get(key, 0) == 0 for event in c._events for key in FORBIDDEN),
                      'full session has zero forbidden numeric reads')
            audit = execution.parent / 'access-log.snapshot.jsonl'
            c.atomic(audit, c.fs(c.OUT / 'access-log.jsonl').read_bytes())
            final = attempt / 'complete.json'
            files = [contract, execution, audit, *(c.ROOT / d['path'] for d in
                     (models, evaluation['predictions_complete'], evaluation['merged_complete'], report['complete']))]
            c.seal(final, files, experiment='PTV1', completed=True, roles=360, logical_endpoints=1440,
                   report=report, activity_seconds=clock.activity())
            c.verify_receipt(final)
            clock.checkpoint('full-completed')
            c.progress('PTV1-full-completed', seal=c.descriptor(final), report=report.get('report'))
            return True
        except BaseException as exc:
            clock.closing = True
            if monitor is not None:
                try:
                    monitor.finish()
                except Exception:
                    pass
            if runner is not None:
                try:
                    runner.close()
                except Exception:
                    pass
            c.immutable(attempt / 'sessions' / c._SESSION / 'stop.json', dict(passed=False,
                role_id=current, phase=clock.stage, type=type(exc).__name__, reason=str(exc),
                traceback=traceback.format_exc(), activity_seconds=clock.activity(),
                models_complete=models, predictions_complete=None if evaluation is None else evaluation.get('predictions_complete')))
            clock.checkpoint('full-stopped')
            c.progress('PTV1-full-stopped', phase=clock.stage, role_id=current, reason=str(exc))
            return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt', nargs='?', default='f1-01')
    name = parser.parse_args().attempt
    c.require(re.fullmatch(r'f1-\d\d', name), 'canonical full-round attempt name')
    raise SystemExit(0 if run(c.OUT / 'full' / name) else 1)
