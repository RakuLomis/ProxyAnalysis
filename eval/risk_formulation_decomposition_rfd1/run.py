"""RFD1 bounded P0--P2. No query/H reader or scoring entry point."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c

def freeze():
    # A completed pilot is immutable. A later full run needs its own explicit
    # recovery contract, not another invocation overwriting these summaries.
    if c.fs(c.OUT/'P0-P2-complete.json').exists():
        receipt=c.OUT/'independent-closeout.json'
        c.require(c.fs(receipt).exists() and c.read(receipt).get('passed') is True,
            'completed pilot awaits independent closeout; do not rerun training')
        print(json.dumps(dict(status='pilot_already_complete_not_reexecuted',
            receipt=c.rel(receipt),full_authorized=False)),flush=True)
        return 0
    files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    digest=hashlib.sha256(c.data_bytes(files)).hexdigest()
    dest=c.OUT/'source-snapshots'/digest
    for name,h in files.items():
        path=dest/name
        if path.exists():c.require(c.sha(path)==h,'immutable executed source snapshot')
        else:c.atomic(path,(c.CODE/name).read_bytes())
    record=dict(passed=True,version='RFD1-executed-source-v1',snapshot=c.rel(dest),files=files,
        plan_sha256=c.sha(c.PLAN),arm_manifest_sha256=c.sha(c.MANIFEST),old_sources_unchanged=True)
    manifest=dest/'execution.json';c.immutable(manifest,record)
    env=dict(os.environ,RFD1_WORKSPACE_ROOT=str(c.ROOT),RFD1_EXECUTION_PATH=c.rel(manifest),
        RFD1_EXECUTION_SHA256=c.sha(manifest),PYTHONUNBUFFERED='1')
    return subprocess.call([sys.executable,'-u',str(dest/'run.py'),'--frozen-pilot'],env=env,cwd=c.ROOT)

def execute():
    clock=c.Clock();c.initialize(clock);clock.guard();monitor=c.Monitor();monitor.start()
    summary={};acceptance={};forecast={};timing=[];phases=[];cfg=None
    prior_stops=list((c.OUT/'stops').glob('*.json')) if (c.OUT/'stops').exists() else []
    try:
        with clock.phase('runtime-and-source-authentication'):
            # Required native import order: pandas/Arrow before Torch.
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import pyarrow.dataset
            import torch
            c.require(torch.cuda.is_available(),'CUDA mandatory; no CPU numerical fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False)
            torch.backends.cuda.matmul.allow_tf32=False
            torch.backends.cudnn.allow_tf32=False
            execution=c.auth_json(c.ROOT/os.environ['RFD1_EXECUTION_PATH'],os.environ['RFD1_EXECUTION_SHA256'],'executed source manifest')
            for name,h in execution['files'].items():c.checked(c.CODE/name,h,'executed immutable source')
            c.require(c.sha(c.PLAN)==execution['plan_sha256'] and c.sha(c.MANIFEST)==execution['arm_manifest_sha256'],'same frozen scientific contract')
            c.write(c.OUT/'runtime'/('environment-'+clock.session+'.json'),dict(python=sys.version,
                numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,
                cuda=torch.version.cuda,device=torch.cuda.get_device_name(),dependencies_changed=False))
        import inventory,assets,readouts,pipeline,tests_contract,tests_risks,report
        manifest=c.read(c.MANIFEST)
        with clock.phase('P0-closed-metadata-inventory-180'):
            cfg=inventory.build()
            c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(experiment='RFD1-P0-P2',version=1,plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),
                inventory_sha256=c.sha(c.OUT/'inventory.json'),arms=list(c.ARMS),pilot_ids=cfg['pilot_ids'],
                M=8,t=4.,lambda_x=.0025,bias_regularized=False,numerical_policy=readouts.POLICY,
                pilot_hard_seconds=3600.,concurrency=4,streams=4,full_authorized=False,
                source_query_allowed=False,H_allowed=False,query_pre_allowed=False,H_pre_allowed=False,
                target_U_training_allowed=False,new_generation=False)
            c.immutable(c.OUT/'contract.json',contract)
            handoff=c.OUT/'executions'/('source-'+clock.session+'.json')
            c.immutable(handoff,dict(execution_path=os.environ['RFD1_EXECUTION_PATH'],execution_sha256=os.environ['RFD1_EXECUTION_SHA256'],
                contract_sha256=c.sha(c.OUT/'contract.json'),previous_stop_files=[c.rel(p) for p in prior_stops]))
            runtime=readouts.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
            c.write(c.OUT/'runtime'/('numeric-'+clock.session+'.json'),runtime)
        with clock.phase('P1-synthetic-contract-risk-and-CUDA'):
            artificial=dict(contract=tests_contract.run(manifest),risks=tests_risks.run(cuda=True,manifest=manifest),
                training_capability=assets.synthetic())
            c.write(c.OUT/'synthetic'/('acceptance-'+clock.session+'.json'),artificial)
            c.require(all(v['passed'] for v in artificial.values()),'all synthetic qualification')
        reader=assets.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row))
        scopes={s['id']:s for s in cfg['scopes']}
        with clock.phase('P0-all-28-material-and-historical-risk-preflight'):
            material=[]
            for i,sid in enumerate(cfg['pilot_ids']):
                atoms,built,states,entries,t=pipeline.prepare_scope(scopes[sid],cfg,reader,manifest)
                material.append(dict(scope_id=sid,level=scopes[sid]['level'],old_reused=len(entries),
                    rules=len(built['risks']),passed=True,seconds=t['prepare_seconds']))
                c.progress('preflight',completed=i+1,total=28,scope_id=sid,old_reused=len(entries),activity_seconds=clock.activity())
                del atoms,built,states,entries
            c.write(c.OUT/'P0-material-preflight.json',material)
        results=[]
        with clock.phase('P2-28-scope-original-risk-pilot'):
            for i,sid in enumerate(cfg['pilot_ids']):
                result=pipeline.run_scope(scopes[sid],cfg,reader,manifest);results.append(result)
                timing.append(result['timing'])
                c.progress('pilot',completed=i+1,total=28,scope_id=sid,**{k:v for k,v in result['timing'].items() if k!='scope_id'},activity_seconds=clock.activity())
        with clock.phase('P2-independent-seal-and-readonly-recovery'):
            before={c.rel(r['complete_path']):c.sha(r['complete_path']) for r in results}
            recovery=[]
            for sid in cfg['pilot_ids']:
                r=pipeline.run_scope(scopes[sid],cfg,reader,manifest,reuse_only=True)
                c.require(r['timing']['new_fits']==0,'recovery cannot train')
                recovery.append(dict(scope_id=sid,passed=True,new_fits=0,seconds=r['timing']['total_seconds']))
            c.require(all(c.sha(c.ROOT/p)==h for p,h in before.items()),'read-only completed scope seals unchanged')
            c.write(c.OUT/'P2-readonly-recovery.json',recovery)
        entries=[e for r in results for e in r['entries']]
        c.require(len(entries)==588 and len({(e['scope_id'],e['arm']) for e in entries})==588,'fixed complete pilot matrix')
        numerical=[e for e in c._events if e.get('numerical') is True]
        c.require(numerical and all(e.get('data_scope')=='legal-training' for e in numerical),'all numerical data reads are closed legal training')
        old=sum(not e['new_scientific_model'] for e in entries);new=588-old
        expected_old=sum(len(cfg['entries'][sid]['refs']) for sid in cfg['pilot_ids'])
        c.require(old==expected_old,'all inherited candidates independently risk-qualified')
        acceptance=dict(passed=True,scopes_completed=28,source_scopes_completed=12,outer_scopes_completed=16,
            logical_models=588,new_scientific_models=new,actual_session_new_fits=sum(t['new_fits'] for t in timing),
            old_reused=old,extra_G_reuse_activated=old==140,
            max_original_gradient=max(e['risk_audit']['max_gradient'] for e in entries),
            max_objective_replay_error=max(e['risk_audit']['objective_replay_error'] for e in entries),
            max_gradient_replay_error=max(e['risk_audit']['gradient_replay_error'] for e in entries),
            max_atomic_CE_replay_error=max(r['atomic_replay_error'] for r in results),
            full_metadata_scopes=len(cfg['scopes']),closed_training_numeric_read_events=len(numerical),
            no_new_generation=True,no_kernel_loaded=True,readonly_recovery_new_fits=0,
            source_query_post_reads=0,source_query_label_reads=0,source_query_pre_reads=0,
            actual_H_post_reads=0,actual_H_label_reads=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
            scientific_contract_unchanged=True,dependencies_changed=False,old_stops_preserved=True)
        full_old=sum(len(e['refs']) for e in cfg['entries'].values());remaining=0.;level_est={}
        for level,n in [('source',108),('outer',44)]:
            times=[r['total_seconds'] for r in timing if r['level']==level]
            rate=max(times);estimate=n*rate*1.25;remaining+=estimate
            level_est[level]=dict(remaining_scopes=n,pilot_max_scope_seconds=rate,conservative_remaining_seconds=estimate)
        forecast=dict(full_authorized=False,total_logical_models=3780,qualified_candidate_total_old=full_old,
            expected_total_new_scientific_models=3780-full_old,pilot_new_scientific_models=new,
            remaining_new_scientific_models=3780-full_old-new,remaining_old_qualification_candidates=full_old-old,
            remaining_scopes=152,levels=level_est,inference_statistics_closeout_reserve_seconds=1200.,
            estimated_remaining_seconds=remaining+1200.,
            conservative_cumulative_seconds=clock.activity()+remaining+1200.,
            proposed_hard_seconds=28800.,proposed_expected_gate_seconds=23040.,
            passes_proposed_expected_gate=clock.activity()+remaining+1200.<23040.,
            note='Both layers must seal all models before either query/H; forecast is not authorization.')
        c.write(c.OUT/'P2-endpoint-registry.json',dict(endpoints=entries))
        summary=dict(status='pilot_complete_full_budget_confirmation_required',passed=True,
            activity_seconds=clock.activity(),pilot_limit_seconds=3600.,**{k:acceptance[k] for k in acceptance if k.endswith('_reads')})
    except BaseException as exc:
        clock.closing=True
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity())
        c.write(c.OUT/'stops'/('stop-'+clock.session+'.json'),error)
        c.progress('stopped',error=str(exc),activity_seconds=clock.activity())
        summary=dict(status='stopped_pilot_incomplete',passed=False,error=error,activity_seconds=clock.activity(),pilot_limit_seconds=3600.)
    finally:
        clock.closing=True
        gpu=monitor.finish()
        try:
            import torch
            gpu.update(allocated_peak_MiB=torch.cuda.max_memory_allocated()/1024**2,reserved_peak_MiB=torch.cuda.max_memory_reserved()/1024**2)
        except Exception:pass
        c.write(c.OUT/'runtime'/('gpu-'+clock.session+'.json'),dict(summary=gpu,samples=monitor.rows))
        summary.update(activity_seconds=clock.activity(),gpu=gpu)
        phases=clock.phases
        c.write(c.OUT/'P0-P2-summary.json',summary);c.write(c.OUT/'P0-P2-acceptance.json',acceptance)
        c.write(c.OUT/'P0-P2-forecast.json',forecast);c.write(c.OUT/'P0-P2-timing.json',dict(scopes=timing,phases=phases))
        try:
            import report
            document=report.build(summary,timing,phases,forecast,acceptance)
            c.progress('report_written',path=str(document),passed=summary['passed'])
        except BaseException as exc:
            document=None;c.write(c.OUT/'stops'/('report-'+clock.session+'.json'),dict(error=str(exc),traceback=traceback.format_exc()))
        c.event(operation='session_closed',passed=summary['passed'],activity_seconds=clock.activity(),full_started=False)
        clock.checkpoint('closed')
        if summary['passed'] and document:
            files=[c.OUT/n for n in ['P0-P2-summary.json','P0-P2-acceptance.json','P0-P2-forecast.json','P0-P2-timing.json','contract.json','inventory.json','P2-endpoint-registry.json','P2-readonly-recovery.json']]
            files += [document,c.OUT/'logs'/(clock.session+'.jsonl')]
            c.seal(c.OUT/'P0-P2-complete.json',files,pilot_scopes=28,logical_models=588,full_authorized=False)
        print(json.dumps(dict(status=summary['status'],activity_seconds=clock.activity(),full_started=False)),flush=True)
    return 0 if summary.get('passed') else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen-pilot',action='store_true');args=parser.parse_args()
    raise SystemExit(execute() if args.frozen_pilot else freeze())
