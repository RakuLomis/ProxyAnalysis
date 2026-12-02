"""CPU-only synthetic endpoint provenance/engineering handoff acceptance."""
from __future__ import annotations

import argparse
from copy import deepcopy
from io import BytesIO
import json
from time import perf_counter
from uuid import uuid4

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import common as c
from .endpoint import verify_endpoint
from .pipeline import RECIPES


def _reject(call):
    try:
        call()
    except (ValueError, RuntimeError):
        return
    raise AssertionError("unsafe endpoint handoff was accepted")


def _fixture(home, *, engineering=True, identity=True):
    model = {"shared_field_embedder.synthetic.weight": torch.ones(2, 2),
             "aggregator.4.weight": torch.ones(5, 256), "aggregator.4.bias": torch.zeros(5)}
    codec = dict(schema="synthetic-v2", numerical={})
    raw = c.put(home / "raw-cache.json", dict(passed=True, synthetic_metadata=True))
    dummy_hash = c.digest("independently registered synthetic source")
    live = c.put(home / "synthetic-original-source.json", dict(synthetic_source=True))
    archived = c.put(home / "source-snapshot/original.json", dict(synthetic_source=True))
    semantic = dict(upstream_revision=c.REVISION, files=[live], runtime={"scope": "synthetic metadata only"})
    source = c.put(home / "source-manifest.json", dict(passed=True, frozen_before_training=True,
        semantic=semantic, files=[dict(live=live, archived=archived)], source_sha256=c.digest(semantic)))
    context = dict(scope_id="synthetic-S1-DOM-p0-1", inner_repeat=2, arm="Full-SUP", train_ids=["a", "b"],
        recipe=RECIPES[0], seed=20261112, phase_a_epochs=0,
        phase_b_epochs=[1] if engineering else [40], step_limits={"B": 1} if engineering else {},
        engineering_override=engineering, microbatch=1024, execution="two_pass", schema_sha256=dummy_hash,
        source_sha256=c.digest(semantic), raw_cache_refs={"a/post": raw}, codec_sha256=c.digest(codec), graph_sha256=dummy_hash)
    identity_ref = c.put(home / "identity-context.json", dict(identity_context=context,
        identity_sha256=c.digest(context), source_manifest=source, locked_before_training=True))
    codec_ref = c.put(home / "codec.json", codec)
    config = c.put(home / "fields.json", dict(synthetic=True))
    vocab = c.put(home / "vocab.json", dict(synthetic=True))
    payload = dict(schema="PTT-post-only-snapshot-v1", model=model, classes=list("abcde"), arm="Full-SUP",
        seed=context["seed"], epoch=0 if engineering else 40, pure_post_inference=True,
        engineering_override=engineering, partial_epoch=engineering, contains_pre_values=False, contains_transport=False)
    if identity:
        payload.update(identity_context=context, identity_sha256=c.digest(context))
    buffer = BytesIO()
    torch.save(payload, buffer)
    tensor = home / "snapshots/model.pt"
    c.fs(tensor.parent).mkdir(parents=True, exist_ok=True)
    c.fs(tensor).write_bytes(buffer.getvalue())
    complete = dict(passed=True, scope_id=context["scope_id"], inner_repeat=2, arm="Full-SUP", seed=context["seed"],
        recipe=context["recipe"], train_ids=context["train_ids"], requested_stage_b_epochs=context["phase_b_epochs"],
        engineering_override=engineering, production_complete=not engineering,
        stages=[dict(phase="B", completed_steps=1 if engineering else 80, planned_steps=2 if engineering else 80,
                     complete=not engineering)], snapshots={"engineering-partial" if engineering else "40": c.desc(tensor)},
        classes=list("abcde"), pretraining_asset=None, codec=codec_ref, model_config=config, vocabulary=vocab,
        source_manifest=source, identity_record=identity_ref,
        head_reset=dict(passed=True, head_name="aggregator", seed=context["seed"] + 500000,
                        all_encoder_parameters_unfrozen=True, independent_RNG_restored=True,
                        optimizer_must_be_reinitialized=True),
        seconds=1., tensor_readbacks=[],
        validation_reads=0, outer_test_reads=0, validation_pre_reads=0, outer_test_pre_reads=0)
    if identity:
        complete.update(identity_context=context, identity_sha256=c.digest(context))
    reference = c.put(home / "complete.json", complete)
    closeout = c.put(home / "closeout.json", dict(passed=True, complete=reference,
        identity_sha256=c.digest(context), source_checked_after_training=True,
        complete_seconds_excludes_its_own_write=True, completion_write_and_readback_seconds=.25,
        total_seconds_at_closeout_record=1.25, tensor_readbacks=[]))
    return reference, context, closeout


