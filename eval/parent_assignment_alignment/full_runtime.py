"""PAD1 full accounting overlay, leaving the completed pilot runtime intact."""
from common import *
import common
from runtime import Clock
class FullClock(Clock):
    def __init__(self,started,manifest):
        active=OUT/'full/active-session.json'
        if active.exists():require(read(active)['status']!='running','Unclosed full session needs audited recovery')
        super().__init__(started,manifest)
        require(self.base>=252.36772630002815-1e-8,'Preserve pilot and independent audit costs')
        self.row['stage']='PAD1_full_continuous_activity_'+str(time.time_ns())
    def checkpoint(self):
        with self.lock:
            dt=time.perf_counter()-self.started;self.row.update(seconds=dt,status=self.status,phase=self.name,last_unix=time.time())
            self.ledger['activity_seconds']=self.base+dt;write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,
                activity_seconds=self.base+dt,last_unix=time.time(),hard_seconds=17100.,gate_seconds=13680.,reserve_seconds=150.,
                source_manifest=rel(self.manifest),source_sha256=self.digest,full_experiment_started=True))
    def guard(self):
        if self.error:raise RuntimeError('Full accounting checkpoint failure '+self.error)
        if self.activity()>=16950.:raise BudgetStop('PAD full cumulative 4.75-hour closeout reserve')
        require(not (OUT/'STOP').exists(),'Explicit PAD stop')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+150>=17100:raise BudgetStop('Full scope cannot fit cumulative hard budget')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();self.codecheck();self.name=name;READS.clear();start=time.perf_counter();stamp=str(time.time_ns());status='stopped'
        common.progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as e:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,type=type(e).__name__,error=str(e),activity_seconds=self.activity(),**meta));raise
        finally:
            access=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(access,dict(stage=name,status=status,reads=list(READS),full_experiment_started=True,H_pre_allowed=False,target_U_training_allowed=False,**meta))
            write(OUT/'full/stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',seconds=time.perf_counter()-start,
                access_log=rel(access),access_sha256=sha(access),**meta))
            READS.clear();self.checkpoint()

def install(clock):
    clock.start()
    def progress(name,**fields):
        guard();d=dict(stage=name,activity_seconds=clock.activity(),unix=time.time(),full_experiment_started=True);d.update(fields);write(OUT/'progress.json',d)
    common.progress=progress

def synthetic(clock):
    for used,cost,expected in [(0,100,True),(16949,0,True),(16950,0,False),(16900,100,False)]:
        require((used+cost+150<17100)==expected,'Full hard budget synthetic arithmetic')
    p=OUT/'full/engineering/mixed-key-readback.json';write(p,{1:{2:True},'x':'y'})
    require(read(p)=={'1':{'2':True},'x':'y'},'Full canonical serialization')
    clock.checkpoint();l=read(OUT/'cost-ledger.json')
    require(abs(sum(x['seconds'] for x in l['stages'])-l['activity_seconds'])<1e-6,'Full continuous budget identity')
    return dict(passed=True,new_fits=0,H_reads=0)
