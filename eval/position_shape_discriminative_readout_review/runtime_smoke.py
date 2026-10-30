"""Standard-library-only PSD1 runtime/capability smoke on isolated fixtures.

Extracts the actually executing immutable Clock class and two capability
functions.  No Torch import, model/tensor load, real query, worker ledger or
worker stop write is available.  Simulated time/budget is never experiment
activity.  The real running worker independently charges this brief review.
"""
from pathlib import Path
import ast
import contextlib
import hashlib
import json
import os
import threading
import time as real_time
import types
import uuid


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
DEST = RUN/'verification/runtime-smoke.json'
WORK = RUN/'verification/runtime-smoke-work'
SCRIPT = Path(__file__).resolve()
START = real_time.perf_counter()


def require(ok, message):
    if not bool(ok):
        raise RuntimeError(message)


def deadline():
    require(real_time.perf_counter()-START < 28., 'Runtime smoke finite wall budget exhausted')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def write(path, value):
    path = Path(path).resolve()
    require(path.is_relative_to(WORK), 'Smoke writer cannot touch the worker namespace')
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('x',encoding='utf-8',newline='\n') as handle:
        json.dump(value,handle,sort_keys=True,indent=2,allow_nan=False)
        handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
    os.replace(tmp,path)


class SimTime:
    def __init__(self):
        self.now=100.; self.sequence=0
    def perf_counter(self): return self.now
    def time(self): return 1793000000.+self.now
    def time_ns(self):
        self.sequence += 1
        return int(self.time()*1e9)+self.sequence
    def advance(self,seconds): self.now += float(seconds)


class BudgetStop(RuntimeError):
    pass


def expect(call, error_type, fragment):
    try:
        call()
    except error_type as exc:
        require(fragment in str(exc),'Unrelated smoke error: '+str(exc))
        return dict(passed=True,error_type=type(exc).__name__,error=str(exc))
    raise RuntimeError('Expected smoke rejection missing: '+fragment)


def extract_clock(runtime_path, manifest):
    tree=ast.parse(runtime_path.read_text(encoding='utf-8-sig'))
    selected=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Clock']
    require(len(selected)==1,'Executing snapshot has one Clock')
    sim=SimTime(); common=types.SimpleNamespace(_CLOCK=None,SOURCE_MANIFEST=None)
    namespace=dict(Path=Path,time=sim,threading=threading,contextlib=contextlib,os=os,
                   ROOT=ROOT,OUT=WORK,sha=sha,read=read,write=write,rel=rel,
                   common=common,require=require,BudgetStop=BudgetStop,READS=[])
    def checked(path,digest,purpose):
        require(sha(path)==digest,'Smoke strict codecheck mismatch: '+purpose)
        return path
    namespace['checked']=checked
    def progress(name,**meta):
        common._CLOCK.guard()
        write(namespace['OUT']/'progress.json',dict(stage=name,**meta))
    namespace['progress']=progress
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),
                 str(runtime_path),'exec'),namespace)
    return namespace,sim,namespace['Clock']


