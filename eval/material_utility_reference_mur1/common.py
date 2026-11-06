"""MUR1 bounded runtime. No evaluation readers or historical controllers."""
from __future__ import annotations
import contextlib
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

ROOT=Path(os.environ.get('MUR1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2]))).resolve()
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/material-utility-reference-mur1/run-01'
DOC=ROOT/'docs/material-utility-reference-mur1'
PLAN=ROOT/'plan/MUR1-material-utility-reference-kl-implementation-plan-20261031.md'
MANIFEST=ROOT/'plan/MUR1_arm_manifest_v1.json'
_clock=None
_events=[]
_hashes={}
_lock=threading.RLock()

def require(ok,message):
    if not bool(ok):raise RuntimeError('MUR1: '+str(message))

def fs(path):
    value=str(Path(path).absolute())
    if os.name=='nt' and not value.startswith('\\\\?\\'):
        value='\\\\?\\UNC\\'+value[2:] if value.startswith('\\\\') else '\\\\?\\'+value
    return Path(value)

def rel(path):return Path(str(path).removeprefix('\\\\?\\')).resolve().relative_to(ROOT).as_posix()

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):return [clean(v) for v in value]
    if isinstance(value,Path):return str(value)
    if hasattr(value,'tolist'):return clean(value.tolist())
    if hasattr(value,'item'):return clean(value.item())
    return value

def data_bytes(value):return (json.dumps(clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))

def atomic(path,payload):
    target=fs(path);target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('wb') as handle:handle.write(payload);handle.flush();os.fsync(handle.fileno())
        for attempt in range(8):
            try:os.replace(temp,target);break
            except PermissionError:
                if attempt==7:raise
                time.sleep(.025*(attempt+1))
    finally:
        if temp.exists():temp.unlink()

def write(path,value):atomic(path,data_bytes(value))
def immutable(path,value):
    payload=data_bytes(value)
    if fs(path).exists():require(fs(path).read_bytes()==payload,'immutable conflict '+rel(path))
    else:atomic(path,payload)

def sha(path):
    result=hashlib.sha256()
    with fs(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1048576),b''):result.update(block)
    return result.hexdigest()

def guard():
    if _clock:_clock.guard()

def checked(path,expected,purpose):
    guard();p=fs(path);require(p.is_file(),'missing file '+str(path))
    require(isinstance(expected,str) and len(expected)==64,'inherited SHA required')
    st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    with _lock:
        if key not in _hashes:
            require(sha(p)==expected,'SHA conflict '+rel(path));_hashes[key]=True
            event(operation='authenticated_file',path=rel(path),sha256=expected,purpose=purpose,numerical=False)
    return p

def auth_json(path,expected,purpose):return read(checked(path,expected,purpose))
def event(**value):
    with _lock:
        row=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(value));_events.append(row)
        if _clock:
            path=fs(OUT/'logs'/(_clock.session+'.jsonl'));path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('a',encoding='utf-8') as handle:handle.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');handle.flush()
    return row

def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**fields)

def load_module(name,path,expected_sha=None):
    if expected_sha:path=checked(path,expected_sha,'certified pure code module')
    spec=importlib.util.spec_from_file_location(name,fs(path));value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value;spec.loader.exec_module(value);return value

class Clock:
    def __init__(self):
        d=read(OUT/'budget/start.json');self.start=float(d['started_unix']);self.limit=3600.;self.reserve=180.
        self.closing=False;self.session=uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic()
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('MUR1 independent pilot cumulative reserve/hard limit')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('MUR1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):write(OUT/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),hard_seconds=self.limit,remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();t=time.perf_counter();event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-t,**fields);self.phases.append(row)
            event(operation='phase_end',**row);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields);immutable(path,value);return value
def verify_receipt(path,expected=None):
    value=auth_json(path,expected,'sealed receipt') if expected else read(path)
    require(value.get('passed') is True,'unaccepted receipt')
    for name,h in value['files'].items():checked(ROOT/name,h,'sealed direct member')
    return value

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    a,b,d,e=map(float,r.stdout.strip().splitlines()[0].split(','));self.rows.append(dict(unix=time.time(),utilization=a,memory_utilization=b,memory_MiB=d,power_W=e))
                except Exception as exc:self.rows.append(dict(unix=time.time(),error=str(exc)))
                self.stop.wait(2.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=4.)
        good=[r for r in self.rows if 'utilization' in r]
        return dict(samples=len(good),utilization_mean=sum(r['utilization'] for r in good)/max(1,len(good)),utilization_peak=max([r['utilization'] for r in good] or [0]),device_memory_peak_MiB=max([r['memory_MiB'] for r in good] or [0]))
