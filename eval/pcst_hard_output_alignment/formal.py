"""Run the approved HOA1-FULL source study through delayed scoring and closeout."""
import argparse
from collections import Counter
from datetime import datetime
import os
from pathlib import Path
import time

from . import full_registry as reg, full_runner as runner
from .full_recover import _audit_legacy


c = reg.c
HARD, FORECAST, RESERVE = 18000, 14400, 300
INHERITED = 1588.7161863534711
F0_SHA = '596997c5b97c6934aa65f65a9c26a14514ac633e571a6f45d2f518d5e268188e'
F1_SHA = 'd3907eb6194ae6c5870493d32248db6d218699c715ba0b64c9034a3aebc68a76'
REVIEW_SHA = '938e0fb06c541f9cf7808b398cb5d13bdcfbf45f55b16bf2e5be71d613461e35'
START = '2026-11-08T15:48:50+08:00'
FIRST_STOP_SHA = '4671f8259265a1d7b45b84c5231a800d94ea30c23b3fc9c2fa1b2ec4566ba3a1'
FORBIDDEN = ('actual_H_reads', 'H_reads', 'query_pre_reads', 'target_U_training_numeric_reads')


class Clock(c.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = INHERITED + time.time() - datetime.fromisoformat(START).timestamp()
        c.require(self.prelaunch >= INHERITED, 'formal activity accounting origin')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def cumulative(self):
        return self.activity()

    def guard(self):
        if self.activity() >= (HARD if self.closing else HARD-RESERVE):
            raise TimeoutError('HOA1 full hard budget or closeout reserve reached')
        if not self.closing and c.fs(reg.OUT/'control/stop-request.json').exists():
            raise InterruptedError('HOA1 full-study safe stop requested')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt/'progress.json', dict(experiment=reg.EXPERIMENT, stage=stage, pid=os.getpid(),
                cumulative_seconds=self.activity(), hard_seconds=HARD, forecast_gate_seconds=FORECAST,
                reserve_seconds=RESERVE, **fields))

    def budget(self, stage, remaining, **fields):
        self.guard()
        projected = self.activity()+remaining
        self.checkpoint(stage, estimated_remaining_seconds=remaining, estimated_cumulative_seconds=projected, **fields)
        if projected > FORECAST:
            raise TimeoutError(f'HOA1 conservative full estimate {projected:.1f}s exceeds {FORECAST}s gate')


class TrainingReader(runner.ScopedReader):
    def __init__(self, reader, roles):
        super().__init__(reader, roles, [])

    def target_pre(self, role, contents):
        raise RuntimeError('F3 cannot open C3-pre or held-C truth')


