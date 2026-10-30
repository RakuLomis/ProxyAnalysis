"""One-hour independent pilot accounting, safe stops and immutable read logs."""
from common import *
import common,subprocess
HARD=3600.;RESERVE=120.

class Clock:
    def __init__(self,started,manifest):
        self.started=started;self.manifest=Path(manifest);self.source_sha=sha(manifest)
        self.ledger=read(OUT/'cost-ledger.json') if fs(OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
        require(abs(sum(x['seconds'] for x in self.ledger['stages'])-self.ledger['activity_seconds'])<1e-6,'STV1 ledger identity')
        if fs(OUT/'active-session.json').exists():require(read(OUT/'active-session.json')['status']!='running','STV1 unclosed activity needs inspection')
        self.base=float(self.ledger['activity_seconds']);self.phase_name='startup';self.status='running';self.lock=threading.RLock()
        self.stop=threading.Event();self.error=None;self.row=dict(stage='STV1_pilot_continuous_'+str(time.time_ns()),seconds=0.,status='running')
        self.ledger['stages'].append(self.row)
    def activity(self):return self.base+time.perf_counter()-self.started
    def checkpoint(self):
        with self.lock:
            self.row.update(seconds=time.perf_counter()-self.started,status=self.status,phase=self.phase_name)
            self.ledger['activity_seconds']=self.base+self.row['seconds'];write(OUT/'cost-ledger.json',self.ledger)
            write(OUT/'active-session.json',dict(status=self.status,pid=os.getpid(),phase=self.phase_name,activity_seconds=self.ledger['activity_seconds'],
                hard_seconds=HARD,reserve_seconds=RESERVE,last_unix=time.time(),source_manifest=rel(self.manifest),source_sha256=self.source_sha,
                full_experiment_started=False,query_payload_reads=0))
    def start(self):
        common._CLOCK=self;self.checkpoint()
        def loop():
            while not self.stop.wait(10):
                try:self.checkpoint()
                except BaseException as exc:self.error=str(exc);self.stop.set()
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def guard(self):
        if self.error:raise RuntimeError('STV1 accounting failure '+self.error)
        if self.activity()>=HARD-RESERVE:raise BudgetStop('STV1 one-hour pilot reserve reached')
        require(not fs(OUT/'STOP').exists(),'STV1 explicit STOP')
    def admission(self,seconds=0.):
        self.guard()
        if self.activity()+float(seconds)+RESERVE>=HARD:raise BudgetStop('STV1 pilot scope admission exceeds budget')
    @contextlib.contextmanager
    def phase(self,name,**meta):
        self.guard();checked(self.manifest,self.source_sha,'STV1 executing snapshot')
        for p,d in read(self.manifest)['snapshot_files'].items():checked(ROOT/p,d,'STV1 frozen source member')
        self.phase_name=name;READS.clear();stamp=str(time.time_ns());tick=time.perf_counter();status='stopped';progress(name+'_running',**meta)
        try:
            yield
            self.guard();status='complete'
        except BaseException as exc:
            write(OUT/'stops'/(name+'-'+stamp+'.json'),dict(stage=name,error=str(exc),type=type(exc).__name__,activity_seconds=self.activity(),**meta));raise
        finally:
            access=OUT/'access-logs'/(name+'-'+stamp+'.json')
            write(access,dict(stage=name,status=status,reads=list(READS),query_payload_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,**meta))
            write(OUT/'stages'/(name+'-'+stamp+'.json'),dict(stage=name,status=status,passed=status=='complete',seconds=time.perf_counter()-tick,
                access_log=rel(access),access_sha256=sha(access),**meta));READS.clear();self.checkpoint()
    def finish(self,status):
        self.stop.set();self.thread.join(timeout=2);self.status=status;self.checkpoint()
        path=OUT/'budget-snapshots'/('closed-'+str(time.time_ns())+'.json')
        write(path,dict(passed=True,status=status,activity_seconds=self.ledger['activity_seconds'],hard_seconds=HARD,reserve_seconds=RESERVE,
            stages=self.ledger['stages'],source_manifest=rel(self.manifest),source_sha256=self.source_sha));return path

class Monitor:
    def __init__(self):self.stop=threading.Event();self.rows=[];self.result=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,
                        timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    values=p.stdout.strip().splitlines()[0].split(',');self.rows.append(dict(unix=time.time(),utilization=float(values[0]),memory_MiB=float(values[1])))
                except Exception:pass
                self.stop.wait(1)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        if self.result is not None:return self.result
        self.stop.set()
        if hasattr(self,'thread'):self.thread.join(timeout=6)
        p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),p)
        self.result=dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
            mean_utilization=float(np.mean([x['utilization'] for x in self.rows])) if self.rows else None,
            max_utilization=max([x['utilization'] for x in self.rows],default=None),
            peak_card_memory_MiB=max([x['memory_MiB'] for x in self.rows],default=None),
            process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576 if torch.cuda.is_initialized() else 0.,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576 if torch.cuda.is_initialized() else 0.,whole_card_includes_other_processes=True)
        write(OUT/'engineering/GPU-final.json',self.result);return self.result
