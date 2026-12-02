"""Full128 pressure-shape CUDA measurements, not traffic/model evaluation.

Uses the registered 29-field embedding widths and full protocol graphs, with
explicitly synthetic values/vocabularies. Timing cannot substitute for a real
logical visit batch, four-view SSL, I/O, selection, or full-run budget estimate.
"""
from __future__ import annotations

import argparse
import gc
import json
from pathlib import Path
import time

import pandas
import pyarrow
import torch
import yaml

from . import common as c
from .contract import ENUMS
from .field_codec import embedding_config
from .full_model import EXPERT_NAMES, build_model, canonical_batch
from .graphs import build_graphs


def synthetic_inputs(folder, rows=2048, *, device="cuda:0"):
    """Exact registered graph/config; no empirical train/test statistics."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    config = embedding_config()
    vocab = {}
    values = {}
    for field, definition in config.items():
        if definition["type"] == "categorical":
            categories = list(ENUMS[field]) if field in ENUMS else [0, 1, 2, 3]
            vocab[field] = {"__OOV__": 0, **{str(value): index + 1
                                          for index, value in enumerate(categories)}}
            values[field] = torch.randint(0, len(categories) + 1, (rows,), device=device)
        else:
            values[field] = torch.randn(rows, 1, device=device)
    config_path, vocab_path = folder / "fields.yaml", folder / "vocab.yaml"
    config_path.write_text(yaml.safe_dump({"field_embedding_config": config}), encoding="utf-8")
    vocab_path.write_text(yaml.safe_dump(vocab), encoding="utf-8")
    index = torch.arange(rows, device=device)
    presence = torch.ones(rows, len(EXPERT_NAMES), device=device)
    presence[:, EXPERT_NAMES.index("tcp_options")] = (index % 4 == 0).float()
    presence[:, EXPERT_NAMES.index("tls_record")] = (index % 4 != 1).float()
    presence[:, EXPERT_NAMES.index("tls_handshake")] = (index % 16 == 0).float()
    return config_path, vocab_path, build_graphs(), values, presence


def benchmark(config_path, vocab_path, graph_info, field_values, presence, *,
              batch_sizes=(512, 1024, 2048), classes=5, warmup=2, measured=5,
              guard=lambda: None):
    """Prepacked single-model forward/backward; no optimizer steps."""
    if not torch.cuda.is_available():
        raise RuntimeError("PTT-Full benchmark requires CUDA")
    c.require(int(warmup) >= 1 and int(measured) >= 1, "positive benchmark repeats")
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    model = build_model(config_path, vocab_path, graph_info, classes).train()
    graph_counts = {name: dict(nodes=len(info["all_nodes"]), edges=int(info["edge_index"].shape[1]),
                              physical_fields=len(info.get("real_nodes", [])))
                    for name, info in graph_info.items()}
    cases = []
    for rows in batch_sizes:
        guard()
        c.require(0 < rows <= presence.shape[0], "benchmark source shape")
        case_started = time.perf_counter()
        batch = None
        try:
            batch = canonical_batch(model, {field: value[:rows] for field, value in field_values.items()},
                                    presence[:rows])
            packing_seconds = time.perf_counter() - case_started

            def step():
                model.zero_grad(set_to_none=True)
                logits, _, representation = model(batch, return_packet_repr=True)
                # Shape-only scalar exercises classifier AND encoder gradients.
                objective = logits.square().mean() + .001 * representation.square().mean()
                objective.backward()
                return objective

            for _ in range(int(warmup)):
                guard()
                step()
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            free, total = torch.cuda.mem_get_info()
            events = []
            host_started = time.perf_counter()
            for _ in range(int(measured)):
                guard()
                start, end = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                start.record()
                objective = step()
                end.record()
                events.append((start, end))
            torch.cuda.synchronize()
            host_seconds = time.perf_counter() - host_started
            milliseconds = [start.elapsed_time(end) for start, end in events]
            c.require(torch.isfinite(objective).all(), "finite pressure objective")
            c.require(all(torch.isfinite(parameter.grad).all() for parameter in model.parameters()
                          if parameter.grad is not None), "finite pressure gradients")
            cases.append(dict(rows=int(rows), status="passed", warmup=int(warmup), measured=int(measured),
                packing_seconds=packing_seconds, cuda_step_milliseconds=milliseconds,
                cuda_step_milliseconds_mean=sum(milliseconds) / len(milliseconds),
                host_measured_seconds=host_seconds,
                valid_packets_per_second=rows * measured / host_seconds,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                free_device_bytes_before_measurement=int(free), total_device_bytes=int(total),
                active_rows_by_expert={name: int(presence[:rows, index].sum().item())
                                      for index, name in enumerate(EXPERT_NAMES)},
                activity_seconds=time.perf_counter() - case_started))
        except torch.cuda.OutOfMemoryError as error:
            cases.append(dict(rows=int(rows), status="capacity_oom", error=str(error),
                              activity_seconds=time.perf_counter() - case_started))
        finally:
            model.zero_grad(set_to_none=True)
            del batch
            gc.collect()
            torch.cuda.empty_cache()
    return dict(status="passed" if all(case["status"] == "passed" for case in cases) else "partial_capacity",
        scope="synthetic registered-29-field/graph CUDA pressure only; not real-batch or business acceptance",
        parameter_count=sum(parameter.numel() for parameter in model.parameters()),
        hidden_dim=128, heads=4, graphs=graph_counts, cases=cases,
        optimizer_updates=0, seconds=time.perf_counter() - started,
        runtime=dict(pandas=pandas.__version__, pyarrow=pyarrow.__version__, torch=torch.__version__,
                     cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=c.OUT / "engineering/cuda-real-graph.json")
    args = parser.parse_args()
    clock = c.Clock()
    clock.guard()
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    inputs = synthetic_inputs(c.OUT / "engineering/synthetic-registered-graph")
    result = benchmark(*inputs, guard=clock.guard)
    result["vocabulary_scope"] = "public protocol enums plus four synthetic values for open categories; not fitted train-post vocabulary"
    result["experiment_activity_seconds"] = clock.activity()
    c.put(args.output, result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
