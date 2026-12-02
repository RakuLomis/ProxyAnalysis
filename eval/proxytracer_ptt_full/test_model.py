"""Synthetic CUDA acceptance only: no PCAP, real traffic, labels or fitting.

The sole optimizer step compares mathematically equivalent synthetic VJPs.
Run in an isolated Pytorch312 worker, preserving pandas/Arrow before Torch.
"""
from __future__ import annotations

import argparse
import copy
from contextlib import nullcontext
import io
import json
from pathlib import Path
import time

import pandas
import pyarrow
import torch
import yaml

from .aggregation import aggregate_packets, packet_visit_weights
from .full_model import (EXPERT_NAMES, LatentTransport, SingletonSafeBatchNorm1d,
                         build_model, canonical_batch)
from .losses import contrastive_loss, weighted_ce


def _close(left, right, *, atol=1e-4, rtol=1e-4):
    torch.testing.assert_close(left, right, atol=atol, rtol=rtol)


def _buffers(model):
    return {name: value.detach().clone() for name, value in model.named_buffers()}


def _restore_buffers(model, saved):
    with torch.no_grad():
        for name, value in model.named_buffers():
            value.copy_(saved[name])


def _capture_rng():
    return torch.get_rng_state(), torch.cuda.get_rng_state()


def _restore_rng(state):
    torch.set_rng_state(state[0])
    torch.cuda.set_rng_state(state[1])


def _factory_inputs(directory):
    fields = {
        "ip": ["ip.len", "ip.hdr_len"],
        "tcp_core": ["tcp.len", "tcp.hdr_len"],
        "tcp_options": ["tcp.options.mss_val", "tcp.options.wscale.shift"],
        "tls_record": ["tls.record.length", "tls.record.version"],
        "tls_handshake": ["tls.handshake.length", "tls.handshake.version"],
    }
    config = {field: {"type": "categorical" if field.endswith(".version") else "numerical", "embedding_dim": 8}
              for names in fields.values() for field in names}
    config_path, vocab_path = Path(directory) / "fields.yaml", Path(directory) / "vocab.yaml"
    config_path.write_text(yaml.safe_dump({"field_embedding_config": config}), encoding="utf-8")
    vocab_path.write_text(yaml.safe_dump({field: {"__OOV__": 0, "v1": 1, "v2": 2}
                                        for field in config if config[field]["type"] == "categorical"}), encoding="utf-8")
    edge = torch.tensor([[0, 1, 0, 2], [1, 0, 2, 0]], dtype=torch.long)
    graph = {name: {"all_nodes": [name + "_root", *names], "edge_index": edge}
             for name, names in fields.items()}
    values = {field: (torch.randint(0, 3, (12, 1), device="cuda:0")
                     if config[field]["type"] == "categorical"
                     else torch.randn(12, device="cuda:0")) for field in config}
    presence = torch.ones(12, 5, device="cuda:0")
    presence[:, EXPERT_NAMES.index("tls_handshake")] = 0  # zero active rows
    presence[:, EXPERT_NAMES.index("tls_record")] = 0
    presence[0, EXPERT_NAMES.index("tls_record")] = 1  # one active row
    presence[:, EXPERT_NAMES.index("tcp_options")] = 0
    presence[[1, 5], EXPERT_NAMES.index("tcp_options")] = 1  # two active rows
    mask = {"ip.len": torch.arange(12, device="cuda:0") % 2 == 0}
    return config_path, vocab_path, graph, values, presence, mask


def _batch_slice(model, values, presence, mask, start, stop):
    return canonical_batch(model, {name: value[start:stop] for name, value in values.items()},
                           presence[start:stop], ssl_mask={name: value[start:stop]
                                                         for name, value in mask.items()})


def _partition_forward(model, values, presence, mask):
    outputs = [model(_batch_slice(model, values, presence, mask, start, stop),
                     return_packet_repr=True) for start, stop in ((0, 6), (6, 12))]
    return torch.cat([row[2] for row in outputs]), torch.cat([row[0] for row in outputs])


def _objective(visits, labels, mass):
    return weighted_ce(visits.logits, labels, mass) + .01 * visits.representation.square().mean()


