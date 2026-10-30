"""PSD1 role-local finite RFF selection using only certified source tasks.

Every formal role owns its two original source tasks.  RR and StrongPost use
one scope coordinate/frequency map but retain different training risks.  Old
parent-role t is explicit context, never injected into an old task object.
"""
from common import *
import capabilities
import frozen_assets
import features
import numeric

REFS = ('RR', 'S')


def _registered_parent(r):
    registry = {v['id']: v for v in contract()['roles']}
    require(r['id'] in registry and registry[r['id']] == r,
            'PSD1 source selection exact parent role')
    tasks = sorted((s for s in contract()['source_tasks'] if s['parent_role_id'] == r['id']),
                   key=lambda s: int(s['inner_index']))
    require(len(tasks) == 2 and {int(s['inner_index']) for s in tasks} == {0, 1},
            'PSD1 two source tasks per role selection')
    for s in tasks:
        capabilities.registered_source(s)
    return tasks


def _quality(d, rows):
    require(d['x'].shape == (rows, 167) and d['y'].shape == d['mass'].shape == (rows,)
            and d['x'].is_cuda and d['mass'].is_cuda
            and d['x'].dtype == d['mass'].dtype == torch.float64
            and d['y'].dtype == torch.long and bool(torch.isfinite(d['x']).all())
            and bool((d['mass'] > 0).all()) and abs(float(d['mass'].sum())-1) <= 1e-12,
            'PSD1 source reference finite original training risk')
    require(float((F.one_hot(d['y'], 6).to(d['mass'].dtype).T@d['mass']-1/6).abs().max()) <= 1e-12,
            'PSD1 source six-class risk mass unchanged')


def _content_means(frame, values):
    result = {}
    require(len(frame) == len(values) and frame.visit_token.is_unique,
            'PSD1 Post calibration exact true parents')
    for content in sorted(frame.content_id.unique()):
        group = frame[frame.content_id.eq(content)]
        means = []
        for proto in sorted(group.protocol.unique()):
            take = np.flatnonzero(frame.content_id.eq(content).to_numpy()
                                  & frame.protocol.eq(proto).to_numpy())
            require(len(take) == 4, 'PSD1 calibration content four repeats per deployment')
            means.append(values[take].mean(0))
        result[str(content)] = torch.stack(means).mean(0)
    return result


def _post_delta(s, source, cp):
    """Exact PTP Post-only fourfold policy on this task's training data.

    This replays CORAL/center algebra from permitted post packages.  It does
    not create P/G kernels, query a generator, or trust an unbound source
    prepared-cache complete file as its own new authority.
    """
    coord = frozen_assets.coordinates(); records, seen = [], []
    for fold in s['C_folds']:
        guard()
        held = set(fold['held_contents']); train = set(s['train_contents'])-held
        require(held <= set(s['C_contents']) and held.isdisjoint(fold['train_contents'])
                and held | set(fold['train_contents']) == set(s['C_contents'])
                and train.isdisjoint(s['validation_contents']),
                'PSD1 source Post fold excludes query and held contents')
        main = source[source.content_id.isin(sorted(train))].copy().reset_index(drop=True)
        ctrain = cp[cp.content_id.isin(fold['train_contents'])].copy().reset_index(drop=True)
        query = source[source.content_id.isin(sorted(held))].copy().reset_index(drop=True)
        truth = cp[cp.content_id.isin(sorted(held))].copy().reset_index(drop=True)
        fitted = coord.fit(main, ctrain)
        predicted = coord.inverse(fitted, coord.coral(fitted, tensor(query[REPCOLS]), query.protocol))
        center_p = _content_means(query, predicted)
        center_t = _content_means(truth, tensor(truth[REPCOLS]))
        require(set(center_p) == set(center_t) == held, 'PSD1 Post OOF exact held content coverage')
        labels = truth.groupby('content_id').label_id.first().to_dict()
        for content in sorted(held):
            records.append((content, LABELS.index(labels[content]), center_t[content]-center_p[content]))
        seen.extend(sorted(held))
    require(len(records) == 12 and len(set(seen)) == 12 and set(seen) == set(s['C_contents']),
            'PSD1 source C contents held once in original fourfold calibration')
    classes = sorted({label for _, label, _ in records})
    require(len(classes) == 4 and set(classes).isdisjoint(s['missing']),
            'PSD1 source Post calibration has only four permitted C classes')
    delta = torch.stack([torch.stack([value for _, lab, value in records if lab == label]).mean(0)
                         for label in classes]).mean(0)
    require(delta.shape == (167,) and bool(torch.isfinite(delta).all()), 'PSD1 finite Post-only delta')
    return delta, dict(method='Post-only original PTP fourfold content/deployment means',
        fold_count=4, held_contents=sorted(seen), class_counts={str(y): sum(l == y for _, l, _ in records)
                                                           for y in classes},
        fitted_from='source-task legal training source-post and C-post only',
        new_kernel=0, new_M8=0, source_query_consumed=False, actual_H_reads=0,
        target_U_training_numeric_reads=0)


