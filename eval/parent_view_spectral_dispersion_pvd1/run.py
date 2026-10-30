"""Execute the predeclared PVD1 frozen diagnostic, never generation or fitting."""
from __future__ import annotations

import os
import sys
import time

ORIGIN = float(os.environ.get('PVD1_ACTIVITY_ORIGIN', time.perf_counter()))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')

from common import *


def freeze_and_launch():
    files = {p.name: sha(p) for p in sorted(CODE.glob('*.py'))}
    signature = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    directory = OUT / 'source-snapshots' / signature[:16]
    for name, digest in files.items():
        destination = directory / name
        if fs(destination).exists():
            require(sha(destination) == digest, 'PVD1 existing source snapshot differs')
        else:
            atomic_bytes(destination, fs(CODE / name).read_bytes())
    manifest = OUT / 'source-manifests' / (signature + '.json')
    if not fs(manifest).exists():
        write(manifest, dict(passed=True, signature=signature, files=files,
                             source_directory=rel(CODE), snapshot_directory=rel(directory),
                             plan=rel(PLAN), plan_sha256=sha(PLAN)))
    env = dict(os.environ, PVD1_ACTIVITY_ORIGIN=str(ORIGIN), PVD1_WORKSPACE_ROOT=str(ROOT),
               PVD1_SOURCE_MANIFEST=str(manifest), PVD1_SOURCE_MANIFEST_SHA256=sha(manifest))
    result = subprocess.run([sys.executable, str(directory / 'run.py'), '--frozen'], env=env,
                            cwd=str(ROOT))
    return result.returncode


def runtime_synthetic():
    directory = OUT / 'engineering/runtime-synthetic' / uuid.uuid4().hex
    result_path = directory / 'child.json'
    code = ('import json,os,sys;from pathlib import Path;'
            'p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True);'
            't=p.with_suffix(".tmp");t.write_text(json.dumps({"started":True,"complete":True}),encoding="utf-8");'
            'os.replace(t,p)')
    result = subprocess.run([sys.executable, '-c', code, str(result_path)],
                            capture_output=True, text=True, timeout=10)
    require(result.returncode == 0 and read(result_path) == dict(started=True, complete=True),
            'PVD1 synthetic startup/exit/readback')
    fake_time = [0.]
    c = Clock(0., directory / 'clock', now=lambda: fake_time[0])
    c.checkpoint('started')
    fake_time[0] = 541.
    rejected = False
    try:
        c.guard()
    except BudgetStop:
        rejected = True
    require(rejected, 'PVD1 synthetic reserve stop')
    final = c.finish('stopped_budget_synthetic')
    require(read(c.ledger)['activity_seconds'] == 541. and final['status'] == 'stopped_budget_synthetic',
            'PVD1 synthetic accounting close/readback')
    receipt = directory / 'receipt.json'
    seal(receipt, [result_path], passed=True, synthetic=True)
    require(sealed(receipt)['passed'], 'PVD1 synthetic sealed readback')
    return dict(passed=True, subprocess_returncode=0, budget_safety_stop=True,
                exact_accounting_readback=True, sealed_readback=True,
                production_reads=0, new_fits=0, new_generations=0)


