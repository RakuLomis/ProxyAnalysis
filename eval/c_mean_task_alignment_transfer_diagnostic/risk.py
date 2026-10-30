"""DI1 D3: frozen two-material/two-head risk and gradient attribution.

No optimizer, parameter update, Hessian or old experimental runtime is loaded.
All numerical package/view/model access goes through the new common API.
The original CMA1 matrix construction is replayed, then its complete tensor
fingerprint and original diagonal objective are checked before interpretation.
"""
from __future__ import annotations

import hashlib
import json
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

import common as c


LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
BLOCKS = (('H96', 0, 96), ('T11', 96, 107), ('Q60', 107, 167))
VERSION = 'DI1-D3-original-risk-frozen-2x2-v1'


def _require(ok, message):
    if not bool(ok):
        raise RuntimeError('DI1 D3: '+message)


def _truths(frame):
    values = frame.label_id.map(dict(zip(LABELS, range(6))))
    _require(values.notna().all(), 'unknown business label')
    return values.to_numpy(int)


def training_fingerprint(slot, include_t=True):
    """Original CMA1 bytes/order convention, including its optional t field."""
    digest = hashlib.sha256()
    for name in ('x', 'y', 'mass', 'mu', 'scale'):
        array = slot[name].detach().cpu().contiguous().numpy()
        digest.update(name.encode())
        digest.update(str((array.shape, str(array.dtype))).encode())
        digest.update(array.tobytes())
    if include_t:
        digest.update(str(float(slot['t'])).encode())
    return digest.hexdigest()


def _check_slot(slot):
    x, y, mass = slot['x'], slot['y'], slot['mass']
    _require(x.is_cuda and x.dtype == torch.float64 and x.ndim == 2 and x.shape[1] == 167,
             'risk matrix must be CUDA float64 POS167')
    _require(y.is_cuda and y.dtype == torch.long and mass.is_cuda and
             mass.dtype == torch.float64 and len(x) == len(y) == len(mass),
             'matrix, labels and risk mass mismatch')
    _require(torch.isfinite(x).all() and torch.isfinite(mass).all() and (mass > 0).all()
             and abs(float(mass.sum())-1.) < 1e-12, 'nonfinite or unnormalized original risk')
    class_mass = F.one_hot(y, 6).double().T@mass
    _require(float((class_mass-1/6).abs().max()) < 1e-12, 'original class mass changed')
    for name in ('mu', 'scale'):
        _require(slot[name].is_cuda and slot[name].dtype == torch.float64 and
                 slot[name].shape == (167,) and torch.isfinite(slot[name]).all(),
                 'invalid original '+name+' coordinates')
    _require((slot['scale'] > 0).all(), 'nonpositive original scale')
    return class_mass


def _weights(source, cp, missing):
    # Intentionally preserve original loop order and arithmetic constants.
    ys, yc = _truths(source), _truths(cp)
    ws, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    _require(len(protocols) in (2, 3), 'source deployment count changed')
    for label in range(6):
        share = 1. if label in missing else .5
        for protocol in protocols:
            ix = np.flatnonzero((ys == label) & source.protocol.eq(protocol).to_numpy())
            _require(len(ix) > 0, 'source business coverage absent')
            ws[ix] = share/(6*len(protocols)*len(ix)*2)
        if label not in missing:
            ix = np.flatnonzero(yc == label)
            _require(len(ix) > 0, 'C business coverage absent')
            wc[ix] = .5/(6*len(ix))
    return c.tensor(ws), c.tensor(wc), c.tensor(ys, dtype=torch.long), c.tensor(yc, dtype=torch.long)


def _root(matrix, power):
    values, vectors = torch.linalg.eigh((matrix+matrix.T)/2)
    _require((values > 0).all(), 'original CORAL covariance is not SPD')
    return (vectors*values.pow(power))@vectors.T


def _frozen_t(r):
    if r['kind'] == 'source':
        return 4.
    choices = c.read_json(c.PQ2/'selection'/r['id']/'choices.json')
    value = float(choices['choices']['Z167-POS']['t'])
    _require(value in (0., .25, 1., 4.) and value == float(r['t_effective']),
             'frozen outer regularization choice changed')
    return value


