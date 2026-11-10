"""Run the fixed HOA1 C9/C3 numerical pilot without opening query or H."""
import argparse
from collections import Counter
from datetime import datetime
import math as arithmetic
import time
import traceback

from eval.paired_conditional_spectral_transport_pcst1 import common as c


ROOT = c.ROOT
OLD = ROOT / 'outputs/paired-conditional-spectral-transport-pcst1/run-01'
RCA = ROOT / 'outputs/pcst-connection-crps-audit/run-01'
OUT = ROOT / 'outputs/pcst-hard-output-alignment/run-01'
DOC = ROOT / 'docs/pcst-hard-output-alignment'
PLAN = ROOT / 'plan/PCST2-HOA1-hard-output-alignment-pilot-20261106.md'
START = '2026-11-06T19:39:55+08:00'
HARD, EXPECTED, RESERVE = 3600, 2880, 300
ARMS = ('P', 'Perm')


class Clock(c.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = time.time() - datetime.fromisoformat(START).timestamp()
        c.require(self.prelaunch >= 0, 'HOA1 activity anchor precedes launch')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def guard(self):
        if self.activity() >= (HARD if self.closing else HARD - RESERVE):
            raise TimeoutError('HOA1 hard limit or reserved closeout')
        if not self.closing and c.fs(OUT / 'control/stop-request.json').exists():
            raise InterruptedError('HOA1 requested safe stop')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt / 'progress.json', dict(experiment='PCST2-HOA1', stage=stage,
                cumulative_activity_seconds=self.activity(), hard_seconds=HARD,
                estimated_gate_seconds=EXPECTED, reserve_seconds=RESERVE, **fields))


def bind():
    c.require(c.OUT in (OLD, OUT), 'HOA1 uses an isolated output namespace')
    c.OUT, c.DOC, c.PLAN = OUT, DOC, PLAN
    c._io.OUT, c._io.DOC, c._io.PLAN = OUT, DOC, PLAN


def fit_pair(home, key, scope, pre, post, codec):
    import torch
    from . import fit
    from eval.paired_conditional_spectral_transport_pcst1 import pilot, transport

    models, records, paths = {}, [], []
    c.ensure_directory(home)
    for arm in ARMS:
        started = time.perf_counter()
        model, audit = fit.fit(pre.encoded, post.encoded, post.values, pre.context,
                               pre.parent, pre.parent_content, codec, arm=arm, guard=c.guard)
        torch.cuda.synchronize()
        fit_seconds = time.perf_counter()-started
        weights = home / (arm + '.pt')
        state = model.state_dict()
        desc = pilot._write_tensor(weights, state)
        restored = torch.load(c.checked(weights, desc['sha256'], 'HOA1 new frozen C9 state readback'),
                              map_location='cuda:0', weights_only=True)
        c.require(state.keys() == restored.keys() and all(torch.equal(x, restored[k]) for k, x in state.items()),
                  'HOA1 exact serialized parameter and coordinate replay')
        models[arm] = transport.restore(restored)
        meta, complete = home / (arm + '.json'), home / (arm + '.complete.json')
        record = dict(arm=arm, key=key, seconds=fit_seconds, scope=scope, audit=audit, model=desc)
        c.immutable(meta, record)
        c.seal(complete, [weights, meta], arm=arm, key=key, new_fit=True, exact_state_readback=True)
        c.verify_receipt(complete)
        records.append(dict(record, complete=c.descriptor(complete)))
        paths.append(complete)
        c.progress('HOA1-C9-fit-sealed', arm=arm, key=key, fit_seconds=fit_seconds,
                   complete=c.descriptor(complete))
    c.require(all(torch.equal(models['P'].state_dict()[k], models['Perm'].state_dict()[k])
                  for k in ('encoded_mean', 'encoded_scale', 'context_mean', 'context_scale',
                            'frequencies', 'lower', 'upper'))
              and records[0]['audit']['physical_scales'] == records[1]['audit']['physical_scales'],
              'HOA1 both arms share coordinates, support, frequencies and physical scales')
    pair = home / 'complete.json'
    c.seal(pair, paths, key=key, scope=scope, fit_count=2)
    c.verify_receipt(pair)
    return models, records, c.descriptor(pair)


