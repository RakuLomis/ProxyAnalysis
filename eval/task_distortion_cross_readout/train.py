"""TD1 fixed-step CUDA Adam; no query, reader, validation or checkpoint choice."""
from common import *
from models import KEYS, initial, objective, replay, forward

STEPS = 2000
PREFIXES = (1, 10, 100, 500, 1000, 1500, 2000)


def slot_fingerprint(slot):
    value = hashlib.sha256()
    for key in ('x', 'y', 'mass', 'mu', 'scale'):
        a = slot[key].detach().cpu().contiguous().numpy()
        value.update(key.encode())
        value.update(str((a.shape, str(a.dtype))).encode())
        value.update(a.tobytes())
    return value.hexdigest()


def state_fingerprint(state):
    value = hashlib.sha256()
    for key in KEYS:
        a = state[key].detach().cpu().contiguous().numpy()
        value.update(key.encode())
        value.update(a.tobytes())
    return value.hexdigest()


def lr_fingerprint(model):
    """Pure provenance: the exact own-LR function/coordinates used at zero V."""
    value = hashlib.sha256()
    for key in ('weight', 'bias', 'mu', 'scale'):
        a = model[key].detach().cpu().contiguous().numpy()
        value.update(key.encode())
        value.update(str((a.shape, str(a.dtype))).encode())
        value.update(a.tobytes())
    return value.hexdigest()


class Engine:
    def __init__(self, jobs, backend='streams', cuda_graph=False):
        guard()
        require(0 < len(jobs) <= 32, 'TD1 concurrency cap is 32 independent models')
        require(backend in {'serial', 'independent', 'streams'}, 'TD1 numerical backend')
        require(len({float(j['recipe']['lr']) for j in jobs}) == 1, 'TD1 numerical bucket requires one learning rate')
        self.jobs, self.backend = jobs, backend
        self.streams = [torch.cuda.Stream() for _ in range(min(8, len(jobs)))] if backend == 'streams' else []
        self.states, self.optimizers = [], []
        for j in jobs:
            state = {k: torch.nn.Parameter(v) for k, v in initial(j['slot'], j['init_model'], j['seed']).items()}
            opt = torch.optim.Adam(list(state.values()), lr=float(j['recipe']['lr']), betas=(.9, .999),
                                   eps=1e-8, weight_decay=0, foreach=False, capturable=True)
            for p in state.values():
                opt.state[p].update(step=torch.zeros((), device=device(), dtype=torch.float32),
                                    exp_avg=torch.zeros_like(p), exp_avg_sq=torch.zeros_like(p))
                p.grad = torch.zeros_like(p)
            self.states.append(state)
            self.optimizers.append(opt)
        self.steps = 0
        self.graph = None
        self.bad = torch.zeros(len(jobs), device=device(), dtype=torch.bool)
        self.clip_count = torch.zeros(len(jobs), device=device(), dtype=torch.int64)
        self.values = self.parts = self.norms = None
        if cuda_graph:
            self.capture()

    def step(self):
        # Deliberately contains no scalar extraction or permission/read operation:
        # all state is preallocated and the caller guards every replay iteration.
        root = torch.cuda.current_stream()
        for stream in self.streams:
            stream.wait_stream(root)
        values, parts, norms = [], [], []
        for i, (state, opt, j) in enumerate(zip(self.states, self.optimizers, self.jobs)):
            scope = torch.cuda.stream(self.streams[i % len(self.streams)]) if self.streams else contextlib.nullcontext()
            with scope:
                opt.zero_grad(set_to_none=False)
                value, part = objective(state, j['slot'], j['recipe'])
                value.backward()
                norm = sum(p.grad.square().sum() for p in state.values()).sqrt()
                factor = (5/norm.clamp_min(1e-30)).clamp_max(1)
                for p in state.values():
                    p.grad.mul_(factor)
                opt.step()
                self.bad[i].logical_or_(~torch.isfinite(value) | ~torch.isfinite(norm))
                self.clip_count[i].add_((norm > 5).long())
                values.append(value.detach())
                parts.append(part.detach())
                norms.append(norm.detach())
        for stream in self.streams:
            root.wait_stream(stream)
        self.values, self.parts, self.norms = torch.stack(values), torch.stack(parts), torch.stack(norms)

    def checkpoint(self):
        params, adam, gradients = [], [], []
        for state, opt in zip(self.states, self.optimizers):
            params.append({k: p.detach().clone() for k, p in state.items()})
            gradients.append({k: p.grad.detach().clone() for k, p in state.items()})
            adam.append({k: {name: value.detach().clone() for name, value in opt.state[p].items()}
                         for k, p in state.items()})
        return dict(parameters=params, adam=adam, gradients=gradients, steps=self.steps,
                    clip_count=self.clip_count.detach().clone(), bad=self.bad.detach().clone())

    def _restore(self, snapshot):
        with torch.no_grad():
            for i, (state, opt) in enumerate(zip(self.states, self.optimizers)):
                for k, p in state.items():
                    p.copy_(snapshot['parameters'][i][k])
                    p.grad.copy_(snapshot['gradients'][i][k])
                    for name, value in snapshot['adam'][i][k].items():
                        opt.state[p][name].copy_(value)
            self.clip_count.copy_(snapshot['clip_count'])
            self.bad.copy_(snapshot['bad'])
        self.steps = snapshot['steps']

    def capture(self):
        guard()
        require(self.graph is None, 'TD1 graph already captured')
        saved = self.checkpoint()
        warm = torch.cuda.Stream()
        warm.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(warm):
            for _ in range(3):
                self.step()
        torch.cuda.current_stream().wait_stream(warm)
        torch.cuda.synchronize()
        self._restore(saved)
        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph):
            self.step()
        torch.cuda.synchronize()
        self._restore(saved)
        self.graph = graph
        # Full values and optimizer ages are checked, not just the output logits.
        reset = self.checkpoint()
        for i in range(len(self.jobs)):
            for k in KEYS:
                require(torch.equal(saved['parameters'][i][k], reset['parameters'][i][k]), 'TD1 graph parameter reset')
                require(torch.equal(saved['gradients'][i][k], reset['gradients'][i][k]), 'TD1 graph gradient reset')
                require(all(torch.equal(v, reset['adam'][i][k][name])
                            for name, v in saved['adam'][i][k].items()), 'TD1 graph Adam reset')
        require(torch.equal(saved['clip_count'], reset['clip_count']) and self.steps == saved['steps'],
                'TD1 graph counters reset')
        guard()

    def healthy(self, final=False):
        require(not bool(self.bad.any()), 'TD1 nonfinite loss/gradient; no automatic retry')
        if final:
            require(all(bool(torch.isfinite(p).all()) for state in self.states for p in state.values()),
                    'TD1 nonfinite terminal parameter')

    def advance(self, updates, check_every=50):
        require(updates >= 0, 'Negative training updates')
        for i in range(updates):
            guard()
            if self.graph is None:
                self.step()
            else:
                self.graph.replay()
            self.steps += 1
            if check_every and (i+1) % check_every == 0:
                self.healthy()
        self.healthy(final=True)


