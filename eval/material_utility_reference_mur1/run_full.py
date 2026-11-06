"""MUR1 full authorized META development followed by global outer-H evaluation."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import hashlib
import json
import subprocess
import sys
import time
import traceback
import common as c
from full_runtime import FULL,Clock,forecast

PILOT_SHA='c5ffd45f71109ec05e3d64176823224d39d830b414c34226f39586c41dd0b1bf'
RECOVERY=c.ROOT/'plan/MUR1-full-recovery-contract-20261031.md'

def freeze():
    clock=Clock();clock.guard()
    c.require(not c.fs(FULL/'complete.json').exists(),'full already complete; do not run again')
    source={p.name:c.sha(p) for p in c.CODE.glob('*.py')};digest=hashlib.sha256(c.data_bytes(source)).hexdigest()
    dest=FULL/'source-snapshots'/digest
    for name,h in source.items():
        p=dest/name
        if c.fs(p).exists():c.require(c.sha(p)==h,'immutable full source snapshot')
        else:c.atomic(p,(c.CODE/name).read_bytes())
    p=dest/'execution.json';c.immutable(p,dict(passed=True,files=source,snapshot=c.rel(dest),plan_sha256=c.sha(c.PLAN),arm_manifest_sha256=c.sha(c.MANIFEST),recovery_sha256=c.sha(RECOVERY),budget_origin_sha256=c.sha(FULL/'budget/origin.json'),full_authorized=True,hard_seconds=28800,gate_seconds=23040))
    env=dict(os.environ,MUR1_WORKSPACE_ROOT=str(c.ROOT),MUR1_FULL_EXECUTION_PATH=c.rel(p),MUR1_FULL_EXECUTION_SHA256=c.sha(p),PYTHONUNBUFFERED='1')
    return subprocess.call([sys.executable,'-u',str(c.fs(dest/'run_full.py')),'--frozen-full'],env=env,cwd=c.ROOT)

def inventory_and_contract():
    import full_eval
    pilot=c.auth_json(c.OUT/'P0-P2-complete.json',PILOT_SHA,'pinned accepted MUR1 engineering pilot')
    c.require(pilot['passed'] and pilot['models_new']==132,'accepted MUR1 pilot132')
    for key,h in pilot['files'].items():c.checked(c.ROOT/key,h,'pilot completed direct member')
    invkey=c.rel(c.OUT/'inventory.json');cfg=c.auth_json(c.OUT/'inventory.json',pilot['files'][invkey],'accepted closed training inventory')
    verified=c.read(c.OUT/'verified-closeout-complete.json')
    c.require(verified['passed'] and verified['files'].get(c.rel(c.OUT/'P0-P2-complete.json'))==PILOT_SHA,'verified pilot closeout parent')
    for key,h in verified['files'].items():c.checked(c.ROOT/key,h,'verified engineering closeout member')
    origin=c.read(FULL/'budget/origin.json');c.checked(c.ROOT/origin['pilot_budget_path'],origin['pilot_budget_sha256'],'inherited final pilot budget')
    inherited=c.read(c.ROOT/origin['pilot_budget_path']);c.require(inherited['activity_seconds']==origin['inherited_activity_seconds'],'exact inherited pilot cost')
    cfg.update(full_authorized=True,authorized_stages=['P3','P4','P5'],workspace_root=str(c.ROOT),actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False)
    cfg['pilot_scope_receipts']={}
    for sid in cfg['pilot_ids']:
        p=c.OUT/'scopes'/sid/'complete.json';key=c.rel(p)
        c.require(key in pilot['files'],'all24 accepted pilot scope receipts')
        cfg['pilot_scope_receipts'][sid]=dict(path=key,sha256=pilot['files'][key])
    cfg=full_eval.build(cfg)
    c.immutable(FULL/'inventory.json',cfg)
    contract=dict(experiment='MUR1-full-v1',full_authorized=True,scientific_manifest=c.read(c.MANIFEST),plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),recovery_contract=c.rel(RECOVERY),recovery_sha256=c.sha(RECOVERY),inventory_sha256=c.sha(FULL/'inventory.json'),scopes=cfg['scopes'],evaluation_entries=cfg['evaluation_entries'],evaluation_fixed=cfg['evaluation_fixed'],policy_groups=cfg['policy_groups'],source_models=1080,outer_models=540,META_predictions=25920,H_predictions=12960,old_pilot_complete_sha256=PILOT_SHA,pilot_budget_sha256=origin['pilot_budget_sha256'],inherited_activity_seconds=origin['inherited_activity_seconds'],hard_seconds=28800,gate_seconds=23040,M=8,t=4.,lambda_x=.0025,bias_regularized=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,new_generation=False)
    c.immutable(FULL/'contract.json',contract)
    c.seal(FULL/'contract-seal.json',[FULL/'contract.json',FULL/'inventory.json',FULL/'budget/origin.json',c.PLAN,c.MANIFEST,RECOVERY,c.OUT/'P0-P2-complete.json',c.OUT/'verified-closeout-complete.json'],full_authorized=True)
    return cfg

def seal_models(level,results,cfg,barriers):
    base=FULL/level;count=1080 if level=='meta' else 540
    entries=[e for r in results for e in r['entries']]
    c.require(len(entries)==count and len({(e['scope_id'],e['arm']) for e in entries})==count,'all exact level endpoints')
    marker=base/'models-complete.json'
    if c.fs(marker).exists():
        old=c.verify_receipt(marker);r=old['endpoint_registry'];prior=c.auth_json(c.ROOT/r['path'],r['sha256'],'sealed full registry')['endpoints']
        left={(e['scope_id'],e['arm']):(e['path'],e['sha256'],e['risk_fingerprint']) for e in prior}
        right={(e['scope_id'],e['arm']):(e['path'],e['sha256'],e['risk_fingerprint']) for e in entries}
        c.require(left==right,'complete full registry same parameters and target risk')
        entries=prior
    coords={}
    for r in results:
        sid=r['timing']['scope_id'];first=r['entries'][0]
        d=dict(path=first['coordinates_path'],sha256=first['coordinates_sha256'],complete=c.rel(r['complete_path']),complete_sha256=c.sha(r['complete_path']))
        cert=c.verify_receipt(r['complete_path']);c.require(cert['files'][d['path']]==d['sha256'],'scope coordinates direct certified member')
        coords[sid]=d
    cfg.setdefault('coordinate_descriptors',{}).update(coords)
    if not c.fs(marker).exists():
        registry=base/'endpoint-registry.json';coordinate=base/'coordinates-registry.json'
        c.immutable(registry,dict(endpoints=entries));c.immutable(coordinate,dict(coordinates=coords))
        files=[registry,coordinate,FULL/'contract.json',FULL/'contract-seal.json']+[r['complete_path'] for r in results]
        for e in entries:files.extend([c.ROOT/e['path'],c.ROOT/e['metadata_path'],c.ROOT/e['coordinates_path']])
        c.seal(marker,files,level=level,models=count,endpoint_registry=dict(path=c.rel(registry),sha256=c.sha(registry)),contract_sha256=c.sha(FULL/'contract.json'),evaluation_payload_reads_before_level_model_seal=0)
    barriers.seal_models(level,entries)
    c.event(operation='global_models_sealed',level=level,models=count,receipt=c.rel(marker),sha256=c.sha(marker))
    return entries

def execute():
    clock=Clock();c.initialize(clock);monitor=c.Monitor();monitor.start()
    timing=[];source_results=[];outer_results=[];selection={};stats={};cfg=None;summary={};report_path=None;error=None
    try:
        with clock.phase('full-runtime-auth-and-order'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA required')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True,warn_only=False)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            execution=c.auth_json(c.ROOT/os.environ['MUR1_FULL_EXECUTION_PATH'],os.environ['MUR1_FULL_EXECUTION_SHA256'],'MUR1 full executed source')
            for name,h in execution['files'].items():c.checked(c.CODE/name,h,'frozen full source')
            c.require(c.sha(c.PLAN)==execution['plan_sha256'] and c.sha(c.MANIFEST)==execution['arm_manifest_sha256'] and c.sha(RECOVERY)==execution['recovery_sha256'],'same scientific plan and authorized recovery')
            c.write(FULL/'runtime'/('environment-'+clock.session+'.json'),dict(python=sys.version,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),dependencies_changed=False))
        import inventory,soft_target_nr2 as soft,full_pipeline,full_eval,policy_select,full_statistics,full_report
        with clock.phase('full-authorization-and-closed-inventory'):
            cfg=inventory_and_contract();runtime=soft.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
            c.write(FULL/'runtime'/('numeric-'+clock.session+'.json'),runtime)
            c.immutable(FULL/'executions'/('handoff-'+clock.session+'.json'),dict(execution_path=os.environ['MUR1_FULL_EXECUTION_PATH'],execution_sha256=os.environ['MUR1_FULL_EXECUTION_SHA256'],contract_sha256=c.sha(FULL/'contract.json'),prior_full_stops=[c.rel(p) for p in (FULL/'stops').glob('*.json')]))
            assets=c.load_module('_mur1_full_certified_training_assets',c.ROOT/cfg['historical_assets_code']['path'],cfg['historical_assets_code']['sha256'])
            reader=assets.TrainingReader(c.ROOT,cfg,c.guard,lambda **row:c.event(**row));metadata_reader=inventory.NativeMetadataReader(cfg)
            barriers=full_eval.Barriers(cfg)
        with clock.phase('full-new-scheduler-synthetic'):
            tests=dict(evaluation=full_eval.synthetic(),selection=policy_select.synthetic(),statistics=full_statistics.synthetic())
            if hasattr(full_pipeline,'synthetic'):tests['pipeline']=full_pipeline.synthetic()
            c.require(all(v['passed'] for v in tests.values()),'new full scheduling synthetic acceptance')
            c.write(FULL/'synthetic'/('acceptance-'+clock.session+'.json'),tests)
        forecast(clock,0,0,timing)
        with clock.phase('META-all120-source-models'):
            for i,s in enumerate(cfg['source_tasks']):
                c.guard();r=full_pipeline.run_source(s,cfg,reader,metadata_reader);source_results.append(r);timing.append(r['timing'])
                c.progress('full-META-training',completed=i+1,total=120,scope_id=s['id'],new_fits=r['timing']['new_fits'],activity_seconds=clock.activity())
                if (i+1)%12==0:forecast(clock,i+1,0,timing)
            source_entries=seal_models('meta',source_results,cfg,barriers)
        with clock.phase('META-frozen-post-predictions-and-postseal-labels'):
            meta_pred=full_eval.infer_all('meta',cfg,source_entries,barriers)
            meta_scored=full_eval.score('meta',cfg,barriers,meta_pred)
            selection=policy_select.select(cfg,meta_scored)
            c.require(len(selection)==20 and all(set(v)=={'P','G','D'} for v in selection.values()),'60 finite selected policies')
            c.progress('META-policy-selected',groups=20,H_reads=0,activity_seconds=clock.activity())
        with clock.phase('outer-all60-nine-arm-models'):
            for i,s in enumerate(cfg['roles']):
                c.guard();r=full_pipeline.run_outer(s,cfg,reader,metadata_reader,selection);outer_results.append(r);timing.append(r['timing'])
                c.progress('full-outer-training',completed=i+1,total=60,scope_id=s['id'],new_fits=r['timing']['new_fits'],activity_seconds=clock.activity())
                if (i+1)%12==0:forecast(clock,120,i+1,timing)
            outer_entries=seal_models('outer',outer_results,cfg,barriers)
        with clock.phase('H-frozen-post-predictions-and-postseal-labels'):
            pred=full_eval.infer_all('outer',cfg,outer_entries,barriers)
            scored=full_eval.score('outer',cfg,barriers,pred)
        with clock.phase('H-eight-comparison-statistics-and-independent-replay'):
            stats=full_statistics.run(scored,cfg)
        all_entries=source_entries+outer_entries
        summary=dict(status='science_complete_report_pending',passed=True,models=1620,META_models=1080,outer_models=540,predictions=38880,META_predictions=25920,H_predictions=12960,actual_session_new_fits=sum(e.get('new_fit',False) for e in all_entries),policy_groups=20,activity_seconds=clock.activity(),hard_seconds=28800,gate_seconds=23040,actual_H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_generator_fits=0,source_META_is_development_only=True,old_results_and_stops_preserved=True)
        c.seal(FULL/'science-complete.json',[FULL/'meta/models-complete.json',FULL/'meta/predictions-complete.json',FULL/'meta/scoring/complete.json',FULL/'policy/complete.json',FULL/'outer/models-complete.json',FULL/'outer/predictions-complete.json',FULL/'outer/scoring/complete.json',FULL/'statistics/complete.json'],models=1620,predictions=38880,source_META_is_development_only=True)
    except BaseException as exc:
        clock.closing=True;error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity())
        p=FULL/'stops'/('stop-'+clock.session+'.json');c.write(p,error)
        summary=dict(status='stopped_full_incomplete',passed=False,error=error,stop_path=c.rel(p),source_scopes_completed=len(source_results),outer_scopes_completed=len(outer_results),activity_seconds=clock.activity(),old_results_and_stops_preserved=True)
        c.progress('full-stopped',message=str(exc),activity_seconds=clock.activity())
    finally:
        clock.closing=True;gpu=monitor.finish()
        try:
            import torch
            gpu.update(allocated_peak_MiB=torch.cuda.max_memory_allocated()/1048576,reserved_peak_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        summary.update(activity_seconds=clock.activity(),gpu=gpu)
        c.write(FULL/'runtime'/('gpu-'+clock.session+'.json'),dict(summary=gpu,samples=monitor.rows))
        c.write(FULL/'execution-timing.json',dict(scopes=timing,phases=clock.phases))
        archive=FULL/'attempts'/clock.session
        if summary.get('passed'):
            try:
                import full_report
                report_path=full_report.build(summary,cfg,stats,selection,dict(scopes=timing,phases=clock.phases),gpu)
                c.atomic(archive/'report.md',c.fs(report_path).read_bytes())
                c.seal(FULL/'report-complete.json',[report_path,FULL/'statistics/complete.json',FULL/'science-complete.json'],science_changed=False)
                summary['status']='complete'
            except BaseException as exc:
                report_path=None;summary.update(status='science_complete_report_stopped',passed=False,report_error=str(exc))
                c.write(FULL/'stops'/('report-'+clock.session+'.json'),dict(message=str(exc),traceback=traceback.format_exc(),science_complete=True,activity_seconds=clock.activity()))
        c.write(FULL/'final-status.json',summary);c.immutable(archive/'final-status.json',summary)
        c.write(FULL/'timing.json',dict(activity_seconds=clock.activity(),inherited_pilot_seconds=clock.base,phases=clock.phases,scopes=timing,hard_seconds=28800,gate_seconds=23040))
        c.event(operation='full_session_closed',status=summary['status'],passed=summary.get('passed',False),activity_seconds=clock.activity())
        clock.checkpoint('closed')
        if summary.get('passed') and report_path:
            c.seal(FULL/'complete.json',[FULL/'contract.json',FULL/'contract-seal.json',FULL/'science-complete.json',FULL/'report-complete.json',FULL/'final-status.json',FULL/'timing.json',FULL/'runtime'/('gpu-'+clock.session+'.json'),FULL/'executions'/('handoff-'+clock.session+'.json'),c.OUT/'logs'/(clock.session+'.jsonl'),c.ROOT/os.environ['MUR1_FULL_EXECUTION_PATH'],report_path],status='complete',models=1620,predictions=38880,activity_seconds_before_seal=clock.activity(),hard_seconds=28800,gate_seconds=23040)
        print(json.dumps(c.clean(dict(status=summary['status'],passed=summary.get('passed',False),activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if summary.get('passed') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--frozen-full',action='store_true');a=p.parse_args()
    raise SystemExit(execute() if a.frozen_full else freeze())
