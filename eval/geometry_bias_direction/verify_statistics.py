"""Independent GBD1 NumPy statistics replay, no model or raw H loader."""
if __package__:
    from .common import *
    from . import evaluate as ev
else:
    from common import *
    import evaluate as ev


def _f1(cm):
    d = np.diagonal(cm, axis1=-2, axis2=-1)
    n = cm.sum(-1) + cm.sum(-2)
    return np.divide(2 * d, n, out=np.zeros_like(d, dtype=float), where=n > 0)


def _estimand(cm):
    f = _f1(cm)
    selected = [np.take(f[:, :, index], missing, axis=-1).mean(-1)
                for index, missing in enumerate(MASKS.values())]
    return np.stack(selected, axis=2).mean(axis=(1, 2))


def _close(actual, expected, name, tolerance=1e-12):
    a, b = np.asarray(actual, float), np.asarray(expected, float)
    require(a.shape == b.shape, 'Independent statistical dimensions: ' + name)
    error = float(np.max(np.abs(a - b))) if a.size else 0.
    require(np.isfinite(error) and error <= tolerance, 'Independent statistical values: ' + name)
    return error


def synthetic_test():
    """Small synthetic CUDA bootstrap/interaction/false-positive check."""
    tick = time.perf_counter()
    generator = np.random.default_rng(71714)
    cube = generator.integers(0, 5, size=(4, 3, len(ARMS), 30, 6, 6), dtype=np.int64)
    contents = ['synthetic-content-' + str(i) for i in range(30)]
    mapping = {c: LABELS[i // 5] for i, c in enumerate(contents)}
    mult = ev.content_multiplicities(contents, mapping, draws=19, seed=71715)
    cuda = ev.bootstrap_cuda(cube, mult, chunk=6)
    numpy = _estimand(np.einsum('bc,pgacij->bpgaij', mult, cube))
    error = _close(cuda, numpy, 'synthetic 32-arm content bootstrap')
    ix = {a: ARMS.index(a) for a in ARMS}
    direct = numpy[:, ix['P-ONE-E-B5']] - numpy[:, ix['P-ONE-E-F']]
    direct -= numpy[:, ix['P-ONE-M-B5']] - numpy[:, ix['P-ONE-M-F']]
    terms = ev.families()['mechanism'][3]['terms']
    interaction = _close(ev.contrast_values(cuda, terms), direct, 'synthetic four-column interaction')
    cm = np.eye(6, dtype=int) * 4
    cm[0, 2] = 3
    require(abs(float(_f1(cm)[MASKS['G0']].mean()) - .5 * (8 / 11 + 1)) <= 1e-14,
            'C-to-U false positives remain in F1_U')
    return dict(passed=True, synthetic_only=True, draws=19, arms=len(ARMS),
                bootstrap_max_error=error, interaction_max_error=interaction,
                no_source_or_H_reads=True, seconds=time.perf_counter() - tick)


def run(d=None):
    root = OUT / 'statistics'
    marker = root / 'complete.json'
    receipt = read(marker)
    require(receipt['passed'] and receipt['rows'] == 46080 and receipt['logical_endpoints'] == 1920 and
            receipt['arms'] == 32 and receipt['mechanism_comparisons'] == 6 and
            receipt['business_comparisons'] == 3, 'Complete GBD1 statistical inventory')
    for key, digest in receipt['files'].items():
        require(sha(ROOT / key) == digest, 'Independent fresh statistical file hash')
    if d is None:
        p = OUT / 'predictions/scored-visits.parquet'
        require(p.exists(), 'No frozen scored predictions; raw H fallback forbidden')
        scoring_receipt = OUT / 'predictions/scoring-input-complete.json'
        if scoring_receipt.exists():
            sealed(scoring_receipt)
        d = pd.read_parquet(p)
    ev._validate(d)
    roles = contract()['roles']
    require({r['id'] for r in roles} == set(d.role_id), 'Independent registered sixty roles')
    for role in roles:
        a = d[d.role_id == role['id']]
        require(set(a.target) == {role['target']} and set(a.group) == {role['group']}, 'Independent role route')
        require(set(a.content_id) == set(role['validation_contents']) and
                not set(a.content_id) & set(role['train_contents']), 'Independent content isolation')
    contents = sorted(d.content_id.unique())
    cindex = {c: i for i, c in enumerate(contents)}
    mapping = d.groupby('content_id').label_id.first().to_dict()
    labels = dict(zip(LABELS, range(6)))
    cube = np.zeros((4, 3, len(ARMS), 30, 6, 6), dtype=np.int64)
    summaries, classes, confusions, crossings = [], [], [], []
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [y for y in range(6) if y not in missing]
            for ai, arm in enumerate(ARMS):
                a = d[(d.target == target) & (d.group == group) & (d.arm == arm)]
                yy = a.label_id.map(labels).to_numpy(int)
                pp = a.prediction.to_numpy(int)
                for content, truth, prediction in zip(a.content_id, yy, pp):
                    cube[pi, gi, ai, cindex[content], truth, prediction] += 1
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Independent four repetitions/content')
                cm = cube[pi, gi, ai].sum(0)
                f = _f1(cm)
                prob, logp = a[ev.PROB_COLS].to_numpy(float), a[ev.LOGP_COLS].to_numpy(float)
                ce = -logp[np.arange(len(a)), yy]
                brier = ((prob - np.eye(6)[yy]) ** 2).sum(1)
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    keep = np.isin(yy, members)
                    wrong = keep & (yy != pp)
                    row['F1_all' if not suffix else 'F1' + suffix] = float(f[members].mean())
                    row['accuracy' + suffix] = float((yy[keep] == pp[keep]).mean())
                    row['CE' + suffix] = float(ce[keep].mean())
                    row['Brier' + suffix] = float(brier[keep].mean())
                    row['errors' + suffix] = int(wrong.sum())
                    row['max_CE' + suffix] = float(ce[keep].max())
                    row['wrong_confidence' + suffix] = float(prob.max(1)[wrong].mean()) if wrong.any() else 0.
                summaries.append(row)
                for k in range(6):
                    classes.append(dict(target=target, group=group, arm=arm, label_id=LABELS[k],
                                        truth=k, scope='U' if k in missing else 'C', F1=float(f[k])))
                    for j in range(6):
                        confusions.append(dict(target=target, group=group, arm=arm,
                                               true_label=k, predicted_label=j, count=int(cm[k, j])))
                crossings.append(dict(target=target, group=group, arm=arm,
                    U_correct=int(np.diag(cm)[missing].sum()), C_correct=int(np.diag(cm)[seen].sum()),
                    U_to_C=int(cm[np.ix_(missing, seen)].sum()), C_to_U=int(cm[np.ix_(seen, missing)].sum()),
                    U_to_U_error=int(cm[np.ix_(missing, missing)].sum() - np.diag(cm)[missing].sum()),
                    C_to_C_error=int(cm[np.ix_(seen, seen)].sum() - np.diag(cm)[seen].sum())))
    summary = pd.DataFrame(summaries)
    names = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[names].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[names].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    errors = {}
    for name, expected, keys in [('deployment-mask', summary, ['target', 'group', 'arm']),
                                 ('pooled', pooled, ['arm']), ('deployment', deployment, ['target', 'arm'])]:
        a = pd.read_parquet(root / (name + '.parquet')).sort_values(keys).reset_index(drop=True)
        b = expected.sort_values(keys).reset_index(drop=True)
        require(a[keys].equals(b[keys]), 'Independent statistical table keys')
        cols = [c for c in b if c not in keys]
        errors[name] = _close(a[cols], b[cols], name)
    for name, expected in [('confusion', pd.DataFrame(confusions)), ('C-U-crossings', pd.DataFrame(crossings))]:
        require(pd.read_parquet(root / (name + '.parquet')).equals(expected), 'Independent complete confusion/crossing replay')
    a, b = pd.read_parquet(root / 'classes.parquet'), pd.DataFrame(classes)
    require(a.drop(columns='F1').equals(b.drop(columns='F1')), 'Independent business scope labels')
    errors['classes'] = _close(a.F1, b.F1, 'class F1')
    rng = np.random.default_rng(ev.SEED)
    mult = np.zeros((ev.DRAWS, 30), dtype=np.int64)
    for business in LABELS:
        indices = np.asarray([i for i, c in enumerate(contents) if mapping[c] == business], dtype=int)
        chosen = rng.choice(indices, size=(ev.DRAWS, 5), replace=True)
        for index in indices:
            mult[:, index] = (chosen == index).sum(1)
    saved_mult = pd.read_parquet(root / 'bootstrap-multiplicities.parquet')
    require(saved_mult.columns.tolist() == ['draw', *contents] and np.array_equal(saved_mult[contents], mult),
            'Independent shared content resampling')
    boot = []
    for start in range(0, ev.DRAWS, 128):
        guard()
        boot.append(_estimand(np.einsum('bc,pgacij->bpgaij', mult[start:start + 128], cube)))
    bootstrap = np.concatenate(boot)
    saved = pd.read_parquet(root / 'bootstrap.parquet')
    require(saved.columns.tolist() == ['draw', *ARMS], 'Independent bootstrap arm order')
    errors['bootstrap'] = _close(saved[ARMS], bootstrap, 'independent 10000-draw bootstrap')
    point = _estimand(cube.sum(3)[None])[0]
    interval_errors = {}
    for name, specs in ev.families().items():
        family = read(root / ('primary-' + name + '.json'))
        tail = .05 / (2 * len(specs))
        require(family['family'] == len(specs) and family['draws'] == 10000 and family['seed'] == 20261024 and
                abs(family['coverage'] - (1 - .05 / len(specs))) <= 1e-15, 'Independent family policy')
        require([r['name'] for r in family['comparisons']] == [s['name'] for s in specs], 'Independent contrast names/order')
        maximum = 0.
        for result, spec in zip(family['comparisons'], specs):
            require(result['terms'] == spec['terms'], 'Independent contrast coefficients')
            # Deliberately do not call producer contrast_values here.
            draws = np.zeros(ev.DRAWS, dtype=float)
            value = 0.
            for arm, coefficient in spec['terms'].items():
                draws += float(coefficient) * bootstrap[:, ARMS.index(arm)]
                value += float(coefficient) * point[ARMS.index(arm)]
            low, high = np.quantile(draws, [tail, 1 - tail])
            maximum = max(maximum, _close([result['delta_F1_U'], result['CI_low'], result['CI_high']],
                                         [value, low, high], 'independent linear contrast interval'))
            require(result['positive_increment'] == bool(low > 0) and result['negative_increment'] == bool(high < 0),
                    'Independent interval conclusion')
        interval_errors[name] = maximum
    cost = read(root / 'C-cost.json')
    base = summary[summary.arm == 'S'].set_index(['target', 'group'])
    for result in cost['arms']:
        a = summary[summary.arm == result['arm']].set_index(['target', 'group'])
        delta = base.F1_C - a.F1_C
        by = delta.groupby('target').mean().to_dict()
        _close(result['overall_C_F1_cost'], delta.mean(), 'Overall C practice cost')
        _close([result['deployment_C_cost'][p] for p in PROTOCOLS], [by[p] for p in PROTOCOLS], 'Deployment C cost')
        require(result['passed'] == bool(delta.mean() <= .01 and max(by.values()) <= .02), 'C practice-screen flag')
    flips = pd.read_parquet(root / 'error-flips.parquet')
    require(set(zip(flips.candidate, flips.reference)) == set(ev._error_pairs()), 'Registered flip contrast coverage')
    for (candidate, reference), f in flips.groupby(['candidate', 'reference'], sort=False):
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one').sort_values(['role_id', 'visit_id'])
        f = f.sort_values(['role_id', 'visit_id'])
        yy = a.label_id_a.map(labels).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy(int) == yy, a.prediction_b.to_numpy(int) == yy
        require(len(f) == 1440 and np.array_equal(f.repaired, ac & ~bc) and
                np.array_equal(f.added_error, ~ac & bc) and
                np.array_equal(f.changed, a.prediction_a.to_numpy() != a.prediction_b.to_numpy()), 'Independent error flips')
    result = dict(passed=True, verifier='GBD1-independent-NumPy-statistics-v1', rows=len(d),
        roles=60, logical_endpoints=1920, arms=32, different_visits=480, contents=30,
        bootstrap_draws=ev.DRAWS, bootstrap_seed=ev.SEED, mechanism_family=6, business_family=3,
        errors=errors, interval_max_errors=interval_errors, H_pre_reads=0,
        raw_H_feature_reads=0, target_U_training_numeric_reads=0, new_training=False,
        statistics_complete_sha256=sha(marker))
    write(OUT / 'verification/statistics-complete.json', result)
    return result
