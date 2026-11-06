"""KTA1 bounded orchestration primitives; no scientific readers or imports."""
from __future__ import annotations
import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import stat
import sys
import threading
import time
import uuid

ROOT=Path(os.environ.get('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))).absolute()
CODE=Path(__file__).absolute().parent
OUT=ROOT/os.environ.get('KTA1_OUTPUT_RELATIVE','outputs/n-slot-loss-smoothing-nls1/run-01')
DOC=ROOT/os.environ.get('KTA1_DOCUMENT_RELATIVE','docs/n-slot-loss-smoothing-nls1')
PLAN=ROOT/'plan/NLS1-generated-slot-loss-smoothing-A1-plan-20261104.md'
CC1=ROOT/'outputs/context-conditional-channel-20261019/run-01'
MFP_SOURCE_FULL=ROOT/'outputs/material-local-readout-mfp1/run-03/full-r3'
MUR_FULL=ROOT/'outputs/material-utility-reference-mur1/run-01/full'
CMB1=ROOT/'outputs/conditional-mean-bias-20261025/run-01'
START='2026-11-02T16:50:34.166568+08:00'
_clock=None
_events=[]
_hashes={}
_lock=threading.RLock()
_directory_lock=threading.RLock()
_immutable_lock=threading.RLock()
_abort_reason=None

def require(ok,message):
    if not bool(ok):raise RuntimeError('KTA1: '+str(message))

def fs(path):
    name=str(Path(path).absolute())
    if os.name=='nt' and not name.startswith('\\\\?\\'):
        name='\\\\?\\UNC\\'+name[2:] if name.startswith('\\\\') else '\\\\?\\'+name
    return Path(name)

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

def _write_path(path):
    """Canonical workspace destination; this never changes ACLs or follows links."""
    name=os.fspath(path)
    if name.startswith('\\\\?\\UNC\\'):name='\\\\'+name[8:]
    elif name.startswith('\\\\?\\'):name=name[4:]
    result=Path(os.path.abspath(name));root=Path(os.path.abspath(str(ROOT)))
    require(result.is_relative_to(root),'write destination must stay inside the workspace')
    return result

def _tree_check(path,*,directory):
    root=Path(os.path.abspath(str(ROOT)));target=_write_path(path)
    chain=[root]
    for part in target.relative_to(root).parts:chain.append(chain[-1]/part)
    for i,current in enumerate(chain):
        try:info=fs(current).lstat()
        except FileNotFoundError:break
        reparse=bool(getattr(info,'st_file_attributes',0)&0x400) or stat.S_ISLNK(info.st_mode)
        require(not reparse,'workspace write refuses an existing reparse/symbolic-link path')
        must_be_dir=directory or i<len(chain)-1
        if must_be_dir:require(stat.S_ISDIR(info.st_mode),'workspace directory conflicts with an existing file')
        else:require(not stat.S_ISDIR(info.st_mode),'workspace file destination conflicts with an existing directory')
    return target

def _transient_directory_error(exc):
    # Retry only the observed Windows missing-path/access-denied conditions.
    # Persistent denial is still raised after the finite retry budget.
    return isinstance(exc,OSError) and getattr(exc,'winerror',None) in (3,5)

def _directory_visible(path):return fs(path).is_dir()

def ensure_directory(directory):
    """Serialize recursive setup and retry transient Win3/5, at most eight tries.

    Controllers call this before publishing a worker batch. Atomic writes also
    call it defensively; validation rejects escapes, files and existing links.
    No logging or budget checkpoint is recursively invoked while holding this
    lock, since checkpoints themselves use atomic writes.
    """
    target=_write_path(directory)
    with _directory_lock:
        for attempt in range(8):
            try:
                _tree_check(target,directory=True)
                fs(target).mkdir(parents=True,exist_ok=True)
                _tree_check(target,directory=True)
                if not _directory_visible(target):
                    missing=FileNotFoundError(2,'directory not visible after setup',str(target));missing.winerror=3
                    raise missing
                return fs(target)
            except OSError as exc:
                if not _transient_directory_error(exc) or attempt==7:raise
                time.sleep(.025*(attempt+1))

def atomic(path,payload):
    target=fs(_write_path(path));ensure_directory(target.parent);_tree_check(target,directory=False)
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

def write(path,value):atomic(path,data_bytes(value))
def immutable(path,value):
    raw=data_bytes(value)
    with _immutable_lock:
        target=fs(_tree_check(path,directory=False))
        if target.exists():require(target.read_bytes()==raw,'immutable bytes differ '+rel(path))
        else:atomic(target,raw)

def guard():
    if _abort_reason and _clock and not _clock.closing:raise InterruptedError('KTA1 peer stop: '+_abort_reason)
    if _clock:_clock.guard()

def request_abort(reason):
    global _abort_reason
    _abort_reason=str(reason)

def sha(path):
    h=hashlib.sha256()
    with fs(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):guard();h.update(chunk)
    return h.hexdigest()

def descriptor(path):return dict(path=rel(path),sha256=sha(path))

def checked(path,expected,purpose):
    guard();require(isinstance(expected,str) and len(expected)==64,'explicit inherited SHA')
    p=fs(path);st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns,expected)
    with _lock:
        if key not in _hashes:
            require(sha(p)==expected,'SHA mismatch '+rel(path));_hashes[key]=True
            event(operation='opaque_authentication',path=rel(path),sha256=expected,purpose=purpose,numerical=False)
    return p

def auth_json(path,expected,purpose):
    value=read(checked(path,expected,purpose))
    event(operation='authenticated_metadata_read',path=rel(path),purpose=purpose,numerical=False)
    return value

def load_module(name,path,expected_sha=None):
    if expected_sha:path=checked(path,expected_sha,'certified pure module')
    spec=importlib.util.spec_from_file_location(name,fs(path));module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

def event(**fields):
    with _lock:
        item=dict(sequence=len(_events)+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),**clean(fields));_events.append(item)
        if _clock:
            p=fs(OUT/'logs'/(_clock.session+'.jsonl'));ensure_directory(p.parent)
            with p.open('a',encoding='utf8') as stream:stream.write(json.dumps(item,ensure_ascii=False,allow_nan=False)+'\n');stream.flush()
    return item

