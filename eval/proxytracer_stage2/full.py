"""Explicitly budgeted continuation of the accepted Stage2 engineering pilot."""

from collections import Counter
import argparse
import math
from pathlib import Path
import time
import traceback

from eval.proxytracer_stage1 import run as first
from . import common as c, run as pilot_run


def _require_finite(value, why):
    c.require(math.isfinite(float(value)), why)


class FullClock:
    """Only active continuation time is added to the latest charged pilot time."""

    def __init__(self, home, inherited, hard, forecast, started):
        self.home, self.initial, self.anchor = home, inherited, started
        self.hard, self.forecast = hard, forecast
        self.closing = False
        c._clock = self
        self.guard()

    def activity(self):
        return self.initial + time.monotonic()-self.anchor

    def guard(self):
        cap = self.hard if self.closing else self.hard-c.RESERVE
        c.require(self.activity() < cap, 'complete-round activity cap or reserved closeout')
        c.require(not (c.OUT/'control/stop-request.json').exists(), 'complete-round explicit safe stop')

    def progress(self, stage, **fields):
        return first.put(self.home/'progress.json', dict(stage=stage, activity_seconds=self.activity(),
            cumulative_limit=self.hard, forecast_limit=self.forecast, closeout_reserve=c.RESERVE, **fields), new=False)

    def forecast_guard(self, remaining, stage, **fields):
        self.guard()
        expected = self.activity()+remaining
        self.progress(stage, estimated_cumulative_seconds=expected, **fields)
        c.require(expected <= self.forecast, 'complete-round conservative estimate exceeds approved gate')


def _read(path):
    return first.read(path)


def _verify_endpoint(endpoint, book, *, inner, pilot_home):
    rid, arm = endpoint['role_id'], endpoint['arm']
    c.require(rid in book['scopes'] and arm in c.ARMS, 'reused endpoint role and arm')
    scope = book['scopes'][rid]
    recipe, = [v for v in c.RECIPES if v['id'] == endpoint['recipe']]
    if inner:
        val_repeat = endpoint['inner']
        c.require(val_repeat in scope['inner_repeats'], 'same permitted inner repetition')
        train = [sid for sid in scope['train'] if book['by_id'][sid]['repetition'] != val_repeat]
        seed = c.SELECT_SEED
        expected_uid = f'{rid}-inner{val_repeat}-{arm}-{recipe["id"]}'
        context = dict(role_id=rid, inner=val_repeat, arm=arm, recipe=recipe['id'])
        _require_finite(endpoint['validation_CE'], 'finite archived legal validation risk')
        c.require(endpoint['validation_CE'] >= 0., 'nonnegative archived validation risk')
    else:
        train, seed = scope['train'], endpoint['seed']
        c.require(seed in c.FINAL_SEEDS, 'same registered final seed')
        expected_uid = f'{rid}-final-{arm}-{seed}'
        context = dict(role_id=rid, arm=arm, seed=seed, recipe=recipe['id'])
    c.require(endpoint['uid'] == expected_uid
              and endpoint['model']['path'] == (pilot_home/'models'/(expected_uid+'.pt')).relative_to(c.ROOT).as_posix()
              and endpoint['metadata']['path'] == (pilot_home/'models'/(expected_uid+'.json')).relative_to(c.ROOT).as_posix(),
              'reused endpoint expected immutable destination')
    side = c.read(endpoint['metadata'], 'independent endpoint metadata')
    c.checked(endpoint['model'], 'reused opaque fitted endpoint')
    audit = side['audit']
    c.require(side['passed'] and side['model'] == endpoint['model'] and side['context'] == context
              and side['train_ids'] == train and side['warm_audit']['accepted']
              and audit['passed'] and audit['arm'] == arm and audit['seed'] == seed
              and audit['classes'] == len(scope['classes']) and audit['dimensions'] == 6
              and audit['rows'] == len(train) and audit['steps_per_phase'] == 1000
              and audit['execution'] == 'graph' and audit['independent_models'] == 1
              and audit['lr'] == recipe['lr'] and audit['gamma'] == recipe['gamma']
              and audit['adam_state_reset'] and len(audit['phases']) == 2,
              'same Stage2 fitted model, members, loss and numerical policy')
    for phase in audit['phases']:
        c.require(phase['steps'] == 1000, 'exact predeclared phase training length')
        for key in ('clean_initial_data', 'clean_final_data', 'initial_regularization',
                    'final_regularization', 'max_gradient_norm', 'seconds'):
            _require_finite(phase[key], 'finite original numerical phase audit')
        c.require(all(math.isfinite(float(v)) for v in phase['parameter_change'].values()),
                  'finite layer updates')
    return endpoint


