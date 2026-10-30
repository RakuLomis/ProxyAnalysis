"""Append-only, bounded stdlib postmortem. Never retries R1 or loads tensors."""
import time
START = time.perf_counter()
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03"
OUT = RUN / "external-closeout-01"
ER2 = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-02"
LEGACY = ROOT / "outputs/c-mean-task-alignment-20261020/run-01"
CR1 = ROOT / "outputs/c-mean-task-alignment-20261020/closeout-cr1-01"
SCI = ROOT / "outputs/c-mean-task-alignment-20261020/full-rr2-r1-01"
DOC = ROOT / "docs/task-risk-consistency-control/TRC1-ER3-limited-repair-closeout-20261022.md"
READS = []


def guard():
    if time.perf_counter() - START > 18:
        raise RuntimeError("Finite external closeout budget exhausted")


def raw(path):
    guard(); path = Path(path)
    if path.suffix.lower() in {".pt", ".parquet", ".pcap", ".pcapng"} or path.name == "pool.json":
        raise RuntimeError("Postmortem forbids payload/sidecar reads")
    return path.read_bytes()


def sha(path):
    return hashlib.sha256(raw(path)).hexdigest()


def read(path, expected=None):
    data = raw(path); digest = hashlib.sha256(data).hexdigest()
    if expected is not None:
        assert digest == expected, str(path)
    READS.append(dict(path=Path(path).relative_to(ROOT).as_posix(), sha256=digest,
                      expected_sha256=expected, post_stop_observation=True))
    return json.loads(data.decode("utf-8-sig"))


