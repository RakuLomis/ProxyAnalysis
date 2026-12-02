"""Pinned PTT-Full/field-MLP adapters; upstream files remain read-only.

Import in an isolated worker. This module preserves the machine's required
native-library load order and refuses to reuse an unrelated top-level
``models``/``utils`` module. No traffic, checkpoint or vocabulary is loaded at
module import time.
"""
from __future__ import annotations

import importlib
from pathlib import Path
import sys

import pandas  # noqa: F401 -- native-library load order is intentional
import pyarrow  # noqa: F401
import torch
from torch import nn
from torch.nn import functional as F


UPSTREAM = Path(__file__).resolve().parents[2] / "models/traffic_encoder"
UPSTREAM_REVISION = "b4f90230f38dddf05992f419eccf68dccdb40ddc"
EXPERT_NAMES = ("ip", "tcp_core", "tcp_options", "tls_handshake", "tls_record")


def _require(ok, message):
    if not bool(ok):
        raise ValueError("PTT-Full adapter: " + message)


def _inside_upstream(path):
    return Path(path).resolve().is_relative_to(UPSTREAM.resolve())


def upstream_modules():
    """Bind only the fixed checkout; do not replace already imported packages."""
    _require(UPSTREAM.is_dir(), "upstream checkout is missing")
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] not in {"models", "utils"}:
            continue
        source = getattr(module, "__file__", None)
        if source and not _inside_upstream(source):
            raise RuntimeError(f"PTT-Full worker has a conflicting module {name}: {source}")
    upstream_path = str(UPSTREAM)
    if upstream_path not in sys.path:
        sys.path.insert(0, upstream_path)
    sparse = importlib.import_module("models.SparseProtocolTreeGAttention")
    pyg = importlib.import_module("utils.pyg_batch_utils")
    for module in (sparse, pyg, importlib.import_module("models.FieldEmbedding")):
        _require(_inside_upstream(module.__file__), "upstream module source mismatch")
    return sparse, pyg


class SingletonSafeBatchNorm1d(nn.BatchNorm1d):
    """One active graph uses running stats, with affine gradients retained.

    >=2 values/channel follow the original BatchNorm training equation. Zero
    active rows are a dispatch responsibility and are rejected here, rather
    than being represented by synthetic packets.
    """

    def forward(self, value):
        self._check_input_dim(value)
        count = value.numel() // self.num_features
        if count == 0:
            raise ValueError("Zero active experts must be skipped before BatchNorm")
        if self.training and count == 1:
            if self.running_mean is None or self.running_var is None:
                raise ValueError("Singleton policy requires tracked running statistics")
            return F.batch_norm(value, self.running_mean, self.running_var,
                                self.weight, self.bias, training=False,
                                momentum=0.0, eps=self.eps)
        return super().forward(value)


def _replace_batchnorm(module, memo=None):
    memo = {} if memo is None else memo
    if id(module) in memo:
        return memo[id(module)]
    if type(module) is nn.BatchNorm1d:
        result = SingletonSafeBatchNorm1d(module.num_features, module.eps,
                    module.momentum, module.affine, module.track_running_stats)
        if module.affine:
            result = result.to(device=module.weight.device, dtype=module.weight.dtype)
        result.load_state_dict(module.state_dict(), strict=True)
        result.train(module.training)
        memo[id(module)] = result
        return result
    memo[id(module)] = module
    # _modules deliberately preserves aliases: all experts keep the SAME
    # shared embedding instance and normalization buffers.
    for name, child in tuple(module._modules.items()):
        if child is not None:
            module._modules[name] = _replace_batchnorm(child, memo)
    return module


class NodewiseLinear(nn.Module):
    """FieldMLP control: same node values, no edge/message information."""

    def __init__(self, incoming, outgoing):
        super().__init__()
        self.linear = nn.Linear(incoming, outgoing)

    def forward(self, value, edge_index=None):
        return self.linear(value)


