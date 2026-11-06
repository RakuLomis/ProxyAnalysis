"""GDA1 complete source development only, with no outer/H execution route."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
from copy import deepcopy
import hashlib
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c
from full_runtime import FULL,Clock,forecast

RECOVERY=c.ROOT/'plan/GDA1-full-source-recovery-contract-20261031.md'

def freeze():
    clock=Clock();c.initialize(clock);clock.guard()
    c.require(not c.fs(FULL/'complete.json').exists(),'full source already complete')
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in files:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf-8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(files)).hexdigest();dest=FULL/'source-snapshots'/identity
    for name in files:
        payload=c.fs(c.CODE/name).read_bytes();p=dest/name
        if c.fs(p).exists():c.require(c.fs(p).read_bytes()==payload,'immutable full source snapshot')
        else:c.atomic(p,payload)
    marker=dest/'execution.json'
    c.immutable(marker,dict(passed=True,source_sha256=identity,files=files,plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),recovery_sha256=c.sha(RECOVERY),budget_origin_sha256=c.sha(FULL/'budget/origin.json'),source_only=True,full_source_authorized=True,hard_seconds=7200,gate_seconds=5760))
    env=dict(os.environ,GDA1_WORKSPACE_ROOT=str(c.ROOT),GDA1_FULL_EXECUTION_PATH=c.rel(marker),GDA1_FULL_EXECUTION_SHA256=c.sha(marker),PYTHONUNBUFFERED='1')
    c.progress('full_source_frozen',identity=identity,files=len(files),activity_seconds=clock.activity())
    return subprocess.run([sys.executable,'-u',str(dest/'run_full.py'),'--frozen-full-source'],cwd=str(c.ROOT),env=env).returncode

def common_s4(scope,cfg,reference=None):
    d=deepcopy(reference if reference is not None else cfg['model_refs'][scope['id']]['S4'])
    d.update(scope_id=scope['id'],level='source',arm='S4',accepted=True,new_fit=False,exact_historical_alias=True,common_reference=True)
    return d

def coordinates(scope,value,source_entry=None):
    import torch
    if value is None:
        c.require(source_entry is not None,'certified pilot parameter coordinate source')
        path=c.checked(c.ROOT/source_entry['path'],source_entry['sha256'],'qualified pilot inference coordinate source')
        value=torch.load(path,map_location='cuda',weights_only=True)
        c.event(operation='GDA1_full_pilot_coordinate_source',scope_id=scope['id'],path=source_entry['path'],numerical=True,data_scope='model-parameters',query_reads=0,H_reads=0)
    result={k:value[k] for k in ('mu','scale')}
    c.require(all(x.is_cuda and x.dtype==torch.float64 and x.shape==(167,) and bool(torch.isfinite(x).all()) for x in result.values()) and bool((result['scale']>0).all()),'certified original source coordinate')
    directory=FULL/'scopes'/scope['id'];path=directory/'coordinates.pt';marker=directory/'coordinates.complete.json'
    if c.fs(marker).exists():
        old=c.read(marker);c.require(old['passed'] and old['contract_sha256']==c.sha(FULL/'contract.json'),'same coordinate authorization')
        c.checked(path,old['files'][c.rel(path)],'owned frozen coordinates')
        saved=torch.load(c.fs(path),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved[k],result[k]) for k in result),'exact saved coordinate replay')
    else:
        stream=BytesIO();torch.save(result,stream);c.atomic(path,stream.getvalue());files=[path,FULL/'contract.json']
        if source_entry is not None:files.extend([c.ROOT/source_entry['path'],c.ROOT/source_entry['metadata_path']])
        c.seal(marker,files,scope_id=scope['id'],source_only=True,contract_sha256=c.sha(FULL/'contract.json'),source_parameter=source_entry['path'] if source_entry else None)
    return dict(path=c.rel(path),sha256=c.sha(path),complete=c.rel(marker),complete_sha256=c.sha(marker))

def persist_analysis(result):
    directory=FULL/'analysis';index={}
    c.immutable(directory/'summary.json',result['summary']);c.immutable(directory/'selection.json',result['selection']);c.immutable(directory/'audit.json',result['audit'])
    files=[directory/'summary.json',directory/'selection.json',directory/'audit.json']
    for name,frame in result['tables'].items():
        c.guard();path=directory/'tables'/(name+'.json');csv=directory/'tables'/(name+'.csv')
        c.immutable(path,dict(columns=list(frame),rows=len(frame),records=frame.to_dict('records')))
        c.atomic(csv,frame.to_csv(index=False).encode('utf-8-sig'))
        index[name]=dict(path=c.rel(path),sha256=c.sha(path),csv_path=c.rel(csv),csv_sha256=c.sha(csv),rows=len(frame),columns=list(frame),format='canonical clean JSON records; CSV is human-readable companion')
        files.extend([path,csv])
    c.immutable(directory/'table-index.json',index);files.append(directory/'table-index.json')
    c.seal(directory/'complete.json',files,source_only=True,confirmatory=False,query_reads_by_analysis=0,H_reads=0)
    return index

def independent():
    clock=Clock();c.initialize(clock)
    import pandas as pd
    import independent_source
    cfg=c.read(FULL/'evaluation-inventory.json')
    record=c.read(FULL/'meta/scoring/complete.json')
    for name,h in record['files'].items():c.checked(c.ROOT/name,h,'own sealed source scoring member')
    frame=pd.read_parquet(c.fs(FULL/'meta/scoring/scored.parquet'))
    marker=c.read(FULL/'analysis/complete.json')
    for name,h in marker['files'].items():c.checked(c.ROOT/name,h,'own sealed source analysis member')
    tables={}
    for name,desc in c.read(FULL/'analysis/table-index.json').items():
        data=c.auth_json(c.ROOT/desc['path'],desc['sha256'],'own source analysis table');tables[name]=pd.DataFrame(data['records'],columns=data['columns'])
    result=dict(summary=c.read(FULL/'analysis/summary.json'),selection=c.read(FULL/'analysis/selection.json'),audit=c.read(FULL/'analysis/audit.json'),tables=tables)
    audit=independent_source.run(cfg,frame,result);c.require(audit['passed'],'independent full-source arithmetic')
    c.immutable(FULL/'independent-audit.json',audit)
    c.seal(FULL/'independent-complete.json',[FULL/'independent-audit.json',FULL/'meta/scoring/complete.json',FULL/'analysis/complete.json'],independent_process=True,source_only=True,H_reads=0)
    clock.checkpoint('independent-complete');return 0

def execute():
    clock=Clock();c.initialize(clock)
    from monitor import Monitor
    monitor=Monitor();monitor.start();timings=[];entries=[];windows=[];cfg=None;result=None;reportpath=None;error=None;index={};qualification={}
    try:
        with clock.phase('full-runtime-source-auth-and-native-import'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA64 required, no CPU fit/inference fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            execution=c.auth_json(c.ROOT/os.environ['GDA1_FULL_EXECUTION_PATH'],os.environ['GDA1_FULL_EXECUTION_SHA256'],'frozen full source execution')
            for name,h in execution['files'].items():c.checked(c.CODE/name,h,'frozen full source code')
            c.require(execution['plan_sha256']==c.sha(c.PLAN) and execution['manifest_sha256']==c.sha(c.MANIFEST) and execution['recovery_sha256']==c.sha(RECOVERY),'unchanged full scientific and recovery definitions')
            c.immutable(FULL/'runtime/environment.json',dict(python=sys.version,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(),dtype='cuda.float64',streams=4,TF32=False,dependencies_changed=False))
        import full_reuse,training,gradient_scores,parent_policy,eval_source,analysis_source,full_report
        from run import parallel,row_summary
        with clock.phase('full-source-recovery-contract-and-pilot-qualification'):
            old=c.read(c.OUT/'contract.json');c.checked(c.OUT/'inventory.json',old['inventory_sha256'],'accepted source training capability')
            cfg=c.read(c.OUT/'inventory.json');pilot=full_reuse.pilot_registry(cfg)
            cfg=eval_source.build(cfg)
            cfg.update(full_source_authorized=True,full_authorized=True,source_only=True,authorized_stages=['P3','P4','P5','P6'],actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False)
            c.immutable(FULL/'inventory.json',cfg)
            contract=dict(experiment='GDA1-full-source-v1',source_only=True,full_source_authorized=True,full_authorized=True,scopes=cfg['scopes'],evaluation_entries=cfg['evaluation_entries'],evaluation_fixed=cfg['evaluation_fixed'],inventory_path=c.rel(FULL/'inventory.json'),inventory_sha256=c.sha(FULL/'inventory.json'),plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),recovery_sha256=c.sha(RECOVERY),pilot_final_sha256='b51b08ae5b14ad41cf6228c6bf1165829469950a549cea525070b503f8a17db9',budget_origin_sha256=c.sha(FULL/'budget/origin.json'),hard_seconds=7200,gate_seconds=5760,actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,logical_models=1920,physical_model_definitions=1440,new_fit_max=768,logical_prediction_rows=46080,physical_prediction_rows_max=34560,legacy_prediction_reuse=cfg['legacy_prediction_reuse'])
            c.immutable(FULL/'contract.json',contract)
            full_reuse.configure_full(cfg,dict(path=c.rel(FULL/'contract.json'),sha256=c.sha(FULL/'contract.json')))
            tests=dict(evaluation=eval_source.synthetic(),analysis=analysis_source.synthetic())
            c.require(all(x['passed'] for x in tests.values()),'new full-source barrier and analysis engineering gates')
            c.immutable(FULL/'runtime/new-interface-synthetic.json',tests)
            c.immutable(FULL/'pilot-reuse-registry.json',dict(entries=pilot,source_only=True,new_fits=0))
        forecast(clock,0,timings);coords={};byid={s['id']:s for s in cfg['scopes']}
        with clock.phase('P3-qualified-pilot-model-coordinate-reuse'):
            entries.extend(pilot)
            for sid in cfg['pilot_ids']:
                part=[e for e in pilot if e['scope_id']==sid]
                source=next(e for e in part if e['arm']=='GP-psi-1')
                coords[sid]=coordinates(byid[sid],None,source)
                entries.append(common_s4(byid[sid],cfg))
        with clock.phase('P3-remaining96-source-models'):
            scopes=[s for s in cfg['source_tasks'] if s['id'] not in set(cfg['pilot_ids'])]
            scopes.sort(key=lambda s:(s['outer'],s['inner_index'],s['group'],s['excluded_deployment']))
            c.require(len(scopes)==96,'remaining exactly96 source tasks')
            for i,scope in enumerate(scopes):
                c.guard();started=time.perf_counter();directory=FULL/'scopes'/scope['id'];t=time.perf_counter()
                atoms,bridge,teacher,refs,preptiming=full_reuse.prepare_full(scope,cfg);prep=time.perf_counter()-t
                scoring=gradient_scores.compute(scope,atoms['canonical_LP'],bridge,teacher)
                c.immutable(directory/'gradient-score-diagnostics.json',dict(scope_id=scope['id'],summary=row_summary(scoring),diagnostics=scoring['diagnostics']))
                jobs=[]
                for family in ('CE','GP','GG','XI','GS'):
                    for psi in (-1,1):
                        data,detail=parent_policy.build(scope,atoms['canonical_LP'],scoring,family,psi)
                        origin=refs['P00'] if data is atoms['canonical_LP'] else cfg['legacy_CE_refs'][scope['id']][str(psi)] if family=='CE' else None
                        jobs.append(dict(arm=family+'-psi'+str(psi),data=data,detail=detail,origin=origin))
                jobs.append(dict(arm='uniform',data=atoms['canonical_LP'],detail=dict(psi=0,uniform_exact_alias=True),origin=refs['P00']))
                c.immutable(directory/'weight-policies.json',dict(scope_id=scope['id'],policies=[dict(arm=j['arm'],detail=j['detail']) for j in jobs]))
                begin=time.time();t=time.perf_counter()
                made=parallel(lambda j:full_reuse.fit_one_full(scope,j['arm'],j['data'],j['detail'],atoms,cfg,origin=j['origin']),jobs)
                torch.cuda.synchronize();fitwall=time.perf_counter()-t;end=time.time();windows.append((begin,end));before={e['arm']:e['sha256'] for e in made}
                t=time.perf_counter();replayed=parallel(lambda j:full_reuse.fit_one_full(scope,j['arm'],j['data'],j['detail'],atoms,cfg,readonly=True,origin=j['origin']),jobs)
                c.require(all(not e['new_fit'] and e['sha256']==before[e['arm']] for e in replayed),'full readonly accepted risk replay without retraining')
                readwall=time.perf_counter()-t;coords[scope['id']]=coordinates(scope,atoms)
                timing=dict(scope_id=scope['id'],level='source',prepare_seconds=prep,prepare_detail=preptiming,fit_wall_seconds=fitwall,readonly_seconds=readwall,total_seconds=time.perf_counter()-started,new_fits=sum(e['new_fit'] for e in made),fit_start_unix=begin,fit_end_unix=end)
                entries.extend(made);entries.append(common_s4(scope,cfg,refs['S4']));timings.append(timing)
                c.immutable(directory/'endpoint-registry.json',dict(entries=made,timing=timing,source_only=True,readonly_replay_passed=True))
                c.seal(directory/'complete.json',[directory/'endpoint-registry.json',directory/'parent-bridge.json',directory/'gradient-score-diagnostics.json',directory/'weight-policies.json',c.ROOT/coords[scope['id']]['complete'],*[c.ROOT/e['complete_path'] for e in made]],scope_id=scope['id'],source_only=True,new_fits=timing['new_fits'],query_reads=0,H_reads=0,full_contract_sha256=c.sha(FULL/'contract.json'))
                c.write(FULL/'progress.json',dict(remaining_source_scopes_complete=i+1,total_remaining_scopes=96,pilot_scopes_reused=24,new_fits=sum(e.get('new_fit',False) for e in entries),activity_seconds=clock.activity(),stage='P3'))
                c.progress('full_source_scope_complete',completed=i+1,total=96,scope_id=scope['id'],new_fits=timing['new_fits'],scope_seconds=timing['total_seconds'],activity_seconds=clock.activity())
                if (i+1)%12==0:forecast(clock,i+1,timings)
                del atoms,bridge,teacher,scoring,jobs;torch.cuda.empty_cache()
        with clock.phase('P3-global-model-source-and-coordinate-seals'):
            c.require(len(entries)==1440 and len(coords)==120,'all exact physical candidate/S4 definitions')
            evalcfg=deepcopy(cfg);evalcfg['coordinate_descriptors']=coords
            c.immutable(FULL/'coordinates-index.json',coords);c.immutable(FULL/'evaluation-inventory.json',evalcfg)
            eval_source._model_gate(evalcfg,entries)
            c.immutable(FULL/'P3-model-acceptance.json',dict(passed=True,source_only=True,logical_models=1920,physical_model_definitions=1440,reused_pilot_candidates=264,new_fits=sum(e.get('new_fit',False) for e in entries),pilot_original_new_fits_reused=192,source_query_reads_before_models=0,H_reads=0))
        with clock.phase('P4-global-source-post-predictions'):
            pred=eval_source.infer_all(evalcfg,entries)
        with clock.phase('P5-global-source-labels-and-fixed-development-selection'):
            scored=eval_source.score_all(evalcfg,pred)
            result=analysis_source.analyze(evalcfg,scored)
            diagnostics=[]
            for scope in cfg['source_tasks']:
                directory=(c.OUT if scope['id'] in set(cfg['pilot_ids']) else FULL)/'scopes'/scope['id']
                diagnostics.append(c.read(directory/'gradient-score-diagnostics.json')['diagnostics'])
            if hasattr(analysis_source,'summarize_training_scores'):
                score_summary=analysis_source.summarize_training_scores(diagnostics)
                result['summary']['training_scores']=score_summary['summary'];result['tables'].update(score_summary['tables'])
            index=persist_analysis(result)
        with clock.phase('P6-independent-own-result-replay'):
            child=subprocess.run([sys.executable,str(c.CODE/'run_full.py'),'--independent'],cwd=str(c.ROOT),env=os.environ.copy(),timeout=max(1.,clock.limit-clock.activity()-300))
            c.require(child.returncode==0,'independent source numerical/count/selection replay')
            own=c.read(FULL/'independent-complete.json');c.require(own['passed'],'independent source accepted')
            for name,h in own['files'].items():c.checked(c.ROOT/name,h,'independent accepted source result')
            qualification=dict(passed=True,source_only=True,model_acceptance=c.read(FULL/'P3-model-acceptance.json'),independent=c.read(FULL/'independent-audit.json'),legacy_prediction_reuse=cfg['legacy_prediction_reuse'],full_source_authorized=True,actual_H_authorized=False)
    except BaseException as exc:
        clock.closing=True;error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),new_source_scopes_complete=len(timings),old_results_preserved=True)
        c.write(FULL/'stops'/(clock.session+'.json'),error);c.progress('full_source_stopped',message=str(exc),completed_source_scopes=len(timings))
    finally:
        clock.closing=True;gpu=monitor.finish(windows)
        try:
            import torch
            if torch.cuda.is_available():gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        timing=dict(activity_seconds=clock.activity(),inherited_pilot_seconds=clock.base,hard_seconds=clock.limit,forecast_gate_seconds=clock.gate,phases=clock.phases,new_source_scopes=timings,pilot_reused_scopes=24)
        status=dict(passed=error is None,status='complete' if error is None else 'stopped_full_source_incomplete',error=error,source_only=True,new_source_scopes_complete=len(timings),new_session_fits=sum(e.get('new_fit',False) for e in entries),pilot_reused_new_fits=192,activity_seconds=clock.activity(),H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        try:
            c.write(FULL/'status.json',status);c.write(FULL/'timing.json',timing);c.write(FULL/'runtime/gpu.json',dict(summary=gpu,samples=monitor.rows))
            if error is None:
                import full_report
                reportpath=full_report.build(evalcfg,result,timing,qualification,gpu,artifacts=index)
                c.require(c.fs(reportpath).exists(),'complete report exists before success')
                c.write(FULL/'report-result.json',dict(report_path=c.rel(reportpath),qualification=qualification))
                c.event(operation='GDA1_full_source_closeout',H_reads=0,new_generator_fits=0,new_teacher_fits=0,source_only=True)
                files=[FULL/'contract.json',FULL/'inventory.json',FULL/'evaluation-inventory.json',FULL/'coordinates-index.json',FULL/'pilot-reuse-registry.json',FULL/'P3-model-acceptance.json',FULL/'meta/models-complete.json',FULL/'meta/predictions-complete.json',FULL/'meta/scoring/complete.json',FULL/'analysis/complete.json',FULL/'independent-complete.json',FULL/'status.json',FULL/'timing.json',FULL/'runtime/gpu.json',FULL/'report-result.json',reportpath,c.CODE/'execution.json',RECOVERY,*sorted((c.OUT/'logs').glob('*.jsonl'))]
                c.seal(FULL/'complete.json',files,status='complete',source_only=True,logical_models=1920,predictions=46080,new_session_fits=status['new_session_fits'],pilot_reused_new_fits=192,H_reads=0)
            else:c.write(FULL/'stopped-report.json',dict(status=status,source_result_files_preserved=True,full_complete=False))
            clock.checkpoint(status['status'])
        except BaseException as close:
            failure=dict(error_type=type(close).__name__,message=str(close),traceback=traceback.format_exc(),prior_error=error,activity_seconds=clock.activity(),scientific_results_preserved=True)
            c.write(FULL/'stops'/('closeout-'+clock.session+'.json'),failure);print(c.data_bytes(failure).decode(),flush=True);return 2
    print(c.data_bytes(status).decode(),flush=True);return 0 if error is None else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen-full-source',action='store_true');parser.add_argument('--independent',action='store_true');args=parser.parse_args()
    raise SystemExit(independent() if args.independent else execute() if args.frozen_full_source else freeze())
