"""DL1 staged source-only replay, CUDA acceptance and downstream evaluation."""

import argparse
from collections import Counter
import os
from pathlib import Path
import sys
import time
import traceback

from . import full_registry as reg


c = reg.c
EXPERIMENT = 'DL1'
OUT = c.ROOT/'outputs/pcst-downlink-transfer/run-01'
DOC = c.ROOT/'docs/pcst-downlink-transfer'
PLAN = c.ROOT/'plan/DL1-downlink-hard-output-transfer-plan-20261109.md'
PRIOR = reg.OUT/'formal/a03'
PRIOR_SHA = '9ff595791be3c52d5a545d88470724f129321d18def1f4a1c75ed5943e9fde13'
F0_SHA = '596997c5b97c6934aa65f65a9c26a14514ac633e571a6f45d2f518d5e268188e'
RESERVE = 300
PILOT_LIMIT = 3600


class Clock(c.Clock):
    def __init__(self, attempt, hard, inherited):
        self.attempt, self.hard = attempt, hard
        self.prelaunch = inherited
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def guard(self):
        if self.activity() >= self.hard - (0 if self.closing else RESERVE):
            raise TimeoutError('DL1 activity limit or closeout reserve reached')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('DL1 safe stop requested')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt/'progress.json', dict(experiment=EXPERIMENT, stage=stage, pid=os.getpid(),
                activity_seconds=self.activity(), hard_seconds=self.hard, reserve_seconds=RESERVE, **fields))


def bind():
    c.OUT, c.DOC, c.PLAN = OUT, DOC, PLAN
    c._io.OUT, c._io.DOC, c._io.PLAN = OUT, DOC, PLAN


def bound(seal, desc):
    c.require(seal['files'].get(desc['path']) == desc['sha256'], 'DL1 exact sealed member')


def inventory():
    from . import full_runner

    f0 = dict(path=c.rel(reg.OUT/'preparation/f0-01/complete.json'), sha256=F0_SHA)
    state, roster, reuse = full_runner.load_preparation(f0)
    root = dict(path=c.rel(PRIOR/'complete.json'), sha256=PRIOR_SHA)
    completed = reg.read(root, 'DL1 previous HOA1 completion authority')
    c.require(completed['passed'] and completed['stage'] == 'completed' and completed['roles'] == 360
              and completed['S'] == 72 and completed['T'] == 288
              and not any(completed[k] for k in ('actual_H_reads', 'query_pre_reads',
                                               'target_U_training_numeric_reads')), 'DL1 exact closed predecessor')
    barrier = reg.member(completed, PRIOR/'models-complete.json')
    old_models = reg.read(barrier, 'DL1 exact HOA1 model roster barrier')
    registry = c.bound(old_models, PRIOR/'model-registry.json', 'DL1 sealed original full-C model registry')
    c.require(old_models['passed'] and old_models['roles'] == 360 and old_models['logical_endpoints'] == 1800
              and old_models['source_query_reads'] == old_models['query_label_reads'] == 0
              and len(registry['C12_pairs']) == 120 and len(registry['entries']) == 1800,
              'DL1 all previous model endpoints closed before query')
    entries = {e['role_id']: e for e in registry['entries'] if e['arm'] == 'HOA1-P-167'}
    c.require(set(entries) == set(roster['roles']), 'DL1 every C12 role has an authenticated producer')
    roles = {r['id']: r for r in state['ptv_inventory']['roles']}
    upstream = c.bound(completed, PRIOR/'upstream/complete.json', 'DL1 original upstream coverage')
    index = c.bound(upstream, PRIOR/'upstream/run-index.json', 'DL1 original C9 fit and forecast index')
    records = {r['scope_id']: r for r in index['records'] if 'S' in r['paths']}
    c.require(set(records) == set(roster['S_scopes']), 'DL1 exact 72 registered paired T/S scopes')
    scopes = {s['scope_id']: s for s in state['scopes'] if s['scope_id'] in records}
    return dict(state=state, roster=roster, reuse=reuse, prior=root, old_models=old_models,
                registry=registry, entries=entries, upstream=upstream, records=records, roles=roles,
                scopes=scopes, original_model_barrier=barrier, f0=f0)


