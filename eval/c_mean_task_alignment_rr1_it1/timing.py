"""Paired AB/BA timing of the original and RR1 production response builders."""
from common import *
import common as runtime
import builtins
import gc
import math
import types

ARMS=[('P-Align','P','paired'),('P-GroupAlign','P','group'),('G-Align','G','group')]
_MODULES=None


def tasks():
    c=contract();source=[r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]
    outer={r['id']:r for r in c['roles'] if r['id'] in c['pilot_role_ids']};out=[]
    for p in PROTOCOLS:
        for g in ['G0','G1','G2']:
            match=[r for r in source if r['id'].startswith(f'source/f0/{p}/{g}/')]
            require(len(match)==1,'IT1 source scope membership changed')
            out.extend([match[0],outer[f'main/f0/{p}/{g}/outer']])
    require(len(out)==24 and len({r['id'] for r in out})==24,'IT1 fixed24scope identities')
    return out


def register():
    preserved=dict(read(C1/'manifests/parent-stops-preserved.json')['files'])
    require(read(C1/'manifests/recovery-qualification.json')['qualified_endpoints']==72,
            'IT1 missing C1 qualification')
    for base in [LEGACY,RR1,C1]:
        for sub in ['manifests','stages','failures','report']:
            for p in (base/sub).glob('*.json'):
                if p.is_file():preserved[rel(p)]=sha(p)
        for name in ['progress.json','cost-ledger.json']:
            p=base/name;preserved[rel(p)]=sha(p)
    for p in [C1/'compatibility/complete.json',C1/'compatibility/endpoint-decisions.parquet',
              C1/'timings/cold-path.parquet',C1/'budget/recovery-estimate.json']:
        preserved[rel(p)]=sha(p)
    marker=verify_seal(C1/'compatibility/complete.json')
    require(marker['endpoint_count']==72 and marker['pending']==0,'IT1 C1 incomplete')
    preserved.update(marker['files'])
    for base in [ROOT/'docs/c-mean-task-alignment',ROOT/'docs/c-mean-task-alignment/rr1',
                 ROOT/'docs/c-mean-task-alignment/rr1/c1']:
        for p in base.glob('*.md'):preserved[rel(p)]=sha(p)
    write(OUT/'manifests/preserved.json',dict(passed=True,files=preserved,old_stops_preserved=True))
    # The inherited asset reader expects this explicit index proof name.
    write(OUT/'manifests/parent-stops-preserved.json',dict(passed=True,files=preserved))
    write(OUT/'manifests/execution-code.json',dict(files={rel(p):sha(p) for p in CODE.glob('*.py')}))
    write(OUT/'manifests/contract.json',dict(version='CMA1-RR1-IT1-v1',date='2026-10-21',
          approved_plan=rel(ITPLAN),plan_sha256=sha(ITPLAN),role_ids=[r['id'] for r in tasks()],
          user_authorization='IT0-IT4,15min counted cumulative80min/full8h/gate6.4h unchanged; no full restart',
          rounds=['AB','BA'],arm_order=[v[0] for v in ARMS],
          h_rule='max(0,new_AB-old_AB,new_BA-old_BA)',timing_cap=900,pilot_cap=4800,
          full_cap=28800,conservative_gate=23040,finalization_allowance_seconds=5,
          source_editing_not_runtime=True,model_loss_permissions_numeric_gates_unchanged=True,
          new_training_allowed=False,query_H_allowed=False,target_U_numeric_allowed=False,
          full_restart_allowed=False,old_C_paired_route_comparison_only=True))
    write(OUT/'manifests/pending.json',dict(scope_ids=[r['id'] for r in tasks()],completed_scopes=0))
    preserved_check()


