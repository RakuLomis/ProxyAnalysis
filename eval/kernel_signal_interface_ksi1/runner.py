"""KSI1 independent fixed12 source pilot; no full-run or A1 authorization."""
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
import runtime

def activate():
    clock=runtime.Clock();c.initialize(clock);runtime.authorize();clock.guard();return clock

def launch():
    clock=activate();support=c.ROOT/'eval/kernel_transfer_analysis_kta1'
    own={p.name:c.sha(p) for p in c.CODE.glob('*.py')};extra={p.name:c.sha(p) for p in support.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(dict(files=own,support_files=extra))).hexdigest()
    directory=c.OUT/'source-snapshots'/token
    for origin,registry,targetdir in ((c.CODE,own,directory),(support,extra,directory/'kta1_support')):
        for name,digest in registry.items():
            source=origin/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=targetdir/name
            if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
            c.checked(target,digest,'KSI1 frozen own/support source handoff')
    execution=dict(passed=True,files=own,support_files=extra,source_sha256=token,snapshot=c.rel(directory),
        pilot_only=True,full_round_authorized=False,model_or_loss_change=False)
    c.immutable(c.OUT/'execution.json',execution)
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent)
    c.require(not c.fs(console).exists(),'new pilot log, preserve previous attempts')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        process=subprocess.Popen([sys.executable,'-u',str(directory/'runner.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=process.pid,launcher_pid=os.getpid(),started_unix=time.time(),
            console=c.rel(console),pilot_only=True))
        print(json.dumps(dict(started=True,pid=process.pid,console=c.rel(console))),flush=True)
        return process.wait()

def save_tensor(path,value):
    from io import BytesIO
    c.require(not c.fs(path).exists(),'no overwrite of new pilot response')
    buffer=BytesIO();torch.save(value,buffer);c.atomic(path,buffer.getvalue())

def main():
    clock=activate();sys.path.insert(1,str(c.CODE/'kta1_support'))
    import assets,numerics,prediction_path,report,verify,forecast,convex_head,bounded_hessian,resource_runtime,monitor
    mon=monitor.Monitor();mon.start();pool=None;windows=[];roles=[];metadata=None;P1=None;results=[];error=None;passed=False
    numeric_windows=[];started=time.perf_counter();references=0
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'KSI1 original CUDA64 numerical path')
        with clock.phase('P0-authenticated-assets'):
            metadata=assets.stage();cfg=metadata['cfg'];roles=metadata['pilot_roles']
            c.require(len(roles)==12,'exact inherited fixed12 source tasks')
            c.immutable(c.OUT/'inventory.json',metadata)
            contract=dict(passed=True,experiment='KSI1',pilot_only=True,source_tasks=120,pilot_ids=[r['id'] for r in roles],
                source_snapshot=c.read(c.OUT/'execution.json'),plan=c.descriptor(c.PLAN),
                execution_contract=c.descriptor(c.ROOT/'plan/KSI1-pilot-execution-contract-20261104.md'),
                budget_authority=c.descriptor(c.OUT/'budget/authorization.json'),
                actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,
                target_U_training_numeric_allowed=False,source_query_post_offline_diagnostic_allowed=True,
                full_round_authorized=False,new_method_training_allowed=False,reference_tasks_max=84)
            c.immutable(c.OUT/'contract.json',contract);assets.configure(metadata)
            c.seal(c.OUT/'P0/complete.json',[c.OUT/'inventory.json',c.OUT/'contract.json',c.OUT/'execution.json'],
                metadata_only=True,source_tasks=120,pilot_tasks=12,new_model_fits=0)
        with clock.phase('engineering-synthetic'):
            authority=convex_head.configure(c.sha(c.CODE/'convex_head.py'))
            adapter=bounded_hessian.install(convex_head,guard=c.guard)
            engineering=dict(passed=True,numerical=authority,hessian_adapter=adapter,synthetic=numerics.synthetic(),
                P1=prediction_path.engineering(),assets=assets.engineering(),verifier=verify.engineering(),model_or_loss_changed=False)
            c.immutable(c.OUT/'engineering-complete.json',engineering)
            pool=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
        with clock.phase('P1-frozen-prediction-decomposition'):
            frame=assets.prediction_frame([r['id'] for r in roles]);P1=prediction_path.run(frame,cfg,roles)
        def work(pack):
            begin=time.time();sid=pack['role']['id'];key=hashlib.sha256(sid.encode()).hexdigest()[:20]
            directory=c.OUT/'roles'/key;training=numerics.run_training(pack,guard=c.guard)
            def emit(stage,**fields):
                fields.setdefault('role_id',sid);c.progress(stage,**fields)
            refs=numerics.run_references(pack,training,guard=c.guard,progress=emit)
            save_tensor(directory/'training-response.pt',training);save_tensor(directory/'references.pt',refs)
            md=dict(passed=True,role_id=sid,training=training['metadata'],references=refs['metadata'],
                role_seconds=time.time()-begin,load_seconds=pack.get('_load_seconds',0.),
                source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
            c.immutable(directory/'training-response.json',md)
            marker=directory/'training-response-complete.json'
            c.seal(marker,[directory/'training-response.pt',directory/'references.pt',directory/'training-response.json',c.OUT/'contract.json'],
                role_id=sid,training_response_sealed=True,source_query_reads=0,H_reads=0,query_pre_reads=0)
            return dict(role_id=sid,directory=c.rel(directory),barrier=c.descriptor(marker),metadata=md)
        with clock.phase('P2-P3-fixed12-training-side'):
            begin=time.time()
            try:
                for first in range(0,len(roles),4):
                    packs=[]
                    for role in roles[first:first+4]:
                        t=time.perf_counter();pack=assets.load_role(role);pack['_load_seconds']=time.perf_counter()-t;packs.append(pack)
                    rows=pool.map(work,packs);results.extend(rows)
                    references=sum(v['metadata']['references']['reference_tasks'] for v in results)
                    c.write(c.OUT/'training-response-registry.json',dict(passed=True,roles=results,reference_tasks=references))
                    c.progress('KSI1-training-side-complete',roles=len(results),total=12,reference_tasks=references)
                    del packs;assets.clear_cache();pool.scope_cleanup('ksi1-response-batch')
            finally:windows.append((begin,time.time()))
            c.require(len(results)==12 and references<=84,'fixed training side completed within reference cap')
            c.seal(c.OUT/'training-responses-complete.json',[c.OUT/'training-response-registry.json',*[c.ROOT/r['barrier']['path'] for r in results]],
                training_response_sealed=True,roles=12,reference_tasks=references,source_query_numeric_reads=0)
        with clock.phase('P4-frozen-query-diagnostic'):
            for item in results:
                query_started=time.perf_counter()
                role=next(r for r in roles if r['id']==item['role_id']);pack=assets.load_role(role)
                directory=c.ROOT/item['directory'];query=assets.query(role,item['barrier'])
                training=torch.load(c.checked(directory/'training-response.pt',c.read(c.ROOT/item['barrier']['path'])['files'][c.rel(directory/'training-response.pt')],
                    'sealed training-side response'),map_location='cuda',weights_only=True)
                refs=torch.load(c.checked(directory/'references.pt',c.read(c.ROOT/item['barrier']['path'])['files'][c.rel(directory/'references.pt')],
                    'sealed numerical references'),map_location='cuda',weights_only=True)
                diagnostic=numerics.query_eval(query,pack,training,refs,guard=c.guard)
                c.immutable(directory/'query-diagnostic.json',diagnostic)
                item['query_diagnostic']=c.descriptor(directory/'query-diagnostic.json')
                item['query_seconds']=time.perf_counter()-query_started
                item['query_summary']=dict(derivative_qualified=diagnostic.get('derivative_qualified'),
                    finite_checks=len(diagnostic.get('finite_checks',[])),
                    weak_checks=sum(r.get('weak_or_unresolved',False) for r in diagnostic.get('finite_checks',[])))
                del pack,query,training,refs;assets.clear_cache();pool.scope_cleanup('ksi1-query-role')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc());clock.closing=True
        c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),old_results_unchanged=True))
    finally:
        clock.closing=True
        try:resources=pool.close() if pool else dict(initialized=False)
        except BaseException as exc:resources=dict(error=str(exc));passed=False
        gpu=mon.finish(windows)
        permissions=assets.access_snapshot() if callable(getattr(assets,'access_snapshot',None)) else {}
        summary=dict(passed=passed,experiment='KSI1',status='pilot-complete-awaiting-full-budget' if passed else 'stopped',error=error,
            P1=P1,role_summaries=results,scope_counts=dict(source_metadata=120,pilot_expected=12,completed_training_roles=len(results),
                completed_query_roles=sum('query_diagnostic' in x for x in results)),reference_tasks=references,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,timings=clock.phases,
            gpu=gpu,resources=resources,permissions=permissions,actual_H_completed=False,full_round_started=False,
            budget_forecast=forecast.estimate(results,clock.activity()),
            full_budget_requires_confirmation=True)
        c.immutable(c.OUT/'pilot-summary.json',summary)
        closeout_errors=[]
        try:proof=verify.verify(c.OUT/'pilot-summary.json')
        except BaseException as exc:
            passed=False;proof=dict(passed=False,closeout_error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            closeout_errors.append(dict(stage='independent-verification',**proof['closeout_error']))
        c.immutable(c.OUT/'independent-verification.json',proof)
        try:rendered=report.render(c.OUT/'pilot-summary.json')
        except BaseException as exc:
            passed=False;closeout_errors.append(dict(stage='report',type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            fallback=c.DOC/'pilot-stop-fallback-20261104.md'
            c.atomic(fallback,('# KSI1先导收尾记录\n\n'+c.data_bytes(dict(summary=summary,closeout_errors=closeout_errors)).decode()).encode('utf8'))
            rendered=dict(passed=False,report=c.descriptor(fallback),fallback=True)
        c.immutable(c.OUT/'report-index.json',rendered)
        c.immutable(c.OUT/'terminal-status.json',dict(passed=passed,execution_error=error,closeout_errors=closeout_errors,
            pilot_only=True,old_results_unchanged=True,activity_seconds=clock.activity()))
        c.event(operation='KSI1_pilot_terminal',passed=passed,reference_tasks=references,full_round_started=False)
        log=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(log).exists():c.atomic(snapshot,c.fs(log).read_bytes())
        files=[c.OUT/'pilot-summary.json',c.OUT/'terminal-status.json',c.OUT/'independent-verification.json',c.OUT/'report-index.json',c.ROOT/rendered['report']['path']]
        for name in ('contract.json','inventory.json','execution.json','engineering-complete.json','training-responses-complete.json',
            'training-response-registry.json','audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        c.seal(c.OUT/('pilot-complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,
            pilot_only=True,actual_H_completed=False,full_round_started=False,activity_seconds=clock.activity())
        clock.checkpoint('awaiting-full-budget' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,activity_seconds=clock.activity(),reference_tasks=references)),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
