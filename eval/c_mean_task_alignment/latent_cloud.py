"""Fixed CC1 encoded clouds; the only intervention is zscale * delta.

The same raw 12-vector draw, canonical ordering and opaque random keys are used
at every delta. No resampling, clipping or independently edited feature block.
"""
from common import *
import hashlib
import numpy as np
import pandas as pd
import torch
from collections import OrderedDict
from kernel_adapter import adapter


VERSION = 'CMA1-fixed-latent-cloud-v1'
_CLOUD_BATCH_CACHE = OrderedDict()


def make_visit(pool, g, M, purpose, key):
    a = adapter()
    require(isinstance(M, int) and M > 0, 'Positive fixed cloud view count')
    a.context.validate_frame(g)
    require(g.local_visit.nunique() == 1 and g.content_token.nunique() == 1,
            'A cloud must contain one complete side-local visit')
    g = g.reset_index(drop=True)
    visit = str(g.local_visit.iloc[0])
    method = str(pool['kind'])+'-V'
    n = len(g)
    predicted = a.center.predict_latent(pool['full_model'], g)
    numeric = g[ATOMIC].to_numpy(dtype=np.float64)
    order = np.lexsort(tuple(numeric[:, j] for j in range(11, -1, -1)))
    frame = g.iloc[order]
    selected, mean, local = a.sampler.local_parameters(pool, frame)
    residuals, indices = [], []
    for m in range(M):
        guard()
        rng = a.sampler._generator(key, method, purpose, visit, 'view', m)
        value, index = a.sampler._draw(pool, selected, n, True, rng)
        residuals.append(value-mean)
        indices.append(index)
    residual = torch.stack(residuals)
    index = torch.stack(indices)
    canonical = predicted[order][None] + residual
    latent = torch.empty((M, n, 12), device=device(), dtype=torch.float64)
    latent[:, order] = canonical
    atom, decoder = a.decode(canonical.reshape(M*n, 12))
    original_atom = torch.empty_like(latent)
    original_atom[:, order] = atom.reshape(M, n, 12)
    local.update(visit=visit, connections=n, deterministic=False,
        sampled_encoded_mean=residual.mean((0, 1)).cpu().tolist(),
        donor_index_sha256=hashlib.sha256(index.cpu().numpy().tobytes()).hexdigest(),
        donor_index_shape=list(index.shape), donor_block_shared=True,
        decoder=decoder)
    audit = dict(method=method, M=M, purpose=str(purpose),
        key_sha256=hashlib.sha256(str(key).encode()).hexdigest(), seed=SEED,
        pool_sha256=pool['input_sha256'], visits=[local],
        residual_units='raw-12D-encoding', retry_count=0,
        posthoc_clipping=False, shared_query_input='pre-only')
    features0, summary0 = a.summarize_views(original_atom)
    # This independent call executes the sealed original algorithm, not the
    # exposed-cloud implementation. Both atomic rows and feature rows must agree.
    reference, reference_audit = a.generate(pool, g, method, M, purpose, key)
    reference_features, _ = a.summarize_views(reference)
    require(torch.equal(original_atom, reference) and
            torch.equal(features0, reference_features) and audit == reference_audit,
            'CMA1 zero-shift cloud does not exactly replay original CC1')
    zscale = pool['full_model']['zscale'].detach().clone()
    require(zscale.shape == (12,) and torch.isfinite(zscale).all() and (zscale > 0).all(),
            'Cloud must use this kernel original positive pre encoding scale')
    metadata = g[['content_token', 'local_visit']].copy()
    return dict(version=VERSION, latent=latent.detach(), zscale=zscale,
        features0=features0.detach(), audit=audit, pre_frame=metadata,
        content_token=str(g.content_token.iloc[0]), local_visit=visit,
        connections=n, views=M, purpose=str(purpose), key=str(key),
        input_sha256=pool['input_sha256'],
        zero_replay=dict(passed=True, atomic_exact=True, features_exact=True,
                         sampler_audit_exact=True,
                         atomic_sha256=hashlib.sha256(reference.cpu().numpy().tobytes()).hexdigest()),
        zero_summary=dict(F=n))


def _delta(value):
    d = tensor(value)
    require(d.shape == (12,) and torch.isfinite(d).all() and (d.abs() <= .25).all(),
            'CMA1 delta must be a finite 12-vector in [-0.25,0.25]')
    return d


