"""RR1 response provenance over exactly the original CMA1 task arithmetic.

The verified old pure arithmetic is installed in this new namespace. The build
entry point is replaced explicitly; no old module object or global is changed.
"""
from common import *
from legacy import install


install('task_response.py', globals())
_legacy_response_fingerprint = response_fingerprint


def response_fingerprint(response):
    """New provenance identity; never relabel a v1 artifact with this digest."""
    payload = dict(version='cma1-rr1-mean-response-v2', role_id=response['role_id'],
        kernel_relation=response['kernel_relation'], target_mode=response['target_mode'],
        teacher_sha256=response['teacher']['sha256'],
        target_provenance=response['target_provenance'],
        ordered_real_raw_sha256=_tensor_digest(response['real_raw']),
        anonymous_or_paired_keys=response['real_keys'],
        matched_target_sha256=_tensor_digest(response['targets']),
        raw_target_sha256=_tensor_digest(response['raw_targets']),
        weight_sha256=_tensor_digest(response['weights']),
        group_constant_hex=float(response['group_constant']).hex(),
        clouds=[dict(content=str(c['content_token']), visit=str(c['local_visit']),
            latent_sha256=_tensor_digest(c['latent']), scale_sha256=_tensor_digest(c['zscale']))
            for c in response['clouds']])
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def build_response_from_frame(r, clouds, kernel_relation, target_mode, frame, *,
                              teacher_info=None, provenance=None,
                              legacy_fingerprint=False):
    """Arithmetic helper for explicit supplied frames and compatibility audits.

    It reads no target. Production build() is the capability-controlled entry.
    legacy_fingerprint=True reconstructs the old identity for comparison only;
    the independently saved rr1_fingerprint always retains new provenance.
    """
    require(kernel_relation in {'P', 'G'} and target_mode in {'paired', 'anonymous'},
            'RR1 response relation/mode')
    require(kernel_relation == 'P' or target_mode == 'anonymous',
            'G kernel cannot request paired targets')
    require(isinstance(clouds, list) and len(clouds) > 0, 'RR1 response has no C clouds')
    mode = 'paired' if target_mode == 'paired' else 'group'
    truth = frame.copy()
    required = ['content_token', 'local_visit', *POS]
    require(all(k in truth for k in required), 'RR1 C target summary schema')
    require(not truth.duplicated(['content_token', 'local_visit']).any() and
            truth.groupby('content_token').size().eq(4).all(),
            'RR1 C targets must contain four side-local visits per content')
    model = teacher(r) if teacher_info is None else teacher_info
    real = tensor(truth[POS].to_numpy(dtype=np.float64))
    require(torch.isfinite(real).all(), 'RR1 nonfinite C post target')
    q = basis()
    real_scores = scores(model['model'], real, q)
    groups = {}
    for content, positions in truth.groupby('content_token', sort=True).indices.items():
        index = torch.as_tensor(positions, device=device(), dtype=torch.long)
        value = real_scores[index]
        groups[str(content)] = dict(raw=real[index].mean(0), score=value.mean(0),
            constant=float((value-value.mean(0)).square().sum(1).mean()/5.))
    cloud_keys = [(str(c['content_token']), str(c['local_visit'])) for c in clouds]
    require(len(set(cloud_keys)) == len(cloud_keys), 'RR1 duplicated C pre visit')
    counts = Counter(k[0] for k in cloud_keys)
    require(all(n == 4 for n in counts.values()) and set(counts) == set(groups),
            'RR1 pre/post C content bags differ')
    target_lookup = ({(str(row.content_token), str(row.local_visit)): i
                      for i, row in truth.reset_index(drop=True).iterrows()}
                     if target_mode == 'paired' else None)
    targets, raw_targets, constants = [], [], []
    for cloud, (content, visit) in zip(clouds, cloud_keys):
        z, scale = cloud['latent'], cloud['zscale']
        actual_kind = cloud.get('kind', str(cloud.get('audit', {}).get('method', '')).split('-')[0])
        require(actual_kind == kernel_relation,
                'RR1 changed the generation relation while selecting target source')
        require(z.is_cuda and z.dtype == torch.float64 and z.ndim == 3 and
                z.shape[0] == M_TRAIN and z.shape[-1] == 12 and z.shape[1] > 0 and
                scale.is_cuda and scale.dtype == torch.float64 and scale.shape == (12,)
                and torch.isfinite(z).all() and torch.isfinite(scale).all() and (scale > 0).all(),
                'RR1 fixed M8 cloud/encoding scale')
        if target_mode == 'paired':
            require((content, visit) in target_lookup, 'RR1 paired C visit is missing')
            i = target_lookup[(content, visit)]
            targets.append(real_scores[i]); raw_targets.append(real[i]); constants.append(0.)
        else:
            group = groups[content]
            targets.append(group['score']); raw_targets.append(group['raw'])
            constants.append(group['constant'])
    source = provenance if provenance is not None else frame.attrs.get('target_provenance', {})
    response = dict(role_id=r['id'], kind=kernel_relation, mode=mode,
        kernel_relation=kernel_relation, target_mode=target_mode,
        target_provenance=dict(source), teacher=model, q=q, clouds=clouds,
        weights=tensor([1./(len(counts)*4)]*len(clouds)),
        targets=torch.stack(targets), raw_targets=torch.stack(raw_targets),
        real_raw=real, real_keys=[(str(a), str(b) if mode == 'paired' else
            'anonymous-post-'+str(j)) for j, (a, b) in enumerate(
                truth[['content_token', 'local_visit']].itertuples(index=False, name=None))],
        group_constant=float(np.mean(constants)), contents=len(counts),
        visits=len(clouds), M=M_TRAIN, teacher_seen_C=True, kernel_content_out=True,
        comparison_only=bool(source.get('comparison_only', False)))
    response['legacy_fingerprint'] = _legacy_response_fingerprint(response)
    response['rr1_fingerprint'] = response_fingerprint(response)
    response['fingerprint'] = (response['legacy_fingerprint'] if legacy_fingerprint
                               else response['rr1_fingerprint'])
    return response


def build(r, clouds, kind=None, mode=None, *, kernel_relation=None,
          target_mode=None, consumer='alignment'):
    """Backward-compatible call shape, with strictly independent target routing."""
    from target_provider import load_targets
    kernel = kernel_relation if kernel_relation is not None else kind
    if kernel_relation is not None and kind is not None:
        require(kernel_relation == kind, 'RR1 conflicting kernel relation arguments')
    target = target_mode if target_mode is not None else (
        'anonymous' if mode == 'group' else mode)
    if target_mode is not None and mode is not None:
        require(target_mode == ('anonymous' if mode == 'group' else mode),
                'RR1 conflicting target-mode arguments')
    require(consumer in {'alignment', 'diagnostic'},
            'Historical target comparison is not a production response capability')
    truth = load_targets(r, target_mode=target, consumer=consumer)
    return build_response_from_frame(r, clouds, kernel, target, truth)


def historical_response(r, clouds, kernel_relation, target_mode):
    """Explicit old-source identity reconstruction for RR1 compatibility only."""
    from target_provider import historical_paired_post, load_targets
    require(target_mode in {'paired', 'anonymous'}, 'Unknown historical target mode')
    if kernel_relation == 'P':
        truth = historical_paired_post(r)
    else:
        truth = load_targets(r, target_mode='anonymous', consumer='diagnostic')
        truth.attrs['target_provenance']['comparison_only'] = True
    return build_response_from_frame(r, clouds, kernel_relation, target_mode, truth,
                                    legacy_fingerprint=True)
