"""CMA1 deterministic 97-slot bounded search, with immutable accepted outputs."""
from common import *
import task_response


ARMS = {'P-Align': ('P', 'paired'), 'P-GroupAlign': ('P', 'group'),
        'G-Align': ('G', 'group')}
STEPS = (.125, .0625, .03125, .015625)
POLICY = dict(version='cma1-fixed-coordinate-v1', box=.25, rho=1.,
              steps=list(STEPS), coordinates=list(range(12)), max_evaluations=97,
              improvement_relative=1e-10, tie='smaller-norm-then-negative',
              M=8, feedback='frozen-S-five-contrast-mean-squared')


def _key(delta):
    return ','.join(float(x).hex() for x in delta)


def _number(record):
    return float(record['objective']) if record.get('valid', True) else float('inf')


def _rejectable(exc, delta):
    # The registered decoder itself checks exp/count range before conversion.
    # Data/identity/hash/budget failures and all unknown errors must propagate.
    return any(float(x) != 0. for x in delta) and (
        'Exp/count overflow; no clipping or retry' in str(exc))


def coordinate_search(evaluate, state=None, checkpoint=None, evaluate_many=None):
    """Pure finite search; evaluate receives a Python list of twelve numbers.

    Checkpoint is called after every successfully evaluated candidate and every
    coordinate decision.  Its persisted cache makes a resumed run reuse the
    same evaluation slots rather than append another search.
    """
    state = dict(version=POLICY['version'], current=[0.]*12, next_coordinate=0,
                 cache={}, trace=[], decisions=[]) if state is None else state
    require(state['version'] == POLICY['version'], 'CMA1 search state version')
    require(len(state['current']) == 12 and 0 <= state['next_coordinate'] <= 48,
            'CMA1 invalid search cursor')
    require(len(state['cache']) <= 97, 'CMA1 resumed evaluation budget exceeded')

    def persist():
        if checkpoint is not None:
            checkpoint(state)

    pending = {}

    def value(delta, stage, coordinate, direction, persist_new=True):
        key = _key(delta)
        if key in state['cache']:
            return state['cache'][key]
        require(len(state['cache']) < 97, 'CMA1 candidate evaluation limit')
        require(all(np.isfinite(delta)) and max(abs(v) for v in delta) <= .25,
                'CMA1 candidate outside registered box')
        started = time.perf_counter()
        try:
            row = dict(pending.pop(key) if key in pending else evaluate(delta))
            if row.get('valid') is False:
                require(_rejectable(RuntimeError(row.get('error', '')), delta),
                        'CMA1 unrecognized batched rejection')
                require(row.get('objective') is None, 'Rejected candidate has an objective')
            else:
                require(np.isfinite(row['objective']), 'CMA1 nonfinite candidate objective')
                row.update(valid=True)
        except BaseException as exc:
            if not _rejectable(exc, delta):
                raise
            row = dict(valid=False, objective=None, error=str(exc),
                       elapsed_seconds=time.perf_counter()-started)
        row.update(evaluation=len(state['cache']), stage=stage,
                   coordinate=coordinate, direction=direction,
                   **{'delta_'+str(j).zfill(2): float(x) for j, x in enumerate(delta)})
        state['cache'][key] = row
        state['trace'].append(dict(row))
        if persist_new:
            persist()
        return row

    zero = value([0.]*12, -1, -1, 0)
    require(zero.get('valid') is True, 'CMA1 zero point cannot be rejected')
    while state['next_coordinate'] < 48:
        cursor = state['next_coordinate']
        stage, coordinate = divmod(cursor, 12)
        h = STEPS[stage]
        current = list(state['current'])
        now = state['cache'][_key(current)]
        proposals = []
        for sign in (-1, 1):
            candidate = list(current)
            candidate[coordinate] += sign*h
            proposals.append((candidate, sign))
        missing = [candidate for candidate, _ in proposals if _key(candidate) not in state['cache']]
        if evaluate_many is not None and len(missing) > 1:
            rows = evaluate_many(missing)
            require(len(rows) == len(missing), 'CMA1 candidate batch row count')
            pending.update({_key(candidate): row for candidate, row in zip(missing, rows)})
            # Persist both completed evaluations atomically, before either can
            # be accepted.  A checkpoint never loses the other half of a batch.
            for candidate, sign in proposals:
                if _key(candidate) in pending:
                    value(candidate, stage, coordinate, sign, persist_new=False)
            persist()
        candidates = []
        for candidate, sign in proposals:
            record = value(candidate, stage, coordinate, sign)
            candidates.append((candidate, record, sign))
        # Exact ties use smaller norm and finally negative direction.  No
        # near-equal candidate is accepted without the original improvement.
        candidate, record, sign = min(candidates, key=lambda pair: (
            _number(pair[1]), sum(v*v for v in pair[0]), pair[2]))
        tolerance = 1e-10*(1+abs(_number(now)))
        accepted = _number(record) < _number(now)-tolerance
        if accepted:
            state['current'] = candidate
        state['decisions'].append(dict(cursor=cursor, stage=stage,
            coordinate=coordinate, step=h, accepted=accepted,
            accepted_direction=sign if accepted else 0,
            before_objective=_number(now), after_objective=(
                _number(record) if accepted else _number(now)),
            evaluations=len(state['cache'])))
        state['next_coordinate'] += 1
        persist()
    end = state['cache'][_key(state['current'])]
    require(_number(end) <= _number(zero), 'CMA1 finite search increased objective')
    require(len(state['cache']) <= 97 and len(state['decisions']) == 48,
            'CMA1 incomplete fixed search')
    return state


