"""Input-v2 TCP/UDP CUDA engineering acceptance with synthetic raw fields.

UDP records contain IP fields ONLY. Missing TCP/TLS values may be represented
by encoded zeros, but natural expert presence must remain false. This file does
not parse captures, read traffic/query data, or perform business model fitting.
The optimizer steps check deterministic synthetic Stage A/B execution only.
"""
from __future__ import annotations

import argparse
import copy
import io
import json
import time

import pandas  # noqa: F401 -- preserve native import order
import pyarrow  # noqa: F401
import torch
from torch import nn

from . import common as c
from .aggregation import aggregate_packets
from .contract import ENUMS, EXPERT_FIELDS, FIELDS
from .field_codec import fit, transform, write_model_files
from .full_model import EXPERT_NAMES, LatentTransport, build_model, canonical_batch
from .graphs import build_graphs
from .losses import contrastive_loss, weighted_ce
from .ssl_views import make_ssl_masks


def _records():
    rows = []
    for i in range(16):
        udp = i >= 8
        values = {"ip.version": 4, "ip.hdr_len": 20, "ip.len": 64 + 19 * i,
                  "ip.flags": 2, "ip.frag_offset": 0, "ip.proto": 17 if udp else 6}
        if not udp:
            values.update({"tcp.len": 24 + 17 * i, "tcp.hdr_len": 20,
                           "tcp.flags": 24, "tcp.window_size_value": 32768 + i,
                           "tcp.urgent_pointer": 0})
            if i % 2 == 0:
                values.update({"tcp.options.mss_val": 1460, "tcp.options.wscale.shift": 7,
                               "tcp.options.sack_perm": 1,
                               "tls.record.content_type": 23, "tls.record.version": 0x303,
                               "tls.record.length": 23 + 17 * i})
            if i < 2:
                values.update({"tls.handshake.type": 1, "tls.handshake.length": 129 + i,
                    "tls.handshake.version": 0x303, "tls.handshake.session_id_length": 32,
                    "tls.handshake.cipher_suites_length": 4, "tls.handshake.ciphersuite": 0x1301,
                    "tls.handshake.comp_methods_length": 1, "tls.handshake.comp_method": 0,
                    "tls.handshake.extensions_length": 32, "tls.handshake.extension.type": 10,
                    "tls.handshake.sig_hash_alg_len": 4, "tls.handshake.sig_hash_alg": 0x403})
        rows.append({"values": values})
    return rows


def _rng():
    return torch.get_rng_state(), torch.cuda.get_rng_state()


def _set_rng(state):
    torch.set_rng_state(state[0])
    torch.cuda.set_rng_state(state[1])


def _same_state(left, right):
    for name, value in left.state_dict().items():
        other = right.state_dict()[name]
        if value.is_floating_point():
            torch.testing.assert_close(value, other, atol=1e-4, rtol=1e-4)
        else:
            c.require(torch.equal(value, other), "integer state replay")


