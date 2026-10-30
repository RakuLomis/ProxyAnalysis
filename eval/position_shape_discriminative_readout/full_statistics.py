"""PSD1 full, fixed-model statistics from sealed scored derivatives only.

Folds are pooled before forming each physical model's six-class confusion
matrix.  Frequency seeds are averaged *after* all metrics are computed.  A
single, business-stratified content resample is shared by every rule and seed.
No model, kernel, source/query package, or raw H interface is imported here.
"""
from common import *

FULL = OUT/'full'
DEST = FULL/'statistics'
VARIANTS = [(a, 0) for a in LR_ARMS] + [(a, int(s)) for a in RFF_ARMS for s in SEEDS]
VIDS = [a+'::s'+str(s) for a, s in VARIANTS]
METRICS = ['F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C', 'accuracy_all',
           'CE_U', 'CE_C', 'CE_all', 'Brier_U', 'Brier_C', 'Brier_all',
           'correct_U', 'correct_C', 'errors_U', 'errors_C', 'C_to_U', 'U_to_C']


def _cfg():
    import full_contract
    return full_contract.contract()


def variants_for(arm):
    return [i for i, (a, _) in enumerate(VARIANTS) if a == arm]


def flip_pairs():
    pairs = [('R-ID-RFF', b) for b in ['R-NONE-RFF', 'R-MARG-RFF', 'R-LIN-ID-RFF',
        'R-GT-ID-RFF', 'RR-RFF', 'S-RFF', 'L-P-OLD-LR', 'P-ID-RFF']]
    pairs += [('R-ID-LR', b) for b in ['R-NONE-LR', 'P-ID-LR', 'S-LR', 'L-P-OLD-LR']]
    pairs += [('P-ID-RFF', 'P-NONE-RFF'), ('R-MARG-RFF', 'R-NONE-RFF'),
        ('R-NONE-RFF', 'P-NONE-RFF'), ('R-NONE-RFF', 'RR-RFF'),
        ('R-NONE-RFF', 'S-RFF'), ('RR-RFF', 'RR-LR'), ('S-RFF', 'S-LR')]
    return pairs


def f1_numpy(cm):
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    den = cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp, den, out=np.zeros_like(tp, dtype=float), where=den > 0)


def logical_reduce(physical):
    """Last dimension is physical variant; reduction occurs at metric level."""
    return np.stack([physical[..., variants_for(a)].mean(-1) for a in ARMS], -1)


def estimand_numpy(cube, multiplicities=None):
    # cube dimensions p,g,variant,content,true,pred.
    cm = cube.sum(3) if multiplicities is None else np.einsum('bc,pgvcij->bpgvij', multiplicities, cube)
    f = f1_numpy(cm)
    if multiplicities is None:
        physical = np.stack([f[:, g, :, :][..., MASKS[group]].mean(-1).mean(0)
                             for g, group in enumerate(MASKS)], 0).mean(0)
    else:
        physical = np.stack([f[:, :, g, :, :][..., MASKS[group]].mean(-1).mean(1)
                             for g, group in enumerate(MASKS)], 1).mean(1)
    return physical, logical_reduce(physical)


def content_multiplicities(contents, business_by_content, draws=10000, seed=SEED):
    rng = np.random.default_rng(seed)
    counts = np.zeros((draws, len(contents)), dtype=np.float64)
    for label in LABELS:
        indexes = np.array([j for j, c in enumerate(contents) if business_by_content[c] == label])
        require(len(indexes) == 5, 'PSD1 exactly five global contents per business')
        chosen = rng.choice(indexes, size=(draws, len(indexes)), replace=True)
        np.add.at(counts, (np.repeat(np.arange(draws), len(indexes)), chosen.ravel()), 1.)
    return counts


