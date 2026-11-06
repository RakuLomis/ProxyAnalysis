"""KTA1 complete transfer controller with separate role/head work units.

All numerical operations delegate to the unchanged transfer_analysis module.
This file changes scheduling and accounting only. Source-query and H readers
are absent. Completed imported content is verified by its producer receipt;
it is not regenerated, rescored, or used as a fresh cold timing observation.
"""
from __future__ import annotations
import hashlib,time
import torch
import common as c
import asset_reader
import conditional_kernel as kernel
import transfer_analysis as transfer


def _load_counts(entries):
    target=source=parents=0
    for entry in entries:
        receipt=c.verify_receipt(c.ROOT/entry['complete_path'])
        path=(c.ROOT/entry['complete_path']).parent/'forecast-identities.json';name=c.rel(path)
        value=c.auth_json(path,receipt['files'][name],'existing committed workload dimensions')
        target+=int(value['identities']['T::K00P']['latent']['shape'][1])
        source+=int(value['identities']['S::K00P']['latent']['shape'][1])
        c.require(entry['parent_rows']==84 and entry['cells']==14,'same complete parent work units')
        parents+=12
    return dict(target_input_connections=target,source_input_connections=source,
        input_parent_visits=parents,parent_forecast_rows=parents*7,paired_connection_events=5*target)


