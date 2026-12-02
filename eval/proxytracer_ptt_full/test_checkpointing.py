"""Same-partition two-pass VJP acceptance on the registered 29-field graph.

No training data is read. The diagnostic scalar includes visit CE and a tiny
synthetic representation term to check both gradient paths; that term is NOT
part of the scientific training objective.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import time

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import common as c
from .aggregation import aggregate_packets, packet_visit_weights
from .cuda_benchmark import synthetic_inputs
from .full_model import build_model, canonical_batch
from .losses import weighted_ce


def compare_two_pass(model, field_values, presence, ssl_mask, connection_index,
                     connection_to_visit, labels, mass, partitions):
    """Compare to identical partition/BN execution retaining the full graph."""
    count = presence.shape[0]
    c.require(partitions and partitions[0][0] == 0 and partitions[-1][1] == count,
              "partitions cover packet range")
    c.require(all(a < b for a, b in partitions)
              and all(left[1] == right[0] for left, right in zip(partitions, partitions[1:])),
              "partitions are contiguous and nonoverlapping")
    num_visits = int(labels.numel())
    reference, replay = copy.deepcopy(model).train(), copy.deepcopy(model).train()
    reference.zero_grad(set_to_none=True)
    replay.zero_grad(set_to_none=True)
    initial_buffers = {name: value.clone() for name, value in replay.named_buffers()}
    rng = torch.get_rng_state(), torch.cuda.get_rng_state()

    def reset_rng():
        torch.set_rng_state(rng[0])
        torch.cuda.set_rng_state(rng[1])

    def chunk(current, start, stop):
        batch = canonical_batch(current, {name: value[start:stop] for name, value in field_values.items()},
            presence[start:stop], ssl_mask=None if ssl_mask is None else {
                name: value[start:stop] for name, value in ssl_mask.items()})
        logits, _, representation = current(batch, return_packet_repr=True)
        return representation, logits

    def forward(current):
        chunks = [chunk(current, start, stop) for start, stop in partitions]
        return aggregate_packets(torch.cat([row[0] for row in chunks]),
            torch.cat([row[1] for row in chunks]), connection_index, connection_to_visit, num_visits)

    def objective(representation, logits):
        return weighted_ce(logits, labels, mass) + .01 * representation.square().mean()

    exact = forward(reference)
    exact_loss = objective(exact.representation, exact.logits)
    exact_loss.backward()
    reset_rng()
    with torch.no_grad():
        first = forward(replay)
    latent, logits = first.representation.detach().requires_grad_(), first.logits.detach().requires_grad_()
    first_loss = objective(latent, logits)
    d_representation, d_logits = torch.autograd.grad(first_loss, (latent, logits))
    with torch.no_grad():
        for name, value in replay.named_buffers():
            value.copy_(initial_buffers[name])
    reset_rng()
    coefficient, _, _ = packet_visit_weights(connection_index, connection_to_visit, num_visits)
    parents = connection_to_visit[connection_index]
    for start, stop in partitions:
        representation, prediction = chunk(replay, start, stop)
        weight = coefficient[start:stop, None]
        indices = parents[start:stop]
        torch.autograd.backward((representation, prediction),
            (d_representation[indices] * weight, d_logits[indices] * weight))
    torch.testing.assert_close(first_loss, exact_loss, atol=1e-4, rtol=1e-4)
    torch.testing.assert_close(first.logits, exact.logits, atol=1e-4, rtol=1e-4)
    maximum_gradient_error = 0.
    for (name, first_parameter), (second_name, second_parameter) in zip(reference.named_parameters(), replay.named_parameters()):
        c.require(name == second_name, "parameter ordering")
        c.require((first_parameter.grad is None) == (second_parameter.grad is None), "gradient path consistency")
        if first_parameter.grad is not None:
            torch.testing.assert_close(first_parameter.grad, second_parameter.grad, atol=1e-4, rtol=1e-4)
            maximum_gradient_error = max(maximum_gradient_error,
                float((first_parameter.grad - second_parameter.grad).abs().max().item()))
    replay_buffers = dict(replay.named_buffers())
    for name, value in reference.named_buffers():
        if value.is_floating_point():
            torch.testing.assert_close(value, replay_buffers[name], atol=1e-4, rtol=1e-4)
        else:
            c.require(torch.equal(value, replay_buffers[name]), "BN count/graph integer buffers exact")
    for current in (reference, replay):
        torch.optim.SGD(current.parameters(), lr=.001).step()
    for name, value in reference.state_dict().items():
        torch.testing.assert_close(value, replay.state_dict()[name], atol=1e-4, rtol=1e-4)
    return dict(status="passed", partitions=[list(pair) for pair in partitions],
        original_microbatch_partition_preserved=True, independent_large_BN_batch_equivalence_claimed=False,
        maximum_absolute_gradient_error=maximum_gradient_error,
        maximum_logit_error=float((first.logits - exact.logits).abs().max().item()),
        objective=float(exact_loss.item()), BN_buffers_and_RNG_replayed=True,
        gradient_and_optimizer_step=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=c.OUT / "engineering/checkpointing-test.json")
    args = parser.parse_args()
    clock = c.Clock()
    clock.guard()
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    config, vocab, graph, values, presence = synthetic_inputs(c.OUT / "engineering/synthetic-checkpoint-graph", 12)
    model = build_model(config, vocab, graph, 5)
    connection = torch.tensor([0, 0, 0, 1, 1, 2, 2, 2, 2, 3, 4, 4], device="cuda:0")
    parents = torch.tensor([0, 0, 1, 1, 1], device="cuda:0")
    labels, mass = torch.tensor([1, 3], device="cuda:0"), torch.tensor([.5, .5], device="cuda:0")
    mask = {"ip.len": torch.arange(12, device="cuda:0") % 2 == 0}
    result = compare_two_pass(model, values, presence, mask, connection, parents, labels, mass, [(0, 6), (6, 12)])
    result.update(scope="synthetic registered 29-field graph; no real visit/training data", seconds=time.perf_counter() - started,
                  experiment_activity_seconds=clock.activity())
    clock.guard()
    c.put(args.output, result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
