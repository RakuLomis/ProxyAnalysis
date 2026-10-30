"""MGD1 frozen-material restoration and controlled training interventions.

Only completed GBD1 training bundles and certified historical LR parameters
are read.  No generator, CORAL fit, raw package scan, H or source-query
capability is present.  Transformations take place in the already frozen
original post-standardized 167-dimensional coordinate.
"""
from common import *
import hashlib


BASE_KEYS = {'PP': 'P', 'RR': 'Post', 'G-FULL-LR': 'G'}
NEW_ARMS = ('RP', 'PR', 'Pavg', 'RPavg', 'RG')


def _finite(value, shape=None):
    require(torch.is_tensor(value) and value.is_cuda and value.dtype == torch.float64
            and bool(torch.isfinite(value).all()), 'MGD1 finite CUDA64 material required')
    if shape is not None:
        require(tuple(value.shape) == tuple(shape), 'MGD1 material shape mismatch')
    return value


def _relative(actual, expected, description):
    require(tuple(actual.shape) == tuple(expected.shape), description+' shape')
    error = float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.))
    require(error <= 1e-10, description)
    return error


def fingerprint(d, mu, scale, t):
    """The original PTP1/GBD1 ordered CPU-byte fingerprint, without resorting."""
    digest = hashlib.sha256()
    for key, value in [('x', d['x']), ('y', d['y']), ('mass', d['mass']),
                       ('mu', mu), ('scale', scale)]:
        digest.update(key.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(str(float(t)).encode())
    return digest.hexdigest()


def _receipt(path):
    marker = read(old_file(path))
    require(marker.get('passed') is True, 'MGD1 parent producer did not complete')
    fixed = contract()['fixed']
    for key, item in marker.get('files', {}).items():
        digest = item['sha256'] if isinstance(item, dict) else item
        require(fixed.get(key) == digest, 'MGD1 parent inventory conflict: '+key)
    return marker


def _means(d):
    return torch.stack([(d['mass'][d['y'] == label]@d['x'][d['y'] == label])
                        /d['mass'][d['y'] == label].sum() for label in range(6)])


def _quality(d):
    x, y, mass = d['x'], d['y'], d['mass']
    _finite(x)
    _finite(mass, (len(x),))
    require(x.ndim == 2 and x.shape[1] == 167 and y.is_cuda and y.dtype == torch.long
            and tuple(y.shape) == (len(x),) and len(d['members']) == len(x),
            'MGD1 material row alignment')
    require(bool((mass > 0).all()) and abs(float(mass.sum())-1) <= 1e-12,
            'MGD1 total training mass')
    class_mass = F.one_hot(y, 6).to(mass.dtype).T@mass
    require(float((class_mass-1/6).abs().max()) <= 1e-12,
            'MGD1 equal business training mass')
    return class_mass


def _validate_base(r, arm, d):
    class_mass = _quality(d)
    members = pd.DataFrame(d['members'])
    fields = ['parent_token', 'source_deployment', 'content_id', 'business_label',
              'class_id', 'view', 'role_id']
    require(all(key in members for key in fields) and not members[fields].isna().any().any(),
            'MGD1 original training lineage schema')
    require(set(members.role_id) == {r['id']} and set(members.content_id) == set(r['train_contents'])
            and not set(members.content_id)&set(r['validation_contents']),
            'MGD1 original training global content isolation')
    known = members.business_label.map(dict(zip(LABELS, range(6))))
    require(not known.isna().any()
            and np.array_equal(known.to_numpy(int), d['y'].cpu().numpy())
            and np.array_equal(members.class_id.to_numpy(int), d['y'].cpu().numpy()),
            'MGD1 original row label/order identity')
    U = set(map(int, r['missing']))
    cpositions = np.flatnonzero(~np.isin(members.class_id.to_numpy(int), list(U)))
    require(np.array_equal(cpositions, np.arange(64)), 'MGD1 original C-prefix order')
    for label in range(6):
        ix = np.flatnonzero(members.class_id.to_numpy(int) == label)
        part = members.iloc[ix]
        is_u = label in U
        views = 8 if is_u and arm in {'PP', 'G-FULL-LR'} else 1
        parents = 48 if is_u else 16
        require(len(part) == parents*views and part.parent_token.nunique() == parents,
                'MGD1 original parent/view counts')
        require(part.content_id.nunique() == 4
                and set(part.source_deployment) == (set(r['sources']) if is_u else {r['target']})
                and part.groupby(['source_deployment', 'content_id']).parent_token.nunique().eq(4).all(),
                'MGD1 original deployment/content composition')
        require(torch.equal(d['mass'][ix], torch.full_like(d['mass'][ix], 1/(6*len(ix)))),
                'MGD1 original floating-point training weights')
        if views == 8:
            require(not part.duplicated(['parent_token', 'view']).any()
                    and part.groupby('parent_token').view.apply(
                        lambda v: sorted(v.tolist()) == list(range(8))).all(),
                    'MGD1 original eight-view completeness')
        else:
            require(part.parent_token.is_unique and part.view.eq(-1).all(),
                    'MGD1 original real-visit identity')
    require(len(d['x']) == (160 if arm == 'RR' else 832), 'MGD1 base row counts')
    return dict(arm=arm, rows=len(d['x']), class_mass=class_mass.cpu().tolist(),
                content_isolation=True, original_row_order=True)


def _copy_dataset(d, x=None, members=None, y=None, mass=None):
    return dict(x=d['x'] if x is None else x,
                y=d['y'] if y is None else y,
                mass=d['mass'] if mass is None else mass,
                members=d['members'] if members is None else members)


def _centered_moment(d, label, center):
    take = d['y'] == label
    values = d['x'][take]-center
    weight = d['mass'][take]/d['mass'][take].sum()
    return values.T@(values*weight[:, None])


def _assert_C_unchanged(old, new, U, same_material=True):
    a = ~torch.isin(old['y'], torch.as_tensor(sorted(U), device=device(), dtype=torch.long))
    b = ~torch.isin(new['y'], torch.as_tensor(sorted(U), device=device(), dtype=torch.long))
    require(torch.equal(old['x'][a], new['x'][b])
            and torch.equal(old['y'][a], new['y'][b])
            and torch.equal(old['mass'][a], new['mass'][b]),
            'MGD1 C values/labels/mass changed')
    ai, bi = a.cpu().numpy().nonzero()[0], b.cpu().numpy().nonzero()[0]
    left = [old['members'][int(i)] for i in ai]
    right = [new['members'][int(i)] for i in bi]
    if not same_material:
        # A P/G/Post provenance tag is allowed to name its actual material;
        # all visit identities and other C fields must still be identical.
        left = [{key: value for key, value in row.items() if key != 'material'} for row in left]
        right = [{key: value for key, value in row.items() if key != 'material'} for row in right]
    require(left == right,
            'MGD1 C lineage/order changed')


def _translate(base, target_centers, U, name):
    own = _means(base)
    x = base['x'].clone()
    for label in sorted(U):
        take = base['y'] == label
        x[take] = base['x'][take]-own[label]+target_centers[label]
    d = _copy_dataset(base, x=x)
    _quality(d)
    _assert_C_unchanged(base, d, U)
    changed = _means(d)
    audits, moments = [], {}
    for label in sorted(U):
        take = d['y'] == label
        mean_error = _relative(changed[label], target_centers[label], 'MGD1 '+name+' target mean')
        residual_error = _relative(d['x'][take]-target_centers[label],
                                   base['x'][take]-own[label],
                                   'MGD1 '+name+' complete centered rows')
        original_cov = _centered_moment(base, label, own[label])
        new_cov = _centered_moment(d, label, target_centers[label])
        covariance_error = _relative(new_cov, original_cov, 'MGD1 '+name+' centered second moment')
        audits.append(dict(arm=name, class_id=label, rows=int(take.sum()),
                           old_center=own[label].cpu().tolist(),
                           target_center=target_centers[label].cpu().tolist(),
                           measured_new_center=changed[label].cpu().tolist(),
                           mean_relative_error=mean_error,
                           centered_rows_relative_error=residual_error,
                           covariance_relative_error=covariance_error,
                           original_covariance_trace=float(original_cov.trace()),
                           new_covariance_trace=float(new_cov.trace()),
                           C_unchanged=True, labels_mass_members_order_unchanged=True))
        moments[label] = dict(original=original_cov, changed=new_cov)
    require(torch.equal(base['y'], d['y']) and torch.equal(base['mass'], d['mass'])
            and base['members'] == d['members'], 'MGD1 translation altered row structure')
    return d, audits, moments


def _parent_average(base, U):
    members = pd.DataFrame(base['members'])
    classes = members.class_id.to_numpy(int)
    ci = np.flatnonzero(~np.isin(classes, list(U)))
    ui = np.flatnonzero(np.isin(classes, list(U)))
    uframe = members.iloc[ui].copy()
    require(uframe.groupby('parent_token')[['source_deployment', 'content_id', 'class_id']]
            .nunique().eq(1).all().all(), 'MGD1 one parent has conflicting identity')
    parents, values, labels, masses, records = [], [base['x'][ci]], [base['y'][ci]], [base['mass'][ci]], []
    output_members = [dict(base['members'][int(i)]) for i in ci]
    keys = ['parent_token', 'source_deployment', 'content_id', 'class_id']
    parents_per_class = uframe.groupby('class_id').parent_token.nunique().to_dict()
    for identity, local_positions in uframe.groupby(keys, sort=False).indices.items():
        positions = ui[np.asarray(local_positions, dtype=int)]
        part = members.iloc[positions]
        require(len(part) == 8 and sorted(part.view.tolist()) == list(range(8)),
                'MGD1 averaging requires intact complete generated views')
        parent_value = base['x'][positions].mean(0)
        label = int(identity[3])
        original_mass = float(base['mass'][positions].sum())
        new_mass = 1/(6*int(parents_per_class[label]))
        require(abs(original_mass-new_mass) <= 1e-12, 'MGD1 averaged parent quality conservation')
        values.append(parent_value[None])
        labels.append(torch.as_tensor([label], device=device(), dtype=torch.long))
        masses.append(tensor([new_mass]))
        record = dict(base['members'][int(positions[0])])
        record.update(view=-2, within_class_mass=1/int(parents_per_class[label]))
        output_members.append(record)
        entry = dict(parent_token=str(identity[0]), source_deployment=str(identity[1]),
                     content_id=str(identity[2]), class_id=label,
                     input_row_positions=[int(i) for i in positions],
                     input_views=part.view.astype(int).tolist(),
                     output_row_position=len(output_members)-1,
                     original_parent_mass=original_mass, averaged_row_mass=new_mass,
                     first_input_row_position=int(positions[0]))
        records.append(entry)
        parents.append(str(identity[0]))
    d = _copy_dataset(base, x=torch.cat(values), y=torch.cat(labels), mass=torch.cat(masses),
                      members=output_members)
    _quality(d)
    _assert_C_unchanged(base, d, U)
    require([v['first_input_row_position'] for v in records]
            == sorted(v['first_input_row_position'] for v in records),
            'MGD1 averaged parents must retain stable first-seen order')
    for label in sorted(U):
        _relative(_means(d)[label], _means(base)[label], 'MGD1 parent average business mean')
    return d, records


def _copy_parent_center(destination, positions, parent_center):
    """Explicit gather/scatter shapes; avoid CUDA advanced-assignment broadcast.

    Every selected original view receives the same already computed parent
    mean.  This changes only the storage interface, not the averaging or any
    numerical training material.
    """
    # Production destination is an uninitialized write buffer; never inspect
    # unwritten rows (including C rows which are deliberately not populated).
    require(torch.is_tensor(destination) and destination.is_cuda
            and destination.dtype == torch.float64 and destination.ndim == 2,
            'MGD1 parent-copy destination shape/device/dtype')
    _finite(parent_center, (destination.shape[1],))
    index = torch.as_tensor(positions, device=destination.device,
                            dtype=torch.long).reshape(-1)
    require(index.ndim == 1 and index.numel() > 0,
            'MGD1 parent center copy needs one-dimensional long indices')
    values = parent_center.unsqueeze(0).expand(len(index), -1).contiguous()
    require(tuple(values.shape) == (len(index), destination.shape[1]),
            'MGD1 explicit parent-center copy shape')
    destination.index_copy_(0, index, values)
    return index


def _jensen(base, averaged, parent_rows, models):
    result = []
    for model_name, model in models.items():
        W, bias = model['weight'], model['bias']
        for parent in parent_rows:
            ix = parent['input_row_positions']
            out = parent['output_row_position']
            label = parent['class_id']
            target = torch.full((8,), label, device=device(), dtype=torch.long)
            losses = F.cross_entropy(base['x'][ix]@W.T+bias, target, reduction='none')
            mean_loss = F.cross_entropy((averaged['x'][out]@W.T+bias)[None], target[:1])
            loss_mean = losses.mean()
            gap = float(loss_mean-mean_loss)
            tolerance = 1e-10*max(1., abs(float(loss_mean)), abs(float(mean_loss)))
            require(gap >= -tolerance, 'MGD1 frozen-parameter Jensen check')
            result.append(dict(frozen_model=model_name, parent_token=parent['parent_token'],
                source_deployment=parent['source_deployment'], content_id=parent['content_id'],
                class_id=label, original_parent_mass=parent['original_parent_mass'],
                mean_view_CE=float(loss_mean), averaged_parent_CE=float(mean_loss),
                Jensen_gap=gap, tolerance=tolerance,
                mass_weighted_Jensen_gap=gap*parent['original_parent_mass'], passed=True))
    return result


def _old_model(r, arm, d, mu, scale, t, state):
    if arm == 'PP':
        path = PTP/'models'/r['id']/'P-Matched-LR.pt'
        key = 'training_fingerprint'
    else:
        oldarm = 'Post-FULL-LR' if arm == 'RR' else 'G-FULL-LR'
        path = GBD/'fits'/r['id']/(oldarm+'.pt')
        key = 'fingerprint'
    meta = read(old_file(path.with_suffix('.json')))
    model = parent_artifact(path)
    expected_arm = 'P-Matched-LR' if arm == 'PP' else ('Post-FULL-LR' if arm == 'RR' else 'G-FULL-LR')
    require(meta['role_id'] == r['id'] and meta['arm'] == expected_arm
            and meta['optimizer']['accepted'] and meta[key] == d['fingerprint'],
            'MGD1 old FULL training identity/fingerprint')
    if arm != 'PP':
        require(meta['accepted'] is True, 'MGD1 old GBD FULL acceptance')
    require(float(meta['optimizer']['t']) == t, 'MGD1 old FULL inherited t')
    require(torch.equal(model['weight'], state['weight']) and torch.equal(model['bias'], state['bias']),
            'MGD1 old FULL state/file parameters diverged')
    if arm == 'PP':
        require(torch.equal(model['mu'], mu) and torch.equal(model['scale'], scale),
                'MGD1 old PP standard-coordinate identity')
    import numeric
    theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
    _, _, log = numeric.audit(theta, d['x'], d['y'], d['mass'], t)
    require(log['max_gradient'] <= 1e-5 and log['objective_replay_error'] < 1e-10
            and log['gradient_replay_error'] < 1e-10, 'MGD1 old FULL original risk gate')
    oldlog = meta['optimizer']
    objective_difference = abs(log['objective']-oldlog['objective'])
    gradient_difference = abs(log['max_gradient']-oldlog['max_gradient'])
    require(objective_difference < 1e-10 and gradient_difference < 1e-10,
            'MGD1 old FULL sealed original risk values changed')
    require(int(oldlog['lbfgs_updates']) <= 1024 and int(oldlog['newton_updates']) <= 32
            and int(oldlog['function_evaluations']) <= 20000,
            'MGD1 old FULL numerical policy mismatch')
    model = dict(model, mu=mu, scale=scale)
    reuse = dict(role_id=r['id'], arm=arm, path=rel(path), sha256=meta['sha256'],
                 fingerprint=d['fingerprint'], fingerprint_field=key, t=t,
                 rows=len(d['x']), objective_value_difference=objective_difference,
                 gradient_value_difference=gradient_difference, **log,
                 passed=True, new_fit=False)
    return model, reuse


@torch.no_grad()
def build_role(r):
    """Return eight immutable/new material variants and five old classifiers."""
    guard()
    require(r['kind'] == 'outer' and len(r['sources']) == 3, 'MGD1 formal role only')
    marker = GBD/'materials'/r['id']/'complete.json'
    receipt = _receipt(marker)
    require(receipt['role_id'] == r['id'], 'MGD1 GBD material receipt role')
    _receipt(GBD/'models'/r['id']/'complete.json')
    bundle = parent_artifact(GBD/'materials'/r['id']/'bundle.pt')
    states = parent_artifact(GBD/'models'/r['id']/'states.pt')
    require(bundle['role_id'] == r['id'], 'MGD1 GBD material bundle role')
    mu, scale, t = _finite(bundle['mu'], (167,)), _finite(bundle['scale'], (167,)), float(bundle['t'])
    require(t == float(r['ptp_t']) and t in (0., .25, 1., 4.) and bool((scale > 0).all()),
            'MGD1 frozen t and preprocessing')
    datasets, audits = {}, []
    for arm, name in BASE_KEYS.items():
        original = bundle['datasets'][name]
        d = _copy_dataset(original)
        audits.append(dict(role_id=r['id'], **_validate_base(r, arm, d)))
        d['fingerprint'] = fingerprint(d, mu, scale, t)
        require(d['fingerprint'] == original['fingerprint'], 'MGD1 GBD original dataset fingerprint')
        d['mu_by_class'] = _means(d)
        datasets[arm] = d
    # All real C rows have the same identity and values across the three risks.
    U = set(map(int, r['missing']))
    for arm in ['RR', 'G-FULL-LR']:
        _assert_C_unchanged(datasets['PP'], datasets[arm], U, same_material=False)
    baseline_models, reuse_logs = {}, []
    for arm, oldarm in [('PP', 'P-FULL-LR'), ('RR', 'Post-FULL-LR'), ('G-FULL-LR', 'G-FULL-LR')]:
        model, reuse = _old_model(r, arm, datasets[arm], mu, scale, t, states[oldarm])
        baseline_models[arm] = model
        reuse_logs.append(reuse)
    for arm in ['S', 'L-P']:
        entry = parent_contract()['historical_models'][r['id']][arm]
        path = ROOT/entry['path']
        model = parent_artifact(path)
        meta = read(old_file(path.with_suffix('.json')))
        require(meta['role_id'] == r['id'] and meta['optimizer']['accepted']
                and meta['optimizer']['dimensions'] == 167
                and meta['optimizer']['max_gradient'] <= 1e-5,
                'MGD1 original reference identity/acceptance')
        require(meta['sha256'] == entry['sha256'], 'MGD1 original reference source hash')
        baseline_models[arm] = model
        reuse_logs.append(dict(role_id=r['id'], arm=arm, path=rel(path),
            sha256=meta['sha256'], passed=True, new_fit=False,
            original_preprocessing_retained=True,
            matched_material_audit_not_applicable=True))
    covariances = {}
    for arm, base, targets in [('RP', datasets['PP'], datasets['RR']['mu_by_class']),
                               ('PR', datasets['RR'], datasets['PP']['mu_by_class']),
                               ('RG', datasets['G-FULL-LR'], datasets['RR']['mu_by_class'])]:
        d, check, covariance = _translate(base, targets, U, arm)
        datasets[arm] = d
        audits.extend(dict(role_id=r['id'], **row) for row in check)
        covariances[arm] = covariance
    pavg, parent_map = _parent_average(datasets['PP'], U)
    require(len(pavg['x']) == 160 and len(parent_map) == 96,
            'MGD1 formal parent-average counts')
    datasets['Pavg'] = pavg
    original_parent_centers = torch.empty_like(datasets['PP']['x'])
    for item in parent_map:
        _copy_parent_center(original_parent_centers, item['input_row_positions'],
                            pavg['x'][item['output_row_position']])
    covariances['Pavg'] = {}
    for label in sorted(U):
        original = datasets['PP']
        center = original['mu_by_class'][label]
        take = original['y'] == label
        mean_error = _relative(_means(pavg)[label], center, 'MGD1 Pavg original business mean')
        total = _centered_moment(original, label, center)
        between = _centered_moment(pavg, label, center)
        within_residual = original['x'][take]-original_parent_centers[take]
        conditional_mass = original['mass'][take]/original['mass'][take].sum()
        within = within_residual.T@(within_residual*conditional_mass[:, None])
        decomposition_error = _relative(total, between+within,
                                       'MGD1 parent/view population covariance decomposition')
        covariances['Pavg'][label] = dict(original=total, parent=between, within_view=within)
        audits.append(dict(role_id=r['id'], arm='Pavg', class_id=label,
                           rows=48, independent_parents=48, original_view_rows=384,
                           mean_relative_error=mean_error, C_unchanged=True,
                           population_decomposition_error=decomposition_error,
                           original_covariance_trace=float(total.trace()),
                           parent_covariance_trace=float(between.trace()),
                           within_view_covariance_trace=float(within.trace())))
    # Use the original view distribution's center, not a newly recentered mean.
    rpavg_x = pavg['x'].clone()
    for label in sorted(U):
        take = pavg['y'] == label
        rpavg_x[take] = (pavg['x'][take]-datasets['PP']['mu_by_class'][label]
                        +datasets['RR']['mu_by_class'][label])
    rpavg = _copy_dataset(pavg, x=rpavg_x)
    _assert_C_unchanged(datasets['PP'], rpavg, U)
    _quality(rpavg)
    covariances['RPavg'] = {}
    for label in sorted(U):
        error = _relative(_means(rpavg)[label], datasets['RR']['mu_by_class'][label],
                          'MGD1 RPavg target mean')
        residual_error = _relative(rpavg['x'][rpavg['y'] == label]-datasets['RR']['mu_by_class'][label],
                                   pavg['x'][pavg['y'] == label]-datasets['PP']['mu_by_class'][label],
                                   'MGD1 RPavg original-P-centered parent residual')
        old_cov = _centered_moment(pavg, label, datasets['PP']['mu_by_class'][label])
        changed_cov = _centered_moment(rpavg, label, datasets['RR']['mu_by_class'][label])
        covariance_error = _relative(changed_cov, old_cov, 'MGD1 RPavg centered covariance')
        covariances['RPavg'][label] = dict(original=old_cov, changed=changed_cov)
        audits.append(dict(role_id=r['id'], arm='RPavg', class_id=label,
                           mean_relative_error=error, centered_rows_relative_error=residual_error,
                           covariance_relative_error=covariance_error,
                           original_covariance_trace=float(old_cov.trace()),
                           new_covariance_trace=float(changed_cov.trace()),
                           C_unchanged=True, original_view_mean_used=True))
    datasets['RPavg'] = rpavg
    jensen = _jensen(datasets['PP'], pavg, parent_map,
                     {key: baseline_models[key] for key in ['PP', 'RR']})
    for arm, d in datasets.items():
        _quality(d)
        d['mu_by_class'] = _means(d)
        d['fingerprint'] = fingerprint(d, mu, scale, t)
    require(set(datasets) == {'PP', 'RR', 'G-FULL-LR', *NEW_ARMS}, 'MGD1 dataset matrix')
    return dict(role_id=r['id'], mu=mu, scale=scale, t=t, datasets=datasets,
                baseline_models=baseline_models, audits=audits,
                fingerprints={key: d['fingerprint'] for key, d in datasets.items()},
                reuse_logs=reuse_logs, parent_average_map=parent_map,
                Jensen=jensen, centered_second_moments=covariances,
                no_new_generation=True, no_query_reads=True)


@torch.no_grad()
def synthetic_test():
    """Synthetic-only mean/residual/parent/Jensen checks, with no fit or reader."""
    U = {0, 1}
    rows, labels, weights, metadata = [], [], [], []
    axis = torch.arange(167, device=device(), dtype=torch.float64)
    for label in range(6):
        for parent in range(2):
            for view in (range(8) if label in U else [-1]):
                value = (axis/167+label*.2+parent*.03
                         +(.01*(view-3.5) if view >= 0 else 0.))
                rows.append(value)
                labels.append(label)
                n = 16 if label in U else 2
                weights.append(1/(6*n))
                metadata.append(dict(parent_token=f'syn-{label}-{parent}',
                    source_deployment='source' if label in U else 'target',
                    content_id=f'syn-content-{label}', class_id=label,
                    business_label=LABELS[label], role_id='synthetic', view=view,
                    within_class_mass=1/n))
    # C-prefix mirrors production, while preserving first-seen U parent order.
    order = [i for i, label in enumerate(labels) if label not in U]
    order += [i for i, label in enumerate(labels) if label in U]
    d = dict(x=torch.stack([rows[i] for i in order]),
             y=torch.as_tensor([labels[i] for i in order], device=device(), dtype=torch.long),
             mass=tensor([weights[i] for i in order]), members=[metadata[i] for i in order])
    _quality(d)
    desired = _means(d)+torch.stack([axis*.001*(k+1) for k in range(6)])
    moved, checks, _ = _translate(d, desired, U, 'synthetic-RP')
    averaged, mapping = _parent_average(d, U)
    original_parent_centers = torch.zeros_like(d['x'])
    covered = torch.zeros((len(d['x']),), device=device(), dtype=torch.bool)
    parent_copy_error = 0.
    for item in mapping:
        center = averaged['x'][item['output_row_position']]
        index = _copy_parent_center(original_parent_centers, item['input_row_positions'], center)
        covered.index_fill_(0, index, True)
        expected = center.unsqueeze(0).expand(len(index), -1).contiguous()
        actual = original_parent_centers.index_select(0, index)
        require(torch.equal(actual, expected), 'MGD1 synthetic each view receives exact parent mean')
        parent_copy_error = max(parent_copy_error, float((actual-expected).abs().max()))
    expected_covered = torch.isin(d['y'], torch.as_tensor(sorted(U), device=device(), dtype=torch.long))
    require(torch.equal(covered, expected_covered),
            'MGD1 synthetic parent copy covers every U view and no C row')
    W = torch.stack([torch.cos(axis/20+k)*.03 for k in range(6)])
    models = dict(PP=dict(weight=W, bias=tensor(np.arange(6)*.01)),
                  RR=dict(weight=-W, bias=tensor(np.arange(6)*-.01)))
    jensen = _jensen(d, averaged, mapping, models)
    return dict(passed=True, original_rows=len(d['x']), averaged_rows=len(averaged['x']),
                parents=len(mapping), models_checked=2, synthetic_only=True,
                mean_error_max=max(row['mean_relative_error'] for row in checks),
                centered_error_max=max(row['centered_rows_relative_error'] for row in checks),
                covariance_error_max=max(row['covariance_relative_error'] for row in checks),
                Jensen_min=min(row['Jensen_gap'] for row in jensen),
                explicit_parent_index_copy=True, parent_copy_error_max=parent_copy_error,
                parent_copy_all_U_rows_covered=True, parent_copy_C_untouched=True,
                no_fit=True, no_historical_reads=True)
