"""Synthetic input-v2 single/dual/four-stream CUDA concurrency acceptance.

No traffic is read, no optimizer update is made. Same host enqueue order and
replayed RNG/BN are checked against serial execution before measuring pressure
throughput. GPU utilization is sampled from nvidia-smi, never inferred from
wall time or memory allocation.
"""
from __future__ import annotations

import gc
import json
import shutil
import subprocess
import threading
import time

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
import yaml

from . import common as c
from .cuda_benchmark import synthetic_inputs
from .full_model import EXPERT_NAMES, build_model, canonical_batch


class GpuMonitor:
    def __init__(self):
        self.stop = threading.Event()
        self.samples = []
        self.errors = []
        self.executable = shutil.which("nvidia-smi")

    def _sample(self):
        if not self.executable:
            self.errors.append("nvidia-smi executable not found")
            return
        while not self.stop.is_set():
            try:
                result = subprocess.run([self.executable, "--id=0",
                    "--query-gpu=timestamp,utilization.gpu,memory.used,memory.total,power.draw",
                    "--format=csv,noheader,nounits"], text=True, capture_output=True,
                    timeout=3, check=True)
                for line in result.stdout.strip().splitlines():
                    parts = [part.strip() for part in line.split(",")]
                    self.samples.append(dict(timestamp=parts[0],
                        utilization_percent=float(parts[1]), memory_used_MiB=float(parts[2]),
                        memory_total_MiB=float(parts[3]), power_W=float(parts[4])))
            except Exception as error:
                self.errors.append(f"{type(error).__name__}: {error}")
            self.stop.wait(.2)

    def __enter__(self):
        self.thread = threading.Thread(target=self._sample, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.thread.join(4)

    def report(self):
        return dict(source="nvidia-smi GPU0 sampled during measured pressure only",
            samples=self.samples, errors=self.errors,
            mean_utilization_percent=(sum(row["utilization_percent"] for row in self.samples) / len(self.samples)
                                      if self.samples else None),
            maximum_utilization_percent=(max(row["utilization_percent"] for row in self.samples)
                                         if self.samples else None))


def _buffers(model):
    return {name: value.clone() for name, value in model.named_buffers()}


def _restore_buffers(model, values):
    with torch.no_grad():
        for name, value in model.named_buffers():
            value.copy_(values[name])


def _step(model, batch):
    model.zero_grad(set_to_none=True)
    logits, _, representation = model(batch, return_packet_repr=True)
    objective = logits.square().mean() + .001 * representation.square().mean()
    objective.backward()
    return logits.detach(), objective.detach()


def check_serial_parallel(models, batches, streams):
    initial_buffers = [_buffers(model) for model in models]
    rng = torch.get_rng_state(), torch.cuda.get_rng_state()
    references = []
    for model, batch in zip(models, batches):
        logits, loss = _step(model, batch)
        references.append((logits.clone(), loss.clone(), {
            name: None if parameter.grad is None else parameter.grad.clone()
            for name, parameter in model.named_parameters()}, _buffers(model)))
    for model, state in zip(models, initial_buffers):
        _restore_buffers(model, state)
    torch.set_rng_state(rng[0])
    torch.cuda.set_rng_state(rng[1])
    for stream in streams:
        stream.wait_stream(torch.cuda.current_stream())
    parallel = []
    for model, batch, stream in zip(models, batches, streams):
        with torch.cuda.stream(stream):
            parallel.append(_step(model, batch))
    torch.cuda.synchronize()
    gradient_error, logit_error = 0., 0.
    for model, result, (logits, loss, gradients, buffers) in zip(models, parallel, references):
        torch.testing.assert_close(result[0], logits, atol=1e-4, rtol=1e-4)
        torch.testing.assert_close(result[1], loss, atol=1e-4, rtol=1e-4)
        logit_error = max(logit_error, float((result[0] - logits).abs().max().item()))
        for name, parameter in model.named_parameters():
            c.require((parameter.grad is None) == (gradients[name] is None), "parallel gradient path")
            if parameter.grad is not None:
                torch.testing.assert_close(parameter.grad, gradients[name], atol=1e-4, rtol=1e-4)
                gradient_error = max(gradient_error,
                    float((parameter.grad - gradients[name]).abs().max().item()))
        for name, value in model.named_buffers():
            if value.is_floating_point():
                torch.testing.assert_close(value, buffers[name], atol=1e-4, rtol=1e-4)
            else:
                c.require(torch.equal(value, buffers[name]), "parallel integer BN/graph state")
    return dict(status="passed", same_host_enqueue_order=True,
                maximum_absolute_logit_error=logit_error,
                maximum_absolute_gradient_error=gradient_error, BN_and_RNG_replayed=True)


def run(rows=2048, measured_seconds=6., *, clock=None):
    clock = c.Clock() if clock is None else clock
    clock.guard()
    c.require(torch.cuda.is_available(), "CUDA required; no CPU model fallback")
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    folder = c.OUT / "engineering/synthetic-concurrency-v2"
    config, vocabulary, graph, values, presence = synthetic_inputs(folder, rows)
    vocab = yaml.safe_load(vocabulary.read_text(encoding="utf-8"))
    c.require("17" in vocab["ip.proto"], "input-v2 public protocol vocabulary")
    udp = torch.arange(rows, device="cuda:0") % 3 == 0
    values["ip.proto"].fill_(vocab["ip.proto"]["6"])
    values["ip.proto"][udp] = vocab["ip.proto"]["17"]
    presence[udp] = 0
    presence[udp, EXPERT_NAMES.index("ip")] = 1
    for field in values:
        if not field.startswith("ip."):
            values[field][udp] = 0
    cases = []
    for count in (1, 2, 4):
        clock.guard()
        models, batches, streams = [], [], []
        try:
            for index in range(count):
                torch.manual_seed(2026111200 + index)
                torch.cuda.manual_seed_all(2026111200 + index)
                model = build_model(config, vocabulary, graph, 5).train()
                models.append(model)
                batches.append(canonical_batch(model, values, presence))
                streams.append(torch.cuda.Stream())
            acceptance = check_serial_parallel(models, batches, streams)
            for stream in streams:
                stream.wait_stream(torch.cuda.current_stream())
            for _ in range(2):
                for model, batch, stream in zip(models, batches, streams):
                    with torch.cuda.stream(stream):
                        _step(model, batch)
                torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            iterations, cuda_events = 0, []
            with GpuMonitor() as monitor:
                wall_started = time.perf_counter()
                while iterations < 5 or time.perf_counter() - wall_started < measured_seconds:
                    clock.guard()
                    for model, batch, stream in zip(models, batches, streams):
                        with torch.cuda.stream(stream):
                            start, end = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                            start.record()
                            _step(model, batch)
                            end.record()
                            cuda_events.append((start, end))
                    torch.cuda.synchronize()
                    iterations += 1
                wall_seconds = time.perf_counter() - wall_started
            milliseconds = [start.elapsed_time(end) for start, end in cuda_events]
            cases.append(dict(status="passed", independent_models=count, streams=count,
                packets_per_model_step=rows, iterations_per_model=iterations,
                host_measured_seconds=wall_seconds,
                aggregate_packets_per_second=count * rows * iterations / wall_seconds,
                per_model_packets_per_second=rows * iterations / wall_seconds,
                mean_CUDA_model_step_ms=sum(milliseconds) / len(milliseconds),
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                serial_parallel_acceptance=acceptance, gpu_monitor=monitor.report()))
        except torch.cuda.OutOfMemoryError as error:
            cases.append(dict(status="capacity_oom", independent_models=count, error=str(error)))
        finally:
            for model in models:
                model.zero_grad(set_to_none=True)
            del models, batches, streams
            gc.collect()
            torch.cuda.empty_cache()
    return dict(status="passed" if all(row["status"] == "passed" for row in cases) else "partial_capacity",
        scope="synthetic v2 mixed TCP/UDP 29-field Full128 engineering pressure; not real-visit/full-training acceptance",
        cases=cases, optimizer_updates=0, no_actual_query_or_traffic_read=True,
        seconds=time.perf_counter() - started, cumulative_activity_seconds=clock.activity(),
        gpu=torch.cuda.get_device_name(0))


if __name__ == "__main__":
    result = run()
    c.put(c.OUT / "engineering/concurrency-v2.json", result)
    print(json.dumps({"status": result["status"], "seconds": result["seconds"],
        "cases": [{key: value for key, value in row.items() if key != "gpu_monitor"}
                  | {"gpu_mean_utilization": row.get("gpu_monitor", {}).get("mean_utilization_percent")}
                  for row in result["cases"]]}, ensure_ascii=False))
