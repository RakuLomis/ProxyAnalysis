"""Bounded MPB1-H1 P0/P1 only. Full H run needs measured-budget confirmation."""
from __future__ import annotations
import os
import sys
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import common as c

def freeze():
    import hashlib,json,subprocess
    files={path.name:c.sha(path) for path in sorted(c.CODE.glob('*.py'))}
    key=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=c.OUT/'source-snapshots'/key[:16]
    for name,h in files.items():
        target=directory/name
        if c.fs(target).exists():c.require(c.sha(target)==h,'source snapshot conflict')
        else:c.atomic(target,c.fs(c.CODE/name).read_bytes())
    path=c.OUT/'source-manifests'/(key+'.json')
    c.immutable(path,dict(passed=True,files=files,snapshot_directory=c.rel(directory),plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN)))
    env=dict(os.environ,MPB1_H1_WORKSPACE_ROOT=str(c.ROOT),MPB1_H1_MANIFEST=str(path),MPB1_H1_MANIFEST_SHA256=c.sha(path))
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen'],cwd=str(c.ROOT),env=env).returncode

def access_counts():
    # Production has a training-only reader; count actual emitted access events,
    # independent of the synthetic Barriers negative tests.
    kinds={'actual_H_post_reads':'H-post','actual_H_label_reads':'H-label','actual_H_pre_reads':'H-pre',
           'target_U_training_numeric_reads':'target-U-training'}
    decoded=[row for row in c._events if row.get('numerical') is True or row.get('numeric') is True]
    for row in decoded:
        path=row.get('path','').lower()
        c.require(row.get('data_scope')=='legal-training' and not any(
            part in path for part in ('/h-post','/h-label','/h-pre','/target-u','/source-query','/kernels/')),
            'every decoded data access has explicit legal training scope')
    return {key:sum(row.get('data_scope')==scope for row in decoded) for key,scope in kinds.items()}

