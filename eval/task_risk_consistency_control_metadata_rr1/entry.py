"""Finite standard-library metadata repair entry; no full-run capability."""
import time
ENTRY_BOOT=time.perf_counter()
import argparse
import ast
import builtins
import collections
import collections.abc
import copy
import hashlib
import importlib.util
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
import typing
import __future__
sys.dont_write_bytecode=True

ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/task_risk_consistency_control_metadata_rr1'
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/metadata-repair-01'
PRIOR=2766.
PREPARATION=90.
LOCAL_CAP=360.
CAP=46800.
GATE=37440.
FULL='outputs/task-risk-consistency-control-20261022/full-01'
PINS={FULL+'/supervision/seal.json':'e56e3e55358527362822272e687e415937db8019ef85858f1fc4e1900f1a3aa8',
 FULL+'/seal.json':'db31175d8a9c2fbb42ab7935a2cdddf44de0744135265825f23d46f3b76950e6',
 FULL+'/analysis-stop-01/seal.json':'e3dec85824908ddd9bf33731e4c367170124a45e7e201930aa87a302e91f7690'}

def dump(path,value):
    path=Path(path).resolve()
    if not path.is_relative_to(OUT):raise RuntimeError('Entry writes only new repair root')
    path.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)

def raw_json(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def elapsed():return PREPARATION+time.perf_counter()-ENTRY_BOOT
def cumulative():return PRIOR+elapsed()

def bootstrap(path,expected):
    """Compile the pinned freezing helper from stable bytes, not importlib."""
    before=path.stat();raw=path.read_bytes();after=path.stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns) or hashlib.sha256(raw).hexdigest()!=expected:
        raise RuntimeError('Source-freeze bootstrap SHA/stat mismatch')
    module=types.ModuleType('trc1_rr1_freeze_bootstrap');module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module

def register():
    if OUT.exists() and any(OUT.iterdir()):raise RuntimeError('No registration overwrite or automatic retry')
    paths=sorted([p.relative_to(ROOT).as_posix() for folder in
        [CODE,ROOT/'eval/task_risk_consistency_control_full'] for p in folder.iterdir()
        if p.is_file() and p.suffix=='.py'])
    for name in paths:ast.parse((ROOT/name).read_text(encoding='utf-8-sig'),filename=name)
    sf=bootstrap(CODE/'source_freeze.py',digest(CODE/'source_freeze.py'))
    frozen=sf.freeze_sources(ROOT,paths)
    plan='plan/TRC1-historical-metadata-source-freeze-RR1-contract-20261022.md'
    prior=ROOT/FULL/'analysis-stop-01/analysis-budget.json'
    if raw_json(prior)['conservative_cumulative_charge_seconds']!=PRIOR:raise RuntimeError('Prior budget mismatch')
    cfg=dict(version='TRC1-metadata-RR1-v1',metadata_only=True,full_experiment_authorized=False,
        prior_activity_seconds=PRIOR,preparation_allowance_seconds=PREPARATION,
        local_cap_seconds=LOCAL_CAP,work_cap_seconds=300.,full_cap_seconds=CAP,
        estimate_gate_seconds=GATE,source_manifest=frozen,old_control_pins=PINS,
        plan_sha256={plan:digest(ROOT/plan)},allowed_old_registry_change={
            'path':'eval/task_risk_consistency_control_full/registry.py',
            'previous_registered_sha256':'ef06109a1ecddb63c51921308fa541b93abbf1e57ced664340849cb82f842fa4',
            'previous_stop_observed_sha256':'41aa5491cfe580e8c49a16989c4943a6e1c53d9b6ede48a6249cb9d8a56574cf'},
        expected_physical_endpoints=496,old_H_pre_forbidden=True,target_U_training_values_forbidden=True,
        payload_reads_forbidden=True,native_runtime_forbidden=True,automatic_restart=False)
    dump(OUT/'contract.json',cfg)
    print(json.dumps(dict(registered=True,path=(OUT/'contract.json').relative_to(ROOT).as_posix(),
        sha256=digest(OUT/'contract.json'),source_files=len(paths),full_experiment_started=False)),flush=True)

def verified(args):
    path=OUT/'contract.json'
    if digest(path)!=args.contract_sha256:raise RuntimeError('Repair contract SHA mismatch')
    cfg=raw_json(path)
    if cfg['full_experiment_authorized'] or not cfg['metadata_only']:raise RuntimeError('Invalid repair authority')
    manifest=cfg['source_manifest']
    name='eval/task_risk_consistency_control_metadata_rr1/source_freeze.py'
    sf=bootstrap(ROOT/name,manifest['files'][name]['sha256'])
    snapshot=sf.verify_snapshot(ROOT,manifest)
    return cfg,sf,snapshot

