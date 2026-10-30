"""PTP1 common real-post coordinates and frozen CC1 CORAL algebra.

The caller owns scope authorization and must filter held contents *before*
calling ``fit``.  This module neither reads packages nor chooses memberships.
The scale is an unweighted population scale; CORAL, deliberately differently,
uses the historical n-1 covariance plus an identity matrix.
"""
from common import *


def _raw(value):
    if isinstance(value, pd.DataFrame):
        require(all(k in value for k in REPCOLS), 'PTP1 representation columns missing')
        value = value[REPCOLS]
    value = value if torch.is_tensor(value) else tensor(value)
    require(value.is_cuda and value.dtype == torch.float64,
            'PTP1 coordinates require caller-authorized CUDA float64')
    require(value.ndim == 2 and value.shape[1] == len(REPCOLS)
            and bool(torch.isfinite(value).all()), 'PTP1 invalid raw coordinates')
    return value


def transform(s, raw):
    """Convert authorized raw Z167-POS rows with the frozen complete scope."""
    return (_raw(raw)-s['mu'])/s['scale']


def inverse(s, x):
    """Return original representation units, without clipping or decoding."""
    require(torch.is_tensor(x) and x.is_cuda and x.dtype == torch.float64,
            'PTP1 inverse requires CUDA float64')
    require(x.shape[-1] == len(REPCOLS) and bool(torch.isfinite(x).all()),
            'PTP1 inverse coordinates invalid')
    return x*s['scale']+s['mu']


def root(matrix, power):
    """Exactly the historical CC1 symmetric eigensystem matrix power."""
    ev, vectors = torch.linalg.eigh((matrix+matrix.T)/2)
    require(bool((ev > 0).all()), 'PTP1 CORAL covariance not SPD')
    return (vectors*ev.pow(power))@vectors.T


def fit(source, cp):
    """Fit only on provided real source-post and current C-post rows.

    A held-C fold may contain only three C businesses.  The CORAL source
    support follows the businesses actually present in ``cp`` and does not
    reintroduce the fourth held business through an outer-role label mask.
    """
    require(isinstance(source, pd.DataFrame) and isinstance(cp, pd.DataFrame),
            'PTP1 coordinate members must be explicit dataframes')
    for d, name in ((source, 'source'), (cp, 'C')):
        require(len(d) > 1 and all(k in d for k in ('protocol', 'label_id', 'content_id')),
                'PTP1 coordinate membership missing: '+name)
        if 'visit_token' in d:
            require(not d.visit_token.duplicated().any(), 'PTP1 repeated real visit: '+name)
    protocols = sorted(source.protocol.unique())
    require(len(protocols) in (2, 3), 'PTP1 source deployment count changed')
    raw, cr = _raw(source), _raw(cp)
    train = torch.cat([raw, cr])
    mu = train.mean(0)
    sd = train.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    aux = x.clone()
    eye = torch.eye(len(mu), device=raw.device, dtype=torch.float64)
    bm = cx.mean(0)
    bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
    right = root(bc+eye, .5)
    source_y, cp_y = truths(source), truths(cp)
    c_labels = np.unique(cp_y)
    require(len(c_labels) in (3, 4), 'PTP1 C business support changed')
    maps = {}
    for proto in protocols:
        ix = np.flatnonzero(source.protocol.eq(proto).to_numpy())
        support = np.isin(source_y[ix], c_labels)
        a = x[ix][support]
        require(len(a) > 1 and set(source_y[ix][support]) == set(c_labels),
                'PTP1 CORAL C support missing')
        am = a.mean(0)
        ac = (a-am).T@(a-am)/(len(a)-1)
        matrix = root(ac+eye, -.5)@right
        aux[ix] = (x[ix]-am)@matrix+bm
        maps[str(proto)] = dict(source_mean=am, target_mean=bm, matrix=matrix,
                                support_rows=int(len(a)), support_labels=c_labels.tolist())
    require(bool(torch.isfinite(aux).all()), 'PTP1 nonfinite CORAL output')
    return dict(mu=mu, scale=scale, main=x, C=cx, aux=aux,
                source=source, cp=cp, coral=maps,
                coordinate_audit=dict(source_rows=len(source), C_rows=len(cp),
                                      population_scale=True,
                                      CORAL_covariance_denominator='n-1',
                                      C_labels=c_labels.tolist()))


def coral(s, raw, protocols):
    """Apply a previously fitted CORAL to held rows, never refitting them."""
    x = transform(s, raw)
    protocols = np.asarray(protocols)
    require(protocols.shape == (len(x),), 'PTP1 CORAL protocol alignment')
    out = torch.empty_like(x)
    for proto in sorted(set(protocols.tolist())):
        require(str(proto) in s['coral'], 'PTP1 unknown CORAL deployment')
        ix = np.flatnonzero(protocols == proto)
        m = s['coral'][str(proto)]
        out[ix] = (x[ix]-m['source_mean'])@m['matrix']+m['target_mean']
    require(bool(torch.isfinite(out).all()), 'PTP1 nonfinite held CORAL')
    return out
