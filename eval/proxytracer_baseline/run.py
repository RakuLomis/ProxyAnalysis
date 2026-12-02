"""B1-A fixed, budgeted engineering and statistical pilot; no outer scoring."""

from collections import defaultdict
from io import BytesIO
from pathlib import Path
import time
import traceback

from . import common as c


def freeze(home):
    sources = sorted((c.ROOT/'eval/proxytracer_baseline').glob('*.py'))
    sources += [c.ROOT/p for p in ('eval/proxytracer_stage1/run.py', 'eval/proxytracer_stage1/splits.py',
                'eval/proxytracer_stage1/post_data.py', 'eval/pcst_connection_crps_audit/runtime.py')]
    rows = []
    for path in sources:
        target = home/'source-snapshot'/path.relative_to(c.ROOT)
        c.first.atomic(target, path.read_bytes())
        rows.append(dict(live=c.desc(path), archived=c.desc(target)))
    return c.put(home/'source.json', rows)


def dataset(book, rid, inner, rep, readers, cache, torch):
    from . import data, linear
    key = rid, inner, rep
    if key in cache:
        return cache[key]
    if not readers:
        readers.update(post=data.Reader(book, arm='Post-PT'), pair=data.Reader(book, arm='ProxyTracer-P'))
    post = readers['post'].prepare(rid, inner, rep)
    mu, scale = linear.fit_scaler(post['x_post'])
    result = dict(post=post, mu=mu, scale=scale,
                  xpost=linear.standardize(post['x_post'], mu, scale).float(), representation=rep)
    if rep == 'STAT178':
        pair = readers['pair'].prepare(rid, inner, rep, require_pre=True)
        c.require(pair['train_ids'] == post['train_ids'] and torch.equal(pair['x_post'], post['x_post']),
                  'identical paired and pure-post training resource')
        pmu, pscale = linear.fit_scaler(pair['pre'])
        result.update(xpre=linear.standardize(pair['pre'], pmu, pscale).float(), pre_mu=pmu, pre_scale=pscale)
    cache[key] = result
    return result


def job(ds, arm, recipe, uid, seed=c.SELECT_SEED):
    import torch
    post = ds['post']
    return dict(uid=uid, xpost=ds['xpost'], xaux=ds['xpre'] if arm in c.ARMS[2:] else ds['xpost'],
        y=post['y'], mass=post['mass'].float(), pre_mass=post['pretrain_mass'].float(),
        content_codes=post['content_codes'], donor_index=post['donor_index'] if arm == 'ProxyTracer-G'
        else torch.arange(len(post['y']), device=post['y'].device),
        classes=len(post['classes']), arm=arm, seed=seed, lr=recipe['lr'], gamma=recipe['gamma'])


def buckets(jobs, size):
    grouped = defaultdict(list)
    for j in jobs:
        grouped[(len(j['xpost']), j['xpost'].shape[1], j['classes'])].append(j)
    for _, group in sorted(grouped.items()):
        for start in range(0, len(group), size):
            yield group[start:start+size]


def write_tensor(path, value, torch):
    data = BytesIO()
    torch.save(value, data)
    c.first.atomic(path, data.getvalue())
    return c.desc(path)


def validation(ds, state, predict, torch):
    from . import linear, selection
    pack = ds['post']
    z = linear.standardize(pack['val_post'], ds['mu'], ds['scale'])
    with torch.inference_mode():
        logits = predict(state, z).double()
        probabilities = logits.softmax(-1)
    rows = [dict(session_id=sid, inner_repeat=pack['inner_repeat'], logits=a, probabilities=b)
            for sid, a, b in zip(pack['val_ids'], logits.tolist(), probabilities.tolist(), strict=True)]
    measured = selection.metrics(probabilities.tolist(), pack['val_y'].tolist(), len(pack['classes']),
                                 pack['val_mass'].tolist(), logits.tolist())
    return rows, measured


