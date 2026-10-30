"""Bounded stdlib-only independent readback of immutable full-rr1-01 artifacts.

New payloads are byte-hashed, never deserialized.  Historical verification is
limited to already authenticated control JSON and exact code/plan sources;
legacy numerical/H/U payloads are not reread.  This cannot turn a stop into a
successful scientific result and never modifies the worker or earlier stops.
"""
import time
BOOT = time.perf_counter()

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
DEST = OUT/'external-readback-01'
DOC = ROOT/'docs/task-risk-consistency-control'
PRIOR = 2906.
FULL_CAP = 46800.
CAP = 600.
WORK_CAP = 585.
READS = []
CHECKS = {}
COUNTS = dict(new_seal_files=0, new_nested_markers=0, parent_log_proofs=0,
              old_control_files=0, old_numeric_payload_reads=0, tensor_deserializations=0)
CACHE = {}


class ReadbackStop(RuntimeError):
    pass


def elapsed():
    return time.perf_counter()-BOOT


def cumulative():
    parent_boot = float(os.environ.get('TRC1_BOOT', 'nan'))
    prior = float(os.environ.get('TRC1_PRIOR_SECONDS', 'nan'))
    if not math.isfinite(parent_boot) or prior != PRIOR:
        raise ReadbackStop('Independent readback lacks the common parent cumulative clock')
    return prior+time.perf_counter()-parent_boot


def require(ok, message):
    if not bool(ok):
        raise ReadbackStop(message)


def guard():
    if elapsed() >= WORK_CAP or cumulative() >= FULL_CAP-15.:
        raise ReadbackStop('Finite independent readback allowance exhausted; no success is implied')


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def location(path, historical=False, report=False):
    guard()
    path = Path(path).resolve()
    require(path.is_relative_to(ROOT), 'Readback path escaped workspace')
    require('Datasets' not in path.parts and path.suffix.lower() not in
            {'.pcap', '.pcapng', '.cap'}, 'Raw capture read is forbidden')
    require(not path.name.startswith(('H-pre', 'target-U', 'U-training', 'source-query-pre')),
            'Forbidden input artifact path')
    if historical:
        require(path.suffix == '.json' and not path.is_relative_to(OUT),
                'Historical readback is limited to pinned control JSON')
    elif report:
        require(path.is_relative_to(DOC) and path.suffix == '.md', 'Unexpected report path')
    else:
        require(path.is_relative_to(OUT) and not path.is_relative_to(DEST),
                'Only this run sealed artifacts may be read')
    return path


def digest(path, expected=None, historical=False, report=False):
    path = location(path, historical=historical, report=report)
    require(expected is None or isinstance(expected, str) and len(expected) == 64 and
            all(x in '0123456789abcdef' for x in expected), 'Invalid expected SHA256')
    signature = (path.stat().st_size, path.stat().st_mtime_ns)
    key = rel(path)
    if key in CACHE and CACHE[key]['signature'] == signature:
        value = CACHE[key]
        require(expected is None or value['sha256'] == expected, 'Cached exact SHA differs: '+key)
        return value['sha256'], signature[0]
    value = hashlib.sha256()
    with path.open('rb') as stream:
        while True:
            guard()
            block = stream.read(1024*1024)
            if not block:
                break
            value.update(block)
    actual = value.hexdigest()
    READS.append(dict(path=key, sha256=actual, expected_sha256=expected,
        bytes=signature[0], historical_control_only=historical,
        raw_hash_only=True, numeric_deserialization=False))
    require(expected is None or actual == expected, 'SHA mismatch: '+key)
    CACHE[key] = dict(signature=signature, sha256=actual)
    return actual, signature[0]


def read_json(path, expected=None, historical=False):
    path = location(path, historical=historical)
    digest(path, expected, historical=historical)
    guard()
    value = json.loads(path.read_text(encoding='utf-8-sig'),
        parse_constant=lambda x: (_ for _ in ()).throw(ReadbackStop('Nonfinite JSON: '+x)))
    require(isinstance(value, (dict, list)), 'Malformed control JSON')
    return value


