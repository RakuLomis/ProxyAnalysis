"""PSD1 read-only training assets and pure frozen prediction mathematics.

No historical runner, kernel constructor, generator or H reader is imported.
All payload readers are called only by the parent's budgeted worker.  Source
query post/labels have no route through this module.
"""
from common import *
import ast
import types

_COORDINATES = None
_HEAD_ADAPTER = None
_CENTERED_HEAD = None
HEADS = ('P-LIN', 'P-LOCAL4', 'P-LOCAL4-GroupTarget')
CORRECTION_NAMES = {'P-LIN': 'PC-LIN', 'P-LOCAL4': 'PC-LOCAL4',
                    'P-LOCAL4-GroupTarget': 'PC-LOCAL4-GT'}
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']


def fingerprint(data, mu, scale, t):
    """Original GBD/MGD/PCV/PAD ordered, unrounded byte fingerprint."""
    digest = hashlib.sha256()
    for key, value in [('x', data['x']), ('y', data['y']), ('mass', data['mass']),
                       ('mu', mu), ('scale', scale)]:
        digest.update(key.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    digest.update(str(float(t)).encode())
    return digest.hexdigest()


def cc1_fingerprint(data, t):
    """CC1 small-slot producer additionally hashes shape and dtype."""
    digest = hashlib.sha256()
    for key in ('x', 'y', 'mass', 'mu', 'scale'):
        value = data[key].detach().cpu().contiguous().numpy()
        digest.update(key.encode())
        digest.update(str((value.shape, str(value.dtype))).encode())
        digest.update(value.tobytes())
    digest.update(str(float(t)).encode())
    return digest.hexdigest()


def _extract(path, functions, constants=(), extra=None):
    """Extract named pure definitions; imports, fit runners and I/O are absent."""
    path = old_file(path, 'PSD1 frozen pure mathematical definitions')
    tree = ast.parse(fs(path).read_text(encoding='utf-8-sig'), filename=str(path))
    selected, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            selected.append(node); found.add(node.name)
        elif isinstance(node, ast.Assign):
            names = {target.id for target in node.targets if isinstance(target, ast.Name)}
            if names and names <= set(constants):
                selected.append(node); found.update(names)
    require(found == set(functions) | set(constants), 'PSD1 exact pure-definition allowlist')
    environment = dict(globals())
    if extra: environment.update(extra)
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])),
                 str(path), 'exec'), environment)
    return types.SimpleNamespace(**{name: environment[name] for name in found})


def coordinates():
    """PTP's same-scope, real-post-only standardization and CORAL algebra."""
    global _COORDINATES
    if _COORDINATES is None:
        _COORDINATES = _extract(ROOT/'eval/paired_prototype_transfer/coordinates.py',
            {'_raw', 'root', 'fit', 'transform', 'inverse', 'coral'})
    return _COORDINATES


def fit_coordinates(source, cp):
    return coordinates().fit(source, cp)


def coral(coordinate, raw, protocols):
    return coordinates().coral(coordinate, raw, protocols)


def weights(source, cp, missing):
    """Exact CC1 real-source/CORAL-source/C global and class quality rule."""
    ys, yc = truths(source), truths(cp)
    wm, wc = np.zeros(len(source)), np.zeros(len(cp))
    protocols = sorted(source.protocol.unique())
    require(len(protocols) in (2, 3), 'PSD1 source deployment support')
    for label in range(6):
        share = 1 if label in missing else .5
        for protocol in protocols:
            take = np.flatnonzero((ys == label) & source.protocol.eq(protocol).to_numpy())
            require(len(take) > 0, 'PSD1 missing source business')
            wm[take] = share / (6 * len(protocols) * len(take) * 2)
        if label not in missing:
            take = np.flatnonzero(yc == label)
            require(len(take) > 0, 'PSD1 C business missing')
            wc[take] = .5 / (6 * len(take))
    mass = tensor(np.r_[wm, wm, wc]); y = tensor(np.r_[ys, ys, yc], torch.long)
    require(bool((mass > 0).all()) and abs(float(mass.sum()) - 1) < 1e-12,
            'PSD1 S positive total mass')
    require(float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1 / 6).abs().max()) < 1e-12,
            'PSD1 S equal six-class mass')
    return mass, y