def save_nn(home, j, result, ds, context, torch):
    from . import network
    value = dict(snapshots=result['snapshots'], mu=ds['mu'], scale=ds['scale'])
    model = write_tensor(home/'models'/(j['uid']+'.pt'), value, torch)
    states = {}
    for step, state in result['snapshots'].items():
        rows, metric = validation(ds, state, lambda s,z: network.predict(s, z.float()), torch)
        states[str(step)] = dict(rows=rows, metrics=metric, audit=result['snapshot_audits'][step])
    teacher = None
    if result.get('pretrain_state') is not None and j['arm'] != 'Post-SUP':
        aux = dict(state=result['pretrain_state'], auxiliary_source='pre' if j['arm'] in c.ARMS[2:] else 'post')
        if j['arm'] in c.ARMS[2:]:
            aux.update(mu=ds['pre_mu'], scale=ds['pre_scale'])
        teacher = write_tensor(home/'pretraining'/(j['uid']+'.pt'), aux, torch)
    meta = dict(passed=True, context=context, model=model, train_ids=ds['post']['train_ids'],
        validation_ids=ds['post']['val_ids'], classes=ds['post']['classes'], representation=ds['representation'],
        audit=result['audit'], snapshots=states, pretraining_asset=teacher, pure_post_inference=True)
    metadata = c.put(home/'models'/(j['uid']+'.json'), meta)
    return dict(uid=j['uid'], **context, model=model, metadata=metadata)


def save_lr(home, uid, state, audit, ds, context, torch):
    from . import linear
    model = write_tensor(home/'models'/(uid+'.pt'), dict(state=state, mu=ds['mu'], scale=ds['scale']), torch)
    rows, metric = validation(ds, state, linear.predict, torch)
    metadata = c.put(home/'models'/(uid+'.json'), dict(passed=True, context=context, model=model,
        train_ids=ds['post']['train_ids'], validation_ids=ds['post']['val_ids'], audit=audit,
        validation_rows=rows, validation_metrics=metric, classes=ds['post']['classes'],
        representation=ds['representation'], pure_post_inference=True))
    return dict(uid=uid, **context, model=model, metadata=metadata)


def replay(left, right, fixture, torch):
    from . import network
    parameter = 0.
    logit = 0.
    accepted = set(left['snapshots']) == set(right['snapshots'])
    for step in left['snapshots']:
        a, b = left['snapshots'][step], right['snapshots'][step]
        parameter = max(parameter, max(float((a[k]-b[k]).abs().max()) for k in a))
        x, y = network.predict(a, fixture['xpost']), network.predict(b, fixture['xpost'])
        logit = max(logit, float((x-y).abs().max()))
        accepted = accepted and bool(torch.allclose(x, y, atol=1e-4, rtol=1e-4))
    return dict(passed=accepted and parameter <= 5e-5, parameters_max_abs=parameter, logits_max_abs=logit)


def profile(torch):
    from . import trainer
    from .tests_training import make_fixture
    records, bases = [], []
    jobs = [make_fixture(60, 178, 30, arm, c.RECIPES[0], c.SELECT_SEED) for arm in c.ARMS]
    for j in jobs:
        c.guard()
        begin = time.perf_counter()
        a, = trainer.fit_jobs([j], execution='eager', guard=c.guard)
        seconds = time.perf_counter()-begin
        begin = time.perf_counter()
        b, = trainer.fit_jobs([j], execution='graph', guard=c.guard)
        graph_seconds = time.perf_counter()-begin
        check = replay(a,b,j,torch)
        c.require(check['passed'], 'full production scalar Graph/eager replay')
        bases.append(b)
        records.append(dict(arm=j['arm'], rows=60, dimensions=178, classes=30, concurrency=1,
                            eager_seconds=seconds, seconds=graph_seconds, **check))
    selected, batch_records = 1, []
    try:
        begin = time.perf_counter()
        combined = trainer.fit_jobs(jobs, execution='graph', guard=c.guard)
        seconds = time.perf_counter()-begin
        checks = [replay(a,b,j,torch) for a,b,j in zip(bases,combined,jobs,strict=True)]
        passed = all(r['passed'] for r in checks)
        batch_records.append(dict(concurrency=4, passed=passed, seconds=seconds, checks=checks))
        if passed and seconds/4 < max(r['seconds'] for r in records):
            selected = 4
    except RuntimeError as exc:
        batch_records.append(dict(concurrency=4, passed=False, error=str(exc)))
    # Actual dataset sizes and both output dimensions, with original trajectory gates.
    for n,d,k,arm in ((90,178,5,'ProxyTracer-P'),(240,178,30,'Post-PT'),(360,178,5,'Post-SUP'),
                      (60,6,30,'Post-SUP'),(90,6,5,'Post-SUP'),(240,6,5,'Post-SUP'),(360,6,30,'Post-SUP')):
        j = make_fixture(n,d,k,arm,c.RECIPES[0],c.SELECT_SEED)
        begin = time.perf_counter()
        a, = trainer.fit_jobs([j], execution='eager', guard=c.guard)
        begin_graph = time.perf_counter()
        b, = trainer.fit_jobs([j], execution='graph', guard=c.guard)
        check = replay(a,b,j,torch)
        c.require(check['passed'], 'full shape scalar replay')
        records.append(dict(arm=arm,rows=n,dimensions=d,classes=k,concurrency=1,
            seconds=time.perf_counter()-begin_graph,combined_replay_seconds=time.perf_counter()-begin,**check))
    # Batch4 qualified only at its explicitly tested shape; other shapes retain scalar.
    return dict(passed=True, synthetic_only=True, execution='graph', selected_concurrency=1,
                qualified_batch4_shape=(60,178,30) if selected == 4 else None,
                profile=records, batch_candidates=batch_records, steps_per_phase=1200,
                numerical_tolerances=c.TOLERANCES)


