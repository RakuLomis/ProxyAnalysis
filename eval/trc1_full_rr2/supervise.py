"""Independent standard-library RR2 supervisor; never reads mutable ledgers.

It observes immutable control snapshots only while the child lives. Completion
is inspected after observed exit and is not inferred from return code zero.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import types

EXPECTED = dict(selections_completed=72, logical_models=432,
                source_prediction_rows=1728, outer_prediction_rows=14400,
                main_family=6)
RESERVE = 900.0
FINAL_RESERVE = 30.0


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def read_json(path):
    return json.loads(Path(path).read_bytes().decode("utf-8-sig"),
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def exclusive(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))
        stream.flush()
        os.fsync(stream.fileno())


def load_control(snapshot, expected):
    raw = snapshot.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError("Pinned source snapshot SHA mismatch")
    record = json.loads(raw)["modules"]["control_io"]
    source = record["source"].encode("utf-8")
    if hashlib.sha256(source).hexdigest() != record["sha256"]:
        raise RuntimeError("Frozen control_io source mismatch")
    module = types.ModuleType("rr2_supervisor_control_io")
    module.__file__ = record["path"]
    exec(compile(source, record["path"], "exec"), module.__dict__)
    return module


def scientific_complete(completion):
    return (completion.get("passed") is True and
            all(completion.get(k) == v for k, v in EXPECTED.items()) and
            completion.get("actual_H_pre_reads") == 0 and
            completion.get("target_U_training_numeric_reads") == 0)


def terminate_owned(child, actions):
    if child is None or child.poll() is not None:
        return
    child.terminate()
    actions.append(dict(action="terminate_owned_child", pid=child.pid, utc=utc()))
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        child.kill()
        actions.append(dict(action="kill_owned_child", pid=child.pid, utc=utc()))
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            actions.append(dict(action="owned_child_not_reaped", pid=child.pid))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--contract-sha256")
    args = parser.parse_args(argv)
    out = Path(os.path.abspath(args.out))
    root = Path(os.path.abspath(__file__)).parents[2]
    directory = out / "supervision"
    # A previous supervisor is never resumed or overwritten.
    if directory.exists() and any(directory.iterdir()):
        raise RuntimeError('A previous supervisor namespace must not be resumed or overwritten')
    directory.mkdir(parents=True, exist_ok=True)
    cfg_path = out / "recovery-contract.json"
    contract_raw = cfg_path.read_bytes()
    contract_sha = hashlib.sha256(contract_raw).hexdigest()
    if args.contract_sha256 and contract_sha != args.contract_sha256:
        raise RuntimeError("Recovery contract changed before supervision")
    cfg = read_json(cfg_path)
    prior = float(cfg["prior_seconds"])
    allowance = float(cfg["prep_allowance_seconds"])
    anchor = float(cfg["anchor_perf"])
    cap = float(cfg["cap_seconds"])
    estimate_gate = float(cfg["estimate_gate_seconds"])
    if not all(math.isfinite(x) for x in (prior, allowance, anchor, cap, estimate_gate)):
        raise RuntimeError("Nonfinite cumulative clock contract")
    if not (0 <= prior < cap and allowance >= 0 and 0 < estimate_gate <= cap):
        raise RuntimeError("Invalid cumulative clock contract")

    def cumulative():
        return prior + allowance + max(0.0, time.perf_counter() - anchor)

    def stamp(**fields):
        used = cumulative()
        return dict(fields, utc=utc(), supervisor_pid=os.getpid(),
                    prior_seconds=prior, prep_allowance_seconds=allowance,
                    cumulative_activity_seconds=used,
                    cumulative_cap_seconds=cap, estimate_gate_seconds=estimate_gate,
                    remaining_seconds=max(0.0, cap-used), budget_reset=False,
                    historical_stops_and_audit_gaps_preserved=True)

    sequence = 0

    def event(**fields):
        nonlocal sequence
        sequence += 1
        exclusive(directory / "events" / f"{sequence:06d}.json", stamp(**fields))

    snapshot = out / "source-snapshot.json"
    snapshot_sha = cfg["snapshot_sha256"]
    control = load_control(snapshot, snapshot_sha)
    observer = control.SnapshotObserver(out / "control-snapshots", cfg["run_id"],
                                       cfg["worker_id"], stale_after_s=120.0)
    python = str(cfg.get("python", "D:/Tools/Anaconda/envs/Pytorch312/python.exe"))
    boot = root / "eval/trc1_full_rr2/boot.py"

    def command(entry, extra=()):
        return [python, "-I", "-S", str(boot), "--snapshot", str(snapshot),
                "--sha", snapshot_sha, "--entry", entry, "--out", str(out), *extra]

    env = os.environ.copy()
    env.update(TRC1_SUPERVISED="1", TRC1_BOOT=str(anchor-allowance),
               TRC1_PRIOR_SECONDS=str(prior), TRC1_RUN_ID=str(cfg["run_id"]),
               TRC1_CAP_SECONDS=str(cap), TRC1_ESTIMATE_GATE_SECONDS=str(estimate_gate),
               TRC1_RECOVERY_SHA=contract_sha)
    child = None
    stdout = stderr = None
    raw_rc = None
    completion = {}
    error = None
    state = "initializing"
    actions = []
    close_errors = []
    readback = {}
    last_seq = -1
    last_stale = False
    try:
        event(stage="launch_registered", contract_sha256=contract_sha,
              snapshot_sha256=snapshot_sha, command=command("worker"),
              no_mutable_ledger_reads=True)
        if cumulative() >= cap-RESERVE:
            raise RuntimeError("Cumulative work deadline reached before launch")
        stdout = (directory / "worker.stdout.log").open("xb", buffering=0)
        stderr = (directory / "worker.stderr.log").open("xb", buffering=0)
        child = subprocess.Popen(command("worker"), cwd=str(root), env=env,
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        state = "child_running"
        event(stage=state, child_pid=child.pid)
        while child.poll() is None:
            if cumulative() >= cap-RESERVE:
                state = "stop_cumulative_work_budget"
                stop = directory / "stop-request.json"
                exclusive(stop, stamp(reason=state, child_pid=child.pid,
                                      scientific_complete=False))
                event(stage="stop_requested", child_pid=child.pid)
                grace = min(120.0, max(0.0, cap-cumulative()-FINAL_RESERVE-606.0))
                try:
                    child.wait(timeout=grace)
                    actions.append(dict(action="exited_in_finite_budget_grace"))
                except subprocess.TimeoutExpired:
                    terminate_owned(child, actions)
                break
            if (out / "control-snapshots").is_dir():
                observed = observer.poll()
                if observed["latest_seq"] != last_seq or observed["stale"] != last_stale:
                    event(stage="immutable_snapshot_observation", observation=observed,
                          stale_is_diagnostic_not_kill=True)
                    last_seq, last_stale = observed["latest_seq"], observed["stale"]
            time.sleep(10.0)
        raw_rc = child.poll()
        if raw_rc is None:
            raise RuntimeError("Owned child exit not observed")
        # Only now is completion a final child artifact, not a live control.
        final = out / "completion.json"
        if final.is_file():
            completion = read_json(final)
        if state != "stop_cumulative_work_budget":
            state = ("full_complete_pending_readback" if raw_rc == 0 and
                     scientific_complete(completion) else "stop_child_incomplete_or_failed")
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        state = "stop_supervisor_exception"
        terminate_owned(child, actions)
        raw_rc = None if child is None else child.poll()
    finally:
        for stream in (stdout, stderr):
            if stream is not None:
                try:
                    stream.flush()
                    os.fsync(stream.fileno())
                except BaseException as exc:
                    close_errors.append(repr(exc))
                finally:
                    try:
                        stream.close()
                    except BaseException as exc:
                        close_errors.append(repr(exc))
        exited = child is not None and raw_rc is not None
        exclusive(directory / "child-finalization.json", stamp(
            state=state, raw_returncode=raw_rc, child_exit_observed=exited,
            completion=completion, scientific_coverage_passed=scientific_complete(completion),
            completion_not_implied_by_returncode=True, error=error, actions=actions,
            descriptor_close_errors=close_errors))
        # Final child logs and journal are immutable only after observed exit.
        files = {}
        candidates = list(directory.rglob("*"))
        if exited:
            candidates += [out / "audits/execution-boundaries.jsonl"]
        for path in candidates:
            if path.is_file():
                files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        preseal = directory / "pre-readback-seal.json"
        exclusive(preseal, stamp(files=files, child_exit_observed=exited,
                  logs_closed=True, historical_audit_gaps_preserved=True,
                  self_hash_recursion=False))
        available = cap-cumulative()-FINAL_RESERVE-6.0
        if exited and available >= 1.0:
            rb_child = None
            try:
                limit = min(600.0, available)
                with (directory / "readback.stdout.log").open("xb", buffering=0) as rb_out, \
                     (directory / "readback.stderr.log").open("xb", buffering=0) as rb_err:
                    rb_child = subprocess.Popen(command("readback", ["--supervision-seal", str(preseal)]),
                        cwd=str(root), env=env, stdin=subprocess.DEVNULL, stdout=rb_out,
                        stderr=rb_err, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    try:
                        rb_rc = rb_child.wait(timeout=limit)
                    except subprocess.TimeoutExpired:
                        terminate_owned(rb_child, actions)
                        raise RuntimeError("Finite independent readback deadline")
                    finally:
                        rb_out.flush(); os.fsync(rb_out.fileno())
                        rb_err.flush(); os.fsync(rb_err.fileno())
                result_path = out / str(cfg.get("readback_result", "external-readback-01/verification.json"))
                result = read_json(result_path) if result_path.is_file() else {}
                readback = dict(raw_returncode=rb_rc, result=result,
                                result_present=result_path.is_file())
            except BaseException as exc:
                terminate_owned(rb_child, actions)
                readback = dict(error=repr(exc), passed=False)
        else:
            readback = dict(not_started=True, reason="No observed child exit or no finite remaining budget")
        qualified = (state == "full_complete_pending_readback" and not close_errors and
                     readback.get("raw_returncode") == 0 and
                     readback.get("result", {}).get("passed") is True and
                     readback.get("result", {}).get("scientific_full_coverage_passed") is True and
                     cumulative() < cap)
        if qualified:
            state = "complete_full_experiment_verified"
        elif state == "full_complete_pending_readback":
            state = "stop_independent_readback_not_verified"
        exclusive(directory / "finalization.json", stamp(state=state, passed=qualified,
            raw_returncode=raw_rc, readback=readback, actions=actions,
            full_experiment_started=child is not None, automatic_restart=False))
        if not qualified:
            exclusive(directory / "stopping-record.json", stamp(state=state, passed=False,
                all_old_stops_preserved=True, does_not_invalidate_compatible_endpoints=True))
        charge = math.ceil(cumulative()+FINAL_RESERVE)
        exclusive(directory / "budget-accounting.json", stamp(state=state,
            conservative_cumulative_charge_seconds=charge,
            remaining_full_seconds=max(0.0, cap-charge), tail_reserve_seconds=FINAL_RESERVE,
            supervisor_and_children_not_double_counted=True))
        final_files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in directory.rglob("*") if p.is_file()}
        exclusive(directory / "seal.json", stamp(state=state, passed=qualified,
            files=final_files, self_hash_recursion=False, no_post_seal_parent_mutation=True))
    return 0 if qualified else 2


if __name__ == "__main__":
    raise SystemExit(main())
