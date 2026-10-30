"""Independent one-hour cumulative RBD1 pilot, preserving prior experiments."""
from common import *
import common
HARD=3600.;RESERVE=120.
class Clock:
    def __init__(self,started,manifest):
        self.started=started;self.manifest=Path(manifest);self.source_sha=sha(manifest)
        self.ledger=read(OUT/'cost-ledger.json') if fs(OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
        self.base=float(self.ledger['activity_seconds']);require(abs(sum(v['seconds'] for v in self.ledger['stages'])-self.base)<1e-6,'RBD1 ledger identity')
        if fs(OUT/'active-session.json').exists():require(read(OUT/'active-session.json')['status']!='running','RBD1 unclosed session must be inspected')
        self.name='startup';self.status='running';self.error=None;self.stop=threading.Event();self.lock=threading.RLock()
        self.row=dict(stage='RBD1_continuous_pilot_'+str(time.time_ns()),seconds=0.,status='running',unix=time.time());self.ledger['stages'].append(self.row)
    def activity(self):return self.base+time.perf_counter()-self.started
    def checkpoint(self):
        with self.lock:
            self.row.update(seconds=time.perf_counter()-self.started,status=self.status,phase=self.name)
            self.ledger['activity_seconds']=self.base+self.row['seconds'];write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,activity_seconds=self.activity(),
                hard_seconds=HARD,reserve_seconds=RESERVE,last_unix=time.time(),source_manifest=rel(self.manifest),source_sha256=self.source_sha,
                full_experiment_started=False))
    def start(self):
        common._CLOCK=self;self.checkpoint()
        def loop():
            while not self.stop.wait(10):
                try:self.checkpoint()
                except BaseException as exc:self.error=str(exc);self.stop.set()
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def guard(self):
        if self.error:raise RuntimeError('RBD1 checkpoint failed: '+self.error)
        if self.activity()>=HARD-RESERVE:raise BudgetStop('RBD1 one-hour pilot closeout reserve')
        require(not fs(OUT/'STOP').exists(),'RBD1 requested STOP')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+RESERVE>=HARD:raise BudgetStop('RBD1 scope admission exceeds one-hour pilot')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();checked(self.manifest,self.source_sha,'RBD1 source manifest')
        for p,d in read(self.manifest)['snapshot_files'].items():checked(ROOT/p,d,'RBD1 immutable snapshot')
        self.name=name;READS.clear();stamp=str(time.time_ns());start=time.perf_counter();status='stopped';progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as exc:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,activity_seconds=self.activity(),**meta));raise
        finally:
            p=OUT/'access-logs'/(name+'-'+stamp+'.json');write(p,dict(stage=name,status=status,reads=list(READS),actual_H_reads=0,
                target_U_training_numeric_reads=0,**meta))
            write(OUT/'stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',seconds=time.perf_counter()-start,
                access_log=rel(p),access_sha256=sha(p),**meta));READS.clear();self.checkpoint()
    def finish(self,status):
        self.stop.set();self.thread.join(timeout=2);self.status=status;self.checkpoint()
        p=OUT/'budget-snapshots'/('closed-'+str(time.time_ns())+'.json')
        write(p,dict(passed=True,status=status,activity_seconds=self.ledger['activity_seconds'],hard_seconds=HARD,reserve_seconds=RESERVE,
            source_manifest=rel(self.manifest),source_sha256=self.source_sha,stages=self.ledger['stages']));return p
