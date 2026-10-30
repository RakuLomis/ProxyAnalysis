"""PSD1 authorized one-hour P0/P1 only; full execution intentionally absent."""
import os,time
STARTED=float(os.environ.get('PSD1_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common,runtime,subprocess

class Monitor:
    def __init__(self,clock): self.clock=clock; self.rows=[]; self.stop=threading.Event(); self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        text=True,capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if result.returncode==0:
                        line=result.stdout.strip().splitlines()[0].split(',')
                        self.rows.append(dict(unix=time.time(),phase=self.clock.name,
                            utilization=float(line[0]),memory_MiB=float(line[1]),power_W=float(line[2])))
                except Exception: pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True); self.thread.start()
    def snapshot(self):
        if not self.rows: return
        frame=pd.DataFrame(self.rows); p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet'); save(frame,p)
        phases=frame.groupby('phase').agg(samples=('utilization','size'),mean_utilization=('utilization','mean'),
            max_utilization=('utilization','max'),peak_card_memory_MiB=('memory_MiB','max'),mean_power_W=('power_W','mean')).reset_index()
        save(phases,OUT/'engineering/GPU-by-phase.parquet')
        write(OUT/'engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(frame),
            mean_utilization=float(frame.utilization.mean()),max_utilization=float(frame.utilization.max()),
            peak_card_memory_MiB=float(frame.memory_MiB.max()),card_memory_includes_other_processes=True,
            process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576))
    def finish(self):
        self.stop.set()
        if self.thread: self.thread.join(timeout=6)
        self.snapshot()

def execute(clock):
    monitor=Monitor(clock); status='stopped'; accepted=None; error=None
    try:
        configure(); monitor.start()
        import contract as registration, workflow, report
        with clock.phase('P0_registration'):
            registration.register(); workflow.scope_inventory()
            write(OUT/'engineering/environment.json',dict(passed=True,python=sys.executable,
                python_version=sys.version,torch=torch.__version__,numpy=np.__version__,pandas=pd.__version__,
                CUDA=torch.version.cuda,GPU=torch.cuda.get_device_name(0),
                dependencies_changed=False,three_frequency_seeds=list(SEEDS),kappas=list(KAPPAS)))
        with clock.phase('P1_synthetic_math_permissions_and_Newton'):
            workflow.synthetic()
        with clock.phase('P1_source_selection'):
            workflow.source_pilot()
        with clock.phase('P1_fixed_formal_pilot'):
            workflow.formal_pilot()
        with clock.phase('P1_CUDA_throughput'):
            workflow.throughput()
        with clock.phase('P1_engineering_budget_acceptance'):
            accepted=workflow.closeout(); monitor.snapshot()
        with clock.phase('P1_report'):
            receipt=report.generate(accepted)
            require(receipt['engineering_passed'],'PSD1 report agrees with engineering acceptance')
        status='complete'
    except BaseException as exc:
        error=dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity(),
            full_experiment_started=False,old_results_preserved=True)
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),error)
        write(OUT/'progress.json',dict(stage='pilot_stopped',**error))
        try:
            import report
            monitor.snapshot(); report.generate(accepted,error=str(exc))
        except BaseException as later:
            write(OUT/'stops'/('report-'+str(time.time_ns())+'.json'),dict(error=str(later),primary=error))
        raise
    finally:
        try: monitor.finish()
        finally:
            snapshot=clock.finish(status)
            if status=='complete':
                receipt=read(OUT/'reports/pilot-report.json')
                completion=OUT/'pilot-completion.json'
                write(completion,dict(passed=True,roles=6,source_tasks=12,source_candidate_fits=216,
                    formal_new_fits=204,reused=42,physical_endpoints=246,scientific_new_fits=420,
                    actual_H_reads=0,target_U_training_numeric_reads=0,
                    activity_seconds=read(snapshot)['activity_seconds'],budget_snapshot=rel(snapshot),budget_snapshot_sha256=sha(snapshot),
                    report=receipt['report'],report_receipt=rel(OUT/'reports/pilot-report.json'),
                    report_receipt_sha256=sha(OUT/'reports/pilot-report.json'),
                    source_manifest=rel(clock.manifest),source_manifest_sha256=sha(clock.manifest),
                    full_authorization_required=True,full_experiment_started=False))
                write(OUT/'progress.json',dict(passed=True,stage='pilot_complete_waiting_full_confirmation',
                    activity_seconds=read(snapshot)['activity_seconds'],full_experiment_started=False))
                try:
                    import report
                    report.final_note(snapshot,completion)
                except BaseException as exc:
                    write(OUT/'stops'/('final-note-'+str(time.time_ns())+'.json'),dict(error=str(exc),scientific_completion_preserved=True))

def main():
    import argparse
    parser=argparse.ArgumentParser(); parser.add_argument('--source-manifest',required=True); args=parser.parse_args()
    clock=runtime.Clock(STARTED,ROOT/args.source_manifest); clock.start()
    try: execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__))
            clock.finish('stopped')
        raise
if __name__=='__main__': main()