def _setup(attempt, clock):
    f0 = dict(path=c.rel(reg.OUT/'preparation/f0-01/complete.json'), sha256=F0_SHA)
    state, roster, reuse = runner.load_preparation(f0)
    f1_home = reg.OUT/'engineering/f1-r1'
    f1 = dict(path=c.rel(f1_home/'complete.json'), sha256=F1_SHA)
    review = dict(path=c.rel(f1_home/'independent-review/complete.json'), sha256=REVIEW_SHA)
    checked = reg.read(review, 'independent closed F1 approval')
    proof = reg.read(f1, 'recovered exact F1 numerical artifacts')
    c.require(reg.member(checked, reg.path(f1)) == f1 and checked['passed']
              and checked['cumulative_seconds'] == INHERITED and proof['passed']
              and proof['recovered_without_fitting'] and not checked['full_authorized'],
              'same qualified predecessor and charged time')
    engineering = c.bound(proof, f1_home/'engineering-results.json', 'same F1 calibrated timings and roster')
    predecessor = None
    if attempt.name == 'a02':
        previous = reg.OUT/'formal/a01'
        predecessor = dict(path=c.rel(previous/'stop.json'), sha256=FIRST_STOP_SHA)
        stop = reg.read(predecessor, 'previous deterministic CUDA diagnostic stop')
        c.require(stop['passed'] is False and stop['stage'] == 'F2-upstream'
                  and stop['error'].startswith('cumsum_cuda_kernel')
                  and not c.fs(previous/'upstream/generators').exists()
                  and not c.fs(previous/'models-complete.json').exists(),
                  'the only preceding attempt stopped before new fitted endpoints')
        c.require(clock.activity() >= stop['cumulative_seconds'], 'formal restart inherits all activity')
    prior_home = reg.OUT/'engineering/f1-01'
    prior_src = reg.member(proof, prior_home/'source-complete.json')
    original = reg.read(prior_src, 'formal compatibility binds unchanged F1 numerical code')
    for name, digest in original['live'].items():
        c.checked(c.ROOT/name, digest, 'unchanged live F1 compatibility component')

    source_files = []
    live = {}
    source = Path(__file__).parent
    for item in sorted(source.glob('*.py')):
        dst = attempt/'source-snapshot'/item.name
        c.atomic(dst, c.fs(item).read_bytes())
        live[c.rel(item)] = c.sha(dst)
        source_files.append(dst)
    source_mark = attempt/'source-complete.json'
    c.seal(source_mark, source_files, experiment=reg.EXPERIMENT, live=live, F1=prior_src)
    contract = dict(passed=True, experiment=reg.EXPERIMENT, stage='full-source', full_authorized=True,
                    approval='user-approved 5h hard / 4h forecast / 5min closeout', hard_seconds=HARD,
                    forecast_gate_seconds=FORECAST, reserve_seconds=RESERVE, active_start=START,
                    inherited_seconds=INHERITED, role_ids=roster['roles'], scope_ids=roster['scopes'],
                    S_scope_ids=roster['S_scopes'], C12_scopes=120, C9_scopes=96,
                    arms=[*reg.REFERENCE_ARMS, *reg.NEW_ARMS], features=167, M8=8, M64=64,
                    prohibited=dict.fromkeys(('H', 'H_pre', 'query_pre', 'query_post_during_training',
                                               'query_labels_before_predictions', 'target_U_training_numeric'), False),
                    plan=c.descriptor(reg.PLAN), F0=f0, F1=f1, review=review, source=c.descriptor(source_mark))
    contract['previous_stop'] = predecessor
    contract_path = attempt/'contract.json'
    c.immutable(contract_path, contract)
    c.require(c.read(contract_path) == contract, 'immutable formal contract readback')
    return state, roster, reuse, engineering, prior_home, prior_src, contract


def _training_authority(state, contract):
    from eval.paired_conditional_spectral_transport_pcst1 import legacy_support, materials

    def authority():
        c.guard()
        return contract

    # Private process binding for the frozen legacy numeric helper; the old
    # PCST1 contract and on-disk code retain their original budget policy.
    c.science_authorized = authority
    inventory = state['ptv_inventory']
    math = legacy_support.load(inventory, state['legacy_cert'])
    reader = materials.TrainingMaterials(c, inventory, state['material_cert'], authority,
                                         math.modules['codec'], math.modules['representation'], full=True)
    return math, reader


