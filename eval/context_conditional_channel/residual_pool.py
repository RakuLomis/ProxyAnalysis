"""Content-OOF encoded residuals; G uses only anonymous product measures."""
from common import *
import context as visit_conditions
from center import fit, target, predict_latent, fit_loco_batch
from feasible_connection import encode

POOL_VERSION = 'cc1-raw-encoded-loco-product-v1'


def fingerprint(a, b, kind):
    h = hashlib.sha256((POOL_VERSION+'|'+str(kind)).encode())
    for frame in [a, b]:
        cols = ['content_token', 'local_visit', *ATOMIC]
        h.update(pd.util.hash_pandas_object(frame[cols], index=False).to_numpy().tobytes())
    return h.hexdigest()


def _canonical_positions(frame):
    values = frame[ATOMIC].to_numpy(dtype=np.float64)
    return np.lexsort(tuple(values[:, j] for j in range(len(ATOMIC)-1, -1, -1)))


def _ordered_visits(frame):
    result = []
    for visit, positions in frame.groupby('local_visit', sort=False).indices.items():
        current = frame.iloc[positions]
        order = _canonical_positions(current)
        current = current.iloc[order]
        signature = hashlib.sha256(current[ATOMIC].to_numpy(dtype=np.float64).tobytes()).hexdigest()
        result.append((signature, str(visit), np.asarray(positions)[order]))
    # Numeric visit signatures, not cross-side IDs or paired order, select the stable order.
    result.sort(key=lambda v: v[0])
    require(len(result) == 4, 'Each donor content has four side-local visits')
    return result


def _fit_cached(a, b, kind, path=None):
    sig = fingerprint(a, b, kind)
    if path is not None and path.exists():
        info = read(path.with_suffix('.json'))
        require(info.get('input_sha256') == sig and info.get('kind') == kind,
                'Center cache source/scope mismatch')
        return artifact(path), info['optimizer'], True
    model, audit = fit(a, target(a, b, kind))
    if path is not None:
        put(path, model, optimizer=audit, input_sha256=sig, kind=kind,
            pool_version=POOL_VERSION, train_contents=model['train_contents'])
    return model, audit, False


def _padded(arrays):
    maximum = max(len(v) for content in arrays for v in content)
    values = torch.zeros((len(arrays), 4, maximum, 12), device=device(), dtype=torch.float64)
    lengths = torch.zeros((len(arrays), 4), device=device(), dtype=torch.long)
    means = torch.empty((len(arrays), 4, 12), device=device(), dtype=torch.float64)
    for c, content in enumerate(arrays):
        require(len(content) == 4, 'Four visits before padding')
        for v, a in enumerate(content):
            require(a.is_cuda and a.dtype == torch.float64 and a.ndim == 2 and a.shape[1] == 12 and len(a) > 0,
                    'Residual visit CUDA64 shape')
            values[c, v, :len(a)] = a
            lengths[c, v] = len(a)
            means[c, v] = a.mean(0)
    return values, lengths, means