def _fit(r, arm, response):
    path = OUT/'alignment'/r['id']/(arm+'.pt')
    partial = path.with_name(arm+'.partial.json')
    trace_path = path.with_name(arm+'.trace.parquet')
    fingerprint = response['fingerprint']
    if path.exists():
        info = read(path.with_suffix('.json'))
        require(info.get('fingerprint') == fingerprint and info.get('accepted') is True
                and info.get('policy') == POLICY, 'CMA1 accepted endpoint incompatible')
        require(trace_path.exists() and sha(trace_path) == info['trace_sha256'],
                'CMA1 accepted trace hash mismatch')
        result = artifact(path)
        require(result['delta'].shape == (12,) and
                torch.isfinite(result['delta']).all() and
                (result['delta'].abs() <= .25).all(), 'CMA1 sealed delta invalid')
        return result['delta']
    saved = None
    if partial.exists():
        checkpoint = read(partial)
        require(checkpoint.get('fingerprint') == fingerprint and
                checkpoint.get('policy') == POLICY, 'CMA1 partial endpoint incompatible')
        saved = checkpoint['state']
        require(checkpoint.get('state_sha256') == hashlib.sha256(
            json.dumps(saved, sort_keys=True, allow_nan=False).encode()).hexdigest(),
            'CMA1 partial search state checksum mismatch')

    def checkpoint(state):
        write(partial, dict(fingerprint=fingerprint, role_id=r['id'], arm=arm,
            policy=POLICY, state=state, accepted=False,
            state_sha256=hashlib.sha256(json.dumps(state, sort_keys=True,
                allow_nan=False).encode()).hexdigest()))

    state = coordinate_search(lambda d: task_response.objective(response, tensor(d)),
        saved, checkpoint,
        evaluate_many=lambda ds: task_response.objective_many(response, tensor(ds)))
    delta = tensor(state['current'])
    terminal = task_response.objective(response, delta)
    reference = state['cache'][_key(state['current'])]
    replay = task_response.independent_replay(response, delta)
    tolerance = 1e-10*(1+abs(terminal['objective']))
    errors = dict(stored=abs(terminal['objective']-reference['objective']),
                  cpu=abs(terminal['objective']-replay['objective']),
                  group_constant=abs(response['group_constant']-replay['group_constant']))
    require(max(errors.values()) <= tolerance, 'CMA1 terminal objective replay failed')
    frame = pd.DataFrame(state['trace'])
    save(frame, trace_path)
    audits = dict(fingerprint=fingerprint, role_id=r['id'], arm=arm,
        kind=response['kind'], mode=response['mode'], teacher=response['teacher']['path'],
        teacher_sha256=response['teacher']['sha256'], teacher_seen_C=True,
        kernel_content_out=True, policy=POLICY, accepted=True,
        acceptance='fixed-search-complete-not-stationarity',
        contents=response['contents'], visits=response['visits'], M=M_TRAIN,
        candidate_evaluations=len(state['cache']), maximum_evaluations=97,
        accepted_updates=sum(int(v['accepted']) for v in state['decisions']),
        zero_delta=bool(torch.equal(delta, torch.zeros_like(delta))),
        objective_zero=state['cache'][_key([0.]*12)], objective_end=terminal,
        independent_replay=replay, replay_error=errors, replay_tolerance=tolerance,
        decisions=state['decisions'], trace_sha256=sha(trace_path),
        actual_H_reads=0, actual_U_training_reads=0)
    put(path, dict(delta=delta, role_id=r['id'], arm=arm,
                   fingerprint=fingerprint, policy=POLICY), **audits)
    return delta


