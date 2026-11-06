"""One bounded, same-target replay of four already accepted source heads."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
import common as c
import full_runtime

FULL=c.OUT/'full'
OUT=FULL/'engineering-r1'
SCOPE='source/f0/trojan/G0/i1/vmess'
SEED=2026110103
ARMS=('S','P0','PW','GW')

def execute():
    clock=full_runtime.Clock();c.initialize(clock)
    origin=dt.datetime.fromisoformat('2026-11-01T19:36:06.265378+08:00').timestamp()
    closing=False;error=None;result={};start=time.perf_counter()
    def guard():
        c.guard()
        if time.time()-origin>=(900 if closing else 840):raise TimeoutError('MFP1 finite engineering repair15min incl60s closeout')
    try:
        guard()
        import numpy as np
        import pandas as pd
        import pyarrow
        import torch
        import convex_head as head,local_basis,risk_adapter,bounded_hessian,resource_runtime
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA64 engineering replay only')
        c.require(not c.fs(OUT/'complete.json').exists(),'bounded engineering already completed')
        source={name:c.sha(c.CODE/name) for name in ('engineering_replay.py','bounded_hessian.py','resource_runtime.py',
            'convex_head.py','local_basis.py','post_context.py','risk_adapter.py')}
        contract=dict(passed=True,scope_id=SCOPE,seed=SEED,kappa=1,arms=list(ARMS),max_replay_fits=4,
            scientific_new_endpoints=0,local_hard_seconds=900,local_started_unix=origin,
            full_hard_seconds=43200,full_forecast_gate_seconds=34560,old_forecast_stop_kept=True,
            source_SHA256=source,source_query_reads=0,H_reads=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0)
        c.immutable(OUT/'contract.json',contract)
        synthetic=bounded_hessian.synthetic(head,device='cuda')
        adapter=bounded_hessian.install(head,guard=guard);head.configure(source['convex_head.py'])
        base=c.read(c.OUT/'inventory.json');risk_adapter.configure(base)
        oldscope=c.verify_receipt(FULL/'scopes'/SCOPE/'complete.json')
        registry=c.read(FULL/'scopes'/SCOPE/'endpoint-registry.json')
        entries={e['arm']:e for e in registry['local_endpoints'] if e['seed']==SEED and e['kappa']==1}
        c.require(set(entries)==set(ARMS),'four previously accepted fixed replay endpoints')
        scope=next(s for s in base['source_tasks'] if s['id']==SCOPE);loaded=risk_adapter.load_scope(scope,base)
        b=entries['P0'];basis=torch.load(c.checked(c.ROOT/b['basis_path'],b['basis_sha256'],'same accepted replay basis'),map_location='cuda',weights_only=True)
        jobs=[]
        for arm in ARMS:
            e=entries[arm];data=loaded['risks'][arm];features=local_basis.transform(data['x'],basis)
            c.require(risk_adapter.fingerprint(data)==e['material_risk_fingerprint'],'same replay hard risk')
            c.event(operation='finite_engineering_old_source_model',scope_id=SCOPE,path=e['path'],numerical=True,
                data_scope='model-parameters',query_pre_reads=0,H_reads=0,source_query_reads=0)
            old=torch.load(c.checked(c.ROOT/e['path'],e['sha256'],'same accepted replay parameter'),map_location='cuda',weights_only=True)
            audit=head.audit(old,data['x'],data['y'],data['mass'],features,.0025)
            c.require(abs(audit['objective']-e['risk_audit']['objective'])<1e-10,'same old accepted original objective')
            jobs.append(dict(arm=arm,data=data,features=features,old=old,entry=e))
        # Check the production-sized block Hessian against an independent AD
        # Hessian-vector product; never instantiate the old giant real einsum.
        j=next(j for j in jobs if j['arm']=='P0');x,y,m,f=j['data']['x'],j['data']['y'],j['data']['mass'],j['features']
        d=167+f.shape[1];q=head.contrast_basis(x);w=torch.cat([j['old']['weight'],j['old']['local_weight']],1)
        u=torch.cat([w.flatten(),q.T@j['old']['bias']]).detach().requires_grad_();common_bias=j['old']['bias'].mean()
        vector=torch.sin(torch.arange(len(u),device='cuda',dtype=torch.float64)*.017);vector/=vector.norm()
        def objective(v):
            ww=v[:6*d].reshape(6,d);bb=q@v[6*d:]+common_bias
            z=x@ww[:,:167].T+f@ww[:,167:].T+bb
            return (m*torch.nn.functional.cross_entropy(z,y,reduction='none')).sum()+.0025*ww.square().sum()
        torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();before=torch.cuda.memory_allocated()
        h=head.reduced_hessian(j['old'],x,y,m,f,.0025)
        hvp=torch.autograd.functional.hvp(objective,u,vector)[1]
        hv_error=float((h@vector-hvp).abs().max());extra=(torch.cuda.max_memory_allocated()-before)/1048576
        c.require(hv_error<1e-10 and extra<256,'bounded real Hessian independent HVP and memory safety')
        del h,hvp,u,w;torch.cuda.synchronize()
        pool=resource_runtime.BoundedPool(4,guard=guard)
        def replay(job):
            data=job['data'];features=job['features'];guard()
            state,log=head.fit(data['x'],data['y'],data['mass'],features,.0025,guard=guard)
            old_logits=head.predict(job['old'],data['x'],features);new_logits=head.predict(state,data['x'],features)
            le=float((new_logits-old_logits).abs().max());pe=float((new_logits.softmax(1)-old_logits.softmax(1)).abs().max())
            oe=abs(log['objective']-job['entry']['risk_audit']['objective'])
            c.require(oe<1e-10 and le<1e-8 and pe<1e-10,'same-target engineering terminal objective/logit/probability replay')
            return dict(arm=job['arm'],scope_id=SCOPE,seed=SEED,kappa=1,old_parameter_sha256=job['entry']['sha256'],
                old_parameter_path=job['entry']['path'],old_seconds=job['entry']['optimizer_seconds'],seconds=log['seconds'],
                lbfgs_updates=log['lbfgs_updates'],newton_updates=log['newton_updates'],function_evaluations=log['function_evaluations'],
                original_max_gradient=log['max_gradient'],objective_replay_error=log['objective_replay_error'],
                gradient_replay_error=log['gradient_replay_error'],old_to_new_objective_error=oe,
                old_to_new_logits_error=le,old_to_new_probability_error=pe)
        torch.cuda.reset_peak_memory_stats();t=time.perf_counter();rows=pool.map(replay,jobs);torch.cuda.synchronize();fitwall=time.perf_counter()-t
        peak=dict(allocated_MiB=torch.cuda.max_memory_allocated()/1048576,reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        pool.close();del jobs,loaded,j,f,x,y,m,features,basis;cleanup=pool.scope_cleanup('finite-source-replay-after-release')
        result=dict(passed=True,scope_id=SCOPE,scientific_new_endpoints=0,numerical_replay_fits=4,
            adapter=adapter,synthetic=synthetic,real_HVP_error=hv_error,real_Hessian_extra_MiB=extra,
            rows=rows,fit_wall_seconds=fitwall,peak=peak,cleanup=cleanup,elapsed_seconds=time.perf_counter()-start,
            local_total_seconds=time.time()-origin,cumulative_activity_seconds=clock.activity(),hard_seconds=43200,
            forecast_gate_seconds=34560,old_stops_preserved=True,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    except BaseException as exc:
        error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            activity_seconds=clock.activity(),local_total_seconds=time.time()-origin,new_scientific_endpoints=0,H_reads=0)
        c.write(OUT/'stops'/(clock.session+'.json'),error)
        result=dict(passed=False,error=error,scientific_new_endpoints=0,old_results_preserved=True)
    finally:
        closing=True;clock.closing=True
        c.write(OUT/'report.json',result)
        if error is None:
            c.seal(OUT/'complete.json',[OUT/'contract.json',OUT/'report.json',c.CODE/'engineering_replay.py',c.CODE/'bounded_hessian.py',
                c.CODE/'resource_runtime.py',FULL/'scopes'/SCOPE/'complete.json',FULL/'budget/forecast-latest.json',FULL/'final-status.json',
                c.OUT/'logs'/(clock.session+'.jsonl')],scientific_new_endpoints=0,numerical_replays=4,source_query_reads=0,H_reads=0)
        clock.checkpoint('finite_engineering_passed' if error is None else 'finite_engineering_stopped')
    print(c.data_bytes(result).decode(),flush=True);return 0 if error is None else 1

if __name__=='__main__':raise SystemExit(execute())