def _package_entry(r, name):
    require(name in {'source-post', 'C-post', 'source-pre'}, 'PSD1 training-only package kind')
    cfg = contract(); registry = {v['id']: v for v in cfg['roles'] + cfg.get('source_tasks', [])}
    require(r['id'] in registry and registry[r['id']] == r,
            'PSD1 caller changed registered training role')
    entry = cfg.get('packages', {}).get(r['id'], {}).get(name, {})
    path = ROOT / entry['path'] if entry.get('path') else CC1/'packages'/r['id']/(name+'.parquet')
    metadata = (ROOT / entry['metadata_path'] if entry.get('metadata_path')
                else path.with_suffix('.package.json'))
    info = read(old_file(metadata, 'PSD1 training package metadata'))
    old_file(path, 'PSD1 authorized training package')
    require(info['role_id'] == r['id'] and info['kind'] == name and
            info['sha256'] == cfg['fixed'][rel(path)], 'PSD1 training package identity/hash')
    return path, info


def package_frame(r, name, *, numerical=True):
    """Arrow field/content projection precedes numerical materialization."""
    guard()
    require(not (name == 'source-pre' and numerical),
            'PSD1 only needs source-pre identity rows, not new pre numerical extraction')
    path, info = _package_entry(r, name)
    contents = sorted(r['C_contents'] if name == 'C-post' else r['train_contents'])
    require(not set(contents) & set(r['validation_contents']), 'PSD1 held content denied')
    columns = IDENTITY + (['Z167-POS_' + key for key in REPCOLS] if numerical else [])
    require(set(columns) <= set(info['columns']), 'PSD1 projected training package schema')
    frame = ds.dataset(str(fs(path))).to_table(columns=columns,
        filter=ds.field('content_id').isin(contents)).to_pandas()
    protocols = {r['target']} if name == 'C-post' else set(r['sources'])
    require(len(frame) == 4 * len(contents) * len(protocols) and frame.visit_token.is_unique
            and set(frame.content_id) == set(contents) and set(frame.protocol) == protocols
            and frame.groupby(['protocol', 'content_id']).size().eq(4).all()
            and not frame[columns].isna().any().any(), 'PSD1 exact training package membership')
    if name == 'C-post':
        require(not set(truths(frame)) & set(r['missing']), 'PSD1 target-U post denied')
    if numerical:
        frame = frame.rename(columns=dict(zip(columns[4:], REPCOLS)))
        require(np.isfinite(frame[REPCOLS].to_numpy(dtype=np.float64)).all(),
                'PSD1 finite real training post')
    audit_read(path, 'PSD1 train scope projected ' + name, role_id=r['id'], package=name,
        side='post' if numerical else 'metadata', columns=columns, rows=len(frame),
        contents=contents, filtered_before_numeric=True, actual_H_reads=0,
        target_U_training_numeric_reads=0)
    return frame


def _members(frame, slot):
    records = []
    for value in frame[IDENTITY].to_dict('records'):
        records.append(dict(parent_token=str(value['visit_token']), source_deployment=value['protocol'],
            content_id=value['content_id'], business_label=value['label_id'],
            class_id=LABELS.index(value['label_id']), view=-1, slot_type=slot))
    return records


def training_post(r):
    """One shared coordinate for RR/S and every κ in this exact task."""
    guard(); source = package_frame(r, 'source-post'); cp = package_frame(r, 'C-post')
    coordinate = coordinates().fit(source, cp)
    mass, y = weights(source, cp, r['missing'])
    x = torch.cat([coordinate['main'], coordinate['aux'], coordinate['C']])
    coordinate.update(x=x, y=y, mass=mass,
        reference_x=torch.cat([coordinate['main'], coordinate['C']]),
        members=_members(source, 'real-source') + _members(source, 'CORAL-source') + _members(cp, 'real-C'))
    require(len(x) in (336, 640) and len(coordinate['reference_x']) in (192, 352),
            'PSD1 shared real-post coordinate member counts')
    return coordinate


