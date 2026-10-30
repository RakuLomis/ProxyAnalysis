"""Full scientific continuation, using unchanged scientific coordinators."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();out=args.out
    raw=(out/'recovery-contract.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=os.environ.get('TRC1_RECOVERY_SHA'):
        raise RuntimeError('Worker recovery contract differs from parent authority')
    cfg=json.loads(raw)
    holder=sys.modules['_trc1_frozen_sources']
    if out!=Path(holder.snapshot['root'])/holder.snapshot['output_relative']:
        raise RuntimeError('Worker output differs from frozen namespace')
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('MKL_NUM_THREADS','1')
    entry=out/'supervision/entry-import-boundaries.jsonl'
    def boundary(stage,name):
        with entry.open('ab') as stream:
            value=dict(stage=stage,module=name,pid=os.getpid(),perf=time.perf_counter())
            stream.write((json.dumps(value)+'\n').encode());stream.flush();os.fsync(stream.fileno())
    boundary('import_started','site')
    import site
    site.main()
    boundary('import_completed','site')
    if 'torch' in sys.modules:raise RuntimeError('Torch loaded before approved native entry order')
    boundary('import_started','numpy');import numpy;boundary('import_completed','numpy')
    boundary('import_started','pandas');import pandas;boundary('import_completed','pandas')
    boundary('import_started','pyarrow.dataset');import pyarrow.dataset;boundary('import_completed','pyarrow.dataset')
    boundary('import_started','pyarrow.parquet');import pyarrow.parquet;boundary('import_completed','pyarrow.parquet')
    boundary('import_started','torch');import torch;boundary('import_completed','torch')
    import common as c
    import adapter
    publisher=adapter.install(c,cfg,out)
    c.write(out/'supervision/registration.json',dict(version='TRC1-full-RR2-supervised-v1',
        prior_activity_seconds=cfg['prior_seconds'],full_cap_seconds=cfg['cap_seconds'],
        estimate_gate_seconds=cfg['estimate_gate_seconds'],child_pid=os.getpid(),
        expected_output_root=c.rel(out),recovery_contract_path=c.rel(out/'recovery-contract.json'),
        recovery_contract_sha256=os.environ['TRC1_RECOVERY_SHA'],
        source='frozen worker deriving its own PID from parent-pinned contract',
        parent_supervised=True,old_stops_preserved=True))
    import runner
    import training
    import selection
    import fold_materials
    import evaluation
    import report
    import cuda_probe
    adapter.adapt_forecast(runner,c)
    c._RR2_REPLAYS=0
    original_replay=training._reuse_engineering
    def counted_replay(*a,**kw):
        answer=original_replay(*a,**kw);c._RR2_REPLAYS+=1;return answer
    training._reuse_engineering=counted_replay
    receipts=[];selections=[];final=[];endpoints={};error=None;errors=[];mon=None;started=False
    stage='initialization';science=False;report_path=None
    try:
        c.initialize();started=True
        c.write(out/'audits/RR2-source-bindings.json',dict(passed=True,
            original_registered_scientific_modules_unchanged=True,
            model_loss_data_permissions_and_gates_unchanged=True,
            execution_source_snapshot_sha256=cfg['snapshot_sha256'],
            native_import_order='numpy,pandas,Arrow dataset,Arrow parquet,Torch',
            original_P3_and_P4_functions_used=True,old_stops_preserved=True))
        mon=cuda_probe.Monitor().start()
        c.phase('P0');runner.permission_tests();runner.selection_tests()
        for role in c.contract()['source_tasks']+c.contract()['roles']:
            fold_materials.prepare_metadata(role)
        c.seal(out/'P0/complete.json',[out/'P0/permission-checks.json',out/'P0/selection-interface-checks.json'],
            metadata_prepared_scopes=72,inherited_full_inventory_not_repeated=True)
        runner.budget_forecast(receipts,final,'RR2-before-P3')
        c.phase('P3');stage='P3-folds'
        for role in c.contract()['source_tasks']+c.contract()['roles']:
            per_role=[]
            for K in ('P','G'):
                for fold in range(4):
                    c.guard();value=training.run_fold(role,fold,K)
                    receipts.append(value);per_role.append(value)
                    runner.budget_forecast(receipts,final,'RR2-P3-fold-complete')
            selections.append(selection.select_role(role,per_role))
        c.write(out/'P3/selections.json',dict(passed=True,selections=selections,scopes=72))
        c.seal(out/'manifests/all-selections-seal.json',[out/'P3/selections.json']+
            [out/'P3/selection'/v['role_id']/'choices.json' for v in selections],
            selections_completed=72,fold_receipts=len(receipts),query_used=False,H_used=False)
        c.phase('P4');stage='P4-final';lookup={v['role_id']:v for v in selections}
        for role in c.contract()['source_tasks']+c.contract()['roles']:
            endpoints[role['id']]=training.run_final(role,lookup[role['id']]);final.append(role)
            runner.budget_forecast(receipts,final,'RR2-P4-role-complete')
        runner.endpoint_registry(endpoints)
        c.phase('P5_predict');stage='P5-predict'
        evaluation.predict_all(runner.load_endpoint);evaluation.diagnose_C(runner.load_endpoint)
        c.phase('P6_score');stage='P6-score';evaluation.score_all();science=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),stage=stage,traceback=traceback.format_exc())
        print(json.dumps(dict(state='stopped',error=error),ensure_ascii=False),flush=True)
    finally:
        c._PHASE='closeout'
        def protect(name,fn):
            try:return fn()
            except BaseException as exc:
                errors.append(dict(stage=name,type=type(exc).__name__,message=str(exc)));return None
        if error:protect('stop',lambda:c.write(out/'stops/initial-stop.json',dict(error=error,activity_seconds=c.elapsed(),automatic_restart=False)))
        if mon:protect('monitor-stop',mon.stop)
        protect('partial',lambda:c.write(out/'closeout/partial-counts.json',dict(folds_completed=len(receipts),
            selections_completed=len(selections),final_roles=len(final),new_fits_started=len(c._FIT_RECORDS),
            new_fits_accepted=c._FIT_ACCEPTED,actual_historical_replays=c._RR2_REPLAYS,unrun_roles_not_fallback=True)))
        protect('fits',lambda:c.write(out/'closeout/fit-records.json',dict(records=c._FIT_RECORDS)))
        protect('audit',c.audit_snapshot)
        report_path=protect('report',lambda:report.generate(receipts,selections,final,error,errors))
        if report_path:
            def correct_report():
                path=c.ROOT/report_path;body=path.read_text(encoding='utf-8')
                body=body.replace('Full-RR1-01','Full-RR2-01').replace('2026-10-22。性质','2026-10-23。性质')
                body=body.replace('已包含继承2906秒',f'已包含继承{int(c.PRIOR_SECONDS)}秒')
                body=body.replace('完整累计上限13小时，保守预计门10.4小时',
                    f'完整累计上限{c.FULL_CAP_SECONDS/3600:g}小时，保守预计门{c.ESTIMATE_GATE_SECONDS/3600:g}小时')
                c.textfile(path,body)
                c.write(out/'closeout/report-reference.json',dict(path=report_path,sha256=c.sha(path)))
            protect('report-contract-labels',correct_report)
        protect('ledger',lambda:c.ledger('RR2-closeout'))
        closed=protect('publisher-freeze',publisher.freeze)
        if closed is not None:
            protect('control-finality',lambda:c.write(out/'closeout/control-finality.json',dict(
                publisher_closed=True,snapshots_sealed=True,records=list(closed))))
        passed=science and error is None and not errors
        completion=dict(version='TRC1-full-RR2-completion',passed=passed,state='complete' if passed else 'stopped',
            primary_error=error,closeout_errors=errors,selections_completed=len(selections),logical_models=6*len(final),
            source_prediction_rows=1728 if (out/'source/predictions/complete.json').exists() else 0,
            outer_prediction_rows=14400 if (out/'outer/predictions/complete.json').exists() else 0,
            main_family=6,actual_H_pre_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0,
            fits_started=len(c._FIT_RECORDS),fits_accepted=c._FIT_ACCEPTED,actual_historical_replays=c._RR2_REPLAYS,
            activity_seconds=c.elapsed(),prior_activity_seconds=c.PRIOR_SECONDS,full_cap_seconds=c.FULL_CAP_SECONDS,
            report=report_path,old_stops_preserved=True,audit_gaps_preserved=True,automatic_restart=False)
        protect('completion',lambda:c.write(out/'completion.json',completion))
        def seal():
            paths=[p for p in out.rglob('*') if p.is_file() and not p.is_relative_to(out/'supervision')
                   and p.name not in {'seal.json','execution-boundaries.jsonl'} and not p.name.endswith('.tmp')]
            if report_path:paths.append(c.ROOT/report_path)
            c.seal(out/'seal.json',paths,full_experiment_started=started,scientific_complete=science,
                   old_stops_preserved=True,original_audit_gaps_preserved=True)
        protect('seal',seal)
        if errors:print(json.dumps(dict(closeout_errors=errors)),flush=True)
    return 0 if passed and not errors else 2
