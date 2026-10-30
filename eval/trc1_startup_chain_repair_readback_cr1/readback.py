"""CR1: API-consistent Windows signatures; exact SHA and identity still required.

Path lstat ctime and handle fstat ctime are compared only within their own API.
Cross-API matching retains device, file index, size and mtime. No scientific
acceptance threshold or payload authority is changed.

Independent stdlib-only readback for newly created startup-test fixtures.

This is a lexical, file-identity and digest check for explicitly owned fixture
paths. It is not an operating-system sandbox and grants no historical-data
access. No scientific libraries or numeric payload deserializers are imported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time


_SHA = re.compile(r"^[0-9a-fA-F]{64}$")
_DEVICES = {"CON", "PRN", "AUX", "NUL", "CLOCK$"}
_DEVICES.update(f"COM{i}" for i in range(1, 10))
_DEVICES.update(f"LPT{i}" for i in range(1, 10))


def _path(value: str | os.PathLike[str]) -> Path:
    text = os.fspath(value)
    if not text or "\x00" in text:
        raise ValueError("Empty or NUL-containing path")
    if text.startswith(("\\\\?\\", "\\\\.\\")):
        raise ValueError("Device and extended-length paths are not allowed")
    candidate = Path(text)
    for part in candidate.parts:
        if part in (candidate.anchor, "."):
            continue
        if part == "..":
            raise ValueError("Parent traversal is not allowed")
        if ":" in part:
            raise ValueError("Alternate streams are not allowed")
        if part.endswith((".", " ")):
            raise ValueError("Ambiguous trailing-dot or trailing-space path")
        if part.split(".", 1)[0].upper() in _DEVICES:
            raise ValueError("Reserved device name is not allowed")
    return Path(os.path.abspath(text))


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _check_components(path: Path) -> None:
    # lstat deliberately avoids Path.resolve(strict=True), whose native access
    # behavior failed in the preceding Windows pilot. No fallback weakens the
    # reparse/link rejection: every existing path component is inspected.
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError(f"Symbolic link is not allowed: {item}")
        if getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Reparse point is not allowed: {item}")


def _identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_stable(path: Path, guard) -> bytes:
    guard()
    _check_components(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f"Expected regular file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if _identity(before)[:4] != _identity(opened)[:4]:
            raise ValueError(f"File identity changed before read: {path}")
        chunks = []
        while True:
            guard()
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    _check_components(path)
    final = path.lstat()
    if (_identity(opened) != _identity(after) or _identity(before) != _identity(final)
            or _identity(after)[:4] != _identity(final)[:4]):
        raise ValueError(f"File identity changed during read: {path}")
    return b"".join(chunks)


def _entries(document) -> list[dict[str, str]]:
    if not isinstance(document, dict) or "files" not in document:
        raise ValueError("Seal must contain a files collection")
    files = document["files"]
    if isinstance(files, dict):
        result = [{"path": key, "sha256": value} for key, value in files.items()]
    elif isinstance(files, list):
        result = files
    else:
        raise ValueError("Seal files must be a list or a path-to-SHA mapping")
    if not result:
        raise ValueError("An empty seal does not certify a readback")
    for entry in result:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("Invalid seal path entry")
        if not isinstance(entry.get("sha256"), str) or not _SHA.fullmatch(entry["sha256"]):
            raise ValueError("Invalid seal SHA entry")
    return result


def verify_seal(root, seal_path, expected_sha, guard=None, allowed_report=None):
    """Return a complete pass/fail record, without writing or loading payloads.

    Only exact entries inside the caller's owned new root are read, except an
    optional single exact report path. The seal itself must be inside the root.
    JSON is parsed from the same stable bytes used for its SHA, never reread.
    All errors are recorded rather than converted into successful fallbacks.
    """
    guard = guard or (lambda: None)
    started = time.monotonic()
    result = {"passed": False, "numeric_loads": 0, "files_verified": 0,
              "bytes_verified": 0, "checks": [], "errors": [],
              "scope": "new-owned-fixture-root-and-optional-exact-report",
              "os_sandbox_claim": False}
    try:
        root = _path(root)
        _check_components(root)
        if not root.is_dir():
            raise ValueError("Owned root is not a directory")
        seal = _path(seal_path)
        if not _inside(seal, root):
            raise ValueError("Seal is outside the owned root")
        report = _path(allowed_report) if allowed_report is not None else None
        if not isinstance(expected_sha, str) or not _SHA.fullmatch(expected_sha):
            raise ValueError("An exact expected seal SHA256 is required")
        data = _read_stable(seal, guard)
        digest = hashlib.sha256(data).hexdigest()
        result["seal_sha256"] = digest
        if digest != expected_sha.lower():
            raise ValueError("Seal SHA256 does not match the pinned expected value")
        document = json.loads(data.decode("utf-8-sig"))
        seen = set()
        for entry in _entries(document):
            raw = Path(entry["path"])
            # _path checks the unnormalised spelling before abspath removes '..'.
            _path(raw)
            target = _path(raw if raw.is_absolute() else root / raw)
            if not _inside(target, root) and target != report:
                raise ValueError(f"Sealed path outside the allowed exact scope: {target}")
            if target == seal or target in seen:
                raise ValueError(f"Duplicate or self-referential seal path: {target}")
            seen.add(target)
            content = _read_stable(target, guard)
            actual = hashlib.sha256(content).hexdigest()
            if actual != entry["sha256"].lower():
                raise ValueError(f"Sealed file SHA256 mismatch: {target}")
            parsed = False
            if target.suffix.lower() == ".json":
                json.loads(content.decode("utf-8-sig"))
                parsed = True
            result["checks"].append({"path": str(target), "sha256": actual,
                                     "bytes": len(content), "json_parsed_from_same_bytes": parsed})
            result["files_verified"] += 1
            result["bytes_verified"] += len(content)
        guard()
        result["passed"] = True
    except Exception as error:
        result["errors"].append({"type": type(error).__name__, "message": str(error)})
    result["elapsed_seconds"] = time.monotonic() - started
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--seal", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report")
    args = parser.parse_args(argv)
    result = verify_seal(args.root, args.seal, args.sha, allowed_report=args.report)
    try:
        root, output = _path(args.root), _path(args.output)
        if not _inside(output, root):
            raise ValueError("Verification output must be inside the owned root")
        _check_components(output.parent)
        payload = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        with output.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception as error:
        sys.stderr.write(json.dumps({"passed": False, "output_error": {
            "type": type(error).__name__, "message": str(error)},
            "verification": result}, ensure_ascii=False) + "\n")
        return 2
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())


