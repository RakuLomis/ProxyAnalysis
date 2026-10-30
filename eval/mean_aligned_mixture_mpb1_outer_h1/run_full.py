"""Authorized MPB1-H1 full outer run with immutable pilot reuse."""
from __future__ import annotations
import os
import sys
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import common as c
from full_runtime import FULL,FullClock,HARD,GATE,forecast

RECOVERY=c.ROOT/'plan/MPB1-H1-full-outer-recovery-contract-20261030.md'
PILOT_SHA='9079188a4be9de8621140d859ba912a51430c29eff8973b9bdf73904dc83cf66'
CLOSEOUT_SHA='2d9730bc4aa7b64b50c6d77e9bdb5e7fd09e75b6873246dfb6e861c48ae1277e'

def freeze():
    import hashlib,json,subprocess
    files={path.name:c.sha(path) for path in sorted(c.CODE.glob('*.py'))}
    key=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=FULL/'source-snapshots'/key[:16]
    for name,h in files.items():
        path=directory/name
        if c.fs(path).exists():c.require(c.sha(path)==h,'immutable full source snapshot')
        else:c.atomic(path,c.fs(c.CODE/name).read_bytes())
    path=FULL/'source-manifests'/(key+'.json')
    c.immutable(path,dict(passed=True,files=files,snapshot_directory=c.rel(directory),
        recovery=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN)))
    env=dict(os.environ,MPB1_H1_WORKSPACE_ROOT=str(c.ROOT),MPB1_H1_FULL_MANIFEST=str(path),
        MPB1_H1_FULL_MANIFEST_SHA256=c.sha(path))
    return subprocess.run([sys.executable,str(directory/'run_full.py'),'--frozen'],cwd=str(c.ROOT),env=env).returncode

def access_counts():
    events=c._events
    counts=dict(actual_H_post_reads=sum(e.get('operation')=='H1_H_post' for e in events),
        actual_H_label_reads=sum(e.get('operation')=='H1_H_labels' for e in events),
        actual_H_pre_reads=0,target_U_training_numeric_reads=0)
    decoded=[e for e in events if e.get('numerical') is True or e.get('numeric') is True]
    for row in decoded:
        scope=row.get('data_scope');path=row.get('path','').lower()
        c.require(scope in ('legal-training','actual-H-post','actual-H-label'), 'all decoded values have explicit authorized scope')
        c.require(not any(part in path for part in ('/h-pre','/target-u','/source-query','/kernels/')),
            'no forbidden pre/target-U/query/kernel access')
    # Count typed data scopes rather than trusting a reader's self-reported zero.
    counts['actual_H_post_reads']=sum(e.get('data_scope')=='actual-H-post' and e.get('numerical') is True for e in events)
    counts['actual_H_label_reads']=sum(e.get('data_scope')=='actual-H-label' and e.get('numerical') is True for e in events)
    return counts