def runtime_cases(runtime_path):
    fixture=WORK/'fixture.txt'; fixture.write_text('PSD1 runtime smoke fixture\n',encoding='utf-8')
    manifest=WORK/'synthetic-manifest.json'
    write(manifest,dict(snapshot_files={rel(fixture):sha(fixture)},synthetic_only=True))
    manifest_hash=sha(manifest)
    ns,sim,Clock=extract_clock(runtime_path,manifest); result={}
    # A successful phase, exact accounting readback, immutable access receipt.
    ns['OUT']=WORK/'normal'
    write(ns['OUT']/'cost-ledger.json',dict(activity_seconds=2.,stages=[dict(stage='synthetic-inherited',seconds=2.,status='complete')]))
    c=Clock(sim.perf_counter(),manifest); c.start()
    concurrent=expect(lambda:Clock(sim.perf_counter(),manifest),RuntimeError,'Unclosed PSD1 session')
    with c.phase('synthetic-success',synthetic_only=True):
        ns['READS'].append(dict(purpose='synthetic-metadata',synthetic_only=True))
        sim.advance(4.5)
    close=c.finish('complete')
    ledger=read(ns['OUT']/'cost-ledger.json'); active=read(ns['OUT']/'active-session.json')
    stage=read(next((ns['OUT']/'stages').glob('*.json')))
    access=read(ROOT/stage['access_log'])
    require(ledger['activity_seconds']==6.5==sum(row['seconds'] for row in ledger['stages'])
            and active['status']=='complete' and active['activity_seconds']==6.5
            and read(close)['activity_seconds']==6.5,'Synthetic successful close/readback accounting')
    require(stage['passed'] and access['status']=='complete' and len(access['reads'])==1
            and sha(ROOT/stage['access_log'])==stage['access_sha256'] and not ns['READS'],
            'Synthetic success stage/access receipt binding')
    result['normal']=dict(passed=True,simulated_activity_seconds=6.5,unclosed_session_rejected=concurrent)
    deadline()
    # Original exception is retained in a stop and access log; a closed ledger
    # may be inherited by an explicitly initiated new synthetic Clock.
    ns['OUT']=WORK/'failure'
    c=Clock(sim.perf_counter(),manifest); c.start()
    try:
        with c.phase('synthetic-failure',synthetic_only=True):
            ns['READS'].append(dict(purpose='synthetic-failed-metadata',synthetic_only=True))
            sim.advance(1.25)
            raise ValueError('bounded synthetic failure')
    except ValueError as exc:
        require(str(exc)=='bounded synthetic failure','Synthetic phase preserves primary error')
    else:
        raise RuntimeError('Synthetic phase swallowed its error')
    c.finish('stopped')
    stops=sorted((ns['OUT']/'stops').glob('*.json')); require(len(stops)==1,'One synthetic failure stop')
    stop=read(stops[0]); stage=read(next((ns['OUT']/'stages').glob('*.json')))
    require(stop['type']=='ValueError' and stop['error']=='bounded synthetic failure'
            and not stage['passed'] and read(ROOT/stage['access_log'])['status']=='stopped',
            'Synthetic failure stop/stage/access preserved')
    inherited=Clock(sim.perf_counter(),manifest); inherited.start(); sim.advance(.5); inherited.finish('complete')
    ledger=read(ns['OUT']/'cost-ledger.json')
    require(ledger['activity_seconds']==1.75==sum(v['seconds'] for v in ledger['stages'])
            and stops[0].is_file(),'Synthetic recovery inherits old stopped activity')
    result['failure']=dict(passed=True,simulated_activity_seconds=1.75,
        original_stop_retained=True,access_log_retained=True,recovery_is_synthetic=True)
    deadline()
    # Exact reserve/admission policy: 3480 seconds is the work threshold,
    # while the hard ceiling remains 3600.  No real waiting is performed.
    ns['OUT']=WORK/'budget'; c=Clock(sim.perf_counter(),manifest); c.start()
    c.admission(3479.)
    admission=expect(lambda:c.admission(3480.),BudgetStop,'admission exceeds')
    sim.now=c.started+3479.; c.guard(); c.admission(0.)
    sim.now=c.started+3480.
    guard=expect(c.guard,BudgetStop,'120-second closeout reserve')
    c.finish('stopped')
    require(read(ns['OUT']/'cost-ledger.json')['activity_seconds']==3480.
            and read(ns['OUT']/'active-session.json')['status']=='stopped',
            'Synthetic budget stop can close and read back')
    result['budget']=dict(passed=True,simulated_activity_seconds=3480.,
        hard_seconds=3600.,reserve_seconds=120.,admission=admission,guard=guard)
    deadline()
    ns['OUT']=WORK/'explicit-stop'; c=Clock(sim.perf_counter(),manifest); c.start()
    (ns['OUT']/'STOP').write_text('synthetic only\n',encoding='utf-8')
    explicit=expect(c.guard,RuntimeError,'explicit stop requested'); c.finish('stopped')
    result['explicit_stop']=dict(passed=True,rejection=explicit)
    ns['OUT']=WORK/'checkpoint-error'; c=Clock(sim.perf_counter(),manifest); c.start()
    c.error='synthetic checkpoint error'
    failure=expect(c.guard,RuntimeError,'PSD1 checkpoint failed'); c.finish('stopped')
    result['checkpoint_error']=dict(passed=True,rejection=failure)
    require(sha(manifest)==manifest_hash,'Synthetic manifest remained unchanged')
    return result,manifest_hash