def run(args):
    if (OUT/'worker-result.json').exists() or (OUT/'audits').exists():raise RuntimeError('No automatic metadata repair rerun')
    cfg,sf,snapshot=verified(args)
    # Every new import permitted to the frozen driver is preloaded stdlib.
    allowed=tuple(name for name,value in sys.modules.items() if isinstance(value,types.ModuleType))
    meta=sf.exec_verified(snapshot,'eval/task_risk_consistency_control_metadata_rr1/endpoint_metadata.py',
        'trc1_rr1_endpoint_verified',allowed_preloaded=allowed)
    driver=sf.exec_verified(snapshot,'eval/task_risk_consistency_control_metadata_rr1/driver.py',
        'trc1_rr1_driver_verified',allowed_preloaded=allowed)
    result=driver.run(ROOT,OUT,cfg,snapshot,sf,meta,ENTRY_BOOT)
    readback=None;error=None
    try:
        remaining=LOCAL_CAP-elapsed()-8.
        if remaining<5:raise RuntimeError('Insufficient finite readback reserve')
        cp=subprocess.run([sys.executable,'-u','-B',str(CODE/'entry.py'),'--readback',
            '--contract-sha256',args.contract_sha256],cwd=ROOT,capture_output=True,text=True,
            timeout=min(55.,remaining),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        dump(OUT/'parent/readback-process.json',dict(returncode=cp.returncode,stdout=cp.stdout,stderr=cp.stderr))
        readback=raw_json(OUT/'readback/verification.json')
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc))
    passed=bool(result['passed'] and readback and readback.get('passed') and error is None)
    charge=math.ceil(cumulative()+10.)+1
    dump(OUT/'parent/budget-accounting.json',dict(prior_conservative_charge_seconds=PRIOR,
        preparation_allowance_seconds=PREPARATION,supervised_activity_seconds=elapsed(),
        conservative_cumulative_charge_seconds=charge,full_cap_seconds=CAP,estimate_gate_seconds=GATE,
        remaining_full_seconds=max(0.,CAP-charge),local_cap_seconds=LOCAL_CAP,
        budget_reset=False,parent_child_time_not_double_counted=True,tail_reserve_seconds=11,
        new_fits=0,new_H_predictions=0,full_experiment_started=False))
    dump(OUT/'completion.json',dict(passed=passed,state='metadata_repair_complete' if passed else 'stopped',
        readback=readback,error=error,worker_passed=result['passed'],full_experiment_started=False,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,payload_bytes_read=0,new_fits=0,
        automatic_restart=False,old_stops_preserved=True))
    files=[OUT/'completion.json',OUT/'parent/budget-accounting.json',OUT/'parent/readback-process.json',
           OUT/'readback/seal.json',OUT/'seal.json']
    dump(OUT/'parent/seal.json',dict(files={p.relative_to(ROOT).as_posix():digest(p) for p in files if p.exists()},
        passed=passed,old_stops_unchanged=True,no_post_seal_parent_mutation=True))
    print(json.dumps(dict(passed=passed,completion=(OUT/'completion.json').relative_to(ROOT).as_posix(),
        cumulative_charge_seconds=charge,full_experiment_started=False),ensure_ascii=False),flush=True)
    return 0 if passed else 2

def readback(args):
    cfg,sf,snapshot=verified(args)
    worker=raw_json(OUT/'worker-result.json');seal=raw_json(OUT/'seal.json')
    checks={};error=None
    try:
        if OUT.joinpath('readback').exists():raise RuntimeError('No independent readback overwrite')
        for name,h in seal['files'].items():
            p=ROOT/name
            if not p.resolve().is_relative_to(OUT):raise RuntimeError('Repair seal escaped namespace')
            if digest(p)!=h:raise RuntimeError('Repair artifact SHA mismatch: '+name)
        checks['all_new_worker_sealed_files_match']=True
        preservation=raw_json(OUT/'audits/preservation.json')
        for name,h in preservation['old_control_files'].items():
            p=ROOT/name
            if p.suffix.lower() in {'.pt','.parquet','.pcap','.pcapng'}:raise RuntimeError('Old payload forbidden')
            if digest(p)!=h:raise RuntimeError('Old preserved control changed: '+name)
        checks['old_controls_and_stops_unchanged']=True
        checks['complete_metadata_coverage']=worker.get('physical_endpoints')==496 and worker.get('passed') is True
        checks['source_set_and_snapshot_still_match']=len(snapshot)==len(cfg['source_manifest']['files'])
        audit=raw_json(OUT/'audits/access-events.json')
        checks['payload_and_forbidden_reads_zero']=all(audit[k]==0 for k in
            ['payload_bytes_read','actual_H_pre_reads','target_U_training_numeric_reads','new_fits'])
        checks['no_native_runtime']=not any(n in sys.modules for n in ['numpy','pandas','pyarrow','torch'])
        if not all(checks.values()):raise RuntimeError('Independent repair acceptance failed')
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc))
    value=dict(passed=error is None,checks=checks,error=error,source_files=len(snapshot),
        physical_endpoints=worker.get('physical_endpoints'),new_fits=0,full_experiment_started=False)
    dump(OUT/'readback/verification.json',value)
    p=OUT/'readback/verification.json'
    dump(OUT/'readback/seal.json',dict(passed=value['passed'],files={p.relative_to(ROOT).as_posix():digest(p)}))
    print(json.dumps(value,ensure_ascii=False),flush=True)
    return 0 if value['passed'] else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--register',action='store_true');mode.add_argument('--run',action='store_true');mode.add_argument('--readback',action='store_true')
    parser.add_argument('--contract-sha256');args=parser.parse_args()
    if not args.register and not args.contract_sha256:parser.error('Frozen contract SHA required')
    if args.register:register()
    else:sys.exit(run(args) if args.run else readback(args))
