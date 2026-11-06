"""Full-r6 multi-level cache IO repair and source-only continuation."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-transfer-analysis-kta1/run-01/full-r6'
os.environ['KTA1_EXECUTION_STAGE']='source-full'
os.environ.pop('KTA1_FULL_NAMESPACE',None)
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
import common as c
import transfer_runtime_r6 as runtime

def activate():
    if c.fs(c.OUT/'budget/origin.json').exists():
        clock=runtime.Clock();c.initialize(clock);clock.guard();runtime.authorize()
    else:runtime.authorize();clock=runtime.Clock();c.initialize(clock);clock.guard()
    c.immutable(c.OUT/'numerical-source-identity.json',c.read(runtime.BASE/'numerical-source-identity.json'))
    return clock

def launch():
    clock=activate();files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    key=hashlib.sha256(c.data_bytes(files)).hexdigest();snapshot=c.OUT/'source-snapshots'/key
    for name,digest in files.items():
        source=c.CODE/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=snapshot/name
        if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
        c.checked(target,digest,'complete diagnostic immutable code handoff')
    c.immutable(c.OUT/'execution.json',dict(passed=True,files=files,snapshot=c.rel(snapshot),source_sha256=key,
        active_scope='remaining-full-source-diagnostics',full960_resumed=True,classification_refitting=False))
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent)
    c.require(not c.fs(console).exists(),'new continuation console, preserve all prior namespaces')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'continue_transfer_r6.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),
            scope='remaining-full-source-diagnostics',console=c.rel(console),started_unix=time.time()))
        print(json.dumps(dict(started=True,pid=child.pid,console=c.rel(console))),flush=True)
        return child.wait()

def main():
    import inventory,legacy_math,asset_reader,train,transfer_analysis,resume_transfer_driver
    import transfer_recovery_r6 as transfer_recovery
    import tests_transfer_forecast_ledger,monitor,tests_cache_import,tests_transfer_runtime_r6
    import verify_transfer_r6 as verify_transfer_completion
    clock=activate();started=time.perf_counter();passed=False;error=None;result=None;descriptive=None;verification=None
    resources=None;windows=[];report=None;mon=monitor.Monitor();mon.start()
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'unchanged CUDA64 diagnostic path')
        with clock.phase('transfer-recovery-metadata'):
            cfg,reuse,proof=transfer_recovery.stage()
            cfg.update(active_stage='remaining-full-source-diagnostics',full_transfer_resume_authorized=True,
                classification_model_refitting=False,source_evaluation_rerun=False,source_query_allowed=False)
            c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(cfg,source_snapshot=c.read(c.OUT/'execution.json'),
                budget_authority=c.descriptor(c.OUT/'budget/source-full-authorization.json'),
                budget_clarification=c.descriptor(c.OUT/'budget/authorization-clarification.json'),
                completed_source_evaluation=c.descriptor(runtime.BASE/'full-r3/evaluation-stage-complete.json'),
                original_model_seal=c.descriptor(runtime.BASE/'full-r2/models-complete.json'),
                cache_import_repair=c.descriptor(c.OUT/'repair-validation/complete.json'),
                recovery_plan=c.descriptor(c.ROOT/'plan/KTA1-full-r6-cache-import-recovery-contract-20261103.md'),
                cache_repair_policy='unique source-seal-qualified provenance; immutable bytes and numerical rules unchanged',
                recovery_counts=proof['counts'],classification_model_refitting=False,source_evaluation_rerun=False,
                full_transfer_resume_authorized=True,active_scope='remaining-full-source-diagnostics',
                inherited_checkpoint_audit_gap_preserved=proof['R5_checkpoint_was_not_directly_bound_in_old_stop_seal'],
                budget_policy=dict(hard_seconds=runtime.HARD,forecast_gate_seconds=runtime.GATE,
                    reserve_seconds=runtime.RESERVE,source_evaluation_remaining_seconds=0,
                    role_and_head_separate=True,old24h_stop_not_reclassified=True),
                actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
                target_U_training_numeric_allowed=False)
            c.immutable(c.OUT/'contract.json',contract);inventory.validate(cfg)
            imported=transfer_recovery.import_contents(proof)
            replayed=[]
            for old in proof['contents']:
                role=cfg['scope_registry'][old['role_id']]
                head=next(h for h in cfg['scope_dag'][old['role_id']]['heads'] if h['id']==old['head_id'])
                reused=transfer_analysis._content(cfg,role,head,old['content'],None,None,None,None,None,None,proof['scientific_identity'])
                c.require(reused['reused_current'] and reused['results_sha256']==old['results_sha256'],
                    'actual accepted-content handoff, no regeneration or rescoring')
                replayed.append(dict(role_id=old['role_id'],head_id=old['head_id'],content=old['content']))
            c.immutable(c.OUT/'reuse/handoff-verified.json',dict(passed=True,contents=replayed,
                new_fits=0,new_generations=0,new_scoring=0))
            legacy_math.configure(cfg);asset_reader.configure(cfg);legacy=legacy_math.modules()
        with clock.phase('transfer-engineering'):
            numerical=train.configure(contract,c.read(c.OUT/'execution.json'))
            engineering=dict(passed=True,ledger=tests_transfer_forecast_ledger.run(),
                recovery=transfer_recovery.engineering(),controller=resume_transfer_driver.engineering(),
                cache_import=tests_cache_import.run(),runtime_recovery=tests_transfer_runtime_r6.run(),
                completion=verify_transfer_completion.engineering(),unchanged_numeric_backend=numerical,
                imported=imported,no_main_classifier_refit=True,no_source_evaluation_rerun=True)
            c.immutable(c.OUT/'engineering-complete.json',engineering)
        with clock.phase('complete-remaining-source-transfer'):
            begin=time.time()
            try:result=resume_transfer_driver.run(cfg,legacy,train,reuse)
            finally:windows.append((begin,time.time()))
        with clock.phase('existing-score-descriptive-summary'):
            descriptive=transfer_analysis.report_summary()
        with clock.phase('independent-complete-source-verification'):
            c.immutable(c.OUT/'training-access-summary.json',dict(passed=True,**asset_reader.access_snapshot()))
            verification=verify_transfer_completion.verify()
            c.immutable(c.OUT/'independent-verification.json',verification)
            if callable(getattr(verify_transfer_completion,'report_summary',None)):
                report=verify_transfer_completion.report_summary(verification)
                c.immutable(c.OUT/'report-index.json',report)
                c.seal(c.OUT/'report-complete.json',[c.OUT/'report-index.json',c.ROOT/report['report']['path'],
                    c.OUT/'independent-verification.json'],report_only=True,no_new_scoring=True)
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        clock.closing=True;c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,
            activity_seconds=clock.activity(),model_or_loss_changed=False,old_stops_preserved=True))
    finally:
        clock.closing=True
        try:resources=train.close()
        except BaseException as exc:resources=dict(passed=False,error=str(exc));passed=False
        gpu=mon.finish(windows);access=asset_reader.access_snapshot()
        c.event(operation='complete_transfer_terminal',passed=passed,H_reads=0,query_pre_reads=0,
            source_query_reads=0,target_U_training_numeric_reads=0)
        logfile=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(logfile).exists():c.atomic(snapshot,c.fs(logfile).read_bytes())
        summary=dict(passed=passed,active_scope='remaining-full-source-diagnostics',actual_H_completed=False,
            full_source_experiment_completed=passed,source_evaluation_reused=True,main_classifiers_refitted=0,
            result=result,descriptive=descriptive,verification=verification,report=report,error=error,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,
            permissions=access,resources=resources,gpu=gpu)
        c.immutable(c.OUT/'terminal-summary.json',summary)
        files=[c.OUT/'terminal-summary.json']
        for name in ('contract.json','inventory.json','execution.json','engineering-complete.json','reuse/transfer-catalog-complete.json',
            'transfer/complete.json','transfer/descriptive-summary-complete.json','independent-verification.json',
            'training-access-summary.json','report-complete.json','audit/sealed-access.jsonl','budget/authorization-clarification.json','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        c.seal(c.OUT/('complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,
            source_full_experiment_completed=passed,source_evaluation_reused=True,actual_H_completed=False,
            old_records_and_audit_gap_preserved=True,activity_seconds=clock.activity())
        clock.checkpoint('full-source-complete' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