def preserved_check():
    for name,h in read(OUT/'manifests/preserved.json')['files'].items():
        checked(ROOT/name,h,'IT1-preserved-parent')
    codecheck()
    for base in [LEGACY,RR1,C1,OUT]:
        require(not (base/'pilot/promotion.json').exists() and
                not (base/'manifests/all-models-seal.json').exists(), 'IT1 forbidden full seal/promotion')
        require(not (base/'outer/predictions/complete.json').exists() and
                not (base/'source/predictions/complete.json').exists(),'IT1 query/H predictor exists')


def comparison_package(r,name,purpose,columns=None,filters=None):
    require(name in {'C-paired','C-group-post'} and
            purpose in {'C-oof-target-P','C-oof-target-G'},'IT1 historical reader only C-post targets')
    require(columns is not None and not any(v.startswith('pre_') for v in columns),
            'IT1 historical comparison requested pre values')
    route='RR1-legacy-comparison-target' if name=='C-paired' else 'C-oof-target-G'
    return package(r,name,route,columns=columns,filters=filters)


def modules():
    global _MODULES
    if _MODULES is not None:return _MODULES
    from legacy import install
    import task_response as new
    import target_provider as provider
    import c_oof as current_clouds
    old_clouds=types.ModuleType('IT1_private_original_C_targets')
    install('c_oof.py',vars(old_clouds),names={'_accepted','target_frames'})
    old_clouds.directory=lambda r:LEGACY/'C-oof'/r['id']
    old_clouds.package=comparison_package
    original_import=builtins.__import__
    def private_import(name,*args,**kwargs):
        if name=='c_oof':return old_clouds
        return original_import(name,*args,**kwargs)
    old=types.ModuleType('IT1_private_original_response')
    old.__dict__['__builtins__']=dict(vars(builtins),__import__=private_import)
    install('task_response.py',vars(old))
    require(old._TEACHERS is not new._TEACHERS,'IT1 teacher dictionaries shared')
    _MODULES=(old,new,provider,current_clouds)
    return _MODULES


def engineering():
    configure();old,new,provider,clouds=modules()
    # Only pure routing spies, not another scientific test suite.
    require(comparison_package is not package,'IT1 missing historical capability wrapper')
    synthetic=dict(id='synthetic/it1',C_contents=['c'+str(i) for i in range(12)])
    req=provider.target_request(synthetic,target_mode='anonymous',consumer='alignment')
    calls=[]
    def spy(r,name,purpose,**kwargs):calls.append((name,purpose));return None
    provider._consume_request(synthetic,req,spy)
    require(calls==[('C-group-post','C-oof-target-G')],'IT1 anonymous route changed')
    rejected=0
    for name,cols in [('source-query-pre',['pre_W_up']),('C-paired',['pre_W_up'])]:
        try:comparison_package({},name,'C-oof-target-P',columns=cols,filters=[])
        except RuntimeError:rejected+=1
    require(rejected==2,'IT1 historical capabilities did not reject forbidden reads')
    # Real prepare already initializes this frozen adapter. A single synthetic
    # summary warms its kernels without consuming a real role or fitting.
    from kernel_adapter import adapter
    a=adapter();x=torch.zeros((1,1,12),device=device(),dtype=torch.float64)
    x[:]=2.;torch.cuda.synchronize();start=time.perf_counter();a.summarize_views(x)
    torch.cuda.synchronize();warm=time.perf_counter()-start
    def prohibited(*args,**kwargs):
        write(OUT/'failures/forbidden-scientific-call.json',dict(reason='IT1 fit/generation call attempted'))
        raise RuntimeError('IT1 fits, sampling and cloud generation are forbidden')
    a.fit_kernel=prohibited;a.generate=prohibited;a.center.fit=prohibited;a.center.fit_loco_batch=prohibited
    a.sampler.generate=prohibited
    import latent_cloud
    latent_cloud.make_visit=prohibited
    write(OUT/'engineering/interface-tests.json',dict(passed=True,synthetic_only=True,
          old_original_builder_private_import=True,teacher_dicts_independent=True,
          anonymous_route='C-group-post',negative_reads_rejected=rejected,
          warmup_seconds=warm,new_models=0,rounds=['AB','BA'],
          code_changes=['isolated timing/runtime/capability wrapper','metadata reporting'],
          numerical_goal_or_gate_changes=False,OS_cache_cleared=False))


