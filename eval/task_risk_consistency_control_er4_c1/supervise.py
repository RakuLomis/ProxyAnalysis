"""Standard-library TRC1 ER4-C1 observer; launches at most one child.

The observer owns independent durable stdout/stderr and closeout records.  It
does not import common, Torch, pandas, Arrow, or any scientific implementation.
The inherited charge is conservative historical accounting, not a newly
measured process-active duration.  Nothing here authorizes a full experiment.
"""
import time
PARENT_BOOT = time.perf_counter()  # Before the remaining supervisor imports.
PREPARATION_ALLOWANCE = 40.
READBACK_ALLOWANCE = 40.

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
OUT = ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1'
OBSERVER = OUT/'supervision'
PRIOR_FILE = ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-04/analysis-closeout-01/budget-accounting.json'
PYTHON = Path('D:/Tools/Anaconda/envs/Pytorch312/python.exe')
VERSION = 'TRC1-ER4-C1-supervised-v1'
PILOT_CAP = 3000.
CLOSEOUT_RESERVE = 100.
CHILD_CLOSEOUT_GRACE = 45.
TERMINATE_WAIT = 3.
KILL_WAIT = 3.
EXPECTED_PRIOR = 1783.
EXPECTED_FITS = 256
EXPECTED_FOLDS = 64
_PRIOR = EXPECTED_PRIOR
RECOVERY_CONTRACT = ROOT/'plan/TRC1-ER4-C1-finite-continuation-contract-20261022.json'
RECOVERY_CONTRACT_SHA = '79ac3e133832b849ea571776aca64d27db4106a4203b4f84023cf71d9fc88e93'


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def parent_activity():
    return PREPARATION_ALLOWANCE+time.perf_counter()-PARENT_BOOT


def cumulative():
    return _PRIOR+parent_activity()


def _encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       allow_nan=False, separators=(',', ':'))+'\n').encode('utf-8')


def write(name, value):
    path = (OBSERVER/name).resolve()
    if not path.is_relative_to(OBSERVER.resolve()):
        raise RuntimeError('Supervisor write escaped its independent observer root')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+f'.{os.getpid()}.tmp')
    with temp.open('wb') as stream:
        stream.write(_encoded(value)); stream.flush(); os.fsync(stream.fileno())
    os.replace(temp, path)


def _read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'),
                      parse_constant=lambda value: (_ for _ in ()).throw(
                          ValueError('nonfinite JSON constant: '+value)))


def _optional_json(path):
    if not path.exists():
        return None, None
    try:
        return _read_json(path), None
    except (OSError, ValueError, TypeError) as exc:
        return None, dict(type=type(exc).__name__, message=str(exc))


def _snapshot_counts():
    """Only control ledgers/completion, never predictions or model payloads."""
    ledger, ledger_error = _optional_json(OUT/'cost-ledger.json')
    completion, completion_error = _optional_json(OUT/'completion.json')
    latest = completion if isinstance(completion, dict) else (
        ledger if isinstance(ledger, dict) else {})
    accepted = latest.get('fits_accepted')
    folds = latest.get('completed_folds')
    valid_accepted = isinstance(accepted, int) and not isinstance(accepted, bool) and accepted >= 0
    valid_folds = isinstance(folds, int) and not isinstance(folds, bool) and folds >= 0
    return dict(reported_fits_started=latest.get('fits_started'),
        reported_fits_accepted=accepted, reported_completed_folds=folds,
        remaining_fits_from_latest_report=max(0, EXPECTED_FITS-accepted) if valid_accepted else None,
        remaining_folds_from_latest_report=max(0, EXPECTED_FOLDS-folds) if valid_folds else None,
        expected_pilot_fits=EXPECTED_FITS, expected_pilot_folds=EXPECTED_FOLDS,
        completion_present=isinstance(completion, dict),
        child_reported_passed=completion.get('passed') if isinstance(completion, dict) else None,
        child_reported_state=completion.get('state') if isinstance(completion, dict) else None,
        counts_may_lag_unsealed_child_activity=not isinstance(completion, dict),
        control_read_errors=dict(ledger=ledger_error, completion=completion_error))


