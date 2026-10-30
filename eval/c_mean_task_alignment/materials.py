"""CMA1 exact old-risk materials; generation changes only encoded centres.

Training readers never open source query, actual H, or target-U packages.
The independently ordered source pre table defines generated row ordering.
"""
from common import *
from collections import OrderedDict
import hashlib
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

META = ['visit_token', 'protocol', 'content_id', 'label_id']
NEW = ['P-Align', 'P-GroupAlign', 'G-Align']
_CACHE = OrderedDict()


def training_fingerprint(slot, include_t=True):
    h = hashlib.sha256()
    for key in ('x', 'y', 'mass', 'mu', 'scale'):
        a = slot[key].detach().cpu().contiguous().numpy()
        h.update(key.encode()); h.update(str((a.shape, str(a.dtype))).encode())
        h.update(a.tobytes())
    if include_t: h.update(str(float(slot['t'])).encode())
    return h.hexdigest()


def check_slot(s):
    require(s['x'].is_cuda and s['x'].dtype == torch.float64 and s['x'].ndim == 2
            and s['x'].shape[1] == 167, 'CMA1 slot must be CUDA FP64 POS167')
    require(s['y'].is_cuda and s['y'].dtype == torch.long and
            s['mass'].is_cuda and s['mass'].dtype == torch.float64 and
            len(s['x']) == len(s['y']) == len(s['mass']), 'CMA1 slot lengths/dtypes')
    require(torch.isfinite(s['x']).all() and torch.isfinite(s['mass']).all() and
            (s['mass'] > 0).all() and abs(float(s['mass'].sum())-1) < 1e-12,
            'CMA1 finite inputs and normalized positive risk')
    require(float((F.one_hot(s['y'], 6).double().T@s['mass']-1/6).abs().max()) < 1e-12,
            'CMA1 exact six-class mass')
    require(s['mu'].shape == s['scale'].shape == (167,) and
            torch.isfinite(s['mu']).all() and torch.isfinite(s['scale']).all() and
            (s['scale'] > 0).all(), 'CMA1 training coordinates')
    return s


def _manifest(path, obj):
    if path.exists(): require(read(path) == obj, 'CMA1 immutable material manifest changed')
    else: write(path, obj)


def _root(matrix, power):
    ev, vec = torch.linalg.eigh((matrix+matrix.T)/2)
    require((ev > 0).all(), 'CMA1 CORAL SPD covariance')
    return (vec*ev.pow(power))@vec.T


def _weights(source, cp, missing):
    ys, yc = truths(source), truths(cp)
    ws, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    require(len(protocols) in (2, 3), 'CMA1 source deployment count')
    for k in range(6):
        share = 1. if k in missing else .5
        for proto in protocols:
            ix = np.flatnonzero((ys == k) & source.protocol.eq(proto).to_numpy())
            require(len(ix) > 0, 'CMA1 source business coverage')
            ws[ix] = share/(6*len(protocols)*len(ix)*2)
        if k not in missing:
            ix = np.flatnonzero(yc == k); require(len(ix) > 0, 'CMA1 C business coverage')
            wc[ix] = .5/(6*len(ix))
    return tensor(ws), tensor(wc), tensor(ys, torch.long), tensor(yc, torch.long)


def _t(r):
    if r['kind'] == 'source': return 4.
    info = old_read(PQ2/'selection'/r['id']/'choices.json', 'frozen-choice')
    value = float(info['choices']['Z167-POS']['t'])
    require(value in (0., .25, 1., 4.), 'CMA1 frozen t policy')
    if 't_effective' in r:
        require(value == float(r['t_effective']), 'CMA1 registered t mismatch')
    return value