def bootstrap_cuda(cube, multiplicities, chunk=128):
    require(torch.cuda.is_available(), 'PSD1 bootstrap CUDA required')
    values = []
    c = tensor(cube)
    for start in range(0, len(multiplicities), chunk):
        if common_clock_active(): guard()
        cm = torch.einsum('bc,pgvcij->bpgvij', tensor(multiplicities[start:start+chunk]), c)
        tp = cm.diagonal(dim1=-2, dim2=-1); den = cm.sum(-1)+cm.sum(-2)
        f = torch.where(den > 0, 2*tp/den.clamp_min(1), torch.zeros_like(tp))
        physical = torch.stack([f[:, :, g, :, :][..., list(MASKS[group])].mean(-1).mean(1)
                                 for g, group in enumerate(MASKS)], 1).mean(1)
        values.append(physical.cpu().numpy())
    physical = np.concatenate(values)
    return physical, logical_reduce(physical)


def common_clock_active():
    import common
    return common._CLOCK is not None


def validate(frame, receipt, cfg):
    required = {'role_id', 'target', 'group', 'arm', 'seed', 'visit_id', 'prediction',
        'content_id', 'label_id', 'is_U'} | {f'logp{j}' for j in range(6)} | {f'p{j}' for j in range(6)}
    require(required.issubset(frame), 'PSD1 scored schema incomplete')
    require(len(frame) == 59040 and frame.role_id.nunique() == 60 and frame.visit_id.nunique() == 480
            and frame.content_id.nunique() == 30, 'PSD1 complete fixed full-scoring population')
    require(set(frame.arm) == set(ARMS), 'PSD1 fixed twenty-one logical rules')
    require(not frame.duplicated(['role_id', 'arm', 'seed', 'visit_id']).any(), 'PSD1 unique scored rows')
    sizes = frame.groupby(['role_id', 'arm', 'seed']).size()
    require(len(sizes) == 2460 and sizes.eq(24).all(), 'PSD1 2460 physical endpoints of24 visits')
    require(set(frame[['arm', 'seed']].itertuples(index=False, name=None)) == set(VARIANTS),
            'PSD1 LR seed0 and all three frequency seeds retained')
    require(set(frame.target) == set(PROTOCOLS) and set(frame.group) == set(MASKS)
            and set(frame.label_id) == set(LABELS), 'PSD1 deployment, mask and business registry')
    for role_id, rows in frame.groupby('role_id', sort=False):
        require(rows.target.nunique() == rows.group.nunique() == 1, 'PSD1 immutable role assignment')
        q = rows[['visit_id', 'content_id', 'label_id', 'is_U']].drop_duplicates()
        require(len(q) == 24 and q.content_id.nunique() == 6 and q.groupby('content_id').size().eq(4).all()
                and q.label_id.nunique() == 6, 'PSD1 each role has six held-out contents, four repetitions')
        group = rows.group.iloc[0]
        require(np.array_equal(np.isin(truths(rows), MASKS[group]), rows.is_U.to_numpy(bool)),
                'PSD1 true-label mask replay')
    identity = frame.groupby('visit_id').agg(n=('content_id', 'nunique'), k=('label_id', 'nunique'))
    require(identity.eq(1).all().all(), 'PSD1 visit identity consistent across models and masks')
    probabilities = frame[[f'p{j}' for j in range(6)]].to_numpy(float)
    logp = frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
    require(np.isfinite(probabilities).all() and np.isfinite(logp).all()
            and (probabilities >= 0).all() and (probabilities <= 1).all(), 'PSD1 finite scored probabilities')
    require(np.max(np.abs(probabilities.sum(1)-1)) <= 1e-10
            and np.max(np.abs(np.exp(logp)-probabilities)) <= 1e-10
            and np.array_equal(logp.argmax(1), frame.prediction.to_numpy(int)),
            'PSD1 independently replay scored softmax and class decision')
    if all(f'score{j}' in frame for j in range(6)):
        score = frame[[f'score{j}' for j in range(6)]].to_numpy(float)
        z = score-score.max(1, keepdims=True)
        replay = z-np.log(np.exp(z).sum(1, keepdims=True))
        require(np.isfinite(score).all() and np.max(np.abs(replay-logp)) <= 1e-10,
                'PSD1 raw-score log-softmax replay')
    require(receipt.get('rows') == 59040 and receipt.get('endpoints') == 2460,
            'PSD1 scored table complete seal dimensions')
    return dict(passed=True, rows=len(frame), roles=60, physical_endpoints=2460,
        logical_rules=21, physical_variants=41, unique_visits=480, unique_contents=30,
        seed_aggregation='complete metrics averaged after pooling folds; no ensemble probabilities',
        softmax_max_error=float(np.max(np.abs(np.exp(logp)-probabilities))))


