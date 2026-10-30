"""CC1 formal post-only prediction, global sealing, then unified scoring.

No training or checkpoint selection occurs here.  All six primary intervals
share the same 30 business-stratified content-cluster bootstrap draws.
"""
from common import *
from capabilities import require_barrier
from representation import columns
from prepare import prepare_query_post, query_labels


CANDIDATE = 'CC-P-V'
COMPARISONS = [(CANDIDATE, b) for b in [
    'Z167-POS-S', 'Z167-POS-RawPre-small', 'Z167-POS-P-small',
    'CC-P-C', 'CC-G-V', 'CC-P-SHUF']]
EXPLORATORY = [
    ('CC-P-V', 'CC-P-I'), ('CC-G-V', 'CC-G-I'),
    ('CC-P-C', 'Z167-POS-P-small'), ('CC-G-C', 'Z167-POS-G-small'),
    (CANDIDATE, 'Z167-ALL-S'), (CANDIDATE, 'Z167-ALL-RawPre-small')]
PROB = ['p' + str(j) for j in range(6)]
LOGPROB = ['logp' + str(j) for j in range(6)]


def f1(cm):
    diagonal = torch.diagonal(cm, dim1=-2, dim2=-1)
    den = cm.sum(-1) + cm.sum(-2)
    return torch.where(den > 0, 2*diagonal/den, torch.zeros_like(den))


def f1u(cms):
    """[draw, deployment, mask, arm, true, pred] -> [draw, arm]."""
    fs = f1(cms)
    return torch.stack([
        fs[:, :, g, :, :].index_select(-1, tensor(MASKS[name], torch.long)).mean(-1)
        for g, name in enumerate(MASKS)], 2).mean((1, 2))


def _verify_seal(path):
    marker = read(path)
    require(marker.get('passed') is True, 'Evaluation endpoint not accepted')
    for name, expected in marker.get('files', {}).items():
        checked(ROOT/name, expected, 'evaluation-seal')
    return marker


