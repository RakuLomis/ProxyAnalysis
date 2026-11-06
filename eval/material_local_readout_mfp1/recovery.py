"""MFP1 full-r1 metadata recovery preparation and source-frozen handoff.

The fixed anchors below identify the owned stopped execution selected by the
recovery instruction.  They never grant an unregistered data/query path.
No full activity origin, model loading, numerical replay or training is started.
"""
from __future__ import annotations
import os
os.environ.setdefault('MFP1_OUTPUT_RELATIVE', 'outputs/material-local-readout-mfp1/run-03')
import json
from pathlib import PurePosixPath
import sys
import time
import common as c
import full_stop_reuse

OLD = 'outputs/material-local-readout-mfp1/run-03/full'
RECOVERY = c.OUT/'full-r1/recovery'


def _d(name, digest): return dict(path=name, sha256=digest)


def handoff():
    return dict(
        old_full_contract=_d(OLD+'/contract.json', '0ecb5682007c2363babf167ca7d1d721813cdb54e6eaacc1d19d24b8ba6ff1e0'),
        old_execution=_d(OLD+'/source-snapshots/'+full_stop_reuse.FULL_SOURCE+'/execution.json',
                         '1fa40a0b6ab665d8dddff102a4e23c2ab98c51b3b9d4d41ade7927cdd90524ce'),
        scope_completes=[
            _d(OLD+'/scopes/source/f0/shadowsocks/G0/i1/vless/complete.json',
               '6b224229bcfbfb782dd7e9debc8ff813e73a4648508ada07964933acd5e55baf'),
            _d(OLD+'/scopes/source/f0/trojan/G0/i1/vmess/complete.json',
               'd87a3231d07281e9a548a5ae8de51736767a232fe983d533ca84caa186622237')],
        stop_records=[_d(OLD+'/stops/bec26f36ceee4f70b25810999b4fdd08.json',
                         '409de0c37d49361ac6abbf5d53701b454bf91ebf2e4b1663b7b9439ffa237aa9')],
        forecast=_d(OLD+'/budget/forecast-latest.json', '611c60e11f55061aca2b04c79a70fe3bc09ce51aec0ba7aa69ea264db6ea8ae5'),
        old_final_status=_d(OLD+'/final-status.json', '2c1de06517535126e2223bb09461cc412e56c569841c8a9f353843975b998568'),
        engineering_complete=_d(OLD+'/engineering-r1/complete.json',
                                'f0419a91ed7d2ad9b8674ee1bf32738912057489a9898d227e0364712a4ac9b5'))


def _engineering(h):
    d = h['engineering_complete']; value = c.auth_json(c.ROOT/d['path'], d['sha256'], 'accepted bounded-Hessian/streams engineering replay')
    c.require(value.get('passed') is True and value.get('scientific_new_endpoints') == 0
              and value.get('numerical_replays') == 4 and value.get('source_query_reads') == value.get('H_reads') == 0,
              'engineering replay independently accepted without new scientific endpoints/query')
    name = OLD+'/engineering-r1/report.json'
    c.require(name in value['files'], 'accepted engineering receipt binds report')
    report = c.auth_json(c.ROOT/name, value['files'][name], 'unchanged-target engineering evidence')
    adapter = report['adapter']
    c.require(report.get('passed') is True and report['numerical_replay_fits'] == 4
              and all(adapter.get(key) is False for key in ('objective_changed', 'gradient_changed',
                  'regularization_changed', 'acceptance_gates_changed', 'global_Torch_optimizer_patched')),
              'only equivalent Hessian execution and persistent stream resources changed')
    return dict(complete=d, report=_d(name, value['files'][name]), passed=True,
                scientific_new_endpoints=0, numerical_replays=4,
                cumulative_activity_seconds=report['cumulative_activity_seconds'],
                finite_replay_does_not_guarantee_full_throughput=True)


def _serial(result):
    return dict(scientific_entries=[result['scientific_map'][k] for k in sorted(result['scientific_map'])],
                full_authorized_entries=[result['full_authorized_map'][k] for k in sorted(result['full_authorized_map'])],
                pending_full_pilot_entries=[result['pending_full_pilot'][k] for k in sorted(result['pending_full_pilot'])],
                basis_entries=[result['basis_map'][k] for k in sorted(result['basis_map'])],
                OFF_entries=[result['off_map'][k] for k in sorted(result['off_map'])])


