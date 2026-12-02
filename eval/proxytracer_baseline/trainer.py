"""Balanced visit batches, finite B1 schedules and independent CUDA Adam states."""

from collections import Counter
from time import perf_counter
import random

import torch

from . import network


def clip_by_model(gradients, limit=5.):
    norm = torch.stack([g.flatten(1).square().sum(1) for g in gradients]).sum(0).sqrt()
    factor = (limit/(norm+1e-6)).clamp(max=1.)
    return tuple(g*factor.reshape((-1,)+(1,)*(g.ndim-1)) for g in gradients), norm


def balanced_schedule(content_codes, seed, steps):
    codes = content_codes.detach().cpu().tolist()
    groups = [[i for i, code in enumerate(codes) if code == value] for value in sorted(set(codes))]
    network.require(len(groups) == 30 and len({len(g) for g in groups}) == 1, 'thirty equally repeated URLs')
    batches = len(groups[0])
    network.require(steps % batches == 0, 'schedule covers complete visit epochs')
    rng, out = random.Random(seed), []
    for _ in range(steps//batches):
        epoch = []
        for group in groups:
            group = list(group)
            rng.shuffle(group)
            epoch.append(group)
        out.extend([[group[j] for group in epoch] for j in range(batches)])
    return torch.tensor(out, device=content_codes.device, dtype=torch.long)


def _validate(jobs, execution):
    network.require(jobs and len(jobs) <= 32 and execution in ('eager', 'graph'), 'execution bucket')
    n, d = jobs[0]['xpost'].shape
    k = int(jobs[0].get('classes', jobs[0].get('class_count', 0)))
    for j in jobs:
        network.require(j['arm'] in network.ARMS and isinstance(j['seed'], int)
                        and j['lr'] > 0 and j['gamma'] >= 0 and
                        int(j.get('classes', j.get('class_count', 0))) == k and k in (5, 30), 'registered job')
        for name, shape in (('xpost', (n, d)), ('xaux', (n, d)), ('mass', (n,)), ('pre_mass', (n,))):
            t = j[name]
            network.require(t.shape == shape and t.is_cuda and t.dtype == torch.float32
                            and torch.isfinite(t).all(), 'finite CUDA32 '+name)
        y, codes, donor = j['y'], j['content_codes'], j['donor_index']
        network.require(y.shape == codes.shape == donor.shape == (n,) and
                        all(t.dtype == torch.long and t.is_cuda for t in (y, codes, donor)) and
                        ((y >= 0) & (y < k)).all() and
                        torch.equal(donor.sort().values, torch.arange(n, device=y.device)), 'integer labels and donor')
        for name in ('mass', 'pre_mass'):
            network.require((j[name] > 0).all() and abs(float(j[name].sum())-1) < 2e-6, 'normalized '+name)
        cm = torch.nn.functional.one_hot(y, k).to(j['mass'].dtype).T@j['mass']
        network.require((cm-1/k).abs().max() < 2e-6, 'equal class mass')
        if j['arm'] in ('Post-SUP', 'Post-PT'):
            network.require(torch.equal(j['xpost'], j['xaux']), 'pure-post auxiliary input')
        if j['arm'] == 'ProxyTracer-G':
            network.require((donor != torch.arange(n, device=y.device)).all() and
                            torch.equal(codes, codes[donor]) and torch.equal(y, y[donor]) and
                            torch.equal(j['pre_mass'], j['pre_mass'][donor]), 'same-content no-self donor')
        else:
            network.require(torch.equal(donor, torch.arange(n, device=y.device)), 'diagonal correspondence')
    return n, d, k


def _penalty(state, names, masks):
    result = next(iter(state.values())).new_zeros(len(next(iter(masks.values()))))
    for name in names:
        if '_w' in name or name in ('head_x', 'head_z'):
            result = result+state[name].flatten(1).square().sum(1)*masks[name]
    return result


def fit_jobs(jobs, *, execution='eager', guard=None, steps=1200, snapshot_steps=None, final_step=None, stop_at=None):
    """Fit a bucket; synthetic overrides are explicitly marked nonproduction."""
    guard = guard or (lambda: None)
    guard()
    network.require(final_step is None or stop_at is None, 'one explicit final stopping argument')
    final_step = stop_at if stop_at is not None else final_step
    jobs = [dict(j, pre_mass=j.get('pre_mass', j.get('pretrain_mass'))) for j in jobs]
    n, d, k = _validate(jobs, execution)
    network.require(type(steps) is int and steps > 0 and steps % (n//30) == 0, 'complete training epochs')
    production = steps == 1200 and snapshot_steps is None
    schedule_points = ({'Post-SUP': (120, 720, 2400),
                        **{a: (120, 360, 1200) for a in network.ARMS[1:]}}
                       if snapshot_steps is None else snapshot_steps)
    if not production and snapshot_steps is None:
        schedule_points = {'Post-SUP': (steps, 2*steps), **{a: (steps,) for a in network.ARMS[1:]}}
    phase_lengths = {1: steps, 2: steps}
    if final_step is not None:
        network.require(production and len({j['arm'] for j in jobs}) == 1 and
                        final_step in schedule_points[jobs[0]['arm']], 'selected final schedule')
        if jobs[0]['arm'] == 'Post-SUP' and final_step < steps:
            phase_lengths = {1: final_step}
        elif jobs[0]['arm'] != 'Post-SUP':
            phase_lengths[2] = final_step
    started, device = perf_counter(), jobs[0]['xpost'].device
    initial = [network.initial_state(j['seed'], d, k, device=device) for j in jobs]
    state = {name: torch.nn.Parameter(torch.stack([s[name] for s in initial])) for name in initial[0]}
    post, auxiliary = (torch.stack([j[key] for j in jobs]) for key in ('xpost', 'xaux'))
    y, mass, pmass, codes, donor = (torch.stack([j[key] for j in jobs])
                                  for key in ('y', 'mass', 'pre_mass', 'content_codes', 'donor_index'))
    schedules = {phase: torch.stack([balanced_schedule(j['content_codes'], j['seed']+400000+phase*10000, length)
                                    for j in jobs]) for phase, length in phase_lengths.items()}
    lr = post.new_tensor([j['lr'] for j in jobs])
    gamma = post.new_tensor([j['gamma'] for j in jobs])
    supervised = torch.tensor([j['arm'] == 'Post-SUP' for j in jobs], device=device)
    noise = torch.stack([torch.randn((phase_lengths[1], 2, 30, d), device=device,
                         generator=torch.Generator(device=device).manual_seed(j['seed']+300000)) for j in jobs])
    snapshots, snapshot_audits, records = [dict() for j in jobs], [dict() for j in jobs], []
    pretrain = None
    bfactor = n/30

    def gather(value, index):
        return value.gather(1, index[..., None].expand(-1, -1, value.shape[-1])) if value.ndim == 3 else value.gather(1, index)

    def values(phase, index, perturb=None):
        x = gather(post, index)
        ce = network.supervised_loss(network.logits_batched(state, x), gather(y, index), gather(mass, index)*bfactor)
        if phase == 2:
            return ce
        a, b = gather(auxiliary, index), gather(post, gather(donor, index))
        if perturb is not None:
            a, b = a+.02*perturb[:, 0], b+.02*perturb[:, 1]
        raw = network.encode_batched(state, a, 'aux')
        q = raw+network.encode_batched(state, raw, 'drift')
        ssl = network.contrastive_loss(q, network.encode_batched(state, b), gather(codes, index), gather(pmass, index)*bfactor)
        return torch.where(supervised, ce, ssl)

    def clean(phase):
        return torch.stack([values(phase, schedules[phase][:, j]) for j in range(n//30)]).mean(0)

    def save_snapshot(index, step, phase, local_step):
        snapshots[index][step] = {name: state[name][index].detach().clone() for name in network.INFERENCE_NAMES}
        with torch.no_grad():
            ce = network.supervised_loss(network.logits_batched(state, post), y, mass)[index]
        is_sup = jobs[index]['arm'] == 'Post-SUP'
        snapshot_audits[index][step] = dict(passed=True, step=step, phase=phase, local_step=local_step,
            CE_updates=(local_step+(steps if phase == 2 else 0)) if is_sup else local_step,
            SSL_updates=0 if is_sup else steps, total_updates=(steps if phase == 2 else 0)+local_step,
            clean_training_CE=float(ce), inference_names=list(network.INFERENCE_NAMES))

    for phase, length in phase_lengths.items():
        guard()
        if phase == 2:
            with torch.no_grad():
                fresh = [network.head_state(j['seed'], d, k, device=device) for j in jobs]
                for name in ('head_x', 'head_z', 'head_b'):
                    target = torch.stack([s[name] for s in fresh])
                    mask = (~supervised).reshape((-1,)+(1,)*(target.ndim-1))
                    state[name].copy_(torch.where(mask, target, state[name]))
        phase_started = perf_counter()
        names = tuple(state) if phase == 1 else network.INFERENCE_NAMES
        masks = {name: post.new_ones(len(jobs)) for name in names}
        if phase == 1:
            for name in names:
                masks[name] = (supervised if name.startswith('head_') else ~supervised
                               if name.startswith(('aux_', 'drift_')) else torch.ones_like(supervised)).to(post.dtype)
        with torch.no_grad():
            first_loss = clean(phase).clone()
            first_penalty = .5*gamma*_penalty(state, names, masks)
        before = {name: value.detach().clone() for name, value in state.items()}
        first = {name: torch.zeros_like(state[name]) for name in names}
        second = {name: torch.zeros_like(state[name]) for name in names}
        step_number = torch.zeros((), device=device)
        position = torch.zeros(1, device=device, dtype=torch.long)
        finite = torch.ones(len(jobs), device=device, dtype=torch.bool)
        max_norm = post.new_zeros(len(jobs))
        for name in names:
            state[name].grad = torch.zeros_like(state[name])

        def train_step():
            for name in names:
                state[name].grad.zero_()
            index = schedules[phase].index_select(1, position).squeeze(1)
            perturb = noise.index_select(1, position).squeeze(1) if phase == 1 else None
            objective = values(phase, index, perturb)+.5*gamma*_penalty(state, names, masks)
            objective.sum().backward()
            grads, norms = clip_by_model([state[name].grad for name in names])
            with torch.no_grad():
                finite.logical_and_(torch.isfinite(objective) & torch.isfinite(norms))
                max_norm.copy_(torch.maximum(max_norm, norms))
                step_number.add_(1.)
                c1, c2 = 1-.9**step_number, 1-.999**step_number
                for name, g in zip(names, grads, strict=True):
                    shape = (-1,)+(1,)*(g.ndim-1)
                    g = g*masks[name].reshape(shape)
                    first[name].mul_(.9).add_(g, alpha=.1)
                    second[name].mul_(.999).addcmul_(g, g, value=.001)
                    update = (first[name]/c1)/((second[name]/c2).sqrt()+1e-8)
                    state[name].add_(-lr.reshape(shape)*update)
                position.add_(1)

        def reset():
            with torch.no_grad():
                for name in state:
                    state[name].copy_(before[name])
                for name in names:
                    first[name].zero_(); second[name].zero_(); state[name].grad.zero_()
                step_number.zero_(); position.zero_(); finite.fill_(True); max_norm.zero_()

        graph = None
        if execution == 'graph':
            stream = torch.cuda.Stream(device=device)
            stream.wait_stream(torch.cuda.current_stream(device))
            with torch.cuda.stream(stream):
                for _ in range(min(3, length)):
                    train_step()
            torch.cuda.current_stream(device).wait_stream(stream)
            torch.cuda.synchronize(device)
            reset()
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                train_step()
            reset()
        for i in range(length):
            if i % 100 == 0:
                guard()
            if graph is None:
                train_step()
            else:
                graph.replay()
            for model_index, job in enumerate(jobs):
                at = i+1+(steps if job['arm'] == 'Post-SUP' and phase == 2 else 0)
                eligible = job['arm'] == 'Post-SUP' or phase == 2
                if eligible and at in schedule_points[job['arm']]:
                    torch.cuda.synchronize(device)
                    network.require(finite.all(), 'finite snapshot trajectory')
                    save_snapshot(model_index, at, phase, i+1)
        if graph is not None:
            del graph
        torch.cuda.synchronize(device)
        network.require(finite.all() and int(step_number.item()) == length and
                        all(torch.isfinite(value).all() for value in state.values()), 'finite complete phase')
        with torch.no_grad():
            last_loss, last_penalty = clean(phase), .5*gamma*_penalty(state, names, masks)
            changes = {prefix: sum((state[name]-before[name]).flatten(1).square().sum(1)
                                  for name in state if name.startswith(prefix)).sqrt().tolist()
                       for prefix in ('post_', 'aux_', 'drift_', 'head_')}
        records.append(dict(phase=phase, steps=length, clean_initial_data=first_loss.tolist(),
                            clean_final_data=last_loss.tolist(), initial_regularization=first_penalty.tolist(),
                            final_regularization=last_penalty.tolist(), max_gradient_norm=max_norm.tolist(),
                            parameter_change=changes, seconds=perf_counter()-phase_started))
        if phase == 1:
            pretrain = {name: tensor.detach().clone() for name, tensor in state.items()}
    seconds = perf_counter()-started
    results = []
    for index, job in enumerate(jobs):
        phases = [{key: ({name: vals[index] for name, vals in value.items()} if key == 'parameter_change'
                         else value[index] if isinstance(value, list) else value)
                   for key, value in rec.items()} for rec in records]
        schedule_audit = {}
        for phase, tensor in schedules.items():
            flat = tensor[index].flatten().detach().cpu().tolist()
            counts = Counter(flat)
            network.require(len(counts) == n and len(set(counts.values())) == 1, 'equal complete-epoch exposures')
            schedule_audit[phase] = dict(epochs=phase_lengths[phase]//(n//30), visits=n,
                                         each_visit_exposures=counts[0], rows_per_step=30)
        expected = [v for v in schedule_points[job['arm']] if
                    (final_step is None or v <= final_step)]
        network.require(set(snapshots[index]) == set(expected), 'all registered snapshots sealed')
        results.append(dict(state={name: state[name][index].detach().clone() for name in network.INFERENCE_NAMES},
            pretrain_state={name: value[index].detach().clone() for name, value in pretrain.items()
                            if job['arm'] != 'Post-SUP' or name in network.INFERENCE_NAMES},
            snapshots=snapshots[index], snapshot_audits=snapshot_audits[index],
            audit=dict(passed=True, arm=job['arm'], seed=job['seed'], lr=job['lr'], gamma=job['gamma'],
                       rows=n, dimensions=d, classes=k, execution=execution, independent_models=len(jobs),
                       steps_per_phase=steps, production_schedule=production, final_step=final_step,
                       phases=phases, exposure=schedule_audit, snapshot_steps=sorted(snapshots[index]),
                       CE_updates=(sum(phase_lengths.values()) if job['arm'] == 'Post-SUP' else phase_lengths.get(2, 0)),
                       SSL_updates=0 if job['arm'] == 'Post-SUP' else phase_lengths[1],
                       adam_state_reset=(2 in phase_lengths), batch_seconds=seconds,
                       amortized_seconds=seconds/len(jobs))))
    return results
