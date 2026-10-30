"""MPD1 immutable, training-only distribution material reconstruction.

This module never reads H or source queries, never loads a drift kernel and
never generates a new view.  Existing PTP1 coordinates and CC1 M8 views are
the authority.  Identity columns are used only for authorized training
membership, balanced aggregation and the registered random-group control;
they are not part of the numerical scoring interface.
"""
from common import *
import hashlib


RANDOM_SEEDS = (20261024, 20261025, 20261026)
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']
OLD_ARMS = {'P': 'P-Proto-Cal', 'G': 'G-Proto-Cal',
            'Post': 'Post-Proto-Cal', 'Raw': 'RawPre-Proto-Cal'}


def _truth(frame):
    mapped = frame.label_id.map(dict(zip(LABELS, range(6))))
    require(not mapped.isna().any(), 'MPD1 unknown material business')
    return mapped.to_numpy(int)


def _finite(value, shape=None):
    require(torch.is_tensor(value) and value.is_cuda
            and value.dtype == torch.float64
            and bool(torch.isfinite(value).all()), 'MPD1 expected finite CUDA64 tensor')
    if shape is not None:
        require(tuple(value.shape) == tuple(shape), 'MPD1 material tensor shape')
    return value


def _relative(actual, reference, message, tolerance=1e-10):
    require(tuple(actual.shape) == tuple(reference.shape), message+' shape')
    error = float((actual-reference).abs().max()
                  / reference.abs().max().clamp_min(1.))
    require(error <= tolerance, message)
    return error


def _whiten(chol, values):
    _finite(values)
    result = torch.linalg.solve_triangular(chol, values.T, upper=False).T
    return _finite(result)


def _content_token(value):
    return hashlib.sha256(('pq-content:'+str(value)).encode()).hexdigest()


def _check_real(frame, r, name):
    require(isinstance(frame, pd.DataFrame) and len(frame) > 0
            and all(key in frame for key in IDENTITY+REPCOLS),
            'MPD1 real package schema')
    require(not frame[IDENTITY].isna().any().any()
            and frame.visit_token.is_unique, 'MPD1 real parent identity')
    require(frame.groupby('content_id').label_id.nunique().eq(1).all(),
            'MPD1 real content business conflict')
    contents = r['C_contents'] if name == 'C-post' else r['train_contents']
    protocols = {r['target']} if name == 'C-post' else set(r['sources'])
    require(set(frame.content_id) == set(contents)
            and set(frame.protocol) == protocols, 'MPD1 real package scope')
    require(frame.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'MPD1 real content repetition completeness')
    expected = len(contents)*len(protocols)*4
    require(len(frame) == expected, 'MPD1 real package row coverage')
    expected_y = set(range(6))-set(map(int, r['missing'])) if name == 'C-post' else set(range(6))
    require(set(_truth(frame)) == expected_y, 'MPD1 real business support')
    _finite(tensor(frame[REPCOLS]), (expected, 167))


def _matrix_root(matrix, power):
    eigenvalues, vectors = torch.linalg.eigh((matrix+matrix.T)/2)
    require(bool((eigenvalues > 0).all()), 'MPD1 original CORAL matrix not SPD')
    return (vectors*eigenvalues.pow(power))@vectors.T


def _post_coral(source, cp, mu, scale):
    """Exact PTP1 coordinates.fit algebra, with no reads or fitted policy choice."""
    raw, craw = tensor(source[REPCOLS]), tensor(cp[REPCOLS])
    joined = torch.cat([raw, craw])
    reconstructed_mu = joined.mean(0)
    sd = joined.std(0, unbiased=False)
    reconstructed_scale = torch.where(sd <= 1e-12, 1., sd)
    errors = dict(mu_replay_error=_relative(reconstructed_mu, mu, 'MPD1 old mu replay'),
                  scale_replay_error=_relative(reconstructed_scale, scale, 'MPD1 old scale replay'))
    # Use the original operation order, then return original Z167-POS units.
    x = (raw-reconstructed_mu)/reconstructed_scale
    cx = (craw-reconstructed_mu)/reconstructed_scale
    out = x.clone()
    eye = torch.eye(167, device=x.device, dtype=x.dtype)
    bm = cx.mean(0)
    bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
    right = _matrix_root(bc+eye, .5)
    sy, cy = _truth(source), _truth(cp)
    c_labels = np.unique(cy)
    for protocol in sorted(source.protocol.unique()):
        ix = np.flatnonzero(source.protocol.eq(protocol).to_numpy())
        a = x[ix][np.isin(sy[ix], c_labels)]
        require(len(a) > 1, 'MPD1 empty original CORAL C support')
        am = a.mean(0)
        ac = (a-am).T@(a-am)/(len(a)-1)
        matrix = _matrix_root(ac+eye, -.5)@right
        out[ix] = (x[ix]-am)@matrix+bm
    return _finite(out*reconstructed_scale+reconstructed_mu), errors


