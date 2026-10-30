"""Full-RR2 engineering bindings; original scientific function bytes unchanged."""
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time
import control_io
from path_authority import Authority


def install(c,cfg,out):
    c.OUT=Path(out)
    c.DOC=c.ROOT/'docs/task-risk-consistency-control/full-rr2-01'
    c.FULL_CAP_SECONDS=float(cfg['cap_seconds'])
    c.ESTIMATE_GATE_SECONDS=float(cfg['estimate_gate_seconds'])
    c.WORK_STOP_SECONDS=c.FULL_CAP_SECONDS-900.
    c.CLOSEOUT_STOP_SECONDS=c.FULL_CAP_SECONDS-180.
    c.PRIOR_SECONDS=float(cfg['prior_seconds'])
    c.BOOT=float(cfg['anchor_perf'])-float(cfg['prep_allowance_seconds'])
    c._RR2_CONFIG=cfg

    def pure_guard():
        limit=c.CLOSEOUT_STOP_SECONDS if c._PHASE=='closeout' else c.WORK_STOP_SECONDS
        c.require(c.elapsed()<limit,'Cumulative activity cap and retained closeout reserve reached')
        if c._PHASE!='closeout':
            c.require(not c._STOP,'Recorded worker stop')
            c.require(not (c.OUT/'supervision/stop-request.json').exists(),'Supervisor requested safe stop')
    auth=Authority(c.ROOT,pure_guard)
    def absolute(p):
        p=Path(p)
        if not p.is_absolute():p=c.ROOT/p
        return auth.canonical(p)
    def rel(p):return absolute(p).relative_to(c.ROOT).as_posix()
    def path(p):
        p=absolute(p)
        c.require('datasets' not in {x.casefold() for x in p.parts} and
                  p.suffix.lower() not in {'.pcap','.pcapng','.cap'},'Native raw access forbidden')
        n=p.name.casefold()
        c.require(not n.startswith(('h-pre','source-query-pre','target-u','u-training')),
                  'Actual H-pre/query-pre/target-U training values forbidden')
        if n.startswith(('h-','source-query-')):
            c.require(str(p) in getattr(c._READ_CAPABILITY,'paths',set()),'Query/H requires exact barrier capability')
        return p
    def writable(p):
        p=absolute(p)
        c.require(p.is_relative_to(c.OUT) or p.is_relative_to(c.DOC),'New output ownership violation')
        p.parent.mkdir(parents=True,exist_ok=True)
        for component in [p.parent,*p.parent.parents]:
            if component==c.ROOT.parent:break
            c.require(not getattr(component.lstat(),'st_file_attributes',0)&0x400,'Reparse output ancestor')
        return p
    c.rel=rel;c._path=path;c.writable=writable

    publisher=control_io.SnapshotPublisher(c.OUT/'control-snapshots',cfg['run_id'],cfg['worker_id'],guard=pure_guard)
    c._PUBLISHER=publisher;c._PATH_AUTHORITY=auth
    c._RR2_LAST_PROGRESS={}
    def ledger(stage):
        # Do not call c.guard here: guard -> heartbeat -> publisher must not recurse.
        pure_guard()
        state=dict(phase=c._PHASE,stop_status='closing' if c._PHASE=='closeout' else 'running',
            cumulative_activity_s=c.elapsed(),new_lr_fits=len(c._FIT_RECORDS),
            accepted_new_lr_fits=c._FIT_ACCEPTED,actually_reused=getattr(c,'_RR2_REPLAYS',0),
            engineering_inventory=192,last_complete_unit=c._RR2_LAST_PROGRESS.get('unit'),
            stage=stage,progress=dict(c._RR2_LAST_PROGRESS),prior_seconds=c.PRIOR_SECONDS,
            cap_seconds=c.FULL_CAP_SECONDS,estimate_gate_seconds=c.ESTIMATE_GATE_SECONDS,
            query_reads=dict(c._QUERY_READS),actual_H_pre_reads=0,target_U_training_numeric_reads=0)
        if publisher.seq==0 or c.elapsed()-c._LAST_LEDGER>=5. or c._PHASE=='closeout':
            publisher.publish(state);c._LAST_LEDGER=c.elapsed()
    def progress(stage,**fields):
        value=dict(fields,stage=stage,phase=c._PHASE,activity_seconds=c.elapsed(),pid=os.getpid(),unix=time.time())
        if 'role_id' in fields:
            value['unit']=str(fields['role_id'])+'|'+str(fields.get('K'))+'|'+str(fields.get('fold'))
        c._RR2_LAST_PROGRESS=value;ledger(stage)
        print(json.dumps(value,ensure_ascii=False,default=c.scalar),flush=True)
    c.ledger=ledger;c.progress=progress;c.note=progress

    def sha(p):
        c.guard();p=path(p);st=p.stat();key=rel(p);sig=(st.st_size,st.st_mtime_ns)
        if key in c._SHA_CACHE and c._SHA_CACHE[key][0]==sig:return c._SHA_CACHE[key][1]
        c.trace('SHA_started',path=key,bytes=st.st_size)
        raw=auth.read(p);digest=hashlib.sha256(raw).hexdigest()
        if key in c._FILES:c.require(c._FILES[key]==digest,'Consumed asset changed: '+key)
        c._SHA_CACHE[key]=(sig,digest);c.trace('SHA_completed',path=key,sha256=digest)
        return digest
    c.sha=sha
    def read_same_json(p):
        p=path(p);key=rel(p);c.trace('JSON_started',path=key)
        raw=auth.read(p)
        if not p.is_relative_to(c.OUT):
            expected=c._ASSETS.get(key,c._FILES.get(key))
            c.require(expected is not None and hashlib.sha256(raw).hexdigest()==expected,'Unpinned historical JSON')
        def invalid(v):raise RuntimeError('Nonfinite JSON constant: '+v)
        value=json.loads(raw.decode('utf-8-sig'),parse_constant=invalid)
        c.trace('JSON_completed',path=key);return value
    c._json=read_same_json

    # Reuse the original initializer; only its execution contract assertions
    # (not role construction or any scientific gate) differ in this namespace.
    holder=sys.modules['_trc1_frozen_sources']
    old_source=next(raw for name,raw in holder.bytes.items() if name.endswith('/task_risk_consistency_control_full_rr1/common.py'))
    node=next(n for n in ast.parse(old_source).body if isinstance(n,ast.FunctionDef) and n.name=='initialize')
    class Interface(ast.NodeTransformer):
        def visit_Constant(self,n):
            if n.value==2906.:return ast.copy_location(ast.Constant(c.PRIOR_SECONDS),n)
            if n.value=='TRC1-full-RR1-supervised-v1':return ast.copy_location(ast.Constant('TRC1-full-RR2-supervised-v1'),n)
            return n
        def visit_Assign(self,n):
            if any(isinstance(v,ast.Name) and v.id=='allowed' for v in n.targets):
                n.value=ast.Set(elts=[ast.Constant(x) for x in ['supervision','preverification',
                    'recovery-contract.json','source-snapshot.json','source-handoff.json','control-snapshots',
                    'registration-input.json','registration-result.json']])
            return self.generic_visit(n)
    node=Interface().visit(node)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
         c.__file__+'#RR2-initializer-interface','exec'),c.__dict__)
    import recovery
    import restore
    recovery.initialize_sources=restore.initialize_sources
    # Registry is execution plumbing. Bind its authenticated JSON leaf to the
    # same verified buffer instead of parsing a second unchecked read_text.
    import registry
    source=next(raw for name,raw in holder.bytes.items() if name.endswith('/task_risk_consistency_control_full_rr1/registry.py'))
    function=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='initialize_historical_sources')
    class JsonLeaf(ast.NodeTransformer):
        def visit_FunctionDef(self,n):
            if n.name=='fetch':
                for sub in n.body:
                    if isinstance(sub,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='value' for t in sub.targets):
                        sub.value=ast.Call(func=ast.Attribute(value=ast.Name(id='c',ctx=ast.Load()),attr='_json',ctx=ast.Load()),
                            args=[ast.Name(id='path',ctx=ast.Load())],keywords=[])
            return self.generic_visit(n)
    function=JsonLeaf().visit(function)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),
         registry.__file__+'#RR2-authenticated-json-leaf','exec'),registry.__dict__)
    return publisher


def adapt_forecast(runner,c):
    """Original protected-rate formula, with only approved budget constants."""
    source=next(raw for name,raw in sys.modules['_trc1_frozen_sources'].bytes.items()
                if name.endswith('/task_risk_consistency_control_full_rr1/runner.py'))
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='budget_forecast')
    class Budget(ast.NodeTransformer):
        def visit_Constant(self,n):
            if n.value==46800.:return ast.copy_location(ast.Constant(c.FULL_CAP_SECONDS),n)
            if n.value==37440.:return ast.copy_location(ast.Constant(c.ESTIMATE_GATE_SECONDS),n)
            if n.value=='Conservative full cumulative estimate exceeds authorized10.4h gate':
                return ast.copy_location(ast.Constant('Conservative full cumulative estimate exceeds newly authorized budget gate'),n)
            return n
    node=Budget().visit(node)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                 runner.__file__+'#RR2-budget-contract','exec'),runner.__dict__)
