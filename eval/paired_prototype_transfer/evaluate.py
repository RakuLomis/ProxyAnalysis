"""PTP1 globally sealed, post-only evaluation and registered content inference.

Numeric H columns and labels have separate producer barriers.  Statistics are
computed from complete six-class confusion matrices, never a C/U oracle head.
"""
if __package__:
    from .common import *
    from . import common as runtime
else:
    from common import *
    import common as runtime

CANDIDATE = 'P-Proto-Cal'
PRIMARY_REFERENCES = ['S', 'Post-Proto-Cal', 'RawPre-Proto-Cal',
                      'G-Proto-Cal', 'P-Proto-0']
DESCRIPTIVE_REFERENCES = ['L-P', 'P-Matched-LR']
PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
LOGIT_COLS = [f'logit{i}' for i in range(6)]
SEED, DRAWS = 20261024, 10000
_SEALS = {}


def _roles():
    roles = contract()['roles']
    require(len(roles) == 60 and len({r['id'] for r in roles}) == 60,
            'PTP1 formal role inventory must contain 60 distinct roles')
    require(len(ARMS) == 8 and set(PRIMARY_REFERENCES) <= set(ARMS), 'Eight-arm contract')
    return roles


def _counts():
    n = len(_roles())
    return n * len(ARMS), n * len(ARMS) * 24


def _seal(path, expected=None):
    """Authenticate a global producer receipt and each file before its consumer."""
    path = Path(path)
    require(path.exists(), 'Producer global barrier missing: ' + str(path))
    fingerprint = sha(path)
    key = (str(path.resolve()), fingerprint)
    if key not in _SEALS:
        s = read(path)
        require(s.get('passed') is True, 'Producer global barrier not accepted')
        files = s.get('files')
        require(isinstance(files, dict) and files, 'Global barrier has no file inventory')
        for filename, metadata in files.items():
            p = Path(filename)
            p = p if p.is_absolute() else ROOT / p
            digest = metadata['sha256'] if isinstance(metadata, dict) else metadata
            checked(p, digest, 'PTP1-global-producer-barrier')
        _SEALS[key] = s
    s = _SEALS[key]
    if expected is not None:
        n = s.get('endpoints', s.get('logical_endpoints', s.get('rows')))
        require(n == expected, 'Producer global barrier count mismatch')
    return s


def _h_package(r, kind):
    endpoints, rows = _counts()
    if kind == 'H-post':
        _seal(OUT / 'models/complete.json', endpoints)
        diskcols = ['Z167-POS_' + c for c in REPCOLS]
        cols = ['visit_id', *diskcols]
    elif kind == 'H-label':
        _seal(OUT / 'predictions/complete.json', rows)
        cols = ['visit_id', 'content_id', 'label_id']
    else:
        raise RuntimeError('Unregistered H read capability')
    p = PQ2 / 'packages' / r['id'] / (kind + '.parquet')
    side = p.with_suffix('.package.json')
    certified_old(side, 'PTP1-' + kind + '-sidecar')
    m = read(side)
    require(m['role_id'] == r['id'] and m['kind'] == kind and m['rows'] == 24,
            'Historical H package role, capability or count mismatch')
    require(set(cols) <= set(m['columns']), 'H projection absent from certified schema')
    certified_old(p, 'PTP1-' + kind + '-after-global-barrier')
    require(sha(p) == m['sha256'], 'Historical H package sidecar hash mismatch')
    d = pd.read_parquet(p, columns=cols)
    audit_read(p, 'PTP1-' + kind + '-projected', role_id=r['id'],
               columns=cols, rows=len(d), after_global_barrier=True)
    require(len(d) == 24 and d.visit_id.is_unique, '24 distinct H visits per role')
    if kind == 'H-post':
        d = d.rename(columns=dict(zip(diskcols, REPCOLS)))
        require(list(d.columns) == ['visit_id', *REPCOLS], 'Post-only capability schema')
    return d


