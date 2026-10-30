"""MGD1 C-content-out source/target-input diagnosis, not a training gate.

Normal execution consumes authenticated PTP1 source M8 views and CMA1 target
M8 zero-delta clouds.  It never loads a kernel, generates a view, opens pre
packages, or silently rebuilds a missing cache.  Probe/CORAL coordinates and
all probe training rows exclude the four held C contents.  No full-C delta is
applied anywhere, including the probe's source-U training material.
"""
from common import *
import hashlib
import numeric


VERSION = 'MGD1-C4-unshifted-source-target-probe-v1'
BLOCKS = {'all': (0, 167), 'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']


def _path(value):
    if isinstance(value, dict):
        value = value['path']
    p = Path(value)
    return p if p.is_absolute() else ROOT/p


def _json(value, purpose):
    return read(old_file(_path(value), purpose))


def _fold(r, fold):
    index = int(fold['index'] if isinstance(fold, dict) else fold)
    matches = [v for v in r['C_folds'] if int(v['index']) == index]
    require(r['kind'] == 'outer' and len(matches) == 1, 'MGD1 registered formal C fold')
    f = matches[0]
    require(len(f['train_contents']) == 12 and len(f['held_contents']) == 4
            and not set(f['train_contents'])&set(f['held_contents'])
            and set(f['train_contents'])|set(f['held_contents']) == set(r['C_contents']),
            'MGD1 C fourfold train/held scope')
    return f


def _directory(r, f):
    return OUT/'source-diagnostics'/r['id']/('fold-'+str(f['index']))


def _relative(actual, expected, message):
    error = float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.))
    require(error <= 1e-10, message)
    return error


def _training_post(r, name, contents, purpose, held_barrier=None):
    """Arrow-filter content membership before the numerical column read."""
    require(name in {'source-post', 'C-post'}, 'MGD1 diagnostic post-only reader')
    contents = sorted(set(map(str, contents)))
    require(set(contents) <= set(r['train_contents'])
            and not set(contents)&set(r['validation_contents']),
            'MGD1 diagnostic cannot read global held contents')
    if name == 'C-post':
        require(set(contents) <= set(r['C_contents']), 'MGD1 target U post is forbidden')
    if held_barrier is not None:
        sealed(held_barrier)
    p = CC1/'packages'/r['id']/(name+'.parquet')
    m = _json(p.with_suffix('.package.json'), 'MGD1 diagnostic scoped package metadata')
    old_file(p, 'MGD1 diagnostic allowed scoped post')
    require(m['role_id'] == r['id'] and m['kind'] == name,
            'MGD1 diagnostic package role/kind')
    require(m['sha256'] == contract()['fixed'][rel(p)], 'MGD1 diagnostic package digest authority')
    native = IDENTITY+['Z167-POS_'+v for v in REPCOLS]
    require(set(native) <= set(m['columns']), 'MGD1 diagnostic projected schema')
    d = ds.dataset(p).to_table(columns=native,
        filter=ds.field('content_id').isin(contents)).to_pandas()
    d = d.rename(columns=dict(zip(native[4:], REPCOLS)))
    protocols = set(r['sources']) if name == 'source-post' else {r['target']}
    require(set(d.content_id.astype(str)) == set(contents) and set(d.protocol) == protocols
            and d.visit_token.is_unique and len(d) == len(contents)*len(protocols)*4
            and d.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'MGD1 diagnostic post member coverage')
    require(np.isfinite(d[REPCOLS].to_numpy(dtype=np.float64)).all(),
            'MGD1 diagnostic finite post values')
    audit_read(p, purpose, role_id=r['id'], columns=native, rows=len(d),
               allowed_contents=contents, filtered_before_numeric=True,
               held_target_post=held_barrier is not None)
    return d


def _root(matrix, power):
    ev, vectors = torch.linalg.eigh((matrix+matrix.T)/2)
    require(bool((ev > 0).all()), 'MGD1 frozen-formula CORAL SPD')
    return (vectors*ev.pow(power))@vectors.T


