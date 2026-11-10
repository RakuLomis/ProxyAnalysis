"""Close out the stopped HOA1 F2 from sealed scores, then run F3–F5."""
from datetime import datetime
from pathlib import Path
import time

from . import formal, full_registry as reg, full_runner as runner


c = reg.c
OLD = reg.OUT/'formal/a02'
OUT = reg.OUT/'formal/a03'
OLD_CONTRACT = '296dd544d728973593264400d1ec94c3c6cee93a053556cd3d2473f3e2e14fc4'
OLD_STOP = '7e7fe196f8c7b5c9f344dab5d0aca6d8f4337daad61742f2d89cad5c98378af3'
INHERITED = 4054.266524892766
START = '2026-11-08T19:17:43+08:00'


class ResumeClock(formal.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = INHERITED + time.time() - datetime.fromisoformat(START).timestamp()
        c.require(self.prelaunch >= INHERITED, 'resume activity accounting origin')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)


def _read_prior():
    old_desc = dict(path=c.rel(OLD/'contract.json'), sha256=OLD_CONTRACT)
    stop_desc = dict(path=c.rel(OLD/'stop.json'), sha256=OLD_STOP)
    old = reg.read(old_desc, 'exact previously approved formal contract')
    stop = reg.read(stop_desc, 'retained a02 F2 aggregation stop')
    c.require(old['full_authorized'] is True and old['experiment'] == reg.EXPERIMENT
              and old['hard_seconds'] == formal.HARD and old['forecast_gate_seconds'] == formal.FORECAST
              and old['reserve_seconds'] == formal.RESERVE and not any(old['prohibited'].values())
              and stop['passed'] is False and stop['stage'] == 'F2-upstream'
              and stop['error_type'] == 'KeyError' and '_business_and_tail' in stop['traceback']
              and stop['cumulative_seconds'] == INHERITED, 'exact stopped upstream-only lineage')
    c.require(not any(c.fs(OLD/name).exists() for name in (
        'complete.json', 'models-complete.json', 'training-sessions', 'evaluation', 'statistics')),
        'old F3/F4/F5 never started')
    previous_source = reg.read(old['source'], 'frozen a02 source identity')
    for name, digest in previous_source['live'].items():
        c.checked(c.ROOT/name, digest, 'unchanged live a02 source required for recovery')
    state, roster, reuse = runner.load_preparation(old['F0'])
    c.require(roster['roles'] == old['role_ids'] and roster['scopes'] == old['scope_ids']
              and roster['S_scopes'] == old['S_scope_ids'] and old['plan'] == c.descriptor(reg.PLAN),
              'same approved roles, scope and plan')
    return old, old_desc, stop_desc, state, roster, reuse


def _freeze(attempt, old, old_desc, stop_desc, prior):
    source_path = Path(__file__).parent
    sources = []
    live = {}
    for name in ('formal_resume.py', 'full_upstream_closeout.py', 'full_resume_audit.py'):
        live_path = source_path/name
        target = attempt/'source-snapshot'/name
        c.atomic(target, c.fs(live_path).read_bytes())
        live[c.rel(live_path)] = c.sha(target)
        sources.append(target)
    source_mark = attempt/'source-complete.json'
    c.seal(source_mark, [*sources, reg.path(old['source'])], experiment=reg.EXPERIMENT,
           original_source=old['source'], live=live)
    policy = dict(old, stage='full-source-recovery', inherited_seconds=INHERITED, active_start=START,
                  source=c.descriptor(source_mark), previous_contract=old_desc, previous_stop=stop_desc,
                  recovered_F2=True, prior_access_log=prior['access_log'])
    path = attempt/'contract.json'
    c.immutable(path, policy)
    c.require(c.read(path) == policy, 'recovery contract exact readback')
    mark = attempt/'recovery-ready.json'
    c.seal(mark, [path, source_mark, reg.path(old_desc), reg.path(stop_desc), reg.path(prior['access_log'])],
           experiment=reg.EXPERIMENT, inherited_seconds=INHERITED, full_authorized=True)
    return policy, c.descriptor(mark)


