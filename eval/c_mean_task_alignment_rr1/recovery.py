"""RR1 inventory, explicit per-arm compatibility and bounded cold replay."""
from common import *
import common as runtime
import gc


def tasks():
    c=contract()
    return [r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]+[
        r for r in c['roles'] if r['id'] in c['pilot_role_ids']]


def register():
    require(not (LEGACY/'pilot/promotion.json').exists() and
            read(LEGACY/'progress.json')['stage']=='P2_pilot_budget_stopped',
            'RR1 parent is not the preserved pilot stop')
    require(len(tasks())==24,'RR1 fixed pilot scopes')
    important=['progress.json','cost-ledger.json','pilot/budget.json','manifests/contract.json',
               'manifests/seal.json','manifests/execution-code.json',
               'failures/P2_pilot_budget-1792499363242229000.json',
               'report/complete.json']
    stop={rel(LEGACY/name):sha(LEGACY/name) for name in important}
    oldreport=ROOT/read(LEGACY/'report/complete.json')['report']
    stop[rel(oldreport)]=sha(oldreport)
    files={};inv=[]
    def add(p,h=None):
        p=Path(p);key=rel(p);h=sha(p) if h is None else h
        require(key not in files or files[key]==h,'RR1 inventory hash conflict')
        files[key]=h
    for r in tasks():
        guard()
        for marker in [LEGACY/'C-oof'/r['id']/'complete.json',
                       LEGACY/'models'/r['kind']/r['id']/'complete.json']:
            m=read(marker);require(m['passed'],'RR1 unaccepted legacy task')
            add(marker)
            for p,h in m['files'].items():add(ROOT/p,h)
        for arm in NEW_ARMS:
            base=LEGACY/'alignment'/r['id']/arm
            meta=read(base.with_suffix('.json'))
            add(base.with_suffix('.json'));add(base.with_suffix('.pt'),meta['sha256'])
            add(base.with_suffix('.trace.parquet'),meta['trace_sha256'])
            v=LEGACY/'training-views'/r['kind']/r['id']/(arm+'.parquet')
            add(v.with_suffix('.json'));add(v,read(v.with_suffix('.json'))['sha256'])
        t=LEGACY/'timings'/r['kind']/r['id']/'training.json';add(t)
        inv.append(dict(role_id=r['id'],kind=r['kind'],endpoints=3,
                        C_contents=len(r['C_contents']),C_folds=r['C_folds']))
    # Hash every inherited file, including complete C pools and centers, once.
    for i,(name,h) in enumerate(files.items()):
        if i%50==0:guard()
        checked(ROOT/name,h,'RR1-R0-inventory-SHA')
    write(OUT/'manifests/legacy-assets.json',dict(files=files,legacy=rel(LEGACY)))
    runtime.assets().update(files)
    write(OUT/'manifests/legacy-stop-preserved.json',dict(passed=True,files=stop,
          stage='P2_pilot_budget_stopped',previous_results_unchanged=True))
    write(OUT/'manifests/inventory.json',dict(passed=True,tasks=inv,scopes=24,
          endpoints=72,legacy_files=len(files),new_scientific_fits=0))
    write(OUT/'manifests/inherited-budget.json',dict(legacy=read(LEGACY/'cost-ledger.json'),
          repair_cap=1200,pilot_cap=3600,full_cap=28800,conservative_gate=23040))
    write(OUT/'manifests/recovery-contract.json',dict(version='CMA1-RR1-v1',
          authorization='User approved R0-R4, repair20min included in original cumulative budget; no full restart',
          legacy_contract_sha256=sha(LEGACY/'manifests/contract.json'),plan_sha256=sha(RRPLAN),
          preserved=stop,registered_scope_ids=[r['id'] for r in tasks()],
          science_unchanged=True,query_payloads_allowed=False,H_payloads_allowed=False,
          target_U_numeric_allowed=False,full_restart_allowed=False))
    write(OUT/'manifests/execution-code.json',dict(files={rel(p):sha(p) for p in CODE.glob('*.py')},
          recovery_contract_sha256=sha(OUT/'manifests/recovery-contract.json')))
    write(OUT/'manifests/resume-todo.json',dict(scopes=[dict(role_id=r['id'],
          status='compatibility_pending' if r in tasks() else 'not_run')
          for r in contract()['source_tasks']+contract()['roles']],full_restart_allowed=False))


