"""Standard-library full-rr1-01 supervisor with one cumulative monotonic clock.

This process never imports a numerical/data library.  It owns direct logs,
bounded stop/termination, and a separate post-exit byte-only readback process.
Historical stops and qualified pilot files are never rewritten.
"""
import time
PARENT_BOOT = time.perf_counter()
PREPARATION_ALLOWANCE = 120.

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
OBSERVER = OUT/'supervision'
PRIOR_FILE = ROOT/'outputs/task-risk-consistency-control-20261022/metadata-repair-01/report-closeout-01/budget-accounting.json'
PYTHON = Path('D:/Tools/Anaconda/envs/Pytorch312/python.exe')
VERSION = 'TRC1-full-RR1-supervised-v1'
PRIOR_SECONDS = 2906.
CAP_SECONDS = 46800.
ESTIMATE_GATE_SECONDS = 37440.
CLOSEOUT_RESERVE = 900.
READBACK_MAX = 600.
FINAL_PARENT_RESERVE = 30.
CHILD_CLOSEOUT_GRACE = 120.
TERMINATE_WAIT = 3.
KILL_WAIT = 3.
EXPECTED = dict(selections_completed=72, logical_models=432,
    source_prediction_rows=1728, outer_prediction_rows=14400, main_family=6)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def activity():
    return PREPARATION_ALLOWANCE + time.perf_counter() - PARENT_BOOT


def cumulative():
    return PRIOR_SECONDS + activity()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(',', ':'))+'\n').encode('utf-8')


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON: '+x)))


def write(name, value):
    path = (OBSERVER/name).resolve()
    if not path.is_relative_to(OBSERVER.resolve()):
        raise RuntimeError('Supervisor write escaped its own new root')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+f'.{os.getpid()}.tmp')
    with temp.open('wb') as stream:
        stream.write(encoded(value)); stream.flush(); os.fsync(stream.fileno())
    os.replace(temp, path)


def clock(**fields):
    used = cumulative()
    return dict(fields, utc=utc(), supervisor_pid=os.getpid(),
        prior_conservative_charge_seconds=PRIOR_SECONDS,
        supervisor_envelope_seconds=activity(), cumulative_activity_seconds=used,
        cumulative_activity_cap_seconds=CAP_SECONDS,
        conservative_estimate_gate_seconds=ESTIMATE_GATE_SECONDS,
        work_deadline_cumulative_seconds=CAP_SECONDS-CLOSEOUT_RESERVE,
        closeout_reserve_seconds=CLOSEOUT_RESERVE,
        remaining_seconds=max(0., CAP_SECONDS-used), observed_overrun_seconds=max(0., used-CAP_SECONDS),
        full_budget_authorized=True, budget_reset=False, automatic_restart=False)


def snapshot():
    result = {}
    for name in ['cost-ledger.json', 'progress.json', 'completion.json']:
        path = OUT/name
        if path.is_file():
            try:
                value = read_json(path)
                if isinstance(value, dict):
                    result[name] = value
            except (OSError, ValueError, TypeError) as exc:
                result[name] = dict(control_read_error=str(exc))
    latest = result.get('completion.json', result.get('cost-ledger.json', {}))
    return dict(expected=EXPECTED, latest_control=latest,
        completion_present='completion.json' in result,
        child_reported_passed=result.get('completion.json', {}).get('passed'),
        counts_may_lag_unsealed_work='completion.json' not in result,
        progress=result.get('progress.json', {}))


def scientific_complete(counts):
    value = counts.get('latest_control', {})
    return (counts.get('completion_present') is True and value.get('passed') is True and
            all(value.get(key) == expected for key, expected in EXPECTED.items()) and
            value.get('actual_H_pre_reads') == 0 and
            value.get('target_U_training_numeric_reads') == 0)


def terminate_owned(child, reason, graceful=False):
    actions = []
    if child is None or child.poll() is not None:
        return actions
    write('stop-request.json', clock(reason=reason, child_pid=child.pid,
        stop_means_unfinished_not_success=True, changed_science=False))
    if graceful:
        available = CAP_SECONDS-cumulative()-READBACK_MAX-FINAL_PARENT_RESERVE-TERMINATE_WAIT-KILL_WAIT
        if available > 0:
            try:
                child.wait(timeout=min(CHILD_CLOSEOUT_GRACE, available))
                actions.append(dict(action='child_exited_during_finite_closeout_grace', utc=utc()))
                return actions
            except subprocess.TimeoutExpired:
                actions.append(dict(action='finite_closeout_grace_exhausted', utc=utc()))
    if child.poll() is None:
        child.terminate()
        actions.append(dict(action='terminate_own_child', pid=child.pid, utc=utc()))
        try:
            child.wait(timeout=TERMINATE_WAIT)
        except subprocess.TimeoutExpired:
            child.kill()
            actions.append(dict(action='kill_own_child_after_finite_wait', pid=child.pid, utc=utc()))
            try:
                child.wait(timeout=KILL_WAIT)
            except subprocess.TimeoutExpired:
                actions.append(dict(action='own_child_not_reaped_within_finite_wait', utc=utc()))
    return actions


