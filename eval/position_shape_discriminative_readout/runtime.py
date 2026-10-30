"""Continuous PSD1 pilot activity, immutable stage receipts and safe closeout."""
from common import *
import common

class Clock:
    def __init__(self,started,manifest):
        self.started=started; self.manifest=Path(manifest); self.digest=sha(self.manifest)
        p=OUT/'cost-ledger.json'; self.ledger=read(p) if p.exists() else dict(activity_seconds=0.,stages=[])
        self.base=float(self.ledger['activity_seconds']); self.status='running'; self.name='startup'
        require(abs(sum(v['seconds'] for v in self.ledger['stages'])-self.base)<1e-6,'PSD1 cumulative ledger sum')
        a=OUT/'active-session.json'
        if a.exists(): require(read(a)['status']!='running','Unclosed PSD1 session needs explicit inspection')
        self.row=dict(stage='PSD1_continuous_activity_'+str(time.time_ns()),seconds=0.,status='running',unix=time.time())
        self.ledger['stages'].append(self.row); self.stop=threading.Event(); self.error=None
        self.lock=threading.RLock(); self.thread=None
    def activity(self): return self.base+time.perf_counter()-self.started
    def checkpoint(self):
        with self.lock:
            elapsed=time.perf_counter()-self.started
            self.row.update(seconds=elapsed,status=self.status,phase=self.name)
            self.ledger['activity_seconds']=self.base+elapsed
            write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,
                activity_seconds=self.base+elapsed,last_unix=time.time(),hard_seconds=3600.,reserve_seconds=120.,
                source_manifest=rel(self.manifest),source_sha256=self.digest,full_experiment_started=False))
    def start(self):
        common._CLOCK=self; common.SOURCE_MANIFEST=self.manifest; self.checkpoint()
        def loop():
            while not self.stop.wait(10.):
                try: self.checkpoint()
                except BaseException as exc: self.error=str(exc); self.stop.set()
        self.thread=threading.Thread(target=loop,daemon=True); self.thread.start()
    def guard(self):
        if self.error: raise RuntimeError('PSD1 checkpoint failed '+self.error)
        if self.activity()>=3480.: raise BudgetStop('PSD1 one-hour cumulative pilot: 120-second closeout reserve')
        require(not (OUT/'STOP').exists(),'PSD1 explicit stop requested')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+120.>=3600.: raise BudgetStop('PSD1 admission exceeds remaining pilot budget')
    def codecheck(self):
        checked(self.manifest,self.digest,'PSD1 execution source manifest')
        for key,value in read(self.manifest)['snapshot_files'].items(): checked(ROOT/key,value,'PSD1 immutable snapshot')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard(); self.codecheck(); self.name=name; READS.clear(); tick=time.perf_counter()
        stamp=str(time.time_ns()); status='stopped'; progress(name+'_running',**meta)
        try:
            yield
            self.guard(); status='complete'
        except BaseException as exc:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,
                activity_seconds=self.activity(),old_results_preserved=True,**meta)); raise
        finally:
            log=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(log,dict(stage=name,status=status,reads=list(READS),actual_H_reads=0,
                target_U_training_numeric_reads=0,**meta))
            write(OUT/'stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',
                seconds=time.perf_counter()-tick,access_log=rel(log),access_sha256=sha(log),**meta))
            READS.clear(); self.checkpoint()
    def finish(self,status):
        self.stop.set()
        if self.thread: self.thread.join(timeout=2)
        self.status=status; self.checkpoint()
        p=OUT/'budget-snapshots'/('closed-'+str(time.time_ns())+'.json')
        write(p,dict(passed=True,status=status,activity_seconds=self.ledger['activity_seconds'],
                     stages=self.ledger['stages'],source_manifest=rel(self.manifest),source_sha256=self.digest))
        return p
