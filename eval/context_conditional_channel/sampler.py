"""CC1 centered empirical I/V kernels and exact finite-view SHUF control."""
from common import *
import context as visit_conditions
from center import predict_latent
from feasible_connection import decode

SEED = 20261019


def _seed(*parts):
    text = json.dumps([SEED, *parts], ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'little') % (2**63-1)


def _generator(*parts):
    g = torch.Generator(device=device())
    g.manual_seed(_seed(*parts))
    return g


def _method(method):
    m = str(method)
    if m.startswith('CC-'):
        m = m[3:]
    require(m in ['P-C', 'G-C', 'P-I', 'P-V', 'G-I', 'G-V', 'P-SHUF'], 'CC1 fixed sampler method')
    return m


def local_parameters(pool, query_visit):
    selected, audit = visit_conditions.local_pool(pool['context'], query_visit)
    mapping = {c: i for i, c in enumerate(pool['contents'])}
    ix = torch.tensor([mapping[c] for c in selected], device=device(), dtype=torch.long)
    center = pool['content_means'][ix].mean(0)
    require(torch.isfinite(center).all(), 'Nonfinite local centering')
    audit['raw_residual_mean'] = center.cpu().tolist()
    audit['pre_visit_mass'] = 0.25
    audit['post_visit_mass'] = 0.25 if pool['kind'] == 'G' else None
    return ix, center, audit


def _draw(pool, selected, N, shared, generator):
    size = 1 if shared else N
    c = selected[torch.randint(len(selected), (size,), device=device(), generator=generator)]
    v = torch.randint(4, (size,), device=device(), generator=generator)
    if shared:
        c, v = c.expand(N), v.expand(N)
    lengths = pool['pre_lengths'][c, v]
    j = (torch.rand(N, device=device(), dtype=torch.float64, generator=generator)*lengths).floor().long()
    value = pool['pre_values'][c, v, j]
    if pool['kind'] == 'G':
        w = torch.randint(4, (size,), device=device(), generator=generator)
        if shared:
            w = w.expand(N)
        lengths_post = pool['post_lengths'][c, w]
        k = (torch.rand(N, device=device(), dtype=torch.float64, generator=generator)*lengths_post).floor().long()
        value = pool['post_values'][c, w, k] - value
    else:
        w = torch.full_like(v, -1)
        k = torch.full_like(v, -1)
    index = torch.stack([c, v, w, j, k], 1)
    return value, index


def shuffle_views(values, purpose, key, visit):
    """Permute complete 12D vectors across views independently per query connection."""
    require(values.ndim == 3 and values.shape[2] == 12 and values.is_cuda, 'SHUF view tensor')
    M, N, _ = values.shape
    columns = []
    for j in range(N):
        g = _generator(key, 'P-SHUF', purpose, str(visit), 'connection', j)
        columns.append(torch.randperm(M, device=device(), generator=g))
    permutations = torch.stack(columns, 1)
    output = values.gather(0, permutations[..., None].expand(M, N, 12))
    # A scalar view identity is sorted; the full-vector gather itself guarantees identity.
    require(torch.equal(permutations.sort(0).values,
                        torch.arange(M, device=device())[:, None].expand(M, N)), 'SHUF permutation identity')
    return output, permutations


def generate(pool, query_df, method, M, purpose, key):
    """Return atomic[M,N,12] in the original query row order and JSON-only audit.

    Query can contain multiple visits. Each whole visit is processed with its own
    context and random key. P-SHUF always starts from exactly P-V's draws for the
    same key, purpose and view count; it never draws another residual pool.
    """
    guard()
    method = _method(method)
    require(method[0] == pool['kind'], 'Sampler cannot cross P/G capability pools')
    require(isinstance(M, int) and M >= 1, 'Positive integer view count')
    visit_conditions.validate_frame(query_df)
    query_df = query_df.reset_index(drop=True)
    predicted = predict_latent(pool['full_model'], query_df)
    result = torch.empty((M, len(query_df), 12), device=device(), dtype=torch.float64)
    audit = dict(method=method, M=M, purpose=str(purpose), key_sha256=hashlib.sha256(str(key).encode()).hexdigest(),
                 seed=SEED, pool_sha256=pool['input_sha256'], visits=[], residual_units='raw-12D-encoding',
                 retry_count=0, posthoc_clipping=False, shared_query_input='pre-only')
    for visit, positions in query_df.groupby('local_visit', sort=True).indices.items():
        guard()
        original = np.asarray(positions)
        frame = query_df.iloc[original]
        numeric = frame[ATOMIC].to_numpy(dtype=np.float64)
        order = np.lexsort(tuple(numeric[:, j] for j in range(11, -1, -1)))
        ix = original[order]
        frame = query_df.iloc[ix]
        N = len(ix)
        base = predicted[ix]
        if method.endswith('-C'):
            latent = base[None].expand(M, N, 12)
            local_audit = dict(visit=str(visit), connections=N, deterministic=True)
        else:
            selected, b, local_audit = local_parameters(pool, frame)
            base_method = 'P-V' if method == 'P-SHUF' else method
            shared = base_method.endswith('-V')
            vectors, indices = [], []
            for m in range(M):
                generator = _generator(key, base_method, purpose, str(visit), 'view', m)
                value, index = _draw(pool, selected, N, shared, generator)
                vectors.append(value-b)
                indices.append(index)
            residual = torch.stack(vectors)
            index = torch.stack(indices)
            latent = base[None] + residual
            local_audit.update(visit=str(visit), connections=N, deterministic=False,
                               sampled_encoded_mean=residual.mean((0, 1)).cpu().tolist(),
                               donor_index_sha256=hashlib.sha256(index.cpu().numpy().tobytes()).hexdigest(),
                               donor_index_shape=list(index.shape), donor_block_shared=shared)
            if method == 'P-SHUF':
                latent, permutations = shuffle_views(latent, purpose, key, visit)
                local_audit.update(finite_connection_marginals_exact=True,
                    permutation_sha256=hashlib.sha256(permutations.cpu().numpy().tobytes()).hexdigest())
        atomic, decoder = decode(latent.reshape(M*N, 12))
        result[:, ix] = atomic.reshape(M, N, 12)
        local_audit['decoder'] = decoder
        audit['visits'].append(local_audit)
    require(torch.isfinite(result).all(), 'Nonfinite decoded generation')
    return result, audit
