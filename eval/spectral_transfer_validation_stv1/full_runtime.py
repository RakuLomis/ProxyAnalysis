"""Authorized eight-hour full clock; no relaxation of numerical capabilities."""
from common import *
import common,runtime
HARD=28800.;GATE=23040.;RESERVE=120.

class FullClock(runtime.Clock):
    def __init__(self,started,manifest):
        p=OUT/'full/active-session.json'
        if fs(p).exists():require(read(p)['status']!='running','STV1 unclosed full execution')
        super().__init__(started,manifest)
        require(self.base>=1607.4612821000435-1e-8,'STV1 full inherits all pilot activity')
        self.row['stage']='STV1_full_continuous_'+str(time.time_ns())
    def checkpoint(self):
        with self.lock:
            self.row.update(seconds=time.perf_counter()-self.started,status=self.status,phase=self.phase_name)
            self.ledger['activity_seconds']=self.base+self.row['seconds'];write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.phase_name,activity_seconds=self.ledger['activity_seconds'],
                hard_seconds=HARD,gate_seconds=GATE,reserve_seconds=RESERVE,last_unix=time.time(),source_manifest=rel(self.manifest),source_sha256=self.source_sha,
                full_experiment_started=True,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0))
    def guard(self):
        if self.error:raise RuntimeError('STV1 full accounting failure '+self.error)
        if self.activity()>=HARD-RESERVE:raise BudgetStop('STV1 eight-hour cumulative closeout reserve')
        require(not fs(OUT/'STOP').exists(),'STV1 explicit STOP')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+RESERVE>=HARD:raise BudgetStop('STV1 full scope admission exceeds budget')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();checked(self.manifest,self.source_sha,'STV1 full executing snapshot')
        for p,d in read(self.manifest)['snapshot_files'].items():checked(ROOT/p,d,'STV1 immutable full source')
        self.phase_name=name;READS.clear();stamp=str(time.time_ns());tick=time.perf_counter();status='stopped';common.progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as exc:
            import traceback
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,traceback=traceback.format_exc(),
                activity_seconds=self.activity(),**meta));raise
        finally:
            access=OUT/'access-logs'/(name+'-'+stamp+'.json')
            queries=[r for r in READS if str(r.get('purpose','')).startswith('STV1-source-query-')]
            write(access,dict(stage=name,status=status,reads=list(READS),full=True,actual_H_reads=0,source_query_pre_reads=0,
                target_U_training_numeric_reads=0,query_authorized_reads=len(queries),query_authorized_rows=sum(r.get('rows',0) for r in queries),
                source_query_post_packages=sum('source-query-post-' in r.get('purpose','') for r in queries),
                source_query_label_packages=sum('source-query-label-' in r.get('purpose','') for r in queries),**meta))
            write(OUT/'full/stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',seconds=time.perf_counter()-tick,
                access_log=rel(access),access_sha256=sha(access),**meta));READS.clear();self.checkpoint()
    def finish(self,status):
        self.stop.set();self.thread.join(timeout=2);self.status=status;self.checkpoint()
        p=OUT/'budget-snapshots'/('full-closed-'+str(time.time_ns())+'.json')
        write(p,dict(passed=True,status=status,activity_seconds=self.ledger['activity_seconds'],hard_seconds=HARD,gate_seconds=GATE,reserve_seconds=RESERVE,
            source_manifest=rel(self.manifest),source_sha256=self.source_sha,stages=self.ledger['stages']));return p

def install(clock):
    def progress(stage,**fields):
        clock.guard()
        for k in ['actual_H_reads','target_U_training_numeric_reads','source_query_pre_reads']:
            require(fields.get(k,0)==0,'STV1 forbidden full read '+k)
        value=dict(stage=stage,pid=os.getpid(),activity_seconds=clock.activity(),unix=time.time(),full_experiment_started=True,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
        value.update(canonical(fields));value['full_experiment_started']=True;write(OUT/'progress.json',value)
    common.progress=progress
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename and Path(filename).parent==CODE and hasattr(module,'progress'):module.progress=progress
    clock.start()
