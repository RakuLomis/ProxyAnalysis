"""OSC1 frozen CUDA64 inference from true query-post only.

All 32 accepted old/new endpoints are supplied by the owning authenticated
loader. This module has no file reader, optimizer, generator, or label input.
BW/TC are training-material designs; neither is applied to a query.
"""
from __future__ import annotations

import math
import time

import numpy as np
import pandas as pd
import torch

MATERIALS = ('SRC-RP0', 'SRC-RG0')
SEEDS = (2026102701, 2026102702, 2026102703)
XCOLS = ['x%03d' % index for index in range(167)]
SCORES = ['score%d' % index for index in range(6)]
LOGPS = ['logp%d' % index for index in range(6)]
PROBS = ['p%d' % index for index in range(6)]
LINEAR = ['linear%d' % index for index in range(6)]
FOURIER = ['Fourier%d' % index for index in range(6)]
KEYS = ['endpoint_id', 'source_task_id', 'parent_role_id', 'role_target',
        'query_deployment', 'group', 'material', 'design', 'rule', 'seed', 'visit_id']
PRED_COLUMNS = [*KEYS, 'prediction', *SCORES, *LOGPS, *PROBS, *LINEAR, *FOURIER]


def require(condition, message):
    if not bool(condition):
        raise RuntimeError('OSC1 inference ' + message)


def endpoint_id(task_id, material, design, rule, seed):
    return '::'.join(map(str, [task_id, material, design, rule, int(seed or 0)]))


def expected_specs():
    """The exact physical 32-endpoint matrix; L is not replicated by seed."""
    specs = {(material, design, rule, seed)
             for material in MATERIALS for design in ('O', 'BW', 'TC')
             for rule, seeds in (('L', (0,)), ('F', SEEDS)) for seed in seeds}
    specs.update((material, 'O', rule, seed) for material in ('RR', 'S')
                 for rule, seeds in (('L', (0,)), ('F', SEEDS)) for seed in seeds)
    require(len(specs) == 32, 'fixed original/new physical endpoint count')
    return specs


def _tensor(value, shape, message, device=None):
    require(isinstance(value, torch.Tensor) and value.shape == shape and value.is_cuda
            and value.dtype == torch.float64 and bool(torch.isfinite(value).all()), message)
    if device is not None:
        require(value.device == device, message + ' same CUDA device')


def _identity(task, entry):
    return dict(endpoint_id=endpoint_id(task['id'], entry['material'], entry['design'],
                                       entry['rule'], entry['seed']),
                source_task_id=task['id'], parent_role_id=task['parent_role_id'],
                role_target=task['role_target'], query_deployment=task['query_deployment'],
                group=task['group'], material=entry['material'], design=entry['design'],
                rule=entry['rule'], seed=int(entry['seed'] or 0))


def _frame(total, linear, spectral, visits, identity):
    require(total.shape == linear.shape == spectral.shape == (24, 6), 'six-class query branches')
    require(all(bool(torch.isfinite(value).all()) for value in (total, linear, spectral)),
            'finite frozen logits and branches')
    logp = total.log_softmax(1)
    probabilities = logp.exp()
    scores = total.detach().cpu().numpy()
    linear = linear.detach().cpu().numpy()
    spectral = spectral.detach().cpu().numpy()
    logp = logp.detach().cpu().numpy()
    probabilities = probabilities.detach().cpu().numpy()
    return pd.DataFrame(dict(visit_id=visits, **identity, prediction=scores.argmax(1),
        **{column:scores[:,index] for index,column in enumerate(SCORES)},
        **{column:logp[:,index] for index,column in enumerate(LOGPS)},
        **{column:probabilities[:,index] for index,column in enumerate(PROBS)},
        **{column:linear[:,index] for index,column in enumerate(LINEAR)},
        **{column:spectral[:,index] for index,column in enumerate(FOURIER)}))[PRED_COLUMNS]


