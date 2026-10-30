"""PAD1 synthetic statistics and global capability-contract tests.

Only ``run()`` executes work, under the caller's accounting clock.  Every
matrix, identity, receipt and classifier score used here is invented in memory;
no source package, historical tensor, H partition or training routine is used.
The barrier helper describes the future full-run schema, not a P0/P1 H grant.
"""
if __package__:
    from .common import *
else:
    from common import *


SEED = 20261026
DRAWS = 19
HEADS = ('LIN', 'LOCAL4', 'FOURIER8')
FOLDS, CONTENTS_PER_LABEL, REPEATS = 5, 5, 4
FAMILY = 9
TAIL = .05 / (2 * FAMILY)


def _close(actual, expected, name, tolerance=1e-12):
    a, b = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    require(a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all(),
            'PAD1 synthetic replay shape/finite: ' + name)
    error = float(np.abs(a - b).max()) if a.size else 0.
    require(error <= tolerance, 'PAD1 synthetic replay: ' + name)
    return error


def _inventory():
    expected = ['PP', 'RR', 'S', 'L-P']
    specifications = []
    for head in HEADS:
        identity = 'ID-' + head
        rep = ['REP' + str(k) + '-' + head for k in range(1, 4)]
        mix = ['MIX' + str(k).zfill(2) + '-' + head for k in range(1, 9)]
        marginal = 'MARG-' + head
        expected.extend([identity, *rep, *mix, marginal])
        for policy, members in [('REP', rep), ('MIX', mix), ('MARG', [marginal])]:
            specifications.append(dict(head=head, policy=policy, identity=identity, members=members,
                                       terms={identity: 1., **{a: -1. / len(members) for a in members}}))
    require(len(ARMS) == 43 and len(set(ARMS)) == 43 and set(ARMS) == set(expected),
            'PAD1 synthetic inventory contains exactly 43 registered rules')
    require(len(PROTOCOLS) == 4 and len(MASKS) == 3 and len(LABELS) == 6 and
            sorted(k for members in MASKS.values() for k in members) == list(range(6)) and
            all(len(members) == 2 for members in MASKS.values()), 'PAD1 fixed deployment/mask/classes')
    require(len(PRIMARY) == FAMILY and len({s['name'] for s in PRIMARY}) == FAMILY,
            'PAD1 exactly nine uniquely named comparisons')
    matched, coefficients = [], []
    for spec in PRIMARY:
        terms = spec['terms']
        require(bool(terms) and set(terms) <= set(ARMS) and
                all(np.isfinite(float(v)) and float(v) != 0 for v in terms.values()),
                'PAD1 registered multi-term comparison')
        candidates = [s for s in specifications if set(s['terms']) == set(terms) and
                      all(abs(float(terms[a]) - s['terms'][a]) <= 1e-15 for a in terms)]
        require(len(candidates) == 1, 'PAD1 comparison must be ID minus REP/MIX mean or MARG')
        matched.append(candidates[0])
        coefficients.append([float(terms.get(arm, 0.)) for arm in ARMS])
    require(len({(s['head'], s['policy']) for s in matched}) == FAMILY,
            'PAD1 all three policies for every head, without duplicates')
    coefficient = np.asarray(coefficients, dtype=float)
    require(np.max(np.abs(coefficient.sum(1))) <= 1e-15, 'PAD1 contrast coefficients sum to zero')
    return matched, coefficient


def _multiplicities():
    rng = np.random.default_rng(SEED)
    count = CONTENTS_PER_LABEL * len(LABELS)
    mass = np.zeros((DRAWS, count), dtype=np.int64)
    replay = np.zeros_like(mass)
    second_rng = np.random.default_rng(SEED)
    for label in range(len(LABELS)):
        indices = np.arange(label * CONTENTS_PER_LABEL, (label + 1) * CONTENTS_PER_LABEL)
        chosen = rng.choice(indices, size=(DRAWS, CONTENTS_PER_LABEL), replace=True)
        for column in range(CONTENTS_PER_LABEL):
            np.add.at(mass, (np.arange(DRAWS), chosen[:, column]), 1)
        independently_chosen = second_rng.choice(indices, size=(DRAWS, CONTENTS_PER_LABEL), replace=True)
        for content in indices:
            replay[:, content] = (independently_chosen == content).sum(1)
        require(np.all(mass[:, indices].sum(1) == CONTENTS_PER_LABEL),
                'PAD1 five whole content clusters per business in each draw')
    require(np.array_equal(mass, replay) and np.all(mass.sum(1) == count),
            'PAD1 exact shared business-stratified seed replay')
    return mass


