"""Synthetic CUDA acceptance and independent-model throughput profiling."""

from io import BytesIO
import json
import os
import subprocess
import sys
from time import perf_counter

import torch

from . import common as c


TOLERANCES = dict(logits_atol=1e-4, logits_rtol=1e-4, parameters_atol=5e-5,
                  gradient_atol=1e-4, gradient_rtol=1e-4)
PROFILE_STEPS = 24
CONCURRENCY = (1, 8, 16, 32)
ROWS = (60, 90, 240, 360)


def fixture(count=1, *, n=60, classes=5, arms=None):
    """Independent synthetic jobs, with two or more visits per canonical URL."""
    from . import network

    c.require(n % 30 == 0 and classes in (5, 30), 'registered synthetic dimensions')
    rng = torch.Generator(device='cuda:0').manual_seed(20261111)
    repeats = n//30
    urls = torch.arange(30, device='cuda:0').repeat_interleave(repeats)
    y = urls if classes == 30 else urls//6
    prototypes = torch.randn((30, 6), device='cuda:0', generator=rng)
    post = prototypes[urls] + .2*torch.randn((n, 6), device='cuda:0', generator=rng)
    pre = post*.7+.1*torch.randn((n, 6), device='cuda:0', generator=rng)
    warm_weight = .03*torch.randn((classes, 6), device='cuda:0', generator=rng)
    warm_bias = torch.zeros(classes, device='cuda:0')
    negative = urls[:, None] != urls[None, :]
    donor = torch.arange(n, device='cuda:0').reshape(30, repeats).roll(-1, dims=1).flatten()
    c.require((donor != torch.arange(n, device='cuda:0')).all() and torch.equal(urls, urls[donor]),
              'synthetic same-URL no-self donor')
    arms = list(c.ARMS if arms is None else arms)
    return [dict(xpost=post.clone(), xaux=(post if arms[i % len(arms)] in ('Post-SUP', 'Post-PT') else pre).clone(),
                 y=y.clone(), mass=post.new_full((n,), 1/n), pre_mass=post.new_full((n,), 1/n),
                 negative=negative.clone(), donor_index=(
                     donor.clone() if arms[i % len(arms)] == 'ProxyTracer-G' else
                     torch.arange(n, device='cuda:0')),
                 warm_weight=warm_weight.clone(), warm_bias=warm_bias.clone(), seed=20261112+i,
                 arm=arms[i % len(arms)], lr=.001, gamma=.0001)
            for i in range(count)]


def _hand_loss():
    from . import network

    q = torch.tensor([[1., .2], [.1, 1.], [-.9, .3], [.6, -.7]], device='cuda:0', requires_grad=True)
    k = torch.tensor([[.8, -.1], [.5, .7], [-.8, .2], [.3, -.6]], device='cuda:0', requires_grad=True)
    ids = torch.tensor([0, 0, 1, 2], device='cuda:0')
    negative = ids[:, None] != ids[None, :]
    mass = q.new_tensor([.1, .2, .3, .4])
    loss = network.contrastive_loss(q, k, negative, mass)
    actual = loss.sum()
    actual_gradients = torch.autograd.grad(actual, (q, k))

    qr = q.detach().double().requires_grad_()
    kr = k.detach().double().requires_grad_()
    scores = (qr/qr.norm(dim=1, keepdim=True)) @ (kr/kr.norm(dim=1, keepdim=True)).T/.2
    terms = []
    for matrix, allowed in ((scores, negative), (scores.T, negative.T)):
        values = []
        for i in range(len(ids)):
            candidates = [i, *[j for j in range(len(ids)) if bool(allowed[i, j])]]
            values.append(torch.logsumexp(matrix[i, candidates], 0)-matrix[i, i])
        terms.append((torch.stack(values)*mass.double()).sum())
    expected = .5*(terms[0]+terms[1])
    expected_gradients = torch.autograd.grad(expected, (qr, kr))
    c.require(torch.allclose(actual.double(), expected, atol=1e-5, rtol=1e-5),
              'independent per-positive contrastive loss and same-URL denominator')
    differences = [float((a.double()-b).abs().max()) for a, b in zip(
        actual_gradients, expected_gradients, strict=True)]
    c.require(all(torch.allclose(a.double(), b, atol=TOLERANCES['gradient_atol'],
                                rtol=TOLERANCES['gradient_rtol'])
                  for a, b in zip(actual_gradients, expected_gradients, strict=True)),
              'independent symmetric contrastive gradients')
    return dict(passed=True, actual=float(actual.detach()), reference=float(expected.detach()),
                loss_error=abs(float(actual.detach())-float(expected.detach())), gradient_errors=differences)


