"""Finite, stdlib-only ER4-C1 inherited-artifact preverification.

This does not load a kernel, deserialize a model, import native packages, fit,
or resume the experiment. Newly authorized ER4 P1 artifacts, including .pt,
are read only as bytes for SHA verification. No older data/kernel payload is
opened. Expected digests come from the SHA-pinned new recovery JSON contract
and already sealed parents, never from a directory scan or the current file.
"""
import time
BOOT = time.perf_counter()

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OLD_NAME = "outputs/task-risk-consistency-control-20261022/engineering-repair-04"
OLD = ROOT / OLD_NAME
OUT = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1"
DEST = OUT / "preverification"
C1 = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1"
C1_SEAL_SHA = "9f013ccb83808bd784c1763fa71036a57d4ac79b44edff3c90c4e43e4b865354"
LOCAL_CAP = 60.0
WORK_CAP = 50.0
PRIOR = 1783
PILOT_CAP = 3000
PINS = {
    OLD_NAME + "/seal.json": "444d343a37f8ca1807792e1c710e149775f7ceaf4a889b4da70d97b53dd40bec",
    OLD_NAME + "/completion.json": "9d98b4682efc5dabd83ec58002d1773429b098c2a75c995b863448397319316c",
    OLD_NAME + "/supervision/finalization.json": "490391036d969ef315f25954142f0ef5e46916753a0d70ffd8a6655994a7d818",
    OLD_NAME + "/supervision/journal-and-log-seal.json": "f5169fd07be6c8326d7443e79b14c4df1ea94182280bc7a88822e48bd84ed2d8",
    OLD_NAME + "/supervision/budget-accounting.json": "ed6e4d8b768b4dbb3f88572dbdf53e4c12b4d600bca7785ee6c6b387c8cd07f1",
    OLD_NAME + "/analysis-closeout-01/seal.json": "f50c9a1d28f3009b611d196cf8d57ff19ba8ed514b765dd1da16bb83ae5400af",
    OLD_NAME + "/analysis-closeout-01/budget-accounting.json": "ad562de6252e3756c5aae905f019befe31b055129250726a9bfa7d3f271ee32c",
    OLD_NAME + "/external-readback-01/seal.json": "de9d99ff6c5d11a794020db3efea6f4a965dfd223f34c925b92155391f4dfb15",
    OLD_NAME + "/external-readback-01/verification.json": "e35732c715515a1925568636f781aee8131a8a7627a1d3900ab6c8b65c475041",
}
DOCS = {
    ROOT / "docs/task-risk-consistency-control/TRC1-ER4-engineering-budget-report-20261022.md",
    ROOT / "docs/task-risk-consistency-control/TRC1-ER4-P0-P2-recovery-closeout-report-20261022.md",
}
READS = []
HASHED = {}
REGISTRY = {}
CHECKS = {}
COUNTS = {"worker_sealed_files_rehashed": 0, "observer_proofs_rehashed": 0,
          "source_files_rehashed": 0, "old_control_files_rehashed": 0}


class VerificationStop(RuntimeError):
    pass


def elapsed():
    return time.perf_counter() - BOOT


def require(ok, message):
    if not ok:
        raise VerificationStop(message)


def guard():
    require(elapsed() < WORK_CAP, "Finite preverification work allowance reached")
    if "TRC1_BOOT" in os.environ:
        cumulative = PRIOR + time.perf_counter() - float(os.environ["TRC1_BOOT"])
        require(cumulative < PILOT_CAP - 100, "Inherited engineering work deadline reached")


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def valid_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(
        c in "0123456789abcdef" for c in value)