def _clock(**fields):
    observed_activity = parent_activity()
    observed_cumulative = _PRIOR+observed_activity
    return dict(fields, observed_utc=utc(), supervisor_pid=os.getpid(),
        supervisor_activity_seconds=observed_activity,
        prior_activity_seconds=_PRIOR, cumulative_activity_seconds=observed_cumulative,
        pilot_cap_seconds=PILOT_CAP, closeout_reserve_seconds=CLOSEOUT_RESERVE,
        remaining_seconds=max(0., PILOT_CAP-observed_cumulative),
        raw_cap_minus_activity_seconds=PILOT_CAP-observed_cumulative,
        observed_overrun_seconds=max(0., observed_cumulative-PILOT_CAP), budget_reset=False,
        full_budget_authorized=False, automatic_restart=False)


def _stop_child(child, reason, graceful):
    """Address only this Popen child; no shell command, process tree or PID scan."""
    actions = []
    if child is None or child.poll() is not None:
        return actions
    write('stop-request.json', _clock(child_pid=child.pid, reason=reason,
        source='external-supervisor', scientific_setting_changes=False,
        stop_means_unfinished_not_success=True))
    if graceful:
        # The child enforces the same work deadline in its original guard.
        # This wait is solely its finite closeout window, not extra fit time.
        try:
            # Preserve the original 1740 work deadline and leave explicit room
            # for owned-child termination, parent sealing and independent readback.
            available = PILOT_CAP-cumulative()-READBACK_ALLOWANCE-1.-TERMINATE_WAIT-KILL_WAIT-10.
            child.wait(timeout=max(.01,min(CHILD_CLOSEOUT_GRACE,available)))
            actions.append(dict(action='child_completed_during_closeout_grace', utc=utc()))
            return actions
        except subprocess.TimeoutExpired:
            actions.append(dict(action='closeout_grace_expired', utc=utc()))
    if child.poll() is None:
        child.terminate()
        actions.append(dict(action='terminate_own_child', child_pid=child.pid, utc=utc()))
        try:
            child.wait(timeout=TERMINATE_WAIT)
        except subprocess.TimeoutExpired:
            child.kill()
            actions.append(dict(action='kill_own_child_after_terminate_timeout', child_pid=child.pid, utc=utc()))
            try:
                child.wait(timeout=KILL_WAIT)
            except subprocess.TimeoutExpired:
                actions.append(dict(action='own_child_not_reaped_within_finite_wait', utc=utc()))
    return actions


