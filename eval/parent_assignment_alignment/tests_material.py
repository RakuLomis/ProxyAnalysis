"""PAD1 CUDA64 synthetic gates; no readers, optimizers or real input assets.

The metered runner alone calls ``run()``. Dense autograd and independently
streamed analytic CE/gradient/Gram/HVP use a fixed NONZERO parameter point.
"""
from common import *
import itertools
import assignment
import material


def _fixture():
    r = dict(id='PAD1-synthetic-role', sources=['s0', 's1', 's2'], target='target',
             missing=[2, 4], ptp_t=1.)
    records = []
    for label in r['missing']:
        for protocol in r['sources']:
            for content in range(4):
                for repeat in range(4):
                    key = '%d|%s|%d|%d' % (label, protocol, content, repeat)
                    records.append(dict(parent_token=hashlib.sha256(key.encode()).hexdigest(),
                        class_id=label, protocol=protocol, content_id='content-%d-%d' % (label, content)))
    meta = pd.DataFrame(records)
    gen = torch.Generator(device=device()).manual_seed(2026102701)
    original_x = torch.randn((832, 167), generator=gen, device=device(), dtype=torch.float64)
    original_y = torch.cat([torch.as_tensor([y for y in range(6) if y not in r['missing']],
                            device=device(), dtype=torch.long).repeat_interleave(16),
                            torch.as_tensor(meta.class_id.to_numpy(), device=device(),
                                            dtype=torch.long).repeat_interleave(8)])
    original_mass = torch.cat([original_x.new_full((64,), 1 / 96),
                               original_x.new_full((768,), 1 / 2304)])
    # C and every parent's views are scattered in the original PP row order.
    order = np.random.default_rng(7301).permutation(832)
    inverse = np.argsort(order)
    ix = torch.as_tensor(order, device=device(), dtype=torch.long)
    x, y, mass = original_x[ix], original_y[ix], original_mass[ix]
    rows = torch.as_tensor(inverse[64:].reshape(96, 8), device=device(), dtype=torch.long)
    crows = torch.as_tensor(inverse[:64], device=device(), dtype=torch.long)
    pm = mass[rows].sum(1)
    b = dict(datasets={'P': dict(x=x, y=y, mass=mass)},
             mu=torch.linspace(-.4, .7, 167, device=device(), dtype=torch.float64),
             scale=torch.linspace(.3, 2.1, 167, device=device(), dtype=torch.float64), t=1.)
    fp = material.fingerprint(x, y, mass, b['mu'], b['scale'], b['t'])
    b['datasets']['P']['fingerprint'] = fp
    ctx = dict(meta=meta, parent_mass=pm, row_index=rows, C_rows=crows,
               U_rows=rows.reshape(-1), PP_fingerprint=fp,
               q=torch.randn((96, 3), generator=gen, device=device(), dtype=torch.float64))
    infos = {}
    for head in HEAD_KINDS:
        values = torch.randn((96, 167), generator=gen, device=device(), dtype=torch.float64) * .08
        correction = torch.empty_like(values)
        for _, part in meta.groupby('class_id', sort=True):
            take = torch.as_tensor(part.index.to_numpy(), device=device(), dtype=torch.long)
            w = pm[take] / pm[take].sum()
            correction[take] = values[take] - w @ values[take]
        infos[head] = dict(d=correction, g=correction + 3.,
                           linear=.4 * correction, nonlinear=.6 * correction)
    return r, b, ctx, infos, gen


def _reject(fn, label):
    try:
        fn()
    except RuntimeError:
        return True
    raise RuntimeError('PAD1 synthetic negative input accepted: ' + label)


@torch.enable_grad()
def _dense(theta, x, y, mass, t, vector):
    """Independent explicit-row autograd, including regularization once."""
    d = x.shape[1]
    parameters = theta.detach().clone().requires_grad_()
    logits = x @ parameters[:, :d].T + parameters[:, d]
    value = (F.cross_entropy(logits, y, reduction='none') * mass).sum()
    value = value + .0005 * (1 + t) * parameters[:, :d].square().sum()
    gradient = torch.autograd.grad(value, parameters, create_graph=True)[0]
    hvp = torch.autograd.grad((gradient * vector).sum(), parameters)[0]
    augmented = torch.cat([x, x.new_ones((len(x), 1))], 1)
    penalty = x.new_full((d + 1,), .001 * (1 + t)); penalty[-1] = 0.
    gram = augmented.T @ (mass[:, None] * augmented) / 6 + torch.diag(penalty)
    return dict(objective=value.detach(), gradient=gradient.detach(), hvp=hvp.detach(), gram=gram)


