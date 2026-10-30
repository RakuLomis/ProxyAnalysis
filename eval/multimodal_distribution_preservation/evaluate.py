"""MPD1 scoring of already sealed and labelled predictions.

This module has no feature-package, model, generator, or H-label loader.  Its
only numerical input is a DataFrame supplied after the caller's global
prediction barrier.  C/U metrics always retain the complete six-class matrix.
"""
if __package__:
    from .common import *
else:
    from common import *

PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
SEED, DRAWS = 20261024, 10000
FAMILY = 6
TAIL = .05 / (2 * FAMILY)
CANDIDATE = 'P-CONTENT'


def comparison_pairs():
    out = []
    for item in PRIMARY_PAIRS:
        if isinstance(item, dict):
            out.append((item['candidate'], item['reference']))
        else:
            require(len(item) == 2, 'A comparison has candidate and reference')
            out.append(tuple(item))
    expected = [('P-CONTENT', 'P-ONE'), ('P-01', 'P-ONE'),
                ('P-CONTENT', 'P-GAUSS'), ('P-CONTENT', 'Post-CONTENT'),
                ('P-CONTENT', 'G-CONTENT'), ('P-CONTENT', 'S')]
    require(out == expected, 'Registered MPD1 six-comparison inventory/order')
    return out


def truths(d):
    y = d.label_id.map(dict(zip(LABELS, range(6))))
    require(not y.isna().any(), 'Unknown six-business label')
    return y.to_numpy(np.int64)


def np_f1(cm):
    diag = np.diagonal(cm, axis1=-2, axis2=-1)
    den = cm.sum(-1) + cm.sum(-2)
    return np.divide(2 * diag, den, out=np.zeros_like(diag, dtype=float), where=den > 0)