def _clip():
    from . import trainer

    gradient = torch.tensor([[6., 8.], [.006, .008]], device='cuda:0')
    second = torch.zeros_like(gradient)
    clipped, norms = trainer.clip_by_model((gradient, second), limit=5.)
    c.require(torch.allclose(norms, gradient.new_tensor([10., .01]), atol=1e-6, rtol=1e-6)
              and torch.allclose(clipped[0][0], gradient.new_tensor([3., 4.]), atol=1e-6, rtol=1e-6)
              and torch.equal(clipped[0][1], gradient[1]), 'clip norm is per independent model')
    return dict(passed=True, independent_norms=norms.tolist())


def _permutation():
    from . import network

    x = torch.arange(36, device='cuda:0', dtype=torch.float32).reshape(2, 6, 3).requires_grad_()
    donor = torch.tensor([[2, 5, 1, 4, 0, 3], [5, 4, 3, 2, 1, 0]], device='cuda:0')
    weight = torch.arange(36, device='cuda:0', dtype=torch.float32).reshape(2, 6, 3)/10.
    output = network.permute_targets(x, donor, donor.argsort(1))
    grad, = torch.autograd.grad((output*weight).sum(), (x,))
    expected_value, expected_grad = torch.empty_like(x, device='cpu'), torch.empty_like(x, device='cpu')
    cpu_x, cpu_donor, cpu_weight = x.detach().cpu(), donor.cpu(), weight.cpu()
    for batch in range(2):
        for row in range(6):
            target = int(cpu_donor[batch, row])
            expected_value[batch, row] = cpu_x[batch, target]
            expected_grad[batch, target] = cpu_weight[batch, row]
    c.require(torch.equal(output.cpu(), expected_value) and torch.equal(grad.cpu(), expected_grad),
              'target permutation forward and derivative match independent bijection assignments')
    return dict(passed=True, exact_forward=True, exact_gradient=True)


def _ce():
    from . import network

    logits = torch.tensor([[[.2, .9, -.3], [.5, -.2, .4]], [[-.7, .6, 1.1], [.3, .1, -.6]]],
                          device='cuda:0', requires_grad=True)
    y = torch.tensor([[0, 2], [1, 0]], device='cuda:0')
    mass = logits.new_tensor([[.4, .6], [.25, .75]])
    loss = network.supervised_loss(logits, y, mass)
    gradient, = torch.autograd.grad(loss.sum(), (logits,))
    reference = logits.detach().double()
    expected_loss = (mass.double()*(reference.logsumexp(-1)-reference.gather(-1, y[..., None]).squeeze(-1))).sum(-1)
    expected_grad = mass[..., None].double()*(reference.softmax(-1)-torch.nn.functional.one_hot(y, 3))
    c.require(torch.allclose(loss.double(), expected_loss, atol=1e-6, rtol=1e-6)
              and torch.allclose(gradient.double(), expected_grad, atol=1e-6, rtol=1e-6),
              'weighted native CE matches original weighted CE value and analytic gradient')
    return dict(passed=True, loss_error=float((loss.double()-expected_loss).abs().max()),
                gradient_error=float((gradient.double()-expected_grad).abs().max()))


def _state_compare(reference, candidate, x):
    from . import network

    c.require(reference.keys() == candidate.keys(), 'same inference state schema')
    parameter_error = max(float((reference[k]-candidate[k]).abs().max()) for k in reference)
    base = network.predict(reference, x)
    other = network.predict(candidate, x)
    logit_error = float((base-other).abs().max())
    accepted = parameter_error <= TOLERANCES['parameters_atol'] and bool(torch.allclose(
        base, other, atol=TOLERANCES['logits_atol'], rtol=TOLERANCES['logits_rtol']))
    return dict(passed=accepted, parameter_max_error=parameter_error, logits_max_error=logit_error)


def _serialize(result, job):
    from . import network

    stream = BytesIO()
    torch.save(result['state'], stream)
    stream.seek(0)
    restored = torch.load(stream, map_location='cuda:0', weights_only=True)
    state = result['state']
    c.require(state.keys() == restored.keys() and all(torch.equal(v, restored[k]) for k, v in state.items())
              and torch.equal(network.predict(state, job['xpost']), network.predict(restored, job['xpost'])),
              'neural inference state and logits serialize exactly')
    return dict(passed=True, inference_parameters=sum(v.numel() for v in state.values()))


