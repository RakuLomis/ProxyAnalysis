"""OSC1 bounded source-only explicit-design readout runtime."""
from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

ROOT = Path(os.environ.get('OSC1_WORKSPACE_ROOT', str(Path(__file__).resolve().parents[2]))).resolve()
CODE = Path(__file__).resolve().parent
OUT = ROOT / 'outputs/origin-scatter-calibration-osc1/run-01'
DOC = ROOT / 'docs/origin-scatter-calibration-osc1'
PLAN = ROOT / 'plan/OSC1-original-coordinate-scatter-calibration-implementation-plan-20261029.md'
PILOT_LIMIT = 3600.
FULL_LIMIT = 3600.
ESTIMATE_GATE = 0.
RESERVE = 120.


def require(ok, message):
    if not bool(ok):
        raise RuntimeError(message)


def fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def rel(path):
    return fs(path).resolve().relative_to(fs(ROOT).resolve()).as_posix()


def sha(path):
    h = hashlib.sha256()
    with fs(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(fs(path).read_text(encoding='utf-8-sig'))


def canonical(value):
    if isinstance(value, dict):
        return {str(k): canonical(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, 'item'):
        return value.item()
    return value


def replace(temp, path):
    last = None
    for i in range(8):
        try:
            os.replace(fs(temp), fs(path))
            return
        except PermissionError as exc:
            last = exc
            time.sleep(.025 * (i + 1))
    raise last


def atomic_bytes(path, value):
    path = fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('wb') as f:
            f.write(value)
            f.flush()
            os.fsync(f.fileno())
        replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def write(path, value):
    atomic_bytes(path, json.dumps(canonical(value), ensure_ascii=False, indent=2,
                                sort_keys=True, allow_nan=False).encode('utf-8'))


def textfile(path, value):
    atomic_bytes(path, value.encode('utf-8'))


def seal(path, files, **info):
    require(not fs(path).exists(), 'OSC1 immutable receipt already exists: ' + str(path))
    record = dict(info, files={rel(p): sha(p) for p in files})
    write(path, record)
    return record


def sealed(path):
    value = read(path)
    for name, expected in value['files'].items():
        require(sha(ROOT / name) == expected, 'OSC1 sealed member mismatch: ' + name)
    return value


class BudgetStop(RuntimeError):
    pass


class Clock:
    def __init__(self, origin, namespace=OUT, now=time.perf_counter):
        self.origin = origin
        self.now = now
        self.namespace = Path(namespace)
        self.ledger = self.namespace / 'budget/ledger.json'
        self.base = float(read(self.ledger)['activity_seconds']) if fs(self.ledger).exists() else 0.
        self.mode = 'pilot'
        self.limit = PILOT_LIMIT
        self.stages = []
        self.finished = False
        self.session_id = uuid.uuid4().hex
        self.active_phase = None

    def activity(self):
        return self.base + max(0., self.now() - self.origin)

    def guard(self):
        if self.activity() >= self.limit - RESERVE:
            raise BudgetStop('OSC1 ' + self.mode + ' cumulative activity safety reserve reached')

    def enter_full(self):
        raise RuntimeError('OSC1 only P0-P2 authorized; full experiment requires user confirmation')

    def checkpoint(self, status, **extra):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        write(self.ledger, dict(session_id=self.session_id, activity_seconds=self.activity(),
                               hard_limit_seconds=self.limit, full_hard_limit_seconds=None,
                               estimate_gate_seconds=None, pilot_limit_seconds=PILOT_LIMIT,full_authorized=False,
                               reserve_seconds=RESERVE, mode=self.mode, status=status,
                               phase=self.active_phase, prior_activity_seconds=self.base,
                               active_session_seconds=max(0., self.now()-self.origin), **extra))

    @contextlib.contextmanager
    def phase(self, name, **identity):
        self.guard()
        self.active_phase = name
        started = self.now()
        self.checkpoint('running', **identity)
        status = 'passed'
        try:
            yield
        except BaseException:
            status = 'stopped'
            raise
        finally:
            row = dict(phase=name, identity=identity, seconds=self.now()-started, status=status,
                       started_activity_seconds=self.base+started-self.origin,
                       ended_activity_seconds=self.activity())
            self.stages.append(row)
            write(self.namespace / 'stages' / (self.session_id + '-' + str(len(self.stages)).zfill(4) + '.json'), row)
            self.active_phase = None
            self.checkpoint(status)

    def finish(self, status):
        self.finished = True
        self.checkpoint(status)
        snapshot = self.namespace / 'budget/snapshots' / (self.session_id + '.json')
        write(snapshot, read(self.ledger))
        return dict(read(self.ledger), snapshot=rel(snapshot))


class AccessLog:
    def __init__(self, out=OUT):
        self.out = Path(out)
        previous = self.out / 'access-log.json'
        self.rows = list(read(previous)['records']) if fs(previous).exists() else []
        self.lock = threading.Lock()

    def __call__(self, row):
        with self.lock:
            self.rows.append(dict(sequence=len(self.rows), **row))

    def flush(self):
        self.out.mkdir(parents=True, exist_ok=True)
        generated=[]
        for path in fs(self.out/'c-loco').glob('*/generated/*/*.tensor-receipt.json'):
            receipt=read(path)
            require(receipt.get('kind')=='OSC1-owned-tensor-v1','OSC1 generation accounting own authority')
            generated.append(dict(path=rel(path),sha256=sha(path),views=32,parents=4))
        write(self.out / 'access-log.json', dict(records=self.rows, events=len(self.rows),
              actual_H_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0,
              new_fits=sum(r.get('operation')=='new_scientific_fit' for r in self.rows),
              source_query_post_events=sum(r.get('operation')=='source_query_post' for r in self.rows),
              source_query_label_events=sum(r.get('operation')=='source_query_label' for r in self.rows),
              new_generations=len(generated),new_C_generated_views=sum(v['views'] for v in generated),
              generation_accounting='accepted own C held-content P/G M8 groups; includes preserved engineering execution',
              generated_receipts=generated))


class Monitor:
    def __init__(self):
        self.samples = []
        self.stop = threading.Event()
        self.thread = None

    def start(self):
        def work():
            while not self.stop.is_set():
                try:
                    flags = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
                    p = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,memory.total',
                                        '--format=csv,noheader,nounits'], capture_output=True, text=True,
                                       timeout=5, **flags)
                    if p.returncode == 0:
                        values = [float(v.strip()) for v in p.stdout.strip().splitlines()[0].split(',')]
                        self.samples.append(dict(time=time.time(),phase=getattr(_CLOCK,'active_phase',None),
                                                 utilization_percent=values[0],
                                                 device_memory_used_MiB=values[1], device_memory_total_MiB=values[2]))
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    pass
                self.stop.wait(1.)
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def finish(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=6)
        use = [x['utilization_percent'] for x in self.samples]
        return dict(samples=len(use), mean_utilization_percent=sum(use)/len(use) if use else None,
                    max_utilization_percent=max(use) if use else None,
                    max_device_memory_MiB=max((x['device_memory_used_MiB'] for x in self.samples), default=None))


