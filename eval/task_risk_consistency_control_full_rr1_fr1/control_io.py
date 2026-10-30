"""FR1 standard-library control I/O; no scientific worker or payload imports.

One worker publishes immutable, exclusively-created sequence snapshots. Observers
never read mutable cost-ledger/progress targets or an updating latest pointer.
This module does not modify, load, or execute any historical scientific model.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import threading
import time


class ControlError(RuntimeError):
    pass


RETRY_WAITS = (0.05, 0.10, 0.20)
SHARING_WINERRORS = frozenset((32, 33))
FINAL_PATTERN = re.compile(r"^[0-9]{6}\.json$")
COUNTERS = ("new_lr_fits", "accepted_new_lr_fits", "actually_reused",
            "engineering_inventory")


def _finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ControlError("Non-finite control value")
    if isinstance(value, dict):
        for item in value.values():
            _finite(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _finite(item)


def encoded(value):
    _finite(value)
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def _signature(stat):
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)


def stable_json(path):
    """Hash and decode the same bytes; reject an in-flight file change."""
    path = Path(path)
    before = path.stat()
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        closed = os.fstat(stream.fileno())
    after = path.stat()
    if not (_signature(before) == _signature(opened) ==
            _signature(closed) == _signature(after)):
        raise ControlError("Control file changed during read")
    try:
        obj = json.loads(raw.decode("utf-8-sig"),
                         parse_constant=lambda value: (_ for _ in ()).throw(
                             ControlError("Non-finite JSON constant")))
    except (ValueError, UnicodeError) as exc:
        raise ControlError("Malformed final control JSON") from exc
    _finite(obj)
    return obj, hashlib.sha256(raw).hexdigest()


def bounded_io(operation, *, records, sleeper=time.sleep, clock=time.monotonic,
               guard=lambda: None):
    """Initial attempt + 3 retries, *only* WinError 32/33; WinError 5 is fatal.

    The 0.35 s scheduled wait is bounded below 1 s. A blocking OS syscall cannot
    be interrupted here; the independent parent deadline remains authoritative.
    """
    started = clock()
    for attempt in range(4):
        guard()
        try:
            return operation()
        except OSError as exc:
            code = getattr(exc, "winerror", None)
            event = {"attempt": attempt + 1, "winerror": code,
                     "errno": exc.errno, "elapsed_s": clock() - started,
                     "error": str(exc)}
            retry = (code in SHARING_WINERRORS and attempt < 3 and
                     clock() - started + RETRY_WAITS[attempt] < 1.0)
            event["retry"] = retry
            records.append(event)
            if not retry:
                raise
            event["wait_s"] = RETRY_WAITS[attempt]
            sleeper(RETRY_WAITS[attempt])
    raise AssertionError("Unreachable retry state")


def rename_no_replace(source, target):
    """Windows rename is atomic and refuses an existing destination.

    The POSIX fallback uses exclusive hard-link creation rather than a rename
    that could overwrite. FR1's actual platform test covers Windows os.rename.
    """
    source, target = Path(source), Path(target)
    if os.name == "nt":
        os.rename(source, target)
    else:
        os.link(source, target)
        source.unlink()


def validate_state(state, run_id, worker_id, seq, previous_activity=None):
    _finite(state)
    if not isinstance(state, dict):
        raise ControlError("State is not a mapping")
    if (state.get("run_id"), state.get("worker_id"), state.get("seq")) != (
            run_id, worker_id, seq):
        raise ControlError("Wrong snapshot identity or sequence")
    if isinstance(state["seq"], bool) or not isinstance(state["seq"], int):
        raise ControlError("Sequence is not an integer")
    activity = state.get("cumulative_activity_s")
    if (isinstance(activity, bool) or not isinstance(activity, (int, float)) or
            not math.isfinite(activity) or activity < 0):
        raise ControlError("Invalid cumulative activity")
    if previous_activity is not None and activity < previous_activity:
        raise ControlError("Cumulative activity moved backwards")
    for key in COUNTERS:
        value = state.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ControlError("Invalid control counter: " + key)
    if state["accepted_new_lr_fits"] > state["new_lr_fits"]:
        raise ControlError("Accepted fits exceed new fits")
    for key in ("phase", "stop_status"):
        if not isinstance(state.get(key), str) or not state[key]:
            raise ControlError("Missing phase or stop status")
    if state.get("last_complete_unit") is not None and not isinstance(
            state["last_complete_unit"], str):
        raise ControlError("Invalid last completed unit")


class SnapshotPublisher:
    def __init__(self, root, run_id, worker_id, *, guard=lambda: None,
                 rename=rename_no_replace):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=False)
        self.run_id, self.worker_id = str(run_id), str(worker_id)
        self.owner_pid = os.getpid()
        self.guard, self.rename = guard, rename
        self.seq = 0
        self.previous_activity = None
        self.closed = False
        self.retry_records = []
        self.published = []
        self._lock = threading.Lock()

    def publish(self, values):
        with self._lock:
            self.guard()
            if self.closed:
                raise ControlError("Publisher closed; no append after freeze")
            if os.getpid() != self.owner_pid:
                raise ControlError("Publisher belongs to a different worker process")
            seq = self.seq + 1
            state = dict(values)
            for key, value in (("run_id", self.run_id), ("worker_id", self.worker_id),
                               ("seq", seq)):
                if key in state and state[key] != value:
                    raise ControlError("Caller attempted to override identity")
                state[key] = value
            validate_state(state, self.run_id, self.worker_id, seq,
                           self.previous_activity)
            raw = encoded(state)
            final = self.root / f"{seq:06d}.json"
            temporary = self.root / f"{seq:06d}.{self.owner_pid}.tmp"
            # Exclusive create: leftovers/collisions fail instead of replacing.
            with temporary.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            bounded_io(lambda: self.rename(temporary, final),
                       records=self.retry_records, guard=self.guard)
            obj, digest = stable_json(final)
            if obj != state or digest != hashlib.sha256(raw).hexdigest():
                raise ControlError("Published snapshot verification failed")
            self.seq = seq
            self.previous_activity = state["cumulative_activity_s"]
            self.published.append({"seq": seq, "path": str(final), "sha256": digest})
            return state

    def freeze(self):
        with self._lock:
            self.closed = True
            # Returned exact list is the downstream worker seal input. It is
            # not itself a seal and does not authorize further publication.
            return tuple(dict(item) for item in self.published)


class SnapshotObserver:
    def __init__(self, root, run_id, worker_id, *, stale_after_s=15.0,
                 clock=time.monotonic, guard=lambda: None):
        self.root = Path(root)
        self.run_id, self.worker_id = str(run_id), str(worker_id)
        self.stale_after_s, self.clock, self.guard = stale_after_s, clock, guard
        self.observed = {}
        self.latest = None
        self.last_advance = self.clock()
        self.retry_records = []

    def poll(self):
        self.guard()
        paths = sorted(p for p in self.root.iterdir() if FINAL_PATTERN.fullmatch(p.name))
        if [int(p.stem) for p in paths] != list(range(1, len(paths) + 1)):
            raise ControlError("Final snapshot sequence has a gap")
        if len(paths) < len(self.observed):
            raise ControlError("A published snapshot disappeared")
        previous_activity = None
        for path in paths:
            self.guard()
            seq = int(path.stem)
            state, digest = bounded_io(lambda: stable_json(path),
                                       records=self.retry_records, guard=self.guard)
            validate_state(state, self.run_id, self.worker_id, seq, previous_activity)
            previous_activity = state["cumulative_activity_s"]
            if seq in self.observed and self.observed[seq] != digest:
                raise ControlError("Previously observed immutable snapshot mutated")
            if seq not in self.observed:
                self.last_advance = self.clock()
                self.observed[seq] = digest
            self.latest = state
        age = max(0.0, self.clock() - self.last_advance)
        return {"latest": self.latest, "latest_seq": len(paths),
                "stale": age >= self.stale_after_s, "age_s": age}


class ParentActivityClock:
    """Independent monotonic budget; no worker snapshot controls time left."""
    def __init__(self, prior_s, local_cap_s, *, clock=time.monotonic):
        self.prior_s, self.local_cap_s = float(prior_s), float(local_cap_s)
        self.clock, self.started = clock, clock()
        if not (math.isfinite(self.prior_s) and math.isfinite(self.local_cap_s)
                and self.prior_s >= 0 and self.local_cap_s > 0):
            raise ControlError("Invalid parent activity budget")

    def local_elapsed(self):
        return max(0.0, self.clock() - self.started)

    def cumulative(self):
        return self.prior_s + self.local_elapsed()

    def expired(self):
        return self.local_elapsed() >= self.local_cap_s


def require_finality(*, child_exited, logs_closed, readback_passed,
                     publisher_closed, snapshots_sealed):
    if not all((child_exited, logs_closed, readback_passed,
                publisher_closed, snapshots_sealed)):
        raise ControlError("Closeout is incomplete; cannot declare integrity success")
    return True