def run_synthetic():
    if not torch.cuda.is_available():
        raise RuntimeError("PTT-Full synthetic acceptance requires CUDA")
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.cuda.reset_peak_memory_stats()
    device = "cuda:0"

    # Isolate the exact singleton policy, including affine gradients/buffers.
    bn = SingletonSafeBatchNorm1d(1).to(device).train()
    single = torch.tensor([[2.]], device=device, requires_grad=True)
    before = {name: value.clone() for name, value in bn.named_buffers()}
    bn(single).sum().backward()
    assert single.grad.abs().sum() > 0 and bn.weight.grad.abs().sum() > 0
    for name, value in bn.named_buffers():
        assert torch.equal(value, before[name])
    bn(torch.tensor([[2.], [4.]], device=device))
    assert bn.num_batches_tracked.item() == 1

    cases = {}
    fixture = Path(__file__).resolve().parents[2] / "outputs/proxytracer-ptt-full/run-01/engineering/synthetic-model-fixture"
    fixture.mkdir(parents=True, exist_ok=True)
    # Keep inspectable synthetic inputs in the workspace. The Windows sandbox
    # Temp ACL can deny both writes and TemporaryDirectory exception cleanup.
    with nullcontext(fixture) as temporary:
        cfg, vocab, graph, values, presence, mask = _factory_inputs(temporary)
        model = build_model(cfg, vocab, graph, 5, dropout=.3)
        assert all(expert.field_embedder is model.shared_field_embedder
                   for expert in model.experts.values())
        model.train()
        batch = canonical_batch(model, values, presence, ssl_mask=mask)
        logits, _, representation, experts = model(batch, return_packet_repr=True,
                                                   return_expert_embeddings=True)
        assert tuple(logits.shape) == (12, 5) and tuple(representation.shape) == (12, 128)
        assert torch.isfinite(logits).all() and torch.isfinite(representation).all()
        assert (experts["tls_handshake"] == 0).all()
        assert (experts["tls_record"][1:] == 0).all()
        layers = model.shared_field_embedder.embedding_layers
        assert layers["tls__handshake__length"][0].num_batches_tracked.item() == 0
        assert layers["tls__record__length"][0].num_batches_tracked.item() == 0
        assert layers["tcp__options__mss_val"][0].num_batches_tracked.item() == 1
        connection = torch.tensor([0, 0, 0, 1, 1, 2, 2, 2, 2, 3, 4, 4], device=device)
        parent = torch.tensor([0, 0, 1, 1, 1], device=device)
        labels = torch.tensor([1, 3], device=device)
        mass = torch.tensor([.5, .5], device=device)
        visits = aggregate_packets(representation, logits, connection, parent, 2)
        loss = _objective(visits, labels, mass)
        loss.backward()
        assert model.experts["tcp_core"].conv1.lin.weight.grad.abs().sum() > 0
        assert model.gating_network[0].weight.grad.abs().sum() > 0
        assert model.shared_field_embedder.embedding_layers["ip__len"][1].weight.grad.abs().sum() > 0
        assert model.experts["ip"].ssl_mask_token.grad.abs().sum() > 0
        assert all(parameter.requires_grad for parameter in model.parameters())
        assert all(torch.isfinite(parameter.grad).all() for parameter in model.parameters()
                   if parameter.grad is not None)

        # Plain hierarchical means, with unequal packet/connection counts.
        manual = torch.stack([.5 * (logits[:3].mean(0) + logits[3:5].mean(0)),
                              (logits[5:9].mean(0) + logits[9] + logits[10:].mean(0)) / 3])
        _close(visits.logits, manual, atol=1e-6, rtol=1e-6)
        model.eval()
        with torch.no_grad():
            expected = model(batch)[0]
        store = io.BytesIO()
        torch.save(model.state_dict(), store)
        store.seek(0)
        model.load_state_dict(torch.load(store, map_location=device, weights_only=True), strict=True)
        with torch.no_grad():
            _close(expected, model(batch)[0], atol=1e-6, rtol=1e-6)
        cases["full"] = {"width": 128, "experts": 5,
            "parameters_synthetic_graph_only": sum(p.numel() for p in model.parameters()),
            "active_zero_one_two": True, "encoder_gradient": True,
            "shared_embedding": True, "checkpoint_replay": True, "explicit_mask_gradient": True}

        mlp = build_model(cfg, vocab, graph, 5, architecture="field_mlp", dropout=.3).eval()
        mlp_batch = canonical_batch(mlp, values, presence)
        changed_edges = {name: value.clone() if hasattr(value, "edge_index") else value
                         for name, value in mlp_batch.items()}
        for name in EXPERT_NAMES:
            changed_edges[name].edge_index = torch.empty((2, 0), dtype=torch.long, device=device)
        with torch.no_grad():
            _close(mlp(mlp_batch)[0], mlp(changed_edges)[0], atol=0, rtol=0)
        cases["field_mlp"] = {"no_edge_dependence": True,
                              "parameters_synthetic_graph_only": sum(p.numel() for p in mlp.parameters())}

        # Same-partition full graph vs exact two-pass visit-level VJP. In
        # particular, this is NOT a different-large-BN-batch equivalence claim.
        reference = build_model(cfg, vocab, graph, 5, dropout=.3).train()
        replay = copy.deepcopy(reference).train()
        initial_buffers = _buffers(replay)
        initial_rng = _capture_rng()
        ref_repr, ref_logits = _partition_forward(reference, values, presence, mask)
        ref_visits = aggregate_packets(ref_repr, ref_logits, connection, parent, 2)
        ref_loss = _objective(ref_visits, labels, mass)
        ref_loss.backward()
        _restore_rng(initial_rng)
        with torch.no_grad():
            first_repr, first_logits = _partition_forward(replay, values, presence, mask)
            first_visits = aggregate_packets(first_repr, first_logits, connection, parent, 2)
        _close(first_visits.logits, ref_visits.logits)
        leaf_repr = first_visits.representation.detach().requires_grad_()
        leaf_logits = first_visits.logits.detach().requires_grad_()
        leaf_visits = first_visits._replace(representation=leaf_repr, logits=leaf_logits)
        leaf_loss = _objective(leaf_visits, labels, mass)
        d_repr, d_logits = torch.autograd.grad(leaf_loss, (leaf_repr, leaf_logits))
        coefficients, _, _ = packet_visit_weights(connection, parent, 2)
        packet_parent = parent[connection]
        _restore_buffers(replay, initial_buffers)
        _restore_rng(initial_rng)
        for start, stop in ((0, 6), (6, 12)):
            output = replay(_batch_slice(replay, values, presence, mask, start, stop),
                            return_packet_repr=True)
            weight = coefficients[start:stop, None]
            members = packet_parent[start:stop]
            torch.autograd.backward((output[2], output[0]),
                                    (d_repr[members] * weight, d_logits[members] * weight))
        _close(leaf_loss, ref_loss)
        maximum_gradient_error = 0.
        for (name, first), (other_name, second) in zip(reference.named_parameters(), replay.named_parameters()):
            assert name == other_name and (first.grad is None) == (second.grad is None)
            if first.grad is not None:
                _close(first.grad, second.grad)
                maximum_gradient_error = max(maximum_gradient_error,
                    float((first.grad - second.grad).abs().max().item()))
        for name, first in reference.named_buffers():
            second = dict(replay.named_buffers())[name]
            if first.is_floating_point():
                _close(first, second)
            else:
                assert torch.equal(first, second)
        for current in (reference, replay):
            torch.optim.SGD(current.parameters(), lr=.001).step()
        for name, value in reference.state_dict().items():
            _close(value, replay.state_dict()[name])
        cases["same_partition_two_pass"] = {"loss": float(ref_loss.item()),
            "maximum_absolute_gradient_error": maximum_gradient_error,
            "visit_ce_not_chunk_ce": True, "BN_and_RNG_replayed": True,
            "optimizer_step": True}

    # B1 loss replay and all-same-URL/no-negative finite edge case.
    from eval.proxytracer_baseline.network import contrastive_loss as old_contrastive

    q = torch.randn(6, 64, device=device, requires_grad=True)
    k = torch.randn(6, 64, device=device, requires_grad=True)
    codes = torch.tensor([0, 0, 1, 1, 2, 2], device=device)
    equal_mass = torch.full((6,), 1. / 6., device=device)
    actual = contrastive_loss(q, k, codes, equal_mass)
    old = old_contrastive(q[None], k[None], codes[None], equal_mass[None]).squeeze()
    _close(actual, old, atol=1e-6, rtol=1e-6)
    zero = contrastive_loss(q, k, torch.zeros_like(codes), equal_mass)
    zero.backward()
    assert zero.abs() < 1e-6 and torch.isfinite(q.grad).all()
    donor = torch.tensor([1, 0, 3, 2, 5, 4], device=device)
    _close(contrastive_loss(q, k, codes, equal_mass, donor=donor),
           contrastive_loss(q, k[donor], codes, equal_mass), atol=0, rtol=0)
    transport = LatentTransport().to(device)
    hq, hk = torch.randn(6, 128, device=device), torch.randn(6, 128, device=device)
    qq, kk = transport(hq, hk)
    contrastive_loss(qq, kk, codes, equal_mass).backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in transport.parameters())
    cases["losses"] = {"B1_contrastive_replay": True, "no_negative_finite": True,
                       "Group_post_encoding_donor": True, "transport_gradients": True}
    torch.cuda.synchronize()
    return {"status": "passed", "scope": "synthetic CUDA engineering only; no traffic or classifier fit",
            "cases": cases, "seconds": time.perf_counter() - started,
            "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
            "peak_reserved_bytes": torch.cuda.max_memory_reserved(),
            "runtime": {"pandas": pandas.__version__, "pyarrow": pyarrow.__version__,
                        "torch": torch.__version__, "CUDA": torch.version.cuda,
                        "gpu": torch.cuda.get_device_name(0)}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_synthetic()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
