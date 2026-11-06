"""Authorized H1 full controller with global model/post/label barriers."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
import hashlib
import json
import subprocess
import sys
import time
import traceback
import common as c
import full_runtime as rt

ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)

def logical_registry(cfg,local,off):
    lm={(e['scope_id'],e['arm'],int(e['seed'])):e for e in local}
    om={(e['scope_id'],e['arm']):e for e in off};rows=[]
    for s in cfg['scopes']:
        sid=s['id'];group=str(s['outer'])+'/'+s['target']
        for arm in ARMS:
            for kind in ('LR','LOCAL'):
                k=0 if kind=='LR' else int(cfg['local_choices'][group][arm])
                for seed in SEEDS:
                    e=om[sid,arm] if k==0 else lm[sid,arm,seed]
                    rows.append(dict(scope_id=sid,risk=arm,arm_label=arm+'-'+kind,seed=seed,kappa=k,
                        physical_path=e['path'],physical_sha256=e['sha256'],
                        physical_metadata_path=e['metadata_path'],physical_metadata_sha256=e['metadata_sha256'],
                        physical_complete_path=e['complete_path'],exact_alias=k==0))
    c.require(len(rows)==1440 and len({(r['scope_id'],r['arm_label'],r['seed']) for r in rows})==1440,
        'complete1440 exact frozen logical endpoint identities')
    return rows

def source_freeze():
    rt.register_origin();clock=rt.Clock();c.initialize(clock);clock.guard()
    c.require(not c.fs(rt.FULL/'science-complete.json').exists(),'full science already sealed; no duplicate run')
    names={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in names:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(names)).hexdigest()
    directory=rt.FULL/'source-snapshots'/identity
    for name,h in names.items():
        path=directory/name
        if c.fs(path).exists():c.require(c.sha(path)==h,'existing frozen source bytes')
        else:c.atomic(path,c.fs(c.CODE/name).read_bytes())
    manifest=dict(passed=True,experiment='MFP1-H1-FULL',source_sha256=identity,files=names,
        plan_sha256=c.sha(rt.PLAN),origin=rt.descriptor(rt.FULL/'budget/origin.json'),
        hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only',
        full_round_authorized=True,actual_H_pre_allowed=False,target_U_training_numeric_allowed=False)
    c.immutable(directory/'execution.json',manifest)
    env=dict(os.environ,MFP1_H1_WORKSPACE_ROOT=str(c.ROOT),MFP1_H1_OUTPUT_RELATIVE=c.rel(c.OUT),
        MFP1_H1_DOCUMENT_RELATIVE=c.rel(c.DOC),MFP1_H1_FULL_EXECUTION_PATH=c.rel(directory/'execution.json'),
        MFP1_H1_FULL_EXECUTION_SHA256=c.sha(directory/'execution.json'),PYTHONIOENCODING='utf-8',PYTHONUNBUFFERED='1')
    c.progress('H1_full_source_frozen',source_sha256=identity,activity_seconds=clock.activity())
    result=subprocess.run([sys.executable,'-u',str(directory/'run_full.py'),'--frozen'],cwd=str(c.ROOT),env=env)
    return result.returncode

def _phase_training(cfg,trainer,clock):
    import torch
    import full_training_diagnostics
    local=[];off=[];timings=[];windows=[];diagnostics=[];bases_all=[]
    for index,scope in enumerate(cfg['scopes']):
        c.guard();sid=scope['id'];started=time.perf_counter();begin=time.time()
        loaded,prepare_seconds=trainer.prepare(scope)
        directory=rt.FULL/'scopes'/sid
        c.immutable(directory/'mass-details.json',loaded['mass_details'])
        t=time.perf_counter();oe=[trainer.off(scope,loaded,arm) for arm in ARMS]
        off_seconds=time.perf_counter()-t;off.extend(oe)
        group=str(scope['outer'])+'/'+scope['target'];jobs=[];bases={};basis_seconds=0
        if any(cfg['local_choices'][group][a]!=0 for a in ARMS):
            for seed in SEEDS:
                value,desc,seconds=trainer.basis(scope,loaded,seed)
                bases[seed]=(value,desc);bases_all.append(dict(scope_id=sid,seed=seed,**desc));basis_seconds+=seconds
                for arm in ARMS:
                    k=int(cfg['local_choices'][group][arm])
                    if k==0:continue
                    data=loaded['risks'][arm];features=trainer.local_basis.transform(data['x'],value)
                    jobs.append(dict(arm=arm,seed=seed,kappa=k,data=data,features=features,basis_descriptor=desc,
                        off_entry=next(e for e in oe if e['arm']==arm)))
        t=time.perf_counter();le=trainer.POOL.map(lambda j:trainer.local(scope,j,loaded),jobs) if jobs else []
        torch.cuda.synchronize();fit_wall=time.perf_counter()-t;windows.append((begin,time.time()));local.extend(le)
        diagnostics.append(full_training_diagnostics.summarize(scope,loaded,bases,le))
        timing=dict(scope_id=sid,target=scope['target'],prepare_seconds=prepare_seconds,off_seconds=off_seconds,
            basis_seconds=basis_seconds,fit_wall_seconds=fit_wall,local_count=len(le),off_count=len(oe),
            new_LOCAL=sum(bool(e['new_fit']) for e in le),new_OFF=sum(bool(e['new_fit']) for e in oe),
            pilot_LOCAL_reused=sum(bool(e.get('reused_pilot')) for e in le),
            pilot_OFF_reused=sum(bool(e.get('reused_pilot')) for e in oe),
            optimizer_seconds_sum=sum(e['optimizer_seconds'] for e in le if e['new_fit']),
            total_seconds=time.perf_counter()-started)
        timings.append(timing)
        c.immutable(directory/'endpoint-registry.json',dict(passed=True,local_endpoints=le,OFF_endpoints=oe,timing=timing))
        files=[directory/'endpoint-registry.json',directory/'risk-audit.json',directory/'mass-details.json',
            c.ROOT/diagnostics[-1]['path'],*[c.ROOT/e['complete_path'] for e in le+oe]]
        c.seal(directory/'complete.json',files,scope_id=sid,H_reads=0,all_OFF_basis_NA=not bool(bases))
        c.write(rt.FULL/'progress.json',dict(stage='P3-training',complete_roles=index+1,total_roles=60,
            LOCAL=len(local),OFF=len(off),new_LOCAL=sum(e['new_LOCAL'] for e in timings),
            new_GW_OFF=sum(e['new_OFF'] for e in timings),activity_seconds=clock.activity(),H_reads=0))
        c.progress('H1_full_scope_complete',complete_roles=index+1,total_roles=60,scope_id=sid,
            LOCAL=len(local),OFF=len(off),scope_seconds=timing['total_seconds'],activity_seconds=clock.activity(),H_reads=0)
        del loaded,jobs,bases,le,oe
        if 'value' in locals():del value
        if 'data' in locals():del data
        if 'features' in locals():del features
        trainer.cleanup(sid)
    return dict(local=local,off=off,timings=timings,windows=windows,diagnostics=diagnostics,bases=bases_all)

def execute():
    clock=rt.Clock();c.initialize(clock);clock.guard()
    trainer=None;monitor=None;windows=[];error=None;models=None;summary={};report_path=None;evaluator=None
    state=dict(passed=False,status='running',H_post_reads=0,H_label_reads=0)
    try:
        with clock.phase('full-contract-source-and-reuse-metadata'):
            ep=c.ROOT/os.environ['MFP1_H1_FULL_EXECUTION_PATH'];eh=os.environ['MFP1_H1_FULL_EXECUTION_SHA256']
            execution=c.auth_json(ep,eh,'full H1 frozen execution')
            for name,h in execution['files'].items():c.checked(c.CODE/name,h,'immutable full H1 source')
            execution=dict(execution,path=c.rel(ep),sha256=eh)
            c.require(execution['origin']==rt.descriptor(rt.FULL/'budget/origin.json'),'same full activity origin')
            closed=c.read(c.OUT/'response-closeout/complete.json')
            c.require(closed['files'][c.rel(rt.HANDOFF)]==rt.HANDOFF_SHA,'latest response closure binds inherited handoff')
            c.verify_receipt(c.OUT/'response-closeout/complete.json')
            old=c.verify_receipt(c.OUT/'verified-complete.json')
            pilot=c.read(c.OUT/'P0-P2-complete.json')
            inv_path=c.rel(c.OUT/'inventory.json');base=c.auth_json(c.ROOT/inv_path,pilot['files'][inv_path],'exact closed pilot inventory')
            import full_inventory,full_reuse
            prior=rt.descriptor(c.OUT/'verified-complete.json')
            authority=dict(full_round_authorized=True,actual_H_allowed=False,actual_H_pre_allowed=False,
                source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
                hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only')
            cfg=full_inventory.project(base,prior,authority)
            c.immutable(rt.FULL/'inventory.json',cfg)
            contract=rt.make_contract(cfg,execution)
            reuse=full_reuse.certify(base,prior)
            c.immutable(rt.FULL/'recovery/pilot-reuse-certificate.json',reuse['certificate'])
            c.immutable(rt.FULL/'frozen-selection.json',dict(passed=True,local=cfg['local_choices'],policy=cfg['policy_choices'],
                selection_source=cfg['local_selection'],new_selection=False))
        with clock.phase('full-runtime-and-controller-synthetic-acceptance'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            c.require(torch.cuda.is_available(),'CUDA64 production required')
            import full_training as training,full_evaluation,full_statistics
            evaluator=full_evaluation
            trainer=training
            from monitor import Monitor
            monitor=Monitor();monitor.start()
            runtime=trainer.configure(cfg,contract,execution,reuse)
            evaluation=full_evaluation.configure(cfg,contract,execution)
            synthetic_eval=full_evaluation.engineering()
            synthetic_statistics=full_statistics.engineering()
            c.immutable(rt.FULL/'engineering-complete.json',dict(passed=True,runtime=runtime,evaluation=evaluation,
                evaluation_synthetic=synthetic_eval,statistics_synthetic=synthetic_statistics,
                budget=rt.synthetic(),H_reads=0))
            c.immutable(rt.FULL/'runtime/environment.json',dict(passed=True,python=sys.version,numpy=np.__version__,
                pandas=pd.__version__,pyarrow=pa.__version__,torch=str(torch.__version__),CUDA=torch.version.cuda,
                GPU=torch.cuda.get_device_name(),dtype='cuda.float64',workers=4,streams=4,TF32=False,
                process_id=os.getpid(),parent_process_id=os.getppid()))
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        with clock.phase('P3-all60-outer-models-no-H'):
            models=_phase_training(cfg,trainer,clock);windows=models['windows']
            validation=trainer.validate_registry(cfg,models['local'],models['off'])
            logical=logical_registry(cfg,models['local'],models['off']);models['logical']=logical
            for name,key in [('local','local'),('off','off'),('logical','logical'),('basis','bases')]:
                c.immutable(rt.FULL/'models'/(name+'-registry.json'),dict(passed=True,endpoints=models[key]))
            c.immutable(rt.FULL/'models/validation.json',validation)
            c.immutable(rt.FULL/'timing-training.json',dict(passed=True,rows=models['timings'],activity_seconds=clock.activity()))
            before=[e for e in c._events if e.get('numerical') is True]
            c.require(all(e.get('H_reads',0)==0 and e.get('actual_H_reads',0)==0 for e in before),'global all-model seal before any H')
            c.immutable(rt.FULL/'permissions-training.json',dict(passed=True,H_reads=0,query_pre_reads=0,
                target_U_training_numeric_reads=0,numeric_event_count=len(before),events=before))
            files=[rt.FULL/'models'/(n+'-registry.json') for n in ('local','off','logical','basis')]
            files += [rt.FULL/'models/validation.json',rt.FULL/'timing-training.json',rt.FULL/'permissions-training.json',
                rt.FULL/'contract.json',rt.FULL/'inventory.json',ep]
            files += [rt.FULL/'scopes'/s['id']/'complete.json' for s in cfg['scopes']]
            for e in models['local']+models['off']:
                files.extend([c.ROOT/e['path'],c.ROOT/e['metadata_path'],c.ROOT/e['complete_path']])
                files.extend(c.ROOT/e['coordinate_descriptor'][k] for k in ('path','metadata_path'))
            for d in models['bases']:
                files.extend([c.ROOT/d['path'],c.ROOT/d['metadata_path']])
            c.seal(rt.FULL/'models-complete.json',list(dict.fromkeys(files)),
                logical_endpoints=1440,LOCAL=441,OFF=240,bases=153,H_reads=0,
                contract_sha256=c.sha(rt.FULL/'contract.json'),
                registry_paths={k:c.rel(rt.FULL/'models'/(k+'-registry.json')) for k in ('local','off','logical','basis')})
            # Independent, JSON/opaque-SHA only barrier verification in another
            # interpreter; never call a historical scoring/controller module.
            proof=subprocess.run([sys.executable,str(c.CODE/'verify_full.py'),'--models-only'],
                cwd=str(c.ROOT),env=dict(os.environ),capture_output=True,text=True,encoding='utf8',timeout=120)
            c.require(proof.returncode==0,'independent global-model barrier: '+proof.stdout+proof.stderr)
            c.immutable(rt.FULL/'models-independent-verification.json',json.loads(proof.stdout))
            trainer.close();trainer=None
            c.progress('H1_all_models_sealed',logical=1440,LOCAL=441,OFF=240,activity_seconds=clock.activity(),H_reads=0)
        with clock.phase('P4-H-post-only-inference-global-prediction-seal'):
            barrier=rt.descriptor(rt.FULL/'models-complete.json')
            prediction=full_evaluation.predict(models,barrier=barrier,clock=clock)
            state['H_post_reads']=60
        with clock.phase('P5-sealed-predictions-label-scoring'):
            scored=full_evaluation.score(prediction)
            state['H_label_reads']=60
        with clock.phase('P6-full-seedwise-statistics-independent-replay'):
            summary=full_statistics.run(scored,cfg,clock)
        with clock.phase('full-report-and-science-closeout'):
            gpu=monitor.finish(windows);monitor=None
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
            c.immutable(rt.FULL/'runtime/gpu.json',gpu)
            summary.update(engineering=c.read(rt.FULL/'engineering-complete.json'),gpu=gpu,
                timing=dict(activity_seconds=clock.activity(),inherited_seconds=clock.inherited,
                    training=models['timings'],phases=clock.phases),contract=contract,
                model_counts=dict(roles=60,LOCAL=441,OFF=240,bases=153,logical=1440,predictions=34560,
                    unique_contents=30,unique_visits=480,pilot_LOCAL_reused=39,pilot_OFF_reused=16))
            c.immutable(rt.FULL/'results-summary.json',summary)
            import full_report
            report_path=rt.DOC/'complete-experiment-report.md'
            c.atomic(report_path,full_report.build(summary).encode('utf8'))
            c.write(rt.FULL/'progress.json',dict(stage='science-complete',roles=60,predictions=34560,activity_seconds=clock.activity()))
            c.seal(rt.FULL/'science-complete.json',[rt.FULL/'models-complete.json',
                rt.FULL/'models-independent-verification.json',c.ROOT/prediction['path'],
                c.ROOT/scored['receipt']['path'],c.ROOT/summary['statistics_complete']['path'],
                rt.FULL/'results-summary.json',rt.FULL/'runtime/gpu.json',report_path],
                logical_endpoints=1440,logical_predictions=34560,report=c.rel(report_path),
                actual_H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    except BaseException as exc:
        clock.closing=True;error=dict(passed=False,error_type=type(exc).__name__,message=str(exc),
            traceback=traceback.format_exc(),activity_seconds=clock.activity(),settings_changed=False,
            accepted_endpoints_preserved=True,old_stops_preserved=True,H_post_reads=state['H_post_reads'],
            H_label_reads=state['H_label_reads'],actual_H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        if evaluator is not None:
            access=evaluator.access_snapshot()
            state.update(H_post_reads=access['H_post_payload_reads'],H_label_reads=access['H_label_payload_reads'])
            error.update(H_post_reads=state['H_post_reads'],H_label_reads=state['H_label_reads'],access_snapshot=access)
        c.write(rt.FULL/'stops'/(clock.session+'.json'),error)
        c.progress('H1_full_stopped',message=str(exc),activity_seconds=clock.activity())
    finally:
        clock.closing=True
        if evaluator is not None:
            access=evaluator.access_snapshot()
            state.update(H_post_reads=access['H_post_payload_reads'],H_label_reads=access['H_label_payload_reads'],access_snapshot=access)
        if trainer is not None:
            try:trainer.close()
            except BaseException as exc:
                c.write(rt.FULL/'stops'/('resource-'+clock.session+'.json'),dict(message=str(exc),original_error=error))
                if error is None:error=dict(message=str(exc),phase='resource-closeout')
        if monitor is not None:
            try:c.write(rt.FULL/'runtime/gpu-stopped.json',monitor.finish(windows))
            except BaseException as exc:c.write(rt.FULL/'stops'/('monitor-'+clock.session+'.json'),dict(message=str(exc)))
        c.event(operation='full_final_audit',status='science_complete' if error is None else 'stopped',
            actual_H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        log=c.OUT/'logs'/(clock.session+'.jsonl')
        snapshot=rt.FULL/'audit'/(clock.session+'.jsonl')
        if c.fs(log).exists():c.atomic(snapshot,c.fs(log).read_bytes())
        state.update(passed=error is None,status='science_complete_pending_independent' if error is None else 'stopped',
            error=error,activity_seconds=clock.activity(),session=clock.session,hard_seconds=28800,
            forecast_gate_seconds=23040,forecast_mode='warning_only',actual_H_pre_reads=0,query_pre_reads=0,
            target_U_training_numeric_reads=0,report=c.rel(report_path) if report_path else None)
        c.write(rt.FULL/'final-status.json',state);clock.checkpoint(state['status'])
    if error is None:
        try:
            clock.guard()
            checked=subprocess.run([sys.executable,str(c.CODE/'verify_full.py')],cwd=str(c.ROOT),
                capture_output=True,text=True,encoding='utf8',timeout=min(180,max(1,clock.limit-clock.activity()-30)))
            c.require(checked.returncode==0,'independent complete closeout '+checked.stdout+checked.stderr)
            verification=json.loads(checked.stdout);c.require(verification['passed'],'positive full independent verification')
            c.immutable(rt.FULL/'independent-closeout.json',verification)
            budget=dict(passed=True,charged_activity_seconds=clock.activity()+15,measured_activity_seconds=clock.activity(),
                conservative_closeout_allowance_seconds=15,activity_closed_unix=time.time()+15,
                inherited_activity_seconds=clock.inherited,hard_seconds=28800,forecast_mode='warning_only',
                full_round_authorized=True,waiting_counts_as_activity=False,old_results_and_stops_preserved=True)
            c.immutable(rt.FULL/'budget-handoff-complete.json',budget)
            state.update(status='complete_verified',activity_seconds=budget['charged_activity_seconds'])
            c.write(rt.FULL/'final-status.json',state)
            c.seal(rt.FULL/'verified-complete.json',[rt.FULL/'science-complete.json',rt.FULL/'independent-closeout.json',
                rt.FULL/'budget-handoff-complete.json',rt.FULL/'final-status.json',snapshot],
                report=c.rel(report_path),logical_predictions=34560,actual_H_pre_reads=0,
                query_pre_reads=0,target_U_training_numeric_reads=0)
            c.progress('H1_full_complete_verified',report=c.rel(report_path),activity_seconds=clock.activity())
        except BaseException as exc:
            error=dict(message=str(exc),traceback=traceback.format_exc(),science_preserved=True,new_training=0)
            c.write(rt.FULL/'stops'/('independent-'+clock.session+'.json'),error)
            c.write(rt.FULL/'final-status.json',dict(state,passed=False,status='science_complete_closeout_pending',error=error))
    print(c.data_bytes(state).decode(),flush=True)
    return 0 if error is None else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',action='store_true');args=parser.parse_args()
    raise SystemExit(execute() if args.frozen else source_freeze())
