"""Continuous full-run accounting and immutable source execution checks."""
from common import *
import common

class FullClock:
    def __init__(self,started,source_manifest):
        self.started=started; self.source_manifest=Path(source_manifest)
        self.ledger=read(OUT/'cost-ledger.json'); self.base=float(self.ledger['activity_seconds'])
        prior_session=OUT/'full/active-session.json'
        if prior_session.exists():
            require(read(prior_session)['status']!='running',
                'Unclosed continuous session requires explicit budget/audit recovery, not automatic restart')
        self.pilot=float(self.ledger.get('pilot_seconds',1008.9512224998325))
        require(self.base>=1008.9512224998325-1e-8,'Budget cannot reset below pilot')
        require(abs(sum(s['seconds'] for s in self.ledger['stages'])-self.base)<1e-6,'Inherited continuous ledger sum')
        self.run_id=str(time.time_ns()); self.state='running'; self.phase_name='startup'
        self.stop=threading.Event(); self.thread=None; self.lock=threading.RLock()
        self.entry=dict(stage='Full_continuous_activity_'+self.run_id,status='running',seconds=0.,
            unix=time.time(),pid=os.getpid(),source_manifest=rel(self.source_manifest),
            source_manifest_sha256=sha(self.source_manifest))
        self.ledger['stages'].append(self.entry)
    def activity(self): return self.base+time.perf_counter()-self.started
    def checkpoint(self):
        with self.lock:
            elapsed=time.perf_counter()-self.started
            self.entry.update(seconds=elapsed,status=self.state,last_unix=time.time(),phase=self.phase_name)
            self.ledger.update(activity_seconds=self.base+elapsed,pilot_seconds=self.pilot,
                full_seconds=self.base+elapsed-self.pilot)
            write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'full/active-session.json',dict(run_id=self.run_id,pid=os.getpid(),status=self.state,
                last_unix=time.time(),activity_seconds=self.base+elapsed,phase=self.phase_name,
                hard_seconds=70200.,gate_seconds=56160.,source_manifest=rel(self.source_manifest)))
    def loop(self):
        while not self.stop.wait(10.):
            try: self.checkpoint()
            except BaseException as e:
                self.checkpoint_error=str(e); self.stop.set()
    def start(self):
        self.checkpoint_error=None; self.checkpoint()
        self.thread=threading.Thread(target=self.loop,daemon=True); self.thread.start()
    def finish(self,status):
        self.stop.set()
        if self.thread:self.thread.join(timeout=2)
        self.state=status; self.checkpoint()
    def guard(self):
        if self.checkpoint_error: raise RuntimeError('Budget checkpoint failed: '+self.checkpoint_error)
        if self.activity()>=70200.-150.: raise BudgetStop('CMB1 full cumulative hard-budget closeout reserve')
        require(not (OUT/'STOP').exists(),'Explicit stop; preserve and inspect before recovery')
    def admission(self,estimated_seconds=0.):
        self.guard()
        if self.activity()+float(estimated_seconds)+150.>=70200.:
            raise BudgetStop('CMB1 full scope cannot finish inside hard-budget reserve')
    def progress(self,name,**fields):
        self.guard(); self.phase_name=name
        write(OUT/'progress.json',dict(stage=name,unix=time.time(),activity_seconds=self.activity(),
            pilot_seconds=self.pilot,full_seconds=self.activity()-self.pilot,
            full_experiment_started=True,**fields))
    def codecheck(self):
        checked(self.source_manifest,self.entry['source_manifest_sha256'],'Frozen full source manifest')
        m=read(self.source_manifest)
        for k,v in m['snapshot_files'].items(): checked(ROOT/k,v,'Frozen executing full snapshot')
        for k,v in m['pilot_source_files'].items(): checked(ROOT/k,v,'Unchanged pilot/scientific implementation')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard(); self.codecheck(); common.READS.clear(); tick=time.perf_counter()
        self.phase_name=name; self.progress(name+'_running',**meta)
        status='stopped'; key=name+'-'+str(time.time_ns())
        try:
            yield
            self.guard(); status='complete'
        except BaseException as e:
            write(OUT/'stops'/(key+'.json'),dict(stage=name,type=type(e).__name__,error=str(e),
                activity_seconds=self.activity(),source_handoff_gap_retained=True,old_stops_preserved=True,**meta))
            raise
        finally:
            reads=list(common.READS); p=OUT/'access-logs'/(key+'.json')
            write(p,dict(stage=name,status=status,reads=reads,H_pre_allowed=False,target_U_training_allowed=False,**meta))
            write(OUT/'full/stages'/(key+'.json'),dict(passed=status=='complete',status=status,
                seconds=time.perf_counter()-tick,access_log=rel(p),access_sha256=sha(p),**meta))
            common.READS.clear(); self.checkpoint()

def install(clock):
    # Install before importing any workflow module or CC1 adapter.  Existing
    # numerical functions stay byte-identical; their guards receive full policy.
    common.activity=clock.activity; common.pilot_activity=clock.activity
    common.remaining=lambda:70200.-clock.activity()
    common.guard=clock.guard; common.admission=clock.admission; common.progress=clock.progress
    common.codecheck=clock.codecheck; common.PILOT_LIMIT=70200.

def synthetic(clock):
    cases=[]
    for used,estimate,expected in [(1009.,300.,True),(70051.,0.,False),(69900.,200.,False)]:
        got=used+estimate+150.<70200.
        require(got==expected,'Full hard-budget admission synthetic')
        cases.append(dict(activity=used,estimate=estimate,admitted=got))
    p=OUT/'full/engineering/synthetic-atomic.json'; value=dict(passed=True,value=1.25)
    write(p,value); require(read(p)==value,'Full JSON atomic write/readback')
    clock.checkpoint(); log=read(OUT/'cost-ledger.json')
    require(abs(sum(s['seconds'] for s in log['stages'])-log['activity_seconds'])<1e-6,
        'Continuous accounting no omitted startup or duplicated nested timings')
    require(log['pilot_seconds']==1008.9512224998325,'Preserved pilot activity value')
    return dict(passed=True,cases=cases,accounting_replay=True,new_training=0,H_reads=0)
