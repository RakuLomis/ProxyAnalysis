"""One fixed random parent cycle per role/business/source deployment."""
from common import *

NAMESPACE = 'PCV1-parent-cycle-v1'
SEED_ASSIGNMENT = 20261026


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',',':')).encode()).hexdigest()


def build(r, parent_meta, parent_mass):
    meta = pd.DataFrame(parent_meta).reset_index(drop=True)
    require(len(meta) == len(parent_mass) == 96 and meta.parent_token.is_unique,
            'PCV1 parent-cycle coverage')
    require(set(meta.protocol) == set(r['sources']) and set(meta.class_id) == set(r['missing']),
            'PCV1 parent-cycle source/business scope')
    donor = np.full(len(meta), -1, dtype=np.int64); groups = []
    for (label, protocol), part in meta.groupby(['class_id','protocol'], sort=True):
        ordered = part.sort_values('parent_token')
        tokens = ordered.parent_token.astype(str).tolist()
        require(len(tokens) == 16 and len(set(tokens)) == 16,
                'PCV1 parent-cycle block must contain sixteen distinct source parents')
        tokens_sha = _digest(tokens)
        key = dict(namespace=NAMESPACE, seed=SEED_ASSIGNMENT, role_id=r['id'],
                   business=int(label), source_deployment=str(protocol),
                   canonical_parent_set_sha256=tokens_sha)
        seed_sha = _digest(key)
        seed = int.from_bytes(bytes.fromhex(seed_sha)[:8], 'little')
        permutation = np.random.default_rng(seed).permutation(16)
        cycle = ordered.index.to_numpy(dtype=np.int64)[permutation]
        donor[cycle] = np.roll(cycle, -1)
        mapping = [dict(recipient=str(meta.iloc[i].parent_token),
                        donor=str(meta.iloc[int(donor[i])].parent_token))
                   for i in ordered.index]
        groups.append(dict(**key, seed_key_sha256=seed_sha,
                           mapping_sha256=_digest(mapping), mapping=mapping))
    require(np.array_equal(np.sort(donor), np.arange(len(meta)))
            and np.all(donor != np.arange(len(meta))),
            'PCV1 complete bijective no-self parent assignment')
    index = torch.as_tensor(donor, device=parent_mass.device, dtype=torch.long)
    require(float((parent_mass[index]-parent_mass).abs().max()) <= 1e-12,
            'PCV1 cycle must preserve original parent masses')
    mapping = sorted([dict(recipient=str(meta.iloc[i].parent_token),
                           donor=str(meta.iloc[int(donor[i])].parent_token))
                      for i in range(len(meta))], key=lambda x:x['recipient'])
    return dict(donor=index, audit=dict(passed=True, namespace=NAMESPACE, seed=SEED_ASSIGNMENT,
        role_id=r['id'], blocks=6, parents=96, block_size=16,
        mapping_sha256=_digest(mapping), groups=groups, no_self_assignments=True,
        shared_by=['PC-LIN-PERM','PC-LOCAL4-PERM','PC-FOURIER8-PERM'],
        permutation_kind='fixed-random-single-cycle', method_in_seed=False,
        scores_in_seed=False, canonical_order_is_real_repeat_order=False))


def audit(values, assigned, parent_meta, parent_mass):
    """Check complete-vector sets, conditional means and weighted energies."""
    donor = assigned['donor']; meta = pd.DataFrame(parent_meta)
    moved = values[donor]; inverse = torch.argsort(donor)
    require(torch.equal(moved[inverse], values), 'PCV1 whole-vector permutation set identity')
    checks = []
    for keys in (['class_id'], ['class_id','protocol']):
        for name, part in meta.groupby(keys, sort=True):
            ix = torch.as_tensor(part.index.to_numpy(), device=values.device, dtype=torch.long)
            w = parent_mass[ix]/parent_mass[ix].sum()
            mean = relative(w@moved[ix], w@values[ix], 'PCV1 permutation weighted mean')
            before = (w[:,None]*values[ix].square()).sum()
            after = (w[:,None]*moved[ix].square()).sum()
            energy = relative(after, before, 'PCV1 permutation weighted correction norm')
            checks.append(dict(group=str(name), fields=keys, mean_relative_error=mean,
                               squared_norm_relative_error=energy))
    return dict(passed=True, whole_vector_multiset_exact=True,
                mapping_sha256=assigned['audit']['mapping_sha256'], groups=checks)
