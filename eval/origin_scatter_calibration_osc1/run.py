"""OSC1 bounded P0-P2 only; full experiment is explicitly unauthorized."""
from __future__ import annotations
import os
import sys
import time

ORIGIN=float(os.environ.get('OSC1_ACTIVITY_ORIGIN',time.perf_counter()))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')

import common
from common import *


def freeze_and_launch():
    files={p.name:sha(p) for p in sorted(CODE.glob('*.py'))}
    signature=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    directory=OUT/'source-snapshots'/signature[:16]
    for name,digest in files.items():
        target=directory/name
        if fs(target).exists():require(sha(target)==digest,'OSC1 immutable snapshot')
        else:atomic_bytes(target,fs(CODE/name).read_bytes())
    manifest=OUT/'source-manifests'/(signature+'.json')
    if not fs(manifest).exists():
        write(manifest,dict(passed=True,signature=signature,files=files,snapshot_directory=rel(directory),
                           source_directory=rel(CODE),plan=rel(PLAN),plan_sha256=sha(PLAN)))
    env=dict(os.environ,OSC1_ACTIVITY_ORIGIN=str(ORIGIN),OSC1_WORKSPACE_ROOT=str(ROOT),
             OSC1_SOURCE_MANIFEST=str(manifest),OSC1_SOURCE_MANIFEST_SHA256=sha(manifest))
    args=[a for a in sys.argv[1:] if a!='--frozen']
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen',*args],cwd=str(ROOT),env=env).returncode


def archive_initial_acceptance():
    previous=OUT/'P2-complete.json'
    if not fs(previous).exists():return
    directory=OUT/'engineering/pre-membership-repair-archive'
    marker=directory/'complete.json'
    if fs(marker).exists():
        sealed(marker);return
    old=read(previous);files=[];members=[]
    for key,digest in old['files'].items():
        original=ROOT/key
        require(sha(original)==digest,'OSC1 previous closing bytes before repair archive')
        saved=directory/'members'/key
        atomic_bytes(saved,fs(original).read_bytes());files.append(saved)
        members.append(dict(original_path=key,archived_path=rel(saved),sha256=digest))
    archived=directory/'P2-complete.json'
    atomic_bytes(archived,fs(previous).read_bytes());files.append(archived)
    mapping=directory/'mapping.json'
    write(mapping,dict(passed=True,original_receipt_sha256=sha(previous),members=members,
        scientific_results_unchanged=True,original_pilot_acceptance_superseded_for_membership=True))
    seal(marker,[*files,mapping],passed=True,kind='OSC1-initial-pilot-immutable-archive',
         original_receipt_sha256=sha(previous))
    write(OUT/'stops/pilot-membership-interface-superseded.json',dict(
        status='stopped_acceptance_pilot_membership_interface',original_receipt=rel(previous),
        original_receipt_sha256=sha(previous),archived_receipt=rel(marker),
        reason='Inherited STV six-role/two-inner pilot differs from OSC1 fixed f0/inner0 four-role/three-mask pilot',
        actual_H_reads=0,query_numeric_reads=0,old_scientific_endpoints_preserved=True))


def runtime_synthetic():
    namespace=OUT/'engineering/runtime-synthetic'/uuid.uuid4().hex
    child=namespace/'child.json'
    code=('import json,os,sys;from pathlib import Path;p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True);'
          't=p.with_suffix(".tmp");t.write_text(json.dumps({"started":True,"complete":True}),encoding="utf-8");os.replace(t,p)')
    result=subprocess.run([sys.executable,'-c',code,str(child)],capture_output=True,text=True,timeout=10)
    require(result.returncode==0 and read(child)==dict(started=True,complete=True),'OSC1 child start-exit-readback')
    now=[0.];fake=Clock(0.,namespace/'clock',now=lambda:now[0]);fake.checkpoint('started')
    now[0]=PILOT_LIMIT-RESERVE+1.;rejected=False
    try:fake.guard()
    except BudgetStop:rejected=True
    require(rejected,'OSC1 reserved safe budget stop')
    fake.finish('synthetic_stopped_budget')
    require(read(fake.ledger)['activity_seconds']==now[0],'OSC1 synthetic final ledger')
    seal(namespace/'complete.json',[child,fake.ledger],passed=True,synthetic=True)
    require(sealed(namespace/'complete.json')['passed'],'OSC1 runtime receipt readback')
    return dict(passed=True,start_exit_readback=True,safe_stop_and_final_ledger=True)