def c12_producer(book, role, proof):
    from . import full_train_dispatch as dispatch

    rid = role['id']
    reference = book['reuse']['references'][rid]
    entry = book['entries'][rid]
    bridge = entry['role_complete']
    bound(book['old_models'], bridge)
    marker = proof.receipt(bridge)
    c.require(marker['role_id'] == rid and marker['query_reads'] == 0, 'DL1 exact original role seal')
    bridge_data = c.bound(marker, reg.path(bridge).with_name('bridge.json'), 'DL1 certified role producer bridge')
    desc = bridge_data['producer']
    bound(marker, desc)
    row = dispatch._role(desc, role, reference, proof)
    donor = row['endpoints']['HOA1-P-167']
    c.require(all(donor[k] == entry[k] for k in ('model', 'complete')), 'DL1 exact original donor endpoint')
    key, pair = dispatch._c12_key(reference), row['generator']['pair']
    c.require(book['registry']['C12_pairs'][key] == pair, 'DL1 exact registry C12 pair')
    return row, dispatch._pair(pair, key, dispatch._scope(role), proof)


def c9_refs(book, scope_ids):
    """Follow original per-scope forecast certificates to their two fitted models."""
    result = {}
    for sid in scope_ids:
        row = book['records'][sid]
        bound(book['upstream'], row['complete'])
        marker = reg.read(row['complete'], 'DL1 source-path original forecast scope')
        bound(marker, row['candidate'])
        candidate = reg.read(row['candidate'], 'DL1 original forecast-before-truth seal')
        detail = c.bound(candidate, reg.path(row['candidate']).with_name('candidate-forecasts.json'),
                         'DL1 exact old C9 states from sealed forecast')
        desc = detail['models']
        bound(candidate, desc)
        key = row['C9_generator_key']
        pair = reg.read(desc, 'DL1 same sealed C9 generator pair')
        scope = book['scopes'][sid]
        expected = dict(target=scope['role']['target'], contents=scope['split']['train'],
                        phase=scope['split']['scheme'])
        c.require(pair['passed'] and pair['key'] == key and pair['scope'] == expected
                  and pair['fit_count'] == 2 and detail['scope_id'] == sid
                  and detail['truth_decoded'] is False and set(detail['forecasts']) == {'T', 'S'},
                  'DL1 original closed C9 scope, C3 excluded')
        fits = {}
        for arm in ('P', 'Perm'):
            receipt = reg.member(pair, reg.path(desc).with_name(arm+'.complete.json'))
            model = reg.read(receipt, 'DL1 old accepted C9 arm')
            payload = c.bound(model, reg.path(receipt).with_name(arm+'.json'), 'DL1 old C9 arm metadata')
            bound(model, payload['model'])
            c.require(model['passed'] and model['new_fit'] and model['exact_state_readback']
                      and payload['arm'] == arm and payload['key'] == key and payload['scope'] == expected,
                      'DL1 exact accepted C9 weights metadata')
            fits[arm] = dict(payload, complete=receipt)
        c.require(key not in result or result[key] == fits, 'DL1 single lineage for each C9 key')
        result[key] = fits
    return result


def freeze(attempt):
    files, live = [], {}
    for path in sorted(Path(__file__).parent.glob('downlink_*.py')):
        destination = attempt/'source-snapshot'/path.name
        c.atomic(destination, c.fs(path).read_bytes())
        files.append(destination)
        live[c.rel(path)] = c.sha(destination)
    marker = attempt/'source-complete.json'
    c.seal(marker, files, experiment=EXPERIMENT, live=live)
    return c.descriptor(marker), live


def _prior_pilot(desc, contract, live):
    pilot = reg.read(desc, 'DL1 independently checked fixed pilot')
    c.require(pilot['passed'] and pilot['stage'] == 'pilot-complete'
              and pilot['experiment'] == EXPERIMENT and pilot['live'] == live
              and pilot['previous'] == contract['previous'] and pilot['plan'] == contract['plan'],
              'DL1 same source, plan and predecessor for pilot reuse')
    c.verify_receipt(reg.path(desc))
    report = c.bound(pilot, reg.path(desc).with_name('results.json'), 'DL1 accepted fixed pilot readback')
    c.require(report['passed'] and len(report['roles']) == 4 and len(report['diagnostics']) == 8,
              'DL1 exact fixed numerical pilot completeness')
    return report


