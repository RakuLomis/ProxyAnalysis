"""Explicitly budgeted continuation of the completed B1-A statistical pilot."""

import argparse
from collections import Counter
from pathlib import Path
import math
import time
import traceback

from . import common as c, run


REP_ARMS = {'STAT178': c.ARMS, 'W6-log': ('Post-SUP',)}


class FullClock:
    def __init__(self, home, inherited, hard, forecast, started):
        self.home, self.initial, self.anchor = home, inherited, started
        self.hard, self.forecast, self.closing = hard, forecast, False
        c._clock = self
        self.guard()

    def activity(self):
        return self.initial+time.monotonic()-self.anchor

    def guard(self):
        c.require(self.activity() < self.hard-(0 if self.closing else c.RESERVE), 'full activity cap or closeout reserve')
        c.require(not (c.OUT/'control/stop-request.json').exists(), 'explicit safe stop requested')

    def progress(self, stage, **fields):
        return c.first.put(self.home/'progress.json', dict(stage=stage, activity_seconds=self.activity(),
            cumulative_limit=self.hard, forecast_limit=self.forecast, closeout_reserve=c.RESERVE, **fields), new=False)

    def admit(self, remaining, stage, **fields):
        self.guard()
        expected = self.activity()+remaining
        self.progress(stage, estimated_cumulative_seconds=expected, **fields)
        c.require(expected <= self.forecast, 'full conservative forecast exceeds approved gate')


def checkpoint_steps(arm):
    return (120, 720, 2400) if arm == 'Post-SUP' else (120, 360, 1200)


def _train_ids(book, rid, inner):
    scope = book['scopes'][rid]
    return [sid for sid in scope['train'] if inner is None or book['by_id'][sid]['repetition'] != inner]


def _verify_inner(endpoint, book, neural):
    rid, rep = endpoint['role_id'], endpoint['representation']
    scope = book['scopes'][rid]
    inner = endpoint['inner_repeat']
    meta = c.read(endpoint['metadata'], 'certified pilot endpoint metadata')
    c.checked(endpoint['model'], 'certified pilot fitted bytes')
    expected_uid=f'{rid}-inner{inner}-{rep}-{endpoint["arm"]}-{endpoint["recipe_id"]}'
    c.require(inner in scope['inner_repeats'] and rep in REP_ARMS and meta['passed']
              and endpoint['uid'] == expected_uid
              and meta['model'] == endpoint['model'] and meta['representation'] == rep
              and meta['train_ids'] == _train_ids(book, rid, inner)
              and meta['validation_ids'] == [sid for sid in scope['train']
                                             if book['by_id'][sid]['repetition'] == inner]
              and meta['classes'] == scope['classes'] and meta['pure_post_inference'],
              'same source, side, training and validation members')
    context = {k:v for k,v in endpoint.items() if k not in ('uid','model','metadata')}
    c.require(meta['context'] == context, 'same endpoint context')
    audit = meta['audit']
    dimension = 178 if rep == 'STAT178' else 6
    if neural:
        recipe, = [r for r in c.RECIPES if r['id'] == endpoint['recipe_id']]
        c.require(endpoint['arm'] in REP_ARMS[rep] and endpoint['seed'] == c.SELECT_SEED
                  and audit['passed'] and audit['seed'] == c.SELECT_SEED and audit['arm'] == endpoint['arm']
                  and audit['lr'] == recipe['lr'] and audit['gamma'] == recipe['gamma']
                  and audit['production_schedule'] and audit['final_step'] is None
                  and audit['execution'] == 'graph' and audit['independent_models'] == 1
                  and audit['rows'] == len(meta['train_ids']) and audit['dimensions'] == dimension
                  and audit['classes'] == len(scope['classes'])
                  and audit['steps_per_phase'] == 1200 and len(audit['phases']) == 2
                  and all(p['steps'] == 1200 for p in audit['phases'])
                  and set(meta['snapshots']) == set(map(str,checkpoint_steps(endpoint['arm']))),
                  'same scalar Graph neural schedule and registered recipe')
        for step, value in meta['snapshots'].items():
            c.require(value['audit']['passed'] and value['audit']['step'] == int(step)
                      and {r['session_id'] for r in value['rows']} == set(meta['validation_ids'])
                      and len(value['rows']) == len(meta['validation_ids']), 'complete legal snapshot predictions')
        if meta.get('pretraining_asset') is not None:
            c.checked(meta['pretraining_asset'], 'separate pilot pretraining asset')
    else:
        c.require(endpoint['arm'] == 'Post-LR' and endpoint['lambda_x'] in c.LR_LAMBDAS
                  and audit['accepted'] and audit['lambda_x'] == endpoint['lambda_x']
                  and audit['dimensions'] == dimension and audit['classes'] == len(scope['classes'])
                  and audit['row_count'] == len(meta['train_ids']) and audit['max_gradient'] <= 1e-5
                  and audit['objective_replay_error'] < 1e-10 and audit['gradient_replay_error'] < 1e-10
                  and {r['session_id'] for r in meta['validation_rows']} == set(meta['validation_ids'])
                  and len(meta['validation_rows']) == len(meta['validation_ids']), 'same accepted LR and legal OOF rows')
    return endpoint