def engineering():
    from target_provider import capability_negative_tests
    from legacy import install
    import types
    out=capability_negative_tests()
    write(OUT/'engineering/target-route-tests.json',out)
    a=types.ModuleType('rr1_synthetic_alignment');install('tests_alignment.py',vars(a))
    algebra=a.run_tests();write(OUT/'engineering/algebra-tests.json',algebra)
    k=types.ModuleType('rr1_synthetic_kernel');install('tests_kernel.py',vars(k))
    kernels=k.run(OUT/'engineering/synthetic-kernels')
    write(OUT/'engineering/kernel-tests.json',kernels)
    from materials_tests import run as material_tests
    write(OUT/'engineering/material-synthetic-tests.json',material_tests())
    # Capabilities reject before opening any payload.
    r=dict(tasks()[0]);r['C_contents']=list(r['U_contents'])
    errors=[]
    for name,fn in [
        ('altered_role',lambda:package(r,'C-post','train',columns=['content_id'])),
        ('query_payload',lambda:_deny_path(OLD/'packages'/tasks()[0]['id']/'source-query-pre.parquet')),
        ('H_payload',lambda:_deny_path(OLD/'packages'/tasks()[-1]['id']/'H-post.parquet'))]:
        try:fn()
        except RuntimeError:errors.append(name)
    require(len(errors)==3,'RR1 negative permission test failed')
    write(OUT/'engineering/negative-capability-tests.json',dict(passed=True,rejected=errors,
          real_forbidden_payload_reads=0))
    write(OUT/'engineering/version-diff.json',dict(passed=True,
          changes=['explicit target capabilities','versioned references','batched final material summary','inherited budget'],
          model_loss_numeric_threshold_changes=False,legacy_sources_unchanged=True,
          paired_candidate_batch_was_already_enabled=True))
    seal(OUT/'engineering/complete.json',[OUT/'engineering'/p for p in [
          'target-route-tests.json','algebra-tests.json','kernel-tests.json','material-synthetic-tests.json',
          'negative-capability-tests.json','version-diff.json']],passed_science_unchanged=True)


def _deny_path(path):
    # The authorization function is the same one used by real readers.
    runtime._authorize_old(path,'RR1-forbidden-negative-test')


def _frame(role,arm):
    p=LEGACY/'alignment'/role['id']/(arm+'.trace.parquet')
    return old_frame(p,'RR1-legacy-trace')


def _legacy_delta(r,arm):
    p=LEGACY/'alignment'/r['id']/(arm+'.pt')
    m=old_read(p.with_suffix('.json'),'RR1-legacy-alignment-metadata')
    require(m['accepted'],'RR1 unaccepted old alignment')
    value=artifact(p)
    require(value['fingerprint']==m['fingerprint'],'RR1 old delta fingerprint mismatch')
    return value['delta'],m,p


def _replay_trace(response,trace,old_info,delta):
    import task_response as tr
    from align import coordinate_search,_key
    records=[];within_gate=True
    for left in [0]+list(range(1,len(trace),2)):
        guard();part=trace.iloc[left:left+(1 if left==0 else 2)]
        d=tensor(part[['delta_'+str(j).zfill(2) for j in range(12)]].to_numpy(float))
        got=tr.objective_many(response,d)
        for (_,row),new in zip(part.iterrows(),got):
            require(bool(row['valid'])==new.get('valid',True),'RR1 candidate feasibility changed')
            if new.get('valid',True):
                err=abs(new['objective']-float(row['objective']))
                within_gate=within_gate and err<=1e-10*(1+abs(float(row['objective'])))
            entry=dict(new);entry.update({k:row[k] for k in trace if k.startswith('delta_')})
            records.append(entry)
    lookup={_key([row['delta_'+str(j).zfill(2)] for j in range(12)]):row for row in records}
    if not within_gate:return False,records
    def evaluate(d):
        key=_key(d)
        require(key in lookup,'RR1 new path left legacy evaluated candidates')
        return dict(lookup[key])
    try:
        state=coordinate_search(evaluate)
    except RuntimeError as exc:
        if 'new path left legacy' in str(exc):return False,records
        raise
    keys=['cursor','stage','coordinate','step','accepted','accepted_direction','evaluations']
    same=all(all(a[k]==b[k] for k in keys) for a,b in zip(state['decisions'],old_info['decisions']))
    same=same and torch.equal(tensor(state['current']),delta)
    return same,records


