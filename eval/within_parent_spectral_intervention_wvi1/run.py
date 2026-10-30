"""WVI1 authorized pilot-to-full source-only experiment controller."""
from __future__ import annotations
import os
import sys
import time

ORIGIN=float(os.environ.get('WVI1_ACTIVITY_ORIGIN',time.perf_counter()))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')

import common
from common import *


def freeze_and_launch():
    files={p.name:sha(p) for p in sorted(CODE.glob('*.py'))}
    signature=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=OUT/'source-snapshots'/signature[:16]
    for name,digest in files.items():
        target=directory/name
        if fs(target).exists():require(sha(target)==digest,'WVI1 immutable source snapshot')
        else:atomic_bytes(target,fs(CODE/name).read_bytes())
    manifest=OUT/'source-manifests'/(signature+'.json')
    if not fs(manifest).exists():
        write(manifest,dict(passed=True,signature=signature,files=files,snapshot_directory=rel(directory),
             source_directory=rel(CODE),plan=rel(PLAN),plan_sha256=sha(PLAN)))
    env=dict(os.environ,WVI1_ACTIVITY_ORIGIN=str(ORIGIN),WVI1_WORKSPACE_ROOT=str(ROOT),
             WVI1_SOURCE_MANIFEST=str(manifest),WVI1_SOURCE_MANIFEST_SHA256=sha(manifest))
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen'],cwd=str(ROOT),env=env).returncode


def runtime_synthetic():
    namespace=OUT/'engineering/runtime-synthetic'/uuid.uuid4().hex
    child=namespace/'child.json'
    code=('import json,os,sys;from pathlib import Path;p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True);'
          't=p.with_suffix(".tmp");t.write_text(json.dumps({"started":True,"complete":True}),encoding="utf-8");os.replace(t,p)')
    result=subprocess.run([sys.executable,'-c',code,str(child)],capture_output=True,text=True,timeout=10)
    require(result.returncode==0 and read(child)==dict(started=True,complete=True),'WVI1 synthetic process start/exit/readback')
    now=[0.];fake=Clock(0.,namespace/'clock',now=lambda:now[0]);fake.checkpoint('started')
    now[0]=PILOT_LIMIT-RESERVE+1.;rejected=False
    try:fake.guard()
    except BudgetStop:rejected=True
    require(rejected,'WVI1 synthetic budget reserve stop')
    fake.finish('synthetic_stopped_budget')
    require(read(fake.ledger)['activity_seconds']==now[0],'WVI1 exact synthetic budget closeout')
    seal(namespace/'complete.json',[child,fake.ledger],passed=True,synthetic=True)
    require(sealed(namespace/'complete.json')['passed'],'WVI1 synthetic sealed readback')
    return dict(passed=True,child_start_exit_readback=True,reserve_stop=True,closed_budget_readback=True)


def register_pvd_reference(cfg,log,clock):
    base=ROOT/'outputs/parent-view-spectral-dispersion-pvd1/run-01'
    expected='6fdc0d0609877ad7c39a4298028a3435da15a2adae3791a933db3172af0d1eb3'
    require(sha(base/'complete.json')==expected,'WVI1 completed PVD1 anchor')
    done=read(base/'complete.json');report_path=base/'reports-complete.json'
    require(sha(report_path)==done['files'][rel(report_path)],'WVI1 PVD1 aggregate derivative authority')
    reports=read(report_path);path=base/'tables/spectral-parent-view-decomposition.parquet'
    require(rel(path) in reports['files'],'WVI1 PVD1 training matrix derivative registered')
    descriptor=dict(path=rel(path),sha256=reports['files'][rel(path)],
                    authority=rel(report_path),authority_sha256=sha(report_path),capability='training-derived-only')
    cfg['pvd_training_reference']=descriptor
    cfg['inventory'].append(dict(descriptor,numerical=True))
    log(dict(operation='pvd_training_reference_registered',path=descriptor['path'],sha256=descriptor['sha256'],
             numerical=False,accepted=True))
    return descriptor


