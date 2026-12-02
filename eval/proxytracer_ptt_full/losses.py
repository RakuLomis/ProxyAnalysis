"""Visit-mass CE and B1-compatible legal single-positive contrastive risk."""
from __future__ import annotations

import torch
from torch.nn import functional as F


def _require(ok, message):
    if not bool(ok):
        raise ValueError("PTT-Full loss: " + message)


def weighted_ce(logits, labels, mass, *, validate=True):
    _require(logits.ndim == 2 and labels.ndim == mass.ndim == 1, "CE ranks")
    _require(logits.shape[0] == labels.numel() == mass.numel(), "CE members")
    if validate:
        _require(torch.isfinite(mass).all() and (mass >= 0).all(), "finite nonnegative mass")
        _require(torch.isclose(mass.sum(), mass.new_tensor(1.0), atol=1e-6, rtol=1e-6), "mass sums to one")
    # No extra division by rows, connections, packets or number of classes.
    return (mass * F.cross_entropy(logits, labels, reduction="none")).sum()


def contrastive_loss(query, key, url_codes, mass, *, temperature=.2,
                     donor=None, parent_codes=None, validate=True):
    """Designated positive + other-URL negatives, in both directions.

    ``donor`` reorders already encoded keys for Group; it cannot change the
    encoder's BN or input marginal. Other visits of the same URL are excluded
    from the negative set. No logits are built from protocol/URL text values.
    """
    _require(query.ndim == key.ndim == 2 and query.shape == key.shape, "contrastive shape")
    count = query.shape[0]
    _require(tuple(url_codes.shape) == tuple(mass.shape) == (count,), "contrastive members")
    _require(float(temperature) > 0, "positive temperature")
    if donor is not None:
        _require(donor.dtype == torch.long and tuple(donor.shape) == (count,), "donor shape")
        if validate:
            _require(torch.equal(torch.sort(donor).values,
                                 torch.arange(count, device=donor.device)), "donor must be bijective")
            _require(torch.equal(url_codes, url_codes[donor]), "donor must preserve URL")
        key = key[donor]
    if validate:
        _require(torch.isfinite(mass).all() and (mass >= 0).all(), "finite nonnegative mass")
        _require(torch.isclose(mass.sum(), mass.new_tensor(1.), atol=1e-6, rtol=1e-6), "mass sums to one")
    query, key = F.normalize(query, dim=-1, eps=1e-8), F.normalize(key, dim=-1, eps=1e-8)
    similarity = (query @ key.T) / float(temperature)
    positive = similarity.diagonal()
    allowed = url_codes[:, None] != url_codes[None, :]
    if parent_codes is not None:
        _require(tuple(parent_codes.shape) == (count,), "parent member shape")
        key_parent = parent_codes if donor is None else parent_codes[donor]
        allowed = allowed & (parent_codes[:, None] != key_parent[None, :])
    # Including the positive in logsumexp directly avoids a NaN derivative
    # from logsumexp(all -inf) when a tiny test batch has no legal negatives.
    negatives = similarity.masked_fill(~allowed, -torch.inf)
    forward = torch.logsumexp(torch.cat([positive[:, None], negatives], dim=1), dim=1) - positive
    reverse = torch.logsumexp(torch.cat([positive[:, None], negatives.T], dim=1), dim=1) - positive
    return .5 * (mass * (forward + reverse)).sum()
