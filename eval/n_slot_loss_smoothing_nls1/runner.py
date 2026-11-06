"""NLS1 fixed12 engineering/numerical pilot; no query or full-run route."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/n-slot-loss-smoothing-nls1/run-01'
os.environ['KTA1_DOCUMENT_RELATIVE']='docs/n-slot-loss-smoothing-nls1'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,statistics,subprocess,sys,time,traceback
from io import BytesIO
import common as c
import runtime

def activate():
    runtime.authorize();clock=runtime.Clock();c.initialize(clock);clock.guard();return clock

def launch():
    clock=activate();support=c.ROOT/'eval/kernel_transfer_analysis_kta1'
    own={p.name:c.sha(p) for p in c.CODE.glob('*.py')};extra={p.name:c.sha(p) for p in support.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(dict(files=own,support_files=extra))).hexdigest();snapshot=c.OUT/'source-snapshots'/token
    for origin,registry,targetdir in ((c.CODE,own,snapshot),(support,extra,snapshot/'kta1_support')):
        for name,digest in registry.items():
            source=origin/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=targetdir/name
            if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
            c.checked(target,digest,'NLS1 frozen own/support source handoff')
    c.immutable(c.OUT/'execution.json',dict(passed=True,files=own,support_files=extra,source_sha256=token,
        snapshot=c.rel(snapshot),pilot_only=True,new_real_fit_limit=36,full_round_authorized=False))
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent);c.require(not c.fs(console).exists(),'new NLS1 pilot console')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'runner.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),started_unix=time.time(),console=c.rel(console)))
        print(json.dumps(dict(started=True,pid=child.pid,console=c.rel(console))),flush=True);return child.wait()

def save(path,value):
    c.require(not c.fs(path).exists(),'new independent model output')
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())

def forecast(records,batches,activity):
    if len(records)!=12 or len(batches)!=3:
        return dict(passed=False,reason='fixed pilot incomplete; no automatic full execution')
    roleprep=[r['load_seconds']+r['preparation_seconds'] for r in records]
    fit=[b['fit_wall_seconds'] for b in batches]
    remaining_fit=27*statistics.mean(fit)
    conservative_fit=27*max(fit)*1.5
    remaining_prepare=108*statistics.mean(roleprep)
    conservative_prepare=108*max(roleprep)*1.5
    # Query I/O, scoring and source-label routes remain forbidden in this pilot.
    # These are explicit allowances, not fictional measurements of those paths.
    allowances=dict(source_post_and_label_IO=600.,old_reference_prediction_reuse=120.,
        new_inference=120.,bootstrap_and_independent_statistics=300.,verification_report_and_reserve=600.)
    fixed=sum(allowances.values())
    point=remaining_fit+remaining_prepare+fixed
    conservative=conservative_fit+conservative_prepare+fixed
    return dict(passed=True,remaining_LR=324,measured_pilot_LR=36,parallel_workers=4,
        pilot_fit_batch_wall_seconds=fit,remaining_fit_seconds=remaining_fit,
        conservative_remaining_fit_seconds=conservative_fit,remaining_role_prepare_seconds=remaining_prepare,
        conservative_remaining_role_prepare_seconds=conservative_prepare,
        not_yet_measured_evaluation_allowances_seconds=allowances,allowances_are_not_measurements=True,
        predicted_remaining_seconds=point,conservative_remaining_seconds=conservative,
        conservative_cumulative_seconds=activity+conservative,proposed_full_hard_seconds=14400,
        proposed_full_conservative_seconds=11520,full_budget_requires_confirmation=True,
        estimate_not_completion_guarantee=True,full_round_started=False)

def main():
    clock=activate();sys.path.insert(1,str(c.CODE/'kta1_support'))
    import assets,objective,convex_head as head,diagnostics,verify,report,resource_runtime,monitor
    mon=monitor.Monitor();mon.start();pool=None;windows=[];endpoints=[];records=[];batches=[]
    error=None;passed=False;P0=None;engineering=None;started=time.perf_counter();closeout=[]
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'NLS1 production requires CUDA float64')
        with clock.phase('P0-source-metadata-and-contract'):
            stage=assets.stage();roles=stage['pilot_roles'];c.require(len(roles)==12,'original fixed12 only')
            c.immutable(c.OUT/'inventory.json',stage);P0=c.descriptor(c.OUT/'inventory.json')
            c.immutable(c.OUT/'contract.json',dict(passed=True,experiment='NLS1',pilot_only=True,
                pilot_ids=[r['id'] for r in roles],source_metadata_scopes=120,new_real_fit_limit=36,
                stage='pilot',n_loss_temperature=.25,other_temperature=1.,inference_temperature=1.,
                outer_temperature_prefactor=True,lambda_W=.0025,bias_regularized=False,
                execution=c.descriptor(c.OUT/'execution.json'),plan=c.descriptor(c.PLAN),
                execution_contract=c.descriptor(c.ROOT/'plan/NLS1-pilot-execution-contract-20261104.md'),
                authority=c.descriptor(c.OUT/'budget/authorization.json'),actual_H_allowed=False,
                source_query_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
                historical_predictions_decode_allowed=False,full_round_authorized=False))
            assets.configure(stage)
            c.seal(c.OUT/'P0/complete.json',[c.OUT/'inventory.json',c.OUT/'contract.json',c.OUT/'execution.json'],
                metadata_only=True,source_scopes=120,pilot_training_scopes=12,new_model_fits=0)
        with clock.phase('P1-engineering-synthetic-CUDA'):
            authority=head.configure(c.sha(c.CODE/'convex_head.py'))
            proof=dict(passed=True,numerical_source=authority,assets=assets.engineering(),numerical=head.synthetic(guard=c.guard),
                diagnostics=diagnostics.synthetic(),verifier=verify.engineering(),report=report.engineering(),
                synthetic_closeout=verify.synthetic_closeout(),cuda_device=torch.cuda.get_device_name(),
                torch_version=str(torch.__version__),CUDA=str(torch.version.cuda),no_dependency_changes=True)
            c.immutable(c.OUT/'engineering-complete.json',proof);engineering=c.descriptor(c.OUT/'engineering-complete.json')
            pool=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
        def work(job):
            pack,kernel=job;scope=pack['role']['id'];data=pack['risks'][kernel];mask=pack['n_mask']
            key=hashlib.sha256(scope.encode()).hexdigest()[:20];directory=c.OUT/'models'/key/kernel
            begin=time.perf_counter()
            try:
                state,log=head.fit(data['x'],data['y'],data['mass'],data['x'].new_empty((len(data['x']),0)),.0025,
                    guard=c.guard,progress=lambda stage,**fields:c.progress(stage,scope_id=scope,kernel=kernel,**fields),
                    initial=None,n_mask=mask,n_loss_temperature=.25)
                common=diagnostics.audit(head,state,data,mask,1.)
                baseline_cold=diagnostics.audit(head,pack['states'][kernel],data,mask,.25)
                audit=log['final_audit'];c.require(audit['accepted'] and log['accepted'],'new target accepted in both independent records')
                payload={**state,'mu':pack['mu'].detach().clone(),'scale':pack['scale'].detach().clone()}
                save(directory/'model.pt',payload);model=c.descriptor(directory/'model.pt')
                metadata=dict(passed=True,accepted=True,scope_id=scope,kernel=kernel,model=model,
                    model_shape=list(state['weight'].shape),bias_shape=list(state['bias'].shape),
                    n_loss_temperature=.25,other_temperature=1.,inference_temperature=1.,outer_temperature_prefactor=True,
                    lambda_W=.0025,bias_regularized=False,dimensions=167,row_count=1488,mask_audit=pack['mask_audit'],
                    N_mask_sha256=objective.mask_sha256(mask),material_fingerprint=pack['risk_fingerprints'][kernel],
                    objective_fingerprint=audit['objective_fingerprint'],solver_policy=dict(head.POLICY),audit=audit,
                    solver_log=log,common_CE_replay=common,
                    same_material_two_objectives=dict(A0_J1=pack['_aliases']['kernels'][kernel]['audit'],
                        A0_J025=baseline_cold,A1_J1=common,A1_J025=audit),
                    mu_sha256=hashlib.sha256(payload['mu'].cpu().numpy().tobytes()).hexdigest(),
                    scale_sha256=hashlib.sha256(payload['scale'].cpu().numpy().tobytes()).hexdigest(),
                    source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
                    old_predictions_decoded=0,new_generation=0,wall_seconds=time.perf_counter()-begin)
                p=directory/'metadata.json';c.immutable(p,metadata)
                marker=directory/'complete.json';c.seal(marker,[directory/'model.pt',p,c.OUT/'contract.json',c.OUT/'engineering-complete.json'],
                    accepted=True,scope_id=scope,kernel=kernel,n_loss_temperature=.25,source_query_reads=0)
                return dict(scope_id=scope,kernel=kernel,model=model,metadata=c.descriptor(p),complete=c.descriptor(marker))
            except BaseException as exc:
                c.immutable(directory/'failure.json',dict(passed=False,scope_id=scope,kernel=kernel,type=type(exc).__name__,
                    message=str(exc),traceback=traceback.format_exc(),numeric_failure=getattr(exc,'mfp1_numeric_failure',None),
                    original_model_unchanged=True))
                raise
        with clock.phase('P1-fixed12-real-training-and-aliases'):
            begin=time.time()
            try:
                for first in range(0,12,4):
                    jobs=[];batch_records=[]
                    for role in roles[first:first+4]:
                        tick=time.perf_counter();pack=assets.load_role(role);load=time.perf_counter()-tick;tick=time.perf_counter()
                        alias=diagnostics.aliases(pack,head,objective);pack['_aliases']=alias
                        diag=diagnostics.gradient_comparison(pack)
                        directory=c.OUT/'roles'/hashlib.sha256(role['id'].encode()).hexdigest()[:20]
                        c.immutable(directory/'aliases.json',alias);c.immutable(directory/'diagnostics.json',diag)
                        item=dict(role_id=role['id'],alias=c.descriptor(directory/'aliases.json'),
                            diagnostics=c.descriptor(directory/'diagnostics.json'),load_seconds=load,
                            preparation_seconds=time.perf_counter()-tick)
                        batch_records.append(item);jobs.extend((pack,k) for k in ('K00P','K11P','K11Pperm'))
                    tick=time.perf_counter();new=pool.map(work,jobs);fit_wall=time.perf_counter()-tick
                    endpoints.extend(new)
                    for item in batch_records:item['training_wall_seconds']=fit_wall/len(batch_records)
                    records.extend(batch_records);batches.append(dict(roles=len(batch_records),jobs=len(new),fit_wall_seconds=fit_wall))
                    c.write(c.OUT/'endpoint-registry.json',dict(passed=True,endpoints=endpoints,role_records=records,batches=batches))
                    c.progress('NLS1-pilot-fit-progress',accepted_models=len(endpoints),total=36,completed_roles=len(records),total_roles=12)
                    del jobs,pack;assets.clear_cache();pool.scope_cleanup('nls1-pilot-role-batch')
            finally:windows.append((begin,time.time()))
            c.require(len(endpoints)==36 and len(records)==12,'fixed pilot complete, no additional fits')
            c.seal(c.OUT/'models-complete.json',[c.OUT/'endpoint-registry.json',*[c.ROOT/e['complete']['path'] for e in endpoints]],
                pilot_only=True,new_models=36,roles=12,source_query_reads=0,full_round_authorized=False)
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc());clock.closing=True
        c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,activity_seconds=clock.activity(),old_results_preserved=True))
    finally:
        clock.closing=True
        try:resources=pool.close() if pool else dict(initialized=False)
        except BaseException as exc:resources=dict(error=str(exc));passed=False;closeout.append(dict(stage='pool-close',message=str(exc)))
        summary=dict(passed=passed,status='pilot-complete-awaiting-full-budget' if passed else 'stopped',error=error,
            P0=P0,engineering=engineering,endpoints=endpoints,role_records=records,fit_batches=batches,
            permissions=assets.access_snapshot(),gpu=mon.finish(windows),resources=resources,timings=clock.phases,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,
            forecast=forecast(records,batches,clock.activity()),pilot_only=True,full_round_started=False,
            full_budget_requires_confirmation=True,new_LR_models=len(endpoints),source_query_reads=0,
            actual_H_completed=False,business_evaluation_completed=False,old_results_unchanged=True)
        c.immutable(c.OUT/'pilot-summary.json',summary)
        try:proof=verify.run(c.OUT/'pilot-summary.json')
        except BaseException as exc:
            passed=False;proof=dict(passed=False,error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            closeout.append(dict(stage='independent-verification',**proof['error']))
        c.immutable(c.OUT/'independent-verification.json',proof)
        try:rendered=report.render(c.OUT/'pilot-summary.json',verification=proof)
        except BaseException as exc:
            passed=False;closeout.append(dict(stage='report',type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            p=c.DOC/'pilot-stop-fallback-20261104.md';c.atomic(p,('# NLS1先导收尾记录\n\n'+c.data_bytes(dict(summary=summary,closeout_errors=closeout)).decode()).encode('utf8'))
            rendered=dict(passed=False,report=c.descriptor(p),fallback=True)
        c.immutable(c.OUT/'report-index.json',rendered)
        c.immutable(c.OUT/'terminal-status.json',dict(passed=passed,execution_error=error,closeout_errors=closeout,
            accepted_models=len(endpoints),activity_seconds=clock.activity(),full_round_started=False,business_evaluation_completed=False))
        c.event(operation='NLS1-pilot-terminal',passed=passed,accepted_models=len(endpoints),full_round_started=False)
        log=c.OUT/'logs'/(clock.session+'.jsonl');copy=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(log).exists():c.atomic(copy,c.fs(log).read_bytes())
        files=[c.OUT/'pilot-summary.json',c.OUT/'independent-verification.json',c.OUT/'report-index.json',c.OUT/'terminal-status.json',
            c.ROOT/rendered['report']['path'],*[c.ROOT/d['path'] for d in rendered.get('attachments',[])]]
        for name in ('execution.json','contract.json','inventory.json','P0/complete.json','engineering-complete.json','models-complete.json',
            'endpoint-registry.json','audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        files.extend(c.ROOT/e['complete']['path'] for e in endpoints)
        for row in records:files.extend([c.ROOT/row['alias']['path'],c.ROOT/row['diagnostics']['path']])
        c.seal(c.OUT/('pilot-complete.json' if passed else 'stopped-complete.json'),files,execution_passed=passed,
            pilot_only=True,accepted_models=len(endpoints),actual_H_completed=False,full_round_started=False,
            source_query_reads=0,business_evaluation_completed=False,activity_seconds=clock.activity())
        clock.checkpoint('awaiting-full-budget' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,closeout_errors=closeout,accepted_models=len(endpoints),
            activity_seconds=clock.activity())),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