def cube_from(frame, contents):
    cube = np.zeros((4, 3, 41, 30, 6, 6), dtype=np.float64)
    pmap, gmap = dict(zip(PROTOCOLS, range(4))), dict(zip(MASKS, range(3)))
    vmap, cmap = dict(zip(VARIANTS, range(41))), dict(zip(contents, range(30)))
    indexes = (frame.target.map(pmap).to_numpy(int), frame.group.map(gmap).to_numpy(int),
        np.array([vmap[(a, int(s))] for a, s in zip(frame.arm, frame.seed)]),
        frame.content_id.map(cmap).to_numpy(int), truths(frame), frame.prediction.to_numpy(int))
    np.add.at(cube, indexes, 1.)
    return cube


def row_diagnostics(frame):
    value = frame.copy(); y = truths(value)
    prob = value[[f'p{j}' for j in range(6)]].to_numpy(float)
    value['true_class'] = y; value['correct'] = value.prediction.to_numpy(int) == y
    value['CE'] = -value[[f'logp{j}' for j in range(6)]].to_numpy(float)[np.arange(len(value)), y]
    value['Brier'] = np.square(prob-np.eye(6)[y]).sum(1)
    value['confidence'] = prob.max(1); value['true_probability'] = prob[np.arange(len(value)), y]
    value['predicted_U'] = [int(p) in MASKS[g] for p, g in zip(value.prediction, value.group)]
    return value


def physical_summaries(frame):
    summary, classes, matrices = [], [], []
    keys = ['target', 'group', 'arm', 'seed']
    for key, rows in frame.groupby(keys, sort=True):
        identity = dict(zip(keys, key)); y = rows.true_class.to_numpy(int); p = rows.prediction.to_numpy(int)
        cm = np.bincount(y*6+p, minlength=36).reshape(6, 6); f = f1_numpy(cm)
        uids = MASKS[identity['group']]; cids = [j for j in range(6) if j not in uids]
        result = dict(identity, F1_U=float(f[uids].mean()), F1_C=float(f[cids].mean()), F1_all=float(f.mean()))
        for scope, take in [('U', rows[rows.is_U]), ('C', rows[~rows.is_U]), ('all', rows)]:
            result.update({f'accuracy_{scope}': float(take.correct.mean()),
                f'CE_{scope}': float(take.CE.mean()), f'Brier_{scope}': float(take.Brier.mean())})
            if scope != 'all':
                result[f'correct_{scope}'] = int(take.correct.sum())
                result[f'errors_{scope}'] = int((~take.correct).sum())
        result['C_to_U'] = int((~rows.is_U & rows.predicted_U).sum())
        result['U_to_C'] = int((rows.is_U & ~rows.predicted_U).sum())
        summary.append(result)
        for j, label in enumerate(LABELS):
            take = rows[rows.true_class.eq(j)]; wrong = take[~take.correct]
            classes.append(dict(identity, label_id=label, class_id=j, scope='U' if j in uids else 'C',
                F1=float(f[j]), CE=float(take.CE.mean()), Brier=float(take.Brier.mean()),
                accuracy=float(take.correct.mean()), correct=int(take.correct.sum()), errors=int(len(wrong)),
                max_CE=float(take.CE.max()), wrong_confidence=float(wrong.confidence.mean()) if len(wrong) else None))
            for k in range(6): matrices.append(dict(identity, truth=j, predicted=k, count=int(cm[j, k])))
    return pd.DataFrame(summary), pd.DataFrame(classes), pd.DataFrame(matrices)