def certify_pilot(pilot_ref):
    pilot = c.read(pilot_ref, 'approved completed statistical pilot')
    c.require(pilot['passed'] and pilot['experiment'] == 'ProxyTracer-B1-A' and pilot['stage'] == 'P2-complete'
              and pilot['neural_candidates'] == pilot['linear_candidates'] == 40
              and pilot['outer_test_scoring'] == pilot['outer_test_pre_reads'] == pilot['validation_pre_reads'] == 0
              and pilot['access_check']['passed'], 'successful authorized P0-P2 statistical pilot')
    p0 = c.read(pilot['P0'])
    c.require(p0['passed'] and p0['proof']['plan'] == c.desc(c.PLAN)
              and p0['recipes'] == list(c.RECIPES) and p0['arms'] == list(c.ARMS)
              and p0['LR_lambdas'] == list(c.LR_LAMBDAS)
              and p0['selection_seed'] == c.SELECT_SEED and p0['final_seeds'] == list(c.FINAL_SEEDS)
              and p0['pilot_roles'] == list(c.PILOT_ROLES) and p0['pilot_inner_repeat'] == 2,
              'unchanged scientific and data contract')
    book = c.read(p0['inventory'], 'same forty-role inventory')
    c.require(len(book['scopes']) == 40 and len(book['by_id']) == 480, 'fixed role and physical visit matrix')
    p1 = c.read(pilot['P1'])
    c.require(p1['passed'] and p1['source'] == pilot['source'] and p1['runtime'] == pilot['runtime']
              and p1['numerical']['passed'] and p1['numerical']['execution'] == 'graph'
              and p1['numerical']['selected_concurrency'] == 1, 'same accepted runtime and numerical execution')
    for ref in c.read(pilot['source']):
        c.checked(ref['live'], 'unchanged pilot numerical source')
        c.checked(ref['archived'], 'immutable pilot source archive')
        c.require(ref['live']['sha256'] == ref['archived']['sha256'], 'matching archived numerical source')
    c.read(pilot['access'], 'original authorized access journal')
    nn = [_verify_inner(e,book,True) for e in pilot['neural_endpoints']]
    lr = [_verify_inner(e,book,False) for e in pilot['linear_endpoints']]
    expected_nn = {(rid,rep,arm,ridp) for rid in c.PILOT_ROLES for rep,arms in REP_ARMS.items()
                   for arm in arms for ridp in ('C0','C5')}
    c.require(len(nn) == 40 and {(e['role_id'],e['representation'],e['arm'],e['recipe_id']) for e in nn} == expected_nn
              and all(e['inner_repeat'] == 2 for e in nn), 'exact forty reusable neural identities')
    expected_lr = {(rid,rep,value) for rid in c.PILOT_ROLES for rep in REP_ARMS for value in c.LR_LAMBDAS}
    c.require(len(lr) == 40 and {(e['role_id'],e['representation'],e['lambda_x']) for e in lr} == expected_lr
              and all(e['inner_repeat'] == 2 for e in lr), 'exact forty reusable LR identities')
    return pilot, book, nn, lr