def child_process(command, env, stdout_path, stderr_path, timeout):
    """Finite stdlib helper; never overlaps another Popen child."""
    child = None
    with stdout_path.open('xb', buffering=0) as out, stderr_path.open('xb', buffering=0) as err:
        try:
            child = subprocess.Popen(command, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                stdout=out, stderr=err, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            rc = child.wait(timeout=max(.01, timeout))
        except BaseException:
            if child is not None and child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=TERMINATE_WAIT)
                except subprocess.TimeoutExpired:
                    child.kill(); child.wait(timeout=KILL_WAIT)
            raise
        finally:
            out.flush(); os.fsync(out.fileno()); err.flush(); os.fsync(err.fileno())
    return rc


def selftest(env):
    directory = OBSERVER/'selftest'
    directory.mkdir()
    out, err = directory/'child.stdout.log', directory/'child.stderr.log'
    code = ("import os,sys\ntry:\n"
            " sys.stdout.write('TRC1-selftest-stdout\\n');sys.stdout.flush()\n"
            " sys.stderr.write('TRC1-selftest-stderr\\n');sys.stderr.flush()\n"
            " os._exit(7)\nfinally:\n"
            " sys.stdout.write('UNEXPECTED-WORKER-FINALLY\\n');sys.stdout.flush()\n")
    rc = child_process([str(PYTHON), '-u', '-B', '-c', code], env, out, err, 10.)
    passed = (rc == 7 and out.read_bytes().replace(b'\r\n', b'\n') == b'TRC1-selftest-stdout\n' and
              err.read_bytes().replace(b'\r\n', b'\n') == b'TRC1-selftest-stderr\n')
    write('selftest/verification.json', clock(passed=passed, raw_returncode=rc,
        native_runtime_imported=False, numeric_reads=0, same_cumulative_clock=True,
        worker_finally_not_relied_on=True))
    if not passed:
        raise RuntimeError('Independent fatal-child direct-log selftest failed')


def raw_proof(path):
    proof = dict(path=rel(path), bytes=path.stat().st_size)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while True:
            if cumulative() >= CAP_SECONDS-READBACK_MAX-FINAL_PARENT_RESERVE:
                return dict(proof, sha256=None, hash_complete=False,
                            reason='Finite parent closeout reserve reached')
            block = stream.read(1024*1024)
            if not block:
                break
            digest.update(block)
    return dict(proof, sha256=digest.hexdigest(), hash_complete=True)