def run():
    started = perf_counter()
    home = c.OUT / "engineering/handoff-synthetic" / uuid4().hex
    reference, context, closeout = _fixture(home / "engineering")
    result = verify_endpoint(reference, context, closeout_ref=closeout)
    assert result["passed"] and result["engineering_only"] and not result["production_eligible"]
    assert result["closeout_authenticated"]
    _reject(lambda: verify_endpoint(reference, context, purpose="production"))
    for field, value in (("source_sha256", c.digest("changed code")), ("microbatch", 2048),
                         ("seed", 11), ("train_ids", ["b", "a"])):
        changed = deepcopy(context)
        changed[field] = value
        _reject(lambda: verify_endpoint(reference, changed))
    old_reference, old_context, _ = _fixture(home / "historical-missing-source", identity=False)
    _reject(lambda: verify_endpoint(old_reference, old_context))
    production_ref, production_context, production_closeout = _fixture(home / "production", engineering=False)
    production = verify_endpoint(production_ref, production_context, purpose="production", closeout_ref=production_closeout)
    assert production["production_eligible"] and not production["engineering_only"]
    _reject(lambda: verify_endpoint(production_ref, production_context, purpose="production"))
    changed = deepcopy(context)
    changed["source_sha256"] = c.digest("interface-only verified new source")
    numerical = c.put(home / "numerical-equivalence.json", dict(passed=True, same_model_loss_data_and_gates=True,
                                                                  scope="synthetic interface test, no real numerical claim"))
    proof = c.put(home / "equivalence.json", dict(schema="PTT-endpoint-source-equivalence-v1", passed=True,
        purpose="engineering", completion_ref=reference, original_identity_sha256=c.digest(context),
        expected_identity_sha256=c.digest(changed), numerical_verification_ref=numerical))
    equivalent = verify_endpoint(reference, changed, equivalence_ref=proof, closeout_ref=closeout)
    assert equivalent["source_equivalence_used"] and not equivalent["production_eligible"]
    _reject(lambda: verify_endpoint(reference, changed, purpose="production", equivalence_ref=proof))
    # Hash mutation is checked before any tensor loader is entered.
    complete = c.read(c.ROOT / reference["path"], reference["sha256"])
    tensor_path = c.ROOT / next(iter(complete["snapshots"].values()))["path"]
    with c.fs(tensor_path).open("ab") as stream:
        stream.write(b"tampered")
    _reject(lambda: verify_endpoint(reference, context))
    result = dict(passed=True, synthetic_only=True, captures_read=0, training_runs=0,
        CUDA_computation=False, independently_verified_engineering=True, engineering_rejected_in_production=True,
        changed_source_or_partition_or_members_rejected=True, historical_missing_provenance_rejected=True,
        bound_source_equivalence_engineering_only=True, changed_artifact_rejected=True,
        external_closeout_authenticated=True, production_without_closeout_rejected=True,
        genuine_production_metadata_control_passed=True, seconds=perf_counter() - started)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run()
    c.put(c.OUT / "engineering/engineering-handoff-test-r1.json" if args.output is None else args.output, result)
    print(json.dumps(result, ensure_ascii=False))
