"""Bounded MPB1 P0/P1 source pilot; full evaluation needs budget confirmation."""
from __future__ import annotations
import os
import sys
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import common as c

def freeze():
    import hashlib,json,subprocess
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    key=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=c.OUT/'source-snapshots'/key[:16]
    for name,h in files.items():
        target=directory/name
        if c.fs(target).exists():c.require(c.sha(target)==h,'source snapshot conflict')
        else:c.atomic(target,c.fs(c.CODE/name).read_bytes())
    manifest=c.OUT/'source-manifests'/(key+'.json')
    c.immutable(manifest,dict(passed=True,files=files,snapshot_directory=c.rel(directory),plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN)))
    env=dict(os.environ,MPB1_WORKSPACE_ROOT=str(c.ROOT),MPB1_MANIFEST=str(manifest),MPB1_MANIFEST_SHA256=c.sha(manifest))
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen'],cwd=str(c.ROOT),env=env).returncode

def execute():
    import time,traceback
    clock=c.Clock();c.initialize(clock);monitor=None;cfg=None;results=[];error=None;gpu={};acceptance=None;forecast=None
    status='stopped';report=None
    if c.fs(c.OUT/'completion.json').exists():
        old=c.read(c.OUT/'completion.json');c.require(not old['passed'],'accepted pilot must not be retrained')
        for path in [c.OUT/'completion.json',c.DOC/'P0-P1-engineering-and-budget-report.md']:
            if c.fs(path).exists():c.atomic(c.OUT/'history'/clock.session/path.name,c.fs(path).read_bytes())
    try:
        with clock.phase('runtime_native_imports'):
            import numpy as np
            import pandas as pd
            import pyarrow
            import torch
            c.require(torch.cuda.is_available(),'CUDA required')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
            monitor=c.Monitor();monitor.start()
        import inventory,inputs,materials,pipeline,readouts,tests_materials,tests_readouts
        with clock.phase('P0_ancestry_contract_and_closed_capabilities'):
            manifest=c.auth_json(os.environ['MPB1_MANIFEST'],os.environ['MPB1_MANIFEST_SHA256'],'executed MPB1 source manifest')
            for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'executed frozen module')
            cfg=inventory.build();cfg.update(execution_source_manifest=c.rel(os.environ['MPB1_MANIFEST']),
                execution_source_manifest_sha256=os.environ['MPB1_MANIFEST_SHA256'])
            if c.fs(c.OUT/'contract.json').exists():
                prior=c.read(c.OUT/'contract.json');ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in cfg.items() if k not in ignored}=={k:v for k,v in prior.items() if k not in ignored},
                    'engineering recovery cannot alter science, permissions or numeric gates')
                if cfg['execution_source_manifest_sha256']!=prior['execution_source_manifest_sha256']:
                    previous=c.auth_json(c.ROOT/prior['execution_source_manifest'],prior['execution_source_manifest_sha256'],'prior source snapshot')
                    c.write(c.OUT/'source-handoffs'/(clock.session+'.json'),dict(passed=True,
                        original_manifest=prior['execution_source_manifest'],execution_manifest=cfg['execution_source_manifest'],
                        execution_manifest_sha256=cfg['execution_source_manifest_sha256'],
                        changed_modules=[n for n in manifest['files'] if previous['files'].get(n)!=manifest['files'][n]],
                        scientific_contract_unchanged=True,old_stops_preserved=True))
                cfg=prior;c.verify_receipt(c.OUT/'contract-seal.json')
            else:
                c.immutable(c.OUT/'contract.json',cfg)
                c.seal(c.OUT/'contract-seal.json',[c.OUT/'contract.json',c.PLAN,os.environ['MPB1_MANIFEST']],full_authorized=False)
            c.write(c.OUT/'P0/old-result-ledger.json',inventory.old_result_ledger())
            c.write(c.OUT/'engineering/numerical-sources.json',readouts.configure(c.ROOT,cfg['source_anchors'],c.guard,c.progress))
            c.write(c.OUT/'engineering/environment.json',dict(python=sys.executable,numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pyarrow.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',streams=4,dependencies_changed=False,generator_changed=False))
            c.progress('MPB1_P0_authenticated',source_tasks=120,pilot_tasks=12,activity_seconds=clock.activity())
        with clock.phase('P1_synthetic_materials_permissions_numeric_lifecycle'):
            c.write(c.OUT/'engineering/closed-inputs.json',inputs.synthetic())
            c.write(c.OUT/'engineering/materials.json',tests_materials.run(cuda=True))
            c.write(c.OUT/'engineering/numerics.json',tests_readouts.run(cuda=True,solve=False))
            c.write(c.OUT/'engineering/lifecycle.json',pipeline.synthetic_lifecycle())
            c.progress('MPB1_synthetic_passed',activity_seconds=clock.activity())
        reader=inputs.TrainingReader(c.ROOT,cfg,c.guard,lambda row:c.event(**row))
        for task in [t for t in cfg['source_tasks'] if t['id'] in cfg['pilot_source_ids']]:
            with clock.phase('P1_legal_training_task',source_task_id=task['id']):
                r=pipeline.run_task(task,cfg,reader);results.append(r)
                c.progress('MPB1_pilot_task_complete',completed=len(results),total=12,activity_seconds=clock.activity(),**r['timing'])
        with clock.phase('P1_independent_seal_and_readonly_reuse'):
            allfiles={};audits=[];reg=[]
            for r in results:
                d=c.verify_receipt(r['complete_path']);allfiles.update(d['files']);reg+=r['entries']
            c.require(len(results)==12 and len(reg)==84 and sum(e['new_scientific_model'] for e in reg)==48,'complete fixed pilot scope')
            # Exercise the actual accepted-task recovery path: no fit, no original writes.
            for task in [t for t in cfg['source_tasks'] if t['id'] in cfg['pilot_source_ids']]:
                r=pipeline.reuse_accepted(task,cfg,reader)
                c.require(r['timing']['new_fits']==0,'read-only accepted task recovery')
                c.write(c.OUT/'reuse-audits'/task['id']/'complete.json',r['reuse_audit'])
            c.require(all(c.sha(c.ROOT/p)==h for p,h in allfiles.items()),'all accepted original files remain unchanged')
            new=[e for e in reg if e['new_scientific_model']];old=[e for e in reg if not e['new_scientific_model']]
            maximum=lambda rows,key:max(e['risk_audit'][key] for e in rows)
            acceptance=dict(passed=True,models=84,scoped_new_models=48,old_models=36,
                new_max_gradient=maximum(new,'max_gradient'),old_max_gradient=maximum(old,'max_gradient'),
                objective_replay_error=maximum(reg,'objective_replay_error'),gradient_replay_error=maximum(reg,'gradient_replay_error'),
                max_lbfgs_updates=max(e['lbfgs_updates'] for e in new),max_function_evaluations=max(e['function_evaluations'] for e in new),
                max_newton_updates=max(e['newton_updates'] for e in new),verified_member_files=len(allfiles),
                accepted_task_recovery_new_fits=0,all_original_members_unchanged=True,query_reads=0)
            c.write(c.OUT/'acceptance.json',acceptance)
            status='P0_P1_passed_awaiting_full_budget_confirmation'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.event(operation='pilot_stop',error=error,activity_seconds=clock.activity())
        c.write(c.OUT/'stops'/(clock.session+'.json'),dict(status='stopped',error=error,activity_seconds=clock.activity(),
            complete_tasks=len(results),old_results_and_stops_preserved=True))
        print(error['traceback'],flush=True)
    finally:
        clock.closing=True
        if monitor:
            gpu=monitor.finish();c.write(c.OUT/'gpu-samples.json',monitor.rows)
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
        c.write(c.OUT/'gpu-summary.json',gpu);c.write(c.OUT/'phase-timing.json',clock.phases)
        rows=[r['timing'] for r in results];c.write(c.OUT/'pilot-task-timing.json',rows)
        if len(rows)==12:
            training_rows=c.read(c.OUT/'pilot-task-timing.json')
            slow=max(r.get('total_seconds',r.get('reuse_verification_seconds',0.)) for r in training_rows)
            forecast=dict(passed=True,pilot_activity_seconds=clock.activity(),cold_slowest_task_seconds=slow,
                remaining_tasks=108,new_remaining_fits=432,old_remaining_audits=324,
                remaining_task_allowance_seconds=108*slow*1.25,unmeasured_lifecycle_statistics_reserve_seconds=900,
                conservative_cumulative_seconds=clock.activity()+108*slow*1.25+900,
                proposed_cumulative_hard_seconds=7200,proposed_conservative_gate_seconds=5760,full_authorized=False)
            c.write(c.OUT/'budget-recommendation.json',forecast)
        summary=dict(status=status,passed=error is None,error=error,tasks_completed=len(results),
            owned_models=len(results)*4,old_reused=len(results)*3,actual_session_fits=sum(r['timing']['new_fits'] for r in results),
            activity_seconds=clock.activity(),pilot_limit_seconds=1800,full_authorized=False,
            source_query_post_reads=0,source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0,
            new_native_reads=0,new_source_parent_bridge_reads=0,gpu=gpu,
            execution_source_manifest=c.rel(os.environ['MPB1_MANIFEST']),execution_source_manifest_sha256=os.environ['MPB1_MANIFEST_SHA256'])
        try:
            import report as report_module
            report=report_module.build(summary,rows,clock.phases,forecast,acceptance)
        except BaseException as exc:
            error=error or dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
            summary.update(status='computed_report_pending' if acceptance else 'stopped',passed=False,error=error)
            c.write(c.OUT/'report-interface-error.json',error)
        c.event(operation='pilot_closeout',status=summary['status'],activity_seconds=clock.activity())
        c.write(c.OUT/'access-log.json',dict(events=c._events,source_query_reads=0,actual_H_reads=0,
            target_U_training_numeric_reads=0,new_native_reads=0,new_source_parent_bridge_reads=0))
        summary.update(activity_seconds=clock.activity(),report=None if report is None else c.rel(report))
        c.write(c.OUT/'completion.json',summary);clock.checkpoint('pilot-final-seal')
        if summary['passed']:
            files=[c.OUT/'contract.json',c.OUT/'contract-seal.json',c.OUT/'completion.json',c.OUT/'acceptance.json',
                c.OUT/'access-log.json',c.OUT/'phase-timing.json',c.OUT/'pilot-task-timing.json',c.OUT/'gpu-summary.json',
                c.OUT/'budget-recommendation.json',c.OUT/'P0/old-result-ledger.json',report,
                os.environ['MPB1_MANIFEST'],c.OUT/'logs'/(clock.session+'.jsonl')]
            files+=list((c.OUT/'engineering').rglob('*.json'))+[r['complete_path'] for r in results]
            files+=list((c.OUT/'reuse-audits').rglob('complete.json'))
            files+=list((c.OUT/'source-handoffs').glob('*.json'))+list((c.OUT/'stops').glob('*.json'))
            c.seal(c.OUT/'P0-P1-complete.json',files,status=summary['status'],models=84,scoped_new_models=48,
                old_reused=36,full_authorized=False,actual_session_fits=summary['actual_session_fits'],query_reads=0,
                activity_seconds=clock.activity())
        # stdout-only: never append to a just-sealed log.
        print(c.data_bytes(dict(stage='MPB1_pilot_finished',**summary)).decode(),flush=True)
    return 0 if summary['passed'] else 2

if __name__=='__main__':
    if '--frozen' in sys.argv:raise SystemExit(execute())
    if '--pilot' in sys.argv:raise SystemExit(freeze())
    raise SystemExit('Use --pilot; full experiment awaits measured-budget confirmation.')