def fit_coordinates(source, cp):
    """Exact PTP1 coordinates.fit algebra, on the supplied allowed fold only."""
    raw, cr = tensor(source[REPCOLS]), tensor(cp[REPCOLS])
    population = torch.cat([raw, cr])
    mu = population.mean(0)
    sd = population.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw-mu)/scale, (cr-mu)/scale
    eye = torch.eye(len(mu), device=device(), dtype=torch.float64)
    bm = cx.mean(0)
    bc = (cx-bm).T@(cx-bm)/(len(cx)-1)
    right = _root(bc+eye, .5)
    sy, cy = truths(source), truths(cp)
    labels = sorted(set(cy.tolist()))
    require(len(labels) == 4, 'MGD1 diagnostic four retained C businesses')
    aux = x.clone()
    maps = {}
    for protocol in sorted(source.protocol.unique()):
        ix = np.flatnonzero(source.protocol.eq(protocol).to_numpy())
        a = x[ix][np.isin(sy[ix], labels)]
        am = a.mean(0)
        ac = (a-am).T@(a-am)/(len(a)-1)
        matrix = _root(ac+eye, -.5)@right
        aux[ix] = (x[ix]-am)@matrix+bm
        maps[str(protocol)] = dict(source_mean=am, target_mean=bm, matrix=matrix)
    require(bool(torch.isfinite(aux).all()), 'MGD1 diagnostic finite CORAL')
    return dict(mu=mu, scale=scale, main=x, C=cx, aux=aux, coral=maps)


def apply_coral(s, frame):
    x = (tensor(frame[REPCOLS])-s['mu'])/s['scale']
    out = torch.empty_like(x)
    for protocol in sorted(frame.protocol.unique()):
        require(str(protocol) in s['coral'], 'MGD1 diagnostic CORAL source deployment')
        take = np.flatnonzero(frame.protocol.eq(protocol).to_numpy())
        m = s['coral'][str(protocol)]
        out[take] = (x[take]-m['source_mean'])@m['matrix']+m['target_mean']
    return out*s['scale']+s['mu']


def _fingerprint(x, y, mass, mu, scale, t):
    h = hashlib.sha256()
    for key, value in [('x', x), ('y', y), ('mass', mass), ('mu', mu), ('scale', scale)]:
        h.update(key.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(str(float(t)).encode())
    return h.hexdigest()


def probe_training_arrays(r, source, cp, s):
    """Pure construction of the 144-row RR-style risk, never adding a delta."""
    sy, cy = truths(source), truths(cp)
    missing = set(map(int, r['missing']))
    use = np.flatnonzero(np.isin(sy, list(missing)))
    require(len(source) == 240 and len(cp) == 48 and len(use) == 96,
            'MGD1 fold scale 240+48 and probe C48+source-U96')
    x = torch.cat([s['C'], s['aux'][use]])
    y = tensor(np.r_[cy, sy[use]], torch.long)
    mass = torch.empty(len(y), device=device(), dtype=torch.float64)
    for label in range(6):
        take = y == label
        expected = 48 if label in missing else 12
        require(int(take.sum()) == expected, 'MGD1 probe class row count')
        mass[take] = 1/(6*expected)
    require(abs(float(mass.sum())-1) <= 1e-12
            and float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()) <= 1e-12,
            'MGD1 probe mass conservation')
    return x, y, mass


def _probe(r, f, source, cp, s):
    """144-row RR-style fold risk, without the parent's full-C delta."""
    x, y, mass = probe_training_arrays(r, source, cp, s)
    t = float(r['ptp_t'])
    fingerprint = _fingerprint(x, y, mass, s['mu'], s['scale'], t)
    root = _directory(r, f)
    path = root/'probe.pt'
    if path.exists():
        meta = read(path.with_suffix('.json'))
        require(meta['role_id'] == r['id'] and int(meta['fold']) == int(f['index'])
                and meta['fingerprint'] == fingerprint and float(meta['t']) == t
                and meta['optimizer']['accepted'], 'MGD1 cached diagnostic probe provenance')
        model = artifact(path)
        require(torch.equal(model['mu'], s['mu']) and torch.equal(model['scale'], s['scale']),
                'MGD1 cached probe exact preprocessing')
        reused = True
    else:
        require(not path.with_suffix('.json').exists(), 'MGD1 unsealed probe metadata')
        model, log = numeric.fit(x, y, mass, t,
            dict(role_id=r['id'], fold=int(f['index']), arm='C-fold-RR-diagnostic-probe'))
        model.update(mu=s['mu'].detach(), scale=s['scale'].detach())
        put(path, model, role_id=r['id'], fold=int(f['index']), fingerprint=fingerprint,
            t=t, optimizer=log, training_rows=144, C_rows=48, source_U_rows=96,
            full_C_delta_used=False, scope='C-content-out-diagnostic-only')
        meta = read(path.with_suffix('.json'))
        reused = False
    theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
    _, _, audit = numeric.audit(theta, x, y, mass, t)
    require(audit['max_gradient'] <= 1e-5
            and audit['objective_replay_error'] < 1e-10
            and audit['gradient_replay_error'] < 1e-10
            and abs(audit['objective']-meta['optimizer']['objective']) < 1e-10,
            'MGD1 diagnostic original probe risk acceptance')
    provenance = dict(role_id=r['id'], fold=int(f['index']), fingerprint=fingerprint,
        scale_source_rows=240, scale_target_C_rows=48, training_rows=144,
        real_C_rows=48, source_U_rows=96, t=t, reused=reused,
        held_training_reads=0, target_U_reads=0, full_C_delta_used=False, **audit)
    write(root/'probe-replay.json', provenance)
    return model, provenance


