"""Authorized OSC1 full-source recovery, training, prediction, stats, closeout."""
from __future__ import annotations
import os
import sys
import time

ORIGIN=float(os.environ.get('OSC1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import common
from common import *
from full_runtime import FULL,HARD,GATE,FullClock,FullLog

RECOVERY=ROOT/'plan/OSC1-full-source-recovery-contract-20261029.md'


def freeze_and_launch():
    files={p.name:sha(p) for p in sorted(CODE.glob('*.py'))}
    signature=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=FULL/'source-snapshots'/signature[:16]
    for name,digest in files.items():
        target=directory/name
        if fs(target).exists():require(sha(target)==digest,'OSC1 full immutable source snapshot')
        else:atomic_bytes(target,fs(CODE/name).read_bytes())
    manifest=FULL/'source-manifests'/(signature+'.json')
    if not fs(manifest).exists():
        write(manifest,dict(passed=True,signature=signature,files=files,snapshot_directory=rel(directory),
            recovery=rel(RECOVERY),recovery_sha256=sha(RECOVERY),plan=rel(PLAN),plan_sha256=sha(PLAN)))
    env=dict(os.environ,OSC1_FULL_ACTIVITY_ORIGIN=str(ORIGIN),OSC1_WORKSPACE_ROOT=str(ROOT),
        OSC1_FULL_SOURCE_MANIFEST=str(manifest),OSC1_FULL_SOURCE_MANIFEST_SHA256=sha(manifest))
    return subprocess.run([sys.executable,str(directory/'run_full.py'),'--frozen'],cwd=str(ROOT),env=env).returncode


def execute(clock):
    # Preserve existing native ABI loading policy.
    common.initialize(clock)
    import numpy as np
    import pandas as pd
    import pyarrow
    import torch
    import inventory
    import c_loco
    import full_inputs
    import evaluate
    import full_pipeline
    import full_report
    import importlib.util
    spec=importlib.util.spec_from_file_location('_osc1_full_statistics',fs(CODE/'statistics.py'))
    stats=importlib.util.module_from_spec(spec);spec.loader.exec_module(stats)
    require(torch.cuda.is_available(),'OSC1 full requires CUDA')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
    log=FullLog(clock);common.set_log(log);monitor=Monitor();monitor.start()
    status='stopped';error=None;pipeline=None;cfg=None;gpu=None;report_path=None;stat_receipt=None
    try:
        with clock.phase('Full_P0_recovery_contract_and_reuse_inventory'):
            acceptance=sealed(OUT/'P0-P2-acceptance-complete.json')
            require(acceptance['passed'] and acceptance['status']=='P0_P1_P2_passed_awaiting_full_confirmation',
                    'OSC1 accepted engineering pilot precedes full experiment')
            cfg=read(OUT/'contract.json')
            mp=Path(os.environ['OSC1_FULL_SOURCE_MANIFEST'])
            require(sha(mp)==os.environ['OSC1_FULL_SOURCE_MANIFEST_SHA256'],'OSC1 full source handoff SHA')
            manifest=read(mp)
            require(manifest['files']=={p.name:sha(p) for p in CODE.glob('*.py')},'OSC1 executed full source inventory')
            recommendation=read(OUT/'post-pilot-review/budget-recommendation.json')
            cfg=dict(cfg,experiment='OSC1-full-source',version='OSC1-full-source-recovery-v1',full_authorized=True,
                authorized_stages=['P3','P4'],source_query_numeric_allowed='after-own-global-model/prediction-barriers',
                source_query_pre_allowed=False,actual_H_allowed=False,target_U_training_numeric_allowed=False,
                hard_seconds=HARD,gate_seconds=GATE,safety_reserve_seconds=120.,
                inherited_activity_seconds=clock.base,pilot_cold_max_seconds=recommendation['cold_slowest_scope_seconds'],
                full_source_manifest=rel(mp),full_source_manifest_sha256=sha(mp),
                resource_contract=rel(OUT/'contract.json'),resource_contract_sha256=sha(OUT/'contract.json'),
                accepted_pilot_receipt=rel(OUT/'P0-P2-acceptance-complete.json'),accepted_pilot_sha256=sha(OUT/'P0-P2-acceptance-complete.json'),
                recovery=rel(RECOVERY),recovery_sha256=sha(RECOVERY),
                expected_models=3840,expected_predictions=92160,expected_logical_predictions=138240,
                expected_new_fit_upper_bound=1920,expected_old_reference_endpoints=1920,
                primary_specs=stats.primary_specs(),mechanism_specs=stats.mechanism_specs(),
                bootstrap_draws=10000,bootstrap_seed=2026102901,query_reinference_all_old_new=True)
            cp=FULL/'contract.json'
            if fs(cp).exists():
                old=read(cp);ignored={'inherited_activity_seconds','full_source_manifest','full_source_manifest_sha256'}
                require({k:v for k,v in cfg.items() if k not in ignored}==
                        {k:v for k,v in old.items() if k not in ignored},'OSC1 immutable full recovery contract')
                if old['full_source_manifest_sha256']!=sha(mp):
                    original_manifest=read(ROOT/old['full_source_manifest'])
                    require(set(original_manifest['files'])==set(manifest['files']),
                            'OSC1 engineering recovery retains module inventory')
                    changed=[name for name in manifest['files'] if manifest['files'][name]!=original_manifest['files'][name]]
                    protected={'calibration.py','origin_moments.py','readouts.py','c_loco.py','workflow.py','inventory.py'}
                    require(not set(changed)&protected,'OSC1 mathematical model or data-source change is not an interface recovery')
                    write(FULL/'source-handoffs'/(clock.session_id+'.json'),dict(passed=True,
                        original_manifest=old['full_source_manifest'],original_manifest_sha256=old['full_source_manifest_sha256'],
                        execution_manifest=rel(mp),execution_manifest_sha256=sha(mp),changed_modules=changed,
                        scientific_contract_unchanged=True,protected_mathematical_sources_unchanged=True,
                        inherited_activity_seconds=clock.base,old_stops_preserved=True))
                cfg=old
            else:
                write(cp,cfg)
                seal(FULL/'contract-seal.json',[cp,OUT/'P0-P2-acceptance-complete.json',OUT/'contract-seal.json',
                     RECOVERY,mp],passed=True,hard_seconds=HARD,gate_seconds=GATE,
                     inherited_activity_seconds=clock.base,full_authorized=True)
            common.initialize(clock,cfg);c_loco.configure(common)
            mod=inventory._reader_module()
            base=inventory.reader(cfg,mod,log,clock)
            reader=full_inputs.FullReader(ROOT,cfg,base,log,clock.guard)
            pipeline=full_pipeline.Pipeline(cfg,reader,clock,log)
            log.flush();progress('OSC1_full_contract_frozen',source_tasks=120,activity_seconds=clock.activity(),
                inherited_activity_seconds=clock.base,hard_seconds=HARD,gate_seconds=GATE)
        with clock.phase('Full_P1_completion_pipeline_synthetic'):
            write(FULL/'engineering/query-gates.json',full_inputs.synthetic_metadata_checks())
            write(FULL/'engineering/post-only-inference.json',evaluate.permission_schema_synthetic(cuda=True))
            write(FULL/'engineering/statistics.json',stats.synthetic())
            fixture,fixture_cfg=stats.synthetic_frame()
            write(FULL/'engineering/pipeline-closeout-synthetic.json',full_pipeline.completion_synthetic(fixture,fixture_cfg))
            del fixture,fixture_cfg
            write(FULL/'engineering/environment.json',dict(python=sys.executable,torch=torch.__version__,
                numpy=np.__version__,pandas=pd.__version__,pyarrow=pyarrow.__version__,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',streams=4,dependencies_changed=False,generator_changed=False))
            progress('OSC1_full_synthetic_passed',activity_seconds=clock.activity())
        tasks=cfg['source_tasks']
        # Reuse verification occurs before unfinished scopes; neither order uses query scores.
        compatible=[t for t in tasks if fs(OUT/'models'/t['id']/'complete.json').exists()]
        remaining=[t for t in tasks if t['id'] not in {v['id'] for v in compatible}]
        inherited_ids=set(pd.read_parquet(fs(OUT/'pilot-task-timing.parquet')).source_task_id)
        inherited_ids.update(pd.read_parquet(fs(OUT/'pilot-RR1-task-timing.parquet')).source_task_id)
        require(len(inherited_ids)==19 and inherited_ids<={v['id'] for v in compatible}
                and len(compatible)+len(remaining)==120,'OSC1 original nineteen scopes retained, dynamic sealed recovery scope')
        for index,task in enumerate(compatible,1):
            with clock.phase('Full_P2_prior_endpoint_risk_verification',source_task_id=task['id'],index=index,total=len(compatible)):
                row=pipeline.run_task(task)
                progress('OSC1_full_prior_scope_verified',index=index,total=len(compatible),activity_seconds=clock.activity(),**row)
        pipeline.forecast(len(remaining))
        for index,task in enumerate(remaining,1):
            if index==1 or index%5==0:pipeline.forecast(len(remaining)-index+1)
            with clock.phase('Full_P3_remaining_source_training',source_task_id=task['id'],index=index,total=len(remaining)):
                row=pipeline.run_task(task)
                progress('OSC1_full_new_scope_complete',index=index,total=len(remaining),activity_seconds=clock.activity(),**row)
        with clock.phase('Full_P3_all_models_sealed'):
            entries=pipeline.models_barrier()
            progress('OSC1_full_models_sealed',models=len(entries),actual_new_fits=cfg['actual_new_fits'],activity_seconds=clock.activity())
        with clock.phase('Full_P4_post_only_predictions'):
            predictions=pipeline.predict(entries)
            progress('OSC1_full_predictions_sealed',rows=len(predictions),labels_read=False,activity_seconds=clock.activity())
        with clock.phase('Full_P4_postseal_labels_and_statistics'):
            scored=pipeline.score(predictions)
            stat_receipt=stats.run(ROOT,FULL,cfg,scored,guard=clock.guard)
            progress('OSC1_full_statistics_sealed',physical_rows=len(scored),two_families=True,activity_seconds=clock.activity())
        with clock.phase('Full_P4_report_and_delivery'):
            gpu=monitor.finish();gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20,device=torch.cuda.get_device_name())
            write(FULL/'engineering/GPU.json',dict(gpu,records=monitor.samples))
            budget=dict(activity_seconds=clock.activity(),hard_seconds=HARD,gate_seconds=GATE,inherited_pilot_seconds=clock.base)
            report_path=full_report.generate(cfg,stat_receipt,budget,gpu,pipeline.timings)
            log.flush()
            delivery=[report_path,*[p for p in fs(FULL/'statistics').rglob('*') if p.is_file()],
                      FULL/'engineering/GPU.json',FULL/'task-timing.parquet']
            seal(FULL/'reports-complete.json',delivery,passed=True,report=rel(report_path),source_tasks=120)
        status='complete'
    except BaseException as exc:
        import traceback
        status='stopped_budget' if isinstance(exc,BudgetStop) else 'stopped'
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(FULL/'stops'/(clock.session_id+'.json'),dict(status=status,error=error,
              activity_seconds=clock.activity(),completed_tasks=len(pipeline.timings) if pipeline else 0,
              old_results_preserved=True,generator_unchanged=True))
        progress('OSC1_full_stopped',status=status,error=error,activity_seconds=clock.activity())
    finally:
        if gpu is None:
            gpu=monitor.finish();gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
            write(FULL/'engineering/GPU.json',dict(gpu,records=monitor.samples))
        log.flush();final=clock.finish(status)
        state=dict(status=status,passed=status=='complete',activity_seconds=final['activity_seconds'],
            inherited_activity_seconds=clock.base,hard_seconds=HARD,gate_seconds=GATE,
            source_tasks_completed=len(pipeline.timings) if pipeline else 0,source_tasks_expected=120,
            models=3840 if status=='complete' else None,predictions=92160 if status=='complete' else None,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            generator_unchanged=True,old_results_preserved=True,error=error,budget_snapshot=final['snapshot'],
            source_manifest=os.environ['OSC1_FULL_SOURCE_MANIFEST'])
        if status=='complete':
            state['report']=rel(report_path)
            seal(FULL/'complete.json',[FULL/p for p in ('contract-seal.json','models-complete.json',
                'predictions-complete.json','scored/complete.json','statistics/complete.json',
                'reports-complete.json','access-log.json')]+[ROOT/final['snapshot']],**state)
            state['completion_receipt_sha256']=sha(FULL/'complete.json')
        write(FULL/'completion.json',state)
        write(FULL/'budget/closeout'/(clock.session_id+'.json'),dict(
            recorded_activity_seconds=final['activity_seconds'],verified_cumulative_activity_seconds=clock.activity(),
            final_instrumentation_tail_seconds=clock.activity()-final['activity_seconds'],hard_seconds=HARD))
        progress('OSC1_full_closed',**state)
    return 0 if status=='complete' else 2


if __name__=='__main__':
    if '--frozen' not in sys.argv:raise SystemExit(freeze_and_launch())
    clock=FullClock(ORIGIN)
    tails=[float(read(p)['verified_cumulative_activity_seconds']) for p in fs(FULL/'budget/closeout').glob('*.json')]
    if tails:clock.base=max(clock.base,max(tails))
    try:code=execute(clock)
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(FULL/'stops'/(clock.session_id+'-startup.json'),dict(error=error,activity_seconds=clock.activity()))
        clock.finish('stopped_startup');raise
    raise SystemExit(code)
