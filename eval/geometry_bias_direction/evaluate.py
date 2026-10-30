"""GBD1 frozen-prediction statistics and predeclared linear contrasts.

The caller provides a globally sealed, labelled prediction frame.  This module
has no model, material, H-feature, or label-package reader.  Every C/U F1 is
computed from the complete six-class confusion matrix.
"""
if __package__:
    from .common import *
else:
    from common import *

PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
SEED, DRAWS = 20261024, 10000
BUSINESS_CANDIDATE = 'P-ONE-E-B5'


def families():
    """Validate two independent families, including the four-corner contrast."""
    require(set(CONTRAST_FAMILIES) == {'mechanism', 'business'}, 'Two registered GBD1 families')
    expected = {
        'mechanism': [
            {'P-ONE-M-B5': 1, 'P-ONE-M-F': -1},
            {'P-ONE-E-F': 1, 'P-ONE-M-F': -1},
            {'P-ONE-E-B5': 1, 'P-ONE-M-B5': -1},
            {'P-ONE-E-B5': 1, 'P-ONE-E-F': -1, 'P-ONE-M-B5': -1, 'P-ONE-M-F': 1},
            {'P-ONE-M-SB6': 1, 'P-ONE-M-B5': -1},
            {'P-FULL-LR': 1, 'P-ONE-M-SB6': -1},
        ],
        'business': [
            {'P-ONE-E-B5': 1, 'S': -1},
            {'P-ONE-E-B5': 1, 'Post-ONE-E-B5': -1},
            {'P-ONE-E-B5': 1, 'G-ONE-E-B5': -1},
        ],
    }
    for name, specs in CONTRAST_FAMILIES.items():
        require(len(specs) == len(expected[name]), 'Registered family size')
        require(len({s['name'] for s in specs}) == len(specs), 'Unique family contrast names')
        for spec, reference in zip(specs, expected[name]):
            require(spec['terms'] == reference and set(spec['terms']) <= set(ARMS),
                    'Registered contrast coefficients and order: ' + str(spec['name']))
            require(abs(sum(spec['terms'].values())) <= 1e-15, 'Zero-sum contrast coefficients')
    return CONTRAST_FAMILIES


def truth_indices(d):
    y = d.label_id.map(dict(zip(LABELS, range(6))))
    require(not y.isna().any(), 'Unknown six-business label')
    return y.to_numpy(np.int64)


