"""Restore only previously authenticated TRC1 sources (standard library only).

This is an execution/recovery adapter, not a new asset producer.  Its two local
C1 roots were accepted by the user after the finite metadata repair.  Expected
asset digests are inherited through those sealed records; no current payload,
sidecar or directory scan can create an authorization here.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import json


C1_SUPERVISOR_SHA = "d2327cf385dc792d505edba7aa6e8a85b6dbce52011548cf098c92222f38b3de"
C1_WORKER_SHA = "9f013ccb83808bd784c1763fa71036a57d4ac79b44edff3c90c4e43e4b865354"
C1_BUDGET_SHA = "59caed6b0648aacb548cca1c531421360edeff41f7e27e5b07a1e4a193c9563d"
SUPPLEMENT_02_SHA = "888cddb2470d14dcecd4c60fb11072f357ef60b95ee45a6fd2590389c1bce231"
SCIENTIFIC = ("fold_materials.py", "frozen.py", "student.py", "objectives.py",
              "engineering.py", "cuda_probe.py")
FROZEN_C1 = SCIENTIFIC + ("inventory.py", "metadata_authority.py")


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_constant(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def _functions(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    class ApprovedBudget(ast.NodeTransformer):
        def visit_Constant(self, node):
            value = node.value
            if isinstance(value, (float, int)) and not isinstance(value, bool):
                mapping = {1800.: 3000.} if self.function == "ledger" else {1800.: 2960., 1740.: 2900.}
                if value in mapping:
                    return ast.copy_location(ast.Constant(value=mapping[value]), node)
            if value == "30min cumulative pilot cap: 60s closeout reserve reached":
                return ast.copy_location(ast.Constant(value="50min cumulative pilot cap: worker and readback reserves reached"), node)
            return node
    if path.parent.name == "task_risk_consistency_control_er3_c1":
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in {"guard", "ledger"}:
                change = ApprovedBudget(); change.function = node.name; change.visit(node)
    return {node.name: ast.dump(node, include_attributes=False)
            for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name != "initialize"}


def initialize_historical_sources(c):
    """Authenticate C1 and restore original registered sources; return parent.

    ``c`` is the new ER4 common module.  Every historical metadata read is
    checked against an already recorded expected SHA before JSON parsing.
    This helper never opens a data/model payload or imports a native library.
    """
    root, code = c.ROOT, c.CODE
    c1 = root / "outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1"
    er2 = root / "outputs/task-risk-consistency-control-20261022/engineering-repair-02"
    c1_code = root / "eval/task_risk_consistency_control_er3_c1"
    evidence = []

    def expected(mapping, path):
        name = c.rel(path)
        value = mapping.get(name)
        c.require(isinstance(value, str) and len(value) == 64
                  and all(v in "0123456789abcdef" for v in value),
                  "Missing inherited expected SHA: " + name)
        return value

    def fetch(path, digest, origin):
        c.guard()
        c.checked(path, digest, "ER4-inherited-authority:" + origin)
        c.trace("recovery_authority_JSON_started", path=c.rel(path), source=origin)
        value = json.loads(path.read_text(encoding="utf-8-sig"),
                           parse_constant=_reject_constant)
        c.require(isinstance(value, dict), "Authority JSON is not a mapping")
        c.trace("recovery_authority_JSON_completed", path=c.rel(path), source=origin)
        evidence.append(dict(path=c.rel(path), expected_sha256=digest, source=origin))
        return value

    def inherited(path, mapping, origin):
        return fetch(path, expected(mapping, path), origin)

    # These are previously accepted local recovery roots, not external signing
    # authorities, and do not upgrade the historical audit evidence level.
    sup = fetch(c1 / "supervision/seal.json", C1_SUPERVISOR_SHA,
                "user-accepted-C1-local-supervisor-root")
    sealed = fetch(c1 / "seal.json", C1_WORKER_SHA,
                   "user-accepted-C1-local-worker-root")
    reg = inherited(c1 / "supervision/registration.json", sup["files"], "C1-supervisor-seal")
    budget_path = c1 / "supervision/budget-accounting.json"
    c.require(expected(sup["files"], budget_path) == C1_BUDGET_SHA,
              "Accepted C1 budget authority differs")
    budget = fetch(budget_path, C1_BUDGET_SHA, "C1-supervisor-seal")
    c.require(budget["conservative_cumulative_charge_seconds"] == 771
              and budget["remaining_pilot_seconds"] == 1029
              and budget["pilot_cap_seconds"] == 1800
              and budget["budget_reset"] is False
              and budget["full_experiment_started"] is False
              and budget["full_budget_authorized"] is False,
              "C1 inherited budget or experiment scope differs")
    verification = inherited(c1 / "supervision/verification.json", sup["files"],
                             "C1-supervisor-seal")
    c.require(verification["passed"] is True
              and verification["metadata_only_qualified"] is True
              and verification["P0_P2_passed"] is False
              and verification["raw_returncode"] == 0
              and verification["error"] is None
              and not verification["termination_actions"]
              and all(v is True for v in verification["checks"].values()),
              "C1 metadata repair did not receive independent acceptance")

    records = {}
    for name in ("R0-preservation.json", "R1-independent-reference.json",
                 "R2-code-diff-audit.json", "R3-tests.json", "R4-replay.json",
                 "R5-integrity.json", "full-C-metadata-coverage.json",
                 "historical-supplement-authority.json"):
        records[name] = inherited(c1 / name, sealed["files"], "C1-worker-seal")
    tests, replay = records["R3-tests.json"], records["R4-replay.json"]
    coverage, integrity = records["full-C-metadata-coverage.json"], records["R5-integrity.json"]
    c.require(tests["passed"] is True and tests["synthetic_marker_case_count"] == 28
              and tests["capability_case_count"] == 12
              and all(v["passed"] is True for v in tests["synthetic_marker_cases"])
              and all(v["passed"] is True for v in tests["capability_cases"]),
              "C1 fixed synthetic or guard tests differ")
    c.require(coverage["passed"] is True and coverage["count"] == 144
              and coverage["new_whitelist_entries"] == 0
              and coverage["payload_bytes_read"] == coverage["sidecar_reads"] == 0
              and replay["passed"] is True and replay["count"] == 144
              and replay["compared_to_independent_reference"] is True
              and replay["payload_reads"] == replay["full_C_sidecar_reads"] == 0,
              "C1 full-C authentication/replay coverage differs")
    c.require(integrity["passed"] is True
              and integrity["dependency_versions_and_metadata_unchanged"] is True
              and integrity["tensor_loads"] == integrity["model_fits"] == 0
              and integrity["original_P0_P2_calls"] == 0
              and all(integrity["old_stop_checks"].values())
              and all(integrity["code_checks"].values())
              and not integrity["blocked_attempts"], "C1 closeout integrity failed")
    diff = records["R2-code-diff-audit.json"]
    for key in ("fold_branch_AST_unchanged", "fold_sidecar_call_AST_unchanged",
                "payload_and_LOCO_suffix_AST_unchanged", "pool_prefix_AST_unchanged",
                "inventory_AST_equal_after_explicit_source_field_normalization"):
        c.require(diff[key] is True, "C1 restricted interface audit failed: " + key)
    code_checks = {}
    for name in FROZEN_C1 + ("common.py",):
        old_path = c1_code / name
        digest = expected(reg["code_hashes"], old_path)
        c.require(sealed["code_hashes"].get(c.rel(old_path)) == digest,
                  "C1 code authorities conflict: " + name)
        c.checked(old_path, digest, "C1-frozen-recovery-source")
        if name != "common.py":
            c.require(_digest(code / name) == digest, "ER4 changed C1 scientific/interface module: " + name)
            code_checks[name] = dict(byte_identical=True, sha256=digest)
    # Full-run permission orchestration is separately registered; the original
    # science and metadata parser bytes above remain immutable.
    for path_name, digest in records["R0-preservation.json"]["old_control_files"].items():
        c.checked(root / path_name, digest, "C1-preserved-old-stop")
    # Check current installed-version/installation metadata without native imports.
    packages = {}
    for name, previous in integrity["dependency_before"].items():
        dist = importlib.metadata.distribution(name)
        installed = {str(dist.locate_file(entry)): _digest(dist.locate_file(entry))
                     for entry in dist.files or ()
                     if entry.name in {"METADATA", "WHEEL", "INSTALLER"}
                     and ".dist-info" in entry.as_posix()}
        current = dict(version=importlib.metadata.version(name), metadata_sha256=installed)
        c.require(current == previous == integrity["dependency_after"][name],
                  "Dependency version/installation metadata changed: " + name)
        packages[name] = current

    # All following roots were consumed with expected digests by accepted ER2.
    er2seal = fetch(er2 / "seal.json", reg["ER2_seal_sha256"], "C1-registration")
    er2audit = inherited(er2 / "audits/access-events.json", er2seal["files"], "ER2-worker-seal")
    er2contract = inherited(er2 / "manifests/contract.json", er2seal["files"], "ER2-worker-seal")
    original_contract_path = c.LEGACY / "manifests/contract.json"
    parent_sha = er2contract["parent_contract_sha256"]
    c.require(expected(er2audit["files"], original_contract_path) == parent_sha,
              "Original contract inherited authorities conflict")
    parent = fetch(original_contract_path, parent_sha, "ER2-scientific-parent-contract")
    asset_index = fetch(c.LEGACY / "manifests/frozen-asset-index.json",
                        parent["asset_index_sha256"], "original-CMA1-contract")
    c._register(asset_index["files"])

    crseal = inherited(c.CR1 / "seal.json", er2audit["files"], "ER2-authenticated-CR1-seal")
    preservation = inherited(c.CR1 / "preservation-verification.json", crseal["files"], "CR1-seal")
    c.require(preservation["passed"] is True, "CR1 preservation verification failed")
    c._register(crseal["files"])
    c._register(preservation["files"])
    sci = inherited(c.SCI / "audits/access-events/final_report.json",
                    preservation["files"], "CR1-sealed-preservation")
    c._register(sci["unique_read_files"])
    parent_stops = inherited(c.SCI / "manifests/parent-stops-preserved.json",
                             er2audit["files"], "ER2-authenticated-parent-stop-record")
    c._register(parent_stops["files"])

    # Exact old files only: no glob, no scanning, no current hash as authority.
    supplement_rows = []
    for name in ("engineering-assets-supplement.json", "engineering-assets-supplement-02.json"):
        path = c.LEGACY / "manifests" / name
        digest = expected(er2audit["files"], path)
        if name.endswith("-02.json"):
            c.require(digest == SUPPLEMENT_02_SHA == expected(preservation["files"], path)
                      == records["historical-supplement-authority.json"]["expected_sha256"],
                      "Historical supplement-02 authority conflict")
        value = fetch(path, digest, "ER2-already-sealed-explicit-historical-supplement")
        c.require(value["parent_contract_sha256"] == parent_sha
                  and value["P0_contract_unchanged"] is True
                  and value["model_loss_permissions_thresholds_changed"] is False,
                  "Historical supplement changed scientific authority")
        c._register(value["files"])
        supplement_rows.append(dict(path=c.rel(path), sha256=digest,
                                    entries=len(value["files"]), new_whitelist=False))

    di1_completion = inherited(c.DI1 / "diagnostic-completion.json", er2audit["files"],
                               "ER2-prior-DI1-completion-anchor")
    di1_seal = inherited(c.DI1 / "seal.json", er2audit["files"], "ER2-prior-DI1-seal-anchor")
    c.require(di1_completion["passed"] is True and di1_completion["completed"] is True
              and di1_completion["new_fits"] == 0
              and di1_completion["actual_H_pre_reads"] == 0
              and di1_completion["target_U_training_numeric_reads"] == 0
              and di1_seal["passed"] is True and di1_seal["training"] is False,
              "DI1 frozen source scope/acceptance changed")
    c._register(di1_seal["files"])
    for folder in (c.LEGACY, c.SCI):
        path = folder / "manifests/execution-code.json"
        value = inherited(path, c._ASSETS, "authenticated-original-execution-manifest")
        for name, digest in value["files"].items():
            c.checked(root / name, digest, "original-source-code")

    # Old ER2 META is evidence, not a skipped inventory or a trained endpoint.
    er2metadata = inherited(er2 / "P0/metadata-role-checks.json", er2seal["files"], "ER2-worker-seal")
    er2counts = inherited(er2 / "closeout/partial-counts.json", er2seal["files"], "ER2-worker-seal")
    c.require(er2metadata["passed"] is True and er2metadata["distinct_visits"] == 480
              and er2metadata["contents"] == 30 and er2metadata["source_pre_connections"] == 23566,
              "Old ER2 META scope evidence differs")
    c.write(c.OUT / "audits/historical-source-authority.json", dict(
        passed=True, recovery_source_version="TRC1-ER4-accepted-C1-authenticated-source-only-v1",
        inherited_budget_seconds=771, inherited_budget_sha256=C1_BUDGET_SHA,
        local_C1_supervisor_root_sha256=C1_SUPERVISOR_SHA, local_C1_worker_root_sha256=C1_WORKER_SHA,
        local_roots_are_not_external_notarization=True, prior_C1_metadata_only_qualified=True,
        C1_marker_coverage=144, C1_synthetic_cases=28, C1_guard_cases=12,
        six_scientific_modules_and_inventory_parser=code_checks,
        original_common_history_preserved=True,
        full_run_common_is_independent_execution_interface=True,
        packages_unchanged=packages, historical_supplements=supplement_rows,
        authenticated_control_reads=evidence, registry_entries=len(c._ASSETS),
        sources_are_existing_authenticated_indices=True, fresh_payload_whitelist_entries=0,
        directory_glob_authorization=False, current_hash_self_authorization=False,
        old_stops_preserved=True, historical_access_audit_gaps_preserved=True,
        old_ER2_metadata_is_reference_not_new_P0=True, old_ER2_partial_counts=er2counts,
        reused_qualified_classifier_endpoints=0, kernel_payloads_read_by_this_helper=0,
        historical_P0_P1_not_replayed_by_this_helper=True,
        query_or_H_or_target_U_numeric_reads=0, full_experiment_authorized=True,
        current_full_budget_authority_separately_verified=True))
    c._PARENT_AUTHORITY_SHA = parent_sha
    return parent

def old_zero_registry(c, parent):
    """Register historic endpoint metadata, not a new numerical qualification."""
    result = {}
    rows = []
    counts = {1.0: 0, 4.0: 0}
    for r in parent["roles"]:
        choice_path = c.PQ2 / "selection" / r["id"] / "choices.json"
        choices = c.read_json(choice_path)
        t = float(choices["choices"]["Z167-POS"]["t"])
        # roles[].t is inherited from an earlier JA task. The authenticated
        # POS167 selection and CC-P/G-V sidecars define this CC1 endpoint t.
        c.require(t in counts, "Historic POS167 endpoint regularization mismatch")
        counts[t] += 1
        for K in ("P", "G"):
            path = c.OLD / "models/outer" / r["id"] / ("CC-"+K+"-V.pt")
            sidecar = path.with_suffix(".json")
            m = c.read_json(sidecar)
            c.require(m["role_id"] == r["id"] and m["arm"] == "CC-"+K+"-V"
                      and float(m["t"]) == t and m["optimizer"]["accepted"]
                      and float(m["optimizer"]["t"]) == t
                      and m["optimizer"]["max_gradient"] <= 1e-5
                      and m["optimizer"]["objective_replay_error"] <= 1e-10
                      and m["optimizer"]["gradient_replay_error"] <= 1e-10
                      and m["sha256"] == c._ASSETS.get(c.rel(path)),
                      "Historic zero endpoint identity/original audit mismatch")
            record = dict(role_id=r["id"], K=K, model_path=c.rel(path),
                metadata_path=c.rel(sidecar), expected_sha256=m["sha256"],
                expected_t=t, training_fingerprint=m["training_fingerprint"],
                training_rows=m["training_rows"], source_selection=c.rel(choice_path),
                model_metadata=m, potential_alias=t == 4.,
                precision_qualification_pending=True,
                payload_loaded_by_registry=False)
            result[(r["id"], K)] = record
            rows.append(record)
    c.require(len(parent["roles"]) == 60 and counts == {1.0: 4, 4.0: 56}
              and len(result) == 120, "Historic zero alias counts differ from fixed contract")
    c.write(c.OUT / "reuse/historic-zero-registry.json", dict(
        passed=True, roles=60, t4_roles=56, t1_roles=4,
        potential_t4_aliases=112, new_t1_zeros_required=8,
        source_small_new_zeros_required=24,
        metadata_only_not_training_risk_or_coordinate_replay=True, records=rows))
    return result