def forecast(scope, reader, historical, cached, home, runtime):
    import torch
    from eval.paired_conditional_spectral_transport_pcst1 import post_features as pf, transport, upstream
    from eval.pcst_connection_crps_audit import replay

    start = time.perf_counter()
    role, split, committed, _ = replay._scope_inputs(scope)
    key = committed['generator_cache_key']
    train_scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
    train_pre, train_post = reader.target_atomic(role, contents=split['train'])
    codec = runtime.modules['codec']
    pre, encoded_post = pf.paired(train_pre, train_post, codec)
    post = pf.grouped(train_post, codec)
    c.require(len(pre.keys) == 36 and pre.keys == post.keys and torch.equal(pre.parent, post.parent)
              and torch.equal(encoded_post, post.encoded)
              and replay._training_key(train_scope, pre, encoded_post) == key,
              'HOA1 exact same paired C9 fitting inputs as PCST1')
    fitted = []
    prefit = time.perf_counter()
    if key not in cached:
        models, fitted, pair = fit_pair(home.parent.parent / 'generators' / key, key, train_scope, pre, post, codec)
        cached[key] = (models, pair)
    models, pair = cached[key]
    fit_done = time.perf_counter()
    frame = reader.target_pre(role, split['held'])
    groups = pf.grouped(frame, codec)
    c.require(list(groups.keys) == committed['members']['T'] and len(groups.keys) == 12
              and len(frame) == committed['held_pre_source']['rows'], 'HOA1 exact held-C3 T members')
    purpose = f"PCST1-full-M64-{split['scheme']}-T"
    seed = pf._seed(committed['seed_key'], purpose)
    clouds = {}
    for arm in ARMS:
        c.guard()
        latent, states = transport.sample(models[arm], groups.encoded, groups.context, groups.parent,
                                          upstream.M, seed)
        flat, audit = codec.decode(latent.reshape(-1, transport.DIM))
        atoms = flat.reshape_as(latent)
        audit = dict(audit, state_mass=(torch.bincount(states.reshape(-1), minlength=3)
                                       .to(torch.float64)/states.numel()).tolist())
        clouds['PCST2-' + arm] = upstream.Cloud(latent, atoms, upstream._access(atoms, groups, runtime), audit)
        c.require(clouds['PCST2-' + arm].access.shape == (12, 64, 167)
                  and torch.isfinite(clouds['PCST2-' + arm].access).all(), 'HOA1 hard Z167 forecast')
    identities = {arm: cloud.identity() for arm, cloud in clouds.items()}
    commitment, seal = home / 'candidate-forecasts.json', home / 'candidate-complete.json'
    c.immutable(commitment, dict(scope_id=scope['scope_id'], identity=identities, draws=64, seed=seed,
                split=split, members=list(groups.keys), models=pair, truth_decoded=False,
                codec_audits={arm: cloud.audit for arm, cloud in clouds.items()}))
    c.seal(seal, [commitment, ROOT/pair['path']], scope_id=scope['scope_id'], truth_decoded=False)
    c.verify_receipt(seal)
    candidate = c.descriptor(seal)
    c.event(operation='HOA1_candidates_sealed_before_truth', scope_id=scope['scope_id'],
            role_id=role['id'], split=split['scheme'], slot=split['slot'], receipt=candidate)
    forecast_done = time.perf_counter()

    def barrier(proof):
        exact = home / 'reference-forecast-proof.json'
        proof_seal = home / 'reference-forecast-complete.json'
        c.require(c.descriptor(seal) == candidate, 'HOA1 unchanged candidate receipt before reference seal')
        c.immutable(exact, proof)
        c.seal(proof_seal, [exact, seal], scope_id=scope['scope_id'], truth_decoded=False, candidates=candidate)
        return c.descriptor(proof_seal)

    restored = historical.run(scope, seal_forecast=barrier)
    c.require(torch.equal(restored.groups.encoded, groups.encoded) and restored.groups.keys == groups.keys
              and torch.equal(restored.groups.parent, groups.parent)
              and torch.equal(models['P'].coordinates.mean, restored.coords.mean)
              and torch.equal(models['P'].coordinates.scale, restored.coords.scale),
              'HOA1 same forecast inputs and PCST coordinates as references')
    replay_done = time.perf_counter()
    from . import assessment

    scores = assessment.compare(restored, clouds, codec, scope=scope, guard=c.guard)
    c.require({arm: cloud.identity() for arm, cloud in clouds.items()} == identities
              and len(scores['rows']) == 15 and len(scores['old_score_replay']) == 9,
              'HOA1 exact unchanged candidate arrays and all five scoring arms')
    score_path = home / 'scores.json'
    c.immutable(score_path, scores)
    details, complete = home / 'record.json', home / 'complete.json'
    row = dict(scope_id=scope['scope_id'], seconds=time.perf_counter()-start,
               fit_with_io_seconds=fit_done-prefit, forecast_seconds=forecast_done-fit_done,
               replay_seconds=replay_done-forecast_done, score_seconds=time.perf_counter()-replay_done,
               fits=[entry['complete'] for entry in fitted], fit_keys=[entry['key'] for entry in fitted],
               candidate=candidate,
               reference=restored.barrier, scores=c.descriptor(score_path))
    c.immutable(details, row)
    c.seal(complete, [details, score_path, commitment, seal, ROOT/restored.barrier['path']],
           scope_id=scope['scope_id'], passed_replay=True, scored_after_forecast=True)
    c.verify_receipt(complete)
    reader.clear_cache()
    return dict(row, complete=c.descriptor(complete)), fitted, scores


