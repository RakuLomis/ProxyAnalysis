"""Q4-F1 fusion with the NR2 ordered FP64 visit accumulator.

The encoder, FP32 packet products, fusion heads and initialization streams are
the original Q4 implementation. Only visit accumulation has a new policy.
"""
from __future__ import annotations

import pandas  # noqa: F401 -- preserve certified native-library load order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_q4.model import (
    build_fusion_model as _build_fusion_model,
    build_fusion_transport, reset_fusion_head, canonical_batch,
    encode_packet_repr, fusion_repr, fusion_logits, validate_stat178,
)
from eval.proxytracer_ptt_bn1.normalization import (
    apply_fixed_statistics, validate_fixed_statistics,
)
from .pooling import SegmentPlan, POOLING_POLICY, POLICY

READOUT = 'PTT128-STAT178-fusion192-direct-stat-NR2-v1'


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-Q4-F1-NR2 fusion model: '+why)


def build_fusion_model(config_path, vocab_path, graph_info, classes, **kwargs):
    """Keep original initialization and state keys; bind the NR2 readout."""
    model = _build_fusion_model(config_path, vocab_path, graph_info, classes, **kwargs)
    model.ptt_readout = READOUT
    model.ptt_pooling_policy = POOLING_POLICY
    return model


def build_fixed_fusion_model(config_path, vocab_path, graph_info, classes, statistics, *, device='cuda:0'):
    model = build_fusion_model(config_path, vocab_path, graph_info, classes, device=device)
    apply_fixed_statistics(model, statistics)
    validate_fixed_statistics(model, statistics)
    return model


def forward_visits(model, view, connection_index, connection_to_visit, n_visits, *,
                   microbatch=2048, guard=None):
    """Return (class logits, fusion192) using the same pool as both trainers."""
    guard = guard or (lambda: None)
    _require(type(microbatch) is int and microbatch > 0, 'positive packet partition')
    _require(getattr(model, 'ptt_readout', None) == READOUT
             and getattr(model, 'ptt_pooling_policy', None) == POOLING_POLICY,
             'model explicitly binds the NR2 pooling policy')
    stat178 = validate_stat178(model, view['stat178'], n_visits)
    coefficient, _, _ = packet_visit_weights(connection_index, connection_to_visit, n_visits)
    plan = SegmentPlan(connection_to_visit[connection_index], n_visits)
    pool = plan.accumulator()
    for start in range(0, connection_index.numel(), microbatch):
        guard()
        stop = min(start+microbatch, connection_index.numel())
        masks = view.get('ssl_mask')
        batch = canonical_batch(model, {k: v[start:stop] for k, v in view['field_values'].items()},
            view['presence'][start:stop], ssl_mask=None if masks is None else
            {k: v[start:stop] for k, v in masks.items()})
        packet = encode_packet_repr(model, batch)
        _require(packet.shape == (stop-start, 128) and packet.dtype == torch.float32
                 and torch.isfinite(packet).all(), 'finite FP32 packet128')
        pool.add(packet, coefficient[start:stop], start, stop)
    header = pool.finish()
    representation = fusion_repr(model, header, stat178)
    return fusion_logits(model, representation, stat178), representation
