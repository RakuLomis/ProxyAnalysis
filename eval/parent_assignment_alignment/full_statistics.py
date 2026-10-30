"""PAD1 43-rule full-matrix statistics and independent NumPy replay.

Only sealed predictions are consumed.  Content multiplicities are shared by
every deployment, mask, repetition and arm; six-class matrices are pooled over
the five held-content folds before F1_U is averaged over deployment and mask.
``synthetic_test`` needs no contract, historical package, H read or GPU.
"""
if __package__:
    from .common import *
else:
    from common import *

PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
SCORE_COLS = [f'score{i}' for i in range(6)]
DRAWS, FAMILY = 10000, len(PRIMARY)
TAIL = .05 / (2 * FAMILY)
FULL = OUT / 'full'
STAT = FULL / 'statistics'
ROLE_COUNT = len(PROTOCOLS) * len(MASKS) * 5
VISITS_PER_ROLE, CONTENTS, REPEATS = 24, 30, 4
ENDPOINTS = ROLE_COUNT * len(ARMS)
ROWS = ENDPOINTS * VISITS_PER_ROLE
TABLES = {'summary': 'deployment-mask', 'pooled': 'pooled', 'deployment': 'deployment',
          'classes': 'classes', 'business': 'business', 'business_U': 'business-U',
          'deployment_business': 'deployment-business', 'content': 'content',
          'confusion': 'confusion', 'crossings': 'C-U-crossings', 'flips': 'error-flips',
          'flip_summary': 'error-flip-summary', 'content_errors': 'content-errors'}
EXTRA_TABLES = {'allseed_distribution': 'allseed-distribution',
                'finite_assignment_summary': 'finite-assignment-summary', 'progression': 'progression'}


def contrasts(cfg=None):
    require(len(ARMS) == 43 and len(set(ARMS)) == 43 and FAMILY == 9,
            'Frozen PAD1 rule/family inventory')
    expected = []
    for head in HEAD_KINDS:
        for policy, controls in [('REP', ['REP' + str(i) + '-' + head for i in range(1, 4)]),
                                 ('MIX', ['MIX' + str(i).zfill(2) + '-' + head for i in range(1, 9)]),
                                 ('MARG', ['MARG-' + head])]:
            expected.append(dict(name='ID-' + head + '-mean-' + policy,
                                 terms={'ID-' + head: 1., **{a: -1. / len(controls) for a in controls}}))
    require(PRIMARY == expected, 'Exactly three registered assignment comparisons per head')
    if cfg is not None:
        require(cfg['primary_family'] == PRIMARY and cfg.get('bootstrap_seed') == SEED and
                cfg.get('bootstrap_draws') == DRAWS, 'Frozen nine-test PAD1 family and bootstrap policy')
    return [dict(name=s['name'], terms=dict(s['terms'])) for s in PRIMARY]


def _cfg():
    if __package__:
        from . import full_contract
    else:
        import full_contract
    return full_contract.contract()


def f1_numpy(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1) + cm.sum(-2)
    return np.divide(2. * diagonal, denominator, out=np.zeros_like(diagonal, dtype=float),
                     where=denominator > 0)


def estimand_numpy(cm):
    """cm has [..., deployment, mask, arm, true, predicted] axes."""
    f = f1_numpy(cm)
    selected = [np.take(f[..., gi, :, :], members, axis=-1).mean(-1)
                for gi, members in enumerate(MASKS.values())]
    return np.stack(selected, axis=-2).mean(axis=(-3, -2))


def _estimand_cuda(cm):
    diagonal = torch.diagonal(cm, dim1=-2, dim2=-1)
    den = cm.sum(-1) + cm.sum(-2)
    f = torch.where(den > 0, 2 * diagonal / den, torch.zeros_like(diagonal))
    selected = [f[:, :, gi].index_select(-1, tensor(members, torch.long)).mean(-1)
                for gi, members in enumerate(MASKS.values())]
    return torch.stack(selected, 2).mean((1, 2))


def content_multiplicities(contents, mapping, draws=DRAWS, seed=SEED):
    rng = np.random.default_rng(seed); out = np.zeros((draws, len(contents)), dtype=np.int64)
    require(len(contents) == 30 and len(set(contents)) == 30, 'Thirty independent global contents')
    for label in LABELS:
        indices = np.asarray([i for i, c in enumerate(contents) if mapping[c] == label], dtype=int)
        require(len(indices) == 5, 'Five global contents per business stratum')
        chosen = rng.choice(indices, size=(draws, 5), replace=True)
        for j in range(5):
            np.add.at(out, (np.arange(draws), chosen[:, j]), 1)
    require(np.all(out.sum(1) == 30), 'Each draw samples thirty whole content clusters')
    return out


def bootstrap_cuda(cube, multiplicities, chunk=128):
    data, mass = tensor(cube), tensor(multiplicities); out = []
    for start in range(0, len(multiplicities), chunk):
        guard()
        cm = torch.einsum('bc,pgacij->bpgaij', mass[start:start + chunk], data)
        out.append(_estimand_cuda(cm).detach().cpu().numpy())
    return np.concatenate(out)


