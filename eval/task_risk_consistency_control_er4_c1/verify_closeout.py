"""One-shot, standard-library ER4 closeout readback; never a scientific runner.

Only new ER4 sealed files may be byte-hashed, including authorized new P1
models. No model deserialization, old kernel/data payload, H/U, or native import
is allowed. This observer does not change the worker, parent budget or reports.
Its at-most-40-second envelope is the supervisor's explicit readback allowance.
"""
import time
BOOT = time.perf_counter()

import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1"
DEST = OUT / "external-readback-01"
C1 = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1"
DOC = ROOT / "docs/task-risk-consistency-control/TRC1-ER4-C1-engineering-budget-report-20261022.md"
C1_WORKER_SHA = "9f013ccb83808bd784c1763fa71036a57d4ac79b44edff3c90c4e43e4b865354"
CAP = 40.0
WORK_CAP = 35.0
READS = []
CHECKS = {}
COUNTS = {"new_seal_files": 0, "parent_log_proofs": 0, "old_control_files": 0}


class ReadbackStop(RuntimeError):
    pass


def elapsed():
    return time.perf_counter() - BOOT


def guard():
    if elapsed() >= WORK_CAP:
        raise ReadbackStop("Finite readback work allowance exhausted; no success is implied")


def require(ok, message):
    if not ok:
        raise ReadbackStop(message)


def relative(path):
    return path.resolve().relative_to(ROOT).as_posix()


def checked_path(path, *, historical=False):
    guard()
    path = Path(path).resolve()
    require(path.is_relative_to(ROOT), "Readback path escapes workspace")
    require("Datasets" not in path.parts and path.suffix.lower() not in
            {".pcap", ".pcapng", ".cap"}, "Raw capture path forbidden")
    require(not path.name.startswith(("H-", "target-U", "U-training", "source-query-")),
            "H/U/query file forbidden")
    if historical:
        require(path.suffix == ".json" and not path.is_relative_to(OUT),
                "Historical readback may only inspect pinned control JSON")
    else:
        require(path.is_relative_to(OUT) or path == DOC,
                "Only new ER4 artifacts or its exact report may be read")
    return path


def digest(path, expected=None, *, historical=False):
    path = checked_path(path, historical=historical)
    if expected is not None:
        require(isinstance(expected, str) and len(expected) == 64 and
                all(c in "0123456789abcdef" for c in expected), "Invalid expected digest")
    value = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while True:
            guard()
            block = stream.read(256 * 1024)
            if not block:
                break
            value.update(block)
            size += len(block)
    actual = value.hexdigest()
    READS.append(dict(path=relative(path), sha256=actual, expected_sha256=expected,
                      bytes=size, historical_control_only=historical,
                      raw_hash_only=True, numeric_deserialization=False))
    require(expected is None or actual == expected, "SHA mismatch: " + relative(path))
    return actual, size


def read_json(path, expected=None, *, historical=False):
    path = checked_path(path, historical=historical)
    if expected is not None:
        digest(path, expected, historical=historical)
    guard()
    raw = path.read_bytes()
    guard()
    value = json.loads(raw.decode("utf-8-sig"), parse_constant=lambda v:
                       (_ for _ in ()).throw(ReadbackStop("Nonfinite JSON: " + v)))
    require(isinstance(value, dict) or isinstance(value, list), "Control JSON schema invalid")
    if expected is None:
        READS.append(dict(path=relative(path), sha256=hashlib.sha256(raw).hexdigest(),
                          expected_sha256=None, bytes=len(raw), control_json=True,
                          historical_control_only=historical))
    return value


def write_new(name, value):
    path = DEST / name
    require(path.resolve().is_relative_to(DEST.resolve()), "Readback write escaped new root")
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True,
                          allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
    temp = path.with_name(path.name + ".tmp")
    with temp.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)
    return hashlib.sha256(payload).hexdigest()