def execute():
    import importlib.util,time,traceback
    clock=FullClock();c.initialize(clock)
    status='stopped';error=None;report_error=None;monitor=None;results=[];entries=[];cfg=None;gpu={};stats=None
    predictions=None;scored=None;report_path=None;forecast_value=None;session_new_fits=0;ledgers={}
    if c.fs(FULL/'completion.json').exists():
        prior=c.read(FULL/'completion.json');c.require(not prior.get('passed'),'completed full run cannot be repeated')
        c.atomic(FULL/'history'/clock.session/'completion.json',c.fs(FULL/'completion.json').read_bytes())
    try:
        with clock.phase('full_runtime_native_imports'):
            import numpy as np
            import pandas as pd
            import pyarrow
            import torch
            c.require(torch.cuda.is_available(),'CUDA required; no CPU fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
            monitor=c.Monitor();monitor.start()
        import inputs,pipeline,readouts,full_inputs,full_workflow,full_report
        spec=importlib.util.spec_from_file_location('_mpb1_h1_full_statistics',c.fs(c.CODE/'statistics.py'))
        statistics=importlib.util.module_from_spec(spec);spec.loader.exec_module(statistics)
        with clock.phase('full_contract_and_pilot_source_certification'):
            pilot=c.verify_receipt(c.OUT/'P0-P1-complete.json',PILOT_SHA)
            close=c.verify_receipt(c.OUT/'independent-closeout-complete.json',CLOSEOUT_SHA)
            c.require(pilot['logical_models']==112 and pilot['new_scientific_models']==56 and pilot['exact_aliases']==24,
                'complete accepted fixed engineering pilot')
            c.require(abs(float(close['inherited_activity_seconds'])-clock.base)<1e-9,'latest closed cumulative activity inherited')
            resource=c.read(c.OUT/'contract.json');c.verify_receipt(c.OUT/'contract-seal.json')
            manifest=c.auth_json(os.environ['MPB1_H1_FULL_MANIFEST'],os.environ['MPB1_H1_FULL_MANIFEST_SHA256'],'full executed source manifest')
            for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'full frozen source module')
            original=c.auth_json(c.ROOT/resource['execution_source_manifest'],resource['execution_source_manifest_sha256'],
                'accepted pilot source manifest')
            unchanged=('common.py','inventory.py','inputs.py','materials.py','readouts.py','pipeline.py')
            for name in unchanged:c.require(manifest['files'][name]==original['files'][name],
                'preserve pilot mathematical/numerical/capability source: '+name)
            legacy_aggregates=full_workflow.certified_legacy_aggregates(resource)
            cfg=dict(resource,experiment='MPB1-H1-full-outer',version='MPB1-H1-full-outer-v1',
                full_authorized=True,authorized_stages=['P2','P3','P4'],actual_H_allowed='after-global-model-seal',
                H_pre_allowed=False,target_U_training_allowed=False,
                expected_models=420,expected_logical_models=420,expected_predictions=10080,
                full_stage_new_fit_upper_bound=132,accepted_pilot_new_models=56,
                hard_seconds=HARD,gate_seconds=GATE,inherited_activity_seconds=clock.base,
                full_contract_path=c.rel(FULL/'contract.json'),resource_contract=c.rel(c.OUT/'contract.json'),
                resource_contract_sha256=c.sha(c.OUT/'contract.json'),accepted_pilot=c.rel(c.OUT/'P0-P1-complete.json'),
                accepted_pilot_sha256=PILOT_SHA,independent_closeout=c.rel(c.OUT/'independent-closeout-complete.json'),
                independent_closeout_sha256=CLOSEOUT_SHA,recovery=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),
                primary_comparisons=['F-P minus '+arm for arm in ('F-RR','F-G','S-4','L-P-4','S-legacy','L-P-legacy')],
                primary_coverage=1-.05/6,bootstrap_draws=10000,bootstrap_seed=2026103001,
                C_main_practice_reference='S-legacy',C_cost_overall=.01,C_cost_deployment=.02,
                historical_aggregates=legacy_aggregates,
                execution_source_manifest=c.rel(os.environ['MPB1_H1_FULL_MANIFEST']),
                execution_source_manifest_sha256=os.environ['MPB1_H1_FULL_MANIFEST_SHA256'])
            if c.fs(FULL/'contract.json').exists():
                previous=c.read(FULL/'contract.json');ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in cfg.items() if k not in ignored}=={k:v for k,v in previous.items() if k not in ignored},
                    'recovery must preserve scientific/budget contract')
                if previous['execution_source_manifest_sha256']!=cfg['execution_source_manifest_sha256']:
                    old=c.auth_json(c.ROOT/previous['execution_source_manifest'],previous['execution_source_manifest_sha256'],'prior full source manifest')
                    changed=[name for name in manifest['files'] if old['files'].get(name)!=manifest['files'][name]]
                    c.require(not set(changed)&set(unchanged),'accepted pilot mathematical source cannot change')
                    c.write(FULL/'source-handoffs'/(clock.session+'.json'),dict(passed=True,
                        original=previous['execution_source_manifest'],current=cfg['execution_source_manifest'],
                        current_sha256=cfg['execution_source_manifest_sha256'],changed_modules=changed,
                        science_permissions_numeric_gates_unchanged=True,old_stops_preserved=True))
                cfg=previous;c.verify_receipt(FULL/'contract-seal.json')
            else:
                c.immutable(FULL/'contract.json',cfg)
                c.seal(FULL/'contract-seal.json',[FULL/'contract.json',c.OUT/'contract-seal.json',
                    c.OUT/'P0-P1-complete.json',c.OUT/'independent-closeout-complete.json',
                    RECOVERY,os.environ['MPB1_H1_FULL_MANIFEST'],FULL/'budget/start.json'],
                    full_authorized=True,hard_seconds=HARD,gate_seconds=GATE)
            readouts.configure(c.ROOT,resource['numerical_source_sha256'],c.guard,c.progress)
            training=inputs.TrainingReader(c.ROOT,resource,c.guard,lambda **row:c.event(**row))
            heldout=full_inputs.FullReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row))
            c.write(FULL/'environment.json',dict(python=sys.executable,numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pyarrow.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',max_concurrent_streams=4,dependencies_changed=False,generator_changed=False))
            c.progress('H1_full_contract_frozen',activity_seconds=clock.activity(),inherited_seconds=clock.base,
                hard_seconds=HARD,gate_seconds=GATE)
        with clock.phase('full_synthetic_barriers_inference_statistics'):
            c.write(FULL/'engineering/input-gates.json',full_inputs.synthetic())
            c.write(FULL/'engineering/post-inference.json',full_workflow.synthetic())
            c.write(FULL/'engineering/statistics.json',statistics.synthetic())
            c.progress('H1_full_synthetic_passed',activity_seconds=clock.activity())
        roles=cfg['roles'];prior=[r for r in roles if c.fs(c.OUT/'roles'/r['id']/'complete.json').exists()]
        pending=[r for r in roles if r['id'] not in {p['id'] for p in prior}]
        c.require(set(resource['pilot_ids'])<={r['id'] for r in prior},'all16 pilot roles remain accepted')
        slow=max(row['total_seconds'] for row in c.read(c.OUT/'pilot-role-timing.json'))
        forecast_value=forecast(clock,len(pending),slow)
        for index,role in enumerate(prior,1):
            with clock.phase('full_readonly_accepted_role_reuse',role_id=role['id']):
                result=pipeline.run_role(role,resource,training,reuse_only=True);results.append(result)
                c.require(result['timing']['new_fits']==0,'accepted role reuse must not fit')
                c.write(FULL/'reuse-audits'/role['id']/'complete.json',dict(passed=True,role_id=role['id'],
                    actual_new_fits=0,timing=result['timing'],original_members_unchanged=True))
                if index==1 or index%8==0:c.progress('H1_full_prior_reused',completed=index,total=len(prior),activity_seconds=clock.activity())
        for index,role in enumerate(pending,1):
            if index==1 or index%10==0:forecast_value=forecast(clock,len(pending)-index+1,slow)
            with clock.phase('full_remaining_outer_role',role_id=role['id']):
                result=pipeline.run_role(role,resource,training);results.append(result)
                session_new_fits+=result['timing']['new_fits'];slow=max(slow,result['timing']['total_seconds'])
                if index==1 or index%5==0:c.progress('H1_full_training',completed_roles=len(results),total=60,
                    additional_fits=session_new_fits,activity_seconds=clock.activity(),**result['timing'])
        with clock.phase('full_global_model_seal'):
            c.require(len(results)==60,'all60 outer roles complete')
            entries=full_workflow.model_barrier(cfg,results);ledgers=full_workflow.collect_training_ledgers(results)
            heldout.validate_models_barrier(FULL/'models-complete.json')
            c.progress('H1_all_models_sealed',models=420,unique_parameters=308,additional_fits=session_new_fits,
                activity_seconds=clock.activity())
        with clock.phase('full_H_post_predictions'):
            predictions=full_workflow.predict(cfg,entries,heldout)
            heldout.validate_predictions_barrier(FULL/'predictions-complete.json')
            c.progress('H1_all_predictions_sealed',rows=len(predictions),labels_read=False,activity_seconds=clock.activity())
        with clock.phase('full_H_labels_and_statistics'):
            scored=full_workflow.score(cfg,predictions,heldout)
            stats=statistics.run(scored,cfg,FULL/'statistics',guard=c.guard)
            c.verify_receipt(FULL/'statistics/complete.json')
            # Old complete pipelines stay distinct from fixed-t4 matched controls.
            legacy_replay=[]
            for old in cfg['historical_aggregates']['rows']:
                actual=next(row for row in stats['overall'] if row['arm']==old['arm'])
                for metric in ('F1_U','F1_C','F1_all','accuracy_U','accuracy_C','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all'):
                    difference=abs(float(actual[metric])-float(old[metric]))
                    c.require(difference<1e-10,'historical complete-pipeline aggregate replays '+old['arm']+' '+metric)
                    legacy_replay.append(dict(arm=old['arm'],metric=metric,expected=old[metric],actual=actual[metric],absolute_error=difference))
            c.write(FULL/'legacy-score-replay.json',dict(passed=True,comparisons=legacy_replay,
                source=cfg['historical_aggregates']['source'],source_sha256=cfg['historical_aggregates']['sha256'],
                original_parameters_preserved=True,new_fits=False))
            counts=access_counts();c.require(counts['actual_H_post_reads']==60 and counts['actual_H_label_reads']==60,
                'exact60 post capabilities then60 label capabilities')
            c.seal(FULL/'evaluation-complete.json',[FULL/'models-complete.json',FULL/'predictions-complete.json',
                FULL/'scoring/complete.json',FULL/'statistics/complete.json',FULL/'legacy-score-replay.json'],
                scientific_evaluation_complete=True,models=420,predictions=10080,**counts)
        status='complete'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.event(operation='full_stop',error=error,roles_completed=len(results),activity_seconds=clock.activity())
        c.write(FULL/'stops'/(clock.session+'.json'),dict(status='stopped',error=error,roles_completed=len(results),
            session_new_fits=session_new_fits,activity_seconds=clock.activity(),old_stops_preserved=True))
        print(error['traceback'],flush=True)
    finally:
        clock.closing=True
        if monitor:
            gpu=monitor.finish();c.write(FULL/'gpu-samples.json',monitor.rows)
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20,
                device=torch.cuda.get_device_name())
        c.write(FULL/'gpu-summary.json',gpu);c.write(FULL/'phase-timing.json',clock.phases)
        timings=[result['timing'] for result in results];c.write(FULL/'role-timing.json',timings)
        if entries:
            audits=[entry['risk_audit'] for entry in entries]
            numeric=dict(passed=True,max_gradient=max(row['max_gradient'] for row in audits),
                objective_replay_error=max(row['objective_replay_error'] for row in audits),
                gradient_replay_error=max(row['gradient_replay_error'] for row in audits),
                new_model_max_lbfgs=max(e.get('lbfgs_updates',0) for e in entries),
                new_model_max_evaluations=max(e.get('function_evaluations',0) for e in entries),
                new_model_max_newton=max(e.get('newton_updates',0) for e in entries))
        else:numeric={}
        summary=dict(status=status,passed=error is None,error=error,roles_completed=len(results),models=len(entries),
            new_scientific_models=sum(e['new_scientific_model'] for e in entries),
            historical_unique_parameters=120 if entries else 0,exact_aliases=sum(e['exact_alias'] for e in entries),
            unique_parameter_models=len({e['path'] for e in entries}),full_stage_actual_new_fits=session_new_fits,
            accepted_pilot_new_models=56,predictions=0 if predictions is None else len(predictions),
            activity_seconds=clock.activity(),inherited_activity_seconds=clock.base,hard_seconds=HARD,gate_seconds=GATE,
            gpu=gpu,numerical_acceptance=numeric,**access_counts(),
            execution_source_manifest=c.rel(os.environ['MPB1_H1_FULL_MANIFEST']),
            execution_source_manifest_sha256=os.environ['MPB1_H1_FULL_MANIFEST_SHA256'],
            old_results_and_stops_preserved=True,dependencies_changed=False,generator_changed=False)
        try:
            summary.update(material_audits=ledgers.get('material_audits',[]),
                slot_risks=ledgers.get('slot_risks',[]),weight_norms=ledgers.get('weight_norms',[]))
            report_path=full_report.build(summary,stats or {},timings,clock.phases,forecast_value)
        except BaseException as exc:
            report_error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
            c.write(FULL/'report-interface-error.json',report_error)
            if error is None:summary.update(status='computed_report_pending',passed=False,report_interface_error=report_error)
        c.event(operation='full_closeout',status=summary['status'],activity_seconds=clock.activity())
        c.write(FULL/'access-log.json',dict(events=c._events,**access_counts()))
        summary.update(activity_seconds=clock.activity(),report=None if report_path is None else c.rel(report_path))
        c.write(FULL/'completion.json',summary);clock.checkpoint('full-final-seal')
        if error is None and report_error is None:
            clock.guard()
            files=[FULL/'contract-seal.json',FULL/'evaluation-complete.json',FULL/'models-complete.json',
                FULL/'predictions-complete.json',FULL/'scoring/complete.json',FULL/'statistics/complete.json',
                FULL/'completion.json',FULL/'access-log.json',FULL/'phase-timing.json',FULL/'role-timing.json',
                FULL/'gpu-summary.json',FULL/'material-audits.json',FULL/'training-slot-risks.json',
                FULL/'training-weight-norms.json',FULL/'legacy-score-replay.json',report_path,
                os.environ['MPB1_H1_FULL_MANIFEST'],c.OUT/'logs'/(clock.session+'.jsonl')]
            files+=list((FULL/'engineering').rglob('*.json'))+list((FULL/'stops').glob('*.json'))
            files+=list((FULL/'source-handoffs').glob('*.json'))
            c.seal(FULL/'complete.json',files,status='complete',roles=60,models=420,predictions=10080,
                new_scientific_models=188,historical_unique_parameters=120,exact_aliases=112,
                full_stage_actual_new_fits=session_new_fits,activity_seconds=clock.activity(),
                hard_seconds=HARD,gate_seconds=GATE,**access_counts())
        print(c.data_bytes(dict(stage='MPB1_H1_full_finished',**{k:v for k,v in summary.items()
            if k not in ('material_audits','slot_risks','weight_norms')})).decode(),flush=True)
    return 0 if error is None and report_error is None else 2

if __name__=='__main__':
    if '--frozen' in sys.argv:raise SystemExit(execute())
    raise SystemExit(freeze())
