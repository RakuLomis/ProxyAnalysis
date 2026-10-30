"""Freeze source, execute P0/P1 only, and stop for the full-budget decision."""
from __future__ import annotations
import os
import sys
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import common as c

def freeze():
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    import hashlib,json,subprocess
    digest=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=c.OUT/'source-snapshots'/digest[:16]
    for name,h in files.items():
        target=directory/name
        if c.fs(target).exists():c.require(c.sha(target)==h,'source snapshot conflict')
        else:c.atomic(target,c.fs(c.CODE/name).read_bytes())
    manifest=c.OUT/'source-manifests'/(digest+'.json')
    c.immutable(manifest,dict(passed=True,files=files,snapshot_directory=c.rel(directory),plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN)))
    env=dict(os.environ,SPB1_WORKSPACE_ROOT=str(c.ROOT),SPB1_MANIFEST=str(manifest),SPB1_MANIFEST_SHA256=c.sha(manifest))
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen-pilot'],cwd=str(c.ROOT),env=env).returncode

def execute():
    import time,traceback
    clock=c.Clock();c.initialize(clock);monitor=None;status='stopped';error=None;results=[];cfg=None;gpu={}
    if c.fs(c.OUT/'completion.json').exists():
        prior=c.read(c.OUT/'completion.json')
        c.require(not prior['passed'],'accepted pilot is immutable; no repeat training')
        archive=c.OUT/'history'/clock.session
        for path in [c.OUT/'completion.json',c.DOC/'P0-P1-engineering-and-budget-report.md']:
            if c.fs(path).exists():c.atomic(archive/path.name,c.fs(path).read_bytes())
    try:
        with clock.phase('runtime_native_imports'):
            import numpy as np
            import pandas as pd
            import pyarrow
            import torch
            c.require(torch.cuda.is_available(),'CUDA required')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
            monitor=c.Monitor();monitor.start()
        import inventory,pipeline,readouts,tests_identity,tests_materials,tests_readouts
        with clock.phase('P0_source_and_contract_authentication'):
            manifest=c.auth_json(os.environ['SPB1_MANIFEST'],os.environ['SPB1_MANIFEST_SHA256'],'executed source manifest')
            for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'executed source snapshot')
            cfg=inventory.build();cfg['execution_source_manifest']=c.rel(os.environ['SPB1_MANIFEST']);cfg['execution_source_manifest_sha256']=os.environ['SPB1_MANIFEST_SHA256']
            if c.fs(c.OUT/'contract.json').exists():
                original=c.read(c.OUT/'contract.json');ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in cfg.items() if k not in ignored}=={k:v for k,v in original.items() if k not in ignored},
                    'engineering recovery cannot alter scientific contract')
                if cfg['execution_source_manifest_sha256']!=original['execution_source_manifest_sha256']:
                    previous=c.auth_json(c.ROOT/original['execution_source_manifest'],original['execution_source_manifest_sha256'],'prior source snapshot authority')
                    c.write(c.OUT/'source-handoffs'/(clock.session+'.json'),dict(passed=True,
                        original_manifest=original['execution_source_manifest'],execution_manifest=cfg['execution_source_manifest'],
                        execution_manifest_sha256=cfg['execution_source_manifest_sha256'],
                        changed_modules=[n for n in manifest['files'] if manifest['files'][n]!=previous['files'].get(n)],
                        scientific_contract_unchanged=True,old_stops_preserved=True,
                        reason='explicit CUDA index broadcast and startup handoff; no real task executed in initial stop'))
                cfg=original
                c.verify_receipt(c.OUT/'contract-seal.json')
            else:
                c.immutable(c.OUT/'contract.json',cfg)
                c.seal(c.OUT/'contract-seal.json',[c.OUT/'contract.json',c.PLAN,os.environ['SPB1_MANIFEST']],stage='P0',full_authorized=False)
            backend=readouts.configure(c.ROOT,cfg['source_anchors'],c.guard,c.progress)
            c.write(c.OUT/'engineering/numerical-sources.json',backend)
            c.write(c.OUT/'engineering/environment.json',dict(python=sys.executable,numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pyarrow.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',streams=4,dependencies_changed=False))
            c.progress('P0_authenticated',tasks=120,pilot_tasks=12,activity_seconds=clock.activity())
        with clock.phase('P1_synthetic_engineering'):
            c.write(c.OUT/'engineering/identity-synthetic.json',tests_identity.run())
            c.write(c.OUT/'engineering/material-synthetic.json',tests_materials.run(cuda=True))
            c.write(c.OUT/'engineering/readout-synthetic.json',tests_readouts.run(cuda=True,solve=False))
            c.write(c.OUT/'engineering/lifecycle-synthetic.json',pipeline.synthetic_lifecycle())
            c.progress('P1_synthetic_passed',activity_seconds=clock.activity())
        reader=inventory.TrainingReader(cfg)
        for task in [t for t in cfg['source_tasks'] if t['id'] in cfg['pilot_source_ids']]:
            with clock.phase('P1_training_only_task',source_task_id=task['id']):
                result=pipeline.run_task(task,cfg,reader);results.append(result)
                c.progress('P1_task_complete',completed=len(results),total=12,activity_seconds=clock.activity(),**result['timing'])
        with clock.phase('P1_independent_completion_verification'):
            for result in results:c.verify_receipt(result['complete_path'])
            c.require(len(results)==12 and sum(r['timing']['new_fits'] for r in results)==48,'48 new pilot LR endpoints')
            c.require(sum(r['timing']['old_reused'] for r in results)==48,'48 old pilot original-risk audits')
            status='P0_P1_passed_awaiting_full_budget_confirmation'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.event(operation='stop',error=error)
        c.write(c.OUT/'stops'/(clock.session+'.json'),dict(status='stopped',error=error,activity_seconds=clock.activity(),
            old_results_preserved=True,new_training_completed=len(results)*4))
        print(error['traceback'],flush=True)
    finally:
        clock.closing=True
        if monitor:
            gpu=monitor.finish();c.write(c.OUT/'gpu-samples.json',monitor.rows)
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
        c.write(c.OUT/'gpu-summary.json',gpu)
        c.write(c.OUT/'phase-timing.json',clock.phases)
        rows=[r['timing'] for r in results];c.write(c.OUT/'pilot-task-timing.json',rows)
        forecast=None
        if rows:
            slow=max(r['total_seconds'] for r in rows);remaining=120-len(rows)
            forecast=dict(observed_tasks=len(rows),cold_slowest_task_seconds=slow,remaining_tasks=remaining,
                pilot_activity_seconds=clock.activity(),remaining_task_allowance_seconds=remaining*slow*1.25,
                lifecycle_and_new_statistics_reserve_seconds=900,conservative_cumulative_seconds=clock.activity()+remaining*slow*1.25+900,
                proposed_hard_seconds=7200,proposed_gate_seconds=5760,full_authorized=False,
                unmeasured_full_statistics_cost='reserved; not claimed as measured',new_remaining_fits=remaining*4)
            c.write(c.OUT/'budget-recommendation.json',forecast)
        c.write(c.OUT/'access-log.json',dict(events=c._events,actual_H_reads=0,query_post_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0))
        # Completion records and report use the same final accepted endpoint scope.
        from report import build_report
        summary=dict(status=status,passed=error is None,error=error,source_tasks_completed=len(results),
            new_fits=sum(r['timing']['new_fits'] for r in results),old_reused=sum(r['timing']['old_reused'] for r in results),
            activity_seconds=clock.activity(),pilot_limit_seconds=1800,full_authorized=False,
            actual_H_reads=0,source_query_pre_reads=0,query_post_reads=0,target_U_training_numeric_reads=0,gpu=gpu,
            execution_source_manifest=c.rel(os.environ['SPB1_MANIFEST']),execution_source_manifest_sha256=os.environ['SPB1_MANIFEST_SHA256'])
        report=build_report(summary,rows,clock.phases,forecast)
        c.write(c.OUT/'completion.json',dict(summary,report=c.rel(report)))
        if error is None:
            files=[c.OUT/'contract-seal.json',c.OUT/'contract.json',c.OUT/'completion.json',c.OUT/'phase-timing.json',
                c.OUT/'access-log.json',c.OUT/'gpu-summary.json',c.OUT/'budget-recommendation.json',report]
            files += sorted((c.OUT/'engineering').glob('*.json'))
            files += [r['complete_path'] for r in results]
            c.seal(c.OUT/'P0-P1-complete.json',files,status=status,new_fits=48,old_reused=48,models=96,query_reads=0)
        clock.checkpoint('finished')
        c.progress('SPB1_pilot_finished',**summary)
    return 0 if error is None else 2

if __name__=='__main__':
    if '--frozen-pilot' in sys.argv:raise SystemExit(execute())
    if '--pilot' in sys.argv:raise SystemExit(freeze())
    raise SystemExit('Use --pilot; complete source experiment requires its separate budget confirmation.')
