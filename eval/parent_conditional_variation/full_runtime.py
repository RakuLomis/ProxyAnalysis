"""Full limits and logs overlay; the accepted pilot runtime is unchanged."""
from common import *
import common
from runtime import Clock

class FullClock(Clock):
    def __init__(self,started,manifest):
        active=OUT/'full/active-session.json'
        if active.exists():require(read(active)['status']!='running','Unclosed full session needs explicit audit recovery')
        super().__init__(started,manifest)
        require(self.base>=237.12240570003632-1e-8,'Do not reset pilot or repair costs')
        self.row['stage']='PCV1_full_continuous_activity_'+str(time.time_ns())
    def checkpoint(self):
        with self.lock:
            elapsed=time.perf_counter()-self.started
            self.row.update(seconds=elapsed,status=self.status,phase=self.name,last_unix=time.time())
            self.ledger.update(activity_seconds=self.base+elapsed,pilot_seconds=237.12240570003632,
                full_seconds=self.base+elapsed-237.12240570003632)
            write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.name,
                activity_seconds=self.base+elapsed,last_unix=time.time(),hard_seconds=11700.,gate_seconds=9360.,
                reserve_seconds=150.,source_manifest=rel(self.manifest),source_sha256=self.digest,full_experiment_started=True))
    def guard(self):
        if self.error:raise RuntimeError('Full continuous checkpoint failure '+self.error)
        if self.activity()>=11550.:raise BudgetStop('PCV1 full 3.25-hour cumulative closeout reserve')
        require(not (OUT/'STOP').exists(),'PCV1 explicit stop')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+150.>=11700.:raise BudgetStop('Full scope cannot finish within cumulative reserve')
    def codecheck(self):
        checked(self.manifest,self.digest,'Executing full manifest')
        m=read(self.manifest)
        for k,v in m['snapshot_files'].items():checked(ROOT/k,v,'Immutable full snapshot')
        for k,v in m['pilot_source_files'].items():checked(ROOT/k,v,'Unchanged PCV1 scientific pilot source')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();self.codecheck();self.name=name;READS.clear();tick=time.perf_counter()
        common.progress(name+'_running',**meta);status='stopped';stamp=str(time.time_ns())
        try:
            yield
            self.guard();status='complete'
        except BaseException as e:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,type=type(e).__name__,error=str(e),
                activity_seconds=self.activity(),old_stops_preserved=True,**meta));raise
        finally:
            access=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(access,dict(stage=name,status=status,reads=list(READS),H_pre_allowed=False,
                target_U_training_allowed=False,full_experiment_started=True,**meta))
            write(OUT/'full/stages'/(name+'-'+stamp+'.json'),dict(passed=status=='complete',status=status,
                stage=name,seconds=time.perf_counter()-tick,access_log=rel(access),access_sha256=sha(access),**meta))
            READS.clear();self.checkpoint()

def install(clock):
    clock.start()
    def progress(name,**meta):
        guard();value=dict(stage=name,unix=time.time(),activity_seconds=clock.activity(),full_experiment_started=True)
        value.update(meta);write(OUT/'progress.json',value)
    common.progress=progress

def synthetic(clock):
    cases=[]
    for used,cost,expected in [(237.,100.,True),(11549.,0.,True),(11550.,0.,False),(11400.,150.,False)]:
        good=used+cost+150.<11700.
        require(good==expected,'Full admission synthetic arithmetic')
        cases.append(dict(activity=used,cost=cost,admitted=good))
    p=OUT/'full/engineering/mixed-key-readback.json'
    v={11:{'total':4},'str-key':True};write(p,v)
    require(read(p)==canonical(v),'Nested integer key canonical serialization')
    clock.checkpoint();l=read(OUT/'cost-ledger.json')
    require(abs(sum(s['seconds'] for s in l['stages'])-l['activity_seconds'])<1e-6,'Continuous full accounting sum')
    return dict(passed=True,budget=cases,canonical_keys=True,accounting=True,new_training=0,H_reads=0)