def build_model(config_path, vocab_path, graph_info, classes, *,
                architecture="full", dropout=.3, device="cuda:0"):
    """Create the 128-wide five-expert model, never a silent CPU fallback."""
    _require(torch.cuda.is_available() and torch.device(device).type == "cuda",
             "CUDA is required for model computation")
    _require(architecture in {"full", "field_mlp"}, "unknown architecture")
    _require(set(graph_info) == set(EXPERT_NAMES), "five registered expert graphs required")
    _require(int(classes) >= 2, "at least two classes required")
    sparse, _ = upstream_modules()
    model = sparse.SparseHierarchicalMoE(
        config_path=str(config_path), vocab_path=str(vocab_path),
        num_classes=int(classes), expert_graph_info=graph_info,
        use_flow_features=False, hidden_dim=128, num_heads=4,
        dropout_rate=float(dropout), expert_gate_noise_std=0.0,
        ssl_mask_semantics="explicit_token", sparse_mask_mode="presence_mask",
        sparse_dispatch_mode="grouped", renormalize_sparse_weights=False,
        always_keep_experts=[], presence_mask_enabled=True,
        actual_skip_enabled=True, collect_runtime_stats=False,
    )
    _replace_batchnorm(model)
    if architecture == "field_mlp":
        for expert in model.experts.values():
            # The original forward retains input dropout, ELU, node tokens,
            # field gates and graph mean pooling. Only message passing changes.
            expert.conv1 = NodewiseLinear(128, 512)
            expert.conv2 = NodewiseLinear(512, 128)
    model.ptt_architecture = architecture
    model.ptt_upstream_revision = UPSTREAM_REVISION
    return model.to(device)


def canonical_batch(model, field_values, presence, *, ssl_mask=None):
    """Build canonical fixed-tree Data, one graph per packet per expert.

    ``field_values`` contains already encoded/scaled [B] or [B,1] tensors.
    ``presence`` follows EXPERT_NAMES, and is natural (unaugmented) presence.
    Optional ``ssl_mask`` maps field names to boolean [B] artificial masks.
    Natural missingness belongs to the data contract; the caller must not
    create presence from filled zeros.
    """
    from torch_geometric.data import Data

    _, pyg = upstream_modules()
    device = next(model.parameters()).device
    _require(presence.ndim == 2 and presence.shape[1] == len(EXPERT_NAMES), "presence shape")
    _require(presence.device == device, "presence must be on the model CUDA device")
    batch_size = int(presence.shape[0])
    _require(batch_size > 0, "empty packet batch")
    output = {"expert_presence_mask": presence,
              "expert_presence_names": list(EXPERT_NAMES)}
    for name in model.gnn_expert_names:
        expert = model.experts[name]
        nodes = len(expert.node_fields)
        physical = [field for field in expert.node_fields
                    if field in model.shared_field_embedder.embedding_slices]
        data = Data(edge_index=pyg.repeat_edge_index_for_graphs(expert.edge_index, nodes, batch_size),
                    batch=torch.arange(batch_size, device=device).repeat_interleave(nodes),
                    y=torch.zeros(batch_size, dtype=torch.long, device=device),
                    num_nodes=nodes * batch_size)
        for field in physical:
            _require(field in field_values, f"missing encoded physical field {field}")
            value = field_values[field]
            _require(value.device == device and value.ndim in {1, 2}
                     and value.shape[0] == batch_size, f"invalid field tensor {field}")
            _require(value.ndim == 1 or value.shape[1] == 1,
                     f"scalar field width required for {field}")
            layer_key = model.shared_field_embedder.field_to_key_map[field]
            layer = model.shared_field_embedder.embedding_layers[layer_key]
            if isinstance(layer, nn.Embedding):
                _require(value.dtype == torch.long, f"categorical indices must be long: {field}")
                value = value.reshape(batch_size)
            data[field] = value
        if ssl_mask is not None:
            masks = []
            for field in physical:
                mask = ssl_mask.get(field)
                if mask is None:
                    mask = torch.zeros(batch_size, dtype=torch.bool, device=device)
                _require(mask.dtype == torch.bool and mask.device == device
                         and tuple(mask.shape) == (batch_size,), f"invalid SSL mask {field}")
                masks.append(mask)
            data.ssl_field_mask = torch.stack(masks, 1)
            data.ssl_field_mask_names = physical
        output[name] = data
    return output


class LatentTransport(nn.Module):
    """Training-only shared projector and nonidentity residual predictor."""

    def __init__(self):
        super().__init__()
        self.projector = nn.Sequential(nn.Linear(128, 128), nn.ReLU(), nn.Linear(128, 64))
        self.residual = nn.Sequential(nn.Linear(64, 128), nn.ReLU(), nn.Linear(128, 64))

    def project(self, representation):
        return self.projector(representation)

    def query(self, representation):
        z = self.project(representation)
        return z + self.residual(z)

    def forward(self, query_representation, key_representation):
        return self.query(query_representation), self.project(key_representation)
