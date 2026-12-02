"""Independent hash-bound endpoint readback for engineering/production use.

No capture, kernel, query or fitted model is executed. Tensor payloads are
loaded weights-only on CPU after their independently supplied receipt hashes
are checked. An engineering completion never becomes a production endpoint.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
from time import perf_counter

import pandas  # noqa: F401 -- native import order
import pyarrow  # noqa: F401
import torch

from . import common as c
from .pipeline import RECIPES, SSL_ARMS, _checked
from .schedules import ARMS


CONTEXT_KEYS = frozenset(("scope_id", "inner_repeat", "arm", "train_ids", "recipe", "seed",
    "phase_a_epochs", "phase_b_epochs", "step_limits", "engineering_override", "microbatch",
    "execution", "schema_sha256", "source_sha256", "raw_cache_refs", "codec_sha256", "graph_sha256"))


def _require(ok, why):
    if not bool(ok):
        raise ValueError("PTT endpoint readback: " + why)


def _canonical(value):
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def _is_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _validate_context(context):
    _require(isinstance(context, dict) and set(context) == CONTEXT_KEYS,
             "complete recorded identity context; historical missing provenance cannot be recreated")
    _require(context["arm"] in ARMS and context["recipe"] in RECIPES, "registered arm and recipe")
    _require(isinstance(context["scope_id"], str) and context["scope_id"]
             and (context["inner_repeat"] is None or type(context["inner_repeat"]) is int), "scope and inner role")
    _require(type(context["seed"]) is int and type(context["microbatch"]) is int and context["microbatch"] > 0,
             "seed and packet partition")
    _require(context["execution"] in ("retain", "two_pass") and type(context["engineering_override"]) is bool,
             "explicit backend and engineering qualification")
    ids = context["train_ids"]
    _require(isinstance(ids, list) and ids and len(ids) == len(set(ids))
             and all(isinstance(value, str) and value for value in ids), "ordered unique training identities")
    _require(all(_is_hash(context[key]) for key in CONTEXT_KEYS if key.endswith("_sha256")), "bound numerical provenance")
    _require(type(context["phase_a_epochs"]) is int and
             ((context["arm"] in SSL_ARMS and context["phase_a_epochs"] > 0) or
              (context["arm"] not in SSL_ARMS and context["phase_a_epochs"] == 0)),
             "positive SSL Stage A count, or zero for supervised-only arms")
    points = context["phase_b_epochs"]
    _require(isinstance(points, list) and points and all(type(value) is int and value > 0 for value in points)
             and points == sorted(set(points)), "ordered Stage B snapshot epochs")
    _require(isinstance(context["step_limits"], dict) and set(context["step_limits"]) <= {"A", "B"}
             and all(type(value) is int and value > 0 for value in context["step_limits"].values()), "finite step limits")
    _require(isinstance(context["raw_cache_refs"], dict) and context["raw_cache_refs"], "authenticated raw-cache side receipts")


def _tensor_schema(payload, guard):
    groups = {name: payload[name] for name in ("model", "encoder", "transport") if name in payload}
    _require(groups, "tensor payload has a registered state group")
    schema, elements = {}, 0
    for group, state in groups.items():
        _require(isinstance(state, dict) and state, "nonempty tensor state")
        schema[group] = {}
        for name, value in state.items():
            guard()
            _require(isinstance(name, str) and torch.is_tensor(value) and value.device.type == "cpu",
                     "weights-only CPU tensor state")
            _require(not value.is_floating_point() or torch.isfinite(value).all(), "finite stored tensor")
            schema[group][name] = dict(shape=list(value.shape), dtype=str(value.dtype))
            elements += value.numel()
    digest = c.digest(schema)
    if "tensor_schema_sha256" in payload:
        _require(payload["tensor_schema_sha256"] == digest, "independent tensor schema replay")
    return schema, digest, elements


def verify_endpoint(completion_ref, expected_context, purpose="engineering", equivalence_ref=None,
                    guard=lambda: None, *, closeout_ref=None):
    """Authenticate one completed fit without inferring identity from files.

    ``completion_ref`` must originate in a sealed handoff, not a fresh scan.
    ``expected_context`` is independently assembled by the restoring caller.
    An optional SOURCE-ONLY engineering equivalence receipt must bind both
    complete contexts and this exact completion. It cannot invent missing old
    source provenance, change data/loss/partition, or qualify production use.
    """
    started = perf_counter()
    _require(purpose in ("engineering", "production"), "explicit readback purpose")
    guard()
    path = _checked(completion_ref, guard)
    _require(path.name == "complete.json", "canonical fit completion file")
    complete = c.read(path, expected=completion_ref["sha256"])
    _require(complete.get("passed") is True, "fit completion accepted")
    expected_context = _canonical(expected_context)
    saved_context = complete.get("identity_context")
    _validate_context(expected_context)
    _validate_context(saved_context)
    identity = c.digest(saved_context)
    _require(complete.get("identity_sha256") == identity, "recorded complete identity digest")
    source_ref = complete.get("source_manifest")
    source = c.read(_checked(source_ref, guard), expected=source_ref["sha256"])
    semantic = source.get("semantic")
    _require(source.get("passed") is True and source.get("frozen_before_training") is True
             and isinstance(semantic, dict) and semantic.get("upstream_revision") == c.REVISION
             and source.get("source_sha256") == c.digest(semantic) == saved_context["source_sha256"],
             "original training source was frozen and semantically authenticated")
    semantic_files = semantic.get("files")
    pairs = source.get("files")
    _require(isinstance(semantic_files, list) and semantic_files and isinstance(pairs, list)
             and len({row["path"] for row in semantic_files}) == len(semantic_files), "source file roster")
    expected_files = {row["path"]: row["sha256"] for row in semantic_files}
    archived_files = {}
    for pair in pairs:
        live, archived = pair.get("live"), pair.get("archived")
        _require(isinstance(live, dict) and set(live) == {"path", "sha256"}
                 and live["path"] in expected_files and expected_files[live["path"]] == live["sha256"]
                 and live["path"] not in archived_files, "original-source/archive pairing")
        _checked(archived, guard)
        _require(archived["sha256"] == live["sha256"], "archived executed source bytes unchanged")
        archived_files[live["path"]] = archived["sha256"]
    _require(archived_files == expected_files, "complete original source archive")
    identity_ref = complete.get("identity_record")
    record = c.read(_checked(identity_ref, guard), expected=identity_ref["sha256"])
    _require(record.get("identity_context") == saved_context and record.get("identity_sha256") == identity
             and record.get("source_manifest") == source_ref and record.get("locked_before_training") is True,
             "independently sealed identity before optimizer updates")
    equivalent = False
    if saved_context != expected_context:
        _require(equivalence_ref is not None and purpose == "engineering", "exact endpoint identity or explicit engineering equivalence")
        proof_path = _checked(equivalence_ref, guard)
        proof = c.read(proof_path, expected=equivalence_ref["sha256"])
        differences = {key for key in CONTEXT_KEYS if saved_context[key] != expected_context[key]}
        _require(differences == {"source_sha256"}, "equivalence cannot change data, target, schedule or execution")
        _require(proof.get("schema") == "PTT-endpoint-source-equivalence-v1" and proof.get("passed") is True
                 and proof.get("purpose") == "engineering" and proof.get("completion_ref") == completion_ref
                 and proof.get("original_identity_sha256") == identity
                 and proof.get("expected_identity_sha256") == c.digest(expected_context), "bound source equivalence receipt")
        evidence = proof.get("numerical_verification_ref")
        numerical = c.read(_checked(evidence, guard), expected=evidence["sha256"])
        _require(numerical.get("passed") is True and numerical.get("same_model_loss_data_and_gates") is True,
                 "independent unchanged-objective numerical evidence")
        equivalent = True
    else:
        _require(equivalence_ref is None, "no unused compatibility proof")
    for name in ("scope_id", "inner_repeat", "arm", "seed", "recipe", "train_ids", "engineering_override"):
        _require(complete.get(name) == saved_context[name], "completion/context agreement: " + name)
    _require(complete.get("requested_stage_b_epochs") == saved_context["phase_b_epochs"], "snapshot schedule bound")
    for field in ("validation_reads", "outer_test_reads", "validation_pre_reads", "outer_test_pre_reads"):
        _require(complete.get(field) == 0, "training completion did not open held-out values")
    reset = complete.get("head_reset", {})
    _require(reset.get("passed") is True and reset.get("head_name") == "aggregator"
             and reset.get("seed") == saved_context["seed"] + 500000
             and reset.get("all_encoder_parameters_unfrozen") is True
             and reset.get("independent_RNG_restored") is True
             and reset.get("optimizer_must_be_reinitialized") is True,
             "fresh same-coordinate class head and full Stage B unfreezing")
    _require(type(complete.get("production_complete")) is bool, "explicit production qualification")
    engineering = saved_context["engineering_override"]
    stages = complete.get("stages")
    _require(isinstance(stages, list) and stages and
             [stage.get("phase") for stage in stages] == (["A", "B"] if saved_context["arm"] in SSL_ARMS else ["B"]),
             "exact Stage A/B transition roster")
    for stage in stages:
        _require(type(stage.get("completed_steps")) is int and type(stage.get("planned_steps")) is int
                 and 0 <= stage["completed_steps"] <= stage["planned_steps"]
                 and stage.get("complete") == (stage["completed_steps"] == stage["planned_steps"]), "complete stage accounting")
    production = not engineering and all(stage["complete"] for stage in stages)
    _require(complete["production_complete"] == production, "production flag follows schedule and qualification")
    _require(engineering or production, "unqualified partial production fit")
    if purpose == "production":
        allowed = {20, 50, 100} if saved_context["arm"] in SSL_ARMS else {40, 100, 200}
        _require(production and not saved_context["step_limits"]
                 and set(saved_context["phase_b_epochs"]) <= allowed
                 and (saved_context["arm"] not in SSL_ARMS or saved_context["phase_a_epochs"] == 100),
                 "engineering/partial endpoints are forbidden in production")
    # Raw refs are metadata/hash checks; no capture or selected numeric table is decoded.
    for reference in saved_context["raw_cache_refs"].values():
        _checked(reference, guard)
    codec_path = _checked(complete["codec"], guard)
    codec = c.read(codec_path, expected=complete["codec"]["sha256"])
    _require(c.digest(codec) == saved_context["codec_sha256"], "exact saved preprocessing coordinates")
    _checked(complete["model_config"], guard)
    _checked(complete["vocabulary"], guard)
    snapshots = complete.get("snapshots")
    _require(isinstance(snapshots, dict) and snapshots, "post-only model snapshots exist")
    classes = complete.get("classes")
    _require(isinstance(classes, list) and len(classes) in (5, 30) and len(classes) == len(set(classes)), "closed class coordinates")
    tensor_readbacks = []
    assets = [("snapshot", key, reference) for key, reference in snapshots.items()]
    pretraining = complete.get("pretraining_asset")
    _require((pretraining is not None) == (saved_context["arm"] in SSL_ARMS), "pretraining asset only for SSL arms")
    if pretraining is not None:
        assets.append(("pretraining", "pretraining", pretraining))
    for kind, key, reference in assets:
        guard()
        tensor_path = _checked(reference, guard)
        _require(tensor_path.is_relative_to(path.parent), "endpoint tensors remain in bound fit namespace")
        payload = torch.load(c.fs(tensor_path), map_location="cpu", weights_only=True)
        _require(payload.get("identity_context") == saved_context and payload.get("identity_sha256") == identity,
                 "tensor belongs to the exact recorded fit identity")
        _require(payload.get("engineering_override") is engineering and payload.get("seed") == saved_context["seed"],
                 "tensor execution purpose and seed")
        schema, schema_hash, elements = _tensor_schema(payload, guard)
        if kind == "snapshot":
            _require(payload.get("schema") == "PTT-post-only-snapshot-v1" and payload.get("arm") == saved_context["arm"]
                     and payload.get("classes") == classes and payload.get("pure_post_inference") is True
                     and payload.get("contains_pre_values") is False and payload.get("contains_transport") is False
                     and set(schema) == {"model"}, "post-only snapshot interface")
            state = payload["model"]
            _require(not any(name.startswith(("transport.", "projector.", "residual.")) for name in state), "no training-only transport in inference state")
            _require("aggregator.4.weight" in state and "aggregator.4.bias" in state
                     and tuple(state["aggregator.4.weight"].shape) == (len(classes), 256)
                     and tuple(state["aggregator.4.bias"].shape) == (len(classes),), "Full class-head output shape")
            _require(type(payload.get("partial_epoch")) is bool and (engineering or not payload["partial_epoch"]), "partial epoch qualification")
        else:
            _require(payload.get("schema") == "PTT-training-asset-v1" and set(schema) == {"encoder", "transport"}
                     and payload.get("train_ids") == saved_context["train_ids"] and payload.get("recipe") == saved_context["recipe"], "pretraining source contract")
            _require(not any(name.startswith("aggregator.") for name in payload["encoder"]), "pretraining excludes task head")
            _require(payload.get("reusable_for_production") is (production and payload.get("stage", {}).get("complete") is True),
                     "engineering pretraining cannot become production initialization")
        tensor_readbacks.append(dict(kind=kind, key=key, artifact=reference, tensor_schema_sha256=schema_hash,
                                     state_groups=list(schema), tensor_elements=elements))
    closeout_authenticated = False
    if closeout_ref is not None:
        closeout_path = _checked(closeout_ref, guard)
        _require(closeout_path == path.parent / "closeout.json", "canonical external closeout record")
        closing = c.read(closeout_path, expected=closeout_ref["sha256"])
        _require(closing.get("passed") is True and closing.get("complete") == completion_ref
                 and closing.get("identity_sha256") == identity
                 and closing.get("source_checked_after_training") is True
                 and closing.get("complete_seconds_excludes_its_own_write") is True,
                 "external closeout binds exact fit/source and completion write")
        duration = closing.get("total_seconds_at_closeout_record")
        completion_seconds = closing.get("completion_write_and_readback_seconds")
        _require(isinstance(duration, (int, float)) and math.isfinite(duration)
                 and isinstance(completion_seconds, (int, float)) and math.isfinite(completion_seconds)
                 and duration >= float(complete.get("seconds", 0))
                 and 0 <= completion_seconds <= duration,
                 "finite complete lifecycle timing includes final seal")
        _require(closing.get("tensor_readbacks") == complete.get("tensor_readbacks"),
                 "same independently replayed tensor closeout ledger")
        closeout_authenticated = True
    if purpose == "production":
        _require(closeout_authenticated, "production requires authenticated closeout, not file discovery")
    guard()
    return dict(passed=True, purpose=purpose, completion_ref=completion_ref, identity_sha256=identity,
        expected_identity_sha256=c.digest(expected_context), source_equivalence_used=equivalent,
        production_eligible=purpose == "production" and production,
        engineering_only=engineering, tensor_readbacks=tensor_readbacks,
        raw_cache_metadata_receipts=len(saved_context["raw_cache_refs"]),
        archived_source_files=len(archived_files), identity_record=identity_ref, source_manifest=source_ref,
        closeout_authenticated=closeout_authenticated, closeout_ref=closeout_ref,
        captures_read=0, training_runs=0, CUDA_computation=False, seconds=perf_counter() - started)
