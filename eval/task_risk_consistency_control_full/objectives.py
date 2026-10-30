"""TRC1 post-release held-C scoring; no readers, fitting or delta selection.

M-G is the newly registered anonymous *group-mean* loss.  The within-post bag
constant is disclosed but excluded from both selection loss and its zero-point
normalizer; this is not the old all-4x4 loss equivalence after normalization.
"""
import numpy as np
import torch
import common as c


def basis():
    q = torch.zeros((6, 5), device=c.device(), dtype=torch.float64)
    for j in range(5):
        denominator = ((j + 1) * (j + 2)) ** .5
        q[:j + 1, j] = 1. / denominator
        q[j + 1, j] = -(j + 1) / denominator
    return q


def _model(model):
    for key, shape in [('weight', (6, 167)), ('bias', (6,)),
                       ('mu', (167,)), ('scale', (167,))]:
        value = model[key]
        c.require(torch.is_tensor(value) and value.is_cuda and
                  value.dtype == torch.float64 and tuple(value.shape) == shape and
                  bool(torch.isfinite(value).all()), 'TRC1 frozen held model: ' + key)
    c.require(bool((model['scale'] > 0).all()), 'TRC1 frozen model scale must be positive')


def predict(model, raw):
    _model(model)
    c.require(raw.is_cuda and raw.dtype == torch.float64 and raw.ndim == 2 and
              raw.shape[1] == 167 and bool(torch.isfinite(raw).all()),
              'TRC1 held forward must use finite CUDA64 raw167')
    with torch.no_grad():
        logits = ((raw - model['mu']) / model['scale']) @ model['weight'].T + model['bias']
    c.require(bool(torch.isfinite(logits).all()), 'TRC1 nonfinite frozen logits')
    return logits


def risk(r, model, held):
    """Real held-C CE, visit-balanced within content then content-balanced."""
    c.guard()
    required = ['content_id', 'label_id', *c.POS]
    c.require(all(key in held for key in required) and len(held) > 0,
              'TRC1 held real-post/label schema')
    counts = held.groupby('content_id').size()
    c.require(counts.eq(4).all() and held.groupby('content_id').label_id.nunique().eq(1).all(),
              'TRC1 held content must have four same-label post visits')
    labels = {label: i for i, label in enumerate(c.LABELS)}
    y0 = held.label_id.map(labels)
    c.require(y0.notna().all() and not set(y0.astype(int)).intersection(r['missing']),
              'TRC1 risk cannot score target-U training labels')
    raw = c.tensor(held[c.POS].to_numpy(dtype=np.float64))
    y = torch.as_tensor(y0.to_numpy(int), device=c.device(), dtype=torch.long)
    with torch.no_grad():
        logits = predict(model, raw)
        logp = logits.log_softmax(1)
        prob = logp.exp()
        c.require(bool(torch.isfinite(logp).all()) and
                  float((prob.sum(1) - 1).abs().max()) <= 1e-12,
                  'TRC1 held risk probabilities invalid')
        ce = -logp.gather(1, y[:, None]).flatten()
        correct = logits.argmax(1).eq(y).double()
        rival = logits.clone(); rival.scatter_(1, y[:, None], -torch.inf)
        margin = logits.gather(1, y[:, None]).flatten() - rival.max(1).values
        brier = (prob - torch.nn.functional.one_hot(y, 6).double()).square().sum(1)
        # All registered contents have four visits; the explicit two-level mean
        # nevertheless records the intended equal-content convention.
        values = []
        for _, positions in held.reset_index(drop=True).groupby('content_id', sort=True).indices.items():
            ix = torch.as_tensor(positions, device=c.device(), dtype=torch.long)
            values.append(torch.stack([ce[ix].mean(), correct[ix].mean(),
                                       margin[ix].mean(), brier[ix].mean()]))
        metrics = torch.stack(values).mean(0).detach().cpu().numpy()
    return dict(Q_raw=float(metrics[0]), accuracy_C=float(metrics[1]),
        true_margin_C=float(metrics[2]), Brier_C=float(metrics[3]),
        held_contents=len(counts), held_visits=len(held),
        class_ids=sorted(set(y0.astype(int))), selection_metric='real-held-C-CE',
        labels_used=True, target_U_training_scored=False)