def _baseline(r):
    key = (r['kind'], r['id'])
    if key in _CACHE:
        _CACHE.move_to_end(key); return _CACHE[key]
    require(r['kind'] in {'source', 'outer'}, 'CMA1 unknown role scope')
    source = package(r, 'source-post', 'train', columns=META+POS)
    cp = package(r, 'C-post', 'train', columns=META+POS)
    n, nc = (144, 48) if r['kind'] == 'source' else (288, 64)
    require(len(source) == n and len(cp) == nc and source.visit_token.is_unique
            and cp.visit_token.is_unique, 'CMA1 real training resource counts')
    require(set(source.protocol) == set(r['sources']) and set(cp.protocol) == {r['target']}
            and set(source.content_id) == set(r['train_contents'])
            and set(cp.content_id) == set(r['C_contents']), 'CMA1 training scope')
    held = set(r.get('validation_contents', r.get('query_contents', [])))
    require(not (set(source.content_id) | set(cp.content_id)) & held,
            'CMA1 query content entered training')
    if r['kind'] == 'source':
        require(r['excluded_deployment'] not in set(source.protocol) | set(cp.protocol),
                'CMA1 actual target entered source task')
    raw, cr = tensor(source[POS]), tensor(cp[POS])
    population = torch.cat([raw, cr]); mu = population.mean(0)
    sd = population.std(0, unbiased=False); scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    ws, wc, ys, yc = _weights(source, cp, r['missing'])
    result = dict(source=source, cp=cp, main=x, C=cx, raw=raw, C_raw=cr,
                  mu=mu, scale=scale, ws=ws, wc=wc, ys=ys, yc=yc, t=_t(r))
    if r['kind'] == 'source':
        h0 = old_artifact(OLD/'models/probe'/r['id']/'S.pt', 'source-teacher-coordinates')
        require(float((mu-h0['mu']).abs().max()) <= 1e-14 and
                float((scale-h0['scale']).abs().max()) <= 1e-14,
                'CMA1 source teacher coordinate replay')
        result.update(mu=h0['mu'], scale=h0['scale'],
                      main=(raw-h0['mu'])/h0['scale'], C=(cr-h0['mu'])/h0['scale'])
    else:
        aux = x.clone(); eye = torch.eye(167, device=device(), dtype=torch.float64)
        bm = cx.mean(0); bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
        right = _root(bc+eye, .5)
        for proto in sorted(source.protocol.unique()):
            ix = np.flatnonzero(source.protocol.eq(proto).to_numpy())
            eligible = ~np.isin(truths(source.iloc[ix]), r['missing'])
            a = x[ix][eligible]; require(len(a) > 1, 'CMA1 CORAL C support')
            am = a.mean(0); ac = (a-am).T@(a-am)/(len(a)-1)
            aux[ix] = (x[ix]-am)@(_root(ac+eye, -.5)@right)+bm
        result['aux'] = aux
    _CACHE[key] = result
    while len(_CACHE) > 2: _CACHE.popitem(last=False)
    return result


def _pre(r, b):
    d = package(r, 'source-pre', 'train', columns=META+POS)
    require(len(d) == len(b['source']) and d.visit_token.is_unique,
            'CMA1 source-pre parent count')
    groups = ['protocol', 'content_id', 'label_id']
    require(d.groupby(groups).size().sort_index().equals(
        b['source'].groupby(groups).size().sort_index()), 'CMA1 independent pre/post composition')
    return d


def _ordered_views(d, pre):
    require(set(META+['view']+POS) <= set(d) and len(d) == len(pre)*8
            and not d.duplicated(['visit_token', 'view']).any()
            and set(d.visit_token) == set(pre.visit_token)
            and np.array_equal(np.sort(d.view.unique()), np.arange(8)),
            'CMA1 generated parent/view coverage')
    keys = pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(), 8),
        np.tile(np.arange(8), len(pre))], names=['visit_token', 'view'])
    d = d.set_index(['visit_token', 'view']).loc[keys].reset_index()
    for col in META[1:]:
        require(np.array_equal(d[col].to_numpy(), np.repeat(pre[col].to_numpy(), 8)),
                'CMA1 generated metadata association')
    require(np.isfinite(d[POS].to_numpy(float)).all(), 'CMA1 finite generated POS')
    return d


def _slot(r, b, pre, views=None, name='S'):
    common = dict(mu=b['mu'], scale=b['scale'], t=b['t'])
    if r['kind'] == 'source' and name == 'R':
        out = dict(x=torch.cat([b['main'], b['C']]), y=torch.cat([b['ys'], b['yc']]),
                   mass=torch.cat([2*b['ws'], b['wc']]), **common)
    elif r['kind'] == 'outer' and name == 'S':
        out = dict(x=torch.cat([b['main'], b['aux'], b['C']]),
            y=torch.cat([b['ys'], b['ys'], b['yc']]),
            mass=torch.cat([b['ws'], b['ws'], b['wc']]), **common)
    else:
        wp, _, yp, _ = _weights(pre, b['cp'], r['missing'])
        v = 1 if name == 'Raw' else 8
        raw = tensor((pre if name == 'Raw' else _ordered_views(views, pre))[POS])
        gx = (raw-b['mu'])/b['scale']
        if r['kind'] == 'source':
            out = dict(x=torch.cat([gx, b['C']]),
                y=torch.cat([yp.repeat_interleave(v), b['yc']]),
                mass=torch.cat([(2*wp/v).repeat_interleave(v), b['wc']]), **common)
        else:
            out = dict(x=torch.cat([b['main'], b['aux'], gx, b['C']]),
                y=torch.cat([b['ys'], b['ys'], yp.repeat_interleave(v), b['yc']]),
                mass=torch.cat([b['ws'], .9*b['ws'], (.1*wp/v).repeat_interleave(v), b['wc']]),
                **common)
    check_slot(out)
    expected = (192 if name == 'R' else 1200) if r['kind'] == 'source' else (
        640 if name == 'S' else 928 if name == 'Raw' else 2944)
    require(len(out['x']) == expected, 'CMA1 classification row count')
    out['training_fingerprint'] = training_fingerprint(out)
    out['provenance'] = dict(role_id=r['id'], kind=r['kind'], arm=name,
        source_visits=len(pre), C_visits=len(b['cp']), M=1 if name in {'S', 'R', 'Raw'} else 8,
        CORAL=r['kind'] == 'outer', beta=.1 if r['kind'] == 'outer' and name != 'S' else None,
        source_mass=2/3, C_mass=1/3, query_reads=0, final_generator_refits=0)
    return out


