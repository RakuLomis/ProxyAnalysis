"""MFP1 P0-P2 only. There is deliberately no query or full experiment route."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c

ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
KAPPAS=(1,10,100)

def freeze():
    clock=c.Clock();c.initialize(clock);clock.guard()
    c.require(not c.fs(c.OUT/'P0-P2-complete.json').exists(),'P0-P2 already complete; full-source budget needs confirmation')
    files={p.name:c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    for name in files:ast.parse(c.fs(c.CODE/name).read_text(encoding='utf-8'),filename=name)
    identity=hashlib.sha256(c.data_bytes(files)).hexdigest();dest=c.OUT/'source-snapshots'/identity
    for name in files:
        raw=c.fs(c.CODE/name).read_bytes();target=dest/name
        if c.fs(target).exists():c.require(c.fs(target).read_bytes()==raw,'frozen source exact readback')
        else:c.atomic(target,raw)
    record=dict(passed=True,experiment='MFP1',source_sha256=identity,files=files,plan_sha256=c.sha(c.PLAN),
        authorized_stages=['P0','P1','P2'],full_source_authorized=False,H_authorized=False,hard_seconds=3600)
    marker=dest/'execution.json';c.immutable(marker,record)
    env=dict(os.environ,MFP1_WORKSPACE_ROOT=str(c.ROOT),MFP1_SOURCE_ID=identity,
        MFP1_EXECUTION_PATH=c.rel(marker),MFP1_EXECUTION_SHA256=c.sha(marker),PYTHONUNBUFFERED='1')
    c.progress('source_frozen',source_sha256=identity,files=len(files),activity_seconds=clock.activity())
    return subprocess.run([sys.executable,'-u',str(dest/'run.py'),'--frozen-pilot'],cwd=str(c.ROOT),env=env).returncode

def save_tensor(path,value):
    import torch
    buf=BytesIO();torch.save(value,buf);c.atomic(path,buf.getvalue())

def fingerprint(data,basis_sha=None,eta=None):
    h=hashlib.sha256()
    for key in ('x','y','mass'):
        a=data[key].detach().cpu().contiguous().numpy()
        h.update(key.encode());h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    raw=h.hexdigest()
    if basis_sha is None:return raw
    return hashlib.sha256(c.data_bytes(dict(original_hard_risk=raw,basis_sha256=basis_sha,eta=float(eta),
        objective='MFP1-CE-original-W-L2-local-V-L2-v1',zero_initialization=True))).hexdigest()

def parallel(function,jobs,workers=4):
    import torch
    parent=torch.cuda.current_stream()
    def invoke(job):
        try:
            c.guard();stream=torch.cuda.Stream()
            with torch.cuda.stream(stream):
                stream.wait_stream(parent);result=function(job);stream.synchronize();return result
        except BaseException as exc:
            c.request_abort(type(exc).__name__+': '+str(exc));raise
    if workers==1:return [function(j) for j in jobs]
    with ThreadPoolExecutor(max_workers=workers,thread_name_prefix='MFP1-NR2') as pool:return list(pool.map(invoke,jobs))

def fit_one(scope,job,atoms,basis_record):
    import torch
    import convex_head as head
    arm,seed,kappa=job['arm'],job['seed'],job['kappa'];data=job['data'];features=job['features'];eta=.0025*kappa
    directory=c.OUT/'scopes'/scope['id']/'models';name=f'{arm}-seed{seed}-k{kappa}'
    path=directory/(name+'.pt');side=path.with_suffix('.json');marker=path.with_suffix('.complete.json')
    risk=fingerprint(data,basis_record['basis_sha256'],eta)
    if c.fs(marker).exists():
        receipt=c.verify_receipt(marker)
        c.require(receipt['risk_fingerprint']==risk and receipt['scope_id']==scope['id'],'own accepted endpoint exact risk')
        meta=c.read(side);state=torch.load(c.checked(c.ROOT/meta['parameter_path'],meta['sha256'],'own accepted endpoint'),map_location='cuda',weights_only=True)
        audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta);log=meta['optimizer'];new_fit=False
    else:
        if features.shape[1]==0:
            state=job['reference_state'];audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
            d=job['reference_descriptor'];path=c.ROOT/d['path'];new_fit=False
            log=dict(audit,seconds=0.,lbfgs_updates=0,newton_updates=0,function_evaluations=0,initialization='exact-OFF-reference',alias=True)
        else:
            state,log=head.fit(data['x'],data['y'],data['mass'],features,eta,guard=c.guard,
                progress=lambda stage,**detail:c.progress(stage,scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,**detail))
            audit=head.audit(state,data['x'],data['y'],data['mass'],features,eta)
            state=dict(state,mu=atoms['mu'],scale=atoms['scale']);save_tensor(path,state);new_fit=True
        meta=dict(scope_id=scope['id'],level='source',arm=arm,seed=seed,kappa=kappa,eta=eta,
            accepted=True,new_fit=new_fit,exact_historical_alias=not new_fit,
            risk_fingerprint=risk,original_risk_fingerprint=fingerprint(data),risk_audit=audit,optimizer=log,
            parameter_path=c.rel(path),sha256=c.sha(path),training_rows=len(data['x']),dimensions=167+features.shape[1],
            lambda_x=.0025,bias_regularized=False,tau=0.,contract_sha256=c.sha(c.OUT/'contract.json'),
            source_sha256=os.environ['MFP1_SOURCE_ID'],**basis_record)
        c.immutable(side,meta)
        c.seal(marker,[path,side,c.ROOT/basis_record['basis_path'],c.ROOT/basis_record['basis_metadata_path'],c.OUT/'contract.json'],
            scope_id=scope['id'],arm=arm,seed=seed,kappa=kappa,risk_fingerprint=risk,source_only=True,query_reads=0,H_reads=0)
    return dict(scope_id=scope['id'],level='source',arm=arm,seed=seed,kappa=kappa,eta=eta,accepted=True,
        new_fit=new_fit,path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side),
        complete_path=c.rel(marker),risk_fingerprint=risk,material_risk_fingerprint=fingerprint(data),risk_audit=audit,optimizer_seconds=float(log.get('seconds',0.)),
        lbfgs_updates=int(log.get('lbfgs_updates',0)),newton_updates=int(log.get('newton_updates',0)),
        function_evaluations=int(log.get('function_evaluations',0)),**basis_record)

def execute():
    clock=c.Clock();c.initialize(clock)
    from monitor import Monitor
    monitor=Monitor();monitor.start();entries=[];references=[];timings=[];windows=[];synthetic={};env={};qualification={};forecast={};replay={};error=None;cfg=None
    try:
        with clock.phase('runtime-native-import-and-source-verification'):
            import numpy as np
            import pandas as pd
            import pyarrow as pa
            import torch
            c.require(torch.cuda.is_available(),'CUDA64 is required, no CPU production fallback')
            torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
            torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
            source=c.auth_json(c.ROOT/os.environ['MFP1_EXECUTION_PATH'],os.environ['MFP1_EXECUTION_SHA256'],'MFP1 frozen execution')
            for name,digest in source['files'].items():c.checked(c.CODE/name,digest,'frozen MFP1 source')
            c.require(source['plan_sha256']==c.sha(c.PLAN),'frozen scientific plan')
            env=dict(python=sys.version,executable=sys.executable,numpy=np.__version__,pandas=pd.__version__,pyarrow=pa.__version__,
                torch=str(torch.__version__),CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(),dtype='cuda.float64',TF32=False,
                dependencies_changed=False,source_sha256=os.environ['MFP1_SOURCE_ID'],import_order=['pandas','pyarrow','torch'])
            c.immutable(c.OUT/'runtime/environment.json',env)
        import inventory,risk_adapter,post_context,local_basis,convex_head as head,tests_basis,tests_numeric,tests_runtime,report
        with clock.phase('P0-certified-source-inventory-and-compatibility'):
            cfg=inventory.build();c.immutable(c.OUT/'inventory.json',cfg)
            pilot=[s for s in cfg['source_tasks'] if s['outer']==0 and s['group']=='G0' and s['inner_index']==1]
            pilot.sort(key=lambda s:s['excluded_deployment'])
            c.require(len(pilot)==4 and len({s['excluded_deployment'] for s in pilot})==4,'fixed f0/G0/i1 four roles')
            contract=dict(experiment='MFP1',plan_sha256=c.sha(c.PLAN),inventory_sha256=c.sha(c.OUT/'inventory.json'),
                source_sha256=os.environ['MFP1_SOURCE_ID'],authorized_stages=['P0','P1','P2'],
                full_source_authorized=False,H_authorized=False,source_query_authorized=False,
                query_pre_allowed=False,target_U_training_numeric_allowed=False,source_scopes=120,pilot_ids=[s['id'] for s in pilot],
                arms=list(ARMS),seeds=list(SEEDS),kappas=list(KAPPAS),new_unique_candidate_max=72,
                numerical_replay_fit_max=8,hard_seconds=3600,closeout_reserve_seconds=300,
                lambda_x=.0025,local_eta_multiplier='.0025*kappa',tau=0.,old_psi_frozen=True,
                actual_input_view_gate=True,concurrency=4,quality=dict(gradient_max=1e-5,objective_replay=1e-10,gradient_replay=1e-10))
            c.immutable(c.OUT/'contract.json',contract)
            assets=risk_adapter.configure(cfg);c.immutable(c.OUT/'runtime/asset-source-acceptance.json',assets)
            numerical=head.configure(source['files']['convex_head.py']);c.immutable(c.OUT/'runtime/numerical-source-acceptance.json',numerical)
            provenance=head.PROVENANCE
            c.checked(c.ROOT/provenance['source'],provenance['source_sha256'],'original certified pure LR mathematical adaptation provenance')
            feature_stats=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
            hist=[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
            mapping=post_context.mapping_audit(feature_stats,hist)
            c.immutable(c.OUT/'P0-feature-mapping.json',mapping)
            def ref_descriptor(sid,arm):
                if arm in ('PW','GW'):return cfg['selected_model_refs'][sid]['P' if arm=='PW' else 'G']
                return cfg['model_refs'][sid]['S4' if arm=='S' else 'P00']
            rows=[dict(scope_id=s['id'],arm=a,source_only=True,registered=True,reference=ref_descriptor(s['id'],a)['path']) for s in cfg['source_tasks'] for a in ARMS]
            import csv,io
            out=io.StringIO();writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
            c.atomic(c.OUT/'compatibility.csv',out.getvalue().encode('utf-8'))
            c.atomic(c.DOC/'P0-report.md',('# MFP1 P0来源核验\n\n已从认证MUR完成链登记120个合法source作用域、四风险、480个OFF来源及20组冻结政策。仅工程先导四作用域数值读取获得本轮执行入口；实际H、query-pre、目标U训练数值及source-query均未开放。\n\n'+c.data_bytes(dict(mapping=mapping,asset_sources=assets)).decode()).encode('utf-8'))
        with clock.phase('P1-synthetic-CUDA-basis-numeric-runtime-acceptance'):
            (c.OUT/'synthetic').mkdir(parents=True,exist_ok=True)
            synthetic['runtime']=tests_runtime.run()
            synthetic['basis_CPU']=tests_basis.run('cpu',guard=c.guard)
            synthetic['basis_CUDA']=tests_basis.run('cuda',guard=c.guard)
            synthetic['numeric']=tests_numeric.run(fit_cuda=True,concurrent=True,guard=c.guard)
            synthetic['newton']=tests_numeric.newton_smoke(c.guard)
            synthetic['permission_structure']=inventory.synthetic_permissions(cfg)
            c.immutable(c.OUT/'synthetic/acceptance.json',synthetic)
        with clock.phase('P1-fixed-four-role-CUDA-pilot'):
            for scope_index,scope in enumerate(pilot):
                c.guard();started=time.perf_counter();prep=time.perf_counter()
                loaded=risk_adapter.load_scope(scope,cfg)
                prepare_seconds=time.perf_counter()-prep;risks=loaded['risks'];atoms=loaded['atoms'];real=loaded['real_reference']
                c.require(set(risks)==set(ARMS) and len(real['x'])==192,'four exact risks and same192 real gate reference')
                directory=c.OUT/'scopes'/scope['id'];c.immutable(directory/'risk-audit.json',loaded['audit'])
                reference_states={arm:v['state'] for arm,v in loaded['lr_references'].items()}
                reference_desc={arm:v['metadata'] for arm,v in loaded['lr_references'].items()}
                empty=real['x'].new_zeros((0,0))
                for arm in ARMS:
                    data=risks[arm];empty=data['x'].new_empty((len(data['x']),0))
                    audit=head.audit(reference_states[arm],data['x'],data['y'],data['mass'],empty,.0025)
                    descriptor=reference_desc[arm];meta=c.auth_json(c.ROOT/descriptor['metadata_path'],descriptor['metadata_sha256'],'same-source accepted OFF metadata')
                    old=descriptor['expected_objective']
                    c.require(abs(audit['objective']-old)<1e-10,'OFF original objective matches historical endpoint')
                    if 'risk_fingerprint' in descriptor:c.require(descriptor['risk_fingerprint']==fingerprint(data),'OFF exact ordered historical risk')
                    replay_path=directory/'references'/(arm+'.json')
                    replay_certificate=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,path=descriptor['path'],sha256=descriptor['sha256'],
                        metadata_path=descriptor['metadata_path'],metadata_sha256=descriptor['metadata_sha256'],
                        risk_fingerprint=fingerprint(data),risk_audit=audit,expected_objective=old,new_fit=False)
                    c.immutable(replay_path,replay_certificate)
                    references.append(dict(replay_certificate,replay_path=c.rel(replay_path),replay_sha256=c.sha(replay_path)))
                seeds=SEEDS if scope['excluded_deployment']=='shadowsocks' else SEEDS[:1]
                basis_start=time.perf_counter();jobs=[]
                for seed in seeds:
                    basis=local_basis.fit(real['x'],real['mass'],seed,guard=c.guard)
                    qa=local_basis.audit(real['x'],real['mass'],basis)
                    bp=directory/'basis'/f'seed{seed}.pt';bs=bp.with_suffix('.json')
                    save_tensor(bp,basis)
                    c.immutable(bs,dict(passed=True,scope_id=scope['id'],seed=seed,rank=basis['rank'],k=basis['k'],
                        parameter_path=c.rel(bp),sha256=c.sha(bp),rank_threshold=basis['rank_threshold'],audit=qa,
                        reference_rows=192,reference_quality='class1/6-C-source:target1:2-U-source-only',actual_input_view=True,
                        plan_sha256=c.sha(c.PLAN),source_sha256=os.environ['MFP1_SOURCE_ID']))
                    record=dict(basis_path=c.rel(bp),basis_sha256=c.sha(bp),basis_metadata_path=c.rel(bs),basis_metadata_sha256=c.sha(bs))
                    for arm in ARMS:
                        data=risks[arm];features=local_basis.transform(data['x'],basis)
                        c.require(torch.equal(torch.cat([data['x'],features],1)[:,:167],data['x']),'direct167 input block unchanged')
                        for kappa in KAPPAS:
                            jobs.append(dict(arm=arm,seed=seed,kappa=kappa,data=data,features=features,
                                basis_record=record,reference_state=reference_states[arm],reference_descriptor=reference_desc[arm]))
                basis_seconds=time.perf_counter()-basis_start
                begin=time.time();fit_start=time.perf_counter()
                accepted=parallel(lambda j:fit_one(scope,j,atoms,j['basis_record']),jobs)
                torch.cuda.synchronize();fit_wall=time.perf_counter()-fit_start;windows.append((begin,time.time()))
                # Read back independent of any optimizer object; no fitting.
                for entry,job in zip(accepted,jobs):
                    receipt=c.verify_receipt(c.ROOT/entry['complete_path']);meta=c.read(c.ROOT/entry['metadata_path'])
                    c.event(operation='own_model_readback',scope_id=scope['id'],path=entry['path'],numerical=True,data_scope='own-accepted-model',query_reads=0,H_reads=0)
                    state=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'new endpoint readback'),map_location='cuda',weights_only=True)
                    audit=head.audit(state,job['data']['x'],job['data']['y'],job['data']['mass'],job['features'],.0025*job['kappa'])
                    c.require(abs(audit['objective']-entry['risk_audit']['objective'])<1e-10,'accepted own objective readback')
                if scope_index==0:
                    chosen=[j for j in jobs if j['kappa']==10 and j['seed']==SEEDS[0]]
                    c.require(len(chosen)==4,'four real risks for fixed serial/parallel numerical replay')
                    def redo(j):
                        data=j['data'];return head.fit(data['x'],data['y'],data['mass'],j['features'],.0025*j['kappa'],guard=c.guard)
                    begin=time.time();t=time.perf_counter();serial=parallel(redo,chosen,1);serial_seconds=time.perf_counter()-t
                    t=time.perf_counter();multi=parallel(redo,chosen,4);parallel_seconds=time.perf_counter()-t;windows.append((begin,time.time()))
                    comparisons=[]
                    for j,a,b in zip(chosen,serial,multi):
                        zz=head.predict(a[0],j['data']['x'],j['features']);zw=head.predict(b[0],j['data']['x'],j['features'])
                        le=float((zz-zw).abs().max());pe=float((zz.softmax(1)-zw.softmax(1)).abs().max());oe=abs(a[1]['objective']-b[1]['objective'])
                        c.require(le<1e-8 and pe<1e-10 and oe<1e-10,'same original numerical real-risk serial/parallel replay')
                        comparisons.append(dict(arm=j['arm'],logits_max_error=le,probability_max_error=pe,objective_error=oe))
                    replay=dict(passed=True,real_replay_fits=8,serial_seconds=serial_seconds,parallel_seconds=parallel_seconds,
                        speedup=serial_seconds/parallel_seconds,comparisons=comparisons,not_additional_scientific_endpoints=True)
                    c.immutable(c.OUT/'runtime/serial-parallel-replay.json',replay)
                timing=dict(scope_id=scope['id'],excluded_deployment=scope['excluded_deployment'],query_deployment=scope['query_deployment'],
                    prepare_seconds=prepare_seconds,basis_seconds=basis_seconds,fit_wall_seconds=fit_wall,
                    total_seconds=time.perf_counter()-started,new_fits=sum(e['new_fit'] for e in accepted),endpoints=len(accepted),seeds=list(seeds))
                entries.extend(accepted);timings.append(timing)
                c.immutable(directory/'endpoint-registry.json',dict(passed=True,endpoints=accepted,timing=timing,query_reads=0,H_reads=0))
                c.seal(directory/'complete.json',[directory/'endpoint-registry.json',directory/'risk-audit.json',*[c.ROOT/e['complete_path'] for e in accepted]],
                    scope_id=scope['id'],source_only=True,query_reads=0,H_reads=0)
                c.write(c.OUT/'progress.json',dict(scopes_complete=scope_index+1,scopes_total=4,unique_endpoints=len(entries),
                    new_fits=sum(e['new_fit'] for e in entries),activity_seconds=clock.activity()))
                c.progress('pilot_scope_complete',completed=scope_index+1,total=4,scope_id=scope['id'],endpoints=len(accepted),seconds=timing['total_seconds'],activity_seconds=clock.activity())
                del loaded,risks,atoms,jobs,reference_states;torch.cuda.empty_cache()
        with clock.phase('P2-permission-numerical-budget-acceptance'):
            c.require(len(entries)==72 and len({(e['scope_id'],e['arm'],e['seed'],e['kappa']) for e in entries})==72,'72 exact unique pilot candidate definitions')
            numeric=[e for e in c._events if e.get('numerical') is True]
            allowed={s['id'] for s in pilot}
            c.require(numeric and all(e.get('scope_id') in allowed and e.get('data_scope') in ('legal-training','model-parameters','own-accepted-model') for e in numeric),'all decoded numeric payloads are registered pilot training or accepted source models')
            audits=[e['risk_audit'] for e in entries]
            qualification=dict(passed=True,pilot_scopes=4,unique_candidate_endpoints=72,new_fits=sum(e['new_fit'] for e in entries),
                real_numerical_replay_fits=replay['real_replay_fits'],source_reference_models=len(references),
                max_original_gradient=max(a['max_gradient'] for a in audits),max_objective_replay_error=max(a['objective_replay_error'] for a in audits),
                max_gradient_replay_error=max(a['gradient_replay_error'] for a in audits),numerical_decode_events=len(numeric),
                source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_generator_fits=0,
                actual_input_view_gating=True,full_source_authorized=False,old_results_unchanged=True,business_performance_gate=False)
            c.immutable(c.OUT/'P2-endpoint-registry.json',dict(endpoints=entries))
            c.immutable(c.OUT/'P2-reference-registry.json',dict(references=references))
            c.immutable(c.OUT/'P2-acceptance.json',qualification)
            forecast=report.forecast(clock,timings,entries,replay);c.immutable(c.OUT/'P2-forecast.json',forecast)
    except BaseException as exc:
        clock.closing=True
        error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),completed_scopes=len(timings),completed_unique_endpoints=len(entries),numeric_failure=getattr(exc,'mfp1_numeric_failure',None))
        c.write(c.OUT/'stops'/(clock.session+'.json'),error);c.progress('pilot_stopped',error=str(exc),completed_scopes=len(timings))
    finally:
        clock.closing=True;gpu=monitor.finish(windows)
        try:
            import torch
            if torch.cuda.is_available():gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        except Exception:pass
        summary=dict(passed=error is None,status='pilot_complete_full_source_budget_confirmation_required' if error is None else 'stopped_pilot_incomplete',
            error=error,completed_scopes=len(timings),unique_endpoints=len(entries),new_fits=sum(e['new_fit'] for e in entries),
            real_replay_fits=replay.get('real_replay_fits',0),activity_seconds=clock.activity(),hard_seconds=3600,
            full_started=False,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        try:
            import report
            c.write(c.OUT/'summary.json',summary);c.write(c.OUT/'timing.json',dict(activity_seconds=clock.activity(),phases=clock.phases,scopes=timings))
            c.write(c.OUT/'runtime/gpu.json',dict(summary=gpu,samples=monitor.rows))
            permissions=dict(passed=error is None,source_only=True,pilot_ids=[t['scope_id'] for t in timings],
                numeric_events=[e for e in c._events if e.get('numerical') is True],source_query_reads=0,H_reads=0,
                actual_H_reads=0,actual_H_pre_reads=0,full_authorized=False,
                query_pre_reads=0,target_U_training_numeric_reads=0,pre_origin_manual_inspection_gap_disclosed=True)
            c.write(c.OUT/'permissions.json',permissions)
            path=report.build(summary,qualification,timings,forecast,synthetic,env,gpu)
            c.event(operation='pilot_closeout',status=summary['status'],query_reads=0,H_reads=0,new_fits=0)
            clock.checkpoint(summary['status'])
            if error is None:
                c.immutable(c.OUT/'P2-budget-snapshot.json',dict(passed=True,activity_seconds=clock.activity(),hard_seconds=3600,
                    reserve_seconds=300,real_replay_fits=replay.get('real_replay_fits',0),pre_origin_conservative_charge_seconds=clock.precharge,
                    full_authorized=False,source_query_reads=0,H_reads=0))
                files=[c.OUT/n for n in ('contract.json','inventory.json','compatibility.csv','P0-feature-mapping.json',
                    'P2-endpoint-registry.json','P2-reference-registry.json','P2-acceptance.json','P2-forecast.json','summary.json','timing.json',
                    'runtime/gpu.json','runtime/environment.json','runtime/asset-source-acceptance.json','runtime/numerical-source-acceptance.json',
                    'runtime/serial-parallel-replay.json','synthetic/acceptance.json','permissions.json','budget/origin.json','P2-budget-snapshot.json')]
                files += [path,c.ROOT/os.environ['MFP1_EXECUTION_PATH'],*[c.OUT/'scopes'/t['scope_id']/'complete.json' for t in timings],
                    *[c.ROOT/r['replay_path'] for r in references],*sorted((c.OUT/'logs').glob('*.jsonl'))]
                if c.fs(c.OUT/'engineering-repair-contract.json').exists():files.append(c.OUT/'engineering-repair-contract.json')
                c.seal(c.OUT/'P0-P2-complete.json',files,authorized_stages=['P0','P1','P2'],full_authorized=False,
                    source_only=True,query_reads=0,H_reads=0,unique_endpoints=len(entries),new_fits=summary['new_fits'],
                    contract_path=c.rel(c.OUT/'contract.json'),inventory_path=c.rel(c.OUT/'inventory.json'),
                    registry_path=c.rel(c.OUT/'P2-endpoint-registry.json'),reference_registry_path=c.rel(c.OUT/'P2-reference-registry.json'),
                    permissions_path=c.rel(c.OUT/'permissions.json'),budget_path=c.rel(c.OUT/'P2-budget-snapshot.json'))
        except BaseException as closing:
            c.write(c.OUT/'stops'/('closeout-'+clock.session+'.json'),dict(error_type=type(closing).__name__,message=str(closing),traceback=traceback.format_exc(),prior_error=error))
            print('MFP1 CLOSEOUT ERROR: '+str(closing),flush=True);return 2
    print(c.data_bytes(summary).decode(),flush=True);return 0 if error is None else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen-pilot',action='store_true');args=parser.parse_args()
    raise SystemExit(execute() if args.frozen_pilot else freeze())