def _choices(book, endpoints):
    picked = {}
    for rid in sorted({row['role_id'] for row in endpoints}):
        picked[rid] = {}
        for arm in c.ARMS:
            candidates = []
            for recipe in c.RECIPES:
                rows = [row for row in endpoints if row['role_id'] == rid and row['arm'] == arm
                        and row['recipe'] == recipe['id']]
                c.require(len(rows) == len({r['inner'] for r in rows}) == 3
                          and {r['inner'] for r in rows} == set(book['scopes'][rid]['inner_repeats']),
                          'all three equally weighted legal validation rounds')
                candidates.append(dict(recipe, CE=sum(row['validation_CE'] for row in rows)/3))
            picked[rid][arm] = min(candidates, key=lambda row: (row['CE'], -row['gamma'], row['lr'], row['id']))
    return picked


def certify_pilot(home, pilot_home, pilot_sha):
    top = c.read(dict(path=(pilot_home/'complete.json').relative_to(c.ROOT).as_posix(),
                      sha256=pilot_sha), 'explicitly approved completed pilot')
    c.require(top['passed'] and top['experiment'] == 'ProxyTracer-Stage2' and top['stage'] == 'P2-complete'
              and top['inner_endpoints'] == 96 and top['final_models'] == 24
              and top['outer_test_rows_scored'] == top['outer_test_pre_reads'] == 0
              and top['access_check']['passed'] and top['synthetic']['passed'],
              'complete successful bounded pilot before continuation')
    p0 = _read(pilot_home/'P0-complete.json')
    c.require(p0['passed'] and p0['stage'] == 'P0-complete' and p0['plan'] == c.desc(c.PLAN)
              and p0['arms'] == list(c.ARMS) and p0['recipes'] == list(c.RECIPES)
              and p0['selection_seed'] == c.SELECT_SEED and p0['final_seeds'] == list(c.FINAL_SEEDS)
              and p0['approved_pilot_ids'] == list(pilot_run.PILOT_IDS)
              and not p0['test_pre_allowed'] and not p0['outer_test_scoring_allowed'],
              'unchanged pilot scientific contract')
    book = c.read(p0['inventory'], 'pilot authenticated training capabilities')
    c.require(len(book['scopes']) == 40 and set(pilot_run.PILOT_IDS) <= set(book['scopes']),
              'forty registered outer endpoints')
    old_source = c.read(top['source'], 'pilot source archive')
    for item in old_source:
        c.checked(item['live'], 'exact live pilot numerical code')
        c.checked(item['archived'], 'immutable archived pilot numerical code')
        c.require(item['live']['sha256'] == item['archived']['sha256'], 'same frozen source bytes')
    c.read(top['access'], 'accepted pilot access journal')
    prior = _read(pilot_home/'progress.json')
    c.require(prior['stage'] == 'P2-complete' and prior['final_models'] == 24
              and prior['cumulative_limit'] == c.PILOT_CAP and prior['closeout_reserve'] == c.RESERVE,
              'latest completed pilot clock')
    inherited = max(top['activity_seconds'], prior['activity_seconds'])
    c.require(math.isfinite(inherited) and 0 <= inherited < c.PILOT_CAP, 'finite inherited pilot activity')
    inner_marker = pilot_home/'inner-complete.json'
    inner = _read(inner_marker)
    c.require(inner['passed'] and len(inner['endpoints']) == 96
              and inner['numerical_execution'] == top['synthetic']['selected_execution'],
              'fixed pilot original inner endpoint registry')
    all_inner = [_verify_endpoint(row, book, inner=True, pilot_home=pilot_home) for row in inner['endpoints']]
    expected = {f'{rid}-inner{i}-{arm}-{r["id"]}' for rid in pilot_run.PILOT_IDS
                for i in book['scopes'][rid]['inner_repeats'] for arm in c.ARMS for r in c.RECIPES}
    c.require({r['uid'] for r in all_inner} == expected and len(expected) == 96,
              'all ninety-six original candidate identities')
    chosen = _choices(book, all_inner)
    old_choices = _read(pilot_home/'selection-complete.json')
    c.require(old_choices['passed'] and old_choices['test_rows_scored'] == 0
              and old_choices['choices'] == top['choices'] == chosen, 'independently replayed pilot recipe choices')
    final = [_verify_endpoint(row, book, inner=False, pilot_home=pilot_home) for row in top['final_endpoints']]
    expected_final = {(rid, arm, seed) for rid in pilot_run.PILOT_IDS for arm in c.ARMS for seed in c.FINAL_SEEDS}
    c.require(len(final) == 24 and {(r['role_id'], r['arm'], r['seed']) for r in final} == expected_final
              and all(r['recipe'] == chosen[r['role_id']][r['arm']]['id'] for r in final),
              'all twenty-four original final identities and selected recipes')
    proof = c.put(home/'pilot-reuse-complete.json', dict(passed=True, experiment='ProxyTracer-Stage2',
        source=top['source'], pilot=dict(path=(pilot_home/'complete.json').relative_to(c.ROOT).as_posix(),
                                       sha256=pilot_sha),
        pilot_progress=c.desc(pilot_home/'progress.json'), original_P0=c.desc(pilot_home/'P0-complete.json'),
        original_inner=c.desc(inner_marker), original_selection=c.desc(pilot_home/'selection-complete.json'),
        inherited_activity_seconds=inherited, verified_inner=96, verified_final=24, choices=chosen,
        actual_test_post_reads=0, actual_test_pre_reads=0, actual_test_label_reads=0))
    return top, book, all_inner, final, inherited, proof


