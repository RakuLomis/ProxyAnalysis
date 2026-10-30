"""PCGR1 post-only prediction barrier and fixed-model content-cluster scoring.

No function in this module accepts pre features.  The two producer barriers are
validated before opening either H-post numeric columns or H-label columns.
"""
from common import *

PRIMARY_REFERENCE = ['S', 'Iso-Reg', 'PostRep-Reg', 'Group-Cov-Reg', 'Pair-M2-Reg']
SECONDARY_REFERENCE = ['S', 'Iso-Reg', 'PostRep-Reg', 'Group-M2-Reg']
PROB_COLS = [f'p{i}' for i in range(6)]
LOGP_COLS = [f'logp{i}' for i in range(6)]
LOGIT_COLS = [f'logit{i}' for i in range(6)]
SEED = 20261024
DRAWS = 10000
_BARRIER_CACHE = {}


def _old(path, purpose):
    """Use only the new immutable contract's certified historical inventory."""
    import common as co
    path = Path(path)
    if hasattr(co, 'certified_old'):
        return co.certified_old(path, purpose)
    key = path.resolve().relative_to(ROOT.resolve()).as_posix()
    c = contract()
    require(key in c['fixed'], 'Historical path absent from certified inventory: ' + key)
    checked(path, c['fixed'][key], purpose)
    return path


def _audit(path, purpose, role_id, columns, rows):
    import common as co
    entry = dict(path=str(Path(path).resolve().relative_to(ROOT.resolve())).replace('\\', '/'),
                 purpose=purpose, role_id=role_id, columns=list(columns), rows=int(rows))
    if hasattr(co, 'audit_read'):
        try:
            co.audit_read(path, purpose, role_id=role_id, columns=columns, rows=rows)
            return
        except TypeError:
            pass
    co.READS.append(entry)


def _seal(path, expected_count=None):
    """Independently rehash a complete global seal, not merely its existence."""
    path = Path(path)
    require(path.exists(), 'Global barrier not sealed: ' + str(path))
    digest = sha(path)
    cache_key = (str(path.resolve()), digest)
    cached = _BARRIER_CACHE.get(cache_key)
    if cached is not None:
        if expected_count is not None:
            require(cached.get('endpoints', cached.get('logical_endpoints', cached.get('rows'))) == expected_count,
                    'Cached global barrier count mismatch')
        return cached
    s = read(path)
    require(s.get('passed', True) is True, 'Global barrier did not pass')
    if expected_count is not None:
        n = s.get('endpoints', s.get('logical_endpoints', s.get('rows')))
        require(n == expected_count, 'Global barrier endpoint/row count mismatch')
    files = s.get('files', {})
    require(isinstance(files, dict) and len(files) > 0, 'Global barrier missing file hashes')
    for key, val in files.items():
        p = Path(key)
        if not p.is_absolute():
            p = ROOT / key
        digest = val['sha256'] if isinstance(val, dict) else val
        checked(p, digest, 'independent-global-barrier')
    _BARRIER_CACHE[cache_key] = s
    return s


def _roles():
    roles = contract()['roles']
    require(len(roles) == 60 and len({r['id'] for r in roles}) == 60, 'Formal 60-role inventory')
    return roles


def _historical_package(r, kind):
    if kind == 'H-post':
        _seal(OUT / 'models/complete.json', 420)
        allowed = ['visit_id', *REPCOLS]
    elif kind == 'H-label':
        _seal(OUT / 'predictions/complete.json', 10080)
        allowed = ['content_id', 'label_id', 'visit_id']
    else:
        raise RuntimeError('No other historical query package capability')
    p = PQ2 / 'packages' / r['id'] / (kind + '.parquet')
    side = p.with_suffix('.package.json')
    _old(side, kind + '-sidecar-after-barrier')
    info = read(side)
    require(info['role_id'] == r['id'] and info['kind'] == kind and info['rows'] == 24,
            'Historical H package identity/count')
    require(set(allowed).issubset(info['columns']), 'H capability column mismatch')
    _old(p, kind + '-after-barrier')
    require(sha(p) == info['sha256'], 'H sidecar hash mismatch')
    d = pd.read_parquet(p, columns=allowed)
    _audit(p, kind + '-projected-columns', r['id'], allowed, len(d))
    require(len(d) == 24 and d.visit_id.is_unique, '24 distinct H visits per role')
    return d


