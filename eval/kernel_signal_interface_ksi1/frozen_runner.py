"""Full120 frozen diagnostics: no fitting, Hessian or implicit sensitivity."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-signal-interface-ksi1/run-01'
os.environ['KTA1_DOCUMENT_RELATIVE']='docs/kernel-signal-interface-ksi1'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
from io import BytesIO
import common as c
import frozen_runtime as rt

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
            c.checked(target,digest,'frozen120 source handoff')
    c.immutable(rt.DIR/'execution.json',dict(passed=True,files=own,support_files=extra,snapshot=c.rel(snapshot),source_sha256=token))
    console=rt.DIR/'logs/console.log';c.ensure_directory(console.parent);c.require(not c.fs(console).exists(),'new frozen120 console')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'frozen_runner.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(rt.DIR/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),started_unix=time.time(),console=c.rel(console)))
        print(json.dumps(dict(started=True,pid=child.pid,console=c.rel(console))),flush=True);return child.wait()

def predictions(frame,cfg,roles,module):
    value=module.derive(frame,cfg,roles);directory=rt.DIR/'P1';files=[]
    stream=BytesIO();pq.write_table(pa.Table.from_pandas(value['transmission'],preserve_index=False),stream,compression='zstd')
    p=directory/'prediction-transmission.parquet';c.atomic(p,stream.getvalue());files.append(p)
    for name,key in (('CE-change-by-transition.csv','transitions'),('competition-flows.csv','flows')):
        p=directory/name;c.atomic(p,value[key].to_csv(index=False).encode('utf-8-sig'));files.append(p)
    p=directory/'margin-crossings.csv';c.atomic(p,value['transmission'].to_csv(index=False).encode('utf-8-sig'));files.append(p)
    for key,table in value['partitions'].items():
        p=directory/('by-'+key+'.csv');c.atomic(p,table.to_csv(index=False).encode('utf-8-sig'));files.append(p)
    p=directory/'summary.json';c.immutable(p,value['summary']);files.append(p)
    marker=directory/'complete.json';c.seal(marker,files,new_training=0,new_predictions=0,new_bootstrap=0)
    return dict(passed=True,summary=value['summary'],complete=c.descriptor(marker),rows=len(frame))

def main():
    clock=activate();sys.path.insert(1,str(c.CODE/'kta1_support'))
    import frozen_assets as assets,frozen_math as math,frozen_report as report
    import prediction_path,convex_head as head,resource_runtime,monitor
    started=time.perf_counter();passed=False;error=None;rows=[];P1=None;pool=None;windows=[];mon=monitor.Monitor();mon.start()
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'same CUDA64 frozen analysis')
        with clock.phase('F0-authentication'):
            c.immutable(rt.DIR/'contract.json',dict(passed=True,stage='source-full',source_tasks=120,full_round_authorized=True,
                frozen_source_full_authorized=True,frozen120allowed=True,frozen_only=True,newfits=0,new_model_fits=0,
                new_Hessians=0,new_derivative_checks=0,new_generation=0,A1_authorized=False,
                actual_H_allowed=False,actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
                source_query_post_offline_diagnostic_allowed=True,execution=c.descriptor(rt.DIR/'execution.json'),
                execution_plan=c.descriptor(c.ROOT/'plan/KSI1-frozen-full-execution-contract-20261104.md'),
                budget=c.descriptor(rt.DIR/'budget/origin.json')))
            stage=assets.stage();roles=stage['roles'];c.require(len(roles)==120,'fixed full120 registered source roles')
            c.immutable(rt.DIR/'inventory.json',stage)
            assets.configure(stage)
        with clock.phase('F1-engineering'):
            c.immutable(rt.DIR/'engineering-complete.json',dict(passed=True,
                original_head=head.configure(c.sha(c.CODE/'convex_head.py')),assets=assets.engineering(),
                numerical=math.synthetic(),predictions=prediction_path.engineering(),report=report.engineering()))
            pool=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
        with clock.phase('F2-full-frozen-prediction-ledger'):
            frame=assets.prediction_frame([r['id'] for r in roles]);P1=predictions(frame,stage['cfg'],roles,prediction_path)
            del frame
        def work(pack):
            sid=pack['role']['id'];directory=rt.DIR/'roles'/hashlib.sha256(sid.encode()).hexdigest()[:20]
            value=math.training(pack,guard=c.guard);p=directory/'training-diagnostic.json';c.immutable(p,value)
            marker=directory/'training-response-complete.json'
            c.seal(marker,[p,rt.DIR/'contract.json'],role_id=sid,training_response_sealed=True,new_model_fits=0)
            return dict(role_id=sid,directory=c.rel(directory),barrier=c.descriptor(marker),training=c.descriptor(p))
        with clock.phase('F3-all120-training-side-frozen-risk'):
            begin=time.time()
            try:
                for first in range(0,120,4):
                    packs=[assets.load_role(role) for role in roles[first:first+4]]
                    rows.extend(pool.map(work,packs));c.write(rt.DIR/'training-registry.json',dict(passed=True,roles=rows))
                    c.progress('frozen120-training',completed=len(rows),total=120)
                    del packs;assets.clear_cache();pool.scope_cleanup('frozen-training-batch')
            finally:windows.append((begin,time.time()))
            c.seal(rt.DIR/'training-responses-complete.json',[rt.DIR/'training-registry.json',*[c.ROOT/r['barrier']['path'] for r in rows]],
                roles=120,training_response_sealed=True,new_model_fits=0,new_Hessians=0)
        with clock.phase('F4-all120-exact-endpoint-query'):
            for item in rows:
                role=next(r for r in roles if r['id']==item['role_id']);pack=assets.load_role(role)
                query=assets.query(role,item['barrier']);value=math.query(pack,query,guard=c.guard)
                p=c.ROOT/item['directory']/'endpoint-diagnostic.json';c.immutable(p,value);item['query']=c.descriptor(p)
                del pack,query;assets.clear_cache()
                if sum('query' in r for r in rows)%12==0:
                    c.progress('frozen120-query',completed=sum('query' in r for r in rows),total=120)
                    pool.scope_cleanup('frozen-query-chunk')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc());clock.closing=True
        c.immutable(rt.DIR/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),old_results_preserved=True))
    finally:
        clock.closing=True
        try:resources=pool.close() if pool else dict(initialized=False)
        except BaseException as exc:resources=dict(error=str(exc));passed=False
        if passed:
            try:
                c.require(len(rows)==120 and all('query' in row for row in rows),'all120 training/query diagnostics')
                c.verify_receipt(rt.DIR/'training-responses-complete.json');c.verify_receipt(c.ROOT/P1['complete']['path'])
                for row in rows:
                    c.verify_receipt(c.ROOT/row['barrier']['path'])
                    for key in ('training','query'):
                        c.checked(c.ROOT/row[key]['path'],row[key]['sha256'],'new frozen diagnostic readback')
            except BaseException as exc:
                passed=False;error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.immutable(rt.DIR/'independent-verification.json',dict(passed=passed,error=error,roles=len(rows),
            completed_query_roles=sum('query' in r for r in rows),new_model_fits=0,new_Hessians=0,old_results_preserved=True))
        summary=dict(passed=passed,status='frozen120-complete' if passed else 'stopped',error=error,
            P1=P1,roles=rows,permissions=assets.access_snapshot(),gpu=mon.finish(windows),resources=resources,
            timings=clock.phases,activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,
            source_tasks_expected=120,new_model_fits=0,new_Hessians=0,new_derivative_checks=0,A1_started=False,actual_H_started=False,
            original_derivative_branch_closed=True,old_qualification=dict(original=0,fine=120,frozen=85,total=144,preserved=True))
        c.immutable(rt.DIR/'summary.json',summary)
        try:rendered=report.render(rt.DIR/'summary.json')
        except BaseException as exc:
            passed=False;c.immutable(rt.DIR/'report-error.json',dict(passed=False,message=str(exc),traceback=traceback.format_exc()))
            target=c.DOC/'frozen-full-stop-fallback-20261104.md';c.atomic(target,('# 冻结诊断收尾\n\n'+c.data_bytes(summary).decode()).encode('utf8'))
            rendered=dict(passed=False,report=c.descriptor(target),fallback=True)
        c.immutable(rt.DIR/'report-index.json',rendered)
        c.immutable(rt.DIR/'terminal-status.json',dict(passed=passed,error=error,activity_seconds=clock.activity(),
            source_roles_completed=sum('query' in r for r in rows),new_model_fits=0,new_Hessians=0,A1_started=False))
        c.event(operation='KSI1-frozen120-terminal',passed=passed,old_results_preserved=True)
        log=c.OUT/'logs'/(clock.session+'.jsonl');copy=rt.DIR/'audit/sealed-access.jsonl'
        if c.fs(log).exists():c.atomic(copy,c.fs(log).read_bytes())
        files=[rt.DIR/'summary.json',rt.DIR/'terminal-status.json',rt.DIR/'report-index.json',c.ROOT/rendered['report']['path'],
            *[c.ROOT/d['path'] for d in rendered.get('attachments',[])]]
        for name in ('execution.json','contract.json','inventory.json','engineering-complete.json','independent-verification.json',
            'training-responses-complete.json','audit/sealed-access.jsonl','stop-record.json','report-error.json'):
            if c.fs(rt.DIR/name).exists():files.append(rt.DIR/name)
        if P1:files.append(c.ROOT/P1['complete']['path'])
        for row in rows:
            files.extend([c.ROOT/row['training']['path'],c.ROOT/row['barrier']['path']])
            if 'query' in row:files.append(c.ROOT/row['query']['path'])
        c.seal(rt.DIR/('complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,
            source_roles_completed=sum('query' in r for r in rows),old_results_preserved=True,new_model_fits=0,new_Hessians=0,
            A1_started=False,activity_seconds=clock.activity())
        clock.checkpoint('frozen120-closed' if passed else 'frozen120-stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,roles=len(rows),activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
