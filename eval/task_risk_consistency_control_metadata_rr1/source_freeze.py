"""Standard-library source freezing for the metadata-only TRC1 repair.

This is a code-integrity interface, not a data-authentication authority.  A
caller must enumerate every direct ``.py`` file in each selected parent
directory.  Freezing does not discover or authorize historical data assets.
After all writers have stopped, persist the manifest and have an independent
process call :func:`verify_snapshot`.  Execute only that process's verified
in-memory bytes; never reimport the same helper from its mutable disk path.
"""

from __future__ import annotations

import builtins
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
from types import MappingProxyType, ModuleType
from typing import Iterable, Mapping


SCHEMA = "trc1-metadata-source-freeze-v1"
_HEX = re.compile(r"^[0-9a-f]{64}$")
_STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")


class SourceFreezeError(RuntimeError):
    """An immutable code-snapshot contract could not be established."""


def _root(root: str | os.PathLike[str]) -> Path:
    # Win32 GetFinalPathNameByHandle (strict resolve) can be denied even when
    # ordinary stat/read access is granted in the managed workspace.  Keep
    # explicit existence/type and junction checks instead of requiring that
    # optional handle API. Digest and before/after stat checks stay unchanged.
    result = Path(root).resolve()
    if not result.is_dir():
        raise SourceFreezeError("source root is not a directory")
    if result.is_symlink() or (hasattr(result, "is_junction") and result.is_junction()):
        raise SourceFreezeError("source root symlinks and junctions are not permitted")
    return result


def _path(root: Path, value: str | os.PathLike[str]) -> tuple[str, Path]:
    raw = Path(value)
    if ".." in raw.parts:
        raise SourceFreezeError("parent traversal is not permitted")
    lexical = raw if raw.is_absolute() else root / raw
    try:
        relative = lexical.relative_to(root)
    except ValueError as exc:
        raise SourceFreezeError("source path escapes root") from exc
    if not relative.parts or any(p in ("", ".", "..") for p in relative.parts):
        raise SourceFreezeError("invalid source path")
    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink() or (hasattr(cursor, "is_junction") and cursor.is_junction()):
            raise SourceFreezeError("source symlinks and junctions are not permitted")
    try:
        resolved = lexical.resolve()
        resolved.relative_to(root)
    except (OSError, ValueError) as exc:
        raise SourceFreezeError("missing or escaping source path") from exc
    if not resolved.is_file() or resolved.suffix.lower() != ".py":
        raise SourceFreezeError("source list must contain regular Python files")
    return relative.as_posix(), resolved


def _stat(path: Path) -> dict[str, int]:
    value = path.stat()
    return {name: int(getattr(value, name)) for name in _STAT_FIELDS}


def _read_stable(path: Path) -> tuple[bytes, dict[str, int]]:
    before = _stat(path)
    payload = path.read_bytes()
    after = _stat(path)
    if before != after or len(payload) != before["st_size"]:
        raise SourceFreezeError("source changed during byte read")
    return payload, after


def _inventory(root: Path, parents: Iterable[str]) -> dict[str, list[str]]:
    result = {}
    for parent in sorted(parents):
        folder = root if parent == "." else root / parent
        if not folder.is_dir():
            raise SourceFreezeError("source directory disappeared")
        entries = []
        for path in folder.iterdir():
            if path.suffix.lower() == ".py":
                key, _ = _path(root, path)
                entries.append(key)
        if len({p.casefold() for p in entries}) != len(entries):
            raise SourceFreezeError("case-colliding source entries")
        result[parent] = sorted(entries)
    return result


