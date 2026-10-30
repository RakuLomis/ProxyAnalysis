"""TD1 scope-filtered B/C materials, fixed coordinates, and LR compatibility.

All returned numeric tensors are CUDA float64 (labels are CUDA int64).  No
routine below reads A/B query packages, native captures, H, or target-U values.
The only validation reader is selection_query(), scoped to source deployments.
"""
from common import *
from frozen_kernel import ensure_b_views, POS_COLUMNS
from collections import OrderedDict
import hashlib
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F


META = ['visit_token', 'protocol', 'content_id', 'label_id']
MATERIALS = ('S', 'Raw', 'P', 'G')
_BASE_CACHE, _C_CACHE, _B_CACHE = OrderedDict(), OrderedDict(), OrderedDict()


def _rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def _remember(cache, key, value, maximum=4):
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > maximum:
        cache.popitem(last=False)
    return value


def _manifest(path, value):
    if path.exists():
        require(read(path) == value, 'Immutable material manifest changed: ' + _rel(path))
    else:
        write(path, value)


def training_fingerprint(s, t=None):
    """Exact CC1 fingerprint convention, including the inherited t."""
    h = hashlib.sha256()
    for key in ('x', 'y', 'mass', 'mu', 'scale'):
        a = s[key].detach().cpu().contiguous().numpy()
        h.update(key.encode())
        h.update(str((a.shape, str(a.dtype))).encode())
        h.update(a.tobytes())
    h.update(str(float(s['t'] if t is None else t)).encode())
    return h.hexdigest()


def _check_slot(s):
    require(s['x'].is_cuda and s['x'].dtype == torch.float64 and
            s['x'].shape[1] == 167 and s['y'].is_cuda and s['y'].dtype == torch.long,
            'TD1 material CUDA/167D schema changed')
    require(s['mass'].is_cuda and s['mass'].dtype == torch.float64 and
            len(s['x']) == len(s['y']) == len(s['mass']), 'TD1 material tensor lengths')
    require(torch.isfinite(s['x']).all() and torch.isfinite(s['mass']).all() and
            (s['mass'] > 0).all() and abs(float(s['mass'].sum())-1) < 1e-12,
            'TD1 finite, positive, normalized risk mass')
    class_mass = F.one_hot(s['y'], 6).to(torch.float64).T@s['mass']
    require(float((class_mass-1/6).abs().max()) < 1e-12,
            'TD1 six-class mass changed')
    require(s['mu'].shape == s['scale'].shape == (167,) and
            torch.isfinite(s['mu']).all() and (s['scale'] > 0).all(),
            'TD1 material training coordinates changed')
    return s


def _resources(r, source, cp):
    require(r['kind'] in {'source', 'selection', 'outer'}, 'Unknown TD1 material scope')
    expected_source = {'source': 144, 'selection': 264, 'outer': 288}[r['kind']]
    expected_c = 48 if r['kind'] == 'source' else 64
    require(len(source) == expected_source and len(cp) == expected_c,
            'Material training resource count changed')
    require(source.visit_token.is_unique and cp.visit_token.is_unique,
            'Repeated parent visit in real material')
    require(set(source.protocol) == set(r['sources']) and set(cp.protocol) == {r['target']},
            'Material deployment scope changed')
    require(set(source.content_id) == set(r['train_contents']) and
            set(cp.content_id) == set(r['C_contents']), 'Material content scope changed')
    require(not source.content_id.isin(r['validation_contents']).any() and
            not cp.content_id.isin(r['validation_contents']).any(),
            'Validation/query content entered fitting material')
    require(set(cp.label_id) == {LABELS[k] for k in range(6) if k not in r['missing']},
            'Target C contains an uncovered business')
    if r['kind'] == 'source':
        require(r['excluded_deployment'] not in set(source.protocol) | set(cp.protocol),
                'Actual target entered a B source task')
    require(set(source.label_id) == set(LABELS), 'Source six-business training coverage')