def _prediction_frame(model, q):
    raw = tensor(q[REPCOLS])
    require(raw.shape == (24, 167), 'H-post-only feature schema')
    with torch.no_grad():
        z = ((raw - model['mu']) / model['scale']) @ model['weight'].T + model['bias']
        lp, p = z.log_softmax(1), z.softmax(1)
    require(torch.isfinite(z).all() and torch.isfinite(lp).all() and torch.isfinite(p).all(),
            'Nonfinite sealed-model prediction')
    out = pd.DataFrame(p.cpu().numpy(), columns=PROB_COLS)
    out[LOGP_COLS] = lp.cpu().numpy()
    out[LOGIT_COLS] = z.cpu().numpy()
    out['prediction'] = p.argmax(1).cpu().numpy()
    out['visit_id'] = q.visit_id.to_numpy()
    return out


def _same_model(a, b):
    return all(torch.equal(a[k], b[k]) for k in ['mu', 'scale', 'weight', 'bias'])


def predict():
    """All 420 endpoints -> 10,080 post-only logical predictions -> seal."""
    from reuse import load_endpoint
    with stage('P3_post_only_prediction'):
        seal = _seal(OUT / 'models/complete.json', 420)
        roles = _roles()
        require(set(seal.get('task_ids', [])) == {r['id'] for r in roles}, 'Model role seal incomplete')
        oldpath = _old(PQ2 / 'predictions/visits.parquet', 'historical-S-predictions-after-models')
        # Projection is explicit: no content, label, pre or target-U train fields.
        oldcols = ['role_id', 'visit_id', 'arm', 'prediction', *PROB_COLS, *LOGP_COLS, *LOGIT_COLS]
        old = pd.read_parquet(oldpath, columns=oldcols,
                              filters=[('arm', '=', 'Z167-POS-S')])
        _audit(oldpath, 'historical-S-output-replay', 'all', oldcols, len(old))
        rows, aliases = [], []
        for r in roles:
            guard()
            q = _historical_package(r, 'H-post')
            s = load_endpoint(r, 'S')
            hist = old[old.role_id == r['id']].set_index('visit_id').loc[q.visit_id].reset_index()
            replay = _prediction_frame(s, q)
            err = float(np.max(np.abs(hist[PROB_COLS].to_numpy() - replay[PROB_COLS].to_numpy())))
            require(err <= 1e-12, 'Historical S prediction replay mismatch')
            for arm in ARMS:
                model = s if arm == 'S' else load_endpoint(r, arm)
                alias = _same_model(model, s)
                if alias:
                    out = hist.drop(columns=['role_id', 'arm']).copy()
                    require(np.array_equal(out[PROB_COLS].to_numpy(), hist[PROB_COLS].to_numpy()),
                            'Exact S alias copy')
                    aliases.append(dict(role_id=r['id'], arm=arm, source='Z167-POS-S', exact=True))
                else:
                    out = _prediction_frame(model, q)
                out['role_id'], out['arm'] = r['id'], arm
                out['target'], out['group'] = r['target'], r['group']
                rows.append(out)
            progress('P3_predict_role', role_id=r['id'], completed=len(rows) // 7, roles=60)
        d = pd.concat(rows, ignore_index=True)
        require(len(d) == 10080 and d.visit_id.nunique() == 480, 'Full H prediction coverage')
        require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'Duplicate prediction endpoints')
        for arm in ARMS:
            a = d[d.arm == arm]
            require(len(a) == 1440 and a.visit_id.nunique() == 480, 'Per-arm prediction coverage')
        p = OUT / 'predictions/visits.parquet'
        save(d, p)
        write(OUT / 'predictions/exact-alias-replay.json', dict(passed=True, aliases=aliases))
        files = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p)}
        aliaspath = OUT / 'predictions/exact-alias-replay.json'
        files[str(aliaspath.relative_to(ROOT)).replace('\\', '/')] = sha(aliaspath)
        write(OUT / 'predictions/complete.json', dict(passed=True, rows=len(d), endpoints=len(d),
              logical_arms=7, roles=60, visits=480, H_pre_reads=0, H_labels_read=False, files=files))


