"""Finite metadata-only continuation; accounting includes preparation."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT = ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-01'
OLD = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
PRIOR = ROOT/'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1'
ANCHOR = 311842.0729742
ALLOWANCE = 10.
INHERITED = 7609
LOCAL_CAP, WORK_CAP = 1200., 900.
FULL_CAP, ESTIMATE_GATE = 46800, 37440

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def elapsed():
    return ALLOWANCE + time.perf_counter() - ANCHOR

def guard(closeout=False):
    require(not any(n in sys.modules for n in ('numpy','pandas','pyarrow','torch')),
            'Native scientific runtime forbidden')
    require(elapsed() < (LOCAL_CAP if closeout else WORK_CAP), 'Local finite activity cap')
    require(INHERITED + elapsed() < FULL_CAP, 'Inherited cumulative cap')

def absolute(path):
    path = Path(path)
    return Path(os.path.abspath(path if path.is_absolute() else ROOT/path))

def rel(path):
    return absolute(path).relative_to(ROOT).as_posix()

def write(name, obj):
    path = absolute(OUT/name)
    require(path.is_relative_to(OUT), 'Owned output escape')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode('utf-8')
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return dict(path=rel(path),sha256=hashlib.sha256(raw).hexdigest())

def accounting(tail=0):
    charge = math.ceil(elapsed()+tail)
    return dict(inherited_activity_seconds=INHERITED, local_activity_seconds=elapsed(),
        tail_allowance_seconds=tail, conservative_cumulative_charge_seconds=INHERITED+charge,
        remaining_full_seconds=FULL_CAP-INHERITED-charge, full_cap_seconds=FULL_CAP,
        estimate_gate_seconds=ESTIMATE_GATE, local_cap_seconds=LOCAL_CAP,
        local_work_cap_seconds=WORK_CAP, budget_reset=False, full_restart=False,
        training_calls=0, scientific_payload_deserializations=0)

def emit(stage, **values):
    print(json.dumps(dict(stage=stage,elapsed=elapsed(),**values),ensure_ascii=True),flush=True)
