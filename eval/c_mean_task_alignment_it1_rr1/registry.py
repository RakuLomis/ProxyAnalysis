"""Read-only inheritance and timing-budget closure for IT1-RR1.

Only historical metadata/certificates and initialization timing tables are read.
This module does not import any experimental runner, torch, or model payload.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

try:
    from .audit import sha, write_json, validate_receipt
except ImportError:
    from audit import sha, write_json, validate_receipt

ARMS = ["P-Align", "P-GroupAlign", "G-Align"]
PENDING = [
    "source/f0/trojan/G2/i0/vmess", "main/f0/trojan/G2/outer",
    "source/f0/vmess/G0/i0/shadowsocks", "main/f0/vmess/G0/outer",
    "source/f0/vmess/G1/i0/shadowsocks", "main/f0/vmess/G1/outer",
    "source/f0/vmess/G2/i0/shadowsocks", "main/f0/vmess/G2/outer",
]
PARENT_ACTIVITY = 4651.995934466395
PARENT_PILOT = 4651.995936966414


def _require(value, message):
    if not value:
        raise RuntimeError(message)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _rel(root, path):
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def _path(root, relative):
    candidate = (Path(root) / relative).resolve()
    _require(candidate.is_relative_to(Path(root).resolve()), "metadata reference escapes workspace")
    return candidate


def _plain(value):
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "tolist"):
        return _plain(value.tolist())
    if hasattr(value, "item"):
        return _plain(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _tables(parent):
    import pandas as pd
    return {name: pd.read_parquet(parent / "timings" / (name + ".parquet"))
            for name in ["arms", "sequences", "pairs", "scope-summary", "setup"]}


def _verify_rows(root, rows, scope_ids, expected_counts):
    _require(len(scope_ids) == len(set(scope_ids)), "duplicate scope ids")
    for name, expected in expected_counts.items():
        _require(len(rows[name]) == expected, "timing coverage mismatch: " + name)
        _require({row["role_id"] for row in rows[name]} == set(scope_ids), "timing scope coverage: " + name)
    for role_id in scope_ids:
        scope = next(row for row in rows["scope-summary"] if row["role_id"] == role_id)
        sequences = [row for row in rows["sequences"] if row["role_id"] == role_id]
        arms = [row for row in rows["arms"] if row["role_id"] == role_id]
        pairs = [row for row in rows["pairs"] if row["role_id"] == role_id]
        _require(len(sequences) == 4 and len(arms) == 12 and len(pairs) == 2, "incomplete scope " + role_id)
        _require({(row["round"], row["version"]) for row in sequences} ==
                 {("AB", "old"), ("AB", "new"), ("BA", "old"), ("BA", "new")}, "sequence membership changed")
        _require(scope["fingerprints_verified"] is True, "unverified scope")
        for seq in sequences:
            selected = [row for row in arms if row["round"] == seq["round"] and row["version"] == seq["version"]]
            _require([row["arm"] for row in selected] == ARMS, "three-arm order changed")
            _require([bool(row["teacher_cache_hit"]) for row in selected] == [False, True, True], "teacher cache policy changed")
            if seq["version"] == "new":
                _require([bool(row["target_cache_hit"]) for row in selected] == [False, False, True], "target cache policy changed")
            _require(seq["fingerprints_verified"] and seq["target_teacher_derived_cache_start_empty"], "sequence evidence incomplete")
            _require(not seq["OS_cache_cleared"], "OS cache policy changed")
            for row in selected:
                cert = _read(Path(root) / "outputs/c-mean-task-alignment-20261020/rr1-01/compatibility" / role_id / (row["arm"] + ".json"))
                _require(cert["passed"] and row["fingerprint_verified"], "response certification failed")
                _require(row["fingerprint"] == cert[seq["version"] + "_fingerprint"], "response fingerprint mismatch")
        by_round = {row["round"]: row for row in pairs}
        for round_name in ("AB", "BA"):
            pair = by_round[round_name]
            selected = {row["version"]: row for row in sequences if row["round"] == round_name}
            _require(pair["old_seconds"] == selected["old"]["seconds"] and
                     pair["new_seconds"] == selected["new"]["seconds"], "pair times mismatch")
            _require(abs(pair["signed_delta"] - (pair["new_seconds"] - pair["old_seconds"])) < 1e-10, "signed increment changed")
        expected_h = max(0.0, by_round["AB"]["signed_delta"], by_round["BA"]["signed_delta"])
        _require(scope["h_seconds"] == expected_h, "net overhead formula changed")


def register(root, out, doc, run_id):
    root, out, doc = Path(root), Path(out), Path(doc)
    previous = root / "outputs/c-mean-task-alignment-20261020/rr1-it1-01"
    c1 = root / "outputs/c-mean-task-alignment-20261020/rr1-c1-01"
    rr1 = root / "outputs/c-mean-task-alignment-20261020/rr1-01"
    _require(not (out / "manifests/contract.json").exists(), "no implicit rerun or clock reset")
    ledger = _read(previous / "cost-ledger.json")
    _require(abs(ledger["activity_seconds"] - PARENT_ACTIVITY) < 1e-9 and
             abs(ledger["pilot_seconds"] - PARENT_PILOT) < 1e-9, "parent final accounting changed")
    historical = _read(previous / "manifests/post-stop-review.json")
    _require(historical["IT2_access_log_missing"] and not historical["accounted_activity_cap_passed"], "old audit/overrun record changed")
    preserved = dict(_read(previous / "manifests/parent-stops-preserved.json")["files"])
    verified_metadata = {}
    for name, expected in preserved.items():
        _require(sha(_path(root, name)) == expected, "inherited parent metadata conflict: " + name)
        verified_metadata[name] = expected
    for run in ["run-01", "rr1-01", "rr1-c1-01", "rr1-it1-01"]:
        index = root / "outputs/c-mean-task-alignment-20261020" / run / "manifests/execution-code.json"
        for name, expected in _read(index)["files"].items():
            _require(sha(_path(root, name)) == expected, "parent execution source changed: " + name)
            preserved[name] = expected
            verified_metadata[name] = expected
        preserved[_rel(root, index)] = sha(index)
    marker_path = c1 / "compatibility/complete.json"
    marker = _read(marker_path)
    _require(marker["endpoint_count"] == 72 and marker["pending"] == 0, "72 LR compatibility proof missing")
    for name, expected in marker["files"].items():
        _require(sha(_path(root, name)) == expected, "C1 compatibility seal changed: " + name)
        preserved[name] = expected
        verified_metadata[name] = expected
    # Keep the existing payload authorization index without repeating the already
    # completed 10,800-payload audit. Runtime checked() still verifies used files.
    legacy_index = rr1 / "manifests/legacy-assets.json"
    inherited_assets = _read(legacy_index)["files"]
    preserved[_rel(root, legacy_index)] = sha(legacy_index)
    verified_metadata[_rel(root, legacy_index)] = sha(legacy_index)
    for name, expected in inherited_assets.items():
        _require(name not in preserved or preserved[name] == expected, "asset proof identity conflict")
        preserved[name] = expected
    for path in previous.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".json", ".jsonl", ".parquet"}:
            preserved[_rel(root, path)] = sha(path)
            verified_metadata[_rel(root, path)] = preserved[_rel(root, path)]
    for path in (root / "docs/c-mean-task-alignment/rr1/it1").glob("*.md"):
        preserved[_rel(root, path)] = sha(path)
        verified_metadata[_rel(root, path)] = preserved[_rel(root, path)]
    qualification = _read(c1 / "manifests/recovery-qualification.json")
    _require(qualification["qualified_endpoints"] == 72 and qualification["pending"] == 0,
             "inherited LR qualification incomplete")
    old_contract = _read(previous / "manifests/contract.json")
    pending = _read(previous / "manifests/pending.json")
    _require(pending["scope_ids"] == PENDING and pending["completed_scopes"] == 16, "fixed pending eight changed")
    all_ids = old_contract["role_ids"]
    reused = [role for role in all_ids if role not in PENDING]
    tables = _tables(previous)
    _require([len(tables[name]) for name in ["scope-summary", "pairs", "sequences", "arms"]] == [16, 32, 65, 195], "historical coverage changed")
    rows = {name: _plain(frame[frame.role_id.isin(reused)].to_dict("records")) for name, frame in tables.items()}
    _verify_rows(root, rows, reused, {"scope-summary": 16, "pairs": 32, "sequences": 64, "arms": 192, "setup": 16})
    orphan_seq = _plain(tables["sequences"][~tables["sequences"].role_id.isin(reused)].to_dict("records"))
    orphan_arms = _plain(tables["arms"][~tables["arms"].role_id.isin(reused)].to_dict("records"))
    _require(len(orphan_seq) == 1 and orphan_seq[0]["role_id"] == PENDING[0]
             and orphan_seq[0]["version"] == "old" and orphan_seq[0]["round"] == "AB"
             and len(orphan_arms) == 3, "orphan historical sequence identity conflict")
    reuse = dict(run_id=run_id, measured_in_run=_rel(root, previous), reused_scope_ids=reused,
                 table_sources={name: dict(path=_rel(root, previous / "timings" / (name + ".parquet")),
                                               sha256=sha(previous / "timings" / (name + ".parquet"))) for name in tables},
                 rows=rows, counts=dict(scopes=16, pairs=32, sequences=64, builds=192),
                 historical_access_audit_complete=False, missing_access_log_reconstructed=False,
                 provenance="historical numerical evidence reused; historical runtime access gap retained")
    write_json(out / "manifests/reuse-16.json", reuse)
    write_json(out / "manifests/orphan-excluded.json", dict(sequences=orphan_seq, arms=orphan_arms,
               included_in_effective_totals=False, cross_process_pairing=False))
    write_json(out / "manifests/parent-stops-preserved.json", dict(passed=True, files=preserved,
               inherited_asset_count=len(inherited_assets), inherited_asset_hashes_not_rehashed=True,
               verified_metadata_count=len(verified_metadata), old_stops_preserved=True,
               historical_access_audit_complete=False))
    write_json(out / "manifests/preserved.json", dict(passed=True, files=preserved,
               verified_metadata_files=verified_metadata,
               inherited_asset_hashes_not_rehashed=True, old_stops_preserved=True))
    if out.name=='it1-rr1-02':
        attempt=root/'outputs/c-mean-task-alignment-20261020/it1-rr1-01'
        for path in attempt.rglob('*'):
            if path.is_file():
                preserved[_rel(root,path)]=sha(path)
                verified_metadata[_rel(root,path)]=preserved[_rel(root,path)]
        snapshots=out/'parents/attempt01-source'
        prior_code=_read(attempt/'manifests/execution-code.json')['files']
        for name,expected in prior_code.items():
            path=snapshots/Path(name).name
            _require(sha(path)==expected,'Initial attempt source snapshot mismatch')
            preserved[_rel(root,path)]=expected
            verified_metadata[_rel(root,path)]=expected
        write_json(out/'manifests/preserved.json',dict(passed=True,files=preserved,
            verified_metadata_files=verified_metadata,inherited_asset_hashes_not_rehashed=True,
            old_stops_preserved=True,initial_engineering_stop_preserved=True))
        write_json(out/'manifests/prior-engineering-stop.json',dict(
            prior_output=_rel(root,attempt),source_snapshots=_rel(root,snapshots),
            reason='Windows sandbox denied cleanup of system TemporaryDirectory; no numerical scopes started',
            repair='Retain synthetic fault resources within registered output; no recursive system temp cleanup',
            prior_attempt_tool_windows_seconds_charged=5.0521388,
            no_cap_reset=True,model_loss_permissions_numeric_gates_unchanged=True))
    if out.name in {'it1-rr1-03','it1-rr1-04','it1-rr1-05'}:
        for n in range(1,int(out.name[-2:])):
            attempt=root/'outputs/c-mean-task-alignment-20261020'/f'it1-rr1-{n:02d}'
            for path in attempt.rglob('*'):
                if path.is_file():
                    preserved[_rel(root,path)]=sha(path)
                    verified_metadata[_rel(root,path)]=preserved[_rel(root,path)]
            snapshots=(root/'outputs/c-mean-task-alignment-20261020'/f'it1-rr1-{n+1:02d}'/
                       'parents'/f'attempt{n:02d}-source')
            for name,expected in _read(attempt/'manifests/execution-code.json')['files'].items():
                path=snapshots/Path(name).name
                _require(sha(path)==expected,'Prior attempt source snapshot mismatch')
                preserved[_rel(root,path)]=expected
                verified_metadata[_rel(root,path)]=expected
        write_json(out/'manifests/preserved.json',dict(passed=True,files=preserved,
            verified_metadata_files=verified_metadata,inherited_asset_hashes_not_rehashed=True,
            old_stops_preserved=True,initial_engineering_stops_preserved=True))
        write_json(out/'manifests/prior-engineering-stop.json',dict(
            prior_attempts=[f'it1-rr1-{n:02d}' for n in range(1,int(out.name[-2:]))],
            reasons=['Sandbox denied system TemporaryDirectory cleanup',
                     'IPC exchange argument name collided with scope kind before first scope admission']+
                    (['Repeated metadata-only Windows resolve() in intent construction; cooperative stop and bounded isolation']
                     if int(out.name[-2:])>=4 else [])+
                    (['Recovered cumulative age was mistakenly tested as current R0-R3 preparation duration; no numerical scope started']
                     if int(out.name[-2:])>=5 else []),
            repairs=['Retain synthetic artifacts within output','Rename IPC event_type formal argument']+
                    (['Precompute invariant path strings once outside immutable numerical timing'] if int(out.name[-2:])>=4 else [])+
                    (['Separate inherited activity from current preparation duration; total900s cap unchanged'] if int(out.name[-2:])>=5 else []),
            prior_activity_seconds_charged=(224.05 if int(out.name[-2:])>=5 else 218.834 if out.name=='it1-rr1-04' else 15.0527917),no_cap_reset=True,
            prior_uncommitted_worker_access_not_reconstructed=True,
            prior_measured_new_scopes=0,model_loss_permissions_numeric_gates_unchanged=True))
    contract = dict(version="CMA1-IT1-RR1-safe-limited-v1", date="2026-10-21", run_id=run_id,
                    approved_plan="plan/CMA1-IT1-RR1-safe-stop-audit-and-limited-resume-plan-20261021.md",
                    role_ids=all_ids, reused_scope_ids=reused, pending_ids=PENDING,
                    rounds=["AB", "BA"], arm_order=ARMS, h_rule=old_contract["h_rule"],
                    activity_cap_seconds=900, cumulative_pilot_cap_seconds=5700,
                    full_cap_seconds=28800, conservative_gate_seconds=23040,
                    parent_activity_seconds=PARENT_ACTIVITY, parent_pilot_seconds=PARENT_PILOT,
                    cooperative_stop_seconds=780, force_stop_seconds=810, report_cutoff_seconds=890,
                    closeout_reserve_seconds=120, new_model_fits_allowed=False,
                    query_H_allowed=False, target_U_numeric_allowed=False,
                    full_restart_allowed=False, historical_access_audit_complete=False,
                    model_loss_permissions_numeric_gates_unchanged=True,
                    source_editing_not_runtime=True, no_clock_reset=True)
    contract["approved_plan_sha256"] = sha(root / contract["approved_plan"])
    write_json(out / "manifests/contract.json", contract)
    write_json(out / "manifests/pending.json", dict(scope_ids=PENDING, completed_scopes=16))
    write_json(out / "manifests/recovery-qualification.json", dict(passed=False, completed_scopes=16,
               pending_scopes=8, historical_access_audit_complete=False, full_restart_allowed=False,
               status="registered_awaiting_fixed_eight"))
    write_json(out / "manifests/execution-code.json", dict(files={_rel(root, path): sha(path)
               for path in (root / "eval/c_mean_task_alignment_it1_rr1").glob("*.py")}))
    return dict(pending_ids=PENDING, reused_scope_ids=reused, parent_activity_seconds=PARENT_ACTIVITY,
                parent_pilot_seconds=PARENT_PILOT, inherited_asset_count=len(inherited_assets),
                verified_metadata_count=len(verified_metadata), scope_ids=all_ids)


def merge_and_estimate(root, out, current_age):
    import pandas as pd
    root, out = Path(root), Path(out)
    reuse = _read(out / "manifests/reuse-16.json")
    contract = _read(out / "manifests/contract.json")
    rows = {name: list(values) for name, values in reuse["rows"].items()}
    new_ids, new_audits = [], []
    for path in sorted((out / "committed/scopes").glob("*.json")):
        package = _read(path)
        role_id = package["summary"]["role_id"]
        _require(role_id in PENDING and role_id not in new_ids, "unexpected/duplicate committed scope")
        receipts = package["receipts"]
        if isinstance(receipts, dict):
            receipts = list(receipts.values())
        _require(len(receipts) >= 4 and all(validate_receipt(item) for item in receipts), "scope audit receipt missing or corrupt")
        _require(all(item["run_id"] == contract["run_id"] for item in receipts), "cross-run audit receipt")
        fresh = {"scope-summary": [package["summary"]], "pairs": package["pairs"],
                 "sequences": package["sequences"], "arms": package["arms"], "setup": [package["setup"]]}
        _verify_rows(root, fresh, [role_id], {"scope-summary": 1, "pairs": 2, "sequences": 4, "arms": 12, "setup": 1})
        for name, values in fresh.items():
            for row in values:
                row.update(measured_in_run=_rel(root, out), historical_access_audit_complete=False,
                           new_scope_access_audit_complete=True)
            rows[name].extend(values)
        new_ids.append(role_id)
        new_audits.append(dict(role_id=role_id, source=_rel(root, path), sha256=sha(path),
                               receipts=receipts, access_audit_complete=True))
    for name, values in rows.items():
        for row in values:
            row.setdefault("measured_in_run", reuse["measured_in_run"])
            row.setdefault("historical_access_audit_complete", False)
            row.setdefault("new_scope_access_audit_complete", False)
        target = out / "timings" / (name + ".parquet")
        target.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(values).to_parquet(target, index=False)
    pd.DataFrame([row for row in rows['scope-summary'] if row['role_id'] in new_ids]).to_parquet(
        out/'timings/new-scope-summary.parquet',index=False)
    pending = [role for role in PENDING if role not in new_ids]
    complete = not pending
    counts = dict(scopes=16 + len(new_ids), pairs=len(rows["pairs"]),
                  sequences=len(rows["sequences"]), builds=len(rows["arms"]))
    if complete:
        _require(counts == dict(scopes=24, pairs=48, sequences=96, builds=288), "merged timing coverage changed")
    write_json(out / "manifests/pending.json", dict(scope_ids=pending, completed_scopes=counts["scopes"]))
    write_json(out / "audits/new-scope-receipts.json", dict(scopes=new_audits,
               new_scope_access_audit_complete=complete, historical_access_audit_complete=False,
               proof_scope="observed API journal, not OS-wide read proof"))
    age = float(current_age)
    activity, pilot = PARENT_ACTIVITY + age, PARENT_PILOT + age
    result = dict(version="CMA1-IT1-RR1-estimate-v1", complete=complete, counts=counts,
                  pending_ids=pending, new_scope_ids=new_ids, reused_scope_ids=reuse["reused_scope_ids"],
                  activity_seconds=activity, timing_seconds=age, pilot_seconds=pilot,
                  old_full_cap_hours=8, old_conservative_gate_hours=6.4,
                  target_init_inputs_complete=complete, registered_estimate_inputs_complete=complete,
                  historical_16_scope_access_audit_complete=False,
                  new_8_scope_access_audit_complete=complete, all_runtime_components_measured=False,
                  new_model_fits=0, full_restart_allowed=False, budget_revision_approved=False,
                  accounting_observation="merge_and_estimate invocation; final ledger includes subsequent closeout",
                  gates=dict(activity_within15min=age < 900, cumulative_pilot_within95min=pilot < 5700,
                             cumulative_full_activity_within8h=activity < 28800))
    if complete:
        base = pd.read_parquet(root / "outputs/c-mean-task-alignment-20261020/rr1-c1-01/budget/per-scope-costs.parquet")
        summary = pd.DataFrame(rows["scope-summary"])
        costs = base.merge(summary[["role_id", "h_seconds"]], on="role_id", validate="one_to_one")
        _require(len(costs) == 24, "budget role coverage changed")
        costs["total_seconds"] = costs.base_total_seconds + costs.h_seconds
        budget_dir = out / "budget"
        budget_dir.mkdir(parents=True, exist_ok=True)
        costs.to_parquet(budget_dir / "role-costs.parquet", index=False)
        D, extra, details = 0.0, 0.0, []
        for kind, remaining, total in [("source", 108, 120), ("outer", 48, 60)]:
            subset = costs[costs.kind == kind]
            _require(len(subset) == 12, "twelve scope timing coverage required")
            maximum, hmax = float(subset.total_seconds.max()), float(subset.h_seconds.max())
            contribution, envelope = 1.5 * remaining * maximum, total * hmax
            D += contribution
            extra += envelope
            details.append(dict(kind=kind, pilot_scopes=12, remaining_scopes=remaining,
                                maximum_seconds=maximum, median_seconds=float(subset.total_seconds.median()),
                                maximum_init_increment_seconds=hmax, remaining_seconds=contribution,
                                diagnostic_increment_envelope_seconds=envelope))
        reserve = 1800 + 0.25 * D
        remaining = D + reserve
        registered = activity + remaining
        envelope = registered + extra
        requested = math.ceil((envelope / 3600 / 0.8) * 2) / 2
        result.update(D_seconds=D, reserve_seconds=reserve, remaining_seconds=remaining,
                      remaining_hours=remaining / 3600, envelope_remaining_hours=(remaining + extra) / 3600,
                      registered_total_seconds=registered, registered_total_hours=registered / 3600,
                      diagnostic_extra_envelope_seconds=extra, envelope_total_seconds=envelope,
                      envelope_total_hours=envelope / 3600, budget_minimum_planning_hours=envelope / 3600 / 0.8,
                      budget_requested_hours=requested, new_suggested_gate_hours=0.8 * requested,
                      suggested_additional_hours=requested - activity / 3600, details=details,
                      h_rule="max(0,new_AB-old_AB,new_BA-old_BA)",
                      formula="A_observed+D+(1800+0.25D); D=162max_source(b+h)+72max_outer(b+h)",
                      envelope_note="extra120max_source(h)+60max_outer(h), may overlap reserve; not acceptance gate")
        result["gates"]["old_6p4_hour_estimate_passed"] = registered <= 23040
    else:
        result["gates"]["old_6p4_hour_estimate_passed"] = False
    result["passed"] = False
    status = "timing_inputs_complete_awaiting_full_budget_confirmation" if complete else "limited_timing_stopped_pending"
    result["status"] = status
    write_json(out / "budget/estimate.json", result)
    write_json(out / "manifests/recovery-qualification.json", dict(
        passed=False, timing_inputs_complete=complete, counts=counts, pending_scopes=len(pending),
        historical_access_audit_complete=False, new_8_scope_access_audit_complete=complete,
        budget_gate_passed=result["gates"]["old_6p4_hour_estimate_passed"],
        full_restart_allowed=False, status=status))
    if complete:
        files = {_rel(root, out / "timings" / (name + ".parquet")):
                 sha(out / "timings" / (name + ".parquet")) for name in rows}
        write_json(out / "timings/complete.json", dict(scopes=24, pairs=48, sequences=96, builds=288,
                   files=files, new_model_fits=0, historical_access_audit_complete=False,
                   new_8_scope_access_audit_complete=True, full_experiment_started=False))
    return result


def estimate_only(root, out, current_age):
    """Refresh live-accounting forecast without redoing merge or risk proofs.

    Requires an existing estimate produced by merge_and_estimate. The caller
    writes the final independent qualification after its final ledger commit.
    """
    out = Path(out)
    result = _read(out / "budget/estimate.json")
    age = float(current_age)
    _require(math.isfinite(age) and age >= float(result["timing_seconds"]),
             "accounting age must advance monotonically")
    activity, pilot = PARENT_ACTIVITY + age, PARENT_PILOT + age
    result.update(activity_seconds=activity, timing_seconds=age, pilot_seconds=pilot,
                  accounting_observation="estimate_only invocation; final ledger remains authoritative")
    result["gates"].update(activity_within15min=age < 900,
                           cumulative_pilot_within95min=pilot < 5700,
                           cumulative_full_activity_within8h=activity < 28800)
    if result["complete"]:
        registered = activity + result["remaining_seconds"]
        envelope = registered + result["diagnostic_extra_envelope_seconds"]
        requested = math.ceil(envelope / 3600 / 0.8 * 2) / 2
        result.update(registered_total_seconds=registered, registered_total_hours=registered / 3600,
                      envelope_total_seconds=envelope, envelope_total_hours=envelope / 3600,
                      budget_minimum_planning_hours=envelope / 3600 / 0.8,
                      budget_requested_hours=requested, new_suggested_gate_hours=0.8 * requested,
                      suggested_additional_hours=requested - activity / 3600)
        result["gates"]["old_6p4_hour_estimate_passed"] = registered <= 23040
    result["full_restart_allowed"] = False
    result["passed"] = False
    write_json(out / "budget/estimate.json", result)
    return result