def write(name, value):
    path = (DEST/name).resolve()
    require(path.is_relative_to(DEST), 'Independent readback write escaped own root')
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(',', ':'))+'\n').encode('utf-8')
    temp = path.with_name(path.name+'.tmp')
    with temp.open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    os.replace(temp, path)
    return hashlib.sha256(data).hexdigest()


def scientific_status(completion):
    expected = dict(selections_completed=72, logical_models=432,
        source_prediction_rows=1728, outer_prediction_rows=14400, main_family=6)
    result = dict(worker_passed=completion.get('passed') is True,
        worker_state=completion.get('state'), expected=expected,
        reported={key: completion.get(key) for key in expected},
        endpoint_coverage=completion.get('logical_models') == 432,
        candidate_selection_coverage=completion.get('selections_completed') == 72,
        predictions_complete=completion.get('source_prediction_rows') == 1728 and
                             completion.get('outer_prediction_rows') == 14400,
        forbidden_counters_zero=completion.get('actual_H_pre_reads') == 0 and
                                completion.get('target_U_training_numeric_reads') == 0)
    result['coverage_passed'] = (all(completion.get(k) == v for k, v in expected.items()) and
                                 result['forbidden_counters_zero'])
    return result


def main(argv=None):
    global CAP, WORK_CAP
    parser = argparse.ArgumentParser()
    parser.add_argument('--registration-sha256', required=True)
    parser.add_argument('--local-cap-seconds', type=float, default=600.)
    args = parser.parse_args(argv)
    require(math.isfinite(args.local_cap_seconds) and 30 <= args.local_cap_seconds <= 600,
            'Invalid finite independent readback allocation')
    CAP, WORK_CAP = args.local_cap_seconds, args.local_cap_seconds-15.
    require(not DEST.exists(), 'No overwrite or automatic independent readback retry')
    DEST.mkdir()
    error = None
    science = {}
    expected_science = False
    try:
        require(not any(name in sys.modules for name in ['numpy', 'pandas', 'pyarrow', 'torch']),
                'Numerical/native library unexpectedly imported')
        registration = read_json(OUT/'supervision/registration.json', args.registration_sha256)
        require(registration.get('prior_activity_seconds') == PRIOR and
                registration.get('full_cap_seconds') == FULL_CAP and
                registration.get('estimate_gate_seconds') == 37440 and
                registration.get('full_budget_authorized') is True,
                'Independent supervisor authority changed')
        CHECKS['registered_full_authority_and_common_clock'] = True
        frozen = sys.modules.get('_trc1_frozen_sources')
        require(frozen is not None and getattr(frozen, 'code_root', None) == str(CODE),
                'Readback was not executed through the authenticated memory source loader')
        frozen_files = {name:hashlib.sha256(raw).hexdigest() for name,raw in frozen.bytes.items()}
        expected_code = registration.get('code_hashes', {})
        require(frozen_files and all(expected_code.get(name) == value
                for name,value in frozen_files.items()), 'Readback memory snapshot is not registered code')
        CHECKS['immutable_authenticated_memory_source_execution'] = True
        child = read_json(OUT/'supervision/child-finalization.json')
        logs = read_json(OUT/'supervision/journal-and-log-seal.json')
        before = read_json(OUT/'supervision/pre-readback-budget.json')
        require(child.get('raw_returncode') is not None and logs.get('child_exit_observed') is True and
                logs.get('journal_is_final_after_child_exit') is True and
                not child.get('descriptor_close_errors') and not logs.get('descriptor_close_errors'),
                'Child exit/log finality not independently observed')
        CHECKS['child_exit_and_log_finality'] = True
        proofs = logs.get('files')
        require(isinstance(proofs, list) and len(proofs) >= 3, 'Observer journal/log proof coverage incomplete')
        seen = set()
        for proof in proofs:
            require(proof.get('hash_complete') is True and proof.get('path') not in seen,
                    'Incomplete or duplicate observer log proof')
            seen.add(proof['path'])
            _, size = digest(ROOT/proof['path'], proof.get('sha256'))
            require(size == proof.get('bytes'), 'Observer log byte count mismatch')
            COUNTS['parent_log_proofs'] += 1
        CHECKS['parent_raw_log_and_journal_proofs_match'] = True
        pre_seal = read_json(OUT/'preverification/seal.json', registration['preverification_seal_sha256'])
        pre_path = OUT/'preverification/verification.json'
        expected_pre = pre_seal.get('files', {}).get(rel(pre_path))
        require(isinstance(expected_pre, str), 'Preverification marker does not bind verification')
        pre = read_json(pre_path, expected_pre)
        require(pre.get('passed') is True, 'Compatible pilot authority was not independently accepted')
        old_controls = pre.get('old_control_files')
        if not isinstance(old_controls, dict):
            preservation_path = OUT/'preverification/preservation.json'
            expected_preservation = pre_seal.get('files', {}).get(rel(preservation_path))
            require(isinstance(expected_preservation, str), 'Pinned old-stop preservation map missing')
            old_controls = read_json(preservation_path, expected_preservation).get('old_control_files')
        require(isinstance(old_controls, dict) and len(old_controls) > 0,
                'Historical old-stop preservation map is empty')
        for name, expected in old_controls.items():
            digest(ROOT/name, expected, historical=True)
            COUNTS['old_control_files'] += 1
        CHECKS['all_pinned_old_stops_and_controls_preserved'] = True
        completion = read_json(OUT/'completion.json')
        worker_seal = read_json(OUT/'seal.json')
        files = worker_seal.get('files')
        require(isinstance(files, dict) and len(files) > 0, 'Worker immutable artifact seal missing')
        # The worker-wide seal binds every NEW artifact, not a re-read request
        # for the much larger historical package/kernel/model payload registry.
        for name, expected in files.items():
            path = (ROOT/name).resolve()
            report_value = completion.get('report')
            report_name = report_value.get('report') if isinstance(report_value, dict) else report_value
            exact_report = (isinstance(report_name, str) and name == report_name and
                            path.is_relative_to(DOC) and path.suffix == '.md')
            require(exact_report or path.is_relative_to(OUT) and
                    not path.is_relative_to(OUT/'supervision') and not path.is_relative_to(DEST),
                    'Worker seal crossed independent owner boundary')
            digest(path, expected, report=exact_report)
            COUNTS['new_seal_files'] += 1
        CHECKS['all_worker_seal_listed_new_files_match'] = True
        required = [OUT/'manifests/all-selections-seal.json', OUT/'manifests/all-models-seal.json',
            OUT/'manifests/all-predictions-seal.json', OUT/'manifests/all-scores-seal.json',
            OUT/'source/predictions/complete.json', OUT/'outer/predictions/complete.json',
            OUT/'source/scores/complete.json', OUT/'outer/scores/complete.json']
        # Stops retain valid artifacts without requiring nonexistent future
        # stages; a success claim, however, requires every barrier to exist.
        markers = {}
        for path in required:
            if not path.is_file():
                require(completion.get('passed') is not True, 'Success claimed without complete stage barrier')
                continue
            expected = files.get(rel(path))
            require(isinstance(expected, str), 'Stage barrier omitted from immutable worker seal')
            marker = read_json(path, expected)
            require(marker.get('passed') is True, 'Published stage barrier is not qualified')
            markers[rel(path)] = marker
            COUNTS['new_nested_markers'] += 1
            for name, digest_value in marker.get('files', {}).items():
                target = (ROOT/name).resolve()
                if target.is_relative_to(OUT):
                    require(name in files and files[name] == digest_value,
                            'Nested new stage artifact conflicts with worker-wide seal')
                    digest(target, digest_value)
        CHECKS['all_available_new_stage_seals_consistent'] = True
        if completion.get('passed') is True:
            primary_path = OUT/'outer/scores/primary.json'
            primary = read_json(primary_path, files.get(rel(primary_path)))
            require(primary.get('family') == 6 and primary.get('bootstrap_draws') == 10000 and
                    primary.get('shared_contents') == 30 and len(primary.get('comparisons', [])) == 6,
                    'Formal six-comparison shared-content family incomplete')
            require(all(path.is_file() for path in required), 'Full stage coverage missing')
            CHECKS['formal_statistics_contract_matches'] = True
        report = completion.get('report')
        if isinstance(report, dict) and isinstance(report.get('report'), str):
            digest(ROOT/report['report'], report.get('report_sha256'), report=True)
            CHECKS['published_report_exact_SHA_matches'] = True
        elif isinstance(report, str):
            reference_path = OUT/'closeout/report-reference.json'
            reference_expected = files.get(rel(reference_path))
            require(isinstance(reference_expected, str), 'Published report lacks a sealed exact-byte reference')
            reference = read_json(reference_path, reference_expected)
            require(reference.get('path') == report, 'Completion and sealed report reference disagree')
            digest(ROOT/report, reference.get('sha256'), report=True)
            CHECKS['published_report_exact_SHA_matches'] = True
        elif completion.get('passed') is True:
            raise ReadbackStop('Successful full result lacks its detailed report')
        audit = read_json(OUT/'audits/access-events.json')
        require(completion.get('actual_H_pre_reads') == 0 and
                completion.get('target_U_training_numeric_reads') == 0 and
                audit.get('actual_H_pre_reads') == 0 and audit.get('target_U_training_numeric_reads') == 0,
                'Forbidden input counters not zero')
        CHECKS['forbidden_input_counters_zero'] = True
        require(before.get('cumulative_activity_cap_seconds') == FULL_CAP and
                before.get('prior_conservative_charge_seconds') == PRIOR and
                before.get('cumulative_activity_seconds', FULL_CAP) < FULL_CAP and cumulative() < FULL_CAP,
                'Cumulative budget not preserved during independent readback')
        CHECKS['same_parent_budget_includes_readback'] = True
        science = scientific_status(completion)
        expected_science = bool(science['worker_passed'] and science['coverage_passed'] and
            child.get('raw_returncode') == 0 and len(markers) == len(required))
        require(not completion.get('passed') or expected_science, 'Scientific success claim overstated')
        CHECKS['scientific_stop_not_converted_into_success'] = True
        guard()
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc))
    passed = error is None and all(CHECKS.values()) and elapsed() < WORK_CAP
    result = dict(version='TRC1-full-RR1-independent-readback-v1', passed=passed,
        closeout_integrity_passed=passed, scientific_full_coverage_passed=expected_science,
        scientific_completion_observation=science, error=error, checks=CHECKS, counts=COUNTS,
        local_activity_seconds_before_write=elapsed(), local_cap_seconds=CAP,
        cumulative_activity_seconds=cumulative(), cumulative_activity_cap_seconds=FULL_CAP,
        historical_audit_gaps_preserved=True, old_stops_and_worker_artifacts_unchanged=True,
        closeout_success_does_not_convert_scientific_stop_into_success=True,
        native_runtime_imported=False, numeric_payload_deserialized=False,
        old_numeric_payload_reads=0, automatic_retry=False,
        checks_may_be_partial_after_stop=not passed)
    result_sha = write('verification.json', result)
    log_sha = write('readback-files.json', dict(reads=READS,
        expected_hashes_are_existing_seals_not_new_authorizations=True))
    write('seal.json', dict(version='TRC1-full-RR1-independent-readback-seal-v1',
        files={rel(DEST/'verification.json'): result_sha, rel(DEST/'readback-files.json'): log_sha},
        verification_passed=passed, local_activity_seconds_before_seal=elapsed(),
        local_cap_seconds=CAP, same_parent_monotonic_clock=True,
        observer_source_path=rel(Path(__file__)),
        observer_source_sha256=globals().get('__source_sha256__'),
        observer_executed_from_immutable_snapshot=globals().get('__frozen_snapshot_execution__') is True))
    print(json.dumps(dict(passed=passed, scientific_full_coverage_passed=expected_science,
        local_seconds=elapsed(), error=error, verification=rel(DEST/'verification.json')),
        ensure_ascii=False), flush=True)
    return 0 if passed and elapsed() <= CAP else 2


if __name__ == '__main__':
    sys.exit(main())

