"""MGD1 complete six-class statistics from globally sealed predictions only."""
if __package__:
    from .common import *
else:
    from common import *

PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
SEED, DRAWS = 20261024, 10000
FAMILY, TAIL = 7, .05 / 14


def contrasts():
    require(set(CONTRAST_FAMILIES) == {'mechanism'}, 'One MGD1 mechanism family')
    specs = CONTRAST_FAMILIES['mechanism']
    expected = [dict(RP=1, PP=-1), dict(RR=1, PR=-1), dict(RP=1, RR=-1),
                dict(RR=1, PR=-1, RP=-1, PP=1), dict(Pavg=1, PP=-1),
                dict(RPavg=1, RP=-1), dict(RP=1, RG=-1)]
    require(len(specs) == FAMILY and len({s['name'] for s in specs}) == FAMILY,
            'Seven unique registered contrasts')
    for spec, reference in zip(specs, expected):
        require(spec['terms'] == reference and set(spec['terms']) <= set(ARMS),
                'Registered MGD1 contrast coefficients/order')
    return specs


def truth_indices(d):
    y = d.label_id.map(dict(zip(LABELS, range(6))))
    require(not y.isna().any(), 'Known six-business labels')
    return y.to_numpy(np.int64)


def f1_numpy(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    return np.divide(2 * diagonal, denominator, out=np.zeros_like(diagonal, dtype=float), where=denominator > 0)


def f1_u_cuda(cm):
    diagonal = torch.diagonal(cm, dim1=-2, dim2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    f = torch.where(denominator > 0, 2 * diagonal / denominator, torch.zeros_like(diagonal))
    selected = [f[:, :, g].index_select(-1, tensor(missing, torch.long)).mean(-1)
                for g, missing in enumerate(MASKS.values())]
    return torch.stack(selected, 2).mean((1, 2))


def content_multiplicities(contents, mapping, draws=DRAWS, seed=SEED):
    rng = np.random.default_rng(seed)
    out = np.zeros((draws, len(contents)), dtype=np.int64)
    for label in LABELS:
        ix = np.asarray([i for i, c in enumerate(contents) if mapping[c] == label], dtype=int)
        require(len(ix) == 5, 'Five global contents per business stratum')
        chosen = rng.choice(ix, size=(draws, 5), replace=True)
        for j in range(5):
            np.add.at(out, (np.arange(draws), chosen[:, j]), 1)
    require(np.all(out.sum(1) == 30), 'Thirty shared sampled content clusters')
    return out


def bootstrap_cuda(cube, multiplicities, chunk=128):
    c, mult = tensor(cube), tensor(multiplicities)
    out = []
    for start in range(0, len(multiplicities), chunk):
        guard()
        cm = torch.einsum('bc,pgacij->bpgaij', mult[start:start + chunk], c)
        out.append(f1_u_cuda(cm).detach().cpu().numpy())
    return np.concatenate(out)


def contrast_values(values, terms):
    require(np.asarray(values).shape[-1] == len(ARMS), 'Ten-arm contrast dimension')
    return sum(float(coefficient) * values[..., ARMS.index(arm)] for arm, coefficient in terms.items())


def validate(d):
    columns = ['role_id', 'target', 'group', 'arm', 'visit_id', 'content_id', 'label_id',
               'prediction', *PROB_COLS, *LOGP_COLS, *SCORE_COLS]
    require(set(columns) <= set(d), 'Complete sealed prediction schema')
    require(list(ARMS) == ['PP', 'RR', 'RP', 'PR', 'Pavg', 'RPavg', 'RG', 'G-FULL-LR', 'S', 'L-P'],
            'Fixed ten-arm matrix and order')
    require(len(d) == 14400 and d.role_id.nunique() == 60 and d.visit_id.nunique() == 480 and
            d.content_id.nunique() == 30, 'Complete 600-endpoint/14400-row MGD1 matrix')
    require(set(d.arm) == set(ARMS) and set(d.target) == set(PROTOCOLS) and set(d.group) == set(MASKS),
            'Complete arm/deployment/mask coverage')
    require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Unique logical predictions')
    sizes = d.groupby(['role_id', 'arm']).size()
    require(len(sizes) == 600 and sizes.eq(24).all(), 'Six hundred endpoints with 24 visits each')
    require(d.groupby('content_id').label_id.nunique().eq(1).all() and
            d.groupby('visit_id').content_id.nunique().eq(1).all(), 'Content/business/visit identity')
    roles = contract()['roles']
    require({r['id'] for r in roles} == set(d.role_id), 'Registered role inventory')
    for r in roles:
        a = d[d.role_id == r['id']]
        require(set(a.target) == {r['target']} and set(a.group) == {r['group']}, 'Registered role route')
        require(set(a.content_id) == set(r['validation_contents']) and
                not set(a.content_id) & set(r['train_contents']), 'Global train/H content isolation')
    y = truth_indices(d)
    prediction = d.prediction.to_numpy(int)
    p, lp, scores = [d[cols].to_numpy(float) for cols in [PROB_COLS, LOGP_COLS, SCORE_COLS]]
    require(all(np.isfinite(v).all() for v in [p, lp, scores]), 'Finite six-class outputs')
    require(p.min() >= 0 and p.max() <= 1 and np.max(np.abs(p.sum(1) - 1)) <= 1e-12, 'Probability simplex')
    shifted = scores - scores.max(1, keepdims=True)
    replay = shifted - np.log(np.exp(shifted).sum(1, keepdims=True))
    require(np.max(np.abs(replay - lp)) <= 1e-10 * max(1., float(np.abs(lp).max())), 'Score/logp replay')
    require(np.max(np.abs(np.exp(lp) - p)) <= 1e-12, 'Logp/probability replay')
    require(np.array_equal(scores.argmax(1), prediction), 'Saved score argmax')
    contrasts()
    return y, p, lp


def error_pairs():
    pairs = []
    for spec in contrasts():
        pos = [a for a, c in spec['terms'].items() if c == 1]
        neg = [a for a, c in spec['terms'].items() if c == -1]
        if len(pos) == len(neg) == 1:
            pairs.append((pos[0], neg[0]))
    pairs.append(('PP', 'RR'))
    for arm in ['RP', 'PR', 'Pavg', 'RPavg', 'RG']:
        pairs.extend([(arm, 'PP'), (arm, 'RR')])
    pairs.extend([('RP', 'S'), ('RP', 'L-P')])
    return list(dict.fromkeys(pairs))


def error_flips(d):
    rows = []
    for candidate, reference in error_pairs():
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one')
        require(len(a) == 1440 and np.array_equal(a.label_id_a, a.label_id_b), 'Error-flip paired membership')
        y = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        ap, bp = a.prediction_a.to_numpy(int), a.prediction_b.to_numpy(int)
        ac, bc = ap == y, bp == y
        f = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_a,
            target=a.target_a, group=a.group_a, label_id=a.label_id_a, candidate=candidate, reference=reference,
            repaired=ac & ~bc, added_error=~ac & bc, changed=ap != bp,
            candidate_correct=ac, reference_correct=bc, candidate_prediction=ap, reference_prediction=bp,
            candidate_confidence=a[[c + '_a' for c in PROB_COLS]].to_numpy().max(1),
            reference_confidence=a[[c + '_b' for c in PROB_COLS]].to_numpy().max(1)))
        f['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, f.group)]
        rows.append(f)
    return pd.concat(rows, ignore_index=True)


def build_statistics(d):
    y, probability, logprob = validate(d)
    contents = sorted(d.content_id.unique())
    cindex = {c: i for i, c in enumerate(contents)}
    cube = np.zeros((4, 3, len(ARMS), 30, 6, 6), dtype=np.int64)
    summaries, classes, confusions, crossings = [], [], [], []
    grouped = d.groupby(['target', 'group', 'arm'], sort=False).indices
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [j for j in range(6) if j not in missing]
            for ai, arm in enumerate(ARMS):
                ix = np.asarray(grouped[(target, group, arm)], dtype=int)
                a = d.iloc[ix]
                require(len(a) == 120 and a.visit_id.is_unique, 'Pool five folds before per-cell F1')
                yy, pred = y[ix], a.prediction.to_numpy(int)
                ci = np.asarray([cindex[c] for c in a.content_id], dtype=int)
                np.add.at(cube[pi, gi, ai], (ci, yy, pred), 1)
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Four repeated visits per global content')
                cm = cube[pi, gi, ai].sum(0)
                f = f1_numpy(cm)
                ce = -logprob[ix, yy]
                brier = ((probability[ix] - np.eye(6)[yy]) ** 2).sum(1)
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
                    row['wrong_confidence' + suffix] = float(probability[ix].max(1)[wrong].mean()) if wrong.any() else 0.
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
    summary, classframe = pd.DataFrame(summaries), pd.DataFrame(classes)
    metrics = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[metrics].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[metrics].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    business = classframe[classframe.scope == 'U'].groupby(['arm', 'label_id'], sort=False).F1.mean().reset_index()
    mapping = d.groupby('content_id').label_id.first().to_dict()
    mult = content_multiplicities(contents, mapping)
    bootstrap = bootstrap_cuda(cube, mult)
    point = f1_u_cuda(tensor(cube.sum(3))[None]).detach().cpu().numpy()[0]
    require(np.max(np.abs(point - pooled.set_index('arm').loc[ARMS, 'F1_U'].to_numpy())) <= 1e-14,
            'Pooled point and shared bootstrap estimand agree')
    results = []
    for spec in contrasts():
        distribution = contrast_values(bootstrap, spec['terms'])
        low, high = np.quantile(distribution, [TAIL, 1 - TAIL])
        results.append(dict(name=spec['name'], terms=spec['terms'], delta_F1_U=float(contrast_values(point, spec['terms'])),
            CI_low=float(low), CI_high=float(high), interaction=len(spec['terms']) == 4,
            positive_increment=bool(low > 0), negative_increment=bool(high < 0)))
    primary = dict(family_name='mechanism', family=FAMILY, coverage=1 - .05 / FAMILY,
        quantiles=[TAIL, 1 - TAIL], draws=DRAWS, seed=SEED, global_contents=30,
        conditional_on_fixed_models=True, external_blind_validation=False,
        statistic='pool five folds then equal deployment/mask full-matrix F1_U', comparisons=results)
    base = summary[summary.arm == 'S'].set_index(['target', 'group'])
    costs = []
    for arm in ARMS:
        a = summary[summary.arm == arm].set_index(['target', 'group'])
        delta = base.F1_C - a.F1_C
        by = delta.groupby('target').mean().to_dict()
        costs.append(dict(arm=arm, overall_C_F1_cost=float(delta.mean()), deployment_C_cost=by,
                          passed=bool(delta.mean() <= .01 and max(by.values()) <= .02)))
    detail = d[['role_id', 'visit_id', 'content_id', 'target', 'group', 'arm', 'label_id', 'prediction']].copy()
    detail['correct'] = detail.prediction.to_numpy(int) == y
    detail['CE'] = -logprob[np.arange(len(d)), y]
    detail['Brier'] = ((probability - np.eye(6)[y]) ** 2).sum(1)
    detail['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, d.group)]
    return dict(summary=summary, pooled=pooled, deployment=deployment, classes=classframe,
        business_U=business, confusion=pd.DataFrame(confusions), crossings=pd.DataFrame(crossings),
        flips=error_flips(d), content_errors=detail, primary=primary, costs=costs,
        bootstrap=bootstrap, multiplicities=mult, content_order=contents, arm_order=list(ARMS))


def save_statistics(d):
    stats = build_statistics(d)
    root, paths = OUT / 'statistics', []
    for key, name in [('summary', 'deployment-mask'), ('pooled', 'pooled'), ('deployment', 'deployment'),
                       ('classes', 'classes'), ('business_U', 'business-U'), ('confusion', 'confusion'),
                       ('crossings', 'C-U-crossings'), ('flips', 'error-flips'), ('content_errors', 'content-errors')]:
        p = root / (name + '.parquet')
        save(stats[key], p)
        paths.append(p)
    for name, value in [('primary-mechanism.json', stats['primary']),
                         ('C-cost.json', dict(reference='S', overall_limit=.01, deployment_limit=.02,
                          point_estimate_practice_screen_not_noninferiority=True, arms=stats['costs']))]:
        p = root / name
        write(p, value)
        paths.append(p)
    frame = pd.DataFrame(stats['bootstrap'], columns=ARMS)
    frame.insert(0, 'draw', np.arange(DRAWS))
    p = root / 'bootstrap.parquet'
    save(frame, p)
    paths.append(p)
    frame = pd.DataFrame(stats['multiplicities'], columns=stats['content_order'])
    frame.insert(0, 'draw', np.arange(DRAWS))
    p = root / 'bootstrap-multiplicities.parquet'
    save(frame, p)
    paths.append(p)
    write(root / 'complete.json', dict(passed=True, rows=len(d), roles=60, logical_endpoints=600, arms=10,
        different_visits=480, contents=30, mechanism_comparisons=7, bootstrap_draws=DRAWS, bootstrap_seed=SEED,
        new_training=False, H_pre_reads=0, target_U_training_numeric_reads=0, files={rel(p): sha(p) for p in paths}))
    return stats