def _asset_registry(r, f):
    asset = contract()['diagnostic_assets'][r['id']][str(int(f['index']))]
    sm = _json(asset['source_marker'], 'MGD1 source OOF completion')
    source_audit = _json(asset['source_audit'], 'MGD1 source OOF generation audit')
    entry = asset['pool_entry']
    side = _json(entry['metadata_path'], 'MGD1 C-fold pool sidecar, no tensor loading')
    authority = _json(asset['authority_marker'], 'MGD1 CMA C-fold completion authority')
    scope = _json(asset['scope_audits'], 'MGD1 cached C-fold donor exclusion audit')
    train, held = sorted(f['train_tokens']), sorted(f['held_tokens'])
    require(sm['passed'] and sm['task_id'] == r['id'] and sm['kind'] == 'P'
            and int(sm['held_fold']) == int(f['index']) and sm['M'] == 8
            and sm['seed'] == 20261019 and sm['source_only']
            and sm['train_tokens'] == train and sm['held_tokens'] == held
            and sm['held_real_post_consumed'] is False
            and sm['held_target_pre_consumed'] is False,
            'MGD1 source OOF is not the registered held-source P cache')
    require(sm['kernel_sha256'] == entry['sha256']
            and sm['kernel_input_sha256'] == entry['input_sha256']
            and side['sha256'] == entry['sha256']
            and side['input_sha256'] == entry['input_sha256'] and side['kind'] == 'P',
            'MGD1 source/target diagnostic kernel identity')
    require(sm['purpose'] == 'PTP1-source-C-oof'
            and sm['key'] == 'PTP1|'+r['id']+'|fold='+str(int(f['index']))
            and source_audit['passed'] and source_audit['kernel_input_sha256'] == entry['input_sha256']
            and source_audit['sampling']['method'] == 'P-V'
            and source_audit['sampling']['M'] == 8
            and source_audit['sampling']['seed'] == 20261019,
            'MGD1 frozen source M8 policy')
    require(authority['passed'] and authority['task_id'] == r['id']
            and authority['C_folds'] == r['C_folds'], 'MGD1 target C cloud authority scope')
    matched = [a for a in scope['audits'] if a['kind'] == 'P'
               and int(a['held_fold']) == int(f['index'])]
    require(len(matched) == 1, 'MGD1 one certified P C-fold scope audit')
    a = matched[0]
    require(a['passed'] and sorted(a['contents']) == train
            and sorted(a['excluded']) == held and a['logical_ridge'] == 13
            and a['nearest_contents'] == 8
            and a['center_context_residual_and_donor_exclusion'],
            'MGD1 donor-center 12/11 content-out exclusion evidence')
    require(sm['frozen_code_sha256'] == authority['frozen_code_sha256'],
            'MGD1 source/target frozen sampler implementation differs')
    source_path = _path(asset['source_path'])
    require(rel(source_path) == sm['payload_path']
            and contract()['fixed'][rel(source_path)] == sm['payload_sha256'],
            'MGD1 source payload producer mapping')
    targets = [_path(p) for p in asset['target_clouds']]
    require(len(targets) == 16 and len(set(map(str, targets))) == 16
            and all(rel(p) in authority['clouds']['P']
                    and authority['files'][rel(p)] == contract()['fixed'][rel(p)] for p in targets),
            'MGD1 exactly sixteen registered target clouds in the producer map')
    return asset, sm, authority


