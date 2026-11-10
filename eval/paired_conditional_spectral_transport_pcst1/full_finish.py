"""Continue from the sealed full model matrix through upstream and source-query scoring."""
import argparse
from collections import Counter
from pathlib import Path
import re
import time

from . import common as c, full


STAGE_SOURCES = ('full_finish.py', 'full.py', 'common.py', 'materials.py', 'legacy_support.py',
                 'transport.py', 'losses.py', 'spectrum.py', 'post_features.py', 'pilot.py',
                 'upstream.py', 'evaluation.py', 'statistics.py', 'reporting.py')


def _training_and_contract(digest, clock):
    path = full.OUT / 'training-01' / 'complete.json'
    training_desc = dict(path=c.rel(path), sha256=digest)
    complete = full.read_desc(training_desc, 'approved PCST1 P3 model-matrix seal')
    c.require(complete['passed'] and complete['stage'] == 'P3-training-complete'
              and complete['roles'] == 360, 'all 360 training roles sealed')
    c.verify_receipt(path)
    info = c.bound(complete, path.with_name('training-summary.json'), 'completed training summary')
    c.require(info['roles'] == 360 and info['new_fits'] == 1944
              and info['pilot_endpoints_reused'] == 288 and info['legacy_endpoints_reused'] == 720
              and info['cumulative_activity_seconds'] >= full.INHERITED
              and clock.activity() >= complete['cumulative_activity_seconds'], 'full accepted counts and activity')
    clock.guard()
    contract = full.read_desc(info['contract'], 'same approved PCST1 full contract')
    source_desc = dict(path=c.rel(path.with_name('source-complete.json')),
                       sha256=complete['files'][c.rel(path.with_name('source-complete.json'))])
    sources = full.read_desc(source_desc, 'full P3 executable source manifest')
    for name in full.TRAIN_SOURCES:
        c.checked(c.CODE / name, sources['files'][c.rel(path.parent / 'source-snapshot' / name)],
                  'identical authenticated full model recipe')
    return training_desc, info, contract, source_desc


def _budget(clock, forecast, review, probe_progress=0):
    stages = forecast['upstream_stage_statistics']
    units = review['budget']['corrected_stage_units']
    phases = {key: max(0, n-probe_progress if key != 'PCST_probe_fits'
                       else n-max(0, probe_progress-8))*stages[key]['p90']
              for key, n in units.items()}
    if probe_progress == 288:
        phases = {key: 0. for key in units}
    time_left = review['budget']['scoring_and_closeout_allowance_s']
    total = clock.activity()+sum(phases.values())+time_left
    if total > full.FORECAST:
        raise TimeoutError('PCST1 upstream/score conservative projection exceeded the approved 3.2 hour gate')
    return dict(conservative_total_s=total, remaining_upstream_s=sum(phases.values()),
                held_evaluation_allowance_s=time_left)


