"""CMA1 frozen-teacher mean responses, with independent CPU objective replay.

Only the explicitly supplied C clouds and the post targets released by c_oof
are consumed.  No query, H, labels, or native packet file is opened here.
"""
from common import *
import hashlib
import time


BLOCKS = {'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}
_TEACHERS = {}


def basis():
    """The original NR2 Helmert class-contrast basis, not a fitted projection."""
    q = torch.zeros((6, 5), device=device(), dtype=torch.float64)
    for j in range(5):
        denominator = ((j + 1) * (j + 2)) ** .5
        q[:j + 1, j] = 1. / denominator
        q[j + 1, j] = -(j + 1) / denominator
    return q


def teacher(r):
    """Load only the role's already accepted, frozen S teacher."""
    key = (str(r['kind']), str(r['id']))
    if key in _TEACHERS:
        return _TEACHERS[key]
    require(r['kind'] in ('source', 'outer'), 'CMA1 unregistered teacher scope')
    path = (PQ2/'models/outer'/r['id']/'Z167-POS-S.pt' if r['kind'] == 'outer'
            else OLD/'models/probe'/r['id']/'S.pt')
    info = old_read(path.with_suffix('.json'), 'C-alignment-teacher')
    require(info.get('optimizer', {}).get('accepted') is True,
            'CMA1 teacher was not independently accepted')
    model = old_artifact(path, 'C-alignment-teacher')
    for name, shape in [('mu', (167,)), ('scale', (167,)),
                        ('weight', (6, 167)), ('bias', (6,))]:
        require(name in model and tuple(model[name].shape) == shape,
                'CMA1 teacher shape: ' + name)
        require(model[name].is_cuda and model[name].dtype == torch.float64 and
                torch.isfinite(model[name]).all(), 'CMA1 frozen CUDA64 teacher')
    require((model['scale'] > 0).all(), 'CMA1 invalid teacher scale')
    result = dict(model=model, path=rel(path), sha256=info['sha256'],
                  role_id=r['id'], kind=r['kind'])
    _TEACHERS[key] = result
    return result


def scores(model, raw, q=None):
    require(raw.is_cuda and raw.dtype == torch.float64 and raw.shape[-1] == 167,
            'CMA1 teacher raw input must be CUDA64 POS167')
    q = basis() if q is None else q
    return (((raw - model['mu']) / model['scale']) @ model['weight'].T
            + model['bias']) @ q


def _tensor_digest(value):
    a = value.detach().cpu().contiguous().numpy()
    return hashlib.sha256(str((a.shape, str(a.dtype))).encode() + a.tobytes()).hexdigest()


def response_fingerprint(response):
    payload = dict(version='cma1-mean-response-v1', role_id=response['role_id'],
                   kind=response['kind'], mode=response['mode'],
                   teacher_sha256=response['teacher']['sha256'],
                   target_sha256=_tensor_digest(response['real_raw']),
                   target_keys=response['real_keys'],
                   matched_target_sha256=_tensor_digest(response['targets']),
                   clouds=[dict(content=str(c['content_token']),
                                visit=str(c['local_visit']),
                                latent_sha256=_tensor_digest(c['latent']),
                                scale_sha256=_tensor_digest(c['zscale']))
                           for c in response['clouds']])
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def build(r, clouds, kind, mode):
    """Build a visit-balanced P or anonymous group target after the C seal.

    For group mode, target visits remain an anonymous bag.  Their local_visit
    values are never joined to generated/pre local_visit values.
    """
    import c_oof
    require(kind in ('P', 'G') and mode in ('paired', 'group'),
            'CMA1 target kind/mode')
    require(kind == 'P' or mode == 'group', 'G cannot request paired targets')
    require(isinstance(clouds, list) and len(clouds) > 0, 'CMA1 empty C cloud list')
    model = teacher(r)
    truth = c_oof.target_frames(r, kind).copy()
    required = ['content_token', 'local_visit', *POS]
    require(all(k in truth for k in required), 'CMA1 C target schema')
    require(not truth.duplicated(['content_token', 'local_visit']).any(),
            'CMA1 duplicated real C visit')
    require((truth.groupby('content_token').size() == 4).all(),
            'CMA1 targets must retain four post visits per content')
    real = tensor(truth[POS].to_numpy(dtype=np.float64))
    require(torch.isfinite(real).all(), 'CMA1 nonfinite real C target')
    q = basis()
    real_scores = scores(model['model'], real, q)
    groups = {}
    for content, positions in truth.groupby('content_token', sort=True).indices.items():
        index = torch.as_tensor(positions, device=device(), dtype=torch.long)
        value = real_scores[index]
        groups[str(content)] = dict(raw=real[index].mean(0), score=value.mean(0),
            constant=float((value-value.mean(0)).square().sum(1).mean()/5.))
    cloud_keys = [(str(c['content_token']), str(c['local_visit'])) for c in clouds]
    require(len(set(cloud_keys)) == len(cloud_keys), 'CMA1 duplicated pre C visit')
    counts = Counter(k[0] for k in cloud_keys)
    require(all(n == 4 for n in counts.values()) and set(counts) == set(groups),
            'CMA1 pre/post C content bags differ')
    targets, raw_targets, constants = [], [], []
    # A group objective receives only a content bag.  Do not construct an
    # unused exact-visit bridge merely because P-GroupAlign shares the P kernel.
    target_lookup = ({(str(row.content_token), str(row.local_visit)): i
                      for i, row in truth.reset_index(drop=True).iterrows()}
                     if mode == 'paired' else None)
    for cloud, (content, visit) in zip(clouds, cloud_keys):
        z, scale = cloud['latent'], cloud['zscale']
        require(z.is_cuda and z.dtype == torch.float64 and z.ndim == 3 and
                z.shape[0] == M_TRAIN and z.shape[-1] == 12 and z.shape[1] > 0,
                'CMA1 fixed M8 CUDA64 cloud')
        require(scale.is_cuda and scale.dtype == torch.float64 and scale.shape == (12,)
                and torch.isfinite(z).all() and torch.isfinite(scale).all()
                and (scale > 0).all(), 'CMA1 cloud scale/latent')
        if mode == 'paired':
            require((content, visit) in target_lookup, 'CMA1 P target visit missing')
            i = target_lookup[(content, visit)]
            targets.append(real_scores[i]); raw_targets.append(real[i]); constants.append(0.)
        else:
            group = groups[content]
            targets.append(group['score']); raw_targets.append(group['raw'])
            constants.append(group['constant'])
    response = dict(role_id=r['id'], kind=kind, mode=mode, teacher=model, q=q,
        clouds=clouds, weights=tensor([1. / (len(counts) * 4)] * len(clouds)),
        targets=torch.stack(targets), raw_targets=torch.stack(raw_targets),
        real_raw=real, real_keys=[(str(a), str(b) if mode == 'paired' else
                                 'anonymous-post-'+str(j)) for j, (a, b) in enumerate(
                                 truth[['content_token', 'local_visit']].itertuples(index=False, name=None))],
        group_constant=float(np.mean(constants)),
        contents=len(counts), visits=len(clouds), M=M_TRAIN,
        teacher_seen_C=True, kernel_content_out=True)
    response['fingerprint'] = response_fingerprint(response)
    return response


def summarize_mean(response, delta, with_audit=False):
    from latent_cloud import summarize_with_audit
    require(delta.is_cuda and delta.dtype == torch.float64 and delta.shape == (12,)
            and torch.isfinite(delta).all() and (delta.abs() <= .25).all(),
            'CMA1 delta domain')
    mean_scores, mean_raw, decoder = [], [], Counter()
    model, q = response['teacher']['model'], response['q']
    for cloud in response['clouds']:
        guard()
        values, audit = summarize_with_audit(cloud, delta)
        require(values.shape == (M_TRAIN, 167) and values.is_cuda and
                values.dtype == torch.float64 and torch.isfinite(values).all(),
                'CMA1 exact summarizer result')
        # This order implements the registered objective.  In particular, it
        # never pools the four generated repeats before taking squared error.
        mean_scores.append(scores(model, values, q).mean(0))
        mean_raw.append(values.mean(0))
        for name, value in audit['decoder'].items():
            require(isinstance(value, (int, np.integer)), 'CMA1 decoder count schema')
            decoder[name] += int(value)
        require(audit.get('residual_resampled') is False,
                'CMA1 candidate changed residual draws')
    result = (torch.stack(mean_scores), torch.stack(mean_raw))
    return (*result, dict(decoder)) if with_audit else result


def objective_many(response, deltas):
    """Evaluate independent candidates together without changing the loss.

    Candidate order is preserved; no candidate normalization, pooling across
    C repeats, mixed precision, or softened decoder is introduced.
    """
    from latent_cloud import summarize_clouds
    guard()
    start = time.perf_counter()
    require(deltas.is_cuda and deltas.dtype == torch.float64 and deltas.ndim == 2
            and deltas.shape[1] == 12 and 1 <= len(deltas) <= 32
            and torch.isfinite(deltas).all() and (deltas.abs() <= .25).all(),
            'CMA1 candidate batch domain')
    with torch.no_grad():
        packed = summarize_clouds(response['clouds'], deltas)
        require(isinstance(packed, tuple) and len(packed) == 2,
                'CMA1 batched summary must retain per-candidate decoder audit')
        values, decoder = packed
        count, visits = len(deltas), len(response['clouds'])
        require(tuple(values.shape) == (count, visits, M_TRAIN, 167) and
                len(decoder) == count and values.is_cuda and values.dtype == torch.float64
                , 'CMA1 batched summary result')
        valid_indices, result = [], [None]*count
        for i, audit in enumerate(decoder):
            if audit.get('feasible', True):
                valid_indices.append(i)
            else:
                reason = str(audit.get('reason', ''))
                require(bool((deltas[i] != 0).any()) and
                        'Exp/count overflow; no clipping or retry' in reason,
                        'CMA1 unknown or zero-point batched infeasibility')
                result[i] = dict(valid=False, objective=None, error=reason)
        if not valid_indices:
            elapsed = time.perf_counter()-start
            for record in result:
                record.update(elapsed_seconds=elapsed/count, batch_elapsed_seconds=elapsed,
                              candidate_batch_size=count)
            return result
        values = values[valid_indices]
        valid_deltas = deltas[valid_indices]
        require(torch.isfinite(values).all(), 'CMA1 nonfinite feasible batch feature')
        model, q = response['teacher']['model'], response['q']
        generated = scores(model, values, q).mean(2)
        raw = values.mean(2)
        error = generated-response['targets'][None]
        mean_loss = (error.square().sum(2) * response['weights'][None]).sum(1)/5.
        shrinkage = valid_deltas.square().sum(1)/12.
        total = mean_loss + shrinkage
        difference = (raw-response['raw_targets'][None])/model['scale']
        blocks = {}
        for name, (lo, hi) in BLOCKS.items():
            blocks[name] = difference[:, :, lo:hi] @ model['weight'][:, lo:hi].T @ q
        block_replay = (sum(blocks.values())-error).abs().flatten(1).max(1).values
        block_metrics = {}
        for name, value in blocks.items():
            block_metrics[name+'_mean_square'] = (
                value.square().sum(2)*response['weights'][None]).sum(1)/5.
        for left, right in [('H96', 'T11'), ('H96', 'Q60'), ('T11', 'Q60')]:
            block_metrics[left+'__'+right+'_cross_twice'] = (
                2*(blocks[left]*blocks[right]).sum(2)*response['weights'][None]).sum(1)/5.
        expanded = sum(block_metrics.values())
        require(((expanded-mean_loss).abs() <= 1e-10*(1+mean_loss.abs())).all(),
                'CMA1 joint response square/cross replay failed')
        require(torch.isfinite(total).all(), 'CMA1 nonfinite objective')
        fields = dict(objective=total, mean_response_mse=mean_loss,
            shrinkage=shrinkage, score_block_replay_error=block_replay,
            block_square_replay_error=(expanded-mean_loss).abs(), **block_metrics)
        cpu = {key: value.detach().cpu().tolist() for key, value in fields.items()}
    elapsed = time.perf_counter()-start
    for local, i in enumerate(valid_indices):
        record = {key: value[local] for key, value in cpu.items()}
        counts = decoder[i].get('decoder', decoder[i])
        record.update(group_constant=response['group_constant'],
            original_group_objective=record['objective']+response['group_constant'],
            elapsed_seconds=elapsed/len(deltas), batch_elapsed_seconds=elapsed,
            candidate_batch_size=len(deltas),
            **{'decoder_'+key: int(value) for key, value in counts.items()
               if key not in ('feasible', 'reason') and isinstance(value, (int, np.integer))})
        result[i] = record
    for record in result:
        if record.get('valid') is False:
            record.update(elapsed_seconds=elapsed/len(deltas), batch_elapsed_seconds=elapsed,
                          candidate_batch_size=len(deltas))
    return result


def objective(response, delta):
    """Single-candidate entry point; identical arithmetic to the batch policy."""
    require(delta.shape == (12,), 'CMA1 scalar objective delta shape')
    return objective_many(response, delta[None])[0]


def independent_replay(response, delta):
    """Reaggregate once, then independently evaluate the arithmetic on CPU."""
    from latent_cloud import summarize
    start = time.perf_counter()
    model = {k: response['teacher']['model'][k].detach().cpu().numpy()
             for k in ('mu', 'scale', 'weight', 'bias')}
    q = np.zeros((6, 5), dtype=np.float64)
    for j in range(5):
        denominator = np.sqrt((j+1)*(j+2))
        q[:j+1, j], q[j+1, j] = 1./denominator, -(j+1)/denominator
    generated = []
    with torch.no_grad():
        for cloud in response['clouds']:
            guard()
            value = summarize(cloud, delta).detach().cpu().numpy()
            generated.append(((((value-model['mu'])/model['scale']) @
                              model['weight'].T+model['bias']) @ q).mean(0))
    real = response['real_raw'].detach().cpu().numpy()
    real_scores = (((real-model['mu'])/model['scale']) @ model['weight'].T+model['bias']) @ q
    real_keys = response['real_keys']
    lookup = {key: i for i, key in enumerate(real_keys)}
    contents = sorted(set(key[0] for key in real_keys))
    group = {}
    for content in contents:
        values = real_scores[[j for j, key in enumerate(real_keys) if key[0] == content]]
        group[content] = dict(mean=values.mean(0),
            constant=float(np.square(values-values.mean(0)).sum(1).mean()/5.))
    targets, constants = [], []
    for cloud in response['clouds']:
        key = (str(cloud['content_token']), str(cloud['local_visit']))
        if response['mode'] == 'paired':
            targets.append(real_scores[lookup[key]]); constants.append(0.)
        else:
            targets.append(group[key[0]]['mean']); constants.append(group[key[0]]['constant'])
    targets = np.asarray(targets)
    weights = np.full(len(targets), 1./(len(contents)*4), dtype=np.float64)
    error = np.asarray(generated)-targets
    mse = float(np.sum(weights*np.sum(error*error, axis=1))/5.)
    d = delta.detach().cpu().numpy()
    shrinkage = float(np.dot(d, d)/12.)
    constant = float(np.mean(constants))
    return dict(objective=mse+shrinkage, mean_response_mse=mse,
                shrinkage=shrinkage,
                group_constant=constant, original_group_objective=mse+shrinkage+constant,
                target_score_replay_error=float(np.max(np.abs(targets-
                    response['targets'].detach().cpu().numpy()))),
                elapsed_seconds=time.perf_counter()-start,
                independent_arithmetic='numpy-float64-frozen-teacher')
