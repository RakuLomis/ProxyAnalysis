"""Append-only completion of the B1 statistical scalar trajectory coverage."""

from pathlib import Path
from time import perf_counter
import traceback

from . import common as c


def _key(row):
    return row['rows'], row['dimensions'], row['classes'], row['arm']


def run(home=None):
    """Synthetic only. Call after real pilot timing has finished."""
    home = c.OUT/'engineering/additional-replay-a01' if home is None else Path(home)
    c.require(home.is_relative_to(c.OUT) and not home.exists(), 'new replay namespace')
    home.mkdir(parents=True)
    clock = c.Clock(home)
    started = perf_counter()
    stage = 'metadata-certification'
    try:
        p1_path = c.HOME/'P1-complete.json'
        p1 = c.read(p1_path)
        c.require(p1['passed'] and p1['stage'] == 'P1-complete' and p1['numerical']['passed']
                  and p1['numerical']['execution'] == 'graph'
                  and p1['numerical']['selected_concurrency'] == 1
                  and p1['numerical']['steps_per_phase'] == 1200
                  and p1['numerical']['numerical_tolerances'] == c.TOLERANCES,
                  'same original production replay policy')
        source = c.read(p1['source'], 'original pilot source manifest')
        for item in source:
            c.checked(item['live'], 'unchanged accepted pilot source')
            c.checked(item['archived'], 'original immutable source archive')
            c.require(item['live']['sha256'] == item['archived']['sha256'], 'same original source bytes')
        own = Path(__file__).resolve()
        snapshot = home/'source-snapshot'/own.relative_to(c.ROOT)
        c.first.atomic(snapshot, own.read_bytes())
        own_source = dict(live=c.desc(own), archived=c.desc(snapshot))
        all_keys = {(n, d, k, arm) for n in (60, 90, 240, 360) for d in (6, 178)
                    for k in (5, 30) for arm in (c.ARMS if d == 178 else ('Post-SUP',))}
        original = p1['numerical']['profile']
        c.require(len(original) == 11 and len({_key(row) for row in original}) == 11
                  and {_key(row) for row in original} <= all_keys
                  and all(row['passed'] and row['concurrency'] == 1 for row in original),
                  'exact eleven independently accepted production cases')
        reused = {_key(row): row for row in original}
        pending = sorted(all_keys-set(reused))
        c.require(len(all_keys) == 40 and len(pending) == 29, 'fixed additional replay roster')
        from eval.pcst_connection_crps_audit.runtime import numeric_runtime
        torch, runtime = numeric_runtime()
        c.require(runtime == p1['runtime'], 'same accepted CUDA runtime')
        from . import network, trainer
        from .run import replay
        from .tests_training import make_fixture
        fixed_final = {(60, 178, 5, 'Post-SUP'): (120, 720),
                       (60, 178, 5, 'ProxyTracer-P'): (120, 360)}
        records, stop_checks = [], []
        stage = 'production-trajectory-replays'
        clock.progress(stage, reusable_cases=11, completed=0, remaining=29)
        for n, d, k, arm in pending:
            c.guard()
            j = make_fixture(n, d, k, arm, c.RECIPES[0], c.SELECT_SEED)
            begin = perf_counter()
            a, = trainer.fit_jobs([j], execution='eager', guard=c.guard)
            eager_seconds = perf_counter()-begin
            begin = perf_counter()
            b, = trainer.fit_jobs([j], execution='graph', guard=c.guard)
            graph_seconds = perf_counter()-begin
            checked = replay(a, b, j, torch)
            row = dict(rows=n, dimensions=d, classes=k, arm=arm, concurrency=1,
                       seed=c.SELECT_SEED, recipe=c.RECIPES[0], production_steps_per_phase=1200,
                       eager_seconds=eager_seconds, graph_seconds=graph_seconds, **checked)
            records.append(row)
            c.put(home/'progress-cases.json', dict(passed=False, records=records, stop_checks=stop_checks), replace=True)
            c.require(checked['passed'], 'additional full production scalar trajectory replay')
            if (n, d, k, arm) in fixed_final:
                for stop_at in fixed_final[n, d, k, arm]:
                    c.guard()
                    begin = perf_counter()
                    stopped, = trainer.fit_jobs([j], execution='graph', guard=c.guard, stop_at=stop_at)
                    expected = b['snapshots'][stop_at]
                    measured = stopped['state']
                    param_error = max(float((expected[name]-measured[name]).abs().max()) for name in expected)
                    left, right = network.predict(expected, j['xpost']), network.predict(measured, j['xpost'])
                    actual = stopped['audit']
                    ce_steps = stop_at
                    ssl_steps = 0 if arm == 'Post-SUP' else 1200
                    passed = (param_error <= c.TOLERANCES['parameters_atol'] and
                              bool(torch.allclose(left, right, atol=c.TOLERANCES['logits_atol'],
                                                  rtol=c.TOLERANCES['logits_rtol'])) and
                              actual['production_schedule'] and actual['final_step'] == stop_at and
                              actual['CE_updates'] == ce_steps and actual['SSL_updates'] == ssl_steps and
                              sum(v['steps'] for v in actual['phases']) == ce_steps+ssl_steps)
                    stop_checks.append(dict(rows=n, dimensions=d, classes=k, arm=arm, stop_at=stop_at,
                        CE_updates=actual['CE_updates'], SSL_updates=actual['SSL_updates'],
                        actual_phases=len(actual['phases']), parameter_max_abs=param_error,
                        logits_max_abs=float((left-right).abs().max()), passed=passed,
                        seconds=perf_counter()-begin))
                    c.require(passed, 'selected final schedule is exact full-trajectory prefix')
            clock.progress(stage, reusable_cases=11, completed=len(records), remaining=29-len(records))
        c.require({_key(row) for row in records} == set(pending) and len(records) == 29
                  and len(stop_checks) == 4 and all(v['passed'] for v in stop_checks), 'complete bounded supplement')
        for item in source:
            c.checked(item['live'], 'unchanged source throughout synthetic supplement')
        c.checked(own_source['live'], 'unchanged additional replay source')
        clock.closing = True
        value = dict(passed=True, stage='additional-replay-complete', synthetic_only=True,
                     original_P1=c.desc(p1_path), original_source=p1['source'], own_source=own_source,
                     base_P1=c.desc(p1_path), source=p1['source'], execution='graph', steps_per_phase=1200,
                     runtime=runtime, selected_execution='graph', concurrency=1,
                     original_reused_cases=11, new_cases=29, total_qualified_cases=40,
                     all_production_cases=[dict(rows=n, dimensions=d, classes=k, arm=arm)
                                           for n,d,k,arm in sorted(all_keys)],
                     reused_records=original, new_records=records, profile=original+records,
                     final_stop_checks=stop_checks,
                     numerical_tolerances=c.TOLERANCES, real_numeric_reads=0, real_models_refitted=0,
                     synthetic_pipeline_fits=2*29+4, elapsed_seconds=perf_counter()-started,
                     activity_seconds=clock.activity(), cumulative_limit=c.CAP, reserve_seconds=c.RESERVE,
                     original_receipts_unchanged=True)
        receipt = c.put(home/'complete.json', value)
        clock.progress('complete', receipt=receipt)
        return dict(value, receipt=receipt)
    except BaseException as exc:
        clock.closing = True
        c.first.put(home/'stop.json', dict(passed=False, stage=stage, error=str(exc),
            error_type=type(exc).__name__, trace=traceback.format_exc(), activity_seconds=clock.activity()))
        clock.progress('stopped', failed_stage=stage, error=str(exc))
        raise


if __name__ == '__main__':
    value = run()
    print({key: value[key] for key in ('passed', 'receipt', 'new_cases', 'total_qualified_cases',
                                     'elapsed_seconds', 'activity_seconds')}, flush=True)
