"""Explicit Q3 startup, a finite activity clock, and single-writer journals.

No old execution is resumed here.  ``activate`` must be called by a fresh Q3
entry point before constructing readers/models; it does not edit legacy files.
"""
from __future__ import annotations

from datetime import datetime, timezone
import importlib
from pathlib import Path
import sys
import time

from eval.proxytracer_ptt_full import common as c

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/proxytracer-ptt-full/q3/run-01'
OLD = ROOT/'outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1'
START = '2026-11-14T15:57:00+08:00'
OLD_CLOSEOUT_SHA = 'b8e308f202e8fece2a60731cf897a8da7fceefbd0ce3339cdd58ef548fbcef3c'
REQUIRED_RESOURCE = dict(schema='PTT-Q3-resources-v1',new_activity_start=START,
    hard_seconds=21600,reserve_seconds=900,forecast_warning_seconds=17280,
    inherited_activity_seconds=21694,engineering_hard_seconds=3600,
    DOM_hard_seconds=21600,URL_hard_seconds=21600)
_RESOURCE_REF = None


def _read_ref(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},'canonical Q3 artifact reference')
    rel=Path(reference['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in reference['path'],
              'workspace relative Q3 artifact')
    return c.read(ROOT/rel,reference['sha256'])


def _bind_analysis_source():
    """Resolve the repository's src package before importing extractors.

    Package-path setup belongs to this fresh entry point, not a dependency
    reinstall or an in-flight import replacement.  Reject already loaded
    foreign packages rather than silently replacing their module objects.
    """
    source_root=(ROOT/'src').resolve()
    c.require((source_root/'proxy_analysis/__init__.py').is_file(),'local proxy_analysis package exists')
    for name,module in tuple(sys.modules.items()):
        if name!='proxy_analysis' and not name.startswith('proxy_analysis.'):
            continue
        location=getattr(module,'__file__',None)
        c.require(location is not None and Path(location).resolve().is_relative_to(source_root),
                  'refuse already imported foreign proxy_analysis module: '+name)
    value=str(source_root)
    if value not in sys.path:sys.path.insert(0,value)
    module=importlib.import_module('proxy_analysis')
    location=Path(module.__file__).resolve()
    c.require(location.is_relative_to(source_root),'proxy_analysis resolves to this repository src')
    return dict(package='proxy_analysis',source_root=str(source_root),module_file=str(location))


def activate(resource_ref=None):
    """Bind existing PTT helpers once, explicitly, to the authorized new run."""
    global _RESOURCE_REF
    c.require(c.OUT in (OLD,OUT),'Q3 cannot replace an unrelated active run')
    path=OUT/'control/resource-contract.json'
    resource = _read_ref(resource_ref) if resource_ref is not None else c.read(path)
    c.require(all(resource.get(key)==value for key,value in REQUIRED_RESOURCE.items()),
              'exact user-approved Q3 budget, anchor, and mode')
    if resource_ref is None:resource_ref=c.desc(path)
    c.require(ROOT/resource_ref['path']==path,'canonical new Q3 resource contract')
    c.require(abs(c.read(ROOT/'outputs/proxytracer-ptt-full/q2/run-01/closeout/complete.json',OLD_CLOSEOUT_SHA)['activity_seconds']-9340.410492)<1e-6,
              'fixed separately closed historical activity')
    if _RESOURCE_REF is not None:c.require(_RESOURCE_REF==resource_ref,'one immutable Q3 resource binding')
    _bind_analysis_source()
    _RESOURCE_REF=dict(resource_ref)
    c.OUT=OUT
    c.Clock=QClock
    return QClock(resource_ref)


class QClock:
    def __init__(self,resource_ref=None):
        self.resource_ref=dict(resource_ref or _RESOURCE_REF or c.desc(OUT/'control/resource-contract.json'))
        self.policy=_read_ref(self.resource_ref)
        c.require(all(self.policy.get(key)==value for key,value in REQUIRED_RESOURCE.items()),
                  'immutable Q3 resource policy')
        c.require(c.OUT==OUT,'Q3 activate must precede its clock')
        self.closing=False
        self.hard,self.reserve=21600,900
        self.anchor=time.monotonic()
        self.initial=(datetime.now(timezone.utc)-datetime.fromisoformat(START)).total_seconds()
        c.require(self.initial>=0,'new Q3 start precedes this activity')
        self.module=None
        self.module_start=0.
        self.stage='engineering'
        self.events=[]
        self.event_refs=[]
        log=OUT/'control/access-events.json'
        if c.fs(log).exists():
            self.events=c.read(log)
            c.require(isinstance(self.events,list) and all(row['sequence']==i+1 for i,row in enumerate(self.events)),
                      'same-run single writer access event sequence')
        state=OUT/'control/progress-state.json'
        self.progress_count=0
        if c.fs(state).exists():
            saved=c.read(state)
            c.require(saved['resource']==self.resource_ref,'same progress resource')
            _read_ref(saved['last'])
            self.progress_count=saved['sequence']

    def activity(self):
        return self.initial+time.monotonic()-self.anchor

    def combined_activity(self):
        return 21694+self.activity()

    def set_stage(self,stage):
        c.require(stage in ('engineering','business','closeout'),'finite registered Q3 stage')
        self.stage=stage
        return self

    def set_module(self,name):
        c.require(name in ('DOM','URL'),'registered Q3 module')
        path=OUT/'control/modules'/(name+'-start.json')
        if c.fs(path).exists():
            state=c.read(path)
            c.require(state['resource']==self.resource_ref and state['module']==name,'same module budget origin')
            start=state['start_activity']
        else:
            start=0. if name=='DOM' else self.activity()
            c.put(path,dict(resource=self.resource_ref,module=name,start_activity=start))
        c.require(0<=start<=self.activity(),'module cannot restart its activity origin')
        self.module,self.module_start=name,start
        return self

    def guard_engineering(self):
        self.guard()
        if not self.closing and self.activity()>=3600:
            raise TimeoutError('Q3 fixed one-hour engineering limit')

    def guard(self):
        elapsed=self.activity()
        cap=self.hard
        if self.module=='DOM':cap=min(cap,21600)
        if self.module=='URL':cap=min(cap,self.module_start+21600)
        if elapsed>=cap-(0 if self.closing else self.reserve):
            raise TimeoutError('Q3 finite activity/module cap or closeout reserve')
        if not self.closing and self.stage=='engineering' and elapsed>=3600:
            raise TimeoutError('Q3 fixed one-hour engineering limit')
        if c.fs(OUT/'control/stop-request.json').exists() and not self.closing:
            raise InterruptedError('Q3 requested safe stop')

    def event(self,operation,**fields):
        row=dict(fields)
        row.update(sequence=len(self.events)+1,operation=operation,activity_seconds=self.activity(),
                   module=self.module,stage=self.stage)
        self.events.append(row)
        # Persist each observation before returning.  Access events are not
        # reconstructed from files discovered after a crash.
        reference=c.put(OUT/'journals/access'/(f'{row["sequence"]:07d}.json'),row)
        self.event_refs.append(reference)
        c.put(OUT/'control/access-events.json',self.events,replace=True)

    def progress(self,stage,**fields):
        self.progress_count+=1
        row=dict(fields)
        row.update(sequence=self.progress_count,stage=stage,module=self.module,execution_stage=self.stage,
                   activity_seconds=self.activity(),combined_activity_seconds=self.combined_activity(),
                   hard_seconds=self.hard,closeout_reserve=self.reserve,
                   forecast_warning=self.activity()>=17280)
        reference=c.put(OUT/'journals/progress'/(f'{self.progress_count:07d}.json'),row)
        c.put(OUT/'control/progress-state.json',dict(sequence=self.progress_count,last=reference,
                                                   resource=self.resource_ref),replace=True)
        c.put(OUT/'control/progress.json',row,replace=True)
        return reference

    def seal_events(self):
        return c.put(OUT/'control/access-events.json',self.events,replace=True)
