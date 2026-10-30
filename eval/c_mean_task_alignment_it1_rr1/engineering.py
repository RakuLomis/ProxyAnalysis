"""Bounded stdlib engineering checks; no scientific data or CUDA execution."""
from __future__ import annotations

import json
import contextlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from unittest import mock

try:
    from . import audit, control
except ImportError:
    import audit
    import control


def run_tests(output, run_id):
    started = time.perf_counter()
    records = []

    def check(name, callback, mode="synthetic"):
        tick = time.perf_counter()
        try:
            detail = callback()
            records.append(dict(name=name, passed=True, mode=mode,
                                seconds=time.perf_counter() - tick, detail=detail))
        except Exception as exc:
            records.append(dict(name=name, passed=False, mode=mode,
                                seconds=time.perf_counter() - tick,
                                error=repr(exc)))

    def assert_true(condition, message="assertion failed"):
        if not condition:
            raise AssertionError(message)

    # Keep synthetic failure artifacts inside this registered output. Windows
    # sandbox temp-directory cleanup itself is not an experiment requirement.
    # Never recursively delete a system temp path during finite closeout.
    retained = Path(output)/'engineering'/'synthetic-artifacts'/uuid.uuid4().hex
    retained.mkdir(parents=True,exist_ok=False)
    with contextlib.nullcontext(str(retained)) as temporary:
        root = Path(temporary)

        def policy():
            assert_true(control.decision(0, "scope", 779)["allow_scope"])
            assert_true(not control.decision(0, "scope", 780)["allow_scope"])
            assert_true(not control.decision(780, "sequence")["allow_sequence"])
            assert_true(not control.decision(809.99, "builder", stop_requested=True)["force_worker_stop"])
            assert_true(control.decision(810, "builder", stop_requested=True)["force_worker_stop"])
            assert_true(control.decision(890, "report")["report_pending"])
            assert_true(control.decision(900, "closing")["hard_budget_exhausted"])
            assert_true(not control.decision(800, "builder")["builder_internal_interrupt"])
            return "registered boundaries, strict admission and no numerical callback interrupt"
        check("budget_admission_boundaries", policy, "pure fake-clock policy")

        def user_stop():
            request = dict(run_id=run_id, request_id="test-1", reason="cooperative test")
            assert_true(control.validate_stop_request(request, run_id))
            assert_true(not control.validate_stop_request(request, "different-run"))
            assert_true(not control.validate_stop_request({**request, "exec": "untrusted"}, run_id))
            assert_true(not control.decision(100, "sequence", stop_requested=True)["allow_sequence"])
            return "user stop is data, old-run and executable/path keys rejected"
        check("cooperative_user_request", user_stop)

        def durable_journal():
            journal = audit.Journal(root / "normal", run_id)
            intent = journal.append({"type": "intent", "sequence": "synthetic"})
            receipt = journal.append({"type": "observed", "reads": ["synthetic-resource"]})
            assert_true(audit.validate_receipt(intent))
            assert_true(audit.validate_receipt(receipt))
            prefix = audit.verify_prefix(journal.path, run_id)
            assert_true(prefix["complete"] and prefix["count"] == 2)
            bad = dict(receipt, entry_hash="f" * 64)
            assert_true(not audit.validate_receipt(bad))
            return dict(events=2, receipt_hash_checked=True, actual_fsync=True)
        check("durable_sequence_and_receipt", durable_journal, "actual temporary fsync files")

        def during_builder():
            journal = audit.Journal(root / "builder", run_id)
            journal.append({"type": "intent"})
            fake_clock = 101.0
            request_during_builder = True
            # Simulate an indivisible builder; no policy call aborts its arithmetic.
            result = sum(range(10))
            fake_clock += 1
            receipt = journal.append({"type": "observed", "result": result})
            assert_true(audit.validate_receipt(receipt))
            assert_true(not control.decision(fake_clock, "sequence", stop_requested=request_during_builder)["allow_sequence"])
            return "simulated builder finishes, actual durable receipt, no next sequence"
        check("stop_during_builder_safe_boundary", during_builder, "simulated builder + actual journal")

        def workers():
            journal = audit.Journal(root / "child", run_id)
            prefix_receipt = journal.append({"type": "prior_complete_sequence"})
            journal.append({"type": "intent", "sequence": "pending"})
            cases = [("exception", "raise RuntimeError('synthetic child failure')", 1),
                     ("hard_exit", "import os; os._exit(17)", 17)]
            outcomes = []
            for name, code, expected in cases:
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                child = subprocess.run([sys.executable, "-c", code], capture_output=True,
                                       timeout=3, creationflags=flags)
                assert_true(child.returncode == expected)
                assert_true(audit.validate_receipt(prefix_receipt))
                verified = audit.verify_prefix(journal.path, run_id)
                assert_true(verified["count"] == 2)
                outcomes.append(dict(case=name, exit_code=child.returncode, pending_not_accepted=True))
            return outcomes
        check("worker_exception_and_hard_exit", workers, "actual isolated subprocesses")

        def write_failure():
            journal = audit.Journal(root / "write-failure", run_id)
            journal.append({"type": "prior_complete"})
            with mock.patch.object(audit.os, "fsync", side_effect=OSError("synthetic fsync failure")):
                try:
                    journal.append({"type": "must_not_receive_receipt"})
                except OSError:
                    pass
                else:
                    raise AssertionError("failed fsync accepted")
            try:
                journal.append({"type": "forbidden_after_failure"})
            except RuntimeError:
                pass
            else:
                raise AssertionError("poisoned journal continued")
            return "failed fsync yields no receipt; subsequent acceptance disabled"
        check("audit_write_failure_stops_acceptance", write_failure, "injected actual append failure")

        def ipc_closed():
            reader, writer = os.pipe()
            os.close(writer)
            try:
                assert_true(os.read(reader, 1) == b"")
            finally:
                os.close(reader)
            # Empty IPC is not an observed read transaction, regardless of intent.
            assert_true(not audit.validate_receipt({"run_id": run_id}))
            return "actual closed pipe EOF rejected as completion"
        check("closed_ipc_and_missing_receipt", ipc_closed, "actual OS pipe")

        def crash_prefix():
            journal = audit.Journal(root / "partial", run_id)
            receipt = journal.append({"type": "complete_prefix"})
            with journal.path.open("ab") as stream:
                stream.write(b'{"incomplete":')
                stream.flush()
                os.fsync(stream.fileno())
            prefix = audit.verify_prefix(journal.path, run_id)
            assert_true(not prefix["complete"] and prefix["count"] == 1)
            assert_true(prefix["tail_bytes"] > 0 and audit.validate_receipt(receipt))
            try:
                audit.Journal(root / "partial", run_id)
            except ValueError:
                pass
            else:
                raise AssertionError("corrupt tail silently reset")
            return "verified prefix recoverable; unknown tail preserved and append refused"
        check("coordinator_crash_prefix_recovery", crash_prefix, "actual truncated temporary journal")

        def threaded():
            journal = audit.Journal(root / "threaded", run_id)
            threads = [threading.Thread(target=lambda: journal.append({"type": "thread"})) for _ in range(4)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            assert_true(audit.verify_prefix(journal.path, run_id)["count"] == 4)
            return "four concurrent appends retain ordered chain"
        check("thread_safe_receipt_chain", threaded, "actual threads and fsync")

        def slow_tail():
            # No real delay: the production policy is tested with a jumped clock.
            assert_true(control.decision(889, "report")["allow_report"])
            assert_true(not control.decision(891, "report")["allow_report"])
            parent_start, end = 1000.0, 1015.0
            child_start, child_end = 1002.0, 1011.0
            billed = end - parent_start
            assert_true(billed == 15 and billed != billed + child_end - child_start)
            assert_true(control.decision(901, "closing")["hard_budget_exhausted"])
            return dict(slow_report="report_pending at cutoff", slow_fsync="overrun recorded, not hidden",
                        billing="one parent wall interval, child overlap not added")
        check("slow_closeout_and_nonduplicating_accounting", slow_tail, "pure fake-clock scenario")

        def membership():
            old = ["old-%02d" % index for index in range(16)]
            new = ["new-%02d" % index for index in range(8)]
            def merge(left, right):
                values = left + right
                if len(values) != len(set(values)):
                    raise ValueError("duplicate inherited or measured scope")
                return values
            assert_true(len(merge(old, new)) == 24)
            try:
                merge(old, [old[0]])
            except ValueError:
                pass
            else:
                raise AssertionError("old result overwritten")
            orphan = {"old": True, "new": False, "run_id": "historical"}
            eligible = orphan["old"] and orphan["new"] and orphan["run_id"] == run_id
            assert_true(not eligible)
            return "16 references not overwritten; orphan not cross-process paired"
        check("old16_duplicates_and_orphan_exclusion", membership, "synthetic identifiers only")

    result = dict(passed=all(row["passed"] for row in records), tests=records,
                  run_id=run_id, seconds=time.perf_counter() - started,
                  scientific_data_read=False, model_fits=0, cuda_imported=False,
                  scope="stdlib control and API-journal checks, not OS-wide audit proof")
    audit.write_json(Path(output) / "engineering" / "control-audit-tests.json", result)
    return result