def boot_command(contract, args, entry, extra, receipt):
    """Pin the boot loader before executing exactly the bytes just verified."""
    name = rel(CODE/'snapshot_boot.py')
    expected = contract.get('code_sha256', {}).get(name)
    if not isinstance(expected, str) or len(expected) != 64:
        raise RuntimeError('Recovery contract does not pin the source snapshot loader')
    trampoline = ("import hashlib,pathlib,sys\n"
        "p=pathlib.Path(sys.argv[1]);expected=sys.argv[2]\n"
        "b=p.read_bytes()\n"
        "if hashlib.sha256(b).hexdigest()!=expected:raise RuntimeError('Pinned snapshot boot SHA mismatch')\n"
        "sys.argv=[str(p)]+sys.argv[3:]\n"
        "exec(compile(b,str(p),'exec',dont_inherit=True),"
        "{'__name__':'__main__','__file__':str(p)})\n")
    return [str(PYTHON), '-u', '-B', '-X', 'faulthandler', '-c', trampoline,
        str(CODE/'snapshot_boot.py'), expected, '--contract', str(args.contract),
        '--contract-sha256', args.contract_sha256, '--entry', entry,
        '--receipt', str(receipt), '--'] + list(extra)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--contract', type=Path, default=OUT/'recovery-contract.json')
    parser.add_argument('--contract-sha256', required=True)
    args = parser.parse_args(argv)
    # Only a frozen pre-created recovery contract may precede this supervisor.
    if OUT.exists() and {p.name for p in OUT.iterdir()} - {'recovery-contract.json'}:
        print('Refusing to overwrite or restart existing full-rr1-01 outputs', file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    OBSERVER.mkdir()
    child = None
    stdout = stderr = None
    rc = None
    state = 'supervisor_initializing'
    reason = error = None
    actions = []
    readback = None
    registration = None
    contract = None
    env = os.environ.copy()
    env.update(TRC1_BOOT=str(PARENT_BOOT-PREPARATION_ALLOWANCE), TRC1_PRIOR_SECONDS=str(PRIOR_SECONDS),
        TRC1_SUPERVISED='1', TRC1_FULL_CAP_SECONDS=str(CAP_SECONDS),
        TRC1_FULL_WORK_DEADLINE_SECONDS=str(CAP_SECONDS-CLOSEOUT_RESERVE),
        TRC1_FULL_ESTIMATE_GATE_SECONDS=str(ESTIMATE_GATE_SECONDS),
        PYTHONFAULTHANDLER='1', PYTHONUNBUFFERED='1')
    try:
        if Path(sys.executable).resolve() != PYTHON.resolve():
            raise RuntimeError('Supervisor must use unchanged Pytorch312 interpreter')
        frozen = sys.modules.get('_trc1_frozen_sources')
        if (not globals().get('__frozen_snapshot_execution__') or frozen is None or
                getattr(frozen, 'code_root', None) != str(CODE)):
            raise RuntimeError('Supervisor requires registered immutable memory source execution')
        if args.contract.resolve() != (OUT/'recovery-contract.json').resolve():
            raise RuntimeError('Recovery contract must be the frozen full-rr1-01 contract')
        payload = args.contract.read_bytes()
        if hashlib.sha256(payload).hexdigest() != args.contract_sha256:
            raise RuntimeError('Frozen recovery contract SHA mismatch')
        contract = read_json(args.contract)
        if not (contract.get('full_experiment_authorized') is True and
                contract.get('prior_conservative_charge_seconds') == PRIOR_SECONDS and
                contract.get('cumulative_activity_cap_seconds') == CAP_SECONDS and
                contract.get('conservative_estimate_gate_seconds') == ESTIMATE_GATE_SECONDS):
            raise RuntimeError('Recovery contract does not match explicit full-run authority')
        prior_bytes = PRIOR_FILE.read_bytes()
        prior = json.loads(prior_bytes.decode('utf-8-sig'))
        if prior.get('conservative_cumulative_charge_seconds') != PRIOR_SECONDS:
            raise RuntimeError('Accepted latest cumulative prior charge is not 2906 seconds')
        pinned_prior = contract.get('old_control_pins', {}).get(rel(PRIOR_FILE))
        if pinned_prior != hashlib.sha256(prior_bytes).hexdigest():
            raise RuntimeError('Latest cumulative budget source is not pinned by the recovery contract')
        registration = dict(version=VERSION, expected_output_root=rel(OUT),
            supervisor_pid=os.getpid(), child_pid=None, parent_boot_perfcounter=PARENT_BOOT,
            preparation_allowance_seconds=PREPARATION_ALLOWANCE,
            prior_activity_seconds=PRIOR_SECONDS, prior_budget_path=rel(PRIOR_FILE),
            prior_budget_sha256=hashlib.sha256(prior_bytes).hexdigest(),
            cumulative_activity_cap_seconds=CAP_SECONDS, conservative_estimate_gate_seconds=ESTIMATE_GATE_SECONDS,
            full_cap_seconds=CAP_SECONDS, estimate_gate_seconds=ESTIMATE_GATE_SECONDS,
            work_deadline_cumulative_seconds=CAP_SECONDS-CLOSEOUT_RESERVE,
            closeout_reserve_seconds=CLOSEOUT_RESERVE, readback_max_seconds=READBACK_MAX,
            full_budget_authorized=True, full_experiment_authorized=True,
            recovery_contract_path=rel(args.contract), recovery_contract_sha256=args.contract_sha256,
            code_hashes=contract.get('code_sha256', {}), historical_audit_gaps_preserved=True,
            immutable_authenticated_memory_source_execution=True,
            memory_source_count=len(frozen.bytes),
            unchanged_dependencies_model_loss_permissions_and_numeric_gates=True,
            automatic_restart=False, launch_attempts=1)
        write('registration.json', registration)
        selftest(env)
        import snapshot_boot
        loader_test = snapshot_boot.synthetic_loader_tests(OBSERVER/'loader-selftest')
        write('loader-selftest-summary.json', clock(**loader_test))
        pre_cmd = boot_command(contract, args, 'recovery',
            ['--preverify', '--contract', str(args.contract),
             '--contract-sha256', args.contract_sha256, '--output-root', str(OUT)],
            OBSERVER/'preverification-source-snapshot.json')
        pre_rc = child_process(pre_cmd, env, OBSERVER/'preverification.stdout.log',
            OBSERVER/'preverification.stderr.log', min(300., CAP_SECONDS-CLOSEOUT_RESERVE-cumulative()))
        pre = read_json(OUT/'preverification/verification.json')
        if pre_rc != 0 or pre.get('passed') is not True:
            raise RuntimeError('Independent compatible-artifact preverification failed')
        registration.update(preverification_raw_returncode=pre_rc,
            preverification_seal_sha256=hashlib.sha256((OUT/'preverification/seal.json').read_bytes()).hexdigest(),
            preverification_completed_before_native_worker=True)
        write('registration.json', registration)
        if cumulative() >= CAP_SECONDS-CLOSEOUT_RESERVE:
            raise RuntimeError('Work deadline reached before native worker')
        command = boot_command(contract, args, 'runner', [], OBSERVER/'worker-source-snapshot.json')
        stdout = (OBSERVER/'child.stdout.log').open('xb', buffering=0)
        stderr = (OBSERVER/'child.stderr.log').open('xb', buffering=0)
        write('launch-intent.json', clock(command=command, cwd=str(ROOT), direct_log_files=True,
            stdout_stderr_PIPE_used=False, DLL_PATH_and_dependencies_changed=False))
        child = subprocess.Popen(command, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        registration.update(child_pid=child.pid, child_spawned_utc=utc())
        write('registration.json', registration)
        state = 'child_running'
        next_heartbeat = 0.
        while child.poll() is None:
            if cumulative() >= CAP_SECONDS-CLOSEOUT_RESERVE:
                reason = 'cumulative_full_work_deadline_closeout_reserve'
                actions.extend(terminate_owned(child, reason, graceful=True))
                break
            if activity() >= next_heartbeat:
                write('heartbeat.json', clock(state=state, child_pid=child.pid, counts=snapshot()))
                next_heartbeat = activity()+5.
            time.sleep(.5)
        rc = child.poll()
        forced = any(a['action'].startswith(('terminate_', 'kill_')) for a in actions)
        if rc == 0 and scientific_complete(snapshot()) and not forced:
            state = 'full_complete_pending_independent_readback'
        elif reason is not None:
            state = 'stop_cumulative_full_budget'
        else:
            state, reason = 'stop_child_unexpected_or_incomplete_exit', 'child_exit_or_coverage_not_qualified'
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        state, reason = 'stop_supervision_exception', 'supervisor_exception'
        try:
            actions.extend(terminate_owned(child, reason, graceful=False))
        except BaseException as stop_exc:
            actions.append(dict(action='termination_exception', type=type(stop_exc).__name__, message=str(stop_exc)))
        rc = None if child is None else child.poll()
    finally:
        close_errors = []
        for stream in [stdout, stderr]:
            if stream is not None:
                try:
                    stream.flush(); os.fsync(stream.fileno())
                except BaseException as exc:
                    close_errors.append(dict(type=type(exc).__name__, message=str(exc)))
                finally:
                    try:
                        stream.close()
                    except BaseException as exc:
                        close_errors.append(dict(type=type(exc).__name__, message=str(exc)))
        candidates = [OBSERVER/'child.stdout.log', OBSERVER/'child.stderr.log',
            OBSERVER/'entry-import-boundaries.jsonl', OUT/'audits/execution-boundaries.jsonl',
            OBSERVER/'preverification.stdout.log', OBSERVER/'preverification.stderr.log',
            OBSERVER/'preverification-source-snapshot.json', OBSERVER/'worker-source-snapshot.json',
            OBSERVER/'loader-selftest-summary.json']
        proofs = [raw_proof(path) for path in candidates if path.is_file()] if child is None or rc is not None else []
        write('journal-and-log-seal.json', clock(child_exit_observed=rc is not None,
            raw_returncode=rc, files=proofs, descriptor_close_errors=close_errors,
            journal_is_final_after_child_exit=rc is not None,
            historical_audit_gaps_preserved=True, self_hash_recursion=False))
        counts = snapshot()
        evidence = dict(version=VERSION, state=state, child_pid=None if child is None else child.pid,
            raw_returncode=rc, raw_returncode_unsigned_hex=None if rc is None else hex(rc & 0xffffffff),
            reason=reason, error=error, termination_actions=actions, descriptor_close_errors=close_errors,
            counts=counts, historical_audit_gaps_preserved=True,
            external_observation_not_reconstructed_access_audit=True,
            completion_is_not_implied_by_process_exit=True, full_experiment_started=child is not None,
            abnormal_exit_may_leave_new_child_audit_gap=state != 'full_complete_pending_independent_readback')
        write('child-finalization.json', clock(**evidence))
        write('pre-readback-budget.json', clock(stage='before_independent_readback',
            prior_charge_seconds=PRIOR_SECONDS, preparation_allowance_seconds=PREPARATION_ALLOWANCE,
            readback_max_seconds=READBACK_MAX, final_parent_reserve_seconds=FINAL_PARENT_RESERVE,
            supervisor_and_child_time_not_double_counted=True))
        available = CAP_SECONDS-cumulative()-FINAL_PARENT_RESERVE-TERMINATE_WAIT-KILL_WAIT
        if rc is not None and available >= 30 and registration is not None and contract is not None:
            try:
                cap = min(READBACK_MAX, available)
                reg_sha = hashlib.sha256((OBSERVER/'registration.json').read_bytes()).hexdigest()
                command = boot_command(contract, args, 'verify_closeout',
                    ['--registration-sha256', reg_sha, '--local-cap-seconds', str(cap)],
                    OBSERVER/'readback-source-snapshot.json')
                readback_rc = child_process(command, env, OBSERVER/'readback.stdout.log',
                    OBSERVER/'readback.stderr.log', cap+2.)
                result = read_json(OUT/'external-readback-01/verification.json')
                readback = dict(raw_returncode=readback_rc, result=result,
                    seal_sha256=hashlib.sha256((OUT/'external-readback-01/seal.json').read_bytes()).hexdigest())
            except BaseException as exc:
                readback = dict(raw_returncode=None, error=dict(type=type(exc).__name__, message=str(exc)))
        else:
            readback = dict(not_started=True, reason='No observed child exit or insufficient finite closeout budget')
        qualified = (state == 'full_complete_pending_independent_readback' and
            readback.get('raw_returncode') == 0 and readback.get('result', {}).get('passed') is True and
            readback.get('result', {}).get('scientific_full_coverage_passed') is True and
            not close_errors and cumulative() < CAP_SECONDS)
        if qualified:
            state = 'complete_full_experiment_verified'
        elif state == 'full_complete_pending_independent_readback':
            state, reason = 'stop_independent_closeout_not_verified', 'Independent readback incomplete or failed'
        write('finalization.json', clock(version=VERSION, state=state, passed=qualified,
            child_finalization_path=rel(OBSERVER/'child-finalization.json'), readback=readback,
            raw_returncode=rc, reason=reason, full_experiment_started=child is not None,
            historical_audit_gaps_preserved=True, no_training_restart=True))
        if not qualified:
            write('stopping-record.json', clock(state=state, passed=False, reason=reason,
                all_old_stops_preserved=True, no_automatic_restart=True,
                does_not_invalidate_compatible_qualified_endpoints=True))
        charge = math.ceil(cumulative()+10.)+1
        write('budget-accounting.json', clock(state=state, passed=qualified,
            conservative_cumulative_charge_seconds=charge,
            preparation_allowance_seconds=PREPARATION_ALLOWANCE, tail_reserve_seconds=11,
            remaining_full_seconds=max(0., CAP_SECONDS-charge),
            original_charge_seconds=PRIOR_SECONDS,
            exact_original_activity_unknown=True, supervisor_child_readback_time_not_double_counted=True,
            all_helper_native_worker_seal_and_readback_time_in_same_clock=True,
            full_experiment_started=child is not None))
        paths = [p for p in OBSERVER.rglob('*') if p.is_file() and p.name != 'seal.json']
        # Small parent control files/logs only; no scientific or legacy payload.
        files = {}
        for path in paths:
            if cumulative() >= CAP_SECONDS-.25:
                break
            files[rel(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        write('seal.json', clock(version=VERSION, files=files,
            parent_artifacts_complete=len(files) == len(paths), passed=qualified,
            readback_seal_sha256=readback.get('seal_sha256'),
            self_hash_recursion=False, no_post_seal_parent_mutation=True))
    return 0 if qualified else 2


if __name__ == '__main__':
    sys.exit(main())

