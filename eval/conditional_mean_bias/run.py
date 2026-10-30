"""User-authorized CMB1 P0/P1 only. No full-experiment launch option."""
import time as _time
_STARTED=_time.perf_counter()
from common import *
import argparse
import subprocess

class GPUMonitor:
    def __init__(self): self.rows=[]; self.stop=threading.Event(); self.worker=None
    def loop(self):
        while not self.stop.is_set():
            try:
                p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                    capture_output=True,text=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if p.returncode==0:
                    a=p.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),utilization_percent=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
            except Exception: pass
            self.stop.wait(1.)
    def start(self): self.worker=threading.Thread(target=self.loop,daemon=True); self.worker.start()
    def snapshot(self):
        if self.rows:
            p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet'); save(pd.DataFrame(self.rows),p)
            write(OUT/'engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                mean_utilization=float(np.mean([r['utilization_percent'] for r in self.rows])),
                max_utilization=max(r['utilization_percent'] for r in self.rows),
                peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))
    def finish(self):
        self.stop.set()
        if self.worker: self.worker.join(timeout=6)
        self.snapshot()

def execute(args,monitor):
    configure(); charge(time.perf_counter()-_STARTED,'process_startup')
    import contract as registration
    if not (OUT/'stages/P0_registration.json').exists():
        with stage('P0_registration'): registration.register()
    if args.until=='P0': return
    freeze_code(args.engineering_revision_reason)
    import workflow
    if args.engineering_revision_reason:
        suffix=read(OUT/'manifests/execution-code-active.json')['sha256'][:12]
        name='P1_synthetic_revision_'+suffix
        if not (OUT/'stages'/(name+'.json')).exists():
            with stage(name): workflow.synthetic()
        name='P1_compatibility_revision_'+suffix
        if not (OUT/'stages'/(name+'.json')).exists():
            with stage(name): workflow.compatibility_replay()
    for name,fn in [('P1_synthetic',workflow.synthetic),('P1_material_replay',workflow.material_replay),
                    ('P1_fixed_pilot',workflow.pilot)]:
        if not (OUT/'stages'/(name+'.json')).exists():
            with stage(name): fn()
    monitor.snapshot()
    if not (OUT/'stages/P1_engineering_closeout.json').exists():
        with stage('P1_engineering_closeout'): workflow.closeout()
    progress('pilot_complete_waiting_full_authorization',H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        full_experiment_started=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--until',choices=['P0','P1'],default='P1')
    parser.add_argument('--engineering-revision-reason'); args=parser.parse_args()
    monitor=GPUMonitor(); monitor.start()
    try: execute(args,monitor)
    except BaseException as e:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(error=str(e),type=type(e).__name__,
             activity_seconds=activity(),old_results_preserved=True,full_experiment_started=False))
        progress('stopped',error=str(e)); raise
    finally:
        tick=time.perf_counter(); monitor.finish(); charge(time.perf_counter()-tick,'runtime_monitor_closeout')
