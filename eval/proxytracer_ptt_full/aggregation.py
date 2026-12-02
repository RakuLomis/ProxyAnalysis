"""Differentiable packet -> connection -> visit means (not chunk CE)."""
from __future__ import annotations

from typing import NamedTuple

import torch


class VisitOutput(NamedTuple):
    representation: torch.Tensor
    logits: torch.Tensor
    connection_packet_counts: torch.Tensor
    visit_connection_counts: torch.Tensor


def _require(ok, message):
    if not bool(ok):
        raise ValueError("PTT-Full aggregation: " + message)


def packet_visit_weights(connection_index, connection_to_visit, num_visits,
                         *, dtype=torch.float32, validate=True):
    """Per-packet 1/(connections in visit * packets in connection)."""
    _require(connection_index.ndim == connection_to_visit.ndim == 1, "index ranks")
    _require(connection_index.dtype == connection_to_visit.dtype == torch.long, "integer indices")
    _require(connection_index.device == connection_to_visit.device, "index devices")
    connections = int(connection_to_visit.numel())
    _require(connections > 0 and int(num_visits) > 0, "empty connections/visits")
    if validate:
        _require(connection_index.numel() > 0, "empty packets")
        _require((connection_index >= 0).all() and (connection_index < connections).all(), "packet connection range")
        _require((connection_to_visit >= 0).all() and (connection_to_visit < num_visits).all(), "connection visit range")
    counts = torch.bincount(connection_index, minlength=connections)
    visits = torch.bincount(connection_to_visit, minlength=int(num_visits))
    if validate:
        _require((counts > 0).all() and (visits > 0).all(), "every connection and visit must have observations")
    denominator = counts[connection_index] * visits[connection_to_visit[connection_index]]
    return denominator.to(dtype).reciprocal(), counts, visits


def aggregate_packets(packet_repr, packet_logits, connection_index,
                      connection_to_visit, num_visits, *, validate=True):
    """Compute both hierarchical means using identical packet identities."""
    _require(packet_repr.ndim == packet_logits.ndim == 2, "rank-2 packet outputs")
    _require(packet_repr.shape[0] == packet_logits.shape[0] == connection_index.numel(), "packet dimensions")
    _require(packet_repr.device == packet_logits.device == connection_index.device, "devices")
    _require(packet_repr.dtype == packet_logits.dtype, "floating output dtypes")
    coefficient, counts, visits = packet_visit_weights(connection_index,
        connection_to_visit, num_visits, dtype=packet_repr.dtype, validate=validate)
    # Keep the autograd paths independent. Concatenating before pooling and
    # slicing only the representation gives the unused classifier ZERO grads,
    # rather than None; AdamW can then decay a class head not used by SSL.
    # The two independent sums have exactly the same mathematical means.
    parent = connection_to_visit[connection_index]
    representation = packet_repr.new_zeros((int(num_visits), packet_repr.shape[1]))
    logits = packet_logits.new_zeros((int(num_visits), packet_logits.shape[1]))
    representation.index_add_(0, parent, packet_repr * coefficient[:, None])
    logits.index_add_(0, parent, packet_logits * coefficient[:, None])
    return VisitOutput(representation, logits, counts, visits)