def f1_numpy(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    return np.divide(2 * diagonal, denominator, out=np.zeros_like(diagonal, dtype=float),
                     where=denominator > 0)


def f1_u_cuda(cm):
    """[draw,deployment,mask,arm,6,6] -> [draw,arm]."""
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
        indices = np.asarray([i for i, c in enumerate(contents) if mapping[c] == label], dtype=int)
        require(len(indices) == 5, 'Five contents per business stratum')
        selected = rng.choice(indices, size=(draws, 5), replace=True)
        for j in range(5):
            np.add.at(out, (np.arange(draws), selected[:, j]), 1)
    require(np.all(out.sum(1) == 30), 'Thirty sampled contents in every shared draw')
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
    """The same bootstrap rows are used for all columns of an interaction."""
    require(np.asarray(values).shape[-1] == len(ARMS), 'Contrast arm dimension')
    return sum(float(coefficient) * values[..., ARMS.index(arm)]
               for arm, coefficient in terms.items())


def _validate(d):
    columns = ['role_id', 'target', 'group', 'arm', 'visit_id', 'content_id',
               'label_id', 'prediction', *PROB_COLS, *LOGP_COLS, *SCORE_COLS]
    require(set(columns) <= set(d), 'Complete sealed prediction schema')
    require(len(ARMS) == 32 and len(d) == 46080, 'GBD1 complete 32-arm prediction matrix')
    require(d.role_id.nunique() == 60 and d.visit_id.nunique() == 480 and
            d.content_id.nunique() == 30, 'Sixty roles, 480 different visits, thirty contents')
    require(set(d.arm) == set(ARMS) and set(d.target) == set(PROTOCOLS) and
            set(d.group) == set(MASKS), 'Complete arm/deployment/mask inventory')
    require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Duplicate logical prediction')
    sizes = d.groupby(['role_id', 'arm'], sort=False).size()
    require(len(sizes) == 1920 and sizes.eq(24).all(), '1,920 endpoints with 24 query rows each')
    require(d.groupby('content_id').label_id.nunique().eq(1).all(), 'Unique business per content')
    require(d.groupby('visit_id').content_id.nunique().eq(1).all(), 'Unique content per visit')
    roles = contract()['roles']
    require({r['id'] for r in roles} == set(d.role_id), 'Registered role inventory')
    for role in roles:
        a = d[d.role_id == role['id']]
        require(set(a.target) == {role['target']} and set(a.group) == {role['group']}, 'Registered role route')
        require(set(a.content_id) == set(role['validation_contents']) and
                not set(a.content_id) & set(role['train_contents']), 'Global train/query content isolation')
    y = truth_indices(d)
    pred = d.prediction.to_numpy(int)
    require(np.all((pred >= 0) & (pred < 6)), 'Six-class predictions')
    p, lp, score = [d[cols].to_numpy(float) for cols in [PROB_COLS, LOGP_COLS, SCORE_COLS]]
    require(all(np.isfinite(a).all() for a in [p, lp, score]), 'Finite probability/logp/scores')
    require(p.min() >= 0 and p.max() <= 1 and np.max(np.abs(p.sum(1) - 1)) <= 1e-12, 'Probability simplex')
    shifted = score - score.max(1, keepdims=True)
    replay = shifted - np.log(np.exp(shifted).sum(1, keepdims=True))
    require(np.max(np.abs(replay - lp)) <= 1e-10 * max(1., float(np.abs(lp).max())), 'Score/logp consistency')
    require(np.max(np.abs(np.exp(lp) - p)) <= 1e-12, 'Logp/probability consistency')
    require(np.array_equal(score.argmax(1), pred), 'Saved argmax consistency')
    families()
    return y, p, lp


def _error_pairs():
    out = []
    for specs in families().values():
        for spec in specs:
            positive = [a for a, c in spec['terms'].items() if c == 1]
            negative = [a for a, c in spec['terms'].items() if c == -1]
            if len(positive) == len(negative) == 1:
                out.append((positive[0], negative[0]))
    out.extend([('P-ONE-M-B1', 'P-ONE-M-F'), ('P-ONE-M-B5', 'P-ONE-M-B1'),
                ('P-ONE-E-SB6', 'P-ONE-E-B5'), ('P-FULL-LR', 'G-FULL-LR'),
                ('P-FULL-LR', 'Post-FULL-LR'), ('P-FULL-LR', 'S'), ('P-FULL-LR', 'L-P')])
    out.extend((f'P-CONTENT-{g}-B5', f'P-CONTENT-{g}-F') for g in ['M', 'E'])
    return list(dict.fromkeys(out))


def _flips(d):
    pieces = []
    for candidate, reference in _error_pairs():
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
            suffixes=('_a', '_b'), validate='one_to_one')
        require(len(a) == 1440 and np.array_equal(a.label_id_a, a.label_id_b), 'Paired flip membership')
        y = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        ap, bp = a.prediction_a.to_numpy(int), a.prediction_b.to_numpy(int)
        ac, bc = ap == y, bp == y
        frame = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_a,
            target=a.target_a, group=a.group_a, label_id=a.label_id_a, candidate=candidate, reference=reference,
            repaired=ac & ~bc, added_error=~ac & bc, changed=ap != bp,
            candidate_correct=ac, reference_correct=bc, candidate_prediction=ap, reference_prediction=bp,
            candidate_confidence=a[[c + '_a' for c in PROB_COLS]].to_numpy().max(1),
            reference_confidence=a[[c + '_b' for c in PROB_COLS]].to_numpy().max(1)))
        frame['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, frame.group)]
        pieces.append(frame)
    return pd.concat(pieces, ignore_index=True)


def build_statistics(d):
    """All predictions enter together, never a selected favourable subset."""
    y, prob, logp = _validate(d)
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
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Four repetitions of every global content')
                cm = cube[pi, gi, ai].sum(0)
                f = f1_numpy(cm)
                ce = -logp[ix, yy]
                brier = ((prob[ix] - np.eye(6)[yy]) ** 2).sum(1)
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    selected = np.isin(yy, members)
                    wrong = selected & (pred != yy)
                    row['F1_all' if not suffix else 'F1' + suffix] = float(f[members].mean())
                    row['accuracy' + suffix] = float((pred[selected] == yy[selected]).mean())
                    row['CE' + suffix] = float(ce[selected].mean())
                    row['Brier' + suffix] = float(brier[selected].mean())
                    row['errors' + suffix] = int(wrong.sum())
                    row['max_CE' + suffix] = float(ce[selected].max())
                    row['wrong_confidence' + suffix] = float(prob[ix].max(1)[wrong].mean()) if wrong.any() else 0.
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
            'Point statistic and shared bootstrap estimand agree')
    families_out = {}
    for name, specs in families().items():
        tail = .05 / (2 * len(specs))
        results = []
        for spec in specs:
            distribution = contrast_values(bootstrap, spec['terms'])
            low, high = np.quantile(distribution, [tail, 1 - tail])
            results.append(dict(name=spec['name'], terms=spec['terms'], delta_F1_U=float(contrast_values(point, spec['terms'])),
                CI_low=float(low), CI_high=float(high), positive_increment=bool(low > 0), negative_increment=bool(high < 0),
                interaction=len(spec['terms']) == 4))
        families_out[name] = dict(family_name=name, family=len(specs), coverage=1 - .05 / len(specs),
            quantiles=[tail, 1 - tail], draws=DRAWS, seed=SEED, global_contents=30,
            conditional_on_fixed_models=True, external_blind_validation=False,
            separate_families_not_a_combined_nine_test_95_family=True,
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
    detail['CE'] = -logp[np.arange(len(d)), y]
    detail['Brier'] = ((prob - np.eye(6)[y]) ** 2).sum(1)
    detail['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, d.group)]
    return dict(summary=summary, pooled=pooled, deployment=deployment, classes=classframe,
        business_U=business, confusion=pd.DataFrame(confusions), crossings=pd.DataFrame(crossings),
        flips=_flips(d), content_errors=detail, families=families_out, costs=costs,
        bootstrap=bootstrap, multiplicities=mult, content_order=contents, arm_order=list(ARMS))


def save_statistics(d):
    """The producer owns the prediction and label barriers before this call."""
    stats = build_statistics(d)
    root, paths = OUT / 'statistics', []
    tables = [('summary', 'deployment-mask'), ('pooled', 'pooled'), ('deployment', 'deployment'),
              ('classes', 'classes'), ('business_U', 'business-U'), ('confusion', 'confusion'),
              ('crossings', 'C-U-crossings'), ('flips', 'error-flips'), ('content_errors', 'content-errors')]
    for key, name in tables:
        p = root / (name + '.parquet')
        save(stats[key], p)
        paths.append(p)
    for name, value in stats['families'].items():
        p = root / ('primary-' + name + '.json')
        write(p, value)
        paths.append(p)
    p = root / 'C-cost.json'
    write(p, dict(reference='S', overall_limit=.01, deployment_limit=.02,
                  point_estimate_practice_screen_not_noninferiority=True, arms=stats['costs']))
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
    write(root / 'complete.json', dict(passed=True, rows=len(d), roles=60, logical_endpoints=1920,
        arms=32, visits=480, contents=30, mechanism_comparisons=6, business_comparisons=3,
        bootstrap_draws=DRAWS, bootstrap_seed=SEED, H_pre_reads=0, target_U_training_numeric_reads=0,
        new_training=False, files={rel(p): sha(p) for p in paths}))
    return stats