def run(cfg,legacy,train,reuse=None):
    c.science_authorized();c.require(len(cfg['source_tasks'])==120 and cfg['calibration_heads']==960
        and cfg['probe_definitions']==1440,'original complete source design')
    clock=getattr(c,'_clock',None)
    c.require(clock is not None and callable(getattr(clock,'record_role',None))
        and callable(getattr(clock,'record_head',None)),'unit-aware clock required; collapsed head rate is forbidden')
    identity=transfer._code_identity(cfg);start=time.perf_counter();completed=False
    contents=[];probes=[];heads=[];pools=[];role_times=[];head_times=[]
    directory=c.OUT/'transfer';c.ensure_directory(directory)
    # Keep the scientific definition identical to the original controller.
    definition=directory/'definition.json'
    c.immutable(definition,dict(passed=True,version=transfer.VERSION,scientific_identity=identity,
        heads=960,contents=2880,probe_count=1440,P_G_pools=1920,parent_rows=241920,
        variants=transfer.VARIANTS,M=transfer.M,aggregation='connection->parent->deployment->content equal',
        raw_arrays_retained=False,free_disk_reserve_GiB=50,source_query_allowed=False,H_allowed=False,
        encoded_parent_mean_bag='M64 mean-latent by query-parent versus4 equal true means of per-connection encoded post; not paired connection law',
        query_pre_allowed=False,target_U_training_numeric_allowed=False))
    definition_descriptor=c.descriptor(definition)
    def checkpoint():
        # This remains safe when a science guard has fired: no guarded SHA
        # calls or numerical operations occur in the final metadata flush.
        c.write(directory/'registry.json',dict(passed=True,scientific_identity=identity,heads=heads,
            contents=contents,probes=probes,pools=pools,elapsed_seconds=time.perf_counter()-start,
            source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
        c.write(directory/'work-unit-timings.json',dict(passed=True,definition=definition_descriptor,
            role_preparations=role_times,head_measurements=head_times,
            complete_role_startups_not_repeated_per_head=True,
            imported_work_not_used_as_cold_rate=True))
    try:
        for role in cfg['source_tasks']:
            c.guard();sid=role['id'];role_start=time.perf_counter();models={};role_probes=[]
            c.ensure_directory(c.OUT/'pilot/scopes'/sid/'models')
            all_contents=sorted(role['C_contents']);c.require(len(all_contents)==12,'exact12 probe slots per source role')
            for first in range(0,12,4):
                c.guard();jobs=[transfer._probe_job(cfg,role,v,reuse) for v in all_contents[first:first+4]]
                values=train.POOL.map(lambda job:transfer._fit_probe(job,train),jobs)
                for content,probe,entry,record in values:
                    models[content]=(probe,entry);probes.append(record);role_probes.append(entry)
                checkpoint()
            role_seconds=time.perf_counter()-role_start
            role_row=dict(role_id=sid,query_deployment=role['target'],seconds=role_seconds,
                complete12probes=True,probe_count=12,new_fits=sum(e['new_fit'] for e in role_probes),
                reused=sum(e['reused'] for e in role_probes),
                fully_cached=all(e['reused'] for e in role_probes),
                eligible_full_cold_observation=all(e['new_fit'] for e in role_probes),
                partial_reference_observation=any(e['new_fit'] for e in role_probes) and any(e['reused'] for e in role_probes))
            role_times.append(role_row);checkpoint()
            clock.record_role(sid,role_seconds,query_deployment=role['target'],
                new_fits=role_row['new_fits'],reused=role_row['reused'],probe_count=12,
                fully_cached=role_row['fully_cached'],eligible_full_cold_observation=role_row['eligible_full_cold_observation'],
                partial_reference_observation=role_row['partial_reference_observation'])
            c.progress('unit-source-role-prepared',**role_row)
            for head in cfg['scope_dag'][sid]['heads']:
                c.guard();head_start=time.perf_counter();prepared={};donors={};head_pools=[]
                for kind in ('P','G'):
                    pool,record=asset_reader.get_pool(role,kind,head['train_contents'])
                    a,_=asset_reader.calibration(role,kind,head['train_contents']);donors[kind]=a
                    prepared[kind]=kernel.prepare(pool,a,legacy,guard=c.guard)
                    item=dict(role_id=sid,head_id=head['id'],kind=kind,record=record,preparation=prepared[kind]['audit'])
                    pools.append(item);head_pools.append(item)
                selected=[];content_duration_total=0.;fresh_content_seconds=0.;fresh_contents=0
                for content in sorted(head['held_contents']):
                    c.guard();probe,entry=models[content];content_start=time.perf_counter()
                    result=transfer._content(cfg,role,head,content,prepared,donors,probe,entry,legacy,train,identity)
                    elapsed=time.perf_counter()-content_start;content_duration_total+=elapsed
                    if not result.get('reused_current',False):fresh_contents+=1;fresh_content_seconds+=elapsed
                    contents.append(result);selected.append(result);checkpoint()
                counts=_load_counts(selected);seconds=time.perf_counter()-head_start
                c.require(seconds>=content_duration_total,'head wall includes three serial content calls')
                reused_all=all(e.get('reused_current',False) for e in selected)
                row=dict(head_id=head['id'],role_id=sid,query_deployment=role['target'],family=head['family'],
                    seconds=seconds,content_duration_total=content_duration_total,
                    noncontent_seconds=seconds-content_duration_total,
                    includes_role_preparation=False,reused_current_all=reused_all,fresh_contents=fresh_contents,
                    fresh_content_seconds=fresh_content_seconds,eligible_full_head_observation=fresh_contents==3,
                    new_Ridge_centers=sum(v['record'].get('new_center_fits',0) for v in head_pools),**counts)
                head_path=directory/'heads'/(hashlib.sha256(head['id'].encode()).hexdigest()[:24]+'.json')
                c.immutable(head_path,dict(passed=True,role_id=sid,head=head,scientific_identity=identity,
                    content_entries=selected,seconds=seconds))
                heads.append(c.descriptor(head_path));head_times.append(row);checkpoint()
                clock.record_head(head['id'],seconds,reused_current_all=reused_all,role_id=sid,family=head['family'],
                    query_deployment=role['target'],content_duration_total=content_duration_total,
                    noncontent_seconds=row['noncontent_seconds'],new_Ridge_centers=row['new_Ridge_centers'],
                    fresh_contents=fresh_contents,eligible_full_head_observation=fresh_contents==3,**counts)
                c.progress('unit-transfer-head-complete',completed_heads=len(heads),total_heads=960,**row)
                del prepared,donors
            del models;asset_reader.clear_cache();train.POOL.scope_cleanup('unit-transfer-'+sid)
        c.require(len(heads)==960 and len(contents)==2880 and len(probes)==1440 and len(pools)==1920,
            'all original transfer scopes complete')
        checkpoint();summary=directory/'summary.json'
        c.immutable(summary,dict(passed=True,scientific_identity=identity,heads=960,contents=2880,strict_probes=1440,
            parent_rows=sum(v['parent_rows'] for v in contents),cells=sum(v['cells'] for v in contents),P_G_pools=1920,
            new_probe_fits=sum(v['entry']['new_fit'] for v in probes),
            reused_probe_endpoints=sum(v['entry']['reused'] for v in probes),
            new_Ridge_centers=sum(v['record'].get('new_center_fits',0) for v in pools),
            seconds=time.perf_counter()-start,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
        marker=directory/'complete.json';c.seal(marker,[definition,directory/'registry.json',summary,
            directory/'work-unit-timings.json',*[c.ROOT/v['path'] for v in heads]],
            complete_source_transfer_ledger=True,scientific_identity=identity,H_reads=0,query_pre_reads=0,
            source_control_change_only='separate role/head work accounting, no numerical or data change')
        completed=True
        return dict(passed=True,complete=c.descriptor(marker),summary=c.read(summary),
            work_unit_timings=c.descriptor(directory/'work-unit-timings.json'))
    finally:
        if not completed:checkpoint()


def engineering():
    """Artificial accounting handshake, without tensors or experiment reads."""
    class Clock:
        def __init__(self):self.roles=[];self.heads=[]
        def record_role(self,role,seconds,**fields):self.roles.append((role,seconds,fields))
        def record_head(self,head,seconds,**fields):self.heads.append((head,seconds,fields))
    clock=Clock();clock.record_role('r',4.,new_fits=0,reused=12,fully_cached=True,eligible_full_cold_observation=False)
    clock.record_head('h',1.,reused_current_all=True,eligible_full_head_observation=False,fresh_contents=0)
    c.require(clock.roles[0][2]['eligible_full_cold_observation'] is False
        and clock.heads[0][2]['eligible_full_head_observation'] is False,'imported tiny replay duration is not a cold rate')
    clock.record_head('fresh',20.,reused_current_all=False,eligible_full_head_observation=True,fresh_contents=3,
        content_duration_total=18.,noncontent_seconds=2.)
    c.require(clock.heads[-1][2]['content_duration_total']+clock.heads[-1][2]['noncontent_seconds']==clock.heads[-1][1],
        'head components exclude a separately recorded role startup')
    return dict(passed=True,synthetic_only=True,record_role_and_head_handshake=True,
        collapsed_elapsed_per_head_update_absent=True,cached_role_and_head_cold_rate_credit_forbidden=True,
        new_fits=0,real_data_reads=0,transfer_scientific_module_changed=False)
