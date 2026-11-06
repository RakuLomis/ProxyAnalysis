"""Bounded stopped-full reuse certification: JSON and opaque SHA only.

The recovery controller supplies exact already-frozen handoff descriptors.
No directory scan creates authority; no Torch/model/kernel/query decode occurs.
Returned maps certify compatible stored bytes, not a new numerical replay.
"""
from __future__ import annotations
import ast
from copy import deepcopy
import hashlib
from pathlib import PurePosixPath
import common as c

FULL_SOURCE = '812671079815862f7f2aa23624b8c1fb6ffb0f2c4ee18cfd79fc7e9a6f3e7017'
ARMS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)
KAPPAS = (1, 10, 100)
CORE_FUNCTIONS = ('_inputs', '_state', '_unpack', 'predict', '_analytic', 'audit_details', 'audit', 'contrast_basis')


def key(entry):
    return (entry['scope_id'], entry['arm'], int(entry.get('seed', 0)), int(entry.get('kappa', 0)))


def _canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'reuse requires canonical workspace-relative path')
    p = PurePosixPath(name)
    c.require(not p.is_absolute() and str(p) == name
              and not any(v in ('', '.', '..') for v in name.split('/')), 'reuse path alias rejected')
    c.require(not any(v in name.lower() for v in ('/h-pre', '/h-post', '/h-label', '/source-query', '/target-u', '/kernel')),
              'stopped endpoint reuse has no query/H/kernel capability')
    return name


