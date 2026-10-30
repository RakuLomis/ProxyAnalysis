"""Authorized MPB1 full-source execution, immutable pilot reuse and closeout."""
from __future__ import annotations
import os
import sys
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import common as c
from full_runtime import FULL,FullClock,HARD,GATE,forecast

RECOVERY=c.ROOT/'plan/MPB1-full-source-recovery-contract-20261029.md'
PILOT_SHA='739048b99f69c1353980e6cf24413dc33b05430f94b899b134654a278c4238d3'

def freeze():
    import hashlib,json,subprocess
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    digest=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=FULL/'source-snapshots'/digest[:16]
    for name,h in files.items():
        path=directory/name
        if c.fs(path).exists():c.require(c.sha(path)==h,'immutable complete source snapshot')
        else:c.atomic(path,c.fs(c.CODE/name).read_bytes())
    manifest=FULL/'source-manifests'/(digest+'.json')
    c.immutable(manifest,dict(passed=True,files=files,snapshot_directory=c.rel(directory),
        recovery=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN)))
    env=dict(os.environ,MPB1_WORKSPACE_ROOT=str(c.ROOT),MPB1_FULL_MANIFEST=str(manifest),MPB1_FULL_MANIFEST_SHA256=c.sha(manifest))
    return subprocess.run([sys.executable,str(directory/'run_full.py'),'--frozen'],cwd=str(c.ROOT),env=env).returncode