def summarize_with_audit(cloud, delta):
    a = adapter()
    d = _delta(delta)
    latent = cloud['latent']
    require(latent.is_cuda and latent.dtype == torch.float64 and
            latent.ndim == 3 and latent.shape[-1] == 12,
            'Cloud is not CUDA64 [M,F,12]')
    shifted = latent + (cloud['zscale']*d)[None, None]
    m, n, _ = shifted.shape
    atomic, decode_audit = a.decode(shifted.reshape(m*n, 12))
    features, aggregate_audit = a.summarize_views(atomic.reshape(m, n, 12))
    if bool((d == 0).all()):
        require(torch.equal(features, cloud['features0']), 'Stored zero cloud replay changed')
    return features, dict(decoder=decode_audit, F=n,
        totals=aggregate_audit['totals'].detach(),
        donor_index_sha256=cloud['audit']['visits'][0]['donor_index_sha256'],
        residual_resampled=False, original_encoding_scale=True)


def summarize(cloud, delta):
    return summarize_with_audit(cloud, delta)[0]


def summarize_many(cloud, deltas):
    """Candidate-only batch; does not change sequential coordinate acceptance."""
    values = tensor(deltas)
    require(values.ndim == 2 and values.shape[1] == 12 and
            torch.isfinite(values).all() and (values.abs() <= .25).all(),
            'Invalid candidate delta batch')
    a = adapter()
    m, n, _ = cloud['latent'].shape
    shifted = cloud['latent'][None] + (values*cloud['zscale'])[..., None, None, :]
    atomic, audit = a.decode(shifted.reshape(-1, 12))
    features, _ = a.summarize_views(atomic.reshape(len(values)*m, n, 12))
    return features.reshape(len(values), m, 167), audit


def _cloud_buckets(clouds):
    """Cache fixed padding/layout, never a candidate or an adjusted feature."""
    require(isinstance(clouds, (list, tuple)) and len(clouds) > 0,
            'Batched cloud summary requires nonempty visits')
    key = tuple((id(c), c['latent'].data_ptr(), c['latent']._version,
                 c['zscale'].data_ptr(), c['zscale']._version,
                 tuple(c['latent'].shape)) for c in clouds)
    if key in _CLOUD_BATCH_CACHE:
        _CLOUD_BATCH_CACHE.move_to_end(key)
        return _CLOUD_BATCH_CACHE[key]
    m = int(clouds[0]['latent'].shape[0])
    mapping = {}
    for i, c in enumerate(clouds):
        z, scale = c['latent'], c['zscale']
        require(z.is_cuda and z.dtype == torch.float64 and z.ndim == 3 and
                z.shape[0] == m and z.shape[1] > 0 and z.shape[2] == 12 and
                scale.is_cuda and scale.dtype == torch.float64 and scale.shape == (12,),
                'Batched cloud shape/dtype or common M changed')
        n = int(z.shape[1])
        bucket = 1 << (n-1).bit_length()
        mapping.setdefault(bucket, []).append((i, c, n))
    buckets = []
    for width, members in sorted(mapping.items()):
        v = len(members)
        latent = torch.zeros((v, m, width, 12), device=device(), dtype=torch.float64)
        scale = torch.stack([c['zscale'] for _, c, _ in members])
        actual_f = [n for _, _, n in members]
        mask_cpu = np.arange(width)[None, :] < np.asarray(actual_f)[:, None]
        mask = torch.as_tensor(mask_cpu, device=device(), dtype=torch.bool)
        # CPU known lengths avoid dynamic GPU boolean-index shape discovery on
        # every objective evaluation. All indices select only real connections.
        indices = np.flatnonzero(np.broadcast_to(mask_cpu[:, None], (v, m, width)).reshape(-1))
        valid_index = torch.as_tensor(indices, device=device(), dtype=torch.long)
        groups = {}
        for j, (_, c, n) in enumerate(members):
            latent[j, :, :n] = c['latent']
            groups.setdefault(n, []).append(j)
        buckets.append(dict(width=width, visits=v, M=m, latent=latent, scale=scale,
            mask=mask, actual_f=actual_f, F=tensor(actual_f), valid_index=valid_index,
            inverse_F=tensor([1./n for n in actual_f]),
            output_index=torch.as_tensor([i for i, _, _ in members], device=device(), dtype=torch.long),
            log_F=tensor([float(np.log1p(n)) for n in actual_f]),
            exact_F_groups={n: torch.as_tensor(ix, device=device(), dtype=torch.long)
                            for n, ix in groups.items()}))
    value = dict(M=m, visits=len(clouds), buckets=buckets, references=tuple(clouds))
    _CLOUD_BATCH_CACHE[key] = value
    while len(_CLOUD_BATCH_CACHE) > 4:
        _CLOUD_BATCH_CACHE.popitem(last=False)
    return value


