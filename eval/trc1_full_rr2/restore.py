"""RR2 restoration of exact sealed source and candidate declarations.

This module registers metadata only.  Every reusable numerical endpoint still
undergoes the unchanged current-matrix, original-risk replay before consumption.
"""
from __future__ import annotations

import json


OLD = "outputs/task-risk-consistency-control-20261022/full-rr1-01"
OLD_SEAL = "4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae"
QUAL = "outputs/task-risk-consistency-control-20261023/history-qualification-c1-01"
QUAL_FINAL = "07ca5767077f3f693cb12b8ffe0e26f2bf6585e8268705df461c4952cc99af8c"
QUAL_SEAL = "4516964360edd307200ba67d5015e4bd894025572edff124d196adbca94303ae"


def initialize_sources(c):
    from registry import initialize_historical_sources, old_zero_registry

    def pinned(name, digest):
        c.guard()
        c._register({name: digest})
        return c.read_json(c.ROOT / name)

    def inherited(name, mapping):
        c.require(name in mapping, "Missing inherited metadata authorization: " + name)
        return pinned(name, mapping[name])

    # The original helper retains its dependency metadata and scientific-source
    # validation. c.CODE intentionally remains the original frozen RR1 directory.
    parent = initialize_historical_sources(c)
    seal = pinned(OLD + "/seal.json", OLD_SEAL)
    c.require(seal.get("files"), "Old worker seal has no file index")
    manifest = inherited(OLD + "/preverification/reuse-manifest.json", seal["files"])
    c.require(manifest["passed"] is True and len(manifest["files"]) == 1793,
              "Inherited reuse manifest differs from authenticated history")
    c._register(manifest["files"])
    c._register(seal["files"])

    # Follow the completed qualification's two-stage seal; no directory scan or
    # observed payload digest becomes an authorization.
    final = pinned(QUAL + "/final-seal.json", QUAL_FINAL)
    c.require(final["files"].get(QUAL + "/seal.json") == QUAL_SEAL,
              "Qualification final-seal chain differs")
    qualification = inherited(QUAL + "/seal.json", final["files"])
    inventory = inherited(QUAL + "/metadata/endpoint-inventory.json", qualification["files"])
    qualified = {}
    for row in inventory["records"]:
        key = (row["role_id"], row["fold"], row["K"], row["candidate_id"])
        c.require(key not in qualified and row["metadata_compatible"] is True
                  and row["numeric_replay_performed"] is False,
                  "Duplicate or incompatible historical qualification")
        qualified[key] = row
    c.require(len(qualified) == 1550, "Expected 1550 qualified historical declarations")

    records, duplicates = {}, []

    def add(item, origin):
        c.guard()
        key = (item["role_id"], item["fold"], item["K"], item["candidate_id"])
        c.require(key[2] in {"P", "G"} and key[1] in range(4)
                  and key[3] in range(25), "Historical candidate identity invalid")
        sidecar = item.get("sidecar", item["path"].removesuffix(".pt") + ".json")
        meta = c.read_json(c.ROOT / sidecar)
        proof = meta["optimizer"]
        c.require(meta["sha256"] == item["sha256"] == c._ASSETS.get(item["path"])
                  and all(meta[k] == item[k] for k in
                          ("role_id", "fold", "K", "candidate_id", "training_fingerprint", "row_fingerprint"))
                  and meta["repeat"] is False and meta["held_used_for_fit"] is False
                  and meta["t"] == 4.0 and proof["accepted"] is True
                  and proof["max_gradient"] <= 1e-5
                  and proof["objective_replay_error"] <= 1e-10
                  and proof["gradient_replay_error"] <= 1e-10,
                  "Historical endpoint original identity or numerical declaration differs")
        directory = (c.ROOT / sidecar).parent
        materials_path = item.get("materials_path", c.rel(directory / f"candidate-{key[3]}-materials.json"))
        scope_path = item.get("scope_path", c.rel(directory / "scope.json"))
        materials = c.read_json(c.ROOT / materials_path)
        scope = c.read_json(c.ROOT / scope_path)
        c.require(materials["training_fingerprint"] == item["training_fingerprint"]
                  and materials["row_fingerprint"] == item["row_fingerprint"]
                  and materials["provenance"]["global_scope_fingerprint"] == scope["fingerprint"],
                  "Historical endpoint material/scope declaration differs")
        record = dict(item, sidecar=sidecar, optimizer=proof,
                      delta=meta["delta"], repeat=False, accepted=True,
                      held_used_for_fit=False, t=4.0,
                      materials_path=materials_path, scope_path=scope_path,
                      inherited_engineering=True, inherited_not_new_fit=True,
                      exact_current_matrix_replay_required_before_reuse=True,
                      RR2_reuse_origin=origin)
        if key in records:
            before = records[key]
            c.require(all(before[k] == record[k] for k in
                          ("path", "sha256", "training_fingerprint", "row_fingerprint")),
                      "Conflicting duplicate inherited endpoint")
            duplicates.append(key)
        records[key] = record
        return record

    engineering = c.read_json(c.ROOT / OLD / "reuse/engineering-primary-registry.json")
    c.require(engineering["passed"] is True and len(engineering["records"]) == 192,
              "Engineering registry coverage changed")
    for item in engineering["records"]:
        add(item, "engineering-primary")

    receipts = sorted(name for name in seal["files"]
                      if name.startswith(OLD + "/P3/folds/") and name.endswith("/receipt.json"))
    c.require(len(receipts) == 62, "Historical full-run receipt coverage changed")
    seen = set()
    for name in receipts:
        receipt = c.read_json(c.ROOT / name)
        c.require(receipt["passed"] is True and len(receipt["main_records"]) == 25
                  and not receipt["held_before_model_seal"],
                  "Historical fold receipt not accepted")
        for item in receipt["main_records"]:
            record = add(item, "full-RR1-accepted")
            key = (record["role_id"], record["fold"], record["K"], record["candidate_id"])
            q = qualified.get(key)
            c.require(q is not None and q["payload_path"] == record["path"]
                      and q["expected_payload_sha256"] == record["sha256"]
                      and q["training_fingerprint"] == record["training_fingerprint"]
                      and q["row_fingerprint"] == record["row_fingerprint"]
                      and q["source_receipt"] == name,
                      "Historical receipt conflicts with independent qualified inventory")
            c.require(key not in seen, "Duplicate historical full-run candidate")
            seen.add(key)
    c.require(len(seen) == 1550 and len(records) == 1694 and len(duplicates) == 48,
              "Historical candidate union coverage differs")
    c.reuse_candidates = records
    c.old_zero_records = old_zero_registry(c, parent)
    c.write(c.OUT / "reuse/engineering-primary-registry.json", dict(
        passed=True, main_candidates=len(records), historical_engineering_candidates=192,
        historical_full_run_candidates=1550, exact_overlap=48,
        records=[dict(role_id=k[0], fold=k[1], K=k[2], candidate_id=k[3],
                      path=v["path"], sha256=v["sha256"],
                      training_fingerprint=v["training_fingerprint"],
                      row_fingerprint=v["row_fingerprint"]) for k, v in sorted(records.items())],
        new_fits=0, matrix_replay_still_required=True,
        qualified_original_numerical_records=True,
        old_stops_and_audit_gaps_preserved=True,
        foreign_payload_authority="original sealed reuse manifest, never current inventory"))
    c.trace("RR2_historical_candidates_registered", assets=len(c._ASSETS),
            main_candidates=len(records), historical_receipts=len(receipts),
            kernel_payload_loads_by_recovery=0, exact_current_matrix_replay_required=True)
    return parent
