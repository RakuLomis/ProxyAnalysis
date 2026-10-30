"""Independent NumPy replay of frozen MGD1 statistics, no H package reader."""
if __package__:
    from .common import *
    from . import evaluate as ev
else:
    from common import *
    import evaluate as ev


def _f1(cm):
    den = cm.sum(-1) + cm.sum(-2)
    diag = np.diagonal(cm, axis1=-2, axis2=-1)
    return np.divide(2 * diag, den, out=np.zeros_like(diag, dtype=float), where=den > 0)


def _estimand(cm):
    f = _f1(cm)
    values = [np.take(f[:, :, i], missing, axis=-1).mean(-1) for i, missing in enumerate(MASKS.values())]
    return np.stack(values, axis=2).mean(axis=(1, 2))


def _close(a, b, description, tolerance=1e-12):
    a, b = np.asarray(a, float), np.asarray(b, float)
    require(a.shape == b.shape, 'Independent dimensions: ' + description)
    error = float(np.max(np.abs(a - b))) if a.size else 0.
    require(np.isfinite(error) and error <= tolerance, 'Independent values: ' + description)
    return error


def synthetic_test():
    tick = time.perf_counter()
    rng = np.random.default_rng(242814)
    cube = rng.integers(0, 5, size=(4, 3, len(ARMS), 30, 6, 6), dtype=np.int64)
    contents = ['synthetic-' + str(i) for i in range(30)]
    mapping = {c: LABELS[i // 5] for i, c in enumerate(contents)}
    mult = ev.content_multiplicities(contents, mapping, draws=17, seed=242815)
    actual = ev.bootstrap_cuda(cube, mult, chunk=5)
    expected = _estimand(np.einsum('bc,pgacij->bpgaij', mult, cube))
    error = _close(actual, expected, 'synthetic ten-arm shared content bootstrap')
    index = {a: ARMS.index(a) for a in ARMS}
    direct = expected[:, index['RR']] - expected[:, index['PR']] - expected[:, index['RP']] + expected[:, index['PP']]
    interaction = _close(ev.contrast_values(actual, ev.contrasts()[3]['terms']), direct,
                         'registered RR-PR-RP+PP interaction sign')
    cm = np.eye(6, dtype=int) * 4
    cm[0, 2] = 3
    require(abs(float(_f1(cm)[MASKS['G0']].mean()) - .5 * (8 / 11 + 1)) <= 1e-14,
            'Full matrix preserves C-to-U false positives')
    return dict(passed=True, synthetic_only=True, draws=17, arms=len(ARMS),
        bootstrap_max_error=error, interaction_max_error=interaction, no_source_or_H_reads=True,
        seconds=time.perf_counter() - tick)


def run(df=None):
    root = OUT / 'statistics'
    receipt = sealed(root / 'complete.json')
    require(receipt['rows'] == 14400 and receipt['logical_endpoints'] == 600 and receipt['arms'] == 10 and
            receipt['mechanism_comparisons'] == 7, 'Complete MGD1 statistics inventory')
    for key, digest in receipt['files'].items():
        require(sha(ROOT / key) == digest, 'Fresh independent statistics hash')
    if df is None:
        sealed(OUT / 'predictions/scoring-input-complete.json')
        df = pd.read_parquet(OUT / 'predictions/scored-visits.parquet')
    ev.validate(df)
    d = df
    contents = sorted(d.content_id.unique())
    labels = dict(zip(LABELS, range(6)))
    mapping = d.groupby('content_id').label_id.first().to_dict()
    cindex = {c: i for i, c in enumerate(contents)}
    cube = np.zeros((4, 3, len(ARMS), 30, 6, 6), dtype=np.int64)
    summaries, classrows, confusions, crossings = [], [], [], []
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [j for j in range(6) if j not in missing]
            for ai, arm in enumerate(ARMS):
                a = d[(d.target == target) & (d.group == group) & (d.arm == arm)]
                yy, pred = a.label_id.map(labels).to_numpy(int), a.prediction.to_numpy(int)
                for content, truth, pp in zip(a.content_id, yy, pred):
                    cube[pi, gi, ai, cindex[content], truth, pp] += 1
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Independent four repetitions per content')
                cm = cube[pi, gi, ai].sum(0)
                f = _f1(cm)
                prob, logp = a[ev.PROB_COLS].to_numpy(float), a[ev.LOGP_COLS].to_numpy(float)
                ce = -logp[np.arange(len(a)), yy]
                brier = ((prob - np.eye(6)[yy]) ** 2).sum(1)
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    keep = np.isin(yy, members)
                    wrong = keep & (pred != yy)
                    row['F1_all' if not suffix else 'F1' + suffix] = float(f[members].mean())
                    row['accuracy' + suffix] = float((pred[keep] == yy[keep]).mean())
                    row['CE' + suffix] = float(ce[keep].mean())
                    row['Brier' + suffix] = float(brier[keep].mean())
                    row['errors' + suffix] = int(wrong.sum())
                    row['max_CE' + suffix] = float(ce[keep].max())
                    row['wrong_confidence' + suffix] = float(prob.max(1)[wrong].mean()) if wrong.any() else 0.
                summaries.append(row)
                for k in range(6):
                    classrows.append(dict(target=target, group=group, arm=arm, label_id=LABELS[k],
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
    cols = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[cols].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[cols].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    errors = {}
    for name, expected, keys in [('deployment-mask', summary, ['target', 'group', 'arm']),
                                 ('pooled', pooled, ['arm']), ('deployment', deployment, ['target', 'arm'])]:
        a = pd.read_parquet(root / (name + '.parquet')).sort_values(keys).reset_index(drop=True)
        b = expected.sort_values(keys).reset_index(drop=True)
        require(a[keys].equals(b[keys]), 'Independent table key identity')
        use = [c for c in b if c not in keys]
        errors[name] = _close(a[use], b[use], name)
    for name, expected in [('confusion', pd.DataFrame(confusions)), ('C-U-crossings', pd.DataFrame(crossings))]:
        require(pd.read_parquet(root / (name + '.parquet')).equals(expected), 'Independent complete six-class confusion')
    a, b = pd.read_parquet(root / 'classes.parquet'), pd.DataFrame(classrows)
    require(a.drop(columns='F1').equals(b.drop(columns='F1')), 'Independent business scopes')
    errors['classes'] = _close(a.F1, b.F1, 'class F1')
    rng = np.random.default_rng(ev.SEED)
    mult = np.zeros((ev.DRAWS, 30), dtype=np.int64)
    for business in LABELS:
        ix = np.asarray([i for i, c in enumerate(contents) if mapping[c] == business], dtype=int)
        chosen = rng.choice(ix, size=(ev.DRAWS, 5), replace=True)
        for index in ix:
            mult[:, index] = (chosen == index).sum(1)
    saved = pd.read_parquet(root / 'bootstrap-multiplicities.parquet')
    require(saved.columns.tolist() == ['draw', *contents] and np.array_equal(saved[contents], mult), 'Independent content multiplicities')
    boots = []
    for start in range(0, ev.DRAWS, 128):
        guard()
        boots.append(_estimand(np.einsum('bc,pgacij->bpgaij', mult[start:start + 128], cube)))
    bootstrap = np.concatenate(boots)
    saved = pd.read_parquet(root / 'bootstrap.parquet')
    require(saved.columns.tolist() == ['draw', *ARMS], 'Independent bootstrap arm order')
    errors['bootstrap'] = _close(saved[ARMS], bootstrap, 'independent 10000-draw bootstrap')
    point = _estimand(cube.sum(3)[None])[0]
    family = read(root / 'primary-mechanism.json')
    require(family['family'] == 7 and family['draws'] == 10000 and family['seed'] == 20261024 and
            abs(family['coverage'] - (1 - .05 / 7)) <= 1e-15, 'Seven-test family policy')
    require([r['name'] for r in family['comparisons']] == [s['name'] for s in ev.contrasts()], 'Contrast names/order')
    maximum = 0.
    for result, spec in zip(family['comparisons'], ev.contrasts()):
        require(result['terms'] == spec['terms'], 'Independent contrast terms')
        values, center = np.zeros(ev.DRAWS, float), 0.
        for arm, coefficient in spec['terms'].items():
            values += float(coefficient) * bootstrap[:, ARMS.index(arm)]
            center += float(coefficient) * point[ARMS.index(arm)]
        lo, hi = np.quantile(values, [.05 / 14, 1 - .05 / 14])
        maximum = max(maximum, _close([result['delta_F1_U'], result['CI_low'], result['CI_high']],
                                     [center, lo, hi], 'seven registered intervals'))
        require(result['positive_increment'] == bool(lo > 0) and result['negative_increment'] == bool(hi < 0),
                'Independent interval conclusion')
    cost = read(root / 'C-cost.json')
    baseline = summary[summary.arm == 'S'].set_index(['target', 'group'])
    for item in cost['arms']:
        a = summary[summary.arm == item['arm']].set_index(['target', 'group'])
        delta = baseline.F1_C - a.F1_C
        by = delta.groupby('target').mean().to_dict()
        _close(item['overall_C_F1_cost'], delta.mean(), 'Overall C cost')
        _close([item['deployment_C_cost'][p] for p in PROTOCOLS], [by[p] for p in PROTOCOLS], 'Deployment C cost')
        require(item['passed'] == bool(delta.mean() <= .01 and max(by.values()) <= .02), 'C practice-screen flag')
    flips = pd.read_parquet(root / 'error-flips.parquet')
    require(set(zip(flips.candidate, flips.reference)) == set(ev.error_pairs()), 'Error-flip contrast coverage')
    for (candidate, reference), saved in flips.groupby(['candidate', 'reference'], sort=False):
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one').sort_values(['role_id', 'visit_id'])
        yy = a.label_id_a.map(labels).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy(int) == yy, a.prediction_b.to_numpy(int) == yy
        saved = saved.sort_values(['role_id', 'visit_id'])
        require(len(saved) == 1440 and np.array_equal(saved.repaired, ac & ~bc) and
                np.array_equal(saved.added_error, ~ac & bc) and
                np.array_equal(saved.changed, a.prediction_a.to_numpy() != a.prediction_b.to_numpy()), 'Independent error flips')
    result = dict(passed=True, verifier='MGD1-independent-NumPy-statistics-v1', rows=len(d), roles=60,
        logical_endpoints=600, arms=10, different_visits=480, contents=30, bootstrap_draws=ev.DRAWS,
        bootstrap_seed=ev.SEED, mechanism_family=7, errors=errors, interval_max_error=maximum,
        new_training=False, raw_H_feature_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0,
        statistics_complete_sha256=sha(root / 'complete.json'))
    write(OUT / 'verification/statistics-complete.json', result)
    return result
