"""MFP1-H1 bounded outer-training pilot runtime; no tensor readers here."""
from __future__ import annotations
import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
import uuid

ROOT=Path(os.environ.get('MFP1_H1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))).absolute()
CODE=Path(__file__).absolute().parent
OUT=ROOT/os.environ.get('MFP1_H1_OUTPUT_RELATIVE','outputs/material-local-readout-mfp1-h1/run-01')
DOC=ROOT/os.environ.get('MFP1_H1_DOCUMENT_RELATIVE','docs/material-local-readout-mfp1-h1')
PLAN=ROOT/'plan/MFP1-H1-fixed-local-readout-outer-validation-implementation-plan-20261102.md'
_clock=None
_events=[]
_hashes={}
_lock=threading.RLock()
_abort_reason=None

def require(ok,message):
    if not bool(ok):raise RuntimeError('MFP1-H1: '+str(message))

def fs(path):
    p=str(Path(path).absolute())
    if os.name=='nt' and not p.startswith('\\\\?\\'):p='\\\\?\\UNC\\'+p[2:] if p.startswith('\\\\') else '\\\\?\\'+p
    return Path(p)

def rel(path):return Path(str(path).removeprefix('\\\\?\\')).absolute().relative_to(ROOT).as_posix()

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):return [clean(v) for v in value]
    if isinstance(value,Path):return str(value)
    if isinstance(value,float):return value if math.isfinite(value) else None
    if hasattr(value,'tolist'):return clean(value.tolist())
    if hasattr(value,'item'):return clean(value.item())
    return value

def data_bytes(value):return (json.dumps(clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))

def atomic(path,payload):
    target=fs(path);target.parent.mkdir(parents=True,exist_ok=True)
    tmp=target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('wb') as handle:handle.write(payload);handle.flush();os.fsync(handle.fileno())
        for attempt in range(8):
            try:os.replace(tmp,target);break
            except PermissionError:
                if attempt==7:raise
                time.sleep(.025*(attempt+1))
    finally:
        if tmp.exists():tmp.unlink()

def write(path,value):atomic(path,data_bytes(value))
def immutable(path,value):
    raw=data_bytes(value)
    if fs(path).exists():require(fs(path).read_bytes()==raw,'immutable output differs '+rel(path))
    else:atomic(path,raw)

def guard():
    if _abort_reason and _clock and not _clock.closing:raise InterruptedError('MFP1 peer stopped: '+str(_abort_reason))
    if _clock:_clock.guard()
def request_abort(reason):
    global _abort_reason
    _abort_reason=str(reason)

def sha(path):
    h=hashlib.sha256()
    with fs(path).open('rb') as handle:
        for chunk in iter(lambda:handle.read(1048576),b''):guard();h.update(chunk)
    return h.hexdigest()

def checked(path,expected,purpose):
    guard();require(isinstance(expected,str) and len(expected)==64,'explicit inherited SHA required')
    p=fs(path);st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    with _lock:
        if key not in _hashes:
            require(sha(p)==expected,'SHA conflict '+rel(path));_hashes[key]=True
            event(operation='opaque_authentication',path=rel(path),sha256=expected,purpose=purpose,numerical=False)
    return p

def auth_json(path,expected,purpose):
    result=read(checked(path,expected,purpose))
    event(operation='authenticated_metadata_read',path=rel(path),purpose=purpose,numerical=False)
    return result

def load_module(name,path,expected_sha=None):
    if expected_sha:path=checked(path,expected_sha,'authenticated mathematical/asset module')
    spec=importlib.util.spec_from_file_location(name,fs(path));module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

def event(**values):
    with _lock:
        item=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(values))
        _events.append(item)
        if _clock:
            p=fs(OUT/'logs'/(_clock.session+'.jsonl'));p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('a',encoding='utf-8') as f:f.write(json.dumps(item,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
    return item

def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**fields)

class Clock:
    def __init__(self):
        origin=read(OUT/'budget/origin.json')
        self.start=float(origin['started_unix']);self.precharge=float(origin.get('pre_origin_conservative_charge_seconds',0))
        self.limit=float(origin['hard_seconds']);self.reserve=float(origin['closeout_reserve_seconds'])
        self.session=uuid.uuid4().hex;self.closing=False;self.phases=[];self._tick=time.monotonic()
    def activity(self):return max(0.,time.time()-self.start)+self.precharge
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('MFP1-H1 independent pilot reserve/hard budget')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('MFP1-H1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        write(OUT/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),hard_seconds=self.limit,
            remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing,pre_origin_conservative_charge_seconds=self.precharge))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();start=time.perf_counter();event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            item=dict(phase=name,seconds=time.perf_counter()-start,**fields);self.phases.append(item)
            event(operation='phase_end',**item);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields);immutable(path,value);return value

def verify_receipt(path):
    value=read(path);require(value.get('passed') is True,'accepted immutable receipt')
    for name,h in value['files'].items():checked(ROOT/name,h,'sealed member readback')
    return value