def compatible_role(r):
    import c_oof,task_response as tr
    from target_provider import load_targets,historical_paired_post,anonymous_bag_fingerprints,clear_cache
    clouds=c_oof.prepare(r);teacher=tr.teacher(r)
    paired=load_targets(r,target_mode='paired')
    historic=historical_paired_post(r)
    anonymous=load_targets(r,target_mode='anonymous')
    bags_same=anonymous_bag_fingerprints(historic)==anonymous_bag_fingerprints(anonymous)
    require(bags_same,'RR1 paired/group C post bags are not the same complete numeric multisets')
    rows=[];objectives=[]
    for arm,kernel,mode in [('P-Align','P','paired'),('P-GroupAlign','P','anonymous'),('G-Align','G','anonymous')]:
        guard();delta,info,path=_legacy_delta(r,arm)
        old_frame0=historic if kernel=='P' else anonymous
        previous=tr.build_response_from_frame(r,clouds[kernel],kernel,mode,old_frame0,
                    teacher_info=teacher,legacy_fingerprint=True)
        require(previous['fingerprint']==info['fingerprint'],'RR1 old response not independently reproduced')
        new_frame=paired if mode=='paired' else anonymous
        response=tr.build_response_from_frame(r,clouds[kernel],kernel,mode,new_frame,teacher_info=teacher)
        equal=all(torch.equal(previous[k],response[k]) for k in ['targets','raw_targets','weights'])
        equal=equal and previous['group_constant']==response['group_constant']
        status='reused_exact';replay_path=None;newdelta=delta
        if not equal:
            same,records=_replay_trace(response,_frame(r,arm),info,delta)
            replay_path=OUT/'compatibility'/r['id']/(arm+'.trace.parquet')
            save(pd.DataFrame(records),replay_path)
            if same:status='replay_verified'
            else:
                from align import _fit
                newdelta=_fit(r,arm,response);status='recomputed'
        terminal=tr.objective(response,newdelta)
        reference=tr.independent_replay(response,newdelta)
        err=max(abs(terminal['objective']-reference['objective']),
                abs(response['group_constant']-reference['group_constant']))
        require(err<=1e-10*(1+abs(terminal['objective'])),'RR1 endpoint independent objective replay')
        cert=OUT/'compatibility'/r['id']/(arm+'.json')
        data=dict(passed=True,role_id=r['id'],kind=r['kind'],arm=arm,status=status,
             kernel_relation=kernel,target_mode=mode,target_source=response['target_provenance']['source_package'],
             target_provenance=response['target_provenance'],new_fingerprint=response['rr1_fingerprint'],
             old_fingerprint=info['fingerprint'],legacy_delta_path=rel(path),legacy_delta_sha256=info['sha256'],
             target_tensors_exact=equal,anonymous_post_bag_exact=bags_same,
             delta_exact=torch.equal(newdelta,delta),delta=newdelta.detach().cpu().tolist(),
             trace_replay=rel(replay_path) if replay_path else None,
             objective=terminal['objective'],objective_replay_error=err,
             lr_material_check_pending=True,raw_ridge_refits=0)
        write(cert,data);rows.append(dict(role_id=r['id'],kind=r['kind'],arm=arm,status=status,
             legacy_delta_sha256=info['sha256'],new_fingerprint=data['new_fingerprint'],
             target_mode=mode,target_source=data['target_source'],certificate=rel(cert)))
        objectives.append(dict(role_id=r['id'],arm=arm,target_tensors_exact=equal,
                              objective=terminal['objective'],replay_error=err,status=status))
    write(OUT/'compatibility'/r['id']/'targets-complete.json',dict(passed=True,
          role_id=r['id'],arms=3,bags_equal=bags_same))
    del clouds,previous,response;clear_cache();gc.collect()
    return rows,objectives


def compatibility():
    rows=[];objective=[]
    for r in tasks():
        progress('R2_role',role_id=r['id']);a,b=compatible_role(r);rows+=a;objective+=b
        save(pd.DataFrame(rows),OUT/'compatibility/endpoint-decisions.parquet')
        save(pd.DataFrame(objective),OUT/'compatibility/objectives.parquet')
    write(OUT/'compatibility/targets-complete.json',dict(passed=True,endpoint_count=72,
          pending=0,LR_material_checks_pending=72))