def _access_audit(train_access, events, evaluation, training, model_desc, roles):
    """Verify scope counters and relative phase order before the final seal."""
    c.require(train_access['source_query_numeric_reads'] == train_access['query_label_reads'] == 0,
              'training did not access query post or labels')
    forbidden = ('H_reads', 'actual_H_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    for event in [train_access, train_access['inherited_training_reader'], *events]:
        c.require(all(event.get(key, 0) == 0 for key in forbidden), 'prohibited numerical capability stayed closed')
    c.require(events and [row['sequence'] for row in events] == list(range(1, len(events)+1))
              and len({row['session_id'] for row in events}) == 1, 'ordered finish-session ledger')
    c.require(evaluation.get('scored_complete') and evaluation.get('predictions_complete'),
              'phase-specific sealed inference and labels')
    # The evaluation receipt binds prediction completion to all post reads and
    # its own label receipt. Recheck the direct positive ancestry from disk.
    preds = full.read_desc(evaluation['predictions_complete'], 'final prediction barrier')
    score = full.read_desc(evaluation['scored_complete'], 'final scored projection barrier')
    c.require(preds['passed'] and score['passed'], 'positive query-post and label barriers')
    c.verify_receipt(c.ROOT / evaluation['predictions_complete']['path'])
    c.verify_receipt(c.ROOT / evaluation['scored_complete']['path'])

    def matching(operation):
        return [row for row in events if row['operation'] == operation]

    model_gate = matching('PCST1_full_model_barrier_verified')
    prediction_gate = matching('PCST1_full_prediction_barrier_verified')
    c.require(len(model_gate) == len(prediction_gate) == 1
              and model_gate[0]['barrier'] == model_desc
              and prediction_gate[0]['barrier'] == evaluation['predictions_complete']
              and model_gate[0]['sequence'] < prediction_gate[0]['sequence'], 'ordered barrier identities')
    first, second = model_gate[0]['sequence'], prediction_gate[0]['sequence']
    for operation in ('PCST1_source_query_post', 'PCST1_query_native_post_bag_projection'):
        reads = matching(operation)
        c.require(len(reads) == 360 and {row['role_id'] for row in reads} == set(roles)
                  and all(first < row['sequence'] < second and row['barrier'] == model_desc for row in reads),
                  'exact post-only reads after complete model barrier')
    labels = matching('PCST1_source_query_label')
    c.require(len(labels) == 360 and {row['role_id'] for row in labels} == set(roles)
              and all(row['sequence'] > second and row['barrier'] == evaluation['predictions_complete']
                      for row in labels), 'exact label reads after complete prediction barrier')
    held = matching('PCST1_held_C_post_after_forecast')
    c.require(len(held) == 288 and len({(row['role_id'], row['split'], row['slot']) for row in held}) == 288
              and all(row['sequence'] < first and row['same_paired_row_order'] for row in held),
              'completed upper held-C scoring stage precedes source-query')
    return dict(passed=True, event_counts=dict(Counter(row['operation'] for row in events)),
                sequence_events=len(events), actual_H_reads=0, query_pre_reads=0,
                target_U_training_numeric_reads=0, new_source_queries_after_training_seal=True,
                labels_after_predictions_seal=True, training=training)


def finish(training_sha):
    clock = full.FullClock(full.OUT)
    stage = full.OUT / 'finish-01'
    c.fs(stage).mkdir(exist_ok=False)
    phase = 'P3-inventory-reauthentication'
    upper_splits = 0
    try:
        torch, runtime = full._runtime()
        from . import evaluation, materials, reporting, statistics, upstream
        inventory, material_cert = materials.certify(c)
        _, legacy_cert = full.legacy_support.certify(inventory)
        training_desc, info, contract, training_source = _training_and_contract(training_sha, clock)
        roles = {r['id']: r for r in inventory['roles']}
        pilot_roles = sorted(inventory['pilot_roles'],
                             key=lambda r: (not r['is_historical_direction'], r['id']))
        c.allow_full(contract, roles, [r['id'] for r in pilot_roles])
        review_seal = full.read_desc(contract['pilot_independent_review'], 'reviewed pilot forecast ancestry')
        review = c.bound(review_seal, full.PILOT / 'independent-review.json', 'corrected pilot forecast')
        pilot_seal = full.read_desc(contract['pilot_complete'], 'prior qualified pilot')
        forecast = c.bound(pilot_seal, full.PILOT / 'budget-forecast.json', 'pilot timings')
        source_desc = full._freeze(stage, STAGE_SOURCES)
        sources = full.read_desc(source_desc, 'frozen upstream/evaluation/statistics interfaces')
        for name in STAGE_SOURCES:
            c.checked(c.CODE / name, sources['files'][c.rel(stage / 'source-snapshot' / name)],
                      'executable phase source unchanged from frozen snapshot')
        _budget(clock, forecast, review)
        reg = full.read_desc(info['registry'], 'complete all-role model registry')
        model_seal = full.read_desc(info['model_seal'], 'closed source model barrier')
        c.require(model_seal['files'][info['registry']['path']] == info['registry']['sha256']
                  and reg['contract'] == info['contract'] and reg['endpoints'] == 2880, 'model barrier registry')
        c.verify_receipt(c.ROOT / info['model_seal']['path'])
        math = full.legacy_support.load(inventory, legacy_cert)
        reader = materials.TrainingMaterials(c, inventory, material_cert, c.science_authorized,
                                             math.modules['codec'], math.modules['representation'], full=True)
        cache = full._restore_generators(reg['generator_index'])
        c.immutable(stage / 'start.json', dict(passed=True, training=training_desc, contract=info['contract'],
                    training_source=training_source, source=source_desc, runtime=runtime,
                    activity_seconds=clock.activity()))
        phase = 'P3-upstream'
        started = time.perf_counter()

        def progress(completed_splits, total_splits=288, **fields):
            nonlocal upper_splits
            completed = completed_splits
            c.require(total_splits == 288, 'fixed upper panel extent')
            c.require(upper_splits <= completed <= 288, 'ordered upstream progress')
            upper_splits = completed
            if completed % 12 == 0:
                estimate = _budget(clock, forecast, review, completed)
                clock.checkpoint(phase, roles_completed=360, upstream_splits=completed,
                                 forecast=estimate, **fields)
                c.progress('PCST1-upstream-progress', completed_splits=completed, total=288,
                           cumulative_activity_seconds=clock.activity(), **fields)

        progress(0)
        upstream_result = upstream.run(inventory, pilot_roles, reader, math, cache, full.OUT, progress=progress)
        upstream_seconds = time.perf_counter()-started
        c.require(full.read_desc(upstream_result['complete'], 'sealed completed upstream panel')['passed'],
                  'positive full upstream score panel')
        del cache, reader
        torch.cuda.empty_cache()
        phase = 'P4-source-query-post-then-labels'
        estimate = _budget(clock, forecast, review, 288)
        clock.checkpoint(phase, roles_completed=360, upstream_splits=288, forecast=estimate)
        c.progress('PCST1-model-seal-opens-source-query-post', roles=360, upstream_splits=288,
                   cumulative_activity_seconds=clock.activity())
        started = time.perf_counter()
        evaluated = evaluation.run(inventory, material_cert, list(roles.values()), info['registry'],
                                   info['model_seal'], math, full.OUT)
        evaluate_seconds = time.perf_counter()-started
        phase = 'P4-statistics'
        clock.checkpoint(phase, roles_completed=360, upstream_splits=288)
        started = time.perf_counter()
        results = statistics.run(full.OUT, inventory, evaluated)
        statistics_seconds = time.perf_counter()-started
        phase = 'P4-report-and-closeout'
        log = stage / 'access-log.snapshot.jsonl'
        events = clock.snapshot_log(log)
        access_path = stage / 'access-audit.json'
        c.immutable(access_path, _access_audit(info['access'], events, evaluated, training_desc, info['model_seal'], roles))
        gpu = info['gpu']
        full_runtime = dict(activity_seconds=clock.activity(), hard_seconds=full.HARD,
                            forecast_gate_seconds=full.FORECAST, trained_roles=360, new_fits=info['new_fits'],
                            pilot_endpoints_reused=info['pilot_endpoints_reused'],
                            legacy_endpoints_reused=info['legacy_endpoints_reused'], gpu=gpu,
                            phase_seconds=dict(info['phase_seconds'], upstream=upstream_seconds,
                                               evaluation=evaluate_seconds, statistics=statistics_seconds),
                            permissions=c.read(access_path), contract=info['contract'])
        reported = reporting.run(full.OUT, results, evaluation=evaluated, upstream=upstream_result,
                                 full_runtime=full_runtime)
        closeout = stage / 'summary.json'
        c.immutable(closeout, dict(passed=True, training=training_desc, upstream=upstream_result, evaluation=evaluated,
                                   statistics=results, report=reported, runtime=full_runtime, source=source_desc))
        clock.closing = True
        complete = full.OUT / 'complete.json'
        c.seal(complete, [closeout, log, access_path, stage / 'start.json', c.ROOT / training_desc['path'],
                          c.ROOT / info['model_seal']['path'], c.ROOT / source_desc['path'],
                          c.ROOT / upstream_result['complete']['path'],
                          c.ROOT / evaluated['scored_complete']['path'],
                          c.ROOT / results['complete']['path'], c.ROOT / reported['complete']['path']],
               experiment='PCST1', completed=True, stage='full-source-complete', roles=360, logical_endpoints=2880,
               upstream_splits=288, actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
               activity_seconds=clock.activity(), report=reported['report'])
        c.verify_receipt(complete)
        clock.checkpoint('full-completed', roles_completed=360, upstream_splits=288,
                         complete=c.descriptor(complete), report=reported['report'])
        c.progress('PCST1-full-completed', roles=360, endpoints=2880, upstream_splits=288,
                   cumulative_activity_seconds=clock.activity(), complete=c.descriptor(complete),
                   report=reported['report'])
    except BaseException as exc:
        full._stop(clock, exc, phase, dict(upstream_splits_completed=upper_splits))
        raise


def wait_for_training():
    """The approved follow-on starts only after the owned training producer seals."""
    clock = full.FullClock(full.OUT)
    path = full.OUT / 'training-01' / 'complete.json'
    waiting = full.OUT / 'continuation-ready.json'
    c.require(not c.fs(waiting).exists(), 'single downstream continuation waiter')
    for name in STAGE_SOURCES:
        c.require((c.CODE / name).is_file(), 'expected continuation source ' + name)
    c.immutable(waiting, dict(passed=True, stage='wait-for-trained-models',
                active_seconds=clock.activity(), sources=[c.descriptor(c.CODE / name) for name in STAGE_SOURCES],
                model_barrier=c.rel(full.OUT / 'models-complete.json'),
                training_barrier=c.rel(path), source_query_decoded=False, label_decoded=False))
    c.progress('PCST1-continuation-queued', waiting_for=c.rel(path), activity_seconds=clock.activity())
    while not c.fs(path).exists():
        clock.guard()
        if any(c.fs(full.OUT).glob('stop-*.json')):
            c.progress('PCST1-continuation-closed-on-training-stop', query_decoded=False)
            return
        time.sleep(5)
    ready = c.read(waiting)
    for entry in ready['sources']:
        c.checked(c.ROOT / entry['path'], entry['sha256'], 'unchanged queued continuation source')
    digest = c.descriptor(path)['sha256']
    finish(digest)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--training-sha')
    mode.add_argument('--wait-for-training', action='store_true')
    args = parser.parse_args()
    if args.wait_for_training:
        wait_for_training()
        return
    c.require(re.fullmatch(r'[0-9a-f]{64}', args.training_sha), 'exact sealed training SHA')
    finish(args.training_sha)


if __name__ == '__main__':
    main()