def predict():
    """Read no H labels, and seal all 780 endpoints before any score access."""
    require_barrier('outer_models')
    complete = OUT/'predictions/complete.json'
    if complete.exists():
        marker = _verify_seal(complete)
        require(marker['rows'] == 18720 and len(marker['task_ids']) == 60,
                'Existing formal prediction matrix changed')
        return marker
    cfg = contract()
    oldpath = PQ2/'predictions/visits.parquet'
    checked(oldpath, cfg['fixed'][rel(oldpath)], 'frozen-reference-prediction-replay')
    # Historical predictions are H-post outputs, never H/pre.  They are opened
    # only after the global formal-model barrier above.
    old = pd.read_parquet(oldpath, columns=['role_id', 'arm', 'visit_id', *PROB],
                          filters=[('arm', 'in', FROZEN_ARMS)])
    require(not old.duplicated(['role_id', 'arm', 'visit_id']).any(),
            'Frozen reference prediction identity collision')
    old = old.set_index(['role_id', 'arm', 'visit_id'])
    rows, replays, observations, geometry = [], [], [], []
    for number, r in enumerate(cfg['roles']):
        guard()
        q = prepare_query_post(r)
        require(len(q) == 24 and q.visit_id.is_unique and 'label_id' not in q,
                'H post-only query schema/coverage')
        obs = q[['visit_id', 'F', 'p0_U_down', 'Fpos_U_down']].copy()
        obs['role_id'] = r['id']
        for j in [0, 1, 2, 3]:
            obs['ALL_' + FEATURES[j] + '_P50'] = q[columns('Z167-ALL')[107+6*j+2]].to_numpy()
            obs['POS_' + FEATURES[j] + '_P50'] = q[columns('Z167-POS')[107+6*j+2]].to_numpy()
        observations.append(obs)
        for arm in ARMS:
            guard()
            rep = 'Z167-ALL' if arm.startswith('Z167-ALL') else 'Z167-POS'
            path = ((OUT if arm in NEW_ARMS else PQ2)/'models/outer'/r['id']/(arm+'.pt'))
            if arm in FROZEN_ARMS:
                checked(path, cfg['fixed'][rel(path)], 'frozen-formal-reference-model')
                checked(path.with_suffix('.json'), cfg['fixed'][rel(path.with_suffix('.json'))],
                        'frozen-formal-reference-metadata')
            model = artifact(path)
            require(model['weight'].shape == (6, 167) and model['bias'].shape == (6,),
                    'Formal LR shape changed')
            raw = tensor(q[columns(rep)])
            with torch.no_grad():
                x = (raw-model['mu'])/model['scale']
                logits = x@model['weight'].T + model['bias']
                lp, prob = logits.log_softmax(1), logits.softmax(1)
            require(torch.isfinite(x).all() and torch.isfinite(logits).all() and
                    torch.isfinite(lp).all() and torch.isfinite(prob).all(),
                    'Nonfinite formal prediction')
            out = pd.DataFrame(prob.cpu().numpy(), columns=PROB)
            for j in range(6):
                out['logp' + str(j)] = lp[:, j].cpu().numpy()
                out['logit' + str(j)] = logits[:, j].cpu().numpy()
            out['prediction'] = prob.argmax(1).cpu().numpy()
            out['input_max_abs_standardized'] = x.abs().max(1).values.cpu().numpy()
            out['visit_id'] = q.visit_id.to_numpy()
            out['role_id'], out['arm'], out['target'], out['group'] = r['id'], arm, r['target'], r['group']
            if arm in FROZEN_ARMS:
                keys = pd.MultiIndex.from_arrays(
                    [[r['id']]*len(q), [arm]*len(q), q.visit_id])
                previous = old.loc[keys, PROB].to_numpy()
                error = float(np.max(np.abs(previous-out[PROB].to_numpy())))
                require(error <= 1e-12, 'Frozen reference probabilities changed')
                replays.append(dict(role_id=r['id'], arm=arm, probability_max_error=error))
            geometry.append(dict(role_id=r['id'], arm=arm,
                                 max_abs_standardized=float(x.abs().max()),
                                 scale_min=float(model['scale'].min()),
                                 scale_max=float(model['scale'].max())))
            rows.append(out)
        progress('formal_post_prediction', roles=number+1, total=60, H_pre_reads=0,
                 H_labels_read=False)
    d = pd.concat(rows, ignore_index=True)
    require(len(d) == 18720 and d.visit_id.nunique() == 480 and
            not d.duplicated(['role_id', 'arm', 'visit_id']).any(),
            'Formal endpoint/query coverage changed')
    require(d.groupby(['role_id', 'arm']).size().eq(24).all() and
            d.groupby('role_id').arm.nunique().eq(13).all(), 'Incomplete formal matrix')
    artifacts = {
        'visits.parquet': d,
        'frozen-replay.parquet': pd.DataFrame(replays),
        'observation-diagnostics.parquet': pd.concat(observations, ignore_index=True),
        'input-geometry.parquet': pd.DataFrame(geometry),
    }
    files = {}
    for name, frame in artifacts.items():
        path = OUT/'predictions'/name
        save(frame, path)
        files[rel(path)] = sha(path)
    marker = dict(passed=True, rows=len(d), endpoints=780, new_endpoints=420,
                  frozen_endpoints=360, task_ids=[r['id'] for r in cfg['roles']],
                  files=files, H_pre_reads=0, H_labels_read=False,
                  unique_visits=480, global_contents=30)
    write(complete, marker)
    return marker


def _probability_columns(d):
    y = truths(d)
    pp, lp = d[PROB].to_numpy(), d[LOGPROB].to_numpy()
    require(np.isfinite(pp).all() and np.isfinite(lp).all() and
            np.max(np.abs(pp.sum(1)-1)) < 1e-12, 'Scoring probability schema')
    d = d.copy()
    d['truth'] = y
    d['CE'] = -lp[np.arange(len(d)), y]
    d['Brier'] = ((pp-np.eye(6)[y])**2).sum(1)
    d['correct'] = d.prediction.to_numpy() == y
    d['confidence'] = pp.max(1)
    d['true_probability'] = pp[np.arange(len(d)), y]
    d['is_U'] = [int(yy) in MASKS[g] for yy, g in zip(y, d.group)]
    return d


