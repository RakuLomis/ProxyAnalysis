"""PTV1 isolated synthetic engineering/closeout entry; never a training reader.

Run this file once with Pytorch312. Every generated file is in its unique
engineering-synthetic fixture directory. The child mode checks process audit
identity only; it imports no numerical libraries and reads no real inventory.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

ENTRY_TICK=time.perf_counter()
import common as c

ORIGINAL_OUT=c.OUT
ORIGINAL_DOC=c.DOC
FIXTURE_ROOT=ORIGINAL_OUT/'engineering-synthetic'


def _bind_fixture(path):
    path=Path(path).absolute()
    c.require(path.is_relative_to(FIXTURE_ROOT) and path!=FIXTURE_ROOT,
              'engineering writes only its unique fixture directory')
    c.OUT=path;c.DOC=path/'documents'


def _plain_sha(path):
    return hashlib.sha256(c.fs(path).read_bytes()).hexdigest()


def _load_local(name):
    spec=importlib.util.spec_from_file_location('ptv1_synthetic_'+name,c.CODE/(name+'.py'))
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


class _GPU:
    """Short-duration utilization samples supplement allocator peaks only."""
    def __init__(self):
        self.rows=[];self.errors=[];self.stop_event=threading.Event();self.thread=None
    def _sample(self):
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0) if os.name=='nt' else 0
        command=['nvidia-smi','--query-gpu=index,name,utilization.gpu,memory.used,memory.total,power.draw',
                 '--format=csv,noheader,nounits']
        while not self.stop_event.is_set():
            stamp=time.time()
            try:
                result=subprocess.run(command,capture_output=True,text=True,timeout=3,creationflags=flags)
                if result.returncode!=0:raise RuntimeError(result.stderr.strip() or str(result.returncode))
                for line in result.stdout.splitlines():
                    parts=[v.strip() for v in line.split(',')]
                    if len(parts)!=6:continue
                    self.rows.append(dict(unix=stamp,index=int(parts[0]),name=parts[1],
                        utilization_percent=float(parts[2]),memory_used_MiB=float(parts[3]),
                        memory_total_MiB=float(parts[4]),power_W=float(parts[5])))
            except Exception as exc:self.errors.append(type(exc).__name__+': '+str(exc))
            self.stop_event.wait(.25)
    def start(self):
        self.thread=threading.Thread(target=self._sample,daemon=True);self.thread.start()
    def finish(self):
        self.stop_event.set()
        if self.thread:self.thread.join(timeout=4)
        c.require(not self.thread or not self.thread.is_alive(),'GPU sampler closed before sealing')
        values=[r['utilization_percent'] for r in self.rows]
        return dict(samples=self.rows,sampling_errors=self.errors,sample_count=len(self.rows),
            mean_utilization_percent=sum(values)/len(values) if values else None,
            max_utilization_percent=max(values) if values else None,
            max_observed_memory_used_MiB=max((r['memory_used_MiB'] for r in self.rows),default=None),
            interpretation='short synthetic CUDA/statistics workload; not real training utilization')


def _child(path):
    _bind_fixture(path);clock=c.Clock();c.initialize(clock)
    with clock.phase('synthetic-child-audit'):
        first=c.event(operation='synthetic_child_start',real_data_reads=0)
        path=c.OUT/'interface/child-result.json'
        value=dict(passed=True,synthetic_only=True,session_id=first['session_id'],
                   process_id=os.getpid(),real_data_reads=0,numerical_imports=False)
        c.immutable(path,value)
        c.require(c.read(path)==value,'child immutable exact readback')
        c.event(operation='synthetic_child_end',real_data_reads=0)
    print(json.dumps(dict(passed=True,synthetic_only=True,session_id=first['session_id'],
                          activity_seconds=clock.activity()),ensure_ascii=False),flush=True)


def _near_timeout_fixture():
    old_out,old_doc,old_clock=c.OUT,c.DOC,c._clock
    try:
        c.OUT=old_out/'near-timeout';c.DOC=c.OUT/'documents'
        clock=c.Clock();clock.limit=100.;clock.reserve=10.;clock.activity=lambda:90.5
        c.initialize(clock)
        reserve_stop=False
        try:clock.guard()
        except TimeoutError:reserve_stop=True
        c.require(reserve_stop,'synthetic reserve threshold rejects new work')
        clock.closing=True;clock.guard();clock.checkpoint('synthetic-safe-close')
        value=dict(passed=True,synthetic_only=True,reserve_exit=True,closing_can_record=True)
        artifact=c.OUT/'safe-close.json';c.immutable(artifact,value)
        receipt=c.OUT/'complete.json';c.seal(receipt,[artifact],synthetic_only=True)
        c.verify_receipt(receipt)
        clock.activity=lambda:100.1
        hard_stop=False
        try:clock.guard()
        except TimeoutError:hard_stop=True
        c.require(hard_stop,'synthetic hard limit rejects even closing work')
        # This final descriptor uses a plain hash because the synthetic clock
        # is deliberately beyond its hard limit. No fresh numerical work runs.
        return dict(passed=True,synthetic_only=True,reserve_exit=True,hard_exit=True,
            closeout_readback=True,fixture_complete=dict(path=c.rel(receipt),sha256=_plain_sha(receipt)),
            no_budget_policy_change=True)
    finally:
        c.OUT,c.DOC,c._clock=old_out,old_doc,old_clock


def _interfaces():
    root=c.OUT/'interface';c.ensure_directory(root)
    immutable=root/'immutable.json';original=dict(passed=True,record_type='synthetic',nested={'value':3})
    c.immutable(immutable,original);c.immutable(immutable,original)
    rejected=False
    try:c.immutable(immutable,dict(original,nested={'value':4}))
    except RuntimeError:rejected=True
    c.require(rejected and c.read(immutable)==original,'immutable conflict rejection preserves old bytes')
    atomic=root/'atomic.json';c.write(atomic,dict(stage='first',value=1));c.write(atomic,dict(stage='final',value=[1,2]))
    c.require(c.read(atomic)==dict(stage='final',value=[1,2]),'atomic replacement and JSON type readback')
    receipt=root/'producer-complete.json';c.seal(receipt,[immutable,atomic],synthetic_only=True)
    c.verify_receipt(receipt)
    before=c.event(operation='synthetic_parent_before_child',real_data_reads=0)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0) if os.name=='nt' else 0
    result=subprocess.run([sys.executable,str(Path(__file__).absolute()),'--child',str(c.OUT)],
        capture_output=True,text=True,timeout=30,creationflags=flags)
    c.require(result.returncode==0,'audit-only child clean exit: '+result.stderr[-1000:])
    child_lines=[v for v in result.stdout.splitlines() if v.strip()]
    c.require(bool(child_lines),'child emitted exact completion JSON')
    child=json.loads(child_lines[-1]);c.require(child['passed'] is True,'child completion passed')
    after=c.event(operation='synthetic_parent_after_child',real_data_reads=0)
    rows=[json.loads(line) for line in c.fs(c.OUT/'access-log.jsonl').read_text(encoding='utf8').splitlines()]
    keys=[(v['session_id'],v['sequence']) for v in rows]
    c.require(len(keys)==len(set(keys)),'audit identity is session plus local sequence, never sequence alone')
    by_session={}
    for row in rows:by_session.setdefault(row['session_id'],[]).append(row['sequence'])
    c.require(len(by_session)==2 and before['session_id']==after['session_id']
        and child['session_id']!=before['session_id']
        and all(v==sorted(v) and min(v)==1 for v in by_session.values()),
        'two process sessions retain independent increasing sequence counters')
    child_artifact=c.read(root/'child-result.json')
    c.require(child_artifact['session_id']==child['session_id'] and child_artifact['real_data_reads']==0,
              'child output identity and zero-read policy roundtrip')
    timeout=_near_timeout_fixture()
    return dict(passed=True,synthetic_only=True,immutable_same_bytes=True,immutable_conflict_rejected=True,
        atomic_replace_readback=True,receipt_verification=True,cross_process_sessions=2,
        cross_process_local_sequences=True,audit_sequence_not_global=True,clean_child_exit=True,
        child=child,near_timeout=timeout,real_data_reads=0)


def run():
    """One synthetic entry, including startup, bounded closeout, and seal readback."""
    run_id=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    _bind_fixture(FIXTURE_ROOT/run_id);clock=c.Clock();c.initialize(clock)
    inherited=clock.activity();clock.guard()
    # The order is a measured runtime requirement on this Windows environment.
    imports=time.perf_counter()
    import pandas as pd
    import pyarrow as pa
    import torch
    import_seconds=time.perf_counter()-imports
    c.require(torch.cuda.is_available(),'synthetic engineering requires actual CUDA')
    torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
    monitor=_GPU();monitor.start();parts={};error=None;sampler=None
    try:
        with clock.phase('synthetic-interface-closeout'):parts['interfaces']=_interfaces()
        with clock.phase('synthetic-scope-registry'):parts['scopes']=_load_local('scopes').engineering()
        with clock.phase('synthetic-CUDA64-statistics'):parts['statistics']=_load_local('statistics').engineering()
        torch.cuda.synchronize()
        c.require(all(v['passed'] is True for v in parts.values()),'all synthetic engineering components passed')
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc))
    finally:
        sampler=monitor.finish()
        clock.closing=True;clock.guard()
        clock.checkpoint('synthetic-final-closeout')
    gpu=dict(available=True,name=torch.cuda.get_device_name(0),device=torch.cuda.current_device(),
        numerical_dtype='CUDA float64',peak_allocated_bytes=torch.cuda.max_memory_allocated(),
        peak_reserved_bytes=torch.cuda.max_memory_reserved(),**sampler)
    summary=dict(passed=error is None,status='completed' if error is None else 'stopped',error=error,
        experiment='PTV1',stage='isolated-synthetic-engineering',fixture=c.rel(c.OUT),
        cumulative_clock_start=c.START,cumulative_activity_at_entry_seconds=inherited,
        activity_seconds=clock.activity(),entry_wall_seconds=time.perf_counter()-ENTRY_TICK,
        cumulative_hard_seconds=clock.limit,closeout_reserve_seconds=clock.reserve,
        import_order=['pandas','pyarrow','torch'],import_seconds=import_seconds,
        dependency_versions=dict(pandas=pd.__version__,pyarrow=pa.__version__,torch=torch.__version__),
        components=parts,gpu=gpu,phases=clock.phases,
        permissions=dict(real_inventory_reads=0,real_numerical_reads=0,source_query_reads=0,
            H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_training=0,
            science_authorized_called=False,full_round_started=False,real_P1_started=False),
        original_P0_and_stops_untouched=True,only_unique_fixture_written=True)
    summary_path=c.OUT/'engineering.json';gpu_path=c.OUT/'CUDA-sampling.json'
    c.immutable(summary_path,summary);c.immutable(gpu_path,gpu)
    c.require(c.read(summary_path)==c.clean(summary),'final engineering JSON exact typed readback')
    files=[p for p in c.fs(c.OUT).rglob('*') if p.is_file()
           and c.rel(p) not in {c.rel(c.OUT/'complete.json'),c.rel(c.OUT/'stopped-complete.json')}
           and not p.name.endswith('.tmp')]
    # Bind nested synthetic complete files too; do not omit the audit-only child.
    files.extend([c.CODE/'common.py',c.CODE/'scopes.py',c.CODE/'statistics.py',Path(__file__).absolute()])
    complete=c.OUT/('complete.json' if error is None else 'stopped-complete.json')
    clock._tick=time.monotonic()
    c.seal(complete,files,experiment='PTV1',synthetic_only=True,execution_passed=error is None,
        real_P1_started=False,activity_seconds=clock.activity(),old_stops_preserved=True)
    # Pure readback avoids authenticated-read events mutating the sealed log.
    seal=c.read(complete)
    c.require(seal['passed'] is True and all(_plain_sha(c.ROOT/name)==digest for name,digest in seal['files'].items()),
              'final synthetic complete and every bound artifact independently read back')
    return dict(passed=error is None,error=error,summary=c.descriptor(summary_path),complete=c.descriptor(complete),
        fixture=c.rel(c.OUT),entry_wall_seconds=time.perf_counter()-ENTRY_TICK,
        activity_seconds=clock.activity(),gpu=gpu,real_P1_started=False,new_training=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--child',type=Path)
    args=parser.parse_args()
    if args.child:_child(args.child)
    else:
        result=run();print(json.dumps(c.clean(result),ensure_ascii=False,allow_nan=False),flush=True)
        if not result['passed']:raise SystemExit(1)
