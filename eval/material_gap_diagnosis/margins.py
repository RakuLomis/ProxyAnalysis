"""Post-seal MGD1 old-error quadrants and fixed-competitor score accounting.

Inputs are saved scores/labels and six-class block-score contributions made
before label scoring.  No feature package or classifier fit is opened here.
"""
if __package__:
    from .common import *
    from . import evaluate as ev
else:
    from common import *
    import evaluate as ev

QUADRANTS = {'both_correct': 267, 'R_only_correct': 117,
             'P_only_correct': 25, 'both_wrong': 71}
BLOCKS = [('H96', 'H'), ('T11', 'T'), ('Q60', 'Q'), ('bias', 'b')]


def fixed_competitor(scores, truth):
    scores, truth = np.asarray(scores, float), np.asarray(truth, int)
    require(scores.ndim == 2 and scores.shape == (len(truth), 6) and np.isfinite(scores).all(),
            'Finite six-class frozen scores')
    candidates = scores.copy()
    candidates[np.arange(len(truth)), truth] = -np.inf
    # NumPy argmax deterministically takes the first (lowest index) tie.
    return candidates.argmax(1)


def _relative(actual, reference, context):
    actual, reference = np.asarray(actual, float), np.asarray(reference, float)
    require(actual.shape == reference.shape, 'Block contribution dimensions: ' + context)
    error = float(np.max(np.abs(actual - reference))) if actual.size else 0.
    scale = max(1., float(np.max(np.abs(reference)))) if reference.size else 1.
    require(np.isfinite(error) and error <= 1e-10 * scale, 'Block contribution replay: ' + context)
    return error, scale


def synthetic_test():
    """Label-free algebra fixture plus a known deterministic competitor tie."""
    s = np.array([[10., 7., 7., 0., 1., 2.], [5., 9., 5., 4., 3., 2.]])
    y = np.array([0, 1])
    require(np.array_equal(fixed_competitor(s, y), [1, 0]), 'Lowest-index nontrue competitor tie')
    rng = np.random.default_rng(242817)
    pp = rng.normal(size=(13, 4, 6))
    rr = rng.normal(size=(13, 4, 6))
    yy = np.arange(13) % 6
    kk = fixed_competitor(pp.sum(1), yy)
    index = np.arange(13)
    parts = pp[index, :, yy] - pp[index, :, kk] - rr[index, :, yy] + rr[index, :, kk]
    truth = (pp.sum(1)[index, yy] - pp.sum(1)[index, kk]) - (rr.sum(1)[index, yy] - rr.sum(1)[index, kk])
    error, _ = _relative(parts.sum(1), truth, 'synthetic signed block sum')
    return dict(passed=True, synthetic_only=True, score_block_sum_error=error,
                no_source_or_H_reads=True)


def _block_input():
    prediction_seal = sealed(OUT / 'predictions/complete.json', 14400, field='rows')
    path = OUT / 'diagnostics/block-scores.parquet'
    key = rel(path)
    if key not in prediction_seal['files']:
        alternative = OUT / 'diagnostics/block-scores-complete.json'
        require(alternative.exists(), 'Block scores absent from prediction producer seal')
        alternative_seal = sealed(alternative)
        require(key in alternative_seal['files'], 'Independent block producer does not seal block table')
    else:
        digest = prediction_seal['files'][key]
        digest = digest['sha256'] if isinstance(digest, dict) else digest
        require(sha(path) == digest, 'Frozen prelabel block-score bytes')
    d = pd.read_parquet(path)
    columns = [prefix + str(k) for _, prefix in BLOCKS for k in range(6)]
    require({'role_id', 'visit_id', 'arm', *columns} <= set(d), 'All six-class block-score columns')
    require(not {'label_id', 'truth', 'y', 'k'} & set(d), 'Prediction block table cannot contain scoring truths/competitors')
    require(len(d) == 2880 and set(d.arm) == {'PP', 'RR'} and
            not d.duplicated(['role_id', 'visit_id', 'arm']).any(), 'Two frozen block heads, 1440 rows each')
    require(np.isfinite(d[columns].to_numpy(float)).all(), 'Finite prelabel block contributions')
    return d


