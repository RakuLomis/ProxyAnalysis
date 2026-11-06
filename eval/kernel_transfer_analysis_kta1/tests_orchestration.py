"""Bounded, artificial-only startup/handoff/closeout tests; no Torch/data."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import types
try:
    from . import common as live
except ImportError:
    import common as live


def require(value,message):
    if not bool(value):raise RuntimeError('KTA1 synthetic orchestration: '+message)


def _response(value):
    require(isinstance(value,dict) and value.get('passed') is True
            and isinstance(value.get('receipt'),dict)
            and isinstance(value['receipt'].get('path'),str)
            and isinstance(value['receipt'].get('sha256'),str)
            and len(value['receipt']['sha256'])==64
            and type(value.get('new_training')) is int and value['new_training']==0,
            'typed child response is a dict with explicit immutable descriptor')


def run(limit_seconds=20.):
    started=time.perf_counter();require('torch' not in sys.modules,'fresh stdlib-only verification process')
    root=live.OUT/'engineering/orchestration-fixture'
    # Compile a private instance of the production stdlib common. Replacing
    # its module variables never changes live._clock or the global time module.
    name='_kta1_artificial_orchestration_common'
    spec=importlib.util.spec_from_file_location(name,live.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'docs';ticks={'value':100.}
    private.time=types.SimpleNamespace(time=lambda:ticks['value'],monotonic=lambda:ticks['value'],
        perf_counter=lambda:ticks['value'],sleep=lambda _s:None)
    original_live_clock=live._clock
    private.immutable(root/'budget/origin.json',dict(passed=True,started_unix=100.,pre_origin_conservative_charge_seconds=0.))
    denied=False
    try:private.science_authorized()
    except RuntimeError:denied=True
    require(denied,'no scientific work without positive local fixture authorization')
    private.immutable(root/'budget/pilot-authorization.json',dict(passed=True,real_pilot_authorized=True,
        hard_seconds=10.,closeout_reserve_seconds=2.,synthetic_only=True))
    clock=private.Clock();private.initialize(clock)
    require(clock.limit==10. and clock.reserve==2. and clock.activity()==0.,'isolated injected fictional budget')
    payload=dict(passed=True,values=[1,2,3],new_training=0,synthetic_only=True)
    path=root/'metadata/readback.json';private.immutable(path,payload)
    descriptor=private.descriptor(path)
    require(private.auth_json(path,descriptor['sha256'],'synthetic metadata')==payload,'atomic complete typed readback')
    mismatch=False
    try:private.immutable(path,dict(payload,values=[9]))
    except RuntimeError:mismatch=True
    require(mismatch and private.read(path)==payload,'immutable conflict preserves original')
    module=root/'source-snapshots/pure_entry.py'
    source=b'def value():\n    return {"passed": True, "new_training": 0, "value": 7}\n'
    private.atomic(module,source);source_sha=private.sha(module)
    receipt=root/'source-snapshots/execution.json'
    private.immutable(receipt,dict(passed=True,source_path=str(module),source_sha256=source_sha,synthetic_only=True))
    launcher=root/'launcher.py'
    code='''import argparse, hashlib, importlib.util, json, pathlib, sys
p=argparse.ArgumentParser();p.add_argument('--manifest');p.add_argument('--expected');p.add_argument('--bad-fields',action='store_true');a=p.parse_args()
m=json.loads(pathlib.Path(a.manifest).read_text());source=pathlib.Path(m['source_path']);h=hashlib.sha256(source.read_bytes()).hexdigest()
if h != m['source_sha256'] or h != a.expected:
 print(json.dumps({'passed':False,'reason':'frozen_source_mismatch','new_training':0}));raise SystemExit(3)
s=importlib.util.spec_from_file_location('_artificial_entry',source);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);r=v.value()
out={'passed':r['passed'],'new_training':r['new_training'],'receipt':{'path':str(source),'sha256':h},'value':r['value']}
if a.bad_fields:out['receipt']=[str(source),h]
print(json.dumps(out));raise SystemExit(0)
'''
    private.atomic(launcher,code.encode())
    def child(expected,bad=False):
        require(time.perf_counter()-started<limit_seconds-4.,'bounded child launch and cleanup reserve')
        args=[sys.executable,str(launcher),'--manifest',str(receipt),'--expected',expected]
        if bad:args.append('--bad-fields')
        return subprocess.run(args,cwd=str(root),capture_output=True,text=True,encoding='utf8',timeout=3.)
    good=child(source_sha);require(good.returncode==0,'synthetic frozen child starts and exits zero')
    _response(json.loads(good.stdout));bad=child('0'*64)
    require(bad.returncode==3 and json.loads(bad.stdout)['reason']=='frozen_source_mismatch',
            'source handoff rejects a different executed hash before science')
    malformed=child(source_sha,True);rejected=False
    try:_response(json.loads(malformed.stdout))
    except RuntimeError:rejected=True
    require(rejected,'list/dict return-field mismatch rejected explicitly')
    stopped=False
    try:
        with clock.phase('artificial-budget-boundary'):
            private.event(operation='artificial-start',numerical=False,new_training=0)
            ticks['value']=108.1;clock.guard()
    except TimeoutError:stopped=True
    require(stopped and clock.phases and clock.phases[-1]['phase']=='artificial-budget-boundary',
            'safe budget exit still records phase-finally duration')
    clock.closing=True
    clock.guard();clock.checkpoint('artificial-closeout-in-reserve')
    private.event(operation='artificial-safe-exit',numerical=False,new_training=0,original_stop_preserved=True)
    logfile=root/'logs'/(clock.session+'.jsonl');snapshot=root/'audit/log-snapshot.jsonl'
    private.atomic(snapshot,private.fs(logfile).read_bytes())
    logrows=[json.loads(row) for row in private.fs(snapshot).read_text().splitlines()]
    require(logrows[-1]['operation']=='artificial-safe-exit'
        and [x['sequence'] for x in logrows]==list(range(1,len(logrows)+1)),
        'explicit log snapshot is complete and monotone after safe stop')
    require(private.read(root/'budget/latest.json')['closing'] is True,'closeout bookkeeping readback')
    private.seal(root/'complete.json',[path,receipt,module,launcher,snapshot],synthetic_only=True,new_training=0)
    require(private.verify_receipt(root/'complete.json')['passed'],'synthetic complete receipt independently reads back')
    ticks['value']=110.1;hard_denied=False
    try:clock.guard()
    except TimeoutError:hard_denied=True
    require(hard_denied,'cleanup reserve does not disable the hard budget')
    require(live._clock is original_live_clock and 'torch' not in sys.modules,
            'live clock, global stop namespace and native runtime unchanged')
    elapsed=time.perf_counter()-started;require(elapsed<=limit_seconds,'real20-second local test cap')
    result=dict(passed=True,synthetic_only=True,new_training=0,model_loads=0,dataset_payload_reads=0,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
        source_startup_exit_passed=True,source_hash_mismatch_rejected=True,return_type_mismatch_rejected=True,
        atomic_readback_passed=True,immutable_conflict_preserved=True,phase_finally_passed=True,
        safe_budget_exit_passed=True,closeout_reserve_passed=True,hard_limit_still_enforced=True,
        log_snapshot_passed=True,live_clock_unchanged=True,fixture_receipt=live.descriptor(root/'complete.json'),
        real_local_limit_seconds=limit_seconds,real_activity_seconds=elapsed)
    live.immutable(live.OUT/'engineering/orchestration.json',result)
    return result


if __name__=='__main__':print(json.dumps(run(),indent=2))