def _audit_training(book):
    counts = Counter()
    for event in c._events:
        if event['operation'] != 'Stage2_numeric_training_projection':
            continue
        scope = book['scopes'][event['scope_id']]
        sid, inner = event['session_id'], event['inner_repeat']
        row = book['by_id'][sid]
        c.require(sid in scope['train'] and sid not in scope['test'], 'no outer test during full fitting')
        if event['purpose'] == 'validation':
            c.require(event['side'] == 'post' and row['repetition'] == inner,
                      'same permitted validation post only')
        else:
            c.require(event['purpose'] == 'train' and (inner is None or row['repetition'] != inner),
                      'same permitted inner/outer train projection')
        if event['side'] == 'pre':
            c.require(event['arm'] in ('ProxyTracer-P', 'ProxyTracer-G'), 'exact paired pre capability')
        counts[event['side']+'_'+event['purpose']] += 1
    return dict(passed=True, events=dict(counts), outer_test_pre_reads=0, inner_validation_pre_reads=0)


def _cost(counts, costs):
    return sum(number*costs[shape] for shape, number in counts.items())*1.5 + 2400.


def _supplement(pilot_home, digest, pilot):
    descriptor = dict(path=(pilot_home/'supplemental-forecast-verified.json').relative_to(c.ROOT).as_posix(),
                      sha256=digest)
    value = c.read(descriptor, 'independently verified full-shape forecast')
    verification = c.read(value['independent_verification'], 'independent accepted pilot provenance')
    c.require(verification['passed'] and verification['experiment'] == 'ProxyTracer-Stage2'
              and verification['pilot'] == c.desc(pilot_home/'complete.json')
              and verification['source'] == pilot['source']
              and verification['p0'] == c.desc(pilot_home/'P0-complete.json')
              and verification['p1'] == c.desc(pilot_home/'P1-complete.json')
              and verification['inner'] == c.desc(pilot_home/'inner-complete.json')
              and verification['selection'] == c.desc(pilot_home/'selection-complete.json')
              and verification['access'] == pilot['access']
              and verification['checked_endpoints'] == 120
              and verification['reusable_inner_candidates'] == 96
              and verification['reusable_final_models'] == 24
              and verification['permissions']['passed']
              and verification['permissions']['outer_test_reads'] ==
                  verification['permissions']['validation_pre_reads'] == 0
              and not verification['outer_test_scoring_performed'],
              'pilot reuse is bound by the independent source, members and endpoint certificate')
    c.checked(value['original_supplemental'], 'preserved preliminary full-shape timing receipt')
    expected = dict(single_inner=1440, single_final=360, pooled_inner=384, pooled_final=96)
    c.require(value['passed'] and value['steps_per_phase'] == 1000 and value['remaining_pipelines'] == 2280
              and value['execution'] == pilot['synthetic']['selected_execution']
              and value['concurrency'] == pilot['synthetic']['selected_concurrency']
              and value['remaining_pipeline_counts'] == expected, 'same fixed remaining matrix and execution')
    profile = {(row['rows'], row['classes']): row['seconds'] for row in value['records']}
    c.require(set(profile) == {(n, k) for n in (60, 90, 240, 360) for k in (5, 30)}
              and all(math.isfinite(v) and v > 0 for v in profile.values()),
              'all eight positive finite full1000-step shape timings')
    for row in pilot['timings']:
        key = row['rows'], row['classes']
        profile[key] = max(profile[key], row['seconds']/row['n'])
    counts = Counter({(60, 5): 720, (60, 30): 720, (90, 5): 180, (90, 30): 180,
                      (240, 5): 192, (240, 30): 192, (360, 5): 48, (360, 30): 48})
    c.require(value['estimated_remaining_seconds'] >= _cost(counts, profile)-1e-6,
              'verified estimate includes old accepted job tail, full shape and closeout costs')
    _require_finite(value['activity_seconds'], 'supplemental activity is finite')
    c.require(value['activity_seconds'] >= verification['activity_seconds'] >= pilot['activity_seconds'],
              'independent verification and forecast activities are cumulatively charged')
    return descriptor, value, profile


