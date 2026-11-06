"""Approved GCA1 full frozen diagnostic. No optimizer or generator exists here."""
from __future__ import annotations
import hashlib
from pathlib import Path
import time
import traceback
import common as c

PARENT=c.PILOT

def _forecast(clock,remaining,stage):
    old=c.read(PARENT/'postpilot-budget-recommendation.json')
    variable=(old['remaining_load_seconds']+old['remaining_numeric_seconds']+old['remaining_write_verify_seconds'])
    estimate=clock.activity()+variable*remaining/108+sum(old['unmeasured_allowances_seconds'].values())
    c.write(c.OUT/'budget/forecast.json',dict(activity_seconds=clock.activity(),remaining_roles=remaining,
        conservative_cumulative_seconds=estimate,forecast_gate_seconds=5760.,stage=stage))
    c.require(estimate<=5760.,'conservative cumulative forecast exceeds approved1.6-hour gate')

def _save_tables(directory,tables):
    import pandas as pd
    from io import BytesIO
    descriptors={}
    for name,value in tables.items():
        c.guard()
        if not isinstance(value,pd.DataFrame):continue
        if len(value)>30000:
            stream=BytesIO();value.to_parquet(stream,index=False,compression='zstd')
            path=directory/(name+'.parquet');c.atomic(path,stream.getvalue())
        else:
            path=directory/(name+'.csv');c.atomic(path,value.to_csv(index=False).encode('utf-8-sig'))
        descriptors[name]=dict(**c.descriptor(path),rows=len(value),columns=list(value.columns))
    return descriptors

def _output_record(pack,result,execution):
    import runtime as pilot_math_io
    sid=pack['role']['id'];key=hashlib.sha256(sid.encode()).hexdigest()[:20]
    directory=c.OUT/'training'/key
    pilot_math_io.parquet(directory/'row-competition.parquet',result['row_frame'])
    pilot_math_io.parquet(directory/'parent-competition.parquet',result['parent_frame'])
    pilot_math_io.parquet(directory/'class-pair-competition.parquet',result['pair_frame'])
    summary=dict(result['summary'],audit=result['audit'],provenance=pack['provenance'],
        risk_fingerprints=pack['risk_fingerprints'],member_mask=pack['mask_audit'],source_query_reads=0,
        new_fits=0,new_generation=0,query_forward_passes=0)
    c.immutable(directory/'summary.json',summary)
    marker=directory/'complete.json'
    c.seal(marker,[directory/'row-competition.parquet',directory/'parent-competition.parquet',
        directory/'class-pair-competition.parquet',directory/'summary.json',c.OUT/'execution.json',
        c.OUT/'engineering-complete.json',c.OUT/'contract.json'],role_id=sid,query_reads=0,
        new_fits=0,rows=5760,parents=720,pairs=450)
    record=pilot_math_io.independent_role(marker);record['reused_pilot']=False
    return record