def progress(event, **values):
    print(json.dumps(dict(event=event, **canonical(values)), ensure_ascii=False), flush=True)


_CLOCK = None
_CFG = None
KAPPAS = (.25, 1., 4.)


def initialize(clock, cfg=None):
    global _CLOCK, _CFG, np, pd, torch, F
    import numpy as np
    import pandas as pd
    import pyarrow.parquet
    import torch
    import torch.nn.functional as F
    _CLOCK, _CFG = clock, cfg


def contract():
    require(_CFG is not None, 'OSC1 contract must precede numerical source loading')
    return _CFG


def guard():
    require(_CLOCK is not None, 'OSC1 budget must precede scientific operations')
    _CLOCK.guard()


def activity():
    return _CLOCK.activity()


def admission():
    guard()


def device():
    return torch.device('cuda')


def tensor(values, dtype=None):
    if isinstance(values, torch.Tensor):
        return values.to(device=device(), dtype=dtype or torch.float64)
    return torch.as_tensor(np.asarray(values), device=device(), dtype=dtype or torch.float64)


def old_file(path, purpose='OSC1 certified pure numerical source'):
    key = rel(path)
    anchors = contract()['source_anchors']
    require(key in anchors, 'OSC1 numerical source not registered: '+key)
    expected = anchors[key]
    if isinstance(expected, dict):
        expected = expected['sha256']
    require(sha(path)==expected, 'OSC1 original numerical source changed: '+key)
    return fs(path)


def save_frame(frame, path):
    path = fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    frame.to_parquet(temporary, index=False)
    replace(temporary, path)


def save_tensor(value, path):
    path = fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    torch.save(value, temporary)
    replace(temporary, path)


_LOG = None
_HASHED = {}
_OWN_CONTRACT_SHA = None


def set_log(log):
    global _LOG
    _LOG = log


def audit_read(**row):
    if _LOG is not None:
        _LOG(dict(row))


def checked(path, expected, purpose='OSC1 registered input'):
    guard()
    path = fs(path)
    key = (str(path), str(expected), path.stat().st_size, path.stat().st_mtime_ns)
    if key not in _HASHED:
        require(sha(path) == expected, 'OSC1 input SHA mismatch: ' + rel(path))
        _HASHED[key] = True
        audit_read(operation='input_hash',path=rel(path),sha256=expected,purpose=purpose,
                   numerical=False,accepted=True)
    guard()
    return path


def load_tensor(path, expected=None, purpose='OSC1 training tensor'):
    key = rel(path)
    allowed = contract()['numerical_allowlist']
    if fs(path).is_relative_to(fs(OUT)):
        marker = Path(path).with_suffix('.tensor-receipt.json')
        done = sealed(marker)
        require(done['kind']=='OSC1-owned-tensor-v1' and done['contract_sha256']==own_contract_sha()
                and done['files'][key]==expected, 'OSC1 own tensor receipt/contract authority')
        allowed = {key:expected}
    require(key in allowed and (expected is None or expected == allowed[key]),
            'OSC1 tensor outside frozen training allowlist: '+key)
    checked(path, allowed[key], purpose)
    value = torch.load(fs(path),map_location='cuda',weights_only=True)
    audit_read(operation='training_tensor_read',path=key,sha256=allowed[key],
               purpose=purpose,numerical=True,accepted=True)
    return value


def put(path, value, **metadata):
    require(fs(path).is_relative_to(fs(OUT)), 'OSC1 own tensor destination')
    require(not fs(path).exists(), 'OSC1 immutable tensor exists')
    save_tensor(value,path)
    side=Path(path).with_suffix('.json')
    write(side,dict(metadata,sha256=sha(path),contract_sha256=own_contract_sha()))
    seal(Path(path).with_suffix('.tensor-receipt.json'),[path,side],
         kind='OSC1-owned-tensor-v1',contract_sha256=own_contract_sha())


def own_contract_sha():
    global _OWN_CONTRACT_SHA
    if _OWN_CONTRACT_SHA is None:
        _OWN_CONTRACT_SHA=sha(OUT/'contract.json')
    return _OWN_CONTRACT_SHA


def token(prefix, value):
    return hashlib.sha256((str(prefix)+str(value)).encode()).hexdigest()
