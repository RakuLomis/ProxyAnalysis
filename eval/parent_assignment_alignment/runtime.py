"""Continuous pilot activity accounting, phase audit and safe closeout."""
from common import *
import common
class Clock:
    def __init__(self,started,manifest):
        self.started=started;self.manifest=Path(manifest);self.digest=sha(self.manifest)
        p=OUT/'cost-ledger.json';self.ledger=read(p) if p.exists() else dict(activity_seconds=0.,stages=[])
        self.base=float(self.ledger['activity_seconds']);self.status='running';self.name='startup'
        require(abs(sum(v['seconds'] for v in self.ledger['stages'])-self.base)<1e-6,'Budget cumulative identity')
        a=OUT/'active-session.json'
        if a.exists():require(read(a)['status']!='running','Unclosed session requires explicit recovery')
        self.stop=threading.Event();self.error=None;self.lock=threading.RLock()
        self.row=dict(stage='PAD1_continuous_activity_'+str(time.time_ns()),seconds=0.,status='running',unix=time.time())
        self.ledger['stages'].append(self.row);self.thread=None
    def activity(self):return self.base+time.perf_counter()-self.started
    def checkpoint(self):
        with self.lock:
            elapsed=time.perf_counter()-self.started;self.row.update(seconds=elapsed,status=self.status,phase=self.name)
            self.ledger['activity_seconds']=self.base+elapsed;write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,
                activity_seconds=self.base+elapsed,last_unix=time.time(),pilot_hard_seconds=3600.,reserve_seconds=150.,
                source_manifest=rel(self.manifest),source_sha256=self.digest,full_experiment_started=False))
    def start(self):
        common._CLOCK=self;common.SOURCE_MANIFEST=self.manifest;self.checkpoint()
        def loop():
            while not self.stop.wait(10.):
                try:self.checkpoint()
                except BaseException as e:self.error=str(e);self.stop.set()
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def guard(self):
        if self.error:raise RuntimeError('PAD1 budget checkpoint failure '+self.error)
        if self.activity()>=3450.:raise BudgetStop('PAD1 cumulative one-hour pilot closeout reserve')
        require(not (OUT/'STOP').exists(),'PAD1 explicit stop')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+150.>=3600.:raise BudgetStop('PAD1 scope admission exceeds pilot reserve')
    def codecheck(self):
        checked(self.manifest,self.digest,'Executing PAD1 source manifest')
        for k,v in read(self.manifest)['snapshot_files'].items():checked(ROOT/k,v,'PAD1 immutable snapshot')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();self.codecheck();self.name=name;READS.clear();tick=time.perf_counter()
        progress(name+'_running',**meta);status='stopped';stamp=str(time.time_ns())
        try:
            yield
            self.guard();status='complete'
        except BaseException as e:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,type=type(e).__name__,error=str(e),
                activity_seconds=self.activity(),old_results_preserved=True,**meta));raise
        finally:
            access=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(access,dict(stage=name,status=status,reads=list(READS),actual_H_reads=0,
                H_pre_allowed=False,target_U_training_allowed=False,**meta))
            write(OUT/'stages'/(name+'-'+stamp+'.json'),dict(passed=status=='complete',status=status,
                stage=name,seconds=time.perf_counter()-tick,access_log=rel(access),access_sha256=sha(access),**meta))
            READS.clear();self.checkpoint()
    def finish(self,status):
        self.stop.set()
        if self.thread:self.thread.join(timeout=2)
        self.status=status;self.checkpoint()


