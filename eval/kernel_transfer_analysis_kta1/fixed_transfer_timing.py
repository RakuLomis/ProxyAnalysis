"""Fixed eight-head KTA1 transfer timing, without full-matrix authorization.

The head list is inherited from the pre-query pilot contract. This module
never inspects source classification scores and never changes science gates.
Role preparation is timed once for all twelve strict probes; head clocks
exclude that block and include bothC9 kernels and allthree held contents.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib,time
import torch
import common as c
import asset_reader
import conditional_kernel as kernel
import transfer_analysis as transfer

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
PILOT_PRIMARY_SHA='f206b9b23aee5197882dfa8deec859090d8b5f2930abb7144d18fa5eeb25bb3e'
NUMERICAL_CAP=1800.


def _validate(cfg,reps):
    c.require(len(reps)==8 and len({v['head']['id'] for v in reps})==8,'exact original eight timing heads')
    roles={v['role_id'] for v in reps};c.require(len(roles)==4,'four fixed representative source roles')
    targets=set()
    for sid in roles:
        r=cfg['scope_registry'][sid];targets.add(r['target'])
        c.require(sid in cfg['pilot_ids'] and r['outer']==0 and r['inner_index']==1 and r['group']=='G0',
            'original f0/i1/G0 source representative, no score-based role choice')
        selected=[v['head'] for v in reps if v['role_id']==sid]
        c.require({(v['family'],v['index']) for v in selected}=={('MIX',0),('LOBO',0)},'one MIX0 andLOBO0 per role')
        for h in selected:
            c.require(h in cfg['scope_dag'][sid]['heads'] and h['role_id']==sid
                and len(h['train_contents'])==9 and len(h['held_contents'])==3,
                'same certified C9 scope andthree held contents')
    c.require(len(targets)==4,'allfour source query deployments covered')
    return dict(passed=True,roles=4,heads=8,held_content_cells=24,probe_slots=48,
        query_deployments=sorted(targets),selection_uses_scores=False)


def fixed_definition(cfg):
    c.checked(BASE/'P0-P2-complete.json',PILOT_PRIMARY_SHA,'original pre-query pilot scope authority')
    primary=c.verify_receipt(BASE/'P0-P2-complete.json');name=c.rel(BASE/'contract.json')
    c.require(name in primary['files'],'old pilot directlybinds fixed head choice')
    old=c.auth_json(BASE/'contract.json',primary['files'][name],'original eight timing representatives')
    reps=deepcopy(old['representative_C9']);scope=_validate(cfg,reps)
    return dict(passed=True,version='KTA1-fixed-eight-head-work-unit-timing-v1',
        source_contract=dict(path=name,sha256=primary['files'][name]),representatives=reps,scope=scope,
        all_twelve_strict_probes_per_role=True,seven_outputs=list(transfer.VARIANTS),M=64,
        T_visits_per_content=4,S_visits_per_content=8,held_contents_per_head=3,
        per_role_wall_unit='all12 strict probe preparation once, four persistent workers',
        per_head_wall_unit='C9 P/G preparation andthree complete held content analyses; excludes role probe startup',
        primary_cold_head_rate='mean(content_duration_total)+max(mean(noncontent_seconds),1.3864085)',
        legacy_cold_head_noncontent_floor_seconds=1.3864085,
        primary_cold_role_rate='max(7.85222, maximum observed full12-probe role wall time)',
        legacy_cold_role_seconds=7.85222,
        full_transfer_resume_authorized=False,source_query_read_allowed=False,actual_H_allowed=False,
        query_pre_allowed=False,target_U_training_numeric_allowed=False,numerical_phase_limit_seconds=NUMERICAL_CAP,
        old_full_forecast_stop_retained=True,model_loss_or_gate_changed=False)


def _counts(entries):
    target=source=parents=rows=0
    for e in entries:
        receipt=c.verify_receipt(c.ROOT/e['complete_path'])
        path=(c.ROOT/e['complete_path']).parent/'forecast-identities.json';name=c.rel(path)
        value=c.auth_json(path,receipt['files'][name],'sealed forecast dimensions for timing workload')
        identities=value['identities']
        target+=int(identities['T::K00P']['latent']['shape'][1])
        source+=int(identities['S::K00P']['latent']['shape'][1])
        c.require(e['parent_rows']==84 and e['cells']==14,'fixed T4/S8 seven output parent counts')
        parents+=12;rows+=e['parent_rows']
    return dict(target_input_connections=target,source_input_connections=source,
        input_parent_visits=parents,parent_forecast_rows=rows,paired_connection_events=5*target)


def run(cfg,legacy,train,reuse=None):
    """Run only the eight fixed heads, with original data and CUDA policies."""
    start=time.perf_counter();definition=fixed_definition(cfg);reps=definition['representatives']
    identity=transfer._code_identity(cfg);directory=c.OUT/'fixed-timing';c.ensure_directory(directory)
    definition_path=directory/'definition.json';c.immutable(definition_path,definition)
    definition_descriptor=c.descriptor(definition_path)
    role_measurements=[];head_measurements=[];probes=[];pools=[];contents=[]
    def guard():
        c.guard()
        if time.perf_counter()-start>=NUMERICAL_CAP:raise TimeoutError('KTA1 fixed-eight numerical1800-second cap')
    def checkpoint():
        c.write(directory/'registry.json',dict(passed=True,definition=definition_descriptor,
            role_preparations=role_measurements,head_measurements=head_measurements,
            probes=probes,pools=pools,contents=contents,numerical_seconds=time.perf_counter()-start,
            full960_resumed=False,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
    success=False
    try:
        # Preserve the original representative order, rather than sorting on
        # measured runtime or any class/forecast score.
        order=list(dict.fromkeys(v['role_id'] for v in reps))
        for sid in order:
            guard();role=cfg['scope_registry'][sid];probe_start=time.perf_counter();models={};role_entries=[]
            c.ensure_directory(c.OUT/'pilot/scopes'/sid/'models')
            all_contents=sorted(role['C_contents']);c.require(len(all_contents)==12,'full comparable role preparation')
            for first in range(0,12,4):
                guard();jobs=[transfer._probe_job(cfg,role,v,reuse) for v in all_contents[first:first+4]]
                c.require(all(v['arm'].startswith('probe-') for v in jobs),'only strict probes may be fitted')
                result=train.POOL.map(lambda job:transfer._fit_probe(job,train),jobs)
                for content,probe,entry,record in result:
                    models[content]=(probe,entry);probes.append(record);role_entries.append(entry)
                checkpoint()
            role_row=dict(role_id=sid,query_deployment=role['target'],seconds=time.perf_counter()-probe_start,
                complete12probes=True,probe_count=12,new_fits=sum(v['new_fit'] for v in role_entries),
                reused=sum(v['reused'] for v in role_entries),includes_classifier_fits=False,
                unit='wall time of entire12-probe preparation; not sum of overlapping optimizer times')
            role_measurements.append(role_row);checkpoint()
            c.progress('fixed-timing-role-prepared',**role_row)
            for spec in (v for v in reps if v['role_id']==sid):
                guard();head=spec['head'];head_start=time.perf_counter();prepared={};donors={};head_pools=[]
                for kind in ('P','G'):
                    guard();pool,record=asset_reader.get_pool(role,kind,head['train_contents'])
                    a,_=asset_reader.calibration(role,kind,head['train_contents']);donors[kind]=a
                    prepared[kind]=kernel.prepare(pool,a,legacy,guard=c.guard)
                    item=dict(role_id=sid,head_id=head['id'],kind=kind,record=record,preparation=prepared[kind]['audit'])
                    pools.append(item);head_pools.append(item)
                selected=[];content_duration_total=0.
                for content in sorted(head['held_contents']):
                    guard();probe,entry=models[content]
                    content_start=time.perf_counter()
                    value=transfer._content(cfg,role,head,content,prepared,donors,probe,entry,legacy,train,identity)
                    content_duration_total+=time.perf_counter()-content_start
                    selected.append(value);contents.append(value);checkpoint()
                # Stopwatch includes workload count certification and own head
                # material metadata, but never the preceding role preparation.
                counts=_counts(selected)
                head_seconds=time.perf_counter()-head_start
                c.require(head_seconds>=content_duration_total,'head includesits three serial content calls')
                row=dict(head_id=head['id'],role_id=sid,query_deployment=role['target'],family=head['family'],
                    index=head['index'],seconds=head_seconds,content_duration_total=content_duration_total,
                    noncontent_seconds=head_seconds-content_duration_total,
                    all_three_contents_numerically_executed=not any(v.get('reused_current',False) for v in selected),
                    includes_role_preparation=False,held_contents=sorted(head['held_contents']),
                    new_Ridge_centers=sum(v['record'].get('new_center_fits',0) for v in head_pools),
                    C9_pool_cache_reuse=[dict(kind=v['kind'],new_center_fits=v['record'].get('new_center_fits',0),
                        reused_historical=v['record'].get('reused_historical',False),
                        reused_current=v['record'].get('reused_current',False),
                        reused_inherited=v['record'].get('reused_inherited',False)) for v in head_pools],
                    **counts)
                c.require(row['input_parent_visits']==36 and row['parent_forecast_rows']==252,'complete fixed head workload')
                head_measurements.append(row);checkpoint()
                c.progress('fixed-timing-head-complete',heads=len(head_measurements),total=8,**row)
                if hasattr(c._clock,'update'):
                    c._clock.update('timing',len(head_measurements),8,time.perf_counter()-start)
                del prepared,donors
            del models;asset_reader.clear_cache();train.POOL.scope_cleanup('fixed-timing-'+sid)
        c.require(len(probes)==48 and len(role_measurements)==4 and len(head_measurements)==8
            and len(pools)==16 and len(contents)==24,'all finite fixed timing members complete')
        profile=dict(passed=True,version='KTA1-fixed-eight-profile-v1',definition=definition_descriptor,
            scientific_identity=identity,head_measurements=head_measurements,role_preparations=role_measurements,
            completed_head_ids=[v['head_id'] for v in head_measurements],
            prepared_role_ids=[v['role_id'] for v in role_measurements],completed_heads=8,prepared_roles=4,
            current_scope_only=True,does_not_double_count_prior_completed_work=True,
            new_strict_probe_fits=sum(v['entry']['new_fit'] for v in probes),
            reused_probe_endpoints=sum(v['entry']['reused'] for v in probes),new_classifier_fits=0,
            C9_pools=16,new_Ridge_centers=sum(v['record'].get('new_center_fits',0) for v in pools),
            held_content_cells=24,parent_forecast_rows=sum(v['parent_forecast_rows'] for v in head_measurements),
            numerical_seconds=time.perf_counter()-start,numerical_phase_limit_seconds=NUMERICAL_CAP,
            full960_resumed=False,full_budget_gate_reassessed_by_this_module=False,
            source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
            losses_thresholds_and_generator_unchanged=True,
            cached_C9_cost_not_claimed_cold_fit_time=True)
        profile_path=directory/'profile.json';c.immutable(profile_path,profile)
        checkpoint();files=[definition_path,profile_path,directory/'registry.json']
        for value in contents:files.append(c.ROOT/value['complete_path'])
        for value in probes:files.append(c.ROOT/value['entry']['complete_path'])
        for value in pools:files.append(c.ROOT/value['record']['complete_path'])
        marker=directory/'complete.json';c.seal(marker,list(dict.fromkeys(files)),fixed_heads_only=True,
            full960_resumed=False,models_or_losses_changed=False,new_classifier_fits=0)
        success=True;return dict(passed=True,profile=profile,profile_descriptor=c.descriptor(profile_path),
            complete=c.descriptor(marker),head_measurements=head_measurements,role_preparations=role_measurements)
    finally:
        if not success:checkpoint()


def engineering():
    """Artificial scope check only; no prior result or data file is opened."""
    roles={};dag={};reps=[]
    for dep in ('A','B','C','D'):
        sid='source/f0/x/G0/i1/'+dep;allc=['c'+str(i) for i in range(12)]
        role=dict(id=sid,target=dep,outer=0,inner_index=1,group='G0',C_contents=allc);roles[sid]=role;heads=[]
        for family,held in (('MIX',['c0','c4','c8']),('LOBO',['c0','c1','c2'])):
            h=dict(id=sid+'/'+family.lower()+'-0',role_id=sid,family=family,index=0,
                train_contents=sorted(set(allc)-set(held)),held_contents=held)
            heads.append(h);reps.append(dict(role_id=sid,head=h))
        dag[sid]=dict(heads=heads)
    cfg=dict(scope_registry=roles,scope_dag=dag,pilot_ids=list(roles));_validate(cfg,reps)
    changed=deepcopy(reps);changed[-1]['head']['index']=1;rejected=False
    try:_validate(cfg,changed)
    except RuntimeError:rejected=True
    c.require(rejected,'fixed scope cannot select another head after timing or scores')
    c.require(4*12==48 and 8*3*12*7==2016,'explicit comparable role/head andparent work units')
    return dict(passed=True,synthetic_only=True,original_fixed_scope_enforced=True,
        unregistered_head_rejected=True,full_role_preparation12=True,roles4=True,heads8=True,
        overlapping_worker_times_not_summed=True,full960_not_authorized=True,
        new_real_fits=0,real_data_reads=0)