def _prepare(r,cloud_module):
    started=time.perf_counter();clouds=cloud_module.prepare(r)
    require(set(clouds)=={'P','G'},'IT1 missing two sealed cloud sets')
    for kind,values in clouds.items():
        require(len(values)==4*len(r['C_contents']) and all(v['task_id']==r['id'] and
                v['kind']==kind and v['zero_replay']['passed'] and
                v['content_token'] in r['C_folds'][v['held_fold']]['held_tokens']
                for v in values),'IT1 sealed cloud provenance changed')
    for name in ['C-paired','C-group-post']:
        path=OLD/'packages'/r['id']/(name+'.parquet')
        meta=old_read(path.with_suffix('.package.json'),'IT1-production-prehash-metadata')
        checked(path,meta['sha256'],'IT1-production-prehash-target')
    # Contract/asset checks also happen in registration; record the common
    # validated teacher bytes state but still deserialize it in every sequence.
    teacher=PQ2/'models/outer'/r['id']/'Z167-POS-S.pt' if r['kind']=='outer' else OLD/'models/probe'/r['id']/'S.pt'
    info=old_read(teacher.with_suffix('.json'),'IT1-production-prehash-teacher-meta')
    checked(teacher,info['sha256'],'IT1-production-prehash-teacher')
    torch.cuda.synchronize()
    return clouds,dict(runtime._CACHE),dict(role_id=r['id'],kind=r['kind'],
        setup_seconds=time.perf_counter()-started,clouds_per_kind={k:len(v) for k,v in clouds.items()},
        target_payload_SHA_prevalidated=True,teacher_payload_SHA_prevalidated=True,
        teacher_model_deserialization_not_warmed=True,OS_cache_cleared=False,
        cache_state='production prepare-done verified dependencies; no target/teacher derived cache')


def _sequence(r,clouds,snapshot,version,round_name,order):
    old,new,provider,_=modules();mod=old if version=='old' else new
    runtime._CACHE.clear();runtime._CACHE.update(snapshot)
    old._TEACHERS.clear();new._TEACHERS.clear();provider.clear_cache();provider._CACHE_STATS.clear()
    require(not old._TEACHERS and not new._TEACHERS,'IT1 teacher state not reset')
    arms=[];responses=[]
    torch.cuda.synchronize();began=time.perf_counter()
    for arm,kind,mode in ARMS:
        guard();hit=(str(r['kind']),str(r['id'])) in mod._TEACHERS
        before=dict(provider._CACHE_STATS)
        torch.cuda.synchronize();start=time.perf_counter()
        response=mod.build(r,clouds[kind],kind,mode)
        torch.cuda.synchronize();seconds=time.perf_counter()-start
        # Capture counters only; defer certificate comparison to after the
        # sequence. Production fingerprint computation remains inside build.
        changed={key:count-before.get(key,0) for key,count in provider._CACHE_STATS.items()
                 if count-before.get(key,0)}
        cache_hit=(any(key[0]=='hit' for key in changed) if version=='new' else None)
        arms.append(dict(role_id=r['id'],kind=r['kind'],round=round_name,order=order,version=version,
             arm=arm,seconds=seconds,teacher_cache_hit=hit,target_cache_hit=cache_hit,
             target_cache_events=[dict(status=k[0],role_id=k[1],target_mode=k[2],consumer=k[3],count=v)
                                  for k,v in changed.items()],fingerprint_verified=False))
        responses.append(response)
    torch.cuda.synchronize();total=time.perf_counter()-began
    for (arm,_,_),row,response in zip(ARMS,arms,responses):
        cert=read(RR1/'compatibility'/r['id']/(arm+'.json'))
        expected=cert['old_fingerprint'] if version=='old' else cert['new_fingerprint']
        require(response['fingerprint']==expected,'IT1 existing response fingerprint not reproduced: '+r['id']+'/'+arm+'/'+version)
        require(assets().get(response['teacher']['path'])==response['teacher']['sha256'] and
                response['teacher']['role_id']==r['id'] and response['teacher']['kind']==r['kind'] and
                response['M']==8 and response['visits']==4*len(r['C_contents']), 'IT1 fixed response resource count')
        row.update(fingerprint_verified=True,fingerprint=response['fingerprint'],teacher_sha256=response['teacher']['sha256'],
                   target_source=('C-paired' if (version=='old' and arm!='G-Align') or arm=='P-Align' else 'C-group-post'),
                   comparison_only=version=='old',target_consumer='comparison-only' if version=='old' else 'alignment')
    require([v['teacher_cache_hit'] for v in arms]==[False,True,True],'IT1 teacher hit policy changed')
    if version=='new':
        require([v['target_cache_hit'] for v in arms]==[False,False,True], 'IT1 target cache hit policy changed')
        actual=[e for row in arms for e in row['target_cache_events']]
        require(all(v['consumer']=='alignment' and v['count']==1 for v in actual) and len(actual)==3,
                'IT1 target consumer/cache event mismatch')
    seq=dict(role_id=r['id'],kind=r['kind'],round=round_name,order=order,version=version,seconds=total,
             role_target=r.get('role_target',r['target']),query_deployment=r['target'],
             C_contents=len(r['C_contents']),C_visits=4*len(r['C_contents']),fingerprints_verified=True,
             target_teacher_derived_cache_start_empty=True,OS_cache_cleared=False)
    del responses;old._TEACHERS.clear();new._TEACHERS.clear();provider.clear_cache()
    return seq,arms


