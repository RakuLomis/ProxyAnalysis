"""Frozen, cumulative-budget source-only full KTA1 scheduler."""
from __future__ import annotations
import os
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(__import__('pathlib').Path(__file__).absolute().parents[2]))
os.environ.setdefault('KTA1_OUTPUT_RELATIVE','outputs/kernel-transfer-analysis-kta1/run-01/full-r1')
os.environ['KTA1_EXECUTION_STAGE']='source-full'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
from pathlib import Path
import common as c
import full_runtime as runtime

def activate():
    if c.fs(c.OUT/'budget/origin.json').exists():
        clock=runtime.Clock();c.initialize(clock);clock.guard();runtime.authorize()
    else:
        runtime.authorize();clock=runtime.Clock();c.initialize(clock);clock.guard()
    c.immutable(c.OUT/'numerical-source-identity.json',c.read(runtime.BASE/'numerical-source-identity.json'))
    return clock

def prepare_recovery_catalogs():
    """Metadata import only; no modification of any stopped execution."""
    if runtime.NAMESPACE!='full-r2':return
    old=runtime.BASE/'full-r1';source=old/'reuse/pilot-catalog-complete.json'
    receipt=c.verify_receipt(source);catalog=old/'reuse/pilot-catalog.json'
    key=c.rel(catalog);c.require(key in receipt['files'],'direct old pilot reuse catalog identity')
    target=c.OUT/'reuse/pilot-catalog.json'
    c.immutable(target,c.auth_json(catalog,receipt['files'][key],'same certified original pilot catalog'))
    c.seal(c.OUT/'reuse/pilot-catalog-complete.json',[target,source],
        source_catalog=c.descriptor(catalog),imported_metadata_only=True,new_training=0)
    import inventory,recovery_catalog
    marker=c.OUT/'reuse/recovery-catalog-complete.json'
    if not c.fs(marker).exists():
        cfg=runtime.stage_contract(inventory.build())
        recovery_catalog.persist(recovery_catalog.certify(cfg))
    else:c.verify_receipt(marker)

def launch():
    clock=activate();prepare_recovery_catalogs();files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(files)).hexdigest();snapshot=c.OUT/'source-snapshots'/token
    for name,h in files.items():
        clock.guard();source=c.CODE/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'))
        target=snapshot/name
        if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
        c.checked(target,h,'source-full frozen code handoff')
    execution=dict(passed=True,files=files,source_sha256=token,snapshot=c.rel(snapshot),
        source_only=True,authorization=c.descriptor(c.OUT/'budget/source-full-authorization.json'))
    c.immutable(c.OUT/'execution.json',execution);clock.checkpoint('frozen-full-source-ready')
    env=dict(os.environ,KTA1_WORKSPACE_ROOT=str(c.ROOT),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
    console=c.fs(c.OUT/'logs/console.log');console.parent.mkdir(parents=True,exist_ok=True)
    c.require(not console.exists(),'new full console, no overwrite')
    with console.open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'run_full.py'),'--child'],
            cwd=str(c.ROOT),env=env,stdout=stream,stderr=subprocess.STDOUT)
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),
            source_snapshot=c.descriptor(c.OUT/'execution.json'),console=c.rel(c.OUT/'logs/console.log'),
            started_unix=time.time(),actual_H_allowed=False))
        print(json.dumps(dict(started=True,pid=child.pid,output=c.rel(c.OUT),console=c.rel(c.OUT/'logs/console.log'))),flush=True)
        return child.wait()