def execute():
    import time,traceback
    clock=c.Clock();c.initialize(clock);monitor=None;cfg=None;results=[];error=None;acceptance=None;forecast=None;gpu={}
    status='stopped';report_path=None
    if c.fs(c.OUT/'completion.json').exists():
        old=c.read(c.OUT/'completion.json');c.require(not old.get('passed'),'accepted pilot cannot be retrained')
        for path in [c.OUT/'completion.json',c.DOC/'P0-P1-engineering-and-budget-report.md']:
            if c.fs(path).exists():c.atomic(c.OUT/'history'/clock.session/path.name,c.fs(path).read_bytes())
    try:
        with clock.phase('runtime_native_imports'):
            import numpy as np
            import pandas as pd
            import pyarrow
            import torch
            c.require(torch.cuda.is_available(),'CUDA required; no CPU fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.cuda.reset_peak_memory_stats()
            monitor=c.Monitor();monitor.start()
        import inventory,inputs,materials,pipeline,readouts,tests_materials,tests_readouts,tests_runtime
        with clock.phase('P0_authenticated_outer_contract'):
            manifest=c.auth_json(os.environ['MPB1_H1_MANIFEST'],os.environ['MPB1_H1_MANIFEST_SHA256'],'executed H1 source manifest')
            for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'executed frozen H1 module')
            cfg=inventory.build()
            cfg.update(execution_source_manifest=c.rel(os.environ['MPB1_H1_MANIFEST']),
                execution_source_manifest_sha256=os.environ['MPB1_H1_MANIFEST_SHA256'])
            contract_path=c.OUT/'contract.json'
            if c.fs(contract_path).exists():
                prior=c.read(contract_path);ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in cfg.items() if k not in ignored}=={k:v for k,v in prior.items() if k not in ignored},
                    'engineering recovery cannot alter scientific/resource contract')
                if cfg['execution_source_manifest_sha256']!=prior['execution_source_manifest_sha256']:
                    old_manifest=c.auth_json(c.ROOT/prior['execution_source_manifest'],prior['execution_source_manifest_sha256'],'prior H1 source snapshot')
                    c.write(c.OUT/'source-handoffs'/(clock.session+'.json'),dict(passed=True,
                        old_manifest=prior['execution_source_manifest'],new_manifest=cfg['execution_source_manifest'],
                        new_manifest_sha256=cfg['execution_source_manifest_sha256'],
                        changed_modules=[name for name in manifest['files'] if old_manifest['files'].get(name)!=manifest['files'][name]],
                        scientific_contract_unchanged=True,old_stops_preserved=True))
                cfg=prior;c.verify_receipt(c.OUT/'contract-seal.json')
            else:
                c.immutable(contract_path,cfg);c.seal(c.OUT/'contract-seal.json',[contract_path,c.PLAN,os.environ['MPB1_H1_MANIFEST']],full_authorized=False)
            c.write(c.OUT/'engineering/numerical-sources.json',readouts.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress))
            c.write(c.OUT/'engineering/environment.json',dict(python=sys.executable,numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pyarrow.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',max_concurrent_streams=4,dependencies_changed=False,generator_changed=False))
            c.progress('H1_P0_authenticated',roles=len(cfg['roles']),pilot_roles=len(cfg['pilot_ids']),activity_seconds=clock.activity())
        with clock.phase('P1_synthetic_materials_numeric_permissions_closeout'):
            c.write(c.OUT/'engineering/materials.json',tests_materials.run(cuda=True))
            c.write(c.OUT/'engineering/numerics.json',tests_readouts.run())
            c.write(c.OUT/'engineering/runtime.json',tests_runtime.run())
            if hasattr(inputs,'synthetic'):c.write(c.OUT/'engineering/closed-reader.json',inputs.synthetic())
            c.progress('H1_synthetic_passed',activity_seconds=clock.activity())
        reader=inputs.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row))
        pilot_roles=[r for r in cfg['roles'] if r['id'] in cfg['pilot_ids']]
        c.require(len(pilot_roles)==16,'fixed 16 outer engineering roles')
        for role in pilot_roles:
            with clock.phase('P1_outer_training_role',role_id=role['id']):
                result=pipeline.run_role(role,cfg,reader);results.append(result)
                c.progress('H1_pilot_role_complete',completed=len(results),total=16,activity_seconds=clock.activity(),**result['timing'])
        with clock.phase('P1_independent_seal_and_readonly_recovery'):
            members={};registry=[]
            for result in results:
                receipt=c.verify_receipt(result['complete_path']);members.update(receipt['files']);registry.extend(result['entries'])
            c.require(len(registry)==112 and sum(e['new_scientific_model'] for e in registry)==56
                and sum(e['exact_alias'] for e in registry)==24,'16 roles: 112 logical,56 new scientific,24 alias')
            # Independent risk rebuild and original numerical replay, no new fits.
            for role in pilot_roles:
                recovered=pipeline.run_role(role,cfg,reader,reuse_only=True)
                c.require(recovered['timing']['new_fits']==0,'read-only compatible role recovery')
                c.write(c.OUT/'reuse-audits'/role['id']/'complete.json',dict(passed=True,role_id=role['id'],new_fits=0,
                    accepted_members_unchanged=True,timing=recovered['timing']))
            c.require(all(c.sha(c.ROOT/path)==h for path,h in members.items()),'all original accepted members unchanged')
            counts=access_counts();c.require(not any(counts.values()),'no forbidden pilot numerical reads')
            new=[e for e in registry if e['new_scientific_model']]
            acceptance=dict(passed=True,pilot_roles=16,logical_models=112,new_scientific_models=56,
                legacy_unique_models=32,exact_aliases=24,unique_models=88,
                actual_session_new_fits=sum(e['new_fit'] for e in registry),verified_member_files=len(members),
                max_gradient=max(e['risk_audit']['max_gradient'] for e in registry),
                objective_replay_error=max(e['risk_audit']['objective_replay_error'] for e in registry),
                gradient_replay_error=max(e['risk_audit']['gradient_replay_error'] for e in registry),
                max_lbfgs_updates=max(e['lbfgs_updates'] for e in new),
                max_function_evaluations=max(e['function_evaluations'] for e in new),
                max_newton_updates=max(e['newton_updates'] for e in new),accepted_recovery_new_fits=0,
                legacy_S_without_original_training_fingerprint=sum(not e.get('original_fingerprint_recorded',True)
                    for e in registry if e['arm']=='S-legacy'),**counts)
            c.write(c.OUT/'acceptance.json',acceptance);c.write(c.OUT/'pilot-model-registry.json',dict(endpoints=registry))
            c.seal(c.OUT/'pilot-models-complete.json',[result['complete_path'] for result in results]+[c.OUT/'pilot-model-registry.json'],
                models=112,actual_H_allowed=False)
            status='P0_P1_passed_awaiting_full_budget_confirmation'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.event(operation='pilot_stop',error=error,activity_seconds=clock.activity())
        c.write(c.OUT/'stops'/(clock.session+'.json'),dict(status='stopped',error=error,activity_seconds=clock.activity(),
            roles_completed=len(results),old_results_and_stops_preserved=True))
        print(error['traceback'],flush=True)
    finally:
        clock.closing=True
        if monitor:
            gpu=monitor.finish();c.write(c.OUT/'gpu-samples.json',monitor.rows)
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
        c.write(c.OUT/'gpu-summary.json',gpu);c.write(c.OUT/'phase-timing.json',clock.phases)
        timings=[row['timing'] for row in results];c.write(c.OUT/'pilot-role-timing.json',timings)
        if len(timings)==16:
            slow=max(row['total_seconds'] for row in timings)
            forecast=dict(passed=True,pilot_activity_seconds=clock.activity(),cold_slowest_role_seconds=slow,
                remaining_roles=44,new_remaining_fits=132,remaining_legacy_unique_models=88,
                remaining_role_allowance_seconds=44*slow*1.25,unmeasured_global_lifecycle_reserve_seconds=900,
                conservative_cumulative_seconds=clock.activity()+44*slow*1.25+900,
                proposed_cumulative_hard_seconds=7200,proposed_conservative_gate_seconds=5760,full_authorized=False)
            c.write(c.OUT/'budget-recommendation.json',forecast)
        summary=dict(status=status,passed=error is None and acceptance is not None,error=error,
            roles_completed=len(results),logical_models=len(results)*7,
            actual_session_new_fits=sum(row['timing']['new_fits'] for row in results),
            activity_seconds=clock.activity(),pilot_limit_seconds=3600,full_authorized=False,
            generator_changed=False,dependencies_changed=False,gpu=gpu,**access_counts(),
            execution_source_manifest=c.rel(os.environ['MPB1_H1_MANIFEST']),
            execution_source_manifest_sha256=os.environ['MPB1_H1_MANIFEST_SHA256'])
        try:
            import report
            report_path=report.build(summary,timings,clock.phases,forecast,acceptance)
        except BaseException as exc:
            closeout=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
            c.write(c.OUT/'report-interface-error.json',closeout)
            if error is None:summary.update(status='computed_report_pending',passed=False,error=closeout)
        c.event(operation='pilot_closeout',status=summary['status'],activity_seconds=clock.activity())
        c.write(c.OUT/'access-log.json',dict(events=c._events,**access_counts()))
        summary.update(activity_seconds=clock.activity(),report=None if report_path is None else c.rel(report_path))
        c.write(c.OUT/'completion.json',summary);clock.checkpoint('pilot-final-seal')
        if summary['passed']:
            files=[c.OUT/'contract.json',c.OUT/'contract-seal.json',c.OUT/'completion.json',c.OUT/'acceptance.json',
                c.OUT/'pilot-models-complete.json',c.OUT/'pilot-model-registry.json',c.OUT/'access-log.json',
                c.OUT/'phase-timing.json',c.OUT/'pilot-role-timing.json',c.OUT/'gpu-summary.json',c.OUT/'budget-recommendation.json',
                report_path,os.environ['MPB1_H1_MANIFEST'],c.OUT/'logs'/(clock.session+'.jsonl')]
            files+=list((c.OUT/'engineering').rglob('*.json'))+[result['complete_path'] for result in results]
            files+=list((c.OUT/'reuse-audits').rglob('complete.json'))
            files+=list((c.OUT/'source-handoffs').glob('*.json'))+list((c.OUT/'stops').glob('*.json'))
            c.seal(c.OUT/'P0-P1-complete.json',files,status=summary['status'],logical_models=112,
                new_scientific_models=56,exact_aliases=24,full_authorized=False,activity_seconds=clock.activity())
        print(c.data_bytes(dict(stage='MPB1_H1_pilot_finished',**summary)).decode(),flush=True)
    return 0 if summary['passed'] else 2

if __name__=='__main__':
    if '--frozen' in sys.argv:raise SystemExit(execute())
    if '--pilot' in sys.argv:raise SystemExit(freeze())
    raise SystemExit('Use --pilot; full H experiment awaits measured-budget confirmation.')
