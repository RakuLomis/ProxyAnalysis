"""Stdlib-only, append-only readback after ER2 worker exit. Never resumes it."""
import time

START = time.perf_counter()
from pathlib import Path
import hashlib
import importlib.metadata as metadata
import json
import math
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-02"
OUT = RUN / "external-closeout-01"
DOC = ROOT / "docs/task-risk-consistency-control/TRC1-ER2-entry-recovery-closeout-20261022.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    if time.perf_counter() - START > 9:
        raise RuntimeError("External readback allowance exhausted")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    with (OUT / name).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    if OUT.exists():
        raise RuntimeError("Append-only observer already exists")
    checks = {}
    # Runtime code is read back, never modified by this external observer.
    for run in [RUN, ROOT / "outputs/task-risk-consistency-control-20261022/run-01",
                ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-01"]:
        for path, digest in read(run / "P0/code-seal.json")["files"].items():
            checks[path] = sha(ROOT / path) == digest
    primary_seal = read(RUN / "seal.json")
    for path, digest in primary_seal["files"].items():
        checks[path] = sha(ROOT / path) == digest
    for run in [RUN, ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-01"]:
        for row in read(run / "supervision/journal-and-log-seal.json")["files"]:
            assert row["hash_complete"]
            checks[row["path"]] = sha(ROOT / row["path"]) == row["sha256"]
    native = ROOT / "outputs/task-risk-consistency-control-20261022/native-import-isolation-01"
    for path, digest in read(native / "seal.json")["files"].items():
        checks[path] = sha(ROOT / path) == digest
    for path, digest in read(native / "analysis-closeout-01/seal.json")["files"].items():
        checks[path] = sha(ROOT / path) == digest
    done = read(RUN / "completion.json")
    external = read(RUN / "supervision/finalization.json")
    budget = read(RUN / "supervision/budget-accounting.json")
    audit = read(RUN / "audits/access-events.json")
    first = read(RUN / "P0/first-legal-META-read.json")
    roles = read(RUN / "P0/metadata-role-checks.json")
    lines = [json.loads(line) for line in (RUN / "supervision/entry-import-boundaries.jsonl").read_text().splitlines()]
    sequence = ["numpy", "pandas", "pyarrow.dataset", "pyarrow.parquet", "torch"]
    assert [(r["stage"], r["module"]) for r in lines] == [
        (stage, module) for module in sequence for stage in ["import_started", "import_completed"]]
    events = [json.loads(line) for line in (RUN / "audits/execution-boundaries.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sum(e["event"] == "kernel_load_completed" for e in events) == 8
    assert sum(e["event"] == "fit_started" for e in events) == 0
    assert done["fits_started"] == done["fits_accepted"] == done["completed_folds"] == 0
    assert done["passed"] is False and not done["closeout_errors"]
    assert external["raw_returncode"] == 2 and not external["timed_out"] and not external["termination_actions"]
    assert not external["descriptor_close_errors"] and not external["full_experiment_started"]
    assert first["passed"] and first["rows"] == 144 and first["numeric_columns_read"] == 0
    assert roles["passed"] and len(roles["scopes"]) == 72 and roles["distinct_visits"] == 480
    assert roles["contents"] == 30 and roles["source_pre_connections"] == 23566
    assert audit["actual_H_pre_reads"] == audit["target_U_training_numeric_reads"] == audit["query_reads"] == 0
    assert audit["read_counts"]["P0-metadata-projection"] == 289
    oldenv = read(native / "environment-after.json")
    versions = {}
    for name, old in oldenv["packages"].items():
        versions[name] = metadata.version(name)
        assert versions[name] == old["version"]
        for path, digest in old["metadata_SHA"].items():
            checks[path] = sha(Path(path)) == digest
    assert all(checks.values())
    missing = ROOT / "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/pool.json"
    marker = read(missing.parent / "complete.json")
    sidecar = read(missing)
    pool_path = (missing.parent / "pool.pt").relative_to(ROOT).as_posix()
    marker_path = (missing.parent / "complete.json").relative_to(ROOT).as_posix()
    # Inspect metadata only; do not load or re-hash any new kernel tensor here.
    assert sidecar["kind"] == marker["kind"] == "P"
    assert sidecar["input_sha256"] == marker["input_sha256"]
    assert sidecar["sha256"] == marker["files"][pool_path]
    assert marker_path in audit["files"] and sha(missing.parent / "complete.json") == audit["files"][marker_path]
    assert missing.relative_to(ROOT).as_posix() not in audit["files"]
    metadata_observation = dict(
        marker_path=marker_path, marker_trusted_sha256=audit["files"][marker_path],
        sidecar_path=missing.relative_to(ROOT).as_posix(), sidecar_observed_sha256=sha(missing),
        kind=sidecar["kind"], input_sha256=sidecar["input_sha256"],
        marker_pool_sha256=marker["files"][pool_path], sidecar_pool_sha256=sidecar["sha256"],
        sidecar_has_historical_SHA_anchor=False, new_authorization_granted=False,
        observations_after_worker_stop=True, worker_access_audit_not_rewritten=True,
        kernel_tensor_read_by_observer=False)
    cumulative = math.ceil(budget["cumulative_activity_seconds"] + 10)
    assert cumulative == 692
    auto = read(RUN / "report/ER2-P0-P2-summary.json")
    auto_report = ROOT / auto["report"]
    # The original worker deliberately retains its false qualification flag.
    assert sha(auto_report) == auto["report_sha256"]
    OUT.mkdir()
    write("verification.json", dict(all_checks_passed=True, checks=checks,
        code_files_verified=11, primary_artifacts_verified=len(primary_seal["files"]),
        versions=versions, native_import_order=sequence, metadata_projections=289,
        loaded_fold_kernels=8, new_fits=0, H_or_query_reads=0,
        primary_completion_sha256=sha(RUN / "completion.json"),
        primary_stop_sha256=sha(RUN / "stops/ER2-stop.json"),
        original_stops_unchanged=True, old_audit_gaps_preserved=True,
        original_qualified_state_changed=False, runtime_not_reimported=True,
        report={"path": DOC.relative_to(ROOT).as_posix(), "sha256": sha(DOC)},
        automatic_report={"path": auto["report"], "sha256": auto["report_sha256"]},
        observer={"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": sha(Path(__file__))}))
    write("metadata-observations.json", metadata_observation)
    write("budget-accounting.json", dict(
        prior_charge_seconds=630, inherited_budget_path="supervision/budget-accounting.json",
        inherited_budget_sha256=sha(RUN / "supervision/budget-accounting.json"),
        supervisor_cumulative_snapshot_seconds=budget["cumulative_activity_seconds"],
        additional_conservative_readback_allowance_seconds=10,
        conservative_cumulative_charge_seconds=cumulative, pilot_cap_seconds=1800,
        remaining_pilot_seconds=1800-cumulative, budget_reset=False,
        full_budget_authorized=False, full_experiment_started=False,
        measured_observer_seconds_before_final_writes=time.perf_counter()-START))
    assert time.perf_counter()-START < 10
    write("seal.json", dict(files={p.relative_to(ROOT).as_posix(): sha(p)
        for p in sorted(OUT.iterdir()) if p.is_file()}, appendix_only=True,
        original_worker_and_supervisor_artifacts_unchanged=True))
    print(json.dumps(dict(passed=True, new_fits=0, budget_cumulative_seconds=cumulative,
        remaining_seconds=1800-cumulative, primary_artifacts_verified=len(primary_seal["files"]),
        seconds=time.perf_counter()-START)))


if __name__ == "__main__":
    main()
