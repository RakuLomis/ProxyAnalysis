"""KSI1-SR1: bounded post-hoc verification of the saved fine solutions."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-signal-interface-ksi1/run-01'
os.environ['KTA1_DOCUMENT_RELATIVE']='docs/kernel-signal-interface-ksi1'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
import common as c
import stability_runtime as rt

def activate():
    rt.authorize();clock=rt.Clock();c.initialize(clock);clock.guard();return clock

def launch():
    clock=activate();support=c.ROOT/'eval/kernel_transfer_analysis_kta1'
    own={p.name:c.sha(p) for p in c.CODE.glob('*.py')};extra={p.name:c.sha(p) for p in support.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(dict(files=own,support_files=extra))).hexdigest();snapshot=rt.DIR/'source-snapshots'/token
    for origin,registry,targetdir in ((c.CODE,own,snapshot),(support,extra,snapshot/'kta1_support')):
        for name,digest in registry.items():
            source=origin/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=targetdir/name
            if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
            c.checked(target,digest,'SR1 frozen source handoff')
    c.immutable(rt.DIR/'execution.json',dict(passed=True,files=own,support_files=extra,snapshot=c.rel(snapshot),source_sha256=token))
    console=rt.DIR/'logs/console.log';c.ensure_directory(console.parent);c.require(not c.fs(console).exists(),'newSR1console')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'stability_runner.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(rt.DIR/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),started_unix=time.time(),console=c.rel(console)))
        print(json.dumps(dict(started=True,pid=child.pid,console=c.rel(console))),flush=True);return child.wait()

def save(path,value):
    from io import BytesIO
    c.require(not c.fs(path).exists(),'new SR1 training verification output')
    data=BytesIO();torch.save(value,data);c.atomic(path,data.getvalue())

def main():
    clock=activate();sys.path.insert(1,str(c.CODE/'kta1_support'))
    import stability_assets as assets,stability_math as math,stability_report as report
    import convex_head as head,bounded_hessian,resource_runtime,monitor
    started=time.perf_counter();passed=False;error=None;rows=[];pool=None;windows=[];mon=monitor.Monitor();mon.start()
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'SR1 original CUDA64 path')
        with clock.phase('SR0-authentication'):
            stage=assets.stage();roles=stage['roles'];c.require(len(roles)==12,'same fixed12 source roles')
            c.immutable(rt.DIR/'inventory.json',stage)
            c.immutable(rt.DIR/'contract.json',dict(passed=True,stage='KSI1-SR1',execution=c.descriptor(rt.DIR/'execution.json'),
                plan=c.descriptor(c.ROOT/'plan/KSI1-SR1-fine-solution-stability-review-contract-20261104.md'),
                budget=c.descriptor(rt.DIR/'budget/origin.json'),roles=[r['id'] for r in roles],
                new_LR_fits=0,new_Newton_trial_limit=84,old_qualification_preserved=True,
                actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
                full_round_authorized=False,A1_authorized=False))
            assets.configure(stage)
        with clock.phase('SR1-engineering'):
            authority=head.configure(c.sha(c.CODE/'convex_head.py'));adapter=bounded_hessian.install(head,guard=c.guard)
            c.immutable(rt.DIR/'engineering-complete.json',dict(passed=True,numerical=authority,adapter=adapter,
                synthetic=math.synthetic(),assets=assets.engineering(),report=report.engineering()))
            pool=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
        def work(job):
            pack,training,refs=job;sid=pack['role']['id'];key=hashlib.sha256(sid.encode()).hexdigest()[:20]
            directory=rt.DIR/'roles'/key;begin=time.perf_counter();checked=math.training_check(pack,training,refs,guard=c.guard)
            save(directory/'verified-training.pt',checked)
            c.immutable(directory/'training-verification.json',dict(passed=True,role_id=sid,
                metadata=checked['metadata'],seconds=time.perf_counter()-begin))
            marker=directory/'training-verification-complete.json'
            c.seal(marker,[directory/'verified-training.pt',directory/'training-verification.json',rt.DIR/'contract.json'],
                role_id=sid,training_response_sealed=True,new_LR_fits=0)
            return dict(role_id=sid,directory=c.rel(directory),barrier=c.descriptor(marker),training=checked['metadata'])
        with clock.phase('SR2-all84-training-point-verifications'):
            begin=time.time()
            try:
                for first in range(0,12,4):
                    jobs=[assets.load(role) for role in roles[first:first+4]]
                    rows.extend(pool.map(work,jobs));c.write(rt.DIR/'training-registry.json',dict(passed=True,roles=rows))
                    c.progress('SR1-role-verification',completed=len(rows),total=12)
                    del jobs;pool.scope_cleanup('sr1-training-batch')
            finally:windows.append((begin,time.time()))
            c.seal(rt.DIR/'training-verifications-complete.json',[rt.DIR/'training-registry.json',*[c.ROOT/r['barrier']['path'] for r in rows]],
                roles=12,training_response_sealed=True,new_LR_fits=0)
        with clock.phase('SR3-offline-query-stability'):
            for item in rows:
                role=next(r for r in roles if r['id']==item['role_id']);pack,training,refs=assets.load(role)
                query=assets.query(role,item['barrier']);directory=c.ROOT/item['directory']
                receipt=c.read(c.ROOT/item['barrier']['path']);name=c.rel(directory/'verified-training.pt')
                checked=torch.load(c.checked(directory/'verified-training.pt',receipt['files'][name],'sealed SR1 training verification'),
                    map_location='cuda:0',weights_only=True)
                result=math.query_check(query,pack,training,refs,checked,guard=c.guard)
                c.immutable(directory/'stability-result.json',result);item['result']=c.descriptor(directory/'stability-result.json')
                del pack,training,refs,query,checked;pool.scope_cleanup('sr1-query-role')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc());clock.closing=True
        c.immutable(rt.DIR/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),old_results_preserved=True))
    finally:
        clock.closing=True
        try:resources=pool.close() if pool else dict(initialized=False)
        except BaseException as exc:resources=dict(error=str(exc));passed=False
        values=[c.read(c.ROOT/r['result']['path']) for r in rows if 'result' in r]
        checks=[v for r in values for v in r.get('finite_checks',[])]
        points=[p for r in values for p in r.get('point_audits',[])]
        aggregate=dict(roles=len(values),point_verifications=len(points),posterior_points_verified=sum(p.get('passed',False) for p in points),
            Newton_trials=sum(p.get('Newton_trials',0) for p in points),finite_checks=len(checks),
            fine_qualified_checks=sum(v.get('fine_derivative_qualified',False) for v in checks),
            original_frozen_qualified_checks=sum(v.get('original_frozen_direction_qualified',False) for v in checks),
            uncertainty_passed=sum(v.get('uncertainty_passed',False) for v in checks),
            fine_verified_derivative_stable=sum(v.get('fine_verified_derivative_stable',False) for v in checks),
            registered_fine_FD_error_passed=sum(v.get('fine_FD_error_passed',False) for v in checks),
            registered_verified_FD_error_passed=sum(v.get('verified_FD_error_passed',False) for v in checks),
            weak_or_unresolved=sum(v.get('posterior_weak_or_unresolved',False) for v in checks),new_LR_fits=0,
            old_final_qualified_checks=0,old_records_unchanged=True)
        if passed:
            try:
                c.require(len(rows)==len(values)==12 and len(points)==84 and len(checks)==144,'complete bounded SR1 pilot review')
                c.require(aggregate['Newton_trials']<=84 and all(v.get('old_record_present') for v in checks),
                    'bounded trials and original144 gates explicitly inherited')
                c.verify_receipt(rt.DIR/'training-verifications-complete.json')
                for row in rows:
                    c.checked(c.ROOT/row['result']['path'],row['result']['sha256'],'own SR1 result metadata')
                    c.verify_receipt(c.ROOT/row['barrier']['path'])
            except BaseException as exc:
                passed=False;error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.immutable(rt.DIR/'independent-verification.json',dict(passed=passed,metadata_only=True,aggregate=aggregate,
            old_records_preserved=True,new_LR_fits=0,full_round_started=False,error=error))
        summary=dict(passed=passed,status='stability-review-complete' if passed else 'stopped',error=error,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,role_results=rows,
            permissions=assets.access_snapshot(),gpu=mon.finish(windows),timings=clock.phases,resources=resources,
            aggregate=aggregate,old_qualification=dict(finite_checks=144,qualified=0,weak=123,preserved=True),
            new_LR_fits=0,full_round_started=False,A1_started=False,old_qualification_rewritten=False)
        c.immutable(rt.DIR/'summary.json',summary)
        try:rendered=report.render(rt.DIR/'summary.json')
        except BaseException as exc:
            passed=False
            c.immutable(rt.DIR/'report-error.json',dict(passed=False,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            target=c.DOC/'stability-sr1-stop-fallback-20261104.md'
            c.atomic(target,('# KSI1-SR1收尾记录\n\n'+c.data_bytes(summary).decode()).encode('utf8'))
            rendered=dict(passed=False,report=c.descriptor(target),fallback=True)
        c.immutable(rt.DIR/'report-index.json',rendered)
        c.immutable(rt.DIR/'terminal-status.json',dict(passed=passed,error=error,activity_seconds=clock.activity(),
            full_round_started=False,new_LR_fits=0,old_qualification_preserved=True))
        c.event(operation='SR1-complete',passed=passed,old_qualification_preserved=True)
        logfile=c.OUT/'logs'/(clock.session+'.jsonl');logcopy=rt.DIR/'audit/sealed-access.jsonl'
        if c.fs(logfile).exists():c.atomic(logcopy,c.fs(logfile).read_bytes())
        files=[rt.DIR/'summary.json',rt.DIR/'terminal-status.json',rt.DIR/'report-index.json',c.ROOT/rendered['report']['path']]
        for n in ('contract.json','execution.json','inventory.json','engineering-complete.json','training-verifications-complete.json','independent-verification.json',
            'audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(rt.DIR/n).exists():files.append(rt.DIR/n)
        for row in rows:
            files.append(c.ROOT/row['barrier']['path'])
            if 'result' in row:files.append(c.ROOT/row['result']['path'])
        c.seal(rt.DIR/('complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,new_LR_fits=0,
            old_results_preserved=True,full_round_started=False,activity_seconds=clock.activity())
        clock.checkpoint('stability-complete-awaiting-decision' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