def _readiness(pilot_home, digest, pilot_sha, supplemental, path=None):
    path = c.OUT/'engineering/full-readiness-a03/complete.json' if path is None else Path(path)
    c.require(path.is_relative_to(c.OUT/'engineering'), 'explicit readiness revision in engineering namespace')
    reference = dict(path=path.relative_to(c.ROOT).as_posix(), sha256=digest)
    ready = c.read(reference, 'independent metadata-only scheduler readiness')
    c.require(ready['passed'] and ready['stage'] == 'full-readiness-complete'
              and ready['pilot'] == dict(path=(pilot_home/'complete.json').relative_to(c.ROOT).as_posix(),
                                        sha256=pilot_sha)
              and ready['supplemental_forecast'] == supplemental and ready['tensor_loads'] == 0
              and ready['training_fits'] == ready['test_reads'] == 0
              and ready['synthetic']['passed'] and ready['reuse']['verified_inner'] == 96
              and ready['reuse']['verified_final'] == 24,
              'completed synthetic, clock and exact source/member reuse readiness')
    c.read(ready['reuse_receipt'], 'readiness original endpoint certification')
    for code in ready['code']:
        c.checked(code, 'same new full scheduling and scoring interface')
    _require_finite(ready['activity_seconds'], 'readiness charged activity is finite')
    return reference, ready


