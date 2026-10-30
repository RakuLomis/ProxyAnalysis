"""PAD1 metadata-only REP cycles and uniformly sampled MIX derangements.

``build`` returns ``donors[policy]`` (recipient-indexed CUDA int64 vectors),
six ``marg_groups`` of sixteen indices, and a JSON-compatible audit.  No q,
correction, post, score, or historical payload is read by this module.
"""
from common import *

NAMESPACE = 'PAD1-parent-assignment-v1'
MIX_SEEDS = tuple(range(2026102701, 2026102709))
POLICIES = ('REP1', 'REP2', 'REP3', *('MIX%02d' % k for k in range(1, 9)))
MAX_REJECTIONS = 4096


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def _metadata(r, parent_meta, parent_mass):
    meta = pd.DataFrame(parent_meta).copy().reset_index(drop=True)
    columns = ['parent_token', 'class_id', 'protocol', 'content_id']
    require(set(columns) <= set(meta) and not meta[columns].isna().any().any(),
            'PAD1 complete assignment metadata')
    for key in ['parent_token', 'protocol', 'content_id']:
        meta[key] = meta[key].astype(str)
    require(len(meta) == len(parent_mass) == 96 and meta.parent_token.is_unique,
            'PAD1 ninety-six unique source parents')
    require(set(meta.class_id) == set(r['missing']) and set(meta.protocol) == set(r['sources'])
            and len(set(r['missing'])) == 2 and len(set(r['sources'])) == 3,
            'PAD1 assignment exact role/business/source membership')
    require(parent_mass.ndim == 1 and parent_mass.dtype == torch.float64
            and bool(torch.isfinite(parent_mass).all()) and bool((parent_mass > 0).all())
            and float((parent_mass - 1 / 288).abs().max()) <= 1e-12,
            'PAD1 assignment uses original equal global parent masses')
    for (label, protocol), part in meta.groupby(['class_id', 'protocol'], sort=True):
        require(len(part) == 16 and part.content_id.nunique() == 4
                and part.groupby('content_id').size().eq(4).all(),
                'PAD1 every business/source block has four contents by four parents')
    require(meta.groupby('class_id').size().eq(48).all(),
            'PAD1 original business centering has forty-eight parents')
    return meta


def _mapping(meta, donor):
    return sorted([dict(recipient=str(meta.iloc[i].parent_token),
                        donor=str(meta.iloc[int(donor[i])].parent_token),
                        business=int(meta.iloc[i].class_id),
                        source_deployment=str(meta.iloc[i].protocol),
                        recipient_content=str(meta.iloc[i].content_id),
                        donor_content=str(meta.iloc[int(donor[i])].content_id))
                   for i in range(len(meta))], key=lambda row: row['recipient'])