def progress(stage,**fields):
    print(json.dumps(clean(dict(stage=stage,**fields)),ensure_ascii=False),flush=True)
    event(operation='progress',stage=stage,**fields)

def initialize(clock):
    global _clock
    _clock=clock;ensure_directory(OUT);ensure_directory(DOC)

def origin():
    value=dict(passed=True,experiment='KTA1',started_iso=START,
        started_unix=dt.datetime.fromisoformat(START).timestamp(),pre_origin_conservative_charge_seconds=30,
        inherited_activity_seconds=0,independent_experiment=True,waiting_counts_as_activity=False,
        budget_authorization_pending=True,full_round_authorized=False,actual_H_allowed=False,
        actual_H_pre_allowed=False,source_query_pre_allowed=False,target_U_training_numeric_allowed=False)
    immutable(OUT/'budget/origin.json',value)
    return value

def science_authorized():
    if os.environ.get('KTA1_EXECUTION_STAGE')=='source-full':
        path=OUT/'budget/source-full-authorization.json'
        require(fs(path).exists(),'source-full requires explicit cumulative budget authority')
        value=read(path)
        require(value.get('passed') is True and value.get('stage')=='source-full'
            and value.get('source_tasks')==120 and value.get('full_round_authorized') is True
            and value.get('actual_H_allowed') is False and value.get('actual_H_pre_allowed') is False
            and value.get('source_query_pre_allowed') is False and value.get('target_U_training_numeric_allowed') is False,
            'source-full scope, never actual H/query-pre/target U')
        return value
    path=OUT/'budget/pilot-authorization.json'
    require(fs(path).exists(),'real numerical pilot awaits explicit bounded budget authorization')
    value=read(path)
    require(value.get('passed') is True and value.get('real_pilot_authorized') is True,
        'positive pilot-only scientific authority')
    return value

