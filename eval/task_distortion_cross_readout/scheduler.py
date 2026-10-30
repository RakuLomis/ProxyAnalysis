"""TD1 bounded dispatch and exactly registered 96N/96LR numerical replays."""
from common import *
from concurrent.futures import ThreadPoolExecutor
from train import fit_jobs, slot_fingerprint, lr_fingerprint
from models import KEYS, forward
from linear import fit_linear, audit_replay


def _checkpoint_compatible(path, job):
    info = read(path.with_suffix('.json'))
    require(info.get('id') == str(job['id']) and int(info.get('seed', -1)) == int(job['seed']) and
            info.get('recipe') == job['recipe'] and info.get('steps') == 2000,
            'TD1 existing nonlinear endpoint identity changed')
    require(info.get('training_fingerprint') == slot_fingerprint(job['slot']),
            'TD1 existing nonlinear endpoint training changed')
    require(info.get('initial_lr_sha256') == lr_fingerprint(job['init_model']),
            'TD1 existing nonlinear endpoint own-LR initialization changed')
    require(info.get('accepted') is True, 'TD1 existing nonlinear endpoint not accepted')
    return artifact(path)


def dispatch_jobs(jobs, backend='streams', cuda_graph=True, progress_callback=None):
    """Stable lr/shape buckets; all jobs already carry train-only tensors."""
    guard()
    jobs = list(jobs)
    require(len({str(j['id']) for j in jobs}) == len(jobs), 'TD1 repeated dispatch job ID')
    buckets, existing = {}, []
    for job in jobs:
        path = Path(job['path'])
        if path.exists():
            model = _checkpoint_compatible(path, job)
            existing.append(dict(id=str(job['id']), path=str(path), reused=True,
                                 parameters_sha256=model['parameters_sha256']))
        else:
            key = (float(job['recipe']['lr']), tuple(job['slot']['x'].shape))
            buckets.setdefault(key, []).append(job)
    output = list(existing)
    for key in sorted(buckets):
        values = buckets[key]
        for start in range(0, len(values), 32):
            guard()
            result = fit_jobs(values[start:start+32], backend=backend, cuda_graph=cuda_graph,
                              progress_callback=progress_callback)
            output.extend(dict(id=r['id'], path=r['path'], reused=False,
                               parameters_sha256=r['model']['parameters_sha256'], audit=r['audit'])
                          for r in result['results'])
            progress('TD1_N_batch', models=len(result['results']), seconds=result['seconds'],
                     model_updates=result['model_updates'], backend=backend, cuda_graph=cuda_graph)
    return output


def fit_linear_cases(cases, concurrency=1, on_result=None):
    """Independent NR2 fits; only scheduling changes between 1/8/32 replays."""
    require(concurrency in (1, 8, 32), 'TD1 registered LR concurrency')
    guard()
    start = time.perf_counter()
    if concurrency == 1:
        results = []
        for c in cases:
            value = fit_linear(c['slot'], c['t'], dict(c.get('context', {}), id=str(c['id'])))
            if on_result is not None:
                on_result(c, *value)
            results.append(value)
    else:
        active = min(8, concurrency)
        streams = [torch.cuda.Stream() for _ in range(active)]
        def run(i, c):
            try:
                guard()
                stream = streams[i % active]
                with torch.cuda.stream(stream):
                    stream.wait_stream(torch.cuda.default_stream())
                    value = fit_linear(c['slot'], c['t'], dict(c.get('context', {}), id=str(c['id'])))
                    stream.synchronize()
                if on_result is not None:
                    on_result(c, *value)
                return value
            except BaseException:
                STOP.set()
                raise
        # At most eight streams, with one stateful solver per active stream.
        # "concurrency=32" is the registered worker ceiling, not a claim that
        # 32 line-search state machines run simultaneously on eight streams.
        results = []
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            for left in range(0, len(cases), active):
                guard()
                futures = [executor.submit(run, i, c) for i, c in enumerate(cases[left:left+active])]
                results.extend(f.result() for f in futures)
    torch.cuda.synchronize()
    guard()
    return dict(results=results, seconds=time.perf_counter()-start, concurrency=concurrency,
                active_streams=0 if concurrency == 1 else min(8, concurrency),
                simultaneous_fits=min(8, concurrency),
                fits=len(cases))


def train_initializers(cases, concurrency):
    """Persist each newly accepted scientific LR once, including before failures.

    Main passes only missing B/C-selection LR paths.  This does not add fits to
    the registered 840: it replaces cached_lr's serial creation, and cached_lr
    subsequently only loads these immutable, fingerprint-compatible artifacts.
    """
    cases = list(cases)
    require(len({str(c['path']) for c in cases}) == len(cases), 'Repeated initializer path')
    for c in cases:
        require(not Path(c['path']).exists(), 'Existing initializer must be verified/reused, not fitted again')
    completed = []
    lock = threading.Lock()
    def persist(case, model, log):
        guard()
        signature = case.get('training_fingerprint') or slot_fingerprint(case['slot'])
        require(log['accepted'] is True, 'Only accepted LR initializers may seal')
        context = dict(case.get('context', {}))
        put(Path(case['path']), model, training_fingerprint=signature, t=float(case['t']), optimizer=log, **context)
        with lock:
            completed.append(str(case['path']))
    if not cases:
        return dict(fits=0, paths=[], seconds=0., concurrency=concurrency)
    result = fit_linear_cases(cases, concurrency=concurrency, on_result=persist)
    require(len(completed) == len(cases), 'LR initializer persist count')
    return dict(fits=len(cases), paths=sorted(completed), seconds=result['seconds'],
                concurrency=concurrency, active_streams=result['active_streams'],
                simultaneous_fits=result['simultaneous_fits'])


