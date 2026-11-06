"""MFP1-H1 P0--P2 only; held data and complete-round execution are disabled."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c


def pilot_clock():
    origin=c.read(c.OUT/'budget/origin.json')
    c.require(origin['hard_seconds']==3600 and origin['closeout_reserve_seconds']==300
        and origin['inherited_activity_seconds']==0 and origin['authorized_stages']==['P0','P1','P2']
        and origin['actual_H_allowed'] is origin['H_label_allowed'] is origin['full_round_authorized'] is False,
        'independent one-hour pilot only, no actual H capability')
    clock=c.Clock();c.initialize(clock);clock.guard();return clock


def freeze():
    clock=pilot_clock()
    c.require(not c.fs(c.OUT/'P0-P2-complete.json').exists(),'pilot already complete; no duplicate execution')
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in files:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(files)).hexdigest();directory=c.OUT/'source-snapshots'/identity
    for name in files:c.atomic(directory/name,c.fs(c.CODE/name).read_bytes())
    manifest=dict(passed=True,experiment='MFP1-H1-P0-P2',source_sha256=identity,files=files,
        plan_sha256=c.sha(c.PLAN),origin_sha256=c.sha(c.OUT/'budget/origin.json'),hard_seconds=3600,
        authorized_stages=['P0','P1','P2'],actual_H_allowed=False,full_round_authorized=False)
    c.immutable(directory/'execution.json',manifest)
    env=dict(os.environ,MFP1_H1_WORKSPACE_ROOT=str(c.ROOT),MFP1_H1_OUTPUT_RELATIVE=c.rel(c.OUT),
        MFP1_H1_DOCUMENT_RELATIVE=c.rel(c.DOC),MFP1_H1_EXECUTION_PATH=c.rel(directory/'execution.json'),
        MFP1_H1_EXECUTION_SHA256=c.sha(directory/'execution.json'),PYTHONIOENCODING='utf-8',PYTHONUNBUFFERED='1')
    c.progress('H1_pilot_source_frozen',source_sha256=identity,activity_seconds=clock.activity(),H_reads=0)
    result=subprocess.run([sys.executable,'-u',str(directory/'run.py'),'--frozen'],cwd=str(c.ROOT),env=env)
    if result.returncode:return result.returncode
    clock.closing=True
    try:
        p=subprocess.run([sys.executable,str(directory/'verify_pilot.py')],cwd=str(c.ROOT),env=env,
            capture_output=True,text=True,encoding='utf8',timeout=min(180,max(1,clock.limit-clock.activity()-30)))
        c.require(p.returncode==0,'independent pilot closeout failed: '+p.stdout+' '+p.stderr)
        verified=json.loads(p.stdout);c.require(verified['passed'],'positive independent closeout')
        c.immutable(c.OUT/'independent-closeout.json',verified)
        closing=dict(passed=True,charged_activity_seconds=clock.activity()+15,measured_activity_seconds=clock.activity(),
            conservative_closeout_allowance_seconds=15,activity_closed_unix=time.time()+15,hard_seconds=3600,
            full_round_authorized=False,H_reads=0,waiting_counts_as_activity=False)
        c.immutable(c.OUT/'budget-handoff-complete.json',closing)
        raw=c.fs(c.DOC/'P0-P2-engineering-cuda-timing-report.md').read_text(encoding='utf8')
        report=c.DOC/'P0-P2-engineering-cuda-timing-report-verified.md'
        c.atomic(report,(raw+'\n\n## 独立只读核验与最终活动交接\n\n```json\n'+c.data_bytes(dict(verification=verified,budget=closing)).decode()+'```\n').encode('utf8'))
        c.seal(c.OUT/'verified-complete.json',[c.OUT/'P0-P2-complete.json',c.OUT/'independent-closeout.json',
            c.OUT/'budget-handoff-complete.json',report],report=c.rel(report),full_round_authorized=False,
            actual_H_allowed=False,charged_activity_seconds=closing['charged_activity_seconds'])
        c.progress('H1_pilot_complete_verified',report=c.rel(report),activity_seconds=clock.activity(),H_reads=0)
        return 0
    except BaseException as exc:
        c.write(c.OUT/'stops'/('independent-'+clock.session+'.json'),dict(message=str(exc),traceback=traceback.format_exc(),
            existing_science_kept=True,new_training=0,activity_seconds=clock.activity(),H_reads=0))
        c.write(c.OUT/'finalize-status.json',dict(passed=False,status='pilot_science_complete_closeout_pending',new_training=0,H_reads=0))
        print('H1 INDEPENDENT CLOSEOUT '+str(exc),flush=True);return 2


def artificial_math(head,adapter):
    import torch
    import local_basis,post_context,bounded_hessian
    mass_test=adapter.synthetic(device='cuda')
    gen=torch.Generator(device='cuda').manual_seed(2026110201)
    x=torch.randn((352,167),device='cuda',dtype=torch.float64,generator=gen)
    y=torch.cat([torch.arange(6,device='cuda').repeat_interleave(48),torch.arange(4,device='cuda').repeat_interleave(16)])
    target=torch.arange(352,device='cuda')>=288;mass=post_context.reference_mass(y,target)
    value=local_basis.fit(x,mass,2026110101,guard=c.guard,synthetic=True)
    basis_audit=local_basis.audit(x,mass,value,synthetic=True)
    hessian=bounded_hessian.synthetic(head,device='cuda',guard=c.guard)
    n=2944;xx=torch.randn((n,167),device='cuda',dtype=torch.float64,generator=gen)*.2
    ff=torch.randn((n,36),device='cuda',dtype=torch.float64,generator=gen)*.2;yy=torch.arange(n,device='cuda')%6
    mm=torch.zeros(n,device='cuda',dtype=torch.float64)
    for k in range(6):mm[yy==k]=(1/6)/int((yy==k).sum())
    state=dict(weight=xx.new_zeros((6,167)),local_weight=xx.new_zeros((6,36)),bias=xx.new_zeros(6))
    q=head.contrast_basis(xx);d=203;u=xx.new_zeros(6*d+5,requires_grad=True);vector=torch.cos(torch.arange(len(u),device='cuda',dtype=torch.float64)*.013);vector/=vector.norm()
    def objective(v):
        w=v[:6*d].reshape(6,d);b=q@v[6*d:]
        z=xx@w[:,:167].T+ff@w[:,167:].T+b
        return (mm*torch.nn.functional.cross_entropy(z,yy,reduction='none')).sum()+.0025*w.square().sum()
    torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();initial=torch.cuda.memory_allocated()
    hh=head.reduced_hessian(state,xx,yy,mm,ff,.0025)
    vv=torch.autograd.functional.hvp(objective,u,vector)[1]
    error=float((hh@vector-vv).abs().max());extra=(torch.cuda.max_memory_allocated()-initial)/1048576
    c.require(error<1e-10 and torch.isfinite(hh).all(),'2944-row bounded Hessian independent HVP')
    return dict(passed=True,mass=mass_test,basis_352=basis_audit,small_and_large_hessian=hessian,
        H1_2944_HVP_error=error,H1_2944_Hessian_extra_MiB=extra,real_H_reads=0,new_scientific_fits=0)


def aliases(cfg,local,off):
    lm={(e['scope_id'],e['arm'],e['seed']):e for e in local};om={(e['scope_id'],e['arm']):e for e in off};rows=[]
    for sid in cfg['pilot_ids']:
        scope=cfg['scope_registry'][sid];key=str(scope['outer'])+'/'+scope['target']
        for arm in ('S','P0','PW','GW'):
            for kind in ('LR','LOCAL'):
                k=0 if kind=='LR' else cfg['local_choices'][key][arm]
                for seed in (2026110101,2026110102,2026110103):
                    e=om[sid,arm] if k==0 else lm[sid,arm,seed]
                    rows.append(dict(scope_id=sid,risk=arm,arm_label=arm+'-'+kind,seed=seed,kappa=k,
                        physical_path=e['path'],physical_sha256=e['sha256'],physical_metadata_path=e['metadata_path'],
                        physical_metadata_sha256=e['metadata_sha256'],physical_complete_path=e['complete_path'],exact_alias=k==0))
    c.require(len(rows)==96,'fixed96 logical pilot endpoints without evaluation access')
    return dict(passed=True,endpoints=rows,physical_LOCAL=39,physical_OFF=16,H_reads=0)


def execute():
    clock=pilot_clock();error=None;cfg=None;train=None;monitor=None;windows=[];locals_=[];offs=[];timings=[];replayed=None;report_path=None;summary={}
    try:
        with clock.phase('P0-frozen-source-metadata-registration'):
            execution=c.auth_json(c.ROOT/os.environ['MFP1_H1_EXECUTION_PATH'],os.environ['MFP1_H1_EXECUTION_SHA256'],'frozen H1 pilot source')
            for name,h in execution['files'].items():c.checked(c.CODE/name,h,'frozen pilot source')
            c.require(execution['origin_sha256']==c.sha(c.OUT/'budget/origin.json'),'unchanged independent activity origin')
            import inventory
            cfg=inventory.build();canary=inventory.synthetic_permissions(cfg)
            c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(passed=True,experiment='MFP1-H1',authorized_stages=['P0','P1','P2'],
                hard_seconds=3600,closeout_reserve_seconds=300,independent_experiment=True,
                actual_H_allowed=False,H_label_allowed=False,actual_H_pre_allowed=False,
                source_query_pre_allowed=False,target_U_training_numeric_allowed=False,full_round_authorized=False,
                pilot_ids=cfg['pilot_ids'],inventory_path=c.rel(c.OUT/'inventory.json'),inventory_sha256=c.sha(c.OUT/'inventory.json'),
                local_selection=cfg['local_selection'],frozen_policy=cfg['policy_selection'],source_sha256=execution['source_sha256'],
                seeds=[2026110101,2026110102,2026110103],physical_LOCAL_expected=39,OFF_expected=16,new_GW_LR_expected=3,
                source_execution=dict(path=os.environ['MFP1_H1_EXECUTION_PATH'],sha256=os.environ['MFP1_H1_EXECUTION_SHA256']))
            c.immutable(c.OUT/'contract.json',contract);c.immutable(c.OUT/'P0-acceptance.json',dict(passed=True,inventory=cfg['metadata_audit'],permissions=canary))
            c.seal(c.OUT/'P0-complete.json',[c.OUT/'inventory.json',c.OUT/'contract.json',c.OUT/'P0-acceptance.json',c.ROOT/os.environ['MFP1_H1_EXECUTION_PATH']],H_reads=0)
        with clock.phase('P1-native-runtime-and-synthetic-acceptance'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            c.require(torch.cuda.is_available(),'CUDA float64 required for production and engineering bootstrap')
            import train as trainer,engineering
            train=trainer
            from monitor import Monitor
            monitor=Monitor();monitor.start()
            c.immutable(c.OUT/'runtime/environment.json',dict(python=sys.version,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,torch=str(torch.__version__),CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(),dtype='cuda.float64',streams=4,TF32=False))
            accepted=train.configure(cfg,contract,execution);math=artificial_math(train.head,train.adapter);stats=engineering.run(guard=c.guard)
            c.immutable(c.OUT/'P1-synthetic-acceptance.json',dict(passed=True,runtime=accepted,math=math,statistics=stats))
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        with clock.phase('P1-four-outer-scopes-training-no-H'):
            for i,sid in enumerate(cfg['pilot_ids']):
                c.guard();scope=cfg['scope_registry'][sid];started=time.perf_counter();begin=time.time()
                loaded,prepare_seconds=train.prepare(scope)
                c.immutable(c.OUT/'pilot/scopes'/sid/'mass-details.json',loaded['mass_details'])
                t=time.perf_counter();off_entries=[train.off(scope,loaded,arm) for arm in train.ARMS];off_seconds=time.perf_counter()-t;offs.extend(off_entries)
                group=str(scope['outer'])+'/'+scope['target'];jobs=[];basis_seconds=0
                for seed in train.SEEDS:
                    value,desc,sec=train.basis(scope,loaded,seed);basis_seconds+=sec
                    for arm in train.ARMS:
                        k=cfg['local_choices'][group][arm]
                        if k==0:continue
                        data=loaded['risks'][arm];features=train.local_basis.transform(data['x'],value)
                        jobs.append(dict(arm=arm,seed=seed,kappa=k,data=data,features=features,basis_descriptor=desc,off_entry=next(e for e in off_entries if e['arm']==arm)))
                t=time.perf_counter();values=train.POOL.map(lambda j:train.local(scope,j,loaded),jobs);torch.cuda.synchronize();fit_wall=time.perf_counter()-t;windows.append((begin,time.time()));locals_.extend(values)
                timing=dict(scope_id=sid,target=scope['target'],prepare_seconds=prepare_seconds,off_seconds=off_seconds,basis_seconds=basis_seconds,
                    fit_wall_seconds=fit_wall,new_fit_count=sum(e['new_fit'] for e in values),
                    optimizer_seconds_sum=sum(e['optimizer_seconds'] for e in values if e['new_fit']),
                    local_count=len(values),off_new_fit_count=sum(e['new_fit'] for e in off_entries),total_seconds=time.perf_counter()-started)
                if scope['target']=='trojan':replayed=train.replay(scope,loaded,jobs,values)
                timings.append(timing);directory=c.OUT/'pilot/scopes'/sid
                c.immutable(directory/'endpoint-registry.json',dict(passed=True,local_endpoints=values,OFF_endpoints=off_entries,timing=timing))
                c.seal(directory/'complete.json',[directory/'endpoint-registry.json',directory/'risk-audit.json',directory/'mass-details.json',*[c.ROOT/e['complete_path'] for e in values+off_entries]],H_reads=0)
                c.write(c.OUT/'progress.json',dict(stage='pilot-training',complete_roles=i+1,total_roles=4,LOCAL=len(locals_),OFF=len(offs),activity_seconds=clock.activity(),H_reads=0))
                c.progress('H1_pilot_scope_complete',role=i+1,target=scope['target'],local=len(values),new_GW_LR=timing['off_new_fit_count'],scope_seconds=timing['total_seconds'],activity_seconds=clock.activity(),H_reads=0)
                train.adapter.clear_cache();del loaded,jobs,value,data,features;train.cleanup(sid)
        with clock.phase('P2-engineering-budget-closeout-no-H'):
            c.require(len(locals_)==39 and len(offs)==16 and sum(e['new_fit'] for e in offs)==3 and replayed is not None,'planned complete39LOCAL/16OFF/3newGW/4replays')
            for name,entries in [('local-registry.json',locals_),('off-registry.json',offs)]:c.immutable(c.OUT/'pilot'/name,dict(passed=True,endpoints=entries))
            c.immutable(c.OUT/'pilot/alias-registry.json',aliases(cfg,locals_,offs));c.immutable(c.OUT/'pilot/replay.json',replayed)
            train.close();torch.cuda.synchronize();gpu=monitor.finish(windows);monitor=None
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
            import forecast,report
            future=forecast.build(cfg,locals_,offs,timings,replayed,clock.activity());c.immutable(c.OUT/'P2-forecast.json',future)
            numeric=[e for e in c._events if e.get('numerical') is True]
            for e in numeric:
                c.require(e.get('scope_id') in cfg['pilot_ids'] and e.get('H_reads',0)==0 and e.get('actual_H_reads',0)==0
                    and e.get('target_U_training_numeric_reads',0)==0 and e.get('query_pre_reads',0)==0,'closed pilot numerical access only')
            permissions=dict(passed=True,H_reads=0,H_payload_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,numeric_events=numeric,full_round_authorized=False)
            summary=dict(passed=True,experiment='MFP1-H1-P0-P2',activity_seconds=clock.activity(),hard_seconds=3600,
                counts=dict(roles=4,LOCAL=39,LOCAL_new=sum(e['new_fit'] for e in locals_),OFF=16,OFF_new=3,OFF_reused=13,basis=12,logical=96,extra_serial_replays=4),
                numerical=dict(max_gradient=max(e['risk_audit']['max_gradient'] for e in locals_+offs),
                    max_objective_replay_error=max(e['risk_audit']['objective_replay_error'] for e in locals_+offs),max_gradient_replay_error=max(e['risk_audit']['gradient_replay_error'] for e in locals_+offs)),
                gpu=gpu,forecast=future,timings=timings,permissions=dict(permissions,numeric_events_count=len(numeric),numeric_events=[]),full_round_authorized=False,H_reads=0)
            c.immutable(c.OUT/'P0-P2-acceptance.json',summary);c.immutable(c.OUT/'permissions.json',permissions);c.immutable(c.OUT/'timing.json',dict(phase_timings=clock.phases,scope_timings=timings,replay=replayed,activity_seconds=clock.activity()));c.immutable(c.OUT/'runtime/gpu.json',gpu)
            report_path=c.DOC/'P0-P2-engineering-cuda-timing-report.md';c.atomic(report_path,report.build(summary).encode('utf8'))
    except BaseException as exc:
        clock.closing=True;error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            activity_seconds=clock.activity(),LOCAL=len(locals_),OFF=len(offs),H_reads=0,old_results_preserved=True)
        c.write(c.OUT/'stops'/(clock.session+'.json'),error);c.progress('H1_pilot_stopped',message=str(exc),activity_seconds=clock.activity(),H_reads=0)
    finally:
        clock.closing=True
        if train is not None:
            try:train.close()
            except BaseException as exc:
                if error is None:error=dict(error_type=type(exc).__name__,message=str(exc),phase='resource-closeout')
        if monitor is not None:monitor.finish(windows)
        state=dict(passed=error is None,status='pilot_complete_full_round_waits_confirmation' if error is None else 'stopped_pilot_incomplete',
            error=error,activity_seconds=clock.activity(),hard_seconds=3600,H_reads=0,full_round_authorized=False,LOCAL=len(locals_),OFF=len(offs))
        c.write(c.OUT/'final-status.json',state)
        if error is None:
            c.immutable(c.OUT/'pilot/budget-snapshot.json',dict(passed=True,activity_seconds=clock.activity(),hard_seconds=3600,closeout_reserve_seconds=300,full_round_authorized=False,H_reads=0))
            c.event(operation='H1_pilot_closing_audit',H_reads=0,new_training=0)
            log=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=c.OUT/'audit/pilot-events.jsonl';c.atomic(snapshot,c.fs(log).read_bytes())
            files=[c.OUT/'contract.json',c.OUT/'inventory.json',c.OUT/'P0-complete.json',c.OUT/'P0-P2-acceptance.json',c.OUT/'P1-synthetic-acceptance.json',c.OUT/'P2-forecast.json',c.OUT/'pilot/local-registry.json',c.OUT/'pilot/off-registry.json',c.OUT/'pilot/alias-registry.json',c.OUT/'pilot/replay.json',c.OUT/'permissions.json',c.OUT/'pilot/budget-snapshot.json',c.OUT/'timing.json',c.OUT/'runtime/gpu.json',c.OUT/'final-status.json',report_path,snapshot,c.ROOT/os.environ['MFP1_H1_EXECUTION_PATH']]
            for e in locals_+offs:
                files.extend([c.ROOT/e['path'],c.ROOT/e['metadata_path'],c.ROOT/e['complete_path']])
            c.seal(c.OUT/'P0-P2-complete.json',list(dict.fromkeys(files)),contract_path=c.rel(c.OUT/'contract.json'),inventory_path=c.rel(c.OUT/'inventory.json'),local_registry_path=c.rel(c.OUT/'pilot/local-registry.json'),off_registry_path=c.rel(c.OUT/'pilot/off-registry.json'),alias_registry_path=c.rel(c.OUT/'pilot/alias-registry.json'),permissions_path=c.rel(c.OUT/'permissions.json'),budget_path=c.rel(c.OUT/'pilot/budget-snapshot.json'),timing_path=c.rel(c.OUT/'timing.json'),replay_path=c.rel(c.OUT/'pilot/replay.json'),full_round_authorized=False,H_reads=0,report=c.rel(report_path))
        clock.checkpoint(state['status'])
    print(c.data_bytes(state).decode(),flush=True);return 0 if error is None else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',action='store_true');args=parser.parse_args()
    raise SystemExit(execute() if args.frozen else freeze())
