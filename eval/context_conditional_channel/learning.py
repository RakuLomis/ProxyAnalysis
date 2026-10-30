"""CC1 frozen-coordinate, equal-class-mass small-view LR training.

No target-U or query values are consumed here.  Source-post and source-pre
have intentionally independent ordering; each side supplies its own masses.
"""
from common import *
from representation import columns
from numeric import fit

METHODS = ['CC-P-C', 'CC-G-C', 'CC-P-I', 'CC-P-V', 'CC-P-SHUF', 'CC-G-I', 'CC-G-V']
RANDOM_METHODS = {'CC-P-I', 'CC-P-V', 'CC-P-SHUF', 'CC-G-I', 'CC-G-V'}


def weights(source, cp, missing):
    ys, yc = truths(source), truths(cp)
    wm, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    require(len(protocols) in (2, 3), 'Source deployment count changed')
    for y in range(6):
        share = 1 if y in missing else .5
        for proto in protocols:
            ix = np.flatnonzero((ys == y)&source.protocol.eq(proto).to_numpy())
            require(len(ix) > 0, 'Missing source class')
            wm[ix] = share/(6*len(protocols)*len(ix)*2)
        if y not in missing:
            ix = np.flatnonzero(yc == y)
            require(len(ix) > 0, 'Missing C class')
            wc[ix] = .5/(6*len(ix))
    mass = tensor(np.r_[wm, wm, wc])
    y = tensor(np.r_[ys, ys, yc], torch.long)
    require(abs(float(mass.sum())-1) < 1e-12 and
            float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) < 1e-12,
            'Mass replay')
    require((mass > 0).all(), 'Zero/negative training mass')
    return mass, y


def root(matrix, power):
    ev, v = torch.linalg.eigh((matrix+matrix.T)/2)
    require((ev > 0).all(), 'CORAL covariance SPD')
    return (v*ev.pow(power))@v.T


def baseline(r, rep='Z167-POS'):
    require(rep == 'Z167-POS', 'CC1 representation is frozen')
    source = package(r, 'source-post', 'train')
    cp = package(r, 'C-post', 'train')
    require((len(source), len(cp)) in ((288, 64), (144, 48)), 'CC1 training membership')
    require(not source.visit_token.duplicated().any() and not cp.visit_token.duplicated().any(),
            'Repeated real training visit')
    cols = columns(rep)
    raw, cr = tensor(source[cols]), tensor(cp[cols])
    train = torch.cat([raw, cr])
    mu = train.mean(0)
    sd = train.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    aux = x.clone()
    eye = torch.eye(len(mu), device=device(), dtype=torch.float64)
    bm = cx.mean(0)
    bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
    right = root(bc+eye, .5)
    for proto in sorted(source.protocol.unique()):
        ix = np.flatnonzero(source.protocol == proto)
        match = ~np.isin(truths(source.iloc[ix]), r['missing'])
        a = x[ix][match]
        require(len(a) > 1, 'CORAL C-support missing')
        am = a.mean(0)
        ac = (a-am).T@(a-am)/(len(a)-1)
        matrix = root(ac+eye, -.5)@right
        aux[ix] = (x[ix]-am)@matrix+bm
    mass, y = weights(source, cp, r['missing'])
    return dict(x=torch.cat([x, aux, cx]), y=y, mass=mass, mu=mu, scale=scale,
                main=x, aux=aux, C=cx, source=source, cp=cp)


def _fingerprint(s, t):
    h = hashlib.sha256()
    for key in ('x', 'y', 'mass', 'mu', 'scale'):
        a = s[key].detach().cpu().contiguous().numpy()
        h.update(key.encode())
        h.update(str((a.shape, str(a.dtype))).encode())
        h.update(a.tobytes())
    h.update(str(float(t)).encode())
    return h.hexdigest()


def model_fit(path, s, t, context):
    signature = _fingerprint(s, t)
    if path.exists():
        info = read(path.with_suffix('.json'))
        require(info.get('training_fingerprint') == signature,
                'Existing CC1 model training fingerprint mismatch')
        require(info['optimizer']['accepted'], 'Existing CC1 model not accepted')
        return artifact(path), info['optimizer']
    try:
        m, log = fit(s['x'], s['y'], s['mass'], t, context)
        m.update(mu=s['mu'], scale=s['scale'])
        put(path, m, optimizer=log, **context, t=t,
            training_fingerprint=signature, training_rows=len(s['x']))
        return m, log
    except BaseException as exc:
        write(OUT/'fit-failures'/context['role_id']/(context['arm']+'.json'),
              dict(error=str(exc), t=t, **context))
        raise


def predict(model, raw):
    require(torch.is_tensor(raw), 'Predict expects the caller-authorized raw tensor')
    return ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']