def policies(task,pack):
    import calibration
    import torch
    result={}
    for kind in ('P','G'):
        gen={};real={}
        for label in sorted(set(pack[kind]['labels'].cpu().tolist())):
            ix=(pack[kind]['labels']==label).nonzero().flatten()
            n=len(ix);require(n==12,'OSC1 three C contents times four parents per class')
            gx=pack[kind]['generated'][ix].reshape(n*8,167)
            gen[label]=dict(x=gx,mass=torch.full((n*8,),1/(n*8),device='cuda',dtype=torch.float64),
                            parent_ids=[str(j) for j in ix.cpu().tolist() for _ in range(8)])
            ri=(pack['real_labels']==label).nonzero().flatten();require(len(ri)==12,'OSC1 true C business support')
            real[label]=dict(x=pack['real'][ri],mass=torch.full((12,),1/12,device='cuda',dtype=torch.float64),
                             parent_ids=['real-'+str(j) for j in ri.cpu().tolist()])
        result[kind]=calibration.fit_c(gen,real)
    return result


def execute(clock):
    # Windows native ABI policy: pandas and Arrow are loaded before Torch.
    common.initialize(clock)
    import numpy as np
    import pandas as pd
    import pyarrow
    import torch
    import inventory
    import c_loco
    import tests_calibration
    import p0_diagnostics
    import workflow
    import readouts
    import report
    torch.set_num_threads(1)
    require(torch.cuda.is_available(),'OSC1 requires CUDA')
    torch.use_deterministic_algorithms(True)
    torch.cuda.reset_peak_memory_stats()
    log=AccessLog();common.set_log(log)
    monitor=Monitor();monitor.start()
    status='stopped';error=None;cfg=None;timings=[];p0=None;forecast=None;gpu=None
    try:
        with clock.phase('P0_contract_and_capabilities'):
            mp=Path(os.environ['OSC1_SOURCE_MANIFEST']);require(sha(mp)==os.environ['OSC1_SOURCE_MANIFEST_SHA256'],'OSC1 source handoff')
            manifest=read(mp);require(manifest['files']=={p.name:sha(p) for p in CODE.glob('*.py')},'OSC1 executed frozen source')
            cfg,mod=inventory.build(log,clock)
            common.initialize(clock,cfg);c_loco.configure(common)
            cap=c_loco.register_sources(cfg,ROOT)
            cfg['execution_source_manifest']=rel(mp);cfg['execution_source_manifest_sha256']=sha(mp)
            path=OUT/'contract.json'
            if fs(path).exists():
                old=read(path);ignored={'execution_source_manifest','execution_source_manifest_sha256'}
                require({k:v for k,v in canonical(cfg).items() if k not in ignored}==
                        {k:v for k,v in old.items() if k not in ignored},'OSC1 immutable scientific source contract')
                if old['execution_source_manifest_sha256']!=sha(mp):
                    oldm=read(ROOT/old['execution_source_manifest'])
                    changed=[n for n in manifest['files'] if oldm['files'].get(n)!=manifest['files'][n]]
                    write(OUT/'engineering'/('source-handoff-'+clock.session_id+'.json'),dict(
                        original_contract_sha256=sha(path),original_manifest=old['execution_source_manifest'],
                        execution_manifest=rel(mp),changed_modules=changed,old_stops_preserved=True,
                        model_loss_permissions_and_numerical_gates_unchanged=True))
                cfg=old;common.initialize(clock,cfg)
            else:
                write(path,cfg)
                save_frame(pd.DataFrame(cfg['inventory']),OUT/'input-inventory.parquet')
                write(OUT/'permissions.json',dict(allowed_stages=['P0','P1','P2'],full_authorized=False,
                    numerical_training_allowlist=cfg['numerical_allowlist'],
                    C_projection=cfg['c_loco_native_authority'],forbidden=['actual-H','query-pre','target-U-training-numeric','query-post-in-pilot','query-label-in-pilot'],
                    source_pair_identity_not_added=True,base_generator_unchanged=True))
                seal(OUT/'contract-seal.json',[path,OUT/'input-inventory.parquet',OUT/'permissions.json',mp],passed=True)
            write(OUT/'P0/capabilities.json',cap)
            reader=inventory.reader(cfg,mod,log,clock)
            progress('P0_contract_ready',source_tasks=120,pilot_tasks=12,references_per_task=16)
        with clock.phase('P0_original_coordinate_ledger'):
            p0=p0_diagnostics.run(cfg,reader,common)
            write(OUT/'P0/algebra.json',dict(passed=True,identity='source_post + (target_delta - (source_post-source_pre)) == source_pre+target_delta',
                new_ADD_arm=False,no_source_pair_capability=True,reference_covariance_units='x167 standardized; Phi separate'))
            log.flush();progress('P0_complete',rows=p0['rows'],source_tasks=120,activity_seconds=clock.activity())
        with clock.phase('P1_engineering_synthetic'):
            write(OUT/'engineering/runtime-closeout.json',runtime_synthetic())
            write(OUT/'engineering/calibration-synthetic.json',dict(cpu=tests_calibration.run(False),cuda=tests_calibration.run(True)))
            if hasattr(c_loco,'synthetic'):write(OUT/'engineering/c-loco-synthetic.json',c_loco.synthetic())
            readouts.backends(cfg)
            write(OUT/'engineering/environment.json',dict(python=sys.executable,torch=torch.__version__,
                numpy=np.__version__,pandas=pd.__version__,pyarrow=pyarrow.__version__,device=torch.cuda.get_device_name(),
                dtype='CUDA float64',streams=4,dependencies_changed=False,base_generator_changed=False,
                authorized_stages=['P0','P1','P2'],full_authorized=False))
            progress('P1_synthetic_passed',activity_seconds=clock.activity())
        tasks={t['id']:t for t in cfg['source_tasks']}
        pilot_ids=cfg['pilot_source_ids']
        if '--repair-pilot-selection' in sys.argv:
            pilot_ids=[t['id'] for t in cfg['source_tasks'] if int(t['outer'])==0 and int(t['inner_index'])==0]
            require(len(pilot_ids)==12 and len({(tasks[t]['role_target'],tasks[t]['group']) for t in pilot_ids})==12,
                    'OSC1 original plan f0 first source split four role groups times three masks')
            previous=OUT/'P2-complete.json'
            recovery=dict(passed=True,kind='OSC1-pilot-membership-interface-recovery-v1',
                original_contract=rel(OUT/'contract.json'),original_contract_sha256=sha(OUT/'contract.json'),
                original_pilot_source_ids=cfg['pilot_source_ids'],pilot_source_ids=pilot_ids,
                execution_manifest=rel(Path(os.environ['OSC1_SOURCE_MANIFEST'])),
                execution_manifest_sha256=os.environ['OSC1_SOURCE_MANIFEST_SHA256'],
                original_acceptance_receipt=rel(previous),original_acceptance_sha256=sha(previous) if fs(previous).exists() else None,
                original_acceptance_invalid_for_OSC1_pilot_membership=True,
                reused_training_endpoint_condition='same task, x/y/mass, coordinates, Omega, original risk and acceptance',
                model_loss_generator_permissions_and_numerical_gates_unchanged=True,
                query_numeric_reads=0,old_results_and_activity_preserved=True)
            rp=OUT/'engineering/pilot-selection-recovery.json'
            if not fs(rp).exists():write(rp,recovery)
            cfg=dict(cfg,_execution_selection_corrected=True)
            common.initialize(clock,cfg)
            progress('pilot_membership_interface_recovered',fixed_tasks=12,
                     compatible_previous_tasks=len(set(pilot_ids)&set(cfg['pilot_source_ids'])))
        for index,tid in enumerate(pilot_ids,1):
            task=tasks[tid]
            with clock.phase('P2_fixed_task',source_task_id=tid,index=index,total=12):
                start=time.perf_counter();bundle=reader.load_bundle(tid)
                torch.cuda.synchronize();t=time.perf_counter()
                cpack=c_loco.build(task,bundle)
                torch.cuda.synchronize();c_seconds=time.perf_counter()-t
                t=time.perf_counter();p=policies(task,cpack)
                pdirectory=OUT/'calibration'/hashlib.sha256(tid.encode()).hexdigest()[:20]
                pp=pdirectory/'policy.json'
                if fs(pp).exists():require(read(pp)==canonical(p),'OSC1 recovered calibration identical')
                else:
                    write(pp,p);seal(pdirectory/'complete.json',[pp],passed=True,task_id=tid,
                                     contract_sha256=sha(OUT/'contract.json'),C_LOCO_signature=cpack['input_signature'])
                cal_seconds=time.perf_counter()-t
                done=workflow.run_task(task,cfg,reader,clock,log,p,bundle=bundle)
                row=dict(done.get('timing',{}),source_task_id=tid,query_deployment=task['query_deployment'],
                         role_target=task['role_target'],C_loco_seconds=c_seconds,calibration_seconds=cal_seconds,
                         scope_seconds=time.perf_counter()-start,new_fits_this_session=done['new_fits_this_session'])
                timings.append(row);save_frame(pd.DataFrame(timings),OUT/('pilot-RR1-task-timing.parquet' if cfg.get('_execution_selection_corrected') else 'pilot-task-timing.parquet'))
                log.flush();clock.checkpoint('pilot_task_complete',task_id=tid,index=index)
                progress('pilot_task_complete',index=index,total=12,activity_seconds=clock.activity(),**row)
                del cpack,bundle
        with clock.phase('P2_acceptance_and_forecast'):
            require(len(timings)==12,'OSC1 fixed twelve source tasks complete')
            max_time=max(x['scope_seconds'] for x in timings)
            forecast=dict(source_tasks=120,pilot_tasks=12,remaining_tasks=108,
                observed_activity_seconds=clock.activity(),slowest_task_seconds=max_time,
                remaining_conservative_seconds=108*max_time*1.25+900.,
                cumulative_conservative_seconds=clock.activity()+108*max_time*1.25+900.,
                proposed_minimum_hard_seconds=(clock.activity()+108*max_time*1.25+900.)/.8,
                full_authorized=False,query_numeric_reads=0,new_full_C_base_kernel_fits=0)
            write(OUT/('forecast-RR1.json' if cfg.get('_execution_selection_corrected') else 'forecast.json'),forecast)
            status='P2_passed_awaiting_full_confirmation'
    except BaseException as exc:
        status='stopped_budget' if isinstance(exc,BudgetStop) else 'stopped_engineering'
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),phase=clock.active_phase)
        write(OUT/'stops'/(clock.session_id+'.json'),dict(status=status,error=error,activity_seconds=clock.activity(),old_results_unchanged=True))
        progress(status,error=error,activity_seconds=clock.activity())
    finally:
        torch.cuda.synchronize()
        gpu=monitor.finish();gpu.update(torch_peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
            torch_peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20,device=torch.cuda.get_device_name())
        save_frame(pd.DataFrame(monitor.samples),OUT/'gpu-samples.parquet')
        write(OUT/'gpu-summary.json',gpu);log.flush()
        ledger=clock.finish(status)
        report.write_pilot(status,cfg,p0,timings,forecast,gpu,ledger,error)
        if status=='P2_passed_awaiting_full_confirmation':
            repaired=cfg.get('_execution_selection_corrected',False)
            suffix='-RR1' if repaired else ''
            name='P0-P2-RR1-engineering-and-budget-report.md' if repaired else 'P0-P2-engineering-and-budget-report.md'
            seal(OUT/('P2'+suffix+'-complete.json'),[OUT/('forecast'+suffix+'.json'),
                  OUT/('pilot-RR1-task-timing.parquet' if repaired else 'pilot-task-timing.parquet'),OUT/'gpu-summary.json',
                  OUT/'access-log.json',Path(ROOT/ledger['snapshot']),DOC/name],
                 passed=True,status=status,full_authorized=False,pilot_tasks=12,
                 source_query_numeric_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0,
                 activity_seconds=ledger['activity_seconds'])
        tail=clock.activity()-ledger['activity_seconds']
        write(OUT/'budget/closeout'/(clock.session_id+'.json'),dict(
            session_id=clock.session_id,ledger_activity_seconds=ledger['activity_seconds'],
            final_report_and_receipt_tail_seconds=tail,verified_cumulative_activity_seconds=clock.activity(),
            tail_cost_is_additional=True,hard_limit_seconds=3600.,full_authorized=False))
        progress('closed',status=status,activity_seconds=clock.activity(),gpu=gpu)
    return 0 if status=='P2_passed_awaiting_full_confirmation' else 2


if __name__=='__main__':
    if '--frozen' not in sys.argv:
        sys.exit(freeze_and_launch())
    if '--repair-pilot-selection' in sys.argv:archive_initial_acceptance()
    clock=Clock(ORIGIN)
    closeouts=list(fs(OUT/'budget/closeout').glob('*.json'))
    if closeouts:
        clock.base=max(clock.base,max(float(read(p)['verified_cumulative_activity_seconds']) for p in closeouts))
    if clock.base==0.:
        # Independent synthetic checks performed while modules were authored.
        clock.base=15.38
        write(OUT/'engineering/pre-controller-activity.json',dict(activity_seconds=15.38,
              includes=['CPU-CUDA calibration synthetic command 7.18s','C-source synthetic command 7.2s','compile check 1s'],
              numerical_training_reads=0,new_fits=0))
    sys.exit(execute(clock))
