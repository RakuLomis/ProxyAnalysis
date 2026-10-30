"""Synthetic-only acceptance for PSD1 complete-pool inference.

No scientific file or package is read.  The caller owns the activity budget.
"""
from common import *
import full_statistics as stats


def _scalar_estimand(cube, weights):
    result = np.zeros((len(weights), 41))
    for draw, counts in enumerate(weights):
        for ip in range(4):
            for ig, group in enumerate(MASKS):
                for iv in range(41):
                    cm = sum(counts[c]*cube[ip, ig, iv, c] for c in range(30))
                    for k in MASKS[group]:
                        den = cm[k].sum()+cm[:, k].sum()
                        result[draw, iv] += (2*cm[k, k]/den if den else 0.)/24
    return result


def _dataframe_replay_regression(cuda=True):
    """Exercise the actual dataframe/summaries branch on synthetic rows only.

    The old cube-only smoke tests did not execute independent_replay's
    per-physical-model metric checks.  All 41 physical variants are needed
    here so a dataframe name accidentally overwritten by a metric-scope
    string is encountered on the very next variant, as in full evaluation.
    """
    rng = np.random.default_rng(2026102704)
    ip, ig, iv, ic, repetition = np.indices((4, 3, 41, 30, 4)).reshape(5, -1)
    contents = [f'synthetic-content-{i:02d}' for i in range(30)]
    groups = list(MASKS)
    variants = stats.VARIANTS
    target = np.array(PROTOCOLS)[ip]
    group = np.array(groups)[ig]
    truth = ic//5
    scores = rng.normal(0., .8, size=(len(ic), 6))
    scores[np.arange(len(ic)), truth] += 1.5
    shifted = scores-scores.max(1, keepdims=True)
    logp = shifted-np.log(np.exp(shifted).sum(1, keepdims=True))
    probabilities = np.exp(logp)
    frame = pd.DataFrame(dict(
        role_id=[f'synthetic/f{int(c)%5}/{p}/{g}/outer' for p, g, c in zip(target, group, ic)],
        target=target, group=group,
        arm=np.array([v[0] for v in variants])[iv],
        seed=np.array([v[1] for v in variants], dtype=np.int64)[iv],
        visit_id=[f'synthetic/{p}/content-{int(c):02d}/r{int(r)}'
                  for p, c, r in zip(target, ic, repetition)],
        content_id=np.array(contents)[ic], label_id=np.array(LABELS)[truth],
        is_U=np.array([int(y) in MASKS[g] for y, g in zip(truth, group)], dtype=bool),
        prediction=scores.argmax(1),
        **{f'score{j}': scores[:, j] for j in range(6)},
        **{f'logp{j}': logp[:, j] for j in range(6)},
        **{f'p{j}': probabilities[:, j] for j in range(6)}))
    validation = stats.validate(frame, dict(rows=59040, endpoints=2460), {})
    frame = stats.row_diagnostics(frame)
    cube = stats.cube_from(frame, contents)
    summaries, _, _ = stats.physical_summaries(frame)
    require(len(summaries) == 4*3*41 and len(frame) == 59040,
            'synthetic dataframe covers all physical models and all metric scopes')
    business = {c: LABELS[i//5] for i, c in enumerate(contents)}
    mult = stats.content_multiplicities(contents, business, draws=19)
    physical, logical = (stats.bootstrap_cuda(cube, mult, chunk=7) if cuda
                         else stats.estimand_numpy(cube, mult))
    _, point_logical = stats.estimand_numpy(cube)
    from contract import _primary
    specs = _primary()
    comparisons = stats.contrasts(point_logical, logical, specs)
    replay = stats.independent_replay(frame, contents, cube, mult, physical, logical,
                                      comparisons, specs, summaries=summaries)
    require(replay['passed'] and replay['CPU_GPU_draws'] == 19
            and len(replay['primary_contrasts']) == 11
            and replay['physical_metric_max_error'] <= 1e-12,
            'synthetic full dataframe independent replay and eleven primary comparisons')
    return dict(name='full-dataframe-independent-replay-with-summaries', passed=True,
        synthetic_only=True, rows=59040, roles=60, physical_variants=41,
        deployment_mask_physical_metrics=len(summaries), draws=19,
        uses_CUDA=bool(cuda), validation=validation, independent_replay=replay,
        actual_H_reads=0, target_U_training_numeric_reads=0, new_training=False)


def run(cuda=True):
    rng = np.random.default_rng(8142)
    cube = rng.integers(0, 4, size=(4, 3, 41, 30, 6, 6)).astype(np.float64)
    contents = [f'content-{i:02d}' for i in range(30)]
    business = {c: LABELS[i//5] for i, c in enumerate(contents)}
    mult = stats.content_multiplicities(contents, business, draws=19)
    require((mult.sum(1) == 30).all() and all((mult[:, j:j+5].sum(1) == 5).all()
            for j in range(0, 30, 5)), 'synthetic shared business-stratified counts')
    physical, logical = stats.estimand_numpy(cube, mult)
    scalar = _scalar_estimand(cube, mult)
    scalar_error = float(np.max(np.abs(physical-scalar)))
    require(scalar_error < 1e-12 and physical.shape == (19, 41) and logical.shape == (19, 21),
            'synthetic independent complete-pool scalar replay')
    points, logical_points = stats.estimand_numpy(cube)
    one, one_logical = stats.estimand_numpy(cube, np.ones((1, 30)))
    require(np.max(np.abs(points-one[0])) < 1e-12
            and np.max(np.abs(logical_points-one_logical[0])) < 1e-12,
            'synthetic point and all-one resample agree')
    # A false positive from C into U must enter the U denominator.
    cm = np.zeros((6, 6)); cm[0, 0] = 4; cm[1, 1] = 4
    before = stats.f1_numpy(cm)[0]; cm[2, 0] = 4
    require(stats.f1_numpy(cm)[0] < before, 'synthetic full-six-class U denominator')
    # Averaging seeds' metrics is intentionally different from a pooled CM.
    first = np.zeros((6, 6)); second = first.copy()
    first[0, 0] = 10; second[0, 1] = 30
    metric_average = .5*(stats.f1_numpy(first)[0]+stats.f1_numpy(second)[0])
    pooled_metric = stats.f1_numpy(first+second)[0]
    require(abs(metric_average-pooled_metric) > .01, 'synthetic no seed-confusion ensemble')
    from contract import _primary
    comparisons = stats.contrasts(logical_points, logical, _primary())
    require(len(comparisons) == 11 and len(stats.flip_pairs()) == 19,
            'synthetic fixed eleven-test and nineteen-comparison registries')
    expanded = sum(3 if a in RFF_ARMS else 1 for a, _ in stats.flip_pairs())
    require(expanded == 49, 'synthetic forty-nine physical error comparisons')
    checks = [dict(name='independent-scalar-full-pool', maximum_error=scalar_error),
              dict(name='six-class-denominator', passed=True),
              dict(name='metric-level-seed-average', passed=True),
              dict(name='fixed-registry-and-shared-resamples', passed=True)]
    if cuda:
        actual, actual_logical = stats.bootstrap_cuda(cube, mult, chunk=7)
        error = max(float(np.max(np.abs(actual-scalar))), float(np.max(np.abs(actual_logical-logical))))
        require(error < 1e-12, 'synthetic CUDA/full-CPU bootstrap acceptance')
        checks.append(dict(name='CUDA-versus-independent-NumPy', maximum_error=error))
    checks.append(_dataframe_replay_regression(cuda=cuda))
    return dict(passed=True, synthetic_only=True, actual_H_reads=0, target_U_training_numeric_reads=0,
        new_training=False, draws=19, physical_variants=41, logical_rules=21, tests=checks)