def choose_all(book, neural, linear):
    """Choose common recipe+checkpoint across all three concatenated OOF blocks."""
    from . import selection
    nn_map = {(e['role_id'],e['inner_repeat'],e['representation'],e['arm'],e['recipe_id']):e for e in neural}
    lr_map = {(e['role_id'],e['inner_repeat'],e['representation'],e['recipe_id']):e for e in linear}
    c.require(len(nn_map) == len(neural) == 3600 and len(lr_map) == len(linear) == 1200,
              'entire distinct inner matrix before selection')
    nn_choices, lr_choices, library = [], [], []
    for rid,scope in book['scopes'].items():
        for rep,arms in REP_ARMS.items():
            for arm in arms:
                candidates = []
                for recipe in c.RECIPES:
                    metas = [c.read(nn_map[rid,inner,rep,arm,recipe['id']]['metadata'])
                             for inner in scope['inner_repeats']]
                    for step in checkpoint_steps(arm):
                        rows = [r for m in metas for r in m['snapshots'][str(step)]['rows']]
                        candidates.append(dict(recipe_id=recipe['id'],lr=recipe['lr'],gamma=recipe['gamma'],
                            updates=step if arm == 'Post-SUP' else 1200+step,step=step,rows=rows))
                c.require(len(candidates) == 18, 'six recipes times three shared checkpoints')
                chosen = selection.choose(book,rid,candidates)
                nn_choices.append(dict(role_id=rid,representation=rep,arm=arm,
                                       **{k:v for k,v in chosen.items() if k != 'rows'}))
                for candidate in candidates:
                    measured = selection.choose(book,rid,[candidate])
                    library.append(dict(role_id=rid,representation=rep,arm=arm,
                                        **{k:v for k,v in measured.items() if k != 'rows'}))
            candidates = []
            for i,regularization in enumerate(c.LR_LAMBDAS):
                metas = [c.read(lr_map[rid,inner,rep,f'L{i}']['metadata']) for inner in scope['inner_repeats']]
                candidates.append(dict(recipe_id=f'L{i}',lr=0.,gamma=regularization,lambda_x=regularization,
                                       updates=0,step=0,rows=[r for m in metas for r in m['validation_rows']]))
            chosen = selection.choose(book,rid,candidates)
            lr_choices.append(dict(role_id=rid,representation=rep,arm='Post-LR',
                                   **{k:v for k,v in chosen.items() if k != 'rows'}))
            for candidate in candidates:
                measured = selection.choose(book,rid,[candidate])
                library.append(dict(role_id=rid,representation=rep,arm='Post-LR',
                                    **{k:v for k,v in measured.items() if k != 'rows'}))
    c.require(len(nn_choices) == 200 and len(lr_choices) == 80 and len(library) == 4000,
              'all neural and LR choices and complete candidate library')
    return dict(passed=True,neural=nn_choices,linear=lr_choices,library=library,
                test_post_reads=0,test_label_reads=0)


def _training_audit(book):
    counts = Counter()
    for entry in c._events:
        if entry['operation'] != 'B1_numeric_projection':
            continue
        scope = book['scopes'][entry['scope_id']]
        sid, inner = entry['session_id'], entry['inner_repeat']
        c.require(sid in scope['train'] and sid not in scope['test'], 'no role test during fitting')
        if entry['purpose'] == 'validation':
            c.require(inner is not None and entry['side'] == 'post'
                      and book['by_id'][sid]['repetition'] == inner, 'only inner validation post')
        else:
            c.require(entry['purpose'] == 'train' and (inner is None or book['by_id'][sid]['repetition'] != inner),
                      'legal current training role')
        if entry['side'] == 'pre':
            c.require(entry['arm'] in c.ARMS[2:] and entry['representation'] == 'STAT178', 'paired STAT only pre')
        counts[entry['side']+'_'+entry['purpose']] += 1
    return dict(passed=True,counts=dict(counts),outer_test_pre_reads=0,validation_pre_reads=0)


def _expected_final(book):
    return {(rid,rep,arm,seed) for rid in book['scopes'] for rep,arms in REP_ARMS.items()
            for arm in arms for seed in c.FINAL_SEEDS} | {
            (rid,rep,'Post-LR',None) for rid in book['scopes'] for rep in REP_ARMS}


