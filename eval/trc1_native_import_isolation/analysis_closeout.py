"""Standard-library-only readback of sealed diagnostic evidence; no new probes."""
import time

START = time.perf_counter()
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "outputs/task-risk-consistency-control-20261022/native-import-isolation-01"
OUT = RUN / "analysis-closeout-01"
REPORT = ROOT / "docs/task-risk-consistency-control/TRC1-native-import-isolation-results-analysis-20261022.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    if time.perf_counter() - START > 9:
        raise RuntimeError("Readback allowance exhausted; no probes or training permitted")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, obj):
    path = OUT / name
    with path.open("x", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    if OUT.exists():
        raise RuntimeError("Append-only closeout already exists")
    seal = read(RUN / "seal.json")
    checks = {p: sha(ROOT / p) == h for p, h in seal["files"].items()}
    checks[seal["report"]["path"]] = sha(ROOT / seal["report"]["path"]) == seal["report"]["sha256"]
    contract = read(RUN / "contract.json")
    for p, h in contract["code_SHA"].items():
        checks[p] = sha(ROOT / p) == h
    completion = read(RUN / "completion.json")
    assert all(checks.values())
    assert completion["new_fits"] == completion["real_data_reads"] == 0
    assert not completion["full_experiment_started"]
    assert completion["preservation_passed"] and completion["dependency_snapshot_unchanged"]
    assert completion["native_children_reaped"]
    cases = completion["case_results"]
    assert len(cases) == 15 and sum(c["clean_completed"] for c in cases) == 13
    assert [c["key"] for c in cases if not c["clean_completed"]] == ["I5-r1", "I5-r2"]
    assert all(c["raw_returncode"] == 3221225477 for c in cases if not c["clean_completed"])
    assert not any(c["timeout"] or c["termination_actions"] for c in cases)
    assert read(RUN / "budget-accounting.json")["conservative_cumulative_charge_seconds"] == 620
    report_hash = sha(REPORT)
    OUT.mkdir()
    write("verification.json", {
        "checks": checks, "primary_sealed_file_count": len(seal["files"]),
        "report": {"path": REPORT.relative_to(ROOT).as_posix(), "sha256": report_hash},
        "observer": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": sha(Path(__file__))},
        "new_probes": 0, "new_fits": 0, "real_data_reads": 0,
        "full_experiment_started": False, "original_artifacts_rewritten": False,
        "primary_completion_sha256": sha(RUN / "completion.json"),
        "primary_seal_sha256": sha(RUN / "seal.json"),
        "all_checks_passed": True,
    })
    elapsed = time.perf_counter() - START
    assert elapsed < 10
    write("budget-accounting.json", {
        "previous_cumulative_charge_seconds": 620,
        "additional_conservative_report_verification_allowance_seconds": 10,
        "measured_observer_seconds_before_final_writes": elapsed,
        "conservative_cumulative_charge_seconds": 630,
        "pilot_cap_seconds": 1800, "remaining_pilot_seconds": 1170,
        "native_diagnostic_conservative_increment_seconds": 92,
        "native_diagnostic_cap_seconds": 300,
        "original_primary_budget_unchanged": True, "budget_reset": False,
        "full_experiment_started": False, "full_budget_authorized": False,
    })
    write("seal.json", {"files": {
        p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(OUT.iterdir()) if p.is_file()
    }, "appendix_only": True, "original_seal_unchanged": True})
    print(json.dumps({"passed": True, "primary_sealed_files_verified": len(seal["files"]),
        "cumulative_seconds": 630, "remaining_seconds": 1170,
        "observer_elapsed_seconds": time.perf_counter() - START}))


if __name__ == "__main__":
    main()