def access_audit(book):
    counts = defaultdict(int)
    for row in c._events:
        if row['operation'] != 'B1_numeric_projection':
            continue
        scope = book['scopes'][row['scope_id']]
        sid = row['session_id']
        c.require(row['scope_id'] in c.PILOT_ROLES and row['inner_repeat'] == 2
                  and sid in scope['train'] and sid not in scope['test'], 'fixed allowed pilot roles')
        repeat = book['by_id'][sid]['repetition']
        if row['purpose'] == 'validation':
            c.require(row['side'] == 'post' and repeat == 2, 'validation only post')
        else:
            c.require(row['purpose'] == 'train' and repeat != 2, 'allowed inner train')
        if row['side'] == 'pre':
            c.require(row['arm'] in c.ARMS[2:], 'pre only paired capability')
        counts[row['side']+'_'+row['purpose']] += 1
    return dict(passed=True, reads=dict(counts), outer_test_numeric_reads=0, validation_pre_reads=0)


def main():
    clock = c.Clock()
    stage, gpu, torch = 'P1-runtime', None, None
    try:
        p0 = c.read(c.HOME/'P0-complete.json')
        c.checked(p0['proof']['plan'], 'unchanged B1 contract')
        book = c.read(p0['inventory'])
        from eval.pcst_connection_crps_audit.runtime import numeric_runtime
        torch, runtime = numeric_runtime()
        from . import features, linear, trainer, network
        from .tests_features import run as feature_checks
        from .tests_training import run as training_checks
        from .tests_selection import run as selection_checks
        from eval.proxytracer_stage2.run import GPU
        gpu = GPU(); gpu.thread.start()
        stage = 'P1-synthetic'
        clock.progress(stage)
        synthetics = dict(features=feature_checks(), training=training_checks(), selection=selection_checks(),
                          linear=c.read(c.HOME/'linear-engineering.json'))
        c.require(all(v['passed'] for v in synthetics.values()), 'all independent synthetic tests')
        stage = 'P1-production-replay'
        clock.progress(stage)
        numerical = profile(torch)
        feature_schema = c.put(c.HOME/'feature-schema.json', dict(fields=features.schema(),
            sha256=features.SCHEMA_SHA256, derived_statistics='own implementation, no Wireshark aggregate'))
        source = freeze(c.HOME)
        p1 = c.put(c.HOME/'P1-complete.json', dict(passed=True, stage='P1-complete', runtime=runtime,
            synthetic=synthetics, numerical=numerical, source=source, schema=feature_schema,
            activity_seconds=clock.activity(), outer_test_reads=0))
        stage = 'P2-materials'
        clock.progress(stage)
        readers, cache, jobs, contexts = {}, {}, [], {}
        for rid in c.PILOT_ROLES:
            for rep in ('STAT178','W6-log'):
                ds = dataset(book,rid,2,rep,readers,cache,torch)
                for arm in c.ARMS if rep == 'STAT178' else ('Post-SUP',):
                    for recipe in (c.RECIPES[0],c.RECIPES[5]):
                        uid = f'{rid}-inner2-{rep}-{arm}-{recipe["id"]}'
                        jobs.append(job(ds,arm,recipe,uid))
                        contexts[uid] = dict(role_id=rid,inner_repeat=2,representation=rep,arm=arm,
                                             recipe_id=recipe['id'],seed=c.SELECT_SEED)
        c.require(len(jobs) == 40, 'fixed forty actual inner neural candidates')
        nn, lr, timings = [], [], []
        stage = 'P2-neural'
        for group in buckets(jobs,1):
            c.guard()
            begin = time.perf_counter()
            results = trainer.fit_jobs(group,execution='graph',guard=c.guard)
            seconds = time.perf_counter()-begin
            for j,result in zip(group,results,strict=True):
                ctx = contexts[j['uid']]
                ds = cache[ctx['role_id'],2,ctx['representation']]
                nn.append(save_nn(c.HOME,j,result,ds,ctx,torch))
            timings.append(dict(kind='neural',n=len(group),rows=len(group[0]['xpost']),
                dimensions=group[0]['xpost'].shape[1],classes=group[0]['classes'],seconds=seconds))
            c.put(c.HOME/'neural-progress.json',dict(passed=True,endpoints=nn),replace=True)
            clock.progress(stage,completed=len(nn),total=40)
        stage = 'P2-LR'
        for rid in c.PILOT_ROLES:
            for rep in ('STAT178','W6-log'):
                ds = cache[rid,2,rep]
                z = linear.standardize(ds['post']['x_post'],ds['mu'],ds['scale'])
                for idx,regularization in enumerate(c.LR_LAMBDAS):
                    c.guard()
                    begin = time.perf_counter()
                    state,audit = linear.fit(z,ds['post']['y'],ds['post']['mass'],
                                            len(ds['post']['classes']),regularization)
                    ctx = dict(role_id=rid,inner_repeat=2,representation=rep,arm='Post-LR',
                               lambda_x=regularization,recipe_id=f'L{idx}')
                    uid = f'{rid}-inner2-{rep}-Post-LR-L{idx}'
                    lr.append(save_lr(c.HOME,uid,state,audit,ds,ctx,torch))
                    timings.append(dict(kind='LR',rows=len(z),dimensions=z.shape[1],
                        classes=len(ds['post']['classes']),regularization=regularization,
                        seconds=time.perf_counter()-begin))
                    c.put(c.HOME/'linear-progress.json',dict(passed=True,endpoints=lr),replace=True)
                    clock.progress(stage,completed=len(lr),total=40)
        c.require(len(nn) == len(lr) == 40, 'exact fixed actual pilot endpoint matrix')
        for ref in c.read(source):
            c.checked(ref['live'], 'immutable numerical source during actual pilot')
            c.checked(ref['archived'], 'matching numerical source snapshot')
        stage = 'P2-closeout'; clock.closing = True
        audit = access_audit(book)
        telemetry = gpu.finish(torch); gpu = None
        access = c.put(c.HOME/'access-log.json',dict(events=c._events))
        costs = defaultdict(list)
        for row in timings:
            costs[row['kind'],row['dimensions'],row['classes']].append(row['seconds']/row.get('n',1))
        # Remaining neural physical fits: 4200-40; LR:1280-40. Eachbucket upper tail + safetyfactor.
        nn_cost = max(max(v) for k,v in costs.items() if k[0]=='neural')
        lr_cost = max(max(v) for k,v in costs.items() if k[0]=='LR')
        remaining = 1.5*(4160*nn_cost+1240*lr_cost)+3600
        result = dict(passed=True,experiment='ProxyTracer-B1-A',stage='P2-complete',P0=c.desc(c.HOME/'P0-complete.json'),
            P1=p1,source=source,feature_schema=feature_schema,neural_endpoints=nn,linear_endpoints=lr,
            neural_candidates=40,linear_candidates=40,outer_test_scoring=0,outer_test_pre_reads=0,
            validation_pre_reads=0,access=access,access_check=audit,gpu=telemetry,runtime=runtime,
            timings=timings,activity_seconds=clock.activity(),estimated_remaining_seconds=remaining,
            estimated_cumulative_seconds=clock.activity()+remaining,
            forecast_basis='all remaining fits at observed maximum kindcost, factor1.5 plus3600seconds IO/scoring',
            full_budget_confirmed=False)
        complete = c.put(c.HOME/'complete.json',result)
        clock.progress('P2-complete',complete=complete)
        print(complete,flush=True)
    except BaseException as exc:
        clock.closing = True
        if gpu is not None:
            gpu.finish(torch)
        c.first.put(c.HOME/'stop.json',dict(passed=False,stage=stage,error=str(exc),
            error_type=type(exc).__name__,trace=traceback.format_exc(),activity_seconds=clock.activity()))
        c.first.put(c.HOME/'stop-access-log.json',dict(events=c._events))
        clock.progress('stopped',failed_stage=stage,error=str(exc))
        raise


if __name__ == '__main__':
    main()