def _analytic(theta, chunks, t, vector):
    """Analytic derivatives on independent chunks, never autograd or logits averaging."""
    d = theta.shape[1] - 1
    objective = theta.new_zeros(()); gradient = torch.zeros_like(theta)
    hvp = torch.zeros_like(theta); gram = theta.new_zeros((d + 1, d + 1))
    for x, y, mass in chunks:
        logits = x @ theta[:, :d].T + theta[:, d]
        objective = objective + (mass * (logits.logsumexp(1) - logits.gather(1, y[:, None]).squeeze(1))).sum()
        probability = logits.softmax(1)
        error = (probability - F.one_hot(y, 6)) * mass[:, None]
        gradient = gradient + torch.cat([error.T @ x, error.sum(0)[:, None]], 1)
        tangent = x @ vector[:, :d].T + vector[:, d]
        curved = probability * (tangent - (probability * tangent).sum(1, keepdim=True)) * mass[:, None]
        hvp = hvp + torch.cat([curved.T @ x, curved.sum(0)[:, None]], 1)
        augmented = torch.cat([x, x.new_ones((len(x), 1))], 1)
        gram = gram + augmented.T @ (mass[:, None] * augmented) / 6
    objective = objective + .0005 * (1 + t) * theta[:, :d].square().sum()
    gradient[:, :d] += .001 * (1 + t) * theta[:, :d]
    hvp[:, :d] += .001 * (1 + t) * vector[:, :d]
    penalty = theta.new_full((d + 1,), .001 * (1 + t)); penalty[-1] = 0.
    return dict(objective=objective, gradient=gradient, hvp=hvp, gram=gram + torch.diag(penalty))


def _marg_chunks(b, ctx, correction, assigned, *, duplicate=1):
    """Independent source-block expansion; this order differs from material.build."""
    data = b['datasets']['P']; x, y, mass = data['x'], data['y'], data['mass']
    rows, crows = ctx['row_index'], ctx['C_rows']
    yield x[crows], y[crows], mass[crows]
    for group in assigned['marg_groups']:
        donor = group.repeat_interleave(duplicate)
        source = rows[group]
        values = x[source][:, None, :, :] + correction[donor][None, :, None, :]
        labels = y[source][:, None, :].expand(16, len(donor), 8)
        weights = mass[source][:, None, :].expand(16, len(donor), 8) / len(donor)
        yield values.reshape(-1, 167), labels.reshape(-1), weights.reshape(-1)


def _compare(left, right, label):
    return {key: relative(left[key], right[key], 'PAD1 ' + label + ' ' + key)
            for key in ['objective', 'gradient', 'hvp', 'gram']}


def risk_replay(x, y, mass, t, chunk=256):
    """Read-free fixed-parameter MARG gate for each actual pilot material.

    Dense regularized CE/autograd is checked against independently streamed
    analytic objective, original gradient, preconditioner Gram and Hessian
    vector product. No parameter update, optimizer, file or H access occurs.
    Objective/gradient errors are absolute; Gram/HVP also carry relative gates
    because original standardized coordinates can have different magnitudes.
    """
    guard()
    require(x.shape == (12352, 167) and x.is_cuda and x.dtype == torch.float64
            and y.shape == mass.shape == (12352,) and y.dtype == torch.long
            and mass.dtype == torch.float64 and y.device == mass.device == x.device,
            'PAD1 actual MARG fixed-parameter replay CUDA64 schema')
    require(isinstance(chunk, int) and chunk > 0 and bool(torch.isfinite(x).all())
            and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and abs(float(mass.sum()) - 1.) <= 1e-12,
            'PAD1 actual MARG replay finite inputs and global mass')
    coordinate = torch.arange(1, 1009, device=x.device, dtype=torch.float64).reshape(6, 168)
    theta = torch.sin(coordinate * .173) * .03
    vector = torch.cos(coordinate * .137) * .02
    dense = _dense(theta, x, y, mass, float(t), vector)

    def chunks():
        for start in range(0, len(x), chunk):
            guard()
            yield x[start:start + chunk], y[start:start + chunk], mass[start:start + chunk]

    independent = _analytic(theta, chunks(), float(t), vector)
    errors = _compare(independent, dense, 'actual MARG fixed nonzero parameter replay')
    absolute = {key: float((independent[key] - dense[key]).abs().max()) for key in errors}
    require(absolute['objective'] < 1e-10 and absolute['gradient'] < 1e-10,
            'PAD1 actual MARG original objective/gradient absolute replay gate')
    return dict(passed=True, rows=len(x), dimensions=x.shape[1], chunk_rows=chunk,
        fixed_nonzero_parameters=True, parameter_rule='sin(arange(1,1009)*.173)*.03',
        direction_rule='cos(arange(1,1009)*.137)*.02',
        relative_errors=errors, absolute_errors=absolute, tolerance=1e-10,
        maximum_relative_error=max(errors.values()),
        regularization_coefficient=.0005 * (1 + float(t)),
        regularization_added_once=True, bias_unpenalized=True,
        new_training=0, optimizer_calls=0, actual_H_reads=0, historical_payload_reads=0)


