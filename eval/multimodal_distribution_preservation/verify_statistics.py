"""Independent NumPy replay from sealed, already labelled MPD1 predictions.

No model, training material, numeric H package, or query-pre loader is present.
The CPU confusion and bootstrap implementation is separate from CUDA scoring.
"""
if __package__:
    from .common import *
    from . import evaluate as ev
else:
    from common import *
    import evaluate as ev


def _f1(cm):
    denominator = cm.sum(-1) + cm.sum(-2)
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    return np.divide(2 * diagonal, denominator, out=np.zeros_like(diagonal, dtype=float),
                     where=denominator != 0)


def _estimand(cm):
    score = _f1(cm)
    values = [np.take(score[:, :, gi], members, axis=-1).mean(-1)
              for gi, members in enumerate(MASKS.values())]
    return np.stack(values, axis=2).mean(axis=(1, 2))


def _close(a, b, context, tolerance=1e-12):
    a, b = np.asarray(a, float), np.asarray(b, float)
    require(a.shape == b.shape, 'Independent shape mismatch: ' + context)
    error = float(np.max(np.abs(a - b))) if a.size else 0.
    require(np.isfinite(error) and error <= tolerance, 'Independent value mismatch: ' + context)
    return error


def synthetic_test():
    """Small algebra-only bootstrap check for the engineering stage."""
    started = time.perf_counter()
    rng = np.random.default_rng(41415)
    cube = rng.integers(0, 5, size=(4, 3, 33, 30, 6, 6), dtype=np.int64)
    contents = ['synthetic-' + str(i) for i in range(30)]
    mapping = {c: LABELS[i // 5] for i, c in enumerate(contents)}
    mult = ev.content_multiplicities(contents, mapping, draws=23, seed=41416)
    actual = ev.bootstrap_cuda(cube, mult, chunk=7)
    independent = _estimand(np.einsum('bc,pgacij->bpgaij', mult, cube))
    error = _close(actual, independent, 'synthetic CUDA/NumPy bootstrap')
    # An observed U class still receives false positives from C rows.
    cm = np.eye(6, dtype=int) * 4
    cm[0, 2] = 3
    expected_u_f1 = .5 * (8 / 11 + 1)
    require(abs(float(_f1(cm)[MASKS['G0']].mean()) - expected_u_f1) <= 1e-14,
            'Full six-class F1 keeps C-to-U false positives')
    return dict(passed=True, synthetic_only=True, bootstrap_draws=23, arms=33,
                maximum_error=error, source_or_H_reads=0, seconds=time.perf_counter() - started)


def run(d=None):
    marker = OUT / 'statistics/complete.json'
    m = read(marker)
    require(m['passed'] and m['rows'] == 47520 and m['logical_endpoints'] == 1980 and
            m['arms'] == 33 and m['primary_comparisons'] == 6, 'Statistics completion inventory')
    for key, digest in m['files'].items():
        require(sha(ROOT / key) == digest, 'Independent fresh statistics file hash')
    if d is None:
        p = OUT / 'predictions/scored-visits.parquet'
        require(p.exists(), 'Already sealed scored predictions missing; no raw H fallback')
        d = pd.read_parquet(p)
    ev._validate(d)
    for role in contract()['roles']:
        a=d[d.role_id==role['id']]
        require(set(a.target)=={role['target']} and set(a.group)=={role['group']},
                'Independent role deployment/group membership')
        require(set(a.content_id)==set(role['validation_contents'])
                and not set(a.content_id)&set(role['train_contents']),
                'Independent global held-content isolation')
    contents = sorted(d.content_id.unique())
    mapping = d.groupby('content_id').label_id.first().to_dict()
    content_index = {c: i for i, c in enumerate(contents)}
    cube = np.zeros((4, 3, 33, 30, 6, 6), dtype=np.int64)
    summary, confusion, classes, crossing = [], [], [], []
    labels = dict(zip(LABELS, range(6)))
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [v for v in range(6) if v not in missing]
            for ai, arm in enumerate(ARMS):
                a = d[(d.target == target) & (d.group == group) & (d.arm == arm)]
                yy, pp = a.label_id.map(labels).to_numpy(int), a.prediction.to_numpy(int)
                for content, y, pred in zip(a.content_id, yy, pp):
                    cube[pi, gi, ai, content_index[content], y, pred] += 1
                cm = cube[pi, gi, ai].sum(0)
                f = _f1(cm)
                probs, lp = a[ev.PROB_COLS].to_numpy(float), a[ev.LOGP_COLS].to_numpy(float)
                ce = -lp[np.arange(len(a)), yy]
                brier = ((probs - np.eye(6)[yy]) ** 2).sum(1)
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
                    row['wrong_confidence' + suffix] = float(probs.max(1)[wrong].mean()) if wrong.any() else 0.
                summary.append(row)
                for y in range(6):
                    classes.append(dict(target=target, group=group, arm=arm, label_id=LABELS[y],
                                        truth=y, scope='U' if y in missing else 'C', F1=float(f[y])))
                    for pred in range(6):
                        confusion.append(dict(target=target, group=group, arm=arm,
                                              true_label=y, predicted_label=pred, count=int(cm[y, pred])))
                crossing.append(dict(target=target, group=group, arm=arm,
                    U_correct=int(np.diag(cm)[missing].sum()), C_correct=int(np.diag(cm)[seen].sum()),
                    U_to_C=int(cm[np.ix_(missing, seen)].sum()), C_to_U=int(cm[np.ix_(seen, missing)].sum()),
                    U_to_U_error=int(cm[np.ix_(missing, missing)].sum() - np.diag(cm)[missing].sum()),
                    C_to_C_error=int(cm[np.ix_(seen, seen)].sum() - np.diag(cm)[seen].sum())))
    summary = pd.DataFrame(summary)
    names = [k for k in summary if k not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[names].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[names].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    errors = {}
    for table, expected, keys in [('deployment-mask', summary, ['target', 'group', 'arm']),
                                 ('pooled', pooled, ['arm']),
                                 ('deployment', deployment, ['target', 'arm'])]:
        actual = pd.read_parquet(OUT / 'statistics' / (table + '.parquet')).sort_values(keys).reset_index(drop=True)
        expected = expected.sort_values(keys).reset_index(drop=True)
        require(actual[keys].equals(expected[keys]), 'Independent table key identity')
        cols = [c for c in expected if c not in keys]
        errors[table] = _close(actual[cols], expected[cols], table)
    for table, expected in [('confusion', pd.DataFrame(confusion)),
                            ('C-U-crossings', pd.DataFrame(crossing))]:
        actual = pd.read_parquet(OUT / 'statistics' / (table + '.parquet'))
        require(actual.equals(expected), 'Independent complete confusion/crossing replay')
    actual_class = pd.read_parquet(OUT / 'statistics/classes.parquet')
    expected_class = pd.DataFrame(classes)
    require(actual_class.drop(columns='F1').equals(expected_class.drop(columns='F1')),
            'Independent class/business scope')
    errors['classes'] = _close(actual_class.F1, expected_class.F1, 'class F1')
    rng = np.random.default_rng(ev.SEED)
    mult = np.zeros((ev.DRAWS, 30), dtype=np.int64)
    for business in LABELS:
        indices = np.asarray([i for i, c in enumerate(contents) if mapping[c] == business], dtype=int)
        sample = rng.choice(indices, size=(ev.DRAWS, 5), replace=True)
        for index in indices:
            mult[:, index] = (sample == index).sum(1)
    saved_mult = pd.read_parquet(OUT / 'statistics/bootstrap-multiplicities.parquet')
    require(saved_mult.columns.tolist() == ['draw', *contents] and
            np.array_equal(saved_mult[contents], mult), 'Independent shared content draws')
    boots = []
    for start in range(0, ev.DRAWS, 128):
        guard()
        boots.append(_estimand(np.einsum('bc,pgacij->bpgaij', mult[start:start + 128], cube)))
    bootstrap = np.concatenate(boots)
    saved_boot = pd.read_parquet(OUT / 'statistics/bootstrap.parquet')
    require(saved_boot.columns.tolist() == ['draw', *ARMS], 'Bootstrap arm order')
    errors['bootstrap'] = _close(saved_boot[ARMS], bootstrap, 'independent 10000-draw bootstrap')
    point = _estimand(cube.sum(3)[None])[0]
    primary = read(OUT / 'statistics/primary.json')
    require(primary['family'] == 6 and abs(primary['coverage'] - (1 - .05 / 6)) <= 1e-15 and
            primary['draws'] == 10000 and primary['seed'] == 20261024,
            'Registered six-comparison statistical policy')
    require([(x['candidate'], x['reference']) for x in primary['comparisons']] == ev.comparison_pairs(),
            'Independent six explicit comparison pairs')
    interval_error = 0.
    for result in primary['comparisons']:
        ai, bi = ARMS.index(result['candidate']), ARMS.index(result['reference'])
        low, high = np.quantile(bootstrap[:, ai] - bootstrap[:, bi], [ev.TAIL, 1 - ev.TAIL])
        interval_error = max(interval_error, _close(
            [result['delta_F1_U'], result['CI_low'], result['CI_high']],
            [point[ai] - point[bi], low, high], 'primary family interval'))
        require(result['positive_increment'] == bool(low > 0) and
                result['negative_increment'] == bool(high < 0), 'Primary interval conclusion')
    random = read(OUT / 'statistics/random-policy.json')
    rix = [ARMS.index(a) for a in ARMS if a.startswith('P-RAND')]
    _close(random['point_F1_U'], point[rix].mean(), 'Random seed mean statistic')
    _close(random['descriptive_95_CI'], np.quantile(bootstrap[:, rix].mean(1), [.025, .975]),
           'Random seed average shares content resampling')
    cost = read(OUT / 'statistics/C-cost.json')
    reference = summary[summary.arm == 'S'].set_index(['target', 'group'])
    for item in cost['arms']:
        arm = summary[summary.arm == item['arm']].set_index(['target', 'group'])
        delta = reference.F1_C - arm.F1_C
        by = delta.groupby('target').mean().to_dict()
        _close(item['overall_C_F1_cost'], delta.mean(), 'Overall C practice cost')
        _close([item['deployment_C_cost'][p] for p in PROTOCOLS], [by[p] for p in PROTOCOLS],
               'Per-deployment C practice cost')
        require(item['passed'] == bool(delta.mean() <= .01 and max(by.values()) <= .02), 'C practice-screen flag')
    flips = pd.read_parquet(OUT / 'statistics/error-flips.parquet')
    for (candidate, reference), saved in flips.groupby(['candidate', 'reference'], sort=False):
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one').sort_values(['role_id', 'visit_id'])
        yy = a.label_id_a.map(labels).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy(int) == yy, a.prediction_b.to_numpy(int) == yy
        saved = saved.sort_values(['role_id', 'visit_id'])
        require(np.array_equal(saved.repaired, ac & ~bc) and
                np.array_equal(saved.added_error, ~ac & bc) and
                np.array_equal(saved.changed, a.prediction_a.to_numpy() != a.prediction_b.to_numpy()),
                'Independent repaired/added/changed error flips')
    receipt = dict(passed=True, verifier='MPD1-independent-NumPy-confusion-and-bootstrap-v1',
        rows=len(d), logical_endpoints=1980, arms=33, roles=60, different_visits=480,
        contents=30, draws=ev.DRAWS, seed=ev.SEED, primary_family=6,
        errors=errors, interval_max_error=interval_error, new_training=False,
        raw_H_feature_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0,
        statistics_complete_sha256=sha(marker))
    write(OUT / 'verification/statistics-complete.json', receipt)
    return receipt