def prediction_frame(model, q):
    raw = tensor(q[REPCOLS])
    require(tuple(raw.shape) == (24, 167), 'Frozen post-only 167-dimensional interface')
    require(tuple(model['weight'].shape) == (6, 167) and tuple(model['bias'].shape) == (6,),
            'Six-class affine score parameter shape')
    require(torch.all(model['scale'] > 0), 'Strictly positive frozen input scale')
    with torch.no_grad():
        x = (raw - model['mu']) / model['scale']
        logits = x @ model['weight'].T + model['bias']
        lp, prob = logits.log_softmax(1), logits.softmax(1)
    require(all(torch.isfinite(a).all() for a in [x, logits, lp, prob]),
            'Nonfinite frozen affine prediction')
    require(float((prob.sum(1) - 1).abs().max()) <= 1e-12, 'Probability sum numerical gate')
    d = pd.DataFrame(prob.cpu().numpy(), columns=PROB_COLS)
    d[LOGP_COLS], d[LOGIT_COLS] = lp.cpu().numpy(), logits.cpu().numpy()
    d['prediction'] = prob.argmax(1).cpu().numpy()
    d['input_max_abs_standardized'] = x.abs().max(1).values.cpu().numpy()
    d['visit_id'] = q.visit_id.to_numpy()
    return d


def predict():
    """Freeze all model endpoints, predict every H-post row, then freeze outputs."""
    with stage('P3_post_only_prediction'):
        endpoints, rows_expected = _counts()
        seal = _seal(OUT / 'models/complete.json', endpoints)
        roles = _roles()
        require(set(seal['task_ids']) == {r['id'] for r in roles}, 'Global model role coverage')
        histories = {}
        for arm, root, oldarm in [('S', PQ2, 'Z167-POS-S'), ('L-P', CC1, 'CC-P-V')]:
            p = certified_old(root / 'predictions/visits.parquet', 'PTP1-old-output-replay')
            cols = ['role_id', 'arm', 'visit_id', *PROB_COLS]
            old = pd.read_parquet(p, columns=cols, filters=[('arm', '=', oldarm)])
            require(len(old) == len(roles) * 24 and not old.duplicated(['role_id', 'visit_id']).any(),
                    'Historical reference prediction coverage')
            audit_read(p, 'PTP1-historical-post-output', columns=cols, rows=len(old), arm=arm)
            histories[arm] = old.set_index(['role_id', 'visit_id'])
        outputs, replays = [], []
        for number, r in enumerate(roles, 1):
            guard()
            q = _h_package(r, 'H-post')
            for arm in ARMS:
                model = runtime.load_model(r, arm)
                d = prediction_frame(model, q)
                if arm in histories:
                    keys = pd.MultiIndex.from_arrays([[r['id']] * len(q), q.visit_id])
                    previous = histories[arm].loc[keys, PROB_COLS].to_numpy(float)
                    err = float(np.max(np.abs(previous - d[PROB_COLS].to_numpy())))
                    require(err <= 1e-12, 'Frozen historical probability replay mismatch: ' + arm)
                    replays.append(dict(role_id=r['id'], arm=arm, probability_max_error=err))
                d['role_id'], d['target'], d['group'], d['arm'] = r['id'], r['target'], r['group'], arm
                outputs.append(d)
            progress('P3_post_prediction_role', role_id=r['id'], completed=number, total=len(roles),
                     H_pre_reads=0, H_labels_read=False)
        d = pd.concat(outputs, ignore_index=True)
        require(len(d) == rows_expected and d.visit_id.nunique() == 480, 'Full post prediction coverage')
        require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Duplicate logical predictions')
        require(d.groupby(['role_id', 'arm']).size().eq(24).all(), '24 visits for every model endpoint')
        p = OUT / 'predictions/visits.parquet'
        rp = OUT / 'predictions/historical-reference-replay.json'
        save(d, p)
        write(rp, dict(passed=True, models=2 * len(roles), replays=replays,
                       no_historical_training=True, no_H_labels=True))
        write(OUT / 'predictions/complete.json', dict(
            passed=True, rows=len(d), endpoints=len(d), task_ids=[r['id'] for r in roles],
            logical_arms=len(ARMS), roles=len(roles), visits=480, H_pre_reads=0,
            H_labels_read=False, files={rel(p): sha(p), rel(rp): sha(rp)}))


