"""PCV1 P0/P1 only, with a cumulative pilot cap and no full-run entry."""
import time
STARTED=time.perf_counter()
from common import *
import common
import runtime
import subprocess

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        capture_output=True,text=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if p.returncode==0:
                        x=p.stdout.strip().splitlines()[0].split(',')
                        self.rows.append(dict(unix=time.time(),utilization=float(x[0]),memory_MiB=float(x[1]),power_W=float(x[2])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def snapshot(self):
        if not self.rows:return
        p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),p)
        write(OUT/'engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
            mean_utilization=float(np.mean([r['utilization'] for r in self.rows])),
            max_utilization=max(r['utilization'] for r in self.rows),peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=6)
        self.snapshot()

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-manifest',required=True)
    args=parser.parse_args();clock=runtime.Clock(STARTED,ROOT/args.source_manifest);clock.start()
    monitor=None;status='stopped'
    try:
        configure();monitor=Monitor();monitor.start()
        import contract as registration
        with clock.phase('P0_registration'):registration.register()
        import workflow
        with clock.phase('P1_synthetic'):workflow.synthetic()
        with clock.phase('P1_fixed_pilot'):workflow.pilot()
        with clock.phase('P1_independent_risk_replay'):workflow.independent_replay()
        monitor.snapshot()
        with clock.phase('P1_engineering_closeout'):
            accepted=workflow.closeout()
            import report
            result=report.generate(accepted)
            require(result.get('engineering_passed') is True,'Report agrees with complete engineering acceptance')
        status='complete'
    except BaseException as e:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(type=type(e).__name__,error=str(e),
            activity_seconds=clock.activity(),full_experiment_started=False,old_results_preserved=True))
        write(OUT/'progress.json',dict(stage='pilot_stopped',error=str(e),activity_seconds=clock.activity(),
            full_experiment_started=False))
        raise
    finally:
        try:
            if monitor:monitor.finish()
        finally:
            clock.finish(status)
            if status=='complete':
                rp=OUT/'reports/pilot-complete.json'
                write(OUT/'pilot-completion.json',dict(passed=True,roles=4,LR=36,diagnostic_scopes=8,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],
                    report=read(rp)['report'],report_receipt=rel(rp),report_receipt_sha256=sha(rp),
                    full_experiment_started=False,H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
                    full_authorization_required=True,source_handoff_gap_retained=True))
                write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_authorization',passed=True,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],full_experiment_started=False))

if __name__=='__main__':main()