def _graph_probe(n=None, concurrency=None):
    """Child-process-only CUDA capture; a failed capture can poison its context."""
    from . import trainer

    if n is None:
        jobs = fixture(4)
        eager = trainer.fit_jobs(jobs, steps=PROFILE_STEPS, execution='eager')
        graph = trainer.fit_jobs(jobs, steps=PROFILE_STEPS, execution='graph')
        checks = [dict(arm=job['arm'], **_state_compare(left['state'], right['state'], job['xpost']))
                  for job, left, right in zip(jobs, eager, graph, strict=True)]
        return dict(passed=all(r['passed'] for r in checks), available=True, mixed_arm_replay=checks)
    jobs = fixture(concurrency, n=n, classes=30, arms=['ProxyTracer-P'])
    eager = trainer.fit_jobs(jobs[:1], steps=PROFILE_STEPS, execution='eager')[0]
    torch.cuda.synchronize()
    start = perf_counter()
    graph = trainer.fit_jobs(jobs, steps=PROFILE_STEPS, execution='graph')
    torch.cuda.synchronize()
    elapsed = perf_counter()-start
    return dict(n=n, classes=30, concurrency=concurrency, mode='graph', seconds=elapsed,
                pipelines_per_second=concurrency/elapsed,
                **_state_compare(eager['state'], graph[0]['state'], jobs[0]['xpost']))


def _graph_child(*, guard, n=None, concurrency=None):
    guard()
    code = (
        "import json,traceback\n"
        "from eval.pcst_connection_crps_audit.runtime import numeric_runtime\n"
        "numeric_runtime()\n"
        "from eval.proxytracer_stage2 import engineering\n"
        "try:\n"
        f" r=engineering._graph_probe(n={n!r},concurrency={concurrency!r})\n"
        " print(json.dumps(r))\n"
        "except RuntimeError as e:\n"
        " msg=str(e)\n"
        " if ('operation not permitted when stream is capturing' in msg or "
        "'operation failed due to a previous error during capture' in msg):\n"
        "  print(json.dumps(dict(passed=False,available=False,capture_unsupported=True,"
        "error_type=type(e).__name__,reason=msg,traceback=traceback.format_exc())))\n"
        " else: raise\n")
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    result = subprocess.run([sys.executable, '-c', code], cwd=c.ROOT, capture_output=True, text=True,
                            timeout=60, creationflags=flags)
    guard()
    c.require(result.returncode == 0, 'isolated graph synthetic check failed: '+result.stderr[-4000:])
    return json.loads(result.stdout.strip().splitlines()[-1])


def engineering(*, guard=None):
    """Check loss, clip, all four modes and state independence on synthetic jobs."""
    from . import trainer

    guard = guard or c.guard
    guard()
    hand = _hand_loss()
    clip = _clip()
    permutation = _permutation()
    ce = _ce()
    jobs = fixture(4)
    mixed = trainer.fit_jobs(jobs, steps=PROFILE_STEPS, execution='eager', guard=guard)
    c.require(len(mixed) == len(jobs), 'all synthetic arm results present')
    comparisons, serialization = [], []
    for job, batched in zip(jobs, mixed, strict=True):
        guard()
        scalar = trainer.fit_jobs([job], steps=PROFILE_STEPS, execution='eager', guard=guard)[0]
        match = _state_compare(scalar['state'], batched['state'], job['xpost'])
        c.require(match['passed'], 'mixed independent model optimizer versus scalar replay')
        comparisons.append(dict(arm=job['arm'], **match))
        serialization.append(_serialize(batched, job))
    graph_acceptance = _graph_child(guard=guard)
    wide = fixture(1, classes=30, arms=['ProxyTracer-P'])
    wide_result = trainer.fit_jobs(wide, steps=PROFILE_STEPS, execution='eager', guard=guard)[0]
    serialization.append(_serialize(wide_result, wide[0]))
    return dict(passed=True, synthetic_only=True, steps=PROFILE_STEPS, tolerances=TOLERANCES,
                hand_loss=hand, independent_clipping=clip, independent_replay=comparisons,
                exact_target_permutation=permutation, weighted_CE=ce,
                mixed_graph_replay=graph_acceptance, serialization=serialization)


def profile(*, guard=None, graph_acceptance=None):
    """Qualify concurrency and graph modes before selecting numerical throughput."""
    from . import trainer

    guard = guard or c.guard
    graph_acceptance = graph_acceptance or _graph_child(guard=guard)
    records = []
    for n in ROWS:
        jobs = fixture(32, n=n, classes=30, arms=['ProxyTracer-P'])
        baseline = trainer.fit_jobs(jobs[:1], execution='eager', steps=PROFILE_STEPS, guard=guard)[0]
        for concurrency in CONCURRENCY:
            for mode in ('eager', 'graph'):
                guard()
                if mode == 'graph':
                    if graph_acceptance['passed']:
                        records.append(_graph_child(guard=guard, n=n, concurrency=concurrency))
                    else:
                        records.append(dict(n=n, classes=30, concurrency=concurrency, mode=mode,
                                            passed=False, capture_acceptance=graph_acceptance))
                    continue
                torch.cuda.synchronize()
                start = perf_counter()
                output = trainer.fit_jobs(jobs[:concurrency], execution=mode,
                                           steps=PROFILE_STEPS, guard=guard)
                torch.cuda.synchronize()
                elapsed = perf_counter()-start
                replay = _state_compare(baseline['state'], output[0]['state'], jobs[0]['xpost'])
                records.append(dict(n=n, classes=30, concurrency=concurrency, mode=mode,
                                    seconds=elapsed, pipelines_per_second=concurrency/elapsed, **replay))
    selected = {}
    for n in ROWS:
        accepted = [row for row in records if row['n'] == n and row['passed']]
        c.require(accepted, 'at least one numerically qualified execution per bucket')
        best = max(accepted, key=lambda row: row['pipelines_per_second'])
        selected[str(n)] = {key: best[key] for key in ('concurrency', 'mode', 'pipelines_per_second')}
    return dict(passed=True, synthetic_only=True, profile_steps=PROFILE_STEPS,
                tolerances=TOLERANCES, records=records, selected=selected)