def _truths(d):
    vals = d.label_id.map(dict(zip(LABELS, range(6))))
    require(not vals.isna().any(), 'Unknown business label')
    return vals.to_numpy(int)


def _confusion(y, prediction):
    y, prediction = np.asarray(y, int), np.asarray(prediction, int)
    require(np.all((y >= 0) & (y < 6)) and np.all((prediction >= 0) & (prediction < 6)),
            'Six-class confusion values outside contract')
    return np.bincount(6 * y + prediction, minlength=36).reshape(6, 6)


def f1(cm):
    diag = torch.diagonal(cm, dim1=-2, dim2=-1)
    den = cm.sum(-1) + cm.sum(-2)
    return torch.where(den > 0, 2 * diag / den, torch.zeros_like(den))


def f1u(cms):
    fs = f1(cms)
    return torch.stack([fs[:, :, g].index_select(-1, tensor(MASKS[m], torch.long)).mean(-1)
                        for g, m in enumerate(MASKS)], 2).mean((1, 2))


def _metrics(a, subset):
    y, pred = _truths(a), a.prediction.to_numpy(int)
    cm = _confusion(y, pred)
    fs = f1(tensor(cm)).cpu().numpy()
    p, lp = a[PROB_COLS].to_numpy(float), a[LOGP_COLS].to_numpy(float)
    select = np.isin(y, subset)
    require(select.any(), 'Empty business subgroup risk')
    ce = -lp[np.arange(len(a)), y]
    bs = ((p - np.eye(6)[y]) ** 2).sum(1)
    wrong = select & (pred != y)
    return dict(F1=float(fs[subset].mean()), accuracy=float((pred[select] == y[select]).mean()),
                CE=float(ce[select].mean()), Brier=float(bs[select].mean()),
                errors=int(wrong.sum()), max_CE=float(ce[select].max()),
                wrong_confidence=float(p.max(1)[wrong].mean()) if wrong.any() else 0.), cm, fs


def content_multiplicities(contents, mapping):
    rng = np.random.default_rng(SEED)
    result = np.zeros((DRAWS, len(contents)), dtype=np.int64)
    for label in LABELS:
        ix = np.array([j for j, c in enumerate(contents) if mapping[c] == label], int)
        require(len(ix) == 5, 'Five independent global contents per business')
        draws = rng.choice(ix, size=(DRAWS, 5), replace=True)
        for j in range(5):
            np.add.at(result, (np.arange(DRAWS), draws[:, j]), 1)
    return result


