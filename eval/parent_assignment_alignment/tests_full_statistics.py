"""Optional metered, invented-data integration test for PAD1 full statistics."""
if __package__:
    from .common import *
    from . import full_statistics as statistics
else:
    from common import *
    import full_statistics as statistics


def _scored():
    contents = ['synthetic-' + str(y) + '-' + str(fold) for y in range(6) for fold in range(5)]
    rows, roles, truth = [], [], []
    for target in PROTOCOLS:
        for group in MASKS:
            for fold in range(5):
                held = [contents[y * 5 + fold] for y in range(6)]
                rid = '|'.join([target, group, str(fold)])
                roles.append(dict(id=rid, target=target, group=group, validation_contents=held,
                                  train_contents=[c for c in contents if c not in held]))
                for arm in ARMS:
                    for y, content in enumerate(held):
                        for repeat in range(4):
                            rows.append(dict(role_id=rid, target=target, group=group, arm=arm,
                                             visit_id='|'.join([target, content, str(repeat)]),
                                             content_id=content, label_id=LABELS[y]))
                            truth.append(y)
    data = pd.DataFrame(rows)
    rng = np.random.default_rng(SEED + 172)
    scores = rng.normal(size=(len(data), 6)); scores[np.arange(len(data)), truth] += .3
    shifted = scores - scores.max(1, keepdims=True)
    logp = shifted - np.log(np.exp(shifted).sum(1, keepdims=True))
    data[statistics.PROB_COLS] = np.exp(logp)
    data[statistics.LOGP_COLS] = logp; data[statistics.SCORE_COLS] = scores
    data['prediction'] = scores.argmax(1)
    cfg = dict(roles=roles, arms=list(ARMS), primary_family=PRIMARY,
               bootstrap_seed=SEED, bootstrap_draws=10000)
    return data, cfg


def run(cuda=False):
    """No I/O or fitting. The caller owns the accounting clock and CUDA setup."""
    guard()
    data, cfg = _scored()
    actual = statistics.build_statistics(data, cfg, draws=19, cuda=False)
    replay = statistics._independent(data, draws=19)
    errors = {}
    for key in ['summary', 'classes', 'crossings']:
        a, b = actual[key], replay[key]
        numeric = b.select_dtypes(include='number').columns.tolist()
        identity = [c for c in b if c not in numeric]
        require(a[identity].equals(b[identity]), 'PAD1 invented independent table identity: ' + key)
        errors[key] = statistics._close(a[numeric], b[numeric], 'invented ' + key)
    require(np.array_equal(actual['multiplicities'], replay['multiplicities']),
            'PAD1 invented independent shared seed draws')
    errors['bootstrap'] = statistics._close(actual['bootstrap'], replay['bootstrap'], 'invented bootstrap')
    if cuda:
        errors['CUDA64'] = statistics._close(
            statistics.bootstrap_cuda(replay['cube'], replay['multiplicities'], chunk=5),
            replay['bootstrap'], 'invented CUDA64 bootstrap')
    point = actual['pooled'].set_index('arm').loc[ARMS, 'F1_U'].to_numpy()
    for saved, spec in zip(actual['primary']['comparisons'], PRIMARY):
        identity = next(a for a, coefficient in spec['terms'].items() if coefficient == 1.)
        controls = [ARMS.index(a) for a, coefficient in spec['terms'].items() if coefficient < 0.]
        ai = ARMS.index(identity)
        distribution = replay['bootstrap'][:, ai] - replay['bootstrap'][:, controls].mean(1)
        low, high = np.quantile(distribution, [statistics.TAIL, 1 - statistics.TAIL])
        errors[spec['name']] = statistics._close(
            [saved['delta_F1_U'], saved['CI_low'], saved['CI_high']],
            [point[ai] - point[controls].mean(), low, high], 'invented multi-term interval')
    require(actual['primary']['family'] == 9 and actual['primary']['coverage'] == 1 - .05 / 9,
            'PAD1 invented nine-test Bonferroni policy')
    require(len(actual['allseed_distribution']) == 24 and len(actual['finite_assignment_summary']) == 6 and
            len(actual['progression']) == 15, 'PAD1 invented finite-assignment table inventories')
    pooled = actual['pooled'].set_index('arm')
    for _, row in actual['progression'].iterrows():
        members = row['arms'].split('|')
        errors[row['head'] + '-' + row['policy']] = statistics._close(
            [row['F1_U'], row['CE_U'], row['Brier_U']],
            pooled.loc[members, ['F1_U', 'CE_U', 'Brier_U']].mean().to_numpy(),
            'invented finite complete-model mean')
    for _, row in actual['finite_assignment_summary'].iterrows():
        members = ([f'REP{i}-{row["head"]}' for i in range(1, 4)] if row['policy'] == 'REP' else
                   [f'MIX{i:02d}-{row["head"]}' for i in range(1, 9)])
        values = pooled.loc[members, 'F1_U'].to_numpy()
        statistics._close([row['F1_U_mean'], row['F1_U_std'], row['F1_U_min'], row['F1_U_max']],
                          [values.mean(), values.std(ddof=0), values.min(), values.max()],
                          'invented fixed-assignment dispersion')
    require(len(statistics.error_pairs()) == 51 and len(actual['flips']) == 73440,
            'PAD1 invented 51-pair error-flip matrix')
    return dict(passed=True, synthetic_only=True, rows=len(data), arms=len(ARMS), logical_endpoints=2580,
                primary_family=9, error_pairs=51, error_flip_rows=73440, bootstrap_draws=19,
                bootstrap_seed=SEED, cuda64_checked=bool(cuda), maximum_replay_error=max(errors.values()),
                errors=errors, CPU_math=statistics.synthetic_test(),
                H_reads=0, raw_H_feature_reads=0, historical_tensor_loads=0, new_training=0)
