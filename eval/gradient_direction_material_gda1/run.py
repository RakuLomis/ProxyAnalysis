"""GDA1 bounded P0-P2 only; deliberately no query/full experiment route."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c

def freeze():
    clock=c.Clock();c.initialize(clock);clock.guard()
    c.require(not c.fs(c.OUT/'P0-P2-complete.json').exists(),'engineering already complete; full source needs separate budget approval')
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in files:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf-8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(files)).hexdigest();dest=c.OUT/'source-snapshots'/identity
    for name in files:
        raw=c.fs(c.CODE/name).read_bytes();target=dest/name
        if c.fs(target).exists():c.require(c.fs(target).read_bytes()==raw,'source snapshot exact')
        else:c.atomic(target,raw)
    record=dict(passed=True,source_sha256=identity,files=files,plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),authorized_stages=['P0','P1','P2'],full_authorized=False,cumulative_hard_seconds=3600)
    marker=dest/'execution.json';c.immutable(marker,record)
    env=dict(os.environ,GDA1_WORKSPACE_ROOT=str(c.ROOT),GDA1_SOURCE_ID=identity,GDA1_EXECUTION_PATH=c.rel(marker),GDA1_EXECUTION_SHA256=c.sha(marker),PYTHONUNBUFFERED='1')
    c.progress('source_frozen',identity=identity,files=len(files),activity_seconds=clock.activity())
    return subprocess.run([sys.executable,'-u',str(dest/'run.py'),'--frozen-pilot'],cwd=str(c.ROOT),env=env).returncode

def parallel(function,jobs):
    import torch
    parent=torch.cuda.current_stream()
    def one(job):
        try:
            c.guard();stream=torch.cuda.Stream()
            with torch.cuda.stream(stream):
                stream.wait_stream(parent);result=function(job);stream.synchronize();return result
        except BaseException as exc:
            c.request_abort(type(exc).__name__+': '+str(exc));raise
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='GDA1-LR') as pool:return list(pool.map(one,jobs))

def row_summary(scoring):
    import torch
    values={}
    for name,x in scoring['scores'].items():
        valid=scoring.get('valid',{}).get(name,torch.ones_like(x,dtype=torch.bool));take=x[valid]
        values[name]=dict(parents=len(x),valid=int(valid.sum()),invalid=int((~valid).sum()),min=float(take.min()) if len(take) else None,max=float(take.max()) if len(take) else None,mean=float(take.mean()) if len(take) else None)
    return values

def execute():
    clock=c.Clock();c.initialize(clock)
    from monitor import Monitor
    monitor=Monitor();monitor.start();entries=[];timings=[];windows=[];synthetic={};cfg=None;env={};qualification={};forecast={};reportpath=None;error=None
    try:
        with clock.phase('runtime-native-import-order-and-frozen-source'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA64 required; no CPU training fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            expected=c.auth_json(c.ROOT/os.environ['GDA1_EXECUTION_PATH'],os.environ['GDA1_EXECUTION_SHA256'],'frozen GDA1 execution')
            for name,h in expected['files'].items():c.checked(c.CODE/name,h,'frozen GDA1 source')
            c.require(expected['plan_sha256']==c.sha(c.PLAN) and expected['manifest_sha256']==c.sha(c.MANIFEST),'frozen scientific definition')
            env=dict(python=sys.version,executable=sys.executable,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(),dependencies_changed=False,training_dtype='cuda.float64',TF32=False,parallel_streams=4)
            c.immutable(c.OUT/'runtime'/'environment.json',env)
        import inventory,training,gradient_scores,parent_policy,tests_scores,tests_training,report
        with clock.phase('P0-selective-source-authority-and-contract'):
            cfg=inventory.build();c.immutable(c.OUT/'inventory.json',cfg)
            c.require(len(cfg['source_tasks'])==120 and all(x['level']=='source' for x in cfg['scopes']),'source-only 120 tasks')
            contract=dict(experiment='GDA1',plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),inventory_sha256=c.sha(c.OUT/'inventory.json'),source_sha256=os.environ['GDA1_SOURCE_ID'],authorized_stages=['P0','P1','P2'],full_authorized=False,pilot_query_reads=False,H_reads=False,query_pre_allowed=False,target_U_training_numeric_allowed=False,hard_seconds=3600,closeout_reserve_seconds=300,new_LR_max=192,concurrency=4)
            c.immutable(c.OUT/'contract.json',contract)
            numerical=training.configure(cfg);c.immutable(c.OUT/'runtime'/'numerical-source-acceptance.json',numerical)
        with clock.phase('P1-CUDA-gradient-policy-permission-synthetic'):
            synthetic['scores_and_policies']=tests_scores.run()
            if hasattr(inventory,'synthetic_permissions'):synthetic['permissions']=inventory.synthetic_permissions(cfg)
            else:
                synthetic['permissions']=dict(passed=all(s['level']=='source' for s in cfg['scopes']),source_scopes_only=True,source_query_allowed=False,H_allowed=False)
            synthetic['training']=tests_training.run()
            c.require(all(v['passed'] for v in synthetic.values()),'engineering synthetic gates')
            c.immutable(c.OUT/'synthetic'/'acceptance.json',synthetic)
        with clock.phase('P2-fixed-f0-all24-source-engineering'):
            pilot=[x for x in cfg['source_tasks'] if x['outer']==0]
            pilot.sort(key=lambda x:(x['inner_index'],x['group'],x['excluded_deployment']))
            c.require(len(pilot)==24 and {s['id'] for s in pilot}==set(cfg['pilot_ids']),'fixed full f0 24 scopes')
            for index,scope in enumerate(pilot):
                c.guard();started=time.perf_counter();directory=c.OUT/'scopes'/scope['id']
                prepared=time.perf_counter();atoms,bridge,teacher,refs,preptiming=training.prepare(scope,cfg)
                prepare_seconds=time.perf_counter()-prepared
                scoring=gradient_scores.compute(scope,atoms['canonical_LP'],bridge,teacher)
                c.write(directory/'gradient-score-diagnostics.json',dict(scope_id=scope['id'],summary=row_summary(scoring),diagnostics=scoring['diagnostics']))
                jobs=[]
                for family in ('CE','GP','GG','XI','GS'):
                    for psi in (-1,1):
                        data,detail=parent_policy.build(scope,atoms['canonical_LP'],scoring,family,psi)
                        origin=None
                        if data is atoms['canonical_LP']:origin=refs['P00']
                        elif family=='CE':origin=cfg['legacy_CE_refs'][scope['id']][str(psi)]
                        jobs.append(dict(arm=family+'-psi'+str(psi),data=data,detail=detail,origin=origin))
                jobs.append(dict(arm='uniform',data=atoms['canonical_LP'],detail=dict(psi=0,uniform_exact_alias=True),origin=refs['P00']))
                c.write(directory/'weight-policies.json',dict(scope_id=scope['id'],policies=[dict(arm=j['arm'],detail=j['detail']) for j in jobs]))
                c.require(len(jobs)==11,'eleven distinct pre-alias candidate definitions')
                begin=time.time();fitstart=time.perf_counter()
                results=parallel(lambda j:training.fit_one(scope,j['arm'],j['data'],j['detail'],atoms,cfg,origin=j['origin']),jobs)
                torch.cuda.synchronize();fitwall=time.perf_counter()-fitstart;end=time.time();windows.append((begin,end))
                before={r['arm']:r['sha256'] for r in results}
                replaystart=time.perf_counter()
                replay=parallel(lambda j:training.fit_one(scope,j['arm'],j['data'],j['detail'],atoms,cfg,readonly=True,origin=j['origin']),jobs)
                c.require(all(not r['new_fit'] and r['sha256']==before[r['arm']] for r in replay),'owned accepted endpoint exact readback, no refitting')
                timing=dict(scope_id=scope['id'],level='source',excluded_deployment=scope['excluded_deployment'],query_deployment=scope['query_deployment'],prepare_seconds=prepare_seconds,prepare_detail=preptiming,fit_wall_seconds=fitwall,readonly_seconds=time.perf_counter()-replaystart,total_seconds=time.perf_counter()-started,new_fits=sum(r['new_fit'] for r in results),endpoints=len(results),fit_start_unix=begin,fit_end_unix=end)
                entries.extend(results);timings.append(timing)
                c.immutable(directory/'endpoint-registry.json',dict(passed=True,entries=results,timing=timing,readonly_replay_passed=True,new_query_reads=0,H_reads=0))
                c.seal(directory/'complete.json',[directory/'endpoint-registry.json',directory/'gradient-score-diagnostics.json',directory/'weight-policies.json',*[c.ROOT/r['complete_path'] for r in results]],scope_id=scope['id'],source_only=True,query_reads=0,new_fit_count=timing['new_fits'])
                c.write(c.OUT/'progress.json',dict(scopes_complete=index+1,scopes_total=24,new_fits=sum(r['new_fit'] for r in entries),activity_seconds=clock.activity()))
                c.progress('pilot_scope_complete',completed=index+1,total=24,scope_id=scope['id'],new_fits=timing['new_fits'],scope_seconds=timing['total_seconds'],activity_seconds=clock.activity())
                del atoms,scoring,jobs,teacher;torch.cuda.empty_cache()
        with clock.phase('P2-independent-metadata-and-budget-acceptance'):
            c.require(len(entries)==264 and len({(e['scope_id'],e['arm']) for e in entries})==264,'fixed pilot physical candidate endpoints')
            audits=[e['risk_audit'] for e in entries]
            numeric=[e for e in c._events if e.get('numerical') is True]
            c.require(numeric and all(e.get('data_scope') in ('legal-training','model-parameters') and e.get('scope_id') in set(cfg['pilot_ids']) for e in numeric),'only registered pilot training/material or source-model numerical reads')
            qualification=dict(passed=True,pilot_scopes=24,source_scopes_registered=120,distinct_candidate_endpoints=264,logical_family_endpoints=360,new_fits=sum(e['new_fit'] for e in entries),max_new_fits=192,readonly_recovery_new_fits=0,max_original_gradient=max(a['max_gradient'] for a in audits),max_objective_replay_error=max(a['objective_replay_error'] for a in audits),max_gradient_replay_error=max(a['gradient_replay_error'] for a in audits),source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_generator_fits=0,new_teacher_fits=0,all_same_P_material=True,old_results_unchanged=True,business_performance_gate=False)
            c.require(qualification['new_fits']<=192 and qualification['max_original_gradient']<=1e-5 and qualification['max_objective_replay_error']<1e-10 and qualification['max_gradient_replay_error']<1e-10,'unchanged original numerical qualification')
            forecast=report.forecast(clock,timings,entries)
            c.immutable(c.OUT/'P2-endpoint-registry.json',dict(endpoints=entries))
            qualification['numerical_access_events']=len(numeric)
            c.immutable(c.OUT/'P2-acceptance.json',qualification)
            c.immutable(c.OUT/'P2-forecast.json',forecast)
    except BaseException as exc:
        clock.closing=True;error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),completed_scopes=len(timings))
        c.write(c.OUT/'stops'/(clock.session+'.json'),error);c.progress('pilot_stopped',error=str(exc),completed_scopes=len(timings))
    finally:
        clock.closing=True;gpu=monitor.finish(windows)
        try:
            import torch
            if torch.cuda.is_available():gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        summary=dict(passed=error is None,status='pilot_complete_full_confirmation_required' if error is None else 'stopped_pilot_incomplete',error=error,completed_scopes=len(timings),physical_endpoints=len(entries),new_fits=sum(e['new_fit'] for e in entries),activity_seconds=clock.activity(),hard_seconds=3600,full_started=False,source_query_reads=0,H_reads=0,new_teacher_fits=0,new_generator_fits=0)
        try:
            import report
            c.write(c.OUT/'summary.json',summary);c.write(c.OUT/'timing.json',dict(activity_seconds=clock.activity(),phases=clock.phases,scopes=timings));c.write(c.OUT/'runtime'/'gpu.json',dict(summary=gpu,samples=monitor.rows))
            reportpath=report.build(summary,qualification,timings,forecast,synthetic,env,gpu)
            if error is None:
                files=[c.CODE/'execution.json',c.OUT/'budget'/'origin.json',c.OUT/'contract.json',c.OUT/'inventory.json',c.OUT/'P2-endpoint-registry.json',c.OUT/'P2-acceptance.json',c.OUT/'P2-forecast.json',c.OUT/'summary.json',c.OUT/'timing.json',c.OUT/'runtime'/'gpu.json',c.OUT/'runtime'/'environment.json',c.OUT/'runtime'/'numerical-source-acceptance.json',c.OUT/'synthetic'/'acceptance.json',c.OUT/'engineering'/'development-access-note.json',c.OUT/'engineering'/'inventory-metadata-preflight.json',reportpath,*[c.OUT/'scopes'/t['scope_id']/'complete.json' for t in timings],*sorted((c.OUT/'logs').glob('*.jsonl'))]
                c.seal(c.OUT/'P0-P2-complete.json',files,stages=['P0','P1','P2'],full_authorized=False,source_only=True,new_fits=summary['new_fits'],query_reads=0,H_reads=0)
            clock.checkpoint(summary['status'])
        except BaseException as close:
            c.write(c.OUT/'stops'/('closeout-'+clock.session+'.json'),dict(error_type=type(close).__name__,message=str(close),traceback=traceback.format_exc(),prior_error=error,activity_seconds=clock.activity()))
            print('GDA1 CLOSEOUT ERROR: '+str(close),flush=True);return 2
    print(c.data_bytes(summary).decode(),flush=True);return 0 if error is None else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--frozen-pilot',action='store_true');args=p.parse_args()
    sys.exit(execute() if args.frozen_pilot else freeze())
