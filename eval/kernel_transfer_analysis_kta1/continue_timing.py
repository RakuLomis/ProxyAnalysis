"""Prespecified eight-head work-unit timing, within the unchanged budget."""
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-transfer-analysis-kta1/run-01/full-r4'
os.environ['KTA1_EXECUTION_STAGE']='source-full'
os.environ.pop('KTA1_FULL_NAMESPACE',None)
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
import common as c
import timing_runtime as runtime

def activate():
    if c.fs(c.OUT/'budget/origin.json').exists():
        clock=runtime.Clock();c.initialize(clock);clock.guard();runtime.authorize()
    else:runtime.authorize();clock=runtime.Clock();c.initialize(clock);clock.guard()
    c.immutable(c.OUT/'numerical-source-identity.json',c.read(runtime.BASE/'numerical-source-identity.json'))
    return clock

def launch():
    clock=activate();files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    key=hashlib.sha256(c.data_bytes(files)).hexdigest();snapshot=c.OUT/'source-snapshots'/key
    for name,digest in files.items():
        source=c.CODE/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'));target=snapshot/name
        if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
        c.checked(target,digest,'fixed timing immutable code handoff')
    c.immutable(c.OUT/'execution.json',dict(passed=True,files=files,snapshot=c.rel(snapshot),source_sha256=key,
        active_scope='fixed-diagnostic-timing-only',full960_resumed=False))
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent);c.require(not c.fs(console).exists(),'new finite timing console')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(snapshot/'continue_timing.py'),'--child'],cwd=str(c.ROOT),
            env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8'),stdout=stream,stderr=subprocess.STDOUT)
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),
            scope='fixed-diagnostic-timing-only',console=c.rel(console),started_unix=time.time()))
        print(json.dumps(dict(started=True,pid=child.pid,scope='fixed-diagnostic-timing-only',console=c.rel(console))),flush=True)
        return child.wait()

def main():
    import inventory,full_reuse,legacy_math,asset_reader,train,fixed_transfer_timing,budget_units,tests_budget_units,monitor
    clock=activate();started=time.perf_counter();passed=False;error=None;result=None;forecast=None;windows=[]
    mon=monitor.Monitor();mon.start()
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'unchanged CUDA64 diagnostic path')
        with clock.phase('fixed-timing-metadata'):
            old=runtime.BASE/'full-r2';stop=c.verify_receipt(old/'stopped-complete.json')
            cfg=c.auth_json(old/'inventory.json',stop['files'][c.rel(old/'inventory.json')],'same original source inventory')
            cfg['source_full_authorization']=c.descriptor(c.OUT/'budget/source-full-authorization.json')
            cfg.update(active_stage='fixed-diagnostic-timing-only',full_transfer_resume_authorized=False,
                training_authorized_in_this_stage='strict diagnostic probes only',
                classification_model_refitting=False,source_query_allowed=False)
            proof=full_reuse.certify(cfg);full_reuse.persist(proof)
            reuse=dict(probe_entries={(sid,e['held_content']):e for sid,values in proof['probes'].items() for e in values.values()})
            c.immutable(c.OUT/'inventory.json',cfg)
            definition=fixed_transfer_timing.fixed_definition(cfg)
            contract=dict(cfg,source_snapshot=c.read(c.OUT/'execution.json'),fixed_timing_definition=definition,
                no_source_query_reads=True,numerical_timing_cap_seconds=1800,
                cold_policy='mean(content)+max(mean(noncontent),1.3864085); role max(observed,7.85222)',
                full960_resumed=False,original_model_seal=c.descriptor(old/'models-complete.json'),
                original_stop=c.descriptor(old/'stopped-complete.json'),
                completed_source_evaluation=c.descriptor(runtime.PREVIOUS/'evaluation-stage-complete.json'))
            c.immutable(c.OUT/'contract.json',contract);inventory.validate(cfg)
            legacy_math.configure(cfg);asset_reader.configure(cfg);legacy=legacy_math.modules()
        with clock.phase('fixed-timing-engineering'):
            runtime_proof=train.configure(contract,c.read(c.OUT/'execution.json'))
            c.immutable(c.OUT/'engineering-complete.json',dict(passed=True,
                fixed_scope=fixed_transfer_timing.engineering(),budget_units=tests_budget_units.run(),
                original_numeric_backend=runtime_proof))
        with clock.phase('eight-prespecified-heads'):
            clock.begin_numeric();begin=time.time();result=fixed_transfer_timing.run(cfg,legacy,train,reuse);windows.append((begin,time.time()))
        with clock.phase('full-workload-unit-reconciliation'):
            profile=dict(result['profile']);registry=c.read(c.OUT/'fixed-timing/registry.json')
            profile['pool_records']=registry['pools']
            old_registry=c.read(old/'transfer/registry.json')
            prior=dict(completed_head_ids=[c.read(c.ROOT/v['path'])['head']['id'] for v in old_registry['heads']],
                prepared_role_ids=sorted({v['role_id'] for v in old_registry['probes']}))
            forecast=budget_units.forecast_from_fixed_profile(profile,activity_seconds=clock.activity(),
                prior_completion=prior,fixed_head_ids=[v['head']['id'] for v in definition['representatives']])
            c.immutable(c.OUT/'budget/full-diagnostic-reassessment.json',forecast)
            c.seal(c.OUT/'budget/reassessment-complete.json',[c.OUT/'budget/full-diagnostic-reassessment.json',
                c.ROOT/result['profile_descriptor']['path'],c.OUT/'fixed-timing/registry.json',
                c.OUT/'contract.json',old/'transfer/registry.json',runtime.PREVIOUS/'evaluation-stage-complete.json'],
                old_stop_preserved=True,original_budget_thresholds=True,
                full_gate_passed=forecast['diagnostic_full_gate_passed'],full_resume_issued=False)
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        clock.closing=True;c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,
            activity_seconds=clock.activity(),model_or_loss_changed=False,old_stops_preserved=True))
    finally:
        clock.closing=True
        try:resources=train.close()
        except BaseException as exc:resources=dict(passed=False,error=str(exc));passed=False
        gpu=mon.finish(windows);c.event(operation='fixed_timing_terminal',passed=passed,full960_resumed=False,
            H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
        logfile=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(logfile).exists():c.atomic(snapshot,c.fs(logfile).read_bytes())
        summary=dict(passed=passed,active_scope='fixed-diagnostic-timing-only',full960_resumed=False,
            result=result,full_forecast=forecast,activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,
            permissions=asset_reader.access_snapshot(),gpu=gpu,resources=resources,error=error)
        c.immutable(c.OUT/'terminal-summary.json',summary)
        files=[c.OUT/'terminal-summary.json']
        for name in ('contract.json','inventory.json','execution.json','engineering-complete.json','fixed-timing/complete.json',
                     'budget/reassessment-complete.json','audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        c.seal(c.OUT/('timing-stage-complete.json' if passed else 'stopped-complete.json'),files,
            execution_passed=passed,full960_resumed=False,old_records_preserved=True,activity_seconds=clock.activity())
        clock.checkpoint('fixed-timing-stage-complete' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,error=error,activity_seconds=clock.activity(),
            full_forecast=forecast)),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
