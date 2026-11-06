"""Authorized RFD1 complete source/outer execution; fixed global barriers."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,hashlib,json,subprocess,sys,time,traceback
import common as c
from full_runtime import FULL,RECOVERY,FullClock,HARD,GATE,forecast

SCIENCE=('assets.py','inventory.py','risk_builder.py','pipeline.py','readouts.py')
PILOT_SHA='bfa5280cb14e99bd4b433cadd42335efa9be1b18f76e4e153492cf7d212429f9'

def freeze():
    if c.fs(FULL/'complete.json').exists():
        accepted=c.verify_receipt(FULL/'complete.json')
        c.require(accepted.get('status')=='complete' and accepted.get('models')==3780 and
            accepted.get('predictions')==90720,'qualified full completion before refusing rerun')
        print(json.dumps(dict(status='full_already_complete_not_reexecuted',path=c.rel(FULL/'complete.json'))),flush=True);return 0
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    digest=hashlib.sha256(c.data_bytes(files)).hexdigest();directory=FULL/'source-snapshots'/digest
    for name,h in files.items():
        target=directory/name
        if c.fs(target).exists():c.require(c.sha(target)==h,'immutable full source snapshot')
        else:c.atomic(target,c.fs(c.CODE/name).read_bytes())
    manifest=directory/'execution.json'
    record=dict(passed=True,files=files,snapshot=c.rel(directory),recovery=c.rel(RECOVERY),
        recovery_sha256=c.sha(RECOVERY),pilot_sha256=PILOT_SHA,origin_sha256=c.sha(FULL/'budget/origin.json'))
    if os.environ.get('RFD1_ACTIVITY_ORIGIN'):
        record.update(activity_origin=os.environ['RFD1_ACTIVITY_ORIGIN'],activity_origin_sha256=os.environ['RFD1_ACTIVITY_ORIGIN_SHA256'],
            recovery_execution=os.environ['RFD1_RECOVERY_EXECUTION'],recovery_execution_sha256=os.environ['RFD1_RECOVERY_EXECUTION_SHA256'])
    c.immutable(manifest,record)
    env=dict(os.environ,RFD1_WORKSPACE_ROOT=str(c.ROOT),RFD1_FULL_MANIFEST=c.rel(manifest),
        RFD1_FULL_MANIFEST_SHA256=c.sha(manifest),PYTHONUNBUFFERED='1')
    return subprocess.call([sys.executable,'-u',str(directory/'run_full.py'),'--frozen'],cwd=c.ROOT,env=env)

def runtime(clock):
    import numpy as np
    import pandas as pd
    import pyarrow as pa
    import torch
    c.require(torch.cuda.is_available(),'CUDA mandatory')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    manifest=c.auth_json(c.ROOT/os.environ['RFD1_FULL_MANIFEST'],os.environ['RFD1_FULL_MANIFEST_SHA256'],'full immutable source execution')
    for name,h in manifest['files'].items():c.checked(c.CODE/name,h,'full executed source')
    c.require(manifest['recovery_sha256']==c.sha(RECOVERY) and manifest['origin_sha256']==c.sha(FULL/'budget/origin.json'),'recovery and approved budget unchanged')
    if os.environ.get('RFD1_ACTIVITY_ORIGIN'):
        c.require(manifest['activity_origin']==os.environ['RFD1_ACTIVITY_ORIGIN'] and
            manifest['activity_origin_sha256']==c.sha(c.ROOT/manifest['activity_origin']), 'executed recovery activity authority')
        c.checked(c.ROOT/manifest['recovery_execution'],manifest['recovery_execution_sha256'],'RR1 engineering recovery contract')
    return np,pd,pa,torch,manifest

def accepted_scope(scope):
    path=c.OUT/'scopes'/scope['id']/'complete.json';receipt=c.verify_receipt(path)
    c.require(receipt['scope_id']==scope['id'] and receipt['models']==21 and
        receipt['contract_sha256']==c.sha(c.OUT/'contract.json'),'compatible accepted same-risk scope')
    registry=c.read(c.OUT/'scopes'/scope['id']/'registry.json')['endpoints']
    entries=[dict(e,new_fit=False,reused_accepted_RFD1_scope=True) for e in registry]
    timing=dict(c.read(c.OUT/'scopes'/scope['id']/'timing.json'),new_fits=0,reused_accepted_RFD1_scope=True)
    return dict(entries=entries,timing=timing,complete_path=path)

def accepted_owned_count(cfg):
    """Current accepted identities, including a previous recovery's partials."""
    count=0
    for scope in cfg['scopes']:
        directory=c.OUT/'scopes'/scope['id'];done=directory/'complete.json'
        if c.fs(done).exists():
            c.verify_receipt(done)
            count+=sum(e['new_scientific_model'] for e in c.read(directory/'registry.json')['endpoints'])
        else:
            for marker in c.fs(directory/'models').glob('*.complete.json'):
                receipt=c.verify_receipt(marker)
                c.require(receipt['scope_id']==scope['id'] and receipt['contract_sha256']==c.sha(c.OUT/'contract.json'),
                    'compatible owned partial identity')
                count+=1
    return count

