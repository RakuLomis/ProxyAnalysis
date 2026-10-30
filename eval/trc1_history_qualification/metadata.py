"""FR1 A/B metadata qualification only; no native or scientific payload reads.

All historical inputs are supplied by an already authenticated reader.  The
only historical executable is the exact pinned scalar selector, run with a
minimal standard-library common adapter.  No scientific formula is copied.
"""
from __future__ import annotations

import builtins
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import types


def _absolute(path):
    """Lexical normalization only; historical authentication belongs to reader.

    Do not call resolve(): Windows strict path resolution is unavailable in this
    environment, and non-strict resolution would not authenticate physical
    identity. The reader must authenticate every historical input separately.
    """
    return Path(os.path.abspath(os.fspath(path)))


def require(value, message):
    if not value:
        raise RuntimeError("FR1 metadata: " + message)


def _hex(value):
    return isinstance(value, str) and len(value) == 64 and all(
        x in "0123456789abcdef" for x in value)


def validate_identity(record, role, fold, kernel, candidate, delta):
    expected = dict(role_id=role["id"], kind=role["kind"], fold=fold,
                    K=kernel, candidate_id=candidate, repeat=False, t=4.,
                    held_used_for_fit=False)
    require(all(record.get(k) == v for k, v in expected.items()),
            "endpoint identity/t/repeat/held mismatch")
    require(record.get("delta") == delta, "endpoint delta mismatch")
    require(_hex(record.get("training_fingerprint")) and
            _hex(record.get("row_fingerprint")), "invalid endpoint fingerprints")
    require(_hex(record.get("sha256")), "missing endpoint payload SHA authority")
    proof = record.get("optimizer", {})
    require(proof.get("accepted") is True and proof.get("t") == 4. and
            proof.get("dimensions") == 167 and proof.get("dtype") == "float64"
            and proof.get("device") == "cuda:0", "original numeric declaration")
    require(all(isinstance(proof.get(k), (int, float)) and
                not isinstance(proof.get(k), bool) and math.isfinite(proof[k]) and
                0 <= proof[k] <= gate for k, gate in
                (("max_gradient", 1e-5), ("objective_replay_error", 1e-10),
                 ("gradient_replay_error", 1e-10))), "original numeric gate metadata")


def validate_masses(stats):
    require(stats.get("t") == 4. and stats.get("M") == 8 and
            stats.get("beta") == .1, "small slot constants")
    expected = [1/3, .3, 1/30, 1/3]
    for key in ("slot_masses", "observed_slot_masses"):
        values = stats.get(key, [])
        require(len(values) == 4 and all(abs(a-b) <= 1e-12
                    for a, b in zip(values, expected)), "small slot mass mismatch")
    for key in ("class_masses", "observed_class_masses"):
        values = stats.get(key, [])
        require(len(values) == 6 and all(abs(v-1/6) <= 1e-12 for v in values),
                "class mass mismatch")


def validate_component_set(receipt, barrier, records):
    require(isinstance(receipt, dict) and receipt.get("passed") is True,
            "complete receipt is mandatory")
    require(isinstance(barrier, dict) and barrier.get("passed") is True and
            barrier.get("models_before_held") is True,
            "complete pre-held barrier is mandatory")
    require(isinstance(records, list) and
            [v.get("candidate_id") for v in records] == list(range(25)),
            "25 complete candidate identities mandatory")