def prepare():
    """Certify the96 stored heads and8 bases, without claiming a new run passed."""
    start = time.perf_counter(); h = handoff()
    c.immutable(RECOVERY/'source-handoff.json', h)
    engineering = _engineering(h)
    result = full_stop_reuse.build(h)
    proof = dict(result['proof'], engineering=engineering,
                 metadata_certification_seconds=time.perf_counter()-start,
                 preparation_code_sha256=c.sha(__file__), no_full_origin_created=True,
                 model_loading_started=False, full_restart_started=False)
    c.immutable(RECOVERY/'stop-reuse-proof.json', proof)
    c.immutable(RECOVERY/'compatible-endpoints.json', _serial(result))
    contract = dict(passed=True, stage='metadata-recovery-preparation', target_namespace=c.rel(c.OUT/'full-r1'),
        handoff_path=c.rel(RECOVERY/'source-handoff.json'), handoff_sha256=c.sha(RECOVERY/'source-handoff.json'),
        endpoint_map_path=c.rel(RECOVERY/'compatible-endpoints.json'), endpoint_map_sha256=c.sha(RECOVERY/'compatible-endpoints.json'),
        proof_path=c.rel(RECOVERY/'stop-reuse-proof.json'), proof_sha256=c.sha(RECOVERY/'stop-reuse-proof.json'),
        engineering=engineering, hard_seconds=43200, forecast_gate_seconds=34560,
        scientific_candidates=96, old_full_wrapped_pilot=48, old_full_new_fits=24,
        pending_full_pilot=24, bases=8, full_OFF=8,
        current_source_AST_certification_required_before_new_namespace=True,
        loaded_tensor_original_risk_and_coordinate_replay_still_required=True,
        new_fit_on_recovery=False, new_full_origin_created=False,
        old_stops_results_and_audit_gaps_preserved=True, source_query_reads=0, H_reads=0, tensor_decodes=0,
        cumulative_budget_handoff_pending_controller=True, waiting_time_charged=False)
    c.immutable(RECOVERY/'contract.json', contract)
    files=[RECOVERY/'source-handoff.json',RECOVERY/'stop-reuse-proof.json',RECOVERY/'compatible-endpoints.json',RECOVERY/'contract.json']
    files.extend(c.ROOT/d['path'] for d in (engineering['complete'],engineering['report']))
    c.seal(RECOVERY/'complete.json', files, metadata_only=True, scientific_candidates=96, bases=8, OFF_endpoints=8,
           tensor_decodes=0,new_training=0,source_query_reads=0,H_reads=0)
    return dict(passed=True, complete=_d(c.rel(RECOVERY/'complete.json'),c.sha(RECOVERY/'complete.json')),
                contract=_d(c.rel(RECOVERY/'contract.json'),c.sha(RECOVERY/'contract.json')),
                maps=_d(c.rel(RECOVERY/'compatible-endpoints.json'),c.sha(RECOVERY/'compatible-endpoints.json')),
                proof=_d(c.rel(RECOVERY/'stop-reuse-proof.json'),c.sha(RECOVERY/'stop-reuse-proof.json')),
                metadata_seconds=proof['metadata_certification_seconds'],scientific_candidates=96,bases=8,OFF_endpoints=8,
                Torch_imported='torch' in sys.modules, tensor_decodes=0,new_training=0)


def certify_current(current_execution_descriptor):
    """Run before configure/fit in full-r1; return tuple-keyed maps for reuse.

    full_training.configure consumes scientific_map as its compatibility lookup
    and basis_map for fixed basis reuse.  Every fit_one must replay the stored
    state in original coordinates and write a new full-r1 authorization wrapper;
    use reuse_origin to distinguish old pilot from prior-full parameters.
    """
    complete = c.verify_receipt(RECOVERY/'complete.json')
    c.require(complete.get('metadata_only') is True and complete['scientific_candidates'] == 96,
              'accepted recovery preparation before source handoff')
    name = c.rel(RECOVERY/'source-handoff.json')
    h = c.auth_json(RECOVERY/'source-handoff.json', complete['files'][name], 'sealed stopped-full handoff')
    _engineering(h)
    result = full_stop_reuse.build(h, current_execution=current_execution_descriptor)
    source = c.auth_json(c.ROOT/current_execution_descriptor['path'],current_execution_descriptor['sha256'],
                         'new frozen recovery source identity')
    path = RECOVERY/'source-certificates'/source['source_sha256']/'certificate.json'
    certificate=dict(result['proof'],current_source_sha256=source['source_sha256'],
                     recovered_maps_sha256=c.sha(RECOVERY/'compatible-endpoints.json'))
    c.immutable(path,certificate)
    result['certificate_descriptor']=_d(c.rel(path),c.sha(path))
    result['maps_descriptor']=_d(c.rel(RECOVERY/'compatible-endpoints.json'),c.sha(RECOVERY/'compatible-endpoints.json'))
    return result


if __name__ == '__main__':
    c.require(sys.argv[1:]==['--prepare-metadata'], 'only explicit metadata preparation CLI is available')
    print(json.dumps(prepare(),ensure_ascii=False,indent=2),flush=True)