def f1_u_cuda(cm):
    """[draw,deployment,mask,arm,6,6] -> [draw,arm]."""
    diagonal = torch.diagonal(cm, dim1=-2, dim2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    score = torch.where(denominator > 0, 2 * diagonal / denominator,
                        torch.zeros_like(diagonal))
    selected = [score[:, :, g].index_select(-1, tensor(missing, torch.long)).mean(-1)
                for g, missing in enumerate(MASKS.values())]
    return torch.stack(selected, dim=2).mean(dim=(1, 2))


def content_multiplicities(contents, mapping, draws=DRAWS, seed=SEED):
    rng = np.random.default_rng(seed)
    result = np.zeros((draws, len(contents)), dtype=np.int64)
    for label in LABELS:
        ix = np.array([j for j, c in enumerate(contents) if mapping[c] == label], dtype=int)
        require(len(ix) == 5, 'Five global contents per business stratum')
        sampled = rng.choice(ix, size=(draws, 5), replace=True)
        for j in range(5):
            np.add.at(result, (np.arange(draws), sampled[:, j]), 1)
    require(np.all(result.sum(1) == 30), 'Thirty sampled content clusters per draw')
    return result


def bootstrap_cuda(cube, multiplicities, chunk=128):
    """One transfer per cube; avoid per-model or per-coordinate CUDA sync."""
    c = tensor(cube)
    m = tensor(multiplicities)
    buffers = []
    for start in range(0, len(multiplicities), chunk):
        guard()
        counts = torch.einsum('bc,pgacij->bpgaij', m[start:start + chunk], c)
        buffers.append(f1_u_cuda(counts).detach().cpu().numpy())
    return np.concatenate(buffers)


def _validate(d):
    required = ['role_id', 'target', 'group', 'arm', 'visit_id', 'content_id',
                'label_id', 'prediction', *PROB_COLS, *LOGP_COLS, *SCORE_COLS]
    require(set(required) <= set(d), 'Sealed prediction schema incomplete')
    require(len(ARMS) == 33 and len(d) == 47520, 'MPD1 complete 33-arm prediction matrix')
    require(d.role_id.nunique() == 60 and d.visit_id.nunique() == 480 and
            d.content_id.nunique() == 30, 'Sixty roles, 480 visits, thirty contents')
    require(set(d.arm) == set(ARMS) and set(d.target) == set(PROTOCOLS) and
            set(d.group) == set(MASKS), 'Complete arm/deployment/mask inventory')
    require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Duplicate logical prediction')
    sizes = d.groupby(['role_id', 'arm'], sort=False).size()
    require(len(sizes) == 1980 and sizes.eq(24).all(), '1,980 endpoints, 24 visits each')
    require(d.groupby('content_id').label_id.nunique().eq(1).all(), 'Unique content business identity')
    require(d.groupby('visit_id').content_id.nunique().eq(1).all(), 'Unique visit content identity')
    require(d.groupby('role_id').target.nunique().eq(1).all() and
            d.groupby('role_id').group.nunique().eq(1).all(), 'Role route identity')
    y = truths(d)
    prediction = d.prediction.to_numpy(np.int64)
    require(np.all((prediction >= 0) & (prediction < 6)), 'Six-class prediction range')
    p, lp, scores = [d[cols].to_numpy(float) for cols in [PROB_COLS, LOGP_COLS, SCORE_COLS]]
    require(all(np.isfinite(v).all() for v in [p, lp, scores]), 'Finite scores/log probabilities/probabilities')
    require(p.min() >= 0 and p.max() <= 1 and np.max(np.abs(p.sum(1) - 1)) <= 1e-12,
            'Probability simplex')
    centered = scores - scores.max(1, keepdims=True)
    logsoftmax = centered - np.log(np.exp(centered).sum(1, keepdims=True))
    require(np.max(np.abs(logsoftmax - lp)) <= 1e-10 * max(1., float(np.abs(lp).max())),
            'Score/log-probability consistency')
    require(np.max(np.abs(np.exp(lp) - p)) <= 1e-12, 'Log-probability/probability consistency')
    require(np.array_equal(scores.argmax(1), prediction), 'Saved prediction is score argmax')
    comparison_pairs()
    return y, p, lp


def _error_flips(d):
    pairs = list(comparison_pairs())
    descriptive = [(CANDIDATE, a) for a in ['P-EMP', 'P-10', 'L-P', 'P-Matched-LR']]
    pairs.extend(pair for pair in descriptive if pair not in pairs)
    result = []
    for candidate, reference in pairs:
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one')
        require(len(a) == 1440 and np.array_equal(a.label_id_a, a.label_id_b),
                'Paired error-flip membership and labels')
        yy = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        pa, pb = a.prediction_a.to_numpy(int), a.prediction_b.to_numpy(int)
        ac, bc = pa == yy, pb == yy
        ff = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_a,
            target=a.target_a, group=a.group_a, label_id=a.label_id_a,
            candidate=candidate, reference=reference, repaired=ac & ~bc,
            added_error=~ac & bc, changed=pa != pb, candidate_correct=ac,
            reference_correct=bc, candidate_prediction=pa, reference_prediction=pb,
            candidate_confidence=a[[c + '_a' for c in PROB_COLS]].to_numpy().max(1),
            reference_confidence=a[[c + '_b' for c in PROB_COLS]].to_numpy().max(1)))
        ff['is_U'] = [int(k) in MASKS[g] for k, g in zip(yy, ff.group)]
        ff['candidate_to_C'] = [int(k) not in MASKS[g] for k, g in zip(pa, ff.group)]
        ff['reference_to_C'] = [int(k) not in MASKS[g] for k, g in zip(pb, ff.group)]
        result.append(ff)
    return pd.concat(result, ignore_index=True)


