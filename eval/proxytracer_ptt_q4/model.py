"""Q4 visit-level PTT128 + same-side STAT178 fusion, CUDA FP32 only.

The pinned packet encoder and connection/visit weighting are unchanged.  The
new modules are evaluated after pooling; no visit statistic is duplicated into
packet experts.  Input authorization and statistical scaling belong to Reader.
"""
from __future__ import annotations

import pandas  # noqa: F401 -- native import order is intentional
import pyarrow  # noqa: F401
import torch
from torch import nn

from eval.proxytracer_ptt_full.full_model import build_model, canonical_batch
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_q3.model import encode_packet_repr, _encoder_contract

READOUT = 'PTT128-STAT178-fusion192-direct-stat-v1'
STAT_SEED_OFFSET = 104729
HEAD_SEED_OFFSET = 130363
TRANSPORT_SEED_OFFSET = 155921


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-Q4 fusion model: '+why)


def build_fusion_model(config_path, vocab_path, graph_info, classes, **kwargs):
    """Build the unchanged Full encoder with the registered Q4 visit head.

    The ordinary upstream ``model(batch)`` is a packet API and is intentionally
    unsupported after the head replacement.  Use ``forward_visits`` instead.
    """
    # CPU constructors use isolated streams.  In particular, discarded upstream
    # K-class parameters must not shift the new statistics initialization or
    # subsequent A dropout/mask RNG when DOM5 and URL30 share the same A asset.
    seed = int(torch.initial_seed())
    target_device = torch.device(kwargs.get('device', 'cuda:0'))
    _require(target_device.type == 'cuda' and torch.cuda.is_available(), 'CUDA construction')
    with torch.random.fork_rng(devices=[target_device]):
        torch.random.default_generator.manual_seed(seed)
        model = build_model(config_path, vocab_path, graph_info, classes, **kwargs)
    _encoder_contract(model)
    device = next(model.parameters()).device
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed+STAT_SEED_OFFSET)
        model.stat_encoder = nn.Sequential(nn.Linear(178, 64), nn.LeakyReLU())
    model.ptt_classes = int(classes)
    reset_fusion_head(model, seed)
    model.ptt_readout = READOUT
    model.to(device=device, dtype=torch.float32)
    return model


def reset_fusion_head(model, seed):
    """Fresh B heads from an isolated stream; preserve encoder/stat A state."""
    _require(type(seed) is int and seed >= 0, 'nonnegative registered head seed')
    device = next(model.parameters()).device
    classes = int(getattr(model, 'ptt_classes', model.aggregator[-1].out_features))
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed+HEAD_SEED_OFFSET)
        model.aggregator = nn.Sequential(nn.LayerNorm(192), nn.Linear(192, 256),
            nn.LeakyReLU(), nn.Dropout(.3), nn.Linear(256, classes))
        model.stat_direct = nn.Linear(178, classes, bias=False)
    model.aggregator.to(device=device, dtype=torch.float32)
    model.stat_direct.to(device=device, dtype=torch.float32)
    model.ptt_head_initialization_seed = seed
    return model


def validate_stat178(model, stat178, n_visits):
    _require(isinstance(stat178, torch.Tensor) and tuple(stat178.shape) == (n_visits, 178)
             and stat178.device == next(model.parameters()).device
             and stat178.dtype == torch.float32 and torch.isfinite(stat178).all(),
             'finite same-device CUDA FP32 ordered visit STAT178')
    return stat178


def fusion_repr(model, header_repr, stat178):
    _require(header_repr.ndim == 2 and header_repr.shape[1] == 128
             and header_repr.dtype == torch.float32 and torch.isfinite(header_repr).all(),
             'finite visit128 header representation')
    validate_stat178(model, stat178, header_repr.shape[0])
    _require(header_repr.device == stat178.device, 'same-device fusion branches')
    result = torch.cat((header_repr, model.stat_encoder(stat178)), dim=1)
    _require(result.shape == (header_repr.shape[0], 192) and torch.isfinite(result).all(),
             'finite fusion192 representation')
    return result


def fusion_logits(model, representation, stat178):
    _require(representation.ndim == 2 and representation.shape[1] == 192
             and representation.dtype == torch.float32 and torch.isfinite(representation).all(),
             'finite visit fusion192')
    validate_stat178(model, stat178, representation.shape[0])
    logits = model.aggregator(representation) + model.stat_direct(stat178)
    _require(logits.ndim == 2 and logits.shape[0] == representation.shape[0]
             and torch.isfinite(logits).all(), 'finite visit class logits')
    return logits


def forward_visits(model, view, connection_index, connection_to_visit, n_visits, *,
                   microbatch=2048, guard=None):
    """Return (class logits, fusion192); consumes only supplied same-side data."""
    guard = guard or (lambda: None)
    _require(type(microbatch) is int and microbatch > 0, 'positive packet partition')
    stat178 = validate_stat178(model, view['stat178'], n_visits)
    coefficient, _, _ = packet_visit_weights(connection_index, connection_to_visit, n_visits)
    parent = connection_to_visit[connection_index]
    header = None
    for start in range(0, connection_index.numel(), microbatch):
        guard()
        stop = min(start+microbatch, connection_index.numel())
        masks = view.get('ssl_mask')
        batch = canonical_batch(model, {k: v[start:stop] for k, v in view['field_values'].items()},
            view['presence'][start:stop], ssl_mask=None if masks is None else
            {k: v[start:stop] for k, v in masks.items()})
        packet = encode_packet_repr(model, batch)
        if header is None:
            header = packet.new_zeros((n_visits, 128))
        header = header.index_add(0, parent[start:stop],
            packet*coefficient[start:stop, None].to(packet.dtype))
    _require(header is not None, 'nonempty packet batch')
    representation = fusion_repr(model, header, stat178)
    return fusion_logits(model, representation, stat178), representation


class FusionTransport(nn.Module):
    """Training-only original projector/residual objective, now fusion192 input."""
    def __init__(self):
        super().__init__()
        self.projector = nn.Sequential(nn.Linear(192, 128), nn.ReLU(), nn.Linear(128, 64))
        self.residual = nn.Sequential(nn.Linear(64, 128), nn.ReLU(), nn.Linear(128, 64))

    def project(self, representation):
        return self.projector(representation)

    def query(self, representation):
        value = self.project(representation)
        return value+self.residual(value)

    def forward(self, query_representation, key_representation):
        return self.query(query_representation), self.project(key_representation)


def build_fusion_transport(*, device='cuda:0', seed=None):
    _require(torch.cuda.is_available() and torch.device(device).type == 'cuda', 'CUDA transport')
    seed = int(torch.initial_seed()) if seed is None else seed
    _require(type(seed) is int and seed >= 0, 'nonnegative registered transport seed')
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed+TRANSPORT_SEED_OFFSET)
        transport = FusionTransport()
    return transport.to(device=device, dtype=torch.float32)
