"""Training-only GBD1 material restoration from immutable MPD1 bundles.

No historical runtime, generator, raw package scanner or query reader is
called.  The original standard coordinate is restored directly from saved
raw material, not by numerically undoing MPD1 whitening.  MPD1 identity
records are audit-only and are never numerical scoring inputs.
"""
from common import *
import hashlib


MATERIALS = ('P', 'G', 'Post')
OLD_ARMS = {'P': 'P-Proto-Cal', 'G': 'G-Proto-Cal', 'Post': 'Post-Proto-Cal'}


def _finite(x, shape=None):
    require(torch.is_tensor(x) and x.is_cuda and x.dtype == torch.float64
            and bool(torch.isfinite(x).all()), 'GBD1 finite CUDA64 material required')
    if shape is not None:
        require(tuple(x.shape) == tuple(shape), 'GBD1 material shape mismatch')
    return x


def _relative(actual, expected, description):
    require(tuple(actual.shape) == tuple(expected.shape), description+' shape')
    value = float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.))
    require(value <= 1e-10, description)
    return value


def _white(x, chol):
    return torch.linalg.solve_triangular(chol, x.T, upper=False).T


def _fingerprint(x, y, mass, mu, scale, t):
    h = hashlib.sha256()
    for key, value in [('x', x), ('y', y), ('mass', mass), ('mu', mu), ('scale', scale)]:
        h.update(key.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(str(float(t)).encode())
    return h.hexdigest()


def _dataset(r, m, parent):
    mu, scale, chol = parent['mu'], parent['scale'], parent['chol']
    raw = _finite(parent['material_raw'][m])
    records = parent['material_metadata'][m]
    require(isinstance(records, list) and len(records) == len(raw),
            'GBD1 material metadata row coverage')
    members = pd.DataFrame(records)
    mandatory = ['parent_token', 'source_deployment', 'content_id', 'business_label',
                 'class_id', 'view', 'within_class_mass', 'role_id', 'material']
    require(all(c in members for c in mandatory) and not members[mandatory].isna().any().any(),
            'GBD1 material lineage schema')
    require(set(members.role_id) == {r['id']} and set(members.material) == {m},
            'GBD1 material lineage identity')
    label_by_name = members.business_label.map(dict(zip(LABELS, range(6))))
    require(not label_by_name.isna().any()
            and np.array_equal(label_by_name.to_numpy(int), members.class_id.to_numpy(int)),
            'GBD1 material label identity')
    require(set(members.content_id) == set(r['train_contents'])
            and not set(members.content_id)&set(r['validation_contents']),
            'GBD1 material global content isolation')
    require(members.groupby('content_id').class_id.nunique().eq(1).all(),
            'GBD1 material content label conflict')
    original_emp = parent['materials'][m]['EMP']
    y = original_emp['labels']
    require(y.is_cuda and y.dtype == torch.long and y.shape == (len(raw),)
            and np.array_equal(y.cpu().numpy(), members.class_id.to_numpy(int)),
            'GBD1 original material row labels/order')
    # This is deliberately the exact historical floating-point expression.
    x = (raw-mu)/scale
    _finite(x, (len(raw), 167))
    mass = torch.empty((len(raw),), device=device(), dtype=torch.float64)
    U = set(map(int, r['missing']))
    audits, contents, content_labels, content_ids = [], [], [], []
    for label in range(6):
        take = np.flatnonzero(members.class_id.to_numpy(int) == label)
        group = members.iloc[take]
        is_u = label in U
        expected_parents = 48 if is_u else 16
        views = 8 if is_u and m in {'P', 'G'} else 1
        expected_rows = expected_parents*views
        require(len(take) == expected_rows and group.parent_token.nunique() == expected_parents,
                'GBD1 material class parent/view counts')
        require(set(group.source_deployment) == (set(r['sources']) if is_u else {r['target']}),
                'GBD1 source/target material deployment isolation')
        require(group.content_id.nunique() == 4,
                'GBD1 four training contents per business')
        if views == 8:
            require(not group.duplicated(['parent_token', 'view']).any()
                    and group.groupby('parent_token').view.apply(
                        lambda v: sorted(v.tolist()) == list(range(8))).all(),
                    'GBD1 intact generated parent views')
        else:
            require(group.parent_token.is_unique and group.view.eq(-1).all(),
                    'GBD1 real visit support identity')
        require(group.groupby(['source_deployment', 'content_id']).parent_token.nunique().eq(4).all(),
                'GBD1 source deployment/content repetition mass')
        mass[take] = 1/(6*len(take))
        for content in sorted(group.content_id.unique()):
            ix = np.flatnonzero(members.content_id.eq(content).to_numpy())
            require(len(ix) == expected_rows//4, 'GBD1 balanced content rows')
            contents.append(x[ix].mean(0))
            content_labels.append(label)
            content_ids.append(str(content))
        audits.append(dict(material=m, class_id=label, rows=len(take),
                           parents=expected_parents, contents=4, views_per_parent=views,
                           per_row_mass=float(1/(6*len(take))),
                           class_mass=float(mass[take].sum())))
    require(len(raw) == (832 if m in {'P', 'G'} else 160)
            and abs(float(mass.sum())-1) <= 1e-12,
            'GBD1 material total rows/mass')
    require(float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) <= 1e-12,
            'GBD1 equal business training mass')
    one = _finite(parent['parent_models'][m]['means'], (6, 167))
    content = torch.stack(contents)
    clabels = torch.as_tensor(content_labels, dtype=torch.long, device=device())
    original_content = parent['materials'][m]['CONTENT']
    require(torch.equal(clabels, original_content['labels']), 'GBD1 original content ordering')
    errors = dict(
        EMP_white_error=_relative(_white(x, chol), original_emp['values'],
                                  'GBD1 original EMP coordinate replay'),
        ONE_white_error=_relative(_white(one, chol), parent['materials'][m]['ONE']['values'],
                                  'GBD1 original ONE coordinate replay'),
        CONTENT_white_error=_relative(_white(content, chol), original_content['values'],
                                      'GBD1 original CONTENT coordinate replay'))
    for label in range(6):
        _relative((mass[y == label]@x[y == label])*6, one[label],
                  'GBD1 original class weighted mean')
        _relative(content[clabels == label].mean(0), one[label],
                  'GBD1 original class content mean')
    return dict(x=x, y=y, mass=mass, one=one, content=content,
                content_labels=clabels, content_mass=torch.full((24,), .25,
                    dtype=torch.float64, device=device()),
                content_ids=content_ids, members=records, audits=audits,
                coordinate_replay=errors,
                fingerprint=_fingerprint(x, y, mass, mu, scale, float(r['ptp_t'])))


@torch.no_grad()
def build_role(r):
    """Restore a registered formal scope and certify its historical P-FULL."""
    guard()
    require(r['kind'] == 'outer' and len(r['sources']) == 3,
            'GBD1 only formal training material is needed')
    root = MPD/'materials'/r['id']
    receipt = parent_marker(root/'complete.json')
    require(receipt['role_id'] == r['id'] and receipt['task_kind'] == 'outer',
            'GBD1 MPD material receipt identity')
    parent = parent_artifact(root/'bundle.pt')
    mu, scale = _finite(parent['mu'], (167,)), _finite(parent['scale'], (167,))
    require(bool((scale > 0).all()), 'GBD1 frozen scale must be positive')
    covariance = _finite(parent['covariance'], (167, 167))
    chol = _finite(parent['chol'], (167, 167))
    _relative(chol@chol.T, covariance, 'GBD1 old Cholesky covariance replay')
    datasets = {}
    for m in MATERIALS:
        guard()
        # The metadata table is producer-authenticated, not discovered by glob.
        path = old_file(root/(m+'-members.parquet'))
        disk = pd.read_parquet(path)
        records = parent['material_metadata'][m]
        original = pd.DataFrame(records)
        require(set(disk.columns) == set(original.columns)
                and disk[original.columns].equals(original),
                'GBD1 material metadata bundle/table identity')
        datasets[m] = _dataset(r, m, parent)
    t = float(r['ptp_t'])
    require(t in (0., .25, 1., 4.), 'GBD1 frozen regularization source')
    ppath = PTP/'models'/r['id']/'P-Matched-LR.pt'
    pmeta = read(old_file(ppath.with_suffix('.json')))
    pfull = parent_artifact(ppath)
    require(pmeta['role_id'] == r['id'] and pmeta['arm'] == 'P-Matched-LR'
            and pmeta['optimizer']['accepted'] and float(pmeta['t']) == t,
            'GBD1 old P-FULL identity and regularization')
    require(torch.equal(pfull['mu'], mu) and torch.equal(pfull['scale'], scale),
            'GBD1 old P-FULL input preprocessing')
    require(datasets['P']['fingerprint'] == pmeta['training_fingerprint'],
            'GBD1 old P-FULL exact training fingerprint mismatch')
    import numeric
    d = datasets['P']
    theta = torch.cat([pfull['weight'], pfull['bias'][:, None]], 1)
    _, _, audit = numeric.audit(theta, d['x'], d['y'], d['mass'], t)
    require(audit['max_gradient'] <= 1e-5
            and audit['objective_replay_error'] < 1e-10
            and audit['gradient_replay_error'] < 1e-10,
            'GBD1 old P-FULL original risk acceptance')
    saved = pmeta['optimizer']
    objective_delta = abs(audit['objective']-saved['objective'])
    gradient_delta = abs(audit['max_gradient']-saved['max_gradient'])
    require(objective_delta < 1e-10 and gradient_delta < 1e-10,
            'GBD1 old P-FULL sealed objective/gradient value replay')
    reuse = dict(passed=True, role_id=r['id'], path=rel(ppath),
                 sha256=pmeta['sha256'], t=t,
                 fingerprint=datasets['P']['fingerprint'], original_rows=len(d['x']),
                 objective_difference=objective_delta,
                 gradient_value_difference=gradient_delta, **audit,
                 no_training=True, no_generation=True, no_query_reads=True)
    return dict(role_id=r['id'], mu=mu, scale=scale, covariance=covariance,
                chol=chol, datasets=datasets, parent_models=parent['parent_models'],
                parent_supports={m: parent['materials'][m] for m in MATERIALS},
                P_full=pfull, t=t, reuse_log=reuse,
                delta_raw={m: parent['delta_raw'][m] for m in MATERIALS})