def reduce_table(frame, keys, numeric):
    # Each row supplied to this function is already a complete physical metric.
    answer = frame.groupby(keys, sort=True, dropna=False)[numeric].mean().reset_index()
    answer['aggregation'] = 'equal complete-model metrics; no probability or confusion ensemble'
    return answer


def flips(frame):
    fields = ['role_id', 'visit_id', 'target', 'group', 'content_id', 'label_id', 'is_U']
    rows = []
    for candidate, reference in flip_pairs():
        for seed in (SEEDS if candidate in RFF_ARMS else (0,)):
            refseed = seed if reference in RFF_ARMS else 0
            left = frame[frame.arm.eq(candidate) & frame.seed.eq(seed)]
            right = frame[frame.arm.eq(reference) & frame.seed.eq(refseed)]
            joined = left[fields+['prediction', 'correct', 'confidence', 'CE', 'Brier']].merge(
                right[fields+['prediction', 'correct', 'confidence', 'CE', 'Brier']], on=fields,
                suffixes=('_candidate', '_reference'), validate='one_to_one')
            require(len(joined) == 1440, 'PSD1 fixed paired error comparison population')
            joined['candidate'] = candidate; joined['reference'] = reference
            joined['candidate_seed'] = int(seed); joined['reference_seed'] = int(refseed)
            joined['repaired'] = joined.correct_candidate & ~joined.correct_reference
            joined['new_error'] = ~joined.correct_candidate & joined.correct_reference
            joined['changed'] = joined.prediction_candidate.ne(joined.prediction_reference)
            joined['wrong_to_wrong_changed'] = (~joined.correct_candidate & ~joined.correct_reference & joined.changed)
            rows.append(joined)
    return pd.concat(rows, ignore_index=True)


def contrasts(points, samples, specs):
    answer = []
    coverage = 1-.05/11; tail = (1-coverage)/2
    for spec in specs:
        weights = np.array([float(spec['terms'].get(a, 0.)) for a in ARMS])
        value = samples@weights; lower, upper = np.quantile(value, [tail, 1-tail])
        answer.append(dict(name=spec['name'], terms=spec['terms'], estimate=float(points@weights),
            lower=float(lower), upper=float(upper), positive=bool(lower > 0), negative=bool(upper < 0),
            coverage=coverage, draws=len(samples), statistic='deployment/mask equal F1_U; full six-class CM'))
    return answer


