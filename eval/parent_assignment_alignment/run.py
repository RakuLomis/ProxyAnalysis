"""PAD1 independently budgeted P0/P1; no full-run or H capability."""
import os,time
STARTED=float(os.environ.get('PAD1_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common,runtime,subprocess

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        text=True,capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if r.returncode==0:
                        a=r.stdout.strip().splitlines()[0].split(',');self.rows.append(dict(unix=time.time(),utilization=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=6)
        if self.rows:
            p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),p)
            write(OUT/'engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                mean_utilization=float(np.mean([r['utilization'] for r in self.rows])),max_utilization=max(r['utilization'] for r in self.rows),
                peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))

def execute(clock):
    monitor=Monitor();status='stopped'
    try:
        configure();monitor.start()
        import contract as registration,workflow,report
        with clock.phase('P0_registration'):registration.register()
        with clock.phase('P0_metadata_assignment'):workflow.make_assignments()
        with clock.phase('P1_synthetic'):workflow.synthetic()
        with clock.phase('P1_fixed_pilot'):workflow.pilot()
        with clock.phase('P1_engineering_closeout'):
            accepted=workflow.closeout();result=report.generate(accepted)
            require(result['engineering_passed'],'Report agrees with engineering completion')
        status='complete'
    except BaseException as e:
        detail=dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity(),
            full_experiment_started=False,old_results_preserved=True)
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),detail)
        write(OUT/'progress.json',dict(stage='pilot_stopped',**detail))
        try:
            import report
            report.generate(error=str(e))
        except BaseException as later:write(OUT/'stops'/('report-'+str(time.time_ns())+'.json'),dict(error=str(later),primary=detail))
        raise
    finally:
        try:monitor.finish()
        finally:
            clock.finish(status)
            if status=='complete':
                p=OUT/'reports/pilot-complete.json';receipt=read(p)
                write(OUT/'pilot-completion.json',dict(passed=True,new_LR=36,roles=4,diagnostics=8,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],report=receipt['report'],
                    report_receipt=rel(p),report_receipt_sha256=sha(p),source_manifest=rel(clock.manifest),source_manifest_sha256=sha(clock.manifest),
                    full_authorization_required=True,full_experiment_started=False,H_reads=0,target_U_training_numeric_reads=0))
                write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_budget',passed=True,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],full_experiment_started=False))

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source-manifest',required=True);args=ap.parse_args()
    clock=runtime.Clock(STARTED,ROOT/args.source_manifest);clock.start()
    try:execute(clock)
    except BaseException as e:
        if clock.status=='running':
            write(OUT/'stops'/('startup-'+str(time.time_ns())+'.json'),dict(error=str(e),type=type(e).__name__))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