def _bootstrap(cube, contents, labels, draws=10000):
    """Shared global-content resampling, not independent deployment sampling."""
    require(draws == 10000 and len(contents) == 30, 'Frozen bootstrap scope')
    rng = np.random.default_rng(SEED)
    weights = np.zeros((draws, 30), dtype=np.float64)
    for label in LABELS:
        ix = np.array([j for j, content in enumerate(contents) if labels[content] == label])
        require(len(ix) == 5, 'Five global contents per business')
        selected = rng.choice(ix, size=(draws, 5), replace=True)
        for j in range(5):
            np.add.at(weights, (np.arange(draws), selected[:, j]), 1)
    result = []
    for start in range(0, draws, 256):
        guard()
        resampled = torch.einsum('bc,pgacij->bpgaij', tensor(weights[start:start+256]), cube)
        result.append(f1u(resampled).cpu().numpy())
    return np.concatenate(result), weights


def _comparisons(point, boot, comparisons, family=None):
    quantiles = [.05/(2*family), 1-.05/(2*family)] if family else [.025, .975]
    result = []
    for a, b in comparisons:
        ia, ib = ARMS.index(a), ARMS.index(b)
        delta = boot[:, ia]-boot[:, ib]
        lo, hi = np.quantile(delta, quantiles)
        result.append(dict(candidate=a, reference=b,
                           delta_F1_U=float(point[ia]-point[ib]),
                           lower=float(lo), upper=float(hi),
                           coverage=float(1-.05/family) if family else .95,
                           positive_increment=bool(lo > 0),
                           confirmatory=family is not None))
    return result


def _flips(d):
    rows = []
    for candidate, reference in dict.fromkeys(COMPARISONS+EXPLORATORY):
        a = d[d.arm == candidate]
        b = d[d.arm == reference]
        x = a.merge(b, on=['role_id', 'visit_id'], suffixes=('_a', '_b'),
                    validate='one_to_one')
        require(x.truth_a.equals(x.truth_b) and
                x.content_id_a.equals(x.content_id_b), 'Error flip truth mismatch')
        ff = x[['role_id', 'visit_id']].copy()
        for field in ['target', 'group', 'content_id', 'label_id', 'truth', 'is_U']:
            ff[field] = x[field + '_a']
        ff['candidate'], ff['reference'] = candidate, reference
        ff['candidate_prediction'], ff['reference_prediction'] = x.prediction_a, x.prediction_b
        ff['repaired'] = x.correct_a & ~x.correct_b
        ff['added_error'] = ~x.correct_a & x.correct_b
        ff['both_wrong'] = ~x.correct_a & ~x.correct_b
        ff['both_correct'] = x.correct_a & x.correct_b
        ff['changed'] = x.prediction_a != x.prediction_b
        for field in ['CE', 'Brier', 'confidence', 'true_probability']:
            ff[field + '_candidate'] = x[field + '_a']
            ff[field + '_reference'] = x[field + '_b']
            ff[field + '_delta'] = x[field + '_a']-x[field + '_b']
        rows.append(ff)
    joined = pd.concat(rows, ignore_index=True)
    save(joined, OUT/'scores/error-flips.parquet')
    aggregates = dict(visits=('visit_id', 'size'), repaired=('repaired', 'sum'),
                      added_error=('added_error', 'sum'), both_wrong=('both_wrong', 'sum'),
                      changed=('changed', 'sum'), mean_CE_delta=('CE_delta', 'mean'),
                      mean_Brier_delta=('Brier_delta', 'mean'))
    for name, keys in [
        ('error-flip-summary', ['candidate', 'reference', 'is_U']),
        ('error-flips-by-deployment', ['candidate', 'reference', 'target', 'is_U']),
        ('error-flips-by-business', ['candidate', 'reference', 'label_id', 'is_U']),
        ('error-flips-by-content', ['candidate', 'reference', 'target', 'group', 'content_id', 'is_U'])]:
        grouped = joined.groupby(keys, sort=True).agg(**aggregates).reset_index()
        grouped['net_repaired'] = grouped.repaired-grouped.added_error
        save(grouped, OUT/'scores'/(name+'.parquet'))


