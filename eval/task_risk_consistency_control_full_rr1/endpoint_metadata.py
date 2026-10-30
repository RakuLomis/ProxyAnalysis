"""Pure historical endpoint metadata validation for the TRC1 RR1 interface.

This module deliberately performs no file I/O and imports no numerical runtime.
The caller must authenticate every supplied JSON and expected model digest using
the inherited sealed inventory *before* calling these functions.  Passing this
check certifies declared metadata, not model bytes, training materials, exact
coordinates, or a fresh original-risk/gradient replay.

There are distinct historical parameter namespaces.  ``role['t']`` belongs to
the inherited JA role description; a CC endpoint's regularization is selected
by PQ2 ``choices['Z167-POS']['t']`` and recorded by its top-level sidecar ``t``
and ``optimizer['t']``.  The JA value is provenance, not an equality constraint.
The backend's nested ``optimizer['lbfgs_exit']['t']`` is also not the endpoint t.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


class MetadataValidationError(ValueError):
    """An authenticated historical metadata declaration is inconsistent."""


def _require(condition, message):
    if not condition:
        raise MetadataValidationError(message)


def _mapping(value, name):
    _require(isinstance(value, Mapping), name + " must be a mapping")
    return value


def _number(value, name):
    _require(isinstance(value, (int, float)) and not isinstance(value, bool),
             name + " must be an existing JSON number")
    number = float(value)
    _require(math.isfinite(number), name + " must be finite")
    return number


def _digest(value, name):
    _require(isinstance(value, str) and len(value) == 64
             and all(ch in "0123456789abcdef" for ch in value),
             name + " must be an existing lowercase SHA256")
    return value


def _optional_equal(mapping, field, expected, scope):
    """Check real optional schema fields, without inventing missing ones."""
    if field in mapping:
        _require(mapping[field] == expected,
                 scope + "." + field + " does not match its historical identity")


def validate_endpoint(role, K, choice, sidecar, expected_model_sha):
    """Validate one pre-authenticated CC-P/G-V endpoint metadata declaration.

    ``choice`` is the complete authenticated PQ2 ``choices.json`` object, not a
    t copied out of a different role description.  ``expected_model_sha`` must
    come from the already authenticated historical asset inventory, not from
    hashing the current payload or trusting the sidecar's own declaration.
    """
    role = _mapping(role, "role")
    choice = _mapping(choice, "PQ2 choices")
    sidecar = _mapping(sidecar, "CC sidecar")
    _require(K in ("P", "G"), "Historical endpoint K must be P or G")
    role_id = role.get("id")
    _require(isinstance(role_id, str) and bool(role_id), "Role id is missing")
    _require(role.get("kind") == "outer", "CC historical zero must be an outer role")
    arm = "CC-" + K + "-V"
    selections = _mapping(choice.get("choices"), "PQ2 choices.choices")
    pos = _mapping(selections.get("Z167-POS"), "PQ2 choices.Z167-POS")
    selected_t = _number(pos.get("t"), "PQ2 Z167-POS.t")
    _require(selected_t in (1.0, 4.0), "Historical POS167 endpoint t must be 1 or 4")
    sidecar_t = _number(sidecar.get("t"), "CC sidecar.t")
    optimizer = _mapping(sidecar.get("optimizer"), "CC sidecar.optimizer")
    optimizer_t = _number(optimizer.get("t"), "CC optimizer.t")
    _require(selected_t == sidecar_t == optimizer_t,
             "PQ2-selected, CC-sidecar and optimizer endpoint t disagree")
    _require(sidecar.get("role_id") == role_id and sidecar.get("arm") == arm,
             "Historical CC endpoint role or arm identity differs")
    _require(optimizer.get("accepted") is True,
             "Historical CC optimizer did not declare original acceptance")
    # These fields are present in the historical schema.  They authenticate the
    # declared shape, not the unobserved tensor shape or exact coordinates.
    _require(optimizer.get("dimensions") == 167
             and not isinstance(optimizer.get("dimensions"), bool),
             "Historical CC optimizer dimension differs from POS167")
    for record, name in ((sidecar, "CC sidecar"), (optimizer, "CC optimizer")):
        for field, value in (("role_id", role_id), ("arm", arm),
                             ("kind", role["kind"]), ("K", K),
                             ("dimensions", 167), ("dimension", 167),
                             ("dtype", "float64"), ("device", "cuda:0")):
            _optional_equal(record, field, value, name)
    expected_model_sha = _digest(expected_model_sha, "Inherited expected model SHA")
    model_sha = _digest(sidecar.get("sha256"), "CC declared model SHA")
    _require(model_sha == expected_model_sha,
             "CC declared payload digest differs from inherited asset inventory")
    fingerprint = _digest(sidecar.get("training_fingerprint"),
                          "CC declared training fingerprint")
    rows = sidecar.get("training_rows")
    _require(isinstance(rows, int) and not isinstance(rows, bool) and rows == 2944,
             "Historical outer CC declared training row count differs")
    limits = {"max_gradient": 1e-5, "objective_replay_error": 1e-10,
              "gradient_replay_error": 1e-10}
    original_audit = {}
    for name, upper in limits.items():
        value = _number(optimizer.get(name), "CC optimizer." + name)
        _require(0.0 <= value <= upper,
                 "Historical CC declared original numerical gate failed: " + name)
        original_audit[name] = value
    if "objective" in optimizer:
        original_audit["objective"] = _number(optimizer["objective"], "CC optimizer.objective")
    inherited_role_t = role.get("t")
    if inherited_role_t is not None:
        inherited_role_t = _number(inherited_role_t, "Inherited JA role.t")
    relative_model = ("outputs/context-conditional-channel-20261019/run-01/models/outer/"
                      + role_id + "/" + arm + ".pt")
    selection_path = ("outputs/protocol-positive-quantile-drift-20261019/run-01/selection/"
                      + role_id + "/choices.json")
    return {
        "passed": True, "role_id": role_id, "kind": role["kind"], "K": K,
        "arm": arm, "model_path": relative_model,
        "metadata_path": relative_model[:-3] + ".json",
        "source_selection": selection_path,
        "expected_sha256": expected_model_sha, "expected_t": selected_t,
        "PQ2_selected_t": selected_t, "sidecar_t": sidecar_t,
        "optimizer_endpoint_t": optimizer_t,
        "inherited_JA_role_t": inherited_role_t,
        "JA_role_t_is_not_endpoint_authority": True,
        "JA_role_t_differs": inherited_role_t is not None and inherited_role_t != selected_t,
        "nested_backend_exit_t_is_not_endpoint_authority": True,
        "dimensions": 167, "training_rows": rows,
        "training_fingerprint": fingerprint,
        "historical_declared_original_audit": original_audit,
        "potential_alias": selected_t == 4.0,
        "requires_new_t4_fit": selected_t == 1.0,
        "metadata_only_not_training_risk_or_coordinate_replay": True,
        "payload_loaded": False, "current_payload_sha_verified": False,
        "exact_training_materials_verified": False,
        "exact_mu_scale_t_verified": False,
        "original_risk_gradient_replayed_this_run": False,
        "reuse_numerically_qualified": False,
    }


def aggregate(records, expected_roles=60):
    """Validate complete two-endpoint-per-role coverage without file access."""
    _require(expected_roles == 60, "TRC1 historical outer role contract must remain 60")
    _require(isinstance(records, Sequence) and not isinstance(records, (str, bytes)),
             "Endpoint records must be a sequence")
    _require(len(records) == 120, "Historical outer CC endpoint coverage must be 120")
    roles = {}
    for record in records:
        record = _mapping(record, "endpoint record")
        _require(record.get("passed") is True, "Cannot aggregate a rejected metadata endpoint")
        rid, K = record.get("role_id"), record.get("K")
        _require(isinstance(rid, str) and bool(rid) and K in ("P", "G"),
                 "Aggregate endpoint identity is invalid")
        group = roles.setdefault(rid, {})
        _require(K not in group, "Duplicate historical endpoint role/K")
        group[K] = record
    _require(len(roles) == 60 and all(set(group) == {"P", "G"} for group in roles.values()),
             "Historical metadata must cover both P and G of every outer role")
    counts = {1.0: 0, 4.0: 0}
    role_t_differences = 0
    for rid, group in roles.items():
        a, b = group["P"], group["G"]
        _require(a["expected_t"] == b["expected_t"] and a["expected_t"] in counts,
                 "P/G endpoint regularization differs for role " + rid)
        _require(a["inherited_JA_role_t"] == b["inherited_JA_role_t"],
                 "P/G inherited provenance differs for role " + rid)
        counts[a["expected_t"]] += 1
        role_t_differences += bool(a["JA_role_t_differs"])
    _require(counts == {1.0: 4, 4.0: 56}, "Historical role t counts must remain four t1 / 56 t4")
    potential = sum(record["potential_alias"] for record in records)
    new_t4 = sum(record["requires_new_t4_fit"] for record in records)
    _require(potential == 112 and new_t4 == 8,
             "Historical potential aliases / required new t4 zeros differ")
    return {
        "passed": True, "roles": 60, "endpoints": 120,
        "t4_roles": 56, "t1_roles": 4, "potential_t4_aliases": 112,
        "new_t1_zeros_required": 8, "source_small_new_zeros_required": 24,
        "JA_role_t_differences_are_provenance_not_failures": role_t_differences,
        "metadata_only_not_training_risk_or_coordinate_replay": True,
        "payloads_loaded": 0, "new_fits": 0,
        "original_risk_gradient_replays": 0,
        "numerically_qualified_for_reuse": 0,
    }
