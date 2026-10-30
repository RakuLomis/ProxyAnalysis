"""Finite stdlib-only synthetic FR1 tests; run only after source freezing.

Fixtures stay in the explicitly provided new repair output directory. No old
worker, tensor library, model, kernel, scientific material, or training is used.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from control_io import (ControlError, ParentActivityClock, SnapshotObserver,
                        SnapshotPublisher, bounded_io, encoded,
                        rename_no_replace, require_finality, stable_json)


def _state(activity=5123.0):
    return {"phase": "synthetic_only", "cumulative_activity_s": activity,
            "new_lr_fits": 0, "accepted_new_lr_fits": 0,
            "actually_reused": 0, "engineering_inventory": 192,
            "last_complete_unit": None, "stop_status": "running"}


def _error(code):
    exc = OSError("synthetic OS failure")
    exc.winerror = code
    return exc


def _expect_error(operation, exception=(ControlError, OSError)):
    try:
        operation()
    except exception as exc:
        return {"rejected": True, "exception": type(exc).__name__, "message": str(exc)}
    raise AssertionError("Expected a failure, received success")


def _save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))
        stream.flush()
        os.fsync(stream.fileno())


def run_tests(root, guard=lambda: None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    outcomes = {}
    started = time.monotonic()

    # 100 complete immutable snapshots, concurrently observed by another thread.
    # High frequency is a finite synthetic stress only, not a new live heartbeat.
    publisher = SnapshotPublisher(root / "concurrent", "fr1-test", "worker", guard=guard)
    observer = SnapshotObserver(publisher.root, "fr1-test", "worker", guard=guard)
    done, failures, observations = threading.Event(), [], []

    def observe():
        try:
            while not done.is_set():
                guard()
                observations.append(observer.poll()["latest_seq"])
                time.sleep(0.001)
            observations.append(observer.poll()["latest_seq"])
        except BaseException as exc:
            failures.append(repr(exc))

    thread = threading.Thread(target=observe, daemon=True)
    thread.start()
    try:
        for index in range(100):
            guard()
            publisher.publish(_state(5123.0 + index / 10))
        frozen = publisher.freeze()
    finally:
        done.set()
        thread.join(timeout=5)
    assert not thread.is_alive() and not failures
    assert len(frozen) == 100 and observer.poll()["latest_seq"] == 100
    assert observations == sorted(observations)
    assert not list(publisher.root.glob("*.tmp"))
    outcomes["concurrent_100"] = {"passed": True, "final_snapshots": len(frozen),
                                  "polls": len(observations), "last_seq": 100}
    outcomes["freeze_rejects_append"] = _expect_error(lambda: publisher.publish(_state(6000)))

    # Windows no-overwrite behavior is checked on actual local files.
    source, target = root / "collision.tmp", root / "collision.json"
    source.write_bytes(b"new")
    target.write_bytes(b"old")
    outcomes["rename_no_overwrite"] = _expect_error(lambda: rename_no_replace(source, target))
    assert source.read_bytes() == b"new" and target.read_bytes() == b"old"

    # Actual no-delete-sharing handle on Windows: old replacement can fail while
    # immutable publication to another name succeeds. Not proof of old lock owner.
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel32.CreateFileW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                           wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        create.restype = wintypes.HANDLE
        close = kernel32.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL
        handle = create(str(target), 0x80000000, 1, None, 3, 0x80, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            old_style = _expect_error(lambda: os.replace(source, target))
            fresh = root / "fresh-immutable.json"
            rename_no_replace(source, fresh)
            assert fresh.read_bytes() == b"new"
            outcomes["windows_reader_handle"] = {"passed": True,
                "old_replace_rejected": old_style, "fresh_publish_succeeded": True,
                "does_not_identify_historical_handle_owner": True}
        finally:
            assert close(handle)
    else:
        outcomes["windows_reader_handle"] = {"passed": False, "not_windows": True}

    # Deterministic OS failure policy. No real delay for synthetic retry checks.
    for code in (5, 32, 33, 112):
        guard()
        events, sleeps, calls = [], [], []

        def fail():
            calls.append(1)
            raise _error(code)

        failure = _expect_error(lambda: bounded_io(fail, records=events,
                               sleeper=sleeps.append, clock=lambda: 0.0, guard=guard))
        assert len(calls) == (4 if code in (32, 33) else 1)
        assert sleeps == ([0.05, 0.10, 0.20] if code in (32, 33) else [])
        outcomes[f"injected_winerror_{code}"] = {"passed": True, "calls": len(calls),
                                                "waits_s": sleeps, "events": events,
                                                "failure": failure}
    attempts, recovered_events = [], []

    def eventually():
        attempts.append(1)
        if len(attempts) <= 3:
            raise _error(32)
        return "published"

    assert bounded_io(eventually, records=recovered_events, sleeper=lambda _: None,
                      clock=lambda: 0.0, guard=guard) == "published"
    outcomes["sharing_recovers_within_policy"] = {"passed": True, "attempts": len(attempts)}

    # Partial and orphan temporary files never become published state.
    partial = root / "partial"
    partial.mkdir()
    (partial / "000001.orphan.tmp").write_bytes(b'{"partial":')
    assert SnapshotObserver(partial, "r", "w").poll()["latest_seq"] == 0
    outcomes["orphan_tmp_ignored"] = {"passed": True}

    bad_cases = []
    for name, change in (("wrong_identity", {"run_id": "wrong"}),
                         ("nonfinite", {"cumulative_activity_s": float("nan")}),
                         ("negative_counter", {"new_lr_fits": -1})):
        p = SnapshotPublisher(root / name, "r", "w", guard=guard)
        state = _state()
        state.update(change)
        bad_cases.append({"case": name, **_expect_error(lambda: p.publish(state))})
        assert not list(p.root.glob("*.json"))
    p = SnapshotPublisher(root / "backward", "r", "w", guard=guard)
    p.publish(_state(5124))
    bad_cases.append({"case": "activity_backwards", **_expect_error(lambda: p.publish(_state(5123)))})
    p = SnapshotPublisher(root / "sequence", "r", "w", guard=guard)
    (p.root / "000001.json").write_bytes(b"existing")
    bad_cases.append({"case": "sequence_collision", **_expect_error(lambda: p.publish(_state()))})
    assert (p.root / "000001.json").read_bytes() == b"existing"
    p = SnapshotPublisher(root / "process_identity", "r", "w", guard=guard)
    p.owner_pid = -1
    bad_cases.append({"case": "process_identity", **_expect_error(lambda: p.publish(_state()))})
    outcomes["invalid_publication"] = bad_cases

    # Observed SHA mutation, disappearance and gap are all hard failures.
    for kind in ("mutation", "disappearance", "gap", "wrong_reader_identity"):
        guard()
        p = SnapshotPublisher(root / kind, "r", "w", guard=guard)
        p.publish(_state())
        o = SnapshotObserver(p.root, "r", "w", guard=guard)
        o.poll()
        path = p.root / "000001.json"
        if kind == "mutation":
            obj, _ = stable_json(path)
            obj["phase"] = "illegal_edit"
            path.write_bytes(encoded(obj))
        elif kind == "disappearance":
            path.unlink()
        elif kind == "gap":
            p.publish(_state(5124))
            path.unlink()
        else:
            o.worker_id = "other"
        outcomes[kind + "_rejected"] = _expect_error(o.poll)

    # Parent clock advances despite a stale worker; only the owned synthetic
    # sleeper process is terminated, and log handles are closed before finality.
    p = SnapshotPublisher(root / "stale", "r", "w", guard=guard)
    p.publish(_state())
    o = SnapshotObserver(p.root, "r", "w", stale_after_s=0.03, guard=guard)
    o.poll()
    parent_clock = ParentActivityClock(5123, 0.15)
    log_path = root / "synthetic-child.log"
    log = log_path.open("xb")
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                             stdout=log, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        while not parent_clock.expired():
            guard()
            time.sleep(0.01)
        stale = o.poll()
        assert stale["stale"] and parent_clock.cumulative() >= 5123.15
        child.terminate()
        child.wait(timeout=5)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
        log.close()
        p.freeze()
    outcomes["parent_independent_deadline"] = {"passed": True,
        "stale": stale, "child_exit": child.returncode, "logs_closed": log.closed,
        "parent_elapsed_s": parent_clock.local_elapsed(),
        "parent_cumulative_s": parent_clock.cumulative(),
        "only_synthetic_owned_child_terminated": True}
    crash_log = (root / "synthetic-crash-child.log").open("xb")
    crashed = subprocess.Popen([sys.executable, "-c", "import os; os._exit(7)"],
                               stdout=crash_log, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        crashed.wait(timeout=5)
    finally:
        if crashed.poll() is None:
            crashed.kill()
            crashed.wait(timeout=5)
        crash_log.close()
    assert crashed.returncode == 7 and crash_log.closed
    outcomes["actual_fatal_child"] = {"passed": True, "raw_exit": crashed.returncode,
        "stdout_stderr_owned_and_closed": crash_log.closed,
        "classified_as_failure_not_scientific_completion": True}
    final_args = dict(child_exited=True, logs_closed=True, readback_passed=True,
                      publisher_closed=True, snapshots_sealed=True)
    assert require_finality(**final_args)
    for key in final_args:
        args = dict(final_args)
        args[key] = False
        outcomes["incomplete_" + key] = _expect_error(lambda: require_finality(**args))

    # Immutable snapshot collection is an exact downstream seal set. No append
    # after freeze; terminal files are only read after child/log finality above.
    snapshot_seal = {item["path"]: item["sha256"] for item in frozen}
    assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
               for path, digest in snapshot_seal.items())
    outcomes["snapshot_seal_100"] = {"passed": True, "count": len(snapshot_seal),
                                     "publisher_closed_before_seal": publisher.closed}
    result = {"passed": True, "platform": os.name, "tests": outcomes,
              "integration": {"passed": True,
                  "parent_independent_clock": outcomes["parent_independent_deadline"],
                  "actual_fatal_child": outcomes["actual_fatal_child"],
                  "incomplete_finality_cases": len(final_args),
                  "no_full_worker_launch": True},
              "elapsed_s": time.monotonic() - started, "native_imports": 0,
              "training_calls": 0, "scientific_worker_starts": 0,
              "model_or_kernel_deserialization": 0}
    _save(root / "results.json", result)
    return result