def _generated(r, method, pre, rep):
    p = OUT/'views'/r['id']/(method+'.parquet')
    info = read(p.with_suffix('.json'))
    checked(p, info['sha256'], 'generated-training-view')
    d = pd.read_parquet(p)
    expected = 8 if method in RANDOM_METHODS else 1
    require(info.get('task_id') == r['id'] and info.get('method') == method,
            'Generated-view sidecar identity changed')
    require(info.get('rows') == len(d) and info.get('M') == expected,
            'Generated-view sidecar size changed')
    required = ['visit_token', 'view', 'protocol', 'content_id', 'label_id']+columns(rep)
    require(all(c in d for c in required), 'Generated view schema missing')
    require(not d.duplicated(['visit_token', 'view']).any(), 'Duplicate generated visit/view')
    require(len(d) == len(pre)*expected, 'Generated view count changed')
    require(set(d.visit_token) == set(pre.visit_token), 'Generated visit membership changed')
    require(np.array_equal(np.sort(d.view.unique()), np.arange(expected)), 'Generated view IDs changed')
    keys = pd.MultiIndex.from_arrays([
        np.repeat(pre.visit_token.to_numpy(), expected), np.tile(np.arange(expected), len(pre))],
        names=['visit_token', 'view'])
    d = d.set_index(['visit_token', 'view']).loc[keys].reset_index()
    for c in ('protocol', 'content_id', 'label_id'):
        require(np.array_equal(d[c].to_numpy(), np.repeat(pre[c].to_numpy(), expected)),
                'Source-pre/generated label provenance changed: '+c)
    require(np.isfinite(d[columns(rep)].to_numpy(float)).all(), 'Nonfinite generated view')
    return d, expected


def slots(r):
    rep = 'Z167-POS'
    b = baseline(r, rep)
    pre = package(r, 'source-pre', 'train')
    n = len(b['source'])
    require(len(pre) == n and not pre.visit_token.duplicated().any(), 'Source-pre coverage')
    keys = ['protocol', 'content_id', 'label_id']
    lhs = pre.groupby(keys).size().sort_index()
    rhs = b['source'].groupby(keys).size().sort_index()
    require(lhs.equals(rhs), 'Independent source-pre/post cohort composition differs')
    pm, py = weights(pre, b['cp'], r['missing'])
    result = {}
    for method in METHODS:
        d, views = _generated(r, method, pre, rep)
        gx = (tensor(d[columns(rep)])-b['mu'])/b['scale']
        gy = py[:n].repeat_interleave(views)
        gm = (.1*pm[:n]/views).repeat_interleave(views)
        ss = dict(x=torch.cat([b['main'], b['aux'], gx, b['C']]),
                  y=torch.cat([b['y'][:n], b['y'][n:2*n], gy, b['y'][2*n:]]),
                  mass=torch.cat([b['mass'][:n], .9*b['mass'][n:2*n], gm,
                                  b['mass'][2*n:]]), mu=b['mu'], scale=b['scale'])
        require(len(ss['x']) == 2*n+n*views+len(b['cp']), 'Small slot count changed')
        require(abs(float(ss['mass'].sum())-1) < 1e-12, 'Small total mass')
        require(float((F.one_hot(ss['y'], 6).to(ss['mass'].dtype).T@ss['mass']-1/6)
                      .abs().max()) < 1e-12, 'Small class mass')
        result[method] = ss
    return result


def train_probe(r):
    s = baseline(r)
    require(len(s['source']) == 144 and len(s['cp']) == 48 and len(s['x']) == 336,
            'Source-only probe membership')
    path = OUT/'models/probe'/r['id']/'S.pt'
    m, log = model_fit(path, s, 4., dict(role_id=r['id'], arm='S-probe'))
    write(path.parent/'complete.json', dict(passed=True, models=1, t=4.,
                                          actual_H_reads=0, actual_U_reads=0))
    return m, log


def train_role(r):
    logs = []
    for method, s in slots(r).items():
        _, log = train_endpoint(r, method, s)
        logs.append(log)
    write(OUT/'models/outer'/r['id']/'complete.json',
          dict(passed=True, models=7, source_selection='PQ2-Z167-POS-S',
               t=role_t(r), actual_H_reads=0, actual_U_reads=0))
    return logs


def role_t(r):
    p = PQ2/'selection'/r['id']/'choices.json'
    # The sealed source contract covers this old selection file as well as models.
    checked(p, contract()['fixed'][rel(p)], 'frozen-PQ2-POS-S-choice')
    info = read(p)
    choices = info['choices']
    t = float(choices['Z167-POS']['t'])
    require(t in (0., .25, 1., 4.), 'Frozen PQ2 POS regularization changed')
    return t


def train_endpoint(r, arm, slot=None):
    """A single independently schedulable endpoint; no query reads or selection."""
    require(arm in METHODS, 'Unregistered CC1 endpoint')
    if slot is None:
        slot = slots(r)[arm]
    path = OUT/'models/outer'/r['id']/(arm+'.pt')
    return model_fit(path, slot, role_t(r), dict(role_id=r['id'], arm=arm))