def capability_cases(capability_path, p0_contract):
    tree=ast.parse(capability_path.read_text(encoding='utf-8-sig'))
    names={'registered_source','source_query'}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    require({n.name for n in nodes}==names,'Executing snapshot capability definitions')
    counts={'checked':0,'dataset':0,'raw_payload':0}
    def sentinel(*args,**kwargs):
        counts['checked']+=1
        raise RuntimeError('Unexpected I/O sentinel reached')
    class NoDataset:
        @staticmethod
        def dataset(*args,**kwargs):
            counts['dataset']+=1
            raise RuntimeError('Unexpected Arrow dataset sentinel reached')
    fake=WORK/'source-capabilities'
    ns=dict(Path=Path,ROOT=ROOT,OUT=fake,require=require,contract=lambda:p0_contract,
        checked=sentinel,ds=NoDataset,REPCOLS=[f'x{i:03d}' for i in range(167)],
        POST_COLUMNS=['visit_id']+[f'Z167-POS_x{i:03d}' for i in range(167)],
        LABEL_COLUMNS=['visit_id','content_id','label_id','protocol','is_U'])
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),
                 str(capability_path),'exec'),ns)
    s=p0_contract['source_tasks'][0]
    parent=ns['registered_source'](s)
    tasks=[v['id'] for v in p0_contract['source_tasks'] if v['parent_role_id']==parent['id']]
    require(len(tasks)==2,'P0 authenticated source pair for negative smoke')
    marker=fake/'selection'/parent['id']/'models-complete.json'
    ns['sealed']=lambda path:dict(role_id=parent['id'],source_task_ids=tasks,models=35)
    tests=[dict(case='query_pre_denied',**expect(lambda:ns['source_query'](s,'pre',marker),
        RuntimeError,'only source post/label')),
        dict(case='wrong_role_barrier_denied',**expect(lambda:ns['source_query'](s,'post',fake/'wrong-role.json'),
        RuntimeError,'exact role barrier path')),
        dict(case='incomplete_35_model_barrier_denied',**expect(lambda:ns['source_query'](s,'post',marker),
        RuntimeError,'complete source-candidate/prediction barrier'))]
    require(all(value==0 for value in counts.values()),'Negative capabilities reject before payload I/O')
    return dict(passed=True,tests=tests,sentinels=counts,
        member_source='new authenticated PSD1 P0 contract metadata only',
        source_query_rows_read=0,actual_H_reads=0,target_U_training_numeric_reads=0)


def main():
    require(not DEST.exists() and not WORK.exists(),'Append-only smoke already exists')
    WORK.mkdir(parents=True)
    handoff=read(RUN/'source-handoff.json'); manifest=ROOT/handoff['path']
    require(sha(manifest)==handoff['sha256'],'Executing manifest handoff hash')
    source=read(manifest)
    runtime=ROOT/handoff['snapshot']/'runtime.py'
    capability=ROOT/handoff['snapshot']/'capabilities.py'
    snapshots=source['snapshot_files']
    require(snapshots[rel(runtime)]==sha(runtime) and snapshots[rel(capability)]==sha(capability),
            'Executing snapshot metadata hash')
    before={rel(p):sha(p) for p in [manifest,runtime,capability,RUN/'manifests/contract.json',
                                     RUN/'manifests/seal.json']}
    contract=read(RUN/'manifests/contract.json')
    require(read(RUN/'manifests/seal.json')['sha256']==sha(RUN/'manifests/contract.json'),
            'PSD1 new P0 contract seal')
    cases,fake_sha=runtime_cases(runtime); deadline()
    capabilities=capability_cases(capability,contract); deadline()
    require(all(sha(ROOT/key)==value for key,value in before.items()),
            'All real bound metadata/runtime source remained unchanged')
    result=dict(passed=True,review='PSD1-isolated-standard-library-runtime-smoke-v1',
        synthetic_only=True,actual_wall_seconds=real_time.perf_counter()-START,
        wall_limit_seconds=30.,simulated_time_not_real_activity=True,
        synthetic_work_directory=rel(WORK),synthetic_manifest_sha256=fake_sha,
        current_worker_continues_unchanged=True,worker_ledger_reads=0,worker_ledger_writes=0,
        worker_stop_writes=0,worker_interrupted=False,Torch_imports=0,
        model_loads=0,tensor_loads=0,raw_data_reads=0,real_query_reads=0,
        runtime_cases=cases,capability_negative_cases=capabilities,
        executed_worker_manifest=rel(manifest),executed_worker_manifest_sha256=sha(manifest),
        runtime_snapshot=rel(runtime),runtime_snapshot_sha256=sha(runtime),
        capabilities_snapshot=rel(capability),capabilities_snapshot_sha256=sha(capability),
        script=rel(SCRIPT),script_sha256=sha(SCRIPT),bound_metadata=before)
    deadline()
    temp=DEST.with_name(DEST.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('x',encoding='utf-8',newline='\n') as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)
        handle.write('\n');handle.flush();os.fsync(handle.fileno())
    os.rename(temp,DEST)
    print(json.dumps(dict(passed=True,output=rel(DEST),sha256=sha(DEST),
        actual_wall_seconds=real_time.perf_counter()-START,worker_interrupted=False)))


if __name__=='__main__':
    main()