def _weights(source, cp, missing):
    """The original two-source-slot risk; callers split/merge its mass explicitly."""
    ys, yc = truths(source), truths(cp)
    ws, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    require(len(protocols) in {2, 3}, 'Source deployment count changed')
    for y in range(6):
        share = 1 if y in missing else .5
        for proto in protocols:
            ix = np.flatnonzero((ys == y) & source.protocol.eq(proto).to_numpy())
            require(len(ix) > 0, 'Missing source business/deployment')
            ws[ix] = share/(6*len(protocols)*len(ix)*2)
        if y not in missing:
            ix = np.flatnonzero(yc == y)
            require(len(ix) > 0, 'Missing C business')
            wc[ix] = .5/(6*len(ix))
    return tensor(ws), tensor(wc), tensor(ys, torch.long), tensor(yc, torch.long)


def _root(matrix, power):
    ev, v = torch.linalg.eigh((matrix+matrix.T)/2)
    require((ev > 0).all(), 'CORAL covariance must be SPD')
    return (v*ev.pow(power))@v.T


def _t(r):
    require(r['kind'] in {'outer', 'selection'}, 'Only C inherits outer t')
    parent = r['parent_role_id'] if r['kind'] == 'selection' else r['id']
    info = old_read(PQ2/'selection'/parent/'choices.json', 'C-frozen-t')
    value = float(info['choices']['Z167-POS']['t'])
    require(value in {0., .25, 1., 4.}, 'Frozen POS t changed')
    require('t_effective' in r and float(r['t_effective']) == value,
            'Effective t differs from registered parent POS choice')
    return value


def _baseline(r):
    key = (r['kind'], r['id'])
    if key in _BASE_CACHE:
        _BASE_CACHE.move_to_end(key)
        return _BASE_CACHE[key]
    purpose = 'B-train' if r['kind'] == 'source' else 'C-train'
    source = package(r, 'source-post', purpose, columns=META+POS_COLUMNS)
    cp = package(r, 'C-post', purpose, columns=META+POS_COLUMNS)
    _resources(r, source, cp)
    raw, cr = tensor(source[POS_COLUMNS]), tensor(cp[POS_COLUMNS])
    population = torch.cat([raw, cr])
    mu = population.mean(0)
    sd = population.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    ws, wc, ys, yc = _weights(source, cp, r['missing'])
    result = dict(source=source, cp=cp, raw=raw, C_raw=cr, mu=mu, scale=scale,
                  main=x, C=cx, source_mass=ws, C_mass=wc, source_y=ys, C_y=yc)
    if r['kind'] != 'source':
        # Exactly CC1's frozen CORAL formula, re-evaluated only on this scope.
        aux = x.clone()
        eye = torch.eye(167, device=device(), dtype=torch.float64)
        bm = cx.mean(0)
        bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
        right = _root(bc+eye, .5)
        for proto in sorted(source.protocol.unique()):
            ix = np.flatnonzero(source.protocol == proto)
            covered = ~np.isin(truths(source.iloc[ix]), r['missing'])
            a = x[ix][covered]
            require(len(a) > 1, 'CORAL source C support missing')
            am = a.mean(0)
            ac = (a-am).T@(a-am)/(len(a)-1)
            aux[ix] = (x[ix]-am)@(_root(ac+eye, -.5)@right)+bm
        result['aux'] = aux
    return _remember(_BASE_CACHE, key, result)


def _pre(r, purpose, source):
    d = package(r, 'source-pre', purpose, columns=META+POS_COLUMNS)
    require(len(d) == len(source) and d.visit_token.is_unique,
            'Independent pre visit count changed')
    groups = ['protocol', 'content_id', 'label_id']
    require(d.groupby(groups).size().sort_index().equals(
        source.groupby(groups).size().sort_index()),
        'Independent source pre/post composition mismatch')
    require(not d.content_id.isin(r['validation_contents']).any(),
            'Validation entered source-pre training material')
    return d