def fit_role(r, clouds=None):
    """Complete all three registered arms; never opens a query package."""
    import c_oof
    if clouds is None:
        clouds = c_oof.prepare(r)
    require(set(clouds) >= {'P', 'G'}, 'CMA1 P/G cloud packages missing')
    result = {}
    for arm, (kind, mode) in ARMS.items():
        guard()
        response = task_response.build(r, clouds[kind], kind, mode)
        result[arm] = _fit(r, arm, response)
    paths = [OUT/'alignment'/r['id']/(arm+'.pt') for arm in ARMS]
    write(OUT/'alignment'/r['id']/'complete.json', dict(passed=True, role_id=r['id'],
        arms=list(ARMS), endpoints=3, files={rel(p): sha(p) for p in paths},
        actual_H_reads=0, actual_U_training_reads=0))
    return result


def load_deltas(r):
    """Read only fully sealed, compatible three-arm endpoints for this role."""
    directory = OUT/'alignment'/r['id']
    seal = read(directory/'complete.json')
    require(seal.get('passed') is True and seal.get('role_id') == r['id'] and
            seal.get('arms') == list(ARMS) and seal.get('endpoints') == 3,
            'CMA1 alignment role seal incomplete')
    result = {}
    for arm in ARMS:
        path = directory/(arm+'.pt')
        require(rel(path) in seal['files'] and sha(path) == seal['files'][rel(path)],
                'CMA1 alignment role seal model hash mismatch')
        info = read(path.with_suffix('.json'))
        require(info.get('role_id') == r['id'] and info.get('arm') == arm and
                info.get('accepted') is True and info.get('policy') == POLICY,
                'CMA1 alignment endpoint metadata incompatible')
        trace = directory/(arm+'.trace.parquet')
        require(trace.exists() and sha(trace) == info.get('trace_sha256'),
                'CMA1 alignment trace changed after seal')
        model = artifact(path)
        require(model.get('role_id') == r['id'] and model.get('arm') == arm and
                model.get('policy') == POLICY and model.get('fingerprint') == info.get('fingerprint'),
                'CMA1 alignment endpoint payload incompatible')
        delta = model['delta']
        require(delta.is_cuda and delta.dtype == torch.float64 and delta.shape == (12,)
                and torch.isfinite(delta).all() and (delta.abs() <= .25).all(),
                'CMA1 sealed delta invalid')
        result[arm] = delta
    return result
