"""Isolated synthetic STV1 launch/stop/resume/seal regression.

The public run() starts a hidden child so temporary common/runtime path and
clock patches cannot race with the real controller's accounting heartbeat.
Only a verified child of STV1's engineering/synthetic-work is written.
"""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import common
import runtime


def _run_inside_child():
    started=time.perf_counter();parent=common.OUT/'engineering/synthetic-work'
    common.require(common.fs(parent).resolve().is_relative_to(common.fs(common.OUT).resolve()),
        'Synthetic runtime work must stay inside independent output')
    common.fs(parent).mkdir(parents=True,exist_ok=True)
    clocks=[]
    with tempfile.TemporaryDirectory(prefix='runtime-',dir=str(parent)) as temporary:
        root=Path(temporary).resolve();out=root/'outputs';doc=root/'docs';reads=[]
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.multiple(common,ROOT=root,OUT=out,DOC=doc,_CLOCK=None,_CHECKED={},READS=reads))
            stack.enter_context(patch.multiple(runtime,ROOT=root,OUT=out,DOC=doc,READS=reads))
            def denied_contract():raise AssertionError('Synthetic negative capability reached a real contract reader')
            stack.enter_context(patch.object(common,'contract',denied_contract))
            # Keep all source hashes synthetic; no source/model/kernel assets are read.
            member=out/'synthetic-source/member.py';common.textfile(member,'SYNTHETIC_ONLY = True\n')
            manifest=out/'synthetic-source/manifest.json'
            common.write(manifest,dict(passed=True,snapshot_files={common.rel(member):common.sha(member)},synthetic_only=True))
            common.write(out/'cost-ledger.json',dict(activity_seconds=1.25,
                stages=[dict(stage='synthetic_inherited_activity',seconds=1.25,status='complete')]))
            item=out/'materials/synthetic-item.txt';marker=out/'materials/complete.json'
            require=common.require
            require(common.rel(item)==common.rel(common.fs(item))=='outputs/materials/synthetic-item.txt',
                'Normal and extended Windows paths must have the same registered identity')
            try:common.rel(root.parent/'outside.txt')
            except ValueError:outside_rel_rejected=True
            else:raise AssertionError('Outside-root relative identity accepted')
            try:common.writable(root/'outside-both-write-roots.txt')
            except RuntimeError:outside_write_rejected=True
            else:raise AssertionError('Outside output/document roots became writable')
            first=runtime.Clock(time.perf_counter(),manifest);clocks.append(first);first.start()
            try:
                with first.phase('synthetic_initial_success'):
                    common.textfile(item,'original synthetic payload\n')
                    common.seal(marker,[item],synthetic_only=True)
                    accepted=common.sealed(marker)
                    require(accepted['passed'] and accepted['files'][common.rel(item)]==common.sha(item),
                        'Synthetic complete seal must read back exact payload SHA')
                    # Every name must fail before contract lookup or payload hashing.
                    names=['H-pre.parquet','H-post.parquet','source-query-pre.parquet',
                           'source-query-post.parquet','source-query-label.parquet','target-U.parquet',
                           'heldout-visits/forbidden.parquet','full/scored/forbidden.parquet',
                           'full/predictions/forbidden.parquet','source-predictions/forbidden.parquet']
                    denied=[]
                    for name in names:
                        try:common._numeric_authority(out/name,'0'*64,'synthetic must reject before read')
                        except RuntimeError as exc:
                            require('numeric capability denied' in str(exc),'Wrong synthetic numeric denial')
                            denied.append(name)
                        else:raise AssertionError('Forbidden numeric route accepted: '+name)
                    require(not reads,'Denied numeric requests must not be logged as successful payload reads')
                try:
                    with first.phase('synthetic_expected_failure'):
                        raise ValueError('deliberate synthetic stop; no scientific execution')
                except ValueError as exc:require('deliberate synthetic stop' in str(exc),'Wrong synthetic stop')
                else:raise AssertionError('Deliberate synthetic stop was swallowed')
            finally:
                stopped_budget=first.finish('stopped')
            require(not first.thread.is_alive(),'Stopped clock heartbeat must terminate')
            stopped=common.read(out/'active-session.json')
            require(stopped['status']=='stopped' and common.read(stopped_budget)['status']=='stopped',
                'Failure must close activity and preserve stopped budget')
            stops=sorted((out/'stops').glob('*.json'))
            require(len(stops)==1 and common.read(stops[0])['type']=='ValueError',
                'Expected failure must have one durable typed stop record')
            stopped_sha={common.rel(p):common.sha(p) for p in stops}
            before_resume=common.read(out/'cost-ledger.json')['activity_seconds']
            sealed_marker_sha=common.sha(marker)
            second=runtime.Clock(time.perf_counter(),manifest);clocks.append(second)
            require(abs(second.base-before_resume)<1e-12,'Resume must inherit the exact stopped cumulative activity')
            second.start()
            try:
                with second.phase('synthetic_resume_readback'):
                    require(common.sealed(marker)==accepted and common.sha(marker)==sealed_marker_sha,
                        'Resume must reuse exact immutable accepted seal')
                    try:common.seal(marker,[item],synthetic_only=True)
                    except RuntimeError as exc:require('immutable' in str(exc),'Wrong immutable seal rejection')
                    else:raise AssertionError('Accepted seal was overwritten')
                    original=common.fs(item).read_text(encoding='utf-8')
                    common.textfile(item,original+'synthetic tamper\n')
                    try:common.sealed(marker)
                    except RuntimeError as exc:require('hash mismatch' in str(exc),'Wrong tamper readback rejection')
                    else:raise AssertionError('Seal accepted a modified derivative')
                    common.textfile(item,original);common.sealed(marker)
                    for p,d in stopped_sha.items():common.checked(root/p,d,'original synthetic stop preserved')
            finally:
                complete_budget=second.finish('complete')
            require(not second.thread.is_alive(),'Complete clock heartbeat must terminate')
            final=common.read(out/'cost-ledger.json');session=common.read(out/'active-session.json')
            require(session['status']=='complete' and all(r['status']!='running' for r in final['stages']),
                'No running activity or stage may remain after complete closeout')
            ledger_error=abs(sum(r['seconds'] for r in final['stages'])-final['activity_seconds'])
            require(ledger_error<1e-8 and final['activity_seconds']>=before_resume>=1.25,
                'Stopped and resumed clocks must retain additive nondecreasing budget')
            stage_files=sorted((out/'stages').glob('*.json'));access_files=sorted((out/'access-logs').glob('*.json'))
            require(len(stage_files)==len(access_files)==3,'Every synthetic phase must seal stage and access logs')
            stages=[common.read(p) for p in stage_files]
            require(sum(r['status']=='complete' for r in stages)==2 and sum(r['status']=='stopped' for r in stages)==1,
                'Failure and resumed completion must retain their distinct status history')
            for entry in stages:
                common.checked(root/entry['access_log'],entry['access_sha256'],'synthetic immutable phase access log')
            require(all(not common.read(p)['reads'] and common.read(p)['query_payload_reads']==0
                        and common.read(p)['actual_H_reads']==0 for p in access_files),
                'Synthetic runtime must report no real payload/H reads')
            require(common.read(complete_budget)['status']=='complete' and common.read(stopped_budget)['status']=='stopped',
                'New completion must not rewrite original stopped budget snapshot')
            result=dict(passed=True,synthetic_only=True,child_process_isolation=True,
                startup_real_clock=True,deliberate_failure_stopped=True,resumed_complete=True,
                stop_records_preserved=True,immutable_seal_readback=True,seal_overwrite_rejected=True,
                tampered_member_rejected=True,ordinary_extended_path_identity=True,
                outside_root_rel_rejected=outside_rel_rejected,outside_write_roots_rejected=outside_write_rejected,
                forbidden_numeric_routes=denied,contract_lookup_on_denied_routes=False,
                stages_complete=2,stages_stopped=1,access_logs=3,budget_sum_error=ledger_error,
                final_synthetic_activity_seconds=final['activity_seconds'],no_running_heartbeat=True,
                actual_asset_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
                new_training=0,new_inference=0,seconds=time.perf_counter()-started)
    return result


def run():
    started=time.perf_counter()
    command=[sys.executable,'-u',str(Path(__file__).resolve()),'--synthetic-child']
    env=dict(os.environ);env['STV1_WORKSPACE_ROOT']=str(common.ROOT)
    result=subprocess.run(command,cwd=str(common.ROOT),env=env,capture_output=True,text=True,
        encoding='utf-8',timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    common.require(result.returncode==0,'STV1 synthetic runtime child failed:\n'+result.stdout+'\n'+result.stderr)
    receipt=json.loads(result.stdout);common.require(receipt.get('passed') is True,'STV1 synthetic runtime child acceptance')
    receipt['child_wall_seconds']=time.perf_counter()-started
    return receipt


if __name__=='__main__':
    value=_run_inside_child() if '--synthetic-child' in sys.argv else run()
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2))