def _production_replay(policy, reference_cache, *, guard):
    """The chosen execution also replays the actual thousand-step trajectory."""
    from . import trainer

    concurrency, mode = policy['concurrency'], policy['mode']
    records = []

    def reference(job, n, classes):
        key = (n, classes, job['arm'], job['seed'])
        if key not in reference_cache:
            reference_cache[key] = trainer.fit_jobs([job], steps=1000, execution='eager', guard=guard)[0]['state']
        return reference_cache[key]

    mixed = fixture(max(4, concurrency), n=90, classes=30)
    if concurrency == 1:
        candidates = [trainer.fit_jobs([job], steps=1000, execution=mode, guard=guard)[0] for job in mixed[:4]]
    else:
        candidates = trainer.fit_jobs(mixed[:concurrency], steps=1000, execution=mode, guard=guard)[:4]
    for job, result in zip(mixed[:4], candidates, strict=True):
        check = _state_compare(reference(job, 90, 30), result['state'], job['xpost'])
        records.append(dict(n=90, classes=30, arm=job['arm'], **check))
    if not all(row['passed'] for row in records):
        return dict(passed=False, steps_per_phase=1000, execution=mode, concurrency=concurrency,
                    records=records, stopped_after='mixed full-length mismatch')
    for n in ROWS:
        for classes in (5, 30):
            guard()
            jobs = fixture(concurrency, n=n, classes=classes, arms=['ProxyTracer-P'])
            result = trainer.fit_jobs(jobs, steps=1000, execution=mode, guard=guard)[0]
            check = _state_compare(reference(jobs[0], n, classes), result['state'], jobs[0]['xpost'])
            records.append(dict(n=n, classes=classes, arm='ProxyTracer-P', **check))
            if not check['passed']:
                return dict(passed=False, steps_per_phase=1000, execution=mode, concurrency=concurrency,
                            records=records, stopped_after='full-length bucket mismatch')
    return dict(passed=True, steps_per_phase=1000, execution=mode, concurrency=concurrency, records=records)


def run(*, guard=None):
    """Return one engineering-qualified execution policy for the entire pilot."""
    checks = engineering(guard=guard)
    throughput = profile(guard=guard, graph_acceptance=checks['mixed_graph_replay'])
    guard = guard or c.guard
    common = []
    for concurrency in CONCURRENCY:
        for mode in ('eager', 'graph'):
            rows = [row for row in throughput['records']
                    if row['concurrency'] == concurrency and row['mode'] == mode]
            if len(rows) == len(ROWS) and all(row['passed'] for row in rows):
                common.append(dict(concurrency=concurrency, mode=mode,
                                   seconds_per_pipeline=sum(row['seconds']/concurrency for row in rows)/len(rows),
                                   buckets={str(row['n']): row for row in rows}))
    c.require(common, 'one common independently replayed execution for all actual row counts')
    best = min(common, key=lambda row: row['seconds_per_pipeline'])
    cache = {}
    full = [_production_replay(best, cache, guard=guard)]
    if not full[-1]['passed']:
        safe = [row for row in common if row['concurrency'] == 1]
        c.require(safe, 'registered scalar execution fallback must be numerically available')
        best = min(safe, key=lambda row: row['seconds_per_pipeline'])
        full.append(_production_replay(best, cache, guard=guard))
    c.require(full[-1]['passed'], 'production-length trajectory must meet original numerical replay bounds')
    by_n = best['buckets']
    ratio = max(by_n['240']['seconds']/by_n['60']['seconds'],
                by_n['360']['seconds']/by_n['90']['seconds'])
    return dict(passed=True, synthetic_only=True, checks=checks, profile=throughput,
                selected_execution=best['mode'], selected_concurrency=best['concurrency'],
                selected_buckets=best['buckets'], pooled_to_single_cost_ratio=ratio,
                pooled_cost_ratio=ratio, production_length_replay=full)
