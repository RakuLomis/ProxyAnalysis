"""Read-only old/new training-cache material comparison; not model certification.

Only already extracted training cache JSON is decoded. Every listed side-file
hash is checked, including opaque raw-field/TLS files, but no capture, query,
model or kernel is read or executed. Equality cannot reconstruct an old model's
missing BEFORE-training source lock.
"""
from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
from time import perf_counter

from . import common as c
from .contract import FIELDS


def canonical_model_records(records):
    """Exact packet order and observed wire fields; IDs only define grouping."""
    c.require(isinstance(records, list) and records, "nonempty selected packet records")
    connections = {}
    rows = []
    for row in records:
        key = row["conn_key"]
        c.require(isinstance(key, str) and key, "named connection grouping")
        if key not in connections:
            connections[key] = len(connections)
        values = row["values"]
        c.require(isinstance(values, dict) and set(values) <= set(FIELDS), "declared 29-field values only")
        c.require(all(isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
                      and int(value) == value for value in values.values()), "finite integer wire-header values")
        observed = sorted(values)
        rows.append(dict(ordinal=int(row["ordinal"]), timestamp_ns=int(row["timestamp_ns"]),
            connection_group=connections[key], direction=int(row["direction"]),
            values={field: int(values[field]) for field in observed}, observed_keys=observed))
    return rows, len(connections)


def _read_side(folder, clock):
    complete_path = folder / "complete.json"
    complete = c.read(complete_path)
    files = complete["files"]
    c.require(set(files) == {"selected", "summary", "raw_fields", "tls_sources"}, "four side artifacts")
    checked_bytes = 0
    for name, reference in files.items():
        clock.guard()
        path = c.ROOT / reference["path"]
        c.require(path.is_relative_to(folder), "side file remains in its cache namespace")
        c.require(c.file_hash(path, clock.guard) == reference["sha256"], "unchanged cache artifact: " + name)
        checked_bytes += c.fs(path).stat().st_size
    selected = c.read(c.ROOT / files["selected"]["path"], files["selected"]["sha256"])
    summary = c.read(c.ROOT / files["summary"]["path"], files["summary"]["sha256"])
    c.require(selected["session_id"] == complete["session_id"]
              and selected["side"] == complete["side"], "side identity in selected source")
    return complete, selected, summary, checked_bytes


def _differences(old_rows, new_rows):
    fields, components, examples = Counter(), Counter(), []
    for index, (old, new) in enumerate(zip(old_rows, new_rows)):
        different = [name for name in ("ordinal", "timestamp_ns", "connection_group", "direction", "observed_keys")
                     if old[name] != new[name]]
        value_fields = [field for field in set(old["values"]) | set(new["values"])
                        if (field in old["values"]) != (field in new["values"])
                        or old["values"].get(field) != new["values"].get(field)]
        components.update(different)
        fields.update(value_fields)
        if (different or value_fields) and len(examples) < 3:
            examples.append(dict(position=index, old_ordinal=old["ordinal"], new_ordinal=new["ordinal"],
                                 changed_components=different, changed_fields=sorted(value_fields)))
    if len(old_rows) != len(new_rows):
        components["record_count"] += abs(len(old_rows) - len(new_rows))
    return dict(changed_fields=dict(sorted(fields.items())), changed_components=dict(sorted(components.items())),
                first_differences=examples)