def resolve_name(name):
    require(isinstance(name, str) and name and "\\" not in name,
            "Invalid relative seal path")
    require(not Path(name).is_absolute() and ".." not in Path(name).parts,
            "Absolute/traversal seal path refused")
    path = (ROOT / name).resolve()
    require(path.is_relative_to(ROOT), "Path escaped workspace")
    require("Datasets" not in path.parts and path.suffix.lower() not in
            {".pcap", ".pcapng", ".cap"}, "Raw capture path forbidden")
    require(not path.name.startswith(("H-", "target-U", "U-training", "source-query-")),
            "H/U/query artifact forbidden")
    return path


def permitted(path, kind):
    if kind == "contract":
        require(path.is_relative_to(ROOT) and path.suffix == ".json",
                "Recovery contract must be workspace JSON")
    elif kind == "ER4":
        require(path.is_relative_to(OLD) and not path.is_relative_to(OUT),
                "Only old ER4 artifacts may be inherited")
    elif kind == "report":
        require(path in DOCS, "Unexpected external report path")
    elif kind == "source":
        require(path.is_relative_to(ROOT / "eval/task_risk_consistency_control_er4") and
                path.suffix == ".py", "Unexpected inherited source path")
    elif kind == "historical-control":
        require(path.suffix == ".json" and not path.is_relative_to(OUT),
                "Older payload reads are forbidden")
    else:
        raise VerificationStop("Unknown access kind")


def add_expected(name, digest, origin):
    resolve_name(name)
    require(valid_sha(digest), "Invalid expected SHA: " + name)
    require(name not in REGISTRY or REGISTRY[name] == digest,
            "Conflicting inherited SHA: " + name)
    REGISTRY[name] = digest


def checked_hash(name, expected, kind):
    guard()
    path = resolve_name(name)
    permitted(path, kind)
    require(valid_sha(expected), "Unpinned read attempted: " + name)
    stat = path.stat()
    signature = (stat.st_size, stat.st_mtime_ns)
    if name in HASHED:
        prior = HASHED[name]
        require(prior["signature"] == signature and prior["sha256"] == expected,
                "Verified file changed during preverification: " + name)
        return prior["sha256"], prior["bytes"]
    value = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while True:
            guard()
            block = stream.read(1024 * 1024)
            if not block:
                break
            value.update(block)
            size += len(block)
    actual = value.hexdigest()
    READS.append(dict(path=name, expected_sha256=expected, actual_sha256=actual,
                      bytes=size, access_kind=kind, raw_SHA_only=True,
                      model_or_kernel_deserialization=False))
    require(actual == expected, "SHA mismatch: " + name)
    require((path.stat().st_size, path.stat().st_mtime_ns) == signature,
            "File changed while hashing: " + name)
    HASHED[name] = dict(signature=signature, sha256=actual, bytes=size)
    return actual, size


def read_json(name, expected, kind):
    checked_hash(name, expected, kind)
    guard()
    raw = resolve_name(name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected,
            "Control changed between hash and parse: " + name)
    value = json.loads(raw.decode("utf-8-sig"), parse_constant=lambda v:
                       (_ for _ in ()).throw(VerificationStop("Nonfinite JSON: " + v)))
    require(isinstance(value, (dict, list)), "Malformed control JSON: " + name)
    return value


def from_registry(name, kind="ER4"):
    require(name in REGISTRY, "Missing sealed authority: " + name)
    return read_json(name, REGISTRY[name], kind)


def verify_parent_seal(value, *, kind="ER4", counter=None):
    files = value.get("files")
    require(isinstance(files, dict) and len(files) > 0, "Parent seal has no file map")
    for name, expected in files.items():
        path = resolve_name(name)
        access = "report" if path in DOCS else kind
        add_expected(name, expected, "authenticated-parent-seal")
        checked_hash(name, expected, access)
        if counter:
            COUNTS[counter] += 1
    return files