def score():
    require_barrier('outer_predictions')
    done = OUT/'scores/complete.json'
    if done.exists():
        return _verify_seal(done)
    cfg = contract()
    labels = []
    for r in cfg['roles']:
        guard()
        q = query_labels(r).copy()
        q['role_id'] = r['id']
        labels.append(q)
    label_frame = pd.concat(labels, ignore_index=True)
    require(not label_frame.duplicated(['role_id', 'visit_id']).any(),
            'Formal label identity collision')
    prediction = pd.read_parquet(OUT/'predictions/visits.parquet')
    d = prediction.merge(label_frame, on=['role_id', 'visit_id'], validate='many_to_one')
    require(len(d) == 18720 and d.target.eq(d.protocol).all(),
            'Formal prediction/label routing mismatch')
    d = _probability_columns(d)
    save(d, OUT/'scores/scored-visits.parquet')
    contents = sorted(d.content_id.unique())
    require(len(contents) == 30, 'Formal independent content count changed')
    summaries, classes, cells = [], [], []
    for proto in PROTOCOLS:
        for group in MASKS:
            for arm in ARMS:
                a = d[(d.target == proto) & (d.group == group) & (d.arm == arm)]
                require(len(a) == 120 and a.visit_id.is_unique,
                        'Pool five content folds before F1')
                yy, pred = a.truth.to_numpy(int), a.prediction.to_numpy(int)
                cm = np.bincount(6*yy+pred, minlength=36).reshape(6, 6)
                fs = f1(tensor(cm)).cpu().numpy()
                missing = MASKS[group]
                row = dict(target=proto, group=group, arm=arm,
                           F1_all=float(fs.mean()), F1_U=float(fs[missing].mean()),
                           F1_C=float(fs[[j for j in range(6) if j not in missing]].mean()),
                           accuracy=float(a.correct.mean()), CE=float(a.CE.mean()),
                           Brier=float(a.Brier.mean()))
                for subset, mask in [('U', a.is_U.to_numpy(bool)), ('C', ~a.is_U.to_numpy(bool))]:
                    aa = a[mask]
                    wrong = aa[~aa.correct]
                    row['CE_' + subset] = float(aa.CE.mean())
                    row['Brier_' + subset] = float(aa.Brier.mean())
                    row['errors_' + subset] = int((~aa.correct).sum())
                    row['max_CE_' + subset] = float(aa.CE.max())
                    row['wrong_confidence_' + subset] = float(wrong.confidence.mean()) if len(wrong) else 0.
                summaries.append(row)
                for j in range(6):
                    classes.append(dict(target=proto, group=group, arm=arm,
                                        business=LABELS[j], truth=j, F1=float(fs[j]),
                                        scope='U' if j in missing else 'C'))
                frame = pd.DataFrame(cm, columns=['pred' + str(j) for j in range(6)])
                frame.insert(0, 'truth', range(6))
                save(frame, OUT/'scores/confusion'/proto/group/(arm+'.parquet'))
                members = []
                for content in contents:
                    aa = a[a.content_id == content]
                    require(len(aa) == 4, 'Four repeats per content/deployment/mask')
                    members.append(np.bincount(6*aa.truth.to_numpy(int)+
                        aa.prediction.to_numpy(int), minlength=36).reshape(6, 6))
                cells.append(members)
    summary, class_frame = pd.DataFrame(summaries), pd.DataFrame(classes)
    numeric = [v for v in summary if v not in ['target', 'group', 'arm']]
    pooled = summary.groupby('arm', sort=False)[numeric].mean().reset_index()
    deploy = summary.groupby(['target', 'arm'], sort=False)[numeric].mean().reset_index()
    business = class_frame[class_frame.scope == 'U'].groupby(
        ['business', 'arm'], sort=False).F1.mean().reset_index()
    for name, frame in [('deployment-mask', summary), ('pooled', pooled),
                        ('deployments', deploy), ('classes', class_frame), ('business-U', business)]:
        save(frame, OUT/'scores'/(name+'.parquet'))
    worst = deploy.loc[deploy.groupby('arm').F1_U.idxmin(),
                       ['arm', 'target', 'F1_U', 'F1_C', 'CE_U', 'Brier_U']]
    save(worst, OUT/'scores/worst-deployment.parquet')
    cube = tensor(np.asarray(cells)).reshape(4, 3, len(ARMS), 30, 6, 6)
    mapping = d.groupby('content_id').label_id.first().to_dict()
    boot, weights = _bootstrap(cube, contents, mapping)
    point = f1u(cube.sum(3)[None]).cpu().numpy()[0]
    pmap = pooled.set_index('arm').F1_U
    require(max(abs(float(point[j])-float(pmap[arm])) for j, arm in enumerate(ARMS)) < 1e-12,
            'Bootstrap point does not equal registered pooled statistic')
    primary = _comparisons(point, boot, COMPARISONS, family=6)
    exploratory = _comparisons(point, boot, EXPLORATORY)
    write(OUT/'scores/primary.json', dict(
        family=6, coverage=1-.05/6, quantiles=[.05/12, 1-.05/12],
        bootstrap_contents=30, draws=10000, seed=SEED,
        cluster='shared global content, business stratified',
        statistic='pool five folds, then equal deployment and mask F1_U',
        conditional_on_fixed_models=True, external_blind_validation=False,
        comparisons=primary))
    write(OUT/'scores/exploratory.json', dict(comparisons=exploratory,
        confirmatory=False, coverage=.95, no_posthoc_main_candidate_selection=True))
    save(pd.DataFrame(boot, columns=ARMS), OUT/'scores/bootstrap-F1-U.parquet')
    save(pd.DataFrame(weights, columns=contents), OUT/'scores/bootstrap-content-weights.parquet')
    _flips(d)
    cost = []
    cand = summary[summary.arm == CANDIDATE].set_index(['target', 'group'])
    for reference in ['Z167-POS-S', 'Z167-POS-P-small', 'Z167-POS-RawPre-small']:
        baseline = summary[summary.arm == reference].set_index(['target', 'group'])
        difference = baseline.F1_C-cand.F1_C
        by = difference.groupby('target').mean().to_dict()
        cost.append(dict(candidate=CANDIDATE, reference=reference,
                         overall_C_F1_cost=float(difference.mean()), deployment_C_cost=by,
                         passed=bool(difference.mean() <= .01 and max(by.values()) <= .02)))
    write(OUT/'scores/C-cost.json', dict(primary_reference='Z167-POS-S',
        passed=cost[0]['passed'], overall_limit=.01, deployment_limit=.02,
        point_estimate_practice_screen_not_noninferiority=True, comparisons=cost))
    obs = pd.read_parquet(OUT/'predictions/observation-diagnostics.parquet')
    known = d[d.target.eq('shadowsocks') & d.group.eq('G1') & d.content_id.isin([
        'https://www.bing.com/search?q=solar+system+facts',
        'https://www.bing.com/search?q=sourdough+bread+recipe'])].merge(
            obs, on=['role_id', 'visit_id'], validate='many_to_one')
    save(known, OUT/'scores/known-zero-cases.parquet')
    # Seal all scoring files after the complete, unfiltered registered matrix.
    files = {rel(p): sha(p) for p in (OUT/'scores').rglob('*') if p.is_file()
             and p.name != 'complete.json' and '.tmp' not in p.name}
    marker = dict(passed=True, files=files, task_ids=[r['id'] for r in cfg['roles']],
                  roles=60, new_models=420, source_probes=120, endpoints=780,
                  predictions=18720, unique_visits=480, contents=30,
                  complete_six_class_evaluation=True, main_family=6,
                  H_pre_reads=0, target_U_training_reads=0,
                  activity_seconds=elapsed())
    write(done, marker)
    progress('formal_score_complete', comparisons=primary, C_cost=cost,
             external_blind_validation=False)
    return marker


def run():
    with stage('formal_prediction_score'):
        predict()
        return score()
