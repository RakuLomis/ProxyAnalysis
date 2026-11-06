"""MFP1 fixed full-source scheduler: fit, seal, infer, seal, then score."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
from pathlib import Path
import subprocess
import sys
import threading
import time
import traceback
import common as c
import full_runtime

FULL=c.OUT/os.environ.get('MFP1_FULL_NAMESPACE','full')
ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
KAPPAS=(1,10,100)

def freeze():
    clock=full_runtime.Clock();c.initialize(clock);clock.guard()
    c.require(not c.fs(FULL/'complete.json').exists(),'full source already complete')
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in files:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf-8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(files)).hexdigest();directory=FULL/'source-snapshots'/identity
    for name in files:
        payload=c.fs(c.CODE/name).read_bytes();target=directory/name
        if c.fs(target).exists():c.require(c.fs(target).read_bytes()==payload,'frozen full source readback')
        else:c.atomic(target,payload)
    record=dict(passed=True,experiment='MFP1-full-source',source_sha256=identity,files=files,
        plan_sha256=c.sha(c.PLAN),full_source_authorized=True,actual_H_authorized=False,
        recovery_contract_sha256=c.sha(c.ROOT/os.environ.get('MFP1_RECOVERY_PLAN','plan/MFP1-full-source-recovery-contract-20261101.md')),
        hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,
        full_namespace=FULL.name,
        forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
        budget_authorization=c.read(FULL/'budget/origin.json').get('budget_authorization'))
    path=directory/'execution.json';c.immutable(path,record)
    env=dict(os.environ,MFP1_WORKSPACE_ROOT=str(c.ROOT),MFP1_OUTPUT_RELATIVE=c.rel(c.OUT),
        MFP1_DOCUMENT_RELATIVE=c.rel(c.DOC),MFP1_FULL_SOURCE_ID=identity,
        MFP1_FULL_EXECUTION_PATH=c.rel(path),MFP1_FULL_EXECUTION_SHA256=c.sha(path),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
    c.progress('full_source_frozen',source_sha256=identity,files=len(files),activity_seconds=clock.activity())
    code=subprocess.run([sys.executable,'-u',str(directory/'run_full.py'),'--frozen-full'],cwd=str(c.ROOT),env=env).returncode
    if code:return code
    clock.closing=True
    try:
        verification=subprocess.run([sys.executable,str(directory/'verify_full.py')],cwd=str(c.ROOT),env=env,
            capture_output=True,text=True,encoding='utf-8',timeout=min(300.,max(1.,clock.limit-clock.activity()-30)))
    except BaseException as exc:
        c.write(FULL/'stops'/('independent-launch-'+clock.session+'.json'),dict(error_type=type(exc).__name__,message=str(exc),
            scientific_complete_kept=True,new_training=0,activity_seconds=clock.activity()))
        return 2
    if verification.returncode:
        c.write(FULL/'stops'/('independent-closeout-'+clock.session+'.json'),dict(error_type='IndependentCloseoutFailure',
            stdout=verification.stdout,stderr=verification.stderr,scientific_complete_kept=True,new_training=0,activity_seconds=clock.activity()))
        c.write(FULL/'finalize-status.json',dict(passed=False,status='science_complete_independent_closeout_pending',new_training=0,H_reads=0))
        return 2
    value=__import__('json').loads(verification.stdout);c.require(value['passed'],'positive independent full-source verification')
    c.immutable(FULL/'independent-closeout.json',value)
    scientific=c.read(FULL/'complete.json');original=c.ROOT/scientific['report'];report=c.DOC/'complete-source-design-results-report-verified.md'
    appendix='\n\n## 独立只读结项验收\n\n```json\n'+c.data_bytes(value).decode()+'```\n'
    c.atomic(report,(c.fs(original).read_text(encoding='utf-8')+appendix).encode('utf-8'))
    c.immutable(FULL/'finalize-status.json',dict(passed=True,status='complete_verified_source_only',new_training=0,H_reads=0,
        report=c.rel(report),activity_seconds=clock.activity()))
    c.seal(FULL/'verified-complete.json',[FULL/'complete.json',FULL/'independent-closeout.json',FULL/'finalize-status.json',report],
        source_only=True,actual_H_allowed=False,report=c.rel(report),activity_seconds=clock.activity())
    c.progress('full_source_complete_verified',report=c.rel(report),activity_seconds=clock.activity(),actual_H_reads=0)
    return 0

def save_frame(path,frame):
    stream=BytesIO();frame.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())

def parallel(function,jobs):
    import torch
    parent=torch.cuda.current_stream()
    def invoke(job):
        try:
            c.guard();stream=torch.cuda.Stream()
            with torch.cuda.stream(stream):
                stream.wait_stream(parent);value=function(job);stream.synchronize();return value
        except BaseException as exc:
            c.request_abort(type(exc).__name__+': '+str(exc));raise
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='MFP1-full-NR2') as pool:return list(pool.map(invoke,jobs))

def _registries(local,off):
    c.require(len(local)==4320 and len(off)==480,'complete4320 local/480 OFF definitions')
    c.require(all(e.get('accepted') and e.get('full_authorized') for e in local+off),'all logical endpoints have explicit full authority')
    directory=FULL/'models'
    for name,values in [('local-registry.json',local),('off-registry.json',off),('endpoint-registry.json',local+off)]:
        c.immutable(directory/name,dict(passed=True,endpoints=values,full_source_authorized=True,H_reads=0))
    files=[FULL/'contract.json',FULL/'inventory.json',directory/'local-registry.json',directory/'off-registry.json',directory/'endpoint-registry.json']
    for e in local+off:
        files.extend([c.ROOT/e['path'],c.ROOT/e['metadata_path'],c.ROOT/e['complete_path']])
        d=e['coordinate_descriptor'];files.extend([c.ROOT/d['path'],c.ROOT/d['metadata_path']])
        if e['kappa']:
            files.extend([c.ROOT/e['basis_path'],c.ROOT/e['basis_metadata_path']])
    files=list(dict.fromkeys(files))
    c.seal(directory/'complete.json',files,source_only=True,local_endpoints=4320,off_endpoints=480,total=4800,
        contract_sha256=c.sha(FULL/'contract.json'),
        local_registry=dict(path=c.rel(directory/'local-registry.json'),sha256=c.sha(directory/'local-registry.json')),
        off_registry=dict(path=c.rel(directory/'off-registry.json'),sha256=c.sha(directory/'off-registry.json')),
        registry_path=c.rel(directory/'endpoint-registry.json'),H_reads=0,query_reads=0)
    c.event(operation='MFP1_global_source_models_sealed',models=4800,H_reads=0,numerical=False)

def infer(cfg,local,off,barriers,reader):
    import numpy as np
    import pandas as pd
    import torch
    import local_basis,convex_head as head,source_query
    byscope={s['id']:[] for s in cfg['source_tasks']}
    for e in local+off:byscope[e['scope_id']].append(e)
    parts=[];files=[];coordinate_seen={}
    for i,scope in enumerate(cfg['source_tasks']):
        c.guard();sid=scope['id'];models=byscope[sid];c.require(len(models)==40,'each scope36 LOCAL +4 OFF')
        raw=reader.post(scope);visits=raw['visit_ids'];d=models[0]['coordinate_descriptor']
        c.event(operation='full_source_inference_coordinates_open',scope_id=sid,path=d['path'],numerical=True,
            data_scope='accepted-coordinates',H_reads=0,query_pre_reads=0,source_query_labels_read=False)
        coordinates=torch.load(c.checked(c.ROOT/d['path'],d['sha256'],'frozen source-only preprocessing'),map_location='cuda',weights_only=True)
        x=(raw['x']-coordinates['mu'])/coordinates['scale'];c.require(torch.isfinite(x).all(),'finite frozen query coordinate')
        basis_cache={};features_cache={};rows=[]
        for e in sorted(models,key=lambda e:(e['arm'],e['seed'],e['kappa'])):
            c.guard();c.require(e['coordinate_descriptor']==d,'all source candidates share exact frozen preprocessing')
            path=c.checked(c.ROOT/e['path'],e['sha256'],'globally sealed source classifier')
            c.event(operation='full_source_classifier_inference_open',scope_id=sid,path=e['path'],
                numerical=True,data_scope='model-parameters',H_reads=0,query_pre_reads=0,global_models_sealed=True)
            state=torch.load(path,map_location='cuda',weights_only=True)
            if e['kappa']==0:features=x.new_empty((24,0))
            else:
                seed=e['seed']
                if seed not in basis_cache:
                    c.event(operation='full_source_inference_basis_open',scope_id=sid,path=e['basis_path'],
                        numerical=True,data_scope='accepted-basis',H_reads=0,query_pre_reads=0,global_models_sealed=True)
                    basis_cache[seed]=torch.load(c.checked(c.ROOT/e['basis_path'],e['basis_sha256'],'globally sealed local basis'),map_location='cuda',weights_only=True)
                    features_cache[seed]=local_basis.transform(x,basis_cache[seed])
                features=features_cache[seed]
            logits=head.predict(state,x,features);c.require(logits.is_cuda and logits.dtype==torch.float64 and torch.isfinite(logits).all(),'finite CUDA64 source logits')
            values=logits.detach().cpu().numpy()
            for index,visit in enumerate(visits):
                rows.append(dict(scope_id=sid,arm=e['arm'],seed=int(e['seed']),kappa=int(e['kappa']),visit_id=visit,
                    role_target=scope['excluded_deployment'],query_deployment=scope['query_deployment'],
                    outer=scope['outer'],group=scope['group'],inner_index=scope['inner_index'],
                    **{f'logit_{j}':float(values[index,j]) for j in range(6)}))
        frame=pd.DataFrame(rows);c.require(len(frame)==960,'scope label-free40×24 prediction grid')
        directory=FULL/'predictions'/sid;path=directory/'logits.parquet';save_frame(path,frame)
        c.seal(directory/'complete.json',[path,FULL/'models/complete.json'],scope_id=sid,rows=960,labels_read=False,source_only=True,H_reads=0)
        parts.append(frame);files.append(path)
        if (i+1)%12==0:c.progress('source_predictions_complete',scopes=i+1,total=120,rows=sum(len(p) for p in parts))
        del state,basis_cache,features_cache,raw,x;torch.cuda.empty_cache()
    result=pd.concat(parts,ignore_index=True);c.require(len(result)==115200,'all source logits before labels')
    path=FULL/'predictions/raw-logits.parquet';save_frame(path,result)
    c.seal(FULL/'predictions/complete.json',[*files,path,FULL/'models/complete.json'],source_only=True,rows=115200,labels_read=False,
        models_complete_sha256=c.sha(FULL/'models/complete.json'),prediction_frame_sha256=source_query.frame_signature(result),
        prediction_files=[c.rel(p) for p in files],H_reads=0)
    barriers.seal_predictions(result)
    return result

def score_and_report(cfg,raw,barriers,reader,engineering):
    import pandas as pd
    import full_evaluate,full_report
    labels=[]
    for scope in cfg['source_tasks']:
        ids=list(dict.fromkeys(raw.loc[raw.scope_id.eq(scope['id']),'visit_id'].astype(str)))
        frame=reader.labels(scope,ids).copy();frame['scope_id']=scope['id']
        frame['content_key']=frame['content_id'].astype(str)
        frame['true_class']=frame['label_id'].map(dict(zip(cfg['labels'],range(6)))).astype('int64')
        labels.append(frame[['scope_id','visit_id','content_key','true_class','is_U']])
    truth=pd.concat(labels,ignore_index=True);c.require(len(truth)==2880,'source120×24 score-only truth')
    enriched=raw.merge(truth,on=['scope_id','visit_id'],how='left',validate='many_to_one',sort=False)
    scored=full_evaluate.score(enriched,cfg)
    path=FULL/'scoring/scored.parquet';save_frame(path,scored)
    selected=full_evaluate.selection(scored,cfg);c.immutable(FULL/'policy/selection.json',selected)
    result=full_evaluate.evaluate(scored,cfg,selected);summary=result['summary'];tables=result['tables']
    paths=[]
    for name,frame in tables.items():
        target=FULL/'statistics'/(name+'.csv');c.atomic(target,frame.to_csv(index=False).encode('utf-8'));paths.append(target)
    c.immutable(FULL/'statistics/summary.json',summary)
    c.seal(FULL/'scoring/complete.json',[path,FULL/'predictions/complete.json',FULL/'policy/selection.json',
        FULL/'statistics/summary.json',*paths],source_only=True,rows=115200,actual_H_reads=0,
        predictions_complete_sha256=c.sha(FULL/'predictions/complete.json'),
        selection_path=c.rel(FULL/'policy/selection.json'),logical_endpoints=4800)
    doc=full_report.build(summary,tables,selected,engineering)
    target=c.DOC/'complete-source-design-results-report.md';c.atomic(target,doc.encode('utf-8'))
    return summary,target

def execute():
    clock=full_runtime.Clock();c.initialize(clock)
    from monitor import Monitor
    monitor=Monitor();monitor.start();windows=[];timings=[];accepted={};offs={};lock=threading.RLock();error=None;cfg=None;summary=None;report_path=None;train=None
    try:
        with clock.phase('full-runtime-native-import-and-frozen-authority'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA64 full-source training required')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            source=c.auth_json(c.ROOT/os.environ['MFP1_FULL_EXECUTION_PATH'],os.environ['MFP1_FULL_EXECUTION_SHA256'],'frozen full source execution')
            for name,h in source['files'].items():c.checked(c.CODE/name,h,'frozen full pipeline source')
            c.require(source['plan_sha256']==c.sha(c.PLAN),'unchanged MFP1 plan')
            c.immutable(FULL/'runtime/environment.json',dict(python=sys.version,torch=str(torch.__version__),numpy=np.__version__,pandas=pd.__version__,
                pyarrow=pa.__version__,CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(),dtype='cuda.float64',TF32=False,
                source_sha256=source['source_sha256'],dependencies_changed=False,streams=4))
        import full_reuse,full_inventory,full_training as train,source_query,full_evaluate
        with clock.phase('full-source-contract-pilot-reuse-and-query-metadata'):
            pilot_root=c.verify_receipt(c.OUT/'P0-P2-complete.json')
            d=c.read(c.OUT/'contract.json');base=c.auth_json(c.OUT/'inventory.json',d['inventory_sha256'],'certified original source training capability')
            reuse=full_reuse.certify_pilot(base,c.guard);pilots=full_reuse.pilot_candidates(base,c.guard);bases=full_reuse.pilot_basis(base,c.guard)
            recovery_proof=None
            namespace=os.environ.get('MFP1_FULL_NAMESPACE','full')
            if namespace in ('full-r1','full-r2','full-r3'):
                import importlib
                recovery=importlib.import_module({'full-r1':'recovery','full-r2':'recovery_r2','full-r3':'recovery_r3'}[namespace])
                recovered=recovery.certify_current(dict(path=os.environ['MFP1_FULL_EXECUTION_PATH'],sha256=os.environ['MFP1_FULL_EXECUTION_SHA256']))
                pilots=recovered['scientific_map'];bases=recovered['basis_map'];recovery_proof=recovered['proof']
                c.immutable(FULL/'recovery/current-scientific-reuse.json',recovery_proof)
            proposal=dict(experiment='MFP1-full-source',full_source_authorized=True,full_authorized=True,source_only=True,
                source_tasks=base['source_tasks'],actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
                target_U_training_numeric_allowed=False,hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,
                full_namespace=namespace,budget_authorization=c.read(FULL/'budget/origin.json').get('budget_authorization'),
                forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
                inherited_activity_seconds=clock.base,seeds=list(SEEDS),kappas=list(KAPPAS),arms=list(ARMS),
                pilot_complete=dict(path=c.rel(c.OUT/'P0-P2-complete.json'),sha256=c.sha(c.OUT/'P0-P2-complete.json')),
                pilot_verification=dict(path=c.rel(c.OUT/'independent-closeout.json'),sha256=c.sha(c.OUT/'independent-closeout.json')),
                plan_sha256=c.sha(c.PLAN),source_sha256=source['source_sha256'],new_fit_max=4320-len(pilots),pilot_reuse_candidates=len(pilots),
                recovery_contract_sha256=source['recovery_contract_sha256'],
                primary_aggregation='pool2inner-within-policy-group-mask;equal3mask;equal20groups;mean3seed',
                actual_input_view_gating=True,lambda_x=.0025,tau=0.,old_psi_frozen=True,streams=4,
                global_models_before_query=True,global_predictions_before_labels=True,query_evaluation_level='source-development-only')
            if recovery_proof is not None:
                proposal.update(recovery_proof_path=c.rel(FULL/'recovery/current-scientific-reuse.json'),
                    recovery_proof_sha256=c.sha(FULL/'recovery/current-scientific-reuse.json'),
                    original_pilot_candidates=72,stopped_full_scientific_reuse=len(pilots)-72,
                    execution_cost_certificate_sha256=c.sha(FULL/'recovery/execution-cost-certificate.json'))
            cfg=full_inventory.build(base,proposal)
            c.immutable(FULL/'inventory.json',cfg)
            proposal.update(evaluation_entries=cfg['evaluation_entries'],evaluation_fixed=cfg['evaluation_fixed'],
                query_capability_sha256=cfg['query_capability_sha256'],inventory_path=c.rel(FULL/'inventory.json'),inventory_sha256=c.sha(FULL/'inventory.json'))
            c.immutable(FULL/'contract.json',proposal);c.immutable(FULL/'pilot-reuse-certificate.json',reuse)
            training_acceptance=train.configure(base,proposal,pilots,bases,source)
            c.immutable(FULL/'runtime/training-source-acceptance.json',training_acceptance)
            synthetic=dict(query_barriers=source_query.synthetic(),scoring=full_evaluate.synthetic_end_to_end())
            c.immutable(FULL/'synthetic/acceptance.json',synthetic)
            accepted.update({key:dict(value,new_fit=False,reused_pilot=True,full_authorized=False,
                pilot_original_new_fit=value['new_fit']) for key,value in pilots.items()})
            full_runtime.forecast(clock,base,list(accepted.values()),timings,stage='training')
        with clock.phase('all120-source-models'):
            pilot_ids=set(base['pilot_ids'])
            scopes=sorted(base['source_tasks'],key=lambda s:(s['id'] not in pilot_ids,s['outer'],s['excluded_deployment'],s['group'],s['inner_index']))
            for i,scope in enumerate(scopes):
                c.guard();started=time.perf_counter();loaded,prepare_seconds=train.prepare(scope)
                scope_off=[train.off(scope,loaded,arm) for arm in ARMS]
                for e in scope_off:offs[(e['scope_id'],e['arm'])]=e
                material={arm:train.fingerprint(loaded['risks'][arm]) for arm in ARMS}
                jobs=[];basis_seconds=0.;basis_records=[]
                for seed in SEEDS:
                    value,record,audit,duration=train.basis(scope,loaded,seed);basis_seconds+=duration;basis_records.append(record)
                    for arm in ARMS:
                        data=loaded['risks'][arm];features=local_features(data['x'],value)
                        for kappa in KAPPAS:jobs.append(dict(arm=arm,seed=seed,kappa=kappa,data=data,features=features,basis_record=record,material_fp=material[arm]))
                def invoke(job):
                    e=train.fit_one(scope,job,loaded)
                    key=(e['scope_id'],e['arm'],e['seed'],e['kappa'])
                    with lock:
                        accepted[key]=e
                        c.write(FULL/'progress.json',dict(stage='training',completed_scopes=i,source_scopes=120,
                            accepted_unique_candidates=len(accepted),full_authorized_candidates=sum(bool(v.get('full_authorized')) for v in accepted.values()),
                            new_fits=sum(bool(v.get('new_fit')) for v in accepted.values()),pilot_reused=sum(bool(v.get('reused_pilot')) for v in accepted.values()),
                            activity_seconds=clock.activity(),H_reads=0))
                    return e
                begin=time.time();t=time.perf_counter();values=train.parallel(invoke,jobs);torch.cuda.synchronize();fit_wall=time.perf_counter()-t;windows.append((begin,time.time()))
                c.require(len(values)==36 and all(e['full_authorized'] for e in values),'all36 full-authorized source candidates')
                new=[e for e in values if e['new_fit']]
                timing=dict(scope_id=scope['id'],excluded_deployment=scope['excluded_deployment'],query_deployment=scope['query_deployment'],
                    prepare_seconds=prepare_seconds,basis_seconds=basis_seconds,fit_wall_seconds=fit_wall,total_seconds=time.perf_counter()-started,
                    new_fit_count=len(new),pilot_reused=sum(e['reused_pilot'] for e in values),optimizer_seconds_sum=sum(e['optimizer_seconds'] for e in new))
                timings.append(timing);directory=FULL/'scopes'/scope['id']
                c.immutable(directory/'endpoint-registry.json',dict(passed=True,local_endpoints=values,OFF_endpoints=scope_off,basis=basis_records,timing=timing))
                c.seal(directory/'complete.json',[directory/'endpoint-registry.json',directory/'risk-audit.json',
                    *[c.ROOT/e['complete_path'] for e in values+scope_off]],scope_id=scope['id'],source_only=True,local_endpoints=36,off_endpoints=4,H_reads=0)
                c.progress('full_source_scope_complete',completed=i+1,total=120,scope_id=scope['id'],new_fits=len(new),pilot_reused=timing['pilot_reused'],
                    total_new_fits=sum(bool(e.get('new_fit')) for e in accepted.values()),scope_seconds=timing['total_seconds'],activity_seconds=clock.activity())
                full_runtime.forecast(clock,base,list(accepted.values()),timings,stage='training')
                train.risk_adapter.clear_cache();del loaded,jobs,value,data,features,invoke
                train.scope_cleanup(scope['id'])
            local=sorted(accepted.values(),key=lambda e:(e['scope_id'],e['arm'],e['seed'],e['kappa']));off=sorted(offs.values(),key=lambda e:(e['scope_id'],e['arm']))
            _registries(local,off)
        with clock.phase('global-sealed-models-source-post-inference'):
            barriers=source_query.Barriers(cfg);barriers.seal_models(local,off)
            reader=source_query.EvaluationReader(cfg,barriers)
            raw=infer(cfg,local,off,barriers,reader)
        with clock.phase('sealed-source-predictions-label-score-select-report'):
            engineering=dict(local_candidates=4320,OFF_logical_endpoints=480,new_fits=sum(e['new_fit'] for e in local),
                reused_pilot=sum(e['reused_pilot'] for e in local),zero_rank_aliases=sum(e.get('zero_rank_alias',False) for e in local),
                reused_scientific_candidates=len(pilots),original_pilot_candidates=72,prior_full_scientific_fits=len(pilots)-72,
                inherited_activity_seconds=clock.base,activity_before_scoring=clock.activity(),hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,
                forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
                H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,scope_timings=timings)
            summary,report_path=score_and_report(cfg,raw,barriers,reader,engineering)
    except BaseException as exc:
        clock.closing=True;error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            numeric_failure=getattr(exc,'mfp1_numeric_failure',None),activity_seconds=clock.activity(),complete_scopes=len(timings),
            accepted_candidates=len(accepted),own_full_authorized_candidates=sum(bool(e.get('full_authorized')) for e in accepted.values()),old_results_preserved=True)
        c.write(FULL/'stops'/(clock.session+'.json'),error);c.progress('full_source_stopped',error=str(exc),completed_scopes=len(timings))
    finally:
        clock.closing=True
        if train is not None:
            try:train.close_resources()
            except BaseException as resource_error:
                if error is None:error=dict(error_type=type(resource_error).__name__,message=str(resource_error),phase='resource-closeout')
                c.event(operation='MFP1_resource_closeout',passed=False,error=str(resource_error),H_reads=0)
        gpu=monitor.finish(windows)
        try:
            import torch
            if torch.cuda.is_available():gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        state=dict(passed=error is None,status='source_complete_H_not_opened' if error is None else 'stopped_source_incomplete',error=error,
            completed_scopes=len(timings),unique_candidates=len(accepted),full_authorized_candidates=sum(bool(e.get('full_authorized')) for e in accepted.values()),
            new_fits=sum(bool(e.get('new_fit')) for e in accepted.values()),pilot_reused=sum(bool(e.get('reused_pilot')) for e in accepted.values()),
            activity_seconds=clock.activity(),hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,actual_H_reads=0,actual_H_pre_reads=0,
            query_pre_reads=0,target_U_training_numeric_reads=0,full_namespace=FULL.name,
            forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
            budget_authorization=c.read(FULL/'budget/origin.json').get('budget_authorization'))
        try:
            c.write(FULL/'final-status.json',state);c.write(FULL/'timing.json',dict(activity_seconds=clock.activity(),phases=clock.phases,scopes=timings))
            c.write(FULL/'runtime/gpu.json',dict(summary=gpu,samples=monitor.rows))
            events=[e for e in c._events if e.get('numerical') is True]
            permissions=dict(passed=error is None,actual_H_reads=0,actual_H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
                source_query_post_reads=sum(e.get('data_scope')=='source-query-post' for e in events),
                source_query_label_reads=sum(e.get('data_scope')=='source-query-label' for e in events),
                models_sealed_before_query=error is None,predictions_sealed_before_labels=error is None,numeric_events=events,
                old_stops_and_audit_gaps_preserved=True)
            c.write(FULL/'permissions.json',permissions)
            if error is None:
                appendix='\n\n## 最终CUDA与活动预算\n\n```json\n'+c.data_bytes(dict(GPU=gpu,
                    activity_seconds=clock.activity(),inherited_activity_seconds=clock.base,
                    hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,
                    forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
                    above_threshold_forecast_count=sum(e.get('stage')=='full_source_forecast' and e.get('passed') is False for e in c._events),
                    numerical_qualification=dict(max_gradient=max(e['risk_audit']['max_gradient'] for e in accepted.values()),
                        max_objective_replay=max(e['risk_audit']['objective_replay_error'] for e in accepted.values()),
                        max_gradient_replay=max(e['risk_audit']['gradient_replay_error'] for e in accepted.values())),
                    actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)).decode()+'```\n'
                c.atomic(report_path,(c.fs(report_path).read_text(encoding='utf-8')+appendix).encode('utf-8'))
                c.immutable(FULL/'budget-handoff-complete.json',dict(passed=True,activity_seconds=clock.activity(),hard_seconds=clock.limit,
                    forecast_gate_seconds=clock.gate,activity_closed_unix=time.time(),waiting_counts_as_activity=False,H_reads=0,
                    forecast_mode=clock.budget_policy.get('forecast_mode','stop'),
                    full_namespace=FULL.name,budget_authorization=c.read(FULL/'budget/origin.json').get('budget_authorization')))
                c.event(operation='MFP1_full_source_closeout',H_reads=0,new_training=0)
                c.seal(FULL/'complete.json',[
                    FULL/'contract.json',FULL/'inventory.json',FULL/'models/complete.json',FULL/'models/endpoint-registry.json',
                    FULL/'predictions/complete.json',FULL/'scoring/complete.json',FULL/'policy/selection.json',FULL/'statistics/summary.json',
                    FULL/'final-status.json',FULL/'timing.json',FULL/'runtime/gpu.json',FULL/'permissions.json',FULL/'budget-handoff-complete.json',
                    FULL/'pilot-reuse-certificate.json',report_path,c.ROOT/os.environ['MFP1_FULL_EXECUTION_PATH'],c.OUT/'logs'/(clock.session+'.jsonl')],
                    source_only=True,full_source_authorized=True,actual_H_allowed=False,models_complete_path=c.rel(FULL/'models/complete.json'),
                    predictions_complete_path=c.rel(FULL/'predictions/complete.json'),scores_complete_path=c.rel(FULL/'scoring/complete.json'),
                    registry_path=c.rel(FULL/'models/endpoint-registry.json'),selection_path=c.rel(FULL/'policy/selection.json'),
                    permissions_path=c.rel(FULL/'permissions.json'),budget_path=c.rel(FULL/'budget-handoff-complete.json'),
                    report=c.rel(report_path),logical_endpoints=4800,logical_predictions=115200,activity_seconds=clock.activity())
            clock.checkpoint(state['status'])
        except BaseException as close:
            c.write(FULL/'stops'/('closeout-'+clock.session+'.json'),dict(message=str(close),traceback=traceback.format_exc(),prior_error=error))
            print('MFP1 FULL CLOSEOUT ERROR '+str(close),flush=True);return 2
    print(c.data_bytes(state).decode(),flush=True);return 0 if error is None else 1

def local_features(x,basis):
    import local_basis
    return local_basis.transform(x,basis)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--frozen-full',action='store_true');args=p.parse_args()
    raise SystemExit(execute() if args.frozen_full else freeze())