def prepare(s, parent_t):
    """Return one shared source coordinate, RR96/S336 and real reference192."""
    guard(); parent = capabilities.registered_source(s); parent_t = float(parent_t)
    require(parent_t == float(parent['ptp_t']), 'PSD1 unchanged explicitly passed parent t')
    directory = OUT/'selection/prepared'/s['id']; marker = directory/'complete.json'
    if fs(marker).exists():
        m = sealed(marker)
        require(m['source_task_id'] == s['id'] and m['parent_role_id'] == parent['id']
                and float(m['parent_t']) == parent_t and m['query_contents'] == sorted(s['validation_contents'])
                and m['train_contents'] == sorted(s['train_contents']),
                'PSD1 source prepared cache exact semantic identity')
        return artifact(directory/'bundle.pt')
    shared = frozen_assets.training_post(s)
    require(len(shared['source']) == 144 and len(shared['cp']) == 48
            and shared['reference_x'].shape == (192, 167), 'PSD1 source shared post training cohort')
    delta, delta_audit = _post_delta(s, shared['source'], shared['cp'])
    ys = truths(shared['source']); take = np.flatnonzero(np.isin(ys, s['missing']))
    require(len(take) == 48 and len(set(ys[take])) == 2, 'PSD1 source RR two U classes/48 parents')
    rr = dict(x=torch.cat([shared['C'], shared['aux'][take] + delta/shared['scale']]),
              y=torch.cat([tensor(truths(shared['cp']), torch.long), tensor(ys[take], torch.long)]),
              mass=torch.cat([tensor(np.full(48, 1/(6*12))), tensor(np.full(48, 1/(6*24)))]))
    strong = {key: shared[key] for key in ('x', 'y', 'mass')}
    _quality(rr, 96); _quality(strong, 336)
    reference = shared['reference_x']
    basis = features.build(reference, s['id'])
    result = dict(mu=shared['mu'], scale=shared['scale'], datasets={'RR': rr, 'S': strong},
        RR=rr, S=strong, reference_x=reference, basis=basis, parent_t=parent_t,
        source_task_id=s['id'], parent_role_id=parent['id'], role_target=parent['target'],
        query_deployment=s['query_deployment'], Post_delta_raw=delta,
        preparation_audit=dict(passed=True, RR_rows=96, S_rows=336, reference_rows=192,
            train_contents=sorted(s['train_contents']), C_contents=sorted(s['C_contents']),
            query_contents=sorted(s['validation_contents']), query_fitted=False,
            one_shared_coordinate_and_bandwidth=True, Post_delta=delta_audit,
            actual_H_reads=0, target_U_training_numeric_reads=0))
    put(directory/'bundle.pt', result, source_task_id=s['id'], parent_role_id=parent['id'],
        parent_t=parent_t, RR_rows=96, S_rows=336, reference_rows=192,
        train_contents=sorted(s['train_contents']), query_contents=sorted(s['validation_contents']),
        actual_H_reads=0, target_U_training_numeric_reads=0)
    write(directory/'audit.json', result['preparation_audit'])
    seal(marker, [directory/'bundle.pt', directory/'bundle.json', directory/'audit.json'],
        source_task_id=s['id'], parent_role_id=parent['id'], parent_t=parent_t,
        train_contents=sorted(s['train_contents']), query_contents=sorted(s['validation_contents']),
        actual_H_reads=0, target_U_training_numeric_reads=0)
    return result


def _signature(data, prepared, t, seed, kappa):
    digest = hashlib.sha256()
    for key, value in [('x', data['x']), ('y', data['y']), ('mass', data['mass']),
                       ('mu', prepared['mu']), ('scale', prepared['scale'])]:
        digest.update(key.encode()); digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(json.dumps(dict(t=float(t), seed=int(seed), kappa=float(kappa),
        h2=prepared['basis']['h2'], frequency_sha256=prepared['basis']['seedmaps'][str(int(seed))]['Z_sha256']),
        sort_keys=True).encode())
    return digest.hexdigest()


def _model_path(s, ref, seed, kappa):
    suffix = str(float(kappa)).replace('.', 'p')
    return OUT/'selection/candidates'/s['id']/(ref+'-seed'+str(int(seed))+'-kappa'+suffix+'.pt')


