"""Metadata-only full recovery contract and byte-exact endpoint inheritance.

No experiment runtime, torch, fitting, traffic arrays, or model deserialization
is imported here. Prior material/risk qualification is consumed as sealed
evidence, not silently rerun or relabelled as a fresh audit.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import time

PARENT_ACTIVITY = 5368.315561366355
TIMING_PARENT_ACTIVITY = 5349.800718966377
FULL_CAP = 37800.0
FORECAST_GATE = 30240.0
REMAINING_SECONDS = 24783.790698001467
ARMS = ('P-Align', 'P-GroupAlign', 'G-Align')
BASE = 'outputs/c-mean-task-alignment-20261020'
PLAN = 'plan/CMA1-full-RR2-engineering-R1-authorization-index-recovery-20261021.md'


def _require(ok, message):
    if not bool(ok):
        raise RuntimeError('CMA1 full recovery: ' + message)


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def _sha(path):
    path = Path(path)
    _require(path.suffix.lower() not in ('.pcap', '.pcapng', '.cap'), 'PCAP forbidden')
    _require(not path.name.startswith(('H-', 'source-query-')) or path.suffix=='.json',
             'query/H payload hashing forbidden at recovery')
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _rel(root, path):
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f'.{os.getpid()}.tmp')
    with temp.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def _checked(root, name, expected, seen):
    path = Path(root) / name
    _require(_sha(path) == expected, 'SHA mismatch: ' + str(name))
    seen[_rel(root, path)] = expected
    return path


def _paths(root):
    base = Path(root) / BASE
    return dict(legacy=base/'run-01', rr1=base/'rr1-01', c1=base/'rr1-c1-01',
                it1=base/'rr1-it1-01', timing=base/'it1-rr1-05',
                previous_full=base/'full-rr2-01')


def _journal(root, directory, seen):
    receipt_path = directory/'audits/sequence-receipts.json'
    receipt = _read(receipt_path)
    _require(receipt['count'] == len(receipt['entries']) == 32, 'new sequence receipt count')
    journal = directory/'audits/journal.jsonl'
    records, ends, cursor, previous = [], [], 0, '0'*64
    with journal.open('rb') as stream:
        for line in stream:
            _require(line.endswith(b'\n'), 'journal has uncommitted tail')
            item = json.loads(line)
            raw = {k:v for k,v in item.items() if k != 'hash'}
            digest = hashlib.sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False,
                separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()
            _require(item['id'] == len(records)+1 and item['prev_hash'] == previous
                     and item['hash'] == digest, 'journal hash chain invalid')
            previous = digest
            records.append(item)
            cursor += len(line)
            ends.append(cursor)
    keys = set()
    for item in receipt['entries']:
        index = item['event_id']-1
        _require(0 <= index < len(records), 'receipt outside journal')
        event = records[index]
        _require(item['durably_committed'] is True and item['byte_end'] == ends[index]
            and item['entry_hash'] == event['hash'] and item['prev_hash'] == event['prev_hash']
            and item['run_id'] == event['run_id'], 'receipt mismatch')
        _require(event['event']['type'] == 'sequence_complete'
            and event['event']['sequence_id'] == item['sequence_id'], 'sequence receipt identity')
        _require(item['sequence_id'] not in keys, 'duplicate committed sequence')
        keys.add(item['sequence_id'])
    for path in (receipt_path, journal):
        seen[_rel(root,path)] = _sha(path)
    return dict(passed=True, entries=len(records), sequence_receipts=32,
        tail_bytes=0, last_hash=previous, API_observations_not_OS_proof=True)


def _code_indices(root, paths, seen):
    """Verify old indices against live bytes or explicitly preserved snapshots."""
    root = Path(root)
    base = root/BASE
    indices = [p/'manifests/execution-code.json' for p in paths.values()]
    indices += sorted(base.glob('it1-rr1-0[1-4]/manifests/execution-code.json'))
    snapshots = list(base.glob('it1-rr1-*/parents/*-source/*.py'))
    by_name = {}
    for path in snapshots:
        by_name.setdefault(path.name, []).append(path)
    hashes = {}
    proofs = []
    for index in indices:
        _require(index.exists(), 'missing parent code index: '+str(index))
        seen[_rel(root,index)] = _sha(index)
        for name, expected in _read(index)['files'].items():
            candidates = [root/name] + by_name.get(Path(name).name, [])
            found = None
            for path in candidates:
                if not path.exists():
                    continue
                key = str(path)
                if key not in hashes:
                    hashes[key] = _sha(path)
                if hashes[key] == expected:
                    found = path
                    break
            _require(found is not None, 'old code lacks matching live/snapshot bytes: '+name)
            seen[_rel(root,found)] = expected
            proofs.append(dict(index=_rel(root,index), logical_source=name,
                expected_sha256=expected, verified_source=_rel(root,found),
                snapshot=found.resolve() != (root/name).resolve()))
    return proofs


def register(root, out, doc, run_id):
    """R0: register exactly one new recovery without touching any parent."""
    import pandas as pd
    root, out, doc = Path(root).resolve(), Path(out).resolve(), Path(doc).resolve()
    _require(out.is_relative_to(root) and doc.is_relative_to(root), 'output roots escaped workspace')
    marker = out/'manifests/recovery-contract.json'
    _require(not marker.exists(), 'registration is single execution, not implicit restart')
    paths, seen = _paths(root), {}
    parent = paths['timing']
    qualification = _read(parent/'manifests/qualification.json')
    _require(qualification.get('finite_execution_passed') is True
        and qualification.get('target_init_inputs_complete') is True
        and qualification.get('historical_16_scope_access_audit_complete') is False
        and qualification.get('historical_audit_gap_preserved') is True,
        'IT1-RR1 timing qualification/audit boundary changed')
    recovery = _read(parent/'manifests/recovery-qualification.json')
    _require(recovery['counts'] == dict(scopes=24,pairs=48,sequences=96,builds=288)
        and recovery['pending_scopes'] == 0, 'IT1-RR1 completion counts changed')
    for filename, count in [('scope-summary',24),('pairs',48),('sequences',96),('arms',288)]:
        path = parent/'timings'/(filename+'.parquet')
        frame = pd.read_parquet(path)
        _require(len(frame) == count, 'merged timing coverage '+filename)
        seen[_rel(root,path)] = _sha(path)
    journal = _journal(root,parent,seen)
    inherited = _read(parent/'manifests/preserved.json')
    _require(inherited.get('old_stops_preserved') is True, 'parent preservation absent')
    for name, expected in inherited['verified_metadata_files'].items():
        _checked(root,name,expected,seen)
    code_proofs = _code_indices(root,paths,seen)
    # The large old registry is retained by its accepted index hash. Its 10,800
    # payloads are checked by the numerical consumer at actual use, not here.
    asset_index = paths['rr1']/'manifests/legacy-assets.json'
    expected = inherited['files'].get(_rel(root,asset_index))
    _require(expected is not None, 'inherited RR1 asset-index proof missing')
    _checked(root,_rel(root,asset_index),expected,seen)
    ledger = _read(parent/'cost-ledger.json')
    _require(float(ledger['activity_seconds']) == TIMING_PARENT_ACTIVITY,
             'sealed IT1-RR1 cumulative ledger changed')
    previous_full=paths['previous_full']
    prior_ledger=_read(previous_full/'cost-ledger.json')
    prior_final=_read(previous_full/'finalization.json')
    prior_reuse=_read(previous_full/'compatibility/reuse-complete.json')
    _require(float(prior_ledger['activity_seconds']) == PARENT_ACTIVITY
        and prior_ledger['state']=='stopped' and prior_ledger['stage']=='stopped'
        and prior_ledger['new_scopes_started']==0 and prior_ledger['complete_scopes']==24
        and prior_final['state']=='stopped' and prior_final['complete'] is False,
        'old full recovery stop/accounting changed')
    _require(prior_reuse.get('passed') is True and prior_reuse['endpoint_count']==72
        and prior_reuse['new_fits']==0, 'old full recovery reused endpoint proof changed')
    _require('Authorization hash outside frozen sources: plan/' in prior_final['failure'],
             'old full stop is not the registered parent plan-index omission')
    # Preserve all prior full source bytes and important stop/audit/engineering
    # evidence, without scanning old payload trees or repeating LR risk fits.
    for path in sorted((root/'eval/c_mean_task_alignment_full_rr2').glob('*')):
        if path.is_file():
            seen[_rel(root,path)]=_sha(path)
    for sub in ('engineering','compatibility','audits'):
        for path in sorted((previous_full/sub).glob('*.json')):
            seen[_rel(root,path)]=_sha(path)
    journal_path=previous_full/'audits/journal.jsonl'
    _require(journal_path.exists(), 'old full stop journal missing')
    seen[_rel(root,journal_path)]=_sha(journal_path)
    for directory in paths.values():
        for sub in ('manifests','failures','stages','report'):
            for path in sorted((directory/sub).glob('*.json')):
                if path.name == 'legacy-assets.json':
                    continue
                seen[_rel(root,path)] = _sha(path)
        for name in ('progress.json','cost-ledger.json','finalization.json'):
            path = directory/name
            if path.exists():
                seen[_rel(root,path)] = _sha(path)
    contract_path = paths['legacy']/'manifests/contract.json'
    original = _read(contract_path)
    _require(_sha(contract_path) == _read(paths['legacy']/'manifests/seal.json')['sha256'],
             'original scientific contract seal changed')
    roles = original['source_tasks']+original['roles']
    _require(len(roles)==180 and len({v['id'] for v in roles})==180, 'role registry changed')
    ids = set(original['pilot_source_ids']+original['pilot_role_ids'])
    _require(len(ids)==24, 'fixed completed scope registry changed')
    compat = paths['c1']/'compatibility/complete.json'
    cm = _read(compat)
    _require(cm.get('passed') is True and cm['endpoint_count']==72 and cm['pending']==0,
             'C1 72 endpoint qualification missing')
    for name, expected in cm['files'].items():
        _checked(root,name,expected,seen)
    seen[_rel(root,compat)] = _sha(compat)
    plan = root/PLAN
    _require(plan.exists(), 'approved recovery plan missing')
    seen[_rel(root,plan)] = _sha(plan)
    registry = dict(passed=True, run_id=run_id, tasks=roles,
        reused_scope_ids=[v['id'] for v in roles if v['id'] in ids],
        pending_scope_ids=[v['id'] for v in roles if v['id'] not in ids],
        pending_source=108,pending_outer=48,physical_reused_LR=72,
        maximum_new_LR=468,new_training_yet=False)
    _write(out/'manifests/role-registry.json',registry)
    files = dict(inherited['files'])
    files.update(seen)
    _write(out/'manifests/parent-stops-preserved.json',dict(passed=True,files=files,
        verified_metadata_files=seen, inherited_payload_hashes_not_rehashed=True,
        old_stops_preserved=True,historical_audit_gap_preserved=True,
        missing_access_log_reconstructed=False,old_IT1_cap_violation_preserved=True,
        consumed_payloads_checked_at_actual_use=True))
    _write(out/'manifests/code-origin-proofs.json',dict(passed=True,entries=code_proofs))
    _write(out/'engineering/inherited-timing-audit.json',journal)
    _write(marker,dict(version='CMA1-full-recovery-RR2-v1',run_id=run_id,
        authorization='User approved cumulative10.5h, conservative8.4h; resume compatible endpoints and complete original scientific experiment',
        parent_contract_sha256=_sha(contract_path),approved_plan=PLAN,
        approved_plan_sha256=_sha(plan),parent_timing_run=_rel(root,parent),
        parent_activity_seconds=PARENT_ACTIVITY,full_cap_seconds=FULL_CAP,
        conservative_gate_seconds=FORECAST_GATE,remaining_registered_seconds=REMAINING_SECONDS,
        cumulative_accounting=f'single new live wallclock plus inherited{PARENT_ACTIVITY}s; no parallel double-counting',
        prior_full_stop=_rel(root,previous_full/'finalization.json'),
        prior_full_failure=_rel(root,previous_full/'failures/coordinator.json'),
        prior_full_rejected_observation_gap_preserved=True,
        engineering_revision='fixed_only_parent_scientific_plan_authorization_index_and_rejected_snapshot_persistence',
        model_loss_permissions_numeric_gates_unchanged=True,
        original_numeric_policy=original['numeric_policy'],beta=original['beta'],
        source_query_pre='offline diagnostics only after new global all-models seal',
        H_post='only after new global all-models seal',H_labels='only after new outer predictions seal',
        actual_H_pre_allowed=False,target_U_training_numeric_allowed=False,PCAP_allowed=False,
        anonymous_target_source='C-group-post',historical_audit_gap_preserved=True,
        old_stops_not_relabelled=True,new_full_authorization=True,
        old_budget_gate_not_relabelled=True,reused_scopes=24,reused_endpoints=72,
        pending_source_scopes=108,pending_outer_scopes=48))
    code = Path(__file__).resolve().parent
    _write(out/'manifests/execution-code.json',dict(files={_rel(root,p):_sha(p)
        for p in sorted(code.glob('*.py'))}, recovery_contract_sha256=_sha(marker)))
    return registry


def reuse(root, out):
    """Copy accepted classifier/alignment bytes; never refit or reserialize."""
    import pandas as pd
    root, out = Path(root).resolve(), Path(out).resolve()
    paths = _paths(root)
    registry = _read(out/'manifests/role-registry.json')
    rows = pd.read_parquet(paths['c1']/'compatibility/endpoint-decisions.parquet')
    _require(len(rows)==72 and not rows.duplicated(['role_id','arm']).any(), 'C1 endpoint keys')
    cm_path = paths['c1']/'compatibility/complete.json'
    cm = _read(cm_path)
    records=[]
    for r in registry['tasks']:
        if r['id'] not in registry['reused_scope_ids']:
            continue
        files={}
        for path in (paths['legacy']/'models'/r['kind']/r['id']/'complete.json',
                     paths['legacy']/'C-oof'/r['id']/'complete.json',
                     paths['legacy']/'materials'/r['kind']/r['id']/'complete.json',cm_path):
            value=_read(path)
            _require(value.get('passed') is True, 'missing original task/cloud completion')
            files[_rel(root,path)]=_sha(path)
        current=[];alignment_files={}
        for arm in ARMS:
            match=rows[(rows.role_id==r['id'])&(rows.arm==arm)]
            _require(len(match)==1, 'missing endpoint decision')
            row=match.iloc[0]
            cp=root/str(row.certificate)
            _require(cm['files'].get(_rel(root,cp)) == str(row.certificate_sha256)
                and _sha(cp)==str(row.certificate_sha256), 'certificate SHA/source mismatch')
            cert=_read(cp)
            risk=cert.get('original_risk_audit',{})
            _require(cert.get('passed') is True and cert.get('delta_exact') is True
                and cert.get('lr_material_check_pending') is False
                and bool(row.material_verified) and cert['role_id']==r['id']
                and cert['kind']==r['kind'] and cert['arm']==arm,
                'incomplete inherited material/endpoint proof')
            for key,limit in [('max_gradient',1e-5),('objective_replay_error',1e-10),('gradient_replay_error',1e-10)]:
                _require(math.isfinite(float(risk[key])) and 0<=float(risk[key])<=limit,
                         'inherited original-risk acceptance changed')
            target='C-paired' if arm=='P-Align' else 'C-group-post'
            _require(cert['target_source']==target
                and cert['target_mode']==('paired' if arm=='P-Align' else 'anonymous'),
                'repaired anonymous target provenance changed')
            old=root/cert['model_reference']['path']
            expected_path=paths['legacy']/'models'/r['kind']/r['id']/(arm+'.pt')
            _require(old.resolve()==expected_path.resolve(), 'model reference escaped registered endpoint')
            meta_path=old.with_suffix('.json')
            meta=_read(meta_path)
            expected=cert['model_reference']['sha256']
            _require(meta['role_id']==r['id'] and meta['kind']==r['kind'] and meta['arm']==arm
                and meta.get('alias') is False and meta['optimizer']['accepted'] is True
                and meta['sha256']==expected and _sha(old)==expected
                and meta['training_fingerprint']==cert['training_fingerprint']==str(row.training_fingerprint)
                and float(meta['t'])==float(4. if r['kind']=='source' else r['t_effective'])
                and abs(float(risk['objective'])-float(meta['optimizer']['objective']))<=1e-10,
                'old classifier bytes, training risk, regularizer or coordinates changed')
            dest=out/'models'/r['kind']/r['id']/(arm+'.pt')
            _require(not dest.exists() and not dest.with_suffix('.json').exists(), 'reuse destination already exists')
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(old,dest)
            shutil.copyfile(meta_path,dest.with_suffix('.json'))
            _require(_sha(dest)==expected and _sha(dest.with_suffix('.json'))==_sha(meta_path),
                     'byte-copy endpoint mismatch')
            for p in (dest,dest.with_suffix('.json'),cp):
                files[_rel(root,p)]=_sha(p)
            rr_cert=paths['rr1']/'compatibility'/r['id']/(arm+'.json')
            _require(_read(rr_cert).get('delta_exact') is True, 'original RR1 delta proof absent')
            files[_rel(root,rr_cert)]=_sha(rr_cert)
            old_alignment=paths['legacy']/'alignment'/r['id']/(arm+'.pt')
            alignment_meta=old_alignment.with_suffix('.json')
            alignment_trace=old_alignment.with_name(arm+'.trace.parquet')
            am=_read(alignment_meta)
            _require(_rel(root,old_alignment)==cert['legacy_delta_path']
                and am['accepted'] is True and am['role_id']==r['id'] and am['arm']==arm
                and am['fingerprint']==cert['old_fingerprint']
                and am['sha256']==cert['legacy_delta_sha256']
                and _sha(old_alignment)==cert['legacy_delta_sha256']
                and _sha(alignment_trace)==am['trace_sha256'],
                'original compatible delta/trace bytes changed')
            destination=out/'alignment'/r['id']/(arm+'.pt')
            destination.parent.mkdir(parents=True,exist_ok=True)
            for origin,destpath in [(old_alignment,destination),
                (alignment_meta,destination.with_suffix('.json')),
                (alignment_trace,destination.with_name(arm+'.trace.parquet'))]:
                _require(not destpath.exists(),'alignment copy destination already exists')
                expected_hash=_sha(origin)
                shutil.copyfile(origin,destpath)
                _require(_sha(destpath)==expected_hash,'byte-copy alignment mismatch')
                files[_rel(root,destpath)]=expected_hash
            alignment_files[_rel(root,destination)]=cert['legacy_delta_sha256']
            entry=dict(role_id=r['id'],kind=r['kind'],arm=arm,
                inherited_model=_rel(root,old),copied_model=_rel(root,dest),sha256=expected,
                certificate=_rel(root,cp),certificate_sha256=_sha(cp),
                training_fingerprint=meta['training_fingerprint'],t=meta['t'],
                new_fit=False,numerical_recomputation=False,
                original_risk_proof_inherited=True,
                copied_alignment=_rel(root,destination),
                original_v1_alignment_fingerprint=am['fingerprint'],
                compatible_RR1_fingerprint=cert['new_fingerprint'],
                original_fingerprint_not_relabelled=True)
            records.append(entry);current.append(entry)
        alignment_seal=out/'alignment'/r['id']/'complete.json'
        _write(alignment_seal,dict(passed=True,role_id=r['id'],arms=list(ARMS),
            endpoints=3,files=alignment_files,reused=3,
            original_v1_fingerprints_preserved=True,new_response_compatibility_proved=True,
            actual_H_reads=0,actual_U_training_reads=0))
        files[_rel(root,alignment_seal)]=_sha(alignment_seal)
        old_cloud_marker=paths['legacy']/'C-oof'/r['id']/'complete.json'
        new_cloud_marker=out/'C-oof'/r['id']/'complete.json'
        _require(not new_cloud_marker.exists(),'C-oof alias marker destination already exists')
        new_cloud_marker.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(old_cloud_marker,new_cloud_marker)
        _require(_sha(new_cloud_marker)==_sha(old_cloud_marker),'C-oof marker byte-copy mismatch')
        files[_rel(root,new_cloud_marker)]=_sha(new_cloud_marker)
        proof=out/'compatibility'/r['kind']/r['id']/'scope-reuse.json'
        _write(proof,dict(passed=True,role_id=r['id'],kind=r['kind'],endpoints=current,
            source=_rel(root,paths['legacy']),reused=3,new_fits=0,
            alignment_byte_copied=True,original_v1_alignment_fingerprint_preserved=True,
            historical_audit_gap_preserved=True,material_and_risk_proofs_inherited=True))
        files[_rel(root,proof)]=_sha(proof)
        _write(out/'models'/r['kind']/r['id']/'complete.json',dict(passed=True,
            role_id=r['id'],kind=r['kind'],files=files,endpoints=3,reused=3,
            new_fits=0,source=_rel(root,paths['legacy']),historical_audit_gap_preserved=True,
            original_pilot_not_relabelled=True))
    _require(len(records)==72, 'reuse72 incomplete')
    result=dict(passed=True,endpoint_count=72,scope_count=24,new_fits=0,
        copied_physical_models=72,copied_alignment_endpoints=72,entries=records,
        original_v1_alignment_fingerprints_preserved=True,
        historical_audit_gap_preserved=True)
    _write(out/'compatibility/reuse-complete.json',result)
    return result


def promotion(root, out, age):
    """New authorization gate; old failed promotion remains untouched."""
    root, out = Path(root).resolve(), Path(out).resolve()
    _require(math.isfinite(float(age)) and float(age)>=0, 'invalid live accounting age')
    reuse_marker=out/'compatibility/reuse-complete.json'
    reuse_info=_read(reuse_marker)
    _require(reuse_info.get('passed') is True and reuse_info['endpoint_count']==72,
             'all compatible pilot endpoints must be inherited first')
    engineering=out/'engineering/complete.json'
    proof=_read(engineering)
    _require(proof.get('passed') is True, 'new engineering recovery proof missing')
    for name,expected in proof.get('files',{}).items():
        _require(_sha(root/name)==expected,'engineering sealed proof changed')
    estimate=PARENT_ACTIVITY+float(age)+REMAINING_SECONDS
    passed=estimate<=FORECAST_GATE and PARENT_ACTIVITY+float(age)<FULL_CAP
    result=dict(passed=passed,version='CMA1-full-RR2-new-budget-authorization-v1',
        inherited_activity_seconds=PARENT_ACTIVITY,new_activity_seconds=float(age),
        activity_seconds=PARENT_ACTIVITY+float(age),remaining_seconds=REMAINING_SECONDS,
        conservative_total_seconds=estimate,conservative_total_hours=estimate/3600,
        full_cap_seconds=FULL_CAP,conservative_gate_seconds=FORECAST_GATE,
        margin_to_forecast_gate_seconds=FORECAST_GATE-estimate,
        old_failed_gate_not_relabelled=True,new_authorization=True,
        historical_audit_gap_preserved=True,model_loss_permissions_numeric_gates_unchanged=True,
        reused_scopes=24,reused_endpoints=72,pending_source=108,pending_outer=48,
        full_restart_allowed=passed,full_experiment_started=False,
        files={_rel(root,reuse_marker):_sha(reuse_marker),_rel(root,engineering):_sha(engineering),
               _rel(root,out/'manifests/recovery-contract.json'):_sha(out/'manifests/recovery-contract.json')})
    _write(out/'budget/recovery-estimate.json',result)
    if passed:
        _write(out/'pilot/promotion.json',result)
    else:
        _write(out/'failures/recovery-forecast-gate-stop.json',dict(**result,
            stop_reason='new8.4h conservative forecast gate not met; no automatic extension'))
    return result