def f1(cm):
    diag = torch.diagonal(cm, dim1=-2, dim2=-1)
    den = cm.sum(-1) + cm.sum(-2)
    return torch.where(den > 0, 2 * diag / den, torch.zeros_like(den))


def f1u(cms):
    # cms: draw x deployment x mask x arm x true_class x predicted_class.
    fs = f1(cms)
    return torch.stack([fs[:, :, g, :, MASKS[m]].mean(-1)
                        for g, m in enumerate(MASKS)], 2).mean((1, 2))


def _confusion(y, p):
    return np.bincount(6 * np.asarray(y, int) + np.asarray(p, int), minlength=36).reshape(6, 6)


def _metrics(a, classes):
    y, pred = truths(a), a.prediction.to_numpy(int)
    cm = _confusion(y, pred)
    fs = f1(tensor(cm)).cpu().numpy()
    p, lp = a[PROB_COLS].to_numpy(), a[LOGP_COLS].to_numpy()
    chosen = np.isin(y, classes)
    require(chosen.any(), 'Empty risk subgroup')
    return dict(F1=float(fs[classes].mean()), accuracy=float((pred[chosen] == y[chosen]).mean()),
                CE=float(-lp[np.arange(len(a)), y][chosen].mean()),
                Brier=float(((p - np.eye(6)[y]) ** 2).sum(1)[chosen].mean())), cm, fs