def _baseline(r):
    metadata, features = list(c.META), list(c.POS)
    source = c.read_package(r, 'source-post', columns=metadata+features)
    cp = c.read_package(r, 'C-post', columns=metadata+features)
    n, nc = (144, 48) if r['kind'] == 'source' else (288, 64)
    _require(len(source) == n and len(cp) == nc and source.visit_token.is_unique
             and cp.visit_token.is_unique, 'original training resource counts changed')
    _require(set(source.protocol) == set(r['sources']) and set(cp.protocol) == {r['target']}
             and set(source.content_id) == set(r['train_contents'])
             and set(cp.content_id) == set(r['C_contents']), 'training content/deployment scope changed')
    held = set(r.get('validation_contents', r.get('query_contents', [])))
    _require(not (set(source.content_id) | set(cp.content_id)) & held,
             'query content entered a risk matrix')
    if r['kind'] == 'source':
        _require(r['excluded_deployment'] not in set(source.protocol) | set(cp.protocol),
                 'actual target entered the source-only task')
    raw, cr = c.tensor(source[features].to_numpy()), c.tensor(cp[features].to_numpy())
    population = torch.cat([raw, cr])
    mu = population.mean(0)
    sd = population.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    ws, wc, ys, yc = _weights(source, cp, r['missing'])
    result = dict(source=source, cp=cp, main=x, C=cx, raw=raw, C_raw=cr,
                  mu=mu, scale=scale, ws=ws, wc=wc, ys=ys, yc=yc, t=_frozen_t(r))
    if r['kind'] == 'source':
        teacher = c.load_model(r, 'S')
        _require(float((mu-teacher['mu']).abs().max()) <= 1e-14 and
                 float((scale-teacher['scale']).abs().max()) <= 1e-14,
                 'source teacher coordinate replay changed')
        result.update(mu=teacher['mu'], scale=teacher['scale'],
                      main=(raw-teacher['mu'])/teacher['scale'],
                      C=(cr-teacher['mu'])/teacher['scale'])
    else:
        aux = x.clone()
        eye = torch.eye(167, device=c.device(), dtype=torch.float64)
        bm = cx.mean(0)
        bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
        right = _root(bc+eye, .5)
        for protocol in sorted(source.protocol.unique()):
            ix = np.flatnonzero(source.protocol.eq(protocol).to_numpy())
            eligible = ~np.isin(_truths(source.iloc[ix]), r['missing'])
            eligible_x = x[ix][eligible]
            _require(len(eligible_x) > 1, 'CORAL source C support absent')
            am = eligible_x.mean(0)
            ac = (eligible_x-am).T@(eligible_x-am)/(len(eligible_x)-1)
            aux[ix] = (x[ix]-am)@(_root(ac+eye, -.5)@right)+bm
        result['aux'] = aux
    return result


def _pre(r, baseline):
    frame = c.read_package(r, 'source-pre', columns=list(c.META)+list(c.POS))
    _require(len(frame) == len(baseline['source']) and frame.visit_token.is_unique,
             'source pre parent count changed')
    groups = ['protocol', 'content_id', 'label_id']
    _require(frame.groupby(groups).size().sort_index().equals(
        baseline['source'].groupby(groups).size().sort_index()),
        'independently ordered pre/post composition changed')
    return frame


def _ordered_views(frame, pre):
    _require(set(list(c.META)+['view']+list(c.POS)) <= set(frame) and
             len(frame) == len(pre)*8 and not frame.duplicated(['visit_token', 'view']).any()
             and set(frame.visit_token) == set(pre.visit_token)
             and np.array_equal(np.sort(frame.view.unique()), np.arange(8)),
             'generated parent/view coverage changed')
    keys = pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(), 8),
        np.tile(np.arange(8), len(pre))], names=['visit_token', 'view'])
    frame = frame.set_index(['visit_token', 'view']).loc[keys].reset_index()
    for column in list(c.META)[1:]:
        _require(np.array_equal(frame[column].to_numpy(), np.repeat(pre[column].to_numpy(), 8)),
                 'generated metadata association changed')
    _require(np.isfinite(frame[list(c.POS)].to_numpy(float)).all(), 'nonfinite generated representation')
    return frame