def _log_proof(path):
    result = dict(path=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while True:
            if cumulative() >= PILOT_CAP-READBACK_ALLOWANCE-11.:
                result.update(sha256=None, hash_complete=False,
                              reason='finite closeout budget: raw log retained without full hash')
                return result
            block = stream.read(1024*1024)
            if not block:
                break
            digest.update(block)
    result.update(sha256=digest.hexdigest(), hash_complete=True)
    return result


def _selftest(env):
    """One stdlib-only os._exit(7) child, before any scientific worker.

    This test shares PARENT_BOOT and the inherited charge.  Its expected fatal
    exit is not a training restart and cannot open a package or CUDA runtime.
    """
    started = parent_activity()
    directory = OBSERVER/'selftest'
    directory.mkdir()
    out_path, err_path = directory/'child.stdout.log', directory/'child.stderr.log'
    code = ("import os,sys\ntry:\n"
            " sys.stdout.write('TRC1-selftest-stdout\\n');sys.stdout.flush()\n"
            " sys.stderr.write('TRC1-selftest-stderr\\n');sys.stderr.flush()\n"
            " os._exit(7)\nfinally:\n"
            " sys.stdout.write('UNEXPECTED-WORKER-FINALLY\\n');sys.stdout.flush()\n")
    fake = None
    with out_path.open('xb', buffering=0) as out, err_path.open('xb', buffering=0) as err:
        try:
            fake = subprocess.Popen([str(PYTHON), '-u', '-B', '-X', 'faulthandler', '-c', code],
                cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            raw_returncode = fake.wait(timeout=10.)
        except BaseException:
            if fake is not None and fake.poll() is None:
                fake.terminate()
                try:
                    fake.wait(timeout=TERMINATE_WAIT)
                except subprocess.TimeoutExpired:
                    fake.kill(); fake.wait(timeout=KILL_WAIT)
            raise
        finally:
            out.flush(); os.fsync(out.fileno()); err.flush(); os.fsync(err.fileno())
    out_bytes, err_bytes = out_path.read_bytes(), err_path.read_bytes()
    passed = (raw_returncode == 7
              and out_bytes in (b'TRC1-selftest-stdout\n', b'TRC1-selftest-stdout\r\n')
              and err_bytes in (b'TRC1-selftest-stderr\n', b'TRC1-selftest-stderr\r\n'))
    value = _clock(version=VERSION, passed=passed, synthetic_only=True,
        real_scientific_worker_started=False, raw_returncode=raw_returncode,
        raw_returncode_unsigned_hex=hex(raw_returncode & 0xffffffff),
        stdout_exact=out_bytes in (b'TRC1-selftest-stdout\n', b'TRC1-selftest-stdout\r\n'),
        stderr_exact=err_bytes in (b'TRC1-selftest-stderr\n', b'TRC1-selftest-stderr\r\n'),
        worker_finally_marker_present=b'UNEXPECTED-WORKER-FINALLY' in out_bytes,
        external_closeout_after_worker_os_exit=True, own_test_seconds=parent_activity()-started,
        new_fits=0, numeric_package_reads=0, CUDA_imported=False,
        stdout=dict(path=out_path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(out_bytes).hexdigest()),
        stderr=dict(path=err_path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(err_bytes).hexdigest()))
    write('selftest/finalization.json', value)
    durable = _read_json(directory/'finalization.json')
    if not passed or durable != value or durable['raw_returncode'] != 7:
        raise RuntimeError('Independent observer fatal-child selftest did not pass')
    write('selftest/verification.json', _clock(passed=True, durable_finalization_reopened=True,
        raw_returncode_preserved=True, logs_durable=True, no_worker_finally=True,
        selftest_cost_in_same_cumulative_clock=True))
    return dict(passed=True, raw_returncode=7, seconds=parent_activity()-started,
                evidence='supervision/selftest/finalization.json')


def main():
    global _PRIOR
    child = None
    stdout = stderr = None
    error = None
    timeout = False
    actions = []
    observed_exit = None
    returncode = None
    stop_reason = None
    registration = None
    state = 'supervisor_not_started'
    # This is a new observer root, never a resume into a partially written run.
    if OUT.exists():
        print('Refusing to overwrite existing ER4 output; no child started: '+str(OUT), file=sys.stderr)
        return 2
    OUT.mkdir(parents=True)
    OBSERVER.mkdir()
    try:
        contract_bytes = RECOVERY_CONTRACT.read_bytes()
        if hashlib.sha256(contract_bytes).hexdigest() != RECOVERY_CONTRACT_SHA:
            raise RuntimeError('Frozen finite-continuation contract SHA changed')
        recovery_contract = _read_json(RECOVERY_CONTRACT)
        if recovery_contract['pilot_cap_seconds'] != PILOT_CAP or recovery_contract['prior_conservative_charge_seconds'] != EXPECTED_PRIOR or recovery_contract['full_experiment_authorized']:
            raise RuntimeError('Finite-continuation authority differs')
        prior_bytes = PRIOR_FILE.read_bytes()
        inherited = json.loads(prior_bytes.decode('utf-8-sig'))
        charge = inherited['conservative_cumulative_charge_seconds']
        if isinstance(charge, bool) or not isinstance(charge, (int, float)) or not math.isfinite(charge):
            raise RuntimeError('Invalid inherited activity charge')
        _PRIOR = float(charge)
        if _PRIOR != EXPECTED_PRIOR or inherited['pilot_cap_seconds'] != 1800.:
            raise RuntimeError('Inherited budget differs from registered1783 prior and3000 continuation policy')
        if PYTHON.resolve() != Path(sys.executable).resolve():
            raise RuntimeError('Supervisor must itself run with the designated Pytorch312 Python')
        if cumulative() >= PILOT_CAP-CLOSEOUT_RESERVE:
            raise RuntimeError('No authorized pilot work remains after inherited charge')
        script = CODE/'run_pilot.py'
        if not script.is_file():
            raise RuntimeError('Independent ER4 child runner is missing')
        registration = dict(version=VERSION, prior_activity_seconds=_PRIOR,
            pilot_cap_seconds=PILOT_CAP, closeout_reserve_seconds=CLOSEOUT_RESERVE,
            work_deadline_cumulative_seconds=PILOT_CAP-CLOSEOUT_RESERVE,
            child_closeout_grace_seconds=CHILD_CLOSEOUT_GRACE,
            terminate_wait_seconds=TERMINATE_WAIT, kill_wait_seconds=KILL_WAIT,
            expected_output_root=OUT.relative_to(ROOT).as_posix(), child_pid=None,
            supervisor_pid=os.getpid(), parent_boot_perfcounter=PARENT_BOOT,
            registration_utc=utc(), prior_budget_path=PRIOR_FILE.relative_to(ROOT).as_posix(),
            prior_budget_sha256=hashlib.sha256(prior_bytes).hexdigest(),
            inherited_exact_original_activity_unknown=inherited.get('exact_original_activity_unknown'),
            inherited_charge_is_not_measured_process_activity=True,
            historical_audit_gaps_preserved=True, full_budget_authorized=False,
            automatic_restart=False, launch_attempts=1)
        write('registration.json', registration)
        command = [str(PYTHON), '-u', '-B', '-X', 'faulthandler', str(script)]
        env = os.environ.copy()
        env.update(TRC1_BOOT=str(PARENT_BOOT-PREPARATION_ALLOWANCE), TRC1_PRIOR_SECONDS=str(_PRIOR),
                   TRC1_SUPERVISED='1', PYTHONFAULTHANDLER='1', PYTHONUNBUFFERED='1')
        registration['stdlib_fatal_exit_selftest'] = _selftest(env)
        pre_command = [str(PYTHON), '-u', '-B', str(CODE/'preverify.py'),
            '--contract', str(RECOVERY_CONTRACT), '--contract-sha256', RECOVERY_CONTRACT_SHA]
        with (OBSERVER/'preverification.stdout.log').open('xb',buffering=0) as pre_out, (OBSERVER/'preverification.stderr.log').open('xb',buffering=0) as pre_err:
            pre_child = subprocess.Popen(pre_command,cwd=str(ROOT),env=env,stdin=subprocess.DEVNULL,
                stdout=pre_out,stderr=pre_err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                pre_rc=pre_child.wait(timeout=60.)
            except subprocess.TimeoutExpired:
                pre_child.terminate()
                try:pre_child.wait(timeout=3.)
                except subprocess.TimeoutExpired:pre_child.kill();pre_child.wait(timeout=3.)
                raise RuntimeError('Preverification finite60second activity stopped; no worker started')
            pre_out.flush();os.fsync(pre_out.fileno());pre_err.flush();os.fsync(pre_err.fileno())
        pre_result=_read_json(OUT/'preverification/verification.json')
        if pre_rc!=0 or pre_result.get('passed') is not True:
            raise RuntimeError('Independent old-artifact preverification failed; no worker started')
        registration.update(preverification_raw_returncode=pre_rc,
            preverification_seal_sha256=hashlib.sha256((OUT/'preverification/seal.json').read_bytes()).hexdigest(),
            recovery_contract_path=RECOVERY_CONTRACT.relative_to(ROOT).as_posix(),
            recovery_contract_sha256=RECOVERY_CONTRACT_SHA,
            old_reused_fit_expected=176,new_fit_expected=80,
            preverification_completed_before_native_worker=True)
        write('registration.json', registration)
        if cumulative() >= PILOT_CAP-CLOSEOUT_RESERVE:
            raise RuntimeError('Pilot work deadline reached during observer selftest; no worker launched')
        stdout = (OBSERVER/'child.stdout.log').open('xb', buffering=0)
        stderr = (OBSERVER/'child.stderr.log').open('xb', buffering=0)
        write('launch-intent.json', _clock(command=command, cwd=str(ROOT), child_pid=None,
            direct_log_files=True, stdout_stderr_PIPE_used=False,
            DLL_PATH_OMP_policies_changed=False))
        child = subprocess.Popen(command, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        registration.update(child_pid=child.pid, child_spawned_utc=utc())
        write('registration.json', registration)
        state = 'child_running'
        next_heartbeat = 0.
        while True:
            returncode = child.poll()
            if returncode is not None:
                observed_exit = utc()
                break
            if cumulative() >= PILOT_CAP-CLOSEOUT_RESERVE:
                timeout = True
                stop_reason = 'cumulative_pilot_work_deadline_closeout_reserve'
                actions.extend(_stop_child(child, stop_reason, graceful=True))
                returncode = child.poll()
                observed_exit = utc() if returncode is not None else None
                break
            if parent_activity() >= next_heartbeat:
                write('heartbeat.json', _clock(state=state, child_pid=child.pid,
                    raw_returncode=None, counts=_snapshot_counts()))
                next_heartbeat = parent_activity()+1.
            time.sleep(.25)
        counts = _snapshot_counts()
        child_success = (returncode == 0 and counts['child_reported_passed'] is True
                         and counts['reported_fits_accepted'] == EXPECTED_FITS
                         and counts['reported_completed_folds'] == EXPECTED_FOLDS)
        forced = any(v.get('action') in {'terminate_own_child','kill_own_child_after_terminate_timeout'} for v in actions)
        if child_success and cumulative() < PILOT_CAP and not forced:
            state = 'child_pilot_complete_pending_full_budget_confirmation'
        elif timeout:
            state = 'stop_cumulative_pilot_budget'
        else:
            state = 'stop_child_unexpected_or_incomplete_exit'
            stop_reason = 'child_returncode_or_completion_not_qualified'
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        state = 'stop_supervision_exception'
        stop_reason = 'supervisor_exception'
        try:
            actions.extend(_stop_child(child, stop_reason, graceful=False))
        except BaseException as stop_exc:
            actions.append(dict(action='termination_exception', type=type(stop_exc).__name__,
                                message=str(stop_exc), utc=utc()))
        returncode = None if child is None else child.poll()
        observed_exit = utc() if child is not None and returncode is not None else None
    finally:
        # Direct child log descriptors are independent of Python's captured
        # stdout/stderr. Native fatal diagnostics are retained byte-for-byte.
        descriptor_close_errors = []
        for stream in (stdout, stderr):
            if stream is not None:
                try:
                    stream.flush(); os.fsync(stream.fileno())
                except BaseException as exc:
                    descriptor_close_errors.append(dict(type=type(exc).__name__, message=str(exc)))
                finally:
                    try:
                        stream.close()
                    except BaseException as exc:
                        descriptor_close_errors.append(dict(type=type(exc).__name__, message=str(exc)))
        counts = _snapshot_counts()
        journal_path = OUT/'audits/execution-boundaries.jsonl'
        sealed_paths = [path for path in (OBSERVER/'child.stdout.log', OBSERVER/'child.stderr.log',
                                         journal_path, OBSERVER/'entry-import-boundaries.jsonl',
                                         OBSERVER/'preverification.stdout.log', OBSERVER/'preverification.stderr.log') if path.is_file()]
        if returncode is not None:
            sealed_proofs = [_log_proof(path) for path in sealed_paths]
        else:
            sealed_proofs = [dict(path=path.relative_to(ROOT).as_posix(),
                bytes=path.stat().st_size, sha256=None, hash_complete=False,
                reason='child exit not observed; mutable file not claimed sealed') for path in sealed_paths]
        external_seal = _clock(version=VERSION, child_exit_observed=returncode is not None,
            raw_returncode=returncode, files=sealed_proofs,
            worker_boundary_journal_present=journal_path.is_file(),
            journal_is_final_after_child_exit=returncode is not None and journal_path.is_file(),
            historical_audit_gaps_preserved=True, descriptor_close_errors=descriptor_close_errors,
            child_scientific_success_not_implied=True, self_hash_recursion=False)
        write('journal-and-log-seal.json', external_seal)
        evidence = dict(version=VERSION, state=state, child_pid=None if child is None else child.pid,
            raw_returncode=returncode,
            raw_returncode_unsigned_hex=None if returncode is None else hex(returncode & 0xffffffff),
            observed_child_exit_utc=observed_exit, exact_kernel_exit_time_claimed=False,
            timed_out=timeout, work_deadline_observed=timeout, stop_reason=stop_reason, error=error, termination_actions=actions,
            counts=counts, child_access_audit_file_present=(OUT/'audits/access-events.json').is_file(),
            child_completion_file_present=(OUT/'completion.json').is_file(),
            historical_audit_gaps_preserved=True,
            abnormal_exit_may_leave_new_child_audit_gap=state != 'child_pilot_complete_pending_full_budget_confirmation',
            external_observation_is_not_reconstructed_child_access_audit=True,
            settings_changed=False, model_or_loss_changed=False,
            actual_H_or_U_used_by_supervisor=False, full_experiment_started=False,
            descriptor_close_errors=descriptor_close_errors,
            child_log_evidence=[proof for proof in sealed_proofs
                                if proof['path'].endswith(('.stdout.log', '.stderr.log'))],
            worker_boundary_journal_evidence=[proof for proof in sealed_proofs
                                              if proof['path'].endswith('execution-boundaries.jsonl')],
            external_journal_and_log_seal='supervision/journal-and-log-seal.json')
        write('finalization.json', _clock(**evidence))
        if state != 'child_pilot_complete_pending_full_budget_confirmation':
            write('stopping-record.json', _clock(**evidence, accepted_as_success=False,
                child_training_restarted=False, original_run01_stop_preserved=True))
        write('budget-accounting.json', _clock(state=state,
            conservative_cumulative_charge_seconds=math.ceil(cumulative()+READBACK_ALLOWANCE)+1,
            preparation_allowance_seconds=PREPARATION_ALLOWANCE,
            readback_allowance_seconds=READBACK_ALLOWANCE,tail_reserve_seconds=1,
            remaining_pilot_seconds=max(0,PILOT_CAP-math.ceil(cumulative()+READBACK_ALLOWANCE)-1),
            original_charge_seconds=_PRIOR, ER4_supervisor_envelope_seconds=parent_activity(),
            exact_original_activity_unknown=True, supervisor_and_child_time_not_double_counted=True,
            full_experiment_started=False, pilot_complete=state == 'child_pilot_complete_pending_full_budget_confirmation'))
    return 0 if state == 'child_pilot_complete_pending_full_budget_confirmation' else 2


if __name__ == '__main__':
    sys.exit(main())
