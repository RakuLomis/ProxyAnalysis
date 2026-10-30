"""Full source-only training schedule, numerical pilot reuse and global barrier."""
from common import *
import full_contract,readouts,source_assets,materials

def _registry(task):return OUT/'models'/task['id']/'registry.json'

def pilot_reuse():
    marker=OUT/'full/pilot-reuse-complete.json'
    if fs(marker).exists():return sealed(marker)
    cfg=full_contract.contract();tasks={s['id']:s for s in cfg['source_tasks']};rows=[];files=[]
    for tid in cfg['pilot_source_ids']:
        guard();task=tasks[tid];p=source_assets.prepare(task);bundle=materials.build(task,p)
        done=sealed(OUT/'models'/tid/'complete.json');require(done['endpoints']==28,'STV1 reuse original complete task')
        reg=_registry(task);entries=read(reg)['endpoints'];require(len(entries)==28,'STV1 pilot exact endpoint inventory')
        for e in entries:
            guard();d=bundle['datasets'][e['material']];seed=None if e['rule']=='L' else int(e['seed'])
            expected=readouts.signature(d,p,e['rule'],seed)
            require(e['fingerprint']==expected,'STV1 reused pilot exact original risk fingerprint')
            checked(ROOT/e['metadata_path'],e['metadata_sha256'],'STV1 pilot model metadata')
            meta=read(ROOT/e['metadata_path'])
            state=load_authenticated_tensor(ROOT/e['path'],e['sha256'],'STV1 original pilot endpoint numerical replay')
            for key in ['mu','scale']:
                if key in state:require(torch.equal(state[key],p[key]),'STV1 reused original source coordinate '+key)
                else:require(e['reused_old'] and e['rule']=='J' and meta['training_fingerprint']==readouts.old_J_signature(d,p,seed),
                    'STV1 legacy parameter-only state needs certified prepared coordinate and exact old risk')
            if seed is not None:
                if 'omega' in state:require(torch.equal(state['omega'],p['basis']['seedmaps'][str(seed)]['omega']),'STV1 reused frozen frequency')
                else:require(e['reused_old'] and e['rule']=='J' and meta['training_fingerprint']==readouts.old_J_signature(d,p,seed),
                    'STV1 legacy parameter-only state frequency authority')
            _,_,audit=readouts.audit_state(e['rule'],state,d,p,seed)
            diff=abs(float(audit['objective'])-float(e['optimizer']['objective']))
            require(diff<1e-10,'STV1 reused pilot original objective')
            rows.append(dict(source_task_id=tid,material=e['material'],rule=e['rule'],seed=0 if seed is None else seed,
                path=e['path'],sha256=e['sha256'],fingerprint=expected,original_gradient=audit['max_gradient'],objective_difference=diff,
                objective_replay_error=audit['objective_replay_error'],gradient_replay_error=audit['gradient_replay_error'],new_fit=False))
            files.extend([ROOT/e['path'],ROOT/e['metadata_path']]);del state
        files.extend([OUT/'models'/tid/'complete.json',reg])
        progress('STV1_full_pilot_reuse_task',source_task_id=tid,endpoints=len(rows));del bundle,p
    require(len(rows)==336,'STV1 all 336 original pilot endpoints replayed')
    path=OUT/'full/pilot-reuse-audits.parquet';save(pd.DataFrame(rows),path)
    seal(marker,[path,*files],source_tasks=12,endpoints=336,new_training=0,pilot_unchanged=True,
        max_gradient=max(r['original_gradient'] for r in rows),max_objective_difference=max(r['objective_difference'] for r in rows))
    return sealed(marker)

def counts():
    cfg=full_contract.contract();done=[];pending=[];moments=[]
    for s in cfg['source_tasks']:
        p=OUT/'models'/s['id']/'complete.json'
        (done if fs(p).exists() else pending).append(s['id'])
        if fs(OUT/'training-moments'/s['id']/'complete.json').exists():moments.append(s['id'])
    return dict(completed_tasks=len(done),remaining_tasks=len(pending),completed_task_ids=done,remaining_task_ids=pending,training_moment_tasks=len(moments))

def forecast():
    cfg=full_contract.contract();c=counts();pilot=read(OUT/'pilot/summary.json')
    observed=[r['total_seconds'] for r in pilot['task_timing']]
    path=OUT/'full/task-timing.json'
    if fs(path).exists():observed += [r['scope_seconds'] for r in read(path).get('rows',[])]
    per_scope=max(observed);remain=c['remaining_tasks']
    # Remaining moment-only work on already fitted roles and inference/statistics
    # have an explicit allowance; no favorable throughput discount is used.
    moment_allowance=5.*(120-c['training_moment_tasks'])
    rest=per_scope*remain+moment_allowance+1200.
    total=activity()+1.25*rest
    row=dict(passed=True,activity_seconds=activity(),conservative_total_seconds=total,within_gate=total<=23040.,
        hard_seconds=28800.,gate_seconds=23040.,max_observed_scope_seconds=per_scope,
        remaining_training_moment_allowance_seconds=moment_allowance,inference_statistics_report_allowance_seconds=1200.,counts=c)
    path=OUT/'full/forecasts'/('forecast-'+str(time.time_ns())+'.json');write(path,row);write(OUT/'full/forecast-latest.json',dict(row,snapshot=rel(path),snapshot_sha256=sha(path)))
    return row

