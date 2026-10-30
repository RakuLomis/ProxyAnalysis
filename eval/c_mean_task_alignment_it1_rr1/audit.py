"""Durable sequence receipts for IT1-RR1; no experiment or CUDA imports.

A complete newline-terminated, verified prefix is recoverable after a crash.
An incomplete tail is never promoted to an observed event.  This is an API
journal, not an operating-system proof of every filesystem read.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import threading
import time
import uuid

ZERO_HASH = "0" * 64


def _encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, obj):
    """Atomic replacement only after bytes are flushed and fsynced.

    The caller's live clock must span this function.  The return value records
    the measured interval; it is not a fixed accounting allowance.
    """
    started = time.perf_counter()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(_encoded(obj) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return {"path": str(path), "sha256": sha(path),
            "write_seconds": time.perf_counter() - started}


def verify_prefix(path, run_id=None):
    """Verify the durable complete prefix, retaining explicit tail status."""
    path = Path(path)
    previous = ZERO_HASH
    entries = []
    entry_byte_ends = []
    valid_bytes = 0
    error = None
    if not path.exists():
        return dict(passed=True, complete=True, entries=[], count=0,
                    valid_bytes=0, last_hash=previous, error=None,
                    tail_bytes=0, path=str(path), entry_byte_ends=[])
    payload = path.read_bytes()
    for line in payload.splitlines(keepends=True):
        if not line.endswith(b"\n"):
            error = "incomplete_tail"
            break
        try:
            entry = json.loads(line)
            recorded_hash = entry["hash"]
            material = {key: value for key, value in entry.items() if key != "hash"}
            if entry["id"] != len(entries) + 1:
                raise ValueError("nonsequential event id")
            if entry["prev_hash"] != previous:
                raise ValueError("previous hash mismatch")
            if run_id is not None and entry["run_id"] != run_id:
                raise ValueError("run identity mismatch")
            if hashlib.sha256(_encoded(material)).hexdigest() != recorded_hash:
                raise ValueError("event hash mismatch")
            previous = recorded_hash
            entries.append(entry)
            valid_bytes += len(line)
            entry_byte_ends.append(valid_bytes)
        except (ValueError, TypeError, KeyError) as exc:
            error = str(exc)
            break
    return dict(passed=error is None, complete=error is None, entries=entries,
                count=len(entries), valid_bytes=valid_bytes, last_hash=previous,
                error=error, tail_bytes=len(payload) - valid_bytes,
                path=str(path), entry_byte_ends=entry_byte_ends)


def validate_receipt(receipt, journal_path=None):
    """Validate receipt against a verified prefix; never trust receipt alone."""
    try:
        path = Path(journal_path or receipt["journal_path"])
        verified = verify_prefix(path, receipt["run_id"])
        event_id = receipt["event_id"]
        if not isinstance(event_id, int) or event_id < 1 or event_id > verified["count"]:
            return False
        entry = verified["entries"][event_id - 1]
        return (entry["hash"] == receipt["entry_hash"]
                and entry["prev_hash"] == receipt["prev_hash"]
                and isinstance(receipt["byte_end"], int)
                and receipt["byte_end"] == verified["entry_byte_ends"][event_id - 1]
                and receipt.get("durably_committed") is True)
    except (OSError, ValueError, TypeError, KeyError):
        return False


class Journal:
    """One-writer-process journal with a thread-safe durable append protocol."""
    def __init__(self, root, run_id):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "journal.jsonl"
        self.run_id = str(run_id)
        self._lock = threading.RLock()
        self._poisoned = False
        prefix = verify_prefix(self.path, self.run_id)
        if not prefix["complete"]:
            raise ValueError("journal has an uncommitted/corrupt tail; inspect and preserve it")
        self._count = prefix["count"]
        self._previous = prefix["last_hash"]

    def append(self, event):
        with self._lock:
            if self._poisoned:
                raise RuntimeError("journal failed; no further event acceptance")
            started = time.perf_counter()
            entry = dict(id=self._count + 1, run_id=self.run_id,
                         prev_hash=self._previous, unix_ns=time.time_ns(), event=event)
            entry["hash"] = hashlib.sha256(_encoded(entry)).hexdigest()
            line = _encoded(entry) + b"\n"
            try:
                with self.path.open("ab") as stream:
                    stream.write(line)
                    stream.flush()
                    os.fsync(stream.fileno())
                    byte_end = stream.tell()
            except BaseException:
                self._poisoned = True
                raise
            self._count = entry["id"]
            self._previous = entry["hash"]
            return dict(run_id=self.run_id, event_id=entry["id"],
                        prev_hash=entry["prev_hash"], entry_hash=entry["hash"],
                        journal_path=str(self.path), byte_end=byte_end,
                        fsync_seconds=time.perf_counter() - started,
                        durably_committed=True)