def execute():
    runner.bind()
    c.ensure_directory(OUT.parent)
    c.fs(OUT).mkdir(exist_ok=False)
    clock = ResumeClock(OUT)
    stage = 'F2-recovery-authentication'
    monitor = None
    start = time.perf_counter()
    try:
        clock.checkpoint(stage)
        old, old_desc, stop, state, roster, reuse = _read_prior()
        from eval.pcst_connection_crps_audit import runtime

        torch, env = runtime.numeric_runtime()
        c.require(env == state['ancestry']['original_runtime'], 'same frozen CUDA environment')
        from . import full_resume_audit, full_upstream_closeout

        source_ids = frozenset(roster['S_scopes'])
        replayed = [*roster['reused_T'], *roster['first_scopes']]
        prior = full_resume_audit.verify_prior(OLD, state, source_ids, replayed)
        c.require(prior['stop'] == stop, 'same audited a02 stopped attempt')
        contract, ready = _freeze(OUT, old, old_desc, stop, prior)
        f1_home = reg.OUT/'engineering/f1-01'
        timing_doc = reg.read(contract['F1'], 'F1 recovery-compatible engineering seal')['timing']
        c9_pair = 2*max(6.05554, timing_doc['C9_per_arm_p90'])+.3
        c12 = max(c9_pair*4/3, timing_doc['C12_pair_p90'])
        role_seconds, closeout = 15, 1800
        stage = 'F2-aggregate-recovery'
        clock.budget(stage, 116*c12+356*role_seconds+closeout, completed_splits=288, completed_roles=4)
        source = reg.read(c.descriptor(f1_home/'source-complete.json'), 'immutable F1 source identity')
        identity = c.descriptor(f1_home/'source-complete.json')['sha256']
        c.require(source['passed'] and identity == reg.member(
            reg.read(contract['F1'], 'recovered F1 completion'), f1_home/'source-complete.json')['sha256'],
            'F2 reused scoring identity is the one sealed by F1')
        up = full_upstream_closeout.recover(
            state, OUT, pilot_receipt=dict(path=c.rel(reg.PILOT/'complete.json'), sha256=reg.PILOT_SHA),
            identity=identity, pilot_fits=reuse['fits'], pilot_records=reuse['T'], scope_ids=roster['scopes'],
            S_scope_ids=source_ids, a02=OLD, f1_attempt=f1_home)
        c.require(up['T_scopes'] == up['distribution_scopes'] == 288 and up['S_scopes'] == 72
                  and up['new_fit_count'] == 0 and up['reused_F2_fit_count'] == 160,
                  'entire F2 recovered with zero additional fitting')
        c.progress('HOA1-F2-recovered', T=288, S=72, reused_C9_models=160, complete=up['complete'])

        stage = 'F3-training'
        tick = time.perf_counter()
        from . import full_evaluation, full_reporting, full_train_dispatch
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU

        math, materials = formal._training_authority(state, contract)
        roles = state['ptv_inventory']['roles']
        train_reader = formal.TrainingReader(materials, roles)
        monitor = _GPU()
        monitor.start()
        clock.budget(stage, 116*c12+356*role_seconds+closeout, completed_roles=4)

        def training_progress(**fields):
            done = fields['roles_completed']
            remaining = (120-fields['C12_scopes_completed'])*c12+(360-done)*role_seconds+closeout
            clock.budget(stage, remaining, **fields)
            if done in (4, 5, 360) or done % 12 == 0:
                c.progress('HOA1-a03-F3-progress', **fields)

        trained = full_train_dispatch.run(state, train_reader, math, OUT, reuse, roles,
                                          engineering=contract['F1'], scientific_identity=identity,
                                          progress=training_progress, workers=4)
        stage = 'F4-source-query'
        tick_eval = time.perf_counter()
        clock.budget(stage, closeout, completed_roles=360)
        evaluation = full_evaluation.infer(OUT, state['ptv_inventory'], reuse, trained['models_complete'], math.head)
        stage = 'F5-statistics'
        tick_stats = time.perf_counter()
        clock.checkpoint(stage, completed_roles=360)
        stats = full_evaluation.statistics(OUT, state['ptv_inventory'], evaluation)
        gpu = monitor.finish()
        monitor = None
        gpu.pop('samples', None)
        gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved(), measured_stage='a03 F3-F5')
        clock.closing = True
        stage = 'F5-independent-closeout'
        log = OUT/'access-log.snapshot.jsonl'
        audit = full_resume_audit.audit(
            prior, clock.snapshot_log(log), roles, state, source_ids,
            dict(evaluation, F1_role_ids=roster['first_roles'], reused_T_ids=replayed))
        sources = reg.read(contract['source'], 'recovery executed source before final seal')
        for name, sha in sources['live'].items():
            c.checked(c.ROOT/name, sha, 'same recovery code at closeout')
        accounting = dict(env=env, gpu=gpu, inherited_seconds=INHERITED, activity_seconds=clock.activity(),
                          budget=dict(hard=formal.HARD, forecast=formal.FORECAST, reserve=formal.RESERVE),
                          phase_seconds=dict(F2_recovery=tick-start, F3=tick_eval-tick,
                                             F4=tick_stats-tick_eval, F5=time.perf_counter()-tick_stats))
        result = full_reporting.run(OUT, up, trained, evaluation, stats, runtime=accounting,
                                    access=audit, contract=contract)
        complete = OUT/'complete.json'
        c.seal(complete, [reg.path(ready), log, reg.path(prior['access_log']), reg.path(stop),
                         reg.path(result['complete']), reg.path(up['complete']), reg.path(trained['models_complete'])],
               experiment=reg.EXPERIMENT, stage='completed', roles=360, T=288, S=72, endpoints=1800,
               prediction_rows=43200, actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
               activity_seconds=clock.activity(), report=result['report'])
        c.verify_receipt(complete)
        clock.checkpoint('completed', report=result['report'], complete=c.descriptor(complete))
        c.progress('HOA1-FULL-completed', report=result['report'], complete=c.descriptor(complete))
    except BaseException as exc:
        try:
            if monitor is not None:
                c.immutable(OUT/'stop-gpu.json', monitor.finish())
        finally:
            runner._stop(clock, stage, exc)
        raise


if __name__ == '__main__':
    execute()