def _cached_paths(r, f):
    asset, source_meta, authority = _asset_registry(r, f)
    source_path = old_file(_path(asset['source_path']), 'MGD1 held source P M8 cache')
    columns = [*IDENTITY, 'view', *REPCOLS]
    source = pd.read_parquet(source_path, columns=columns)
    require(len(source) == 384 and source.visit_token.nunique() == 48
            and set(source.protocol) == set(r['sources'])
            and set(source.content_id.astype(str)) == set(f['held_contents'])
            and not source.duplicated(['visit_token', 'view']).any()
            and source.groupby('visit_token').view.apply(lambda v: sorted(v) == list(range(8))).all()
            and source.groupby(['protocol', 'content_id']).visit_token.nunique().eq(4).all(),
            'MGD1 source OOF held parent/view coverage')
    source_raw = tensor(source[REPCOLS])
    require(bool(torch.isfinite(source_raw).all()), 'MGD1 finite source OOF values')
    audit_read(source_path, 'MGD1-C-fold-held-source-cache', role_id=r['id'],
               fold=int(f['index']), columns=columns, rows=len(source), full_C_delta_used=False)
    source_frame = source[['visit_token', 'protocol', 'content_id', 'view']].copy()
    targets, records = [], []
    token_to_content = {token('pq-content:', c): str(c) for c in f['held_contents']}
    expected_key = 'CMA1-C4-v1|'+r['id']+'|fold='+str(int(f['index']))
    for raw_path in asset['target_clouds']:
        guard()
        p = _path(raw_path)
        meta = _json(p.with_suffix('.json'), 'MGD1 target zero-cloud metadata')
        old_file(p, 'MGD1 target C zero-cloud payload')
        require(meta['sha256'] == contract()['fixed'][rel(p)]
                and meta['task_id'] == r['id'] and meta['kind'] == 'P'
                and int(meta['held_fold']) == int(f['index']) and meta['M'] == 8
                and meta['input_sha256'] == source_meta['kernel_input_sha256']
                and meta['purpose'] == 'CMA1-C-fit' and meta['key'] == expected_key
                and meta['frozen_code_sha256'] == source_meta['frozen_code_sha256'],
                'MGD1 zero-cloud sidecar role/fold/kernel/random-policy')
        cloud = torch.load(p, map_location=device(), weights_only=True)
        require(cloud['kind'] == 'P' and int(cloud['held_fold']) == int(f['index'])
                and cloud['train_tokens'] == sorted(f['train_tokens'])
                and cloud['held_tokens'] == sorted(f['held_tokens'])
                and cloud['input_sha256'] == source_meta['kernel_input_sha256']
                and cloud['purpose'] == 'CMA1-C-fit' and cloud['key'] == expected_key
                and cloud['zero_replay']['passed']
                and cloud['zero_replay']['atomic_exact']
                and cloud['zero_replay']['features_exact']
                and cloud['zero_replay']['sampler_audit_exact'],
                'MGD1 target cache content-out scope and zero-shift replay')
        values = cloud['features0']
        require(values.is_cuda and values.dtype == torch.float64 and values.shape == (8, 167)
                and bool(torch.isfinite(values).all())
                and str(cloud['content_token']) in token_to_content,
                'MGD1 target C raw zero-delta M8 features')
        targets.append(values.detach().clone())
        for view in range(8):
            records.append(dict(visit_token=str(cloud['local_visit']), protocol=r['target'],
                content_id=token_to_content[str(cloud['content_token'])], view=view))
        audit_read(p, 'MGD1-C-fold-held-target-zero-cloud', role_id=r['id'],
            fold=int(f['index']), consumed_fields=['features0', 'content_token', 'local_visit'],
            torch_payload_also_loads_latent=True, kernel_tensor_load=False,
            views=8, full_C_delta_used=False)
        del cloud
    target_frame = pd.DataFrame(records)
    require(len(target_frame) == 128 and target_frame.visit_token.nunique() == 16
            and target_frame.groupby('content_id').visit_token.nunique().eq(4).all()
            and not target_frame.duplicated(['visit_token', 'view']).any(),
            'MGD1 target C sixteen M8 parents')
    return source_frame, source_raw, target_frame, torch.cat(targets), dict(
        same_kernel_input_sha256=source_meta['kernel_input_sha256'],
        source_purpose=source_meta['purpose'], source_key=source_meta['key'],
        target_purpose='CMA1-C-fit', target_key=expected_key, seed=20261019, M=8,
        common_random_numbers=False, new_generation=0, new_Ridge=0,
        diagnostic_kernel_tensors_loaded=0)


def _content_means(frame, values, contents):
    result = []
    for content in contents:
        deployment_means = []
        sub = frame[frame.content_id.astype(str).eq(str(content))]
        require(len(sub) > 0, 'MGD1 diagnostic content prediction missing')
        for protocol in sorted(sub.protocol.unique()):
            parents = []
            ids = sorted(sub.loc[sub.protocol.eq(protocol), 'visit_token'].unique())
            require(len(ids) == 4, 'MGD1 four diagnostic parents per content/deployment')
            for visit in ids:
                take = np.flatnonzero(frame.content_id.astype(str).eq(str(content)).to_numpy()
                    & frame.protocol.eq(protocol).to_numpy() & frame.visit_token.eq(visit).to_numpy())
                parents.append(values[take].mean(0))
            deployment_means.append(torch.stack(parents).mean(0))
        result.append(torch.stack(deployment_means).mean(0))
    return torch.stack(result)


