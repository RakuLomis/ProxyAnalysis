"""Finite Q1 post-only CUDA replay and timing; never business initialization.

Only the two predeclared VLESS DOM5 training capabilities are used.  The
existing PTT equations and trainer are called without numerical changes.
"""
from __future__ import annotations

from copy import deepcopy
import gc
import math
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch

import pandas  # noqa: F401 -- native dependency order is intentional
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full import common as c, field_codec, graphs, trainer
from eval.proxytracer_ptt_full.contract import definition
from eval.proxytracer_ptt_full.full_model import build_model
from eval.proxytracer_ptt_full.pipeline import RECIPES, reset_classification_head
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_stage1.splits import weights


SEED = 20261112
SCOPE = "S1-DOM-vless-1"
ATOL = RTOL = 1e-4


class ReplayMismatch(AssertionError):
    """A candidate execution failed the original numerical replay gate."""


def _require(ok, why):
    if not bool(ok):
        raise RuntimeError("PTT Q1 engineering: " + why)


def _tensor_equal(left, right, *, strict=False, path="tensor"):
    if not torch.is_tensor(left) or not torch.is_tensor(right):
        raise ReplayMismatch("tensor schema changed: " + path)
    if left.shape != right.shape or left.dtype != right.dtype:
        raise ReplayMismatch("shape/dtype changed: " + path)
    if strict or not left.is_floating_point():
        if not torch.equal(left, right):
            raise ReplayMismatch("strict value changed: " + path)
        return 0.0
    if not (torch.isfinite(left).all() and torch.isfinite(right).all()):
        raise ReplayMismatch("nonfinite replay value: " + path)
    try:
        torch.testing.assert_close(left, right, atol=ATOL, rtol=RTOL)
    except AssertionError as error:
        raise ReplayMismatch(path + ": " + str(error)) from error
    return float((left-right).abs().max().item()) if left.numel() else 0.0


def _tree_equal(left, right, *, path="state"):
    if torch.is_tensor(left) or torch.is_tensor(right):
        return _tensor_equal(left, right, strict=path.endswith(".step"), path=path)
    if isinstance(left, dict) and isinstance(right, dict):
        if left.keys() != right.keys():
            raise ReplayMismatch("state keys changed: " + path)
        return max((_tree_equal(left[k], right[k], path=f"{path}.{k}") for k in left), default=0.)
    if isinstance(left, (tuple, list)) and isinstance(right, type(left)):
        if len(left) != len(right):
            raise ReplayMismatch("state list changed: " + path)
        return max((_tree_equal(a, b, path=f"{path}.{i}") for i, (a, b) in enumerate(zip(left, right))), default=0.)
    if left != right:
        raise ReplayMismatch("state metadata changed: " + path)
    return 0.0


def _rng():
    return torch.get_rng_state().clone(), torch.cuda.get_rng_state(0).clone()


def _restore_rng(state):
    torch.set_rng_state(state[0])
    torch.cuda.set_rng_state(state[1], 0)