def _reuse_role(row):
    from . import full_training

    mark = row['complete']
    seal = c.verify_receipt(reg.path(mark))
    c.require(c.descriptor(reg.path(mark)) == mark and row['role_id'] == seal['role_id']
              and row['source_query_reads'] == row['query_label_reads'] == row['new_generator_fits'] == 0
              and c.bound(seal, reg.path(mark).with_name('record.json'), 'DL1 pilot risk endpoint record') ==
              {k: v for k, v in row.items() if k != 'complete'}, 'DL1 same sealed closed pilot role')
    for arm, ep in row['endpoints'].items():
        bound(seal, ep['complete'])
        endpoint = c.verify_receipt(reg.path(ep['complete']))
        bound(endpoint, ep['model'])
        full_training._qualified(ep['audit'], arm)
    return row


def _model_barrier(attempt, roles, book, rows, contract_path):
    from . import downlink_training as train

    entries, marks = [], []
    for rid in roles:
        row = rows[rid]
        producer = attempt/'model-roles'/c.digest(rid)[:20]/'complete.json'
        seals = [reg.path(row['complete']), *(reg.path(ep['complete']) for ep in row['endpoints'].values())]
        c.seal(producer, seals, role_id=rid, source_query_reads=0, query_label_reads=0)
        marks.append(producer)
        entries.extend(book['reuse']['references'][rid][arm] for arm in train.REFERENCE_ARMS)
        entries.extend(dict(role_id=rid, arm=arm, model=ep['model'], complete=ep['complete'],
                            role_complete=c.descriptor(producer)) for arm, ep in row['endpoints'].items())
    c.require(len(entries) == 360*len(train.ARMS), 'DL1 all four-arm endpoints before query-post')
    registry = attempt/'model-registry.json'
    c.immutable(registry, dict(passed=True, experiment=EXPERIMENT, entries=entries))
    marker = attempt/'models-complete.json'
    c.seal(marker, [registry, contract_path, *marks], experiment=EXPERIMENT, roles=360,
           logical_endpoints=len(entries), source_query_reads=0, query_label_reads=0)
    c.verify_receipt(marker)
    return c.descriptor(marker)