def _masked_summary(atomic, bucket):
    """The original aggregate formula, with padding excluded from all measures.

    Input is [K,V,M,B,12], where only the actual F entries were decoded and
    validated. Padded atomic rows are storage, not zero-valued connections.
    """
    k, visits, m, width, _ = atomic.shape
    count = k*visits*m
    values = torch.cat([atomic[..., [0, 1, 4, 5, 2, 3, 6, 7]],
                        atomic[..., 10:12].sum(-1, keepdim=True),
                        atomic[..., 8:10].sum(-1, keepdim=True)], -1).reshape(count, width, 10)
    valid = bucket['mask'][None, :, None].expand(k, visits, m, width).reshape(count, width)
    f = bucket['F'][None, :, None].expand(k, visits, m).reshape(count)
    inverse_f = bucket['inverse_F'][None, :, None].expand(k, visits, m).reshape(count)
    levels = tensor([.10, .25, .50, .75, .90, 1.])
    histograms, quantiles = [], []
    for j in range(10):
        edges = tensor([1, 256, 1024, 4096, 16384, 65536, 262144, 1048576]
                       if j < 4 else [1, 2, 3, 4, 8, 16, 32, 64, 128])
        value = values[..., j].contiguous()
        bins = torch.bucketize(value, edges, right=True)
        counts = ((bins[..., None] == torch.arange(len(edges)+1, device=device()))
                  & valid[..., None]).sum(1)
        # The original ``CUDA_tensor / Python-int F`` uses a CPU scalar
        # reciprocal and a CUDA multiply. A CUDA tensor divisor has slightly
        # different rounding (e.g. 3/5). Keep the original scalar path exactly.
        histograms.append(counts.to(torch.float64)*inverse_f[:, None])
        positive = valid & (value > 0)
        nz = positive.sum(1)
        ordered = torch.sort(torch.where(positive, value, torch.full_like(value, float('inf'))),
                             dim=1).values
        cdf = torch.arange(1, width+1, device=device(), dtype=torch.float64)[None]/nz.clamp_min(1)[:, None]
        rank = (cdf[..., None] < levels[None, None]).sum(1).clamp_max(width-1)
        quantile = torch.log1p(torch.gather(ordered, 1, rank))
        quantiles.append(torch.where(nz[:, None] > 0, quantile, 0.))
    sums = values.sum(1)
    # All decoded contributions are integers. If their sum is <=2^53, every
    # partial sum is exact and adding masked zero storage cannot change it.
    # At larger magnitudes, reproduce the unpadded sum shape by exact F groups;
    # do not let changed reduction geometry manufacture a numerical difference.
    safe_integer_sum = bool((values.amax(1)*f[:, None] <= 2**53).all())
    if not safe_integer_sum:
        by_visit = values.reshape(k, visits, m, width, 10)
        grouped_sums = torch.empty((k, visits, m, 10), device=device(), dtype=torch.float64)
        for n, ix in bucket['exact_F_groups'].items():
            exact = by_visit[:, ix, :, :n, :].reshape(-1, n, 10).contiguous()
            grouped_sums[:, ix] = exact.sum(1).reshape(k, len(ix), m, 10)
        sums = grouped_sums.reshape(count, 10)
    log_f = bucket['log_F'][None, :, None].expand(k, visits, m).reshape(count, 1)
    totals = torch.cat([torch.log1p(sums), log_f], 1)
    result = torch.cat([torch.cat(histograms, 1), totals, torch.cat(quantiles, 1)], 1)
    require(result.shape == (count, 167) and torch.isfinite(result).all(),
            'Batched POS summary is not finite [K,V,M,167]')
    return result.reshape(k, visits, m, 167)


def _decoder_counts(encoded, atomic):
    """Per-candidate counters using the unchanged decoder's exact expressions."""
    n0 = torch.exp(encoded[..., 0]).floor()
    nu = n0.clamp_min(1)
    bound = 1-torch.remainder(1-nu, 2)
    limit = torch.asinh(bound)
    counts = torch.stack([(n0 < 1).sum(1), (encoded[..., 1].abs() > limit).sum(1),
        (encoded[..., 6].abs() > 1).sum(1), (atomic[..., 8:10] == 0).sum((1, 2)),
        (atomic[..., 10:12] == 0).sum((1, 2))], 1).detach().cpu().tolist()
    names = ['N_floor', 'D_unique_bound', 'D_packet_bound',
             'zero_unique_directions', 'zero_packet_directions']
    return [dict(zip(names, row), connections=encoded.shape[1]) for row in counts]