def execute(home, pilot_home, pilot_sha, supplemental_sha, readiness_sha, hard, forecast, *, readiness_path=None):
    started = time.monotonic()
    c.require(home.is_relative_to(c.OUT) and home != pilot_home
              and math.isfinite(hard) and math.isfinite(forecast)
              and 0 < forecast < hard-c.RESERVE, 'explicit cumulative full budgets')
    home.mkdir(parents=True, exist_ok=False)
    clock, gpu, stage = None, None, 'reuse-certification'
    try:
        # Authentication occurs before opening any new numerical training data.
        # Its wall time is charged once FullClock has the accepted inherited time.
        top, book, inner_endpoints, final_endpoints, inherited, reused = certify_pilot(
            home, pilot_home, pilot_sha)
        supplemental, supplement, shape_cost = _supplement(pilot_home, supplemental_sha, top)
        readiness, ready = _readiness(pilot_home, readiness_sha, pilot_sha, supplemental, readiness_path)
        inherited = max(inherited, supplement['activity_seconds'], ready['activity_seconds'])
        clock = FullClock(home, inherited, hard, forecast, started)
        clock.forecast_guard(supplement['estimated_remaining_seconds'], 'full-budget-admission')
        contract = c.put(home/'contract.json', dict(passed=True, experiment='ProxyTracer-Stage2',
            stage='full-registered', plan=c.desc(c.PLAN), pilot_reuse=reused,
            approved_full_contract=c.desc(c.ROOT/'plan/ProxyTracer-stage2-full-recovery-contract-20261111.md'),
            hard_seconds=hard, forecast_seconds=forecast, reserve_seconds=c.RESERVE,
            inherited_seconds=inherited, test_pre_allowed=False,
            supplemental_forecast=supplemental,
            readiness=readiness,
            test_post_allowed='after all480 models', test_labels_allowed='after all23040 predictions',
            role_ids=sorted(book['scopes']), arms=c.ARMS, final_seeds=c.FINAL_SEEDS,
            selected_execution=top['synthetic']['selected_execution'],
            selected_concurrency=top['synthetic']['selected_concurrency']))
        source = pilot_run._freeze(home)
        from eval.pcst_connection_crps_audit.runtime import numeric_runtime
        torch, runtime = numeric_runtime()
        c.require(runtime == top['runtime'], 'same accepted CUDA and dependency runtime')
        from . import data, trainer, network, full_score
        gpu = pilot_run.GPU()
        gpu.thread.start()
        post_reader, pair_reader = data.Reader(book, arm='Post-PT'), data.Reader(book, arm='ProxyTracer-P')
        cache = {}
        execution = top['synthetic']['selected_execution']
        concurrency = top['synthetic']['selected_concurrency']
        remaining_roles = [rid for rid in sorted(book['scopes']) if rid not in pilot_run.PILOT_IDS]
        jobs, contexts = [], {}
        stage = 'inner-materials'
        for rid in remaining_roles:
            clock.guard()
            for inner in book['scopes'][rid]['inner_repeats']:
                ds = pilot_run._dataset(book, rid, inner, post_reader, pair_reader, cache, torch)
                for arm in c.ARMS:
                    for recipe in c.RECIPES:
                        uid = f'{rid}-inner{inner}-{arm}-{recipe["id"]}'
                        jobs.append(pilot_run._job(ds, arm, recipe, c.SELECT_SEED, uid))
                        contexts[uid] = dict(role_id=rid, inner=inner, arm=arm, recipe=recipe['id'])
            clock.progress(stage, prepared_roles=len(contexts)//48, remaining_roles=len(remaining_roles))
        c.require(len(jobs) == 1824, 'exact remaining inner fitted candidate count')
        pending = Counter((len(j['xpost']), len(j['warm_bias'])) for j in jobs)
        pending_final = Counter({(90, 5): 180, (90, 30): 180, (360, 5): 48, (360, 30): 48})
        clock.forecast_guard(_cost(pending+pending_final, shape_cost),
                             'inner-budget', inherited_inner=96, remaining_inner=1824)
        stage = 'inner-training'
        new_inner, timing = 0, []
        for group in pilot_run._buckets(jobs, concurrency):
            begin = time.perf_counter()
            results = trainer.fit_jobs(group, execution=execution, guard=c.guard)
            torch.cuda.synchronize()
            seconds = time.perf_counter()-begin
            timing.append(dict(phase='inner', n=len(group), rows=len(group[0]['xpost']),
                               classes=len(group[0]['warm_bias']), seconds=seconds))
            for job, result in zip(group, results, strict=True):
                ctx = contexts[job['uid']]
                ds = cache[ctx['role_id'], ctx['inner']]
                val = ((ds['post']['val_post']-ds['warm']['mu'])/ds['warm']['scale']).float()
                with torch.inference_mode():
                    logits = network.predict(result['state'], val).double()
                    loss = torch.nn.functional.cross_entropy(logits, ds['post']['val_y'], reduction='none')
                    ce = float(ds['post']['val_mass']@loss)
                _require_finite(ce, 'finite legal validation risk')
                saved = pilot_run._save(home, job['uid'], result, ds, ctx)
                inner_endpoints.append(dict(saved, validation_CE=ce))
            new_inner += len(group)
            shape = len(group[0]['xpost']), len(group[0]['warm_bias'])
            pending[shape] -= len(group)
            shape_cost[shape] = max(shape_cost[shape], seconds/len(group))
            clock.forecast_guard(_cost(pending+pending_final, shape_cost), stage,
                                 inner_completed=len(inner_endpoints), inner_total=1920)
        c.require(len(inner_endpoints) == len({r['uid'] for r in inner_endpoints}) == 1920,
                  'complete inner matrix before final choices')
        all_inner = c.put(home/'inner-complete.json', dict(passed=True, endpoints=inner_endpoints,
                         original_pilot_reused=96, new_fits=new_inner, pilot_provenance=reused))
        choices = _choices(book, inner_endpoints)
        c.require(len(choices) == 40 and all(choices[rid] == top['choices'][rid] for rid in pilot_run.PILOT_IDS),
                  'all choices preserve exact pilot selections')
        selection = c.put(home/'selection-complete.json', dict(passed=True, choices=choices,
                          inner=all_inner, actual_test_post_reads=0, actual_test_label_reads=0))
        stage = 'final-materials'
        jobs, contexts = [], {}
        for rid in remaining_roles:
            ds = pilot_run._dataset(book, rid, None, post_reader, pair_reader, cache, torch)
            for arm in c.ARMS:
                recipe = choices[rid][arm]
                for seed in c.FINAL_SEEDS:
                    uid = f'{rid}-final-{arm}-{seed}'
                    jobs.append(pilot_run._job(ds, arm, recipe, seed, uid))
                    contexts[uid] = dict(role_id=rid, arm=arm, seed=seed, recipe=recipe['id'])
        c.require(len(jobs) == 456, 'exact remaining final fitted candidate count')
        stage, new_final = 'final-training', 0
        for group in pilot_run._buckets(jobs, concurrency):
            begin = time.perf_counter()
            results = trainer.fit_jobs(group, execution=execution, guard=c.guard)
            torch.cuda.synchronize()
            seconds = time.perf_counter()-begin
            timing.append(dict(phase='final', n=len(group), rows=len(group[0]['xpost']),
                               classes=len(group[0]['warm_bias']), seconds=seconds))
            for job, result in zip(group, results, strict=True):
                ctx = contexts[job['uid']]
                final_endpoints.append(pilot_run._save(home, job['uid'], result,
                                                       cache[ctx['role_id'], None], ctx))
            new_final += len(group)
            shape = len(group[0]['xpost']), len(group[0]['warm_bias'])
            pending_final[shape] -= len(group)
            shape_cost[shape] = max(shape_cost[shape], seconds/len(group))
            clock.forecast_guard(_cost(pending_final, shape_cost), stage,
                                 final_completed=len(final_endpoints), final_total=480)
        expected = {(rid, arm, seed) for rid in book['scopes'] for arm in c.ARMS for seed in c.FINAL_SEEDS}
        c.require(len(final_endpoints) == 480 and
                  {(row['role_id'], row['arm'], row['seed']) for row in final_endpoints} == expected,
                  'all480 final models')
        for ref in c.read(source):
            c.checked(ref['live'], 'unchanged full source before test')
            c.checked(ref['archived'], 'archived full source before test')
        training_audit = _audit_training(book)
        model_seal = c.put(home/'models-complete.json', dict(passed=True, experiment='ProxyTracer-Stage2',
            stage='Stage2-all-models-complete', endpoints=final_endpoints, roles=40,
            selection=selection, contract=contract, source=source, reused_pilot=reused,
            all_test_post_reads=0, all_test_label_reads=0, training_access=training_audit))
        stage = 'frozen-test-evaluation'
        clock.progress(stage, final_completed=480)
        evaluation = full_score.evaluate(home, book, final_endpoints, model_seal)
        stage = 'closeout'
        clock.closing = True
        telemetry = gpu.finish(torch)
        gpu = None
        access = c.journal(home/'access-log.json')
        result = dict(passed=True, experiment='ProxyTracer-Stage2', stage='full-complete',
                      roles=40, inner_candidates=1920, final_models=480, neural_prediction_rows=23040,
                      new_inner_fits=new_inner, new_final_fits=new_final, pilot_reuse=reused,
                      model_barrier=model_seal, evaluation=evaluation, source=source, selection=selection,
                      access=access, training_access=training_audit, timings=timing, gpu=telemetry,
                      activity_seconds=clock.activity(), hard_seconds=hard, forecast_seconds=forecast,
                      outer_test_pre_reads=0, inner_validation_pre_reads=0)
        complete = c.put(home/'complete.json', result)
        clock.progress('complete', complete=complete)
        print(complete, flush=True)
    except BaseException as exc:
        if clock is not None:
            clock.closing = True
        if gpu is not None:
            gpu.finish(torch)
        activity = None if clock is None else clock.activity()
        first.put(home/'stop.json', dict(passed=False, stage=stage, error=str(exc),
                  error_type=type(exc).__name__, trace=traceback.format_exc(), activity_seconds=activity,
                  local_activity_seconds=time.monotonic()-started,
                  inherited_activity_seconds=locals().get('inherited'),
                  hard_seconds=hard, forecast_seconds=forecast))
        first.put(home/'stop-access-log.json', dict(events=c._events))
        if clock is not None:
            clock.progress('stopped', failed_stage=stage, error=str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, required=True, choices=range(1, 100))
    parser.add_argument('--pilot-sha', required=True)
    parser.add_argument('--supplemental-sha', required=True)
    parser.add_argument('--readiness-sha', required=True)
    parser.add_argument('--readiness-path', type=Path,
                        default=c.OUT/'engineering/full-readiness-a03/complete.json')
    parser.add_argument('--hard-hours', type=float, required=True)
    parser.add_argument('--forecast-hours', type=float, required=True)
    args = parser.parse_args()
    execute(c.OUT/'full'/f'a{args.attempt:02d}', pilot_run.HOME, args.pilot_sha,
            args.supplemental_sha, args.readiness_sha,
            args.hard_hours*3600, args.forecast_hours*3600, readiness_path=args.readiness_path)


if __name__ == '__main__':
    main()
