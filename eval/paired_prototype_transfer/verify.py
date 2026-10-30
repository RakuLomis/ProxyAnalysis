"""Independent PTP1 coverage, probability, confusion and bootstrap replays.

The statistical replay below uses NumPy and independently assembled confusion
matrices, rather than calling the producer's build_statistics implementation.
No training data, kernel tensor, H-pre or target-U training value is opened.
"""
if __package__:
    from .common import *
else:
    from common import *


def _module():
    if __package__:
        from . import evaluate
    else:
        import evaluate
    return evaluate


def _close(a, b, description, tolerance=1e-12):
    a, b = np.asarray(a, float), np.asarray(b, float)
    require(a.shape == b.shape, 'Independent replay dimensions: ' + description)
    error = float(np.max(np.abs(a - b))) if a.size else 0.
    require(np.isfinite(error) and error <= tolerance, 'Independent replay mismatch: ' + description)
    return error


def _np_f1(confusion):
    diag = np.diagonal(confusion, axis1=-2, axis2=-1)
    denominator = confusion.sum(-1) + confusion.sum(-2)
    return np.divide(2 * diag, denominator, out=np.zeros_like(diag, dtype=float), where=denominator > 0)


def _np_estimand(cube):
    fs = _np_f1(cube)
    # Input [draw, deployment, mask, arm, class, class].
    pieces = [np.take(fs[:, :, index], missing, axis=-1).mean(-1)
              for index, missing in enumerate(MASKS.values())]
    return np.stack(pieces, axis=2).mean(axis=(1, 2))