def mutation_tests():
    """Pure synthetic schema rejection; never writes historical artifacts."""
    role = dict(id="fixture", kind="source")
    delta = [0.] * 12
    record = dict(role_id="fixture", kind="source", fold=0, K="P",
        candidate_id=0, repeat=False, t=4., held_used_for_fit=False, delta=delta,
        training_fingerprint="a"*64, row_fingerprint="b"*64, sha256="c"*64,
        optimizer=dict(accepted=True, t=4., dimensions=167, dtype="float64",
            device="cuda:0", max_gradient=0., objective_replay_error=0.,
            gradient_replay_error=0.))
    validate_identity(record, role, 0, "P", 0, delta)
    results = []
    mutations = dict(role_id="wrong", kind="outer", fold=1, K="G",
        candidate_id=1, repeat=True, t=1., held_used_for_fit=True,
        delta=[.125] + [0.] * 11, training_fingerprint="bad",
        row_fingerprint="bad", sha256="bad")
    for key, replacement in mutations.items():
        changed = copy.deepcopy(record); changed[key] = replacement
        try:
            validate_identity(changed, role, 0, "P", 0, delta)
        except RuntimeError:
            results.append(dict(case="endpoint_"+key, rejected=True))
        else:
            raise RuntimeError("Mutation not rejected: " + key)
    stats = dict(t=4., M=8, beta=.1, slot_masses=[1/3, .3, 1/30, 1/3],
        observed_slot_masses=[1/3, .3, 1/30, 1/3], class_masses=[1/6]*6,
        observed_class_masses=[1/6]*6)
    validate_masses(stats)
    changed = copy.deepcopy(stats); changed["observed_slot_masses"][0] += .01
    try:
        validate_masses(changed)
    except RuntimeError:
        results.append(dict(case="training_mass", rejected=True))
    else:
        raise RuntimeError("Training mass mutation not rejected")
    fixture_records = [dict(candidate_id=i) for i in range(25)]
    fixture_receipt = dict(passed=True)
    fixture_barrier = dict(passed=True, models_before_held=True)
    validate_component_set(fixture_receipt, fixture_barrier, fixture_records)
    for case, changed_receipt, changed_barrier, changed_records in (
            ("missing_candidate", fixture_receipt, fixture_barrier, fixture_records[:-1]),
            ("missing_receipt", None, fixture_barrier, fixture_records),
            ("missing_barrier", fixture_receipt, None, fixture_records)):
        try:
            validate_component_set(changed_receipt, changed_barrier, changed_records)
        except RuntimeError:
            results.append(dict(case=case, rejected=True))
        else:
            raise RuntimeError("Missing component mutation not rejected: " + case)
    return dict(passed=True, cases=results, historical_files_modified=0)


def _selector(source, expected, contract, oldrun):
    raw = source.encode("utf-8") if isinstance(source, str) else source
    require(hashlib.sha256(raw).hexdigest() == expected,
            "old scalar selector source SHA differs")
    captures = []
    adapter = types.ModuleType("common")
    adapter.require = require
    adapter.contract = lambda: contract
    adapter.OUT = oldrun
    adapter.write = lambda path, obj: captures.append((str(path), obj))
    original_import = builtins.__import__

    def controlled_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "common":
            return adapter
        require(name in {"math", "__future__"}, "selector unexpected import")
        return original_import(name, globals, locals, fromlist, level)

    safe_builtins = dict(vars(builtins)); safe_builtins["__import__"] = controlled_import
    namespace = dict(__name__="fr1_authenticated_scalar_selector",
                     __builtins__=safe_builtins)
    exec(compile(raw.decode("utf-8-sig"), "authenticated-old-selection.py", "exec"),
         namespace)
    return namespace["select_role"], captures


