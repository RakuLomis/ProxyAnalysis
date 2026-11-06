"""RFD1 bounded engineering runtime; no historical controller imports."""
from __future__ import annotations
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid

ROOT=Path(os.environ.get('RFD1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2]))).resolve()
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/risk-formulation-decomposition-rfd1/run-01'
DOC=ROOT/'docs/risk-formulation-decomposition-rfd1'
PLAN=ROOT/'plan/RFD1-risk-formulation-decomposition-implementation-plan-20261030.md'
MANIFEST=ROOT/'plan/RFD1_arm_manifest_v1_repo.json'
ARMS=tuple(a['arm'] for a in json.loads(MANIFEST.read_text(encoding='utf-8'))['arms'])
_clock=None
_events=[]
_hashes={}
_lock=threading.RLock()

def require(value,message):
    if not bool(value):raise RuntimeError('RFD1: '+str(message))

def fs(path):
    value=str(Path(path).absolute())
    if os.name=='nt' and not value.startswith('\\\\?\\'):
        value='\\\\?\\UNC\\'+value[2:] if value.startswith('\\\\') else '\\\\?\\'+value
    return Path(value)

def rel(path):
    return Path(str(path).removeprefix('\\\\?\\')).resolve().relative_to(ROOT).as_posix()

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):return [clean(v) for v in value]
    if isinstance(value,Path):return str(value)
    if hasattr(value,'tolist'):return clean(value.tolist())
    if hasattr(value,'item'):return clean(value.item())
    return value

def data_bytes(value):
    return (json.dumps(clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')

def atomic(path,payload):
    target=fs(path);target.parent.mkdir(parents=True,exist_ok=True)
    temporary=target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temporary.open('wb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
        for attempt in range(8):
            try:os.replace(temporary,target);break
            except PermissionError:
                if attempt==7:raise
                time.sleep(.025*(attempt+1))
    finally:
        if temporary.exists():temporary.unlink()

def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))
def write(path,value):atomic(path,data_bytes(value))
def immutable(path,value):
    payload=data_bytes(value)
    if fs(path).exists():require(fs(path).read_bytes()==payload,'unequal immutable '+rel(path))
    else:atomic(path,payload)

def sha(path):
    result=hashlib.sha256()
    with fs(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):result.update(block)
    return result.hexdigest()

def guard():
    if _clock:_clock.guard()

def checked(path,expected,purpose):
    guard();path=fs(path);require(path.is_file(),'missing '+str(path))
    require(isinstance(expected,str) and len(expected)==64,'explicit SHA authority required')
    stat=path.stat();key=(str(path),stat.st_size,stat.st_mtime_ns,expected)
    with _lock:
        if key not in _hashes:
            require(sha(path)==expected,'SHA conflict '+rel(path));_hashes[key]=True
            event(operation='authenticated_file',path=rel(path),sha256=expected,purpose=purpose,numerical=False)
    return path

def auth_json(path,expected,purpose):return read(checked(path,expected,purpose))

def event(**value):
    with _lock:
        row=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(value))
        _events.append(row)
        if _clock:
            path=fs(OUT/'logs'/(_clock.session+'.jsonl'));path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('a',encoding='utf-8') as stream:
                stream.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');stream.flush()
    return row

def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**fields)

class Clock:
    def __init__(self):
        self.start=float(read(OUT/'budget/start.json')['started_unix'])
        self.limit=3600.;self.reserve=180.;self.closing=False;self.phases=[];self.session=uuid.uuid4().hex
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        boundary=self.limit if self.closing else self.limit-self.reserve
        if self.activity()>=boundary:raise TimeoutError('RFD1 pilot activity reserve/hard limit')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('explicit RFD1 safe stop')
    def checkpoint(self,stage):
        write(OUT/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),
            hard_seconds=self.limit,remaining_seconds=self.limit-self.activity(),closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();started=time.perf_counter();event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-started,**fields);self.phases.append(row)
            event(operation='phase_end',**row);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields)
    immutable(path,value);return value

def verify_receipt(path,expected=None):
    value=auth_json(path,expected,'sealed receipt') if expected else read(path)
    require(value.get('passed') is True,'receipt not accepted '+str(path))
    for name,h in value['files'].items():checked(ROOT/name,h,'sealed direct member')
    return value

class Barriers:
    """Only exact global role/arm/visit coverage can unlock later stages."""
    def __init__(self,roles,arms=ARMS):
        self.expected={(r,a) for r in roles for a in arms};self.models=False;self.predictions=False
    def seal_models(self,rows):
        rows=list(rows)
        require(len(rows)==len(self.expected) and set(rows)==self.expected,'complete unique global model set')
        self.models=True
    def allow_post(self):require(self.models,'H-post locked before global model seal')
    def seal_predictions(self,rows,visits):
        self.allow_post();rows=list(rows)
        expected={(r,a,v) for r,a in self.expected for v in visits[r]}
        require(len(rows)==len(expected) and set(rows)==expected,'complete unique global prediction set')
        self.predictions=True
    def allow_labels(self):require(self.models and self.predictions,'H-label locked before global predictions seal')

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],
                        capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    a,b=result.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),utilization=float(a),device_memory_MiB=float(b)))
                except Exception as exc:self.rows.append(dict(unix=time.time(),error=str(exc)))
                self.stop.wait(2.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=4.)
        good=[r for r in self.rows if 'utilization' in r]
        return dict(samples=len(good),utilization_mean=sum(r['utilization'] for r in good)/max(1,len(good)),
            utilization_peak=max([r['utilization'] for r in good] or [0]),
            device_memory_peak_MiB=max([r['device_memory_MiB'] for r in good] or [0]))