def quantile(values, p=.9):
    values = sorted(values)
    return values[arithmetic.ceil(len(values)*p)-1]


def full_estimate(clock, fits, records, state):
    fit = quantile([row['seconds'] for row in fits])
    other = quantile([row['seconds']-row['fit_with_io_seconds'] for row in records])
    full_c = len({(r['target'], tuple(sorted(r['C_contents']))) for r in state['ptv_inventory']['roles']})
    c.require(len(state['ptv_inventory']['roles']) == 360, 'HOA1 projected full roster')
    c9 = len(state['generator_index']) - len(fits)//2
    splits = len(state['scopes']) - len(records)
    fit_io = quantile([row['fit_with_io_seconds']-sum(f['seconds'] for f in fits if f['complete'] in row['fits'])
                       for row in records if row['fits']])
    # Prior PCST1 role timings cover its legacy CUDA64 M8/LR pipeline. Use a
    # separate conservative per-role allowance for new forecast generation,
    # two LR fits, sealing and I/O, then add centralized scoring/closeout.
    role_seconds = 15
    overhead = 1800
    c9_seconds = c9*(2*fit + fit_io)
    c12_seconds = full_c*(2*fit*4/3 + fit_io)
    remaining = c9_seconds + c12_seconds + splits*other + 360*role_seconds + overhead
    total = clock.activity()+remaining
    hard = 3600*arithmetic.ceil(total/(.8*3600))
    return dict(activity_seconds=clock.activity(), p90_fit_seconds=fit, p90_scope_nonfit_seconds=other,
                estimated_remaining_full_seconds=remaining, conservative_full_total_seconds=total,
                recommended_full_hard_seconds=hard, recommended_full_gate_seconds=.8*hard,
                full_budget_assumptions=[
                    f'{c9} 组额外 C9，每组 2 次新拟合，拟合、写盘与读回约 {c9_seconds/60:.1f} 分钟',
                    f'{full_c} 组 C12，每组 2 次新拟合，暂用 C9 实测拟合 P90 的 4/3 倍，约 {c12_seconds/60:.1f} 分钟',
                    f'{splits} 个剩余 M64 上游切分，按每切分非拟合 P90 预计约 {splits*other/60:.1f} 分钟',
                    f'360 个分类角色每角色预留 {role_seconds} 秒，另留 {overhead/60:.0f} 分钟用于封存、评分和统计',
                    'C12 与新 M8 分类端点尚未实测，完整轮启动后需按首批实际成本复核预计'])