def _view_order(d, pre, views):
    required = ['visit_token', 'view', 'protocol', 'content_id', 'label_id', *POS_COLUMNS]
    require(all(k in d for k in required), 'Generated material columns missing')
    require(len(d) == len(pre)*views and not d.duplicated(['visit_token', 'view']).any()
            and set(d.visit_token) == set(pre.visit_token) and
            np.array_equal(np.sort(d.view.unique()), np.arange(views)),
            'Generated parent/view coverage changed')
    keys = pd.MultiIndex.from_arrays([
        np.repeat(pre.visit_token.to_numpy(), views), np.tile(np.arange(views), len(pre))],
        names=['visit_token', 'view'])
    d = d.set_index(['visit_token', 'view']).loc[keys].reset_index()
    for name in ['protocol', 'content_id', 'label_id']:
        require(np.array_equal(d[name].to_numpy(), np.repeat(pre[name].to_numpy(), views)),
                'Generated source-pre label/protocol association changed: ' + name)
    require(np.isfinite(d[POS_COLUMNS].to_numpy(float)).all(), 'Nonfinite generated material')
    return d


def b_materials(r):
    """R=192 rows; P/G=1200 rows; shared h0 coordinates but no CORAL."""
    require(r['kind'] == 'source', 'B accepts only original CC1 source tasks')
    if r['id'] in _B_CACHE:
        _B_CACHE.move_to_end(r['id'])
        return _B_CACHE[r['id']]
    b = _baseline(r)
    h0 = old_artifact(OLD/'models/probe'/r['id']/'S.pt', 'B-fixed-training-coordinates')
    require(float((b['mu']-h0['mu']).abs().max()) <= 1e-14 and
            float((b['scale']-h0['scale']).abs().max()) <= 1e-14,
            'B h0 coordinate replay failed')
    # Use the immutable old coordinate arrays exactly after their independent replay.
    mu, scale = h0['mu'], h0['scale']
    real_x, cx = (b['raw']-mu)/scale, (b['C_raw']-mu)/scale
    common = dict(mu=mu, scale=scale, t=4.)
    result = {'R': dict(x=torch.cat([real_x, cx]),
        y=torch.cat([b['source_y'], b['C_y']]),
        mass=torch.cat([2*b['source_mass'], b['C_mass']]), **common)}
    pre = _pre(r, 'B-train', b['source'])
    wp, _, yp, _ = _weights(pre, b['cp'], r['missing'])
    views = ensure_b_views(r)
    for kind in ['P', 'G']:
        d = _view_order(views[kind], pre, 8)
        gx = (tensor(d[POS_COLUMNS])-mu)/scale
        result[kind] = dict(x=torch.cat([gx, cx]),
            y=torch.cat([yp.repeat_interleave(8), b['C_y']]),
            mass=torch.cat([(2*wp/8).repeat_interleave(8), b['C_mass']]), **common)
    manifests = []
    for name, slot in result.items():
        _check_slot(slot)
        require(len(slot['x']) == (192 if name == 'R' else 1200), 'B row count changed')
        slot['provenance'] = dict(task_id=r['id'], material=name, kind='B',
            source_visits=144, C_visits=48, source_total_mass=2/3, C_total_mass=1/3,
            source_views=1 if name == 'R' else 8, CORAL=False,
            shared_coordinates='CC1 source h0 replay; 144 source-post + 48 C only',
            query_reads=0, generator_fits=0)
        slot['training_fingerprint'] = training_fingerprint(slot)
        manifests.append(dict(rows=len(slot['x']), t=4.,
            training_fingerprint=slot['training_fingerprint'],
            class_mass=(F.one_hot(slot['y'], 6).double().T@slot['mass']).cpu().tolist(),
            **slot['provenance']))
    _manifest(OUT/'B/material-manifests'/r['id']/'complete.json',
              dict(passed=True, task_id=r['id'], materials=manifests))
    return _remember(_B_CACHE, r['id'], result)


