"""Real-post, class/deployment/content balanced population covariance."""
from common import *


def _balanced_content_mass(frame):
    """A content has equal mass; its repeats share that mass equally."""
    require(len(frame) > 0 and not frame.content_id.isna().any(), 'Empty metric content group')
    counts = frame.groupby('content_id', sort=True).size()
    mass = frame.content_id.map((1./(len(counts)*counts)).to_dict()).to_numpy(float)
    require(np.isfinite(mass).all() and abs(float(mass.sum())-1) < 1e-12,
            'PTP1 within-deployment content mass')
    return tensor(mass)


def build(s):
    """Return Sigma_post; put inspectable group weights in s.metric_audit.

    Source and C data must be real post rows.  Only members already present in
    this authorized scope are considered.  Deployment means are removed
    separately, and no between-deployment mean variation is pooled as noise.
    """
    frame = pd.concat([s['source'], s['cp']], ignore_index=True)
    x = torch.cat([s['main'], s['C']])
    require(x.is_cuda and x.dtype == torch.float64 and len(frame) == len(x),
            'PTP1 metric coordinate alignment')
    ys = truths(frame)
    sigma = torch.zeros((x.shape[1], x.shape[1]), device=x.device, dtype=x.dtype)
    records = []
    for y in range(6):
        protocols = sorted(frame.loc[ys == y, 'protocol'].unique())
        require(len(protocols) in (2, 3, 4), 'PTP1 metric class/deployment support')
        for proto in protocols:
            ix = np.flatnonzero((ys == y)&frame.protocol.eq(proto).to_numpy())
            group = frame.iloc[ix]
            mass = _balanced_content_mass(group)
            mean = mass@x[ix]
            centered = x[ix]-mean
            group_cov = centered.T@(centered*mass[:, None])
            group_share = 1/(6*len(protocols))
            sigma += group_share*group_cov
            records.append(dict(label_id=int(y), protocol=str(proto), rows=len(ix),
                                contents=int(group.content_id.nunique()),
                                total_mass=group_share,
                                repeat_mass_min=float(mass.min()),
                                repeat_mass_max=float(mass.max()),
                                trace=float(group_cov.trace())))
    require(bool(torch.isfinite(sigma).all()), 'PTP1 nonfinite common covariance')
    error = float((sigma-sigma.T).abs().max())
    tolerance = 1e-10*max(1., float(sigma.abs().max()))
    require(error <= tolerance, 'PTP1 common covariance symmetry')
    require(abs(sum(r['total_mass'] for r in records)-1) < 1e-12,
            'PTP1 common covariance mass')
    s['metric_audit'] = dict(groups=records, denominator='population',
                             class_equal=True, deployment_within_class_equal=True,
                             symmetry_error=error, rows=len(frame),
                             trace=float(sigma.trace()),
                             tau=float(sigma.trace()/x.shape[1]))
    return sigma


def shrink(sigma, gamma):
    """Return (Sigma_gamma, audit), with no additional jitter or clipping."""
    gamma = float(gamma)
    require(gamma in (.25, .5, .75, 1.), 'PTP1 unregistered covariance shrinkage')
    require(sigma.is_cuda and sigma.dtype == torch.float64
            and sigma.ndim == 2 and sigma.shape[0] == sigma.shape[1]
            and bool(torch.isfinite(sigma).all()), 'PTP1 invalid covariance tensor')
    error = float((sigma-sigma.T).abs().max())
    tolerance = 1e-10*max(1., float(sigma.abs().max()))
    require(error <= tolerance, 'PTP1 covariance symmetry gate')
    tau = float(sigma.trace()/len(sigma))
    require(tau > 1e-12, 'PTP1 degenerate common metric; no jitter permitted')
    out = (1-gamma)*sigma+gamma*tau*torch.eye(len(sigma),
                                            device=sigma.device, dtype=sigma.dtype)
    return out, dict(gamma=gamma, tau=tau, symmetry_error=error,
                     identity_scale='trace/d', additional_jitter=0.)