def write(name, data):
    with (OUT/name).open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def main():
    if OUT.exists():
        raise RuntimeError("Append-only closeout exists")
    reg = read(RUN/"supervision/registration.json")
    checks = {}
    for name, expected in reg["code_hashes"].items():
        checks[name] = sha(ROOT/name) == expected
    for sealpath in [RUN/"seal.json", RUN/"supervision/seal.json"]:
        seal = read(sealpath)
        for name, expected in seal["files"].items():
            checks[name] = sha(ROOT/name) == expected
    assert all(checks.values())
    done = read(RUN/"completion.json")
    budget = read(RUN/"supervision/budget-accounting.json")
    assert not done["passed"] and done["new_fits"] == done["tensor_loads"] == 0
    assert budget["conservative_cumulative_charge_seconds"] == 720
    assert not done["P0_P2_started"] and not done["full_experiment_started"]
    access = read(RUN/"access-events.json")
    authenticated_markers = [r for r in access["events"] if "/kernels/" in r["path"]
                             and r["path"].endswith("/complete.json")]
    assert len(authenticated_markers) == 24
    assert all("/kernels/source/" in r["path"] for r in authenticated_markers)
    assert not access["blocked_attempts"] and access["payload_file_reads"] == access["full_C_pool_json_reads"] == 0
    integ = read(RUN/"R5-integrity.json")
    assert integ["passed"] and integ["dependency_versions_and_metadata_unchanged"]
    for name, expected in read(RUN/"R0-preservation.json")["old_control_files"].items():
        checks[name] = sha(ROOT/name) == expected
    er2seal = read(ER2/"seal.json", reg["ER2_seal_sha256"])
    def pinned(path):
        return read(path, er2seal["files"][path.relative_to(ROOT).as_posix()])
    contract = pinned(ER2/"manifests/contract.json")
    audit = pinned(ER2/"audits/access-events.json")
    parent = read(LEGACY/"manifests/contract.json", contract["parent_contract_sha256"])
    index = read(LEGACY/"manifests/frozen-asset-index.json", parent["asset_index_sha256"])["files"]
    crseal = read(CR1/"seal.json", audit["files"][(CR1/"seal.json").relative_to(ROOT).as_posix()])
    preservation = read(CR1/"preservation-verification.json",
        crseal["files"][(CR1/"preservation-verification.json").relative_to(ROOT).as_posix()])
    sci = read(SCI/"audits/access-events/final_report.json",
        preservation["files"][(SCI/"audits/access-events/final_report.json").relative_to(ROOT).as_posix()])["unique_read_files"]
    supppath = LEGACY/"manifests/engineering-assets-supplement-02.json"
    suppname = supppath.relative_to(ROOT).as_posix()
    expected = audit["files"][suppname]
    assert expected == preservation["files"][suppname] == "888cddb2470d14dcecd4c60fb11072f357ef60b95ee45a6fd2590389c1bce231"
    supplement = read(supppath, expected)
    assert supplement["parent_contract_sha256"] == contract["parent_contract_sha256"]
    roles = contract["source_tasks"] + contract["roles"]
    coverage = []
    for role in roles:
        for K in ("P", "G"):
            marker = "outputs/context-conditional-channel-20261019/run-01/kernels/"+role["id"]+"/"+K+"/complete.json"
            pool = marker.replace("complete.json", "pool.pt")
            old, previous, sup = marker in index, marker in sci, marker in supplement["files"]
            for item in (marker, pool):
                values = [mapping[item] for mapping in [index, sci, supplement["files"]] if item in mapping]
                assert values and len(set(values)) == 1
            coverage.append(dict(role_id=role["id"], K=K, marker=marker,
                in_original=old, in_SCI=previous, in_supplement=sup,
                previously_missing=not(old or previous),
                marker_expected=supplement["files"].get(marker) if not(old or previous) else None))
    counts = dict(original=sum(r["in_original"] for r in coverage),
        SCI=sum(r["in_SCI"] for r in coverage),
        original_SCI_overlap=sum(r["in_original"] and r["in_SCI"] for r in coverage),
        previous_union=sum(r["in_original"] or r["in_SCI"] for r in coverage),
        missing_then_covered=sum(r["previously_missing"] and r["in_supplement"] for r in coverage))
    assert counts == dict(original=24, SCI=120, original_SCI_overlap=24, previous_union=120, missing_then_covered=24)
    first = next(r for r in coverage if r["previously_missing"])
    assert first["role_id"] == "main/f0/shadowsocks/G0/outer" and first["K"] == "P"
    assert all(checks.values())
    OUT.mkdir()
    write("postmortem.json", dict(root_cause="omitted-already-sealed-historical-supplement",
        counts=counts, metadata_registry_keys=coverage, authenticated_source_markers_observed=24,
        supplement_path=suppname, supplement_trusted_SHA=expected,
        historical_parent_contract_SHA=contract["parent_contract_sha256"],
        no_new_marker_authentication=True, missing_markers_not_opened=True,
        original_R1_result_not_rewritten=True, new_whitelist_entries=0,
        tensor_loads=0, fits=0, restarted=False))
    write("verification.json", dict(passed=True, checks=checks, reads=READS,
        original_metadata_qualification=False, parent_stopping_state_preserved=True,
        report=dict(path=DOC.relative_to(ROOT).as_posix(), sha256=sha(DOC)),
        observer=dict(path=Path(__file__).relative_to(ROOT).as_posix(), sha256=sha(Path(__file__)))))
    write("budget-accounting.json", dict(previous_charge_seconds=720,
        postmortem_report_readback_conservative_allowance_seconds=20,
        measured_observer_seconds_before_final_writes=time.perf_counter()-START,
        conservative_cumulative_charge_seconds=740, pilot_cap_seconds=1800,
        remaining_pilot_seconds=1060, original_request_local_charge_seconds=48,
        original_request_local_cap_seconds=120, budget_reset=False,
        full_experiment_started=False, P0_P2_started=False,
        original_supervisor_budget_unchanged=True))
    assert time.perf_counter()-START < 20
    write("seal.json", dict(files={p.relative_to(ROOT).as_posix(): sha(p)
        for p in sorted(OUT.iterdir()) if p.is_file()}, appendix_only=True,
        original_source_and_run_seals_unchanged=True))
    print(json.dumps(dict(postmortem_verified=True, original_passed=False,
        cumulative_seconds=740, remaining_seconds=1060, counts=counts,
        seconds=time.perf_counter()-START)))


if __name__ == "__main__":
    main()