def _outer_views(r, material, pre):
    parent = r['parent_role_id'] if r['kind'] == 'selection' else r['id']
    method = {'P': 'CC-P-V', 'G': 'CC-G-V'}[material]
    path = OLD/'views'/parent/(method+'.parquet')
    info = old_read(path.with_suffix('.json'), 'C-frozen-training-view-metadata')
    require(info['task_id'] == parent and info['method'] == method and info['M'] == 8
            and info['purpose'] == 'classification-train' and info['seed'] == 20261019,
            'CC1 outer generated view provenance changed')
    filters = [('content_id', 'in', r['train_contents'])] if r['kind'] == 'selection' else None
    # Arrow applies the content filter before materializing generated numeric columns.
    d = old_frame(path, 'C-frozen-training-view',
                  columns=['visit_token', 'view', 'protocol', 'content_id', 'label_id', *POS_COLUMNS],
                  filters=filters)
    return _view_order(d, pre, 8), info


def c_materials(r):
    """Recompute training coordinates/CORAL/mass after content filtering."""
    require(r['kind'] in {'outer', 'selection'}, 'C outer or selection scope required')
    key = (r['kind'], r['id'])
    if key in _C_CACHE:
        _C_CACHE.move_to_end(key)
        return _C_CACHE[key]
    b, t = _baseline(r), _t(r)
    pre = _pre(r, 'C-train', b['source'])
    wp, _, yp, _ = _weights(pre, b['cp'], r['missing'])
    common = dict(mu=b['mu'], scale=b['scale'], t=t)
    result = {'S': dict(x=torch.cat([b['main'], b['aux'], b['C']]),
        y=torch.cat([b['source_y'], b['source_y'], b['C_y']]),
        mass=torch.cat([b['source_mass'], b['source_mass'], b['C_mass']]), **common)}
    parents = len(pre)
    for name in ['Raw', 'P', 'G']:
        if name == 'Raw':
            d, views, parent_input = pre, 1, 'independent source-pre'
        else:
            d, info = _outer_views(r, name, pre)
            views, parent_input = 8, info['sha256']
        gx = (tensor(d[POS_COLUMNS])-b['mu'])/b['scale']
        result[name] = dict(x=torch.cat([b['main'], b['aux'], gx, b['C']]),
            y=torch.cat([b['source_y'], b['source_y'], yp.repeat_interleave(views), b['C_y']]),
            mass=torch.cat([b['source_mass'], .9*b['source_mass'],
                            (.1*wp/views).repeat_interleave(views), b['C_mass']]), **common)
        result[name]['generated_source'] = parent_input
    expected = {'outer': {'S': 640, 'Raw': 928, 'P': 2944, 'G': 2944},
                'selection': {'S': 592, 'Raw': 856, 'P': 2704, 'G': 2704}}[r['kind']]
    manifests = []
    for name, slot in result.items():
        _check_slot(slot)
        require(len(slot['x']) == expected[name], 'C material row count changed')
        slot['provenance'] = dict(task_id=r['id'], kind=r['kind'], material=name,
            parent_role_id=r.get('parent_role_id', r['id']), source_visits=parents, C_visits=64,
            train_contents=sorted(r['train_contents']),
            excluded_validation_contents=sorted(r['validation_contents']),
            beta=0 if name == 'S' else .1, source_views=8 if name in {'P', 'G'} else 1,
            generator_replayed=False, generator_refitted=False,
            coordinates='current filtered real source-post + C; population std',
            t_source='parent frozen PQ2 POS-S', query_reads=0)
        slot['training_fingerprint'] = training_fingerprint(slot)
        manifests.append(dict(rows=len(slot['x']), t=t,
                              training_fingerprint=slot['training_fingerprint'],
                              **slot['provenance']))
    directory = 'C/selection-materials' if r['kind'] == 'selection' else 'C/material-manifests'
    _manifest(OUT/directory/r['id']/'complete.json',
              dict(passed=True, task_id=r['id'], materials=manifests))
    return _remember(_C_CACHE, key, result)


def selection_query(r):
    """New source-only validation; old B query and actual target are not read."""
    require(r['kind'] == 'selection' and len(r['validation_contents']) == 2,
            'TD1 source selection query scope required')
    require(not set(r['validation_contents']) & set(r['train_contents']) and
            not set(r['validation_contents']) & set(r['C_contents']),
            'Selection query intersects train or frozen kernel C')
    d = package(r, 'source-post', 'selection-query', columns=META+POS_COLUMNS)
    require(len(d) == 24 and d.visit_token.is_unique and
            set(d.protocol) == set(r['sources']) and
            set(d.content_id) == set(r['validation_contents']),
            'Selection source-post validation resources changed')
    require(np.isin(truths(d), r['missing']).all() and
            d.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'Selection validation must be two U-business contents across three sources')
    return d