def execute():
    import importlib.util,time,traceback
    clock=FullClock();c.initialize(clock)
    status='stopped';error=None;monitor=None;results=[];geometry=[];moments=[];entries=[]
    predictions=None;scored=None;stats=None;cfg=None;report=None;gpu={};report_error=None
    session_new_fits=0
    try:
        with clock.phase('full_runtime_native_imports'):
            import numpy as np
            import pandas as pd
            import pyarrow
            import torch
            c.require(torch.cuda.is_available(),'full experiment requires CUDA')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
            monitor=c.Monitor();monitor.start()
        import inputs,pipeline,readouts,full_inputs,full_workflow,full_report
        spec=importlib.util.spec_from_file_location('_mpb1_full_statistics',c.fs(c.CODE/'statistics.py'))
        statistics=importlib.util.module_from_spec(spec);spec.loader.exec_module(statistics)
        with clock.phase('full_contract_and_prior_certification'):
            pilot=c.verify_receipt(c.OUT/'P0-P1-complete.json',PILOT_SHA)
            c.require(pilot['models']==84 and pilot['actual_session_fits']==48,'accepted pilot 48 scientific models/36 old references')
            resource=c.read(c.OUT/'contract.json');c.verify_receipt(c.OUT/'contract-seal.json')
            manifest=c.auth_json(os.environ['MPB1_FULL_MANIFEST'],os.environ['MPB1_FULL_MANIFEST_SHA256'],'full executed source manifest')
            for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'full executed source snapshot')
            pilot_manifest=c.auth_json(c.ROOT/resource['execution_source_manifest'],resource['execution_source_manifest_sha256'],
                'accepted pilot scientific source manifest')
            for name in ('materials.py','inputs.py','readouts.py','pipeline.py'):
                c.require(manifest['files'][name]==pilot_manifest['files'][name],
                    'full execution must preserve accepted pilot mathematics and training capabilities: '+name)
            cfg=dict(resource,experiment='MPB1-full-source',version='MPB1-full-source-v1',workspace_root=str(c.ROOT),
                full_authorized=True,authorized_stages=['P2','P3','P4'],source_query_post_allowed='after-own-global-model-gate',
                source_query_pre_allowed=False,actual_H_allowed=False,target_U_training_numeric_allowed=False,
                expected_models=840,expected_predictions=20160,expected_scoped_new_models=480,
                expected_old_reference_models=360,full_stage_new_fit_upper_bound=432,
                hard_seconds=HARD,gate_seconds=GATE,inherited_activity_seconds=clock.base,
                full_contract_path=c.rel(FULL/'contract.json'),resource_contract=c.rel(c.OUT/'contract.json'),
                resource_contract_sha256=c.sha(c.OUT/'contract.json'),accepted_pilot=c.rel(c.OUT/'P0-P1-complete.json'),
                accepted_pilot_sha256=PILOT_SHA,recovery=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),
                execution_source_manifest=c.rel(os.environ['MPB1_FULL_MANIFEST']),
                execution_source_manifest_sha256=os.environ['MPB1_FULL_MANIFEST_SHA256'])
            if c.fs(FULL/'contract.json').exists():
                previous=c.read(FULL/'contract.json');ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in previous.items() if k not in ignored}=={k:v for k,v in cfg.items() if k not in ignored},
                    'full recovery cannot change science or budget')
                if previous['execution_source_manifest_sha256']!=cfg['execution_source_manifest_sha256']:
                    old=c.auth_json(c.ROOT/previous['execution_source_manifest'],previous['execution_source_manifest_sha256'],'prior executed source')
                    changed=[n for n in manifest['files'] if old['files'].get(n)!=manifest['files'][n]]
                    c.require(not set(changed)&{'materials.py','inputs.py','readouts.py'},'scientific source changed')
                    c.write(FULL/'source-handoffs'/(clock.session+'.json'),dict(passed=True,original=previous['execution_source_manifest'],
                        current=cfg['execution_source_manifest'],changed_modules=changed,scientific_contract_unchanged=True))
                cfg=previous;c.verify_receipt(FULL/'contract-seal.json')
            else:
                c.immutable(FULL/'contract.json',cfg)
                c.seal(FULL/'contract-seal.json',[FULL/'contract.json',c.OUT/'contract-seal.json',
                    c.OUT/'P0-P1-complete.json',RECOVERY,os.environ['MPB1_FULL_MANIFEST'],FULL/'budget/start.json'],
                    full_authorized=True,hard_seconds=HARD,gate_seconds=GATE)
            readouts.configure(c.ROOT,resource['source_anchors'],c.guard,c.progress)
            reader=inputs.TrainingReader(c.ROOT,resource,c.guard,lambda row:c.event(**row))
            query=full_inputs.FullReader(c.ROOT,cfg,lambda row:c.event(**row),c.guard)
            c.write(FULL/'environment.json',dict(python=sys.executable,numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pyarrow.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',streams=4,dependencies_changed=False))
            c.progress('MPB1_full_contract_frozen',inherited_seconds=clock.base,activity_seconds=clock.activity(),hard_seconds=HARD,gate_seconds=GATE)
        with clock.phase('full_synthetic_permissions_inference_statistics'):
            c.write(FULL/'engineering/input-gates.json',full_inputs.synthetic())
            c.write(FULL/'engineering/post-inference.json',full_workflow.synthetic())
            c.write(FULL/'engineering/statistics.json',statistics.synthetic())
            c.progress('MPB1_full_synthetic_passed',activity_seconds=clock.activity())
        tasks=cfg['source_tasks'];previous=[t for t in tasks if c.fs(c.OUT/'tasks'/t['id']/'complete.json').exists()]
        pending=[t for t in tasks if t['id'] not in {p['id'] for p in previous}]
        c.require(set(resource['pilot_source_ids'])<={t['id'] for t in previous},'twelve pilot tasks must remain accepted')
        slow=max(r['total_seconds'] for r in c.read(c.OUT/'pilot-task-timing.json'))
        forecast(clock,len(pending),slow)
        for index,task in enumerate(previous,1):
            with clock.phase('full_readonly_accepted_task_reuse',source_task_id=task['id']):
                r=pipeline.run_task(task,resource,reader);results.append(r)
                c.require(r['timing']['new_fits']==0,'accepted task reuse must not fit')
                c.write(FULL/'reuse-audits'/task['id']/'complete.json',r['reuse_audit'])
                geometry.append(r['audit'])
                moments+=full_workflow.training_diagnostics(task,reader)
                if index==1 or index%12==0:c.progress('MPB1_full_prior_reuse',completed=index,total=len(previous),activity_seconds=clock.activity())
        for index,task in enumerate(pending,1):
            if index==1 or index%10==0:forecast(clock,len(pending)-index+1,slow)
            with clock.phase('full_remaining_source_task',source_task_id=task['id']):
                r=pipeline.run_task(task,resource,reader);results.append(r);session_new_fits+=r['timing']['new_fits']
                slow=max(slow,r['timing']['total_seconds'])
                geometry.append(r['audit'])
                moments+=full_workflow.training_diagnostics(task,reader)
                if index==1 or index%5==0:c.progress('MPB1_full_training',completed_tasks=len(results),total=120,
                    additional_fits=session_new_fits,activity_seconds=clock.activity(),**r['timing'])
        with clock.phase('full_global_model_seal'):
            c.require(len(results)==120,'all source tasks completed')
            entries=full_workflow.model_barrier(cfg,results)
            c.write(FULL/'material-audits.json',geometry);full_workflow.frame_save(FULL/'training-block-moments.parquet',pd.DataFrame(moments))
            # CSV is an inspection derivative; both bind to the same CUDA-computed moments.
            c.atomic(FULL/'training-block-moments.csv',pd.DataFrame(moments).to_csv(index=False).encode('utf-8-sig'))
            c.progress('MPB1_all_models_sealed',models=840,scoped_new_models=480,additional_fits=session_new_fits,activity_seconds=clock.activity())
        with clock.phase('full_all_post_predictions'):
            predictions=full_workflow.predict(cfg,entries,reader,query)
            c.progress('MPB1_all_predictions_sealed',rows=len(predictions),labels_read=False,activity_seconds=clock.activity())
        with clock.phase('full_labels_and_statistics'):
            scored=full_workflow.score(cfg,predictions,query)
            stats=statistics.run(scored,cfg,FULL/'statistics',guard=c.guard)
            c.verify_receipt(FULL/'statistics/complete.json')
        status='complete'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.event(operation='full_stop',error=error,completed_tasks=len(results),activity_seconds=clock.activity())
        c.write(FULL/'stops'/(clock.session+'.json'),dict(status='stopped',error=error,completed_tasks=len(results),
            session_new_fits=session_new_fits,activity_seconds=clock.activity(),old_stops_preserved=True))
        print(error['traceback'],flush=True)
    finally:
        clock.closing=True
        if monitor:
            gpu=monitor.finish();c.write(FULL/'gpu-samples.json',monitor.rows)
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
        c.write(FULL/'gpu-summary.json',gpu);c.write(FULL/'phase-timing.json',clock.phases)
        timings=[r['timing'] for r in results];c.write(FULL/'task-timing.json',timings)
        summary=dict(status=status,passed=error is None,error=error,source_tasks_completed=len(results),models=len(entries),
            scoped_new_models=len(results)*4,old_reference_models=len(results)*3,new_fits=session_new_fits,
            full_stage_actual_new_fits=session_new_fits,accepted_pilot_owned_models=48,
            predictions=0 if predictions is None else len(predictions),activity_seconds=clock.activity(),
            inherited_activity_seconds=clock.base,hard_seconds=HARD,gate_seconds=GATE,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            source_query_post_reads=sum(e['operation']=='source_query_post' for e in c._events),
            source_query_label_reads=sum(e['operation']=='source_query_label' for e in c._events),
            execution_source_manifest=c.rel(os.environ['MPB1_FULL_MANIFEST']),execution_source_manifest_sha256=os.environ['MPB1_FULL_MANIFEST_SHA256'])
        try:
            import full_report
            stoprows=[dict(path=c.rel(p),**c.read(p)) for folder in [c.OUT/'stops',FULL/'stops'] for p in folder.glob('*.json')]
            slot_rows=[];norm_rows=[]
            for result in results:
                records=c.read(result['complete_path'].parent/'training-slots.json')
                for item in records:
                    slot_rows.extend(dict(source_task_id=item['task_id'],arm=item['arm'],**row) for row in item['slots'])
                    norm_rows.append(dict(source_task_id=item['task_id'],arm=item['arm'],**item['weight_squared_norms']))
            c.write(FULL/'training-slot-risks.json',slot_rows);c.write(FULL/'training-weight-norms.json',norm_rows)
            report_materials=dict(material_audits=geometry,slot_risks=slot_rows,weight_norms=norm_rows)
            report=full_report.build(summary,cfg or {},stats or {},timings,report_materials,gpu,stoprows)
        except BaseException as exc:
            report_error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
            c.write(FULL/'report-interface-error.json',report_error)
            if error is None:status='computed_report_pending';summary.update(status=status,passed=False,report_interface_error=report_error)
        c.event(operation='full_closeout',status=status,activity_seconds=clock.activity())
        c.write(FULL/'access-log.json',dict(events=c._events,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0))
        summary.update(activity_seconds=clock.activity(),report=None if report is None else c.rel(report))
        c.write(FULL/'completion.json',summary);clock.checkpoint('final-seal')
        if error is None and report_error is None:
            files=[FULL/'contract-seal.json',FULL/'models-complete.json',FULL/'predictions-complete.json',FULL/'scoring/complete.json',
                FULL/'statistics/complete.json',FULL/'completion.json',FULL/'access-log.json',FULL/'phase-timing.json',
                FULL/'task-timing.json',FULL/'gpu-summary.json',FULL/'material-audits.json',FULL/'training-block-moments.parquet',
                FULL/'training-block-moments.csv',FULL/'training-slot-risks.json',FULL/'training-weight-norms.json',report,c.ROOT/os.environ['MPB1_FULL_MANIFEST'],c.OUT/'logs'/(clock.session+'.jsonl')]
            c.seal(FULL/'complete.json',files,status='complete',models=840,source_tasks=120,predictions=20160,
                scoped_new_models=480,old_reference_models=360,actual_new_full_fits=session_new_fits,
                activity_seconds=clock.activity(),hard_seconds=HARD,gate_seconds=GATE,
                source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0)
        # The event log is sealed above. Completion notification is stdout only.
        print(c.data_bytes(dict(stage='MPB1_full_finished',**summary)).decode(),flush=True)
    return 0 if error is None and report_error is None else 2

if __name__=='__main__':
    if '--frozen' in sys.argv:raise SystemExit(execute())
    raise SystemExit(freeze())