@torch.enable_grad()
def _permutation_expectation(gen):
    """n=4 exhaustive all-permutation and derangement risk/gradient identities."""
    n, views, d = 4, 2, 5
    x = torch.randn((n, views, d), generator=gen, device=device(), dtype=torch.float64)
    corrections = torch.randn((n, d), generator=gen, device=device(), dtype=torch.float64) * .2
    corrections -= corrections.mean(0)
    cx = torch.randn((2, d), generator=gen, device=device(), dtype=torch.float64)
    cy = torch.as_tensor([0, 1], device=device(), dtype=torch.long)
    theta = (torch.randn((6, d + 1), generator=gen, device=device(), dtype=torch.float64) * .07).requires_grad_()
    t = .25

    def risk(values, divisor):
        z = torch.cat([cx, values.reshape(-1, d)])
        yy = torch.cat([cy, torch.full((len(z) - 2,), 2, device=device(), dtype=torch.long)])
        mass = torch.cat([x.new_full((2,), 1 / 3), x.new_full((len(z) - 2,), 1 / (3 * n * views * divisor))])
        logits = z @ theta[:, :d].T + theta[:, d]
        return (mass * F.cross_entropy(logits, yy, reduction='none')).sum() + .0005 * (1 + t) * theta[:, :d].square().sum()

    perm_values, deranged = [], []
    identity = None
    for permutation in itertools.permutations(range(n)):
        donor = torch.as_tensor(permutation, device=device(), dtype=torch.long)
        value = risk(x + corrections[donor, None, :], 1)
        perm_values.append(value)
        if all(i != j for i, j in enumerate(permutation)):
            deranged.append(value)
        if tuple(permutation) == tuple(range(n)):
            identity = value
    marg = risk(x[:, None, :, :] + corrections[None, :, None, :], n)
    average = torch.stack(perm_values).mean()
    expected_no_self = identity / n + (n - 1) / n * torch.stack(deranged).mean()
    gradients = [torch.autograd.grad(v, theta, retain_graph=True)[0]
                 for v in [marg, average, expected_no_self]]
    return dict(permutations=len(perm_values), derangements=len(deranged),
        uniform_risk_error=relative(marg, average, 'PAD1 MARG exact uniform permutation risk'),
        uniform_gradient_error=relative(gradients[0], gradients[1], 'PAD1 MARG uniform permutation gradient'),
        derangement_identity_error=relative(marg, expected_no_self, 'PAD1 MARG self/no-self mixture identity'),
        derangement_gradient_error=relative(gradients[0], gradients[2], 'PAD1 MARG self/no-self gradient identity'))