def execute(home, pilot_ref, readiness_ref, hard, forecast):
    started = time.monotonic()
    c.require(home.is_relative_to(c.OUT) and home != c.HOME and math.isfinite(hard)
              and math.isfinite(forecast) and 0 < forecast < hard-c.RESERVE,
              'explicit independent full namespace and budgets')
    home.mkdir(parents=True,exist_ok=False)
    clock, gpu, torch, stage = None, None, None, 'pilot-reuse-certification'
    nn, lr, final = [], [], []
    try:
        pilot,book,nn,lr = certify_pilot(pilot_ref)
        ready = c.read(readiness_ref, 'latest charged full readiness')
        c.require(ready['passed'] and ready['stage'] == 'B1-A-full-ready' and ready['pilot'] == pilot_ref
                  and math.isfinite(ready['activity_seconds'])
                  and ready['activity_seconds'] >= pilot['activity_seconds'], 'latest approved source and activity handoff')
        for item in ready['code']:
            c.checked(item, 'same full scheduling and scoring source')
        inherited = max(pilot['activity_seconds'],ready['activity_seconds'])
        clock = FullClock(home,inherited,hard,forecast,started)
        nn_cost = max(r['seconds']/r.get('n',1) for r in pilot['timings'] if r['kind'] == 'neural')
        lr_cost = max(r['seconds'] for r in pilot['timings'] if r['kind'] == 'LR')

        def estimate(nneural,nlinear):
            return 1.5*(nneural*nn_cost+nlinear*lr_cost)+3600.

        clock.admit(estimate(4160,1240),'budget-admission')
        contract = c.put(home/'contract.json',dict(passed=True,experiment='ProxyTracer-B1-A',
            plan=c.desc(c.PLAN),pilot=pilot_ref,readiness=readiness_ref,
            inherited_seconds=inherited,hard_seconds=hard,forecast_seconds=forecast,reserve_seconds=c.RESERVE,
            roles=list(book['scopes']),representations=list(REP_ARMS),arms=REP_ARMS,recipes=c.RECIPES,
            LR_lambdas=c.LR_LAMBDAS,selection_seed=c.SELECT_SEED,final_seeds=c.FINAL_SEEDS,
            execution='graph',concurrency=1,test_pre_allowed=False,
            test_post_allowed='after all680 models',labels_allowed='after all32640 predictions'))
        source = run.freeze(home)
        from eval.pcst_connection_crps_audit.runtime import numeric_runtime
        torch,runtime = numeric_runtime()
        c.require(runtime == pilot['runtime'], 'same accepted CUDA and dependency versions')
        from . import trainer, linear
        from eval.proxytracer_stage2.run import GPU
        gpu = GPU();gpu.thread.start()
        readers,cache,timings = {},{},[]
        nn_seen,lr_seen = {e['uid'] for e in nn},{e['uid'] for e in lr}
        stage = 'inner-neural'
        for rid,scope in book['scopes'].items():
            for inner in scope['inner_repeats']:
                for rep,arms in REP_ARMS.items():
                    ds = run.dataset(book,rid,inner,rep,readers,cache,torch)
                    for arm in arms:
                        for recipe in c.RECIPES:
                            uid=f'{rid}-inner{inner}-{rep}-{arm}-{recipe["id"]}'
                            if uid in nn_seen:
                                continue
                            j=run.job(ds,arm,recipe,uid)
                            before=time.perf_counter()
                            result,=trainer.fit_jobs([j],execution='graph',guard=c.guard)
                            seconds=time.perf_counter()-before
                            context=dict(role_id=rid,inner_repeat=inner,representation=rep,arm=arm,
                                         recipe_id=recipe['id'],seed=c.SELECT_SEED)
                            nn.append(run.save_nn(home,j,result,ds,context,torch));nn_seen.add(uid)
                            nn_cost=max(nn_cost,seconds)
                            timings.append(dict(kind='neural-inner',rows=len(ds['xpost']),dimensions=ds['xpost'].shape[1],
                                                classes=len(scope['classes']),seconds=seconds))
                            clock.admit(estimate(4200-len(nn),1280-len(lr)),stage,completed=len(nn),total=3600)
            c.put(home/'neural-progress.json',dict(passed=True,endpoints=nn),replace=True)
        c.require(len(nn) == 3600, 'complete neural inner matrix')
        stage='inner-LR'
        for rid,scope in book['scopes'].items():
            for inner in scope['inner_repeats']:
                for rep in REP_ARMS:
                    ds=run.dataset(book,rid,inner,rep,readers,cache,torch)
                    z=linear.standardize(ds['post']['x_post'],ds['mu'],ds['scale'])
                    for i,regularization in enumerate(c.LR_LAMBDAS):
                        uid=f'{rid}-inner{inner}-{rep}-Post-LR-L{i}'
                        if uid in lr_seen:
                            continue
                        before=time.perf_counter()
                        state,audit=linear.fit(z,ds['post']['y'],ds['post']['mass'],len(scope['classes']),regularization)
                        seconds=time.perf_counter()-before
                        context=dict(role_id=rid,inner_repeat=inner,representation=rep,arm='Post-LR',
                                     lambda_x=regularization,recipe_id=f'L{i}')
                        lr.append(run.save_lr(home,uid,state,audit,ds,context,torch));lr_seen.add(uid)
                        lr_cost=max(lr_cost,seconds)
                        timings.append(dict(kind='LR-inner',rows=len(z),dimensions=z.shape[1],
                                            classes=len(scope['classes']),seconds=seconds))
                        clock.admit(estimate(600,1280-len(lr)),stage,completed=len(lr),total=1200)
            c.put(home/'linear-progress.json',dict(passed=True,endpoints=lr),replace=True)
        inner_seal=c.put(home/'inner-complete.json',dict(passed=True,neural=nn,linear=lr,pilot=pilot_ref,
                                                      reused_neural=40,reused_linear=40))
        stage='selection'
        selected=choose_all(book,nn,lr)
        selected['inner']=inner_seal
        selection=c.put(home/'selection-complete.json',selected)
        stage='final-neural'
        for choice in selected['neural']:
            rid,rep,arm=choice['role_id'],choice['representation'],choice['arm']
            ds=run.dataset(book,rid,None,rep,readers,cache,torch)
            for seed in c.FINAL_SEEDS:
                uid=f'{rid}-final-{rep}-{arm}-{seed}'
                j=run.job(ds,arm,choice,uid,seed)
                before=time.perf_counter()
                result,=trainer.fit_jobs([j],execution='graph',guard=c.guard,stop_at=choice['step'])
                seconds=time.perf_counter()-before
                updates=result['audit']['CE_updates']+result['audit']['SSL_updates']
                model=run.write_tensor(home/'models'/(uid+'.pt'),dict(inference=result['state'],mu=ds['mu'],scale=ds['scale']),torch)
                context=dict(role_id=rid,representation=rep,arm=arm,seed=seed,
                             recipe_id=choice['recipe_id'],step=choice['step'],updates=updates)
                teacher=None
                if arm != 'Post-SUP':
                    auxiliary=dict(state=result['pretrain_state'],auxiliary_source='pre' if arm in c.ARMS[2:] else 'post')
                    if arm in c.ARMS[2:]:
                        auxiliary.update(mu=ds['pre_mu'],scale=ds['pre_scale'])
                    teacher=run.write_tensor(home/'pretraining'/(uid+'.pt'),auxiliary,torch)
                metadata=c.put(home/'models'/(uid+'.json'),dict(passed=True,context=context,model=model,
                    train_ids=ds['post']['train_ids'],classes=ds['post']['classes'],representation=rep,
                    selection_choice=choice,audit=result['audit'],pretraining_asset=teacher,pure_post_inference=True))
                final.append(dict(uid=uid,**context,model=model,metadata=metadata))
                nn_cost=max(nn_cost,seconds)
                timings.append(dict(kind='neural-final',rows=len(ds['xpost']),dimensions=ds['xpost'].shape[1],
                                    classes=len(ds['post']['classes']),seconds=seconds))
                clock.admit(estimate(600-len(final),80),stage,completed=len(final),total=600)
        stage='final-LR'
        for choice in selected['linear']:
            rid,rep=choice['role_id'],choice['representation']
            ds=run.dataset(book,rid,None,rep,readers,cache,torch)
            z=linear.standardize(ds['post']['x_post'],ds['mu'],ds['scale'])
            before=time.perf_counter()
            state,audit=linear.fit(z,ds['post']['y'],ds['post']['mass'],len(ds['post']['classes']),choice['lambda_x'])
            seconds=time.perf_counter()-before
            uid=f'{rid}-final-{rep}-Post-LR'
            model=run.write_tensor(home/'models'/(uid+'.pt'),dict(state=state,mu=ds['mu'],scale=ds['scale']),torch)
            context=dict(role_id=rid,representation=rep,arm='Post-LR',seed=None,
                         recipe_id=choice['recipe_id'],lambda_x=choice['lambda_x'],step=0,updates=0)
            metadata=c.put(home/'models'/(uid+'.json'),dict(passed=True,context=context,model=model,
                train_ids=ds['post']['train_ids'],classes=ds['post']['classes'],representation=rep,
                selection_choice=choice,audit=audit,pure_post_inference=True))
            final.append(dict(uid=uid,**context,model=model,metadata=metadata))
            lr_cost=max(lr_cost,seconds)
            timings.append(dict(kind='LR-final',rows=len(z),dimensions=z.shape[1],classes=len(ds['post']['classes']),seconds=seconds))
            clock.admit(estimate(0,680-len(final)),stage,completed=len(final),total=680)
        c.require(len(final) == 680 and {(e['role_id'],e['representation'],e['arm'],e['seed']) for e in final}
                  == _expected_final(book), 'all680 complete final model endpoints')
        for ref in c.read(source):
            c.checked(ref['live'],'unchanged full source before test')
            c.checked(ref['archived'],'archived full source before test')
        audit=_training_audit(book)
        model_seal=c.put(home/'models-complete.json',dict(passed=True,stage='B1-A-all-models-complete',
            endpoints=final,selection=selection,contract=contract,source=source,training_access=audit,
            all_test_post_reads=0,all_test_label_reads=0))
        stage='frozen-evaluation'
        clock.progress(stage,models=680)
        from . import full_score
        evaluation=full_score.evaluate(home,book,final,model_seal)
        stage='closeout';clock.closing=True
        telemetry=gpu.finish(torch);gpu=None
        access=c.put(home/'access-log.json',dict(events=c._events))
        complete=c.put(home/'complete.json',dict(passed=True,experiment='ProxyTracer-B1-A',stage='full-complete',
            pilot=pilot_ref,readiness=readiness_ref,source=source,contract=contract,selection=selection,
            inner=inner_seal,models=model_seal,evaluation=evaluation,neural_inner=3600,linear_inner=1200,
            final_neural=600,final_linear=80,prediction_rows=32640,training_access=audit,access=access,
            timings=timings,gpu=telemetry,runtime=runtime,activity_seconds=clock.activity(),
            hard_seconds=hard,forecast_seconds=forecast,test_pre_reads=0,validation_pre_reads=0))
        clock.progress('complete',complete=complete)
        print(complete,flush=True)
    except BaseException as exc:
        if clock is not None:
            clock.closing=True
        if gpu is not None:
            gpu.finish(torch)
        c.first.put(home/'stop.json',dict(passed=False,stage=stage,error=str(exc),error_type=type(exc).__name__,
            trace=traceback.format_exc(),activity_seconds=None if clock is None else clock.activity()))
        c.first.put(home/'partial-endpoints.json',dict(neural_inner=nn,linear_inner=lr,final=final))
        c.first.put(home/'stop-access-log.json',dict(events=c._events))
        if clock is not None:
            clock.progress('stopped',failed_stage=stage,error=str(exc))
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt',type=int,required=True,choices=range(1,100))
    parser.add_argument('--pilot-sha',required=True)
    parser.add_argument('--readiness-path',required=True)
    parser.add_argument('--readiness-sha',required=True)
    parser.add_argument('--hard-hours',type=float,required=True)
    parser.add_argument('--forecast-hours',type=float,required=True)
    args=parser.parse_args()
    path=Path(args.readiness_path).absolute()
    c.require(path.is_relative_to(c.OUT),'own authenticated readiness namespace')
    execute(c.OUT/'full'/f'a{args.attempt:02d}',
        dict(path=(c.HOME/'complete.json').relative_to(c.ROOT).as_posix(),sha256=args.pilot_sha),
        dict(path=path.relative_to(c.ROOT).as_posix(),sha256=args.readiness_sha),args.hard_hours*3600,args.forecast_hours*3600)


if __name__ == '__main__':
    main()
