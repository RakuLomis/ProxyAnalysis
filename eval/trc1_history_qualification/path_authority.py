"""Held-handle Windows path authentication; exact-byte permission stays with caller.

This module deliberately does not call Path.resolve and does not discover a
whitelist.  An authenticated caller must select every readable file and verify
its expected digest after read().  No model or numerical library is imported.
"""
from __future__ import annotations

import ctypes
import ntpath
import os
import stat
from pathlib import Path


class PathAuthenticationError(RuntimeError):
    pass


class _Information(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint32) for name in (
        "attributes", "creation_low", "creation_high", "access_low",
        "access_high", "write_low", "write_high", "volume", "size_high",
        "size_low", "links", "index_high", "index_low")]


def _stat_signature(value):
    return (value.st_dev, value.st_ino, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


def _info_signature(value):
    # Last-access time may change from the read itself; it is not identity.
    return (value.attributes, value.volume,
            (value.index_high << 32) | value.index_low,
            (value.size_high << 32) | value.size_low,
            value.write_high, value.write_low,
            value.creation_high, value.creation_low, value.links)


def _lexical(raw):
    spelling = os.fspath(raw)
    if not isinstance(spelling, str) or not spelling or "\x00" in spelling:
        raise PathAuthenticationError("Expected a nonempty Unicode DOS path")
    spelling = spelling.replace("/", "\\")
    if spelling.startswith("\\"):
        raise PathAuthenticationError("UNC, rooted and device paths are forbidden")
    drive, tail = ntpath.splitdrive(spelling)
    if len(drive) != 2 or drive[1] != ":" or not drive[0].isalpha() or not tail.startswith("\\"):
        raise PathAuthenticationError("Expected an absolute drive-letter DOS path")
    if ":" in tail:
        raise PathAuthenticationError("Alternate data streams are forbidden")
    components = tail[1:].split("\\")
    if any(part in ("", ".", "..") or part.endswith((".", " ")) for part in components):
        # Inspect original spelling BEFORE any Windows normalization.
        raise PathAuthenticationError("Empty, traversal or trailing-dot/space component")
    for part in components:
        if any(c in part for c in '<>"|?*') or any(ord(c) < 32 for c in part):
            raise PathAuthenticationError("Forbidden DOS component spelling")
        stem = part.split(".", 1)[0].upper()
        if stem in {"CON", "PRN", "AUX", "NUL", "CLOCK$"} or (
                len(stem) == 4 and stem[:3] in ("COM", "LPT") and stem[3] in "123456789"):
            raise PathAuthenticationError("Reserved DOS device component")
    return Path(drive.upper() + "\\" + "\\".join(components))


class Authority:
    """Authenticate a caller-selected ordinary file while ancestor handles stay held."""

    def __init__(self, root, guard):
        if os.name != "nt":
            raise PathAuthenticationError("Windows capability is required")
        if not callable(guard):
            raise TypeError("A live caller-owned budget guard is required")
        self.root = _lexical(root)
        self.guard = guard
        self.audit = []
        self.open_count = 0
        self.closed_handles = 0
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32,
            ctypes.c_uint32, ctypes.c_void_p]
        self.kernel.CreateFileW.restype = ctypes.c_void_p
        self.kernel.GetFileInformationByHandle.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(_Information)]
        self.kernel.GetFileInformationByHandle.restype = ctypes.c_int
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.kernel.CloseHandle.restype = ctypes.c_int

    def path(self, path):
        """Validate original spelling and lexical containment, without filesystem IO."""
        self.guard()
        value = _lexical(path)
        if ntpath.normcase(ntpath.commonpath([str(self.root), str(value)])) != ntpath.normcase(str(self.root)):
            raise PathAuthenticationError("Path is outside the registered workspace")
        if value == self.root:
            raise PathAuthenticationError("A leaf file, not the workspace root, is required")
        return value

    def canonical(self, path):
        """Compatibility name: lexical validation only, not physical resolution."""
        return self.path(path)

    def _information(self, handle):
        self.guard()
        info = _Information()
        if not self.kernel.GetFileInformationByHandle(handle, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        return info

    @staticmethod
    def _ordinary(ls, expected_directory):
        if getattr(ls, "st_file_attributes", 0) & 0x400 or stat.S_ISLNK(ls.st_mode):
            raise PathAuthenticationError("Reparse, junction or symlink component rejected")
        if expected_directory:
            valid = stat.S_ISDIR(ls.st_mode)
        else:
            valid = stat.S_ISREG(ls.st_mode)
        if not valid:
            raise PathAuthenticationError("Unexpected directory/regular-file component type")

    def read(self, path):
        row = {"path": os.fspath(path), "passed": False, "components": 0,
               "closed_handles": 0, "permission_source": "caller-exact-registry"}
        self.audit.append(row)
        handles = []
        pending_error = None
        try:
            leaf = self.path(path)
            components = list(reversed(leaf.parents)) + [leaf]
            for component in components:
                self.guard()
                before = component.lstat()
                expected_dir = component != leaf
                self._ordinary(before, expected_dir)
                handle = self.kernel.CreateFileW(str(component), 0, 1, None, 3,
                                                0x02000000 | 0x00200000, None)
                if handle == ctypes.c_void_p(-1).value:
                    raise ctypes.WinError(ctypes.get_last_error())
                handles.append((component, handle, before, None))
                self.open_count += 1
                info = self._information(handle)
                handles[-1] = (component, handle, before, info)
                if info.attributes & 0x400 or bool(info.attributes & 0x10) != expected_dir:
                    raise PathAuthenticationError("Held handle reports reparse or type mismatch")
                inode = (info.index_high << 32) | info.index_low
                if inode != before.st_ino:
                    raise PathAuthenticationError("Path and held-handle identity differ")
                if not expected_dir and ((info.size_high << 32) | info.size_low) != before.st_size:
                    raise PathAuthenticationError("Path and held-handle size differ")
                after = component.lstat()
                if _stat_signature(before) != _stat_signature(after):
                    raise PathAuthenticationError("Component changed while acquiring handle")
                row["components"] += 1
            self.guard()
            leaf_before = handles[-1][2]
            with leaf.open("rb") as stream:
                handle_before = os.fstat(stream.fileno())
                if _stat_signature(handle_before)[:4] != _stat_signature(leaf_before)[:4]:
                    raise PathAuthenticationError("Read handle does not match authenticated leaf")
                chunks = []
                while True:
                    self.guard()
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    chunks.append(block)
                handle_after = os.fstat(stream.fileno())
                if _stat_signature(handle_before) != _stat_signature(handle_after):
                    raise PathAuthenticationError("Read-handle metadata changed")
            for component, handle, before, original_info in handles:
                self.guard()
                after = component.lstat()
                self._ordinary(after, component != leaf)
                if _stat_signature(before) != _stat_signature(after):
                    raise PathAuthenticationError("Authenticated component changed during read")
                if _info_signature(original_info) != _info_signature(self._information(handle)):
                    raise PathAuthenticationError("Held-handle identity/metadata changed during read")
            if _stat_signature(handle_after)[:4] != _stat_signature(leaf.lstat())[:4]:
                raise PathAuthenticationError("Final read-handle/path identity mismatch")
            payload = b"".join(chunks)
            if len(payload) != leaf_before.st_size:
                raise PathAuthenticationError("Read length disagrees with authenticated size")
            row.update(passed=True, bytes=len(payload), cross_api_signature_fields=4,
                       within_api_signature_fields=5)
            return payload
        except BaseException as exc:
            pending_error = exc
            row["error"] = {"type": type(exc).__name__, "message": str(exc)}
            raise
        finally:
            close_errors = []
            for _, handle, _, _ in reversed(handles):
                if self.kernel.CloseHandle(handle):
                    self.closed_handles += 1
                    row["closed_handles"] += 1
                else:
                    close_errors.append(str(ctypes.WinError(ctypes.get_last_error())))
            if close_errors:
                row.update(passed=False, close_errors=close_errors)
                if pending_error is None:
                    raise PathAuthenticationError("Metadata-handle close failed: " + "; ".join(close_errors))


def self_test(outputroot, guard):
    """Owned synthetic files only; no historical registry or payload scanning."""
    import json
    root = _lexical(outputroot)
    guard()
    root.mkdir(parents=True, exist_ok=True)
    fixture = root / "path-authority-fixture"
    fixture.mkdir(exist_ok=False)
    leaf = fixture / "ordinary.txt"
    content = b"held-handle-authentication-v1\n"
    with leaf.open("xb") as stream:
        stream.write(content)
    auth = Authority(root, guard)
    checks = [{"name": "ordinary_exact_bytes", "passed": auth.read(leaf) == content}]
    bad = {
        "traversal": str(fixture) + "\\..\\path-authority-fixture\\ordinary.txt",
        "ads": str(leaf) + ":other",
        "trailing_dot": str(leaf) + ".",
        "trailing_space": str(leaf) + " ",
        "unc": "\\\\localhost\\" + str(leaf).replace(":", "$", 1),
        "device": "\\\\?\\" + str(leaf),
        "reserved": str(fixture / "NUL.txt"),
        "outside": str(root.parent / "outside-exact-auth.txt"),
        "directory_leaf": str(fixture),
    }
    for name, spelling in bad.items():
        guard()
        try:
            auth.read(spelling)
        except (PathAuthenticationError, ValueError):
            checks.append({"name": name, "passed": True})
        else:
            checks.append({"name": name, "passed": False})
    # Reparse fixtures may require privileges on the host.  Inject independently
    # specified lstat observations into the exact production rejection function;
    # do not relabel a failed OS fixture creation as a successful junction test.
    from types import SimpleNamespace
    for name, mode, attrs, isdir in (
            ("mock_reparse_file", stat.S_IFREG, 0x400, False),
            ("mock_junction_directory", stat.S_IFDIR, 0x410, True),
            ("mock_symlink", stat.S_IFLNK, 0, False)):
        try:
            Authority._ordinary(SimpleNamespace(st_mode=mode, st_file_attributes=attrs), isdir)
        except PathAuthenticationError:
            checks.append({"name": name, "passed": True, "fixture_type": "injected_metadata"})
        else:
            checks.append({"name": name, "passed": False})
    class WrongIdentityAuthority(Authority):
        def _information(self, handle):
            info = super()._information(handle)
            info.index_low ^= 1
            return info
    wrong = WrongIdentityAuthority(root, guard)
    try:
        wrong.read(leaf)
    except PathAuthenticationError:
        checks.append({"name": "mock_wrong_handle_identity", "passed": True,
                       "closed_handles": wrong.closed_handles, "opened_handles": wrong.open_count})
    else:
        checks.append({"name": "mock_wrong_handle_identity", "passed": False})
    result = {"schema": "trc1-held-path-self-test-v1", "checks": checks,
              "passed": all(row["passed"] for row in checks), "audit": auth.audit,
              "open_count": auth.open_count, "closed_handles": auth.closed_handles,
              "history_files_read": 0, "actual_reparse_fixture_executed": False,
              "wrong_identity_audit": wrong.audit}
    with (fixture / "self-test.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    return result
