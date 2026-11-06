"""MUR1 P0-P2 only. No real META or H evaluation entry point."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import hashlib
import json
import subprocess
import sys
import time
import traceback
import common as c

def freeze():
    clock=c.Clock();clock.guard()
    c.require(not c.fs(c.OUT/'P0-P2-complete.json').exists(),'pilot already complete; no repeated training')
    files={p.name:c.sha(p) for p in c.CODE.glob('*.py')};digest=hashlib.sha256(c.data_bytes(files)).hexdigest()
    dest=c.OUT/'source-snapshots'/digest
    for name,h in files.items():
        target=dest/name
        if c.fs(target).exists():c.require(c.sha(target)==h,'immutable source snapshot')
        else:c.atomic(target,(c.CODE/name).read_bytes())
    manifest=dest/'execution.json';c.immutable(manifest,dict(passed=True,snapshot=c.rel(dest),files=files,plan_sha256=c.sha(c.PLAN),arm_manifest_sha256=c.sha(c.MANIFEST),stages=['P0','P1','P2'],hard_seconds=3600,full_authorized=False))
    env=dict(os.environ,MUR1_WORKSPACE_ROOT=str(c.ROOT),MUR1_EXECUTION_PATH=c.rel(manifest),MUR1_EXECUTION_SHA256=c.sha(manifest),PYTHONUNBUFFERED='1')
    return subprocess.call([sys.executable,'-u',str(c.fs(dest/'run.py')),'--frozen-pilot'],cwd=c.ROOT,env=env)

def forecast_build(clock,timing,entries):
    import numpy as np
    def rate(kind):
        rows=[e for e in entries if 'optimizer_seconds' in e and not e.get('exact_historical_alias',False) and ((kind=='source-hard' and e['level']=='source') or (kind=='outer-soft' and e['level']=='outer'))]
        vals=[e['optimizer_seconds'] for e in rows];c.require(vals,'measured rate for '+kind)
        return float(np.median(vals)),max(float(np.quantile(vals,.9)),max(vals))
    sh,shc=rate('source-hard');os_,osc=rate('outer-soft')
    concurrency=4.;costs=[dict(kind='source-hard',remaining=648,typical_unit_seconds=sh/concurrency,conservative_unit_seconds=shc/concurrency),dict(kind='outer-hard',remaining=60,typical_unit_seconds=max(sh,os_)/concurrency,conservative_unit_seconds=max(shc,osc)/concurrency),dict(kind='outer-soft',remaining=288,typical_unit_seconds=os_/concurrency,conservative_unit_seconds=osc/concurrency)]
    prep=[r['prepare_seconds'] for r in timing];typ_prep=float(np.median(prep));slow_prep=max(prep)
    typical=sum(r['remaining']*r['typical_unit_seconds'] for r in costs)+180*typ_prep+600
    conservative=(sum(r['remaining']*r['conservative_unit_seconds'] for r in costs)+180*slow_prep+1200)*1.2
    # Fit_seconds include concurrent wall interference; /4 is the approved four-slot schedule.
    # Cross-check using the actually observed whole-scope wall, not GPU utilization alone.
    conservative=max(conservative,1.2*(108*max(r.get('historical_original_fit_wall_seconds',r['fit_wall_seconds']) for r in timing if r['level']=='source')+60*max(r.get('historical_original_fit_wall_seconds',r['fit_wall_seconds']) for r in timing if r['level']=='outer')+180*slow_prep+1200))
    return dict(passed_engineering=True,full_authorized=False,activity_seconds=clock.activity(),remaining_max_new_lr=996,assume_conditional_engineering_reuse=0,always_reused_pilot_scientific_new_lr=84,costs=costs,typical_remaining_seconds=typical,conservative_remaining_seconds=conservative,conservative_cumulative_seconds=clock.activity()+conservative,proposed_hard_seconds=28800,proposed_gate_seconds=23040,passes_proposed_gate=clock.activity()+conservative<23040,uncertainty_multiplier=1.2,nonfit_reserve_seconds=1200,requires_user_confirmation=True)

def execute():
    clock=c.Clock();c.initialize(clock);monitor=c.Monitor();monitor.start()
    workerstart=time.time();summary={};timing=[];entries=[];results=[];acceptance={};forecast={};report_path=None
    try:
        with clock.phase('runtime-auth-and-import-order'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA required')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            ex=c.auth_json(c.ROOT/os.environ['MUR1_EXECUTION_PATH'],os.environ['MUR1_EXECUTION_SHA256'],'MUR1 frozen execution')
            for name,h in ex['files'].items():c.checked(c.CODE/name,h,'MUR1 executed source')
            c.require(c.sha(c.PLAN)==ex['plan_sha256'] and c.sha(c.MANIFEST)==ex['arm_manifest_sha256'],'scientific plan unchanged')
            c.write(c.OUT/'runtime'/('environment-'+clock.session+'.json'),dict(python=sys.version,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),dependencies_changed=False,original_pilot_budget_start=c.read(c.OUT/'budget/start.json'),worker_start_unix=workerstart))
        import inventory,soft_target_nr2 as soft,tests_permissions,tests_weights,tests_bridge,pipeline,report
        with clock.phase('P0-certified-inventory-and-contract'):
            cfg=inventory.build();c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(experiment='MUR1',stages=['P0','P1','P2'],plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),inventory_sha256=c.sha(c.OUT/'inventory.json'),full_authorized=False,pilot_hard_seconds=3600,source_metadata_bridge_authorized=True,source_query_META_development_authorized=True,source_query_read_in_pilot=False,H_read_in_pilot=False,source_query_pre_allowed=False,actual_H_pre_allowed=False,target_U_training_numeric_allowed=False,concurrency=4,streams=4,new_generation=False)
            c.immutable(c.OUT/'contract.json',contract)
            c.immutable(c.OUT/'executions'/('handoff-'+clock.session+'.json'),dict(execution_path=os.environ['MUR1_EXECUTION_PATH'],execution_sha256=os.environ['MUR1_EXECUTION_SHA256'],contract_sha256=c.sha(c.OUT/'contract.json'),prior_stops=[c.rel(p) for p in (c.OUT/'stops').glob('*.json')]))
            numeric=soft.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
            c.write(c.OUT/'runtime'/('numeric-'+clock.session+'.json'),numeric)
            oldassets=c.load_module('_mur1_certified_rfd_assets',c.ROOT/cfg['historical_assets_code']['path'],cfg['historical_assets_code']['sha256'])
            reader=oldassets.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row));metadata_reader=inventory.NativeMetadataReader(cfg)
        with clock.phase('P1-synthetic-permission-weight-bridge-soft-objective'):
            synthetic=dict(permissions=tests_permissions.run(cfg),metadata_formats=inventory.synthetic_metadata_formats(),weights=tests_weights.run(),bridge=tests_bridge.run(),soft=soft.synthetic())
            c.require(all(v['passed'] for v in synthetic.values()),'all engineering synthetic gates')
            c.write(c.OUT/'synthetic'/('acceptance-'+clock.session+'.json'),synthetic)
        scopes={s['id']:s for s in cfg['scopes']};pilot=cfg['pilot_source_ids']+cfg['pilot_role_ids'];c.require(len(pilot)==24,'12 source and12 outer pilot scopes')
        with clock.phase('P2-fixed-24-scope-CUDA-pilot'):
            for i,sid in enumerate(pilot):
                c.guard();r=pipeline.run_scope(scopes[sid],cfg,reader,metadata_reader);results.append(r);timing.append(r['timing']);entries.extend(r['entries'])
                c.progress('pilot_scope_complete',completed=i+1,total=24,scope_id=sid,new_fits=r['timing']['new_fits'],scope_seconds=r['timing']['total_seconds'],activity_seconds=clock.activity())
        with clock.phase('P2-readonly-recovery-and-independent-original-risk'):
            before={c.rel(r['complete_path']):c.sha(r['complete_path']) for r in results};recovery=[]
            for sid in pilot:
                r=pipeline.run_scope(scopes[sid],cfg,reader,metadata_reader,readonly=True)
                c.require(r['timing']['new_fits']==0,'readonly no retraining')
                recovery.append(dict(scope_id=sid,passed=True,new_fits=0,seconds=r['timing']['total_seconds']))
            c.require(all(c.sha(c.ROOT/p)==h for p,h in before.items()),'all old endpoint seals unchanged after read-only replay')
            c.write(c.OUT/'P2-readonly-recovery.json',recovery)
        with clock.phase('P2-acceptance-forecast-and-seal-preparation'):
            c.require(len(entries)==204 and len({(e['scope_id'],e['arm']) for e in entries})==204,'204 unique fixed pilot endpoints')
            c.require(sum(not e.get('exact_historical_alias',False) for e in entries)==132,'132 qualified owned LR endpoints including compatible prior fits')
            c.require(sum(e.get('exact_historical_alias',False) for e in entries)==72,'72 uniform/reference logical aliases')
            audits=[e['risk_audit'] for e in entries]
            maxgrad=max(a['max_gradient'] for a in audits)
            maxobj=max(a['objective_replay_error'] for a in audits);maxg=max(a['gradient_replay_error'] for a in audits)
            numerical=[e for e in c._events if e.get('numerical') is True]
            c.require(numerical and all(e.get('data_scope')=='legal-training' for e in numerical),'only closed legal-training numerical payloads')
            acceptance=dict(passed=True,metadata_scopes=180,policy_groups=20,pilot_source_scopes=12,pilot_outer_scopes=12,logical_endpoints=204,new_LR_fits=132,actual_session_new_fits=sum(e['new_fit'] for e in entries),reused_compatible_new_endpoints=sum('optimizer_seconds' in e and not e['new_fit'] for e in entries),old_uniform_reference_aliases=72,full_six_class_bridge=True,source_bridge_parents=144,outer_bridge_parents=288,bounded_weights=[.5,1.5],M8_intact=True,original_X_A_T_values_and_masses_unchanged=True,gen_mass='1/30',protect_C_source_to_target='1:2',same_P_G_protect=True,lambda_x=.0025,bias_regularized=False,max_original_gradient=maxgrad,max_objective_replay_error=maxobj,max_gradient_replay_error=maxg,readonly_recovery_new_fits=0,source_query_post_reads=0,source_query_label_reads=0,source_query_pre_reads=0,actual_H_post_reads=0,actual_H_label_reads=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,new_generator_fits=0,old_results_unchanged=True,full_started=False)
            c.require(maxgrad<=1e-5 and maxobj<1e-10 and maxg<1e-10,'original numerical gates unchanged')
            forecast=forecast_build(clock,timing,entries)
            c.write(c.OUT/'P2-endpoint-registry.json',dict(endpoints=entries))
            summary=dict(status='pilot_complete_full_confirmation_required',passed=True,engineering_before_worker_seconds=workerstart-clock.start,activity_seconds=clock.activity(),full_started=False)
    except BaseException as exc:
        clock.closing=True;error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity())
        p=c.OUT/'stops'/('stop-'+clock.session+'.json');c.write(p,error)
        summary=dict(status='stopped_pilot_incomplete',passed=False,error=error,stop_path=c.rel(p),activity_seconds=clock.activity(),full_started=False)
        c.progress('stopped',message=str(exc),activity_seconds=clock.activity())
    finally:
        clock.closing=True;gpu=monitor.finish()
        windows=[(r['fit_start_unix'],r['fit_end_unix']) for r in timing]
        fitrows=[r for r in monitor.rows if 'utilization' in r and any(a<=r['unix']<=b for a,b in windows)]
        gpu.update(fit_samples=len(fitrows),fit_utilization_mean=sum(r['utilization'] for r in fitrows)/max(1,len(fitrows)))
        try:
            import torch
            gpu.update(allocated_peak_MiB=torch.cuda.max_memory_allocated()/1048576,reserved_peak_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        c.write(c.OUT/'runtime'/('gpu-'+clock.session+'.json'),dict(summary=gpu,samples=monitor.rows))
        summary.update(activity_seconds=clock.activity(),gpu=gpu)
        c.write(c.OUT/'P0-P2-summary.json',summary);c.write(c.OUT/'P0-P2-acceptance.json',acceptance);c.write(c.OUT/'P0-P2-forecast.json',forecast);c.write(c.OUT/'P0-P2-timing.json',dict(scopes=timing,phases=clock.phases))
        archive=c.OUT/'attempts'/clock.session
        for name in ['P0-P2-summary.json','P0-P2-acceptance.json','P0-P2-forecast.json','P0-P2-timing.json']:
            c.atomic(archive/name,c.fs(c.OUT/name).read_bytes())
        try:
            import report
            report_path=report.build(summary,timing,clock.phases,acceptance,forecast)
            c.atomic(archive/'report.md',c.fs(report_path).read_bytes())
        except BaseException as exc:
            c.write(c.OUT/'stops'/('report-'+clock.session+'.json'),dict(message=str(exc),traceback=traceback.format_exc()))
        c.event(operation='session_closed',passed=summary.get('passed',False),full_started=False,activity_seconds=clock.activity());clock.checkpoint('closed')
        if summary.get('passed') and report_path:
            files=[c.OUT/n for n in ['inventory.json','contract.json','P0-P2-summary.json','P0-P2-acceptance.json','P0-P2-forecast.json','P0-P2-timing.json','P2-endpoint-registry.json','P2-readonly-recovery.json']]
            files += [report_path,c.OUT/'logs'/(clock.session+'.jsonl'),c.OUT/'executions'/('handoff-'+clock.session+'.json')]+[r['complete_path'] for r in results]
            files += [c.PLAN,c.MANIFEST,c.ROOT/os.environ['MUR1_EXECUTION_PATH'],c.OUT/'synthetic'/('acceptance-'+clock.session+'.json')]
            files += [c.OUT/'runtime'/(kind+'-'+clock.session+'.json') for kind in ['environment','numeric','gpu']]
            c.seal(c.OUT/'P0-P2-complete.json',files,logical_endpoints=204,models_new=132,full_authorized=False,actual_H_reads=0,actual_query_reads=0)
        print(json.dumps(c.clean(summary),ensure_ascii=False),flush=True)
    return 0 if summary.get('passed') and report_path else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen-pilot',action='store_true');args=parser.parse_args()
    raise SystemExit(execute() if args.frozen_pilot else freeze())
