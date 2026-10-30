"""Pure PTP1 parent averaging, hierarchical means, and matched LR material.

All numerical reductions use CUDA float64.  Membership and identity columns
are consumed only to implement the frozen training weights; no file, package,
query, or H access is performed here.
"""
from common import *

IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']


def _values(frame, values=None):
    require(isinstance(frame, pd.DataFrame) and len(frame) > 0
            and all(c in frame for c in IDENTITY), 'PTP1 prototype identity missing')
    require(not frame[IDENTITY].isna().any().any(), 'PTP1 prototype identity is null')
    if values is None:
        require(all(c in frame for c in REPCOLS), 'PTP1 prototype coordinates missing')
        values = tensor(frame[REPCOLS])
    require(torch.is_tensor(values) and values.is_cuda and values.dtype == torch.float64
            and values.shape == (len(frame), len(REPCOLS))
            and bool(torch.isfinite(values).all()), 'PTP1 prototype CUDA64 coordinates')
    require(frame.groupby('content_id').label_id.nunique().eq(1).all(),
            'PTP1 prototype content has conflicting labels')
    truths(frame)
    return values


def _parents(frame):
    require('view' not in frame and frame.visit_token.is_unique,
            'PTP1 parent averaging required before hierarchical means')


def _content_mass(frame):
    counts = frame.groupby('content_id', sort=True).size()
    mass = frame.content_id.map((1./(len(counts)*counts)).to_dict()).to_numpy(float)
    require(np.isfinite(mass).all() and abs(float(mass.sum())-1) <= 1e-12,
            'PTP1 prototype content/repeat weights')
    return tensor(mass)


def partial_means(frame, values=None):
    """Return class -> mean with deployment/content/repeat equal weighting."""
    values = _values(frame, values)
    _parents(frame)
    y = truths(frame)
    result = {}
    for label in sorted(set(y.tolist())):
        pvalues = []
        for proto in sorted(frame.loc[y == label, 'protocol'].unique()):
            ix = np.flatnonzero((y == label)&frame.protocol.eq(proto).to_numpy())
            pvalues.append(_content_mass(frame.iloc[ix])@values[ix])
        require(len(pvalues) > 0, 'PTP1 empty deployment class')
        result[int(label)] = torch.stack(pvalues).mean(0)
    return result


def class_means(frame, values=None):
    """Return the ordered six-class CUDA [6,167] matrix."""
    partial = partial_means(frame, values)
    require(set(partial) == set(range(6)), 'PTP1 six class centers required')
    return torch.stack([partial[y] for y in range(6)])


def content_means(frame, values=None):
    """Return content -> mean, deployment equal then within-content repeats."""
    values = _values(frame, values)
    _parents(frame)
    result = {}
    for content in sorted(frame.content_id.unique()):
        pvalues = []
        for proto in sorted(frame.loc[frame.content_id.eq(content), 'protocol'].unique()):
            ix = np.flatnonzero(frame.content_id.eq(content).to_numpy()
                                & frame.protocol.eq(proto).to_numpy())
            pvalues.append(values[ix].mean(0))
        result[str(content)] = torch.stack(pvalues).mean(0)
    return result


def parent_average(views):
    """Average only after every parent's complete views 0..7 are available."""
    values = _values(views)
    require('view' in views and not views.duplicated(['visit_token', 'view']).any(),
            'PTP1 duplicate or absent generated view index')
    require(views.groupby('visit_token')[IDENTITY[1:]].nunique().eq(1).all().all(),
            'PTP1 parent spans incompatible source identities')
    result, metadata = [], []
    for parent, ix0 in views.groupby('visit_token', sort=False).indices.items():
        ix = np.asarray(ix0, dtype=int)
        sub = views.iloc[ix]
        require(len(ix) == 8 and sorted(sub.view.tolist()) == list(range(8)),
                'PTP1 each parent must contain exactly eight complete generated visits')
        result.append(values[ix].mean(0))
        metadata.append({c: sub.iloc[0][c] for c in IDENTITY})
    averaged = torch.stack(result).detach().cpu().numpy()
    frame = pd.concat([pd.DataFrame(metadata, columns=IDENTITY),
                       pd.DataFrame(averaged, columns=REPCOLS)], axis=1)
    require(frame.visit_token.is_unique and len(frame)*8 == len(views),
            'PTP1 averaged parent coverage')
    return frame


