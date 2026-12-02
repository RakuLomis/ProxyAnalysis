"""Independent batched two-stage training with exact per-model Adam clipping."""

from time import perf_counter

import torch

from . import network


def clip_by_model(gradients, limit=5.):
    """Each model's norm is independent of how many models share this batch."""
    norm = torch.stack([g.flatten(1).square().sum(1) for g in gradients]).sum(0).sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1.)
    return tuple(g * scale.reshape((-1,) + (1,)*(g.ndim-1)) for g in gradients), norm


def _validate(jobs, steps, execution):
    network.require(jobs and len(jobs) <= 32 and type(steps) is int and steps > 0
                    and execution in ('eager', 'graph'), 'registered execution bucket')
    first = jobs[0]
    n, d = first['xpost'].shape
    k = len(first['warm_bias'])
    for job in jobs:
        network.require(job['arm'] in network.ARMS and isinstance(job['seed'], int)
                        and job['lr'] > 0 and job['gamma'] >= 0,
                        'registered arm, seed and recipe')
        for key, shape in (('xpost', (n, d)), ('xaux', (n, d)), ('mass', (n,)), ('pre_mass', (n,)),
                           ('warm_weight', (k, d)), ('warm_bias', (k,))):
            t = job[key]
            network.require(t.shape == shape and t.is_cuda and t.dtype == torch.float32
                            and torch.isfinite(t).all(), 'finite same-shaped CUDA float32 '+key)
        y, negative = job['y'], job['negative']
        network.require(y.shape == (n,) and y.is_cuda and y.dtype == torch.long
                        and ((y >= 0) & (y < k)).all() and negative.shape == (n, n)
                        and negative.is_cuda and negative.dtype == torch.bool
                        and torch.equal(negative, negative.T) and not negative.diagonal().any()
                        and negative.any(1).all(), 'training labels and contrastive negative masks')
        for field in ('mass', 'pre_mass'):
            mass = job[field]
            network.require((mass > 0).all() and abs(float(mass.sum())-1.) < 2e-6,
                            'normalized positive '+field)
        classes = torch.nn.functional.one_hot(y, k).to(job['mass'].dtype).T @ job['mass']
        network.require(float((classes-1/k).abs().max()) < 2e-6, 'registered equal class mass')
        if job['arm'] in ('Post-SUP', 'Post-PT'):
            network.require(torch.equal(job['xaux'], job['xpost']), 'pure post arm has only post values')
        donor = job.get('donor_index', torch.arange(n, device=y.device))
        network.require(donor.shape == (n,) and donor.is_cuda and donor.dtype == torch.long
                        and torch.equal(donor.sort().values, torch.arange(n, device=y.device)),
                        'positive correspondence is a whole-row permutation')
        if job['arm'] == 'ProxyTracer-G':
            network.require((donor != torch.arange(n, device=y.device)).all()
                            and torch.equal(y, y[donor])
                            and torch.equal(negative, negative[:, donor])
                            and torch.equal(job['pre_mass'], job['pre_mass'][donor]),
                            'group donor must preserve content-mask, labels and mass with no self-pairs')
        else:
            network.require(torch.equal(donor, torch.arange(n, device=y.device)), 'true or post diagonal')
    return n, d, k


def _penalty(state, names, masks):
    out = next(iter(state.values())).new_zeros(len(next(iter(masks.values()))))
    for name in names:
        if name.endswith('_w1') or name.endswith('_w2') or name in ('head_x', 'head_z'):
            out = out + state[name].flatten(1).square().sum(1) * masks[name]
    return out


def _inference_snapshot(state):
    return {key: value.detach().clone() for key, value in state.items() if key in network.INFERENCE_NAMES}