class Clock:
    def __init__(self):
        o=read(OUT/'budget/origin.json');self.start=float(o['started_unix'])
        self.precharge=float(o['pre_origin_conservative_charge_seconds']);self.inherited=0.
        self.session='kta1-'+uuid.uuid4().hex;self.closing=False;self.phases=[];self._tick=time.monotonic()
        self.limit=None;self.reserve=300.
        authorization=OUT/'budget/pilot-authorization.json'
        if fs(authorization).exists():
            a=read(authorization);self.limit=float(a['hard_seconds']);self.reserve=float(a['closeout_reserve_seconds'])
    def activity(self):return max(0.,time.time()-self.start)+self.precharge
    def guard(self):
        if self.limit is not None and self.activity()>=(self.limit if self.closing else self.limit-self.reserve):
            raise TimeoutError('KTA1 cumulative pilot budget/reserved closeout')
        if fs(OUT/'control/stop-request.json').exists():raise InterruptedError('KTA1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        write(OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,activity_seconds=self.activity(),
            hard_seconds=self.limit,closeout_reserve_seconds=self.reserve,budget_authorization_pending=self.limit is None,
            remaining_seconds=None if self.limit is None else max(0.,self.limit-self.activity()),
            closing=self.closing,full_round_authorized=False))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();started=time.perf_counter();event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            item=dict(phase=name,seconds=time.perf_counter()-started,**fields);self.phases.append(item)
            event(operation='phase_end',**item);self.checkpoint(name+'-end')

def seal(path,files,**fields):
    value=dict(passed=True,files={rel(p):sha(p) for p in files},**fields);immutable(path,value);return value

def verify_receipt(path):
    value=read(path);require(value.get('passed') is True,'positive sealed receipt')
    for name,h in value['files'].items():checked(ROOT/name,h,'sealed member readback')
    return value

# KSI1 has an independent pilot authority; no inherited full-run capability.
def science_authorized():
    value=read(OUT/'budget/authorization.json')
    require(value.get('passed') is True and value.get('pilot_authorized') is True
        and value.get('source_tasks')==120 and value.get('pilot_tasks')==12
        and value.get('pilot_hard_seconds')==3600 and value.get('new_method_training_allowed') is False,
        'explicit KSI1 fixed12 source-only pilot')
    for field in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        require(value.get(field) is False,'closed KSI1 capability '+field)
    return value


# NLS1 has independent pilot-only training authority.
def science_authorized():
    value=read(OUT/'budget/authorization.json')
    require(value.get('passed') is True and value.get('experiment')=='NLS1'
        and value.get('pilot_authorized') is True and value.get('pilot_tasks')==12
        and value.get('source_tasks')==120 and value.get('new_LR_limit')==36
        and value.get('full_round_authorized') is False
        and value.get('source_query_allowed') is False
        and value.get('pilot_hard_seconds')==3600, 'independent NLS1 fixed12 engineering pilot')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed','historical_predictions_decode_allowed'):
        require(value.get(key) is False,'closed NLS1 pilot capability '+key)
    return value


# The full stage has a separate source-only authority; pilot records are immutable.
_nls1_pilot_science_authorized=science_authorized
def science_authorized():
    if os.environ.get('NLS1_EXECUTION_STAGE')!='source-full':return _nls1_pilot_science_authorized()
    value=read(OUT/'budget/authorization.json')
    require(value.get('passed') is True and value.get('experiment')=='NLS1'
        and value.get('stage')=='source-full' and value.get('source_tasks')==120
        and value.get('full_round_authorized') is True and value.get('new_fit_limit')==324
        and value.get('reused_fit_count')==36 and value.get('hard_seconds')==14400
        and value.get('conservative_gate_seconds')==11520,'NLS1 independent full-source authority')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        require(value.get(key) is False,'closed NLS1 full capability '+key)
    return value