def run():
    guard()
    require(torch.cuda.is_available(), 'PAD1 synthetic CUDA64 engineering runtime')
    r, b, ctx, infos, gen = _fixture()
    assigned = assignment.build(r, ctx['meta'], ctx['parent_mass'])
    # Metadata input row order cannot change any token-to-token assignment.
    order = np.random.default_rng(818).permutation(96)
    reordered = assignment.build(r, ctx['meta'].iloc[order].reset_index(drop=True), ctx['parent_mass'][order])
    require(assigned['audit']['assignment_sha256'] == reordered['audit']['assignment_sha256'],
            'PAD1 assignment invariant under metadata input row order')
    repeated = assignment.build(r, ctx['meta'], ctx['parent_mass'])
    require(assigned['audit'] == repeated['audit'], 'PAD1 repeated metadata-only assignment reproducibility')
    audits, marg_data = [], None
    for head in HEAD_KINDS:
        for policy in ('ID', *assignment.POLICIES, 'MARG'):
            guard(); arm = policy + '-' + head
            result = material.build(r, arm, b, ctx, infos, assigned)
            audits.append(result['audit'])
            require(result['audit']['rows'] == (12352 if policy == 'MARG' else 832),
                    'PAD1 each registered policy material has its declared row count')
            if head == HEAD_KINDS[0] and policy == 'MARG':
                marg_data = result
    require(len(audits) == 39, 'PAD1 three heads by thirteen policies')
    theta = torch.randn((6, 168), generator=gen, device=device(), dtype=torch.float64) * .03
    vector = torch.randn((6, 168), generator=gen, device=device(), dtype=torch.float64) * .02
    require(bool((theta != 0).any()), 'PAD1 derivative gate cannot use the zero parameter shortcut')
    dense = _dense(theta, marg_data['x'], marg_data['y'], marg_data['mass'], b['t'], vector)
    streamed = _analytic(theta, _marg_chunks(b, ctx, infos[HEAD_KINDS[0]]['d'], assigned), b['t'], vector)
    errors = _compare(streamed, dense, 'MARG block vs independent dense autograd')
    generic_replay = risk_replay(marg_data['x'], marg_data['y'], marg_data['mass'], b['t'])
    duplicated = _analytic(theta, _marg_chunks(b, ctx, infos[HEAD_KINDS[0]]['d'], assigned, duplicate=2), b['t'], vector)
    duplicate_errors = _compare(duplicated, dense, 'MARG duplicate donors with split mass')
    zero = dict(d=torch.zeros((96, 167), device=device(), dtype=torch.float64))
    zero_id = material.build(r, 'ID-' + HEAD_KINDS[0], b, ctx, zero, assigned)
    zero_marg = material.build(r, 'MARG-' + HEAD_KINDS[0], b, ctx, zero, assigned)
    require(torch.equal(zero_id['x'], b['datasets']['P']['x'])
            and zero_id['training_fingerprint'] == ctx['PP_fingerprint'],
            'PAD1 zero/CONST ID exact original PP material and fingerprint')
    data = b['datasets']['P']
    original_risk = _dense(theta, data['x'], data['y'], data['mass'], b['t'], vector)
    zero_risk = _dense(theta, zero_marg['x'], zero_marg['y'], zero_marg['mass'], b['t'], vector)
    zero_errors = _compare(zero_risk, original_risk, 'zero/CONST MARG same original PP risk')
    bad_meta = ctx['meta'].copy(); bad_meta.loc[0, 'parent_token'] = bad_meta.loc[1, 'parent_token']
    noncentered = dict(d=infos[HEAD_KINDS[0]]['d'] + 1.)
    invalid_mass = ctx['parent_mass'].clone(); invalid_mass[0] *= 2
    bad_bundle = dict(b, datasets={'P': dict(data, mass=data['mass'] * 2)})
    negative = dict(
        duplicate_parent=_reject(lambda: assignment.build(r, bad_meta, ctx['parent_mass']), 'duplicate parent'),
        unequal_parent_mass=_reject(lambda: assignment.build(r, ctx['meta'], invalid_mass), 'changed parent mass'),
        uncentered_head=_reject(lambda: material.build(r, 'ID-LIN', b, ctx, noncentered, assigned), 'head recentered incorrectly'),
        changed_row_mass=_reject(lambda: material.build(r, 'ID-LIN', bad_bundle, ctx, infos, assigned), 'original global mass'),
        unregistered_policy=_reject(lambda: material.build(r, 'MIX09-LIN', b, ctx, infos, assigned), 'unregistered mapping'))
    return dict(passed=True, synthetic_only=True, device='cuda:0', dtype='float64',
        policies=13, heads=3, materials=39, material_audits=audits,
        metadata_reorder_stable=True, metadata_repeated_stable=True,
        assignment_sha256=assigned['audit']['assignment_sha256'],
        MARG_nonzero_parameter_replay=errors, actual_MARG_replay_API=generic_replay,
        MARG_duplicate_donor_replay=duplicate_errors,
        zero_CONST_same_risk=zero_errors, exhaustive_permutation=_permutation_expectation(gen),
        negative_tests=negative, actual_H_reads=0, target_U_numeric_reads=0,
        historical_payload_reads=0, new_training=0, optimizer_calls=0)