def summarize_clouds(clouds, deltas):
    """Return ([K,V,M,167], per-candidate decoder audit).

    This is a computation-only batch. Candidate acceptance, risk weights and
    coordinate update order remain the caller's responsibility. With K>1 an
    out-of-range candidate receives NaN output and its own infeasible audit;
    other candidates still decode. K=1 preserves the original decoder error.
    """
    guard()
    values = tensor(deltas)
    require(values.ndim == 2 and values.shape[0] > 0 and values.shape[1] == 12
            and values.shape[0] <= 32 and torch.isfinite(values).all()
            and (values.abs() <= .25).all(), 'Invalid <=32 candidate cloud batch')
    layout = _cloud_buckets(clouds)
    a = adapter()
    k = len(values)
    out = torch.empty((k, layout['visits'], layout['M'], 167),
                      device=device(), dtype=torch.float64)
    count_names = ['N_floor', 'D_unique_bound', 'D_packet_bound',
                   'zero_unique_directions', 'zero_packet_directions', 'connections']
    audits = [dict(feasible=True, **{name: 0 for name in count_names}) for _ in range(k)]
    for bucket in layout['buckets']:
        guard()
        v, m, width = bucket['visits'], bucket['M'], bucket['width']
        shifted = bucket['latent'][None] + (
            values[:, None]*bucket['scale'][None])[:, :, None, None, :]
        length = v*m*width
        index = (bucket['valid_index'][None] +
                 torch.arange(k, device=device())[:, None]*length).reshape(-1)
        selected = shifted.reshape(-1, 12).index_select(0, index)
        valid_length = len(bucket['valid_index'])
        encoded = selected.reshape(k, valid_length, 12)
        # These are exactly the original decode preconditions, not relaxed
        # thresholds. Checking candidates independently prevents one overflow
        # from discarding a valid +/- counterpart in a joint objective call.
        finite = torch.isfinite(encoded).all((1, 2))
        exp = torch.exp(encoded[..., [0, 2, 3, 4, 5, 7, 8, 9, 10, 11]])
        exp_valid = torch.isfinite(exp).all((1, 2)) & (exp <= 2**53-1).all((1, 2))
        finite_cpu, exp_cpu = finite.cpu().tolist(), exp_valid.cpu().tolist()
        allowed = []
        for candidate, (finite_ok, exp_ok) in enumerate(zip(finite_cpu, exp_cpu)):
            if audits[candidate]['feasible'] and finite_ok and exp_ok:
                allowed.append(candidate)
            elif audits[candidate]['feasible']:
                if k == 1:
                    # Keep the original error text and original hard failure
                    # for the single-candidate reference interface.
                    a.decode(encoded[candidate])
                    require(False, 'Original decoder unexpectedly accepted failed precheck')
                audits[candidate].update(feasible=False, reason=(
                    'Invalid codec input' if not finite_ok else
                    'Exp/count overflow; no clipping or retry'))
        if not allowed:
            continue
        active = torch.as_tensor(allowed, device=device(), dtype=torch.long)
        live = encoded.index_select(0, active)
        # Padding is never decoded. One call executes the unchanged codec,
        # including all necessary-constraint checks, on all legal candidates.
        decoded, original_audit = a.decode(live.reshape(-1, 12))
        individual = _decoder_counts(live, decoded.reshape(len(allowed), valid_length, 12))
        for name in count_names:
            require(sum(row[name] for row in individual) == original_audit[name],
                    'Per-candidate original decoder count replay changed')
        for candidate, row in zip(allowed, individual):
            for name, value in row.items():
                audits[candidate][name] += value
        active_index = (bucket['valid_index'][None] +
            torch.arange(len(allowed), device=device())[:, None]*length).reshape(-1)
        flat_atomic = torch.zeros((len(allowed)*length, 12), device=device(), dtype=torch.float64)
        flat_atomic.index_copy_(0, active_index, decoded)
        atomic = flat_atomic.reshape(len(allowed), v, m, width, 12)
        feature = _masked_summary(atomic, bucket)
        for offset, candidate in enumerate(allowed):
            out[candidate, bucket['output_index']] = feature[offset]
    for candidate, audit in enumerate(audits):
        if not audit['feasible']:
            out[candidate].fill_(float('nan'))
    return out, audits