def _audit(events, roles, scopes, source_ids, evaluation, state):
    from . import full_evaluation

    c.require([e['sequence'] for e in events] == list(range(1, len(events)+1)), 'complete ordered formal log')
    c.require(all(not any(e.get(key, 0) for key in FORBIDDEN) for e in events), 'forbidden formal reads zero')
    classified, old_reads = _audit_legacy(
        events, [r for r in roles if r['id'] not in evaluation['F1_role_ids']], state)
    deployment = {r['id']: r for r in roles}
    split_map = {(s['role']['id'], s['split']['scheme'], s['split']['slot']): s for s in scopes}
    train_sets = {r['id']: {tuple(sorted(r['C_contents']))} for r in roles}
    for s in scopes:
        train_sets[s['role']['id']].add(tuple(sorted(s['split']['train'])))
    barriers = {}
    held_seen = set()
    count = Counter()
    post_start = next(row['sequence'] for row in events if row['operation'] == 'HOA1_model_barrier_verified')
    for event in classified:
        op = event['operation']
        if op == 'PTV1_training_component_projection':
            role = deployment[event['consumer_role_id']]
            pack = event['package']
            selected = tuple(sorted(event['filter_contents']))
            c.require(event['sequence'] < post_start and event['filtered_before_numeric_materialization'],
                      'numerical training only before model barrier')
            if pack.startswith('source-'):
                c.require(pack in ('source-pre', 'source-post', 'source-pre-flow')
                          and selected == tuple(sorted(role['train_contents']))
                          and set(event['filter_protocols']) <= set(role['sources']), 'legal source train projection')
            elif pack == 'C-post':
                c.require(selected == tuple(sorted(role['C_contents'])), 'legal C12 training summary')
            else:
                c.require(pack == 'C-paired' and selected in train_sets[role['id']], 'legal C9/C12 training pair')
            count[pack] += 1
        elif op == 'HOA1_candidates_sealed_before_truth':
            key = event['role_id'], event['split'], event['slot']
            scope = split_map[key]
            detail_only = event.get('detail_only', False)
            paths = {'T', 'S'} if scope['scope_id'] in source_ids and not detail_only else {'T'}
            c.require(key not in barriers and scope['scope_id'] == event['scope_id']
                      and (not detail_only or scope['scope_id'] in evaluation['reused_T_ids'])
                      and set(event['paths']) == paths,
                      'formal exact T/S prediction scope')
            barriers[key] = event['receipt'], detail_only
        elif op == 'RCA1_held_C_post_after_replay':
            key = event['role_id'], event['split'], event['slot']
            scope = split_map[key]
            c.require(key not in held_seen and event['sequence'] < post_start
                      and set(event['held_contents']) == set(scope['split']['held']),
                      'formal held C3 post is derived-score only')
            receipt = reg.read(event['barrier'], 'formal forecast-before-truth audit')
            c.require(receipt['passed'] and receipt['truth_decoded'] is False, 'forecast sealed first')
            if key in barriers:
                candidate, detail_only = barriers[key]
                if detail_only:
                    c.require(event['barrier'] == candidate and receipt['detail_only'],
                              'same sealed replay supplement')
                else:
                    c.require(receipt['candidates'] == candidate, 'same formal candidate barrier')
            else:
                c.require(scope['scope_id'] in evaluation['reused_T_ids'], 'only accepted T replay supplemental scores')
            held_seen.add(key)
            count['held_C3_post'] += 1
        elif op == 'PCST1_C_pre_projection':
            c.require(event['role_id'] in {s['role']['id'] for s in scopes} and event['content_count'] == 3
                      and event['sequence'] < post_start, 'C3 T pre only')
            count['held_C3_pre'] += 1
        elif event.get('numeric') is True or op == 'PCST1_post_bag_projection':
            raise RuntimeError(f'Unexpected formal numerical projection: {op}')
    c.require(held_seen == set(split_map), 'every formal T split accessed C3 truth exactly once')
    summary = full_evaluation.audit_access(events, evaluation, list(deployment))
    return dict(summary, training_projections=dict(count), historical_legacy_reads=old_reads, events=len(events))