def build(r, parent_meta, parent_mass):
    """Generate all eleven maps once; three heads share these exact maps."""
    meta = _metadata(r, parent_meta, parent_mass)
    maps = {policy: np.full(96, -1, dtype=np.int64) for policy in POLICIES}
    records = {policy: [] for policy in POLICIES}
    groups, group_records = [], []
    for (label, protocol), part in meta.groupby(['class_id', 'protocol'], sort=True):
        ordered = part.sort_values('parent_token')
        indices = ordered.index.to_numpy(dtype=np.int64)
        tokens = ordered.parent_token.tolist()
        key = dict(namespace=NAMESPACE, role_id=r['id'], business=int(label),
                   source_deployment=str(protocol), canonical_parent_set_sha256=_digest(tokens))
        groups.append(torch.as_tensor(indices, device=parent_mass.device, dtype=torch.long))
        group_records.append(dict(**key, parents=16, contents=sorted(part.content_id.unique()),
                                  parent_tokens=tokens))
        for content, repeat in part.groupby('content_id', sort=True):
            rep_key = dict(key, policy='REP', content_id=str(content))
            # Opaque-token hashes define an arbitrary frozen order, never a
            # numeric repeat correspondence between different deployments.
            cycle = sorted(repeat.index.tolist(), key=lambda i: (
                _digest(dict(rep_key, parent_token=str(meta.iloc[i].parent_token))),
                str(meta.iloc[i].parent_token)))
            cycle = np.asarray(cycle, dtype=np.int64)
            for shift in (1, 2, 3):
                policy = 'REP%d' % shift
                maps[policy][cycle] = np.roll(cycle, -shift)
                records[policy].append(dict(**rep_key, shift=shift,
                    canonical_repeat_cycle=[str(meta.iloc[i].parent_token) for i in cycle]))
        for k, base_seed in enumerate(MIX_SEEDS, 1):
            policy = 'MIX%02d' % k
            seed_key = dict(key, policy='MIX', base_seed=base_seed)
            seed_sha = _digest(seed_key)
            seed = int.from_bytes(bytes.fromhex(seed_sha)[:8], 'little')
            rng = np.random.Generator(np.random.PCG64(seed))
            for attempt in range(1, MAX_REJECTIONS + 1):
                candidate = rng.permutation(16)
                if np.all(candidate != np.arange(16)):
                    break
            else:
                raise RuntimeError('PAD1 bounded uniform derangement rejection exhausted')
            maps[policy][indices] = indices[candidate]
            records[policy].append(dict(**seed_key, seed_key_sha256=seed_sha,
                                        accepted_draw=attempt, max_draws=MAX_REJECTIONS))
    donors, policies = {}, {}
    for policy, donor in maps.items():
        require(np.array_equal(np.sort(donor), np.arange(96))
                and np.all(donor != np.arange(96)), 'PAD1 complete no-self bijection')
        require(np.array_equal(meta.class_id.to_numpy(), meta.iloc[donor].class_id.to_numpy())
                and np.array_equal(meta.protocol.to_numpy(), meta.iloc[donor].protocol.to_numpy()),
                'PAD1 assignment never crosses business or source deployment')
        if policy.startswith('REP'):
            require(np.array_equal(meta.content_id.to_numpy(), meta.iloc[donor].content_id.to_numpy()),
                    'PAD1 REP preserves content')
        index = torch.as_tensor(donor, device=parent_mass.device, dtype=torch.long)
        require(float((parent_mass[index] - parent_mass).abs().max()) <= 1e-12,
                'PAD1 assignment preserves global parent masses')
        mapping = _mapping(meta, donor)
        donors[policy] = index
        policies[policy] = dict(mapping_sha256=_digest(mapping), mapping=mapping,
                                groups=records[policy], no_self_assignments=True)
    rep = np.stack([maps['REP%d' % k] for k in (1, 2, 3)], axis=1)
    for i in range(96):
        part = meta[(meta.class_id == meta.iloc[i].class_id)
                    & (meta.protocol == meta.iloc[i].protocol)
                    & (meta.content_id == meta.iloc[i].content_id)]
        require(set(rep[i]) == set(part.index) - {i}, 'PAD1 REP balanced complete alternate donors')
    audit = dict(passed=True, namespace=NAMESPACE, role_id=r['id'], parents=96,
        blocks=6, block_size=16, repeat_blocks=24, repeat_block_size=4,
        policies=policies, marg_groups=group_records, MIX_base_seeds=list(MIX_SEEDS),
        MIX_distribution='uniform-permutation-conditioned-on-no-fixed-points',
        MIX_requires_single_cycle=False, shared_heads=list(HEAD_KINDS),
        q_in_seed=False, corrections_in_seed=False, scores_in_seed=False,
        parent_order_is_real_repeat_correspondence=False)
    audit['assignment_sha256'] = _digest({p: policies[p]['mapping_sha256'] for p in POLICIES})
    return dict(donors=donors, marg_groups=groups, audit=audit)


def audit(values, assigned, parent_meta, parent_mass, policy=None):
    """Audit whole-vector sets and weighted block moments for one/all maps."""
    require(values.shape == (96, 167) and bool(torch.isfinite(values).all()),
            'PAD1 finite full parent correction vectors')
    meta = pd.DataFrame(parent_meta).reset_index(drop=True)
    selected = [policy] if policy is not None else list(POLICIES)
    require(all(p in POLICIES for p in selected), 'PAD1 registered assignment policy')
    result = {}
    for name in selected:
        raw_donor = assigned['donors'][name]
        require(raw_donor.shape == (96,) and raw_donor.dtype == torch.long,
                'PAD1 integer donor vector schema')
        donor = raw_donor.to(device=values.device)
        require(donor.shape == (96,) and donor.dtype == torch.long
                and torch.equal(torch.sort(donor).values, torch.arange(96, device=donor.device))
                and not bool((donor == torch.arange(96, device=donor.device)).any()),
                'PAD1 audit complete no-self vector bijection')
        moved = values[donor]
        require(torch.equal(moved[torch.argsort(donor)], values), 'PAD1 exact whole-vector multiset')
        checks = []
        fields = [['class_id'], ['class_id', 'protocol']]
        if name.startswith('REP'):
            fields.append(['class_id', 'protocol', 'content_id'])
        for keys in fields:
            for label, part in meta.groupby(keys, sort=True):
                ix = torch.as_tensor(part.index.to_numpy(), device=values.device, dtype=torch.long)
                require(set(donor[ix].detach().cpu().tolist()) == set(part.index),
                        'PAD1 donor lineage remains in its conditional block')
                w = parent_mass[ix] / parent_mass[ix].sum()
                mean = relative(w @ moved[ix], w @ values[ix], 'PAD1 preserved weighted correction mean')
                energy = relative((w[:, None] * moved[ix].square()).sum(),
                                  (w[:, None] * values[ix].square()).sum(),
                                  'PAD1 preserved weighted correction energy')
                left = moved[ix] - w @ moved[ix]
                right = values[ix] - w @ values[ix]
                covariance = relative(left.T @ (w[:, None] * left),
                                      right.T @ (w[:, None] * right),
                                      'PAD1 preserved marginal correction covariance')
                checks.append(dict(fields=keys, group=str(label), mean_relative_error=mean,
                                   squared_norm_relative_error=energy, covariance_relative_error=covariance))
        result[name] = dict(passed=True, whole_vector_multiset_exact=True, groups=checks,
                            mapping_sha256=assigned['audit']['policies'][name]['mapping_sha256'])
    return dict(passed=True, policies=result, no_recipient_recentring=True)