def _candidate(s, p, ref, seed, kappa, t):
    guard(); d = p['datasets'][ref]
    x = features.map_features(d['x'], p['basis'], seed)
    signature = _signature(d, p, t, seed, kappa)
    path = _model_path(s, ref, seed, kappa)
    if fs(path).exists():
        meta = read(path.with_suffix('.json'))
        require(meta['source_task_id'] == s['id'] and meta['reference'] == ref
                and meta['seed'] == int(seed) and float(meta['kappa']) == float(kappa)
                and meta['training_fingerprint'] == signature and meta['optimizer']['accepted'],
                'PSD1 source candidate immutable cache identity')
        state = artifact(path)
        theta = torch.cat([state['weight'], state['bias'][:, None]], 1)
        _, _, log = numeric.audit(theta, x, d['y'], d['mass'], t, kappa=kappa)
        require(log['max_gradient'] <= 1e-5, 'PSD1 reused source candidate original gradient')
        return path, False
    context = dict(role_id=s['id'], source_task_id=s['id'], parent_role_id=s['parent_role_id'],
        arm=ref+'-RFF-selection', reference=ref, seed=int(seed), kappa=float(kappa),
        role_target=s['role_target'], query_deployment=s['query_deployment'])
    with measure('source_candidate_fit', **context):
        state, log = numeric.fit(x, d['y'], d['mass'], t, context, kappa=kappa)
    put(path, state, **context, t=float(t), training_fingerprint=signature, optimizer=log,
        prepared_path=rel(OUT/'selection/prepared'/s['id']/'bundle.pt'),
        prepared_sha256=sha(OUT/'selection/prepared'/s['id']/'bundle.pt'),
        training_rows=len(x), readout_dimensions=231, actual_H_reads=0,
        target_U_training_numeric_reads=0)
    return path, True


def _choose(values):
    require(set(map(float, values)) == set(map(float, KAPPAS)), 'PSD1 complete finite kappa library')
    require(all(np.isfinite(float(v)) for v in values.values()), 'PSD1 finite source selection CE')
    best = min(map(float, values.values()))
    return max(float(k) for k, value in values.items() if float(value) <= best+1e-12)