def build_kernel(a, b, kind, cache_dir=None):
    """Fit full+LOCO centers and return an immutable, CUDA-resident pool.

    P frames must be row-aligned. G frames have only shared opaque content tokens;
    local visits and row order remain side-local. No path is opened except the
    explicitly supplied new cache directory; this routine never opens data packages.
    """
    guard()
    require(kind in ['P', 'G'], 'Kernel P/G kind')
    visit_conditions.validate_frame(a)
    visit_conditions.validate_frame(b)
    require(set(a.content_token.astype(str)) == set(b.content_token.astype(str)), 'Kernel C content sets')
    a = a.reset_index(drop=True)
    b = b.reset_index(drop=True)
    sig = fingerprint(a, b, kind)
    directory = None if cache_dir is None else Path(cache_dir)
    path = None if directory is None else directory/'pool.pt'
    if path is not None and path.exists():
        info = read(path.with_suffix('.json'))
        require(info.get('input_sha256') == sig and info.get('kind') == kind and
                info.get('pool_version') == POOL_VERSION, 'Residual pool cache mismatch')
        result = artifact(path)
        require(result['input_sha256'] == sig and result['kind'] == kind, 'Residual pool artifact identity')
        return result
    contents = sorted(str(c) for c in a.content_token.unique())
    require(len(contents) >= visit_conditions.K_CONTENTS+1, 'LOCO needs at least nine C contents')
    scope = visit_conditions.fit_scope(a)
    cached_models, cached_audits, model_paths, missing = {}, {}, {}, []
    for held in [None, *contents]:
        model_path = None if directory is None else directory/('full-model.pt' if held is None else
            'loco-'+hashlib.sha256(held.encode()).hexdigest()+'.pt')
        model_paths[held] = model_path
        aa = a if held is None else a[a.content_token.astype(str) != held].reset_index(drop=True)
        bb = b if held is None else b[b.content_token.astype(str) != held].reset_index(drop=True)
        if model_path is not None and model_path.exists():
            meta = read(model_path.with_suffix('.json'))
            require(meta.get('input_sha256') == fingerprint(aa, bb, kind) and meta.get('kind') == kind,
                    'Batched model cache scope mismatch')
            cached_models[held], cached_audits[held] = artifact(model_path), meta['optimizer']
        else:
            missing.append(held)
    if missing:
        new_models, new_audits = fit_loco_batch(a, b, kind, missing)
        for held in missing:
            cached_models[held], cached_audits[held] = new_models[held], new_audits[held]
            aa = a if held is None else a[a.content_token.astype(str) != held].reset_index(drop=True)
            bb = b if held is None else b[b.content_token.astype(str) != held].reset_index(drop=True)
            if model_paths[held] is not None:
                put(model_paths[held], new_models[held], optimizer=new_audits[held],
                    input_sha256=fingerprint(aa, bb, kind), kind=kind, pool_version=POOL_VERSION,
                    train_contents=new_models[held]['train_contents'])
    model = cached_models[None]
    logs = [dict(held=None, reused=None not in missing, train_contents=model['train_contents'],
                 **cached_audits[None])]
    pre_arrays, post_arrays, visits = [], [], []
    for content in contents:
        guard()
        ix = np.flatnonzero(a.content_token.astype(str).to_numpy() == content)
        ib = np.flatnonzero(b.content_token.astype(str).to_numpy() == content)
        loco, log, hit = cached_models[content], cached_audits[content], content not in missing
        require(content not in loco['train_contents'], 'Donor content entered its OOF center')
        current = a.iloc[ix].reset_index(drop=True)
        predicted = predict_latent(loco, current)
        localpre, localpost, visitmeta = [], [], []
        if kind == 'P':
            require(len(a) == len(b) and a[['content_token', 'local_visit']].equals(b[['content_token', 'local_visit']]),
                    'P residual cross-side row alignment')
            residual = encode(b.iloc[ix][ATOMIC]) - predicted
            for signature, visit, positions in _ordered_visits(current):
                localpre.append(residual[positions])
                visitmeta.append(dict(pre_visit=visit, pre_signature=signature, pre_connections=len(positions)))
        else:
            for signature, visit, positions in _ordered_visits(current):
                localpre.append(predicted[positions])
                visitmeta.append(dict(pre_visit=visit, pre_signature=signature, pre_connections=len(positions)))
            currentpost = b.iloc[ib].reset_index(drop=True)
            encoded = encode(currentpost[ATOMIC])
            for signature, visit, positions in _ordered_visits(currentpost):
                localpost.append(encoded[positions])
                # The two visit lists are separate; no side-crossing association is exported.
            post_arrays.append(localpost)
        pre_arrays.append(localpre)
        visits.append(dict(content_token=content, pre_visits=visitmeta,
                           post_visit_count=4 if kind == 'G' else 0))
        logs.append(dict(held=content, reused=hit, train_contents=loco['train_contents'], **log))
    pre, prelen, premean = _padded(pre_arrays)
    result = dict(pool_version=POOL_VERSION, kind=kind, input_sha256=sig, full_model=model,
                  context=scope, contents=contents, pre_values=pre, pre_lengths=prelen,
                  pre_means=premean, visits=visits, audits=logs,
                  scope=dict(contents=contents, visits=a.local_visit.nunique(),
                             pre_rows=len(a), post_rows=len(b), donor_loco_fits=len(contents),
                             forbidden_query_reads=0, residual_units='raw-12D-encoding'))
    if kind == 'G':
        post, postlen, postmean = _padded(post_arrays)
        result.update(post_values=post, post_lengths=postlen, post_means=postmean)
        result['content_means'] = postmean.mean(1) - premean.mean(1)
    else:
        result['content_means'] = premean.mean(1)
    require(torch.isfinite(result['content_means']).all(), 'Nonfinite empirical residual means')
    if path is not None:
        put(path, result, input_sha256=sig, kind=kind, pool_version=POOL_VERSION,
            logical_center_fits=len(contents)+1, paired_targets=kind == 'P',
            residual_units='raw-12D-encoding', G_product_materialized=False)
    return result