def build_statistics(d):
    """Compute all registered statistics, without opening any feature input."""
    y, probabilities, logprob = _validate(d)
    contents = sorted(d.content_id.unique())
    content_index = {c: j for j, c in enumerate(contents)}
    shape = (len(PROTOCOLS), len(MASKS), len(ARMS), 30, 6, 6)
    cube = np.zeros(shape, dtype=np.int64)
    summary, classes, confusions, crossings = [], [], [], []
    grouped = d.groupby(['target', 'group', 'arm'], sort=False).indices
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [k for k in range(6) if k not in missing]
            for ai, arm in enumerate(ARMS):
                ix = np.asarray(grouped[(target, group, arm)], dtype=int)
                a = d.iloc[ix]
                require(len(a) == 120 and a.visit_id.is_unique,
                        'Five folds pooled, 120 different visits per deployment/mask/arm')
                yy, predicted = y[ix], a.prediction.to_numpy(int)
                ci = np.asarray([content_index[c] for c in a.content_id], dtype=int)
                np.add.at(cube[pi, gi, ai], (ci, yy, predicted), 1)
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4),
                        'Every content has four repetitions')
                cm = cube[pi, gi, ai].sum(0)
                ff = np_f1(cm)
                ce = -logprob[ix, yy]
                brier = ((probabilities[ix] - np.eye(6)[yy]) ** 2).sum(1)
                confidence = probabilities[ix].max(1)
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    selected = np.isin(yy, members)
                    wrong = selected & (predicted != yy)
                    row['F1_all' if not suffix else 'F1' + suffix] = float(ff[members].mean())
                    row['accuracy' + suffix] = float((predicted[selected] == yy[selected]).mean())
                    row['CE' + suffix] = float(ce[selected].mean())
                    row['Brier' + suffix] = float(brier[selected].mean())
                    row['errors' + suffix] = int(wrong.sum())
                    row['max_CE' + suffix] = float(ce[selected].max())
                    row['wrong_confidence' + suffix] = float(confidence[wrong].mean()) if wrong.any() else 0.
                summary.append(row)
                for k in range(6):
                    classes.append(dict(target=target, group=group, arm=arm, label_id=LABELS[k],
                        truth=k, scope='U' if k in missing else 'C', F1=float(ff[k])))
                    for j in range(6):
                        confusions.append(dict(target=target, group=group, arm=arm,
                            true_label=k, predicted_label=j, count=int(cm[k, j])))
                crossings.append(dict(target=target, group=group, arm=arm,
                    U_correct=int(np.diag(cm)[missing].sum()), C_correct=int(np.diag(cm)[seen].sum()),
                    U_to_C=int(cm[np.ix_(missing, seen)].sum()),
                    C_to_U=int(cm[np.ix_(seen, missing)].sum()),
                    U_to_U_error=int(cm[np.ix_(missing, missing)].sum() - np.diag(cm)[missing].sum()),
                    C_to_C_error=int(cm[np.ix_(seen, seen)].sum() - np.diag(cm)[seen].sum())))
    summary, classframe = pd.DataFrame(summary), pd.DataFrame(classes)
    metrics = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[metrics].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[metrics].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    business = classframe[classframe.scope == 'U'].groupby(['arm', 'label_id'], sort=False).F1.mean().reset_index()
    mapping = d.groupby('content_id').label_id.first().to_dict()
    multiplicities = content_multiplicities(contents, mapping)
    bootstrap = bootstrap_cuda(cube, multiplicities)
    point = f1_u_cuda(tensor(cube.sum(3))[None]).detach().cpu().numpy()[0]
    require(np.max(np.abs(point - pooled.set_index('arm').loc[ARMS, 'F1_U'].to_numpy())) <= 1e-14,
            'Bootstrap estimand matches pooled-point statistic')
    comparisons = []
    for candidate, reference in comparison_pairs():
        ia, ib = ARMS.index(candidate), ARMS.index(reference)
        lo, hi = np.quantile(bootstrap[:, ia] - bootstrap[:, ib], [TAIL, 1 - TAIL])
        comparisons.append(dict(candidate=candidate, reference=reference,
            delta_F1_U=float(point[ia] - point[ib]), CI_low=float(lo), CI_high=float(hi),
            positive_increment=bool(lo > 0), negative_increment=bool(hi < 0)))
    primary = dict(family=FAMILY, coverage=1 - .05 / FAMILY, draws=DRAWS, seed=SEED,
        quantiles=[TAIL, 1 - TAIL], global_contents=30, conditional_on_fixed_models=True,
        external_blind_validation=False,
        statistic='pool five folds then equal deployment/mask full-matrix F1_U', comparisons=comparisons)
    randarms = [a for a in ARMS if a.startswith('P-RAND')]
    require(len(randarms) == 3, 'Exactly three frozen random-group seeds')
    rix = [ARMS.index(a) for a in randarms]
    randvalues = pooled.set_index('arm').loc[randarms]
    randrow = {k: float(randvalues[k].mean()) for k in metrics}
    randrow.update(arm='P-RAND-three-seed-mean', seeds=3,
                  worst_deployment_F1_U=float(deployment[deployment.arm.isin(randarms)]
                      .groupby('target').F1_U.mean().min()))
    randbootstrap = bootstrap[:, rix].mean(1)
    rand = dict(arms=randarms, summary_rule='arithmetic mean of per-seed statistics; no probability ensemble',
        seed_repetitions_are_not_independent_contents=True, point_F1_U=float(point[rix].mean()),
        descriptive_95_CI=list(map(float, np.quantile(randbootstrap, [.025, .975]))),
        multiplicity_adjusted=False)
    baseline = summary[summary.arm == 'S'].set_index(['target', 'group'])
    costs = []
    for arm in ARMS:
        a = summary[summary.arm == arm].set_index(['target', 'group'])
        delta = baseline.F1_C - a.F1_C
        by = delta.groupby('target').mean().to_dict()
        costs.append(dict(arm=arm, overall_C_F1_cost=float(delta.mean()), deployment_C_cost=by,
                          passed=bool(delta.mean() <= .01 and max(by.values()) <= .02)))
    detail = d[['role_id', 'target', 'group', 'arm', 'visit_id', 'content_id', 'label_id', 'prediction']].copy()
    detail['correct'] = detail.prediction.to_numpy(int) == y
    detail['CE'] = -logprob[np.arange(len(d)), y]
    detail['Brier'] = ((probabilities - np.eye(6)[y]) ** 2).sum(1)
    detail['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, d.group)]
    denominator = float(point[ARMS.index('Post-ONE')] - point[ARMS.index('P-ONE')])
    numerator = float(point[ARMS.index(CANDIDATE)] - point[ARMS.index('P-ONE')])
    gap = dict(numerator_F1_U=numerator, denominator_F1_U=denominator,
               ratio=None if abs(denominator) <= 1e-12 else numerator / denominator,
               descriptive_not_information_recovery_or_causal_fraction=True, clipped=False)
    return dict(summary=summary, pooled=pooled, deployment=deployment, classes=classframe,
        business_U=business, confusion=pd.DataFrame(confusions), crossings=pd.DataFrame(crossings),
        flips=_error_flips(d), content_errors=detail, primary=primary, costs=costs,
        bootstrap=bootstrap, multiplicities=multiplicities, content_order=contents, arm_order=list(ARMS),
        random_summary=pd.DataFrame([randrow]), random_policy=rand, gap=gap, content_cube=cube)


def save_statistics(d):
    """Caller must authenticate/seal predictions before supplying this frame."""
    stats = build_statistics(d)
    root = OUT / 'statistics'
    tables = [('summary', 'deployment-mask'), ('pooled', 'pooled'), ('deployment', 'deployment'),
              ('classes', 'classes'), ('business_U', 'business-U'), ('confusion', 'confusion'),
              ('crossings', 'C-U-crossings'), ('flips', 'error-flips'),
              ('content_errors', 'content-errors'), ('random_summary', 'random-seed-summary')]
    paths = []
    for key, name in tables:
        p = root / (name + '.parquet')
        save(stats[key], p)
        paths.append(p)
    for filename, value in [('primary.json', stats['primary']), ('gap-recovery.json', stats['gap']),
                            ('random-policy.json', stats['random_policy']),
                            ('C-cost.json', dict(reference='S', overall_limit=.01, deployment_limit=.02,
                              point_estimate_practice_screen_not_noninferiority=True, arms=stats['costs']))]:
        p = root / filename
        write(p, value)
        paths.append(p)
    bootframe = pd.DataFrame(stats['bootstrap'], columns=ARMS)
    bootframe.insert(0, 'draw', np.arange(DRAWS))
    p = root / 'bootstrap.parquet'
    save(bootframe, p)
    paths.append(p)
    multframe = pd.DataFrame(stats['multiplicities'], columns=stats['content_order'])
    multframe.insert(0, 'draw', np.arange(DRAWS))
    p = root / 'bootstrap-multiplicities.parquet'
    save(multframe, p)
    paths.append(p)
    write(root / 'complete.json', dict(passed=True, rows=len(d), roles=60, logical_endpoints=1980,
        arms=33, contents=30, visits=480, primary_comparisons=6, bootstrap_draws=DRAWS,
        bootstrap_seed=SEED, new_training=False, no_H_pre=True, no_target_U_training=True,
        input_schema='already globally sealed and labelled prediction frame supplied by caller',
        files={rel(p): sha(p) for p in paths}))
    return stats


freeze_dataframe_statistics = save_statistics