def base_materials(r):
    """Exact old matrix/weight recreation, used only for accepted alias checks."""
    b = _baseline(r); pre = _pre(r, b)
    names = ['R', 'P', 'G'] if r['kind'] == 'source' else ['S', 'Raw', 'L-P', 'L-G']
    out = {}
    for name in names:
        if name in {'S', 'R', 'Raw'}: out[name] = _slot(r, b, pre, name=name); continue
        kind = 'P' if name in {'P', 'L-P'} else 'G'
        d = _frozen_views(r, kind, pre)
        out[name] = _slot(r, b, pre, d, name)
    return out


def _frozen_views(r, kind, pre):
    method = 'CC-'+kind+'-V'
    path = ((TD1/'B/training-views') if r['kind'] == 'source' else (OLD/'views'))/r['id']/(method+'.parquet')
    info = old_read(path.with_suffix('.json'), 'frozen-training-view-metadata')
    require(info['task_id'] == r['id'] and info['method'] == method and info['M'] == 8
            and info['purpose'] == 'classification-train' and info['seed'] == SEED,
            'CMA1 old training-view provenance')
    d = old_frame(path, 'frozen-training-view', columns=META+['view']+POS)
    return _ordered_views(d, pre)


def build(r, deltas):
    """Return three new training slots; all branches share their original draws."""
    from kernel_adapter import load_full_pool
    from latent_cloud import make_visit, summarize
    require(set(deltas) == set(NEW), 'CMA1 all three correction endpoints required')
    delta = {k: tensor(v['delta'] if isinstance(v, dict) else v) for k, v in deltas.items()}
    require(all(v.shape == (12,) and torch.isfinite(v).all() and (v.abs() <= .25).all()
                for v in delta.values()), 'CMA1 frozen correction range')
    b = _baseline(r); pre = _pre(r, b)
    q = package(r, 'source-pre-flow', 'train')
    require(set(META+ATOMIC) <= set(q) and q.visit_token.nunique() == len(pre)
            and set(q.visit_token) == set(pre.visit_token), 'CMA1 legal source-pre-flow scope')
    q = q.copy(); q['local_visit'] = q.visit_token
    q['content_token'] = q.content_id.map(lambda v: token('pq-content:', v))
    generated = {arm: [] for arm in NEW}; cloud_audits = []
    for kind, arms in [('P', NEW[:2]), ('G', NEW[2:])]:
        pool = load_full_pool(r, kind)
        frozen = _frozen_views(r, kind, pre).set_index(['visit_token', 'view'])
        for visit, g in q.groupby('local_visit', sort=True):
            guard(); g = g.reset_index(drop=True)
            cloud = make_visit(pool, g, M_TRAIN, 'classification-train', r['id'])
            reference = tensor(frozen.loc[[(visit,m) for m in range(8)], POS].to_numpy(float))
            require(torch.equal(cloud['features0'], reference),
                    'CMA1 every final cloud must exactly replay sealed old training views')
            for arm in arms:
                features = summarize(cloud, delta[arm])
                require(features.shape == (8, 167) and features.is_cuda and
                        features.dtype == torch.float64 and torch.isfinite(features).all(),
                        'CMA1 final generated POS shape/precision')
                d = pd.DataFrame(features.detach().cpu().numpy(), columns=POS)
                d['visit_token'], d['view'] = visit, np.arange(8)
                for col in META[1:]: d[col] = g[col].iloc[0]
                generated[arm].append(d)
            cloud_audits.append(dict(kind=kind, visit_token=visit, connections=len(g),
                purpose='classification-train', key=r['id'], M=8,
                metadata=cloud.get('audit', {})))
    result, records = {}, []
    for arm in NEW:
        d = _ordered_views(pd.concat(generated[arm], ignore_index=True), pre)
        path = OUT/'training-views'/r['kind']/r['id']/(arm+'.parquet')
        expected = dict(role_id=r['id'], kind=r['kind'], arm=arm, M=8, seed=SEED,
            purpose='classification-train', key=r['id'], delta=delta[arm].cpu().tolist(), rows=len(d))
        if path.exists():
            info = read(path.with_suffix('.json'))
            require(all(info.get(k) == v for k, v in expected.items()), 'CMA1 training-view cache changed')
            checked(path, info['sha256'], 'CMA1-training-view-replay')
            require(pd.read_parquet(path).equals(d), 'CMA1 deterministic final generation replay')
        else:
            save(d, path); write(path.with_suffix('.json'), dict(sha256=sha(path), **expected))
        slot = _slot(r, b, pre, d, arm)
        slot['provenance'].update(delta=expected['delta'], training_views=rel(path))
        result[arm] = slot
        records.append(dict(rows=len(slot['x']), t=slot['t'],
            training_fingerprint=slot['training_fingerprint'], **slot['provenance']))
    _manifest(OUT/'materials'/r['kind']/r['id']/'complete.json', dict(passed=True,
        role_id=r['id'], kind=r['kind'], materials=records, cloud_audits=cloud_audits,
        H_pre_reads=0, target_U_training_numeric_reads=0))
    return result