def scan(root, oldrun, outputroot, guard, authorized_read_json):
    """Inventory 62 complete units and re-evaluate 7 existing scalar choices.

    ``authorized_read_json`` enforces exact inherited SHA authorization; its
    ``read_text`` and ``read_source`` attributes do the same for the already
    sealed execution journal and selector source.  No tensor is opened here.
    """
    root, oldrun, outputroot = map(_absolute, (root, oldrun, outputroot))
    require(oldrun.is_relative_to(root) and outputroot.is_relative_to(root) and
            not outputroot.is_relative_to(oldrun), "output ownership")
    reader = authorized_read_json

    def rel(path):
        return _absolute(path).relative_to(root).as_posix()

    def read(path):
        guard()
        value = reader(Path(path))
        require(isinstance(value, dict), "control JSON must be an object: " + str(path))
        return value

    def save(name, obj):
        guard()
        path = outputroot / "metadata" / name
        require(_absolute(path).is_relative_to(outputroot), "new output escape")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(obj, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
            stream.write("\n")

    worker_seal = read(oldrun / "seal.json")
    files = worker_seal["files"]
    contract = read(oldrun / "manifests/contract.json")
    recovery = read(oldrun / "recovery-contract.json")
    roles = {v["id"]: v for v in contract["source_tasks"] + contract["roles"]}
    library = contract["candidates"]
    require(len(library) == 25, "fixed25 contract missing")
    fit_rows = read(oldrun / "closeout/fit-records.json")["records"]
    fit_index = {}
    for fit in fit_rows:
        key = tuple(fit.get(k) for k in ("role_id", "fold", "K", "candidate_id"))
        require(key not in fit_index and fit.get("state") == "accepted"
                and fit.get("repeat") is False and fit.get("t") == 4.,
                "fit lifecycle duplicate/unaccepted")
        fit_index[key] = fit
    registry = read(oldrun / "reuse/engineering-primary-registry.json")
    registered = {v["path"]: v for v in registry["records"]}
    require(len(registered) == 192 and registry.get("main_candidates") == 192,
            "engineering inventory is not 192 unique main models")
    journal_path = oldrun / "audits/execution-boundaries.jsonl"
    journal = reader.read_text(journal_path)
    journal = journal.decode("utf-8-sig") if isinstance(journal, bytes) else journal
    events = [json.loads(line) for line in journal.splitlines() if line.strip()]
    require(all(events[i]["event_seq"] < events[i+1]["event_seq"]
                for i in range(len(events)-1)), "original journal ordering")
    completed_json, held, fitted, model_checks = {}, {}, {}, {}
    for event in events:
        guard()
        if event.get("event") == "JSON_completed":
            completed_json.setdefault(event.get("path"), []).append(event["event_seq"])
        if event.get("event") == "access_event" and event.get("purpose") == "held-C-risk":
            scope = event.get("active_scope", {})
            key = (scope.get("role_id"), scope.get("fold"), scope.get("K"))
            held.setdefault(key, []).append(event["event_seq"])
        if event.get("event") == "access_event" and event.get("purpose") == "P3-candidate-model-seal":
            scope = event.get("active_scope", {})
            key = (scope.get("role_id"), scope.get("fold"), scope.get("K"))
            require(scope.get("released") is False, "candidate check after held release")
            model_checks.setdefault(key, []).append(dict(path=event["path"],
                event_seq=event["event_seq"]))
        if event.get("event") == "fit_completed":
            key = tuple(event.get(k) for k in ("role_id", "fold", "K", "candidate_id"))
            require(key not in fitted, "duplicate original fit completion event")
            fitted[key] = event["event_seq"]
    receipts = []
    receipt_paths = sorted(root / name for name in files if
        name.startswith(rel(oldrun / "P3/folds") + "/") and name.endswith("/receipt.json"))
    require(len(receipt_paths) == 62, "62 complete receipt coverage changed")
    endpoints, units, used_engineering, seen_fits = [], [], set(), set()
    for receipt_path in receipt_paths:
        guard(); receipt = read(receipt_path)
        role_id, fold, kernel = (receipt[k] for k in ("role_id", "fold", "K"))
        role = roles[role_id]; directory = receipt_path.parent
        require(receipt.get("passed") is True and receipt.get("kind") == role["kind"]
                and receipt.get("main_candidates") == receipt.get("training_feasible")
                == receipt.get("jointly_available") == 25, "whole unit feasibility coverage")
        require(all(receipt.get(k) == 0 for k in
            ("query_reads", "H_reads", "target_U_training_numeric_reads")) and
            receipt.get("held_before_model_seal") is False,
            "whole unit data boundary declaration")
        scope = read(directory / "scope.json")
        fold_info = next(v for v in role["C_folds"] if v["index"] == fold)
        require(scope.get("role_id") == role_id and scope.get("fold_index") == fold
                and scope.get("global_content_exclusion") is True
                and scope.get("held_contents") == fold_info["held_contents"]
                and scope.get("C_train_contents") == fold_info["train_contents"]
                and not set(scope["held_contents"]) & set(scope["source_contents"])
                and scope.get("t") == 4. and scope.get("regularization") == .0025,
                "scope/content exclusion/coordinates")
        require(_hex(scope.get("mu_sha256")) and _hex(scope.get("scale_sha256"))
                and _hex(scope.get("fingerprint")), "scope coordinate fingerprint")
        stats = read(directory / "slot-smallstats.json"); validate_masses(stats)
        cloud = read(directory / "source-cloud-audits.json")
        key_string = "TRC1-fold-v1|" + role_id + "|fold=" + str(fold)
        require(cloud.get("key") == receipt.get("source_cloud_key") == key_string
                and cloud.get("purpose") == receipt.get("source_cloud_purpose")
                == "classification-train", "source cloud key/purpose")
        require(len(cloud.get("ordered_visits", [])) == receipt["source_parents"]
                and all(v.get("key") == key_string and v.get("purpose") ==
                    "classification-train" and v.get("views") == 8 and
                    v.get("zero_replay", {}).get("passed") is True
                    for v in cloud["ordered_visits"]), "ordered source cloud metadata")
        status_path = oldrun / "P3/candidate-status" / role_id / kernel / f"fold-{fold}.json"
        status = read(status_path)
        require(status.get("registered_before_any_fit") is True and
                sorted(map(int, status["status"])) == list(range(25)) and
                all(v.get("feasible") is True for v in status["status"].values()),
                "registered candidate status coverage")
        sealed_path = directory / "training-candidates-sealed.json"
        sealed = read(sealed_path)
        require(sealed.get("before_held_release") is True and sealed.get("passed") is True
                and sealed.get("records") == receipt["main_records"] and
                sealed.get("training_feasible_candidate_ids") == list(range(25)),
                "all candidate pre-held seal records")
        barrier_path = oldrun / "P3/held-barriers" / role_id / f"fold-{fold}" / kernel / "complete.json"
        barrier = read(barrier_path)
        require(barrier.get("passed") is True and barrier.get("models_before_held") is True
                and barrier.get("candidate_ids") == list(range(25)), "held barrier coverage")
        ordering_key = (role_id, fold, kernel)
        held_seq = min(held[ordering_key])
        original_checks = model_checks.get(ordering_key, [])
        require(len(original_checks) == 25 and all(v["event_seq"] < held_seq
                for v in original_checks), "original all25 model checks before held read")
        records = receipt["main_records"]
        validate_component_set(receipt, barrier, records)
        require(len({v["row_fingerprint"] for v in records}) == 1,
                "candidate row composition fingerprint changed within unit")
        require({v["path"] for v in original_checks} == {v["path"] for v in records},
                "original model check payload identities")
        require([v["candidate_id"] for v in records] == list(range(25)) and
                [v["candidate_id"] for v in receipt["scores"]] == list(range(25))
                and all(v["available"] is True for v in receipt["scores"]),
                "all25 records and score order")
        for record in records:
            guard(); candidate = record["candidate_id"]
            validate_identity(record, role, fold, kernel, candidate, library[candidate]["delta"])
            sidecar_path = root / record["sidecar"]; sidecar = read(sidecar_path)
            validate_identity(sidecar, role, fold, kernel, candidate, library[candidate]["delta"])
            require(all(sidecar.get(k) == record.get(k) for k in
                ("sha256", "optimizer", "training_fingerprint", "row_fingerprint",
                 "source_training_key")), "sidecar/receipt inconsistency")
            require(record.get("source_training_key") == key_string and
                barrier["files"].get(record["path"]) == record["sha256"],
                "barrier payload SHA and source key")
            materials = read(directory / f"candidate-{candidate}-materials.json")
            provenance = materials["provenance"]
            require(materials["candidate_id"] == candidate and materials["K"] == kernel
                and all(materials[k] == record[k] == provenance[k]
                    for k in ("training_fingerprint", "row_fingerprint"))
                and provenance["global_scope_fingerprint"] == scope["fingerprint"]
                and provenance["role_id"] == role_id and provenance["fold_index"] == fold
                and provenance["relation"] == kernel and provenance["t"] == 4.
                and provenance["M"] == 8 and provenance["beta"] == .1
                and all(provenance.get(k) == 0 for k in ("H_reads", "held_numeric_reads",
                    "source_query_reads", "target_U_training_numeric_reads")),
                "candidate material/provenance mismatch")
            physical = record.get("reused") is True
            fit_key = (role_id, fold, kernel, candidate)
            if physical:
                require(record["path"] in registered and record.get("inherited_not_new_fit") is True,
                        "foreign model is not exact registered engineering candidate")
                original = registered[record["path"]]
                require(all(original[k] == record[k] for k in
                    ("sha256", "training_fingerprint", "row_fingerprint", "role_id",
                     "fold", "K", "candidate_id")), "engineering registry mismatch")
                require(fit_key not in fit_index, "engineering reuse counted as new fit")
                used_engineering.add(record["path"])
            else:
                require(fit_key in fit_index and fit_key in fitted and
                        fitted[fit_key] < min(v["event_seq"] for v in original_checks),
                        "new fit missing/preheld chronology")
                fit = fit_index[fit_key]
                require(fit["optimizer"] == record["optimizer"] and
                        fit["training_fingerprint"] == record["training_fingerprint"],
                        "fit-record/endpoint mismatch")
                seen_fits.add(fit_key)
            endpoints.append(dict(role_id=role_id, kind=role["kind"], fold=fold, K=kernel,
                candidate_id=candidate, delta=record["delta"], t=4., repeat=False,
                payload_path=record["path"], expected_payload_sha256=record["sha256"],
                sidecar_path=record["sidecar"], materials_path=rel(directory / f"candidate-{candidate}-materials.json"),
                source_receipt=rel(receipt_path), barrier_path=rel(barrier_path),
                origin="engineering_actual_replay" if physical else "Full-RR1_new_accepted",
                training_fingerprint=record["training_fingerprint"],
                row_fingerprint=record["row_fingerprint"], scope_fingerprint=scope["fingerprint"],
                mu_sha256=scope["mu_sha256"], scale_sha256=scope["scale_sha256"],
                metadata_compatible=True, numeric_replay_performed=False,
                numeric_qualification_pending=True, directly_consumable=False))
        units.append(dict(role_id=role_id, K=kernel, fold=fold, metadata_passed=True,
            source_receipt=rel(receipt_path), candidate_count=25,
            original_event_sequence=dict(first_model_check=min(v["event_seq"] for v in original_checks),
                last_model_check=max(v["event_seq"] for v in original_checks),
                first_held_read=held_seq), historical_order_not_recreated=True,
            direct_candidate_seal_and_barrier_write_events_available=False,
            barrier_write_order_evidence="original authenticated source plus frozen marker and model-check journal, not newly reconstructed timestamps",
            scope_fingerprint=scope["fingerprint"], numeric_replay_performed=False))
        receipts.append(receipt)
    require(len(endpoints) == 1550 and len(seen_fits) == len(fit_index) == 1502
            and len(used_engineering) == 48, "1550=1502+48 reconciliation")
    old_selector = "eval/task_risk_consistency_control_full_rr1/selection.py"
    selector_sha = recovery["code_sha256"][old_selector]
    selector_source = reader.read_source(root / old_selector, selector_sha)
    select, captures = _selector(selector_source, selector_sha, contract, oldrun)
    selection_paths = sorted(root / p for p in files if p.startswith(rel(oldrun / "P3/selection") + "/")
        and p.endswith("/choices.json"))
    require(len(selection_paths) == 7, "seven selection receipts changed")
    selections = []
    for path in selection_paths:
        guard(); old = read(path); role = roles[old["role_id"]]
        subset = [r for r in receipts if r["role_id"] == role["id"]]
        before = len(captures); fresh = select(role, subset)
        require(fresh == old and len(captures) == before+1 and captures[-1][1] == old,
                "all scalar selection fields must replay identically")
        selections.append(dict(role_id=role["id"], passed=True, all_fields_equal=True,
            choices=old["choices"], original_path=rel(path), selector_sha256=selector_sha,
            original_scientific_function_executed=True, native_imported=False,
            query_or_H_reads=0))
    summary = dict(passed=True, version="TRC1-history-qualification-metadata-A-B-only-v1",
        complete_units=62, candidates=1550, new_historical_accepted=1502,
        actual_historical_engineering_reuse=48, registered_engineering_inventory=192,
        registered_engineering_not_yet_used=144, original_selections_replayed=7,
        metadata_qualification="B-declared compatibility only; A payload rawhash belongs to independent R4",
        independent_R4_payload_rawhash_required=True,
        payloads_deserialized=0, native_imports=0, model_or_kernel_loaded=0,
        numeric_replay_performed=False, directly_consumable_endpoints=0,
        numeric_qualification_pending=1550, new_training_calls=0,
        query_H_or_target_U_numeric_reads=0, source_journal_events=len(events),
        original_audit_gaps_preserved=True, historical_sequence_not_backfilled=True,
        incomplete_63rd_unit_inherited=False, scientific_full_coverage_passed=False,
        original_run_stopped=True, full_run_started=False)
    save("endpoint-inventory.json", dict(summary, records=endpoints))
    save("whole-units.json", dict(passed=True, records=units))
    save("selection-replay.json", dict(passed=True, count=7, records=selections))
    save("pending-numerical-replay.json", dict(passed=True, pending=1550,
        numeric_replay_performed=False, records=endpoints))
    save("mutation-tests.json", mutation_tests())
    save("summary.json", summary)
    return summary