def measure():
    old,new,provider,cloud_module=modules();arm_rows=[];seq_rows=[];pair_rows=[];scope_rows=[];setups=[]
    for i,r in enumerate(tasks()):
        guard();progress('IT2_scope',role_id=r['id'],completed_scopes=i)
        clouds,snapshot,setup=_prepare(r,cloud_module);setups.append(setup)
        local=[]
        for round_name,order,versions in [('AB','old-new',['old','new']),('BA','new-old',['new','old'])]:
            records={}
            for version in versions:
                guard();seq,arms=_sequence(r,clouds,snapshot,version,round_name,order)
                seq_rows.append(seq);arm_rows+=arms;records[version]=seq['seconds']
                # Save completed sequences even if a later sequence must stop.
                save(pd.DataFrame(arm_rows),OUT/'timings/arms.parquet')
                save(pd.DataFrame(seq_rows),OUT/'timings/sequences.parquet')
            row=dict(role_id=r['id'],kind=r['kind'],round=round_name,order=order,
                     old_seconds=records['old'],new_seconds=records['new'],signed_delta=records['new']-records['old'])
            pair_rows.append(row);local.append(row)
            save(pd.DataFrame(pair_rows),OUT/'timings/pairs.parquet')
        ab,ba=local
        scope_rows.append(dict(role_id=r['id'],kind=r['kind'],role_target=r.get('role_target',r['target']),
             query_deployment=r['target'],old_AB=ab['old_seconds'],new_AB=ab['new_seconds'],delta_AB=ab['signed_delta'],
             old_BA=ba['old_seconds'],new_BA=ba['new_seconds'],delta_BA=ba['signed_delta'],
             h_seconds=max(0.,ab['signed_delta'],ba['signed_delta']),fingerprints_verified=True))
        save(pd.DataFrame(scope_rows),OUT/'timings/scope-summary.parquet')
        save(pd.DataFrame(setups),OUT/'timings/setup.parquet')
        write(OUT/'manifests/pending.json',dict(scope_ids=[v['id'] for v in tasks()[i+1:]],completed_scopes=i+1))
        del clouds,snapshot;provider.clear_cache();gc.collect();cost_checkpoint('IT2_scope_complete')
    require(len(scope_rows)==24 and len(pair_rows)==48 and len(seq_rows)==96 and len(arm_rows)==288,
            'IT1 full timing coverage missing')
    seal(OUT/'timings/complete.json',[OUT/'timings'/(v+'.parquet') for v in
         ['arms','sequences','pairs','scope-summary','setup']],scopes=24,pairs=48,sequences=96,builds=288,
         new_model_fits=0,query_H_reads=0,full_experiment_started=False)


