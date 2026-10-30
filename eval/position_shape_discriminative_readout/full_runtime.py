"""PSD1 cumulative 13.5-hour full-run accounting; pilot records stay closed."""
from common import *
import common
from runtime import Clock
HARD,GATE,RESERVE=48600.,38880.,180.

class FullClock(Clock):
    def __init__(self,started,manifest):
        active=OUT/'full/active-session.json'
        if active.exists():require(read(active)['status']!='running','Unclosed full session needs explicit recovery')
        super().__init__(started,manifest)
        require(self.base>=642.8919960999629-1e-8,'PSD1 retains final pilot and closeout costs')
        self.row['stage']='PSD1_full_continuous_activity_'+str(time.time_ns())
    def checkpoint(self):
        with self.lock:
            elapsed=time.perf_counter()-self.started;self.row.update(seconds=elapsed,status=self.status,phase=self.name,last_unix=time.time())
            self.ledger['activity_seconds']=self.base+elapsed;write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,
                activity_seconds=self.base+elapsed,last_unix=time.time(),hard_seconds=HARD,
                gate_seconds=GATE,reserve_seconds=RESERVE,source_manifest=rel(self.manifest),source_sha256=self.digest,
                full_experiment_started=True))
    def guard(self):
        if self.error:raise RuntimeError('PSD1 full checkpoint failed '+self.error)
        if self.activity()>=HARD-RESERVE:raise BudgetStop('PSD1 cumulative 13.5-hour closeout reserve')
        require(not (OUT/'STOP').exists(),'PSD1 explicit STOP')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+RESERVE>=HARD:raise BudgetStop('PSD1 full scope admission exceeds cumulative budget')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();self.codecheck();self.name=name;READS.clear();tick=time.perf_counter();stamp=str(time.time_ns());status='stopped'
        common.progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as exc:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,
                activity_seconds=self.activity(),old_results_preserved=True,**meta));raise
        finally:
            path=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(path,dict(stage=name,status=status,reads=list(READS),full_experiment_started=True,
                H_pre_allowed=False,target_U_training_allowed=False,**meta))
            write(OUT/'full/stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',
                seconds=time.perf_counter()-tick,access_log=rel(path),access_sha256=sha(path),**meta))
            READS.clear();self.checkpoint()

def install(clock):
    def progress(name,**fields):
        clock.guard();value=dict(stage=name,unix=time.time(),activity_seconds=clock.activity(),full_experiment_started=True)
        value.update(canonical(fields));write(OUT/'progress.json',value)
    common.progress=progress
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename and Path(filename).parent==CODE and hasattr(module,'progress'):
            module.progress=progress
    clock.start()

def synthetic(clock):
    for used,cost,expected in [(642.9,100.,True),(48419.,0.,True),(48420.,0.,False),(48400.,100.,False)]:
        require((used+cost+RESERVE<HARD)==expected,'PSD1 full budget arithmetic')
    path=OUT/'full/engineering/canonical-readback.json';write(path,{1:{2:True},'full':True})
    require(read(path)=={'1':{'2':True},'full':True},'PSD1 canonical readback')
    clock.checkpoint();value=read(OUT/'cost-ledger.json')
    require(abs(sum(v['seconds'] for v in value['stages'])-value['activity_seconds'])<1e-6,'PSD1 full ledger identity')
    return dict(passed=True,new_fits=0,H_reads=0)