def run(clock):
    import full_evaluate
    cfg=full_contract.contract();timings=[]
    for index,task in enumerate(cfg['source_tasks'],1):
        guard()
        if index==1 or index%10==1:
            f=forecast();require(f['within_gate'],'STV1 conservative full forecast exceeds authorized 6.4-hour gate')
        with clock.phase('Full_P3_source_task',source_task_id=task['id'],index=index,total=120):
            tick=time.perf_counter();start=time.perf_counter();p=source_assets.prepare(task);asset_s=time.perf_counter()-start
            start=time.perf_counter();bundle=materials.build(task,p);material_s=time.perf_counter()-start
            existed=fs(OUT/'models'/task['id']/'complete.json').exists()
            start=time.perf_counter();done=readouts.run_task(task,p,bundle['datasets'],
                old_reuse=cfg['source_entries'][task['id']]['reuse_candidates'],concurrency=4);fit_s=time.perf_counter()-start
            start=time.perf_counter();full_evaluate.prepare_training_moments(task,p,bundle);moment_s=time.perf_counter()-start
            row=dict(source_task_id=task['id'],index=index,models=done['endpoints'],previously_complete=existed,
                scientific_new_fit_history=done['new_fits'],scientific_reused_old_history=done['reused_old'],
                new_fits_this_full_stage=0 if existed else done['new_fits'],
                source_asset_seconds=asset_s,material_seconds=material_s,fit_seconds=fit_s,training_moment_seconds=moment_s,
                scope_seconds=time.perf_counter()-tick)
            timings.append(row);write(OUT/'full/task-timing.json',dict(passed=False,completed=index,rows=timings))
            progress('STV1_full_source_task_complete',index=index,total=120,source_task_id=task['id'],
                new_fits_this_full_stage=row['new_fits_this_full_stage'],model_endpoints=28)
            del bundle,p
    write(OUT/'full/task-timing.json',dict(passed=True,completed=120,rows=timings))

def models_barrier(manifest=None):
    marker=OUT/'full/models-complete.json'
    if fs(marker).exists():return sealed(marker)
    cfg=full_contract.contract();entries=[];files=[full_contract.PATH,full_contract.SEAL,OUT/'full/pilot-reuse-complete.json'];moments=[]
    for task in cfg['source_tasks']:
        guard();tid=task['id'];cp=OUT/'models'/tid/'complete.json';done=sealed(cp)
        require(done['source_task_id']==tid and done['endpoints']==28,'STV1 full exact scope model closure')
        reg=_registry(task);rows=read(reg)['endpoints'];require(len(rows)==28,'STV1 full scope registry')
        expected={(m,r,s) for m in MATERIALS for r in ['L','J','F'] for s in ([0] if r=='L' else SEEDS)}
        actual={(e['material'],e['rule'],0 if e['seed'] is None else int(e['seed'])) for e in rows}
        require(actual==expected and all(e['accepted'] for e in rows),'STV1 full complete fixed endpoint grid')
        for e in rows:
            require(e['source_task_id']==tid,'STV1 endpoint task identity')
            for k,h in [('path','sha256'),('metadata_path','metadata_sha256')]:
                p=ROOT/e[k];checked(p,e[h],'STV1 global accepted endpoint');files.append(p)
            if e.get('reuse_certificate'):files.append(ROOT/e['reuse_certificate'])
            entries.append(e)
        mp=OUT/'training-moments'/tid/'complete.json';mm=sealed(mp)
        require(mm.get('passed') is True,'STV1 all training moments complete before query')
        moments.append(rel(mp));files.extend([cp,reg,OUT/'materials'/tid/'complete.json',mp,*[ROOT/p for p in mm['files']]])
    require(len(entries)==3360 and len({e['path'] for e in entries})==3360,'STV1 unique physical 3360 endpoint inventory')
    seal(marker,files,models=3360,source_tasks=120,source_task_ids=cfg['source_task_ids'],endpoint_registry=entries,
        training_moment_markers=moments,all_models_and_formulas_sealed_before_query=True,
        new_scientific_fits_total=sum(bool(e['new_fit']) for e in entries),reused_old_total=sum(bool(e['reused_old']) for e in entries),
        pilot_endpoints_reused=336,contract_sha256=sha(full_contract.PATH),
        base_contract_source_manifest=cfg['source_manifest'],base_contract_source_sha256=cfg['source_manifest_sha256'],
        source_manifest=rel(manifest) if manifest is not None else cfg['source_manifest'],
        source_sha256=sha(manifest) if manifest is not None else cfg['source_manifest_sha256'],
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,source_query_post_read=False)
    return sealed(marker)
