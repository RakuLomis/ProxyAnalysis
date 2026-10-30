"""Frozen lawful content-out post probe, audit-only risk reconstruction."""
from common import *

VERSION = 'PAD1-frozen-MGD-post-probe-v1'
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']
POS = [f'x{i:03d}' for i in range(167)]


def _post(r, name, contents):
    """Project authenticated training post after Arrow content filtering."""
    require(name in {'source-post', 'C-post'}, 'PAD1 probe post-only capability')
    contents = sorted(set(map(str, contents)))
    require(set(contents) <= set(r['train_contents'])
            and set(contents).isdisjoint(r['validation_contents']), 'PAD1 probe excludes H')
    if name == 'C-post':
        require(set(contents) <= set(r['C_contents']), 'PAD1 probe excludes target U')
    entry = contract()['packages'][r['id']][name]
    path = ROOT / entry['path']
    side = ROOT / entry.get('metadata_path', str(Path(entry['path']).with_suffix('.package.json')))
    meta = read(old_file(side, 'PAD1 probe original training post metadata'))
    old_file(path, 'PAD1 probe original-risk-only post projection')
    native = ['Z167-POS_' + col for col in POS]
    columns = IDENTITY + native
    require(meta.get('role_id') == r['id'] and meta.get('kind') == name
            and meta.get('sha256') == contract()['fixed'][rel(path)]
            and set(columns) <= set(meta['columns']), 'PAD1 authenticated probe post schema')
    frame = ds.dataset(fs(path)).to_table(columns=columns,
        filter=ds.field('content_id').isin(contents)).to_pandas()
    frame = frame.rename(columns=dict(zip(native, POS)))
    protocols = set(r['sources']) if name == 'source-post' else {r['target']}
    require(set(frame.content_id.astype(str)) == set(contents)
            and set(frame.protocol.astype(str)) == protocols and frame.visit_token.is_unique
            and len(frame) == 4 * len(contents) * len(protocols)
            and frame.groupby(['protocol', 'content_id']).size().eq(4).all()
            and np.isfinite(frame[POS].to_numpy(dtype=np.float64)).all(),
            'PAD1 probe training post exact permitted membership')
    if 'audit_read' in globals():
        audit_read(path, 'PAD1-frozen-probe-original-risk-replay', role_id=r['id'],
            columns=columns, contents=contents, rows=len(frame), filtered_before_numeric=True,
            training_only=True, H_reads=0, target_U_training_numeric_reads=0)
    return frame


def _labels(frame):
    values = frame.label_id.map(dict(zip(LABELS, range(6))))
    require(values.notna().all(), 'PAD1 probe known business labels')
    return values.to_numpy(int)


def _root(matrix, power):
    ev, vectors = torch.linalg.eigh((matrix + matrix.T) / 2)
    require(bool((ev > 0).all()), 'PAD1 original probe CORAL audit SPD')
    return (vectors * ev.pow(power)) @ vectors.T