def _head_adapter():
    global _HEAD_ADAPTER
    if _HEAD_ADAPTER is None:
        basis = _extract(ROOT/'eval/conditional_mean_bias/context_basis.py',
            {'_array', '_inputs', '_uncentered', 'transform', 'support'}, {'VERSION'})
        head = _extract(ROOT/'eval/conditional_mean_bias/bias_head.py',
            {'_relative', '_audit', 'predict'}, {'VERSION'}, dict(context_basis=basis))
        _HEAD_ADAPTER = types.SimpleNamespace(predict=head.predict, transform=basis.transform,
            support=basis.support, basis=basis, head=head)
    return _HEAD_ADAPTER


def load_frozen_heads(r):
    guard(); scope = final_scope(r)
    entry = contract()['head_assets'][r['id']][scope['id']]
    receipt = read(old_file(ROOT/entry['complete_path'], 'PSD1 final frozen head receipt'))
    meta = read(old_file(ROOT/entry['model_metadata'], 'PSD1 final head metadata'))
    logs = read(old_file(ROOT/entry['logs_path'], 'PSD1 original head acceptance'))
    require(receipt.get('passed') is True and logs.get('passed') is True and
            receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id'] and
            receipt['heads'] == 10 and meta['scope_id'] == scope['id'],
            'PSD1 frozen final ten-head producer identity')
    models = artifact(ROOT/entry['model_path'])
    require(len(models) == 10 and set(HEADS) <= set(models), 'PSD1 required frozen heads')
    selected = {name: models[name] for name in HEADS}; adapter = _head_adapter()
    for name, model in selected.items():
        require(model['context'] == scope['id']+'|'+name and model['version'] == adapter.head.VERSION
                and model['basis']['version'] == adapter.basis.VERSION and
                model['theta'].is_cuda and model['theta'].dtype == torch.float64
                and model['eta'].shape == (167,) and bool(torch.isfinite(model['theta']).all()),
                'PSD1 frozen head numerical identity')
    pair, group = selected['P-LOCAL4'], selected['P-LOCAL4-GroupTarget']
    require(pair['penalty'] == group['penalty'], 'PSD1 paired/group original penalty shared')
    for key in ('training_q', 'feature_center', 'mass'):
        require(torch.equal(pair['basis'][key], group['basis'][key]), 'PSD1 paired/group shared basis '+key)
    # Same accepted final C scope; no held or unrelated scope is loaded.
    ep = artifact(ROOT/entry['error_path']); checks = []
    for name, model in selected.items():
        require(torch.equal(model['basis']['training_q'], ep['qP']) and
                torch.equal(model['basis']['mass'], ep['mass']), 'PSD1 original head training identity')
        psi = adapter.transform(model['basis'], ep['qP'])
        target = ep['errorPGT' if name.endswith('GroupTarget') else 'errorP']
        with torch.enable_grad():
            check = adapter.head._audit(psi, target, ep['mass'], model['eta'], model['theta'], model['penalty'])
        checks.append(dict(head=name, **check))
    return selected, dict(passed=True, scope_id=scope['id'], heads=checks,
                         mu=ep['mu'], scale=ep['scale'], new_head_fits=0)


def centered_info(model, context):
    global _CENTERED_HEAD
    if _CENTERED_HEAD is None:
        _CENTERED_HEAD = _extract(ROOT/'eval/parent_conditional_variation/material.py',
            {'center', 'centered_head'}, extra={'frozen_adapter': types.SimpleNamespace(adapter=_head_adapter)})
    return _CENTERED_HEAD.centered_head(model, context['q'],
        context['meta'].class_id.to_numpy(int), context['parent_mass'])