def matched_material(r, s, views_P, delta_raw, means_std):
    """The prescribed 832-row real-C plus shifted-U material, never small slots.

    Per class, generated views share the mass of 48 independent source parents;
    C real visits have class mass 1/6.  The empirical class means must reproduce
    P-Proto-Cal in the exact same complete-scope coordinate system.
    """
    require(r['kind'] == 'outer' and len(r['sources']) == 3,
            'PTP1 matched LR is formal-scope only')
    u = set(map(int, r['missing']))
    require(len(u) == 2, 'PTP1 two U classes required')
    all_values = _values(views_P)
    averaged = parent_average(views_P)
    require(len(averaged) == 288 and set(averaged.protocol) == set(r['sources']),
            'PTP1 complete P source parent coverage changed')
    require(averaged.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'PTP1 complete P repeats changed')
    require(set(averaged.content_id) == set(r['train_contents'])
            and not set(averaged.content_id)&set(r['validation_contents']),
            'PTP1 matched generated content scope')
    cp = s['cp']
    cp_values = tensor(cp[REPCOLS])
    cy = truths(cp)
    vy = truths(views_P)
    ay = truths(averaged)
    require(len(cp) == 64 and cp.visit_token.is_unique
            and set(cp.protocol) == {r['target']}
            and set(cp.content_id) == set(r['C_contents'])
            and set(cy) == set(range(6))-u, 'PTP1 matched real C membership')
    require(cp.groupby('content_id').size().eq(4).all(),
            'PTP1 matched C repeats changed')
    require(delta_raw.shape == (len(REPCOLS),) and delta_raw.is_cuda
            and delta_raw.dtype == torch.float64 and bool(torch.isfinite(delta_raw).all()),
            'PTP1 matched shift must be CUDA64 original representation units')
    require(means_std.shape == (6, len(REPCOLS)) and means_std.is_cuda
            and means_std.dtype == torch.float64, 'PTP1 matched means coordinates')
    selected = np.flatnonzero(np.isin(vy, list(u)))
    shifted = all_values[selected]+delta_raw
    y = tensor(np.r_[cy, vy[selected]], torch.long)
    raw = torch.cat([cp_values, shifted])
    mass_C = np.empty(len(cp), dtype=float)
    mass_U = np.empty(len(selected), dtype=float)
    for label in range(6):
        if label in u:
            parents = averaged.loc[ay == label]
            require(len(parents) == 48 and parents.groupby('protocol').size().eq(16).all(),
                    'PTP1 matched U class must have 48 parents')
            ii = np.flatnonzero(vy[selected] == label)
            require(len(ii) == 48*8, 'PTP1 matched U view count')
            mass_U[ii] = 1/(6*48*8)
        else:
            ii = np.flatnonzero(cy == label)
            require(len(ii) == 16, 'PTP1 matched C class must have 16 visits')
            mass_C[ii] = 1/(6*16)
    mass = tensor(np.r_[mass_C, mass_U])
    x = (raw-s['mu'])/s['scale']
    require(len(x) == 832 and bool((mass > 0).all())
            and abs(float(mass.sum())-1) <= 1e-12, 'PTP1 matched row/total mass')
    class_mass = F.one_hot(y, 6).to(mass.dtype).T@mass
    require(float((class_mass-1/6).abs().max()) <= 1e-12,
            'PTP1 matched equal class mass')
    replay = torch.stack([(mass[y == label]@x[y == label])*6 for label in range(6)])
    absolute_error = (replay-means_std).abs().amax(1)
    denominator = means_std.abs().amax(1).clamp_min(1.)
    relative_error = absolute_error/denominator
    require(float(relative_error.max()) <= 1e-10,
            'PTP1 matched LR class means do not reproduce calibrated P prototypes')
    audit = dict(passed=True, training_rows=832, real_C_visits=64,
                 generated_U_parents=96, views_per_parent=8, generated_U_rows=768,
                 total_mass=float(mass.sum()), class_mass=class_mass.detach().cpu().tolist(),
                 class_mean_absolute_errors=absolute_error.detach().cpu().tolist(),
                 class_mean_relative_errors=relative_error.detach().cpu().tolist(),
                 class_mean_relative_error_max=float(relative_error.max()),
                 weighting='class1/6-Cvisit1/16-Uparent1/48-view1/8',
                 unchanged_small_risk=False, row_order='real-C-then-source-U-views')
    return dict(x=x, y=y, mass=mass, mu=s['mu'], scale=s['scale']), audit