@torch.no_grad()
def make_predictions(task, bundle, query_frame, entries, load_state):
    """Return 32 frozen endpoints x24 query visits, with no labels or pre.

    ``load_state(entry)`` must authenticate the endpoint before decoding it.
    Model coordinate tensors are checked against the supplied fixed bundle.
    No parent, business identity, or M8 information is accepted in the query.
    """
    require(task['kind'] == 'source' and bundle['task_id'] == task['id'], 'registered source task coordinate')
    require(isinstance(query_frame, pd.DataFrame) and list(query_frame.columns) == ['visit_id', *XCOLS]
            and len(query_frame) == 24 and query_frame.visit_id.is_unique
            and not query_frame.isna().any().any(), 'strict post-only query schema')
    visits = query_frame.visit_id.astype(str).tolist()
    require(len(set(visits)) == 24 and all(visits), 'unique nonempty query visit identifiers')
    raw = query_frame[XCOLS].to_numpy(dtype=np.float64)
    require(np.isfinite(raw).all(), 'finite raw query-post summary')
    mu, scale = bundle['mu'], bundle['scale']
    _tensor(mu, (167,), 'frozen CUDA64 source mean')
    _tensor(scale, (167,), 'frozen CUDA64 source scale', device=mu.device)
    require(bool((scale > 0).all()), 'positive source training scale')
    x = (torch.as_tensor(raw, device=mu.device, dtype=torch.float64) - mu) / scale
    require(bool(torch.isfinite(x).all()), 'finite original standardized post input')
    basis = bundle['basis']
    require(basis['scope_id'] == task['id'] and basis['pairs'] == 32
            and basis['input_dimensions'] == 167, 'unchanged original Fourier basis')
    phis = {}
    for seed in SEEDS:
        omega = basis['seedmaps'][str(seed)]['omega']
        _tensor(omega, (32, 167), 'frozen CUDA64 original frequency', device=mu.device)
        angle = x @ omega.T
        phi = torch.cat([angle.cos(), angle.sin()], dim=1) / math.sqrt(32.)
        require(phi.shape == (24, 64) and bool(torch.isfinite(phi).all())
                and float((phi.square().sum(1)-1).abs().max()) <= 1e-12,
                'original post-only Phi; no BW/TC query transform')
        phis[seed] = phi
    specs = [(entry['material'], entry['design'], entry['rule'], int(entry['seed'] or 0))
             for entry in entries]
    require(len(specs) == 32 and len(set(specs)) == 32 and set(specs) == expected_specs(),
            'exact complete 32-variant query matrix')
    frames = []
    for entry in entries:
        require(entry['source_task_id'] == task['id'] and entry.get('accepted') is True,
                'accepted model belongs to this source task')
        identity = _identity(task, entry)
        require(entry['endpoint_id'] == identity['endpoint_id'], 'canonical frozen endpoint identity')
        for name in ('parent_role_id', 'role_target', 'query_deployment', 'group'):
            if name in entry:
                require(entry[name] == task[name], 'frozen registry metadata ' + name)
        state = load_state(entry)
        dimension = 167 if entry['rule'] == 'L' else 231
        _tensor(state['weight'], (6, dimension), 'frozen CUDA64 weight', device=mu.device)
        _tensor(state['bias'], (6,), 'frozen CUDA64 bias', device=mu.device)
        # Existing accepted STV1 L/F and OSC1 states carry these exact tensors.
        for name in ('mu', 'scale'):
            require(name in state and torch.equal(state[name], bundle[name]),
                    'model original training ' + name)
        linear = x @ state['weight'][:, :167].T + state['bias']
        if entry['rule'] == 'L':
            spectral = torch.zeros_like(linear)
        else:
            seed = int(entry['seed'])
            omega = basis['seedmaps'][str(seed)]['omega']
            require('omega' in state and torch.equal(state['omega'], omega), 'model frozen source frequency')
            if 'seed' in state:
                require(int(state['seed']) == seed, 'model registered frequency seed')
            spectral = phis[seed] @ state['weight'][:, 167:].T
        frames.append(_frame(linear + spectral, linear, spectral, visits, identity))
    result = pd.concat(frames, ignore_index=True)
    require(len(result) == 768 and result.endpoint_id.nunique() == 32
            and result.visit_id.nunique() == 24
            and not result.duplicated(['endpoint_id','visit_id']).any(), 'complete physical query rows')
    z = result[SCORES].to_numpy(float)
    lp = result[LOGPS].to_numpy(float)
    p = result[PROBS].to_numpy(float)
    require(np.isfinite(z).all() and np.isfinite(lp).all() and np.isfinite(p).all()
            and np.array_equal(z.argmax(1), result.prediction.to_numpy(int))
            and np.max(np.abs(np.exp(lp)-p)) < 1e-12
            and np.max(np.abs(p.sum(1)-1)) < 1e-12
            and np.max(np.abs(result[LINEAR].to_numpy(float) + result[FOURIER].to_numpy(float) - z))
                <= 1e-10*max(1., float(np.abs(z).max())), 'frozen all-six logits/probability/branch replay')
    return result[PRED_COLUMNS]


