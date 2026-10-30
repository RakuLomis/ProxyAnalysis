"""Frozen legal-C transfer diagnostics; never a formal-H classifier scorer.

The caller owns filtered inputs and certified kernel generation.  All predicted
paths and conditional corrections are sealed before ``truth_loader`` is called.
P/G truths are requested separately; only content means are compared across
their independent side-local identities.  Business-out true-class margins are
explicitly NA because the held class has no legal training support.
"""
from common import *
import bias_head
import empirical_cf

VERSION = 'CMB1-C-transfer-content-business-out-v1'
BLOCKS = {'all': (0, 167), 'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}


def _relative(actual, expected, message):
    require(actual.shape == expected.shape, message + ' shape')
    err = float((actual - expected).abs().max() / expected.abs().max().clamp_min(1.))
    require(err <= 1e-10, message)
    return err


def _scope_type(scope):
    kind = scope.get('kind', scope.get('type'))
    if kind in {'content', 'content-out', 'content_out'}:
        return 'content'
    if kind in {'business', 'business-out', 'business_out'}:
        return 'business'
    raise RuntimeError('CMB1 diagnostic requires content/business-out scope')


def _metadata(pack):
    value = pack.get('metadata', pack.get('meta'))
    require(value is not None, 'Diagnostic path lacks parent metadata')
    d = value.copy() if isinstance(value, pd.DataFrame) else pd.DataFrame(value)
    if 'visit_token' not in d:
        for alias in ['parent_key', 'local_visit']:
            if alias in d:
                d = d.rename(columns={alias: 'visit_token'})
                break
    require({'content_id', 'protocol', 'visit_token'} <= set(d), 'Diagnostic parent identity schema')
    require(not d[['content_id', 'protocol', 'visit_token']].isna().any().any(),
            'Missing diagnostic parent identity')
    require(d.visit_token.is_unique, 'Diagnostic input must be one row per parent, not one per view')
    for c in ['content_id', 'protocol', 'visit_token']:
        d[c] = d[c].astype(str)
    return d.reset_index(drop=True)


def _path(pack, relation, path, r, scope):
    meta = _metadata(pack)
    require(set(meta.content_id) == set(map(str, scope['held_contents'])),
            'Diagnostic query content set differs from held scope')
    expected_protocols = {str(r['target'])} if path == 'T' else set(map(str, r['sources']))
    require(set(meta.protocol) == expected_protocols, 'Diagnostic source/target deployment capability')
    require(meta.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'Four complete side-local parents per deployment/content required')
    if path == 'R':
        raw = pack.get('raw_values', pack.get('values', pack.get('raw')))
        raw = tensor(raw)
        require(raw.shape == (len(meta), 167), 'R diagnostic raw shape')
        result = dict(metadata=meta.to_dict('records'), raw_values=raw.detach(), relation='R')
    else:
        raw = tensor(pack.get('raw_views', pack.get('features')))
        q = tensor(pack.get('q_raw', pack.get('q')))
        require(raw.shape == (len(meta), 8, 167) and q.shape == (len(meta), 3),
                'CMB1 diagnostics require complete raw M8 and q3 per parent')
        require(torch.isfinite(q).all(), 'Diagnostic finite q3')
        result = dict(metadata=meta.to_dict('records'), raw_views=raw.detach(), q_raw=q.detach(),
                      relation=relation)
    require(torch.isfinite(raw).all(), 'Diagnostic nonfinite raw generated/real representation')
    if 'provenance' in pack:
        result['provenance'] = pack['provenance']
    return result


def _group_names(meta, scope):
    if _scope_type(scope) == 'business':
        return np.asarray(['held-business'] * len(meta), dtype=object)
    return meta.content_id.astype(str).to_numpy()


def _group_average(meta, values, group_names):
    """Deployment/content/repetition-balanced average, not view row counts."""
    require(values.shape[0] == len(meta), 'Diagnostic average parent axis')
    out = {}
    for name in sorted(set(group_names)):
        positions = np.flatnonzero(group_names == name)
        selected = meta.iloc[positions]
        deployed = []
        for protocol in sorted(selected.protocol.unique()):
            contents = []
            for content in sorted(selected.content_id.unique()):
                take = positions[(selected.protocol.eq(protocol) & selected.content_id.eq(content)).to_numpy()]
                require(len(take) == 4, 'Diagnostic average four repeats')
                contents.append(values[take].mean(0))
            deployed.append(torch.stack(contents).mean(0))
        out[str(name)] = torch.stack(deployed).mean(0)
    return out


def _constant_correction(meta, parent_correction, scope):
    names = _group_names(meta, scope)
    means = _group_average(meta, parent_correction, names)
    return torch.stack([means[str(name)] for name in names]), means


def _probe_parameters(probe, coordinates):
    if probe is None:
        return None
    require(isinstance(probe, dict), 'Certified probe dictionary required')
    mu, scale = tensor(probe['mu']), tensor(probe['scale'])
    _relative(mu, tensor(coordinates['mu']), 'CMB1 probe training mean compatibility')
    _relative(scale, tensor(coordinates['scale']), 'CMB1 probe training scale compatibility')
    if 'weight' in probe:
        weight, bias = tensor(probe['weight']), tensor(probe['bias'])
    else:
        theta = tensor(probe['theta'])
        require(theta.shape == (6, 168), 'CMB1 six-class probe theta shape')
        weight, bias = theta[:, :167], theta[:, 167]
    require(weight.shape == (6, 167) and bias.shape == (6,), 'CMB1 probe score shape')
    require(torch.isfinite(weight).all() and torch.isfinite(bias).all(), 'CMB1 probe finite scores')
    return dict(mu=mu, scale=scale, weight=weight, bias=bias,
                provenance=probe.get('provenance', {}), t=float(probe.get('t', 0.)))


def load_probe(r, scope, coordinates):
    """Only the exact MGD1 content-fold probe, already in the new inventory."""
    if _scope_type(scope) == 'business':
        return None
    index = int(scope.get('fold', scope.get('index', 0)))
    found = [f for f in r['C_folds'] if int(f['index']) == index]
    require(len(found) == 1 and set(found[0]['held_contents']) == set(scope['held_contents'])
            and set(found[0]['train_contents']) == set(scope['train_contents']),
            'MGD1 probe external content scope compatibility')
    base = ROOT / 'outputs/material-gap-diagnosis-20261024/run-01/source-diagnostics' / r['id'] / ('fold-' + str(index))
    meta_path, model_path, replay_path = base / 'probe.json', base / 'probe.pt', base / 'probe-replay.json'
    for p in [meta_path, model_path, replay_path]:
        old_file(p, 'CMB1 certified MGD1 C-content-out probe')
    meta, replay = read(meta_path), read(replay_path)
    require(meta['role_id'] == r['id'] and int(meta['fold']) == index
            and not meta['full_C_delta_used'] and meta['training_rows'] == 144
            and meta['C_rows'] == 48 and meta['source_U_rows'] == 96,
            'MGD1 probe exact risk/membership contract')
    require(float(meta['t']) == float(r['ptp_t']) and float(replay['max_gradient']) <= 1e-5
            and float(replay['objective_replay_error']) < 1e-10
            and float(replay['gradient_replay_error']) < 1e-10
            and replay['held_training_reads'] == 0 and replay['target_U_reads'] == 0,
            'MGD1 probe original numerical and permission gates')
    model = artifact(model_path)
    model['t'] = float(meta['t'])
    model['provenance'] = dict(path=rel(model_path), sha256=sha(model_path),
        replay_path=rel(replay_path), full_C_delta_used=False, reused=True,
        held_contents=scope['held_contents'], train_contents=scope['train_contents'])
    return _probe_parameters(model, coordinates)


def _directory(r, scope):
    sid = str(scope['id'])
    digest = hashlib.sha256(sid.encode()).hexdigest()[:20]
    return OUT / 'diagnostics' / r['id'] / (_scope_type(scope) + '-' + digest)


def prepare_predictions(r, scope, heads, coordinates, paths, train_target_post, probe=None):
    """No held target post is accepted here, only raw paths and trained heads."""
    guard()
    root = _directory(r, scope)
    marker = root / 'predictions-complete.json'
    if marker.exists():
        sealed(marker)
        return artifact(root / 'predictions.pt'), marker
    kind = _scope_type(scope)
    require(set(scope['train_contents']).isdisjoint(scope['held_contents']), 'Diagnostic external content exclusion')
    require(set(scope['train_contents']) | set(scope['held_contents']) == set(r['C_contents']),
            'Diagnostic C scope must partition original allowed C')
    require(len(scope['train_contents']) == 12 and len(scope['held_contents']) == 4,
            'Fixed CMB1 external diagnostic 12/4 scope')
    mu, scale = tensor(coordinates['mu']), tensor(coordinates['scale'])
    require(mu.shape == scale.shape == (167,) and (scale > 0).all(), 'Diagnostic parent post coordinates')
    cp = tensor(train_target_post)
    require(cp.shape == (48, 167) and torch.isfinite(cp).all(), 'Training C48 frequency input')
    mass = torch.full((48,), 1 / 48, device=device(), dtype=torch.float64)
    frequencies = empirical_cf.fit_frequencies((cp - mu) / scale, mass)
    normalized_paths = {}
    for relation in ['P', 'G']:
        require(relation in paths and {'S', 'T'} <= set(paths[relation]), 'Both relation paths required')
        normalized_paths[relation] = {p: _path(paths[relation][p], relation, p, r, scope) for p in ['S', 'T']}
    normalized_paths['R'] = _path(paths['R'], 'R', 'R', r, scope)
    if kind == 'business':
        require(probe is None, 'Business-out diagnostic cannot import a six-class true-margin probe')
        probe_data = None
    else:
        require(probe is not None, 'Content-out diagnostic requires certified legal six-class probe')
        probe_data = _probe_parameters(probe, coordinates)
    corrections = {}
    for arm, model in heads.items():
        relation = 'P' if str(arm).startswith('P-') else 'G' if str(arm).startswith('G-') else None
        require(relation is not None, 'CMB1 correction arm relation prefix')
        entry = dict(relation=relation, parent={}, constant={}, group_shifts={})
        for path in ['S', 'T']:
            pack = normalized_paths[relation][path]
            meta = pd.DataFrame(pack['metadata'])
            adjustment = bias_head.predict(model, pack['q_raw']).detach()
            require(adjustment.shape == (len(meta), 167) and torch.isfinite(adjustment).all(),
                    'Frozen conditional head output')
            constant, means = _constant_correction(meta, adjustment, scope)
            entry['parent'][path] = adjustment
            entry['constant'][path] = constant
            entry['group_shifts'][path] = means
        corrections[str(arm)] = entry
    require(len(corrections) == 10, 'All ten correction pipelines must be predicted before scoring')
    prediction = dict(version=VERSION, role_id=r['id'], scope=scope, coordinates=dict(mu=mu, scale=scale),
        frequencies=frequencies, paths=normalized_paths, corrections=corrections, probe=probe_data,
        full_C_delta_used=False, held_target_post_consumed=False, business_true_margin='NA' if kind == 'business' else 'available')
    put(root / 'predictions.pt', prediction, role_id=r['id'], scope_id=scope['id'], held_target_post_consumed=False)
    seal(marker, [root / 'predictions.pt', root / 'predictions.json'], version=VERSION,
         role_id=r['id'], scope_id=scope['id'], arms=10, held_target_post_consumed=False,
         full_C_delta_used=False, H_reads=0, target_U_training_numeric_reads=0)
    return prediction, marker


def _truth(pack, r, scope):
    meta = _metadata(pack)
    values = tensor(pack.get('raw_values', pack.get('values', pack.get('raw'))))
    require(values.shape == (16, 167) and torch.isfinite(values).all(), 'Held C truth sixteen parents')
    require(set(meta.content_id) == set(scope['held_contents']) and set(meta.protocol) == {r['target']}
            and meta.groupby('content_id').size().eq(4).all(), 'Held C truth content/visit coverage')
    return meta, values


def _cf_errors(values, mass, truth_values, truth_mass, frequencies):
    left = empirical_cf.empirical_cf(values, mass, frequencies)
    right = empirical_cf.empirical_cf(truth_values, truth_mass, frequencies)
    real = left['real'] - right['real']
    imag = left['imag'] - right['imag']
    creal = left['centered_real'] - right['centered_real']
    cimag = left['centered_imag'] - right['centered_imag']
    return dict(CF_RMSE=float((real.square() + imag.square()).mean().sqrt()),
                centered_CF_RMSE=float((creal.square() + cimag.square()).mean().sqrt()),
                real_error=real.cpu().tolist(), imag_error=imag.cpu().tolist(),
                centered_real_error=creal.cpu().tolist(), centered_imag_error=cimag.cpu().tolist())


def score_predictions(r, scope, prediction, truth_by_relation):
    """Score only a fully sealed prediction; no head or material is changed."""
    root = _directory(r, scope)
    sealed(root / 'predictions-complete.json')
    mu, scale = prediction['coordinates']['mu'], prediction['coordinates']['scale']
    probe = prediction['probe']
    errors, vectors, margins, spectra = [], [], [], []
    truth = {relation: _truth(truth_by_relation[relation], r, scope) for relation in ['P', 'G']}
    for arm in ['P-RAW', 'G-RAW', *prediction['corrections']]:
        guard()
        relation = arm[0]
        bmeta, braw = truth[relation]
        correction = prediction['corrections'].get(arm)
        modes = ['uncorrected'] if correction is None else ['parent-conditional-diagnostic', 'group-constant-translation']
        for path in ['S', 'T']:
            base = prediction['paths'][relation][path]
            meta, raw = pd.DataFrame(base['metadata']), base['raw_views']
            group_names = _group_names(meta, scope)
            bnames = _group_names(bmeta, scope)
            for mode in modes:
                change = torch.zeros((len(meta), 167), device=device(), dtype=torch.float64) if correction is None else \
                    correction['parent' if mode == 'parent-conditional-diagnostic' else 'constant'][path]
                standardized = (raw - mu) / scale + change[:, None]
                corrected_raw = raw + change[:, None] * scale
                means = _group_average(meta, corrected_raw.mean(1), group_names)
                targets = _group_average(bmeta, braw, bnames)
                for name in sorted(means):
                    delta_raw = means[name] - targets[name]
                    delta_std = delta_raw / scale
                    key = dict(role_id=r['id'], target=r['target'], scope_id=scope['id'],
                               scope_kind=_scope_type(scope), arm=arm, path=path, mode=mode, held_group=name)
                    row = dict(key)
                    for block, (lo, hi) in BLOCKS.items():
                        for coordinate, delta in [('raw', delta_raw), ('standard', delta_std)]:
                            row[f'{coordinate}_{block}_RMSE'] = float(delta[lo:hi].square().mean().sqrt())
                            row[f'{coordinate}_{block}_L2'] = float(delta[lo:hi].norm())
                            row[f'{coordinate}_{block}_signed_mean'] = float(delta[lo:hi].mean())
                    errors.append(row)
                    vectors.append(dict(key, prediction_raw=means[name].cpu().tolist(), truth_raw=targets[name].cpu().tolist(),
                                        error_raw=delta_raw.cpu().tolist(), error_standard=delta_std.cpu().tolist()))
                    take = np.flatnonzero(group_names == name)
                    btake = np.flatnonzero(bnames == name)
                    values = standardized[take].reshape(-1, 167)
                    target_values = (braw[btake] - mu) / scale
                    mass = torch.full((len(values),), 1 / len(values), device=device(), dtype=torch.float64)
                    bmass = torch.full((len(target_values),), 1 / len(target_values), device=device(), dtype=torch.float64)
                    cf = _cf_errors(values, mass, target_values, bmass, prediction['frequencies'])
                    if mode == 'group-constant-translation':
                        audit = empirical_cf.translation_audit(((raw[take]-mu)/scale).reshape(-1,167),
                            mass, change[int(take[0])], prediction['frequencies'])
                        cf['translation_audit'] = audit
                    spectra.append(dict(key, **cf))
                    if probe is not None:
                        sub = bmeta.iloc[btake]
                        label_names = set(sub['label_id'].astype(str)) if 'label_id' in sub else set()
                        require(len(label_names) == 1 and next(iter(label_names)) in LABELS,
                                'Content-out truth has one registered business per content')
                        y = LABELS.index(next(iter(label_names)))
                        score_p = ((means[name]-probe['mu'])/probe['scale']) @ probe['weight'].T + probe['bias']
                        score_b = ((targets[name]-probe['mu'])/probe['scale']) @ probe['weight'].T + probe['bias']
                        for competitor in range(6):
                            if competitor != y:
                                mp, mb = score_p[y]-score_p[competitor], score_b[y]-score_b[competitor]
                                margins.append(dict(key, class_id=y, competitor=competitor,
                                    predicted_margin=float(mp), truth_margin=float(mb), error=float(mp-mb),
                                    true_class_margin_available=True))
                    else:
                        margins.append(dict(key, class_id=None, competitor=None, predicted_margin=None,
                            truth_margin=None, error=None, true_class_margin_available=False,
                            NA_reason='no_legitimate_training_support_for_held_class'))
    # R is a real-source-post reference; it does not receive conditional changes.
    base = prediction['paths']['R']
    meta, raw = pd.DataFrame(base['metadata']), base['raw_values']
    names = _group_names(meta, scope)
    means = _group_average(meta, raw, names)
    bmeta, braw = truth['P']
    targets = _group_average(bmeta, braw, _group_names(bmeta, scope))
    for name in sorted(means):
        delta_raw, key = means[name]-targets[name], dict(role_id=r['id'], target=r['target'],
            scope_id=scope['id'], scope_kind=_scope_type(scope), arm='R', path='R', mode='reference', held_group=name)
        row = dict(key)
        for block, (lo, hi) in BLOCKS.items():
            for coordinate, delta in [('raw', delta_raw), ('standard', delta_raw/scale)]:
                row[f'{coordinate}_{block}_RMSE'] = float(delta[lo:hi].square().mean().sqrt())
                row[f'{coordinate}_{block}_L2'] = float(delta[lo:hi].norm())
                row[f'{coordinate}_{block}_signed_mean'] = float(delta[lo:hi].mean())
        errors.append(row)
        vectors.append(dict(key, prediction_raw=means[name].cpu().tolist(), truth_raw=targets[name].cpu().tolist(),
                            error_raw=delta_raw.cpu().tolist(), error_standard=(delta_raw/scale).cpu().tolist()))
        take=np.flatnonzero(names==name)
        bnames=_group_names(bmeta,scope)
        btake=np.flatnonzero(bnames==name)
        values=(raw[take]-mu)/scale
        targets_std=(braw[btake]-mu)/scale
        mass=torch.full((len(values),),1/len(values),device=device(),dtype=torch.float64)
        bmass=torch.full((len(targets_std),),1/len(targets_std),device=device(),dtype=torch.float64)
        spectra.append(dict(key,**_cf_errors(values,mass,targets_std,bmass,prediction['frequencies'])))
        if probe is not None:
            label_names=set(bmeta.iloc[btake]['label_id'].astype(str)) if 'label_id' in bmeta else set()
            require(len(label_names)==1 and next(iter(label_names)) in LABELS,'R reference content true label')
            y=LABELS.index(next(iter(label_names)))
            ps=((means[name]-probe['mu'])/probe['scale'])@probe['weight'].T+probe['bias']
            bs=((targets[name]-probe['mu'])/probe['scale'])@probe['weight'].T+probe['bias']
            for competitor in range(6):
                if competitor!=y:
                    mp,mb=ps[y]-ps[competitor],bs[y]-bs[competitor]
                    margins.append(dict(key,class_id=y,competitor=competitor,predicted_margin=float(mp),
                        truth_margin=float(mb),error=float(mp-mb),true_class_margin_available=True))
        else:
            margins.append(dict(key,class_id=None,competitor=None,predicted_margin=None,truth_margin=None,error=None,
                true_class_margin_available=False,NA_reason='no_legitimate_training_support_for_held_class'))
    return pd.DataFrame(errors), pd.DataFrame(vectors), pd.DataFrame(margins), pd.DataFrame(spectra)


def run_scope(r, scope, heads, coordinates, paths, train_target_post, truth_loader, probe=None):
    started = time.perf_counter()
    root = _directory(r, scope)
    complete = root / 'complete.json'
    if complete.exists():
        sealed(complete)
        return read(root / 'summary.json')
    prediction, barrier = prepare_predictions(r, scope, heads, coordinates, paths, train_target_post, probe)
    sealed(barrier)
    # Distinct calls/capabilities; no attempt to align P and G side-local visits.
    truths_by_relation = {kind: truth_loader(barrier, kind=kind) for kind in ['P', 'G']}
    errors, vectors, margins, spectra = score_predictions(r, scope, prediction, truths_by_relation)
    files = [barrier, root/'predictions.pt', root/'predictions.json']
    for name, frame in [('errors',errors),('error-vectors',vectors),('margins',margins),('finite-cf',spectra)]:
        path = root / (name+'.parquet')
        save(frame, path)
        files.append(path)
    summary = dict(passed=True, version=VERSION, role_id=r['id'], scope_id=scope['id'],
        scope_kind=_scope_type(scope), target=r['target'], heads=10, error_rows=len(errors),
        margin_rows=len(margins), finite_cf_rows=len(spectra), seconds=time.perf_counter()-started,
        H_pre_reads=0, H_post_reads=0, target_U_training_numeric_reads=0, full_C_delta_used=False,
        true_class_margin_available=_scope_type(scope)=='content',
        true_class_margin_NA_reason='no_legitimate_training_support_for_held_class' if _scope_type(scope)=='business' else None,
        reference_scope='legal-C-only; not actual U or H classification')
    write(root/'summary.json',summary)
    files.append(root/'summary.json')
    seal(complete,files,version=VERSION,role_id=r['id'],scope_id=scope['id'],heads=10,rows=len(errors),
         H_reads=0,target_U_training_numeric_reads=0)
    return summary