def _prediction(model, frame, raw, contents):
    require(bool(torch.isfinite(raw).all()), 'MGD1 finite diagnostic prediction input')
    scores = ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
    logp = scores.log_softmax(1)
    require(bool(torch.isfinite(scores).all()) and bool(torch.isfinite(logp).all())
            and float((logp.exp().sum(1)-1).abs().max()) <= 1e-12,
            'MGD1 diagnostic prediction probability gate')
    spread = []
    for visit, positions in frame.groupby('visit_token', sort=True).indices.items():
        ix = np.asarray(positions, dtype=int)
        centered = raw[ix]-raw[ix].mean(0)
        standard_centered = centered/model['scale']
        spread.append(dict(visit_token=str(visit), views=len(ix),
            variance_trace_raw=float(centered.square().sum(1).mean()),
            variance_trace_standard=float(standard_centered.square().sum(1).mean())))
    return dict(values=raw.detach(), scores=scores.detach(), logp=logp.detach(),
                metadata=frame.to_dict('records'),
                content_means=_content_means(frame, raw, contents),
                parent_view_spread=spread)


def _view_components(prediction, content, scale):
    """Population view/parent decomposition at fixed held content.

    Source parent dispersion includes deployment and repetition differences;
    it is not named pure noise.  No independent Monte Carlo standard error is
    inferred from these eight deterministic frozen draws.
    """
    frame = pd.DataFrame(prediction['metadata'])
    positions = np.flatnonzero(frame.content_id.astype(str).eq(str(content)).to_numpy())
    selected = frame.iloc[positions]
    values = prediction['values']/scale
    parents, within = [], []
    for parent in sorted(selected.visit_token.unique()):
        take = np.flatnonzero(frame.content_id.astype(str).eq(str(content)).to_numpy()
            & frame.visit_token.eq(parent).to_numpy())
        require(len(take) == 8, 'MGD1 frozen eight-view dispersion parent')
        current = values[take]
        mean = current.mean(0)
        parents.append(mean)
        within.append((current-mean).square().mean(0))
    parent_means = torch.stack(parents)
    mean = parent_means.mean(0)
    between = (parent_means-mean).square().mean(0)
    within = torch.stack(within).mean(0)
    total = (values[positions]-mean).square().mean(0)
    error = _relative(total, between+within, 'MGD1 fixed-content parent/view variance decomposition')
    return total, between, within, error


def _diagnose(r, f, model, predictions, truth):
    contents = predictions['contents']
    bframe = truth[['visit_token', 'protocol', 'content_id']].copy()
    bframe['view'] = -1
    B = _content_means(bframe, tensor(truth[REPCOLS]), contents)
    means = {key: predictions['paths'][key]['content_means'] for key in ['S', 'T', 'R']}
    means['B'] = B
    raw_replay = _relative(means['S']-means['B'],
        (means['S']-means['T'])+(means['T']-means['B']),
        'MGD1 original-unit signed source/target decomposition')
    std = {key: (value-model['mu'])/model['scale'] for key, value in means.items()}
    logits = {key: value@model['weight'].T+model['bias'] for key, value in std.items()}
    source_error = std['S']-std['B']
    source_target = std['S']-std['T']
    target_error = std['T']-std['B']
    replay = _relative(source_error, source_target+target_error,
                       'MGD1 signed source/target error decomposition')
    scalar_left = source_error.square().sum(1)
    scalar_right = source_target.square().sum(1)+target_error.square().sum(1) \
        +2*(source_target*target_error).sum(1)
    square_replay = _relative(scalar_left, scalar_right, 'MGD1 squared-error cross-term replay')
    content_labels = truth.groupby('content_id').label_id.first().to_dict()
    errors, vectors, margins = [], [], []
    for i, content in enumerate(contents):
        label_name = content_labels[content]
        require(label_name in LABELS, 'MGD1 held C diagnostic business label')
        y = LABELS.index(label_name)
        row = dict(role_id=r['id'], target=r['target'], group=r['group'],
            fold=int(f['index']), content_id=content, class_id=y, label_id=label_name,
            decomposition_relative_error=replay, raw_decomposition_relative_error=raw_replay,
            squared_decomposition_relative_error=square_replay)
        for coordinate, all_means in [('raw', means), ('standard', std)]:
            for block, (left, right) in BLOCKS.items():
                for path in ['S', 'T', 'R']:
                    delta = (all_means[path]-all_means['B'])[i, left:right]
                    row[f'{coordinate}_{path}_vs_B_{block}_RMSE'] = float(delta.square().mean().sqrt())
                    row[f'{coordinate}_{path}_vs_B_{block}_L2'] = float(delta.norm())
        for path in ['S', 'T']:
            total, between, within, variance_error = _view_components(
                predictions['paths'][path], content, model['scale'])
            for block, (left, right) in BLOCKS.items():
                row[f'standard_{path}_{block}_within_view_variance_trace'] = float(within[left:right].sum())
                row[f'standard_{path}_{block}_between_parent_variance_trace'] = float(between[left:right].sum())
                row[f'standard_{path}_{block}_total_variance_trace'] = float(total[left:right].sum())
            row[f'standard_{path}_view_decomposition_error'] = variance_error
        d, e = source_target[i], target_error[i]
        denominator = float(d.norm()*e.norm())
        row.update(source_target_L2=float(d.norm()), target_error_L2=float(e.norm()),
            source_error_L2=float(source_error[i].norm()), cross_term=2*float(d@e),
            component_cosine=float(d@e)/denominator if denominator > 1e-20 else None)
        errors.append(row)
        vectors.append(dict(role_id=r['id'], fold=int(f['index']), content_id=content,
            class_id=y, **{key+'_raw': value[i].cpu().tolist() for key, value in means.items()},
            source_error_standard=source_error[i].cpu().tolist(),
            source_target_standard=d.cpu().tolist(), target_error_standard=e.cpu().tolist(),
            R_error_standard=(std['R'][i]-std['B'][i]).cpu().tolist(),
            **{key+'_mean_standard': value[i].cpu().tolist() for key, value in std.items()}))
        for competitor in range(6):
            if competitor == y:
                continue
            m = {key: float(value[i, y]-value[i, competitor]) for key, value in logits.items()}
            delta_ST, delta_TB, delta_SB = m['S']-m['T'], m['T']-m['B'], m['S']-m['B']
            require(abs(delta_SB-delta_ST-delta_TB) <= 1e-10*max(1., abs(delta_SB)),
                    'MGD1 signed probe-margin decomposition')
            margins.append(dict(role_id=r['id'], target=r['target'], group=r['group'],
                fold=int(f['index']), content_id=content, class_id=y, competitor=competitor,
                **{key+'_margin': value for key, value in m.items()},
                source_error=delta_SB, source_target=delta_ST, target_error=delta_TB,
                R_error=m['R']-m['B'], margin_identity_error=abs(delta_SB-delta_ST-delta_TB)))
    return pd.DataFrame(errors), pd.DataFrame(vectors), pd.DataFrame(margins)


