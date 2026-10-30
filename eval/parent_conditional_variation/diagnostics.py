"""PCV1 frozen legal-C parent diagnostics with a prediction-before-truth barrier.

Only P/T has a true same-parent target.  S and R comparisons are explicitly
group/distribution comparisons and never fabricate a parent correspondence.
No fit, kernel generation, physical decoding, H access, or new probe lives here.
"""
from common import *
import frozen_adapter

VERSION = 'PCV1-frozen-parent-centered-C-diagnostic-v1'
BLOCKS = {'all': (0, 167), 'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}
ZERO = 'ZERO'


def _scope_type(scope):
    kind = scope.get('kind', scope.get('type'))
    require(kind in {'content', 'business'}, 'PCV1 diagnostic requires external content/business scope')
    return kind


def _directory(r, scope):
    digest = hashlib.sha256(str(scope['id']).encode()).hexdigest()[:20]
    return OUT / 'diagnostics' / r['id'] / (_scope_type(scope) + '-' + digest)


def _registered_scope(r, scope):
    registered = {row['id']: row for row in contract()['roles']}
    require(r['id'] in registered and r == registered[r['id']], 'PCV1 caller modified registered role permissions')
    require(scope.get('role_id') == r['id'], 'PCV1 diagnostic role ownership')
    require(scope in role_scopes(r), 'PCV1 diagnostic scope must exactly match registered DAG')
    require(len(scope['held_contents']) == 4 and len(scope['train_contents']) == 12
            and set(scope['train_contents']).isdisjoint(scope['held_contents'])
            and set(scope['train_contents']) | set(scope['held_contents']) == set(r['C_contents']),
            'PCV1 diagnostic exact external C12/C4 scope')


def _metadata(value, *, paired=False):
    meta = value.copy() if isinstance(value, pd.DataFrame) else pd.DataFrame(value)
    # CMB1 transfer_diagnostics._metadata explicitly renamed local_visit to
    # visit_token when no visit_token existed.  This is a schema migration, not
    # a row-number or repeated-visit matching heuristic.
    if 'local_visit' not in meta and 'visit_token' in meta:
        meta['local_visit'] = meta['visit_token']
    require({'local_visit', 'content_id', 'protocol'} <= set(meta), 'PCV1 diagnostic parent metadata')
    for column in ['local_visit', 'content_id', 'protocol']:
        require(meta[column].notna().all(), 'PCV1 missing parent identity ' + column)
        meta[column] = meta[column].astype(str)
    require(meta.local_visit.is_unique, 'PCV1 one row per side-local parent required')
    if paired:
        require(len(meta) == 16, 'PCV1 P/T diagnostic requires sixteen distinct parents')
    return meta.reset_index(drop=True)


def _groups(meta, scope):
    if _scope_type(scope) == 'business':
        return np.asarray(['held-business'] * len(meta), dtype=object)
    return meta.content_id.astype(str).to_numpy()


def _group_indices(names):
    return [(str(name), np.flatnonzero(names == name)) for name in sorted(set(names.tolist()))]


def _weights(values, mass=None):
    require(values.ndim >= 2 and len(values) > 0, 'PCV1 diagnostic nonempty parent axis')
    if mass is None:
        w = values.new_ones(len(values))
    else:
        w = torch.as_tensor(mass, device=values.device, dtype=torch.float64)
    require(w.shape == (len(values),) and bool(torch.isfinite(w).all()) and bool((w > 0).all()),
            'PCV1 positive finite parent mass')
    return w / w.sum()


def centered(values, mass=None):
    """A single held group's own normalized mass; never normalize across groups."""
    w = _weights(values, mass)
    require(values.ndim == 2 and bool(torch.isfinite(values).all()), 'PCV1 finite parent vectors')
    mean = w @ values
    return values - mean, mean, w


def parent_metrics(error, correction, scale, mass=None):
    """First form every parent's vector residual, then average squared errors.

    ``error`` is (true same-parent post - uncorrected M8 parent mean)/scale.
    Each call represents exactly one held group (four or sixteen parents).
    Delta is corrected minus uncorrected MSE; negative is better.
    """
    require(error.shape == correction.shape and error.ndim == 2 and error.shape[1] == 167,
            'PCV1 centered parent error/correction dimensions')
    require(scale.shape == (167,) and bool(torch.isfinite(scale).all()) and bool((scale > 0).all()),
            'PCV1 positive original output scale')
    e, mean_e, w = centered(error, mass)
    d, mean_d, _ = centered(correction, w)
    require(float(mean_d.abs().max() / correction.abs().max().clamp_min(1.)) <= 1e-10,
            'PCV1 scored correction must already be group-centered')
    residual = e - d
    result = dict(parents=len(error), weight_sum=float(w.sum()), delta_MSE_direction='corrected-minus-baseline; negative-is-better')
    for coordinate, factors in [('standard', torch.ones_like(scale)), ('raw', scale)]:
        before, after = e * factors, residual * factors
        for block, (lo, hi) in BLOCKS.items():
            b = (before[:, lo:hi].square().mean(1) * w).sum()
            a = (after[:, lo:hi].square().mean(1) * w).sum()
            prefix = coordinate + '_' + block
            result[prefix + '_baseline_MSE'] = float(b)
            result[prefix + '_corrected_MSE'] = float(a)
            result[prefix + '_baseline_RMSE'] = float(b.sqrt())
            result[prefix + '_RMSE_parent_centered'] = float(a.sqrt())
            result[prefix + '_delta_MSE'] = float(a - b)
    return result, dict(error_centered=e, correction=d, residual=residual, mean_error=mean_e, mass=w)


def _normalize_path(pack, r, scope, path):
    meta = _metadata(pack['metadata'], paired=path == 'T')
    require(set(meta.content_id) == set(map(str, scope['held_contents'])), 'PCV1 held query contents')
    expected = {str(r['target'])} if path == 'T' else set(map(str, r['sources']))
    require(set(meta.protocol) == expected and meta.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'PCV1 diagnostic deployment/content/four-repeat coverage')
    raw, q = tensor(pack['raw_views']), tensor(pack['q_raw'])
    require(raw.shape == (len(meta), 8, 167) and q.shape == (len(meta), 3)
            and bool(torch.isfinite(raw).all()) and bool(torch.isfinite(q).all()),
            'PCV1 authenticated raw M8/q3 dimensions')
    return dict(metadata=meta.to_dict('records'), raw_views=raw, q_raw=q)


def _asset(r, scope):
    return contract()['diagnostic_assets'][r['id']][scope['id']]


def _old_predictions(r, scope):
    asset = _asset(r, scope)
    required = ['complete_path', 'prediction_path', 'prediction_metadata', 'prediction_complete_path', 'summary_path']
    for field in required:
        old_file(ROOT / asset[field], 'PCV1 frozen CMB diagnostic ' + field)
    complete = sealed(ROOT / asset['complete_path'])
    barrier = sealed(ROOT / asset['prediction_complete_path'])
    summary = read(ROOT / asset['summary_path'])
    for receipt in [complete, barrier, summary]:
        require(receipt.get('role_id') == r['id'] and receipt.get('scope_id') == scope['id'],
                'PCV1 frozen CMB diagnostic ownership')
    require(summary.get('passed') is True and barrier.get('held_target_post_consumed') is False
            and barrier.get('full_C_delta_used') is False,
            'PCV1 frozen diagnostic producer prediction-before-truth receipt')
    old = artifact(ROOT / asset['prediction_path'])
    require(old['role_id'] == r['id'] and old['scope'] == scope
            and old.get('held_target_post_consumed') is False and old.get('full_C_delta_used') is False,
            'PCV1 frozen diagnostic prediction contract')
    return old, asset


def prepare_predictions(r, scope, heads=None):
    """Reuse old raw P paths and five heads; seal every centered prediction first."""
    guard()
    _registered_scope(r, scope)
    root = _directory(r, scope)
    marker = root / 'predictions-complete.json'
    if marker.exists():
        receipt = sealed(marker)
        require(receipt.get('role_id') == r['id'] and receipt.get('scope_id') == scope['id'],
                'PCV1 reused prediction ownership')
        return artifact(root / 'predictions.pt'), marker
    old, asset = _old_predictions(r, scope)
    heads = frozen_adapter.load_heads(r, scope) if heads is None else heads
    require(set(heads) == set(HEAD_NAMES.values()), 'PCV1 exactly five registered P/PGT frozen heads')
    mu, scale = tensor(old['coordinates']['mu']), tensor(old['coordinates']['scale'])
    require(mu.shape == scale.shape == (167,) and bool(torch.isfinite(mu).all())
            and bool(torch.isfinite(scale).all()) and bool((scale > 0).all()),
            'PCV1 original scope post coordinates')
    paths = {p: _normalize_path(old['paths']['P'][p], r, scope, p) for p in ['T', 'S']}
    frequencies = old['frequencies']
    omega = tensor(frequencies['omega'])
    require(frequencies.get('seed') == 20261026 and frequencies.get('training_rows') == 48
            and frequencies.get('random_namespace') == 'CF-output' and omega.shape == (24, 167)
            and bool(torch.isfinite(omega).all()), 'PCV1 frozen C-only scope frequencies')
    corrections, branch_rows = {}, []
    api = frozen_adapter.adapter()
    for head_name, model in heads.items():
        arm = next(k for k, v in HEAD_NAMES.items() if v == head_name)
        corrections[arm] = {}
        for path, pack in paths.items():
            guard()
            meta, q = pd.DataFrame(pack['metadata']), pack['q_raw']
            g = api.predict(model, q).detach()
            psi = api.transform(model['basis'], q)
            require(g.shape == (len(meta), 167), 'PCV1 diagnostic frozen head output shape')
            delta, linear, nonlinear = torch.zeros_like(g), torch.zeros_like(g), torch.zeros_like(g)
            group_log = {}
            for name, ix in _group_indices(_groups(meta, scope)):
                cg, mean_g, w = centered(g[ix])
                cp, _, _ = centered(psi[ix])
                d = cp @ model['theta']
                relative(d, cg, 'PCV1 centered-basis versus centered frozen prediction')
                relative(w @ d, d.new_zeros(167), 'PCV1 group-centered correction')
                split = min(3, psi.shape[1])
                dl = cp[:, :split] @ model['theta'][:split]
                dn = cp[:, split:] @ model['theta'][split:]
                relative(dl + dn, d, 'PCV1 own-model centered branch decomposition')
                delta[ix], linear[ix], nonlinear[ix] = d, dl, dn
                group_log[name] = dict(mean_g=mean_g, mass=w, parents=len(ix))
                branch_rows.append(dict(arm=arm, path=path, held_group=name, parents=len(ix),
                    linear_squared_norm=float((w[:, None] * dl.square()).sum()),
                    nonlinear_squared_norm=float((w[:, None] * dn.square()).sum()),
                    twice_cross_term=float(2 * (w[:, None] * dl * dn).sum()),
                    total_squared_norm=float((w[:, None] * d.square()).sum()),
                    interpretation='internal model blocks; not model minus separately fitted LIN'))
            require(bool(torch.isfinite(delta).all()), 'PCV1 finite centered predictions')
            corrections[arm][path] = dict(g=g, d=delta, linear=linear, nonlinear=nonlinear, groups=group_log)
    prediction = dict(version=VERSION, role_id=r['id'], scope=scope, paths=paths,
        coordinates=dict(mu=mu, scale=scale), frequencies=frequencies, corrections=corrections,
        branch_contributions=branch_rows, zero_reference=True, alpha=1.,
        provenance=dict(CMB_prediction_path=asset['prediction_path'], CMB_prediction_sha256=sha(ROOT / asset['prediction_path']),
            CMB_prediction_complete_path=asset['prediction_complete_path'],
            CMB_prediction_complete_sha256=sha(ROOT / asset['prediction_complete_path'])),
        held_target_post_consumed=False, full_C_delta_used=False, S_parent_correspondence=False,
        T_permutation_registered=False, business_true_margin='NA', probe_added=False)
    path = root / 'predictions.pt'
    put(path, prediction, role_id=r['id'], scope_id=scope['id'], version=VERSION,
        heads=5, held_target_post_consumed=False, H_reads=0, target_U_training_numeric_reads=0)
    seal(marker, [path, path.with_suffix('.json')], version=VERSION, role_id=r['id'], scope_id=scope['id'],
        heads=5, zero_reference=True, held_target_post_consumed=False, full_C_delta_used=False,
        H_reads=0, target_U_training_numeric_reads=0, T_permutation_registered=False)
    return prediction, marker


def truth_ledger_directory(r, scope, asset=None):
    """Deterministic old P-side ledger location; safe for metadata inventory too."""
    asset = _asset(r, scope) if asset is None else asset
    barrier = rel(ROOT / asset['prediction_complete_path'])
    digest = hashlib.sha256((barrier + '|P|' + json.dumps(sorted(scope['held_contents']))).encode()).hexdigest()
    return CMB / 'diagnostics/real-post-roundtrip' / r['id'] / 'P' / digest[:24], digest


def _truth_ledger_entries(r, scope, asset):
    explicit = asset.get('true_post_ledgers')
    if explicit:
        entries = list(explicit.values()) if isinstance(explicit, dict) else list(explicit)
        require(all(isinstance(e, dict) for e in entries), 'PCV1 explicit true-post ledger schema')
        return entries
    directory, _ = truth_ledger_directory(r, scope, asset)
    marker = directory / 'complete.json'
    old_file(marker, 'PCV1 frozen P actual-post ledger completion')
    info = sealed(marker)
    return [dict(path=key, metadata=str(Path(key).with_suffix('.json')).replace('\\', '/'),
                 complete_path=rel(marker)) for key in info['files'] if Path(key).suffix == '.pt']


def _load_ledger_truth(r, scope, prediction, barrier):
    """Optional already-anchored original real_raw_features, never self-certified."""
    info = sealed(barrier)
    require(info.get('role_id') == r['id'] and info.get('scope_id') == scope['id']
            and info.get('held_target_post_consumed') is False, 'PCV1 truth requires own prediction barrier')
    asset = _asset(r, scope)
    expected_barrier = rel(ROOT / asset['prediction_complete_path'])
    _, digest = truth_ledger_directory(r, scope, asset)
    meta = _metadata(prediction['paths']['T']['metadata'], paired=True)
    expected = set(meta.local_visit)
    known_contents = {token('pq-content:', c): str(c) for c in scope['held_contents']}
    rows = {}
    for entry in _truth_ledger_entries(r, scope, asset):
        guard()
        path = ROOT / entry['path']
        side = ROOT / entry.get('metadata', entry.get('metadata_path', str(Path(entry['path']).with_suffix('.json'))))
        marker = ROOT / entry['complete_path']
        for p in [marker, path, side]:
            old_file(p, 'PCV1 original P actual-post ledger')
        receipt = sealed(marker)
        require(receipt.get('role_id') == r['id'] and receipt.get('kind') == 'P'
                and receipt.get('barrier') == expected_barrier
                and receipt.get('ledger_key_sha256') == digest
                and set(receipt.get('contents', [])) == set(scope['held_contents'])
                and receipt.get('original_real_post_remains_target') is True,
                'PCV1 same-scope original P actual-post ledger capability')
        require(rel(path) in receipt['files'] and rel(side) in receipt['files'], 'PCV1 ledger files not producer sealed')
        sidecar = read(side)
        visit = str(sidecar['local_visit'])
        require(sidecar.get('role_id') == r['id'] and sidecar.get('kind') == 'P'
                and sidecar.get('barrier') == expected_barrier and sidecar.get('ledger_key_sha256') == digest
                and visit in expected and visit not in rows
                and str(sidecar['content_token']) in known_contents,
                'PCV1 real-post local_visit identity/capability mismatch')
        target_meta = meta.loc[meta.local_visit.eq(visit)].iloc[0]
        require(known_contents[str(sidecar['content_token'])] == str(target_meta.content_id),
                'PCV1 real-post parent content mismatch')
        payload = artifact(path)
        raw = tensor(payload['real_raw_features'])
        require(raw.shape == (167,) and bool(torch.isfinite(raw).all()), 'PCV1 original actual-post POS167')
        rows[visit] = raw.detach()
        audit_read(path, 'PCV1-held-C-post-parent-score', role_id=r['id'], scope_id=scope['id'],
            local_visit=visit, fields_used=['real_raw_features'], no_redecode=True,
            prediction_barrier=rel(barrier), prediction_barrier_sha256=sha(barrier))
        del payload
    require(set(rows) == expected, 'PCV1 no missing/extra true P parents; row matching prohibited')
    return meta, torch.stack([rows[v] for v in meta.local_visit])


def load_truth(r, scope, prediction, barrier):
    """After the new seal, project only held-C post fields from certified C-paired.

    Legacy roundtrip ledgers were not included in CMB1's global model seal.
    Their current self-reported SHA is insufficient authentication.  They are
    usable only when an explicit separately authenticated anchor is registered;
    the default source is the externally bound original C-paired package.
    """
    _registered_scope(r, scope)
    receipt = sealed(barrier)
    require(receipt.get('role_id') == r['id'] and receipt.get('scope_id') == scope['id']
            and receipt.get('held_target_post_consumed') is False,
            'PCV1 true C-post requires own completed prediction seal')
    asset = _asset(r, scope)
    if asset.get('true_post_ledgers') and asset.get('true_post_ledger_anchor'):
        anchor = ROOT / asset['true_post_ledger_anchor']
        old_file(anchor, 'PCV1 external legacy true-post ledger anchor')
        anchored = sealed(anchor)
        for entry in _truth_ledger_entries(r, scope, asset):
            require(entry['complete_path'] in anchored.get('files', {}),
                    'PCV1 true-post ledger must be externally bound, not self-certified')
        return _load_ledger_truth(r, scope, prediction, barrier)
    require('ground_truth_package' in asset, 'PCV1 externally certified held-C ground-truth package missing')
    package = asset['ground_truth_package']
    path = ROOT / package['path']
    metadata_path = ROOT / package.get('metadata_path', str(Path(package['path']).with_suffix('.package.json')))
    old_file(path, 'PCV1 original C-paired post-only payload')
    old_file(metadata_path, 'PCV1 original C-paired package metadata')
    metadata = read(metadata_path)
    require(metadata.get('role_id') == r['id'] and metadata.get('kind') == 'C-paired'
            and metadata.get('sha256') == contract()['fixed'][rel(path)]
            and package.get('sha256', metadata['sha256']) == metadata['sha256'],
            'PCV1 C-paired original package ownership/hash')
    columns = ['content_token', 'local_visit', *['post_' + name for name in ATOMIC]]
    require(set(columns) <= set(metadata['columns']) and not any(c.startswith('pre_') for c in columns),
            'PCV1 true-post projection cannot read pre fields')
    contents = sorted(scope['held_contents'])
    require(set(contents) <= set(r['C_contents']) and set(contents).isdisjoint(r.get('U_contents', []))
            and set(contents).isdisjoint(r.get('validation_contents', [])),
            'PCV1 held-C truth cannot access target U or H contents')
    token_map = {token('pq-content:', c): str(c) for c in contents}
    frame = ds.dataset(fs(path)).to_table(columns=columns,
        filter=ds.field('content_token').isin(sorted(token_map))).to_pandas()
    require(len(frame) > 0 and set(frame.content_token.astype(str)) == set(token_map),
            'PCV1 post-only Arrow predicate exact held-C token coverage')
    frame['local_visit'] = frame.local_visit.astype(str)
    frame['content_token'] = frame.content_token.astype(str)
    require(frame.groupby('content_token').local_visit.nunique().eq(4).all()
            and frame.local_visit.nunique() == 16
            and frame.groupby('local_visit').content_token.nunique().eq(1).all(),
            'PCV1 post-only sixteen complete same-parent held-C visits')
    meta = _metadata(prediction['paths']['T']['metadata'], paired=True)
    require(set(meta.local_visit) == set(frame.local_visit),
            'PCV1 original P paired payload exact local_visit join; no row/repeat matching')
    audit_read(path, 'PCV1-held-C-post-parent-score', role_id=r['id'], scope_id=scope['id'],
        package='C-paired', side='post', columns=columns, rows=len(frame), contents=contents,
        filtered_before_numeric=True, prediction_barrier=rel(barrier), prediction_barrier_sha256=sha(barrier),
        pre_numeric_fields_read=0, H_reads=0, target_U_training_numeric_reads=0)
    values = []
    api = frozen_adapter.adapter()
    require(callable(getattr(api, 'summarize_views', None)), 'PCV1 frozen post-summary arithmetic unavailable')
    for row in meta.itertuples(index=False):
        guard()
        part = frame.loc[frame.local_visit.eq(str(row.local_visit))]
        require(part.content_token.nunique() == 1 and token_map[str(part.content_token.iloc[0])] == str(row.content_id),
                'PCV1 original post local_visit/content_token identity')
        atomic = tensor(part[['post_' + name for name in ATOMIC]].to_numpy(dtype=np.float64))
        require(atomic.ndim == 2 and atomic.shape[1] == 12 and bool(torch.isfinite(atomic).all()),
                'PCV1 finite post-only atomic projection')
        summarized = api.summarize_views(atomic[None])
        raw = summarized[0] if isinstance(summarized, tuple) else summarized
        require(raw.shape == (1, 167) and bool(torch.isfinite(raw).all()), 'PCV1 frozen true-post summary shape')
        values.append(raw[0].detach())
    return meta, torch.stack(values)


def _cf(values, mass, omega):
    w = _weights(values, mass)
    require(values.ndim == 2 and values.shape[1] == omega.shape[1]
            and bool(torch.isfinite(values).all()) and bool(torch.isfinite(omega).all()), 'PCV1 finite CF dimensions')
    angle = values @ omega.T
    cangle = (values - w @ values) @ omega.T
    return dict(real=w @ torch.cos(angle), imag=w @ torch.sin(angle),
                centered_real=w @ torch.cos(cangle), centered_imag=w @ torch.sin(cangle))


def cf_metrics(values, mass, truth_values, truth_mass, omega):
    left, right = _cf(values, mass, omega), _cf(truth_values, truth_mass, omega)
    errors = {key: left[key] - right[key] for key in left}
    return dict(CF_RMSE=float((errors['real'].square() + errors['imag'].square()).mean().sqrt()),
        centered_CF_RMSE=float((errors['centered_real'].square() + errors['centered_imag'].square()).mean().sqrt()),
        **{key + '_error': value.detach().cpu().tolist() for key, value in errors.items()})


def score_arrays(r, scope, prediction, truth_meta, truth_raw):
    """Pure scoring once the caller has authenticated/sealed inputs; no I/O."""
    scale, mu = prediction['coordinates']['scale'], prediction['coordinates']['mu']
    tmeta = _metadata(prediction['paths']['T']['metadata'], paired=True)
    bmeta = _metadata(truth_meta, paired=True)
    require(truth_raw.shape == (16, 167) and bool(torch.isfinite(truth_raw).all()), 'PCV1 true P-post shape')
    require(set(tmeta.local_visit) == set(bmeta.local_visit), 'PCV1 exact same-parent true P linkage')
    lookup = dict(zip(bmeta.local_visit, range(len(bmeta))))
    order = [lookup[v] for v in tmeta.local_visit]
    require(tmeta[['content_id', 'protocol']].equals(bmeta.iloc[order][['content_id', 'protocol']].reset_index(drop=True)),
            'PCV1 matched parent metadata equality')
    truth = truth_raw[order]
    target_groups = _groups(tmeta, scope)
    errors, vectors, spectra, distribution = [], [], [], []
    arms = [ZERO, *HEAD_NAMES]
    require(set(prediction['corrections']) == set(HEAD_NAMES), 'PCV1 five prediction arms and zero only')
    omega = prediction['frequencies']['omega']
    for arm in arms:
        for path in ['T', 'S']:
            pack = prediction['paths'][path]
            meta = _metadata(pack['metadata'], paired=path == 'T')
            raw = pack['raw_views']
            d = torch.zeros((len(meta), 167), device=raw.device, dtype=raw.dtype) if arm == ZERO else prediction['corrections'][arm][path]['d']
            standard = (raw - mu) / scale + d[:, None, :]
            corrected_raw = raw + scale * d[:, None, :]
            for name, ix in _group_indices(_groups(meta, scope)):
                bx = np.flatnonzero(target_groups == name)
                require(len(bx) in {4, 16} and len(ix) == len(bx) * (1 if path == 'T' else 3),
                        'PCV1 each held group separately has complete balanced parents')
                key = dict(role_id=r['id'], target=r['target'], scope_id=scope['id'],
                    scope_kind=_scope_type(scope), arm=arm, path=path, relation='P', held_group=name)
                parent_w = _weights(raw[ix])
                truth_w = _weights(truth[bx])
                mean_error_raw = parent_w @ corrected_raw[ix].mean(1) - truth_w @ truth[bx]
                dist = dict(key, parent_correspondence=path == 'T', predicted_parents=len(ix), target_parents=len(bx),
                    comparison='group-and-distribution; no S parent pairing' if path == 'S' else 'same-parent P/T',
                    true_class_margin=None, true_class_margin_NA_reason='no new classification probe registered')
                for coordinate, delta in [('raw', mean_error_raw), ('standard', mean_error_raw / scale)]:
                    for block, (lo, hi) in BLOCKS.items():
                        dist[coordinate + '_' + block + '_group_mean_RMSE'] = float(delta[lo:hi].square().mean().sqrt())
                distribution.append(dist)
                values = standard[ix].reshape(-1, 167)
                row_mass = parent_w[:, None].expand(-1, 8).reshape(-1) / 8
                spectra.append(dict(key, parent_correspondence=path == 'T', frequency_source='frozen-scope-C48-only',
                    **cf_metrics(values, row_mass, (truth[bx] - mu) / scale, truth_w, omega)))
                if path != 'T':
                    continue
                # ``truth`` and T are already joined by local_visit, so bx=ix.
                require(np.array_equal(ix, bx), 'PCV1 T same-parent group index identity')
                e = (truth[ix] - raw[ix].mean(1)) / scale
                metrics, detail = parent_metrics(e, d[ix], scale, parent_w)
                errors.append(dict(key, **metrics, parent_correspondence=True))
                for j, parent_index in enumerate(ix):
                    vectors.append(dict(key, local_visit=str(meta.iloc[int(parent_index)].local_visit),
                        content_id=str(meta.iloc[int(parent_index)].content_id), mass=float(detail['mass'][j]),
                        baseline_parent_mean_raw=raw[int(parent_index)].mean(0).detach().cpu().tolist(),
                        truth_raw=truth[int(parent_index)].detach().cpu().tolist(),
                        error_standard=e[j].detach().cpu().tolist(),
                        error_centered_standard=detail['error_centered'][j].detach().cpu().tolist(),
                        correction_standard=detail['correction'][j].detach().cpu().tolist(),
                        correction_raw=(detail['correction'][j] * scale).detach().cpu().tolist(),
                        residual_centered_standard=detail['residual'][j].detach().cpu().tolist(),
                        residual_centered_raw=(detail['residual'][j] * scale).detach().cpu().tolist()))
    return dict(parent_errors=pd.DataFrame(errors), parent_vectors=pd.DataFrame(vectors),
                finite_cf=pd.DataFrame(spectra), distribution=pd.DataFrame(distribution))


def score_predictions(r, scope):
    guard()
    _registered_scope(r, scope)
    root = _directory(r, scope)
    complete = root / 'complete.json'
    if complete.exists():
        sealed(complete)
        return read(root / 'summary.json')
    started = time.perf_counter()
    barrier = root / 'predictions-complete.json'
    receipt = sealed(barrier)
    require(receipt.get('role_id') == r['id'] and receipt.get('scope_id') == scope['id'], 'PCV1 score seal ownership')
    prediction = artifact(root / 'predictions.pt')
    require(prediction.get('version') == VERSION and prediction.get('role_id') == r['id']
            and prediction.get('scope') == scope, 'PCV1 score payload ownership')
    truth_meta, truth = load_truth(r, scope, prediction, barrier)
    frames = score_arrays(r, scope, prediction, truth_meta, truth)
    files = [barrier, root / 'predictions.pt', root / 'predictions.json']
    for key, filename in [('parent_errors', 'parent-errors'), ('parent_vectors', 'parent-error-vectors'),
                          ('finite_cf', 'finite-cf'), ('distribution', 'distribution-summary')]:
        path = root / (filename + '.parquet')
        save(frames[key], path)
        files.append(path)
    branch_path = root / 'branch-contributions.parquet'
    save(pd.DataFrame(prediction['branch_contributions']), branch_path)
    files.append(branch_path)
    summary = dict(passed=True, version=VERSION, role_id=r['id'], scope_id=scope['id'], scope_kind=_scope_type(scope),
        target=r['target'], heads=5, zero_reference=True, paired_path='P/T', true_post_parents=16,
        parent_error_rows=len(frames['parent_errors']), parent_vector_rows=len(frames['parent_vectors']),
        finite_cf_rows=len(frames['finite_cf']), distribution_rows=len(frames['distribution']),
        seconds=time.perf_counter()-started, H_pre_reads=0, H_post_reads=0,
        target_U_training_numeric_reads=0, full_C_delta_used=False, true_class_margin_available=False,
        business_true_margin='NA', probe_added=False, T_permutation_registered=False,
        S_parent_correspondence=False, original_real_post_used=True, real_post_redecoded=False,
        truth_source='certified-C-paired-post-only-or-externally-anchored-original-ledger',
        delta_MSE_direction='corrected-minus-baseline; negative-is-better',
        engineering_gate='source/permission/finite/math only; no RMSE or CF scientific threshold',
        group_weights='independently normalized within each held_group',
        reference_scope='legal C offline shape diagnostic; no actual U/H inference',
        outputs={key: rel(root / filename) for key, filename in [
            ('parent_errors','parent-errors.parquet'),('parent_vectors','parent-error-vectors.parquet'),
            ('finite_cf','finite-cf.parquet'),('distribution','distribution-summary.parquet')]})
    write(root / 'summary.json', summary)
    files.append(root / 'summary.json')
    seal(complete, files, version=VERSION, role_id=r['id'], scope_id=scope['id'], heads=5,
        zero_reference=True, H_reads=0, target_U_training_numeric_reads=0,
        parent_error_rows=len(frames['parent_errors']))
    return summary


def run_scope(r, scope, heads=None):
    prepare_predictions(r, scope, heads=heads)
    return score_predictions(r, scope)


# Short aliases are useful to the runtime, while the descriptive entry points
# make the prediction/truth order explicit in audit traces.
predict = prepare_predictions
score = score_predictions
run = run_scope


def synthetic_test():
    """Defined for the authorized pilot test stage; never called during import."""
    from tests_diagnostics import run_synthetic_tests
    return run_synthetic_tests()