def _source_model(r, gamma):
    require(gamma is not None and float(gamma) in (.25, .5, .75, 1.),
            'MPD1 source role requires frozen parent gamma')
    parent_marker(PTP/'selection/candidates/complete.json')
    path = PTP/'selection/candidates'/r['id']/('gamma-'+str(float(gamma))+'.pt')
    model = parent_artifact(path)
    meta = read(path.with_suffix('.json'))
    require(meta['role_id'] == r['id'] and meta['arm'] == 'Post-Proto-Cal'
            and float(meta['gamma']) == float(gamma), 'MPD1 source candidate identity')
    return {'Post': model}


def _parents(views, r):
    require(all(key in views for key in IDENTITY+REPCOLS+['view']),
            'MPD1 generated view schema')
    require(not views[IDENTITY+['view']].isna().any().any()
            and not views.duplicated(['visit_token', 'view']).any(),
            'MPD1 duplicate generated view')
    require(set(views.protocol) == set(r['sources'])
            and set(views.content_id) == set(r['train_contents']),
            'MPD1 generated source scope')
    by_parent = views.groupby('visit_token', sort=False)
    require(by_parent[IDENTITY[1:]].nunique().eq(1).all().all()
            and by_parent.size().eq(8).all()
            and by_parent.view.apply(lambda v: sorted(v.tolist()) == list(range(8))).all(),
            'MPD1 complete eight-view parents')
    parents = by_parent[IDENTITY[1:]].first().reset_index()
    require(len(views) == len(parents)*8
            and len(parents) == len(r['sources'])*len(r['train_contents'])*4
            and parents.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'MPD1 generated parent coverage')
    return parents


def _support(values, labels, mass):
    values = _finite(values)
    labels = torch.as_tensor(np.asarray(labels), device=device(), dtype=torch.long)
    mass = tensor(mass)
    require(len(values) == len(labels) == len(mass) and values.shape[1] == 167,
            'MPD1 support row shape')
    require(bool((mass > 0).all()) and bool(torch.isfinite(mass).all()),
            'MPD1 support positive finite mass')
    for y in range(6):
        require(bool((labels == y).any())
                and abs(float(mass[labels == y].sum())-1) <= 1e-12,
                'MPD1 per-class support mass')
    return dict(values=values, labels=labels, mass=mass)