def freeze_sources(root: str | os.PathLike[str], list_of_paths: Iterable[str | os.PathLike[str]]) -> dict:
    """Capture an explicit code list after editing has finished.

    The returned JSON-compatible manifest must be independently sealed by its
    caller.  Calling this function is not evidence of data authorization.
    ``.py`` additions/deletions in covered direct parent directories invalidate
    the manifest; unrelated data files and ``__pycache__`` do not enter it.
    """
    base = _root(root)
    normalized = [_path(base, value) for value in list_of_paths]
    keys = [key for key, _ in normalized]
    if not keys or len({key.casefold() for key in keys}) != len(keys):
        raise SourceFreezeError("empty or duplicate explicit source list")
    parents = {Path(key).parent.as_posix() for key in keys}
    inventory = _inventory(base, parents)
    if sorted(p for group in inventory.values() for p in group) != sorted(keys):
        raise SourceFreezeError("explicit source list is not complete for its covered directories")
    records = {}
    for key, path in sorted(normalized):
        payload, signature = _read_stable(path)
        records[key] = {
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size": len(payload),
            "stat": signature,
        }
    if _inventory(base, parents) != inventory:
        raise SourceFreezeError("source file set changed while freezing")
    for key, path in normalized:
        if _stat(path) != records[key]["stat"]:
            raise SourceFreezeError("source changed before freeze completed")
    return {
        "schema": SCHEMA,
        "purpose": "code integrity only; grants no data access",
        "root": str(base),
        "source_files": sorted(keys),
        "source_directories": inventory,
        "files": records,
    }


def verify_snapshot(root: str | os.PathLike[str], manifest: Mapping) -> Mapping[str, bytes]:
    """Verify current code bytes and return an immutable in-memory snapshot.

    Intended to be called in a separate process from the source writers and
    manifest maker.  The caller records process identity and seals the result.
    It must not substitute a fresh manifest when verification fails.
    """
    base = _root(root)
    if manifest.get("schema") != SCHEMA or manifest.get("root") != str(base):
        raise SourceFreezeError("manifest schema/root mismatch")
    listed, files, directories = (manifest.get(k) for k in ("source_files", "files", "source_directories"))
    if not isinstance(listed, list) or not isinstance(files, dict) or not isinstance(directories, dict):
        raise SourceFreezeError("invalid manifest collections")
    if not listed or len({str(p).casefold() for p in listed}) != len(listed) or listed != sorted(listed):
        raise SourceFreezeError("duplicate, empty or unsorted manifest source list")
    if sorted(files) != listed:
        raise SourceFreezeError("manifest file keys differ from explicit source list")
    normalized = [_path(base, value) for value in listed]
    if [key for key, _ in normalized] != listed:
        raise SourceFreezeError("manifest paths are not canonical relative paths")
    parents = {Path(key).parent.as_posix() for key in listed}
    if set(directories) != parents or _inventory(base, parents) != directories:
        raise SourceFreezeError("source directory file-set mismatch")
    snapshot = {}
    for key, path in normalized:
        record = files[key]
        if not isinstance(record, dict) or not _HEX.fullmatch(str(record.get("sha256", ""))):
            raise SourceFreezeError("invalid expected code digest")
        payload, signature = _read_stable(path)
        if signature != record.get("stat") or len(payload) != record.get("size"):
            raise SourceFreezeError("source metadata differs from frozen manifest")
        if hashlib.sha256(payload).hexdigest() != record["sha256"]:
            raise SourceFreezeError("source digest differs from frozen manifest")
        snapshot[key] = payload
    if _inventory(base, parents) != directories:
        raise SourceFreezeError("source file set changed during snapshot verification")
    for key, path in normalized:
        if _stat(path) != files[key]["stat"]:
            raise SourceFreezeError("source changed before snapshot verification completed")
    return MappingProxyType(snapshot)