def build_statistics(d):
    """Frozen-prediction scoring only: no model, training, or H feature reads."""
    _, rows_expected = _counts()
    require(len(d) == rows_expected and d.visit_id.nunique() == 480, 'Scored visit coverage')
    require(set(d.arm) == set(ARMS), 'Complete eight-arm scoring matrix')
    contents = sorted(d.content_id.unique())
    require(len(contents) == 30, 'Thirty independent content clusters')
    require(d.groupby('content_id').label_id.nunique().eq(1).all(), 'Content business identity')
    summaries, classes, confusions, cube_parts, crossings = [], [], [], [], []
    for target in PROTOCOLS:
        for group, missing in MASKS.items():
            seen = [j for j in range(6) if j not in missing]
            for arm in ARMS:
                a = d[(d.target == target) & (d.group == group) & (d.arm == arm)]
                require(len(a) == 120 and a.visit_id.is_unique, 'Pool all five content folds before F1')
                allm, cm, fs = _metrics(a, list(range(6)))
                um, _, _ = _metrics(a, missing)
                cmtr, _, _ = _metrics(a, seen)
                rec = dict(target=target, group=group, arm=arm)
                rec.update({('F1_all' if k == 'F1' else k): v for k, v in allm.items()})
                rec.update({k + '_U': v for k, v in um.items()})
                rec.update({k + '_C': v for k, v in cmtr.items()})
                summaries.append(rec)
                for j in range(6):
                    classes.append(dict(target=target, group=group, arm=arm, label_id=LABELS[j],
                                        truth=j, scope='U' if j in missing else 'C', F1=float(fs[j])))
                    for k in range(6):
                        confusions.append(dict(target=target, group=group, arm=arm,
                                               true_label=j, predicted_label=k, count=int(cm[j, k])))
                crossings.append(dict(target=target, group=group, arm=arm,
                    C_to_U=int(cm[np.ix_(seen, missing)].sum()),
                    U_to_C=int(cm[np.ix_(missing, seen)].sum()),
                    C_to_C_error=int(cm[np.ix_(seen, seen)].sum() - np.diag(cm)[seen].sum()),
                    U_to_U_error=int(cm[np.ix_(missing, missing)].sum() - np.diag(cm)[missing].sum())))
                members = []
                for content in contents:
                    aa = a[a.content_id == content]
                    require(len(aa) == 4, 'Four repetitions per deployment/content/mask')
                    members.append(_confusion(_truths(aa), aa.prediction))
                cube_parts.append(members)
    summary, classframe = pd.DataFrame(summaries), pd.DataFrame(classes)
    numeric = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[numeric].mean().reset_index()
    deploy = summary.groupby(['target', 'arm'], sort=False)[numeric].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deploy.groupby('arm').F1_U.min())
    business = classframe[classframe.scope == 'U'].groupby(['arm', 'label_id'], sort=False).F1.mean().reset_index()
    cube = tensor(np.asarray(cube_parts)).reshape(len(PROTOCOLS), len(MASKS), len(ARMS), 30, 6, 6)
    mapping = d.groupby('content_id').label_id.first().to_dict()
    mult = content_multiplicities(contents, mapping)
    boots = []
    for start in range(0, DRAWS, 256):
        guard()
        boots.append(f1u(torch.einsum('bc,pgacij->bpgaij', tensor(mult[start:start + 256]), cube)).cpu().numpy())
    boot = np.concatenate(boots)
    point = f1u(cube.sum(3)[None]).cpu().numpy()[0]
    require(np.allclose(point, pooled.set_index('arm').loc[ARMS, 'F1_U'], atol=1e-14, rtol=0),
            'Bootstrap estimand differs from pooled point statistic')
    comparisons = []
    for reference in PRIMARY_REFERENCES:
        ia, ib = ARMS.index(CANDIDATE), ARMS.index(reference)
        lo, hi = np.quantile(boot[:, ia] - boot[:, ib], [.005, .995])
        comparisons.append(dict(candidate=CANDIDATE, reference=reference,
            delta_F1_U=float(point[ia] - point[ib]), CI_low=float(lo), CI_high=float(hi),
            positive_increment=bool(lo > 0), negative_increment=bool(hi < 0)))
    primary = dict(candidate=CANDIDATE, family=5, coverage=.99, draws=DRAWS, seed=SEED,
        global_contents=30, quantiles=[.005, .995], conditional_on_fixed_models=True,
        external_blind_validation=False, statistic='pool five folds then equal deployment/mask F1_U',
        comparisons=comparisons)
    flips = []
    for reference in PRIMARY_REFERENCES + DESCRIPTIVE_REFERENCES:
        a = d[d.arm == CANDIDATE].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
                                       suffixes=('_a', '_b'), validate='one_to_one')
        y = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy() == y, a.prediction_b.to_numpy() == y
        pp, rp = a[[c + '_a' for c in PROB_COLS]].to_numpy(), a[[c + '_b' for c in PROB_COLS]].to_numpy()
        ff = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_a,
            target=a.target_a, group=a.group_a, label_id=a.label_id_a,
            candidate=CANDIDATE, reference=reference, repaired=ac & ~bc, added_error=~ac & bc,
            changed=a.prediction_a != a.prediction_b, candidate_correct=ac, reference_correct=bc,
            candidate_prediction=a.prediction_a, reference_prediction=a.prediction_b,
            candidate_confidence=pp.max(1), reference_confidence=rp.max(1)))
        ff['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, ff.group)]
        flips.append(ff)
    flips = pd.concat(flips, ignore_index=True)
    baseline = summary[summary.arm == 'S'].set_index(['target', 'group'])
    costs = []
    for arm in ARMS:
        a = summary[summary.arm == arm].set_index(['target', 'group'])
        delta = baseline.F1_C - a.F1_C
        by = delta.groupby('target').mean().to_dict()
        costs.append(dict(arm=arm, overall_C_F1_cost=float(delta.mean()), deployment_C_cost=by,
                          passed=bool(delta.mean() <= .01 and max(by.values()) <= .02)))
    # This is descriptive per-content error detail, not per-content independent folds.
    truth = _truths(d)
    detailed = d[['role_id', 'visit_id', 'content_id', 'target', 'group', 'arm', 'label_id', 'prediction']].copy()
    detailed['correct'] = detailed.prediction.to_numpy() == truth
    detailed['CE'] = -d[LOGP_COLS].to_numpy()[np.arange(len(d)), truth]
    detailed['Brier'] = ((d[PROB_COLS].to_numpy() - np.eye(6)[truth]) ** 2).sum(1)
    detailed['is_U'] = [int(k) in MASKS[g] for k, g in zip(truth, d.group)]
    return dict(summary=summary, pooled=pooled, deployment=deploy, classes=classframe,
        business_U=business, confusion=pd.DataFrame(confusions), crossings=pd.DataFrame(crossings),
        flips=flips, content_errors=detailed, primary=primary, costs=costs,
        bootstrap=boot, multiplicities=mult, content_order=contents, arm_order=ARMS)


def score():
    with stage('P3_frozen_prediction_scoring'):
        _, expected = _counts()
        _seal(OUT / 'predictions/complete.json', expected)
        d = pd.read_parquet(OUT / 'predictions/visits.parquet')
        labels = []
        for r in _roles():
            q = _h_package(r, 'H-label')
            q['role_id'] = r['id']
            labels.append(q)
        d = d.merge(pd.concat(labels, ignore_index=True), on=['role_id', 'visit_id'], validate='many_to_one')
        require(not d[['label_id', 'content_id']].isna().any().any(), 'Every prediction labelled after seal')
        save(d, OUT / 'scores/scored-visits.parquet')
        stats = build_statistics(d)
        for key, name in [('summary', 'deployment-mask'), ('pooled', 'pooled'),
                          ('deployment', 'deployment'), ('classes', 'classes'), ('business_U', 'business-U'),
                          ('confusion', 'confusion'), ('crossings', 'C-U-crossings'),
                          ('flips', 'error-flips'), ('content_errors', 'content-errors')]:
            save(stats[key], OUT / 'scores' / (name + '.parquet'))
        write(OUT / 'scores/primary.json', stats['primary'])
        write(OUT / 'scores/C-cost.json', dict(reference='S', overall_limit=.01, deployment_limit=.02,
              point_estimate_practice_screen_not_noninferiority=True, arms=stats['costs']))
        payload = dict(F1_U=tensor(stats['bootstrap']), multiplicities=tensor(stats['multiplicities']),
                       contents=stats['content_order'], arms=list(ARMS), seed=SEED, draws=DRAWS)
        bp = OUT / 'scores/bootstrap.pt'
        if bp.exists():
            previous = artifact(bp)
            require(previous['seed'] == SEED and previous['draws'] == DRAWS and
                    previous['contents'] == payload['contents'] and previous['arms'] == payload['arms'],
                    'Interrupted bootstrap metadata incompatible')
            require(torch.equal(previous['F1_U'], payload['F1_U']) and
                    torch.equal(previous['multiplicities'], payload['multiplicities']),
                    'Interrupted bootstrap tensors not exact replay')
        else:
            put(bp, payload, purpose='PTP1-shared-content-bootstrap', draws=DRAWS, seed=SEED)
        files = {rel(p): sha(p) for p in sorted((OUT / 'scores').glob('*'))
                 if p.is_file() and p.name != 'complete.json' and '.tmp' not in p.name}
        write(OUT / 'scores/complete.json', dict(passed=True, rows=len(d), contents=30, visits=480,
              primary_comparisons=5, no_H_pre=True, no_target_U_training=True, files=files))


def run():
    if not (OUT / 'predictions/complete.json').exists():
        predict()
    if not (OUT / 'scores/complete.json').exists():
        score()