def execute(attempt):
    runner.bind()
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = Clock(attempt)
    stage, gpu = 'F0-formal-authentication', None
    try:
        clock.checkpoint(stage)
        state, roster, reuse, engineering, prior_home, prior_src, contract = _setup(attempt, clock)
        from eval.pcst_connection_crps_audit import runtime

        torch, env = runtime.numeric_runtime()
        c.require(env == state['ancestry']['original_runtime'], 'same frozen CUDA environment')
        from . import full_evaluation, full_reporting, full_train_dispatch, full_upstream_f2
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU

        math, materials = _training_authority(state, contract)
        roles = state['ptv_inventory']['roles']
        scope_ids = roster['scopes']
        source_ids = frozenset(roster['S_scopes'])
        role_lookup = {r['id']: r for r in roles}
        upstream_reader = runner.ScopedReader(materials, [role_lookup[s] for s in
                                              sorted({scope['role']['id'] for scope in state['scopes']})],
                                              state['scopes'])
        train_reader = TrainingReader(materials, roles)
        timing = engineering['timing']
        c9 = 2*max(6.05554, timing['C9_per_arm_p90'])+.3
        c12 = max(c9*4/3, timing['C12_pair_p90'])
        ts = timing['TS_nonfit_p90']
        base_t = 2.455
        lr_seconds, closeout = 15, 1800
        started = time.perf_counter()
        stage = 'F2-upstream'
        clock.budget(stage, timing['remaining_conservative_seconds'], completed_splits=0, completed_roles=4)
        synthetic = full_evaluation.engineering()
        synthetic_path = attempt/'formal-synthetic.json'
        c.immutable(synthetic_path, synthetic)
        gpu = _GPU()
        gpu.start()
        def upstream_progress(**fields):
            done = fields['completed_splits']
            fits = fields['new_fit_count']//2
            remaining = max(80-fits, 0)*c9 + (288-done)*base_t + max(72-done*72/288, 0)*ts
            clock.budget(stage, remaining + 116*c12 + 356*lr_seconds + closeout, **fields)
            if done in (1, 288) or done % 12 == 0:
                c.progress('HOA1-F2-progress', **fields)

        pilot_desc = dict(path=c.rel(reg.PILOT/'complete.json'), sha256=reg.PILOT_SHA)
        up = full_upstream_f2.run(state, upstream_reader, math, attempt, pilot_receipt=pilot_desc,
                                 identity=prior_src['sha256'], pilot_fits=reuse['fits'], pilot_records=reuse['T'],
                                 scope_ids=tuple(scope_ids), S_scope_ids=source_ids, progress=upstream_progress,
                                 resume_roots=(prior_home,))
        c.require(up['T_scopes'] == 288 and up['S_scopes'] == 72 and up['distribution_scopes'] == 288
                  and up['new_fit_count'] == 160, 'complete frozen F2 paths and fit counts')
        stage = 'F3-training'
        tick = time.perf_counter()
        clock.budget(stage, 116*c12+356*lr_seconds+closeout, completed_roles=4)
        def training_progress(**fields):
            done = fields['roles_completed']
            # Estimate the as-yet-unseen full-C scopes separately from per-role generation and LR.
            remaining = (120-fields['C12_scopes_completed'])*c12+(360-done)*lr_seconds+closeout
            clock.budget(stage, remaining, **fields)
            if done in (1, 4, 360) or done % 12 == 0:
                c.progress('HOA1-F3-progress', **fields)

        trained = full_train_dispatch.run(state, train_reader, math, attempt, reuse, roles,
                                          engineering=contract['F1'], scientific_identity=prior_src['sha256'],
                                          progress=training_progress, workers=4)
        stage = 'F4-source-query'
        tick_eval = time.perf_counter()
        clock.budget(stage, closeout, completed_roles=360)
        evaluation = full_evaluation.infer(attempt, state['ptv_inventory'], reuse, trained['models_complete'], math.head)
        stage = 'F5-statistics'
        tick_stats = time.perf_counter()
        clock.checkpoint(stage, completed_roles=360)
        stats = full_evaluation.statistics(attempt, state['ptv_inventory'], evaluation)
        telemetry = gpu.finish()
        gpu = None
        telemetry.pop('samples', None)
        telemetry.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                         peak_reserved_bytes=torch.cuda.max_memory_reserved())
        clock.closing = True
        stage = 'F5-independent-closeout'
        events_path = attempt/'access-log.snapshot.jsonl'
        events = clock.snapshot_log(events_path)
        audit = _audit(events, roles, state['scopes'], source_ids,
                       dict(evaluation, F1_role_ids=roster['first_roles'],
                            reused_T_ids=[*roster['reused_T'], *roster['first_scopes']]), state)
        sources = reg.read(contract['source'], 'formal source freeze readback')
        for name, sha in sources['live'].items():
            c.checked(c.ROOT/name, sha, 'same executed source before final seal')
        accounting = dict(env=env, gpu=telemetry, inherited_seconds=INHERITED, activity_seconds=clock.activity(),
                          budget=dict(hard=HARD, forecast=FORECAST, reserve=RESERVE),
                          phase_seconds=dict(F2=tick-started, F3=tick_eval-tick, F4=tick_stats-tick_eval,
                                             F5=time.perf_counter()-tick_stats))
        result = full_reporting.run(attempt, up, trained, evaluation, stats, runtime=accounting,
                                    access=audit, contract=contract)
        complete = attempt/'complete.json'
        c.seal(complete, [attempt/'contract.json', reg.path(contract['source']), synthetic_path, events_path,
                         reg.path(result['complete']), reg.path(up['complete']),
                         reg.path(trained['models_complete'])], experiment=reg.EXPERIMENT, stage='completed',
               roles=360, T=288, S=72, endpoints=1800, prediction_rows=43200, actual_H_reads=0,
               query_pre_reads=0, target_U_training_numeric_reads=0, activity_seconds=clock.activity(),
               report=result['report'])
        c.verify_receipt(complete)
        clock.checkpoint('completed', report=result['report'], complete=c.descriptor(complete))
        c.progress('HOA1-FULL-completed', report=result['report'], complete=c.descriptor(complete))
    except BaseException as exc:
        try:
            if gpu is not None:
                trace = gpu.finish()
                c.immutable(attempt/'stop-gpu.json', trace)
        finally:
            runner._stop(clock, stage, exc)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', choices=(1, 2), type=int, default=1)
    args = parser.parse_args()
    execute(reg.OUT/'formal'/f'a{args.attempt:02d}')