def budget_inputs():
    verify_seal(OUT/'timings/complete.json')
    h=pd.read_parquet(OUT/'timings/scope-summary.parquet')
    base=pd.read_parquet(C1/'budget/per-scope-costs.parquet')
    require(len(h)==len(base)==24 and set(h.role_id)==set(base.role_id),'IT1 budget role coverage')
    d=base.merge(h[['role_id','h_seconds']],on='role_id',validate='one_to_one')
    d['total_seconds']=d.base_total_seconds+d.h_seconds
    save(d,OUT/'budget/role-costs.parquet')


def estimate():
    d=pd.read_parquet(OUT/'budget/role-costs.parquet');details=[];D=0.;diag_extra=0.
    for kind,remaining,total in [('source',108,120),('outer',48,60)]:
        group=d[d.kind==kind];require(len(group)==12,'IT1 estimate requires12scope each')
        maximum=float(group.total_seconds.max());hmax=float(group.h_seconds.max())
        contribution=1.5*remaining*maximum;D+=contribution;diag_extra+=total*hmax
        details.append(dict(kind=kind,pilot_scopes=12,remaining_scopes=remaining,
              maximum_seconds=maximum,median_seconds=float(group.total_seconds.median()),
              maximum_init_increment_seconds=hmax,remaining_seconds=contribution,
              diagnostic_increment_envelope_seconds=total*hmax))
    reserve=1800+.25*D;remaining=D+reserve;registered=elapsed()+remaining;envelope=registered+diag_extra
    request=math.ceil((envelope/3600/.8)*2)/2
    result=dict(version='CMA1-RR1-IT1-cost-v1',activity_seconds=elapsed(),timing_seconds=timing_elapsed(),
          pilot_seconds=pilot_elapsed(),D_seconds=D,reserve_seconds=reserve,diagnostic_extra_envelope_seconds=diag_extra,
          registered_total_seconds=registered,registered_total_hours=registered/3600,
          envelope_total_seconds=envelope,envelope_total_hours=envelope/3600,
          remaining_seconds=remaining,remaining_hours=remaining/3600,
          envelope_remaining_hours=(remaining+diag_extra)/3600,budget_minimum_planning_hours=envelope/3600/.8,
          budget_requested_hours=request,new_suggested_gate_hours=.8*request,
          suggested_additional_hours=request-elapsed()/3600,details=details,
          budget_revision_approved=False,target_init_inputs_complete=True,registered_estimate_inputs_complete=True,
          all_runtime_components_measured=False,full_restart_allowed=False,
          old_full_cap_hours=8,old_conservative_gate_hours=6.4,passed=False,
          gates=dict(IT1_activity_within15min=timing_elapsed()<900,cumulative_pilot_within80min=pilot_elapsed()<4800,
              cumulative_full_activity_within8h=elapsed()<28800,old_6p4_hour_estimate_passed=registered<=23040),
          h_rule='max(0,new_AB-old_AB,new_BA-old_BA)',
          formula='A_final+D+(1800+0.25D), D=162max_source(b+h)+72max_outer(b+h)',
          envelope_note='extra120max_source(h)+60max_outer(h), may overlap original reserve; not new acceptance gate',
          new_model_fits=0,query_reads=0,H_reads=0,target_U_numeric_reads=0)
    require(registered>23040,'IT1 contradicts frozen known cost lower bound')
    write(OUT/'budget/estimate.json',result)