def science_status(completion):
    """Coverage/result observations, never conditions on a stop being success."""
    inventory_path = OUT / "P0/inventory.json"
    repeat_path = OUT / "P1/repeat-score-verification.json"
    cuda_path = OUT / "P2/cuda-forward-probe.json"
    inventory = read_json(inventory_path) if inventory_path.is_file() else {}
    repeat = read_json(repeat_path) if repeat_path.is_file() else {}
    cuda = read_json(cuda_path) if cuda_path.is_file() else {}
    return dict(worker_passed=completion.get("passed") is True,
        worker_state=completion.get("state"),
        fits_started=completion.get("fits_started"),
        fits_accepted=completion.get("fits_accepted"),
        fit_coverage_256=completion.get("fits_accepted") == 256,
        completed_receipts=completion.get("completed_folds"),
        receipt_coverage_64=completion.get("completed_folds") == 64,
        P0_pool_checks=inventory.get("counts", {}).get("pool_checks"),
        P0_720_passed=inventory.get("passed") is True and
                      inventory.get("counts", {}).get("pool_checks") == 720,
        normalized_repeat_passed=repeat.get("passed") is True,
        CUDA_engineering_passed=cuda.get("passed") is True,
        missing_scientific_artifacts_are_uncompleted_not_false_success=True)