def audit_access(rows, records, roster):
    c.require([row['sequence'] for row in rows] == list(range(1, len(rows)+1)), 'HOA1 complete ordered log')
    lookup = {(item['role']['id'], item['split']['scheme'], item['split']['slot']): item for item in roster}
    c.require(len(lookup) == len(records) == 12, 'HOA1 one record per fixed split')
    allowed_train = {(role, tuple(sorted(item['split']['train']))) for (role, _, _), item in lookup.items()}
    role_ids = {role for role, _, _ in lookup}
    expected = {row['scope_id']: row for row in records}
    seals, scored, reads = {}, set(), Counter()
    for row in rows:
        name = row['operation']
        if name == 'PTV1_training_component_projection':
            c.require(row['package'] == 'C-paired' and
                      (row['consumer_role_id'], tuple(sorted(row['filter_contents']))) in allowed_train
                      and row['filtered_before_numeric_materialization'],
                      'HOA1 numeric training is fixed C9 only')
            reads['C9_paired'] += 1
        elif name == 'PCST1_C_pre_projection':
            c.require(row['role_id'] in role_ids and row['content_count'] == 3 and row['visits'] == 12
                      and row['filtered_before_numeric'], 'HOA1 held C3 pre-only projection')
            reads['C3_pre'] += 1
        elif name == 'HOA1_candidates_sealed_before_truth':
            item = expected[row['scope_id']]
            c.require(item['candidate'] == row['receipt'] and row['scope_id'] not in seals, 'HOA1 candidate chronology')
            seals[row['scope_id']] = row['sequence']
        elif name == 'RCA1_held_C_post_after_replay':
            item = lookup[(row['role_id'], row['split'], row['slot'])]
            sid = item['scope_id']
            c.require(sid in seals and seals[sid] < row['sequence'] and sid not in scored
                      and row['barrier'] == expected[sid]['reference']
                      and row['purpose'] == 'frozen-connection-score-only'
                      and set(row['held_contents']) == set(item['split']['held']),
                      'HOA1 held-C truth after candidate and reference forecast seals')
            scored.add(sid)
            reads['C3_post'] += 1
        elif row.get('numeric') is True or name == 'PCST1_post_bag_projection':
            raise RuntimeError(f'HOA1 unexpected numerical projection: {name}')
        c.require(all(row.get(k, 0) == 0 for k in ('actual_H_reads', 'H_reads', 'query_pre_reads',
                                                  'query_label_reads', 'source_query_reads',
                                                  'source_query_numeric_reads', 'target_U_training_numeric_reads')),
                  'HOA1 prohibited reads zero')
    c.require(scored == set(expected) and reads['C3_post'] == 12 and reads['C3_pre'] == 24
              and reads['C9_paired'] == 12, 'HOA1 complete narrow projection ledger')
    return dict(reads, actual_H=0, query_pre=0, source_query=0, target_U_training_numeric=0)