def _cube():
    shape = (len(PROTOCOLS), len(MASKS), len(ARMS), len(LABELS) * CONTENTS_PER_LABEL)
    rng = np.random.default_rng(SEED + 101)
    prediction = rng.integers(0, len(LABELS), size=(*shape, REPEATS), dtype=np.int64)
    cube = np.zeros((*shape, len(LABELS), len(LABELS)), dtype=np.int64)
    indices = np.indices(prediction.shape)
    truth = indices[3] // CONTENTS_PER_LABEL
    np.add.at(cube, (indices[0], indices[1], indices[2], indices[3], truth, prediction), 1)
    require(np.all(cube.sum((-1, -2)) == REPEATS) and cube.sum() == 61920,
            'PAD1 invented complete 43-rule prediction matrix')
    return cube


def _f1_numpy(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    return np.divide(2. * diagonal, denominator, out=np.zeros_like(diagonal, dtype=float),
                     where=denominator > 0)


def _u_numpy(cm):
    f1 = _f1_numpy(cm)
    selected = [np.take(f1[..., gi, :, :], members, axis=-1).mean(-1)
                for gi, members in enumerate(MASKS.values())]
    return np.stack(selected, axis=-2).mean(axis=(-3, -2))


def _u_cuda(cm):
    diagonal = torch.diagonal(cm, dim1=-2, dim2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    f1 = torch.where(denominator > 0, 2 * diagonal / denominator, torch.zeros_like(diagonal))
    selected = [f1[..., gi, :, :].index_select(-1, tensor(members, dtype=torch.long)).mean(-1)
                for gi, members in enumerate(MASKS.values())]
    return torch.stack(selected, dim=-2).mean(dim=(-3, -2))


def _scalar_replay(cube, multiplicities):
    output = np.zeros((len(multiplicities), len(ARMS)), dtype=float)
    for draw, mass in enumerate(multiplicities):
        for pi in range(len(PROTOCOLS)):
            for gi, members in enumerate(MASKS.values()):
                for ai in range(len(ARMS)):
                    cm = np.tensordot(mass, cube[pi, gi, ai], axes=1)
                    total = 0.
                    for label in members:
                        denominator = int(cm[label].sum()) + int(cm[:, label].sum())
                        total += 2 * int(cm[label, label]) / denominator if denominator else 0.
                    output[draw, ai] += total / (len(PROTOCOLS) * len(MASKS) * len(members))
    return output


def _nonlinear_metrics():
    missing = list(MASKS.values())[0]
    label, other = missing
    seen = next(k for k in range(len(LABELS)) if k not in missing)
    matrices = np.zeros((3, len(LABELS), len(LABELS)), dtype=np.int64)
    matrices[:, other, other] = 4
    matrices[0, label, label] = 4
    matrices[1, label, label], matrices[1, label, seen] = 1, 9
    matrices[2, label, label], matrices[2, seen, label] = 3, 7
    mean_f1 = float(_f1_numpy(matrices)[:, missing].mean())
    pooled_f1 = float(_f1_numpy(matrices.sum(0))[missing].mean())
    require(abs(mean_f1 - pooled_f1) > 1e-3, 'PAD1 mean model F1 must not pool model matrices')
    mix = matrices[np.arange(8) % 3]
    mix_mean = float(_f1_numpy(mix)[:, missing].mean())
    mix_pooled = float(_f1_numpy(mix.sum(0))[missing].mean())
    require(abs(mix_mean - mix_pooled) > 1e-3, 'PAD1 eight-model mean must not pool matrices')
    full = np.eye(len(LABELS), dtype=np.int64) * 4
    full[seen, label] = 3
    _close(_f1_numpy(full)[missing].mean(), .5 * (8. / 11 + 1), 'full matrix retains C-to-U false positives')
    require(np.array_equal(_f1_numpy(np.zeros_like(full)), np.zeros(len(LABELS))),
            'PAD1 zero-denominator F1 is zero')
    true_probability = np.asarray([.99, .01, .70])
    probabilities = np.repeat(((1 - true_probability) / 5)[:, None], len(LABELS), axis=1)
    probabilities[:, label] = true_probability
    truth = np.eye(len(LABELS))[label]
    mean_ce = float(-np.log(true_probability).mean())
    ensemble_ce = float(-np.log(probabilities.mean(0)[label]))
    mean_brier = float(((probabilities - truth) ** 2).sum(1).mean())
    ensemble_brier = float(((probabilities.mean(0) - truth) ** 2).sum())
    require(mean_ce - ensemble_ce > .1 and mean_brier - ensemble_brier > .01,
            'PAD1 mean CE/Brier must not be probability-ensemble metrics')
    return dict(mean_three_F1=mean_f1, pooled_three_F1=pooled_f1,
                mean_eight_F1=mix_mean, pooled_eight_F1=mix_pooled,
                mean_CE=mean_ce, ensemble_CE=ensemble_ce,
                mean_Brier=mean_brier, ensemble_Brier=ensemble_brier)


def _flip_inventory():
    pairs = []
    for head in HEADS:
        identity = 'ID-' + head
        references = ['REP' + str(k) + '-' + head for k in range(1, 4)]
        references += ['MIX' + str(k).zfill(2) + '-' + head for k in range(1, 9)]
        references += ['MARG-' + head, 'PP', 'RR', 'S', 'L-P']
        pairs.extend((identity, arm) for arm in references)
        pairs.append(('MARG-' + head, 'PP'))
    require(len(pairs) == len(set(pairs)) == 51 and
            all(a in ARMS and b in ARMS and a != b for a, b in pairs),
            'PAD1 exactly 51 prespecified directed error comparisons')
    rows = len(pairs) * FOLDS * len(PROTOCOLS) * len(MASKS) * 24
    require(rows == 73440, 'PAD1 fixed 51-pair role-visit ledger size')
    return dict(passed=True, pairs=len(pairs), role_visit_rows=rows)


def _barrier_schema(kind, receipt, role_ids, expected_digest):
    """Pure schema contract: intentionally contains no file/source operation."""
    require(kind in {'H-post', 'H-label'}, 'PAD1 H-pre and target-U capabilities do not exist')
    roles = len(PROTOCOLS) * len(MASKS) * FOLDS
    endpoints = roles * len(ARMS)
    require(receipt.get('passed') is True and receipt.get('contract_sha256') == expected_digest and
            receipt.get('roles') == roles and receipt.get('arms') == len(ARMS) and
            receipt.get('endpoints') == endpoints and bool(receipt.get('files')) and
            receipt.get('H_pre_reads') == 0 and receipt.get('target_U_training_numeric_reads') == 0,
            'PAD1 complete global barrier inventory/capabilities')
    if kind == 'H-post':
        require(receipt.get('trained_classifiers') == roles * 36 and receipt.get('reused') == roles * 7,
                'PAD1 all 2160 new and 420 historical models must precede H-post')
        registry = receipt.get('endpoint_registry', [])
        require(len(registry) == endpoints and
                {(entry['role_id'], entry['arm']) for entry in registry} ==
                {(rid, arm) for rid in role_ids for arm in ARMS}, 'PAD1 complete unique endpoint registry')
        for entry in registry:
            require(receipt['files'].get(entry['path']) == entry['sha256'] and
                    entry['metadata'] in receipt['files'], 'PAD1 classifier and metadata bound to global seal')
    else:
        require(receipt.get('rows') == endpoints * 24 and receipt.get('new_rows') == roles * 36 * 24 and
                receipt.get('historical_rows') == roles * 7 * 24 and receipt.get('H_labels_read') is False and
                receipt.get('models_complete_sha256') == expected_digest,
                'PAD1 all 61920 predictions must precede H labels')
    return True


def _barriers():
    role_ids = ['synthetic-role-' + str(k) for k in range(len(PROTOCOLS) * len(MASKS) * FOLDS)]
    digest, files, registry = 'synthetic-digest', {}, []
    for rid in role_ids:
        for arm in ARMS:
            entry = dict(role_id=rid, arm=arm, path='synthetic/' + rid + '/' + arm + '.pt',
                         metadata='synthetic/' + rid + '/' + arm + '.json', sha256=digest)
            registry.append(entry); files[entry['path']] = files[entry['metadata']] = digest
    shared = dict(passed=True, contract_sha256=digest, roles=len(role_ids), arms=len(ARMS),
                  endpoints=len(role_ids) * len(ARMS), H_pre_reads=0, target_U_training_numeric_reads=0)
    models = dict(shared, trained_classifiers=2160, reused=420, endpoint_registry=registry, files=files)
    predictions = dict(shared, rows=61920, new_rows=51840, historical_rows=10080,
                       H_labels_read=False, models_complete_sha256=digest, files={'synthetic-predictions': digest})
    require(_barrier_schema('H-post', models, role_ids, digest) and
            _barrier_schema('H-label', predictions, role_ids, digest), 'PAD1 complete invented barriers accepted')
    cases = []

    def deny(name, kind, receipt):
        reached_projection = False
        try:
            _barrier_schema(kind, receipt, role_ids, digest)
            reached_projection = True
        except RuntimeError:
            cases.append(name)
        require(not reached_projection, 'PAD1 denied capability cannot reach a projection: ' + name)

    for kind in ['H-pre', 'target-U-pre', 'target-U-post']:
        deny(kind, kind, models)
    for field, value in [('trained_classifiers', 2159), ('reused', 419), ('endpoints', 2579),
                         ('arms', 42), ('roles', 59), ('passed', False), ('contract_sha256', 'wrong'),
                         ('H_pre_reads', 1), ('target_U_training_numeric_reads', 1)]:
        deny('models-' + field, 'H-post', dict(models, **{field: value}))
    deny('models-partial-registry', 'H-post', dict(models, endpoint_registry=registry[:-1]))
    deny('models-duplicate-registry', 'H-post', dict(models, endpoint_registry=registry[:-1] + registry[:1]))
    unbound = dict(files); del unbound[registry[0]['path']]
    deny('models-unbound-payload', 'H-post', dict(models, files=unbound))
    unbound = dict(files); del unbound[registry[0]['metadata']]
    deny('models-unbound-metadata', 'H-post', dict(models, files=unbound))
    for field, value in [('rows', 61919), ('new_rows', 51839), ('historical_rows', 10079),
                         ('H_labels_read', True), ('models_complete_sha256', 'wrong'), ('files', {})]:
        deny('predictions-' + field, 'H-label', dict(predictions, **{field: value}))
    return dict(passed=True, complete_barriers=2, denied_cases=cases,
                logical_endpoints=2580, prediction_rows=61920, source_projections=0,
                synthetic_contract_only=True)


def run():
    """Run only under the caller's metered CUDA64 engineering stage."""
    guard()
    matched, coefficient = _inventory()
    require(torch.cuda.is_available(), 'PAD1 synthetic statistics require CUDA64; no CPU fallback')
    multiplicities, cube = _multiplicities(), _cube()
    confusion = np.einsum('bc,pgacij->bpgaij', multiplicities, cube)
    boot_numpy, point_numpy = _u_numpy(confusion), _u_numpy(cube.sum(3))
    errors = {'scalar_bootstrap': _close(boot_numpy, _scalar_replay(cube, multiplicities), 'scalar bootstrap')}
    with torch.no_grad():
        guard()
        cuda_cube, cuda_mass = tensor(cube), tensor(multiplicities)
        require(cuda_cube.is_cuda and cuda_mass.is_cuda and
                cuda_cube.dtype == cuda_mass.dtype == torch.float64, 'PAD1 actual synthetic CUDA64 arrays')
        cuda_cm = torch.einsum('bc,pgacij->bpgaij', cuda_mass, cuda_cube)
        errors['confusion'] = _close(cuda_cm.cpu().numpy(), confusion, 'CUDA full six-class matrices')
        boot_cuda = _u_cuda(cuda_cm)
        point_cuda = _u_cuda(cuda_cube.sum(3))
        errors['bootstrap'] = _close(boot_cuda.cpu().numpy(), boot_numpy, 'CUDA shared-content bootstrap')
        errors['point'] = _close(point_cuda.cpu().numpy(), point_numpy, 'CUDA five-fold pooled point')
        contrasts_cuda = (boot_cuda @ tensor(coefficient).T).cpu().numpy()
    contrasts_numpy = boot_numpy @ coefficient.T
    independent = np.column_stack([boot_numpy[:, ARMS.index(s['identity'])] -
                                  boot_numpy[:, [ARMS.index(a) for a in s['members']]].mean(1)
                                  for s in matched])
    errors['multi_term_contrasts'] = _close(contrasts_numpy, independent, 'independent ID minus finite means')
    errors['cuda_contrasts'] = _close(contrasts_cuda, independent, 'CUDA multi-term comparisons')
    errors['common_offset'] = _close((boot_numpy + .125) @ coefficient.T, contrasts_numpy,
                                     'common offset cancels in registered contrasts')
    intervals = np.quantile(contrasts_numpy, [TAIL, 1 - TAIL], axis=0)
    errors['intervals'] = _close(intervals, np.quantile(independent, [TAIL, 1 - TAIL], axis=0),
                                'registered nine-test intervals')
    point_contrasts = point_numpy @ coefficient.T
    require(intervals.shape == (2, FAMILY) and np.isfinite(point_contrasts).all(),
            'PAD1 nine finite Bonferroni comparisons')
    return dict(passed=True, synthetic_only=True, arms=len(ARMS), primary_family=FAMILY,
                bootstrap_draws=DRAWS, formal_bootstrap_draws=10000, bootstrap_seed=SEED,
                coverage=1 - .05 / FAMILY, quantiles=[TAIL, 1 - TAIL], global_contents=30,
                deployments=len(PROTOCOLS), masks=len(MASKS), classes=len(LABELS),
                logical_endpoints=2580, prediction_rows=61920, different_visits=480,
                maximum_replay_error=max(errors.values()), errors=errors, cuda64_checked=True,
                nonlinear_metric_examples=_nonlinear_metrics(), flip_inventory=_flip_inventory(),
                barriers=_barriers(),
                comparison_names=[s['name'] for s in PRIMARY],
                conditional_on_fixed_models_and_finite_assignments=True,
                H_reads=0, target_U_training_numeric_reads=0, historical_tensor_loads=0,
                new_training=0, no_source_or_H_reads=True)
