"""GCA1 P0/P1 only. New source-query analyses remain behind full-budget approval."""
from __future__ import annotations
from io import BytesIO
import json
import os
import time
import traceback
import common as c

PARENT=c.ROOT/'outputs/n-slot-loss-smoothing-nls1/run-01/full'
PLAN_ID='GCA1-frozen-competition-v1'

def parquet(path,frame):
    stream=BytesIO();frame.to_parquet(stream,index=False,engine='pyarrow',compression='zstd')
    c.atomic(path,stream.getvalue())

def source_freeze():
    files=sorted(c.CODE.glob('*.py'));snapshot=c.OUT/'source-snapshot'
    for p in files:c.atomic(snapshot/p.name,p.read_bytes())
    value=dict(passed=True,experiment='GCA1',plan=c.descriptor(c.PLAN),contract=c.descriptor(c.OUT/'contract.json'),
        files={p.name:c.sha(p) for p in files},snapshot=c.rel(snapshot),new_training=0,query_forward=0)
    c.immutable(c.OUT/'execution.json',value);return value

def independent_role(path):
    import pandas as pd
    import numpy as np
    seal=c.verify_receipt(path)
    directory=path.parent
    row=pd.read_parquet(c.fs(directory/'row-competition.parquet'))
    parent=pd.read_parquet(c.fs(directory/'parent-competition.parquet'))
    pair=pd.read_parquet(c.fs(directory/'class-pair-competition.parquet'))
    c.require(len(row)==5760 and len(parent)==720 and len(pair)==450,'readback5-combination row/parent/pair counts')
    c.require(seal['query_reads']==seal['new_fits']==0,'training-side-only endpoint')
    combo=['diagnostic_type','kernel','receiver'];max_probability_error=0.;max_parent_error=0.
    c.require(not row.duplicated(combo+['parent_token','view']).any(),'independent readback unique M8 members')
    for keys,part in row.groupby(combo,sort=False):
        c.require(len(part)==1152 and part.parent_token.nunique()==144 and
            abs(part.sample_mass.sum()-1/30)<1e-12,'independent original mass and parent count')
        selected=part.iloc[[0,len(part)//2,len(part)-1]]
        z=selected[['z_'+str(k) for k in range(6)]].to_numpy(float)
        for suffix,temp in [('1',1.),('low',.25)]:
            a=z/temp;a-=a.max(1,keepdims=True);p=np.exp(a);p/=p.sum(1,keepdims=True)
            error=float(np.abs(p-selected[['p_'+suffix+'_'+str(k) for k in range(6)]].to_numpy(float)).max())
            max_probability_error=max(max_probability_error,error)
        ppart=parent
        for key,value in zip(combo,keys):ppart=ppart[ppart[key].eq(value)]
        independent=part.groupby('parent_token').sample_mass.sum().sort_index()
        preserved=ppart.set_index('parent_token').parent_mass.sort_index()
        c.require(independent.index.equals(preserved.index),'independent same parent set')
        max_parent_error=max(max_parent_error,float(np.abs(independent.to_numpy()-preserved.to_numpy()).max()))
        for k in range(6):
            for col in ('A_plus_'+str(k),'A_minus_'+str(k),'a_1_'+str(k),'a_low_'+str(k)):
                independent=part.groupby('parent_token')[col].sum().sort_index()
                preserved=ppart.set_index('parent_token')[col].sort_index()
                max_parent_error=max(max_parent_error,float(np.abs(independent.to_numpy()-preserved.to_numpy()).max()))
    c.require(max(max_probability_error,max_parent_error)<1e-10,'independent CPU probability and parent sum replay')
    return dict(passed=True,role_id=seal['role_id'],rows=len(row),parents=len(parent),pairs=len(pair),
        CPU_probability_error=max_probability_error,parent_sum_error=max_parent_error,complete=c.descriptor(path))

def run():
    # The entry point imports pandas and Arrow before importing this CUDA runtime.
    import pandas as pd
    import pyarrow as pa
    import torch
    import assets
    import training_competition as math
    import verify_math
    clock=c.Clock();c.initialize(clock)
    begin=time.perf_counter();windows=[];monitor=None;records=[];stage=None
    try:
        c.science_authorized();torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA available; no CPU production fallback')
        execution=source_freeze()
        c.write(c.OUT/'process.json',dict(pid=os.getpid(),started_unix=time.time(),stage='pilot'))
        old=c.read(PARENT/'execution.json')
        deps={}
        for name in ('resource_runtime.py','monitor.py'):
            pin=old['files'][name];path=c.ROOT/'eval/n_slot_loss_smoothing_nls1'/name
            deps[name]=c.load_module('gca1_'+name.removesuffix('.py'),path,pin)
        monitor=deps['monitor.py'].Monitor();monitor.start()
        with clock.phase('P0-completed-source-metadata'):
            stage=assets.stage()
            c.immutable(c.OUT/'pilot-inventory.json',stage)
            c.require(len(stage['roles'])==120 and len(stage['pilot_roles'])==12,'original120/fixed12 scopes')
        with clock.phase('P1-synthetic-CUDA-engineering'):
            eng=verify_math.engineering()
            import query_competition,alignment
            extra={}
            for name,module in [('query',query_competition),('alignment',alignment)]:
                if hasattr(module,'engineering'):extra[name]=module.engineering()
                elif hasattr(module,'synthetic'):extra[name]=module.synthetic()
                else:raise RuntimeError('GCA1 missing synthetic acceptance '+name)
            c.immutable(c.OUT/'engineering.json',dict(passed=True,math=eng,assets=assets.engineering(),
                resources=deps['resource_runtime.py'].synthetic(),**extra,
                environment=dict(python=__import__('sys').version,pandas=pd.__version__,pyarrow=pa.__version__,
                    torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(0)),
                training=0,real_query_reads=0))
            c.seal(c.OUT/'engineering-complete.json',[c.OUT/'engineering.json',c.OUT/'execution.json',c.OUT/'contract.json'])
        load_seconds=[];numeric_seconds=[];write_seconds=[];verify_seconds=[]
        with clock.phase('P1-fixed12-frozen-N-only'):
            pool=deps['resource_runtime.py'].BoundedPool(4,guard=c.guard)
            try:
                for first in range(0,12,4):
                    packs=[]
                    for role in stage['pilot_roles'][first:first+4]:
                        started=time.perf_counter();pack=assets.load_role(role,stage)
                        load_seconds.append(time.perf_counter()-started);packs.append(pack)
                    started=time.perf_counter();left=time.time()
                    results=pool.map(math.run_role,packs)
                    windows.append((left,time.time()));numeric_seconds.append(time.perf_counter()-started)
                    for pack,result in zip(packs,results):
                        role=pack['role'];key=__import__('hashlib').sha256(role['id'].encode()).hexdigest()[:20]
                        directory=c.OUT/'training'/key
                        started=time.perf_counter()
                        parquet(directory/'row-competition.parquet',result['row_frame'])
                        parquet(directory/'parent-competition.parquet',result['parent_frame'])
                        parquet(directory/'class-pair-competition.parquet',result['pair_frame'])
                        summary=dict(result['summary'],audit=result['audit'],provenance=pack['provenance'],
                            risk_fingerprints=pack['risk_fingerprints'],member_mask=pack['mask_audit'],
                            source_query_reads=0,new_fits=0,new_generation=0,query_forward_passes=0)
                        c.immutable(directory/'summary.json',summary)
                        marker=directory/'complete.json'
                        c.seal(marker,[directory/'row-competition.parquet',directory/'parent-competition.parquet',
                            directory/'class-pair-competition.parquet',directory/'summary.json',c.OUT/'execution.json',
                            c.OUT/'engineering-complete.json',c.OUT/'contract.json'],role_id=role['id'],
                            query_reads=0,new_fits=0,rows=5760,parents=720,pairs=450)
                        write_seconds.append(time.perf_counter()-started)
                        started=time.perf_counter();verified=independent_role(marker)
                        verify_seconds.append(time.perf_counter()-started);records.append(verified)
                        c.progress('accepted-frozen-diagnostic',accepted_roles=len(records),role_id=role['id'])
                    packs.clear();results.clear()
                    if hasattr(assets,'clear_cache'):assets.clear_cache()
            finally:
                resources=pool.close() if hasattr(pool,'close') else None
        c.require(len(records)==12 and len({r['role_id'] for r in records})==12,'all12 unique pilot diagnostics')
        gpu=monitor.finish(windows);monitor=None
        c.immutable(c.OUT/'GPU-monitor.json',gpu)
        access=assets.access_snapshot()
        summary=dict(passed=True,experiment='GCA1',stage='pilot',fixed12_completed=True,
            business_evaluation_completed=False,full_round_started=False,source_tasks=120,pilot_tasks=12,
            numeric_forward_passes=60,N_row_records=69120,parent_records=8640,pair_records=5400,
            records=records,phases=clock.phases,load_role_seconds=load_seconds,numeric_batch_seconds=numeric_seconds,
            write_seconds=write_seconds,independent_readback_seconds=verify_seconds,resource_state=resources,
            GPU=gpu,access=access,new_fits=0,new_generation=0,query_forward_passes=0,
            source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
            wall_seconds=time.perf_counter()-begin,activity_seconds=clock.activity(),
            old_stops_preserved=True,full_budget_pending=True)
        c.immutable(c.OUT/'pilot-summary.json',summary)
        c.seal(c.OUT/'pilot-complete.json',[c.OUT/'pilot-summary.json',c.OUT/'pilot-inventory.json',c.OUT/'GPU-monitor.json',
            c.OUT/'engineering-complete.json',c.OUT/'execution.json',c.OUT/'contract.json']+
            [c.ROOT/r['complete']['path'] for r in records],pilot_only=True,fixed12_completed=True,
            new_fits=0,query_reads=0,full_round_authorized=False)
        clock.closing=True
        import report
        result=report.pilot(summary,stage)
        c.write(c.OUT/'closure-status.json',dict(passed=True,pilot_completed=True,full_round_started=False,
            source_query_reads=0,new_fits=0,report=c.descriptor(result),activity_seconds=clock.activity(),
            budget_confirmation_required=True))
        c.write(c.OUT/'terminal-status.json',dict(passed=True,phase='pilot-complete-awaiting-full-budget',
            accepted_roles=12,activity_seconds=clock.activity()))
        clock.checkpoint('pilot-closed')
        c.progress('pilot-completed',roles=12,activity_seconds=clock.activity(),report=c.rel(result))
        return summary
    except BaseException as exc:
        clock.closing=True
        if monitor:
            try:c.write(c.OUT/'GPU-monitor-stop.json',monitor.finish(windows))
            except Exception:pass
        failure=dict(passed=False,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            activity_seconds=clock.activity(),accepted_roles=len(records),new_fits=0,full_started=False,
            original_results_preserved=True)
        c.immutable(c.OUT/('stop-'+str(time.time_ns())+'.json'),failure)
        c.write(c.OUT/'terminal-status.json',failure);clock.checkpoint('pilot-stopped')
        c.progress('pilot-stopped',type=type(exc).__name__,message=str(exc));raise

