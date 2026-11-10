"""Budgeted PCST1 continuation in isolated training and evaluation phases."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import argparse
import math
import os
import time
import traceback

from . import common as c, legacy_support, pilot
from .verify_report import Reader, _endpoint, _generators


OUT = c.OUT / 'full/f1-01'
PILOT = c.OUT / 'pilot/p2-03'
PILOT_SHA = '2d79aab252b3baced12794dd8d65e3a27a52e045228d8d9bdcfc3e5d1ff2bda4'
REVIEW_SHA = '3be14fa60fe2f3371d06f973c7085bfd0af8441950db8287cfb540e29f5726f8'
ACTIVE_START = '2026-11-06T14:33:00+08:00'
INHERITED = 1237.9926914845128
HARD, FORECAST = 14400, 11520
TRAIN_SOURCES = ('common.py', 'full.py', 'legacy_support.py', 'losses.py', 'materials.py',
                 'pilot.py', 'post_features.py', 'risk_adapter.py', 'spectrum.py', 'transport.py',
                 'verify_report.py', 'tests_transport.py', 'tests_risk_adapter.py')
FORBIDDEN = dict(H=False, H_pre=False, query_pre=False, query_post=False, query_labels=False,
                 target_U_training_numeric=False)


def read_desc(desc, purpose):
    return c.auth_json(c.ROOT / c.canonical(desc['path']), desc['sha256'], purpose)


class FullClock(c.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = INHERITED + time.time() - datetime.fromisoformat(ACTIVE_START).timestamp()
        c.require(self.prelaunch >= INHERITED, 'full activity follows this authorized launch')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def guard(self):
        if self.activity() >= (HARD if self.closing else HARD-c.RESERVE):
            raise TimeoutError('PCST1 full hard limit or closeout reserve')
        if not self.closing and c.fs(c.OUT / 'control/stop-request.json').exists():
            raise InterruptedError('PCST1 requested safe stop')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt / 'progress.json', dict(experiment='PCST1', stage=stage,
                cumulative_activity_seconds=self.activity(), hard_seconds=HARD,
                forecast_gate_seconds=FORECAST, reserve_seconds=c.RESERVE, **fields))


def _runtime():
    import pandas
    import pyarrow
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    import torch
    c.require(torch.cuda.is_available(), 'full numerical execution requires Pytorch312 CUDA')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.cuda.reset_peak_memory_stats()
    return torch, dict(torch=torch.__version__, cuda=torch.version.cuda,
                       pandas=pandas.__version__, arrow=pyarrow.__version__, gpu=torch.cuda.get_device_name(0))


def _old_endpoint_rows(inventory):
    reader = Reader()
    reviewed = reader.receipt(dict(path=c.rel(PILOT / 'independent-review-complete.json'), sha256=REVIEW_SHA))
    c.require(reviewed['stage'] == 'P2-independent-review' and reviewed['activity_seconds'] == INHERITED
              and reviewed['full_authorized'] is False, 'previous independent closeout with exact cumulative charge')
    review = c.read(reader.member(reviewed, PILOT / 'independent-review.json'))
    old_desc = dict(path=c.rel(PILOT / 'complete.json'), sha256=PILOT_SHA)
    c.require(review['pilot_complete'] == old_desc and reviewed['files'][old_desc['path']] == PILOT_SHA
              and review['numerical_payload_decodes'] == 0, 'same verified pilot endpoint lineage')
    old = reader.receipt(old_desc)
    summary = c.read(reader.member(old, PILOT / 'pilot-summary.json'))
    forecasts = c.read(reader.member(old, PILOT / 'budget-forecast.json'))
    cert = reader.receipt(dict(path=c.rel(PILOT / 'source-complete.json'),
                                sha256=old['files'][c.rel(PILOT / 'source-complete.json')]))
    # Full role permissions extend two interfaces; all model/numerical code stays byte-identical.
    excluded = {'common.py', 'materials.py'}
    for name, expected in cert['files'].items():
        file = Path(name).name
        if file not in excluded:
            path = c.PLAN if file.endswith('.md') else c.CODE / file
            c.checked(path, expected, 'unchanged P2 scientific, risk and numerical source')
    roles = {r['id']: r for r in inventory['pilot_roles']}
    rows = {}
    lineage = []
    for desc in summary['role_receipts']:
        c.require(old['files'][desc['path']] == desc['sha256'], 'pilot directly binds each role receipt')
        seal = reader.receipt(desc)
        sid = seal['role_id']
        c.require(sid in roles and sid not in rows, 'unique fixed pilot role')
        data = c.read(reader.member(seal, (c.ROOT / desc['path']).with_name('summary.json')))
        c.require(data['passed'] and data['role_id'] == sid and set(data['endpoints']) == set(pilot.ARMS)
                  and data['new_endpoints'] == 6 and data['refs'] == 2
                  and data['K00_original_risk_exact'], 'unchanged pilot role design')
        for arm, endpoint in data['endpoints'].items():
            _endpoint(reader, sid, arm, endpoint, seal)
        lineage.append((data, roles[sid], 'full-C', 12))
        rows[sid] = dict(data, complete=desc)
    c.require(set(rows) == set(roles), 'all 36 qualified roles before reuse')
    for probe in summary['probes']:
        lineage.append((probe, roles[probe['role_id']], probe['scheme'], 9))
    scopes, _ = _generators(reader, lineage)
    c.require(dict(scopes) == {'full-C': 12, 'LOBO': 4, 'MIX': 4}, 'all 40 generator states qualified')
    return rows, summary, forecasts, review, old_desc, dict(path=c.rel(PILOT / 'independent-review-complete.json'),
                                                           sha256=REVIEW_SHA)


def _generator_refs(rows):
    refs = {}
    for record in rows:
        generator = record['generator']
        if generator['fits']:
            key = generator['cache_key']
            c.require(set(generator['records']) == {'P', 'Perm'} and key not in refs, 'unique generator first fit')
            refs[key] = generator['records']
    return refs


def _restore_generators(refs):
    import torch
    from . import transport
    cache = {}
    for key, pair in refs.items():
        cache[key] = {}
        for arm, entry in pair.items():
            c.guard()
            seal = read_desc(entry['complete'], 'approved compatible generator producer')
            model = entry['model']
            c.require(seal['passed'] and seal['generator_key'] == key and seal['arm'] == arm
                      and seal['files'][model['path']] == model['sha256'], 'same generator scope and state')
            path = c.checked(c.ROOT / model['path'], model['sha256'], 'approved training generator parameters')
            cache[key][arm] = transport.restore(torch.load(path, map_location='cuda:0', weights_only=True))
            c.event(operation='PCST1_compatible_generator_decode', scope_key=key, arm=arm, path=model['path'])
    return cache


def _freeze(stage, filenames):
    paths = []
    for name in filenames:
        source = c.CODE / name
        raw = source.read_bytes()
        path = stage / 'source-snapshot' / name
        c.atomic(path, raw)
        c.require(c.fs(path).read_bytes() == raw, 'exact executable code snapshot readback')
        paths.append(path)
    path = stage / 'source-complete.json'
    c.seal(path, paths, experiment='PCST1', phase=stage.name)
    return c.descriptor(path)


def _contract(inventory, pilot_rows, review, pilot_desc, review_desc):
    roles = {r['id']: r for r in inventory['roles']}
    remaining = sorted(set(roles)-set(pilot_rows))
    c.require(len(roles) == 360 and len(remaining) == 324
              and sum(roles[sid]['is_historical_direction'] for sid in remaining) == 108,
              'fixed historical and rotated partition before fitting')
    budget = review['budget']
    c.require(budget['hard_hours'] * 3600 == HARD and budget['forecast_gate_hours'] * 3600 == FORECAST
              and budget['conservative_total_s'] < FORECAST, 'confirmed reviewed full budget')
    return dict(passed=True, experiment='PCST1', stage='full-source', full_authorized=True,
                hard_seconds=HARD, forecast_gate_seconds=FORECAST, reserve_seconds=c.RESERVE,
                inherited_seconds=INHERITED, active_started_at=ACTIVE_START, prohibited=FORBIDDEN,
                role_ids=sorted(roles), pilot_role_ids=sorted(pilot_rows), remaining_role_ids=remaining,
                pilot_complete=pilot_desc, pilot_independent_review=review_desc,
                source_query_enabled_after_models_seal=True, labels_enabled_after_predictions_seal=True,
                plan=c.descriptor(c.PLAN), arms=list(pilot.ARMS), upstream_roles=36,
                upstream_splits=288, classifier_prediction_expected_rows=360*8*24)


def _bind_contract(expected, path):
    if not c.fs(path).exists():
        c.immutable(path, expected)
    desc = c.descriptor(path)
    actual = read_desc(desc, 'explicit full-source execution contract')
    c.require(actual == expected, 'full contract stays immutable across phases')
    c.allow_full(actual, actual['role_ids'], actual['pilot_role_ids'])
    return desc


def _forecast(clock, original, reviewed, new_rows, upstream_completed=0, training_finished=False):
    values = original['role_stage_statistics']
    probes = original['upstream_stage_statistics']
    n = len(new_rows)
    current = defaultdict(list)
    for row in new_rows:
        for stage, sec in row['phase_seconds'].items():
            if stage != 'generators' or row['generator']['fits'] == 2:
                current[stage].append(sec)

    def speed(stage):
        baseline = values[stage]['p90']
        if len(current[stage]) >= 12:
            return max(baseline, pilot._stats(current[stage])['p90'])
        return baseline

    generators_left = 108-sum(row['generator']['fits'] == 2 for row in new_rows)
    c.require(generators_left >= 0, 'new role scope equivalence remains the registered 120')
    role_time = (0. if training_finished else
                 (324-n)*sum(speed(stage) for stage in values if stage != 'generators')
                 + generators_left*speed('generators'))
    probe_time = sum(max(0, units-upstream_completed)*probes[stage]['p90']
                     for stage, units in reviewed['budget']['corrected_stage_units'].items())
    overhead = reviewed['budget']['scoring_and_closeout_allowance_s']
    result = dict(activity=clock.activity(), projected_training_s=role_time, projected_upstream_s=probe_time,
                  held_evaluation_allowance_s=overhead, conservative_total_s=clock.activity()+role_time+probe_time+overhead)
    if result['conservative_total_s'] > FORECAST:
        c.immutable(clock.attempt / 'forecast-stop.json', dict(stopped=True, **result))
        raise TimeoutError('PCST1 conservative cumulative projection exceeded the approved 3.2 hour gate')
    return result


def _registry(roles, records, refs, contract, attempt, training_source):
    entries, role_files = [], []
    reader = Reader()
    for sid in sorted(roles):
        c.guard()
        record = records[sid]
        rdesc = record['complete']
        role_files.append(c.ROOT / rdesc['path'])
        rseal = reader.receipt(rdesc)
        gen = refs[record['generator']['cache_key']]['P']['model']
        c.require(rseal['role_id'] == sid and record['role_id'] == sid
                  and record['K00_original_risk_exact'] and set(record['endpoints']) == set(pilot.ARMS),
                  'sealed complete model role with exact K00 replay')
        for arm, endpoint in record['endpoints'].items():
            _endpoint(reader, sid, arm, endpoint, rseal)
            source = endpoint['source'] if endpoint['reused'] else endpoint
            entries.append(dict(role_id=sid, arm=arm, model=source['model'], complete=source['complete'],
                                role_complete=rdesc, generator=gen, reused=endpoint['reused']))
    c.require(len(entries) == 2880 and sum(v['reused'] for v in entries) == 720,
              'all eight arms and legacy reference counts before any query capability')
    path = attempt / 'model-registry.json'
    c.immutable(path, dict(passed=True, entries=entries, roles=360, endpoints=len(entries), contract=contract,
                           generator_index=refs, role_receipts={sid: records[sid]['complete'] for sid in sorted(roles)}))
    complete = attempt / 'models-complete.json'
    c.seal(complete, [path, c.ROOT / contract['path'], c.ROOT / training_source['path'],
                      *role_files, PILOT / 'independent-review-complete.json'],
           experiment='PCST1', stage='models-complete', roles=360, logical_endpoints=2880,
           source_query_reads=0, query_label_reads=0, endpoint_receipts_verified=True)
    c.verify_receipt(complete)
    return c.descriptor(path), c.descriptor(complete)


def _stop(clock, error, phase, fields):
    clock.closing = True
    stop = clock.attempt / ('stop-' + c.SESSION + '.json')
    c.immutable(stop, dict(passed=False, stopped=True, active_seconds=clock.activity(), phase=phase,
                           error=str(error), error_type=type(error).__name__, traceback=traceback.format_exc(),
                           prior_results_preserved=True, **fields))
    if clock.activity() < HARD:
        clock.snapshot_log(clock.attempt / ('stop-access-' + c.SESSION + '.jsonl'))
        clock.checkpoint('stopped', phase=phase, stop=c.descriptor(stop), **fields)
    c.progress('PCST1-full-stopped', phase=phase, error=str(error), **fields)


def train():
    attempt = OUT / 'training-01'
    clock = FullClock(OUT)
    c.fs(attempt).mkdir(parents=True, exist_ok=False)
    completed = []
    pool = monitor = None
    phase = 'P3-authorization-and-reuse'
    try:
        torch, runtime = _runtime()
        from . import materials
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        inventory, material_cert = materials.certify(c)
        index, legacy_cert = legacy_support.certify(inventory)
        records, old_summary, original_forecast, review, pdesc, rdesc = _old_endpoint_rows(inventory)
        contract = _contract(inventory, records, review, pdesc, rdesc)
        contract_desc = _bind_contract(contract, OUT / 'contract.json')
        initial = _forecast(clock, original_forecast, review, [])
        src = _freeze(attempt, TRAIN_SOURCES)
        sources = c.verify_receipt(c.ROOT / src['path'])
        for filename in TRAIN_SOURCES:
            c.checked(c.CODE / filename, sources['files'][c.rel(attempt / 'source-snapshot' / filename)],
                      'running P3 source equals frozen source')
        c.immutable(attempt / 'start.json', dict(passed=True, runtime=runtime, contract=contract_desc,
                    source=src, initial_forecast=initial, activity_seconds=clock.activity()))
        math = legacy_support.load(inventory, legacy_cert)
        reader = materials.TrainingMaterials(c, inventory, material_cert, c.science_authorized,
                                             math.modules['codec'], math.modules['representation'], full=True)
        refs = _generator_refs([*records.values(), *old_summary['probes']])
        cache = _restore_generators(refs)
        c.progress('PCST1-full-compatible-pilot-reused', roles=len(records), endpoints=288, generators=2*len(refs),
                   cumulative_activity_seconds=clock.activity(), forecast=initial)
        c.immutable(attempt / 'reuse.json', dict(passed=True, role_receipts=[r['complete'] for r in records.values()],
                    previous_pilot=pdesc, independent_review=rdesc, generator_refs=refs))
        phase = 'P3-training'
        monitor = _GPU()
        monitor.start()
        pool = math.scheduler.BoundedPool(4, guard=c.guard)
        roles = {r['id']: r for r in inventory['roles']}
        codec_audit = None
        remaining = sorted(contract['remaining_role_ids'],
                           key=lambda sid: (roles[sid]['outer'], roles[sid]['inner_index'],
                                            not roles[sid]['is_historical_direction'], sid))
        forecast = initial
        for sid in remaining:
            c.guard()
            if len(completed) % 12 == 0:
                forecast = _forecast(clock, original_forecast, review, completed)
            clock.checkpoint(phase, roles_completed=len(records), roles_total=360, role_id=sid,
                             forecast=forecast, full_phase_started=ACTIVE_START)
            row, codec_audit = pilot._role(roles[sid], inventory, reader, index, math, cache, pool, attempt, codec_audit)
            records[sid] = row
            completed.append(row)
            reader.clear_cache()
            c.progress('PCST1-full-role-sealed', role_id=sid, roles_completed=len(records), roles_total=360,
                       cumulative_activity_seconds=clock.activity(), phases=row['phase_seconds'])
        phase = 'P3-model-barrier'
        scheduler, pool = pool.close(), None
        gpu, monitor = monitor.finish(), None
        gpu['peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        gpu['peak_reserved_bytes'] = torch.cuda.max_memory_reserved()
        refs.update(_generator_refs(completed))
        c.require(len(refs) == 128, '120 full C and eight compatible frozen pilot LOBO/MIX scopes')
        registry, model_seal = _registry(roles, records, refs, contract_desc, OUT, src)
        forecast = _forecast(clock, original_forecast, review, completed, training_finished=True)
        log = attempt / 'access-log.snapshot.jsonl'
        clock.snapshot_log(log)
        info = attempt / 'training-summary.json'
        timings = defaultdict(float)
        for row in completed:
            for stage, sec in row['phase_seconds'].items():
                timings[stage] += sec
        c.immutable(info, dict(passed=True, roles=360, new_roles=324, new_fits=1944, pilot_endpoints_reused=288,
                    legacy_endpoints_reused=720, full_C_scopes=120, gpu=gpu, scheduler=scheduler, runtime=runtime,
                    phase_seconds=dict(timings), access=reader.access_snapshot(), registry=registry,
                    model_seal=model_seal, contract=contract_desc, cumulative_activity_seconds=clock.activity(),
                    forecast=forecast, access_log=c.descriptor(log)))
        done = attempt / 'complete.json'
        c.seal(done, [info, log, c.ROOT / model_seal['path'], c.ROOT / src['path'], attempt / 'reuse.json'],
               experiment='PCST1', stage='P3-training-complete', roles=360,
               cumulative_activity_seconds=clock.activity())
        c.verify_receipt(done)
        clock.checkpoint('P3-training-complete', roles_completed=360, training=c.descriptor(done),
                         forecast=forecast, query_decoded=False)
        c.progress('PCST1-full-models-complete', roles=360, endpoints=2880, training=c.descriptor(done),
                   cumulative_activity_seconds=clock.activity())
    except BaseException as exc:
        clock.closing = True
        for resource in (pool, monitor):
            if resource is not None:
                try:
                    (resource.close if resource is pool else resource.finish)()
                except Exception as cleanup_error:
                    c.event(operation='PCST1_failed_cleanup', reason=str(cleanup_error))
        _stop(clock, exc, phase, dict(new_roles_completed=len(completed)))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['train'])
    args = parser.parse_args()
    if args.stage == 'train':
        train()


if __name__ == '__main__':
    main()
