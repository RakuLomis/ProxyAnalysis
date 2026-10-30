"""SPB1 owned, bounded pilot runtime. No historical controller imports."""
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

ROOT = Path(os.environ.get('SPB1_WORKSPACE_ROOT', str(Path(__file__).resolve().parents[2]))).resolve()
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/same-parent-bridge-spb1/run-01'
DOC = ROOT/'docs/same-parent-bridge-spb1'
PLAN = ROOT/'plan/SPB1-same-parent-real-post-bridge-implementation-plan-20261029.md'
OLD = ROOT/'outputs/origin-scatter-calibration-osc1/run-01'
ARMS = ('RR','P-O','G-O','S','BP','BG','BP-REP','MIX-P')
NEW = ('BP','BG','BP-REP','MIX-P')
_clock = None
_lock = threading.RLock()
_events = []
_hashes = {}

def require(ok, message):
    if not bool(ok): raise RuntimeError('SPB1: '+str(message))

def fs(path):
    p=str(Path(path).absolute())
    if os.name=='nt' and not p.startswith('\\\\?\\'):
        p='\\\\?\\UNC\\'+p[2:] if p.startswith('\\\\') else '\\\\?\\'+p
    return Path(p)

def rel(path): return Path(str(path).removeprefix('\\\\?\\')).resolve().relative_to(ROOT).as_posix()

def clean(v):
    if isinstance(v,dict): return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple,set)): return [clean(x) for x in v]
    if isinstance(v,Path): return str(v)
    if hasattr(v,'tolist'): return clean(v.tolist())
    if hasattr(v,'item'): return clean(v.item())
    return v

def data_bytes(v): return (json.dumps(clean(v),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8')

def atomic(path,payload):
    p=fs(path);p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with t.open('wb') as s:s.write(payload);s.flush();os.fsync(s.fileno())
        for k in range(8):
            try:os.replace(t,p);break
            except PermissionError:
                if k==7:raise
                time.sleep(.025*(k+1))
    finally:
        if t.exists():t.unlink()

def write(path,value):atomic(path,data_bytes(value))
def read(path):return json.loads(fs(path).read_text(encoding='utf-8-sig'))

def immutable(path,value):
    payload=data_bytes(value)
    if fs(path).exists():require(fs(path).read_bytes()==payload,'unequal immutable file '+rel(path))
    else:atomic(path,payload)

def sha(path):
    h=hashlib.sha256()
    with fs(path).open('rb') as s:
        for b in iter(lambda:s.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def checked(path,expected,purpose):
    guard();p=fs(path);require(p.is_file(),'missing '+str(path))
    st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    with _lock:
        if key not in _hashes:
            require(sha(p)==expected,'SHA conflict '+rel(path));_hashes[key]=True
            event(operation='authenticated_file',path=rel(path),sha256=expected,purpose=purpose,numerical=False)
    return p

def auth_json(path,expected,purpose):return read(checked(path,expected,purpose))

def event(**value):
    with _lock:
        row=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(value))
        _events.append(row)
        if _clock:
            p=fs(OUT/'logs'/(_clock.session+'.jsonl'));p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('a',encoding='utf-8') as stream:stream.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');stream.flush()
    return row

def progress(stage,**kw):
    print(json.dumps(clean(dict(stage=stage,**kw)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**kw)

def guard():
    if _clock:_clock.guard()

class Clock:
    def __init__(self):
        self.start=read(OUT/'budget/start.json')['started_unix'];self.limit=1800.;self.reserve=120.
        self.session=uuid.uuid4().hex;self.closing=False;self.phases=[]
    def activity(self):return max(0.,time.time()-self.start)
    def guard(self):
        cutoff=self.limit if self.closing else self.limit-self.reserve
        if self.activity()>=cutoff:raise TimeoutError('SPB1 pilot activity reserve/hard limit')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('SPB1 explicit safe stop')
    def checkpoint(self,stage):
        write(OUT/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),
              hard_seconds=self.limit,remaining_seconds=self.limit-self.activity(),closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name,**kw):
        self.guard();start=time.perf_counter();event(operation='phase_start',phase=name,**kw);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-start,**kw);self.phases.append(row)
            event(operation='phase_end',**row);self.checkpoint(name+'-end')

def initialize(clock):
    global _clock
    _clock=clock;OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)

def seal(path,files,**kw):
    names={rel(p):sha(p) for p in files};immutable(path,dict(passed=True,files=names,**kw));return read(path)

def verify_receipt(path,expected=None):
    d=auth_json(path,expected,'receipt') if expected else read(path)
    require(d.get('passed') is True,'unaccepted receipt '+str(path))
    for p,h in d['files'].items():checked(ROOT/p,h,'sealed direct member')
    return d

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],
                        capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    a,b=r.stdout.strip().splitlines()[0].split(',');self.rows.append(dict(unix=time.time(),utilization=float(a),device_memory_MiB=float(b)))
                except Exception as e:self.rows.append(dict(unix=time.time(),error=str(e)))
                self.stop.wait(2.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=4.)
        good=[r for r in self.rows if 'utilization' in r]
        return dict(samples=len(good),utilization_mean=sum(r['utilization'] for r in good)/max(len(good),1),
            utilization_peak=max([r['utilization'] for r in good] or [0]),device_memory_peak_MiB=max([r['device_memory_MiB'] for r in good] or [0]))