def fit_jobs(jobs, backend='streams', cuda_graph=True, steps=STEPS, save_models=True,
             retain_prefixes=False, progress_callback=None):
    """Train-only API. Scientific callers must use the predeclared 2000 steps.

    save_models=False is used for registered engineering replay and synthetic
    tests; it never overwrites or promotes a scientific endpoint.
    """
    guard()
    require(isinstance(steps, int) and steps >= 1, 'TD1 positive fixed update count')
    require(not save_models or steps == STEPS, 'TD1 scientific endpoint is fixed at 2000 steps')
    require(len({str(j['id']) for j in jobs}) == len(jobs), 'TD1 duplicate jobs in batch')
    started = time.perf_counter()
    engine = Engine(jobs, backend=backend, cuda_graph=cuda_graph)
    initial_states = engine.checkpoint()
    traces = [[dict(step=0, **replay(initial_states['parameters'][i], j['slot'], j['recipe'], True))]
              for i, j in enumerate(jobs)]
    prefixes = {}
    endpoints = sorted(set([p for p in PREFIXES if p <= steps] + [steps]))
    for endpoint in endpoints:
        engine.advance(endpoint-engine.steps)
        snapshot = engine.checkpoint()
        if retain_prefixes and endpoint in (1, 10, 100, steps):
            prefixes[endpoint] = snapshot
        for i, j in enumerate(jobs):
            record = replay(snapshot['parameters'][i], j['slot'], j['recipe'], endpoint == steps)
            record.update(step=endpoint, preclip_gradient_norm=float(engine.norms[i]),
                          clipped_updates=int(engine.clip_count[i]))
            traces[i].append(record)
        if progress_callback is not None:
            progress_callback(endpoint)
    engine.healthy(final=True)
    torch.cuda.synchronize()
    elapsed = time.perf_counter()-started
    terminal = engine.checkpoint()
    fingerprints, results = {}, []
    for i, j in enumerate(jobs):
        guard()
        sid = id(j['slot'])
        if sid not in fingerprints:
            fingerprints[sid] = slot_fingerprint(j['slot'])
        state = terminal['parameters'][i]
        moved = max(float((state[k]-initial_states['parameters'][i][k]).abs().max()) for k in KEYS)
        require(moved > 0, 'TD1 ineffective training: no real parameter update')
        model = dict(parameters=state, mu=j['slot']['mu'].detach().clone(),
                     scale=j['slot']['scale'].detach().clone(), seed=int(j['seed']), recipe=dict(j['recipe']),
                     steps=steps, training_fingerprint=fingerprints[sid], parameters_sha256=state_fingerprint(state),
                     initial_lr_sha256=lr_fingerprint(j['init_model']))
        audit = dict(id=str(j['id']), seed=int(j['seed']), recipe=dict(j['recipe']), steps=steps,
                     backend=backend, cuda_graph=bool(cuda_graph), concurrent_models=len(jobs),
                     streams=len(engine.streams), seconds_batch=elapsed, training_rows=len(j['slot']['x']),
                     training_fingerprint=fingerprints[sid], parameters_sha256=model['parameters_sha256'],
                     initial_lr_sha256=model['initial_lr_sha256'],
                     dtype='float64', parameter_count=2400, clip_norm=5.,
                     clipped_updates=int(engine.clip_count[i]), maximum_parameter_change=moved,
                     trace=traces[i], no_query_argument=True, accepted=True)
        if save_models:
            require(j.get('path') is not None, 'TD1 scientific model path required')
            put(Path(j['path']), model, **audit)
        results.append(dict(id=str(j['id']), model=model, audit=audit,
                            adam=terminal['adam'][i], path=None if j.get('path') is None else str(j['path'])))
    guard()
    return dict(results=results, prefixes=prefixes, seconds=elapsed, count=len(jobs),
                model_updates=len(jobs)*steps, backend=backend, cuda_graph=bool(cuda_graph))
