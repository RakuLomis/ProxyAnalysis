"""One bounded stdlib-only metadata repair run, never a P0/P1 launcher."""
import time
BOOT = time.perf_counter()
from pathlib import Path
import hashlib
import json
import math
import os
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1"
OBS = OUT / "supervision"
PRIOR_PATH = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03/external-closeout-01/budget-accounting.json"
PRIOR_SHA = "cc402bf92bb8cce25ff87dd636efd9af544c0f452a7e1a563114279286eda734"
ER2_SEAL_SHA = "5dfe40da7b2b773fdb27b604e747f6a2a091fb0057e11c8f43f784d1465825bc"
PRIOR = 740
PREPARATION_ALLOWANCE = 10
READBACK_ALLOWANCE = 10
ORIGINAL_LOCAL_SPENT = 48
CAP = 72


def local():
    return PREPARATION_ALLOWANCE + READBACK_ALLOWANCE + time.perf_counter() - BOOT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = OBS / name
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
        stream.write("\n"); stream.flush(); os.fsync(stream.fileno())
    os.replace(temp, path)


def main():
    if OUT.exists():
        raise RuntimeError("Refusing to overwrite existing ER3 repair")
    if Path(sys.executable).resolve() != Path("D:/Tools/Anaconda/envs/Pytorch312/python.exe").resolve():
        raise RuntimeError("Pytorch312 interpreter required")
    raw = PRIOR_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PRIOR_SHA
    prior = json.loads(raw)
    assert prior["conservative_cumulative_charge_seconds"] == PRIOR
    assert prior["pilot_cap_seconds"] == 1800 and not prior["full_experiment_started"]
    assert prior["original_request_local_charge_seconds"] == ORIGINAL_LOCAL_SPENT
    assert prior["original_request_local_cap_seconds"] == 120
    assert CAP == 120-ORIGINAL_LOCAL_SPENT
    OBS.mkdir(parents=True)
    code_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(CODE.glob("*.py"))}
    write("registration.json", dict(version="TRC1-ER3-C1-R1-R5-metadata-only-v1",
        pid=os.getpid(), prior_charge_seconds=PRIOR, preparation_allowance_seconds=PREPARATION_ALLOWANCE,
        local_cap_seconds=CAP, local_work_deadline_seconds=52, closeout_reserve_seconds=20,
        readback_allowance_seconds=READBACK_ALLOWANCE,
        original_local_spent_seconds=ORIGINAL_LOCAL_SPENT, original_local_cap_seconds=120,
        ER3_supervisor_seal_sha256="abf665a55f90fccb5094ab015572a94bb094e84ac5ffbfa557dba3cce2fc3777",
        pilot_cap_seconds=1800, boot_perf_counter=BOOT, prior_budget_sha256=PRIOR_SHA,
        prior_budget_path=PRIOR_PATH.relative_to(ROOT).as_posix(), ER2_seal_sha256=ER2_SEAL_SHA,
        code_hashes=code_hashes, expected_child=None, one_child_only=True,
        P0_P2_authorized=False, full_experiment_authorized=False,
        preparation_allowance_is_conservative_not_measured=True,
        continuation_contract_path="plan/TRC1-ER3-C1-historical-supplement-continuation-contract-20261022.md",
        continuation_contract_sha256=sha(ROOT/"plan/TRC1-ER3-C1-historical-supplement-continuation-contract-20261022.md")))
    command = [sys.executable, "-u", "-B", "-X", "faulthandler", str(CODE / "run_repair.py")]
    env = dict(os.environ, TRC1_ER3_BOOT=str(BOOT), PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    child = None; actions = []; error = None; rc = None
    with (OBS / "stdout.log").open("xb", buffering=0) as stdout, (OBS / "stderr.log").open("xb", buffering=0) as stderr:
        try:
            child = subprocess.Popen(command, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            write("launch.json", dict(command=command, child_pid=child.pid, parent_pid=os.getpid(),
                local_seconds=local(), inherited_environment_unchanged_except_logging=True))
            requested = False
            while child.poll() is None:
                if local() >= 52 and not requested:
                    write("stop-request.json", dict(reason="finite_metadata_work_budget", local_seconds=local()))
                    requested = True
                if local() >= CAP - 4:
                    child.terminate(); actions.append("terminate_own_child")
                    try:
                        child.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        child.kill(); actions.append("kill_own_child")
                        child.wait(timeout=1)
                    break
                time.sleep(.1)
            rc = child.poll()
        except BaseException as exc:
            error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
            if child is not None and child.poll() is None:
                child.terminate(); actions.append("terminate_own_child_after_parent_error")
                try: child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    child.kill(); child.wait(timeout=1); actions.append("kill_own_child_after_parent_error")
            rc = None if child is None else child.poll()
        finally:
            stdout.flush(); os.fsync(stdout.fileno()); stderr.flush(); os.fsync(stderr.fileno())
    completion_path = OUT / "completion.json"
    done = json.loads(completion_path.read_text(encoding="utf-8")) if completion_path.exists() else {}
    checks = {}
    if rc is not None:
        for name, expected in code_hashes.items():
            checks[name] = sha(ROOT / name) == expected
    evidence = {}
    child_seal = OUT / "seal.json"
    if child_seal.exists():
        evidence = json.loads(child_seal.read_text(encoding="utf-8")).get("files", {})
        for name, expected in evidence.items():
            checks[name] = sha(ROOT / name) == expected
    passed = bool(rc == 0 and done.get("passed") and checks and all(checks.values())
                  and not actions and error is None and local() + 1 <= CAP)
    charge = math.ceil(PRIOR + local() + 1)
    write("verification.json", dict(passed=passed, checks=checks,
        child_exit_observed=rc is not None, raw_returncode=rc,
        raw_returncode_hex=None if rc is None else hex(rc & 0xffffffff),
        termination_actions=actions, error=error, local_seconds=local(),
        metadata_only_qualified=passed, P0_P2_passed=False, full_experiment_started=False))
    write("budget-accounting.json", dict(prior_charge_seconds=PRIOR,
        preparation_allowance_seconds=PREPARATION_ALLOWANCE,
        readback_allowance_seconds=READBACK_ALLOWANCE,
        original_local_prior_charge_seconds=ORIGINAL_LOCAL_SPENT,
        original_local_cap_seconds=120,
        original_local_cumulative_charge_seconds=ORIGINAL_LOCAL_SPENT+charge-PRIOR,
        original_local_remaining_seconds=120-(ORIGINAL_LOCAL_SPENT+charge-PRIOR),
        measured_supervisor_seconds=time.perf_counter()-BOOT,
        local_activity_with_allowance_seconds=local(), tail_reserve_seconds=1,
        local_cap_seconds=CAP, conservative_cumulative_charge_seconds=charge,
        pilot_cap_seconds=1800, remaining_pilot_seconds=1800-charge,
        budget_reset=False, exceeded_local_cap=local()+1>CAP,
        parent_child_not_double_counted=True, full_budget_authorized=False,
        full_experiment_started=False))
    sealed_paths = [p for p in OBS.iterdir() if p.is_file() and not p.name.endswith(".tmp")]
    write("seal.json", dict(files={p.relative_to(ROOT).as_posix(): sha(p) for p in sealed_paths},
        code_hashes=code_hashes, child_exit_observed=rc is not None, self_hash_recursion=False))
    print(json.dumps(dict(passed=passed, raw_returncode=rc, cumulative_seconds=charge,
        remaining_seconds=1800-charge, local_seconds=local(), new_fits=0,
        P0_P2_restarted=False, report=done.get("report")), ensure_ascii=False))
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