def build_statistics(d):
    """Pure frozen-prediction statistics; never opens any training or H input."""
    require(len(d) == 10080 and d.visit_id.nunique() == 480, 'Scoring coverage')
    require(set(d.arm) == set(ARMS), 'Scoring arm inventory')
    contents = sorted(d.content_id.unique())
    require(len(contents) == 30, 'Thirty global content clusters')
    summaries, classes, confusion_rows, cells = [], [], [], []
    for proto in PROTOCOLS:
        for group in MASKS:
            for arm in ARMS:
                a = d[(d.target == proto) & (d.group == group) & (d.arm == arm)]
                require(len(a) == 120 and a.visit_id.is_unique, 'Five-fold pooled cohort')
                u = MASKS[group]
                ci = [j for j in range(6) if j not in u]
                allm, cm, fs = _metrics(a, list(range(6)))
                um, _, _ = _metrics(a, u)
                cmtr, _, _ = _metrics(a, ci)
                rec = dict(target=proto, group=group, arm=arm)
                for key, val in allm.items(): rec[key + '_all' if key == 'F1' else key] = val
                for key, val in um.items(): rec[key + '_U'] = val
                for key, val in cmtr.items(): rec[key + '_C'] = val
                summaries.append(rec)
                for j in range(6):
                    classes.append(dict(target=proto, group=group, arm=arm, label_id=LABELS[j], F1=float(fs[j])))
                    for k in range(6):
                        confusion_rows.append(dict(target=proto, group=group, arm=arm,
                                                   true_label=j, predicted_label=k, count=int(cm[j, k])))
                member = []
                for content in contents:
                    aa = a[a.content_id == content]
                    require(len(aa) == 4, 'Four visits per deployment/content')
                    member.append(_confusion(truths(aa), aa.prediction))
                cells.append(member)
    summary = pd.DataFrame(summaries)
    pooled = summary.groupby('arm', sort=False).mean(numeric_only=True).reset_index()
    deployment = summary.groupby(['target', 'arm'], sort=False).mean(numeric_only=True).reset_index()
    worst = deployment.groupby('arm').F1_U.min()
    pooled['worst_deployment_F1_U'] = pooled.arm.map(worst)
    cube = tensor(np.asarray(cells)).reshape(4, 3, len(ARMS), 30, 6, 6)
    mapping = d.groupby('content_id').label_id.agg(lambda x: x.iloc[0])
    require(d.groupby('content_id').label_id.nunique().eq(1).all(), 'Content label consistency')
    rng = np.random.default_rng(SEED)
    mult = np.zeros((DRAWS, 30), dtype=np.int64)
    for label in LABELS:
        ix = np.array([j for j, content in enumerate(contents) if mapping[content] == label])
        require(len(ix) == 5, 'Five global contents per business')
        draws = rng.choice(ix, size=(DRAWS, 5), replace=True)
        for j in range(5): np.add.at(mult, (np.arange(DRAWS), draws[:, j]), 1)
    boots = []
    for start in range(0, DRAWS, 256):
        guard()
        boots.append(f1u(torch.einsum('bc,pgacij->bpgaij', tensor(mult[start:start + 256]), cube)).cpu().numpy())
    boot = np.concatenate(boots)
    point = f1u(cube.sum(3)[None]).cpu().numpy()[0]
    require(np.allclose(point, pooled.set_index('arm').loc[ARMS, 'F1_U'], atol=1e-14), 'Point bootstrap estimand replay')
    def family(candidate, refs, alpha):
        out = []
        for reference in refs:
            ia, ib = ARMS.index(candidate), ARMS.index(reference)
            lo, hi = np.quantile(boot[:, ia] - boot[:, ib], [alpha / 2, 1 - alpha / 2])
            out.append(dict(candidate=candidate, reference=reference, delta_F1_U=float(point[ia] - point[ib]),
                            CI_low=float(lo), CI_high=float(hi), positive_increment=bool(lo > 0),
                            negative_increment=bool(hi < 0)))
        return dict(candidate=candidate, family=len(refs), coverage=1 - alpha,
                    draws=DRAWS, seed=SEED, global_contents=30,
                    conditional_on_fixed_models=True, comparisons=out)
    primary = family('Pair-Cov-Reg', PRIMARY_REFERENCE, .01)
    secondary = family('Pair-M2-Reg', SECONDARY_REFERENCE, .0125)
    pairs = [('Pair-Cov-Reg', b) for b in PRIMARY_REFERENCE] + [('Pair-M2-Reg', b) for b in SECONDARY_REFERENCE]
    flips = []
    for candidate, reference in pairs:
        a = d[d.arm == candidate].merge(d[d.arm == reference], on=['role_id', 'visit_id'],
                                       suffixes=('_a', '_b'), validate='one_to_one')
        y = a.label_id_a.map(dict(zip(LABELS, range(6)))).to_numpy(int)
        ac, bc = a.prediction_a.to_numpy() == y, a.prediction_b.to_numpy() == y
        ff = pd.DataFrame(dict(role_id=a.role_id, visit_id=a.visit_id, content_id=a.content_id_a,
                              target=a.target_a, group=a.group_a, label_id=a.label_id_a,
                              candidate=candidate, reference=reference, repaired=ac & ~bc,
                              added_error=~ac & bc, changed=a.prediction_a != a.prediction_b,
                              candidate_correct=ac, reference_correct=bc))
        ff['is_U'] = [int(k) in MASKS[g] for k, g in zip(y, ff.group)]
        ff['candidate_confidence'] = a[[c + '_a' for c in PROB_COLS]].max(axis=1)
        ff['reference_confidence'] = a[[c + '_b' for c in PROB_COLS]].max(axis=1)
        flips.append(ff)
    flips = pd.concat(flips, ignore_index=True)
    baseline = summary[summary.arm == 'S'].set_index(['target', 'group'])
    costs = []
    for arm in ARMS:
        sub = summary[summary.arm == arm].set_index(['target', 'group'])
        c = baseline.F1_C - sub.F1_C
        by = c.groupby('target').mean().to_dict()
        costs.append(dict(arm=arm, overall_C_F1_cost=float(c.mean()), deployment_C_cost=by,
                          passed=bool(c.mean() <= .01 and max(by.values()) <= .02)))
    return dict(summary=summary, pooled=pooled, deployment=deployment, classes=pd.DataFrame(classes),
                confusion=pd.DataFrame(confusion_rows), flips=flips, primary=primary,
                secondary=secondary, costs=costs, bootstrap=boot, multiplicities=mult,
                content_order=contents, arm_order=ARMS)