def reuse_adapter(cfg):
    import scopes
    marker=c.OUT/'reuse/pilot-catalog-complete.json';c.verify_receipt(marker)
    proof=c.read(c.OUT/'reuse/pilot-catalog.json')
    c.require(proof['passed'] and proof['original_scope_and_calibration_members_exact'],'certified pilot reuse catalog')
    for name,h in proof['scientific_core'].items():c.checked(c.CODE/name,h,'same pilot and full scientific core')
    descriptor=c.verify_receipt(runtime.BASE/'postrun-closeout/materials-complete.json')
    materials={}
    for sid in proof['models']:
        path=runtime.BASE/'pilot/scopes'/sid/'new-risk-values.pt';key=c.rel(path)
        c.require(key in descriptor['files'],'saved material exact independently certified member')
        materials[sid]=dict(path=key,sha256=descriptor['files'][key])
    inherited={}
    for item in proof['kernel_records']:
        inherited.setdefault(item['scope_id'],{}).setdefault(item['kind'],{})[scopes.scope_key(item['train_contents'])]=dict(
            complete=dict(path=item['complete_path'],sha256=item['complete_sha256']))
    cfg['inherited_C9_caches']=inherited
    result=dict(model_entries={(sid,a):e for sid,values in proof['models'].items() for a,e in values.items()},
        probe_entries={(sid,e['held_content']):e for sid,values in proof['probes'].items() for e in values.values()},
        material_values=materials,metadata_only_proof=proof)
    if runtime.NAMESPACE=='full-r2':
        c.verify_receipt(c.OUT/'reuse/recovery-catalog-complete.json')
        restored=c.read(c.OUT/'reuse/recovery-catalog.json')
        c.require(restored['passed'],'accepted stopped-run endpoint catalog')
        result['model_entries'].update({(sid,a):e for sid,values in restored['models'].items() for a,e in values.items()})
        result['material_values'].update(restored['material_values'])
        result['recovery_metadata']=restored
    return result