def run_scope(r, fold):
    """One content-out C probe and read-only cached input-source diagnosis."""
    guard()
    f = _fold(r, fold)
    root = _directory(r, f)
    complete = root/'complete.json'
    if complete.exists():
        info = sealed(complete)
        require(info['version'] == VERSION and info['role_id'] == r['id']
                and int(info['fold']) == int(f['index']), 'MGD1 cached diagnostic identity')
        return read(root/'summary.json')
    started = time.perf_counter()
    source_train_contents = sorted(set(r['train_contents'])-set(f['held_contents']))
    require(len(source_train_contents) == 20, 'MGD1 diagnostic twenty source training contents')
    source = _training_post(r, 'source-post', source_train_contents, 'MGD1-C-fold-training-source-post')
    cp = _training_post(r, 'C-post', f['train_contents'], 'MGD1-C-fold-training-target-C-post')
    s = fit_coordinates(source, cp)
    model, probe_audit = _probe(r, f, source, cp, s)
    contents = sorted(map(str, f['held_contents']))
    barrier = root/'predictions-complete.json'
    if barrier.exists():
        sealed(barrier)
        predictions = artifact(root/'predictions.pt')
        sampling = read(root/'sampling.json')
    else:
        sf, sv, tf, tv, sampling = _cached_paths(r, f)
        held_source = _training_post(r, 'source-post', contents, 'MGD1-C-fold-held-source-post-CORAL-query')
        rf = held_source[['visit_token', 'protocol', 'content_id']].copy()
        rf['view'] = -1
        rv = apply_coral(s, held_source)
        predictions = dict(role_id=r['id'], fold=int(f['index']), contents=contents,
            paths={name: _prediction(model, frame, raw, contents)
                   for name, frame, raw in [('S', sf, sv), ('T', tf, tv), ('R', rf, rv)]},
            full_C_delta_used=False, held_target_post_consumed=False)
        put(root/'predictions.pt', predictions, role_id=r['id'], fold=int(f['index']),
            paths=['S', 'T', 'R'], full_C_delta_used=False, held_target_post_consumed=False)
        write(root/'sampling.json', sampling)
        seal(barrier, [root/'predictions.pt', root/'predictions.json', root/'sampling.json',
                      root/'probe.pt', root/'probe.json', root/'probe-replay.json'],
             role_id=r['id'], fold=int(f['index']), paths=['S', 'T', 'R'],
             source_M8_rows=384, target_M8_rows=128, source_post_rows=48,
             held_target_post_consumed=False)
    # Held C truth is exposed only after all three input paths and the probe seal.
    truth = _training_post(r, 'C-post', contents, 'MGD1-C-fold-held-target-post-offline-score',
                           held_barrier=barrier)
    errors, vectors, margins = _diagnose(r, f, model, predictions, truth)
    files = [root/'predictions-complete.json', root/'probe.pt', root/'probe.json',
             root/'probe-replay.json', root/'predictions.pt', root/'predictions.json', root/'sampling.json']
    for name, data in [('content-errors', errors), ('error-vectors', vectors), ('probe-margins', margins)]:
        path = root/(name+'.parquet')
        save(data, path)
        files.append(path)
    summary = dict(passed=True, version=VERSION, role_id=r['id'], target=r['target'],
        group=r['group'], fold=int(f['index']), contents=4, held_target_visits=16,
        source_parents=48, source_view_rows=384, target_parents=16, target_view_rows=128,
        probe_training_rows=144, probe_fitted_new=not probe_audit['reused'],
        probe_path=rel(root/'probe.pt'), predictions_path=rel(root/'predictions.pt'),
        summary_path=rel(root/'summary.json'), seconds=time.perf_counter()-started,
        H_pre_reads=0, target_U_training_numeric_reads=0, full_C_delta_used=False,
        kernel_tensor_loads=0,
        probe_max_gradient=probe_audit['max_gradient'], **sampling)
    for path in ['S', 'T', 'R']:
        spread = predictions['paths'][path]['parent_view_spread']
        summary[path+'_mean_parent_view_variance_trace_raw'] = float(np.mean(
            [row['variance_trace_raw'] for row in spread]))
        summary[path+'_mean_parent_view_variance_trace_standard'] = float(np.mean(
            [row['variance_trace_standard'] for row in spread]))
    for column in errors.select_dtypes(include=[np.number]).columns:
        if column not in {'fold', 'class_id'}:
            summary['mean_'+column] = float(errors[column].mean())
    write(root/'summary.json', summary)
    files.append(root/'summary.json')
    seal(complete, files, passed_scope=True, version=VERSION, role_id=r['id'],
         fold=int(f['index']), contents=4, probe_fits=1, new_generation=0, new_Ridge=0)
    return summary