def score():
    with stage('P4_fixed_model_scoring'):
        _seal(OUT / 'predictions/complete.json', 10080)
        pp = OUT / 'predictions/visits.parquet'
        d = pd.read_parquet(pp)
        labels = []
        for r in _roles():
            q = _historical_package(r, 'H-label')
            q['role_id'] = r['id']
            labels.append(q)
        d = d.merge(pd.concat(labels), on=['role_id', 'visit_id'], validate='many_to_one')
        require(not d[['content_id', 'label_id']].isna().any().any(), 'Every sealed prediction has a label')
        save(d, OUT / 'scores/scored-visits.parquet')
        stats = build_statistics(d)
        for key, name in [('summary', 'deployment-mask'), ('pooled', 'pooled'),
                          ('deployment', 'deployment'), ('classes', 'classes'),
                          ('confusion', 'confusion'), ('flips', 'error-flips')]:
            save(stats[key], OUT / 'scores' / (name + '.parquet'))
        write(OUT / 'scores/primary.json', stats['primary'])
        write(OUT / 'scores/secondary.json', stats['secondary'])
        write(OUT / 'scores/C-cost.json', dict(reference='S', overall_limit=.01, deployment_limit=.02, arms=stats['costs']))
        bootpath = OUT / 'scores/bootstrap.pt'
        payload = dict(F1_U=tensor(stats['bootstrap']), multiplicities=tensor(stats['multiplicities']),
                       contents=stats['content_order'], arms=stats['arm_order'], seed=SEED, draws=DRAWS)
        if bootpath.exists():
            oldboot = artifact(bootpath)
            require(set(oldboot) == set(payload), 'Interrupted bootstrap payload schema differs')
            require(oldboot['seed'] == SEED and oldboot['draws'] == DRAWS,
                    'Interrupted bootstrap seed/draw policy differs')
            require(oldboot['contents'] == payload['contents'] and oldboot['arms'] == payload['arms'],
                    'Interrupted bootstrap content/arm order differs')
            require(tuple(oldboot['F1_U'].shape) == (DRAWS, len(ARMS)) and
                    tuple(oldboot['multiplicities'].shape) == (DRAWS, 30),
                    'Interrupted bootstrap dimensions differ')
            require(torch.equal(oldboot['F1_U'], payload['F1_U']) and
                    torch.equal(oldboot['multiplicities'], payload['multiplicities']),
                    'Interrupted bootstrap replay is not identical')
            write(OUT / 'scores/bootstrap-reuse.json', dict(passed=True, reused=True,
                  source_sha256=sha(bootpath), seed=SEED, draws=DRAWS, no_overwrite=True,
                  reason='compatible sealed partial-stage bootstrap independently replayed'))
        else:
            put(bootpath, payload, purpose='fixed-content-shared-bootstrap', seed=SEED, draws=DRAWS)
        files = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p)
                 for p in sorted((OUT / 'scores').glob('*')) if p.is_file() and p.name != 'complete.json'}
        write(OUT / 'scores/complete.json', dict(passed=True, rows=len(d), contents=30, visits=480,
              primary_comparisons=5, secondary_comparisons=4, files=files,
              no_H_pre=True, no_target_U_training=True))


def run():
    if not (OUT / 'predictions/complete.json').exists(): predict()
    if not (OUT / 'scores/complete.json').exists(): score()