def bootstrap_numpy(cube, multiplicities, chunk=128):
    return np.concatenate([estimand_numpy(np.einsum('bc,pgacij->bpgaij',
                          multiplicities[start:start + chunk], cube))
                          for start in range(0, len(multiplicities), chunk)])


def contrast_values(values, terms):
    require(np.asarray(values).shape[-1] == len(ARMS), '43-rule contrast dimension')
    return sum(float(coefficient) * values[..., ARMS.index(arm)] for arm, coefficient in terms.items())


def validate(data, cfg):
    cols = ['role_id', 'target', 'group', 'arm', 'visit_id', 'content_id', 'label_id',
            'prediction', *PROB_COLS, *LOGP_COLS, *SCORE_COLS]
    require(set(cols) <= set(data) and data[cols].notna().all().all(), 'Complete scored prediction schema')
    require(cfg['arms'] == ARMS and ARMS == OLD_ARMS + NEW_ARMS and len(set(ARMS)) == len(ARMS),
            'Frozen 43-rule identity/order')
    require(len(data) == ROWS and data.role_id.nunique() == ROLE_COUNT and data.visit_id.nunique() == 480 and
            data.content_id.nunique() == 30, 'Complete registered endpoint/row PAD1 matrix')
    require(set(data.arm) == set(ARMS) and set(data.target) == set(PROTOCOLS) and
            set(data.group) == set(MASKS), 'All arms/deployments/masks present')
    require(not data.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Unique logical H predictions')
    sizes = data.groupby(['role_id', 'arm']).size()
    require(len(sizes) == ENDPOINTS and sizes.eq(24).all(), 'Each registered endpoint has 24 predictions')
    require(data.groupby('content_id').label_id.nunique().eq(1).all() and
            data.groupby('visit_id')[['content_id', 'label_id', 'target']].nunique().eq(1).all().all(),
            'Global content/business/visit/deployment identity')
    roles = cfg['roles']; require(len(roles) == ROLE_COUNT and {r['id'] for r in roles} == set(data.role_id),
                                'Registered full role inventory')
    for r in roles:
        d = data[data.role_id == r['id']]
        require(set(d.target) == {r['target']} and set(d.group) == {r['group']} and
                set(d.content_id) == set(r['validation_contents']) and
                not set(d.content_id) & set(r['train_contents']), 'Role routing and global H/train exclusion')
        require(d.groupby(['arm', 'content_id']).size().eq(4).all(), 'Four repeated H visits per content')
    y = data.label_id.map(dict(zip(LABELS, range(6))))
    require(y.notna().all(), 'Known six-business label registry')
    y = y.to_numpy(np.int64); prediction = data.prediction.to_numpy(np.int64)
    require(np.array_equal(data.prediction.to_numpy(), prediction) and
            np.all((prediction >= 0) & (prediction < 6)), 'Six-class integer predictions')
    p, lp, scores = [data[c].to_numpy(float) for c in [PROB_COLS, LOGP_COLS, SCORE_COLS]]
    require(all(np.isfinite(v).all() for v in [p, lp, scores]), 'Finite probability/logp/scores')
    require(p.min() >= 0 and p.max() <= 1 and np.max(np.abs(p.sum(1) - 1)) <= 1e-12,
            'Six-class probability simplex')
    shifted = scores - scores.max(1, keepdims=True)
    replay = shifted - np.log(np.exp(shifted).sum(1, keepdims=True))
    require(np.max(np.abs(replay - lp)) <= 1e-10 * max(1., float(np.abs(lp).max())) and
            np.max(np.abs(np.exp(lp) - p)) <= 1e-12, 'Score/logp/probability replay')
    require(np.array_equal(scores.argmax(1), prediction), 'Saved full six-class argmax')
    contrasts(cfg)
    return y, p, lp


def error_pairs():
    pairs = []
    for head in HEAD_KINDS:
        controls = ['REP' + str(i) + '-' + head for i in range(1, 4)]
        controls += ['MIX' + str(i).zfill(2) + '-' + head for i in range(1, 9)]
        controls += ['MARG-' + head, 'PP', 'RR', 'S', 'L-P']
        pairs.extend(('ID-' + head, a) for a in controls)
        pairs.append(('MARG-' + head, 'PP'))
    require(len(pairs) == len(set(pairs)) == 51, 'Exactly 51 frozen directed PAD1 error comparisons')
    return pairs


def error_flips(data):
    rows = []; label_map = dict(zip(LABELS, range(6)))
    keep = ['role_id', 'visit_id', 'content_id', 'target', 'group', 'label_id', 'prediction', *PROB_COLS]
    by = {arm: data[data.arm == arm][keep] for arm in ARMS}
    for candidate, reference in error_pairs():
        a = by[candidate].merge(by[reference], on=['role_id', 'visit_id'],
             suffixes=('_a', '_b'), validate='one_to_one')
        require(len(a) == ROLE_COUNT * VISITS_PER_ROLE and np.array_equal(a.label_id_a, a.label_id_b) and
                np.array_equal(a.content_id_a, a.content_id_b), 'Every error flip uses identical H membership')
        y = a.label_id_a.map(label_map).to_numpy(int)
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


def _metrics(y, pred, prob, logp, select):
    wrong = select & (pred != y)
    ce = -logp[np.arange(len(y)), y]
    brier = ((prob - np.eye(6)[y]) ** 2).sum(1)
    return dict(accuracy=float((pred[select] == y[select]).mean()), CE=float(ce[select].mean()),
                Brier=float(brier[select].mean()), errors=int(wrong.sum()), correct=int((select & ~wrong).sum()),
                max_CE=float(ce[select].max()),
                wrong_confidence=float(prob.max(1)[wrong].mean()) if wrong.any() else 0.)


def _primary(point, bootstrap):
    results = []
    for spec in contrasts():
        low, high = np.quantile(contrast_values(bootstrap, spec['terms']), [TAIL, 1 - TAIL])
        results.append(dict(**spec, delta_F1_U=float(contrast_values(point, spec['terms'])),
                            CI_low=float(low), CI_high=float(high),
                            positive_increment=bool(low > 0), negative_increment=bool(high < 0)))
    return dict(family_name='parent-assignment-alignment', family=FAMILY, coverage=1 - .05 / FAMILY,
                quantiles=[TAIL, 1 - TAIL], draws=len(bootstrap), seed=SEED, global_contents=30,
                conditional_on_fixed_models=True, conditional_on_fixed_finite_assignments=True,
                external_blind_validation=False, probabilities_averaged=False, matrices_pooled_across_models=False,
                statistic='per implementation pool five folds then equal deployment/mask full-six-class F1_U; '
                          'contrast ID against the finite mean of complete-model metrics',
                comparisons=results)


def _assignment_tables(pooled, deployment):
    """Summaries of complete-model metrics; no probability or matrix ensemble."""
    index = pooled.set_index('arm')
    metrics = [c for c in pooled if c not in ['arm', 'worst_deployment_F1_U']]
    seeds, distribution, progression = [], [], []
    for head in HEAD_KINDS:
        rep = ['REP' + str(i) + '-' + head for i in range(1, 4)]
        mix = ['MIX' + str(i).zfill(2) + '-' + head for i in range(1, 9)]
        for i, arm in enumerate(mix, 1):
            seeds.append(dict(head=head, policy='MIX', seed_index=i, base_seed=2026102700 + i,
                              arm=arm, **{c: float(index.loc[arm, c]) for c in metrics},
                              worst_deployment_F1_U=float(index.loc[arm, 'worst_deployment_F1_U'])))
        for policy, members in [('REP', rep), ('MIX', mix)]:
            row = dict(head=head, policy=policy, implementations=len(members), std_ddof=0,
                       conditional_on_fixed_finite_assignments=True)
            for c in metrics:
                values = index.loc[members, c].to_numpy(float)
                row.update({c + '_mean': float(values.mean()), c + '_std': float(values.std(ddof=0)),
                            c + '_min': float(values.min()), c + '_max': float(values.max())})
            distribution.append(row)
        for policy, members in [('PP', ['PP']), ('ID', ['ID-' + head]), ('REP', rep),
                                ('MIX', mix), ('MARG', ['MARG-' + head])]:
            values = index.loc[members, metrics].mean()
            by_deployment = deployment[deployment.arm.isin(members)].groupby('target').F1_U.mean()
            require(set(by_deployment.index) == set(PROTOCOLS), 'Every policy has all deployments')
            progression.append(dict(head=head, policy=policy, implementations=len(members),
                                    arms='|'.join(members), **{c: float(values[c]) for c in metrics},
                                    worst_deployment_F1_U=float(by_deployment.min()),
                                    complete_model_metrics_averaged=True, probabilities_averaged=False,
                                    matrices_pooled_across_models=False))
    return dict(allseed_distribution=pd.DataFrame(seeds),
                finite_assignment_summary=pd.DataFrame(distribution), progression=pd.DataFrame(progression))


def build_statistics(data, cfg, *, draws=DRAWS, cuda=True):
    """Pure inputs except CUDA budget checks; reduced draws are synthetic-only."""
    y, probability, logprob = validate(data, cfg)
    contents = sorted(data.content_id.unique()); cindex = {c: i for i, c in enumerate(contents)}
    cube = np.zeros((len(PROTOCOLS), len(MASKS), len(ARMS), CONTENTS, len(LABELS), len(LABELS)), dtype=np.int64)
    summaries, classes, confusions, crossings = [], [], [], []
    grouped = data.groupby(['target', 'group', 'arm'], sort=False).indices
    for pi, target in enumerate(PROTOCOLS):
        if cuda:
            guard()
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [j for j in range(6) if j not in missing]
            for ai, arm in enumerate(ARMS):
                ix = np.asarray(grouped[(target, group, arm)], dtype=int); a = data.iloc[ix]
                require(len(a) == 120 and a.visit_id.is_unique, 'Five folds pooled before six-class F1')
                yy, pred = y[ix], a.prediction.to_numpy(int)
                ci = np.asarray([cindex[c] for c in a.content_id], dtype=int)
                np.add.at(cube[pi, gi, ai], (ci, yy, pred), 1)
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Four visits for every content/cell')
                cm = cube[pi, gi, ai].sum(0); f = f1_numpy(cm)
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    row['F1_all' if not suffix else 'F1' + suffix] = float(f[members].mean())
                    for key, value in _metrics(yy, pred, probability[ix], logprob[ix], np.isin(yy, members)).items():
                        row[key + suffix] = value
                summaries.append(row)
                for k in range(6):
                    classes.append(dict(target=target, group=group, arm=arm, label_id=LABELS[k],
                         truth=k, scope='U' if k in missing else 'C', F1=float(f[k]),
                         **_metrics(yy, pred, probability[ix], logprob[ix], yy == k)))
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
    classmetrics = ['F1', 'CE', 'Brier', 'accuracy', 'errors', 'correct', 'max_CE', 'wrong_confidence']
    business = classframe.groupby(['arm', 'label_id'], sort=False)[classmetrics].mean().reset_index()
    business_u = classframe[classframe.scope == 'U'].groupby(
                   ['arm', 'label_id'], sort=False)[classmetrics].mean().reset_index()
    dep_business = classframe.groupby(['target', 'arm', 'label_id'], sort=False)[classmetrics].mean().reset_index()
    mapping = data.groupby('content_id').label_id.first().to_dict()
    mult = content_multiplicities(contents, mapping, draws=draws)
    bootstrap = bootstrap_cuda(cube, mult) if cuda else bootstrap_numpy(cube, mult)
    point = estimand_numpy(cube.sum(3))
    require(np.max(np.abs(point - pooled.set_index('arm').loc[ARMS, 'F1_U'].to_numpy())) <= 1e-14,
            'Point F1_U and bootstrap estimand agree')
    baseline = summary[summary.arm == 'S'].set_index(['target', 'group']); costs = []
    for arm in ARMS:
        delta = baseline.F1_C - summary[summary.arm == arm].set_index(['target', 'group']).F1_C
        by = delta.groupby('target').mean().to_dict()
        costs.append(dict(arm=arm, overall_C_F1_cost=float(delta.mean()), deployment_C_cost=by,
                          passed=bool(delta.mean() <= .01 and max(by.values()) <= .02)))
    detail = data[['role_id', 'visit_id', 'content_id', 'target', 'group', 'arm', 'label_id', 'prediction']].copy()
    detail['correct'] = detail.prediction.to_numpy(int) == y
    detail['CE'] = -logprob[np.arange(len(data)), y]
    detail['Brier'] = ((probability - np.eye(6)[y]) ** 2).sum(1)
    detail['confidence'] = probability.max(1); detail['true_class_probability'] = probability[np.arange(len(data)), y]
    detail['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, data.group)]
    content = detail.groupby(['arm', 'target', 'group', 'content_id', 'label_id', 'is_U'],
                            sort=False)[['correct', 'CE', 'Brier', 'confidence']].mean().reset_index()
    flips = error_flips(data)
    flip_summary = flips.groupby(['candidate', 'reference', 'target', 'group', 'is_U'],
                                sort=False)[['repaired', 'added_error', 'changed']].sum().reset_index()
    return dict(summary=summary, pooled=pooled, deployment=deployment, classes=classframe,
                business=business, business_U=business_u, deployment_business=dep_business, content=content,
                confusion=pd.DataFrame(confusions), crossings=pd.DataFrame(crossings), flips=flips,
                flip_summary=flip_summary, content_errors=detail, primary=_primary(point, bootstrap), costs=costs,
                bootstrap=bootstrap, multiplicities=mult, content_order=contents, arm_order=list(ARMS),
                **_assignment_tables(pooled, deployment))


def _scoring_barrier():
    m = sealed(FULL / 'scoring-input-complete.json')
    require(m.get('rows') == ROWS and m.get('endpoints') == ENDPOINTS and m.get('arms') == len(ARMS) and
            m.get('roles') == ROLE_COUNT and
            m.get('predictions_complete_sha256') == sha(FULL / 'predictions-complete.json'),
            'Complete prediction/label merge must be sealed before statistics')
    p = FULL / 'predictions/scored-visits.parquet'
    require(m['files'].get(rel(p)) == sha(p), 'Statistics input bound to global scoring receipt')
    return m


def save_statistics(data=None, cfg=None):
    _scoring_barrier(); cfg = _cfg() if cfg is None else cfg
    if (STAT / 'complete.json').exists():
        m = sealed(STAT / 'complete.json')
        require(m.get('scoring_input_sha256') == sha(FULL / 'scoring-input-complete.json'),
                'Existing statistics input binding')
        return m
    sealed_data = pd.read_parquet(FULL / 'predictions/scored-visits.parquet')
    if data is not None:
        require(data.equals(sealed_data), 'Statistics caller must equal the sealed scoring data')
    stats = build_statistics(sealed_data, cfg); paths = []
    for key, name in {**TABLES, **EXTRA_TABLES}.items():
        path = STAT / (name + '.parquet'); save(stats[key], path); paths.append(path)
    cost = dict(reference='S', overall_limit=.01, deployment_limit=.02,
                point_estimate_practice_screen_not_noninferiority=True, arms=stats['costs'])
    for name, value in [('primary-mechanism.json', stats['primary']), ('C-cost.json', cost)]:
        path = STAT / name; write(path, value); paths.append(path)
    for name, values, columns in [('bootstrap', stats['bootstrap'], ARMS),
                                 ('bootstrap-multiplicities', stats['multiplicities'], stats['content_order'])]:
        frame = pd.DataFrame(values, columns=columns); frame.insert(0, 'draw', np.arange(DRAWS))
        path = STAT / (name + '.parquet'); save(frame, path); paths.append(path)
    seal(STAT / 'complete.json', paths, rows=ROWS, roles=ROLE_COUNT, logical_endpoints=ENDPOINTS, arms=len(ARMS),
         different_visits=480, contents=30, primary_comparisons=FAMILY, bootstrap_draws=DRAWS, bootstrap_seed=SEED,
         registered_error_pairs=len(error_pairs()), error_flip_rows=ROLE_COUNT * VISITS_PER_ROLE * len(error_pairs()),
         MIX_implementations=8, REP_implementations=3, conditional_on_fixed_finite_assignments=True,
         scoring_input_sha256=sha(FULL / 'scoring-input-complete.json'), new_training=False,
         raw_H_feature_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0)
    return read(STAT / 'complete.json')


def _close(actual, expected, name, tolerance=1e-12):
    a, b = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    require(a.shape == b.shape, 'Independent replay dimensions: ' + name)
    error = float(np.max(np.abs(a - b))) if a.size else 0.
    require(np.isfinite(error) and error <= tolerance, 'Independent replay values: ' + name)
    return error


def _independent(data, draws=DRAWS):
    """Second construction: bincount matrices, scalar F1 and direct resampling.

    It does not call build_statistics, content_multiplicities, bootstrap_numpy,
    estimand_numpy or f1_numpy, so indexing/axis mistakes have a separate check.
    """
    contents = sorted(data.content_id.unique()); mapping = data.groupby('content_id').label_id.first().to_dict()
    cube = np.zeros((len(PROTOCOLS), len(MASKS), len(ARMS), CONTENTS, len(LABELS), len(LABELS)), dtype=np.int64); rows = []; classrows = []; crosses = []
    for pi, target in enumerate(PROTOCOLS):
        for gi, (group, missing) in enumerate(MASKS.items()):
            seen = [k for k in range(6) if k not in missing]
            for ai, arm in enumerate(ARMS):
                a = data[(data.target == target) & (data.group == group) & (data.arm == arm)]
                yy = a.label_id.map(dict(zip(LABELS, range(6)))).to_numpy(int)
                pred = a.prediction.to_numpy(int); prob = a[PROB_COLS].to_numpy(float)
                lp = a[LOGP_COLS].to_numpy(float)
                for ci, content in enumerate(contents):
                    selected = a.content_id.to_numpy() == content
                    cube[pi, gi, ai, ci] = np.bincount(6 * yy[selected] + pred[selected], minlength=36).reshape(6, 6)
                cm = cube[pi, gi, ai].sum(0)
                require(np.all(cube[pi, gi, ai].sum((1, 2)) == 4), 'Independent four-repeat content coverage')
                f = np.asarray([2 * cm[k, k] / (cm[k].sum() + cm[:, k].sum())
                                if cm[k].sum() + cm[:, k].sum() else 0. for k in range(6)])
                ce = np.asarray([-lp[i, truth] for i, truth in enumerate(yy)])
                brier = np.asarray([sum((p - (j == truth)) ** 2 for j, p in enumerate(prob[i]))
                                    for i, truth in enumerate(yy)])
                row = dict(target=target, group=group, arm=arm)
                for suffix, members in [('', list(range(6))), ('_U', missing), ('_C', seen)]:
                    take = np.isin(yy, members); wrong = take & (yy != pred)
                    row['F1_all' if not suffix else 'F1' + suffix] = float(f[members].mean())
                    for key, value in dict(accuracy=float((yy[take] == pred[take]).mean()), CE=float(ce[take].mean()),
                        Brier=float(brier[take].mean()), errors=int(wrong.sum()), correct=int((take & (yy == pred)).sum()),
                        max_CE=float(ce[take].max()), wrong_confidence=float(prob.max(1)[wrong].mean()) if wrong.any() else 0.).items():
                        row[key + suffix] = value
                rows.append(row)
                for k in range(6):
                    take = yy == k; wrong = take & (yy != pred)
                    classrows.append(dict(target=target, group=group, arm=arm, label_id=LABELS[k], truth=k,
                        scope='U' if k in missing else 'C', F1=float(f[k]), accuracy=float((yy[take] == pred[take]).mean()),
                        CE=float(ce[take].mean()), Brier=float(brier[take].mean()), errors=int(wrong.sum()),
                        correct=int((take & (yy == pred)).sum()), max_CE=float(ce[take].max()),
                        wrong_confidence=float(prob.max(1)[wrong].mean()) if wrong.any() else 0.))
                crosses.append(dict(target=target, group=group, arm=arm,
                    U_correct=int(sum(cm[k, k] for k in missing)), C_correct=int(sum(cm[k, k] for k in seen)),
                    U_to_C=int(sum(cm[k, j] for k in missing for j in seen)),
                    C_to_U=int(sum(cm[k, j] for k in seen for j in missing)),
                    U_to_U_error=int(sum(cm[k, j] for k in missing for j in missing if k != j)),
                    C_to_C_error=int(sum(cm[k, j] for k in seen for j in seen if k != j))))
    rng = np.random.default_rng(SEED); mult = np.zeros((draws, 30), dtype=np.int64)
    for business in LABELS:
        indices = np.asarray([i for i, c in enumerate(contents) if mapping[c] == business], dtype=int)
        chosen = rng.choice(indices, size=(draws, 5), replace=True)
        for index in indices:
            mult[:, index] = (chosen == index).sum(1)
    output = []
    for start in range(0, draws, 128):
        guard()
        cm = np.einsum('bc,pgacij->bpgaij', mult[start:start + 128], cube)
        accum = np.zeros((len(cm), len(ARMS)), dtype=float)
        for pi in range(len(PROTOCOLS)):
            for gi, members in enumerate(MASKS.values()):
                for k in members:
                    num = 2. * cm[:, pi, gi, :, k, k]
                    den = cm[:, pi, gi, :, k, :].sum(-1) + cm[:, pi, gi, :, :, k].sum(-1)
                    accum += np.divide(num, den, out=np.zeros_like(num), where=den > 0) / (len(PROTOCOLS) * len(MASKS) * len(members))
        output.append(accum)
    return dict(cube=cube, summary=pd.DataFrame(rows), classes=pd.DataFrame(classrows),
                crossings=pd.DataFrame(crosses), bootstrap=np.concatenate(output),
                multiplicities=mult, content_order=contents)


def verify_statistics(data=None, cfg=None):
    """Rebuild frozen statistics independently using only scored predictions."""
    _scoring_barrier(); receipt = sealed(STAT / 'complete.json'); cfg = _cfg() if cfg is None else cfg
    require(receipt.get('rows') == ROWS and receipt.get('logical_endpoints') == ENDPOINTS and
            receipt.get('arms') == len(ARMS) and receipt.get('primary_comparisons') == FAMILY and
            receipt.get('roles') == ROLE_COUNT and
            receipt.get('registered_error_pairs') == len(error_pairs()) and
            receipt.get('error_flip_rows') == ROLE_COUNT * VISITS_PER_ROLE * len(error_pairs()) and
            receipt.get('bootstrap_seed') == SEED and receipt.get('bootstrap_draws') == DRAWS and
            receipt.get('scoring_input_sha256') == sha(FULL / 'scoring-input-complete.json'),
            'Complete PAD1 statistics policy and inventory')
    saved_data = pd.read_parquet(FULL / 'predictions/scored-visits.parquet')
    if data is not None:
        require(data.equals(saved_data), 'Independent verifier uses the sealed scoring input')
    data = saved_data; validate(data, cfg); replay = _independent(data)
    summary, classes = replay['summary'], replay['classes']; errors = {}
    metrics = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[metrics].mean().reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False)[metrics].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deployment.groupby('arm').F1_U.min())
    cmrows = [dict(target=p, group=g, arm=a, true_label=i, predicted_label=j,
                   count=int(replay['cube'][pi, gi, ai, :, i, j].sum()))
              for pi, p in enumerate(PROTOCOLS) for gi, g in enumerate(MASKS)
              for ai, a in enumerate(ARMS) for i in range(6) for j in range(6)]
    classmetrics = ['F1', 'CE', 'Brier', 'accuracy', 'errors', 'correct', 'max_CE', 'wrong_confidence']
    expected_tables = dict(summary=summary, pooled=pooled, deployment=deployment, classes=classes,
        business=classes.groupby(['arm', 'label_id'], sort=False)[classmetrics].mean().reset_index(),
        business_U=classes[classes.scope == 'U'].groupby(['arm', 'label_id'], sort=False)[classmetrics].mean().reset_index(),
        deployment_business=classes.groupby(['target', 'arm', 'label_id'], sort=False)[classmetrics].mean().reset_index(),
        confusion=pd.DataFrame(cmrows), crossings=replay['crossings'])
    yy = data.label_id.map(dict(zip(LABELS, range(6)))).to_numpy(int)
    pp = data[PROB_COLS].to_numpy(float); lp = data[LOGP_COLS].to_numpy(float)
    detail = data[['role_id', 'visit_id', 'content_id', 'target', 'group', 'arm', 'label_id', 'prediction']].copy()
    detail['correct'] = data.prediction.to_numpy(int) == yy
    detail['CE'] = np.asarray([-lp[i, truth] for i, truth in enumerate(yy)])
    detail['Brier'] = np.asarray([np.dot(v, v) - 2 * v[truth] + 1 for v, truth in zip(pp, yy)])
    detail['confidence'] = np.max(pp, axis=1)
    detail['true_class_probability'] = np.asarray([p[truth] for p, truth in zip(pp, yy)])
    detail['is_U'] = np.asarray([truth in MASKS[group] for truth, group in zip(yy, data.group)])
    expected_tables['content_errors'] = detail
    expected_tables['content'] = detail.groupby(
        ['arm', 'target', 'group', 'content_id', 'label_id', 'is_U'], sort=False)[
        ['correct', 'CE', 'Brier', 'confidence']].mean().reset_index()
    expected_tables.update(_assignment_tables(pooled, deployment))
    for key, expected in expected_tables.items():
        actual = pd.read_parquet(STAT / ({**TABLES, **EXTRA_TABLES}[key] + '.parquet'))
        require(set(actual) == set(expected) and len(actual) == len(expected), 'Independent table schema: ' + key)
        numerical = expected.select_dtypes(include='number').columns.tolist()
        identity = [c for c in expected if c not in numerical]
        require(actual[identity].equals(expected[identity]), 'Independent table identities: ' + key)
        errors[key] = _close(actual[numerical], expected[numerical], key)
    saved = pd.read_parquet(STAT / 'bootstrap-multiplicities.parquet')
    require(saved.columns.tolist() == ['draw', *replay['content_order']] and
            np.array_equal(saved['draw'], np.arange(DRAWS)) and
            np.array_equal(saved[replay['content_order']], replay['multiplicities']), 'Independent shared cluster draws')
    saved = pd.read_parquet(STAT / 'bootstrap.parquet')
    require(saved.columns.tolist() == ['draw', *ARMS] and np.array_equal(saved['draw'], np.arange(DRAWS)),
            'Independent bootstrap draw/arm order')
    errors['bootstrap'] = _close(saved[ARMS], replay['bootstrap'], '10,000 shared-content draws')
    primary = read(STAT / 'primary-mechanism.json')
    require(primary['family'] == FAMILY and primary['draws'] == DRAWS and primary['seed'] == SEED and
            abs(primary['coverage'] - (1 - .05 / FAMILY)) <= 1e-15 and
            [r['name'] for r in primary['comparisons']] == [s['name'] for s in contrasts()],
            'Nine registered Bonferroni comparisons and interval coverage')
    interval_error = 0.; point = pooled.set_index('arm').loc[ARMS, 'F1_U'].to_numpy()
    for saved, spec in zip(primary['comparisons'], PRIMARY):
        require(saved['terms'] == spec['terms'], 'Independent primary contrast terms')
        identity = [a for a, coefficient in spec['terms'].items() if coefficient == 1.]
        controls = [a for a, coefficient in spec['terms'].items() if coefficient < 0.]
        require(len(identity) == 1 and controls and len(spec['terms']) == 1 + len(controls) and
                all(abs(spec['terms'][a] + 1. / len(controls)) <= 1e-15 for a in controls),
                'Independent ID-minus-finite-mean contrast form')
        ai = ARMS.index(identity[0]); bi = [ARMS.index(a) for a in controls]
        distribution = replay['bootstrap'][:, ai] - replay['bootstrap'][:, bi].mean(1)
        low, high = np.quantile(distribution, [TAIL, 1 - TAIL])
        interval_error = max(interval_error, _close([saved['delta_F1_U'], saved['CI_low'], saved['CI_high']],
                            [point[ai] - point[bi].mean(), low, high], 'Registered primary interval'))
        require(saved['positive_increment'] == bool(low > 0) and saved['negative_increment'] == bool(high < 0),
                'Independent interval direction')
    cost = read(STAT / 'C-cost.json')
    require(cost['reference'] == 'S' and cost['overall_limit'] == .01 and cost['deployment_limit'] == .02 and
            cost['point_estimate_practice_screen_not_noninferiority'] is True and
            [r['arm'] for r in cost['arms']] == ARMS, 'Fixed C-cost practice screen')
    base = summary[summary.arm == 'S'].set_index(['target', 'group'])
    for item in cost['arms']:
        delta = base.F1_C - summary[summary.arm == item['arm']].set_index(['target', 'group']).F1_C
        by = delta.groupby('target').mean().to_dict()
        _close([item['overall_C_F1_cost'], *[item['deployment_C_cost'][p] for p in PROTOCOLS]],
               [delta.mean(), *[by[p] for p in PROTOCOLS]], 'Independent C cost')
        require(item['passed'] == bool(delta.mean() <= .01 and max(by.values()) <= .02), 'Independent cost screen flag')
    flips = pd.read_parquet(STAT / 'error-flips.parquet')
    require(set(zip(flips.candidate, flips.reference)) == set(error_pairs()) and
            len(flips) == ROLE_COUNT * VISITS_PER_ROLE * len(error_pairs()), 'Complete prespecified pairwise error-flip matrix')
    for (candidate, reference), saved in flips.groupby(['candidate', 'reference'], sort=False):
        a = data[data.arm == candidate].merge(data[data.arm == reference], on=['role_id', 'visit_id'],
                      suffixes=('_a', '_b'), validate='one_to_one').sort_values(['role_id', 'visit_id'])
        saved = saved.sort_values(['role_id', 'visit_id']); yy = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy(int) == yy, a.prediction_b.to_numpy(int) == yy
        require(np.array_equal(saved.repaired, ac & ~bc) and np.array_equal(saved.added_error, ~ac & bc) and
                np.array_equal(saved.changed, a.prediction_a.to_numpy() != a.prediction_b.to_numpy()) and
                np.array_equal(saved.candidate_correct, ac) and np.array_equal(saved.reference_correct, bc),
                'Independent repaired/added/changed error identity')
        require(np.array_equal(saved.content_id, a.content_id_a) and np.array_equal(saved.target, a.target_a) and
                np.array_equal(saved.group, a.group_a) and np.array_equal(saved.label_id, a.label_id_a) and
                np.array_equal(saved.candidate_prediction, a.prediction_a) and
                np.array_equal(saved.reference_prediction, a.prediction_b) and
                np.array_equal(saved.is_U, [truth in MASKS[group] for truth, group in zip(yy, a.group_a)]),
                'Independent error-flip route, label and C/U identity')
        _close(saved.candidate_confidence, a[[c + '_a' for c in PROB_COLS]].to_numpy().max(1),
               'Independent candidate error confidence')
        _close(saved.reference_confidence, a[[c + '_b' for c in PROB_COLS]].to_numpy().max(1),
               'Independent reference error confidence')
    flip_summary = flips.groupby(['candidate', 'reference', 'target', 'group', 'is_U'],
                                sort=False)[['repaired', 'added_error', 'changed']].sum().reset_index()
    require(pd.read_parquet(STAT / 'error-flip-summary.parquet').equals(flip_summary),
            'Independent deployment/mask/C-U flip counts')
    result = dict(passed=True, verifier='PAD1-independent-NumPy-statistics-v1', rows=len(data), roles=ROLE_COUNT,
         logical_endpoints=ENDPOINTS, arms=len(ARMS), different_visits=480, contents=30, bootstrap_draws=DRAWS,
         bootstrap_seed=SEED, primary_family=FAMILY, errors=errors, interval_max_error=interval_error,
         all_pairwise_error_flips=len(error_pairs()), new_training=False, raw_H_feature_reads=0,
         registered_error_pairs=len(error_pairs()), error_flip_rows=len(flips),
         conditional_on_fixed_finite_assignments=True,
         H_pre_reads=0, target_U_training_numeric_reads=0, statistics_complete_sha256=sha(STAT / 'complete.json'))
    marker = STAT / 'verification.json'
    if marker.exists():
        old = read(marker); require(old == result, 'Independent statistics verification immutable')
    else:
        write(marker, result)
    return result


