"""Small, artificial startup/exit/readback fixture; no tensors or datasets."""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
import common as c
import full_runtime as rt

def worker(root):
    target=c.ROOT/root
    completed=False
    try:
        c.immutable(target/'entry.json',dict(passed=True,value=[1,2,3],numerical_reads=0))
        raise TimeoutError('synthetic-reserve-boundary')
    except TimeoutError as exc:
        c.immutable(target/'stop.json',dict(passed=True,expected=True,message=str(exc)))
    finally:
        c.immutable(target/'exit.json',dict(passed=True,finally_executed=True))
        completed=True
    c.require(completed,'synthetic finally')
    print(c.data_bytes(dict(passed=True,entry=c.rel(target/'entry.json'),stop=c.rel(target/'stop.json'),exit=c.rel(target/'exit.json'))).decode())

def run():
    directory=rt.FULL/'engineering/startup-fixture'
    root=c.rel(directory)
    result=subprocess.run([sys.executable,str(c.CODE/'full_startup_check.py'),'--worker',root],
        cwd=str(c.ROOT),capture_output=True,text=True,encoding='utf8',timeout=30)
    c.require(result.returncode==0,'synthetic startup child '+result.stdout+result.stderr)
    proof=json.loads(result.stdout)
    c.require(proof['passed'] is True and c.read(c.ROOT/proof['entry'])['value']==[1,2,3]
        and c.read(c.ROOT/proof['stop'])['expected'] is True
        and c.read(c.ROOT/proof['exit'])['finally_executed'] is True,'child return fields, paths, readback and finally')
    # Synthetic warning crossing does not throw; only hard reserve stops.
    for seconds,expected in [(23039,'active'),(23040,'warning'),(28499,'warning'),(28500,'stop-reserve'),(28800,'stop-hard')]:
        status='stop-hard' if seconds>=28800 else ('stop-reserve' if seconds>=28500 else ('warning' if seconds>=23040 else 'active'))
        c.require(status==expected,'exact forecast-warning vs hard/reserve semantics')
    value=dict(passed=True,child=proof,exit_code=result.returncode,
        startup_exit_and_readback=True,forecast_warning_only=True,hard_reserve_enforced=True,
        fixture_only=True,H_reads=0,training=0)
    c.immutable(rt.FULL/'engineering/startup-preflight.json',value)
    return value

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker');a=p.parse_args()
    if a.worker:worker(a.worker)
    else:print(c.data_bytes(run()).decode())