def execute(clock):
    common.initialize(clock)
    import numpy as np
    import pandas as pd
    import pyarrow
    import torch
    import frozen_inputs
    import designs
    import tests_designs
    import workflow
    import evaluate
    import importlib.util
    spec=importlib.util.spec_from_file_location('wvi1_frozen_statistics',fs(CODE/'statistics.py'))
    stats=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stats)
    import report
    torch.set_num_threads(1)
    require(torch.cuda.is_available(),'WVI1 requires CUDA')
    torch.use_deterministic_algorithms(True)
    torch.cuda.reset_peak_memory_stats()
    log=AccessLog();monitor=Monitor();monitor.start()
    status='stopped';error=None;gpu=None;wf=None;pilot=None;stat_receipt=None;report_path=None
    try:
        with clock.phase('P0_contract_and_permissions'):
            manifest_path=Path(os.environ['WVI1_SOURCE_MANIFEST'])
            require(sha(manifest_path)==os.environ['WVI1_SOURCE_MANIFEST_SHA256'],'WVI1 source handoff SHA')
            manifest=read(manifest_path)
            require(manifest['files']=={p.name:sha(p) for p in sorted(CODE.glob('*.py'))},'WVI1 executed source snapshot membership')
            cfg=frozen_inputs.build_inventory(ROOT,event_callback=log,guard_callback=clock.guard)
            pvd=register_pvd_reference(cfg,log,clock)
            cfg.update(experiment='WVI1',authorized_full=True,plan=rel(PLAN),plan_sha256=sha(PLAN),
                source_manifest=rel(manifest_path),source_manifest_sha256=sha(manifest_path),
                designs=['O','W50','W0','T50'],new_designs=['W50','W0','T50'],
                expected_new_fits=2160,expected_reference_endpoints=1680,expected_models=3840,
                expected_predictions=92160,expected_logical_predictions=103680,
                policy=dict(pilot_seconds=PILOT_LIMIT,hard_seconds=FULL_LIMIT,conservative_gate_seconds=ESTIMATE_GATE,
                    safety_reserve_seconds=RESERVE,gradient_max=1e-5,replay_tolerance=1e-10,
                    t=4.,kappa=1.,lambda_x=.0025,lambda_F=.0025,max_iter=4000,max_eval=20000,
                    lbfgs_updates=1024,newton_updates=32,bootstrap_draws=10000,bootstrap_seed=2026102901,
                    family_coverage=.99,C_cost_overall=.01,C_cost_deployment=.02),
                frozen_primary=[['P-W50-F','P-O-F'],['P-W50-F','P-T50-F'],['P-W50-F','G-W50-F'],
                                ['P-W50-F','P-L'],['P-W50-F','S-F']])
            contract_path=OUT/'contract.json'
            if fs(contract_path).exists():
                original=read(contract_path)
                ignored={'source_manifest','source_manifest_sha256'}
                require({k:v for k,v in original.items() if k not in ignored}==
                        {k:v for k,v in canonical(cfg).items() if k not in ignored},
                        'WVI1 frozen scientific contract must remain identical on engineering recovery')
                old_manifest_path=ROOT/original['source_manifest']
                require(sha(old_manifest_path)==original['source_manifest_sha256'],'WVI1 original source authority retained')
                initial=read(old_manifest_path)
                require(set(initial['files'])==set(manifest['files']),'WVI1 engineering repair cannot change module inventory')
                changes=[name for name in initial['files'] if initial['files'][name]!=manifest['files'][name]]
                require(set(changes)<= {'run.py','tests_designs.py'},
                        'WVI1 source recovery changes only controller handoff or synthetic adapter')
                write(OUT/'engineering'/('execution-handoff-'+clock.session_id+'.json'),dict(
                    passed=True,original_contract_sha256=sha(contract_path),
                    original_source_manifest=original['source_manifest'],original_source_manifest_sha256=original['source_manifest_sha256'],
                    execution_source_manifest=rel(manifest_path),execution_source_manifest_sha256=sha(manifest_path),
                    changed_files=changes,scientific_modules_unchanged=True,model_loss_permissions_and_gates_unchanged=True,
                    cumulative_activity_inherited=clock.base,old_stops_preserved=True,
                    reason='synthetic CUDA reference conversion and explicit recovery source handoff'))
                cfg=original
            else:
                write(contract_path,cfg)
                save_frame(pd.DataFrame(cfg['inventory']),OUT/'input-inventory.parquet')
                write(OUT/'permissions.json',dict(training_numerical_allowlist=cfg['numerical_allowlist'],
                    training_derived_reference=pvd,query_capabilities_registered_but_gated=True,
                    forbidden=['actual-H','query-pre','target-U-training-numeric'],new_generator=False))
                seal(OUT/'contract-seal.json',[contract_path,OUT/'input-inventory.parquet',OUT/'permissions.json',manifest_path],passed=True)
            common.initialize(clock,cfg)
            reader=frozen_inputs.Reader(ROOT,cfg,event_callback=log,guard_callback=clock.guard)
            require(sha(ROOT/pvd['path'])==pvd['sha256'],'WVI1 authenticated PVD1 total/B/W reference')
            pvd_frame=pd.read_parquet(fs(ROOT/pvd['path']))
            require(len(pvd_frame)==1440 and pvd_frame.source_task_id.nunique()==120,'WVI1 complete PVD1 reference')
            log(dict(operation='training_derived_reference_read',path=pvd['path'],sha256=pvd['sha256'],
                     numerical=True,accepted=True,rows=1440))
            wf=workflow.Workflow(cfg,reader,clock,log,pvd_frame)
            log.flush();progress('P0_complete',source_tasks=120,registered_references=1680)
        with clock.phase('P1_engineering_synthetic'):
            write(OUT/'engineering/runtime-closeout.json',runtime_synthetic())
            write(OUT/'engineering/permissions.json',frozen_inputs.permission_synthetic())
            write(OUT/'engineering/inference-schema.json',evaluate.permission_schema_synthetic())
            write(OUT/'engineering/designs.json',tests_designs.run(cuda=True))
            write(OUT/'engineering/statistics.json',stats.synthetic())
            write(OUT/'engineering/environment.json',dict(python=sys.executable,torch=torch.__version__,
                numpy=np.__version__,pandas=pd.__version__,pyarrow=pyarrow.__version__,
                device=torch.cuda.get_device_name(),training_dtype='CUDA float64',streams=4,
                generator_unchanged=True,dependency_versions_unchanged=True))
            progress('P1_synthetic_passed')
        for index,taskid in enumerate(cfg['pilot_source_ids'],1):
            with clock.phase('P1_fixed_source_pilot',source_task_id=taskid,index=index,total=12):
                done=wf.run_task(taskid)
                progress('pilot_task_complete',index=index,total=12,new_fits=done['new_fits'],activity_seconds=clock.activity())
        with clock.phase('P1_engineering_budget_acceptance'):
            require(len(wf.timings)==12,'WVI1 original12 source pilot complete')
            slowest=max(t['scope_seconds'] for t in wf.timings)
            estimate=clock.activity()+108*slowest*1.25+900.
            pilot=dict(passed=estimate<=ESTIMATE_GATE,pilot_tasks=12,new_fits=216,reused_references=168,
                       activity_seconds=clock.activity(),slowest_scope_seconds=slowest,
                       conservative_full_seconds=estimate,conservative_remaining_seconds=estimate-clock.activity(),
                       hard_seconds=FULL_LIMIT,gate_seconds=ESTIMATE_GATE,scientific_outcome_gate=False,
                       completed_timing=wf.timings)
            write(OUT/'engineering/pilot-acceptance.json',pilot)
            require(pilot['passed'],'WVI1 conservative full estimate exceeds authorized 2.4 hour gate')
            progress('pilot_passed',activity_seconds=clock.activity(),conservative_full_seconds=estimate)
        clock.enter_full()
        remaining=[t['id'] for t in cfg['tasks'] if t['id'] not in set(cfg['pilot_source_ids'])]
        for index,taskid in enumerate(remaining,1):
            if index%10==1:
                estimate=clock.activity()+(109-index)*max(t['scope_seconds'] for t in wf.timings)*1.25+900.
                write(OUT/'forecast-latest.json',dict(passed=estimate<=ESTIMATE_GATE,activity_seconds=clock.activity(),
                     conservative_full_seconds=estimate,remaining_tasks=109-index,gate_seconds=ESTIMATE_GATE))
                require(estimate<=ESTIMATE_GATE,'WVI1 updated conservative forecast exceeds frozen gate')
            with clock.phase('P2_remaining_source_training',source_task_id=taskid,index=index,total=108):
                wf.run_task(taskid)
                progress('full_source_task_complete',index=index,total=108,activity_seconds=clock.activity())
        with clock.phase('P2_global_model_barrier'):
            wf.models_barrier();progress('models_globally_sealed',models=3840,new_fits=2160)
        with clock.phase('P3_post_only_predictions'):
            predictions=wf.predict();progress('predictions_globally_sealed',rows=len(predictions),labels_read=False)
        with clock.phase('P4_postseal_scoring'):
            scored=wf.score(predictions)
            stat_receipt=stats.run(ROOT,OUT,cfg,scored,guard=clock.guard)
            progress('statistics_complete',rows=len(scored),five_primary_comparisons=True)
        with clock.phase('P4_report_and_closeout'):
            gpu=monitor.finish()
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,
                       torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
            write(OUT/'engineering/GPU.json',dict(gpu,records=monitor.samples))
            geometry=pd.read_parquet(fs(OUT/'training-diagnostics/geometry.parquet'))
            training_stats=dict(design_rows=len(geometry),new_fits=2160,reused_references=1680,
                source_tasks=120,fit_seconds=sum(t['fit_seconds'] for t in wf.timings),
                design_seconds=sum(t['design_build_seconds'] for t in wf.timings),
                reference_replay_seconds=sum(t['reference_replay_seconds'] for t in wf.timings),
                design_diagnostics=rel(OUT/'training-diagnostics/geometry.parquet'),
                frozen_projection=rel(OUT/'training-diagnostics/old-F-projection.parquet'))
            write(OUT/'training-diagnostics/summary.json',training_stats)
            budget=dict(activity_seconds=clock.activity(),hard_seconds=FULL_LIMIT,gate_seconds=ESTIMATE_GATE,
                        pilot_limit_seconds=PILOT_LIMIT)
            report_path=report.generate(ROOT,OUT,DOC,cfg,stat_receipt,pilot,budget,gpu,training_stats)
            log.flush()
            delivery=sorted(p for directory in (DOC,OUT/'statistics',OUT/'training-diagnostics',OUT/'engineering')
                            for p in fs(directory).rglob('*') if p.is_file())
            seal(OUT/'reports-complete.json',delivery,passed=True,report=rel(report_path),file_count=len(delivery))
        status='complete'
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(OUT/'stops'/(str(time.time_ns())+'.json'),dict(status='stopped',**error,
              activity_seconds=clock.activity(),completed_tasks=len(wf.timings) if wf else 0))
        progress('stopped',**error)
    finally:
        if gpu is None:
            gpu=monitor.finish();write(OUT/'engineering/GPU.json',dict(gpu,records=monitor.samples))
        log.flush();final=clock.finish(status)
        state=dict(status=status,passed=status=='complete',activity_seconds=final['activity_seconds'],
            hard_seconds=FULL_LIMIT,gate_seconds=ESTIMATE_GATE,pilot_limit_seconds=PILOT_LIMIT,
            completed_tasks=len(wf.timings) if wf else 0,expected_source_tasks=120,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            old_results_preserved=True,generator_unchanged=True,error=error,
            budget_snapshot=final['snapshot'],source_manifest=os.environ['WVI1_SOURCE_MANIFEST'])
        if status=='complete':
            state.update(new_fits=2160,reused_old=1680,models=3840,prediction_rows=92160,
                         report=rel(report_path),query_contents=18,query_visits=288)
            seal(OUT/'complete.json',[OUT/p for p in ('contract-seal.json','models-complete.json',
                 'predictions-complete.json','statistics/complete.json','reports-complete.json',
                 'access-log.json','budget/ledger.json')],**state)
            state['receipt_sha256']=sha(OUT/'complete.json')
        write(OUT/'completion.json',state);progress('finished',**state)
    return 0 if status=='complete' else 1


if __name__=='__main__':
    if '--frozen' not in sys.argv:raise SystemExit(freeze_and_launch())
    clock=Clock(ORIGIN)
    try:code=execute(clock)
    except BaseException as exc:
        import traceback
        write(OUT/'stops'/(str(time.time_ns())+'.json'),dict(status='stopped_startup',message=str(exc),
             type=type(exc).__name__,traceback=traceback.format_exc(),activity_seconds=clock.activity()))
        clock.finish('stopped_startup')
        raise
    raise SystemExit(code)
