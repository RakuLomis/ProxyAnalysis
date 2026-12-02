"""Observed-field-only SSL masks using the upstream PTG explicit-token ABI."""

from hashlib import sha256


BASE_FIELDS = ('ip.version', 'ip.hdr_len', 'ip.len', 'ip.flags', 'ip.frag_offset', 'ip.proto',
               'tcp.len', 'tcp.hdr_len', 'tcp.flags', 'tcp.window_size_value', 'tcp.urgent_pointer')


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT SSL view: ' + why)


def make_ssl_masks(observed_mask, field_names, expert_fields, *, seed, view_id,
                   base_fields=BASE_FIELDS, probability=.15):
    """Do not modify inputs/presence or the process-wide torch RNG.

    Natural missing fields are never tagged as augmentation masks. In the rare
    all-base-fields-masked event, restore the first actually observed base field.
    Caller fixes row ordering and uses the same seed/view_id for P and G.
    """
    import torch

    names = tuple(field_names)
    _require(torch.is_tensor(observed_mask) and observed_mask.dtype == torch.bool and
             observed_mask.ndim == 2 and observed_mask.shape[1] == len(names) and
             len(names) == len(set(names)) and all(isinstance(x, str) for x in names), 'boolean named field matrix')
    _require(type(seed) is int and isinstance(view_id, (str, int)) and
             isinstance(probability, (int, float)) and 0 <= probability <= 1, 'explicit view seed and mask probability')
    _require(isinstance(expert_fields, dict) and expert_fields, 'named expert field contract')
    for expert, fields in expert_fields.items():
        _require(isinstance(expert, str) and len(fields) == len(set(fields)) and set(fields) <= set(names),
                 'each expert references registered physical fields only')
    base_columns = [i for i, name in enumerate(names) if name in set(base_fields)]
    _require(base_columns, 'at least one registered base field')
    base_index = torch.tensor(base_columns, device=observed_mask.device, dtype=torch.long)
    base_observed = observed_mask.index_select(1, base_index)
    _require(base_observed.any(1).all(), 'every valid packet has an observed base field')
    salt = f'PTT-IDFree-mask-v1:{seed}:{view_id}'.encode('utf-8')
    effective_seed = int.from_bytes(sha256(salt).digest()[:8], 'little') % (2**63-1)
    generator = torch.Generator(device=observed_mask.device).manual_seed(effective_seed)
    mask = (torch.rand(observed_mask.shape, generator=generator, device=observed_mask.device) < probability) & observed_mask
    still_visible = base_observed & ~mask.index_select(1, base_index)
    restore_rows = (~still_visible.any(1)).nonzero(as_tuple=False).flatten()
    if restore_rows.numel():
        first = base_observed[restore_rows].to(torch.int64).argmax(1)
        mask[restore_rows, base_index[first]] = False
    _require(not (mask & ~observed_mask).any() and
             (base_observed & ~mask.index_select(1, base_index)).any(1).all(),
             'no natural missing masks and one visible base field per packet')
    experts = {}
    for expert, fields in expert_fields.items():
        # Upstream expert definitions may be sets: never inherit hash-order.
        fields = tuple(sorted(fields))
        index = torch.tensor([names.index(name) for name in fields], device=mask.device, dtype=torch.long)
        experts[expert] = dict(ssl_field_mask=mask.index_select(1, index), ssl_field_mask_names=list(fields))
    return dict(field_mask=mask, field_names=names, expert_masks=experts,
                audit=dict(passed=True, probability=float(probability), seed=seed, view_id=view_id,
                           effective_seed=effective_seed, packets=observed_mask.shape[0],
                           observed_fields=int(observed_mask.sum().item()),
                           masked_fields=int(mask.sum().item()), restored_packets=int(restore_rows.numel()),
                           natural_presence_unchanged=True, semantics='explicit_token'))


def attach_expert_mask(data, expert_mask, packet_indices=None):
    """Attach after PyG collation, keeping flat field-name metadata.

    ``packet_indices`` selects the same packet subset as grouped dispatch. Do
    not attach the string list to individual graphs and then collate it into
    nested lists; the upstream PTG expects one flat list for the whole expert.
    """
    matrix = expert_mask['ssl_field_mask']
    if packet_indices is not None:
        matrix = matrix.index_select(0, packet_indices)
    data.ssl_field_mask = matrix
    data.ssl_field_mask_names = list(expert_mask['ssl_field_mask_names'])
    return data