def _cpu(value):
    if torch.is_tensor(value):
        return value.detach().cpu().clone()
    if isinstance(value, dict):
        return {key: _cpu(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_cpu(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_cpu(item) for item in value)
    return value


def _step(model, optimizer, packed, execution, guard):
    return trainer.train_step(model, None, [packed["view"]], packed["connections"], packed["parents"],
        30, packed["url_codes"], packed["ssl_mass"], packed["y"], packed["ce_mass"],
        "Full-SUP", optimizer, microbatch=2048, phase="B", execution=execution,
        donor_index=None, clip_norm=5., guard=guard)


def _optimizer(model):
    recipe = RECIPES[0]
    return torch.optim.AdamW(model.parameters(), lr=recipe["lr_b"], weight_decay=recipe["weight_decay"])


def _build(cfg, vocab, graph):
    torch.manual_seed(SEED)
    model = build_model(cfg, vocab, graph, 5, architecture="full", dropout=.3, device="cuda:0")
    reset_classification_head(model, SEED+500000)
    return model


def _capture_step(model, optimizer, packed, execution, guard):
    """Read gradients around the unmodified clipping call for replay only."""
    captured = {}
    clip = torch.nn.utils.clip_grad_norm_

    def capture(parameters, *args, **kwargs):
        captured.update({name: None if p.grad is None else p.grad.detach().cpu().clone()
                         for name, p in model.named_parameters()})
        return clip(parameters, *args, **kwargs)

    torch.cuda.reset_peak_memory_stats(0)
    with patch.object(torch.nn.utils, "clip_grad_norm_", side_effect=capture):
        result = _step(model, optimizer, packed, execution, guard)
    return dict(loss=result["loss"], outputs=_cpu((result["visit_representations"], result["visit_logits"])),
        before_clip=captured,
        after_clip={name: None if p.grad is None else _cpu(p.grad) for name, p in model.named_parameters()},
        parameters={name: _cpu(p) for name, p in model.named_parameters()},
        buffers={name: _cpu(p) for name, p in model.named_buffers()},
        optimizer=_cpu(optimizer.state_dict()), rng=_cpu(_rng()), audit=result["audit"],
        peak_allocated_bytes=torch.cuda.max_memory_allocated(0),
        peak_reserved_bytes=torch.cuda.max_memory_reserved(0))


def compare_snapshots(retain, replay):
    """Independent full-coverage check, using the existing float/int policy."""
    if not (math.isfinite(retain["loss"]) and math.isfinite(replay["loss"])):
        raise ReplayMismatch("nonfinite replay loss")
    _tensor_equal(torch.tensor(retain["loss"], dtype=torch.float64),
                  torch.tensor(replay["loss"], dtype=torch.float64), path="loss")
    errors = {name: _tree_equal(retain[name], replay[name], path=name)
              for name in ("outputs", "before_clip", "after_clip", "parameters", "buffers", "optimizer")}
    _tree_equal(retain["rng"], replay["rng"], path="rng")
    _tensor_equal(torch.tensor(retain["audit"]["gradient_norm_before_clip"], dtype=torch.float64),
                  torch.tensor(replay["audit"]["gradient_norm_before_clip"], dtype=torch.float64),
                  path="gradient_norm_before_clip")
    return errors


def _parity(cfg, vocab, graph, packed, guard):
    """A retain mismatch/OOM is a candidate failure; source errors escape."""
    model = _build(cfg, vocab, graph)
    base = _cpu(model.state_dict())
    torch.manual_seed(SEED+610000)
    rng = _rng()
    candidate = None
    retain_error = None
    try:
        optimizer = _optimizer(model)
        _restore_rng(rng)
        try:
            candidate = _capture_step(model, optimizer, packed, "retain", guard)
        except torch.cuda.OutOfMemoryError as error:
            retain_error = dict(kind="CUDA_OOM", reason=str(error))
        except RuntimeError as error:
            # Only numerical finite-value rejection inside the candidate may
            # fall back. Access, schema, I/O and budget errors are not hidden.
            if not str(error).startswith("PTT train step: finite"):
                raise
            retain_error = dict(kind="candidate_nonfinite", reason=str(error))
        del optimizer, model
        gc.collect()
        torch.cuda.empty_cache()
        guard()
        model = _build(cfg, vocab, graph)
        model.load_state_dict(base, strict=True)
        optimizer = _optimizer(model)
        _restore_rng(rng)
        reference = _capture_step(model, optimizer, packed, "two_pass", guard)
        # Reference failures deliberately propagate instead of becoming a
        # nominal successful fallback.
        if retain_error is not None:
            return dict(passed=False, retain_candidate=retain_error, two_pass_reference_passed=True,
                        two_pass_peak_allocated_bytes=reference["peak_allocated_bytes"],
                        two_pass_seconds=reference["audit"]["seconds"])
        try:
            errors = compare_snapshots(candidate, reference)
        except ReplayMismatch as error:
            return dict(passed=False, retain_candidate=dict(kind="original_gate_mismatch", reason=str(error)),
                        two_pass_reference_passed=True,
                        retain_peak_allocated_bytes=candidate["peak_allocated_bytes"],
                        two_pass_peak_allocated_bytes=reference["peak_allocated_bytes"],
                        retain_seconds=candidate["audit"]["seconds"], two_pass_seconds=reference["audit"]["seconds"])
        return dict(passed=True, errors=errors, BN_and_RNG_replayed=True, before_and_after_clip_checked=True,
                    optimizer_state_replayed=True, requires_grad_all=True,
                    retain_seconds=candidate["audit"]["seconds"], two_pass_seconds=reference["audit"]["seconds"],
                    retain_peak_allocated_bytes=candidate["peak_allocated_bytes"],
                    two_pass_peak_allocated_bytes=reference["peak_allocated_bytes"])
    finally:
        # Snapshots are CPU only. Engineering model values are never saved as
        # reusable business initialization.
        if "optimizer" in locals(): del optimizer
        if "model" in locals(): del model
        del base, candidate
        gc.collect()
        torch.cuda.empty_cache()


def _fixture(book, inner, clock, home):
    from .reader import QReader
    before = perf_counter()
    reader = QReader(book, SCOPE, inner, "Full-SUP", clock)
    codec = reader.prepare_raw(False)
    cfg, vocab = field_codec.write_model_files(codec, home/"codec-files")
    rows, classes = list(reader.train), list(reader.scope["classes"])
    labels, masses = weights(rows, classes, reader.scope["label"])
    contents = sorted({r["content_id"] for r in rows})
    _, ssl_values = weights(rows, contents, "url")
    codes = {content: i for i, content in enumerate(contents)}
    y = torch.tensor(labels, device="cuda:0", dtype=torch.long)
    mass = torch.tensor(masses, device="cuda:0", dtype=torch.float32)
    ssl_mass = torch.tensor(ssl_values, device="cuda:0", dtype=torch.float32)
    url = torch.tensor([codes[row["content_id"]] for row in rows], device="cuda:0", dtype=torch.long)
    schedule = stage_b_schedule(rows, SEED+410000, epochs=8)[:8]
    packed = []
    for batch in schedule:
        clock.guard()
        idx = batch["indices"]
        view, connections, parents = reader.batch(idx, "post", codec)
        selected = torch.tensor(idx, device="cuda:0", dtype=torch.long)
        packed.append(dict(view=dict(field_values=view["field_values"], presence=view["presence"]),
                           connections=connections, parents=parents,
                           y=y[selected], ce_mass=mass[selected]*batch["mass_multiplier"],
                           url_codes=url[selected], ssl_mass=ssl_mass[selected]*batch["mass_multiplier"]))
    _require(len(packed) == 8 and all(len(batch["indices"]) == 30 for batch in schedule), "fixed eight 30-parent batches")
    manifest = dict(scope_id=SCOPE, inner_repeat=inner, arm="Full-SUP", side="post",
        train_ids=[row["session_id"] for row in rows], training_repetitions=sorted({r["repetition"] for r in rows}),
        codec_sha256=c.digest(codec), codec_files=[c.desc(cfg), c.desc(vocab)],
        ordered_batch_ids=[[rows[i]["session_id"] for i in batch["indices"]] for batch in schedule],
        parent_counts=[30]*8, packet_counts=[len(view["connections"]) for view in packed],
        numerical_test_pre_reads=0, validation_pre_reads=0, post_only=True,
        preparation_seconds=perf_counter()-before)
    ref = c.put(home/"fixture.json", manifest)
    return dict(cfg=cfg, vocab=vocab, graph=graphs.build_graphs(), packed=packed, fixture=ref,
                preparation_seconds=manifest["preparation_seconds"], reader=reader)


def _timing(fixture, execution, guard):
    model = _build(fixture["cfg"], fixture["vocab"], fixture["graph"])
    optimizer = _optimizer(model)
    torch.manual_seed(SEED+610000)
    rows = []
    try:
        for i, packed in enumerate(fixture["packed"]):
            guard()
            start, finish = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
            torch.cuda.synchronize(0)
            torch.cuda.reset_peak_memory_stats(0)
            before = perf_counter()
            start.record()
            result = _step(model, optimizer, packed, execution, guard)
            finish.record()
            finish.synchronize()
            rows.append(dict(index=i, warmup=i < 2, loss=result["loss"], audit=result["audit"],
                host_seconds=perf_counter()-before, cuda_stream_interval_seconds=start.elapsed_time(finish)/1000.,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(0), peak_reserved_bytes=torch.cuda.max_memory_reserved(0),
                packets=int(packed["connections"].numel()), parents=30))
        measured = [row["host_seconds"] for row in rows[2:]]
        return dict(passed=True, execution=execution, warmup_steps=2, measured_steps=6, rows=rows,
                    min_seconds=min(measured), median_seconds=median(measured), max_seconds=max(measured),
                    first_three_median_seconds=median(measured[:3]), last_three_median_seconds=median(measured[3:]),
                    peak_allocated_bytes=max(row["peak_allocated_bytes"] for row in rows),
                    fixed_inputs_prepacked=True, no_business_model_saved=True)
    finally:
        del model, optimizer
        gc.collect()
        torch.cuda.empty_cache()


def _profile(fixture, execution, guard, path):
    model = _build(fixture["cfg"], fixture["vocab"], fixture["graph"])
    optimizer = _optimizer(model)
    torch.manual_seed(SEED+610000)
    before = perf_counter()
    try:
        guard()
        profile = torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU, torch.profiler.ProfilerActivity.CUDA],
                                         record_shapes=False, profile_memory=False, with_stack=False)
        try:
            profile.__enter__()
        except RuntimeError as error:
            # CUPTI/Kineto availability does not determine whether the model
            # equations can run. This trace is optional; CUDA event timings
            # and all numerical gates above remain mandatory.
            return dict(passed=False, optional_trace_unavailable=True, stage="profiler_start", reason=str(error),
                        optimizer_updates=0, seconds=perf_counter()-before)
        try:
            result = _step(model, optimizer, fixture["packed"][0], execution, guard)
        except BaseException:
            try:
                profile.__exit__(None, None, None)
            except BaseException:
                pass
            raise
        try:
            profile.__exit__(None, None, None)
        except RuntimeError as error:
            return dict(passed=False, optional_trace_unavailable=True, stage="profiler_closeout", reason=str(error),
                        optimizer_updates=1, numerical_step_passed=True, seconds=perf_counter()-before)
        guard()
        try:
            profile.export_chrome_trace(str(c.fs(path)))
        except (RuntimeError, OSError) as error:
            return dict(passed=False, optional_trace_unavailable=True, stage="profiler_export", reason=str(error),
                        optimizer_updates=1, numerical_step_passed=True, seconds=perf_counter()-before)
        events = []
        for event in profile.key_averages():
            events.append(dict(name=event.key, count=event.count, self_cpu_microseconds=event.self_cpu_time_total,
                self_device_microseconds=getattr(event, "self_device_time_total", 0.)))
        return dict(passed=True, execution=execution, steps=1, scope="fixed inner2 legal train-post B30",
                    trace=c.desc(path), top_cpu=sorted(events, key=lambda r: -r["self_cpu_microseconds"])[:25],
                    top_device=sorted(events, key=lambda r: -r["self_device_microseconds"])[:25],
                    cuda_trace_events_present=any(item["self_device_microseconds"] > 0 for item in events),
                    optimizer_updates=1, seconds=perf_counter()-before, loss=result["loss"], no_business_model_saved=True)
    finally:
        del model, optimizer
        gc.collect()
        torch.cuda.empty_cache()