def run_role_selection(r):
    """Fit/seal 36 candidates, seal 864 predictions, then read query labels."""
    guard(); tasks = _registered_parent(r); root = OUT/'selection'/r['id']
    done = root/'complete.json'
    if fs(done).exists():
        receipt = sealed(done)
        require(receipt['role_id'] == r['id'] and receipt['models'] == 36
                and receipt['rows'] == 864 and receipt['source_task_ids'] == [s['id'] for s in tasks],
                'PSD1 sealed role selection membership/counts')
        answer = read(root/'choices.json')
        return dict(choices=answer['choices'], fits=36, new_fits=0, reused_candidates=36,
                    prediction_rows=864, source_tasks=2, complete_path=rel(done),
                    choices_path=rel(root/'choices.json'), choices_sha256=sha(root/'choices.json'))
    t = float(r['ptp_t']); models_marker = root/'models-complete.json'
    predictions_marker = root/'predictions-complete.json'
    prepared, new_fits = {}, 0
    if not fs(models_marker).exists():
        files, registry = [], []
        for s in tasks:
            prepared[s['id']] = prepare(s, t)
            pre_root = OUT/'selection/prepared'/s['id']
            files.extend([pre_root/'complete.json', pre_root/'bundle.pt', pre_root/'bundle.json', pre_root/'audit.json'])
            for ref in REFS:
                for seed in SEEDS:
                    for kappa in KAPPAS:
                        path, fitted = _candidate(s, prepared[s['id']], ref, seed, kappa, t)
                        new_fits += int(fitted); files.extend([path, path.with_suffix('.json')])
                        registry.append(dict(source_task_id=s['id'], reference=ref,
                            seed=int(seed), kappa=float(kappa), path=rel(path), sha256=sha(path)))
            progress('source_selection_candidates', role_id=r['id'], source_task_id=s['id'],
                     candidates_completed=len(registry), candidates_total=36)
        seal(models_marker, files, role_id=r['id'], source_task_ids=[s['id'] for s in tasks],
            models=36, registry=registry, parent_t=t, actual_H_reads=0,
            target_U_training_numeric_reads=0, source_query_values_consumed=False)
    model_receipt = sealed(models_marker)
    require(model_receipt['models'] == 36 and model_receipt['role_id'] == r['id'],
            'PSD1 complete role-local source candidates')
    if not fs(predictions_marker).exists():
        rows = []
        for s in tasks:
            p = prepared.get(s['id'])
            if p is None:
                p = prepare(s, t)
            query = capabilities.source_query(s, 'post', models_marker)
            x = (tensor(query[REPCOLS])-p['mu'])/p['scale']
            expanded = {int(seed): features.map_features(x, p['basis'], seed) for seed in SEEDS}
            for ref in REFS:
                for seed in SEEDS:
                    for kappa in KAPPAS:
                        state = artifact(_model_path(s, ref, seed, kappa))
                        logits = expanded[int(seed)]@state['weight'].T+state['bias']
                        require(logits.shape == (24, 6) and bool(torch.isfinite(logits).all()),
                                'PSD1 finite source post-only candidate predictions')
                        logp = logits.log_softmax(1).detach().cpu().numpy()
                        for i, visit in enumerate(query.visit_id):
                            row = dict(role_id=r['id'], source_task_id=s['id'], role_target=r['target'],
                                query_deployment=s['query_deployment'], reference=ref,
                                seed=int(seed), kappa=float(kappa), visit_id=str(visit),
                                prediction=int(logp[i].argmax()))
                            row.update({f'logp{j}': float(logp[i, j]) for j in range(6)})
                            rows.append(row)
        frame = pd.DataFrame(rows)
        require(len(frame) == 864 and not frame.duplicated(
            ['source_task_id', 'reference', 'seed', 'kappa', 'visit_id']).any(),
            'PSD1 complete unique 864 source candidate predictions')
        payload = root/'predictions.parquet'; save(frame, payload)
        seal(predictions_marker, [payload], role_id=r['id'], source_task_ids=[s['id'] for s in tasks],
            rows=864, models=36, models_complete_sha256=sha(models_marker),
            query_labels_read=False, actual_H_reads=0, target_U_training_numeric_reads=0)
    pred_receipt = sealed(predictions_marker)
    require(pred_receipt['models_complete_sha256'] == sha(models_marker),
            'PSD1 source predictions bind full candidate barrier')
    frame = pd.read_parquet(fs(root/'predictions.parquet'))
    scores = []
    for s in tasks:
        labels = capabilities.source_query(s, 'label', predictions_marker)
        current = frame[frame.source_task_id.eq(s['id'])].merge(labels, on='visit_id', validate='many_to_one')
        y = truths(current); current['true_class'] = y
        current['CE'] = -current[[f'logp{j}' for j in range(6)]].to_numpy()[np.arange(len(current)), y]
        current['is_U_actual'] = np.isin(y, s['missing'])
        require(np.array_equal(current.is_U_actual.to_numpy(), current.is_U.to_numpy(bool)),
                'PSD1 source U-mask replay from sealed labels')
        for (ref, seed, kappa), group in current.groupby(['reference', 'seed', 'kappa'], sort=True):
            u = group[group.is_U_actual]
            require(len(group) == 24 and len(u) == 8 and np.isfinite(group.CE).all(),
                    'PSD1 source candidate CE uses exactly eight legal U-query visits')
            scores.append(dict(role_id=r['id'], source_task_id=s['id'], role_target=r['target'],
                query_deployment=s['query_deployment'], reference=ref, seed=int(seed),
                kappa=float(kappa), U_CE=float(u.CE.mean()), all_CE=float(group.CE.mean()),
                U_accuracy=float(u.prediction.eq(u.true_class).mean()),
                query_rows=24, U_query_rows=8))
    score = pd.DataFrame(scores)
    require(len(score) == 36, 'PSD1 source score full two-risk/three-seed/three-kappa registry')
    pooled = score.groupby(['reference', 'kappa']).U_CE.mean()
    ref_values = {ref: {float(k): float(pooled.loc[(ref, float(k))]) for k in KAPPAS} for ref in REFS}
    joint = {float(k): .5*(ref_values['RR'][float(k)]+ref_values['S'][float(k)]) for k in KAPPAS}
    choices = dict(kappa_shared=_choose(joint), kappa_RR=_choose(ref_values['RR']),
                   kappa_S=_choose(ref_values['S']))
    answer = dict(passed=True, role_id=r['id'], choices=choices,
        source_task_ids=[s['id'] for s in tasks], scores_shared={str(k): v for k, v in joint.items()},
        scores_reference={ref: {str(k): v for k, v in values.items()} for ref, values in ref_values.items()},
        parent_t=t, seeds=list(map(int, SEEDS)), kappas=list(map(float, KAPPAS)),
        metric='two source tasks x three seeds U-query CE; shared equally averages RR and S',
        tie_tolerance=1e-12, tie_policy='larger kappa', per_seed_choice=False,
        conditional_on_historical_t=True, source_query_pre_reads=0,
        actual_H_reads=0, target_U_training_numeric_reads=0)
    save(score, root/'scores.parquet'); write(root/'choices.json', answer)
    seal(done, [models_marker, predictions_marker, root/'scores.parquet', root/'choices.json'],
        role_id=r['id'], source_task_ids=[s['id'] for s in tasks], models=36, rows=864,
        parent_t=t, choices=choices, actual_H_reads=0, target_U_training_numeric_reads=0)
    return dict(choices=choices, fits=36, new_fits=new_fits, reused_candidates=36-new_fits,
                prediction_rows=864, source_tasks=2, complete_path=rel(done),
                choices_path=rel(root/'choices.json'), choices_sha256=sha(root/'choices.json'))