def original_risk_arrays(r, scope, model):
    """Replay original deterministic preprocessing; never install a new scale.

    CMB coordinate caches are not historically anchored.  Only authenticated
    source/C post packages are read here, then their original mathematics is
    recomputed for audit and checked against the immutable probe coordinates.
    """
    source_contents = sorted(set(r['train_contents']) - set(scope['held_contents']))
    require(len(source_contents) == 20 and len(scope['train_contents']) == 12,
            'PAD1 original probe twenty-source/twelve-C contents')
    source = _post(r, 'source-post', source_contents)
    cp = _post(r, 'C-post', scope['train_contents'])
    raw, cr = tensor(source[POS]), tensor(cp[POS])
    population = torch.cat([raw, cr])
    mu = population.mean(0)
    sd = population.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    relative(mu, model['mu'], 'PAD1 original probe mean replay', tol=1e-10)
    relative(scale, model['scale'], 'PAD1 original probe scale replay', tol=1e-10)
    x, cx = (raw - mu) / scale, (cr - mu) / scale
    eye = torch.eye(167, device=x.device, dtype=torch.float64)
    bm = cx.mean(0)
    bc = (cx - bm).T @ (cx - bm) / (len(cx) - 1)
    right = _root(bc + eye, .5)
    sy, cy = _labels(source), _labels(cp)
    labels = sorted(set(cy.tolist()))
    require(len(labels) == 4, 'PAD1 original probe four C business support')
    aux = x.clone()
    for protocol in sorted(source.protocol.unique()):
        ix = np.flatnonzero(source.protocol.eq(protocol).to_numpy())
        a = x[ix][np.isin(sy[ix], labels)]
        am = a.mean(0)
        ac = (a - am).T @ (a - am) / (len(a) - 1)
        matrix = _root(ac + eye, -.5) @ right
        aux[ix] = (x[ix] - am) @ matrix + bm
    use = np.flatnonzero(np.isin(sy, r['missing']))
    require(len(source) == 240 and len(cp) == 48 and len(use) == 96,
            'PAD1 frozen probe original C48 plus source-U96 risk')
    xx = torch.cat([cx, aux[use]])
    yy = tensor(np.r_[cy, sy[use]], torch.long)
    mass = torch.empty(len(yy), device=xx.device, dtype=torch.float64)
    for label in range(6):
        selected = yy == label
        expected = 48 if label in r['missing'] else 12
        require(int(selected.sum()) == expected, 'PAD1 probe original per-class row counts')
        mass[selected] = 1. / (6 * expected)
    require(abs(float(mass.sum()) - 1.) <= 1e-12, 'PAD1 probe original risk total mass')
    return xx, yy, mass, mu, scale