def independent():
    clock=FullClock();c.initialize(clock);status='stopped';error=None
    try:
        np,pd,pa,torch,source=runtime(clock)
        import assets,readouts,pipeline,full_stats,independent_replay
        cfg=c.read(FULL/'contract.json');manifest=c.read(c.MANIFEST)
        c.verify_receipt(FULL/'models-complete.json');c.verify_receipt(FULL/'scoring/complete.json')
        readouts.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
        reader=assets.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row));rows=[]
        with clock.phase('independent-all-original-risks-no-fit'):
            for i,scope in enumerate(cfg['scopes']):
                result=independent_replay.run_scope(scope,cfg,reader,manifest)
                c.require(result['timing']['new_fits']==0,'independent original-risk replay cannot fit')
                rows.append(dict(scope_id=scope['id'],level=scope['level'],models=21,new_fits=0,
                    atomic_replay_error=result['atomic_replay_error'],seconds=result['timing']['total_seconds'],
                    original_objective_replay_error=result['original_objective_replay_error'],
                    original_diagnostic_replay_error=result['original_diagnostic_replay_error'],
                    preparation_order_normalized=result['preparation_order_normalized'],old_scope_writes=0))
                if (i+1)%12==0:c.progress('independent-risk-replay',completed=i+1,total=180,activity_seconds=clock.activity())
        risk_path=FULL/'independent/original-risk-replay.json';c.write(risk_path,rows)
        with clock.phase('independent-all-draw-CPU-statistics-replay'):
            score_receipt=c.read(FULL/'scoring/complete.json');sp=FULL/'scoring/scored.parquet'
            c.checked(sp,score_receipt['files'][c.rel(sp)],'sealed scored predictions for independent statistics')
            frame=pd.read_parquet(c.fs(sp));stats=full_stats.cpu_replay(frame,manifest,FULL/'statistics',c.guard)
        c.write(FULL/'independent/summary.json',dict(passed=True,scopes=180,models=3780,new_fits=0,
            new_inference=0,original_packages_opened='legal-training-only',actual_H_pre_reads=0,
            query_pre_reads=0,target_U_training_numeric_reads=0,statistics=stats,activity_seconds=clock.activity()))
        c.event(operation='independent_process_closed',passed=True,activity_seconds=clock.activity())
        c.seal(FULL/'independent/complete.json',[risk_path,FULL/'independent/summary.json',
            FULL/'statistics/independent-process-cpu-replay-complete.json',FULL/'scoring/complete.json',
            c.OUT/'logs'/(clock.session+'.jsonl')],scopes=180,models=3780,new_fits=0,new_inference=0)
        status='complete'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(FULL/'stops'/('independent-'+clock.session+'.json'),dict(error=error,activity_seconds=clock.activity()))
    finally:
        clock.closing=True;clock.checkpoint('independent-'+status)
        print(json.dumps(c.clean(dict(independent=status,error=error,activity_seconds=clock.activity()))),flush=True)
    return 0 if status=='complete' else 2