def _canonical_material(arm):
    aliases = {'S': 'S', 'Raw': 'Raw', 'P': 'P', 'G': 'G',
               'Z167-POS-S': 'S', 'Z167-POS-RawPre-small': 'Raw',
               'RawPre-small': 'Raw', 'CC-P-V': 'P', 'CC-G-V': 'G'}
    require(arm in aliases, 'Unregistered frozen outer material')
    return aliases[arm]


def frozen_outer_model(r, arm):
    """Return only a compatible old LR; never silently refit a failed alias."""
    require(r['kind'] == 'outer', 'Selection cannot reuse a full outer classifier')
    material = _canonical_material(arm)
    oldarm = {'S': 'Z167-POS-S', 'Raw': 'Z167-POS-RawPre-small',
              'P': 'CC-P-V', 'G': 'CC-G-V'}[material]
    path = (PQ2 if material in {'S', 'Raw'} else OLD)/'models/outer'/r['id']/(oldarm+'.pt')
    info = old_read(path.with_suffix('.json'), 'C-frozen-LR-metadata')
    require(info.get('role_id') == r['id'] and info.get('arm') == oldarm and
            info['optimizer'].get('accepted') is True,
            'Old LR role/arm/acceptance changed')
    model = old_artifact(path, 'C-frozen-LR')
    slot = c_materials(r)[material]
    t = slot['t']
    require(float(info['t']) == t and model['weight'].shape == (6, 167) and
            model['bias'].shape == (6,), 'Old LR t or shape incompatible')
    require(torch.equal(slot['mu'], model['mu']) and torch.equal(slot['scale'], model['scale']),
            'Old outer LR coordinates are not exactly compatible')
    fingerprint = training_fingerprint(slot)
    if 'training_fingerprint' in info:
        require(info['training_fingerprint'] == fingerprint,
                'Old outer LR training matrix/labels/mass fingerprint differs')
    x, y, w = slot['x'], slot['y'], slot['mass']
    with torch.no_grad():
        z = x@model['weight'].T + model['bias']
        objective = (w*(z.logsumexp(1)-z.gather(1, y[:, None]).squeeze(1))).sum()
        objective += .0005*(1+t)*model['weight'].square().sum()
        error = (z.softmax(1)-F.one_hot(y, 6))*w[:, None]
        gw = error.T@x + .001*(1+t)*model['weight']
        gb = error.sum(0)
        maximum = max(float(gw.abs().max()), float(gb.abs().max()))
    ww = model['weight'].detach().clone().requires_grad_()
    bb = model['bias'].detach().clone().requires_grad_()
    independent = (w*F.cross_entropy(x@ww.T+bb, y, reduction='none')).sum()
    independent += .0005*(1+t)*ww.square().sum()
    aw, ab = torch.autograd.grad(independent, (ww, bb))
    oe = abs(float(objective)-float(independent.detach()))
    ge = max(float((aw-gw).abs().max()), float((ab-gb).abs().max()))
    require(maximum <= 1e-5 and oe <= 1e-10 and ge <= 1e-10,
            'Old outer LR fails unchanged original target/gradient gates')
    logged = info['optimizer'].get('objective')
    require(logged is not None and abs(float(objective)-float(logged)) <= 1e-10,
            'Old outer LR objective differs from sealed training log')
    audit = dict(passed=True, role_id=r['id'], material=material, old_arm=oldarm,
        model=_rel(path), model_sha256=info['sha256'], t=t,
        training_fingerprint=fingerprint, original_objective=float(objective),
        original_gradient_max=maximum, objective_replay_error=oe,
        gradient_replay_error=ge, refitted=False, numeric_dimensions=167)
    _manifest(OUT/'C/compatibility'/r['id']/(material+'.json'), audit)
    return model