def _independent_statistics(d, ev):
    contents = sorted(d.content_id.unique())
    labels = dict(zip(LABELS, range(6)))
    mapping = d.groupby('content_id').label_id.first().to_dict()
    content_index = {c: j for j, c in enumerate(contents)}
    cube = np.zeros((len(PROTOCOLS), len(MASKS), len(ARMS), len(contents), 6, 6), dtype=np.int64)
    summary, classrows, confusionrows, crossingrows = [], [], [], []
    for pindex, target in enumerate(PROTOCOLS):
        for gindex, (group, missing) in enumerate(MASKS.items()):
            seen = [j for j in range(6) if j not in missing]
            for aindex, arm in enumerate(ARMS):
                a = d[(d.target == target) & (d.group == group) & (d.arm == arm)]
                require(len(a) == 120 and a.visit_id.is_unique, 'Independent full five-fold cell coverage')
                yy = a.label_id.map(labels).to_numpy(int)
                pred = a.prediction.to_numpy(int)
                for content, y, p in zip(a.content_id, yy, pred):
                    cube[pindex, gindex, aindex, content_index[content], y, p] += 1
                cm = cube[pindex, gindex, aindex].sum(0)
                require(np.all(cube[pindex, gindex, aindex].sum((1, 2)) == 4),
                        'Independent four-repetition content coverage')
                f = _np_f1(cm)
                probs, lp = a[ev.PROB_COLS].to_numpy(float), a[ev.LOGP_COLS].to_numpy(float)
                ce = -lp[np.arange(len(a)), yy]
                brier = ((probs - np.eye(6)[yy]) ** 2).sum(1)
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
                    row['wrong_confidence' + suffix] = float(probs.max(1)[wrong].mean()) if wrong.any() else 0.
                summary.append(row)
                for j in range(6):
                    classrows.append(dict(target=target, group=group, arm=arm, label_id=LABELS[j],
                                          truth=j, scope='U' if j in missing else 'C', F1=float(f[j])))
                    for k in range(6):
                        confusionrows.append(dict(target=target, group=group, arm=arm,
                                                  true_label=j, predicted_label=k, count=int(cm[j, k])))
                crossingrows.append(dict(target=target, group=group, arm=arm,
                    C_to_U=int(cm[np.ix_(seen, missing)].sum()),
                    U_to_C=int(cm[np.ix_(missing, seen)].sum()),
                    C_to_C_error=int(cm[np.ix_(seen, seen)].sum() - np.diag(cm)[seen].sum()),
                    U_to_U_error=int(cm[np.ix_(missing, missing)].sum() - np.diag(cm)[missing].sum())))
    summary = pd.DataFrame(summary)
    names = [c for c in summary if c not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[names].mean().reset_index()
    deploy = summary.groupby(['target', 'arm'], sort=False)[names].mean().reset_index()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(deploy.groupby('arm').F1_U.min())
    rng = np.random.default_rng(ev.SEED)
    multiplicities = np.zeros((ev.DRAWS, len(contents)), dtype=np.int64)
    for business in LABELS:
        indices = np.asarray([j for j, c in enumerate(contents) if mapping[c] == business], dtype=int)
        require(len(indices) == 5, 'Independent bootstrap business strata')
        sample = rng.choice(indices, size=(ev.DRAWS, 5), replace=True)
        # Independent counting implementation, not producer np.add.at.
        for index in indices:
            multiplicities[:, index] = (sample == index).sum(1)
    bootstrap = []
    for start in range(0, ev.DRAWS, 128):
        guard()
        counts = np.einsum('bc,pgacij->bpgaij', multiplicities[start:start + 128], cube)
        bootstrap.append(_np_estimand(counts))
    bootstrap = np.concatenate(bootstrap)
    point = _np_estimand(cube.sum(3)[None])[0]
    return dict(summary=summary, pooled=pooled, deployment=deploy, classes=pd.DataFrame(classrows),
                confusion=pd.DataFrame(confusionrows), crossings=pd.DataFrame(crossingrows),
                bootstrap=bootstrap, point=point, multiplicities=multiplicities, contents=contents)


def _frame_error(actual, expected, keys, tolerance=1e-12):
    a = actual.sort_values(keys).reset_index(drop=True)
    b = expected.sort_values(keys).reset_index(drop=True)
    require(a[keys].equals(b[keys]), 'Independent table key coverage/order mismatch')
    metrics = [c for c in b if c not in keys]
    return _close(a[metrics].to_numpy(float), b[metrics].to_numpy(float), '/'.join(keys), tolerance)


def _model_replay(roles, ev):
    """Rebuild no estimator: audit sealed LDA algebra and original LR risk.

    Source/C packages and source-generated P views are legal training material.
    This path never calls workflow.prepare, matched_endpoint, fit or generation,
    so a missing artifact is an integrity stop rather than an implicit retrain.
    """
    if __package__:
        from . import lda, metric, numeric, prototypes, workflow
    else:
        import lda
        import metric
        import numeric
        import prototypes
        import workflow
    ev._seal(OUT / 'selection/complete.json')
    choices = pd.read_parquet(OUT / 'selection/gamma-selections.parquet')
    require(len(choices) == len(roles) and choices.role_id.is_unique, 'Model replay gamma coverage')
    gamma_by_role = choices.set_index('role_id').gamma.to_dict()
    ldarows, lrrows = [], []
    for index, r in enumerate(roles, 1):
        guard()
        base = OUT / 'prepared' / r['id']
        # Unlike workflow.prepare this cannot build an absent bundle.
        ev._seal(base / 'complete.json')
        bundle = artifact(base / 'bundle.pt')
        gamma = float(gamma_by_role[r['id']])
        expected_cov, _ = metric.shrink(bundle['Sigma'], gamma)
        covariance_reference = None
        for arm in [a for a in ARMS if a not in {'S', 'L-P', 'P-Matched-LR'}]:
            p = OUT / 'models' / r['id'] / (arm + '.pt')
            model, metadata = artifact(p), read(p.with_suffix('.json'))
            require(metadata['role_id'] == r['id'] and metadata['arm'] == arm and
                    metadata['gamma'] == gamma, 'LDA model identity/gamma replay')
            means, sigma = model['means'], model['covariance']
            weight, bias = model['weight'], model['bias']
            require(torch.equal(means, bundle['means'][arm]) and torch.equal(sigma, expected_cov),
                    'LDA frozen prototype/shared covariance identity')
            require(torch.equal(model['mu'], bundle['mu']) and torch.equal(model['scale'], bundle['scale']),
                    'LDA complete-scope input coordinate identity')
            if covariance_reference is None:
                covariance_reference = sigma
            else:
                require(torch.equal(covariance_reference, sigma), 'LDA arms do not share identical covariance')
            # Direct residual of each recorded affine weight; do not recompute
            # a new weight and silently substitute it for the sealed parameter.
            residual = sigma @ weight.T - means.T
            denominators = means.abs().amax(1).clamp_min(1e-30)
            relative = residual.abs().amax(0) / denominators
            require(float(relative.max()) <= 1e-10, 'Independent LDA linear system residual')
            symmetry = float((sigma - sigma.T).abs().max())
            require(symmetry <= 1e-10 * max(1., float(sigma.abs().max())),
                    'Independent LDA covariance symmetry')
            chol, info = torch.linalg.cholesky_ex(sigma)
            require(int(info) == 0, 'Independent LDA Cholesky failed')
            expected_bias = -.5 * (means * weight).sum(1) + math.log(1/6)
            bias_error = float((expected_bias - bias).abs().max())
            require(bias_error <= 1e-10 * max(1., float(expected_bias.abs().max())),
                    'Independent LDA prior/intercept replay')
            # The shared helper checks affine versus negative-half-Mahalanobis
            # scores after removal of a row-constant class component.  The
            # equation residual above remains independently implemented here.
            scores = lda._score_check(means, sigma, weight, bias, chol)
            ldarows.append(dict(role_id=r['id'], arm=arm, gamma=gamma,
                relative_infinity_residual_max=float(relative.max()),
                covariance_symmetry_error=symmetry, cholesky_info=int(info),
                intercept_replay_error=bias_error, **scores))
        p = OUT / 'models' / r['id'] / 'P-Matched-LR.pt'
        model, metadata = artifact(p), read(p.with_suffix('.json'))
        require(metadata['role_id'] == r['id'] and metadata['arm'] == 'P-Matched-LR' and
                metadata['optimizer']['accepted'], 'Matched LR sealed identity/acceptance')
        # Independent reconstitution of exactly the frozen materials; no G/P
        # generator, calibration, LR optimizer, or query input is invoked.
        source, cp = package(r, 'source-post'), package(r, 'C-post')
        scope = dict(mu=bundle['mu'], scale=bundle['scale'], source=source, cp=cp)
        views = workflow.full_views(r, 'P')
        material, material_audit = prototypes.matched_material(
            r, scope, views, bundle['delta_raw']['P'], bundle['means']['P-Proto-Cal'])
        require(torch.equal(model['mu'], bundle['mu']) and torch.equal(model['scale'], bundle['scale']),
                'Matched LR scope coordinate identity')
        t = float(r['ptp_t'])
        require(float(metadata['t']) == t, 'Matched LR inherited regularization identity')
        digest = hashlib.sha256()
        for key in ['x', 'y', 'mass', 'mu', 'scale']:
            value = material[key].detach().cpu().contiguous().numpy()
            digest.update(key.encode())
            digest.update(value.tobytes())
        digest.update(str(t).encode())
        require(digest.hexdigest() == metadata['training_fingerprint'], 'Matched LR material fingerprint')
        theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
        _, _, audit = numeric.audit(theta, material['x'], material['y'], material['mass'], t)
        require(audit['max_gradient'] <= 1e-5, 'Independent original LR gradient acceptance')
        require(audit['objective_replay_error'] < 1e-10 and audit['gradient_replay_error'] < 1e-10,
                'Independent original LR risk replay gate')
        stored = metadata['optimizer']
        objective_change = abs(float(stored['objective']) - audit['objective'])
        gradient_change = abs(float(stored['max_gradient']) - audit['max_gradient'])
        require(objective_change < 1e-10 and gradient_change < 1e-10,
                'Sealed LR objective/gradient differs from independently rebuilt material')
        lrrows.append(dict(role_id=r['id'], t=t, material_fingerprint=metadata['training_fingerprint'],
            training_rows=len(material['x']), material_class_mean_error=material_audit['class_mean_relative_error_max'],
            sealed_objective_difference=objective_change, sealed_gradient_difference=gradient_change, **audit))
        progress('P4_original_model_replay_role', role_id=r['id'], completed=index, total=len(roles),
                 no_new_training=True, no_query_reads=True)
    require(len(ldarows) == 5 * len(roles) and len(lrrows) == len(roles), 'All 300 LDA and 60 LR replays')
    paths = [OUT / 'verification/LDA-original-score-replay.parquet',
             OUT / 'verification/LR-original-objective-replay.parquet']
    save(pd.DataFrame(ldarows), paths[0])
    save(pd.DataFrame(lrrows), paths[1])
    receipt = dict(passed=True, LDA_models=len(ldarows), LR_models=len(lrrows),
        maximum_LDA_equation_relative_residual=max(x['relative_infinity_residual_max'] for x in ldarows),
        maximum_LDA_score_error=max(x['score_replay_error'] for x in ldarows),
        maximum_original_LR_gradient=max(x['max_gradient'] for x in lrrows),
        maximum_original_LR_objective_replay_error=max(x['objective_replay_error'] for x in lrrows),
        maximum_original_LR_gradient_replay_error=max(x['gradient_replay_error'] for x in lrrows),
        maximum_matched_material_class_mean_error=max(x['material_class_mean_error'] for x in lrrows),
        no_new_training=True, no_generation=True, H_reads=0, target_U_training_reads=0,
        files={rel(p): sha(p) for p in paths})
    write(OUT / 'verification/model-replay-complete.json', receipt)
    return receipt


def run():
    ev = _module()
    with stage('P4_independent_statistical_verification'):
        endpoints, expected_rows = ev._counts()
        roles = ev._roles()
        seals = {}
        for name, count in [('models', endpoints), ('predictions', expected_rows), ('scores', None)]:
            seals[name] = ev._seal(OUT / name / 'complete.json', count)
            # A direct fresh hash pass, independent of common.checked's stat cache.
            for name_in_seal, metadata in seals[name]['files'].items():
                path = Path(name_in_seal)
                path = path if path.is_absolute() else ROOT / path
                digest = metadata['sha256'] if isinstance(metadata, dict) else metadata
                require(sha(path) == digest, 'Independent sealed-file byte check')
        require(set(seals['models']['task_ids']) == {r['id'] for r in roles}, 'Independent role seal coverage')
        # Every new affine parameter file must be a member of the global seal.
        newarms = [a for a in ARMS if a not in {'S', 'L-P'}]
        for r in roles:
            for arm in newarms:
                p = OUT / 'models' / r['id'] / (arm + '.pt')
                require(p.exists() and rel(p) in seals['models']['files'], 'New endpoint outside model seal')
        model_replay = _model_replay(roles, ev)
        d = pd.read_parquet(OUT / 'scores/scored-visits.parquet')
        require(len(d) == expected_rows and d.visit_id.nunique() == 480 and d.content_id.nunique() == 30,
                'Independent roleized and unique sample coverage')
        require(set(d.arm) == set(ARMS) and d.groupby(['role_id', 'arm']).size().eq(24).all(),
                'Independent 24 rows per role and arm')
        require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Independent duplicate predictions')
        require(d.groupby('content_id').label_id.nunique().eq(1).all(), 'Independent business-content map')
        for r in roles:
            a = d[d.role_id == r['id']]
            require(set(a.target) == {r['target']} and set(a.group) == {r['group']}, 'Role route mismatch')
            require(set(a.content_id) == set(r['validation_contents']), 'Global held-content coverage mismatch')
            require(not set(a.content_id) & set(r['train_contents']), 'Train-H global content overlap')
        p, lp, logits = (d[cols].to_numpy(float) for cols in [ev.PROB_COLS, ev.LOGP_COLS, ev.LOGIT_COLS])
        require(all(np.isfinite(a).all() for a in [p, lp, logits]), 'Independent finite prediction audit')
        require(p.min() >= 0 and p.max() <= 1, 'Probability outside simplex')
        probability_sum_error = _close(p.sum(1), np.ones(len(d)), 'probability simplex')
        centered = logits - logits.max(1, keepdims=True)
        logsoftmax = centered - np.log(np.exp(centered).sum(1, keepdims=True))
        logp_error = _close(logsoftmax, lp, 'independent log-softmax', 1e-10)
        probability_error = _close(np.exp(logsoftmax), p, 'independent probability', 1e-12)
        require(np.array_equal(logits.argmax(1), d.prediction.to_numpy(int)), 'Independent argmax mismatch')
        replay = read(OUT / 'predictions/historical-reference-replay.json')
        require(replay['passed'] and len(replay['replays']) == 2 * len(roles), 'Historical S/L-P replay coverage')
        require(all(x['probability_max_error'] <= 1e-12 for x in replay['replays']),
                'Historical reference probability replay gate')
        actual = _independent_statistics(d, ev)
        summary_error = _frame_error(pd.read_parquet(OUT / 'scores/deployment-mask.parquet'),
                                     actual['summary'], ['target', 'group', 'arm'])
        pooled_error = _frame_error(pd.read_parquet(OUT / 'scores/pooled.parquet'), actual['pooled'], ['arm'])
        deployment_error = _frame_error(pd.read_parquet(OUT / 'scores/deployment.parquet'),
                                        actual['deployment'], ['target', 'arm'])
        classes = pd.read_parquet(OUT / 'scores/classes.parquet')
        require(classes.drop(columns=['F1']).equals(actual['classes'].drop(columns=['F1'])),
                'Class scope labels mismatch')
        _close(classes.F1, actual['classes'].F1, 'class F1')
        for name, key in [('confusion', 'confusion'), ('C-U-crossings', 'crossings')]:
            saved = pd.read_parquet(OUT / 'scores' / (name + '.parquet'))
            require(saved.equals(actual[key]), 'Independent six-class/cross-scope confusion replay')
        require(int(actual['confusion']['count'].sum()) == expected_rows, 'Full confusion count conservation')
        bs = artifact(OUT / 'scores/bootstrap.pt')
        require(bs['contents'] == actual['contents'] and bs['arms'] == list(ARMS), 'Bootstrap order identity')
        require(np.array_equal(bs['multiplicities'].cpu().numpy(), actual['multiplicities']),
                'Independent stratified content resampling replay')
        bootstrap_error = _close(bs['F1_U'].cpu().numpy(), actual['bootstrap'], 'independent bootstrap')
        family = read(OUT / 'scores/primary.json')
        require(family['family'] == 5 and family['coverage'] == .99 and family['seed'] == ev.SEED and
                family['draws'] == ev.DRAWS, 'Registered primary family policy')
        require([x['reference'] for x in family['comparisons']] == ev.PRIMARY_REFERENCES,
                'Registered primary contrast inventory/order')
        interval_error = 0.
        for result in family['comparisons']:
            a, b = ARMS.index(ev.CANDIDATE), ARMS.index(result['reference'])
            lo, hi = np.quantile(actual['bootstrap'][:, a] - actual['bootstrap'][:, b], [.005, .995])
            interval_error = max(interval_error, _close(
                [result['delta_F1_U'], result['CI_low'], result['CI_high']],
                [actual['point'][a] - actual['point'][b], lo, hi], 'primary interval'))
            require(result['positive_increment'] == bool(lo > 0) and
                    result['negative_increment'] == bool(hi < 0), 'Primary conclusion flag mismatch')
        costs = read(OUT / 'scores/C-cost.json')
        require(costs['reference'] == 'S' and costs['overall_limit'] == .01 and
                costs['deployment_limit'] == .02, 'Frozen C practice screen')
        bycell = actual['summary'].set_index(['arm', 'target', 'group'])
        for item in costs['arms']:
            delta = bycell.loc['S'].F1_C - bycell.loc[item['arm']].F1_C
            by = delta.groupby('target').mean().to_dict()
            _close(item['overall_C_F1_cost'], delta.mean(), 'C overall practice cost')
            _close([item['deployment_C_cost'][k] for k in PROTOCOLS], [by[k] for k in PROTOCOLS], 'C deployment cost')
            require(item['passed'] == bool(delta.mean() <= .01 and max(by.values()) <= .02),
                    'C practice gate flag mismatch')
        flips = pd.read_parquet(OUT / 'scores/error-flips.parquet')
        require(len(flips) == len(ev.PRIMARY_REFERENCES + ev.DESCRIPTIVE_REFERENCES) * len(roles) * 24,
                'Error flip comparison coverage')
        labels = dict(zip(LABELS, range(6)))
        for reference in ev.PRIMARY_REFERENCES + ev.DESCRIPTIVE_REFERENCES:
            a = d[d.arm == ev.CANDIDATE].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
                suffixes=('_candidate', '_reference'), validate='one_to_one').sort_values(['role_id', 'visit_id'])
            saved = flips[flips.reference == reference].sort_values(['role_id', 'visit_id'])
            truth = a.label_id_candidate.map(labels).to_numpy(int)
            ac, bc = a.prediction_candidate.to_numpy() == truth, a.prediction_reference.to_numpy() == truth
            require(np.array_equal(saved.repaired, ac & ~bc) and np.array_equal(saved.added_error, ~ac & bc) and
                    np.array_equal(saved.changed, a.prediction_candidate.to_numpy() != a.prediction_reference.to_numpy()),
                    'Independent repaired/introduced error replay')
        require(seals['predictions']['H_pre_reads'] == 0 and not seals['predictions']['H_labels_read'] and
                seals['scores']['no_H_pre'] and seals['scores']['no_target_U_training'],
                'Producer permission declarations')
        auditfiles, hreads = list((OUT / 'access-logs').glob('*.json')), 0
        for ap in auditfiles:
            for item in read(ap).get('reads', []):
                name = str(item.get('path', ''))
                columns = item.get('columns', item.get('numeric_columns', []))
                require('H-pre' not in name, 'Forbidden H-pre read in audit')
                require(item.get('H_pre_rows', 0) == 0 and item.get('target_U_rows', 0) == 0,
                        'Forbidden numeric rows in read audit')
                if 'H-post' in name and columns:
                    require(set(columns) == {'visit_id', *['Z167-POS_' + c for c in REPCOLS]},
                            'H-post projection includes forbidden information')
                    hreads += 1
        receipt = dict(passed=True, verifier='PTP1-independent-NumPy-statistical-replay-v1',
            logical_endpoints=endpoints, rows=expected_rows, visits=480, global_contents=30,
            new_affine_endpoints=len(roles) * len(newarms), historical_references=2 * len(roles),
            summary_max_error=summary_error, pooled_max_error=pooled_error,
            deployment_max_error=deployment_error, probability_sum_error=probability_sum_error,
            probability_replay_error=probability_error, logp_replay_error=logp_error,
            bootstrap_max_error=bootstrap_error, interval_max_error=interval_error,
            source_audit_files=len(auditfiles), projected_H_reads_checked=hreads,
            primary_family=5, bootstrap_draws=ev.DRAWS, bootstrap_seed=ev.SEED,
            no_new_training=True, no_H_pre=True, no_target_U_training=True,
            original_model_replay=model_replay,
            verified_seal_hashes={name: sha(OUT / name / 'complete.json') for name in seals})
        write(OUT / 'verification.json', receipt)
        progress('P4_independent_statistical_verification_passed', **receipt)
        return receipt