def mean_loss(model, values, clouds, targets, K):
    """Score one fixed candidate with the same fold's frozen zero student.

    ``values`` is [held pre visits, 8, 167]. P joins only the separately authorized
    paired-target table. G never constructs a target-visit lookup or consumes
    target identities: it averages the independent anonymous content bags.
    """
    c.guard()
    c.require(K in {'P', 'G'}, 'TRC1 mean objective relation kind')
    c.require(values.is_cuda and values.dtype == torch.float64 and
              tuple(values.shape) == (len(clouds), 8, 167) and
              bool(torch.isfinite(values).all()), 'TRC1 fixed held-pre M8 summaries')
    c.require({'content_token', 'local_visit', *c.POS} <= set(targets),
              'TRC1 independent mean-target schema')
    keys = [(str(v['content_token']), str(v['local_visit'])) for v in clouds]
    c.require(len(keys) == len(set(keys)), 'TRC1 duplicate held pre cloud keys')
    content_counts = {}
    for content, _ in keys:
        content_counts[content] = content_counts.get(content, 0) + 1
    c.require(all(n == 4 for n in content_counts.values()) and
              set(targets.content_token.astype(str)) == set(content_counts) and
              targets.groupby('content_token').size().eq(4).all(),
              'TRC1 mean pre/target content bags mismatch')
    with torch.no_grad():
        q = basis()
        generated = predict(model, values.reshape(-1, 167)) @ q
        generated = generated.reshape(len(clouds), 8, 5).mean(1)
        target_scores = predict(model, c.tensor(targets[c.POS].to_numpy(dtype=np.float64))) @ q
        frame = targets.reset_index(drop=True)
        groups = {}
        for content, positions in frame.groupby('content_token', sort=True).indices.items():
            ix = torch.as_tensor(positions, device=c.device(), dtype=torch.long)
            score = target_scores[ix]
            groups[str(content)] = (score.mean(0), (score - score.mean(0)).square().sum(1).mean() / 5.)
        if K == 'P':
            target_keys = list(zip(frame.content_token.astype(str), frame.local_visit.astype(str)))
            c.require(len(target_keys) == len(set(target_keys)), 'TRC1 paired target key repeated')
            lookup = {key: i for i, key in enumerate(target_keys)}
            c.require(set(keys) == set(lookup), 'TRC1 exact P target bridge incomplete')
            expected = torch.stack([target_scores[lookup[key]] for key in keys])
            constant = torch.zeros((), device=c.device(), dtype=torch.float64)
        else:
            # No lookup, zip, equality test or join involving G target local_visit.
            expected = torch.stack([groups[content][0] for content, _ in keys])
            constant = torch.stack([item[1] for item in groups.values()]).mean()
        mse = (generated - expected).square().sum(1) / 5.
        by_content = []
        for content in sorted(content_counts):
            ix = torch.as_tensor([i for i, key in enumerate(keys) if key[0] == content],
                                 device=c.device(), dtype=torch.long)
            by_content.append(mse[ix].mean())
        raw, bag_constant = torch.stack([torch.stack(by_content).mean(), constant]).cpu().tolist()
    return dict(M_raw=float(raw), anonymous_within_post_constant=float(bag_constant),
        anonymous_constant_in_selection=False, anonymous_constant_in_normalizer=False,
        target_mode='same-visit' if K == 'P' else 'anonymous-content-mean',
        exact_target_bridge=K == 'P', held_contents=len(content_counts),
        held_pre_visits=len(clouds), M=8, score_dimensions=5,
        teacher='same-fold-same-K-zero-small-student', labels_used=False)