def exec_verified(snapshot: Mapping[str, bytes], path: str, module_name: str,
                  *, allowed_preloaded: Iterable[str] = ()) -> ModuleType:
    """Execute only verified bytes, without re-reading or reimporting code.

    Imports must be explicitly named and already present in ``sys.modules``.
    This is an accidental-import/race guard, not a sandbox for hostile Python.
    No module is installed in ``sys.modules`` by this function.
    """
    if not isinstance(snapshot, type(MappingProxyType({}))):
        raise SourceFreezeError("execution requires an immutable verified snapshot")
    if path not in snapshot or not isinstance(snapshot[path], bytes):
        raise SourceFreezeError("requested code is absent from verified bytes")
    if not isinstance(module_name, str) or not module_name or module_name in sys.modules:
        raise SourceFreezeError("invalid or already-loaded execution module name")
    permitted = frozenset(allowed_preloaded)
    for name in permitted:
        if not isinstance(name, str) or not isinstance(sys.modules.get(name), ModuleType):
            raise SourceFreezeError("permitted imports must already be loaded modules")

    def frozen_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level or name not in permitted or not isinstance(sys.modules.get(name), ModuleType):
            raise SourceFreezeError("new, relative or unapproved import from frozen helper")
        imported = sys.modules[name]
        if fromlist:
            for member in fromlist:
                if member == "*" or member not in imported.__dict__:
                    raise SourceFreezeError("from-import would resolve unverified code")
            return imported
        top = name.partition(".")[0]
        if top not in permitted or not isinstance(sys.modules.get(top), ModuleType):
            raise SourceFreezeError("dotted import root was not explicitly preloaded")
        return sys.modules[top]

    module = ModuleType(module_name)
    module.__file__ = "<verified:" + path + ">"
    module.__package__ = ""
    safe_builtins = dict(vars(builtins))
    safe_builtins["__import__"] = frozen_import
    module.__dict__["__builtins__"] = safe_builtins
    module.__dict__["__source_sha256__"] = hashlib.sha256(snapshot[path]).hexdigest()
    code = compile(snapshot[path], module.__file__, "exec", dont_inherit=True)
    exec(code, module.__dict__)
    return module


def run_self_tests(tmp_root: str | os.PathLike[str]) -> dict:
    """Run isolated positive/negative tests under a caller-owned output folder.

    Only temporary synthetic Python fixtures are written; no repository
    modules, historical data, numerical packages or training are touched.
    Keep the temporary directory and receipt as an auditable test artifact.
    """
    parent = Path(tmp_root).resolve()
    if not parent.is_dir():
        raise SourceFreezeError("self-test parent is not a directory")
    folder = Path(tempfile.mkdtemp(prefix="source-freeze-tests-", dir=parent))
    fixture = folder / "helper.py"
    fixture.write_text("VALUE = 17\n", encoding="utf-8", newline="\n")
    initial = freeze_sources(folder, ["helper.py"])
    snapshot = verify_snapshot(folder, initial)
    checks = {"positive_snapshot": snapshot["helper.py"] == b"VALUE = 17\n"}

    def rejected(action):
        try:
            action()
        except (SourceFreezeError, FileNotFoundError):
            return True
        return False

    checks["duplicate_rejected"] = rejected(lambda: freeze_sources(folder, ["helper.py", "helper.py"]))
    checks["path_escape_rejected"] = rejected(lambda: freeze_sources(folder, ["../escape.py"]))
    extra = folder / "extra.py"
    extra.write_text("VALUE = 2\n", encoding="utf-8", newline="\n")
    checks["addition_rejected"] = rejected(lambda: verify_snapshot(folder, initial))
    extra.unlink()
    fixture.unlink()
    checks["deletion_rejected"] = rejected(lambda: verify_snapshot(folder, initial))
    fixture.write_text("VALUE = 99\n", encoding="utf-8", newline="\n")
    checks["mutation_rejected"] = rejected(lambda: verify_snapshot(folder, initial))
    loaded = exec_verified(snapshot, "helper.py", "trc1_verified_synthetic_fixture")
    checks["loaded_bytes_independent_of_disk"] = loaded.VALUE == 17
    checks["immutable_mapping"] = rejected_mapping_mutation(snapshot)
    importing = folder / "importing.py"
    importing.write_text("import pathlib\nVALUE = pathlib.Path\n", encoding="utf-8", newline="\n")
    fresh = freeze_sources(folder, ["helper.py", "importing.py"])
    fresh_bytes = verify_snapshot(folder, fresh)
    checks["unapproved_import_rejected"] = rejected(
        lambda: exec_verified(fresh_bytes, "importing.py", "trc1_denied_synthetic_fixture"))
    approved = exec_verified(fresh_bytes, "importing.py", "trc1_allowed_synthetic_fixture",
                             allowed_preloaded=("pathlib",))
    checks["approved_preloaded_import"] = approved.VALUE is Path
    return {"passed": all(checks.values()), "checks": checks, "fixture_directory": str(folder)}


def rejected_mapping_mutation(snapshot: Mapping[str, bytes]) -> bool:
    try:
        snapshot["helper.py"] = b"altered"  # type: ignore[index]
    except TypeError:
        return True
    return False