def synthetic_test():
    """Lightweight in-memory replay of the complete permission-free 43-rule math."""
    rng = np.random.default_rng(2026102601)
    cube = rng.integers(0, 5, size=(len(PROTOCOLS), len(MASKS), len(ARMS), CONTENTS, len(LABELS), len(LABELS)), dtype=np.int64)
    contents = ['synthetic-' + str(i) for i in range(30)]
    mapping = {c: LABELS[i // 5] for i, c in enumerate(contents)}
    mult = content_multiplicities(contents, mapping, draws=19)
    actual = bootstrap_numpy(cube, mult, chunk=5); expected = np.zeros((19, len(ARMS)), float)
    for draw in range(19):
        for pi in range(len(PROTOCOLS)):
            for gi, members in enumerate(MASKS.values()):
                for ai in range(len(ARMS)):
                    cm = sum(int(mult[draw, ci]) * cube[pi, gi, ai, ci] for ci in range(30))
                    expected[draw, ai] += sum(2 * cm[k, k] / (cm[k].sum() + cm[:, k].sum())
                                               for k in members) / (len(PROTOCOLS) * len(MASKS) * len(members))
    error = _close(actual, expected, 'synthetic 43-rule shared-content bootstrap')
    cm = np.eye(6, dtype=np.int64) * 4; cm[0, 2] = 3
    require(abs(float(f1_numpy(cm)[MASKS['G0']].mean()) - .5 * (8 / 11 + 1)) <= 1e-14,
            'Full matrix retains C-to-U false positives')
    for spec in contrasts():
        identity = next(a for a, coefficient in spec['terms'].items() if coefficient == 1.)
        controls = [ARMS.index(a) for a, coefficient in spec['terms'].items() if coefficient < 0.]
        _close(contrast_values(actual, spec['terms']),
               expected[:, ARMS.index(identity)] - expected[:, controls].mean(1),
               'synthetic registered ID-minus-finite-mean comparison')
    primary = _primary(np.mean(actual, axis=0), actual)
    require(len(primary['comparisons']) == FAMILY and primary['seed'] == SEED,
            'Synthetic family membership and seed')
    matrices = np.stack([np.eye(6, dtype=np.int64) * 4 for _ in range(3)])
    matrices[1, 2, 2], matrices[1, 2, 0] = 1, 9
    matrices[2, 2, 2], matrices[2, 0, 2] = 3, 7
    mean_model = float(f1_numpy(matrices)[:, MASKS['G0']].mean())
    pooled_model = float(f1_numpy(matrices.sum(0))[MASKS['G0']].mean())
    require(abs(mean_model - pooled_model) > 1e-3, 'Finite model mean cannot pool model matrices')
    return dict(passed=True, synthetic_only=True, arms=len(ARMS), draws=19, primary_family=FAMILY,
                bootstrap_max_error=error, all_pairwise_error_flips=len(error_pairs()),
                mean_model_F1_U=mean_model, pooled_model_F1_U=pooled_model,
                no_source_or_H_reads=True, no_training=True)
