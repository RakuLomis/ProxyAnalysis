"""Run the bounded engineering pilot on the fixed 36 PTV1 training scopes."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import time
import traceback

import common as c


PREPARATION_SHA = '66344f3ada99f2fd026f24a2faa61528d925ffb855f355705a55aa6dcf66b49c'
AUTHORITY = c.OUT / 'budget/authorization.json'
PILOT_LIMIT = 3600.0
RESERVE = 300.0


class PilotClock(c.Clock):
    def __init__(self, inherited, active_started_at):
        super().__init__()
        self.limit = PILOT_LIMIT
        self.reserve = RESERVE
        self.inherited = inherited
        self.session_start = time.monotonic()
        self.prelaunch_seconds = time.time() - dt.datetime.fromisoformat(active_started_at).timestamp()
        c.require(self.prelaunch_seconds >= 0, 'pilot activity anchor precedes launch')

    def activity(self):
        return self.inherited + self.prelaunch_seconds + (time.monotonic() - self.session_start)

    def guard(self):
        if not self.closing:
            super().guard()
        elif self.activity() >= self.limit:
            raise TimeoutError('PTV1 cumulative hard cap reached during closeout')


def _contract():
    authority = c.science_authorized()
    preparation = c.OUT / 'preparation/complete.json'
    c.checked(preparation, PREPARATION_SHA, 'previous sealed preparation')
    c.require(authority['preparation_seal'] == c.descriptor(preparation), 'prior preparation binding')
    c.require(authority['hard_seconds'] == PILOT_LIMIT and authority['reserve_seconds'] == RESERVE,
              'approved one-hour cumulative cap with five minutes of closeout')
    prior = c.read(preparation)
    inherited = float(prior['charged_activity_seconds'])
    c.require(inherited == authority['inherited_seconds'], 'exact prior cumulative activity')
    return authority, preparation, PilotClock(inherited, authority['active_started_at'])


def _inventory(preparation):
    c.verify_receipt(preparation)
    seal_path = c.OUT / 'P0/complete.json'
    seal = c.verify_receipt(seal_path)
    name = c.rel(c.OUT / 'P0/inventory.json')
    return c.auth_json(c.ROOT / name, seal['files'][name], 'fixed PTV1 training-scope inventory')


def run(attempt_name):
    c.require(re.fullmatch(r'p1-\d\d', attempt_name), 'canonical pilot attempt identifier')
    authority, preparation, clock = _contract()
    c.initialize(clock)
    clock.guard()
    attempt = c.OUT / 'pilot' / attempt_name
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    c.immutable(attempt / 'start.json', dict(started=True, pid=os.getpid(), authority=c.descriptor(AUTHORITY),
                                            initial_activity_seconds=clock.activity()))

    role_records = []
    roles = []
    failure = None
    current_role = None
    monitor = None
    pool = None
    torch = None
    reader = None
    gpu = {}
    runtime = {}
    pool_close = None
    execution_path = attempt / 'execution.json'
    try:
        with clock.phase('P1-authentication-and-runtime'):
            files = [c.CODE / name for name in ('pilot.py', 'pilot_new.py', 'pilot_reference.py', 'pilot_closeout.py')]
            c.seal(execution_path, [*files, preparation, AUTHORITY], phase='P1', fixed_roles=36)
            inventory = _inventory(preparation)
            roles = sorted(inventory['pilot_roles'], key=lambda role: (not role['is_historical_direction'], role['id']))
            c.require(len(roles) == 36 and sum(r['is_historical_direction'] for r in roles) == 12,
                      'fixed 12 historical and 24 new roles')

            os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
            import pandas
            import pyarrow
            import torch
            import pilot_closeout
            import pilot_new
            import pilot_reference
            import production_math
            import training_reader as reader
            from engineering import _GPU

            c.require(torch.cuda.is_available(), 'CUDA is required for PTV1 numerical work')
            torch.set_num_threads(1)
            torch.use_deterministic_algorithms(True)
            torch.cuda.reset_peak_memory_stats()
            runtime = dict(python=sys.version.split()[0], pandas=pandas.__version__, arrow=pyarrow.__version__,
                           torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0))
            monitor = _GPU()
            monitor.start()
            reader.configure(inventory, [r['id'] for r in roles])
            math = production_math.load(inventory)
        for role in roles:
            clock.guard()
            current_role = role['id']
            c.progress('P1-role-start', role_id=current_role, completed=len(role_records),
                       total=36, activity_seconds=clock.activity())
            if role['is_historical_direction']:
                record = pilot_reference.run(inventory, role, math, reader, attempt)
            else:
                if pool is None:
                    pool = pilot_new.make_pool(math)
                record = pilot_new.run(inventory, role, math, reader, attempt, pool=pool)
            c.require(record['role_id'] == current_role and len(record['endpoints']) == 4, 'complete four-arm role')
            c.immutable(attempt / 'records' / current_role / 'record.json', record)
            role_records.append(record)
            reader.clear_cache()
            c.progress('P1-role-complete', role_id=current_role, completed=len(role_records), total=36,
                       seconds=record['stage_seconds']['total'], activity_seconds=clock.activity())
        current_role = None
    except BaseException as exc:
        failure = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc(), role_id=current_role)
        c.progress('P1-stopping', error=failure, completed=len(role_records), activity_seconds=clock.activity())
    finally:
        clock.closing = True
        clock.checkpoint('P1-closeout')
        try:
            if pool is not None:
                pool_close = pool.close()
            if monitor is not None:
                gpu = monitor.finish()
            if torch is not None and torch.cuda.is_initialized():
                gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                           peak_reserved_bytes=torch.cuda.max_memory_reserved())
        except Exception as exc:
            close_error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
            failure = dict(original=failure, closeout=close_error)

    permissions = dict(actual_H_reads=0, H_reads=0, query_pre_reads=0, query_decodes=0,
                       source_query_decodes=0, target_U_training_numeric_reads=0,
                       reader=reader.access_snapshot() if reader is not None else {})
    status = 'completed' if failure is None and len(role_records) == 36 else 'stopped'
    live_log = c.OUT / 'access-log.jsonl'
    audit_snapshot = attempt / 'access-log.snapshot.jsonl'
    c.atomic(audit_snapshot, c.fs(live_log).read_bytes())
    source_seals = {name: c.descriptor(path) for name, path in (
        ('preparation', preparation), ('P0', c.OUT / 'P0/complete.json'), ('authorization', AUTHORITY),
        ('execution', execution_path), ('access_snapshot', audit_snapshot)) if c.fs(path).is_file()}
    summary = dict(experiment='PTV1', attempt=attempt_name, status=status, passed=status == 'completed',
                   error=failure, roles=role_records, fixed_role_ids=[r['id'] for r in roles],
                   gpu=gpu, runtime=runtime, activity_seconds=clock.activity(), inherited_seconds=clock.inherited,
                   hard_seconds=clock.limit, reserve_seconds=clock.reserve, phases=clock.phases,
                   permissions=permissions, source_seals=source_seals, worker_pool=pool_close,
                   full_round_authorized=False)
    summary_path = attempt / 'summary.json'
    c.immutable(summary_path, summary)
    try:
        import pilot_closeout
        result = pilot_closeout.run(summary_path)
        c.require(result['verification_passed'] and result['passed'] == (status == 'completed'),
                  'independent closeout agrees with execution state')
        c.progress('P1-final', report=result['report'], complete=result['complete'], status=status,
                   activity_seconds=clock.activity())
    except Exception as exc:
        c.immutable(attempt / 'closeout-error.json', dict(passed=False, error=str(exc), traceback=traceback.format_exc(),
                                                         summary=c.descriptor(summary_path)))
        c.progress('P1-closeout-error', error=str(exc), status=status, activity_seconds=clock.activity())
        status = 'stopped'
    clock.checkpoint('P1-' + status)
    return status == 'completed'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt', nargs='?', default='p1-01')
    raise SystemExit(0 if run(parser.parse_args().attempt) else 1)