def compare(old_root=None, new_root=None, *, clock=None):
    clock = c.Clock() if clock is None else clock
    clock.guard()
    started = perf_counter()
    old_root = c.LEGACY_OUT / "input-v2/cache" if old_root is None else Path(old_root).absolute()
    new_root = c.OUT / "cache" if new_root is None else Path(new_root).absolute()
    c.require(old_root != new_root and old_root.is_relative_to(c.LEGACY_OUT)
              and new_root.is_relative_to(c.OUT), "explicit old/new own cache namespaces")
    old_completions = sorted(old_root.glob("*/*/complete.json"))
    c.require(old_completions, "existing historical training-cache side roster")
    rows, checked_bytes = [], 0
    for complete_path in old_completions:
        clock.guard()
        sid, side = complete_path.parent.parent.name, complete_path.parent.name
        c.require(side in ("pre", "post"), "registered numerical side")
        old, old_selected, old_summary, old_bytes = _read_side(complete_path.parent, clock)
        new, new_selected, new_summary, new_bytes = _read_side(new_root / sid / side, clock)
        checked_bytes += old_bytes + new_bytes
        c.require(old["session_id"] == new["session_id"] == sid and old["side"] == new["side"] == side,
                  "same parent and side")
        old_rows, old_connections = canonical_model_records(old_selected["records"])
        new_rows, new_connections = canonical_model_records(new_selected["records"])
        original_qualified = old.get("passed") is True and old_summary.get("passed") is True
        new_qualified = new.get("passed") is True and new_summary.get("passed") is True
        source_equal, window_equal = old["input"] == new["input"], old["window"] == new["window"]
        equal = old_rows == new_rows
        changes = _differences(old_rows, new_rows)
        literal_group_labels_equal = [row["conn_key"] for row in old_selected["records"]] == [
            row["conn_key"] for row in new_selected["records"]]
        rows.append(dict(session_id=sid, side=side, old_qualified=original_qualified,
            old_complete_passed=old.get("passed"), old_summary_passed=old_summary.get("passed"),
            new_qualified=new_qualified, source_equal=source_equal, window_equal=window_equal,
            sampled_model_input_equal=equal, literal_connection_labels_equal=literal_group_labels_equal,
            old_sampled_packets=len(old_rows), new_sampled_packets=len(new_rows),
            old_connections=old_connections, new_connections=new_connections,
            old_canonical_sha256=c.digest(old_rows), new_canonical_sha256=c.digest(new_rows),
            old_complete_observed_receipt=c.desc(complete_path),
            new_complete_observed_receipt=c.desc(new_root / sid / side / "complete.json"),
            old_selected=old["files"]["selected"], new_selected=new["files"]["selected"],
            eligible_for_material_equality=original_qualified and new_qualified and source_equal and window_equal and equal,
            historical_model_source_authenticated=False, **changes))
        clock.progress("engineering-cache-source-comparison", completed_sides=len(rows), planned_sides=len(old_completions))
    qualified = [row for row in rows if row["old_qualified"]]
    corrected = [row for row in rows if not row["old_qualified"]]
    passed = all(row["eligible_for_material_equality"] for row in qualified)
    ledger = c.put(c.OUT / "engineering/source-equivalence-r1-sides.json", rows)
    result = dict(passed=passed, scope="already authorized training-cache sampled model inputs only; no historical model provenance reconstructed",
        old_sides=len(rows), old_qualified_sides=len(qualified),
        source_window_equal_qualified=sum(row["source_equal"] and row["window_equal"] for row in qualified),
        canonical_equal_qualified=sum(row["sampled_model_input_equal"] for row in qualified),
        qualified_material_equal_sides=sum(row["eligible_for_material_equality"] for row in qualified),
        old_unqualified_sides=len(corrected), corrected_unqualified_sides=sum(row["new_qualified"] for row in corrected),
        unqualified_sides=[{key: row[key] for key in ("session_id", "side", "old_complete_passed", "old_summary_passed",
            "new_qualified", "source_equal", "window_equal", "sampled_model_input_equal")} for row in corrected],
        qualified_mismatch_sides=[dict(session_id=row["session_id"], side=row["side"],
            changed_components=row["changed_components"], changed_fields=row["changed_fields"])
            for row in qualified if not row["eligible_for_material_equality"]],
        bytes_hashed=checked_bytes, ledger=ledger, model_endpoints_certified=0,
        old_model_missing_pretraining_source_lock_preserved=True,
        diagnostic_material_equality_is_not_historical_training_certification=True,
        PCAPs_read=0, queries_read=0, training_runs=0, GPU_computation=False,
        full_raw_parquet_tables_decoded=False, seconds=perf_counter() - started,
        cumulative_activity_seconds=clock.activity())
    reference = c.put(c.OUT / "engineering/source-equivalence-r1.json", result)
    return dict(result, reference=reference)


if __name__ == "__main__":
    result = compare()
    print(json.dumps({key: value for key, value in result.items() if key not in ("unqualified_sides", "qualified_mismatch_sides")}, ensure_ascii=False))