def pilot_scope_ids():
    return [r['id']+'/fold-0' for r in contract()['roles']
            if r['id'] in set(contract()['pilot_role_ids'])]


def synthetic_test():
    """No-file, no-fit checks for C-fold authorization and diagnostic algebra."""
    guard()
    C = [f'C-{label}-{repeat}' for label in range(4) for repeat in range(4)]
    U = [f'U-{label}-{repeat}' for label in range(2) for repeat in range(4)]
    held = [f'C-{label}-0' for label in range(4)]
    train = sorted(set(C)-set(held))
    fold = dict(index=0, train_contents=train, held_contents=held,
                train_tokens=sorted(token('pq-content:', c) for c in train),
                held_tokens=sorted(token('pq-content:', c) for c in held))
    role = dict(id='synthetic/source-diagnosis', kind='outer', C_contents=C,
                U_contents=U, train_contents=C+U, validation_contents=['global-H'],
                target='synthetic-target', sources=['source-a', 'source-b', 'source-c'],
                missing=[4, 5], C_folds=[fold])
    _fold(role, 0)
    denied = 0
    for call in [lambda: _fold(role, 1),
                 lambda: _training_post(role, 'C-post', U, 'synthetic-forbidden-target-U'),
                 lambda: _training_post(role, 'source-post', ['global-H'], 'synthetic-forbidden-H'),
                 lambda: _training_post(role, 'H-pre', C, 'synthetic-forbidden-pre')]:
        try:
            call()
        except RuntimeError:
            denied += 1
        else:
            raise RuntimeError('MGD1 synthetic denied content/capability was accepted')
    changed = dict(fold, held_contents=[*held[:3], U[0]])
    changed_role = dict(role, C_folds=[changed])
    try:
        _fold(changed_role, 0)
    except RuntimeError:
        denied += 1
    else:
        raise RuntimeError('MGD1 synthetic tampered C membership was accepted')

    generator = torch.Generator(device=device()).manual_seed(20261024)
    rand = lambda shape: torch.randn(shape, device=device(), dtype=torch.float64, generator=generator)
    source_labels = np.r_[np.repeat(np.arange(4), 36), np.repeat([4, 5], 48)]
    target_labels = np.repeat(np.arange(4), 12)
    source = pd.DataFrame({'label_id': [LABELS[int(y)] for y in source_labels]})
    cp = pd.DataFrame({'label_id': [LABELS[int(y)] for y in target_labels]})
    state = dict(C=rand((48, 167)), aux=rand((240, 167)))
    x, y, mass = probe_training_arrays(role, source, cp, state)
    changed_state = dict(state, delta_raw=rand((167,))*1e6)
    xx, yy, ww = probe_training_arrays(role, source, cp, changed_state)
    require(torch.equal(x, xx) and torch.equal(y, yy) and torch.equal(mass, ww)
            and torch.equal(x[:48], state['C'])
            and torch.equal(x[48:], state['aux'][np.flatnonzero(np.isin(source_labels, [4, 5]))]),
            'MGD1 probe must use unshifted fold coordinates, not full-C delta')
    class_mass_error = float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max())
    S, T, B = rand((4, 167)), rand((4, 167)), rand((4, 167))
    eS, dST, eT = S-B, S-T, T-B
    vector_error = _relative(eS, dST+eT, 'MGD1 synthetic signed same-kernel decomposition')
    squared_error = _relative(eS.square().sum(1),
        dST.square().sum(1)+eT.square().sum(1)+2*(dST*eT).sum(1),
        'MGD1 synthetic squared cross-term')
    W = rand((6, 167))
    projected_error = _relative(eS@W.T, dST@W.T+eT@W.T,
                                'MGD1 synthetic fixed-probe linear error decomposition')
    # Equal-mass 4 parents x8 views: no content averaging before view statistics.
    frame = pd.DataFrame([dict(content_id='content', visit_token='v'+str(parent), view=view)
                          for parent in range(4) for view in range(8)])
    values = rand((32, 167))
    scale = rand((167,)).abs()+.2
    _, _, _, view_error = _view_components(dict(metadata=frame.to_dict('records'), values=values),
                                           'content', scale)
    return dict(passed=True, data_reads=0, H_reads=0, new_fits=0, new_generation=0,
        CUDA=True, dtype='float64', denied_cases=denied, probe_rows=len(x),
        probe_C_rows=48, probe_source_U_rows=96, class_mass_error=class_mass_error,
        full_C_delta_consumed=False, vector_identity_error=vector_error,
        squared_cross_term_error=squared_error, projected_identity_error=projected_error,
        view_parent_variance_identity_error=view_error,
        tests=['fold-member-exclusion-before-read', 'illegal-capability-before-read',
               '144-row-RR-fold-risk', 'probe-no-full-C-delta',
               'signed-source-target-identity', 'squared-cross-term',
               'fixed-probe-linear-identity', 'eight-view-parent-population-decomposition'])