def _reduce_material(r, name, frame, raw, model, mu, scale, chol):
    """Return all three supports and independent same-mean/moment diagnostics."""
    raw = _finite(raw, (len(frame), 167))
    y = _truth(frame)
    require(set(y) == set(range(6)), 'MPD1 material six classes')
    counts = np.bincount(y, minlength=6)
    within_mass = 1./counts[y]
    standard = (raw-mu)/scale
    white = _whiten(chol, standard)
    one_standard = _finite(model['means'], (6, 167))
    one_raw = one_standard*scale+mu
    one_white = _whiten(chol, one_standard)
    content_raw, content_standard, content_white, content_labels = [], [], [], []
    content_ids = []
    audits, moments = [], []
    ncontent = 4 if r['kind'] == 'outer' else 3
    uclasses = set(map(int, r['missing']))
    for label in range(6):
        ix = np.flatnonzero(y == label)
        class_frame = frame.iloc[ix]
        ids = sorted(class_frame.content_id.unique())
        require(len(ids) == ncontent, 'MPD1 material content support')
        expected_parents = ncontent*4*(len(r['sources']) if label in uclasses else 1)
        nviews = 8 if name in {'P', 'G'} and label in uclasses else 1
        require(len(ix) == expected_parents*nviews
                and class_frame.visit_token.nunique() == expected_parents,
                'MPD1 material parent/view class count')
        if label in uclasses:
            require(set(class_frame.protocol) == set(r['sources']),
                    'MPD1 U source deployment composition')
        else:
            require(set(class_frame.protocol) == {r['target']}, 'MPD1 C target deployment')
        raw_centers, std_centers, white_centers = [], [], []
        membership = np.empty(len(ix), dtype=int)
        for group_index, content in enumerate(ids):
            local = np.flatnonzero(class_frame.content_id.eq(content).to_numpy())
            ci = ix[local]
            require(len(ci) == len(ix)//ncontent, 'MPD1 unequal content support')
            raw_centers.append(raw[ci].mean(0))
            std_centers.append(standard[ci].mean(0))
            white_centers.append(white[ci].mean(0))
            membership[local] = group_index
            content_ids.append(str(content))
            content_labels.append(label)
        rawc, stdc, whitec = map(torch.stack, (raw_centers, std_centers, white_centers))
        content_raw.extend(raw_centers)
        content_standard.extend(std_centers)
        content_white.extend(white_centers)
        errors = {}
        for coordinate, values, centers, reference in (
                ('raw', raw, rawc, one_raw[label]),
                ('standard', standard, stdc, one_standard[label]),
                ('white', white, whitec, one_white[label])):
            errors[coordinate+'_EMP_mean_error'] = _relative(
                values[ix].mean(0), reference, 'MPD1 '+name+' '+coordinate+' EMP mean')
            errors[coordinate+'_CONTENT_mean_error'] = _relative(
                centers.mean(0), reference, 'MPD1 '+name+' '+coordinate+' CONTENT mean')
        # Population moments in the single shared whitened coordinate system.
        mean = white[ix].mean(0)
        total_diag = (white[ix]-mean).square().mean(0)
        between_diag = (whitec-mean).square().mean(0)
        membership_tensor = torch.as_tensor(membership, device=device(), dtype=torch.long)
        within_diag = (white[ix]-whitec[membership_tensor]).square().mean(0)
        moment_error = _relative(total_diag, between_diag+within_diag,
                                 'MPD1 population within/between decomposition')
        audits.append(dict(role_id=r['id'], material=name, class_id=label,
                           C_or_U='U' if label in uclasses else 'C',
                           points=len(ix), independent_parents=expected_parents,
                           contents=ncontent, views_per_parent=nviews,
                           per_point_class_mass=float(1./len(ix)),
                           class_mass=float(within_mass[ix].sum()),
                           class_prior=1/6, **errors))
        moments.append(dict(role_id=r['id'], material=name, class_id=label,
                            coordinate='PTP1-shared-metric-whitened', population=True,
                            total_trace=float(total_diag.sum()),
                            between_content_trace=float(between_diag.sum()),
                            within_content_trace=float(within_diag.sum()),
                            total_diagonal=total_diag.cpu().tolist(),
                            between_content_diagonal=between_diag.cpu().tolist(),
                            within_content_diagonal=within_diag.cpu().tolist(),
                            decomposition_relative_error=moment_error))
    supports = dict(ONE=_support(one_white, range(6), np.ones(6)),
                    CONTENT=_support(torch.stack(content_white), content_labels,
                                     np.full(6*ncontent, 1/ncontent)),
                    EMP=_support(white, y, within_mass))
    metadata = frame[IDENTITY+['view']].copy().reset_index(drop=True)
    metadata = metadata.rename(columns={'visit_token': 'parent_token',
                                       'label_id': 'business_label',
                                       'protocol': 'source_deployment'})
    metadata['class_id'] = y
    metadata['content_token'] = metadata.content_id.map(_content_token)
    metadata['within_class_mass'] = within_mass
    metadata['role_id'], metadata['material'] = r['id'], name
    return supports, audits, moments, metadata, raw


def _random_groups(r, frame, raw, one, mu, scale, chol, seed):
    """Balanced parent partitions; all eight generated views move together."""
    y = _truth(frame)
    uclasses = set(map(int, r['missing']))
    centers, labels, partition = [], [], []
    for label in range(6):
        is_u = label in uclasses
        selected = frame.iloc[np.flatnonzero(y == label)]
        assigned = {}
        for proto in sorted(selected.protocol.unique()):
            parents = sorted(selected.loc[selected.protocol.eq(proto), 'visit_token'].unique())
            require(len(parents) == 16, 'MPD1 RAND sixteen parents per stratum')
            namespace = f'MPD1-RAND-v1:{seed}:{r["id"]}:{label}:{proto}'
            generator_seed = int.from_bytes(hashlib.sha256(namespace.encode()).digest()[:8], 'little')
            rng = np.random.default_rng(generator_seed)
            for position, index in enumerate(rng.permutation(len(parents))):
                parent = parents[int(index)]
                group = position//4
                assigned[str(parent)] = group
                partition.append(dict(role_id=r['id'], seed=int(seed), class_id=label,
                                      parent_token=str(parent), source_deployment=str(proto),
                                      group=group, source_stratum_parents=16,
                                      group_parent_mass=(1/12 if is_u else 1/4)))
        class_positions = np.flatnonzero(y == label)
        for group in range(4):
            ix = np.asarray([i for i in class_positions
                             if assigned[str(frame.iloc[i].visit_token)] == group], dtype=int)
            require(len(ix) == (96 if is_u else 4), 'MPD1 RAND complete group rows')
            sub = frame.iloc[ix]
            require(sub.visit_token.nunique() == (12 if is_u else 4),
                    'MPD1 RAND parent not split')
            require(sub.groupby('protocol').visit_token.nunique().eq(4).all(),
                    'MPD1 RAND source composition')
            centers.append(((raw[ix]-mu)/scale).mean(0))
            labels.append(label)
    support = _support(_whiten(chol, torch.stack(centers)), labels, np.full(24, .25))
    for label in range(6):
        _relative(support['values'][support['labels'] == label].mean(0), one['values'][label],
                  'MPD1 RAND original mean preservation')
    return support, partition


@torch.no_grad()
def build_role(r, gamma=None):
    """Build only registered training materials; no query capability exists.

    Formal roles expose P/G/Post/Raw and three P random controls.  Source
    scopes expose Post alone and must explicitly name their parent-frozen
    gamma.  Callers seal returned tensors/records in the new namespace.
    """
    guard()
    require(r['kind'] in {'outer', 'source'}, 'MPD1 role kind')
    bundle_root = PTP/'prepared'/r['id']
    parent_marker(bundle_root/'complete.json')
    bundle = parent_artifact(bundle_root/'bundle.pt')
    if r['kind'] == 'outer':
        parent_marker(PTP/'models/complete.json')
        parent_models = {kind: parent_artifact(PTP/'models'/r['id']/(arm+'.pt'))
                         for kind, arm in OLD_ARMS.items()}
    else:
        parent_models = _source_model(r, gamma)
    authority = parent_models['P' if r['kind'] == 'outer' else 'Post']
    mu, scale = _finite(bundle['mu'], (167,)), _finite(bundle['scale'], (167,))
    require(bool((scale > 0).all()), 'MPD1 strictly positive original scale')
    covariance = _finite(authority['covariance'], (167, 167))
    require(float((covariance-covariance.T).abs().max())
            <= 1e-10*max(1., float(covariance.abs().max())), 'MPD1 original covariance symmetry')
    chol, info = torch.linalg.cholesky_ex(covariance)
    require(int(info) == 0, 'MPD1 original covariance factor failed; jitter forbidden')
    for kind, model in parent_models.items():
        require(torch.equal(model['mu'], mu) and torch.equal(model['scale'], scale)
                and torch.equal(model['covariance'], covariance),
                'MPD1 original common parameters differ '+kind)
        _relative(model['means'], bundle['means'][OLD_ARMS[kind]],
                  'MPD1 original center source agreement '+kind)
    source, cp = package(r, 'source-post'), package(r, 'C-post')
    _check_real(source, r, 'source-post')
    _check_real(cp, r, 'C-post')
    post_raw, coordinate_errors = _post_coral(source, cp, mu, scale)
    cframe = cp[IDENTITY].copy().reset_index(drop=True)
    cframe['view'] = -1
    cp_raw = tensor(cp[REPCOLS])
    uclasses = set(map(int, r['missing']))
    raw_inputs = {'Post': (source, post_raw)}
    if r['kind'] == 'outer':
        pre = package(r, 'source-pre')
        _check_real(pre, r, 'source-pre')
        raw_inputs['Raw'] = (pre, tensor(pre[REPCOLS]))
        for kind in ('P', 'G'):
            views = full_views(r, kind)
            _parents(views, r)
            raw_inputs[kind] = (views, tensor(views[REPCOLS]))
    result = dict(mu=mu, scale=scale, covariance=covariance, chol=chol,
                  materials={}, audits=[], moments=[], randoms={}, partitions=[],
                  parent_models=parent_models, material_metadata={}, material_raw={},
                  coordinate_audit=coordinate_errors, delta_raw=bundle['delta_raw'],
                  role_id=r['id'], task_kind=r['kind'])
    for kind in ('P', 'G', 'Post', 'Raw'):
        if kind not in raw_inputs:
            continue
        frame, values = raw_inputs[kind]
        selected = np.flatnonzero(np.isin(_truth(frame), list(uclasses)))
        identity = frame.iloc[selected][IDENTITY].copy().reset_index(drop=True)
        identity['view'] = (frame.iloc[selected].view.to_numpy(int)
                            if 'view' in frame else -1)
        material_frame = pd.concat([cframe, identity], ignore_index=True)
        shift = _finite(bundle['delta_raw'][kind], (167,))
        material_raw = torch.cat([cp_raw, values[selected]+shift])
        supports, audits, moments, metadata, raw = _reduce_material(
            r, kind, material_frame, material_raw, parent_models[kind], mu, scale, chol)
        result['materials'][kind] = supports
        result['audits'].extend(audits)
        result['moments'].extend(moments)
        result['material_metadata'][kind] = metadata.to_dict('records')
        result['material_raw'][kind] = raw
        if kind == 'P':
            for seed in RANDOM_SEEDS:
                support, partition = _random_groups(r, material_frame, raw,
                    supports['ONE'], mu, scale, chol, seed)
                result['randoms'][seed] = support
                result['partitions'].extend(partition)
    require(set(result['materials']) == ({'P', 'G', 'Post', 'Raw'} if r['kind'] == 'outer' else {'Post'}),
            'MPD1 material family coverage')
    return result