def run():
    import pandas as pd
    import pyarrow as pa
    import torch
    import full_assets,training_competition,verify_math,query_competition,alignment,full_analysis
    import runtime as pilot_math_io
    clock=c.Clock();c.initialize(clock);started=time.perf_counter();records=[];windows=[];monitor=None
    timings={};access={};query_decoded=False
    try:
        c.science_authorized();c.require(torch.cuda.is_available(),'CUDA64 production required')
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        original_science=c.read(PARENT/'execution.json')
        for name in ('training_competition.py','verify_math.py','query_competition.py','alignment.py','runtime.py'):
            c.checked(c.CODE/name,original_science['files'][name],'same frozen pilot science/readback '+name)
        execution=pilot_math_io.source_freeze()
        old=c.read(c.ROOT/'outputs/n-slot-loss-smoothing-nls1/run-01/full/execution.json')
        deps={name:c.load_module('gca1_full_'+name.removesuffix('.py'),
            c.ROOT/'eval/n_slot_loss_smoothing_nls1'/name,old['files'][name])
            for name in ('resource_runtime.py','monitor.py')}
        monitor=deps['monitor.py'].Monitor();monitor.start()
        c.write(c.OUT/'process.json',dict(pid=__import__('os').getpid(),started_unix=time.time(),stage='source-full'))
        with clock.phase('F0-source-authentication-and-compatible-reuse'):
            stage=full_assets.stage();c.immutable(c.OUT/'inventory.json',stage)
            for prior in stage['reuse_records']:
                record=pilot_math_io.independent_role(c.ROOT/prior['complete']['path'])
                c.require(record['role_id']==prior['role_id'],'same compatible pilot role')
                record['reused_pilot']=True;records.append(record)
            c.require(len(records)==12 and len(stage['roles'])==120,'all12 compatible prior endpoints')
            _forecast(clock,108,'after-authentication')
        with clock.phase('F1-full-synthetic-engineering'):
            # Exact original scientific definitions plus new bounded scope interface.
            eng=dict(passed=True,math=verify_math.engineering(),query=query_competition.engineering(),
                alignment=alignment.engineering(),assets=full_assets.engineering(),analysis=full_analysis.engineering(),
                resources=deps['resource_runtime.py'].synthetic(),new_fits=0,real_query_reads=0,
                environment=dict(pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__,
                    cuda=torch.version.cuda,device=torch.cuda.get_device_name(0)))
            c.immutable(c.OUT/'engineering.json',eng)
            c.seal(c.OUT/'engineering-complete.json',[c.OUT/'engineering.json',c.OUT/'execution.json',c.OUT/'contract.json'])
        load_times=[];batch_times=[];write_times=[]
        todo=[r for r in stage['roles'] if r['id'] not in {v['role_id'] for v in records}]
        with clock.phase('F2-remaining108-training-competition'):
            pool=deps['resource_runtime.py'].BoundedPool(4,guard=c.guard)
            try:
                for first in range(0,len(todo),4):
                    packs=[]
                    for role in todo[first:first+4]:
                        left=time.perf_counter();packs.append(full_assets.load_role(role,stage));load_times.append(time.perf_counter()-left)
                    left=time.perf_counter();start=time.time()
                    results=pool.map(training_competition.run_role,packs)
                    windows.append((start,time.time()));batch_times.append(time.perf_counter()-left)
                    for pack,result in zip(packs,results):
                        left=time.perf_counter();records.append(_output_record(pack,result,execution));write_times.append(time.perf_counter()-left)
                        c.progress('full-frozen-role-accepted',completed_roles=len(records),new_roles=len(records)-12,
                            role_id=pack['role']['id'])
                    c.write(c.OUT/'training-progress.json',dict(passed=True,records=records,completed_roles=len(records),
                        reused_pilot=12,new_roles=len(records)-12,source_query_decoded=False))
                    packs.clear();results.clear();full_assets.clear_cache()
                    _forecast(clock,120-len(records),'training-progress')
            finally:resource=pool.close()
        with clock.phase('F3-all120-training-barrier'):
            c.require(len(records)==120 and {r['role_id'] for r in records}=={r['id'] for r in stage['roles']},
                'complete exact120 source role set before any query decoding')
            registry=dict(passed=True,records=records,reused_pilot=12,new_roles=108)
            c.immutable(c.OUT/'training-registry.json',registry)
            marker=c.OUT/'training-complete.json'
            c.seal(marker,[c.OUT/'training-registry.json',c.OUT/'execution.json',c.OUT/'engineering-complete.json',
                c.OUT/'contract.json']+[c.ROOT/r['complete']['path'] for r in records],source_roles=120,
                role_records=120,reused_pilot=12,new_roles=108,query_prediction_decodes=0,new_fits=0)
            training_barrier=c.descriptor(marker)
            parts=[]
            for r in records:
                c.guard();path=(c.ROOT/r['complete']['path']).parent/'class-pair-competition.parquet'
                parts.append(pd.read_parquet(c.fs(path)))
            training_pairs=pd.concat(parts,ignore_index=True)
            c.require(len(training_pairs)==54000,'all120 five-combo thirty-pair three-stratum records')
        with clock.phase('F4-sealed-existing-query-scores-only'):
            scored=full_assets.certified_scored_frame(stage,training_barrier);query_decoded=True
            c.require(len(scored)==20160,'same sealed seven pipelines120x24 rows')
            pilot_math_io.parquet(c.OUT/'reused-query-scores.parquet',scored)
            c.seal(c.OUT/'query-reuse-complete.json',[c.OUT/'reused-query-scores.parquet',marker,c.OUT/'contract.json'],
                source_rows=20160,new_inference=0,new_labels_package_reads=0,H_reads=0,query_pre_reads=0)
        with clock.phase('F5-competition-queries-and-distribution-alignment'):
            import full_analysis
            result=full_analysis.run(scored,training_pairs,stage['roles'])
            analysis=result['summary'];tables=result['tables']
            c.require(analysis['passed'],'complete frozen exploratory analysis accepted')
            descriptors=_save_tables(c.OUT/'analysis',tables)
            c.immutable(c.OUT/'analysis-summary.json',analysis)
            c.immutable(c.OUT/'analysis-table-index.json',dict(passed=True,tables=descriptors))
            c.seal(c.OUT/'analysis-complete.json',[c.OUT/'analysis-summary.json',c.OUT/'analysis-table-index.json',
                c.OUT/'query-reuse-complete.json',c.OUT/'training-complete.json']+
                [c.ROOT/d['path'] for d in descriptors.values()],source_roles=120,new_fits=0,new_F1=0,new_bootstrap=0)
        gpu=monitor.finish(windows);monitor=None;c.immutable(c.OUT/'GPU-monitor.json',gpu)
        access=full_assets.access_snapshot()
        for k in ('H_reads','query_pre_reads','target_U_training_numeric_reads','new_generation','new_fits',
                  'source_query_post_reads','source_query_label_reads','A1_model_tensor_reads'):
            c.require(access[k]==0,'closed numeric capability '+k)
        summary=dict(passed=True,experiment='GCA1',stage='source-full',source_roles=120,reused_pilot_roles=12,
            new_roles=108,total_forward_records=600,new_forward_calls=540,reused_forward_calls=60,
            N_row_records=691200,parent_records=86400,pair_records=54000,training_all_pair_records=18000,
            source_scored_rows=20160,distinct_query_visits=288,distinct_query_contents=18,
            analysis=analysis,table_descriptors=descriptors,access=access,GPU=gpu,phases=clock.phases,
            load_seconds=load_times,batch_seconds=batch_times,write_verify_seconds=write_times,
            resource=resource,wall_seconds=time.perf_counter()-started,activity_seconds=clock.activity(),
            inherited_activity_seconds=clock.inherited,hard_seconds=7200.,forecast_gate_seconds=5760.,
            new_fits=0,new_generation=0,query_forward_passes=0,H_reads=0,query_pre_reads=0,
            target_U_training_numeric_reads=0,source_query_features_read=0,old_results_preserved=True)
        c.immutable(c.OUT/'summary.json',summary)
        c.seal(c.OUT/'numeric-complete.json',[c.OUT/'summary.json',c.OUT/'GPU-monitor.json',c.OUT/'analysis-complete.json',
            c.OUT/'training-complete.json',c.OUT/'query-reuse-complete.json'],complete_diagnostics=True,
            source_roles=120,actual_H_completed=False,new_fits=0)
        with clock.phase('F6-report-and-readback'):
            import full_report
            context=dict(activity_seconds=clock.activity(),timings=clock.phases,GPU=gpu,access=access,
                verified_counts=summary,summary_descriptor=c.descriptor(c.OUT/'summary.json'),
                table_descriptors=descriptors,reuse=dict(reused_pilot=12,new_roles=108))
            report=full_report.render(summary,tables,context)
            c.require(report['passed'],'report generation completed')
            rp=Path(report['report']);figures=[Path(p) for p in report.get('figures',[])]
            c.require(rp.is_file() and all(p.is_file() for p in figures),'concrete report and figure files')
            c.seal(c.OUT/'report-complete.json',[rp,*figures,c.OUT/'numeric-complete.json'],report_only=True,
                new_training=0,new_inference=0,new_scoring=0)
        clock.closing=True
        c.seal(c.OUT/'complete.json',[c.OUT/'numeric-complete.json',c.OUT/'report-complete.json',c.OUT/'execution.json',
            c.OUT/'contract.json',c.OUT/'inventory.json'],source_full_completed=True,source_roles=120,
            actual_H_completed=False,new_fits=0,old_results_preserved=True)
        c.write(c.OUT/'closure-status.json',dict(passed=True,source_full_completed=True,actual_H_completed=False,
            report=c.descriptor(rp),activity_seconds=clock.activity(),old_results_preserved=True))
        c.write(c.OUT/'terminal-status.json',dict(passed=True,phase='full-completed',activity_seconds=clock.activity()))
        clock.checkpoint('full-closed')
        c.progress('full-completed',activity_seconds=clock.activity(),report=c.rel(rp))
        return summary
    except BaseException as exc:
        clock.closing=True
        if monitor:
            try:c.write(c.OUT/'GPU-monitor-stop.json',monitor.finish(windows))
            except Exception:pass
        stop=dict(passed=False,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            accepted_roles=len(records),activity_seconds=clock.activity(),query_decoded=query_decoded,
            new_fits=0,old_results_preserved=True,settings_unchanged=True)
        c.immutable(c.OUT/('stop-'+str(time.time_ns())+'.json'),stop);c.write(c.OUT/'terminal-status.json',stop)
        clock.checkpoint('full-stopped');c.progress('full-stopped',type=type(exc).__name__,message=str(exc));raise

