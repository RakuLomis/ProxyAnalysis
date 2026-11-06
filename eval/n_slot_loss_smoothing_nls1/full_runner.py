"""Complete NLS1 source120, with strict model/post/prediction/truth barriers."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/n-slot-loss-smoothing-nls1/run-01/full'
os.environ['KTA1_DOCUMENT_RELATIVE']='docs/n-slot-loss-smoothing-nls1'
os.environ['NLS1_EXECUTION_STAGE']='source-full'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import torch
import ast,hashlib,json,subprocess,sys,threading,time,traceback
from io import BytesIO
import common as c
import full_runtime as rt

def activate():
    rt.authorize();clock=rt.Clock();c.initialize(clock);clock.guard();return clock

def launch():
    clock=activate();support=c.ROOT/'eval/kernel_transfer_analysis_kta1'
    own={p.name:c.sha(p) for p in c.CODE.glob('*.py')};extra={p.name:c.sha(p) for p in support.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(dict(files=own,support_files=extra))).hexdigest();snapshot=c.OUT/'source-snapshots'/token
    for origin,registry,targetdir in ((c.CODE,own,snapshot),(support,extra,snapshot/'kta1_support')):
        for name,digest in registry.items():
            source=origin/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=targetdir/name
            if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
            c.checked(target,digest,'NLS1 full immutable source handoff')
    c.immutable(c.OUT/'execution.json',dict(passed=True,files=own,support_files=extra,source_sha256=token,
        snapshot=c.rel(snapshot),stage='source-full',actual_H_allowed=False))
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent);c.require(not c.fs(console).exists(),'new full console; previous stops preserved')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'full_runner.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),started_unix=time.time(),console=c.rel(console)))
        print(json.dumps(dict(started=True,pid=child.pid,console=c.rel(console))),flush=True);return child.wait()

def parquet(path,frame):
    c.require(not c.fs(path).exists(),'new immutable frame payload')
    buf=BytesIO();pq.write_table(pa.Table.from_pandas(frame,preserve_index=False),buf,compression='zstd');c.atomic(path,buf.getvalue())

def tensor(path,value):
    c.require(not c.fs(path).exists(),'new immutable numerical arrays')
    buf=BytesIO();torch.save(value,buf);c.atomic(path,buf.getvalue())

def worker_source_proof():
    old=ast.parse(c.fs(c.CODE/'runner.py').read_text(encoding='utf-8-sig'))
    oldmain=next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    a=next(n for n in ast.walk(oldmain) if isinstance(n,ast.FunctionDef) and n.name=='work')
    b=next(n for n in ast.parse(c.fs(c.CODE/'training.py').read_text(encoding='utf-8-sig')).body
        if isinstance(n,ast.FunctionDef) and n.name=='work')
    c.require(ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False),'same accepted pilot worker AST')
    return dict(passed=True,worker_AST_sha256=hashlib.sha256(ast.dump(a,include_attributes=False).encode()).hexdigest(),
        objective_unchanged=True,solver_policy_unchanged=True)

def main():
    clock=activate();sys.path.insert(1,str(c.CODE/'kta1_support'))
    import full_assets as assets,full_evaluation_io as eio,full_statistics as stats
    import full_verify as verify,full_report as report
    import convex_head as head,objective,diagnostics,training,resource_runtime,monitor
    mon=monitor.Monitor();mon.start();pool=None;windows=[];new=[];records=[];old=[];error=None;passed=False
    stage=None;registry_desc=None;models_desc=None;pred_desc=None;eval_desc=None;evsummary=None
    started=time.perf_counter();barriers={};fit_batches=[];closeout=[];count_lock=threading.RLock()
    def stamp(name):
        barriers[name]=dict(sequence=len(barriers)+1,monotonic=time.monotonic(),unix=time.time())
        c.write(c.OUT/'barrier-progress.json',dict(passed=True,barriers=barriers))
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'full production uses original CUDA float64')
        with clock.phase('F0-source-contract-reuse-and-engineering'):
            c.immutable(c.OUT/'contract.json',dict(passed=True,experiment='NLS1',stage='source-full',source_tasks=120,
                full_round_authorized=True,actual_H_allowed=False,actual_H_pre_allowed=False,
                source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
                new_models=360,reuse_pilot=36,new_fit_limit=324,old_references=480,logical_endpoints=840,
                new_prediction_rows=8640,total_scored_rows=20160,n_loss_temperature=.25,other_temperature=1.,
                inference_temperature=1.,outer_temperature_prefactor=True,lambda_W=.0025,bias_regularized=False,
                execution=c.descriptor(c.OUT/'execution.json'),plan=c.descriptor(c.PLAN),
                recovery_contract=c.descriptor(c.ROOT/'plan/NLS1-full-source-recovery-contract-20261104.md'),
                authority=c.descriptor(c.OUT/'budget/authorization.json')))
            stage=assets.stage();assets.configure(stage);eio.configure(stage)
            c.immutable(c.OUT/'inventory.json',stage)
            new=[{**e,'origin':'pilot','reused_pilot':True} for e in stage['reuse_endpoints']]
            records=[{**r,'origin':'pilot'} for r in stage['reuse_role_records']];old=stage['old_references']
            c.require(len(new)==36 and len(records)==12 and len(old)==480,'exact pilot and baseline reuse')
            engineering=dict(passed=True,worker=worker_source_proof(),
                numerical_source=head.configure(c.sha(c.CODE/'convex_head.py')),assets=assets.engineering(),
                evaluation=eio.engineering(),statistics=stats.engineering(),verifier=verify.engineering(),report=report.engineering())
            c.immutable(c.OUT/'engineering-complete.json',engineering)
            pool=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
            forecast=c.read(rt.PARENT/'full-budget-recommendation.json')
            clock.forecast(forecast['conservative_remaining_seconds'],'full-initial-budget-check')
        wanted={(r['id'],k) for r in stage['roles'] for k in ('K00P','K11P','K11Pperm')}
        reused={(e['scope_id'],e['kernel']) for e in new};remaining_roles=[r for r in stage['roles'] if r['id'] not in stage['pilot_ids']]
        c.require(len(remaining_roles)==108 and len(wanted-reused)==324,'only missing324 fits')
        def work(job):
            result=training.work(job);result.update(arm=result['kernel']+'_A1',reused_pilot=False,origin='full')
            with count_lock:
                key=(result['scope_id'],result['kernel'])
                c.require(key in wanted-reused and key not in {(e['scope_id'],e['kernel']) for e in new},'single new fit per registered cell')
                new.append(result)
                c.write(c.OUT/'accepted-model-progress.json',dict(passed=True,new_endpoints=new,reused=36,new_fits=len(new)-36))
            return result
        with clock.phase('F1-remaining324-source-classifiers'):
            begin=time.time();prep_times=[]
            try:
                for first in range(0,108,4):
                    jobs=[]
                    for role in remaining_roles[first:first+4]:
                        tick=time.perf_counter();pack=assets.load_role(role);load=time.perf_counter()-tick;tick=time.perf_counter()
                        alias=diagnostics.aliases(pack,head,objective);pack['_aliases']=alias;diag=diagnostics.gradient_comparison(pack)
                        directory=c.OUT/'roles'/hashlib.sha256(role['id'].encode()).hexdigest()[:20]
                        c.immutable(directory/'aliases.json',alias);c.immutable(directory/'diagnostics.json',diag)
                        preparation=time.perf_counter()-tick;prep_times.append(load+preparation)
                        records.append(dict(role_id=role['id'],alias=c.descriptor(directory/'aliases.json'),
                            diagnostics=c.descriptor(directory/'diagnostics.json'),load_seconds=load,
                            preparation_seconds=preparation,origin='full'))
                        jobs.extend((pack,k) for k in ('K00P','K11P','K11Pperm'))
                    tick=time.perf_counter();pool.map(work,jobs);wall=time.perf_counter()-tick;fit_batches.append(wall)
                    c.write(c.OUT/'training-registry-progress.json',dict(passed=True,new_endpoints=new,old_references=old,role_records=records))
                    left=360-len(new);remain=left/12*max(fit_batches)*1.5+(left/3)*max(prep_times)*1.5+1740.
                    clock.forecast(remain,'source-fit-budget-check')
                    c.progress('NLS1-full-fit-progress',accepted_A1=len(new),reused_pilot=36,new_full_fits=len(new)-36,total_A1=360)
                    del jobs,pack;assets.clear_cache();pool.scope_cleanup('nls1-full-source-batch')
            finally:windows.append((begin,time.time()))
        with clock.phase('F2-all840-models-global-seal'):
            c.require(len(new)==360 and len(records)==120 and {(e['scope_id'],e['kernel']) for e in new}==wanted,'complete source matrix')
            new.sort(key=lambda e:(e['scope_id'],e['kernel']));records.sort(key=lambda r:r['role_id'])
            allentries=new+old;registry=dict(passed=True,new_endpoints=new,old_references=old,endpoints=allentries,role_records=records)
            c.immutable(c.OUT/'model-registry.json',registry);registry_desc=c.descriptor(c.OUT/'model-registry.json')
            files=[c.OUT/'model-registry.json',c.OUT/'contract.json',c.OUT/'engineering-complete.json']
            for e in allentries:files.extend([c.ROOT/e['model']['path'],c.ROOT/e['metadata']['path']])
            c.seal(c.OUT/'models-complete.json',files,source_only=True,contract_sha256=c.sha(c.OUT/'contract.json'),
                new_models=360,old_refs=480,logical_endpoints=840,logical=840,reused_pilot=36,new_full_fits=324)
            models_desc=c.descriptor(c.OUT/'models-complete.json');stamp('models_sealed')
        with clock.phase('F3-source-post-only-new-predictions'):
            stamp('query_post_started');predictions=[]
            for number,role in enumerate(stage['roles'],1):
                es=[e for e in new if e['scope_id']==role['id']];states={}
                for e in es:
                    states[e['kernel']]=torch.load(c.checked(c.ROOT/e['model']['path'],e['model']['sha256'],'accepted new source classifier'),
                        map_location='cuda:0',weights_only=True)
                first=states['K00P'];post=eio.querypost(role,models_desc,coordinates=first);x=post['x']
                for kernel,state in states.items():
                    c.require(torch.equal(state['mu'],first['mu']) and torch.equal(state['scale'],first['scale']),
                        'same original model scales; test post never refits them')
                    z=(x@state['weight'].T+state['bias']).detach().cpu().numpy()
                    c.require(z.shape==(24,6),'new post-only logits shape')
                    for i,vid in enumerate(post['visit_ids']):
                        predictions.append(dict(scope_id=role['id'],arm=kernel+'_A1',visit_id=vid,
                            **{'logit_'+str(k):float(z[i,k]) for k in range(6)}))
                del states,post,x
                if number%12==0:c.progress('NLS1-new-prediction-progress',roles=number,total=120)
            frame=pd.DataFrame(predictions);identity=['scope_id','arm','visit_id']
            c.require(len(frame)==8640 and not frame.duplicated(identity).any() and not frame.isna().any().any()
                and frame.groupby(['scope_id','arm']).size().eq(24).all(),'all8640 label-free query predictions')
            parquet(c.OUT/'new-predictions.parquet',frame)
            c.seal(c.OUT/'predictions-complete.json',[c.OUT/'new-predictions.parquet',c.OUT/'models-complete.json'],
                new_prediction_rows=8640,source_roles=120,labels_read=False,labels_decoded=False,
                models_complete_sha256=models_desc['sha256'])
            pred_desc=c.descriptor(c.OUT/'predictions-complete.json');stamp('new_predictions_sealed')
        with clock.phase('F4-labels-old-reference-and-scored-inputs'):
            stamp('labels_and_old_scored_started');truth=[]
            for role in stage['roles']:truth.append(eio.labels(role,pred_desc).assign(scope_id=role['id']))
            truth=pd.concat(truth,ignore_index=True);keys=['scope_id','visit_id']
            c.require(len(truth)==2880 and not truth.duplicated(keys).any(),'one current source truth per role visit')
            historic=eio.old_predictions(pred_desc)
            comparison=historic.merge(truth,on=keys,suffixes=('_old','_new'),validate='many_to_one')
            for key in ('content_id','label_id','protocol','is_U','true_class'):
                c.require((comparison[key+'_old'].to_numpy()==comparison[key+'_new'].to_numpy()).all(),'same historical/current query truth '+key)
            columns=identity+stats.LOGITS
            oldraw=historic[columns].copy();allraw=pd.concat([frame,oldraw],ignore_index=True)
            labeled=allraw.merge(truth,on=keys,validate='many_to_one')
            c.require(len(labeled)==20160 and labeled.groupby(['scope_id','arm']).size().eq(24).all(),'complete seven-pipeline score input')
            scored=stats.score(labeled,stage['cfg']);parquet(c.OUT/'evaluation/scored-predictions.parquet',scored)
            c.seal(c.OUT/'evaluation/scored-inputs-complete.json',[c.OUT/'evaluation/scored-predictions.parquet',c.OUT/'predictions-complete.json'],
                rows=20160,new_prediction_rows=8640,old_reference_rows=11520,source_only=True)
            stamp('scored_inputs_sealed')
        with clock.phase('F5-shared-content-statistics'):
            stamp('statistics_started');result=stats.evaluate(scored,stage['cfg'],guard=c.guard);evsummary=result['summary']
            files=[c.OUT/'evaluation/scored-inputs-complete.json']
            c.immutable(c.OUT/'evaluation/summary.json',evsummary);files.append(c.OUT/'evaluation/summary.json')
            for name,df in result['tables'].items():
                path=c.OUT/'evaluation'/(name+'.csv');c.atomic(path,df.to_csv(index=False).encode('utf-8-sig'));files.append(path)
            tensor(c.OUT/'evaluation/statistical-arrays.pt',result['arrays']);files.append(c.OUT/'evaluation/statistical-arrays.pt')
            c.seal(c.OUT/'evaluation/complete.json',files,source_only=True,rows=20160,draws=10000,
                bootstrap_seed=2026110401,main_candidate='K11P_A1',family_comparisons=5,actual_H_completed=False)
            eval_desc=c.descriptor(c.OUT/'evaluation/complete.json')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc());clock.closing=True
        c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),
            accepted_A1=len(new),new_fits=len(new)-36 if new else 0,old_results_preserved=True))
    finally:
        clock.closing=True
        try:resources=pool.close() if pool else dict(initialized=False)
        except BaseException as exc:resources=dict(error=str(exc));passed=False;closeout.append(dict(stage='resource-close',message=str(exc)))
        permissions=dict(training=assets.access_snapshot(),evaluation=eio.access_snapshot())
        summary=dict(passed=passed,status='source-full-complete' if passed else 'stopped',error=error,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,timings=clock.phases,gpu=mon.finish(windows),
            resources=resources,permissions=permissions,training_registry=registry_desc,models_complete=models_desc,
            predictions_complete=pred_desc,evaluation_complete=eval_desc,evaluation_summary=evsummary,
            barriers=barriers,reused_pilot_models=36,accepted_A1=len(new),new_full_fits=max(0,len(new)-36),
            old_references=len(old),actual_H_completed=False,source_only=True,old_results_preserved=True,
            fit_batch_wall_seconds=fit_batches)
        c.immutable(c.OUT/'summary.json',summary)
        try:proof=verify.run(c.OUT/'summary.json')
        except BaseException as exc:
            passed=False;proof=dict(passed=False,error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            closeout.append(dict(stage='independent-verification',**proof['error']))
        c.immutable(c.OUT/'independent-verification.json',proof)
        try:rendered=report.render(c.OUT/'summary.json',verification=proof)
        except BaseException as exc:
            passed=False;closeout.append(dict(stage='report',type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            path=c.DOC/'full-stop-fallback-20261104.md';c.atomic(path,('# NLS1完整源内收尾\n\n'+c.data_bytes(dict(summary=summary,closeout_errors=closeout)).decode()).encode('utf8'))
            rendered=dict(passed=False,report=c.descriptor(path),fallback=True)
        c.immutable(c.OUT/'report-index.json',rendered)
        c.immutable(c.OUT/'terminal-status.json',dict(passed=passed,execution_error=error,closeout_errors=closeout,
            accepted_A1=len(new),reused_pilot=36,new_full_fits=max(0,len(new)-36),activity_seconds=clock.activity(),
            actual_H_completed=False,business_evaluation_completed=evsummary is not None))
        c.event(operation='NLS1-source-full-terminal',passed=passed,actual_H_completed=False)
        log=c.OUT/'logs'/(clock.session+'.jsonl');copy=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(log).exists():c.atomic(copy,c.fs(log).read_bytes())
        files=[c.OUT/'summary.json',c.OUT/'terminal-status.json',c.OUT/'independent-verification.json',
            c.OUT/'report-index.json',c.ROOT/rendered['report']['path'],*[c.ROOT/d['path'] for d in rendered.get('attachments',[])]]
        for name in ('contract.json','execution.json','inventory.json','engineering-complete.json','model-registry.json',
            'models-complete.json','new-predictions.parquet','predictions-complete.json','evaluation/complete.json',
            'barrier-progress.json','audit/sealed-access.jsonl','stop-record.json','accepted-model-progress.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        c.seal(c.OUT/('complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,
            source_full_experiment_completed=passed,actual_H_completed=False,accepted_A1=len(new),new_full_fits=max(0,len(new)-36),
            reused_pilot=36,old_results_preserved=True,activity_seconds=clock.activity())
        clock.checkpoint('source-full-complete' if passed else 'source-full-stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,closeout_errors=closeout,accepted_A1=len(new),
            activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