def execute():
    clock=FullClock();c.initialize(clock);monitor=c.Monitor();monitor.start()
    status='stopped';error=None;report_error=None;document=None;cfg=None;statistics={};results=[];timing=[];entries=[]
    session_fits=0;gpu={};final_forecast={};summary={}
    try:
        with clock.phase('full-runtime-and-accepted-scientific-source'):
            np,pd,pa,torch,execution=runtime(clock)
            import inventory,assets,readouts,pipeline,full_eval,full_workflow,full_stats,full_report
            pilot=c.verify_receipt(c.OUT/'independent-closeout.json',PILOT_SHA)
            pilot_source=c.auth_json(c.ROOT/pilot['original_source_manifest'],pilot['original_source_manifest_sha256'],'accepted pilot source')
            for name in SCIENCE:c.require(execution['files'][name]==pilot_source['files'][name],'unchanged accepted science '+name)
            c.require(pilot['logical_models']==588 and pilot['new_scientific_models']==448 and pilot['old_reused']==140,'complete qualified pilot inherited')
            base=c.read(c.OUT/'inventory.json');cfg=full_eval.build(base)
            cfg.update(full_authorized=True,experiment='RFD1-full-source-and-outer',authorized_stages=['P3','P4','P5','P6'],
                expected_models=3780,expected_predictions=90720,source_models=2520,outer_models=1260,
                hard_seconds=HARD,gate_seconds=GATE,inherited_activity_seconds=clock.original_base,
                pilot_receipt=c.rel(c.OUT/'independent-closeout.json'),pilot_receipt_sha256=PILOT_SHA,
                recovery=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),
                execution_source_manifest=os.environ['RFD1_FULL_MANIFEST'],execution_source_manifest_sha256=os.environ['RFD1_FULL_MANIFEST_SHA256'])
            if c.fs(FULL/'contract.json').exists():
                prior=c.read(FULL/'contract.json');ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                c.require({k:v for k,v in prior.items() if k not in ignored}=={k:v for k,v in cfg.items() if k not in ignored},'recovery cannot change full science/budget/capabilities')
                if prior['execution_source_manifest_sha256']!=cfg['execution_source_manifest_sha256']:
                    c.write(FULL/'source-handoffs'/(clock.session+'.json'),dict(previous=prior['execution_source_manifest'],
                        current=cfg['execution_source_manifest'],current_sha256=cfg['execution_source_manifest_sha256'],
                        science_modules_unchanged=True,old_stops_preserved=True,
                        effective_activity_base=clock.base,original_contract_base=clock.original_base,
                        activity_origin=os.environ.get('RFD1_ACTIVITY_ORIGIN'),recovery_execution=os.environ.get('RFD1_RECOVERY_EXECUTION')))
                cfg=prior;c.verify_receipt(FULL/'contract-seal.json')
            else:
                c.immutable(FULL/'contract.json',cfg)
                c.seal(FULL/'contract-seal.json',[FULL/'contract.json',c.OUT/'independent-closeout.json',c.OUT/'P0-P2-delivery-acceptance.json',
                    c.OUT/'contract.json',RECOVERY,FULL/'budget/origin.json',c.ROOT/os.environ['RFD1_FULL_MANIFEST']],
                    full_authorized=True,hard_seconds=HARD,gate_seconds=GATE)
            readouts.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
            c.write(FULL/'runtime'/('environment-'+clock.session+'.json'),dict(python=sys.executable,numpy=np.__version__,
                pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,cuda=torch.version.cuda,
                device=torch.cuda.get_device_name(),dtype='CUDA float64',streams=4,concurrency=4,dependencies_changed=False))
        manifest=c.read(c.MANIFEST);barriers=c.Barriers([s['id'] for s in cfg['scopes']],c.ARMS)
        with clock.phase('full-engineering-typed-readers-forward-and-statistics'):
            tests=dict(evaluation=full_eval.synthetic(),forward=full_workflow.synthetic(),statistics=full_stats.synthetic())
            c.require(all(v['passed'] for v in tests.values()),'full synthetic qualification')
            c.write(FULL/'engineering'/('acceptance-'+clock.session+'.json'),tests)
        reader=assets.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row))
        initial=c.read(c.OUT/'P0-P2-timing.json')['scopes'];remaining=list(cfg['scopes'])
        inherited_owned=448;inherited_full_fits=0
        if os.environ.get('RFD1_RECOVERY_EXECUTION'):
            rr=c.auth_json(c.ROOT/os.environ['RFD1_RECOVERY_EXECUTION'],os.environ['RFD1_RECOVERY_EXECUTION_SHA256'],'certified RR1 execution authority')
            reuse=c.auth_json(c.ROOT/rr['reuse_summary'],rr['reuse_summary_sha256'],'certified compatible endpoint partition')
            inherited_owned=accepted_owned_count(cfg)
            c.require(inherited_owned>=reuse['accepted_owned_new_endpoints'],'accepted compatible identities cannot disappear')
            inherited_full_fits=inherited_owned-448
        remaining=[s for s in remaining if not c.fs(c.OUT/'scopes'/s['id']/'complete.json').exists()]
        final_forecast=forecast(clock,remaining,initial)
        with clock.phase('P3-all180-scope-material-risk-and-models'):
            if c.fs(FULL/'models-complete.json').exists():
                c.verify_receipt(FULL/'models-complete.json')
                entries=c.read(FULL/'endpoint-registry.json')['endpoints']
                barriers.seal_models((e['scope_id'],e['arm']) for e in entries)
                timing=c.read(FULL/'model-assembly-timing.json')['scopes']
            else:
                for i,scope in enumerate(cfg['scopes']):
                    c.guard();done=c.OUT/'scopes'/scope['id']/'complete.json'
                    if c.fs(done).exists():result=accepted_scope(scope)
                    else:result=pipeline.run_scope(scope,cfg,reader,manifest)
                    results.append(result);timing.append(result['timing']);session_fits+=result['timing']['new_fits']
                    c.write(FULL/'progress.json',dict(stage='models',completed_scopes=i+1,total_scopes=180,logical_models=21*(i+1),
                        actual_session_new_fits=session_fits,full_cumulative_accepted_new_fits=inherited_full_fits+session_fits,
                        scope_id=scope['id'],activity_seconds=clock.activity()))
                    pending=[s for s in cfg['scopes'][i+1:] if not c.fs(c.OUT/'scopes'/s['id']/'complete.json').exists()]
                    final_forecast=forecast(clock,pending,[*initial,*timing])
                    c.progress('RFD1-full-models',completed=i+1,total=180,scope_id=scope['id'],
                        session_new_fits=session_fits,activity_seconds=clock.activity(),conservative_cumulative_seconds=final_forecast['conservative_cumulative_seconds'])
                c.immutable(FULL/'model-assembly-timing.json',dict(scopes=timing))
                entries=full_workflow.seal_models(cfg,results,barriers)
            c.require(len(entries)==3780 and inherited_owned+session_fits==sum(e['new_scientific_model'] for e in entries),
                'physical new fits plus compatible owned endpoints cover scientific identities once')
        evaluation=full_eval.EvaluationReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row),barriers)
        with clock.phase('P4-post-only-all90720-predictions'):
            predictions=full_workflow.predict_all(cfg,evaluation,entries,barriers)
        with clock.phase('P5-labels-only-after-all-predictions'):
            scored=full_workflow.score_all(cfg,predictions,evaluation,barriers)
        with clock.phase('P5-independent-source-outer-statistical-families'):
            if c.fs(FULL/'statistics/complete.json').exists():
                statistics=c.verify_receipt(FULL/'statistics/complete.json')
            else:statistics=full_stats.run(scored,manifest,FULL/'statistics',c.guard)
            full_workflow.historical_replay(cfg,scored)
        with clock.phase('P5-independent-process-original-risk-and-statistics'):
            command=[sys.executable,'-u',str(c.CODE/'run_full.py'),'--independent']
            if not c.fs(FULL/'independent/complete.json').exists():
                code=subprocess.call(command,cwd=c.ROOT,env=os.environ.copy())
                c.require(code==0,'independent process qualification')
            c.verify_receipt(FULL/'independent/complete.json')
        numeric_reads=[r for r in c._events if r.get('numerical') or r.get('numeric')]
        allowed={'legal-training','source-query-post','source-query-label','actual-H-post','actual-H-label'}
        c.require(all(r.get('data_scope') in allowed for r in numeric_reads),'all full data capabilities accounted')
        evaluation_reads=[];evaluation_logs={}
        for logfile in (c.OUT/'logs').glob('*.jsonl'):
            selected=[]
            with c.fs(logfile).open(encoding='utf-8') as stream:
                for line in stream:
                    record=json.loads(line)
                    if record.get('operation') in ('RFD1_evaluation_post','RFD1_evaluation_label'):
                        selected.append(dict(record,source_log=c.rel(logfile)))
            if selected:
                evaluation_logs[c.rel(logfile)]=c.sha(logfile);evaluation_reads.extend(selected)
        c.require(all(r['global_models_sealed'] and (r['operation']!='RFD1_evaluation_label' or
            r['global_predictions_sealed']) for r in evaluation_reads),'all historical evaluation reads respect global gates')
        c.write(FULL/'evaluation-access-provenance.json',dict(passed=True,events=evaluation_reads,source_logs=evaluation_logs,
            all_recovery_sessions_included=True,original_logs_modified=False))
        summary=dict(status='science_complete',passed=True,models=3780,predictions=90720,scopes=180,
            source_scopes=120,outer_scopes=60,pilot_scopes=28,
            logical_models=3780,new_scientific_models=sum(e['new_scientific_model'] for e in entries),
            actual_session_new_fits=session_fits,full_cumulative_accepted_new_fits=inherited_full_fits+session_fits,
            inherited_accepted_owned_new_models=inherited_owned,old_reused=sum(not e['new_scientific_model'] for e in entries),
            inherited_pilot_new_fits=448,full_authorized=True,dependencies_changed=False,generators_changed=False,
            source_query_post_reads=sum(r.get('data_scope')=='source-query-post' for r in evaluation_reads),
            source_query_label_reads=sum(r.get('data_scope')=='source-query-label' for r in evaluation_reads),
            actual_H_post_reads=sum(r.get('data_scope')=='actual-H-post' for r in evaluation_reads),
            actual_H_label_reads=sum(r.get('data_scope')=='actual-H-label' for r in evaluation_reads),
            actual_H_pre_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            all_models_before_post=True,all_predictions_before_labels=True,independent_replay=True,
            max_original_gradient=max(e['risk_audit']['max_gradient'] for e in entries),
            max_objective_replay_error=max(e['risk_audit']['objective_replay_error'] for e in entries),
            max_gradient_replay_error=max(e['risk_audit']['gradient_replay_error'] for e in entries),
            inherited_activity_seconds=clock.base,original_pilot_activity_seconds=clock.original_base,
            recovery_activity_origin=clock.activity_anchor,
            activity_seconds=clock.activity(),hard_seconds=HARD,gate_seconds=GATE)
        c.write(FULL/'science-summary.json',summary)
        c.seal(FULL/'science-complete.json',[FULL/'science-summary.json',FULL/'models-complete.json',
            FULL/'predictions-complete.json',FULL/'scoring/complete.json',FULL/'statistics/complete.json',
            FULL/'independent/complete.json',FULL/'diagnostics/historical-prediction-replay.json',
            FULL/'evaluation-access-provenance.json'],models=3780,predictions=90720)
        status='science_complete_report_pending'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity())
        c.write(FULL/'stops'/('stop-'+clock.session+'.json'),error)
        c.progress('RFD1-full-stopped',error=error['message'],activity_seconds=clock.activity())
    finally:
        clock.closing=True;gpu=monitor.finish()
        try:
            import torch
            gpu.update(allocated_peak_MiB=torch.cuda.max_memory_allocated()/1024**2,reserved_peak_MiB=torch.cuda.max_memory_reserved()/1024**2)
        except Exception:pass
        c.write(FULL/'runtime'/('gpu-'+clock.session+'.json'),dict(summary=gpu,samples=monitor.rows))
        summary.update(status=status,passed=status=='science_complete_report_pending',activity_seconds=clock.activity(),gpu=gpu,error=error)
        c.write(FULL/'execution-summary.json',summary);c.write(FULL/'timing.json',dict(scopes=timing,phases=clock.phases))
        if status=='science_complete_report_pending':
            try:
                import full_report
                document=full_report.build(summary,statistics,timing,clock.phases,final_forecast)
                c.seal(FULL/'report-complete.json',[document,FULL/'science-complete.json'],report=c.rel(document))
                status='complete'
            except BaseException as exc:
                report_error=dict(message=str(exc),traceback=traceback.format_exc())
                c.write(FULL/'stops'/('report-'+clock.session+'.json'),report_error)
        c.write(FULL/'access-audit.json',dict(events=c._events,source_query_pre_reads=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
            independent_process_log_bound_separately=True))
        c.write(FULL/'final-status.json',dict(status=status,passed=status=='complete',error=error,report_error=report_error,
            activity_seconds=clock.activity(),models=len(entries),full_authorized=True))
        clock.checkpoint('full-'+status)
        c.event(operation='full_log_closed',status=status,activity_seconds=clock.activity())
        if status=='complete':
            try:
                files=[FULL/name for name in ['science-complete.json','report-complete.json','contract-seal.json','execution-summary.json',
                    'timing.json','access-audit.json','final-status.json','models-complete.json','predictions-complete.json',
                    'scoring/complete.json','statistics/complete.json','independent/complete.json']]
                files += [c.OUT/'logs'/(clock.session+'.jsonl'),c.ROOT/os.environ['RFD1_FULL_MANIFEST'],RECOVERY]
                c.seal(FULL/'complete.json',files,status='complete',models=3780,predictions=90720,
                    hard_seconds=HARD,gate_seconds=GATE,activity_seconds_before_seal=clock.activity())
            except BaseException as exc:
                status='science_complete_seal_pending';c.write(FULL/'stops'/('seal-'+clock.session+'.json'),dict(error=str(exc),traceback=traceback.format_exc()))
        c.write(FULL/'budget/final-tail.json',dict(activity_seconds=clock.activity(),hard_seconds=HARD,gate_seconds=GATE,status=status,
            budget_reset=False,original_pilot_records_modified=False))
        print(json.dumps(c.clean(dict(status=status,activity_seconds=clock.activity(),error=error,report_error=report_error,
            report=None if document is None else str(document))),ensure_ascii=False),flush=True)
    return 0 if status=='complete' else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--frozen',action='store_true');p.add_argument('--independent',action='store_true');args=p.parse_args()
    raise SystemExit(independent() if args.independent else execute() if args.frozen else freeze())