def summarize():
    """All 240 scope receipts are required; no incomplete-scope imputation."""
    root = OUT/'source-diagnostics'
    marker = root/'complete.json'
    if marker.exists():
        sealed(marker)
        return read(root/'summary.json')
    summaries, errors, margins, vectors, files = [], [], [], [], []
    for r in contract()['roles']:
        for f in r['C_folds']:
            guard()
            current = _directory(r, f)
            sealed(current/'complete.json')
            summaries.append(read(current/'summary.json'))
            errors.append(pd.read_parquet(current/'content-errors.parquet'))
            margins.append(pd.read_parquet(current/'probe-margins.parquet'))
            vectors.append(pd.read_parquet(current/'error-vectors.parquet'))
            files.append(current/'complete.json')
    require(len(summaries) == 240, 'MGD1 complete 240 diagnostic scopes')
    tables = dict(summary=pd.DataFrame(summaries),
                  **{'content-errors': pd.concat(errors, ignore_index=True),
                     'probe-margins': pd.concat(margins, ignore_index=True),
                     'error-vectors': pd.concat(vectors, ignore_index=True)})
    require(len(tables['content-errors']) == 960 and len(tables['probe-margins']) == 4800,
            'MGD1 diagnostic content/margin coverage')
    for name, table in tables.items():
        p = root/(name+'.parquet')
        save(table, p)
        files.append(p)
    overview = dict(passed=True, version=VERSION, scopes=240, role_count=60,
        content_rows=960, margin_rows=4800, maximum_probe_fits=240,
        source_view_rows=92160, target_view_rows=30720, source_post_rows=11520,
        held_target_post_rows=3840, new_generation=0, new_Ridge=0,
        diagnostic_kernel_tensor_loads=0, full_C_delta_used=False,
        scope='C-content-out descriptive diagnosis; not actual target-U recovery',
        common_random_numbers=False)
    for column in tables['content-errors'].select_dtypes(include=[np.number]).columns:
        if column not in {'fold', 'class_id'}:
            overview['mean_'+column] = float(tables['content-errors'][column].mean())
    write(root/'summary.json', overview)
    files.append(root/'summary.json')
    seal(marker, files, scopes=240, content_rows=960, margin_rows=4800,
         maximum_probe_fits=240, new_generation=0, new_Ridge=0)
    return overview
