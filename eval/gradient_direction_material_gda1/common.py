"""GDA1 bounded pilot runtime, with no tensor or evaluation reader."""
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

ROOT=Path(os.environ.get('GDA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))).absolute()
CODE=Path(__file__).absolute().parent
OUT=ROOT/'outputs/gradient-direction-material-gda1/run-01'
DOC=ROOT/'docs/gradient-direction-material-gda1'
PLAN=ROOT/'plan/GDA1-gradient-direction-material-score-source-plan-20261031.md'
MANIFEST=ROOT/'plan/GDA1_arm_manifest_v1.json'
_clock=None
_events=[]
_lock=threading.RLock()
_hashes={}
_abort_reason=None

def require(ok,message):
    if not bool(ok):raise RuntimeError('GDA1: '+str(message))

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
    if type(value).__name__ in ('NAType','NaTType'):return None
    if hasattr(value,'tolist'):return clean(value.tolist())
    if hasattr(value,'item'):return clean(value.item())
    return value

def data_bytes(value):return (json.dumps(clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))
def atomic(path,data):
    p=fs(path);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('wb') as h:h.write(data);h.flush();os.fsync(h.fileno())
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
    if fs(path).exists():require(fs(path).read_bytes()==raw,'immutable output differs '+rel(path))
    else:atomic(path,raw)

def guard():
    if _abort_reason and _clock and not _clock.closing:raise InterruptedError('GDA1 peer stopped: '+str(_abort_reason))
    if _clock:_clock.guard()
def request_abort(reason):
    global _abort_reason
    _abort_reason=str(reason)
def sha(path):
    h=hashlib.sha256()
    with fs(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):guard();h.update(b)
    return h.hexdigest()
def checked(path,expected,purpose):
    guard();p=fs(path);require(isinstance(expected,str) and len(expected)==64,'explicit expected SHA')
    st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    if key not in _hashes:
        require(sha(p)==expected,'SHA conflict '+rel(path));_hashes[key]=True
        event(operation='opaque_authentication',path=rel(path),expected_sha256=expected,purpose=purpose)
    return p
def auth_json(path,expected,purpose):return read(checked(path,expected,purpose))

def event(**values):
    with _lock:
        row=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(values));_events.append(row)
        if _clock:
            p=fs(OUT/'logs'/(_clock.session+'.jsonl'));p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
    return row
def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True);event(operation='progress',stage=stage,**fields)

def load_module(name,path,expected_sha=None):
    if expected_sha:path=checked(path,expected_sha,'frozen diagnostic module')
    spec=importlib.util.spec_from_file_location(name,fs(path));value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value

class Clock:
    def __init__(self):
        d=read(OUT/'budget/origin.json');self.start=float(d['started_unix']);self.limit=3600.;self.reserve=300.
        self.session=uuid.uuid4().hex;self.closing=False;self.phases=[];self.pilot_start=None;self._tick=time.monotonic()
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('GDA1 cumulative diagnostic reserve/hard budget')
        if self.pilot_start is not None and time.monotonic()-self.pilot_start>=(600. if self.closing else 540.):raise TimeoutError('GDA1 pilot600s local limit with60s closeout reserve')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('GDA1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):write(OUT/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),hard_seconds=self.limit,remaining_seconds=max(0.,self.limit-self.activity()),pilot_active=self.pilot_start is not None,closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();started=time.perf_counter();event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            item=dict(phase=name,seconds=time.perf_counter()-started,**fields);self.phases.append(item);event(operation='phase_end',**item);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields);immutable(path,value);return value
def verify_receipt(path):
    v=read(path);require(v.get('passed') is True,'accepted own diagnostic receipt')
    for name,h in v['files'].items():checked(ROOT/name,h,'own diagnostic member')
    return v
