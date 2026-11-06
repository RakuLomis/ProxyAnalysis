"""Independent RFD1 pilot closure after the original runner has exited.

This entry point only decodes JSON/JSONL/Markdown metadata and hashes opaque
files. It never imports Torch or any historical controller, loads tensors,
trains, predicts or scores. Original runner outputs and logs are read-only.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

import common as c


TOP=c.OUT/'independent-closeout.json'


def _owned(path,folder=c.OUT):
    value=c.fs(path).resolve();root=c.fs(folder).resolve()
    c.require(value.is_relative_to(root),'independent closure path outside owned namespace')
    return value


def _json(path):
    c.guard();value=c.read(path)
    c.require(isinstance(value,(dict,list)),'metadata object/list required '+str(path))
    return value


def _hash(path,purpose):
    """Opaque bytes only, including .pt; no payload format is interpreted."""
    c.guard();path=c.fs(path);c.require(path.is_file(),'missing closeout member '+str(path))
    started=time.perf_counter();digest=c.sha(path)
    c.event(operation='independent_closeout_opaque_hash',path=c.rel(path),sha256=digest,
            bytes=path.stat().st_size,seconds=time.perf_counter()-started,purpose=purpose,
            numerical=False,data_scope='metadata-or-opaque-digest',payload_decoded=False)
    return digest


def _receipt(path,expected=None):
    value=_json(path);c.require(isinstance(value,dict) and value.get('passed') is True,'accepted receipt '+str(path))
    if expected is not None:c.require(_hash(path,'receipt authority')==expected,'expected receipt SHA')
    c.require(isinstance(value.get('files'),dict),'direct receipt members')
    for name,digest in value['files'].items():
        c.require(isinstance(name,str) and not Path(name).is_absolute() and '..' not in Path(name).parts,
                  'workspace-relative receipt member')
        member=c.fs(c.ROOT/name).resolve()
        c.require(member.is_relative_to(c.fs(c.ROOT).resolve()),'receipt member escaped workspace')
        c.require(isinstance(digest,str) and len(digest)==64,'canonical member digest')
        c.require(_hash(member,'direct immutable receipt member')==digest,'direct member SHA '+name)
    return value


def verify(directory):
    """Read-only verification of the completed pilot and all direct members."""
    inherited_top=_receipt(TOP) if c.fs(TOP).exists() else None
    summary=_json(c.OUT/'P0-P2-summary.json');acceptance=_json(c.OUT/'P0-P2-acceptance.json')
    forecast=_json(c.OUT/'P0-P2-forecast.json');timing=_json(c.OUT/'P0-P2-timing.json')
    cfg=_json(c.OUT/'inventory.json');contract=_json(c.OUT/'contract.json')
    c.require(summary.get('passed') is True and summary.get('status')=='pilot_complete_full_budget_confirmation_required',
              'pilot did not finish its scientific/engineering scope')
    c.require(acceptance.get('passed') is True and forecast.get('full_authorized') is False
              and contract.get('full_authorized') is False and cfg.get('full_authorized') is False,
              'accepted pilot and no full-run authorization')
    c.require(contract['inventory_sha256']==_hash(c.OUT/'inventory.json','original pilot inventory')
              and contract['plan_sha256']==_hash(c.PLAN,'original frozen plan')
              and contract['manifest_sha256']==_hash(c.MANIFEST,'original frozen arm manifest'),
              'original pilot scientific authority')
    ids=cfg['pilot_ids'];scopes={scope['id']:scope for scope in cfg['scopes']}
    c.require(len(ids)==len(set(ids))==28 and len(scopes)==180
              and sum(scopes[sid]['level']=='source' for sid in ids)==12
              and sum(scopes[sid]['level']=='outer' for sid in ids)==16,'fixed source12 plus outer16')
    c.require(acceptance['logical_models']==588 and acceptance['scopes_completed']==28
              and acceptance['source_scopes_completed']==12 and acceptance['outer_scopes_completed']==16,
              'complete pilot scope accounting')
    for key,bound,inclusive in [('max_original_gradient',1e-5,True),
            ('max_objective_replay_error',1e-10,False),('max_gradient_replay_error',1e-10,False),
            ('max_atomic_CE_replay_error',1e-10,False)]:
        value=float(acceptance[key])
        c.require(math.isfinite(value) and value>=0 and (value<=bound if inclusive else value<bound),
                  'original pilot numerical acceptance '+key)
    for field in ('source_query_post_reads','source_query_label_reads','source_query_pre_reads',
                  'actual_H_post_reads','actual_H_label_reads','actual_H_pre_reads','target_U_training_numeric_reads'):
        c.require(summary.get(field)==0 and acceptance.get(field)==0,'pilot forbidden-read count '+field)
    registry=_json(c.OUT/'P2-endpoint-registry.json')['endpoints']
    expected={(sid,arm) for sid in ids for arm in c.ARMS}
    observed=[(row['scope_id'],row['arm']) for row in registry]
    c.require(len(observed)==len(set(observed))==588 and set(observed)==expected
              and all(row.get('accepted') is True for row in registry),'all588 unique qualified logical endpoints')
    c.require(sum(bool(row['new_scientific_model']) for row in registry)==acceptance['new_scientific_models']
              and sum(not row['new_scientific_model'] for row in registry)==acceptance['old_reused'],
              'scientific new/reused endpoint counts')
    files=[];member_count=0;model_count=0
    for sid in ids:
        marker=c.OUT/'scopes'/sid/'complete.json';receipt=_receipt(marker)
        c.require(receipt['scope_id']==sid and receipt['models']==21 and receipt['level']==scopes[sid]['level']
                  and receipt['contract_sha256']==_hash(c.OUT/'contract.json','same pilot scope contract'),
                  'same-scope complete original risk seal')
        local=_json(c.OUT/'scopes'/sid/'registry.json')['endpoints']
        c.require({(e['scope_id'],e['arm'],e['path'],e['sha256'],e['metadata_path'],e['metadata_sha256']) for e in local}
                  =={(e['scope_id'],e['arm'],e['path'],e['sha256'],e['metadata_path'],e['metadata_sha256']) for e in registry if e['scope_id']==sid},
                  'scope and global endpoint registries agree')
        for entry in local:
            for name,digest in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.require(receipt['files'].get(entry[name])==entry[digest],
                          'qualified model/sidecar direct scope membership')
            model_count+=1
        member_count+=len(receipt['files']);files.append(marker)
    preflight=_json(c.OUT/'P0-material-preflight.json');recovery=_json(c.OUT/'P2-readonly-recovery.json')
    for name,rows in [('preflight',preflight),('readonly recovery',recovery)]:
        c.require(isinstance(rows,list) and len(rows)==28 and {r['scope_id'] for r in rows}==set(ids)
                  and all(r['passed'] is True for r in rows),'complete '+name)
    c.require(all(row['new_fits']==0 for row in recovery),'recovery never refits')
    c.require(isinstance(timing,dict) and len(timing['scopes'])==28
              and {row['scope_id'] for row in timing['scopes']}==set(ids),'complete original scope timings')
    ledger=_json(c.OUT/'budget/latest.json')
    c.require(ledger.get('stage')=='closed','runner has not completed its closing checkpoint')
    session=ledger['session'];handoff=c.OUT/'executions'/('source-'+session+'.json')
    exchange=_json(handoff)
    c.require(exchange['contract_sha256']==_hash(c.OUT/'contract.json','runner source handoff contract'),
              'runner execution handoff matches pilot')
    c.require(not c.fs(c.OUT/'stops'/('report-'+session+'.json')).exists(),
              'runner report exception remains unclosed; independent closeout cannot claim completion')
    execution_path=_owned(c.ROOT/exchange['execution_path'],c.OUT/'source-snapshots')
    execution=c.auth_json(execution_path,exchange['execution_sha256'],'independent original runner source authority')
    c.require(execution['passed'] is True and execution['plan_sha256']==contract['plan_sha256']
              and execution['arm_manifest_sha256']==contract['manifest_sha256'],
              'executed source retains frozen scientific contract')
    source_files=[]
    for name,digest in execution['files'].items():
        c.require(Path(name).name==name and name.endswith('.py'),'canonical original source module filename')
        path=_owned(execution_path.parent/name,c.OUT/'source-snapshots')
        c.require(_hash(path,'original executed source module')==digest,'original executed source module SHA')
        source_files.append(path)
    synthetic=c.OUT/'synthetic'/('acceptance-'+session+'.json');synthetic_value=_json(synthetic)
    c.require(synthetic_value and all(isinstance(v,dict) and v.get('passed') is True for v in synthetic_value.values()),
              'complete original synthetic contract/risk/capability acceptance')
    environment=c.OUT/'runtime'/('environment-'+session+'.json');env=_json(environment)
    c.require(env.get('dependencies_changed') is False,'original dependency policy unchanged')
    numerical=c.OUT/'runtime'/('numeric-'+session+'.json');num=_json(numerical)
    c.require(num.get('passed') is True,'certified original numerical backend')
    gpu=c.OUT/'runtime'/('gpu-'+session+'.json');_json(gpu)
    report=c.DOC/'P0-P2-engineering-and-budget-report.md'
    c.require(c.fs(report).is_file() and c.fs(report).stat().st_size>0,'original engineering report must exist')
    runner_log=c.OUT/'logs'/(session+'.jsonl');raw=c.fs(runner_log).read_text(encoding='utf-8')
    events=[json.loads(line) for line in raw.splitlines() if line.strip()]
    c.require(events and events[-1].get('operation')=='session_closed' and events[-1].get('passed') is True
              and events[-1].get('full_started') is False,'original runner log closed without starting full experiment')
    decoded=[row for row in events if row.get('numerical') is True or row.get('numeric') is True]
    c.require(decoded and all(row.get('data_scope')=='legal-training' for row in decoded),
              'all original numerical-read events legal training only')
    for source in c.OUT.glob('stops/*.json'):_json(source);files.append(source)
    own_source=directory/'source';own_source.mkdir(parents=True,exist_ok=True)
    # The source of this new verification is frozen separately from the runner.
    for original in (Path(__file__).resolve(),Path(c.__file__).resolve()):
        destination=own_source/original.name;c.atomic(destination,c.fs(original).read_bytes());files.append(destination)
    snapshot=directory/'runner-final-budget-snapshot.json'
    c.atomic(snapshot,c.fs(c.OUT/'budget/latest.json').read_bytes());files.append(snapshot)
    files+=[c.OUT/name for name in ('P0-P2-summary.json','P0-P2-acceptance.json','P0-P2-forecast.json',
        'P0-P2-timing.json','inventory.json','contract.json','P2-endpoint-registry.json',
        'P2-readonly-recovery.json','P0-material-preflight.json')]
    files+=[handoff,execution_path,*source_files,synthetic,environment,numerical,gpu,report,runner_log,c.PLAN,c.MANIFEST]
    for metadata in c.OUT.glob('engineering/**/*.json'):
        value=_json(metadata)
        if isinstance(value,dict) and isinstance(value.get('files'),dict):_receipt(metadata)
        files.append(metadata)
    original_top=c.OUT/'P0-P2-complete.json'
    if c.fs(original_top).exists():_receipt(original_top);files.append(original_top)
    if inherited_top is not None:files.append(TOP)
    unique=list(dict.fromkeys(Path(str(path).removeprefix('\\\\?\\')).resolve() for path in files))
    result=dict(passed=True,scope='independent-RFD1-pilot-metadata-and-opaque-SHA-closeout',
        pilot_scopes=28,source_scopes=12,outer_scopes=16,logical_models=model_count,
        original_scope_direct_members_verified=member_count,original_runner_session=session,
        new_scientific_models=acceptance['new_scientific_models'],old_reused=acceptance['old_reused'],
        original_report=c.rel(report),original_source_manifest=c.rel(execution_path),
        original_source_manifest_sha256=exchange['execution_sha256'],source_modules_verified=len(source_files),
        original_runner_final_activity_seconds=ledger['activity_seconds'],
        original_summary_activity_seconds=summary['activity_seconds'],
        original_runner_records_modified=False,original_runner_log_appended=False,
        tensor_payloads_decoded=0,opaque_tensor_SHA_allowed=True,new_fits=0,new_predictions=0,new_scores=0,
        query_H_capabilities_opened=0,target_U_training_numeric_reads=0,
        full_authorized=False,full_experiment_started=False,old_stops_preserved=True)
    return result,unique


def main():
    started=time.perf_counter();clock=c.Clock();clock.reserve=300.;c.initialize(clock)
    directory=c.OUT/'closeout'/clock.session;directory.mkdir(parents=True,exist_ok=True)
    error=None;receipt_path=None;verified={};members=[]
    try:
        clock.guard();verified,members=verify(directory)
        c.write(directory/'verification.json',verified)
        c.event(operation='independent_closeout_checks_passed',numerical=False,
                data_scope='metadata-or-opaque-digest',logical_models=588,new_fits=0,full_started=False)
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(directory/'stop.json',dict(passed=False,error=error,activity_seconds=clock.activity(),old_records_preserved=True))
        c.event(operation='independent_closeout_stopped',error=error,numerical=False)
    finally:
        clock.closing=True
        # This is the final event. Never append to this session log after sealing.
        c.event(operation='independent_closeout_log_closed',passed=error is None,
                activity_seconds=clock.activity(),full_started=False,numerical=False)
        local_log=c.OUT/'logs'/(clock.session+'.jsonl')
        budget=dict(passed=error is None,activity_seconds_before_seal=clock.activity(),
            original_cumulative_hard_seconds=clock.limit,safety_reserve_seconds=300.,
            closeout_elapsed_seconds_before_seal=time.perf_counter()-started,
            budget_origin=c.rel(c.OUT/'budget/start.json'),budget_reset=False,
            sealing_tail_accounted_separately=True,original_records_modified=False)
        c.write(directory/'budget-before-seal.json',budget)
        if error is None:
            try:
                clock.guard()
                receipt_path=directory/'complete.json'
                files=[*members,directory/'verification.json',directory/'budget-before-seal.json',local_log]
                receipt=c.seal(receipt_path,files,**{k:v for k,v in verified.items() if k!='passed'},
                    closeout_activity_seconds_before_seal=clock.activity(),hard_seconds=clock.limit)
                if not c.fs(TOP).exists():
                    top_files=dict(receipt['files']);top_files[c.rel(receipt_path)]=c.sha(receipt_path)
                    c.immutable(TOP,dict(receipt,files=top_files,independent_receipt=c.rel(receipt_path),
                        independent_receipt_sha256=c.sha(receipt_path)))
            except BaseException as exc:
                error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
                c.write(directory/'seal-error.json',dict(passed=False,error=error,activity_seconds=clock.activity()))
        # Kept outside the sealed log/receipt; it records the actual hashing and
        # sealing tail without rewriting any accepted budget or log member.
        c.write(directory/'budget-tail.json',dict(passed=error is None,activity_seconds=clock.activity(),
            hard_seconds=clock.limit,closeout_elapsed_seconds=time.perf_counter()-started,
            tail_seconds=max(0.,clock.activity()-budget['activity_seconds_before_seal']),
            budget_reset=False,original_budget_ledger_modified=False,
            receipt=None if receipt_path is None else c.rel(receipt_path)))
        print(json.dumps(c.clean(dict(status='independent_closeout_complete' if error is None else 'independent_closeout_stopped',
            passed=error is None,error=error,activity_seconds=clock.activity(),
            receipt=None if receipt_path is None else c.rel(receipt_path),full_started=False)),ensure_ascii=False),flush=True)
    return 0 if error is None else 2


if __name__=='__main__':raise SystemExit(main())
