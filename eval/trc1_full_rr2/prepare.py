"""Register immutable RR2 source closure only; never starts a worker."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).absolute().parents[2]
OLD = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
OLD_CONTRACT_SHA = 'bb03c52bb9e499f3f8947efaf58d084e8d7891eba369d718970e0b5bbb72e368'
OLD_SEAL_SHA = '4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, expected):
    path = Path(path)
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    signature = lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    if signature(before) != signature(after) or digest(raw) != expected:
        raise RuntimeError('Registered source/control changed: ' + str(path))
    return raw


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)+'\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return digest(raw)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True, type=Path)
    options = parser.parse_args(argv)
    config_raw = options.config.read_bytes()
    config = json.loads(config_raw.decode('utf-8-sig'))
    budget = config['budget']
    if budget['prior_seconds'] != 8716:
        raise RuntimeError('Latest cumulative budget must be inherited, never reset')
    if not (budget['cap_seconds'] >= budget['estimate_gate_seconds'] > 0):
        raise RuntimeError('Explicit approved cap and estimate gate required')
    current = (budget['prior_seconds']+budget['preparation_allowance_seconds']+
               time.perf_counter()-budget['anchor_perf'])
    if current >= budget['cap_seconds']-900:
        raise RuntimeError('Cumulative work reserve exhausted before registration')
    output_rel = config['output_relative']
    output = Path(os.path.abspath(ROOT/output_rel))
    if not output.is_relative_to(ROOT/'outputs') or output.exists():
        raise RuntimeError('New owned output namespace required; preserve old runs')
    contract = json.loads(read_pinned(OLD/'recovery-contract.json', OLD_CONTRACT_SHA))
    read_pinned(OLD/'seal.json', OLD_SEAL_SHA)
    sources = {}
    original = {}
    transformations = []
    prefix = 'eval/task_risk_consistency_control_full_rr1/'
    inherited = {k:v for k,v in contract['code_sha256'].items() if k.startswith(prefix)}
    if len(inherited) != 21:
        raise RuntimeError('Original registered 21-module closure changed')
    for relative, expected in sorted(inherited.items()):
        path = ROOT/relative
        raw = read_pinned(path, expected)
        source = raw.decode('utf-8')
        ast.parse(source, filename=str(path))
        original[relative] = expected
        name = path.stem
        if name == 'runner':
            old_entry = 'outputs/task-risk-consistency-control-20261022/full-rr1-01/supervision/entry-import-boundaries.jsonl'
            if source.count(old_entry) != 1:
                raise RuntimeError('Runner ENTRY engineering splice is not unique')
            source = source.replace(old_entry, output_rel+'/supervision/entry-import-boundaries.jsonl')
            transformations.append(dict(module=name,change='ENTRY output namespace only',
                original_sha256=expected,execution_sha256=digest(source.encode('utf-8'))))
        sources[name] = dict(path=str(path),source=source,sha256=digest(source.encode('utf-8')),
                             original_sha256=expected)
    handoffs = config['editor_handoffs']
    for name, specification in sorted(config['source_files'].items()):
        if name in sources and name != 'supervise':
            raise RuntimeError('New module shadows original scientific module: ' + name)
        path = Path(specification['path'])
        if not path.is_absolute():
            path = ROOT/path
        path = Path(os.path.abspath(path))
        if not path.is_relative_to(ROOT/'eval'):
            raise RuntimeError('New module outside owned source tree')
        expected = specification['sha256']
        if handoffs.get(name) != expected:
            raise RuntimeError('Missing final editor no-more-edits SHA handoff: ' + name)
        raw = read_pinned(path, expected)
        ast.parse(raw, filename=str(path))
        sources[name] = dict(path=str(path), source=raw.decode('utf-8'), sha256=expected)
    required = {'boot','adapter','worker','readback','restore','supervise','control_io','path_authority'}
    if not required.issubset(sources):
        raise RuntimeError('Incomplete registered engineering closure: '+str(sorted(required-set(sources))))
    output.mkdir(parents=True)
    (output/'supervision').mkdir()
    write_new(output/'registration-input.json',config)
    snapshot = dict(root=str(ROOT),output_relative=output_rel,modules=sources,
        budget=budget,source_closure_complete=True,execution_from_exact_memory_bytes=True,
        science_source_hashes=original,engineering_source_transformations=transformations)
    snapshot_sha = write_new(output/'source-snapshot.json',snapshot)
    recovery = dict(version='TRC1-full-RR2-v1', full_experiment_authorized=True,
        expected_output_root=output_rel, inherited_contract_sha256=OLD_CONTRACT_SHA,
        inherited_worker_seal_sha256=OLD_SEAL_SHA, original_code_sha256=original,
        execution_code_sha256={k:v['sha256'] for k,v in sources.items()},
        source_snapshot_sha256=snapshot_sha, source_transformations=transformations,
        registration_input_sha256=digest(config_raw), budget=budget,
        prior_conservative_charge_seconds=budget['prior_seconds'],
        cumulative_activity_cap_seconds=budget['cap_seconds'],
        conservative_estimate_gate_seconds=budget['estimate_gate_seconds'],
        dependencies_model_loss_permissions_and_numerical_gates_unchanged=True,
        actual_H_pre_forbidden=True,target_U_training_values_forbidden=True,
        old_results_stops_and_audit_gaps_preserved=True,automatic_restart=False,
        metadata_qualification_not_numeric_replay=True)
    recovery.update(prior_seconds=budget['prior_seconds'],
        prep_allowance_seconds=budget['preparation_allowance_seconds'],
        anchor_perf=budget['anchor_perf'],cap_seconds=budget['cap_seconds'],
        estimate_gate_seconds=budget['estimate_gate_seconds'],
        run_id='TRC1-full-RR2-01',worker_id='scientific-worker',
        snapshot_sha256=snapshot_sha)
    contract_sha = write_new(output/'recovery-contract.json',recovery)
    write_new(output/'source-handoff.json',dict(editor_handoffs=handoffs,
        no_further_edits=True,registered_sources=len(sources)))
    for name,record in sources.items():
        expected = record.get('original_sha256',record['sha256'])
        read_pinned(record['path'], expected)
    value = dict(registered=True, started=False,output=str(output),
        snapshot=str(output/'source-snapshot.json'),snapshot_sha256=snapshot_sha,
        contract=str(output/'recovery-contract.json'),contract_sha256=contract_sha)
    write_new(output/'registration-result.json',value)
    print(json.dumps(value,sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