def _row_keys(slot_name, frame, generated=False):
    if generated:
        return [(slot_name, str(v), int(m)) for v, m in
                frame[['visit_token', 'view']].itertuples(index=False, name=None)]
    return [(slot_name, str(v), -1) for v in frame.visit_token]


def _slot(r, baseline, pre, views, material):
    views = _ordered_views(views, pre)
    wp, _, yp, _ = _weights(pre, baseline['cp'], r['missing'])
    gx = (c.tensor(views[list(c.POS)].to_numpy())-baseline['mu'])/baseline['scale']
    if r['kind'] == 'source':
        arrays = [('generated', gx, yp.repeat_interleave(8), (2*wp/8).repeat_interleave(8),
                   _row_keys('generated', views, True)),
                  ('C_real', baseline['C'], baseline['yc'], baseline['wc'],
                   _row_keys('C_real', baseline['cp']))]
    else:
        arrays = [('source_real', baseline['main'], baseline['ys'], baseline['ws'],
                   _row_keys('source_real', baseline['source'])),
                  ('source_CORAL', baseline['aux'], baseline['ys'], .9*baseline['ws'],
                   _row_keys('source_CORAL', baseline['source'])),
                  ('generated', gx, yp.repeat_interleave(8), (.1*wp/8).repeat_interleave(8),
                   _row_keys('generated', views, True)),
                  ('C_real', baseline['C'], baseline['yc'], baseline['wc'],
                   _row_keys('C_real', baseline['cp']))]
    result = dict(x=torch.cat([v[1] for v in arrays]), y=torch.cat([v[2] for v in arrays]),
        mass=torch.cat([v[3] for v in arrays]), mu=baseline['mu'], scale=baseline['scale'],
        t=baseline['t'], material=material, ranges=[], row_keys=[])
    cursor = 0
    for name, x, _, _, keys in arrays:
        result['ranges'].append((name, cursor, cursor+len(x)))
        result['row_keys'].extend(keys)
        cursor += len(x)
    result['class_mass'] = _check_slot(result)
    _require(len(result['x']) == (1200 if r['kind'] == 'source' else 2944),
             'original classification row count changed')
    result['training_fingerprint'] = training_fingerprint(result)
    result['row_keys_sha256'] = hashlib.sha256(json.dumps(result['row_keys'],
        ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    return result


def _model_info(r, head):
    if head == 'P-Align':
        path = c.SCI/'models'/r['kind']/r['id']/'P-Align.json'
    elif r['kind'] == 'source':
        path = c.TD1/'B/models'/r['id']/'P/LR.json'
    else:
        path = c.OLD/'models/outer'/r['id']/'CC-P-V.json'
    return c.read_json(path), path


def _verify_material(r, slot, model_info, material):
    expected = training_fingerprint(slot, include_t=not (r['kind'] == 'source' and material == 'P'))
    _require(model_info['training_fingerprint'] == expected,
             'exact original matrix/label/mass/coordinate/t fingerprint failed: '+material)
    _require(float(model_info['t']) == float(slot['t']) and
             model_info.get('optimizer', {}).get('accepted') is True,
             'model regularizer or original acceptance changed')
    manifest_path = None
    if material == 'P-Align':
        cfg = c.contract()
        old_ids = set(cfg['pilot_source_ids']) | set(cfg['pilot_role_ids'])
        legacy = c.ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
        base = legacy if r['id'] in old_ids else c.SCI
        manifest_path = base/'materials'/r['kind']/r['id']/'complete.json'
        manifest = c.read_json(manifest_path)
        rows = [v for v in manifest['materials'] if v['arm'] == 'P-Align']
        _require(manifest.get('passed') is True and manifest['role_id'] == r['id'] and
                 len(rows) == 1 and rows[0]['training_fingerprint'] == slot['training_fingerprint']
                 and rows[0]['rows'] == len(slot['x']) and float(rows[0]['t']) == slot['t'],
                 'sealed aligned material manifest differs from exact replay')
    return expected, manifest_path


def _theta(model, slot):
    for name, shape in [('weight', (6, 167)), ('bias', (6,)), ('mu', (167,)), ('scale', (167,))]:
        value = model[name]
        _require(value.is_cuda and value.dtype == torch.float64 and tuple(value.shape) == shape
                 and torch.isfinite(value).all(), 'frozen CUDA64 head has invalid '+name)
    _require(torch.equal(model['mu'], slot['mu']) and torch.equal(model['scale'], slot['scale']),
             'frozen head coordinate mismatch')
    return torch.cat([model['weight'].detach(), model['bias'].detach()[:, None]], 1)


def _audit(theta, slot):
    """Original analytic/CUDA-autograd audit, plus independent NumPy replay."""
    c.guard()
    x, y, mass, t = slot['x'], slot['y'], slot['mass'], float(slot['t'])
    logits = x@theta[:, :167].T+theta[:, 167]
    ce = logits.logsumexp(1)-logits.gather(1, y[:, None]).squeeze(1)
    risk_ce = (mass*ce).sum()
    regularizer = .0005*(1+t)*theta[:, :167].square().sum()
    objective = risk_ce+regularizer
    probabilities = logits.softmax(1)
    error = (probabilities-F.one_hot(y, 6))*mass[:, None]
    gradient_ce = torch.cat([error.T@x, error.sum(0)[:, None]], 1)
    gradient_regularizer = torch.cat([.001*(1+t)*theta[:, :167],
                                    torch.zeros((6, 1), device=c.device(), dtype=torch.float64)], 1)
    gradient = gradient_ce+gradient_regularizer
    with torch.enable_grad():
        independent_theta = theta.detach().clone().requires_grad_()
        zz = x@independent_theta[:, :167].T+independent_theta[:, 167]
        independent = (F.cross_entropy(zz, y, reduction='none')*mass).sum()
        independent = independent+.0005*(1+t)*independent_theta[:, :167].square().sum()
        independent_gradient = torch.autograd.grad(independent, independent_theta)[0]
    replay_objective = abs(float(objective)-float(independent.detach()))
    replay_gradient = float((gradient-independent_gradient).abs().max())
    # This independent replay never fits or alters a model.
    xx, yy, mm = x.detach().cpu().numpy(), y.detach().cpu().numpy(), mass.detach().cpu().numpy()
    tt = theta.detach().cpu().numpy()
    zz = xx@tt[:, :167].T+tt[:, 167]
    maximum = zz.max(1)
    exponent = np.exp(zz-maximum[:, None])
    denominator = exponent.sum(1)
    pp = exponent/denominator[:, None]
    cpu_ce = maximum+np.log(denominator)-zz[np.arange(len(yy)), yy]
    cpu_objective = float((mm*cpu_ce).sum()+.0005*(1+t)*(tt[:, :167]**2).sum())
    ee = (pp-np.eye(6)[yy])*mm[:, None]
    cpu_gradient = np.concatenate([ee.T@xx+.001*(1+t)*tt[:, :167], ee.sum(0)[:, None]], 1)
    cpu_objective_error = abs(float(objective)-cpu_objective)
    cpu_gradient_error = float(np.max(np.abs(gradient.detach().cpu().numpy()-cpu_gradient)))
    _require(max(replay_objective, replay_gradient, cpu_objective_error, cpu_gradient_error) <= 1e-10,
             'original risk/gradient independent replay exceeds unchanged1e-10 gate')
    return dict(objective=float(objective), CE=float(risk_ce), L2=float(regularizer),
        gradient=gradient.detach(), gradient_ce=gradient_ce.detach(),
        gradient_L2=gradient_regularizer.detach(), logits=logits.detach(), CE_rows=ce.detach(),
        error=error.detach(), max_gradient=float(gradient.abs().max()),
        gradient_norm=float(gradient.norm()), objective_replay_error=replay_objective,
        gradient_replay_error=replay_gradient, numpy_objective_replay_error=cpu_objective_error,
        numpy_gradient_replay_error=cpu_gradient_error)


def _component(audit, slot, mask):
    error, x = audit['error'][mask], slot['x'][mask]
    gradient = torch.cat([error.T@x, error.sum(0)[:, None]], 1)
    mass = float(slot['mass'][mask].sum())
    contribution = float((slot['mass'][mask]*audit['CE_rows'][mask]).sum())
    return gradient, mass, contribution


def _norms(gradient):
    result = dict(gradient_norm=float(gradient.norm()), max_gradient=float(gradient.abs().max()),
                  bias_gradient_norm=float(gradient[:, 167].norm()))
    for block, low, high in BLOCKS:
        result[block+'_gradient_norm'] = float(gradient[:, low:high].norm())
    return result


def _row_influence(meta, material, head, slot, audit):
    """Descriptive concentration, retaining every row in its original risk.

    For a single row, its full CE gradient is err_i outer [x_i;1]. Thus
    ||g_i||_1 = ||err_i||_1 (||x_i||_1+1), without allocating N x6 x168.
    Shares concern sums of row norms, not the norm of the summed gradient;
    cancellation and an actual causal influence are different questions.
    """
    with torch.no_grad():
        gradient_l1 = audit['error'].abs().sum(1)*(slot['x'].abs().sum(1)+1)
        gradient_l2 = audit['error'].norm(dim=1)*torch.sqrt(slot['x'].square().sum(1)+1)
        numeric = torch.stack([slot['mass'], slot['mass']*audit['CE_rows'],
                               gradient_l1, gradient_l2], 1).detach().cpu().numpy()
    labels = slot['y'].detach().cpu().numpy()
    row_keys = slot['row_keys']
    regions = [('all_training_rows', 0, len(labels))]+list(slot['ranges'])
    output = []
    for region, left, right in regions:
        region_indices = np.arange(left, right)
        for subset in ('all', 'C', 'U'):
            ix = region_indices
            if subset != 'all':
                is_u = np.isin(labels[ix], meta['missing_business_ids'])
                ix = ix[is_u if subset == 'U' else ~is_u]
            if len(ix) == 0:
                continue
            values = numeric[ix]
            totals = values.sum(0)
            all_parents = {row_keys[int(i)][1] for i in ix}
            for ranked_by, column in [('mass', 0), ('weighted_CE', 1), ('gradient_L1', 2)]:
                order = np.argsort(-values[:, column], kind='stable')
                for fraction in (.01, .05, .10):
                    count = max(1, int(np.ceil(len(ix)*fraction)))
                    local = order[:count]
                    top = values[local].sum(0)
                    selected_keys = [row_keys[int(i)] for i in ix[local]]
                    record = dict(meta, material=material, head=head, slot=region,
                        subset=subset, ranked_by=ranked_by, requested_row_fraction=fraction,
                        rows=len(ix), top_rows=count, actual_row_fraction=count/len(ix),
                        parents=len(all_parents), top_parents=len({v[1] for v in selected_keys}),
                        top_ordered_row_keys_sha256=hashlib.sha256(json.dumps(selected_keys,
                            ensure_ascii=False, separators=(',', ':')).encode()).hexdigest(),
                        L1_of_row_gradients_not_L1_of_sum=True,
                        deterministic_tie_order='original risk row order',
                        interpretation='descriptive concentration; no selection, filtering, clipping or parameter update')
                    for index, name in enumerate(('mass', 'weighted_CE', 'gradient_L1', 'gradient_L2')):
                        record['total_'+name] = float(totals[index])
                        record['top_'+name] = float(top[index])
                        record[name+'_share'] = float(top[index]/totals[index]) if totals[index] > 0 else None
                    output.append(record)
    return output


def evaluate(r):
    """Return material/risk/slot/mass/gradient-relation frames for one role."""
    c.guard()
    registry = {v['id']:v for v in c.contract()['source_tasks']+c.contract()['roles']}
    _require(r.get('id') in registry and r == registry[r['id']], 'unregistered role or C/U scope')
    _require(r['kind'] in ('source', 'outer'), 'unknown role kind')
    baseline = _baseline(r)
    pre = _pre(r, baseline)
    slots = {material:_slot(r, baseline, pre, c.read_views(r, 'P', aligned=aligned), material)
             for material, aligned in [('P', False), ('P-Align', True)]}
    old_head = 'P' if r['kind'] == 'source' else 'L-P'
    heads = {'P':c.load_model(r, old_head), 'P-Align':c.load_model(r, 'P-Align')}
    infos = {head:_model_info(r, head) for head in heads}
    meta = dict(version=VERSION, role_id=r['id'], kind=r['kind'],
        role_target=r.get('role_target', r['target']), deployment=r['target'], group=r['group'])
    material_rows, risk_rows, component_rows, mass_rows = [], [], [], []
    business_rows, influence_rows = [], []
    audits, gradients = {}, {}
    for material, slot in slots.items():
        stored, manifest = _verify_material(r, slot, infos[material][0], material)
        material_rows.append(dict(meta, material=material, rows=len(slot['x']), t=float(slot['t']),
            training_fingerprint=slot['training_fingerprint'], original_fingerprint=stored,
            original_include_t=not (r['kind'] == 'source' and material == 'P'),
            exact_fingerprint=True, total_mass=float(slot['mass'].sum()),
            class_mass_max_error=float((slot['class_mass']-1/6).abs().max()),
            ordered_row_keys_sha256=slot['row_keys_sha256'],
            material_manifest=str(manifest.relative_to(c.ROOT)) if manifest is not None else None,
            source_parents=len(pre), C_parents=len(baseline['cp']), M=8,
            target_U_training_numeric_reads=0, actual_H_reads=0, new_fit=False))
        for name, left, right in slot['ranges']:
            for label in range(6):
                mask = slot['y'][left:right] == label
                mass_rows.append(dict(meta, material=material, slot=name, label=label,
                    business=LABELS[label], is_U=label in r['missing'], rows=int(mask.sum()),
                    mass=float(slot['mass'][left:right][mask].sum()),
                    row_start=left, row_stop=right))
        for head, model in heads.items():
            c.guard()
            theta = _theta(model, slot)
            audit = _audit(theta, slot)
            audits[(material, head)] = audit
            own = material == head
            info, path = infos[head]
            sealed_objective = float(info['optimizer']['objective'])
            sealed_gradient = float(info['optimizer']['max_gradient'])
            if own:
                _require(audit['max_gradient'] <= 1e-5 and
                         abs(audit['objective']-sealed_objective) <= 1e-10 and
                         abs(audit['max_gradient']-sealed_gradient) <= 1e-10,
                         'diagonal original-fit objective/stationarity replay failed')
            scalars = {k:v for k,v in audit.items() if not isinstance(v, torch.Tensor)}
            risk_rows.append(dict(meta, material=material, head=head, reference_arm=old_head,
                own_material=own, original_fit_replay_verified=own,
                original_objective=sealed_objective, original_max_gradient=sealed_gradient,
                objective_minus_head_original=audit['objective']-sealed_objective,
                model_sidecar=str(path.relative_to(c.ROOT)), **scalars))
            influence_rows.extend(_row_influence(dict(meta, missing_business_ids=list(r['missing'])),
                                                  material, head, slot, audit))
            for name, left, right in slot['ranges']:
                base_mask = torch.zeros(len(slot['x']), device=c.device(), dtype=torch.bool)
                base_mask[left:right] = True
                for subset in ('all', 'C', 'U'):
                    is_u = torch.zeros_like(base_mask)
                    for label in r['missing']:
                        is_u |= slot['y'] == label
                    mask = base_mask if subset == 'all' else base_mask & (is_u if subset == 'U' else ~is_u)
                    gradient, mass, contribution = _component(audit, slot, mask)
                    gradients[(material, head, name, subset)] = gradient
                    keys = [slot['row_keys'][i] for i in torch.nonzero(mask, as_tuple=True)[0].cpu().tolist()]
                    component_rows.append(dict(meta, material=material, head=head, slot=name,
                        subset=subset, rows=int(mask.sum()), mass=mass, weighted_CE=contribution,
                        CE_per_unit_mass=contribution/mass if mass > 0 else None,
                        ordered_row_keys_sha256=hashlib.sha256(json.dumps(keys,
                            ensure_ascii=False, separators=(',', ':')).encode()).hexdigest(),
                        row_start=left, row_stop=right, **_norms(gradient)))
                for label in range(6):
                    mask = base_mask & (slot['y'] == label)
                    gradient, mass, contribution = _component(audit, slot, mask)
                    business_rows.append(dict(meta, material=material, head=head, slot=name,
                        label=label, business=LABELS[label], is_U=label in r['missing'],
                        rows=int(mask.sum()), mass=mass, weighted_CE=contribution,
                        CE_per_unit_mass=contribution/mass if mass > 0 else None,
                        row_start=left, row_stop=right, **_norms(gradient)))
            component_rows.append(dict(meta, material=material, head=head, slot='L2', subset='all',
                rows=0, mass=0., weighted_CE=0., L2=audit['L2'],
                CE_per_unit_mass=None, row_start=-1, row_stop=-1,
                ordered_row_keys_sha256=None, **_norms(audit['gradient_L2'])))
    # Both materials must have exactly the same independent non-generated rows.
    p, aligned = slots['P'], slots['P-Align']
    _require(p['ranges'] == aligned['ranges'] and p['row_keys'] == aligned['row_keys'] and
             torch.equal(p['y'], aligned['y']) and torch.equal(p['mass'], aligned['mass']) and
             torch.equal(p['mu'], aligned['mu']) and torch.equal(p['scale'], aligned['scale']),
             'material contrast changed labels, mass, row association or coordinates')
    for name, left, right in p['ranges']:
        if name != 'generated':
            _require(torch.equal(p['x'][left:right], aligned['x'][left:right]),
                     'non-generated matrix block changed: '+name)
    theta_old, theta_new = _theta(heads['P'], p), _theta(heads['P-Align'], p)
    displacement = theta_new-theta_old
    # Remove only the known common-bias gauge. Weight L2 is never altered.
    displacement = displacement.clone()
    displacement[:, 167] -= displacement[:, 167].mean()
    relation_rows = []
    for head in ('P', 'P-Align'):
        whole_delta = audits[('P-Align', head)]['gradient']-audits[('P', head)]['gradient']
        generated_delta = (gradients[('P-Align', head, 'generated', 'all')]-
                           gradients[('P', head, 'generated', 'all')])
        decomposition_error = float((whole_delta-generated_delta).abs().max())
        _require(decomposition_error <= 1e-10, 'generated-only gradient-change decomposition failed')
        for subset in ('all', 'C', 'U'):
            difference = (gradients[('P-Align', head, 'generated', subset)]-
                          gradients[('P', head, 'generated', subset)])
            dot = float((difference*displacement).sum())
            denominator = float(difference.norm()*displacement.norm())
            relation_rows.append(dict(meta, evaluated_head=head, subset=subset,
                generated_gradient_delta_norm=float(difference.norm()),
                generated_gradient_delta_max=float(difference.abs().max()),
                parameter_displacement_norm=float(displacement.norm()),
                dot_gradient_change_parameter_displacement=dot,
                cosine_negative_gradient_change_vs_displacement=-dot/denominator if denominator > 0 else None,
                whole_vs_generated_gradient_delta_error=decomposition_error,
                new_risk_gradient_dot_displacement=float((audits[('P-Align', head)]['gradient']*displacement).sum()),
                new_material_objective_old_head=audits[('P-Align', 'P')]['objective'],
                new_material_objective_new_head=audits[('P-Align', 'P-Align')]['objective'],
                old_material_objective_old_head=audits[('P', 'P')]['objective'],
                old_material_objective_new_head=audits[('P', 'P-Align')]['objective'],
                bias_common_shift_removed=True, original_weight_L2_unchanged=True,
                interpretation='descriptive finite head difference; not an update rule, influence estimate or causal attribution'))
    return dict(materials=pd.DataFrame(material_rows), risks=pd.DataFrame(risk_rows),
        slots=pd.DataFrame(component_rows), class_mass=pd.DataFrame(mass_rows),
        business_risk=pd.DataFrame(business_rows), row_influence=pd.DataFrame(influence_rows),
        gradient_relation=pd.DataFrame(relation_rows), checks=dict(passed=True, role_id=r['id'],
            exact_material_fingerprints=2, original_diagonal_risk_replays=2,
            fixed_material_head_cells=4, original_stationarity_gate=1e-5,
            original_replay_gate=1e-10, no_new_fit=True, no_parameter_updates=True,
            no_Hessian=True, no_query_or_H_input=True, input_row_keys_equal=True,
            original_non_generated_slots_bit_exact=True,
            six_business_risk_and_gradient=True,
            row_concentration_fractions=[.01, .05, .10],
            concentration_changes_risk_or_sample_membership=False))