def _difference(a, b, name):
    require(a.shape == b.shape and a.dtype == b.dtype, 'TD1 engineering tensor schema '+name)
    maximum = float((a-b).abs().max())
    threshold = 1e-10*(1+float(a.abs().max()))
    require(maximum <= threshold, 'TD1 engineering same-scale 1e-10 '+name)
    return dict(name=name, maximum_error=maximum, allowed_error=threshold, passed=True)


def _compare_n(reference, candidate, jobs):
    rows = []
    require(set(reference['prefixes']) == set(candidate['prefixes']), 'TD1 engineering prefix membership')
    for prefix in sorted(reference['prefixes']):
        a, b = reference['prefixes'][prefix], candidate['prefixes'][prefix]
        require(a['steps'] == b['steps'] == prefix, 'TD1 engineering optimizer age')
        for i, job in enumerate(jobs):
            for key in KEYS:
                rows.append(dict(prefix=prefix, case=str(job['id']),
                    **_difference(a['parameters'][i][key], b['parameters'][i][key], key)))
                for moment in ('step', 'exp_avg', 'exp_avg_sq'):
                    rows.append(dict(prefix=prefix, case=str(job['id']),
                        **_difference(a['adam'][i][key][moment], b['adam'][i][key][moment], key+'.'+moment)))
            _difference(a['clip_count'][i:i+1], b['clip_count'][i:i+1], 'clip_counter')
            with torch.no_grad():
                za, zb = forward(job['slot']['x'], a['parameters'][i]), forward(job['slot']['x'], b['parameters'][i])
                rows.append(dict(prefix=prefix, case=str(job['id']), **_difference(za, zb, 'logits')))
                probability_error = float((za.softmax(1)-zb.softmax(1)).abs().max())
                require(probability_error <= 1e-10, 'TD1 engineering probabilities')
    for i in range(len(jobs)):
        aa = reference['results'][i]['audit']['trace']
        bb = candidate['results'][i]['audit']['trace']
        require(len(aa) == len(bb), 'TD1 engineering trace length')
        for a, b in zip(aa, bb):
            for key in ('objective', 'CE', 'L2'):
                require(abs(a[key]-b[key]) <= 1e-10*(1+abs(a[key])), 'TD1 engineering '+key)
    return rows


def numerical_qualification(n_cases, lr_cases, outdir):
    """Main supplies 32 registered training-only cases in each family.

    No case builder or data reader is hidden here. Exactly three full numerical
    paths per 32 cases => 96 N plus 96 LR fits, all engineering-only.
    """
    guard()
    n_cases, lr_cases = list(n_cases), list(lr_cases)
    require(len(n_cases) == len(lr_cases) == 32, 'TD1 engineering 32+32 fixed cases')
    require(len({float(j['recipe']['lr']) for j in n_cases}) == 1,
            'TD1 32-model engineering cases must share a learning-rate bucket')
    require(not Path(outdir, 'complete.json').exists(), 'TD1 engineering record immutable')
    started = time.perf_counter()
    values = {}
    for name, backend, graph in [('serial-eager', 'serial', False),
                                 ('streams-eager', 'streams', False), ('streams-graph', 'streams', True)]:
        guard()
        values[name] = fit_jobs(n_cases, backend=backend, cuda_graph=graph,
                               steps=2000, save_models=False, retain_prefixes=True)
        write(Path(outdir)/(name+'-timing.json'), dict(passed=True, fits=32,
            seconds=values[name]['seconds'], model_updates=64000,
            models_per_second=32/values[name]['seconds'], scientific_models=0))
    comparisons = []
    for name in ('streams-eager', 'streams-graph'):
        comparisons.extend(dict(backend=name, **r) for r in _compare_n(values['serial-eager'], values[name], n_cases))
    write(Path(outdir)/'N-prefix-replay.json', dict(passed=True, rows=comparisons,
        physical_engineering_fits=96, model_updates=192000, scientific_models=0))
    # Large NN inputs/snapshots are not needed while fitting Hessian-based LR.
    n_timing = {k: v['seconds'] for k, v in values.items()}
    del values
    lr_results = {}
    for concurrency in (1, 8, 32):
        lr_results[concurrency] = fit_linear_cases(lr_cases, concurrency)
    linear_rows = []
    for concurrency in (8, 32):
        for i, case in enumerate(lr_cases):
            reference, rlog = lr_results[1]['results'][i]
            candidate, log = lr_results[concurrency]['results'][i]
            for key in ('weight', 'bias', 'mu', 'scale'):
                # LR numerical replay remains an absolute 1e-10 gate.
                error = float((reference[key]-candidate[key]).abs().max())
                require(error <= 1e-10, 'TD1 LR concurrent numerical replay '+key)
                linear_rows.append(dict(case=str(case['id']), concurrency=concurrency,
                                        field=key, maximum_error=error, allowed_error=1e-10))
            audit_replay(candidate, case['slot'], case['t'])
    write(Path(outdir)/'LR-concurrency-replay.json', dict(passed=True, rows=linear_rows,
        physical_engineering_fits=96, scientific_models=0))
    fastest = min(lr_results, key=lambda k: lr_results[k]['seconds'])
    summary = dict(passed=True, NN_fits=96, LR_fits=96, NN_concurrency=32, CUDA_streams=8,
        NN_graph=True, NN_seconds=n_timing, LR_seconds={str(k):v['seconds'] for k, v in lr_results.items()},
        LR_concurrency=fastest, seconds=time.perf_counter()-started, source_query_reads=0,
        actual_H_reads=0, target_U_reads=0, scientific_endpoints_created=0)
    write(Path(outdir)/'complete.json', summary)
    guard()
    return summary
