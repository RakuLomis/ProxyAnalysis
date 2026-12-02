"""Visit-readout adapter for the fixed PTT encoder; upstream stays unchanged.

The supported configuration is exactly the ID-free grouped five-expert Full
encoder.  Its encoding equations below follow the pinned sparse forward up to
``weighted_sum``.  The original non-linear ``aggregator`` is retained, with the
same parameter names and sizes, but is called on visit representations only.
"""
from __future__ import annotations

import pandas  # noqa: F401 -- preserve the native import order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full.full_model import build_model, canonical_batch, upstream_modules
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights

READOUT = 'PTT-visit-after-pooling-v1'


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-Q3 model: '+why)


def _encoder_contract(model):
    _require(next(model.parameters()).is_cuda, 'CUDA encoder required')
    _require(next(model.parameters()).dtype == torch.float32, 'registered FP32 model')
    _require(model.ptt_architecture == 'full' and int(model.hidden_dim) == 128,
             'fixed Full128 encoder')
    _require(not model.use_flow_features and model.sparse_dispatch_mode == 'grouped'
             and model.actual_skip_enabled and model.presence_mask_enabled
             and model._explicit_presence_controls and not model.always_keep_experts
             and not model.renormalize_sparse_weights and model.expert_gate_noise_std == 0.0
             and not model.collect_runtime_stats, 'fixed grouped natural-presence policy')


def build_visit_model(config_path, vocab_path, graph_info, classes, **kwargs):
    """Keep all original state keys, including ``aggregator.*`` weights.

    The new checkpoint schema is the caller's responsibility.  Sharing tensor
    names with Q2 is only for exact initialization, not permission to advertise
    a Q3 visit model as an old packet-readout endpoint.
    """
    model = build_model(config_path, vocab_path, graph_info, classes, **kwargs)
    _encoder_contract(model)
    model.ptt_readout = READOUT
    return model


def encode_packet_repr(model, batch_dict):
    """Encode packets without executing or consuming RNG in the class head."""
    _encoder_contract(model)
    device = next(model.parameters()).device
    presence = model._presence_mask_for_model(batch_dict, device)
    _require(presence is not None, 'natural expert presence is mandatory')
    batch_size = model._infer_batch_size(batch_dict, presence)
    presence = presence.clone()
    # Import through the already pinned module binding, never another checkout.
    sparse, _ = upstream_modules()
    select_graphs = sparse.select_fixed_size_graphs
    embeddings = []
    for index, name in enumerate(model.gnn_expert_names):
        data = batch_dict.get(name)
        compact = getattr(data, 'original_graph_indices', None)
        active = (compact.to(device=device, dtype=torch.long).view(-1) if compact is not None
                  else torch.nonzero(presence[:, index] > 0.0, as_tuple=False).view(-1))
        if active.numel() > 0 and name in batch_dict:
            if compact is not None:
                sub, _ = model.experts[name](data)
                embedding = model._zero_embedding(batch_size, device)
                embedding.index_copy_(0, active, sub)
            elif active.numel() < batch_size:
                selected = select_graphs(data, graph_indices=active,
                    num_nodes_per_graph=len(model.experts[name].node_fields))
                sub, _ = model.experts[name](selected)
                embedding = model._zero_embedding(batch_size, device)
                embedding.index_copy_(0, active.to(embedding.device), sub)
            else:
                embedding, _ = model.experts[name](data)
        else:
            embedding = model._zero_embedding(batch_size, device)
        embeddings.append(embedding * presence[:, index].unsqueeze(-1))
    _require(embeddings, 'at least one configured expert')
    expert_weights = torch.sigmoid(model.gating_network(torch.cat(embeddings, dim=1)))
    expert_weights = expert_weights * presence
    model._latest_expert_weights = expert_weights.detach()
    representation = torch.sum(torch.stack(embeddings, dim=1) * expert_weights.unsqueeze(-1), dim=1)
    model._latest_sparse_stats = dict(collection_disabled=True, sparse_mask_mode=model.sparse_mask_mode,
        sparse_dispatch_mode=model.sparse_dispatch_mode)
    _require(representation.shape == (batch_size, 128) and torch.isfinite(representation).all(),
             'finite packet representations')
    return representation


def visit_logits(model, representation):
    _require(representation.ndim == 2 and representation.shape[1] == 128
             and representation.device == next(model.parameters()).device
             and torch.isfinite(representation).all(), 'finite visit128 on model CUDA device')
    logits = model.aggregator(representation)
    _require(logits.ndim == 2 and logits.shape[0] == representation.shape[0]
             and torch.isfinite(logits).all(), 'finite visit class logits')
    return logits


def forward_visits(model, view, connection_index, connection_to_visit, n_visits, *,
                   microbatch=2048, guard=None):
    """Common differentiable/eval path; caller controls grad and model modes.

    Returns ``(visit_logits, visit_representation)``. No PCAP or labels are read.
    Canonical packet microbatches preserve the existing encoder BN partition.
    """
    guard = guard or (lambda: None)
    _require(type(microbatch) is int and microbatch > 0, 'positive packet partition')
    coefficient, _, _ = packet_visit_weights(connection_index, connection_to_visit, n_visits)
    parent = connection_to_visit[connection_index]
    representation = None
    for start in range(0, connection_index.numel(), microbatch):
        guard()
        stop = min(start+microbatch, connection_index.numel())
        masks = view.get('ssl_mask')
        batch = canonical_batch(model, {k:v[start:stop] for k,v in view['field_values'].items()},
            view['presence'][start:stop], ssl_mask=None if masks is None else {k:v[start:stop] for k,v in masks.items()})
        packet = encode_packet_repr(model, batch)
        if representation is None:
            representation = packet.new_zeros((n_visits, packet.shape[1]))
        representation = representation.index_add(0, parent[start:stop],
            packet*coefficient[start:stop,None].to(packet.dtype))
    _require(representation is not None, 'nonempty packet batch')
    return visit_logits(model, representation), representation