def cached_corrections(r, context, heads):
    """Replay predictions against authenticated PCV q/d caches, preserving bits."""
    guard(); values = {}; q = None
    for name in HEADS:
        path = PCV/'materials'/r['id']/(CORRECTION_NAMES[name]+'-diagnostics.pt')
        value = artifact(path)
        require(value['parent_tokens'] == context['meta'].parent_token.tolist(),
                'PSD1 frozen correction exact canonical parent join')
        require(value['q'].shape == (96, 3) and value['d'].shape == (96, 167),
                'PSD1 cached q/d dimensions')
        if q is None: q = value['q']; context['q'] = q
        else: require(torch.equal(q, value['q']), 'PSD1 frozen heads share exact q')
        info = centered_info(heads[name], context)
        error = relative(info['d'], value['d'], 'PSD1 frozen head prediction/cached d replay')
        # The accepted PCV bytes define the old ID material. No fresh rounding
        # changes an otherwise compatible historical endpoint.
        info['d'] = value['d']
        info['cached_source'] = rel(path); info['cached_source_sha256'] = sha(path)
        info['cached_prediction_replay_error'] = error
        values[name] = info
    return values


def small_slot(r, baseline):
    """Rebuild only the frozen CC-P-V risk for exact L-P reuse validation."""
    guard(); pre = package_frame(r, 'source-pre', numerical=False)
    n = len(pre); source = baseline['source']; cp = baseline['cp']
    require(n == len(source) == 288 and pre.groupby(['protocol','content_id','label_id']).size().sort_index()
            .equals(source.groupby(['protocol','content_id','label_id']).size().sort_index()),
            'PSD1 original pre/post small-slot cohort composition')
    path = CC1/'views'/r['id']/'CC-P-V.parquet'
    meta = read(old_file(path.with_suffix('.json'), 'PSD1 L-P original view metadata'))
    old_file(path, 'PSD1 L-P original M8 source views')
    require(meta['task_id'] == r['id'] and meta['method'] == 'CC-P-V' and meta['M'] == 8
            and meta['sha256'] == contract()['fixed'][rel(path)], 'PSD1 L-P original M8 identity')
    columns = IDENTITY + ['view'] + ['Z167-POS_' + key for key in REPCOLS]
    views = ds.dataset(str(fs(path))).to_table(columns=columns,
        filter=ds.field('content_id').isin(sorted(r['train_contents']))).to_pandas()
    require(len(views) == 2304 and views.visit_token.nunique() == n
            and not views.duplicated(['visit_token','view']).any(), 'PSD1 complete original L-P views')
    keys = pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(),8), np.tile(np.arange(8),n)],
                                    names=['visit_token','view'])
    views = views.set_index(['visit_token','view']).loc[keys].reset_index()
    for key in ('protocol','content_id','label_id'):
        require(np.array_equal(views[key].to_numpy(),np.repeat(pre[key].to_numpy(),8)),
                'PSD1 original L-P view/pre lineage '+key)
    gx = (tensor(views[columns[5:]].to_numpy(dtype=np.float64)) - baseline['mu']) / baseline['scale']
    pm, py = weights(pre, cp, r['missing'])
    mass = torch.cat([baseline['mass'][:n], .9*baseline['mass'][n:2*n],
                      (.1*pm[:n]/8).repeat_interleave(8), baseline['mass'][2*n:]])
    y = torch.cat([baseline['y'][:n], baseline['y'][n:2*n],py[:n].repeat_interleave(8),baseline['y'][2*n:]])
    data = dict(x=torch.cat([baseline['main'],baseline['aux'],gx,baseline['C']]),y=y,mass=mass,
                mu=baseline['mu'],scale=baseline['scale'],members=[],t=float(r['ptp_t']))
    require(data['x'].shape == (2944,167) and abs(float(mass.sum())-1)<1e-12 and
            float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
            'PSD1 L-P exact small-slot risk counts/mass')
    audit_read(path,'PSD1 L-P original training-risk replay',role_id=r['id'],columns=columns,rows=len(views),
               source_only=True,filtered_before_numeric=True,new_generation=0)
    data['training_fingerprint'] = cc1_fingerprint(data, r['ptp_t'])
    return data
