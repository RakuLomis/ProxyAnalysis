"""Pure standard-library full-C metadata parser. No filesystem or tensor I/O."""
import copy
import hashlib
import json
from pathlib import PurePosixPath


def require(ok, message):
    if not bool(ok):
        raise RuntimeError("TRC1 metadata authority: " + message)


def _digest(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _path(value):
    require(isinstance(value, str) and value and "\\" not in value and ":" not in value,
            "invalid root-relative path")
    require(not value.startswith("/") and all(p not in {"", ".", ".."} for p in value.split("/")),
            "noncanonical or escaping path")
    p = PurePosixPath(value)
    require(p.as_posix() == value, "noncanonical path")
    return p


def resolve_full_metadata(raw, expected_marker_sha256, *, role_id, K, expected_contents,
                          marker_path, payload_path, registered_payload_sha256,
                          authority_chain):
    """Expected marker SHA must come from a previously authenticated parent.

    Authentication occurs before parsing. The caller retains responsibility for
    role/phase capabilities and deriving the expected SHA from trusted parents.
    A missing *payload* index entry can inherit the authenticated marker entry,
    never a hash computed from a current payload or sidecar.
    """
    require(_digest(expected_marker_sha256), "missing authenticated marker SHA")
    require(isinstance(raw, bytes), "marker input must be bytes")
    require(hashlib.sha256(raw).hexdigest() == expected_marker_sha256, "marker SHA mismatch")
    require(K in {"P", "G"}, "unregistered relation")
    role = _path(role_id)
    marker, payload = _path(marker_path), _path(payload_path)
    require(marker.name == "complete.json" and payload.name == "pool.pt"
            and marker.parent == payload.parent, "wrong marker/payload path")
    require(str(marker.parent).endswith("/kernels/" + str(role) + "/" + K),
            "metadata path crosses role or relation")
    require(isinstance(expected_contents, list) and expected_contents
            and expected_contents == sorted(set(expected_contents)), "invalid expected content scope")
    require(isinstance(authority_chain, list) and authority_chain,
            "missing authenticated parent chain")

    def reject_constant(value):
        raise ValueError("nonfinite marker constant: " + value)

    try:
        marker_value = json.loads(raw.decode("utf-8-sig"), parse_constant=reject_constant)
    except (UnicodeError, ValueError) as exc:
        raise RuntimeError("TRC1 metadata authority: invalid marker JSON") from exc
    require(isinstance(marker_value, dict) and marker_value.get("passed") is True,
            "marker not completed")
    require(marker_value.get("task_id") == role_id and marker_value.get("kind") == K,
            "marker role/relation mismatch")
    require(_digest(marker_value.get("input_sha256")), "missing input identity")
    scope = marker_value.get("scope")
    require(isinstance(scope, dict) and scope.get("contents") == expected_contents,
            "marker content scope mismatch")
    files = marker_value.get("files")
    require(isinstance(files, dict) and payload_path in files, "missing exact pool.pt entry")
    pool_sha = files[payload_path]
    require(_digest(pool_sha), "invalid pool.pt SHA")
    if registered_payload_sha256 is not None:
        require(_digest(registered_payload_sha256) and registered_payload_sha256 == pool_sha,
                "pool.pt authority conflict")

    metadata = dict(task_id=role_id, kind=K, input_sha256=marker_value["input_sha256"],
                    scope=copy.deepcopy(scope), sha256=pool_sha)
    authority = dict(role_id=role_id, K=K, fold=None,
        metadata_source="authenticated-complete-marker", metadata_path=marker_path,
        metadata_sha256=expected_marker_sha256, payload_path=payload_path,
        payload_sha256=pool_sha, sidecar=None, sidecar_sha256=None,
        payload_registration="preexisting-index" if registered_payload_sha256 is not None
            else "inherited-authenticated-marker",
        authority_chain=copy.deepcopy(authority_chain))
    return metadata, authority