def run(book, clock):
    _require(torch.cuda.is_available(), "CUDA required; CPU fallback disabled")
    guard = getattr(clock, "guard_engineering", clock.guard)
    guard()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    home = c.OUT/"engineering"
    _require(not c.fs(home/"complete.json").exists(), "completed engineering requires authenticated reuse, not rerun")
    started = perf_counter()
    paths = sorted(Path(__file__).parent.glob("*.py"))
    paths += sorted((c.ROOT/"eval/proxytracer_ptt_full").glob("*.py"))
    paths += [c.UPSTREAM/name for name in ("models/FieldEmbedding.py", "models/ProtocolTreeGAttention_le.py",
                                         "models/SparseProtocolTreeGAttention.py", "utils/pyg_batch_utils.py")]
    sources = [c.desc(path) for path in paths]
    fixtures, parity, timings = [], [], []
    for inner in (2, None):
        guard()
        name = "inner2" if inner == 2 else "final"
        fixture = _fixture(book, inner, clock, home/name)
        fixtures.append(fixture)
        check = _parity(fixture["cfg"], fixture["vocab"], fixture["graph"], fixture["packed"][0], guard)
        item = dict(bucket=name, fixture=fixture["fixture"], **check)
        parity.append(item)
        c.put(home/name/"parity.json", item)
        clock.seal_events()
        print("Q1", name, "retain parity", check["passed"], flush=True)
    execution = "retain" if all(item["passed"] for item in parity) else "two_pass"
    timing_fallback = None
    for attempt in range(2):
        timings = []
        try:
            for name, fixture in zip(("inner2", "final"), fixtures):
                guard()
                timing = dict(bucket=name, fixture=fixture["fixture"], **_timing(fixture, execution, guard))
                timings.append(timing)
                c.put(home/name/("timing-"+execution+".json"), timing)
                print("Q1", name, execution, "hot median", round(timing["median_seconds"], 3), flush=True)
            break
        except torch.cuda.OutOfMemoryError as error:
            if execution != "retain" or attempt:
                raise
            timing_fallback = dict(kind="retained_timing_OOM", reason=str(error), accepted_timing_buckets=timings,
                                   source_and_numerical_policy_unchanged=True)
            c.put(home/"timing-fallback-stop.json", timing_fallback)
            execution = "two_pass"
            gc.collect()
            torch.cuda.empty_cache()
    for timing in timings:
        c.put(home/timing["bucket"]/"timing.json", timing)
    guard()
    profile = _profile(fixtures[0], execution, guard, home/"inner2-profile.json")
    for source in sources:
        _require(c.file_hash(c.ROOT/source["path"], guard) == source["sha256"], "Q1 source changed during engineering")
    timing_by_layer = {("inner" if item["bucket"] == "inner2" else "final"):
        dict(median_step_seconds=item["median_seconds"], max_step_seconds=item["max_seconds"])
        for item in timings}
    result = dict(passed=True, chosen_execution=execution, timing_by_layer=timing_by_layer,
        numeric_gate=dict(atol=ATOL, rtol=RTOL,
        integer_and_RNG_strict=True), source=sources, parity=parity, timing=timings, profile=profile,
        schema_sha256=c.digest(definition()), timing_fallback=timing_fallback, scope_id=SCOPE, classes=5, microbatch=2048,
        recipe=RECIPES[0], runtime=dict(torch=str(torch.__version__), cuda=torch.version.cuda,
            pandas=pandas.__version__, pyarrow=pyarrow.__version__, gpu=torch.cuda.get_device_name(0)),
        engineering_only=True, production_eligible=False, business_models_saved=0,
        business_scoring=False, pre_reads=0, test_reads=0, seconds=perf_counter()-started)
    reference = c.put(home/"complete.json", result)
    clock.seal_events()
    return dict(result, complete_ref=reference)


def main():
    from .runtime import activate
    clock = activate()
    book = c.read(c.OUT/"p0/inventory.json")
    try:
        result = run(book, clock)
        print(result["chosen_execution"], "Q1 engineering accepted", flush=True)
    except BaseException as error:
        import traceback
        from datetime import datetime
        clock.closing=True
        c.put(c.OUT/'stops'/('engineering-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
              dict(passed=False,reason=str(error),error_type=type(error).__name__,traceback=traceback.format_exc(),
                   activity_seconds=clock.activity(),old_results_preserved=True,business_training_started=False))
        raise
    finally:
        clock.seal_events()


if __name__ == "__main__":
    main()