def permission_schema_synthetic(cuda=True):
    """No file or production data; direct CUDA synthetic inference validation."""
    started = time.perf_counter()
    require(not cuda or torch.cuda.is_available(), 'CUDA for registered numerical acceptance')
    # Production strictly requires CUDA. CPU invocation verifies only the
    # structural permission contract; it never weakens the numerical interface.
    forbidden = {'truth','label_id','content_id','is_U','parent_token','pre'}
    require(not forbidden.intersection(['visit_id',*XCOLS]) and len(set(PRED_COLUMNS)) == len(PRED_COLUMNS),
            'post-only schema and unique output fields')
    require(len(expected_specs()) == 32, 'physical endpoint schema')
    if not cuda:
        return dict(passed=True, structural_only=True, production_reads=0, new_training=False,
                    physical_endpoints_per_task=32, physical_predictions_per_task=768,
                    seconds=time.perf_counter()-started)
    rng = np.random.default_rng(2026102905)
    def tensor(value):
        return torch.as_tensor(value, device='cuda', dtype=torch.float64)
    task = dict(id='source/OSC1-inference-synthetic',kind='source',parent_role_id='synthetic-role',
                role_target='synthetic-organizer',query_deployment='synthetic-pseudo-target',group='G0')
    mu = rng.normal(size=167);scale = rng.uniform(.4, 2., 167)
    raw = rng.normal(size=(24,167));normalized = (raw-mu)/scale
    bundle = dict(task_id=task['id'],mu=tensor(mu),scale=tensor(scale),
                  basis=dict(scope_id=task['id'],pairs=32,input_dimensions=167,seedmaps={}))
    for seed in SEEDS:
        bundle['basis']['seedmaps'][str(seed)] = dict(omega=tensor(rng.normal(size=(32,167))*.03))
    entries = []; states = {}; same_design = {}
    for material,design,rule,seed in sorted(expected_specs()):
        identity = dict(source_task_id=task['id'],material=material,design=design,rule=rule,seed=seed,
                        endpoint_id=endpoint_id(task['id'],material,design,rule,seed),accepted=True)
        key = material,rule,seed
        if key not in same_design:
            d = 167 if rule == 'L' else 231
            same_design[key] = dict(weight=tensor(rng.normal(size=(6,d))*.02),bias=tensor(rng.normal(size=6)*.01),
                                    mu=bundle['mu'],scale=bundle['scale'])
            if rule == 'F':
                same_design[key].update(omega=bundle['basis']['seedmaps'][str(seed)]['omega'],seed=seed)
        states[identity['endpoint_id']] = same_design[key]
        entries.append(identity)
    calls = []
    def load(entry):
        calls.append(entry['endpoint_id'])
        return states[entry['endpoint_id']]
    query = pd.DataFrame(raw,columns=XCOLS)
    query.insert(0,'visit_id',['synthetic-visit-%02d'%i for i in range(24)])
    result = make_predictions(task,bundle,query,entries,load)
    require(len(calls) == 32, 'synthetic one frozen state per endpoint')
    max_error = 0.
    for entry in entries:
        state = states[entry['endpoint_id']]
        weight = state['weight'].cpu().numpy();bias = state['bias'].cpu().numpy()
        linear = normalized @ weight[:,:167].T+bias
        if entry['rule'] == 'F':
            angle = normalized @ state['omega'].cpu().numpy().T
            phi = np.concatenate([np.cos(angle),np.sin(angle)],1)/math.sqrt(32.)
            spectral = phi @ weight[:,167:].T
        else:
            spectral = np.zeros_like(linear)
        expected = linear+spectral
        actual = result.loc[result.endpoint_id.eq(entry['endpoint_id'])]
        error = float(np.max(np.abs(actual[SCORES].to_numpy(float)-expected)))
        require(error < 1e-10, 'independent NumPy original-coordinate forward')
        max_error = max(max_error,error)
    calls_before = len(calls);rejected = []
    for field in sorted(forbidden):
        invalid = query.copy();invalid[field] = 0
        try:
            make_predictions(task,bundle,invalid,entries,load)
        except RuntimeError:
            rejected.append(field)
    require(set(rejected) == forbidden and len(calls) == calls_before,
            'extra labels/pre/parent fields rejected before model loading')
    # Identical frozen parameters must behave identically for O/BW/TC: design
    # metadata cannot trigger a query normalization or material transformation.
    for material in MATERIALS:
        for rule,seeds in (('L',(0,)),('F',SEEDS)):
            for seed in seeds:
                original = result.loc[result.endpoint_id.eq(endpoint_id(task['id'],material,'O',rule,seed)),SCORES].to_numpy()
                for design in ('BW','TC'):
                    current = result.loc[result.endpoint_id.eq(endpoint_id(task['id'],material,design,rule,seed)),SCORES].to_numpy()
                    require(np.array_equal(original,current), 'no design-dependent query transform')
    torch.cuda.synchronize()
    return dict(passed=True,structural_only=False,production_reads=0,new_training=False,
                physical_endpoints_per_task=32,physical_predictions_per_task=768,
                original_coordinate_numpy_max_error=max_error,forbidden_fields_rejected=rejected,
                original_query_phi=True,design_does_not_route_query=True,
                seconds=time.perf_counter()-started)