def main():
    error = None
    science = {}
    expected_child_science = None
    payload_consumption = {"old_numeric_payload_reads": 0,
        "tensor_deserializations": 0, "H_or_U_reads": 0,
        "new_sealed_model_raw_SHA_allowed": True}
    require(not DEST.exists(), "Readback destination exists; no overwrite or automatic retry")
    DEST.mkdir()
    try:
        require(not any(name in sys.modules for name in
                        ("numpy", "pandas", "pyarrow", "torch")), "Native library already imported")
        completion = read_json(OUT / "completion.json")
        worker_seal = read_json(OUT / "seal.json")
        finalization = read_json(OUT / "supervision/finalization.json")
        budget = read_json(OUT / "supervision/budget-accounting.json")
        journal_seal = read_json(OUT / "supervision/journal-and-log-seal.json")
        CHECKS["new_control_records_readable"] = True
        require(finalization.get("raw_returncode") is not None and
                journal_seal.get("child_exit_observed") is True and
                journal_seal.get("journal_is_final_after_child_exit") is True,
                "Child exit/final journal not independently observed")
        require(not finalization.get("descriptor_close_errors") and
                not journal_seal.get("descriptor_close_errors"), "Supervisor log-close error")
        CHECKS["child_exit_and_log_finality"] = True
        files = worker_seal.get("files")
        require(isinstance(files, dict) and len(files) > 0, "Missing worker artifact seal")
        for name, expected in files.items():
            path = (ROOT / name).resolve()
            require(path.is_relative_to(OUT) and
                    not path.is_relative_to(OUT / "supervision") and
                    not path.is_relative_to(DEST), "Worker seal crossed owner boundary")
            digest(path, expected)
            COUNTS["new_seal_files"] += 1
        CHECKS["all_worker_seal_listed_files_match"] = True
        report = completion.get("report")
        require(isinstance(report, dict) and report.get("report") == relative(DOC),
                "Unexpected or missing exact ER4 report reference")
        digest(DOC, report.get("report_sha256"))
        CHECKS["external_document_report_SHA_matches"] = True
        proofs = journal_seal.get("files")
        require(isinstance(proofs, list) and len(proofs) >= 3,
                "Observer journal/log proof coverage incomplete")
        seen = set()
        for proof in proofs:
            name = proof.get("path")
            require(isinstance(name, str) and name not in seen and
                    proof.get("hash_complete") is True, "Missing/duplicate/incomplete observer proof")
            seen.add(name)
            actual, size = digest(ROOT / name, proof.get("sha256"))
            require(size == proof.get("bytes"), "Observer proof byte count mismatch")
            COUNTS["parent_log_proofs"] += 1
        for proof in finalization.get("child_log_evidence", []):
            require(proof in proofs, "Finalization child log proof differs from journal seal")
        for proof in finalization.get("worker_boundary_journal_evidence", []):
            require(proof in proofs, "Finalization worker journal differs from observer seal")
        CHECKS["independent_log_and_journal_proofs_match"] = True
        # Authenticate a previously accepted local root, not a new current-file
        # whitelist; only its pinned small old-control files are reread.
        c1_seal = read_json(C1 / "seal.json", C1_WORKER_SHA, historical=True)
        preservation_path = C1 / "R0-preservation.json"
        preservation_expected = c1_seal["files"].get(relative(preservation_path))
        require(isinstance(preservation_expected, str), "C1 preservation authority missing")
        preservation = read_json(preservation_path, preservation_expected, historical=True)
        old_controls = preservation.get("old_control_files")
        require(isinstance(old_controls, dict) and len(old_controls) > 0,
                "C1 old-stop preservation map missing")
        for name, expected in old_controls.items():
            digest(ROOT / name, expected, historical=True)
            COUNTS["old_control_files"] += 1
        CHECKS["pinned_old_stops_and_control_records_preserved"] = True
        # Do not reread every legacy entry in audits/access-events.files: that
        # would hash forbidden old data/kernel payloads again.
        consumed = read_json(OUT / "audits/access-events.json")
        consumed_names = consumed.get("files", {})
        require(isinstance(consumed_names, dict), "Consumed-asset audit is malformed")
        payload_consumption["legacy_consumed_entries_not_rehashed"] = sum(
            not (ROOT / name).resolve().is_relative_to(OUT) for name in consumed_names)
        CHECKS["forbidden_numeric_access_counters_zero"] = all(
            completion.get(name) == 0 for name in
            ("actual_H_pre_reads", "target_U_training_numeric_reads", "query_reads"))
        require(CHECKS["forbidden_numeric_access_counters_zero"], "Worker forbidden-read counters differ")
        require(completion.get("full_experiment_started") is False and
                finalization.get("full_experiment_started") is False and
                budget.get("full_experiment_started") is False,
                "Full experiment unexpectedly recorded as started")
        CHECKS["full_experiment_not_started"] = True
        charge = budget.get("conservative_cumulative_charge_seconds")
        require(isinstance(charge, (int, float)) and not isinstance(charge, bool) and
                1783 <= charge <= 3000 and budget.get("pilot_cap_seconds") == 3000 and
                budget.get("readback_allowance_seconds") == 40 and
                budget.get("remaining_pilot_seconds") == max(0, 3000 - charge),
                "Cumulative/readback budget record differs")
        CHECKS["inherited_budget_and_readback_allowance_valid"] = True
        if completion.get("passed"):
            require(completion.get("inherited_fits") == 176 and completion.get("new_fits") == 80,
                    "Continuation inherited176/new80 fit accounting differs")
        science = science_status(completion)
        expected_child_science = bool(science["worker_passed"] and science["fit_coverage_256"]
            and science["receipt_coverage_64"] and science["P0_720_passed"]
            and science["normalized_repeat_passed"] and science["CUDA_engineering_passed"])
        CHECKS["science_success_claim_not_overstated"] = (
            not completion.get("passed") or expected_child_science)
        require(CHECKS["science_success_claim_not_overstated"], "Worker success lacks scientific coverage")
        CHECKS["readback_completed_in_finite_work_allowance"] = elapsed() < WORK_CAP
        guard()
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc))
    local_snapshot = elapsed()
    complete = error is None and all(CHECKS.values()) and local_snapshot < WORK_CAP
    result = dict(version="TRC1-ER4-C1-independent-readback-v1",
        passed=complete, closeout_integrity_passed=complete,
        scientific_completion_observation=science,
        scientific_full_coverage_passed=expected_child_science,
        closeout_success_does_not_convert_scientific_stop_into_success=True,
        error=error, checks=CHECKS, counts=COUNTS, access_policy=payload_consumption,
        original_worker_parent_budget_and_report_unchanged=True,
        automatic_retry=False, full_experiment_started=False,
        local_wall_seconds_before_write=local_snapshot, local_activity_cap_seconds=CAP,
        parent_reserved_readback_seconds=40, work_stop_seconds=WORK_CAP,
        native_runtime_imported=False, numeric_payload_deserialized=False,
        checks_may_be_partial_after_finite_stop=not complete)
    verification_sha = write_new("verification.json", result)
    readlog_sha = write_new("readback-files.json", dict(reads=READS,
        expected_hashes_are_existing_seals_not_new_authorizations=True))
    write_new("seal.json", dict(version="TRC1-ER4-C1-independent-readback-seal-v1",
        files={relative(DEST / "verification.json"): verification_sha,
               relative(DEST / "readback-files.json"): readlog_sha},
        verification_passed=complete, local_wall_seconds_before_seal=elapsed(),
        local_cap_seconds=CAP, parent_budget_not_rewritten=True,
        observer_source_path=relative(Path(__file__)),
        observer_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    # A last small stdout record is not another budget allocation or a retry.
    print(json.dumps(dict(closeout_integrity_passed=complete,
        local_wall_seconds=elapsed(), local_cap_exceeded=elapsed() > CAP,
        scientific_full_coverage_passed=expected_child_science, error=error,
        verification=relative(DEST / "verification.json")), ensure_ascii=False), flush=True)
    return 0 if complete and elapsed() <= CAP else 2


if __name__ == "__main__":
    sys.exit(main())