def _fingerprint(x, y, mass, mu, scale, t):
    digest = hashlib.sha256()
    for name, value in [('x', x), ('y', y), ('mass', mass), ('mu', mu), ('scale', scale)]:
        digest.update(name.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(str(float(t)).encode())
    return digest.hexdigest()


def load(r, scope, coordinates, *, replay_risk=True):
    guard()
    registered = {row['id']: row for row in contract()['roles']}
    require(r['id'] in registered and r == registered[r['id']]
            and scope in contract()['scope_dag'][r['id']]['heads']
            and scope['role_id'] == r['id'], 'PAD1 immutable probe role/scope capability')
    require(scope.get('kind', scope.get('type')) == 'content', 'PAD1 no business-out six-class probe')
    found = [f for f in r['C_folds'] if int(f['index']) == int(scope['index'])]
    require(len(found) == 1 and set(found[0]['train_contents']) == set(scope['train_contents'])
            and set(found[0]['held_contents']) == set(scope['held_contents']), 'PAD1 exact probe exclusion scope')
    asset = contract()['probe_assets'][r['id']][scope['id']]
    model_path = ROOT / asset['model_path']
    metadata_path = ROOT / asset.get('metadata', asset.get('metadata_path', str(model_path.with_suffix('.json'))))
    replay_path, complete = ROOT / asset['replay_path'], ROOT / asset['complete_path']
    for path in [model_path, metadata_path, replay_path, complete]:
        old_file(path, 'PAD1 authenticated original MGD scope probe')
    receipt = sealed(complete)
    require(receipt.get('role_id') == r['id'] and int(receipt.get('fold', -1)) == int(scope['index'])
            and rel(model_path) in receipt['files'] and rel(replay_path) in receipt['files'],
            'PAD1 original probe producer scope binding')
    metadata, replay = read(metadata_path), read(replay_path)
    require(metadata['role_id'] == r['id'] and int(metadata['fold']) == int(scope['index'])
            and metadata['training_rows'] == 144 and metadata['C_rows'] == 48
            and metadata['source_U_rows'] == 96 and metadata['full_C_delta_used'] is False
            and float(metadata['t']) == float(r['ptp_t']) and metadata['optimizer']['accepted'],
            'PAD1 original six-class post-only probe contract')
    require(replay['role_id'] == r['id'] and int(replay['fold']) == int(scope['index'])
            and replay['held_training_reads'] == replay['target_U_reads'] == 0
            and replay['full_C_delta_used'] is False and float(replay['max_gradient']) <= 1e-5
            and float(replay['objective_replay_error']) < 1e-10
            and float(replay['gradient_replay_error']) < 1e-10,
            'PAD1 authenticated original probe numerical/permission replay')
    original = artifact(model_path)
    model = {name: original[name] for name in ['weight', 'bias', 'mu', 'scale']}
    for name, shape in [('weight', (6, 167)), ('bias', (6,)), ('mu', (167,)), ('scale', (167,))]:
        value = model[name]
        require(torch.is_tensor(value) and value.shape == shape and value.dtype == torch.float64
                and value.is_cuda and bool(torch.isfinite(value).all()), 'PAD1 CUDA64 frozen probe ' + name)
    require(bool((model['scale'] > 0).all()), 'PAD1 positive frozen probe scale')
    relative(model['mu'], coordinates['mu'], 'PAD1 same-scope probe mean compatibility', tol=1e-10)
    relative(model['scale'], coordinates['scale'], 'PAD1 same-scope probe scale compatibility', tol=1e-10)
    provenance = dict(version=VERSION, role_id=r['id'], scope_id=scope['id'],
        model_path=rel(model_path), model_sha256=metadata['sha256'], reused=True, new_probe_fits=0,
        held_contents=scope['held_contents'], train_contents=scope['train_contents'],
        coordinate_exact=bool(torch.equal(model['mu'], coordinates['mu'])
                              and torch.equal(model['scale'], coordinates['scale'])),
        original_replay_authenticated=True, original_risk_recomputed=False,
        H_reads=0, target_U_training_numeric_reads=0)
    if replay_risk:
        import numeric
        x, y, mass, mu, scale = original_risk_arrays(r, scope, model)
        fingerprint = _fingerprint(x, y, mass, mu, scale, metadata['t'])
        require(fingerprint == metadata['fingerprint'] == replay['fingerprint'],
                'PAD1 frozen probe original risk fingerprint')
        theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
        _, _, audit = numeric.audit(theta, x, y, mass, float(metadata['t']))
        require(float(audit['max_gradient']) <= 1e-5
                and float(audit['objective_replay_error']) < 1e-10
                and float(audit['gradient_replay_error']) < 1e-10
                and abs(float(audit['objective']) - float(metadata['optimizer']['objective'])) < 1e-10,
                'PAD1 frozen probe original risk acceptance')
        provenance.update(original_risk_recomputed=True, risk_fingerprint=fingerprint,
            training_rows=144, C_rows=48, source_U_rows=96,
            preprocessing_reconstruction='audit-only; frozen probe/prediction coordinates remain authoritative',
            numerical_audit=audit)
    model.update(provenance=provenance, t=float(metadata['t']))
    return model


def _logits(raw, model):
    return ((raw - model['mu']) / model['scale']) @ model['weight'].T + model['bias']


def score_group(meta, raw_views, truth_raw, correction, coordinates, model, key):
    """All-recipient/donor task costs, and full mean/view CE and five margins."""
    meta = pd.DataFrame(meta).reset_index(drop=True)
    n = len(meta)
    scale = coordinates['scale']
    mean = raw_views.mean(1)
    error = (truth_raw - mean) / scale
    effective = model['weight'] * (scale / model['scale'])[None, :]
    projection = torch.eye(6, device=effective.device, dtype=effective.dtype) - effective.new_ones((6, 6)) / 6
    residual = error[:, None, :] - correction[None, :, :]
    task_delta = residual @ effective.T @ projection
    costs = task_delta.square().sum(2)
    shifted_mean = mean[:, None, :] + scale * correction[None, :, :]
    mean_scores = _logits(shifted_mean, model)
    truth_scores = _logits(truth_raw, model)
    direct = truth_scores[:, None, :] - mean_scores
    direct = direct - direct.mean(2, keepdim=True)
    relative(task_delta, direct, 'PAD1 effective probe coordinates versus raw score differences', tol=1e-10)
    view_scores = _logits(raw_views[:, None, :, :] + scale * correction[None, :, None, :], model)
    tasks, parents, margins = [], [], []
    require('label_id' in meta, 'PAD1 content diagnostic true business identity')
    labels = _labels(meta)
    require(len(set(labels.tolist())) == 1, 'PAD1 content group has one known business')
    truth_logp = truth_scores.log_softmax(1)
    mean_logp = mean_scores.log_softmax(2)
    view_logp = view_scores.log_softmax(3)
    for i in range(n):
        y = int(labels[i])
        for j in range(n):
            basic = dict(key, recipient=str(meta.iloc[i].local_visit), donor=str(meta.iloc[j].local_visit),
                recipient_content=str(meta.iloc[i].content_id), donor_content=str(meta.iloc[j].content_id),
                identity=i == j, baseline_kind='unshifted_M8', class_id=y,
                probe_path=model['provenance']['model_path'])
            tasks.append(dict(basic, task_score_squared_sum=float(costs[i, j]),
                centered_logit_error=task_delta[i, j].detach().cpu().tolist(),
                parent_mean_CE=float(-mean_logp[i, j, y]),
                eight_view_mean_CE=float(-view_logp[i, j, :, y].mean()),
                truth_post_CE=float(-truth_logp[i, y]), PP_absolute_status='NA_no_scope_PP_shift'))
            for competitor in range(6):
                if competitor == y:
                    continue
                predicted = mean_scores[i, j, y] - mean_scores[i, j, competitor]
                actual = truth_scores[i, y] - truth_scores[i, competitor]
                margins.append(dict(basic, competitor=competitor, predicted_margin=float(predicted),
                    truth_margin=float(actual), margin_error=float(predicted - actual),
                    eight_view_mean_margin=float((view_scores[i, j, :, y]
                                                   - view_scores[i, j, :, competitor]).mean())))
        zero_scores = _logits(mean[i], model)
        parents.append(dict(key, local_visit=str(meta.iloc[i].local_visit),
            content_id=str(meta.iloc[i].content_id), baseline_kind='unshifted_M8', class_id=y,
            zero_task_score_squared_sum=float(((truth_scores[i] - zero_scores)
                - (truth_scores[i] - zero_scores).mean()).square().sum()),
            zero_parent_mean_CE=float(-zero_scores.log_softmax(0)[y]),
            zero_eight_view_mean_CE=float(-_logits(raw_views[i], model).log_softmax(1)[:, y].mean()),
            truth_post_CE=float(-truth_logp[i, y]), PP_absolute_status='NA_no_scope_PP_shift'))
    return tasks, parents, margins


def synthetic_test():
    n = 4
    mu = torch.linspace(-.2, .3, 167, dtype=torch.float64)
    scale = torch.linspace(.5, 2., 167, dtype=torch.float64)
    probe_scale = scale * 1.2
    model = dict(mu=mu + .1, scale=probe_scale,
        weight=torch.sin(torch.arange(6 * 167, dtype=torch.float64).reshape(6, 167) / 70),
        bias=torch.arange(6, dtype=torch.float64) / 5,
        provenance=dict(model_path='synthetic-frozen-probe'))
    raw = torch.arange(n * 8 * 167, dtype=torch.float64).reshape(n, 8, 167) / 1000
    truth = raw.mean(1) + .1
    d = torch.cos(torch.arange(n * 167, dtype=torch.float64).reshape(n, 167) / 30)
    d -= d.mean(0)
    meta = pd.DataFrame([dict(local_visit=str(i), content_id='c', label_id=LABELS[0]) for i in range(n)])
    tasks, parents, margins = score_group(meta, raw, truth, d, dict(mu=mu, scale=scale), model, {})
    require(len(tasks) == 16 and len(parents) == 4 and len(margins) == 80,
            'PAD1 complete synthetic task/parent/five-margin coverage')
    return dict(passed=True, coordinate_expression_replay=True, task_rows=16, margin_rows=80,
                data_reads=0, new_fits=0, H_reads=0)
