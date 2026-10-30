"""Frozen, standard-library-only C0 Windows path capability probe.

This module has no import-time filesystem activity.  Its caller must authenticate
and freeze these bytes before calling run_probe.  No scientific payload is read.
"""
from __future__ import annotations

import ctypes
import os
import stat
from pathlib import Path


class BY_HANDLE_FILE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("dwFileAttributes", ctypes.c_uint32),
        ("ftCreationTimeLow", ctypes.c_uint32),
        ("ftCreationTimeHigh", ctypes.c_uint32),
        ("ftLastAccessTimeLow", ctypes.c_uint32),
        ("ftLastAccessTimeHigh", ctypes.c_uint32),
        ("ftLastWriteTimeLow", ctypes.c_uint32),
        ("ftLastWriteTimeHigh", ctypes.c_uint32),
        ("dwVolumeSerialNumber", ctypes.c_uint32),
        ("nFileSizeHigh", ctypes.c_uint32),
        ("nFileSizeLow", ctypes.c_uint32),
        ("nNumberOfLinks", ctypes.c_uint32),
        ("nFileIndexHigh", ctypes.c_uint32),
        ("nFileIndexLow", ctypes.c_uint32),
    ]


def _error(exc):
    return {"type": type(exc).__name__, "message": str(exc),
            "errno": getattr(exc, "errno", None),
            "winerror": getattr(exc, "winerror", None)}


def run_probe(root, out, guard):
    """Run one fixed capability matrix, retaining handles until final close.

    ``root`` and ``out`` must be pre-registered existing absolute directories.
    ``guard`` is a no-argument caller-owned budget check.  The returned result
    records failures; callers must stop unless ``required_capabilities_passed``.
    ``resolve(strict=True)`` is attempted once for observation, not acceptance.
    """
    guard()
    root, out = Path(root), Path(out)
    result = {"schema": "fr1-c1-path-capability-probe-v1", "records": [],
              "required_capabilities_passed": False,
              "policy": {"desired_access": 0, "share_mode": 1,
                         "creation_disposition": 3,
                         "flags": 0x02000000 | 0x00200000,
                         "retries": 0, "follow_reparse_points": False},
              "closed_handles": 0}
    handles = []
    kernel = None
    try:
        if os.name != "nt":
            raise RuntimeError("C0 requires the registered Windows runtime")
        for p in (root, out):
            raw = str(p)
            if not p.is_absolute() or ".." in p.parts or raw.startswith("\\\\"):
                raise ValueError("Probe paths must be registered absolute DOS paths")
        if root != out and root not in out.parents:
            raise ValueError("Probe output is not lexically under workspace")
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32,
                                      ctypes.c_uint32, ctypes.c_void_p,
                                      ctypes.c_uint32, ctypes.c_uint32,
                                      ctypes.c_void_p]
        kernel.CreateFileW.restype = ctypes.c_void_p
        kernel.GetFileInformationByHandle.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(BY_HANDLE_FILE_INFORMATION)]
        kernel.GetFileInformationByHandle.restype = ctypes.c_int
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel.CloseHandle.restype = ctypes.c_int
        fixture_dir = out / "path-capability-fixture"
        guard()
        fixture_dir.mkdir(exist_ok=False)
        fixture = fixture_dir / "ordinary-leaf.txt"
        payload = b"FR1-C1 metadata-only path probe fixture\n"
        with fixture.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            resolved = fixture.resolve(strict=True)
            result["strict_resolve_observation"] = {
                "attempts": 1, "passed": True, "resolved": str(resolved)}
        except OSError as exc:
            result["strict_resolve_observation"] = {
                "attempts": 1, "passed": False, "error": _error(exc)}
        guard()
        with fixture.open("rb") as stream:
            ordinary = stream.read()
        result["ordinary_fixture_read"] = {
            "passed": ordinary == payload, "bytes": len(ordinary)}
        # Inspect each necessary DOS ancestor, then output ancestors and leaf.
        matrix = []
        for p in list(reversed(root.parents)) + [root]:
            if p not in matrix:
                matrix.append(p)
        for p in list(reversed(out.parents)) + [out, fixture_dir, fixture]:
            if (p == root or root in p.parents) and p not in matrix:
                matrix.append(p)
        for p in matrix:
            guard()
            row = {"path": str(p), "passed": False}
            result["records"].append(row)
            try:
                ls = p.lstat()
                row["lstat"] = {"mode": ls.st_mode, "size": ls.st_size,
                                "inode": ls.st_ino,
                                "attributes": getattr(ls, "st_file_attributes", None)}
                expected_dir = p != fixture
                if expected_dir != stat.S_ISDIR(ls.st_mode):
                    raise RuntimeError("Unexpected component type")
                if getattr(ls, "st_file_attributes", 0) & 0x400:
                    raise RuntimeError("Reparse-point component rejected")
                handle = kernel.CreateFileW(str(p), 0, 1, None, 3,
                                            0x02000000 | 0x00200000, None)
                if handle == ctypes.c_void_p(-1).value:
                    raise ctypes.WinError(ctypes.get_last_error())
                handles.append(handle)
                info = BY_HANDLE_FILE_INFORMATION()
                if not kernel.GetFileInformationByHandle(handle, ctypes.byref(info)):
                    raise ctypes.WinError(ctypes.get_last_error())
                index = (info.nFileIndexHigh << 32) | info.nFileIndexLow
                row["handle_information"] = {
                    "attributes": info.dwFileAttributes,
                    "volume_serial": info.dwVolumeSerialNumber,
                    "file_index": index,
                    "size": (info.nFileSizeHigh << 32) | info.nFileSizeLow,
                    "number_of_links": info.nNumberOfLinks}
                if info.dwFileAttributes & 0x400:
                    raise RuntimeError("Handle reports a reparse-point component")
                if bool(info.dwFileAttributes & 0x10) != expected_dir:
                    raise RuntimeError("Handle component type mismatch")
                if ls.st_ino != index:
                    raise RuntimeError("lstat and held-handle file identity mismatch")
                second = BY_HANDLE_FILE_INFORMATION()
                if not kernel.GetFileInformationByHandle(handle, ctypes.byref(second)):
                    raise ctypes.WinError(ctypes.get_last_error())
                if bytes(info) != bytes(second):
                    raise RuntimeError("Held-handle metadata changed during probe")
                row["passed"] = True
            except Exception as exc:
                row["error"] = _error(exc)
                break
        result["required_capabilities_passed"] = bool(
            result["ordinary_fixture_read"]["passed"]
            and len(result["records"]) == len(matrix)
            and all(row["passed"] for row in result["records"]))
    except Exception as exc:
        result["error"] = _error(exc)
    finally:
        for handle in reversed(handles):
            if kernel.CloseHandle(handle):
                result["closed_handles"] += 1
            else:
                result.setdefault("close_errors", []).append(
                    _error(ctypes.WinError(ctypes.get_last_error())))
        if result.get("close_errors"):
            result["required_capabilities_passed"] = False
    return result