def _science(tree):
    nodes = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assignments = {node.targets[0].id: node.value for node in tree.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
    result = {}
    for name in CORE_FUNCTIONS:
        c.require(name in nodes, 'registered convex scientific function '+name)
        result[name] = hashlib.sha256(ast.dump(nodes[name], include_attributes=False).encode()).hexdigest()
    for name in ('POLICY', 'LAMBDA_X'):
        c.require(name in assignments, 'registered original acceptance/regularization declaration '+name)
        result[name] = hashlib.sha256(ast.dump(assignments[name], include_attributes=False).encode()).hexdigest()
    return result


def build(handoff, current_execution=None):
    """Return proof and maps keyed by (scope,arm,seed,kappa)/(scope,seed).

    Required handoff descriptors: old_full_contract, old_execution,
    scope_completes[2], stop_records[>=1], forecast, old_final_status.
    All are {path,sha256}; the authorized recovery contract owns their digests.
    current_execution optionally certifies unchanged scientific AST against the
    newly frozen implementation while permitting numerical Hessian/streams code.
    """
    cache = {}; reads = []; opaque = {}; bases = {}; scientific = {}; full_map = {}; offs = {}

    def obtain(d, purpose, code=False):
        name = _canonical(d['path']); digest = d['sha256']
        c.require(isinstance(digest, str) and len(digest) == 64, 'inherited explicit SHA before access')
        c.require(name.endswith('.py') if code else name.endswith('.json'), 'reuse metadata/code-only decoded schema')
        k = (name, digest)
        if k not in cache:
            path = c.checked(c.ROOT/name, digest, purpose)
            cache[k] = path.read_text(encoding='utf-8-sig') if code else c.read(path)
            c.event(operation='MFP1_stopped_full_reuse_metadata', path=name, sha256=digest,
                    purpose=purpose, numerical=False, data_scope='accepted-endpoint-provenance',
                    source_query_reads=0, H_reads=0, tensor_decodes=0)
        reads.append(dict(path=name, sha256=digest, purpose=purpose, numerical=False))
        return cache[k]

    def member(parent, name, purpose):
        c.require(name in parent.get('files', {}), 'exact direct stopped receipt member '+name)
        return obtain(dict(path=name, sha256=parent['files'][name]), purpose)

    def opaque_check(name, digest):
        _canonical(name)
        c.require(name not in opaque or opaque[name] == digest, 'no conflicting opaque inherited SHA')
        if name not in opaque:
            c.checked(c.ROOT/name, digest, 'stopped source accepted parameter/basis opaque digest only')
            opaque[name] = digest

    contract_d = handoff['old_full_contract']; contract = obtain(contract_d, 'frozen stopped-full contract')
    c.require(contract.get('full_source_authorized') is True and contract.get('source_only') is True
              and contract['source_sha256'] == FULL_SOURCE and contract['hard_seconds'] == 43200
              and contract['forecast_gate_seconds'] == 34560 and contract['actual_H_allowed'] is False
              and contract['source_query_pre_allowed'] is False
              and contract['target_U_training_numeric_allowed'] is False, 'unchanged original full-source authority')
    registry = {s['id']: s for s in contract['source_tasks']}
    c.require(len(registry) == 120 and all(s['level'] == s['kind'] == 'source' for s in registry.values()),
              'closed120 source scope registry')
    execution_d = handoff['old_execution']; execution = obtain(execution_d, 'frozen stopped-full source manifest')
    c.require(execution.get('passed') is True and execution['source_sha256'] == FULL_SOURCE
              and '/source-snapshots/'+FULL_SOURCE+'/' in execution_d['path'], 'exact executed original full source')
    code_root = str(PurePosixPath(execution_d['path']).parent)
    old_head = obtain(dict(path=code_root+'/convex_head.py', sha256=execution['files']['convex_head.py']),
                      'old convex scientific objective AST', code=True)
    science = _science(ast.parse(old_head)); current_verified = False
    if current_execution is not None:
        newer = obtain(current_execution, 'new frozen engineering execution manifest')
        new_root = str(PurePosixPath(current_execution['path']).parent)
        for name in ('local_basis.py', 'post_context.py', 'risk_adapter.py'):
            c.require(newer['files'][name] == execution['files'][name], 'same mathematical asset/representation source '+name)
        newer_head = obtain(dict(path=new_root+'/convex_head.py', sha256=newer['files']['convex_head.py']),
                            'new convex scientific objective AST', code=True)
        c.require(_science(ast.parse(newer_head)) == science,
                  'Hessian/stream engineering repair preserves objective, gradients, regularization and numerical gates')
        current_verified = True

    pilot_d = contract['pilot_complete']; pilot = obtain(pilot_d, 'original accepted pilot closure')
    verification = obtain(contract['pilot_verification'], 'original independent pilot verification')
    c.require(pilot.get('passed') is True and verification.get('passed') is True
              and verification['parent'] == pilot_d['path'] and verification['scientific_candidates'] == 72,
              'accepted source-only pilot72 before stopped-full run')
    pilot_root = str(PurePosixPath(pilot_d['path']).parent)
    pilotreg = member(pilot, pilot_root+'/P2-endpoint-registry.json', 'original72 accepted pilot endpoints')
    c.require(len(pilotreg['endpoints']) == 72, 'original pilot matrix count')

    def basis(entry, receipt):
        b = {name: entry[name] for name in ('basis_path', 'basis_sha256', 'basis_metadata_path', 'basis_metadata_sha256')}
        c.require(receipt['files'].get(b['basis_path']) == b['basis_sha256']
                  and receipt['files'].get(b['basis_metadata_path']) == b['basis_metadata_sha256'],
                  'basis and sidecar directly bound by model receipt')
        md = obtain(dict(path=b['basis_metadata_path'], sha256=b['basis_metadata_sha256']), 'accepted source basis metadata')
        c.require(md.get('passed') is True and md['scope_id'] == entry['scope_id']
                  and md['seed'] == entry['seed'] and md['sha256'] == b['basis_sha256']
                  and md['rank'] == entry['risk_audit']['local_dimensions']
                  and md.get('reference_rows', 192) == 192 and md['audit'].get('passed') is True,
                  'same source seed/rank/real-reference basis')
        opaque_check(b['basis_path'], b['basis_sha256'])
        b.update(scope_id=entry['scope_id'], seed=entry['seed'], rank=md['rank'])
        k = (entry['scope_id'], entry['seed'])
        c.require(k not in bases or all(bases[k][v] == b[v] for v in b), 'same basis bytes across all heads')
        bases[k] = b

    def endpoint(entry, receipt, origin):
        e = deepcopy(entry); sid = e['scope_id']; k = key(e)
        c.require(sid in registry and e.get('accepted') is True and e['arm'] in ARMS
                  and (k[2:] == (0, 0) or (k[2] in SEEDS and k[3] in KAPPAS)), 'registered accepted endpoint identity')
        audit = e['risk_audit']
        c.require(audit.get('accepted') is True and audit['max_gradient'] <= 1e-5
                  and audit['objective_replay_error'] < 1e-10 and audit['gradient_replay_error'] < 1e-10
                  and audit['lambda_x'] == .0025 and audit['bias_regularized'] is False,
                  'unchanged original numerical endpoint gates')
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            c.require(receipt['files'].get(e[pk]) == e[hk], 'parameter/metadata direct endpoint receipt binding')
        opaque_check(e['path'], e['sha256'])
        md = obtain(dict(path=e['metadata_path'], sha256=e['metadata_sha256']), 'accepted source endpoint metadata')
        c.require(md['scope_id'] == sid and md['arm'] == e['arm'] and md['sha256'] == e['sha256']
                  and md['risk_fingerprint'] == e['risk_fingerprint']
                  and md['optimizer'].get('accepted') is True
                  and abs(md['risk_audit']['objective']-audit['objective']) < 1e-10,
                  'stored original objective/risk/optimizer/parameter identity')
        if origin == 'stopped-full':
            c.require(md['full_contract_sha256'] == contract_d['sha256']
                      and md['source_sha256'] == FULL_SOURCE and md['full_source_authorized'] is True,
                      'full endpoint retains original full contract and executed source')
        if k[3]:
            c.require(e['eta'] == .0025*k[3] and audit['lambda_local'] == e['eta'], 'same local regularization')
            basis(e, receipt)
            expected = hashlib.sha256(c.data_bytes(dict(original_hard_risk=e['material_risk_fingerprint'],
                basis_sha256=e['basis_sha256'], eta=float(e['eta']),
                objective='MFP1-CE-original-W-L2-local-V-L2-v1', zero_initialization=True))).hexdigest()
            c.require(expected == e['risk_fingerprint'], 'same material/basis/eta scientific objective fingerprint')
        e['reuse_origin'] = origin; e['reuse_metadata_qualified'] = True
        e['numerical_replay_still_required'] = True; e['new_fit_on_recovery'] = False
        return k, e

    pilot_scopes = {}
    for entry in pilotreg['endpoints']:
        sid = entry['scope_id']
        if sid not in pilot_scopes:
            scope_name = pilot_root+'/scopes/'+sid+'/complete.json'
            pilot_scopes[sid] = member(pilot, scope_name, 'accepted pilot source-scope direct closure')
            c.require(pilot_scopes[sid].get('passed') is True and pilot_scopes[sid]['scope_id'] == sid,
                      'accepted pilot source-scope receipt identity')
        name = entry['complete_path']; rec = member(pilot_scopes[sid], name, 'original accepted pilot endpoint receipt')
        c.require(rec.get('passed') is True, 'accepted pilot endpoint direct closure')
        k, e = endpoint(entry, rec, 'pilot')
        c.require(k not in scientific, 'unique pilot identity'); scientific[k] = e

    c.require(len(handoff['scope_completes']) == 2, 'exactly two already complete stopped-full scopes')
    full_new = full_pilot = 0; completed_scopes = []
    for descriptor in handoff['scope_completes']:
        done = obtain(descriptor, 'accepted stopped-full complete source scope')
        sid = done['scope_id']; completed_scopes.append(sid)
        c.require(done.get('passed') is True and done.get('source_only') is True and done.get('H_reads') == 0
                  and done['local_endpoints'] == 36 and done['off_endpoints'] == 4 and sid in registry,
                  'complete36local/4OFF accepted source scope')
        directory = str(PurePosixPath(descriptor['path']).parent)
        table = member(done, directory+'/endpoint-registry.json', 'stopped-full scope endpoint registry')
        c.require(table.get('passed') is True and len(table['local_endpoints']) == 36 and len(table['OFF_endpoints']) == 4,
                  'complete owned source-scope endpoint metadata')
        for entry in [*table['local_endpoints'], *table['OFF_endpoints']]:
            rec = member(done, entry['complete_path'], 'accepted stopped-full individual endpoint receipt')
            c.require(rec.get('passed') is True and rec['full_contract_sha256'] == contract_d['sha256'],
                      'individual full endpoint originally authorized by unchanged contract')
            k, e = endpoint(entry, rec, 'stopped-full')
            if k[3]:
                if k in scientific:
                    old = scientific[k]
                    c.require(all(old[n] == e[n] for n in ('path', 'sha256', 'risk_fingerprint', 'material_risk_fingerprint',
                                  'basis_path', 'basis_sha256')), 'full wrapper reuses exact compatible original pilot bytes')
                    c.require(entry['reused_pilot'] is True and entry['original_full_new_fit'] is False,
                              'reused pilot wrapper is not counted as a new scientific fit')
                    full_pilot += 1
                else:
                    c.require(entry['original_full_new_fit'] is True and entry['reused_pilot'] is False,
                              'new stored scientific endpoint arose from original full fit')
                    full_new += 1
                scientific[k] = e; full_map[k] = e
            else:
                c.require(k not in offs, 'unique source OFF full endpoint'); offs[k] = e

    status = obtain(handoff['old_final_status'], 'preserved stopped-full final status')
    forecast = obtain(handoff['forecast'], 'preserved original failed forecast')
    stops = [obtain(d, 'preserved original full stop record') for d in handoff['stop_records']]
    c.require(status.get('passed') is False and status.get('status') == 'stopped_source_incomplete'
              and status['unique_candidates'] == 96 and status['new_fits'] == 24
              and status['full_authorized_candidates'] == 72 and status['completed_scopes'] == 2,
              'original stop remains incomplete and its fit counts are preserved')
    c.require(forecast.get('passed') is False and forecast['forecast_gate_seconds'] == 34560
              if 'forecast_gate_seconds' in forecast else forecast.get('passed') is False,
              'original forecast rejection is preserved')
    c.require(stops and len(scientific) == 96 and len(full_map) == 72 and full_new == 24 and full_pilot == 48
              and len(offs) == 8 and len(bases) == 8 and len(set(completed_scopes)) == 2,
              'closed96 scientific/72full/48pilot+24new/8basis/8OFF reuse matrix')
    pending = {k: v for k, v in scientific.items() if k not in full_map}
    proof = dict(passed=True, metadata_and_opaque_SHA_only=True, old_full_contract=deepcopy(contract_d),
        old_execution=deepcopy(execution_d), current_execution=deepcopy(current_execution),
        current_scientific_core_verified=current_verified, scientific_core_AST_sha256=science,
        scientific_candidates=96, original_pilot_candidates=72, old_full_authorized_local=72,
        old_full_wrapped_pilot=48, old_full_new_scientific_fits=24, pending_full_authorization_pilot=24,
        accepted_bases=8, full_authorized_OFF=8, completed_scope_ids=completed_scopes,
        stop_records=deepcopy(handoff['stop_records']), forecast=deepcopy(handoff['forecast']),
        old_final_status=deepcopy(handoff['old_final_status']), metadata_reads=reads,
        opaque_files=len(opaque), opaque_members=opaque, all_old_results_stops_and_audit_gaps_preserved=True,
        original_failed_budget_gate_preserved=True, original_budget_seconds=43200, original_forecast_gate_seconds=34560,
        tensor_decodes=0, Torch_imported=False, new_training=0, source_query_reads=0, H_reads=0,
        numerical_replay_still_required=True)
    c.event(operation='MFP1_stopped_full_reuse_metadata_complete', numerical=False,
            scientific_candidates=96, full_authorized_local=72, original_new_fits=24, original_reused_pilot=48,
            accepted_basis=8, full_OFF=8, source_query_reads=0, H_reads=0, tensor_decodes=0, new_training=0)
    return dict(proof=proof, scientific_map=scientific, full_authorized_map=full_map,
                pending_full_pilot=pending, basis_map=bases, off_map=offs)
