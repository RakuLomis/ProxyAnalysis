"""PTV1 bounded diagnostic infrastructure. No data readers or training entry point."""
from __future__ import annotations
import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import threading
import time
import uuid

ROOT=Path(__file__).absolute().parents[2]
CODE=Path(__file__).absolute().parent
OUT=ROOT/'outputs/pseudo-target-rotation-ptv1/run-01'
DOC=ROOT/'docs/pseudo-target-rotation-ptv1'
PLAN=ROOT/'plan/PTV1-pseudo-target-rotation-validation-plan-20261105.md'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
MFP_SOURCE_FULL=ROOT/'outputs/material-local-readout-mfp1/run-03/full-r3'
MUR_FULL=ROOT/'outputs/material-utility-reference-mur1/run-01/full'
CMB1=ROOT/'outputs/conditional-mean-bias-20261025/run-01'
START='2026-11-05T10:48:54+08:00'
_clock=None
_lock=threading.RLock()
_hashes={}
_events=[]
_SESSION=uuid.uuid4().hex

def require(ok,message):
    if not bool(ok):raise RuntimeError('PTV1: '+str(message))

def fs(path):
    value=str(Path(path).absolute())
    if os.name=='nt' and not value.startswith('\\\\?\\'):
        value='\\\\?\\UNC\\'+value[2:] if value.startswith('\\\\') else '\\\\?\\'+value
    return Path(value)

def rel(path):return Path(str(path).removeprefix('\\\\?\\')).absolute().relative_to(ROOT).as_posix()

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(tuple,list,set)):return [clean(v) for v in value]
    if isinstance(value,Path):return str(value)
    if isinstance(value,float):return value if math.isfinite(value) else None
    if hasattr(value,'tolist'):return clean(value.tolist())
    if hasattr(value,'item'):return clean(value.item())
    return value

def data_bytes(value):return (json.dumps(clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf8')
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))

def _destination(path):
    value=Path(str(path).removeprefix('\\\\?\\')).absolute()
    require(value.is_relative_to(ROOT),'write inside workspace')
    require(value.is_relative_to(OUT) or value.is_relative_to(DOC),'PTV1 outputs/documents only')
    current=ROOT
    for part in value.relative_to(ROOT).parts:
        current=current/part
        try:st=fs(current).lstat()
        except FileNotFoundError:break
        require(not stat.S_ISLNK(st.st_mode) and not (getattr(st,'st_file_attributes',0)&0x400),'no reparse write')
    return value

def ensure_directory(path):
    target=_destination(path)
    with _lock:
        for attempt in range(8):
            try:fs(target).mkdir(parents=True,exist_ok=True);return fs(target)
            except OSError as exc:
                if getattr(exc,'winerror',None) not in (3,5) or attempt==7:raise
                time.sleep(.025*(attempt+1))

def atomic(path,payload):
    p=fs(_destination(path));ensure_directory(p.parent)
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
        for attempt in range(8):
            try:os.replace(tmp,p);break
            except PermissionError:
                if attempt==7:raise
                time.sleep(.025*(attempt+1))
    finally:
        if tmp.exists():tmp.unlink()

def write(path,value):atomic(path,data_bytes(value))
def immutable(path,value):
    raw=data_bytes(value)
    with _lock:
        p=fs(path)
        if p.exists():require(p.read_bytes()==raw,'immutable bytes differ '+rel(path))
        else:atomic(path,raw)

def guard():
    if _clock:_clock.guard()

def sha(path):
    h=hashlib.sha256()
    with fs(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):guard();h.update(block)
    return h.hexdigest()

def descriptor(path):return dict(path=rel(path),sha256=sha(path))
def checked(path,expected,purpose):
    require(isinstance(expected,str) and len(expected)==64,'explicit producer digest')
    p=fs(path);st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    with _lock:hit=key in _hashes
    if not hit:
        require(sha(p)==expected,'SHA mismatch '+rel(path))
        with _lock:_hashes[key]=True
        event(operation='opaque_authentication',path=rel(path),sha256=expected,purpose=purpose)
    return p

def auth_json(path,expected,purpose):
    value=read(checked(path,expected,purpose));event(operation='authenticated_metadata_read',path=rel(path),purpose=purpose)
    return value

def canonical(name):
    require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical relative capability')
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name and all(t not in ('.','..') for t in p.parts),'canonical capability')
    return name

def verify_receipt(path):
    value=read(path);require(value.get('passed') is True and isinstance(value.get('files'),dict),'positive producer seal')
    for name,digest in value['files'].items():checked(ROOT/canonical(name),digest,'sealed producer member')
    return value

def load_module(name,path,expected_sha=None):
    if expected_sha:path=checked(path,expected_sha,'certified module')
    spec=importlib.util.spec_from_file_location(name,fs(path));module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

def event(**fields):
    with _lock:
        row=dict(session_id=_SESSION,process_id=os.getpid(),sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(fields));_events.append(row)
        if _clock:
            p=OUT/'access-log.jsonl';ensure_directory(p.parent)
            with fs(p).open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
    return row

def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**fields)

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields);immutable(path,value);return value

def science_authorized():
    value=read(OUT/'budget/authorization.json')
    require(value.get('passed') is True and value.get('experiment')=='PTV1' and value.get('pilot_authorized') is True,
        'PTV1 real numerical pilot requires explicit bounded authority')
    require(value.get('pilot_tasks')==36 and value.get('source_tasks')==360 and value.get('full_round_authorized') is False,
        'PTV1 fixed36 pilot only')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed','source_query_decode_allowed'):
        require(value[key] is False,'closed capability '+key)
    return value

class Clock:
    def __init__(self):
        self.start=dt.datetime.fromisoformat(START).timestamp();self.limit=3600.;self.reserve=300.
        self.closing=False;self.phases=[];self._tick=time.monotonic()
    def activity(self):return max(0.,time.time()-self.start)+30.
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('PTV1 pilot budget/closeout reserve')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('PTV1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        write(OUT/'budget/latest.json',dict(stage=stage,activity_seconds=self.activity(),hard_seconds=self.limit,
            reserve_seconds=self.reserve,closing=self.closing,full_round_authorized=False,
            numerical_pilot_authorization_pending=not fs(OUT/'budget/authorization.json').exists()))
    @contextlib.contextmanager
    def phase(self,name):
        self.guard();t=time.perf_counter();event(operation='phase_start',phase=name);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-t);self.phases.append(row)
            event(operation='phase_end',**row);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;ensure_directory(OUT);ensure_directory(DOC)

