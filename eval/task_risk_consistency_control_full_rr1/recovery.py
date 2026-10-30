"""Full-RR1 accepted-source recovery and stdlib-only immutable preverification.

Current accepted control snapshots are explicit local recovery roots, not new
raw-data authorization. Payload expected hashes come only from their sealed
parents. --preverify imports no native library and never deserializes tensors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = "outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1"
OLDER = "outputs/task-risk-consistency-control-20261022/engineering-repair-04"
OLD_ER4_SEAL = "444d343a37f8ca1807792e1c710e149775f7ceaf4a889b4da70d97b53dd40bec"
OUT_NAME = "outputs/task-risk-consistency-control-20261022/full-rr1-01"
PINS = {
    PREVIOUS+"/seal.json": "87c24223a8becfd1741d2bf2c7f5ce2e99d18c88ac310d49640b570f1623e687",
    PREVIOUS+"/completion.json": "0fb250c4a8b15477df193b9bb41868ee3fc3241b9d13805028015fc3c7ee6f70",
    PREVIOUS+"/supervision/finalization.json": "ee88edbe999e5f98ef8099be118ca405a819d4e682fb6427262b1f3c0bf09fd8",
    PREVIOUS+"/supervision/journal-and-log-seal.json": "69bd59d1a809dae1f78a2958a17ff5eafc97bfee16ce023d8142dbf40b4550ef",
    PREVIOUS+"/supervision/budget-accounting.json": "5d5d2834ae9c4aa26efc0502ebc0ecd79e939abd3529d7c2c914dab2980696b9",
    PREVIOUS+"/analysis-closeout-01/seal.json": "805fd963b32c20e154509d77bb32821099708befd3412c9a74c8cf37e549d849",
    PREVIOUS+"/analysis-closeout-01/budget-accounting.json": "a9fa5ef0d5cb2a690b9222e5fdbe4da80c3da663600cb35418ae184bad8c55e7",
    PREVIOUS+"/external-readback-01/seal.json": "08d765e1bfacd6645e1bdde330d3c07ee5f80d73c3a311ac742ef87c13dd79f6",
    PREVIOUS+"/external-readback-01/verification.json": "c8576d6119fe487e8672ee2102204eee74076c0a61f9847ca7f7b2b6e01958d9",
    PREVIOUS+"/preverification/seal.json": "d2f02a7b392ec0fd1a5d3980a7f93a23b5faabd678a29d720bdb9cb93d56f109",
}

REPAIR = "outputs/task-risk-consistency-control-20261022/metadata-repair-01"
PINS.update({
    REPAIR+"/seal.json": "c07abf884c3601bd3824909dd5dca5cd69bc787cc74039f6afae21c0c0521396",
    REPAIR+"/parent/seal.json": "4b1892726d6c82d841cdbafdf604035b0730a1b65c3e755f1b86eb8157e0c6cc",
    REPAIR+"/readback/seal.json": "e32e7a241a8aec0bf8e8bb85cd0ea32fd42aa6357be293e6e519842decd785f4",
    REPAIR+"/report-closeout-01/seal.json": "8095ab4cb113e2ad6352e862a6deee4c6c461704e4037cdaebd14b9e772e1d6b",
    REPAIR+"/report-closeout-01/budget-accounting.json": "c5cf7fc3c961e3bf2fa3f0e23b7656fc3697fae3cae25cc591a6ba2775bd1d14",
})
PRIOR_SECONDS = 2906
CODE_NAME = "eval/task_risk_consistency_control_full_rr1"
SCIENTIFIC = ("fold_materials.py", "frozen.py", "student.py", "objectives.py",
              "engineering.py", "cuda_probe.py", "inventory.py", "metadata_authority.py")


def _valid_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _nonfinite(value):
    raise ValueError("Nonfinite JSON constant: "+value)


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_constant=_nonfinite)


class Verification:
    def __init__(self, contract_path, contract_sha, output_root=None):
        self.boot = time.perf_counter()
        self.contract_path = Path(contract_path).resolve()
        self.contract_sha = contract_sha
        self.out = Path(output_root or ROOT/OUT_NAME).resolve()
        self.dest = self.out/"preverification"
        self.files = {}
        self.reads = []
        self.hashed = {}
        self.checks = {}
        self.old_controls = {}
        self.counts = dict(previous_worker_files=0, older_worker_files=0,
                           supervisor_log_proofs=0, sources=0, preserved_controls=0)

    def require(self, value, message):
        if not value:
            raise RuntimeError(message)

    def guard(self):
        self.require(time.perf_counter()-self.boot < 285., "Finite full preverification work allowance reached")
        if "TRC1_BOOT" in os.environ:
            cumulative = PRIOR_SECONDS+time.perf_counter()-float(os.environ["TRC1_BOOT"])
            self.require(cumulative < 45900., "Full cumulative closeout reserve reached")

    def path(self, name):
        self.require(isinstance(name, str) and name and "\\" not in name and
                     not Path(name).is_absolute() and ".." not in Path(name).parts,
                     "Unsafe inherited relative path")
        path = (ROOT/name).resolve()
        self.require(path.is_relative_to(ROOT) and "Datasets" not in path.parts and
                     path.suffix.lower() not in {".pcap", ".pcapng", ".cap"},
                     "Raw/outside path refused by metadata preverification")
        self.require(not path.name.startswith(("H-", "target-U", "U-training", "source-query-")),
                     "H/U/query artifact forbidden during recovery")
        return path

    def name(self, path):
        return Path(path).resolve().relative_to(ROOT).as_posix()

    def register(self, name, expected):
        self.path(name)
        self.require(_valid_sha(expected), "Invalid inherited expected SHA: "+name)
        self.require(name not in self.files or self.files[name] == expected,
                     "Inherited SHA conflict: "+name)
        self.files[name] = expected

    def checked(self, name, expected, *, allowed_old_payload=False):
        self.guard()
        path = self.path(name)
        self.require(_valid_sha(expected), "Unpinned recovery read: "+name)
        # Only TRC1 engineering artifacts may include raw model bytes here.
        if path.suffix.lower() in {".pt", ".npy", ".parquet", ".feather"}:
            self.require(allowed_old_payload and any(path.is_relative_to(ROOT/p)
                         for p in (PREVIOUS, OLDER)), "Older numeric payload read forbidden")
        signature = (path.stat().st_size, path.stat().st_mtime_ns)
        prior = self.hashed.get(name)
        if prior is not None:
            self.require(prior == (expected, signature), "Verified recovery file changed: "+name)
            return
        h = hashlib.sha256()
        with path.open("rb") as stream:
            while True:
                self.guard()
                block = stream.read(1024*1024)
                if not block:
                    break
                h.update(block)
        actual = h.hexdigest()
        self.require(actual == expected and (path.stat().st_size, path.stat().st_mtime_ns) == signature,
                     "Inherited SHA changed: "+name)
        self.hashed[name] = (expected, signature)
        self.reads.append(dict(path=name, expected_sha256=expected, bytes=signature[0],
                               raw_hash_only=True, tensor_deserialized=False))

    def read(self, name, expected=None):
        if expected is None:
            self.require(name in self.files, "No sealed metadata authority: "+name)
            expected = self.files[name]
        self.register(name, expected)
        self.checked(name, expected)
        return _json(self.path(name))

    def seal_files(self, value, counter=None):
        self.require(isinstance(value.get("files"), dict) and value["files"], "Empty old seal")
        for name, expected in value["files"].items():
            self.register(name, expected)
            self.checked(name, expected, allowed_old_payload=True)
            if counter:
                self.counts[counter] += 1

    def write(self, name, value):
        self.dest.mkdir(parents=True, exist_ok=True)
        path = self.dest/name
        self.require(not path.exists() and path.resolve().is_relative_to(self.dest),
                     "Immutable preverification path exists")
        data = (json.dumps(value, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)+"\n").encode()
        temp = path.with_name(path.name+".tmp")
        with temp.open("xb") as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, path)
        return hashlib.sha256(data).hexdigest()

    def execute(self):
        self.require(not self.dest.exists(), "No automatic preverification retry")
        self.require(not any(k in sys.modules for k in ("numpy", "pandas", "pyarrow", "torch")),
                     "Preverification must remain stdlib-only")
        cfg = self.read(self.name(self.contract_path), self.contract_sha)
        self.require(cfg["full_experiment_authorized"] is True and
                     cfg["prior_conservative_charge_seconds"] == PRIOR_SECONDS and
                     cfg["cumulative_activity_cap_seconds"] == 46800 and
                     cfg["conservative_estimate_gate_seconds"] == 37440 and
                     cfg["expected_output_root"] == self.name(self.out), "Full authorization contract differs")
        self.require(all(cfg["old_control_pins"].get(k) == v for k, v in PINS.items()),
                     "Accepted local snapshot pins differ")
        for name, expected in cfg["code_sha256"].items():
            self.require(self.path(name).is_relative_to(ROOT/CODE_NAME)
                         and Path(name).suffix == ".py", "New execution code manifest escaped its scope")
            self.register(name, expected); self.checked(name, expected)
        for name, expected in cfg["plan_sha256"].items():
            self.require(self.path(name).parent == ROOT/"plan" and Path(name).suffix == ".md",
                         "Recovery plan manifest escaped plan scope")
            self.register(name, expected); self.checked(name, expected)
        for name, expected in PINS.items():
            self.read(name, expected)
        self.checks["new_contract_and_fixed_local_recovery_roots"] = True
        # New RR1 roots certify old metadata/sources, not new payload authorities.
        repair_seal = self.read(REPAIR+"/seal.json")
        self.seal_files(repair_seal)
        parent_seal = self.read(REPAIR+"/parent/seal.json")
        self.seal_files(parent_seal)
        readback_seal = self.read(REPAIR+"/readback/seal.json")
        self.seal_files(readback_seal)
        report_seal = self.read(REPAIR+"/report-closeout-01/seal.json")
        self.seal_files(report_seal)
        repair_done = self.read(REPAIR+"/completion.json")
        repair_readback = self.read(REPAIR+"/readback/verification.json")
        self.require(repair_done["passed"] and repair_done["state"] == "metadata_repair_complete"
                     and repair_readback["passed"] and repair_readback["physical_endpoints"] == 496
                     and all(repair_readback["checks"].values())
                     and repair_done["new_fits"] == repair_done["actual_H_pre_reads"] ==
                         repair_done["target_U_training_numeric_reads"] == 0,
                     "Accepted RR1 metadata/source repair was not qualified")
        latest_budget = self.read(REPAIR+"/report-closeout-01/budget-accounting.json")
        self.require(latest_budget["conservative_cumulative_charge_seconds"] == PRIOR_SECONDS
                     and latest_budget["full_cap_seconds"] == 46800
                     and latest_budget["estimate_gate_seconds"] == 37440
                     and latest_budget["budget_reset"] is False,
                     "Latest accepted RR1 cumulative accounting changed")
        preserved = self.read(REPAIR+"/audits/preservation.json")
        for name, expected in preserved["old_control_files"].items():
            self.register(name, expected); self.checked(name, expected)
            self.old_controls[name] = expected
        snapshot = self.read(REPAIR+"/audits/verified-source-snapshot.json")
        self.require(snapshot["passed"] and snapshot["source_modules"] == 22
                     and snapshot["helper_executed_from_snapshot"]
                     and not snapshot["disk_reimport_of_endpoint_helper"],
                     "Accepted source snapshot semantics differ")
        for name, record in snapshot["files"].items():
            self.require(self.files.get(record["path"]) == record["sha256"],
                         "Snapshot expected SHA not inherited from repair seal")
        catalog = self.read(REPAIR+"/tables/all-physical-endpoints.json")
        self.require(catalog["passed"] and catalog["physical_endpoints"] == 496
                     and len(catalog["records"]) == 496
                     and len({row["model_path"] for row in catalog["records"]}) == 496,
                     "Historical physical endpoint metadata coverage changed")
        for row in catalog["records"]:
            self.require(row["metadata_passed"] is True and row["payload_opened"] is False
                         and row["numeric_replay"] is False,
                         "Historical metadata result was mislabeled as numeric qualification")
            self.require(preserved["old_control_files"].get(row["metadata_path"])
                         == row["expected_metadata_sha256"],
                         "Endpoint metadata digest has no preserved authority")
            sidecar = self.read(row["metadata_path"], row["expected_metadata_sha256"])
            self.require(sidecar["sha256"] == row["expected_payload_sha256"],
                         "Historical sidecar payload declaration changed")
        self.counts["historical_metadata_endpoints"] = 496
        endpoint_snapshot = snapshot["files"][
            "eval/task_risk_consistency_control_metadata_rr1/endpoint_metadata.py"]
        self.require(hashlib.sha256((ROOT/CODE_NAME/"endpoint_metadata.py").read_bytes()).hexdigest()
                     == endpoint_snapshot["sha256"], "Endpoint validator differs from certified snapshot")
        self.checks["RR1_metadata_496_endpoints_and_source_snapshot_accepted"] = True
        self.checks["all_RR1_and_full01_old_stops_preserved"] = True
        previous_seal = self.read(PREVIOUS+"/seal.json")
        self.seal_files(previous_seal, "previous_worker_files")
        done = self.read(PREVIOUS+"/completion.json")
        self.require(done["passed"] and done["state"] == "P0_P2_complete_pending_full_budget_confirmation"
                     and done["completed_folds"] == 64 and done["fits_accepted"] == done["fits_started"] == 256
                     and done["new_fits"] == 80 and done["inherited_fits"] == 176
                     and not done["full_experiment_started"] and done["actual_H_pre_reads"] == 0
                     and done["target_U_training_numeric_reads"] == 0 and done["query_reads"] == 0,
                     "Accepted P0-P2 completion differs")
        readback_seal = self.read(PREVIOUS+"/external-readback-01/seal.json")
        self.seal_files(readback_seal)
        readback = self.read(PREVIOUS+"/external-readback-01/verification.json")
        self.require(readback["passed"] and readback["closeout_integrity_passed"] and
                     readback["scientific_full_coverage_passed"] and
                     all(readback["checks"].values()), "Accepted independent readback not qualified")
        analysis = self.read(PREVIOUS+"/analysis-closeout-01/seal.json")
        self.seal_files(analysis)
        budget = self.read(PREVIOUS+"/analysis-closeout-01/budget-accounting.json")
        self.require(budget["conservative_cumulative_charge_seconds"] == 2519 and
                     budget["pilot_cap_seconds"] == 3000 and not budget["budget_reset"] and
                     not budget["full_experiment_started"] and budget["engineering_P0_P2_and_independent_readback_passed"],
                     "Latest accepted cumulative budget differs")
        final = self.read(PREVIOUS+"/supervision/finalization.json")
        logs = self.read(PREVIOUS+"/supervision/journal-and-log-seal.json")
        self.require(final["raw_returncode"] == logs["raw_returncode"] == 0 and
                     logs["child_exit_observed"] and logs["journal_is_final_after_child_exit"]
                     and not final["descriptor_close_errors"] and not logs["descriptor_close_errors"],
                     "Accepted supervisor exit/log finality differs")
        for proof in logs["files"]:
            self.require(proof["hash_complete"], "Incomplete inherited supervisor log proof")
            self.register(proof["path"], proof["sha256"])
            self.checked(proof["path"], proof["sha256"])
            self.require(self.path(proof["path"]).stat().st_size == proof["bytes"], "Log bytes differ")
            self.counts["supervisor_log_proofs"] += 1
        self.checks["accepted_engineering_completion_independent_readback_and_budget"] = True

        preseal = self.read(PREVIOUS+"/preverification/seal.json")
        self.require(preseal["passed"], "C1 old-ER4 preverification was not qualified")
        self.seal_files(preseal)
        prior_manifest = self.read(PREVIOUS+"/preverification/reuse-manifest.json")
        self.require(prior_manifest["passed"] and prior_manifest["old_artifact_seal_sha256"] == OLD_ER4_SEAL,
                     "Earlier engineering snapshot authority differs")
        for name, expected in prior_manifest["files"].items():
            self.register(name, expected)
        oldseal = self.read(OLDER+"/seal.json", OLD_ER4_SEAL)
        self.seal_files(oldseal, "older_worker_files")
        for name, expected in prior_manifest["files"].items():
            if name.startswith(OLDER+"/") and ("/stops/" in name or "/supervision/" in name or
                    "/external-readback-01/" in name or "/analysis-closeout-01/" in name):
                self.checked(name, expected)
                if name.endswith(".json"):
                    self.old_controls[name] = expected
        self.checks["old_ER4_complete_seal_rechecked_and_stop_records_preserved"] = True
        code = self.read(PREVIOUS+"/P0/code-seal.json")
        for name, expected in code["files"].items():
            self.register(name, expected); self.checked(name, expected)
            self.counts["sources"] += 1
        for filename in SCIENTIFIC:
            oldname = "eval/task_risk_consistency_control_er4_c1/"+filename
            expected = code["files"][oldname]
            newpath = ROOT/CODE_NAME/filename
            self.require(hashlib.sha256(newpath.read_bytes()).hexdigest() == expected,
                         "Changed science or metadata parser: "+filename)
        self.checks["eight_science_interface_modules_byte_identical"] = True
        inventory = self.read(PREVIOUS+"/P0/inventory.json")
        self.require(inventory["passed"] and inventory["counts"]["pool_checks"] == 720,
                     "Inherited 720-kernel P0 proof differs")
        receipts = self.read(PREVIOUS+"/P1/receipts.json")
        self.require(len(receipts) == 64 and len({(r["role_id"], r["fold"], r["K"]) for r in receipts}) == 64
                     and all(r["passed"] and r["physical_fits"] == 4 and r["main_candidates"] == 3
                             and r["independent_zero_repeats"] == 1 for r in receipts),
                     "Inherited 64 engineering units differ")
        fits = self.read(PREVIOUS+"/closeout/fit-records.json")["records"]
        self.require(len(fits) == 256 and all(v["state"] == "accepted" for v in fits),
                     "Inherited 256 accepted fit records differ")
        compatibility = self.read(PREVIOUS+"/reuse/compatibility-verification.json")
        self.require(compatibility["passed"] and compatibility["reused_accepted_fits"] == 176,
                     "C1 compatibility proof differs")
        repeated = self.read(PREVIOUS+"/P1/repeat-score-verification.json")
        cuda = self.read(PREVIOUS+"/P2/cuda-forward-probe.json")
        self.require(repeated["passed"] and cuda["passed"], "Accepted repeat/CUDA gate not passed")
        self.checks["fixed_64_receipts_256_LR_and_original_P2_gates"] = True
        for name, expected in PINS.items():
            self.old_controls[name] = expected
        self.counts["preserved_controls"] = len(self.old_controls)
        self.guard()
        return dict(passed=True, version="TRC1-full-authenticated-reuse-manifest-v1",
            files=self.files, old_control_files=self.old_controls,
            old_output_root=PREVIOUS, older_output_root=OLDER,
            code_sha256=code["files"], cumulative_prior_seconds=PRIOR_SECONDS,
            primary_candidates_reusable_maximum=192, independent_repeats_not_main=64,
            original_P0_pool_checks=720, original_receipts=64, original_fits=256,
            no_tensor_deserialization=True, no_raw_capture_or_H_U_query_payload_reads=True,
            current_snapshot_is_local_recovery_root_not_raw_authorization=True,
            legacy_consumed_payloads_checked_lazily_before_authorized_use=True,
            old_stops_and_historical_audit_gaps_preserved=True)


def preverify(contract_path, contract_sha, output_root=None):
    verifier = Verification(contract_path, contract_sha, output_root)
    error, manifest = None, None
    try:
        manifest = verifier.execute()
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc))
    passed = error is None and manifest is not None and all(verifier.checks.values())
    result = dict(passed=passed, version="TRC1-full-stdlib-preverification-v1",
        checks=verifier.checks, counts=verifier.counts, error=error,
        old_control_files=verifier.old_controls, cumulative_prior_seconds=PRIOR_SECONDS,
        local_wall_seconds=time.perf_counter()-verifier.boot, local_work_cap_seconds=285,
        local_total_cap_seconds=300, native_runtime_imported=False,
        tensor_deserializations=0, H_U_query_payload_reads=0, new_fits=0,
        automatic_retry=False, old_files_modified=False)
    written = {}
    if manifest is not None:
        written[verifier.name(verifier.dest/"reuse-manifest.json")] = verifier.write("reuse-manifest.json", manifest)
    written[verifier.name(verifier.dest/"read-events.json")] = verifier.write("read-events.json", verifier.reads)
    written[verifier.name(verifier.dest/"verification.json")] = verifier.write("verification.json", result)
    verifier.write("seal.json", dict(passed=passed, version="TRC1-full-preverification-seal-v1",
        files=written, current_control_snapshots_not_new_payload_whitelist=True,
        old_stops_preserved=True, local_seconds_before_seal=time.perf_counter()-verifier.boot))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if passed else 2


def initialize_sources(c):
    """Restore original source authority and exactly192 accepted main records."""
    from registry import initialize_historical_sources, old_zero_registry
    reg = c.read_json(c.OUT/"supervision/registration.json")
    contract_path = c.ROOT/reg["recovery_contract_path"]
    c.checked(contract_path, reg["recovery_contract_sha256"], "full-supervisor-pinned-recovery-contract")
    registered = _json(contract_path)
    c.require(registered["full_experiment_authorized"] is True
              and registered["prior_conservative_charge_seconds"] == PRIOR_SECONDS
              and registered["cumulative_activity_cap_seconds"] == 46800
              and registered["conservative_estimate_gate_seconds"] == 37440
              and registered["code_sha256"] == reg["code_hashes"],
              "Supervisor/worker recovery contract source or budget mismatch")
    for name, expected in registered["code_sha256"].items():
        c.require((c.ROOT/name).resolve().is_relative_to(c.CODE),
                  "New execution code manifest escaped its fixed root")
        c.checked(c.ROOT/name, expected, "full-registered-execution-source")
    for name, expected in registered["plan_sha256"].items():
        c.checked(c.ROOT/name, expected, "full-registered-scientific-recovery-plan")
    parent = initialize_historical_sources(c)
    path = c.OUT/"preverification/seal.json"
    c.checked(path, reg["preverification_seal_sha256"], "full-parent-accepted-preverification-seal")
    seal = _json(path)
    c.require(seal["passed"], "Full preverification not accepted")
    for name, expected in seal["files"].items():
        c.checked(c.ROOT/name, expected, "full-preverification-control")
    manifest = _json(c.OUT/"preverification/reuse-manifest.json")
    verification = _json(c.OUT/"preverification/verification.json")
    c.require(manifest["passed"] and verification["passed"]
              and manifest["cumulative_prior_seconds"] == PRIOR_SECONDS,
              "Full inherited manifest/budget mismatch")
    c._register(manifest["files"])
    old = c.ROOT/PREVIOUS
    old_contract = c.read_json(old/"manifests/contract.json")
    c.require(old_contract["roles"] == parent["roles"] and
              old_contract["source_tasks"] == [v for v in parent["source_tasks"]
                  if v["outer"] == 0 and v["inner_index"] == 0]
              and old_contract["t"] == 4. and old_contract["M"] == 8
              and old_contract["beta"] == .1 and old_contract["tie"] == 1e-4,
              "Inherited72 role/candidate contract differs")
    receipts = c.read_json(old/"P1/receipts.json")
    records = {}
    audit_rows = []
    roles = {v["id"]: v for v in old_contract["roles"]+old_contract["source_tasks"]}
    for receipt in receipts:
        rid, fold, K = receipt["role_id"], receipt["fold"], receipt["K"]
        c.require(rid in roles and K in {"P", "G"} and fold in range(4)
                  and receipt["passed"] and not receipt["held_before_model_seal"]
                  and not receipt["G_target_identity_bridge"]
                  and not receipt["anonymous_constant_added_to_M"], "Inherited engineering scope malformed")
        main = receipt["main_records"]
        c.require([v["candidate_id"] for v in main] == [0, 1, 2], "Inherited main candidate coverage differs")
        for item in main:
            key = (rid, fold, K, item["candidate_id"])
            c.require(key not in records and not item["repeat"] and item["accepted"]
                      and not item["held_used_for_fit"] and item["t"] == 4.,
                      "Duplicate, repeated or unqualified reusable candidate")
            meta = c.read_json(c.ROOT/item["sidecar"])
            proof = meta["optimizer"]
            c.require(meta["sha256"] == item["sha256"] == c._ASSETS.get(item["path"])
                      and meta["training_fingerprint"] == item["training_fingerprint"]
                      and meta["row_fingerprint"] == item["row_fingerprint"]
                      and meta["optimizer"] == item["optimizer"]
                      and all(meta[k] == item[k] for k in ("role_id", "fold", "K", "candidate_id", "repeat", "delta", "t"))
                      and proof["accepted"] and proof["max_gradient"] <= 1e-5
                      and proof["objective_replay_error"] <= 1e-10
                      and proof["gradient_replay_error"] <= 1e-10,
                      "Reusable candidate original audit/fingerprint mismatch")
            directory = (c.ROOT/item["sidecar"]).parent
            materials_path = directory/f"candidate-{item['candidate_id']}-materials.json"
            materials = c.read_json(materials_path)
            scope_path = directory/"scope.json"
            scope = c.read_json(scope_path)
            c.require(materials["training_fingerprint"] == item["training_fingerprint"]
                      and materials["row_fingerprint"] == item["row_fingerprint"]
                      and materials["provenance"]["global_scope_fingerprint"] == scope["fingerprint"],
                      "Reusable candidate material/scope fingerprint mismatch")
            record = dict(item, materials_path=c.rel(materials_path), scope_path=c.rel(scope_path),
                inherited_engineering=True, inherited_not_new_fit=True,
                exact_current_matrix_replay_required_before_reuse=True)
            records[key] = record
            audit_rows.append(dict(role_id=rid, fold=fold, K=K, candidate_id=item["candidate_id"],
                path=item["path"], sha256=item["sha256"],
                training_fingerprint=item["training_fingerprint"], row_fingerprint=item["row_fingerprint"]))
    c.require(len(receipts) == 64 and len(records) == 192, "Expected192 main candidates not available")
    c.reuse_candidates = records
    c.old_zero_records = old_zero_registry(c, parent)
    c.write(c.OUT/"reuse/engineering-primary-registry.json", dict(passed=True,
        records=audit_rows, main_candidates=192, independent_zero_repeats_excluded=64,
        qualified_original_numerical_records=True, matrix_replay_still_required=True,
        new_fits=0, old_stops_and_audit_gaps_preserved=True))
    c.trace("full_sources_and_reuse_registered", assets=len(c._ASSETS), main_candidates=192,
            potential_old_zero_aliases=112, old_zero_t1_refits_required=8,
            kernel_payload_loads_by_recovery=0)
    return parent


def register(preparation_allowance=120., output_root=None):
    raise RuntimeError("RR1 registration must use the separately sealed snapshot contract builder")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preverify", action="store_true")
    mode.add_argument("--register", action="store_true")
    parser.add_argument("--contract")
    parser.add_argument("--contract-sha256")
    parser.add_argument("--output-root")
    parser.add_argument("--preparation-allowance", type=float, default=120.)
    options = parser.parse_args(argv)
    if options.register:
        return register(options.preparation_allowance, options.output_root)
    if not options.contract or not options.contract_sha256:
        parser.error("--preverify requires --contract and --contract-sha256")
    return preverify(options.contract, options.contract_sha256, options.output_root)


if __name__ == "__main__":
    raise SystemExit(main())
