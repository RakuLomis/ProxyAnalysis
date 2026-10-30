"""RBD1 authorized two-hour full budget; independent closed pilot retained."""
from common import *
import common,runtime
HARD,GATE,RESERVE=7200.,5760.,120.
class FullClock(runtime.Clock):
    def __init__(self,started,manifest):
        p=OUT/'full/active-session.json'
        if fs(p).exists():require(read(p)['status']!='running','RBD1 unclosed full session needs inspection')
        super().__init__(started,manifest)
        require(self.base>=200.30051490000915-1e-8,'RBD1 full inherits pilot report closeout')
        self.row['stage']='RBD1_full_continuous_'+str(time.time_ns())
    def checkpoint(self):
        with self.lock:
            self.row.update(seconds=time.perf_counter()-self.started,status=self.status,phase=self.name)
            self.ledger['activity_seconds']=self.base+self.row['seconds'];write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,activity_seconds=self.ledger['activity_seconds'],
                hard_seconds=HARD,gate_seconds=GATE,reserve_seconds=RESERVE,last_unix=time.time(),source_manifest=rel(self.manifest),source_sha256=self.source_sha,
                full_experiment_started=True))
    def guard(self):
        if self.error:raise RuntimeError('RBD1 full accounting failure '+self.error)
        if self.activity()>=HARD-RESERVE:raise BudgetStop('RBD1 two-hour cumulative closeout reserve')
        require(not fs(OUT/'STOP').exists(),'RBD1 explicit STOP')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+RESERVE>=HARD:raise BudgetStop('RBD1 full scope exceeds cumulative budget')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();checked(self.manifest,self.source_sha,'RBD1 full executing source')
        for p,d in read(self.manifest)['snapshot_files'].items():checked(ROOT/p,d,'RBD1 immutable full snapshot')
        self.name=name;READS.clear();stamp=str(time.time_ns());tick=time.perf_counter();status='stopped';common.progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as exc:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,activity_seconds=self.activity(),**meta));raise
        finally:
            p=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(p,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,target_U_training_allowed=False,full=True,**meta))
            write(OUT/'full/stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',seconds=time.perf_counter()-tick,
                access_log=rel(p),access_sha256=sha(p),**meta));READS.clear();self.checkpoint()
    def finish(self,status):
        self.stop.set();self.thread.join(timeout=2);self.status=status;self.checkpoint()
        p=OUT/'budget-snapshots'/('full-closed-'+str(time.time_ns())+'.json')
        write(p,dict(passed=True,status=status,activity_seconds=self.ledger['activity_seconds'],hard_seconds=HARD,gate_seconds=GATE,reserve_seconds=RESERVE,
            source_manifest=rel(self.manifest),source_sha256=self.source_sha,stages=self.ledger['stages']));return p

def install(clock):
    def progress(stage,**fields):
        clock.guard();write(OUT/'progress.json',dict(stage=stage,activity_seconds=clock.activity(),unix=time.time(),full_experiment_started=True,**canonical(fields)))
    common.progress=progress
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename and Path(filename).parent==CODE and hasattr(module,'progress'):module.progress=progress
    clock.start()
