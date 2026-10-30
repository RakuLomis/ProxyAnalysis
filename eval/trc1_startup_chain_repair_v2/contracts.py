"""Startup contracts only; no scientific model, data reader, or training logic."""
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import time

class ContractError(RuntimeError):pass
def require(ok,message):
    if not ok:raise ContractError(message)
def encode(value):return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode('utf-8')
def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data=encode(value)
    with path.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    return hashlib.sha256(data).hexdigest()
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

class Budget:
    def __init__(self,registration,now=time.perf_counter):
        self.registration=registration;self.now=now
        require(registration['prior_activity_seconds']==6473,'Wrong cumulative inherited budget')
        require(registration['full_cap_seconds']==46800 and registration['estimate_gate_seconds']==37440,'Original upper bounds changed')
    def local(self):return self.registration['preparation_allowance_seconds']+self.now()-self.registration['anchor_perf']
    def cumulative(self):return self.registration['prior_activity_seconds']+self.local()
    def guard(self,closeout=False):
        require(self.local()<(self.registration['local_cap_seconds'] if closeout else self.registration['local_work_cap_seconds']),'Repair activity deadline reached')
        require(self.cumulative()<self.registration['full_cap_seconds'],'Original cumulative budget reached')
    def stage(self,seconds):return Stage(seconds,self.now,self.guard)

class Stage:
    def __init__(self,seconds,now=time.perf_counter,global_guard=lambda:None):
        require(math.isfinite(seconds) and seconds>0,'Invalid stage execution allowance')
        self.now=now;self.started=now();self.seconds=seconds;self.global_guard=global_guard
    def elapsed(self):return self.now()-self.started
    def guard(self):
        self.global_guard();require(self.elapsed()<self.seconds,'Stage execution deadline reached')
    def remaining(self):return max(0.,self.seconds-self.elapsed())

def normalize_probe_result(raw):
    """One explicit adapter for historical required_capabilities_passed results."""
    require(isinstance(raw,dict),'Probe result must be object')
    require(type(raw.get('required_capabilities_passed')) is bool,'Missing capability boolean')
    if 'passed' in raw:require(type(raw['passed']) is bool and raw['passed']==raw['required_capabilities_passed'],'Conflicting probe success fields')
    result=dict(raw);result['passed']=raw['required_capabilities_passed']
    return result

def validate_child_result(value,run_id,worker_id):
    require(isinstance(value,dict),'Child output must be object')
    require(value.get('run_id')==run_id and value.get('worker_id')==worker_id,'Foreign child identity')
    require(type(value.get('passed')) is bool and type(value.get('required_capabilities_passed')) is bool,'Uniform child fields required')
    require(value['passed']==value['required_capabilities_passed'],'Inconsistent child result')
    require(value.get('synthetic_only') is True and isinstance(value.get('errors'),list),'Child result contract mismatch')
    return value

def owned_path(root,path):
    """Exact owner boundary for newly created synthetic artifacts only.

    Not a replacement for unverified legacy physical-path authorization.
    No resolve(strict=False) or PermissionError suppression is used here.
    """
    root=Path(os.path.abspath(root));path=Path(path)
    require('..' not in path.parts,'Parent traversal forbidden')
    # Validate original spelling BEFORE Windows abspath can erase trailing dots.
    for part in path.parts:
        if part == path.anchor: continue
        require(':' not in part and not part.endswith((' ','.')),'Ambiguous original Windows output component')
    if not path.is_absolute():path=root/path
    path=Path(os.path.abspath(path))
    require(os.path.commonpath([str(root),str(path)]).casefold()==str(root).casefold(),'Owned output escaped root')
    for part in path.parts[1:]:
        require(':' not in part and not part.endswith((' ','.')),'Ambiguous Windows output component')
    current=root
    for part in [None,*path.relative_to(root).parts]:
        if part is not None:current=current/part
        if current.exists():
            info=current.lstat();require(not (getattr(info,'st_file_attributes',0)&0x400),'Owned fixture path is a reparse point')
    return path

def ensure_empty_directory(root,path):
    path=owned_path(root,path)
    if path.exists():require(path.is_dir() and not any(path.iterdir()),'Output directory exists and is not empty')
    else:path.mkdir(parents=True,exist_ok=False)
    return path