def material_replay():
    import materials
    from linear import audit_replay,model_path,fit_linear,save_endpoint
    records=[];endpoint=pd.read_parquet(OUT/'compatibility/endpoint-decisions.parquet')
    for r in tasks():
        guard();progress('R3_role',role_id=r['id']);materials.clear_readonly_cache()
        certs={a:read(OUT/'compatibility'/r['id']/(a+'.json')) for a in NEW_ARMS}
        deltas={a:tensor(certs[a]['delta']) for a in NEW_ARMS}
        torch.cuda.synchronize();started=time.perf_counter()
        slots=materials.build(r,deltas)
        expect=[a for a in NEW_ARMS if certs[a]['delta_exact']]
        comparison=materials.compare_to_legacy(r,slots)
        require(all(row['exact_materials'] for row in comparison['arms'] if row['arm'] in expect),
                'RR1 a supposedly reusable material is not bit-exact')
        fitted=0
        for arm,slot in slots.items():
            cert=certs[arm]
            old=LEGACY/'models'/r['kind']/r['id']/(arm+'.pt')
            oldmeta=old_read(old.with_suffix('.json'),'RR1-LR-metadata')
            if cert['delta_exact']:
                require(oldmeta['training_fingerprint']==materials.training_fingerprint(slot),
                        'RR1 exact delta training risk changed')
                model=artifact(old);value,_,audit=audit_replay(model,slot)
                require(abs(float(value)-oldmeta['optimizer']['objective'])<=1e-10,
                        'RR1 reused LR original objective changed')
                modelref=dict(path=rel(old),sha256=oldmeta['sha256'],alias=True)
            else:
                model,audit=fit_linear(slot,slot['t'],dict(role_id=r['id'],arm=arm))
                save_endpoint(r,arm,slot,model,audit,alias=False)
                fitted+=1;new=model_path(r,arm)
                modelref=dict(path=rel(new),sha256=sha(new),alias=False)
            cert.update(lr_material_check_pending=False,training_fingerprint=materials.training_fingerprint(slot),
                        model_reference=modelref,original_risk_audit=audit)
            write(OUT/'compatibility'/r['id']/(arm+'.json'),cert)
            ix=(endpoint.role_id==r['id'])&(endpoint.arm==arm)
            endpoint.loc[ix,'legacy_model_sha256']=oldmeta['sha256']
            endpoint.loc[ix,'training_fingerprint']=cert['training_fingerprint']
            endpoint.loc[ix,'material_verified']=True
        # Preserve the reference audits from the original pipeline as well.
        from linear import frozen_model
        base=materials.base_materials(r)
        for arm in (['R','P','G'] if r['kind']=='source' else BASE_ARMS):
            frozen_model(r,arm,base[arm])
        torch.cuda.synchronize();seconds=time.perf_counter()-started
        item=materials.build_timing(r)
        item.update(role_id=r['id'],kind=r['kind'],material_seconds=seconds,
             extra_overhead_seconds=0.,overhead_definition='included in timed material/compare/risk section',
             bit_exact=True,passed=True,physical_LR_fits=fitted,
             expected_exact_arms=expect,recomputed_arms=[a for a in NEW_ARMS if a not in expect],
             timing_kind='new-derived-cache-miss; OS cache not cleared')
        records.append(item)
        save(pd.DataFrame(records),OUT/'timings/cold-path.parquet')
        save(endpoint,OUT/'compatibility/endpoint-decisions.parquet')
        paths=[OUT/'compatibility'/r['id']/(a+'.json') for a in NEW_ARMS]
        seal(OUT/'models'/r['kind']/r['id']/'complete.json',paths,role_id=r['id'],endpoints=3,
             full_experiment=False)
        del slots,base;materials.clear_readonly_cache();gc.collect();cost_checkpoint('R3-role')
    require(len(records)==24 and endpoint.material_verified.fillna(False).all(),'RR1 incomplete material replay')
    write(OUT/'engineering/material-batch-replay.json',dict(passed=True,scopes=24,
          all_reused_materials_exact=True,zero_replay_retained=True,new_LR_fits=sum(r['physical_LR_fits'] for r in records)))
    seal(OUT/'compatibility/complete.json',[OUT/'compatibility/endpoint-decisions.parquet']+
         [OUT/'compatibility'/r['id']/(a+'.json') for r in tasks() for a in NEW_ARMS],
         endpoint_count=72,pending=0)


def check_legacy_preserved():
    m=read(OUT/'manifests/legacy-stop-preserved.json')
    for p,h in m['files'].items():require(sha(ROOT/p)==h,'RR1 original stop or report changed')
    codecheck()
    require(not (LEGACY/'pilot/promotion.json').exists() and
            not (LEGACY/'manifests/all-models-seal.json').exists(), 'RR1 original runtime was restarted')