def _audit(events, *, pilot):
    c.require([e['sequence'] for e in events] == list(range(1, len(events)+1)), 'DL1 unbroken access journal')
    forbidden = ('actual_H_reads', 'H_reads', 'H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    c.require(not any(e.get(k, 0) for e in events for k in forbidden), 'DL1 prohibited numeric reads zero')
    if pilot:
        c.require(not any('source_query' in e['operation'] or 'query_label' in e['operation'] for e in events),
                  'DL1 pilot kept query-post and labels closed')
    return dict(events=len(events), operations=dict(Counter(e['operation'] for e in events)),
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
                source_query_reads=0 if pilot else 'after-model-seal')


def run(attempt, hard, pilot_desc=None, forecast=None, inherited=0.):
    from eval.pcst_connection_crps_audit import runtime

    bind()
    is_pilot = pilot_desc is None
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = Clock(attempt, hard, inherited)
    stage, monitor, pool = 'P0-preflight', None, None
    try:
        clock.checkpoint(stage)
        # Keep the certified native loading order ahead of any legacy imports.
        torch, env = runtime.numeric_runtime()
        book = inventory()
        c.require(env == book['state']['ancestry']['original_runtime'], 'DL1 original CUDA runtime')
        roles = book['roster']['first_roles' if is_pilot else 'roles']
        scopes = book['roster']['first_scopes' if is_pilot else 'S_scopes']
        scope_roles = set(roles) | {book['scopes'][sid]['role']['id'] for sid in scopes}
        contract = dict(experiment=EXPERIMENT, stage='fixed-pilot' if is_pilot else 'full-source',
                        previous=book['prior'], plan=c.descriptor(PLAN), hard_seconds=hard,
                        forecast_seconds=forecast, inherited_seconds=inherited, reserve_seconds=RESERVE,
                        role_ids=roles, scopes=scopes, pilot=pilot_desc, actual_H=False, query_pre=False,
                        target_U_training_numeric=False, query_only_after_model_seal=not is_pilot)
        contract_path = attempt/'contract.json'
        c.immutable(contract_path, contract)
        fits_c9 = c9_refs(book, scopes)
        proof = reg.Reader()
        old_roles = {rid: c12_producer(book, book['roles'][rid], proof) for rid in roles}
        preflight = attempt/'P0-complete.json'
        c.seal(preflight, [contract_path, reg.path(book['prior'])], experiment=EXPERIMENT,
               roles=len(roles), diagnostic_scopes=len(scopes), metadata_only=True, new_fits=0)
        stage = 'P1-CUDA-runtime'
        clock.checkpoint(stage)
        import unittest
        from . import downlink_diagnostic, downlink_evaluation, downlink_training, formal, full_runner
        from . import tests_downlink_diagnostic, tests_downlink_splice
        from eval.pcst_connection_crps_audit import replay
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(module)
                                  for module in (tests_downlink_splice, tests_downlink_diagnostic))
        tests = unittest.TextTestRunner(verbosity=2).run(suite)
        c.require(tests.wasSuccessful() and tests.testsRun >= 3 and not tests.skipped,
                  'DL1 all splice tests including CUDA')
        evaluation_test = downlink_evaluation.engineering()
        source, live = freeze(attempt)
        rows, diagnostics = {}, {}
        if not is_pilot:
            prior = _prior_pilot(pilot_desc, contract, live)
            rows = {row['role_id']: _reuse_role(row) for row in prior['roles']}
            diagnostics = {row['scope_id']: row for row in prior['diagnostics']}
            for row in diagnostics.values():
                c.require(c.descriptor(reg.path(row['complete'])) == row['complete'], 'DL1 reused scope digest')
                c.verify_receipt(reg.path(row['complete']))
            remaining = (360-len(rows))*max(15., max(r['seconds'] for r in rows.values()))
            remaining += (72-len(diagnostics))*max(10., max(r['seconds'] for r in diagnostics.values())) + 1200
            c.require(forecast is not None and clock.activity()+remaining <= forecast,
                      f'DL1 cumulative conservative estimate {(clock.activity()+remaining)/3600:.2f}h over forecast')
        # The legacy reader's required 360-id inventory stays private. The outer
        # scoped reader only accepts the current registered role and C9/C3 sets.
        authority = dict(contract, role_ids=book['roster']['roles'], full_authorized=True)
        math, materials = formal._training_authority(book['state'], authority)
        scope_rows = [book['scopes'][sid] for sid in scopes]
        reader = full_runner.ScopedReader(materials, [book['roles'][rid] for rid in scope_roles], scope_rows)
        historical = replay.Replay(reader, math, book['state']['generator_index'])
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        monitor = _GPU()
        monitor.start()
        pool = math.scheduler.BoundedPool(4, guard=c.guard)
        stage = 'P1-C12-M8-LR' if is_pilot else 'P3-C12-M8-LR'
        for rid in roles:
            if rid in rows:
                continue
            clock.guard()
            old, fits = old_roles[rid]
            row = downlink_training.train_role(book['roles'][rid], book['state']['ptv_inventory'], reader,
                                              math, attempt/'roles'/c.digest(rid)[:20],
                                              book['reuse']['references'][rid], old, fits, pool=pool)
            rows[rid] = _reuse_role(row)
            clock.checkpoint(stage, roles_completed=len(rows), roles_total=len(roles), last_role=rid,
                             last_seconds=row['seconds'])
        scheduler = pool.close()
        pool = None
        stage = 'P1-legal-T-S' if is_pilot else 'P3-legal-T-S'
        cache = {}
        for sid in scopes:
            if sid in diagnostics:
                continue
            clock.guard()
            row = downlink_diagnostic.run_scope(book['scopes'][sid], reader, math, historical, fits_c9,
                                                attempt/'scopes', candidate_record=book['records'][sid],
                                                source_path=True, cache=cache)
            c.verify_receipt(reg.path(row['complete']))
            diagnostics[sid] = row
            clock.checkpoint(stage, scopes_completed=len(diagnostics), scopes_total=len(scopes),
                             last_scope=sid, last_seconds=row['seconds'])
        c.require(set(rows) == set(roles) and set(diagnostics) == set(scopes), 'DL1 fixed complete role and scope roster')
        evaluation = None
        if not is_pilot:
            from . import downlink_evaluation
            stage = 'P4-model-seal-and-source-only-evaluation'
            clock.checkpoint(stage)
            models = _model_barrier(attempt, roles, book, rows, contract_path)
            evaluation = downlink_evaluation.run(attempt, book['state']['ptv_inventory'], book['reuse'], models, math.head)
        clock.closing = True
        stage = 'closeout'
        telemetry = monitor.finish()
        monitor = None
        telemetry.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                         peak_reserved_bytes=torch.cuda.max_memory_reserved())
        access = attempt/'access-log.snapshot.jsonl'
        events = clock.snapshot_log(access)
        audit = _audit(events, pilot=is_pilot)
        if evaluation is not None:
            audit['evaluation'] = downlink_evaluation.audit_access(events, evaluation['evaluation'], roles)
        for name, digest in live.items():
            c.checked(c.ROOT/name, digest, 'DL1 live source matches frozen files')
        results = attempt/'results.json'
        data = dict(passed=True, experiment=EXPERIMENT, pilot=is_pilot, roles=list(rows.values()),
                    diagnostics=list(diagnostics.values()), synthetic=tests.testsRun, evaluation_test=evaluation_test,
                    environment=env, gpu=telemetry,
                    scheduler=scheduler, access=audit, evaluation=evaluation, activity_seconds=clock.activity(),
                    new_generator_fits=0)
        c.immutable(results, data)
        marker = attempt/'complete.json'
        seals = [reg.path(row['complete']) for row in [*rows.values(), *diagnostics.values()]]
        c.seal(marker, [preflight, reg.path(source), results, access, *seals], experiment=EXPERIMENT,
               stage='pilot-complete' if is_pilot else 'full-complete', live=live, plan=contract['plan'],
               previous=book['prior'], roles=len(roles), scopes=len(scopes), activity_seconds=clock.activity())
        c.verify_receipt(marker)
        clock.checkpoint('complete', complete=c.descriptor(marker))
        c.progress('DL1-complete', complete=c.descriptor(marker), activity_seconds=clock.activity())
    except BaseException as exc:
        clock.closing = True
        if monitor is not None:
            monitor.finish()
        if pool is not None:
            pool.close()
        c.immutable(attempt/'stop.json', dict(passed=False, stage=stage, error=str(exc),
                    type=type(exc).__name__, traceback=traceback.format_exc(), activity_seconds=clock.activity()))
        clock.snapshot_log(attempt/'stop-access-log.jsonl')
        clock.checkpoint('stopped', failed_stage=stage, reason=str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('pilot', 'full'))
    parser.add_argument('--attempt', required=True, type=int, choices=range(1, 100))
    parser.add_argument('--pilot-attempt', type=int, choices=range(1, 100))
    parser.add_argument('--pilot-sha')
    parser.add_argument('--hard-hours', type=float)
    parser.add_argument('--forecast-hours', type=float)
    parser.add_argument('--inherited-seconds', type=float, default=0.)
    options = parser.parse_args()
    bind()
    sys.stdout.reconfigure(encoding='utf-8')
    if options.phase == 'pilot':
        run(OUT/'engineering'/f'p{options.attempt:02d}', PILOT_LIMIT, inherited=options.inherited_seconds)
    else:
        c.require(options.pilot_attempt and options.pilot_sha and options.forecast_hours and options.hard_hours
                  and options.hard_hours > options.forecast_hours > 0., 'DL1 full requires fixed pilot and budget')
        path = OUT/'engineering'/f'p{options.pilot_attempt:02d}'/'complete.json'
        desc = dict(path=c.rel(path), sha256=options.pilot_sha)
        previous = reg.read(desc, 'DL1 accepted pilot to charge before full launch')
        run(OUT/'formal'/f'a{options.attempt:02d}', options.hard_hours*3600, desc,
            options.forecast_hours*3600, inherited=max(options.inherited_seconds, previous['activity_seconds']))


if __name__ == '__main__':
    main()