def main():
    import inventory,legacy_math,asset_reader,train,classification,evaluation,transfer_analysis
    import full_reuse,tests_full_runtime,monitor,verify_full
    clock=activate();start=time.perf_counter();passed=False;error=None;cfg=None;models=None;transfer=None;evaluated=None
    mon=monitor.Monitor();mon.start();windows=[];resources=None
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA production required')
        with clock.phase('full-source-restoration-metadata'):
            cfg=runtime.stage_contract(inventory.build());reuse=reuse_adapter(cfg)
            cfg.update(evaluation.build_capability(cfg));cfg['metadata_audit']=inventory.validate(cfg)
            c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(cfg,version='KTA1-fixed-complete-source-contract-v1',execution_stage='source-full',
                source_snapshot=c.read(c.OUT/'execution.json'),budget_authority=c.descriptor(c.OUT/'budget/source-full-authorization.json'),
                plan=c.descriptor(c.PLAN),pilot_reuse=c.descriptor(c.OUT/'reuse/pilot-catalog-complete.json'),
                source_estimator='pool full six-class confusion within deployment x mask, equal12 cells',
                primary='K11P',comparisons=['K00P','S','Raw','K11G','K11Pperm'],bootstrap=10000,confidence=.99,
                bootstrap_seed=evaluation.BOOTSTRAP_SEED,bandwidth_seed=2026110201,bandwidth_pairs=2048,kernel_gamma=1.,
                source_query_post_after_model_seal=True,labels_after_prediction_seal=True,
                diagnostic_aggregation='per parent M64 then equal visits and contents',
                encoded_S_G_comparison='per-parent mean raw12 encoding bags, not paired connection laws',
                no_query_pre=True,no_actual_H=True,classification_M=8,diagnostic_M=64,
                class_C_cost_overall_pp=1,class_C_cost_per_deployment_pp=2,
                storage='stream per content; retain Z167, layer ledgers, tensor SHA/shape/RNG provenance; reserve50GiB')
            if runtime.NAMESPACE=='full-r2':
                contract['recovery_catalog']=c.descriptor(c.OUT/'reuse/recovery-catalog-complete.json')
                contract['parent_stopped_execution']=c.descriptor(runtime.BASE/'full-r1/stopped-complete.json')
                contract['IO_revision']='controller directory preflight and bounded mkdir/write preparation'
            c.immutable(c.OUT/'contract.json',contract)
            legacy_math.configure(cfg);asset_reader.configure(cfg);legacy=legacy_math.modules()
        with clock.phase('full-source-engineering'):
            runtime_proof=train.configure(contract,c.read(c.OUT/'execution.json'))
            gates=dict(passed=True,clock=tests_full_runtime.run(),reuse=full_reuse.engineering(),
                sampler_parallel=classification.engineering(legacy,train),evaluation=evaluation.engineering(),
                transfer=transfer_analysis.engineering(),independent_verifier=verify_full.engineering(),runtime=runtime_proof)
            if runtime.NAMESPACE=='full-r2':
                import tests_io_recovery,tests_recovery_handoff,recovery_catalog
                gates['directory_IO_fault_injection']=tests_io_recovery.run()
                gates['old_parameter_new_contract_handoff']=tests_recovery_handoff.run()
                gates['recovery_catalog_policy']=recovery_catalog.engineering()
                gates['recovery_budget']=dict(passed=clock.inherited==5768.214109420776+360.,
                    previous_work=clock.prior_work,waiting_stopped_time_excluded=True,
                    hard_seconds=clock.limit,forecast_gate_seconds=clock.forecast_gate)
                c.require(gates['recovery_budget']['passed'],'exact cumulative recovery budget continuity')
            c.immutable(c.OUT/'engineering-complete.json',gates)
            c.seal(c.OUT/'restoration-complete.json',[c.OUT/n for n in ('contract.json','inventory.json','execution.json',
                'engineering-complete.json','budget/source-full-authorization.json','reuse/pilot-catalog-complete.json')],
                source_only=True,actual_H_allowed=False,query_pre_allowed=False,engineering_passed=True)
        with clock.phase('source-classification120'):
            begin=time.time();models=classification.run(cfg,legacy,train,reuse);windows.append((begin,time.time()))
        with clock.phase('source-transfer960'):
            begin=time.time();transfer=transfer_analysis.run(cfg,legacy,train,reuse);windows.append((begin,time.time()))
            transfer['descriptive_report']=transfer_analysis.report_summary()
        with clock.phase('sealed-source-query-evaluation'):
            begin=time.time();evaluated=evaluation.run(cfg,models['endpoints'],models['model_barrier']);windows.append((begin,time.time()))
        with clock.phase('independent-full-source-closeout'):
            c.immutable(c.OUT/'independent-verification.json',verify_full.verify())
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            numerical_failure=getattr(exc,'mfp1_numeric_failure',None),resource_state=getattr(exc,'mfp1_resource_state',None))
        c.request_abort(str(exc));clock.closing=True
        c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),
            original_stops_preserved=True,settings_changed=False,restarted=False))
    finally:
        clock.closing=True
        try:resources=train.close()
        except BaseException as exc:resources=dict(passed=False,error=str(exc));passed=False
        gpu=mon.finish(windows);permissions=dict(training_reader=asset_reader.access_snapshot(),
            source_evaluation_reader=dict(evaluation.COUNTERS))
        c.event(operation='source_full_terminal',passed=passed,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        logfile=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(logfile).exists():c.atomic(snapshot,c.fs(logfile).read_bytes())
        summary=dict(passed=passed,status='complete' if passed else 'stopped',error=error,resources=resources,
            permissions=permissions,gpu=gpu,activity_seconds=clock.activity(),session_seconds=time.perf_counter()-start,
            models_complete=models is not None,transfer_complete=transfer is not None,evaluation_complete=evaluated is not None,
            model_summary=None if models is None else dict(endpoints=len(models['endpoints']),barrier=models['model_barrier']),
            transfer=transfer,evaluation=evaluated,source_only=True,actual_H_allowed=False,query_pre_allowed=False,
            target_U_training_numeric_allowed=False,all_old_records_preserved=True)
        c.immutable(c.OUT/'terminal-summary.json',summary)
        report_path=c.DOC/('full-source-status-'+runtime.NAMESPACE+'.md')
        lines=['# KTA1 完整源内执行状态','',f"状态：{'完成' if passed else '停止'}。累计活动 {clock.activity()/3600:.3f} 小时。",'',
            '范围：120任务、九分类臂、960个MIX/LOBO校准头、1920个P/G核、1440个严格探针；实际H、query-pre及目标U训练数值关闭。','',
            '完整结果与停止详情：','```json',json.dumps(c.clean(summary),ensure_ascii=False,indent=2), '```','']
        c.require(not c.fs(report_path).exists(),'new full status report only');c.atomic(report_path,'\n'.join(lines).encode('utf8'))
        files=[c.OUT/'terminal-summary.json',report_path]
        for name in ('contract.json','inventory.json','execution.json','restoration-complete.json','models-complete.json',
                     'transfer/complete.json','evaluation/complete.json','independent-verification.json','audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        c.seal(c.OUT/('complete.json' if passed else 'stopped-complete.json'),files,source_only=True,
            execution_passed=passed,actual_H_allowed=False,query_pre_allowed=False,activity_seconds=clock.activity())
        clock.checkpoint('complete' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,activity_seconds=clock.activity(),output=c.rel(c.OUT))),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