def run(attempt):
    bind()
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = Clock(attempt)
    stage, records = 'P0', []
    monitor = None
    try:
        from . import preparation
        from eval.pcst_connection_crps_audit import runtime as rt

        state, contract, ready = preparation.prepare(attempt/'preparation')
        state, contract = preparation.authenticate(ready)
        scope_map = {item['scope_id']: item for item in state['scopes']}
        roster = [scope_map[sid] for sid in state['pilot_scope_ids']]
        c.require(len(roster) == 12 and len({item['generator_cache_key'] for item in roster}) == 8,
                  'HOA1 predeclared fixed12 and eight C9 scopes')
        clock.checkpoint('P0-completed', receipt=ready)
        c.progress('HOA1-P0-completed', fixed_splits=12, C9_scopes=8, receipt=ready)
        stage = 'P1-CUDA-engineering'
        torch, env = rt.numeric_runtime()
        c.require(env == state['ancestry']['original_runtime'], 'HOA1 original CUDA numerical environment')
        from . import tests_physical
        import unittest
        import importlib

        suite = unittest.TestLoader().loadTestsFromModule(tests_physical)
        for path in sorted(c.fs(ROOT/'eval/pcst_hard_output_alignment').glob('tests_*.py')):
            if path.stem != 'tests_physical':
                suite.addTests(unittest.TestLoader().loadTestsFromModule(importlib.import_module(
                    f'eval.pcst_hard_output_alignment.{path.stem}')))
        accepted = unittest.TextTestRunner(verbosity=2).run(suite)
        c.require(accepted.wasSuccessful() and not accepted.skipped and accepted.testsRun >= 6,
                  'HOA1 CUDA synthetic acceptance')
        synthetic = attempt/'synthetic.json'
        c.immutable(synthetic, dict(passed=True, tests=accepted.testsRun, env=env, real_reads=0))
        from eval.pcst_connection_crps_audit import replay, run as old
        from . import assessment, reporting
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU

        runtime, reader = old._math(state)
        historical = replay.Replay(reader, runtime, state['generator_index'])
        stage = 'P1-fixed12-C9-C3'
        monitor = _GPU()
        monitor.start()
        cached, fits, scores = {}, [], []
        c.ensure_directory(attempt/'scopes')
        for scope in roster:
            clock.guard()
            home = attempt/'scopes'/scope['scope_id']
            c.fs(home).mkdir(exist_ok=False)
            record, fitted, score = forecast(scope, reader, historical, cached, home, runtime)
            records.append(record)
            fits.extend(fitted)
            scores.append(score)
            remaining = len(roster)-len(records)
            remaining_fits = 16-len(fits)
            projection = (clock.activity() + quantile([r['seconds']-r['fit_with_io_seconds'] for r in records])
                          * remaining + 1.2*quantile([r['seconds'] for r in fits])*remaining_fits + RESERVE)
            clock.checkpoint('P1-scope-completed', scopes=len(records), fits=len(fits), estimate_seconds=projection)
            c.progress('HOA1-P1-scope-completed', scopes=len(records), fits=len(fits),
                       estimated_pilot_seconds=projection)
            if projection > EXPECTED:
                raise TimeoutError('HOA1 fixed12 conservative estimate exceeds 48 minutes')
        c.require(len(cached) == 8 and len(fits) == 16, 'HOA1 complete fitted roster')
        clock.closing = True
        stage = 'P2-independent-closeout'
        gpu = monitor.finish()
        monitor = None
        gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                   interpretation='Device samples across fixed12 numerical fit, replay and scoring')
        log = attempt/'access-log.snapshot.jsonl'
        rows = clock.snapshot_log(log)
        access = audit_access(rows, records, roster)
        for item in [*records, *fits]:
            c.verify_receipt(ROOT/item['complete']['path'])
            c.require(c.descriptor(ROOT/item['complete']['path']) == item['complete'], 'HOA1 independent receipt readback')
        preparation.authenticate(ready)
        summary = assessment.summarize(scores)
        timing = full_estimate(clock, fits, records, state)
        timing['pilot_passed_estimate'] = projection
        data = attempt/'results.json'
        c.immutable(data, dict(summary=summary, fits=fits, records=records, timing=timing, gpu=gpu, access=access))
        report = reporting.report(DOC/'PCST2-HOA1-fixed12-pilot-20261106.md',
                                  summary, fits, records, timing, gpu, contract)
        mark = attempt/'complete.json'
        c.seal(mark, [data, synthetic, log, ROOT/ready['path'], ROOT/report['path'],
                      *(ROOT/r['complete']['path'] for r in records), *(ROOT/r['complete']['path'] for r in fits)],
               experiment='PCST2-HOA1', phase='fixed12-pilot', scopes=12, fits=16, classifiers=0,
               actual_H=False, query=False, full_round_authorized=False, activity_seconds=clock.activity(),
               report=report, access=access)
        c.verify_receipt(mark)
        clock.checkpoint('completed', complete=c.descriptor(mark))
        c.progress('HOA1-pilot-completed', scopes=12, fits=16, report=report, complete=c.descriptor(mark))
    except BaseException as exc:
        clock.closing = True
        if monitor is not None:
            monitor.finish()
        stop = attempt/'stop.json'
        c.immutable(stop, dict(passed=False, stage=stage, error=str(exc), error_type=type(exc).__name__,
                    traceback=traceback.format_exc(), activity_seconds=clock.activity(), scored_splits=len(records)))
        clock.snapshot_log(attempt/'stop-access-log.snapshot.jsonl')
        c.progress('HOA1-pilot-stopped', stage_detail=stage, reason=str(exc), stop=c.descriptor(stop))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, default=1, choices=range(1, 10))
    args = parser.parse_args()
    run(OUT / 'pilot' / f'p{args.attempt:02d}')