def write_new(name, value):
    path = DEST / name
    require(path.resolve().is_relative_to(DEST), "Write escaped preverification root")
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                          separators=(",", ":")) + "\n").encode("utf-8")
    temp = path.with_name(path.name + ".tmp")
    with temp.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)
    return hashlib.sha256(payload).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", required=True)
    parser.add_argument("--contract-sha256", required=True)
    args = parser.parse_args()
    require(not DEST.exists(), "Preverification destination exists; no automatic retry")
    DEST.mkdir(parents=True)
    error, manifest, coverage = None, None, {}
    try:
        require(not any(name in sys.modules for name in
                        ("numpy", "pandas", "pyarrow", "torch")), "Native package imported")
        contract_path = Path(args.contract).resolve()
        require(contract_path.is_relative_to(ROOT), "Contract escaped workspace")
        contract_name = rel(contract_path)
        contract = read_json(contract_name, args.contract_sha256, "contract")
        pins = contract.get("old_control_pins")
        require(isinstance(pins, dict), "Recovery contract has no old_control_pins")
        for name, expected in PINS.items():
            require(pins.get(name) == expected, "Recovery snapshot pin differs: " + name)
        if "full_experiment_authorized" in contract:
            require(contract["full_experiment_authorized"] is False,
                    "This preverification cannot authorize a full run")
        for name, expected in pins.items():
            require(resolve_name(name).is_relative_to(OLD),
                    "Snapshot controls must remain in old ER4")
            require(Path(name).suffix == ".json", "Control pin is not JSON")
            add_expected(name, expected, "new-SHA-pinned-recovery-contract")
            checked_hash(name, expected, "ER4")
        CHECKS["new_contract_and_existing_snapshot_pins_authenticated"] = True

        old_seal = from_registry(OLD_NAME + "/seal.json")
        old_completion = from_registry(OLD_NAME + "/completion.json")
        old_files = verify_parent_seal(old_seal, counter="worker_sealed_files_rehashed")
        CHECKS["every_old_ER4_worker_seal_file_rehashed_this_run"] = True

        report = old_completion.get("report")
        require(isinstance(report, dict), "Missing old worker report reference")
        report_name = report.get("report")
        require(resolve_name(report_name) in DOCS, "Old report path differs")
        add_expected(report_name, report.get("report_sha256"), "pinned-old-worker-completion")
        checked_hash(report_name, REGISTRY[report_name], "report")
        CHECKS["exact_worker_report_authenticated"] = True

        final = from_registry(OLD_NAME + "/supervision/finalization.json")
        logs = from_registry(OLD_NAME + "/supervision/journal-and-log-seal.json")
        budget = from_registry(OLD_NAME + "/supervision/budget-accounting.json")
        require(final.get("raw_returncode") == 2 and logs.get("raw_returncode") == 2 and
                final.get("state") == "stop_cumulative_pilot_budget" and
                logs.get("child_exit_observed") is True and
                logs.get("journal_is_final_after_child_exit") is True,
                "Old child exit/stop snapshot differs")
        require(not final.get("descriptor_close_errors") and
                not logs.get("descriptor_close_errors"), "Old supervisor close error")
        proofs = logs.get("files")
        require(isinstance(proofs, list) and len(proofs) >= 3,
                "Old log/journal proofs incomplete")
        seen = set()
        for item in proofs:
            name = item.get("path")
            require(name not in seen and item.get("hash_complete") is True,
                    "Duplicate or incomplete original log proof")
            seen.add(name)
            add_expected(name, item.get("sha256"), "pinned-supervisor-log-seal")
            _, size = checked_hash(name, REGISTRY[name], "ER4")
            require(size == item.get("bytes"), "Old log byte count differs")
            COUNTS["observer_proofs_rehashed"] += 1
        for key in ("child_log_evidence", "worker_boundary_journal_evidence"):
            require(all(item in proofs for item in final.get(key, [])),
                    "Old finalization proof differs from observer seal")
        CHECKS["old_supervisor_log_and_journal_proofs_rehashed"] = True

        analysis = from_registry(OLD_NAME + "/analysis-closeout-01/seal.json")
        verify_parent_seal(analysis)
        analysis_budget = from_registry(OLD_NAME + "/analysis-closeout-01/budget-accounting.json")
        require(analysis_budget.get("conservative_cumulative_charge_seconds") == PRIOR and
                analysis_budget.get("prior_budget_sha256") ==
                    PINS[OLD_NAME + "/supervision/budget-accounting.json"] and
                analysis_budget.get("pilot_cap_seconds") == 1800 and
                analysis_budget.get("full_experiment_started") is False and
                analysis_budget.get("budget_reset") is False and
                budget.get("conservative_cumulative_charge_seconds") == 1763,
                "Inherited 1783-second accounting snapshot differs")
        CHECKS["analysis_closeout_and_prior_accounting_authenticated"] = True

        prior_readback_seal = from_registry(OLD_NAME + "/external-readback-01/seal.json")
        verify_parent_seal(prior_readback_seal)
        prior_readback = from_registry(OLD_NAME + "/external-readback-01/verification.json")
        require(prior_readback.get("passed") is False and
                prior_readback_seal.get("verification_passed") is False,
                "Old incomplete readback was relabeled")
        CHECKS["old_partial_readback_preserved_not_used_to_skip_hashes"] = True

        c1_name = rel(C1 / "seal.json")
        c1_seal = read_json(c1_name, C1_SEAL_SHA, "historical-control")
        preservation_name = rel(C1 / "R0-preservation.json")
        preservation_expected = c1_seal["files"].get(preservation_name)
        preservation = read_json(preservation_name, preservation_expected, "historical-control")
        old_controls = preservation.get("old_control_files")
        require(isinstance(old_controls, dict) and old_controls, "C1 preservation map missing")
        for name, expected in old_controls.items():
            checked_hash(name, expected, "historical-control")
            COUNTS["old_control_files_rehashed"] += 1
        CHECKS["C1_pinned_original_stop_controls_unchanged"] = True

        code = from_registry(OLD_NAME + "/P0/code-seal.json")
        source_expected = dict(code.get("files", {}))
        observer_source = prior_readback_seal.get("observer_source_path")
        require(observer_source is not None, "Old independent observer source missing")
        observer_sha = prior_readback_seal.get("observer_source_sha256")
        require(observer_source not in source_expected or
                source_expected[observer_source] == observer_sha, "Old source authority conflict")
        source_expected[observer_source] = observer_sha
        for name, expected in source_expected.items():
            add_expected(name, expected, "old-P0-code-seal-or-pinned-observer-seal")
            checked_hash(name, expected, "source")
            COUNTS["source_files_rehashed"] += 1
        CHECKS["inherited_scientific_and_runtime_sources_unchanged"] = True

        inventory = from_registry(OLD_NAME + "/P0/inventory.json")
        receipts = from_registry(OLD_NAME + "/P1/receipts.json")
        fits = from_registry(OLD_NAME + "/audits/fit-events.json")
        require(inventory.get("passed") is True and
                inventory.get("counts", {}).get("pool_checks") == 720,
                "Old complete P0 coverage differs")
        require(isinstance(receipts, list) and len(receipts) == 44 and
                all(row.get("passed") is True and row.get("physical_fits") == 4
                    for row in receipts), "Old complete receipt coverage differs")
        require(len({(r["role_id"], r["fold"], r["K"]) for r in receipts}) == 44,
                "Repeated inherited receipt identity")
        require(isinstance(fits, list) and len(fits) == 176 and
                all(row.get("state") == "accepted" for row in fits),
                "Old accepted fit-event coverage differs")
        require(old_completion.get("passed") is False and
                old_completion.get("state") == "stop_pilot_cumulative_budget" and
                old_completion.get("completed_folds") == 44 and
                old_completion.get("fits_started") == old_completion.get("fits_accepted") == 176,
                "Old scientific stop/counts changed")
        CHECKS["old_complete_units_and_original_stop_preserved"] = True
        coverage = dict(completed_receipts=44, accepted_fits=176, P0_pool_checks=720,
                        remaining_receipts=20, remaining_fits=80,
                        normalized_repeat_complete=False, P2_complete=False)
        optional = {}
        for suffix in ("P1/repeat-score-verification.json", "P2/cuda-forward-probe.json"):
            name = OLD_NAME + "/" + suffix
            optional[suffix] = dict(sealed=name in REGISTRY,
                                    expected_sha256=REGISTRY.get(name))
        guard()
        manifest = dict(passed=True, version="TRC1-ER4-C1-authenticated-reuse-manifest-v1",
            files=dict(REGISTRY), old_output_root=OLD_NAME,
            old_artifact_seal_sha256=PINS[OLD_NAME + "/seal.json"],
            source_expected_sha256=source_expected, old_completion=old_completion,
            coverage=coverage, optional_incomplete_metadata=optional,
            recovery_contract_path=contract_name, recovery_contract_sha256=args.contract_sha256,
            old_snapshot_controls_from_new_contract=True,
            old_payload_authority_from_old_worker_seal_only=True,
            prior_incomplete_readback_not_a_hash_shortcut=True,
            no_new_H_U_or_legacy_kernel_authority=True,
            not_scientific_pilot_completion=True, full_experiment_authorized=False,
            prior_charge_seconds=PRIOR, cumulative_pilot_cap_seconds=PILOT_CAP,
            local_wall_seconds_before_closeout=elapsed())
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc))

    complete = error is None and manifest is not None and all(CHECKS.values()) and elapsed() < WORK_CAP
    verification = dict(passed=complete,
        version="TRC1-ER4-C1-independent-preverification-v1",
        checks=CHECKS, counts=COUNTS, error=error, coverage=coverage,
        local_wall_seconds=elapsed(), local_activity_cap_seconds=LOCAL_CAP,
        work_deadline_seconds=WORK_CAP, prior_charge_seconds=PRIOR,
        cumulative_pilot_cap_seconds=PILOT_CAP, parent_owns_cumulative_activity_accounting=True,
        native_libraries_imported=False, model_deserializations=0,
        legacy_kernel_payload_reads=0, H_U_query_reads=0, new_fits=0,
        old_files_or_stops_modified=False, original_partial_readback_preserved=True,
        raw_hash_of_authorized_ER4_models_only=True,
        full_experiment_started=False, automatic_retry=False,
        final_acceptance_requires_zero_process_exit_and_local_wall_within_60s=True)
    generated = {}
    generated[rel(DEST / "verification.json")] = write_new("verification.json", verification)
    if complete:
        generated[rel(DEST / "reuse-manifest.json")] = write_new("reuse-manifest.json", manifest)
    generated[rel(DEST / "read-events.json")] = write_new("read-events.json", dict(events=READS,
        no_current_file_digest_was_used_to_create_expected_authority=True))
    write_new("seal.json", dict(version="TRC1-ER4-C1-preverification-seal-v1",
        files=generated, passed=complete, metadata_and_raw_hash_only=True,
        local_wall_seconds_before_seal=elapsed(), local_cap_seconds=LOCAL_CAP,
        no_worker_or_parent_budget_was_rewritten=True,
        source_path=rel(Path(__file__)),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    final_seconds = elapsed()
    print(json.dumps(dict(passed=complete and final_seconds <= LOCAL_CAP,
        recorded_verification_passed=complete, local_wall_seconds=final_seconds,
        exceeded_local_cap=final_seconds > LOCAL_CAP, error=error, counts=COUNTS,
        coverage=coverage, manifest_created=complete,
        result_root=rel(DEST)), ensure_ascii=False), flush=True)
    return 0 if complete and final_seconds <= LOCAL_CAP else 2


if __name__ == "__main__":
    sys.exit(main())
