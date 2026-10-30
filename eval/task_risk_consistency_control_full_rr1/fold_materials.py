"""TRC1 globally content-held-out, matched-small training materials.

This module does not fit a model, load an old runtime, generate a view, or read
held numeric data.  All package reads pass through the new common capability.
Unlike CMA1's historical source branch, both source and outer roles use the
same four small slots and a predeclared t=4.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

import common as c


VERSION = 'TRC1-global-C-fold-matched-small-v1'
M = 8
T = 4.
SLOT_NAMES = ('source-real', 'source-CORAL', 'source-generated', 'C-real')
SLOT_MASSES = (1/3, .3, 1/30, 1/3)
_METADATA = {}


def _require(ok, message):
    if not bool(ok):
        raise RuntimeError('TRC1 materials: '+message)


def _json_hash(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def _frame_fingerprint(frame, columns):
    """Order-sensitive hash of only the columns actually consumed here."""
    data = frame.loc[:, columns]
    digest = hashlib.sha256()
    digest.update(json.dumps(list(columns), separators=(',', ':')).encode())
    digest.update(str((data.shape, tuple(map(str, data.dtypes)))).encode())
    digest.update(pd.util.hash_pandas_object(data, index=False).to_numpy().tobytes())
    return digest.hexdigest()


def _tensor_fingerprint(value):
    array = value.detach().cpu().contiguous().numpy()
    digest = hashlib.sha256()
    digest.update(str((array.shape, str(array.dtype))).encode())
    digest.update(array.tobytes())
    return digest.hexdigest()


def training_fingerprint(material):
    """Exactly the original CMA1 tensor bytes/order and t convention."""
    digest = hashlib.sha256()
    for name in ('x', 'y', 'mass', 'mu', 'scale'):
        array = material[name].detach().cpu().contiguous().numpy()
        digest.update(name.encode())
        digest.update(str((array.shape, str(array.dtype))).encode())
        digest.update(array.tobytes())
    digest.update(str(float(material['t'])).encode())
    return digest.hexdigest()


def _truths(frame):
    result = np.asarray(c.truths(frame), dtype=np.int64)
    _require(result.shape == (len(frame),) and np.isin(result, np.arange(6)).all(),
             'unknown or malformed six-business labels')
    return result


def _root(matrix, power):
    values, vectors = torch.linalg.eigh((matrix+matrix.T)/2)
    _require(torch.isfinite(values).all() and (values > 0).all(),
             'original CORAL covariance is not positive definite')
    return (vectors*values.pow(power))@vectors.T


def _weights(source, cp, missing):
    """Original per-business/per-source rule, with fold-local denominators."""
    ys, yc = _truths(source), _truths(cp)
    ws, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    _require(len(protocols) in (2, 3), 'source deployment count changed')
    for label in range(6):
        share = 1. if label in missing else .5
        for protocol in protocols:
            ix = np.flatnonzero((ys == label) & source.protocol.eq(protocol).to_numpy())
            _require(len(ix) > 0, 'a required source deployment/business is absent')
            ws[ix] = share/(6*len(protocols)*len(ix)*2)
        if label not in missing:
            ix = np.flatnonzero(yc == label)
            _require(len(ix) > 0, 'a required training-C business is absent')
            wc[ix] = .5/(6*len(ix))
    _require(not np.isin(yc, list(missing)).any(), 'target-U numeric row entered C')
    return (c.tensor(ws), c.tensor(wc), c.tensor(ys, torch.long),
            c.tensor(yc, torch.long))


def _fold(r, fold_index):
    """None is the separately registered full-C final-fit scope."""
    if fold_index is None:
        return dict(index=None, held_contents=[], train_contents=sorted(r['C_contents']))
    _require(isinstance(fold_index, (int, np.integer)) and not isinstance(fold_index, bool)
             and 0 <= int(fold_index) < 4, 'invalid fixed C fold index')
    folds = r['C_folds']
    _require(len(folds) == 4, 'four frozen C folds required')
    matches = [v for v in folds if v['index'] == int(fold_index)]
    _require(len(matches) == 1, 'missing/duplicate frozen C fold')
    f = matches[0]
    held, train = sorted(f['held_contents']), sorted(f['train_contents'])
    _require(not set(held)&set(train) and sorted(held+train) == sorted(r['C_contents']),
             'C fold is not a disjoint partition')
    return dict(index=int(fold_index), held_contents=held, train_contents=train)


def prepare_metadata(r):
    """P0-only inventory; return copies while retaining private META caches.

    The coordinator calls this for all registered roles before entering P1.
    build never reopens complete metadata after its training capability starts.
    No numeric column is requested or cached by this function.
    """
    _require(c._PHASE == 'P0', 'complete metadata inventory must occur in P0')
    names = ('source-post', 'source-pre', 'C-post', 'source-pre-flow')
    if r['id'] not in _METADATA:
        frames = {}
        for name in names:
            frame = c.read_metadata(r, name)
            _require(set(c.META) <= set(frame) and not frame[c.META].isna().any().any(),
                     'metadata schema or null identity: '+name)
            frames[name] = frame.loc[:, c.META].reset_index(drop=True).copy(deep=True)
        _METADATA[r['id']] = frames
    return {name: frame.copy(deep=True) for name, frame in _METADATA[r['id']].items()}


def _metadata(r, name):
    _require(r['id'] in _METADATA and name in _METADATA[r['id']],
             'P0 metadata cache missing; prepare all roles before P1: '+r['id'])
    return _METADATA[r['id']][name].copy(deep=True)


def _read(r, name, columns, contents):
    c.guard()
    # Filtering is checked in common and applied by Arrow before numeric load.
    frame = c.read_package(r, name, columns=columns,
                           filters=[('content_id', 'in', sorted(contents))],
                           purpose='TRC1-fold-training-'+name).reset_index(drop=True)
    _require(set(columns) <= set(frame) and set(frame.content_id) == set(contents),
             'filtered package differs from exact allowed content scope: '+name)
    return frame


def _counts(frame):
    groups = ['protocol', 'content_id', 'label_id']
    return frame.groupby(groups, observed=True).size().sort_index()


def _group_counts(frame):
    return [dict(protocol=str(protocol), label_id=str(label), visits=int(count))
            for (protocol, label), count in frame.groupby(
                ['protocol', 'label_id'], observed=True).size().sort_index().items()]


def build(r, fold_index):
    """Return fixed train-only coordinates, four-slot components and audit.

    Caller first inventories this role with prepare_metadata in P0, then
    establishes common.set_fit_scope(r, fold_index, K) before calling in P1.
    Nothing here releases held-C post; heldmeta contains identity/labels only.
    A None fold_index is supported for a later explicitly authorized full-C fit.
    """
    c.guard()
    _require(r['kind'] in ('source', 'outer') and len(c.POS) == 167,
             'registered source/outer POS167 role required')
    f = _fold(r, fold_index)
    held = set(f['held_contents'])
    source_contents = sorted(set(r['train_contents'])-held)
    c_contents = sorted(f['train_contents'])
    _require(held <= set(r['train_contents']) and
             set(r['C_contents']) <= set(r['train_contents']), 'C is not inside train contents')
    query_contents = set(r.get('validation_contents', r.get('query_contents', [])))
    _require(not query_contents & (set(source_contents)|set(c_contents)|held),
             'outer/source query content entered C construction')
    source_meta, pre_meta = _metadata(r, 'source-post'), _metadata(r, 'source-pre')
    cp_meta, flow_meta = _metadata(r, 'C-post'), _metadata(r, 'source-pre-flow')
    n0, nc0, held_n = (144, 48, 3) if r['kind'] == 'source' else (288, 64, 4)
    _require(len(source_meta) == len(pre_meta) == n0 and len(cp_meta) == nc0,
             'registered complete role resource count changed')
    _require(source_meta.visit_token.is_unique and pre_meta.visit_token.is_unique
             and cp_meta.visit_token.is_unique, 'duplicate visit identity in package metadata')
    _require(set(source_meta.content_id) == set(pre_meta.content_id) == set(r['train_contents'])
             and set(cp_meta.content_id) == set(r['C_contents']), 'original metadata content scope changed')
    _require(set(source_meta.protocol) == set(pre_meta.protocol) == set(r['sources'])
             and set(cp_meta.protocol) == {r['target']}, 'original deployment scope changed')
    if r['kind'] == 'source':
        _require(r['excluded_deployment'] not in set(source_meta.protocol)|set(cp_meta.protocol),
                 'actual target deployment entered a source task')
    if fold_index is not None:
        _require(len(held) == held_n and len(c_contents) == 3*held_n,
                 'fixed C fold size changed')
    source = _read(r, 'source-post', list(c.META)+list(c.POS), source_contents)
    pre = _read(r, 'source-pre', list(c.META)+list(c.POS), source_contents)
    flow = _read(r, 'source-pre-flow', list(c.META)+list(c.ATOMIC), source_contents)
    cp = _read(r, 'C-post', list(c.META)+list(c.POS), c_contents)
    expected_n = n0 if fold_index is None else (120 if r['kind'] == 'source' else 240)
    expected_nc = nc0 if fold_index is None else (36 if r['kind'] == 'source' else 48)
    _require(len(source) == len(pre) == expected_n and len(cp) == expected_nc,
             'fold training visit counts differ from registered exact counts')
    _require(source.visit_token.is_unique and pre.visit_token.is_unique and cp.visit_token.is_unique,
             'duplicate filtered training visit')
    _require(_counts(source).equals(_counts(pre)), 'independently ordered pre/post composition changed')
    for name, frame in [('source-post', source), ('source-pre', pre), ('C-post', cp)]:
        _require(_counts(frame).eq(4).all(), 'four complete repeats per content/deployment: '+name)
        _require(not set(frame.content_id)&held, 'held content survived package filter: '+name)
    _require(set(flow.visit_token) == set(pre.visit_token) and
             flow.visit_token.nunique() == len(pre) and not set(flow.content_id)&held,
             'connection scope differs from remaining pre parents')
    expected_flow_meta = flow_meta.loc[flow_meta.content_id.isin(source_contents), c.META]
    _require(flow[c.META].reset_index(drop=True).equals(expected_flow_meta.reset_index(drop=True)),
             'filtered connection metadata/order does not replay its metadata-only scope')
    parent_meta = pre.set_index('visit_token')[['protocol', 'content_id', 'label_id']]
    for column in ('protocol', 'content_id', 'label_id'):
        _require(np.array_equal(flow[column].to_numpy(),
                               parent_meta.loc[flow.visit_token, column].to_numpy()),
                 'connection parent metadata association changed: '+column)
    # Only originally supplied source-pre connection identities are added here.
    flow = flow.copy()
    flow['local_visit'] = flow.visit_token
    flow['content_token'] = flow.content_id.map(
        lambda value: hashlib.sha256(('pq-content:'+str(value)).encode()).hexdigest())
    heldmeta = cp_meta.loc[cp_meta.content_id.isin(held), c.META].reset_index(drop=True)
    _require(len(heldmeta) == 4*len(held) and not set(heldmeta.visit_token)&set(cp.visit_token),
             'held-C metadata completeness/visit disjointness failed')
    raw, cr = c.tensor(source[c.POS]), c.tensor(cp[c.POS])
    population = torch.cat([raw, cr])
    _require(torch.isfinite(population).all(), 'nonfinite real training POS')
    mu = population.mean(0)
    sd = population.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    main, C = (raw-mu)/scale, (cr-mu)/scale
    missing = set(map(int, r['missing']))
    _require(len(missing) == 2 and missing <= set(range(6)), 'two target-U businesses required')
    ws, wc, ys, yc = _weights(source, cp, missing)
    wp, _, yp, _ = _weights(pre, cp, missing)
    _require(abs(float(ws.sum())-1/3) < 1e-12 and abs(float(wp.sum())-1/3) < 1e-12
             and abs(float(wc.sum())-1/3) < 1e-12, 'base source/C mass changed')
    # Same original CORAL formula for source and outer, never old source bypass.
    aux = main.clone()
    eye = torch.eye(167, device=c.device(), dtype=torch.float64)
    bm = C.mean(0)
    bc = (C-bm).T@(C-bm)/(len(C)-1)
    right = _root(bc+eye, .5)
    coral_audits = []
    for protocol in sorted(source.protocol.unique()):
        ix = np.flatnonzero(source.protocol.eq(protocol).to_numpy())
        eligible = ~np.isin(_truths(source.iloc[ix]), list(missing))
        a = main[ix][eligible]
        _require(len(a) > 1, 'CORAL source C-business support missing')
        am = a.mean(0)
        ac = (a-am).T@(a-am)/(len(a)-1)
        transform = _root(ac+eye, -.5)@right
        aux[ix] = (main[ix]-am)@transform+bm
        coral_audits.append(dict(protocol=str(protocol), fit_source_C_rows=len(a),
                                 transformed_source_rows=len(ix), target_C_rows=len(C),
                                 transform_sha256=_tensor_fingerprint(transform)))
    _require(torch.isfinite(aux).all(), 'nonfinite fold-only CORAL output')
    audit = dict(version=VERSION, role_id=r['id'], kind=r['kind'], fold_index=f['index'],
        held_contents=sorted(held), source_contents=source_contents, C_train_contents=c_contents,
        source_deployments=sorted(r['sources']), C_deployment=r['target'],
        original_source_visits=n0, original_C_visits=nc0,
        retained_source_visits=len(source), retained_C_visits=len(cp),
        excluded_source_visits=n0-len(source), excluded_source_pre_visits=n0-len(pre),
        excluded_target_C_visits=nc0-len(cp),
        excluded_source_flow_rows=len(flow_meta)-len(flow), retained_source_flow_rows=len(flow),
        held_metadata_rows=len(heldmeta), global_content_exclusion=True,
        query_numeric_reads=0, held_numeric_reads=0, target_U_training_numeric_reads=0,
        source_post_metadata_sha256=_frame_fingerprint(source, c.META),
        source_pre_metadata_sha256=_frame_fingerprint(pre, c.META),
        source_pre_flow_metadata_sha256=_frame_fingerprint(flow, c.META),
        source_pre_flow_consumed_sha256=_frame_fingerprint(flow, list(c.META)+list(c.ATOMIC)),
        C_train_metadata_sha256=_frame_fingerprint(cp, c.META),
        held_metadata_sha256=_frame_fingerprint(heldmeta, c.META),
        mu_sha256=_tensor_fingerprint(mu), scale_sha256=_tensor_fingerprint(scale),
        source_counts=_group_counts(source), C_counts=_group_counts(cp),
        preprocessing='remaining real source-post + remaining C-post, population std',
        constant_scale_rule='std<=1e-12 -> 1', CORAL_ridge=1., CORAL=coral_audits,
        t=T, regularization=.0005*(1+T), old_full_role_coordinates_reused=False)
    audit['fingerprint'] = _json_hash(audit)
    smallstats = dict(rows=2*len(source)+M*len(pre)+len(cp), M=M,
        slot_rows=[len(source), len(source), M*len(pre), len(cp)],
        slot_names=list(SLOT_NAMES), slot_masses=list(SLOT_MASSES),
        class_masses=[1/6]*6, t=T, beta=.1, real_source_visits=len(source), C_visits=len(cp))
    return dict(r=r, fold=f, fold_index=f['index'], scope=audit, exclusions=audit,
        smallstats=smallstats, source=source, pre=pre, source_pre=pre,
        flow=flow, source_pre_flow=flow, cp=cp, Ctrain=cp,
        heldmeta=heldmeta, raw=raw, C_raw=cr, main=main, aux=aux, C=C,
        mu=mu, scale=scale, ws=ws, wp=wp, wc=wc, ys=ys, yp=yp, yc=yc, t=T)


def _ordered_generated(generated, pre):
    if isinstance(generated, pd.DataFrame):
        _require(set(list(c.META)+['view']+list(c.POS)) <= set(generated)
                 and len(generated) == M*len(pre), 'generated frame schema/count changed')
        _require(not generated.duplicated(['visit_token', 'view']).any()
                 and set(generated.visit_token) == set(pre.visit_token)
                 and np.array_equal(np.sort(generated.view.unique()), np.arange(M)),
                 'generated parent/view coverage changed')
        keys = pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(), M),
            np.tile(np.arange(M), len(pre))], names=['visit_token', 'view'])
        ordered = generated.set_index(['visit_token', 'view']).loc[keys].reset_index()
        for column in c.META[1:]:
            _require(np.array_equal(ordered[column].to_numpy(), np.repeat(pre[column].to_numpy(), M)),
                     'generated row metadata differs from pre parent: '+column)
        raw = c.tensor(ordered[c.POS])
    else:
        raw = c.tensor(generated)
    _require(raw.is_cuda and raw.dtype == torch.float64 and raw.shape == (M*len(pre), 167)
             and torch.isfinite(raw).all(), 'generated POS167 shape/precision/finite failure')
    return raw


def _row_metadata(bundle, relation):
    source, pre, cp = bundle['source'], bundle['pre'], bundle['cp']
    real = source[c.META].copy()
    coral = source[c.META].copy()
    generated = pre.iloc[np.repeat(np.arange(len(pre)), M)][c.META].reset_index(drop=True)
    C = cp[c.META].copy()
    frames = [real, coral, generated, C]
    for name, frame in zip(SLOT_NAMES, frames):
        frame['slot_type'] = name
        frame['input_view'] = name
        frame['view'] = np.tile(np.arange(M), len(pre)) if name == 'source-generated' else -1
        frame['row_key'] = [name+'|'+str(visit)+'|'+str(view)
                            for visit, view in zip(frame.visit_token, frame.view)]
    result = pd.concat(frames, ignore_index=True)
    result['parent_visit_key'] = result.visit_token
    result['content_key'] = result.content_id
    result['relation'] = relation
    _require(result.row_key.is_unique, 'small row-key collision')
    return result


def slot(bundle, raw_generated, K, candidate_id):
    """Build one immutable matched-small candidate, preserving fixed row order.

    raw_generated is META+view+POS DataFrame (reordered to pre) or a CUDA64 /
    array matrix with each pre parent's views 0..7 contiguous in bundle pre
    order.  K is P/G only; candidate_id is provenance, never a risk weight.
    """
    c.guard()
    _require(K in ('P', 'G') and bundle['t'] == T, 'unknown relation/fixed t changed')
    raw = _ordered_generated(raw_generated, bundle['pre'])
    gx = (raw-bundle['mu'])/bundle['scale']
    x = torch.cat([bundle['main'], bundle['aux'], gx, bundle['C']])
    y = torch.cat([bundle['ys'], bundle['ys'], bundle['yp'].repeat_interleave(M), bundle['yc']])
    mass = torch.cat([bundle['ws'], .9*bundle['ws'],
                      (.1*bundle['wp']/M).repeat_interleave(M), bundle['wc']])
    _require(x.is_cuda and x.dtype == torch.float64 and y.is_cuda and y.dtype == torch.long
             and mass.is_cuda and mass.dtype == torch.float64 and
             len(x) == len(y) == len(mass) == bundle['smallstats']['rows']
             and torch.isfinite(x).all() and torch.isfinite(mass).all()
             and (mass > 0).all() and abs(float(mass.sum())-1.) < 1e-12,
             'small matrix precision/count/finite/mass failed')
    class_mass = F.one_hot(y, 6).double().T@mass
    _require(float((class_mass-1/6).abs().max()) < 1e-12, 'small six-class mass changed')
    offsets = np.cumsum([0]+bundle['smallstats']['slot_rows'])
    observed_slot_mass = [float(mass[int(a):int(b)].sum()) for a, b in zip(offsets[:-1], offsets[1:])]
    _require(max(abs(a-b) for a, b in zip(observed_slot_mass, SLOT_MASSES)) < 1e-12,
             'matched-small four-slot total masses changed')
    rows = _row_metadata(bundle, K)
    rows['label'] = y.detach().cpu().numpy()
    rows['sample_mass'] = mass.detach().cpu().numpy()
    out = dict(x=x, y=y, mass=mass, mu=bundle['mu'], scale=bundle['scale'], t=T,
               heldmeta=bundle['heldmeta'].copy(), row_metadata=rows,
               scope=bundle['scope'], smallstats=dict(bundle['smallstats'],
                   observed_slot_masses=observed_slot_mass, observed_class_masses=class_mass.cpu().tolist()))
    out['training_fingerprint'] = training_fingerprint(out)
    out['row_fingerprint'] = _frame_fingerprint(rows, list(rows.columns))
    out['provenance'] = dict(version=VERSION, role_id=bundle['r']['id'], kind=bundle['r']['kind'],
        fold_index=bundle['fold_index'], relation=K, candidate_id=str(candidate_id),
        global_scope_fingerprint=bundle['scope']['fingerprint'], M=M, beta=.1, t=T,
        slot_names=list(SLOT_NAMES), slot_masses=observed_slot_mass,
        training_fingerprint=out['training_fingerprint'], row_fingerprint=out['row_fingerprint'],
        preprocessing_frozen_across_candidates=True, held_numeric_reads=0,
        source_query_reads=0, H_reads=0, target_U_training_numeric_reads=0,
        old_source_generated_mass_two_thirds_used=False)
    return out