def run(df=None):
    root = OUT / 'diagnostics/old-quadrants'
    if (root / 'complete.json').exists():
        return sealed(root / 'complete.json')
    sealed(OUT / 'predictions/complete.json', 14400, field='rows')
    sealed(OUT / 'predictions/scoring-input-complete.json')
    if df is None:
        df = pd.read_parquet(OUT / 'predictions/scored-visits.parquet')
    ev.validate(df)
    pp = df[df.arm == 'PP']
    rr = df[df.arm == 'RR']
    a = pp.merge(rr, on=['role_id', 'visit_id'], suffixes=('_P', '_R'), validate='one_to_one')
    require(len(a) == 1440 and np.array_equal(a.label_id_P, a.label_id_R), 'Paired old full-model predictions')
    y = a.label_id_P.map(dict(zip(LABELS, range(6)))).to_numpy(int)
    is_u = np.asarray([int(label) in MASKS[group] for label, group in zip(y, a.group_P)], bool)
    a = a.loc[is_u].reset_index(drop=True)
    y = y[is_u]
    require(len(a) == 480 and a.visit_id.nunique() == 480, 'All480 U visits, not a selected failure subset')
    ps = a[[c + '_P' for c in ev.SCORE_COLS]].to_numpy(float)
    rs = a[[c + '_R' for c in ev.SCORE_COLS]].to_numpy(float)
    pred_p, pred_r = a.prediction_P.to_numpy(int), a.prediction_R.to_numpy(int)
    pc, rc = pred_p == y, pred_r == y
    quadrant = np.select([pc & rc, ~pc & rc, pc & ~rc],
                         ['both_correct', 'R_only_correct', 'P_only_correct'], default='both_wrong')
    observed = pd.Series(quadrant).value_counts().to_dict()
    require(observed == QUADRANTS, 'Frozen old267/117/25/71 quadrants replay')
    k = fixed_competitor(ps, y)
    ix = np.arange(len(a))
    visits = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_P,
        target=a.target_P, group=a.group_P, label_id=a.label_id_P, truth=y, fixed_competitor=k,
        competitor_is_U=[int(c) in MASKS[g] for c, g in zip(k, a.group_P)], old_quadrant=quadrant,
        PP_prediction=pred_p, RR_prediction=pred_r, PP_correct=pc, RR_correct=rc,
        PP_fixed_margin=ps[ix, y] - ps[ix, k], RR_fixed_margin=rs[ix, y] - rs[ix, k]))
    visits['old_margin_difference'] = visits.PP_fixed_margin - visits.RR_fixed_margin
    visits['PP_confidence'] = a[[c + '_P' for c in ev.PROB_COLS]].to_numpy().max(1)
    visits['RR_confidence'] = a[[c + '_R' for c in ev.PROB_COLS]].to_numpy().max(1)
    block = _block_input()
    # Reconcile all six contributions with old scores, never only true-class entries.
    maximum = 0.
    aligned = {}
    for arm in ['PP', 'RR']:
        b = visits[['role_id', 'visit_id']].merge(block[block.arm == arm], on=['role_id', 'visit_id'],
                                                validate='one_to_one')
        require(len(b) == 480, 'Every U visit has every old block head')
        components = np.stack([b[[prefix + str(j) for j in range(6)]].to_numpy(float)
                               for _, prefix in BLOCKS], axis=1)
        expected = ps if arm == 'PP' else rs
        error, _ = _relative(components.sum(1), expected, arm + ' all six-class scores')
        maximum = max(maximum, error)
        aligned[arm] = components
    parts = aligned['PP'][ix, :, y] - aligned['PP'][ix, :, k] - aligned['RR'][ix, :, y] + aligned['RR'][ix, :, k]
    blockmargins = visits.copy()
    for j, (name, _) in enumerate(BLOCKS):
        blockmargins['D_' + name] = parts[:, j]
    blockmargins['D_sum'] = parts.sum(1)
    blockmargins['sum_replay_error'] = blockmargins.D_sum - blockmargins.old_margin_difference
    error, _ = _relative(blockmargins.D_sum.to_numpy(), visits.old_margin_difference.to_numpy(), 'signed margin decomposition')
    maximum = max(maximum, error)
    transitions = []
    for arm in ARMS:
        b = visits.merge(df[df.arm == arm][['role_id', 'visit_id', 'prediction', *ev.SCORE_COLS, *ev.PROB_COLS]],
                         on=['role_id', 'visit_id'], validate='one_to_one')
        pred = b.prediction.to_numpy(int)
        correct = pred == y
        scores = b[ev.SCORE_COLS].to_numpy(float)
        frame = b[['role_id', 'visit_id', 'content_id', 'target', 'group', 'label_id', 'truth',
                   'fixed_competitor', 'old_quadrant', 'PP_correct', 'RR_correct']].copy()
        frame['arm'], frame['prediction'], frame['correct'] = arm, pred, correct
        frame['fixed_margin'] = scores[ix, y] - scores[ix, k]
        frame['confidence'] = b[ev.PROB_COLS].to_numpy(float).max(1)
        frame['repaired_vs_PP'], frame['added_error_vs_PP'] = correct & ~pc, ~correct & pc
        frame['repaired_vs_RR'], frame['added_error_vs_RR'] = correct & ~rc, ~correct & rc
        frame['predicted_C'] = [int(c) not in MASKS[g] for c, g in zip(pred, frame.group)]
        transitions.append(frame)
    transitions = pd.concat(transitions, ignore_index=True)
    summary = transitions.groupby(['arm', 'old_quadrant'], sort=False).agg(
        rows=('correct', 'size'), correct=('correct', 'sum'),
        repaired_vs_PP=('repaired_vs_PP', 'sum'), added_error_vs_PP=('added_error_vs_PP', 'sum'),
        repaired_vs_RR=('repaired_vs_RR', 'sum'), added_error_vs_RR=('added_error_vs_RR', 'sum'),
        predicted_C=('predicted_C', 'sum'), fixed_margin_mean=('fixed_margin', 'mean')).reset_index()
    require(len(transitions) == 4800 and len(summary) == 40 and
            summary.groupby('arm').rows.sum().eq(480).all(), 'All ten methods, four old strata, all480 U')
    files = []
    for name, frame in [('visits', visits), ('transitions', transitions), ('summary', summary),
                         ('block-margins', blockmargins)]:
        p = root / (name + '.parquet')
        save(frame, p)
        files.append(p)
    receipt = dict(passed=True, rows=480, transition_rows=4800, strata=QUADRANTS,
        competitor_rule='argmax of oldPP scores excluding truth; lowest-index tie; fixed for all methods',
        block_order=['H96', 'T11', 'Q60', 'bias'], block_score_and_margin_max_absolute_error=maximum,
        old_strata_are_descriptive_not_training_or_independent_samples=True,
        raw_H_feature_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0, new_training=False,
        files={rel(p): sha(p) for p in files})
    write(root / 'complete.json', receipt)
    return receipt