def run_synthetic(output_path=None):
    clock = c.Clock()
    clock.guard()
    started = time.perf_counter()
    c.require(torch.cuda.is_available(), "input-v2 model acceptance requires CUDA")
    c.require(17 in ENUMS["ip.proto"], "v2 fixed protocol enum must include UDP 17")
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    torch.cuda.reset_peak_memory_stats()
    rows = _records()
    udp_rows = rows[8:]
    c.require(all(set(row["values"]) <= set(EXPERT_FIELDS["ip"]) for row in udp_rows),
              "synthetic UDP raw records have no fabricated TCP/TLS values")
    packages = {"synthetic-train-post": {"records": rows}}
    codec = fit(packages, ["synthetic-train-post"])
    output = c.ROOT / "outputs/proxytracer-ptt-full/run-01/input-v2/engineering"
    config_path, vocab_path = write_model_files(codec, output / "synthetic-udp-model-fixture")
    graph = build_graphs()
    model = build_model(config_path, vocab_path, graph, 5)
    shapes = {name: tuple(value.shape) for name, value in model.state_dict().items()}
    cases = []
    for name, records in (("mixed_tcp_udp", rows), ("all_udp_8", udp_rows),
                          ("all_udp_2", udp_rows[:2]), ("all_udp_singleton", udp_rows[:1])):
        clock.guard()
        model.train().zero_grad(set_to_none=True)
        values, presence, observed = transform(records, codec)
        udp_indices = [i for i, row in enumerate(records) if row["values"]["ip.proto"] == 17]
        udp_tensor = torch.tensor(udp_indices, dtype=torch.long, device="cuda:0")
        non_ip = [j for j, expert in enumerate(EXPERT_NAMES) if expert != "ip"]
        c.require(presence[udp_tensor, EXPERT_NAMES.index("ip")].eq(1).all()
                  and presence[udp_tensor][:, non_ip].eq(0).all(), "UDP activates IP expert only")
        non_ip_fields = [j for j, field in enumerate(FIELDS) if not field.startswith("ip.")]
        c.require(not observed[udp_tensor][:, non_ip_fields].any(), "no natural UDP TCP/TLS observations")
        before = {key: value.clone() for key, value in model.named_buffers()}
        logits, _, representation, experts = model(canonical_batch(model, values, presence),
            return_packet_repr=True, return_expert_embeddings=True)
        c.require(logits.shape == (len(records), 5) and representation.shape == (len(records), 128),
                  "five-class/128-wide outputs")
        for expert in EXPERT_NAMES:
            if expert != "ip":
                c.require(experts[expert][udp_tensor].eq(0).all(), "UDP inactive expert output zero")
        labels = torch.arange(len(records), device="cuda:0") % 5
        mass = torch.full((len(records),), 1. / len(records), device="cuda:0")
        loss = weighted_ce(logits, labels, mass)
        loss.backward()
        c.require(torch.isfinite(loss).all() and all(torch.isfinite(parameter.grad).all()
            for parameter in model.parameters() if parameter.grad is not None), "finite UDP forward/backward")
        c.require(model.experts["ip"].conv1.lin.weight.grad is not None
                  and model.experts["ip"].conv1.lin.weight.grad.abs().sum() > 0,
                  "IP encoder is trainable for UDP")
        c.require(set(model.experts) == set(EXPERT_NAMES)
                  and shapes == {key: tuple(value.shape) for key, value in model.state_dict().items()},
                  "same five-expert parameter shapes across v2 input patterns")
        if name.startswith("all_udp"):
            for key, value in model.named_buffers():
                # Only IP numeric BN may update, and singleton IP does not.
                if "embedding_layers.ip__" not in key or len(records) == 1:
                    c.require(torch.equal(value, before[key]), "inactive/singleton BN buffers unchanged")
            for expert in EXPERT_NAMES:
                if expert != "ip":
                    c.require(all(parameter.grad is None for parameter in model.experts[expert].parameters()
                        if not any(parameter is shared for shared in model.shared_field_embedder.parameters())),
                        "no inactive expert backbone gradients")
        cases.append(dict(case=name, rows=len(records), raw_udp_rows=len(udp_indices),
            active_rows_by_expert={expert: int(presence[:, j].sum().item())
                                  for j, expert in enumerate(EXPERT_NAMES)},
            status="passed", loss=float(loss.item()), parameter_shapes_unchanged_within_v2=True))

    # Positive fill of absent encoded fields must NOT manufacture presence.
    values, presence, _ = transform(udp_rows, codec)
    changed = {name: value.clone() for name, value in values.items()}
    for field, value in changed.items():
        if not field.startswith("ip."):
            value.fill_(1)
    model.eval()
    with torch.no_grad():
        expected = model(canonical_batch(model, values, presence))[0]
        contaminated = model(canonical_batch(model, changed, presence))[0]
    # CUDA scatter reductions need not be bitwise repeatable. Retain the
    # registered FP32 gate; inactive expert embeddings above are EXACT zeros.
    absent_fill_logit_error = float((expected - contaminated).abs().max().item())
    torch.testing.assert_close(expected, contaminated, atol=1e-4, rtol=1e-4)

    # Stage A/B test uses synthetic mixed data and deterministic optimizer
    # replay; it makes no business/accuracy or real traffic acceptance claim.
    values, presence, observed = transform(rows, codec)
    connection = torch.arange(16, device="cuda:0") // 4
    to_visit = torch.arange(4, device="cuda:0")
    url = torch.tensor([0, 0, 1, 1], device="cuda:0")
    mass = torch.full((4,), .25, device="cuda:0")
    # Independent regression: WITHOUT freezing the class head, a loss that
    # consumes only pooled representation must not create class-head grads.
    # This directly checks the aggregation API, not the Stage A freeze policy.
    unblocked = copy.deepcopy(model).train()
    unblocked.zero_grad(set_to_none=True)
    probe_logits, _, probe_repr = unblocked(canonical_batch(unblocked, values, presence),
                                            return_packet_repr=True)
    probe = aggregate_packets(probe_repr, probe_logits, connection, to_visit, 4)
    probe.representation.square().mean().backward()
    c.require(all(parameter.requires_grad for parameter in unblocked.aggregator.parameters())
              and all(parameter.grad is None for parameter in unblocked.aggregator.parameters()),
              "repr-only aggregate leaves unfrozen unused classifier gradient absent")
    c.require(unblocked.experts["ip"].conv1.lin.weight.grad is not None,
              "repr-only aggregate retains encoder gradient")
    del probe, probe_repr, probe_logits, unblocked
    first, second = copy.deepcopy(model).train(), copy.deepcopy(model).train()
    first.zero_grad(set_to_none=True)
    second.zero_grad(set_to_none=True)
    transport_a = LatentTransport().cuda()
    transport_b = copy.deepcopy(transport_a)
    initial_rng = _rng()

    def stage_a(current, transport):
        # Explicit training policy independently excludes the unused class
        # head. The unfrozen API regression above also requires absent grads.
        for parameter in current.aggregator.parameters():
            parameter.requires_grad_(False)
        optimizer = torch.optim.AdamW([parameter for parameter in current.parameters()
                                       if parameter.requires_grad] + list(transport.parameters()),
                                     lr=.001, weight_decay=.0001)
        optimizer.zero_grad(set_to_none=True)
        representations = []
        for index in range(4):
            masks = make_ssl_masks(observed, FIELDS, EXPERT_FIELDS, seed=20261112, view_id=index)
            field_mask = {field: masks["field_mask"][:, j] for j, field in enumerate(FIELDS)}
            logits, _, encoded = current(canonical_batch(current, values, presence, ssl_mask=field_mask),
                                          return_packet_repr=True)
            representations.append(aggregate_packets(encoded, logits, connection, to_visit, 4).representation)
        q1, k1 = transport(representations[0], representations[1])
        q2, k2 = transport(representations[2], representations[3])
        loss = .5 * (contrastive_loss(q1, k1, url, mass) + contrastive_loss(q2, k2, url, mass))
        loss.backward()
        c.require(current.experts["ip"].conv1.lin.weight.grad.abs().sum() > 0, "Stage A IP encoder gradients")
        c.require(current.aggregator[-1].weight.grad is None, "SSL does not fit class head")
        optimizer.step()
        return loss.detach()

    a_loss = stage_a(first, transport_a)
    _set_rng(initial_rng)
    a_replay = stage_a(second, transport_b)
    torch.testing.assert_close(a_loss, a_replay, atol=1e-4, rtol=1e-4)
    _same_state(first, second)
    _same_state(transport_a, transport_b)
    # Both models receive an identical reset class head before post-only CE.
    for current in (first, second):
        for parameter in current.parameters():
            parameter.requires_grad_(True)
        torch.manual_seed(20261113)
        torch.cuda.manual_seed_all(20261113)
        for module in current.aggregator.modules():
            if isinstance(module, (nn.Linear, nn.LayerNorm)):
                module.reset_parameters()
    b_rng = _rng()

    def stage_b(current):
        current.train()
        optimizer = torch.optim.AdamW(current.parameters(), lr=.0005, weight_decay=.0001)
        optimizer.zero_grad(set_to_none=True)
        logits, _, encoded = current(canonical_batch(current, values, presence), return_packet_repr=True)
        visit = aggregate_packets(encoded, logits, connection, to_visit, 4)
        loss = weighted_ce(visit.logits, torch.tensor([0, 0, 1, 1], device="cuda:0"), mass)
        loss.backward()
        c.require(current.experts["ip"].conv1.lin.weight.grad.abs().sum() > 0
                  and current.aggregator[-1].weight.grad.abs().sum() > 0,
                  "Stage B encoder and full class head train together")
        optimizer.step()
        return loss.detach()

    b_loss = stage_b(first)
    _set_rng(b_rng)
    b_replay = stage_b(second)
    torch.testing.assert_close(b_loss, b_replay, atol=1e-4, rtol=1e-4)
    _same_state(first, second)
    first.eval()
    expected = first(canonical_batch(first, values, presence))[0].detach()
    buffer = io.BytesIO()
    torch.save(first.state_dict(), buffer)
    buffer.seek(0)
    second.load_state_dict(torch.load(buffer, weights_only=True, map_location="cuda:0"), strict=True)
    second.eval()
    with torch.no_grad():
        replay = second(canonical_batch(second, values, presence))[0]
    torch.testing.assert_close(expected, replay, atol=1e-6, rtol=1e-6)

    # The nongraph control must retain the same UDP sparse-mask policy.
    mlp = build_model(config_path, vocab_path, graph, 5, architecture="field_mlp").train()
    udp_values, udp_presence, _ = transform(udp_rows[:2], codec)
    mlp_logits, _, mlp_experts = mlp(canonical_batch(mlp, udp_values, udp_presence), return_expert_embeddings=True)
    weighted_ce(mlp_logits, torch.tensor([0, 1], device="cuda:0"), torch.tensor([.5, .5], device="cuda:0")).backward()
    for expert in EXPERT_NAMES:
        if expert != "ip":
            c.require(mlp_experts[expert].eq(0).all(), "FieldMLP UDP inactive experts zero")
    torch.cuda.synchronize()
    clock.guard()
    result = dict(status="passed", scope="synthetic input-v2 CUDA schema/Stage-A-B replay only; no traffic or business fit",
        cases=cases, same_five_expert_architecture=True, UDP_raw_only_IP=True,
        absent_encoded_fill_does_not_activate_experts=True, zero_udp_headers_fabricated=True,
        absent_fill_logit_max_absolute_error=absent_fill_logit_error,
        stage_a_four_views_replay=True, stage_a_loss=float(a_loss.item()),
        unused_unfrozen_class_head_has_no_SSL_gradient=True,
        stage_b_full_finetuning_replay=True, stage_b_loss=float(b_loss.item()),
        checkpoint_replay=True, field_mlp_udp_mask=True,
        parameter_count_with_synthetic_train_post_vocab=sum(parameter.numel() for parameter in model.parameters()),
        v1_checkpoint_shape_compatibility_claimed=False,
        vocabulary_note="v2 ip.proto includes UDP17; one extra public vocabulary row versus original v1",
        seconds=time.perf_counter() - started, cumulative_activity_seconds=clock.activity(),
        peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),
        peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved())
    c.put(output / "udp-model-test.json" if output_path is None else output_path, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    print(json.dumps(run_synthetic(args.output), ensure_ascii=False))