def fit_jobs(jobs, *, execution='eager', guard=None, steps=1000):
    """Fit same-shaped independent jobs. Each result is one model's endpoint."""
    guard = guard or (lambda: None)
    guard()
    n, d, k = _validate(jobs, steps, execution)
    started = perf_counter()
    device = jobs[0]['xpost'].device
    initial = [network.initial_state(j['seed'], d, k, j['warm_weight'], j['warm_bias']) for j in jobs]
    state = {name: torch.nn.Parameter(torch.stack([s[name] for s in initial])) for name in initial[0]}
    post = torch.stack([j['xpost'] for j in jobs])
    auxiliary = torch.stack([j['xaux'] for j in jobs])
    y, mass, pre_mass, negative = (torch.stack([j[name] for j in jobs])
                                  for name in ('y', 'mass', 'pre_mass', 'negative'))
    donor = torch.stack([j.get('donor_index', torch.arange(n, device=device)) for j in jobs])
    inverse_donor = donor.argsort(dim=1)
    lr = post.new_tensor([j['lr'] for j in jobs])
    gamma = post.new_tensor([j['gamma'] for j in jobs])
    supervised = torch.tensor([j['arm'] == 'Post-SUP' for j in jobs], device=device)
    noise = torch.stack([torch.randn((steps, 2, n, d), device=device, dtype=post.dtype,
                         generator=torch.Generator(device=device).manual_seed(j['seed']+300000)) for j in jobs])
    initial_post = _inference_snapshot(state)
    records = []

    def values(phase, perturb=None):
        ce = network.supervised_loss(network.logits_batched(state, post), y, mass)
        if phase == 2:
            return ce
        a, b = auxiliary, post
        if perturb is not None:
            a, b = a + .02*perturb[:, 0], b + .02*perturb[:, 1]
        raw = network.encode_batched(state, a, 'aux')
        q = raw + network.encode_batched(state, raw, 'drift')
        key = network.permute_targets(network.encode_batched(state, b), donor, inverse_donor)
        ssl = network.contrastive_loss(q, key, negative, pre_mass)
        return torch.where(supervised, ce, ssl)

    for phase in (1, 2):
        guard()
        phase_start = perf_counter()
        names = tuple(state) if phase == 1 else network.INFERENCE_NAMES
        masks = {name: post.new_ones(len(jobs)) for name in names}
        if phase == 1:
            for name in names:
                masks[name] = (supervised if name.startswith('head_') else
                               ~supervised if name.startswith(('aux_', 'drift_')) else
                               torch.ones_like(supervised)).to(post.dtype)
        # All reference objectives below use the same clean training inputs.
        with torch.no_grad():
            initial_data = values(phase).detach().clone()
            initial_penalty = .5*gamma*_penalty(state, names, masks)
        before = {name: p.detach().clone() for name, p in state.items()}
        first = {name: torch.zeros_like(state[name]) for name in names}
        second = {name: torch.zeros_like(state[name]) for name in names}
        step_number = torch.zeros((), device=device, dtype=post.dtype)
        noise_index = torch.zeros(1, device=device, dtype=torch.long)
        finite = torch.ones(len(jobs), device=device, dtype=torch.bool)
        maximum_gradient_norm = post.new_zeros(len(jobs))
        for name in names:
            state[name].grad = torch.zeros_like(state[name])

        def train_step():
            for name in names:
                state[name].grad.zero_()
            perturb = noise.index_select(1, noise_index).squeeze(1) if phase == 1 else None
            loss = values(phase, perturb) + .5*gamma*_penalty(state, names, masks)
            loss.sum().backward()
            gradients, norms = clip_by_model([state[name].grad for name in names])
            with torch.no_grad():
                finite.logical_and_(torch.isfinite(loss) & torch.isfinite(norms))
                maximum_gradient_norm.copy_(torch.maximum(maximum_gradient_norm, norms))
                step_number.add_(1.)
                correction1 = 1.-.9**step_number
                correction2 = 1.-.999**step_number
                for name, grad in zip(names, gradients, strict=True):
                    shape = (-1,) + (1,)*(grad.ndim-1)
                    grad = grad*masks[name].reshape(shape)
                    first[name].mul_(.9).add_(grad, alpha=.1)
                    second[name].mul_(.999).addcmul_(grad, grad, value=.001)
                    direction = (first[name]/correction1)/((second[name]/correction2).sqrt()+1e-8)
                    state[name].add_(-lr.reshape(shape)*direction)
                if phase == 1:
                    noise_index.add_(1)

        def reset():
            with torch.no_grad():
                for name in state:
                    state[name].copy_(before[name])
                for name in names:
                    first[name].zero_()
                    second[name].zero_()
                    state[name].grad.zero_()
                step_number.zero_()
                noise_index.zero_()
                finite.fill_(True)
                maximum_gradient_norm.zero_()

        if execution == 'graph':
            stream = torch.cuda.Stream(device=device)
            stream.wait_stream(torch.cuda.current_stream(device))
            with torch.cuda.stream(stream):
                for _ in range(min(3, steps)):
                    train_step()
            torch.cuda.current_stream(device).wait_stream(stream)
            torch.cuda.synchronize(device)
            reset()
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                train_step()
            reset()
            for start in range(0, steps, 100):
                guard()
                for _ in range(min(100, steps-start)):
                    graph.replay()
                torch.cuda.synchronize(device)
                network.require(finite.all(), 'nonfinite captured training loss or gradient')
            del graph
        else:
            for step in range(steps):
                if step % 100 == 0:
                    guard()
                train_step()
        torch.cuda.synchronize(device)
        network.require(finite.all() and all(torch.isfinite(p).all() for p in state.values())
                        and int(step_number.item()) == steps, 'finite complete fixed-step phase')
        with torch.no_grad():
            final_data = values(phase).detach().clone()
            final_penalty = .5*gamma*_penalty(state, names, masks)
            parameter_change = {
                prefix: sum((state[name]-before[name]).flatten(1).square().sum(1)
                            for name in state if name.startswith(prefix)).sqrt().tolist()
                for prefix in ('post_', 'aux_', 'drift_', 'head_')
            }
        records.append(dict(phase=phase, steps=steps, clean_initial_data=initial_data.tolist(),
                            clean_final_data=final_data.tolist(),
                            initial_regularization=initial_penalty.tolist(),
                            final_regularization=final_penalty.tolist(),
                            max_gradient_norm=maximum_gradient_norm.tolist(),
                            parameter_change=parameter_change, seconds=perf_counter()-phase_start))
        if phase == 1:
            pretrain_state = {name: tensor.detach().clone() for name, tensor in state.items()}
    torch.cuda.synchronize(device)
    seconds = perf_counter()-started
    results = []
    for index, job in enumerate(jobs):
        phases = [{name: ({key: value[index] for key, value in obj.items()} if name == 'parameter_change'
                          else obj[index] if isinstance(obj, list) else obj)
                   for name, obj in rec.items()} for rec in records]
        endpoint = {name: state[name][index].detach().clone() for name in network.INFERENCE_NAMES}
        checkpoint = {name: tensor[index].clone() for name, tensor in pretrain_state.items()}
        results.append(dict(state=endpoint, pretrain_state=checkpoint,
            audit=dict(passed=True, arm=job['arm'], seed=job['seed'], lr=job['lr'], gamma=job['gamma'],
                       rows=n, dimensions=d, classes=k, execution=execution, independent_models=len(jobs),
                       steps_per_phase=steps, phases=phases, batch_seconds=seconds,
                       amortized_seconds=seconds/len(jobs), adam_state_reset=True,
                       post_initial_sum=float(sum(v[index].sum() for v in initial_post.values())))))
    return results