def independent_replay(frame, contents, cube, mult, gpu_physical, gpu_logical, primary, specs, summaries=None):
    """Separate bincount/loop reconstruction and CPU complete-pool bootstrap."""
    other = np.zeros_like(cube); cmap = {v: i for i, v in enumerate(contents)}
    metric_errors = []
    for ip, p in enumerate(PROTOCOLS):
        for ig, g in enumerate(MASKS):
            scope = frame[frame.target.eq(p) & frame.group.eq(g)]
            for iv, (a, s) in enumerate(VARIANTS):
                take = scope[scope.arm.eq(a) & scope.seed.eq(s)]
                codes = np.array([cmap[c]*36+LABELS.index(y)*6+int(z)
                                  for c, y, z in zip(take.content_id, take.label_id, take.prediction)])
                other[ip, ig, iv] = np.bincount(codes, minlength=30*36).reshape(30, 6, 6)
                if summaries is not None:
                    row = summaries[(summaries.target.eq(p)) & (summaries.group.eq(g)) &
                                    (summaries.arm.eq(a)) & (summaries.seed.eq(s))].iloc[0]
                    truth = np.array([LABELS.index(v) for v in take.label_id])
                    pred = take.prediction.to_numpy(int)
                    prob = take[[f'p{k}' for k in range(6)]].to_numpy(float)
                    lp = take[[f'logp{k}' for k in range(6)]].to_numpy(float)
                    cm = other[ip, ig, iv].sum(0)
                    perclass = []
                    for k in range(6):
                        den = sum(cm[k, j]+cm[j, k] for j in range(6))
                        perclass.append(2*cm[k, k]/den if den else 0.)
                    for metric_scope, ids in [('U', MASKS[g]), ('C', [k for k in range(6) if k not in MASKS[g]]),
                                       ('all', list(range(6)))]:
                        mask = np.isin(truth, ids)
                        ce = np.mean([-lp[i, truth[i]] for i in np.flatnonzero(mask)])
                        brier = np.mean([sum((prob[i, j]-(j == truth[i]))**2 for j in range(6))
                                         for i in np.flatnonzero(mask)])
                        expected = {f'F1_{metric_scope}': float(np.mean([perclass[k] for k in ids])),
                            f'CE_{metric_scope}': float(ce), f'Brier_{metric_scope}': float(brier),
                            f'accuracy_{metric_scope}': float(np.mean(pred[mask] == truth[mask]))}
                        metric_errors.extend(abs(float(row[k])-v) for k, v in expected.items())
    require(np.array_equal(cube, other), 'PSD1 independent raw-count cube replay')
    require(not metric_errors or max(metric_errors) <= 1e-12,
            'PSD1 independent physical F1/CE/Brier/accuracy replay')
    rng = np.random.default_rng(SEED); independent_mult = np.zeros_like(mult)
    labels = frame[['content_id', 'label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    for label in LABELS:
        ids = [j for j, c in enumerate(contents) if labels[c] == label]
        choices = rng.choice(ids, size=(len(mult), len(ids)), replace=True)
        for j in ids: independent_mult[:, j] = np.count_nonzero(choices == j, axis=1)
    require(np.array_equal(independent_mult, mult), 'PSD1 independent shared stratified resample replay')
    results = []
    for start in range(0, len(mult), 128):
        if common_clock_active(): guard()
        cm = np.einsum('bc,pgvcij->bpgvij', independent_mult[start:start+128], other)
        current = np.zeros((len(cm), 41))
        # Deliberately no shared f1/estimand helper or GPU arithmetic.
        for ip in range(4):
            for ig, g in enumerate(MASKS):
                for k in MASKS[g]:
                    numerator = 2*cm[:, ip, ig, :, k, k]
                    denominator = cm[:, ip, ig, :, k, :].sum(-1)+cm[:, ip, ig, :, :, k].sum(-1)
                    current += np.divide(numerator, denominator, out=np.zeros_like(numerator),
                                         where=denominator > 0)/(4*3*2)
        results.append(current)
    physical = np.concatenate(results)
    logical = np.column_stack([physical[:, [j for j, v in enumerate(VARIANTS) if v[0] == a]].mean(1) for a in ARMS])
    physical_error = float(np.max(np.abs(physical-gpu_physical)))
    logical_error = float(np.max(np.abs(logical-gpu_logical)))
    require(max(physical_error, logical_error) <= 1e-12, 'PSD1 full CPU/GPU bootstrap replay')
    point_cm = other.sum(3); point = np.zeros(41)
    for ip in range(4):
        for ig, g in enumerate(MASKS):
            for k in MASKS[g]:
                den = point_cm[ip, ig, :, k, :].sum(-1)+point_cm[ip, ig, :, :, k].sum(-1)
                point += np.divide(2*point_cm[ip, ig, :, k, k], den, out=np.zeros(41), where=den > 0)/(4*3*2)
    pointlogical = np.array([point[[j for j, v in enumerate(VARIANTS) if v[0] == a]].mean() for a in ARMS])
    checks = []; alpha = .05/11
    for original, spec in zip(primary, specs):
        vals = sum(float(w)*logical[:, ARMS.index(a)] for a, w in spec['terms'].items())
        lo, hi = np.percentile(vals, [100*alpha/2, 100*(1-alpha/2)])
        estimate = sum(float(w)*pointlogical[ARMS.index(a)] for a, w in spec['terms'].items())
        error = max(abs(lo-original['lower']), abs(hi-original['upper']), abs(estimate-original['estimate']))
        require(error <= 1e-12 and bool(lo > 0) == original['positive'] and bool(hi < 0) == original['negative'],
                'PSD1 independent complete primary contrast replay '+spec['name'])
        checks.append(dict(name=spec['name'], maximum_error=float(error)))
    return dict(passed=True, count_cube_exact=True, multiplicities_exact=True, CPU_GPU_draws=len(mult),
        physical_variants=41, logical_rules=21, physical_max_error=physical_error,
        logical_max_error=logical_error, physical_metric_max_error=max(metric_errors, default=0.),
        primary_contrasts=checks,
        independence_scope='raw bincount cube, explicit F1 denominators, independent content-count reconstruction, '
                           'all complete-pool bootstrap draws and all eleven contrast intervals/sign decisions',
        actual_H_pre_reads=0, target_U_training_numeric_reads=0, new_training=False)


def _save(name, frame, paths):
    path = DEST/(name+'.parquet'); save(frame, path); paths.append(path)


def build():
    done = DEST/'complete.json'
    if fs(done).exists(): return sealed(done)
    cfg = _cfg(); scoring_marker = FULL/'scoring-input-complete.json'
    score_receipt = sealed(scoring_marker); path = FULL/'scored/visits.parquet'
    require(rel(path) in score_receipt['files'], 'PSD1 sealed scored derivative required')
    frame = pd.read_parquet(fs(path)); validation = validate(frame, score_receipt, cfg)
    frame = row_diagnostics(frame); contents = sorted(frame.content_id.unique())
    labels = frame[['content_id', 'label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    cube = cube_from(frame, contents)
    require(int(cfg.get('bootstrap_draws', 10000)) == 10000
            and int(cfg.get('bootstrap_seed', SEED)) == SEED, 'PSD1 frozen bootstrap policy')
    multiplicities = content_multiplicities(contents, labels, 10000)
    physical_boot, logical_boot = bootstrap_cuda(cube, multiplicities)
    point_physical, point_logical = estimand_numpy(cube)
    specs = cfg['primary_family']; require(len(specs) == 11, 'PSD1 fixed eleven-test family')
    primary = contrasts(point_logical, logical_boot, specs)
    physical, classes, matrices = physical_summaries(frame)
    logical = reduce_table(physical, ['target', 'group', 'arm'], METRICS)
    pooled = reduce_table(logical, ['arm'], METRICS)
    deployment = reduce_table(logical, ['target', 'arm'], METRICS)
    seed_summary = reduce_table(physical, ['arm', 'seed'], METRICS)
    require(np.max(np.abs(pooled.set_index('arm').loc[ARMS].F1_U.to_numpy()-point_logical)) <= 1e-12,
            'PSD1 full-fold grouped table agrees with bootstrap point estimand')
    logical_classes = reduce_table(classes, ['target', 'group', 'arm', 'label_id', 'class_id', 'scope'],
        ['F1', 'CE', 'Brier', 'accuracy', 'correct', 'errors', 'max_CE', 'wrong_confidence'])
    business = reduce_table(logical_classes, ['arm', 'label_id', 'scope'],
        ['F1', 'CE', 'Brier', 'accuracy', 'correct', 'errors'])
    deployment_business = reduce_table(logical_classes, ['target', 'arm', 'label_id', 'scope'],
        ['F1', 'CE', 'Brier', 'accuracy', 'correct', 'errors'])
    detailcols = ['role_id', 'target', 'group', 'arm', 'seed', 'visit_id', 'content_id', 'label_id',
        'is_U', 'true_class', 'prediction', 'correct', 'predicted_U', 'CE', 'Brier', 'confidence', 'true_probability']
    content = frame.groupby(['target', 'group', 'arm', 'seed', 'content_id', 'label_id', 'is_U'], sort=True).agg(
        visits=('visit_id', 'size'), correct=('correct', 'sum'), CE=('CE', 'mean'), Brier=('Brier', 'mean'),
        confidence=('confidence', 'mean')).reset_index()
    flip = flips(frame)
    fskeys = ['candidate', 'reference', 'candidate_seed', 'reference_seed', 'target', 'group', 'is_U']
    flipsummary = flip.groupby(fskeys).agg(visits=('visit_id', 'size'), repaired=('repaired', 'sum'),
        new_error=('new_error', 'sum'), changed=('changed', 'sum'),
        wrong_to_wrong_changed=('wrong_to_wrong_changed', 'sum')).reset_index()
    require(len(flip) == 70560, 'PSD1 all forty-nine per-seed paired error populations retained')
    # Independent boolean reconstruction starts from the base scored frame, not saved flags.
    correct_candidate = flip.prediction_candidate.to_numpy() == flip.label_id.map(dict(zip(LABELS, range(6)))).to_numpy()
    correct_reference = flip.prediction_reference.to_numpy() == flip.label_id.map(dict(zip(LABELS, range(6)))).to_numpy()
    changed = flip.prediction_candidate.to_numpy() != flip.prediction_reference.to_numpy()
    for column, expected in [('repaired', correct_candidate & ~correct_reference),
            ('new_error', ~correct_candidate & correct_reference), ('changed', changed),
            ('wrong_to_wrong_changed', ~correct_candidate & ~correct_reference & changed)]:
        require(np.array_equal(flip[column].to_numpy(), expected), 'PSD1 independent flip replay '+column)
    costs = []
    for arm in ARMS:
        for reference in ['S-LR', 'S-RFF']:
            overall = float(pooled.set_index('arm').loc[arm, 'F1_C']-pooled.set_index('arm').loc[reference, 'F1_C'])
            delta = {p: float(deployment.set_index(['target', 'arm']).loc[(p, arm), 'F1_C']-
                    deployment.set_index(['target', 'arm']).loc[(p, reference), 'F1_C']) for p in PROTOCOLS}
            costs.append(dict(arm=arm, reference=reference, C_F1_change=overall,
                deployment_changes=delta, overall_cost_within_1pp=overall >= -.01,
                each_deployment_cost_within_2pp=min(delta.values()) >= -.02,
                practical_screen_passed=overall >= -.01 and min(delta.values()) >= -.02,
                interpretation='point-estimate practice screen; not confidence/equivalence inference'))
    verification = independent_replay(frame, contents, cube, multiplicities, physical_boot, logical_boot, primary, specs, physical)
    verification['error_flip_rows'] = len(flip); verification['repaired_boolean_replay'] = True
    paths = []
    for name, table in [('physical-summary', physical), ('deployment-mask', logical), ('pooled', pooled),
            ('deployment', deployment), ('seed-summary', seed_summary), ('physical-classes', classes),
            ('classes', logical_classes), ('business', business), ('deployment-business', deployment_business),
            ('confusion-physical', matrices), ('content-errors', frame[detailcols]), ('content-summary', content),
            ('error-flips', flip), ('error-flip-summary', flipsummary),
            ('bootstrap', pd.DataFrame(logical_boot, columns=ARMS).assign(draw=np.arange(len(logical_boot)))),
            ('bootstrap-physical', pd.DataFrame(physical_boot, columns=VIDS).assign(draw=np.arange(len(physical_boot)))),
            ('bootstrap-multiplicities', pd.DataFrame(multiplicities, columns=contents).assign(draw=np.arange(len(multiplicities))))]:
        _save(name, table, paths)
    for name, value in [('validation', validation), ('verification', verification),
            ('primary-mechanism', dict(passed=True, family=11, coverage=1-.05/11,
                draws=len(logical_boot), seed=SEED, comparisons=primary,
                interval_scope='conditional on fixed fitted models, finite source selection, maps and historical cohort; not external validation')),
            ('C-cost', dict(passed=True, comparisons=costs))]:
        output = DEST/(name+'.json'); write(output, value); paths.append(output)
    seal(done, paths, rows=59040, endpoints=2460, roles=60, logical_rules=21, physical_variants=41,
        unique_contents=30, unique_visits=480, draws=len(logical_boot), primary_family=11,
        scoring_input_complete_sha256=sha(scoring_marker), validation=validation,
        per_seed_complete_metrics_before_average=True, independent_verification=rel(DEST/'verification.json'),
        actual_H_pre_reads=0, target_U_training_numeric_reads=0, new_training=False)
    return sealed(done)


def run():
    return build()