def execute(clock):
    # Keep the tested Arrow/pandas-before-Torch ordering.
    import numpy as np
    import pandas as pd
    import pyarrow
    import pyarrow.parquet
    import torch
    import decomposition
    import frozen_inputs
    import tests_synthetic
    import report

    torch.set_num_threads(1)
    require(torch.cuda.is_available(), 'PVD1 requires CUDA for production diagnostic')
    torch.use_deterministic_algorithms(True)
    torch.set_grad_enabled(False)
    torch.cuda.reset_peak_memory_stats()
    monitor = Monitor()
    log = AccessLog()
    monitor.start()
    status = 'stopped'
    completed = []
    error = None
    gpu = None
    try:
        with clock.phase('P0_contract_inventory'):
            manifest_path = Path(os.environ['PVD1_SOURCE_MANIFEST'])
            require(sha(manifest_path) == os.environ['PVD1_SOURCE_MANIFEST_SHA256'],
                    'PVD1 launch-to-frozen-source handoff')
            manifest = read(manifest_path)
            require(manifest['files'] == {p.name: sha(p) for p in sorted(CODE.glob('*.py'))},
                    'PVD1 executing frozen source exact membership')
            cfg = frozen_inputs.build_inventory(ROOT, event_callback=log, guard_callback=clock.guard)
            cfg.update(experiment='PVD1', model_fits=0, new_generations=0,
                       source_manifest=rel(manifest_path), source_manifest_sha256=sha(manifest_path),
                       plan=rel(PLAN), plan_sha256=sha(PLAN),
                       policy=dict(pilot_seconds=PILOT_LIMIT, full_seconds=FULL_LIMIT,
                                   conservative_gate_seconds=ESTIMATE_GATE, reserve_seconds=RESERVE,
                                   matrix_tolerance=1e-10, unit_phi_tolerance=1e-12,
                                   ratio_threshold=1e-12, no_query=True, no_H=True, no_target_U=True))
            cp = OUT / 'contract.json'
            if fs(cp).exists():
                require(read(cp) == canonical(cfg), 'PVD1 cannot mix changed contract on recovery')
            else:
                write(cp, cfg)
                write(OUT / 'permissions.json', dict(numerical_allowlist=cfg['numerical_allowlist'],
                      forbidden=['actual-H', 'source-query-pre/post/labels', 'target-U-training'],
                      no_generation=True, no_training=True))
                pd.DataFrame(cfg['inventory']).to_parquet(fs(OUT / 'input-inventory.parquet'), index=False)
                seal(OUT / 'contract-seal.json', [cp, OUT / 'permissions.json',
                     OUT / 'input-inventory.parquet', manifest_path], passed=True)
            reader = frozen_inputs.Reader(ROOT, cfg, event_callback=log, guard_callback=clock.guard)
            progress('P0_complete', tasks=len(cfg['tasks']), pilot_tasks=len(cfg['pilot_source_ids']))
            log.flush()
        with clock.phase('P1_synthetic_engineering'):
            a = tests_synthetic.run(cuda=True)
            write(OUT / 'engineering/synthetic.json', a)
            b = frozen_inputs.permission_synthetic()
            write(OUT / 'engineering/permissions.json', b)
            write(OUT / 'engineering/runtime-closeout.json', runtime_synthetic())
            write(OUT / 'engineering/environment.json', dict(
                python=sys.executable, torch=torch.__version__, pandas=pd.__version__,
                pyarrow=pyarrow.__version__, numpy=np.__version__, device=torch.cuda.get_device_name(),
                dtype='CUDA float64', optimizers_created=0, new_generations=0))
            progress('P1_complete', synthetic_cases=a['cases'])

        taskmap = {t['id']: t for t in cfg['tasks']}
        identity_fields = ('parent_role_id', 'role_target', 'query_deployment', 'group', 'outer', 'inner_index')

        def save_frame(frame, path):
            path = fs(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
            frame.to_parquet(temp, index=False)
            replace(temp, path)

        def run_task(taskid):
            clock.guard()
            directory = OUT / 'tasks' / taskid
            marker = directory / 'complete.json'
            if fs(marker).exists():
                done = sealed(marker)
                require(done['contract_sha256'] == sha(OUT / 'contract.json') and done['passed'],
                        'PVD1 cached task contract compatibility')
                return dict(done, reused=True)
            started = time.perf_counter()
            timing = {}
            task = taskmap[taskid]
            t = time.perf_counter()
            bundle = reader.load_bundle(taskid)
            fm = reader.read_feature_moments(taskid)
            sm = reader.read_score_moments(taskid)
            timing['authenticated_input_seconds'] = time.perf_counter()-t
            cells, parents, scores, deployments, saved = [], [], [], [], {}
            x_total = bundle['datasets']
            for material in cfg['materials']:
                clock.guard()
                data = x_total[material]
                members = pd.DataFrame(data['members'])
                generated = members[members.slot_type.eq('generated-source-U')].sort_values('row_index')
                indices = generated.row_index.to_numpy(np.int64)
                index_t = torch.as_tensor(indices, device='cuda', dtype=torch.long)
                x = data['x'][index_t]
                omega = torch.stack([bundle['basis']['seedmaps'][str(seed)]['omega'] for seed in cfg['seeds']])
                torch.cuda.synchronize()
                t = time.perf_counter()
                angles = torch.einsum('nd,sfd->snf', x, omega)
                features = torch.cat([angles.cos(), angles.sin()], dim=2) / np.sqrt(32.)
                torch.cuda.synchronize()
                timing['CUDA_feature_seconds'] = timing.get('CUDA_feature_seconds',0.) + time.perf_counter()-t
                require(features.shape == (3,384,64) and bool(torch.isfinite(features).all()),
                        'PVD1 exact frozen spectral shape')
                t = time.perf_counter()
                states = {(rule,int(seed)): reader.load_model(taskid, material, rule, int(seed))
                          for rule in ('J','F') for seed in cfg['seeds']}
                timing['model_load_seconds'] = timing.get('model_load_seconds',0.) + time.perf_counter()-t
                for sidx, seed in enumerate(cfg['seeds']):
                    for label in task['missing']:
                        clock.guard()
                        t = time.perf_counter()
                        subset = generated[generated.class_id.eq(int(label))]
                        # Explicit row-index mapping, not parent-ID view substitution.
                        lookup = {int(row): pos for pos,row in enumerate(indices)}
                        local = np.asarray([lookup[int(row)] for row in subset.row_index], dtype=np.int64)
                        take = torch.as_tensor(local, device='cuda', dtype=torch.long)
                        original = torch.as_tensor(subset.row_index.to_numpy(np.int64), device='cuda', dtype=torch.long)
                        phi, mass = features[sidx,take], data['mass'][original]
                        require(len(subset)==192 and subset.parent_token.nunique()==24,
                                'PVD1 production business support')
                        result = decomposition.decompose(phi, mass, subset.parent_token.tolist(),
                                     subset.source_deployment.tolist(), subset.content_id.tolist())
                        identity = dict(source_task_id=taskid, **{k:task[k] for k in identity_fields},
                                        material=material, seed=int(seed), class_id=int(label), label_id=cfg['labels'][int(label)])
                        old = fm[(fm.material==material)&(fm.seed==int(seed))&(fm.class_id==int(label))]
                        require(len(old)==1 and old.iloc[0]['scope']=='U', 'PVD1 unique old total moment identity')
                        oldcov = np.asarray(old.iloc[0]['covariance_phi'],dtype=float).reshape(64,64)
                        newcov = result['matrices']['total'].cpu().numpy()
                        oldmean = np.asarray(old.iloc[0]['mean_phi'],dtype=float)
                        total_error = float(np.max(np.abs(newcov-oldcov)))
                        mean_error = float(np.max(np.abs(result['mean'].cpu().numpy()-oldmean)))
                        require(max(total_error,mean_error)<=1e-10*max(1.,float(np.max(np.abs(oldcov)))),
                                'PVD1 sealed old total/mean replay gate')
                        reference = tests_synthetic.numpy_reference(phi.cpu().numpy(),mass.cpu().numpy(),
                            subset.parent_token.tolist(),subset.source_deployment.tolist(),subset.content_id.tolist())
                        cpu_errors = [float(np.max(np.abs(result['matrices'][key].cpu().numpy()-value)))
                                      for key,value in reference['matrices'].items()]
                        cpu_error = max(cpu_errors)
                        require(cpu_error<=1e-10, 'PVD1 independent all-cell NumPy replay gate')
                        row = dict(identity, **result['summary'], total_replay_error=total_error,
                                   mean_replay_error=mean_error, numpy_replay_error=cpu_error,
                                   source_deployment_support=2, views_per_parent=8,
                                   reconstruction_error=result['summary']['reconstruction_max_abs_error'])
                        cells.append(row)
                        meta = subset.groupby('parent_token').first()
                        for parent in result['parent_records']:
                            parents.append(dict(identity,**parent,flow_count=int(meta.loc[parent['parent_token'],'flow_count'])))
                        for dep in result['deployment_records']:
                            require(dep['parents']==12 and dep['contents']==3, 'PVD1 source deployment support')
                            deployments.append(dict(identity,**dep))
                        key = material + '|' + str(seed) + '|' + str(label)
                        saved[key] = dict(identity=identity, mean=result['mean'].cpu(),
                                          matrices={k:v.cpu() for k,v in result['matrices'].items()})
                        timing['decomposition_replay_seconds'] = timing.get('decomposition_replay_seconds',0.) + time.perf_counter()-t
                        t = time.perf_counter()
                        for rule in ('J','F'):
                            state = states[(rule,int(seed))]
                            V = state['weight'][:,167:]
                            A = V - V.mean(0,keepdim=True)
                            projected = decomposition.project(result,A)
                            oldscore = sm[(sm.material==material)&(sm.rule==rule)&(sm.seed==int(seed))&(sm.class_id==int(label))]
                            require(len(oldscore)==1, 'PVD1 old score identity')
                            oldscorecov = np.asarray(oldscore.iloc[0]['Fourier_covariance'],float).reshape(6,6)
                            error = float(np.max(np.abs(projected['matrices']['total'].cpu().numpy()-oldscorecov)))
                            require(error<=1e-10*max(1.,float(np.max(np.abs(oldscorecov)))), 'PVD1 old Fourier score replay')
                            scores.append(dict(identity,rule=rule,**projected['summary'],old_covariance_error=error))
                            saved[key]['score_'+rule] = {k:v.cpu() for k,v in projected['matrices'].items()}
                        timing['score_projection_seconds'] = timing.get('score_projection_seconds',0.) + time.perf_counter()-t
            t = time.perf_counter()
            require((len(cells),len(parents),len(scores),len(deployments))==(12,288,24,24),
                    'PVD1 exact task output shape')
            for records,name in [(cells,'cells'),(parents,'parents'),(scores,'scores'),(deployments,'deployments')]:
                save_frame(pd.DataFrame(records), directory/(name+'.parquet'))
            fs(directory).mkdir(parents=True,exist_ok=True)
            temp = directory/'matrices.pt.tmp'
            torch.save(saved,fs(temp)); replace(temp,directory/'matrices.pt')
            timing['output_write_seconds'] = time.perf_counter()-t
            timing['total_seconds'] = time.perf_counter()-started
            write(directory/'timing.json',timing)
            done = seal(marker,[directory/(name+'.parquet') for name in ('cells','parents','scores','deployments')]
                        +[directory/'matrices.pt',directory/'timing.json'], passed=True,
                        source_task_id=taskid, cells=12, parents=288, scores=24,
                        contract_sha256=sha(OUT/'contract.json'), timing=timing,
                        no_training=True,no_generation=True,no_query_reads=True,
                        source_material_receipt_sha256=cfg['entries'][taskid]['bundle_complete']['sha256'])
            del bundle,states,features,saved
            log.flush()
            return dict(done,reused=False)

        for index,taskid in enumerate(cfg['pilot_source_ids'],1):
            with clock.phase('P2_fixed_pilot',source_task_id=taskid,index=index,total=12):
                completed.append(run_task(taskid))
                progress('pilot_task_complete',index=index,total=12,activity_seconds=clock.activity())
        with clock.phase('P2_engineering_budget_acceptance'):
            require(len(completed)==12, 'PVD1 fixed 12 pilot closure')
            slowest = max(r['timing']['total_seconds'] for r in completed)
            conservative = clock.activity()+1.25*(108*slowest+120.)
            acceptance = dict(passed=conservative<=ESTIMATE_GATE, pilot_tasks=12,cells=144,scores=288,
                              activity_seconds=clock.activity(), slowest_task_seconds=slowest,
                              conservative_full_activity_seconds=conservative,
                              conservative_remaining_seconds=conservative-clock.activity(),
                              hard_limit_seconds=FULL_LIMIT, estimate_gate_seconds=ESTIMATE_GATE,
                              no_scientific_outcome_gate=True)
            write(OUT/'engineering/pilot-acceptance.json',acceptance)
            require(acceptance['passed'], 'PVD1 full conservative estimate exceeds frozen 48 minute gate')
            progress('pilot_passed',**acceptance)
        clock.enter_full()
        remaining = [task['id'] for task in cfg['tasks'] if task['id'] not in set(cfg['pilot_source_ids'])]
        for index,taskid in enumerate(remaining,1):
            with clock.phase('P3_full_task',source_task_id=taskid,index=index,total=108):
                completed.append(run_task(taskid))
                if index%5==0 or index==108:
                    progress('full_task_complete',index=index,total=108,activity_seconds=clock.activity())
        with clock.phase('P3_global_barrier'):
            require(len(completed)==120 and {r['source_task_id'] for r in completed}==set(taskmap),
                    'PVD1 full120 coverage')
            files = [OUT/'tasks'/tid/'complete.json' for tid in taskmap]
            for p in files: sealed(p)
            seal(OUT/'decomposition-complete.json',files,passed=True,tasks=120,cells=1440,
                 parent_rows=34560,score_rows=2880,contract_sha256=sha(OUT/'contract.json'),
                 no_fits=True,no_generation=True,no_query=True,no_H=True,no_target_U=True)
            log.flush()
        with clock.phase('P4_report'):
            gpu = monitor.finish()
            gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1024**2,
                       torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1024**2)
            write(OUT/'engineering/GPU.json',dict(gpu,records=monitor.samples))
            budget_for_report = dict(activity_seconds=clock.activity(),hard_limit_seconds=FULL_LIMIT,
                                     estimate_gate_seconds=ESTIMATE_GATE,pilot_acceptance=read(OUT/'engineering/pilot-acceptance.json'))
            report_path = report.generate(ROOT,OUT,DOC,cfg,completed,budget_for_report,gpu)
            log.flush()
            delivery_files = sorted(p for directory in (OUT/'tables', DOC) for p in fs(directory).rglob('*') if p.is_file())
            require(delivery_files and Path(report_path).name == 'complete-report.md', 'PVD1 report delivery inventory')
            seal(OUT/'reports-complete.json', delivery_files, passed=True, report=rel(report_path),
                 all_deliverables_bound=True, file_count=len(delivery_files))
        status = 'complete'
    except BaseException as exc:
        import traceback
        error = dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        stamp = str(time.time_ns())
        write(OUT/'stops'/(stamp+'.json'),dict(status='stopped',**error,activity_seconds=clock.activity(),completed_tasks=len(completed)))
        progress('stopped',**error)
    finally:
        if gpu is None:
            gpu = monitor.finish()
            write(OUT/'engineering/GPU.json',dict(gpu,records=monitor.samples))
        log.flush()
        final = clock.finish(status)
        state = dict(status=status,passed=status=='complete',activity_seconds=final['activity_seconds'],
                     completed_tasks=len(completed),full_tasks=120,
                     hard_limit_seconds=FULL_LIMIT,estimate_gate_seconds=ESTIMATE_GATE,
                     actual_H_reads=0,source_query_numeric_reads=0,source_query_pre_reads=0,
                     target_U_training_numeric_reads=0,new_fits=0,new_generations=0,
                     old_results_preserved=True,error=error,
                     budget_snapshot=final['snapshot'],source_manifest=os.environ['PVD1_SOURCE_MANIFEST'])
        if status=='complete':
            files = [OUT/'contract-seal.json',OUT/'decomposition-complete.json',OUT/'access-log.json',
                     OUT/'engineering/GPU.json',OUT/'reports-complete.json',OUT/'budget/ledger.json']
            receipt = seal(OUT/'complete.json',files,**state)
            state['receipt_sha256'] = sha(OUT/'complete.json')
            state['report'] = rel(report_path)
        write(OUT/'completion.json',state)
        progress('finished',**state)
    return 0 if status=='complete' else 1


if __name__=='__main__':
    if '--frozen' not in sys.argv:
        raise SystemExit(freeze_and_launch())
    clock = Clock(ORIGIN)
    try:
        rc = execute(clock)
    except BaseException as exc:
        import traceback
        write(OUT/'stops'/(str(time.time_ns())+'.json'),dict(status='stopped_startup',type=type(exc).__name__,
             message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity()))
        clock.finish('stopped_startup')
        raise
    raise SystemExit(rc)
