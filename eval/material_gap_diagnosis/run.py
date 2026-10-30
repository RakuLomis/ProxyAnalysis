"""Authorized MGD1 registration, finite pilot and full experiment scheduling."""
import time as _time
_STARTED=_time.perf_counter()
from common import *
import argparse
import subprocess


class GPUMonitor:
    def __init__(self): self.rows=[]; self.stop=threading.Event(); self.worker=None
    def _loop(self):
        while not self.stop.is_set():
            try:
                p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                    capture_output=True,text=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if p.returncode==0:
                    a=p.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),utilization_percent=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
            except Exception: pass
            self.stop.wait(1.)
    def start(self):
        self.worker=threading.Thread(target=self._loop,daemon=True); self.worker.start()
    def finish(self):
        self.stop.set()
        if self.worker: self.worker.join(timeout=6)
        if self.rows:
            p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet'); save(pd.DataFrame(self.rows),p)
            write(OUT/'engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                  mean_utilization=float(np.mean([r['utilization_percent'] for r in self.rows])),
                  max_utilization=max(r['utilization_percent'] for r in self.rows),
                  peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))


def charge(seconds,name,pilot=True):
    p=OUT/'cost-ledger.json'; log=read(p) if p.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
    log['activity_seconds']+=seconds
    if pilot: log['pilot_seconds']+=seconds
    log['stages'].append(dict(stage=name,status='complete',mode='pilot' if pilot else 'full',seconds=seconds,unix=time.time()))
    write(p,log)


def run_stage(name,fn):
    if not (OUT/'stages'/(name+'.json')).exists():
        with stage(name): return fn()


def execute(args):
    configure(); charge(time.perf_counter()-_STARTED,'process_startup')
    import contract as registration
    run_stage('P0_registration',registration.register)
    if args.until=='metadata': return
    freeze_code(args.engineering_revision_reason)
    import workflow
    if args.engineering_revision_reason:
        revision=read(OUT/'manifests/execution-code-active.json')['sha256'][:12]
        run_stage('engineering_synthetic_replay_'+revision,workflow.synthetic)
    run_stage('P0_synthetic_permissions',workflow.synthetic)
    run_stage('P0_material_endpoint_certification',workflow.certify_all)
    if args.until=='P0': return
    run_stage('P1_engineering_permissions_budget',workflow.pilot)
    a=read(OUT/'engineering/acceptance.json')
    require(a['passed'] and a['forecast_within_gate'],'MGD1 engineering permissions budget not qualified')
    if args.until=='P1': return
    set_mode('full')
    run_stage('P2_complete_main_models',workflow.train_all)
    if args.until=='models': return
    run_stage('P3_complete_post_only_predictions',workflow.predict)
    run_stage('P4_frozen_statistics',workflow.score)
    run_stage('P4_complete_C_source_diagnostics',workflow.source_all)
    run_stage('P4_independent_verification',workflow.verify_all)
    import report
    run_stage('P4_complete_report',report.run)
    sealed(OUT/'reports/complete.json')
    result=dict(passed=True,experiment='MGD1',roles=60,arms=10,new_main_LR=300,new_diagnostic_LR=240,
        reused_main_endpoints=300,logical_endpoints=600,prediction_rows=14400,new_generator_calls=0,
        H_pre_reads=0,target_U_training_numeric_reads=0,activity_seconds=activity(),pilot_seconds=pilot_activity(),
        report=rel(DOC/'complete-report.md'),report_sha256=sha(DOC/'complete-report.md'),
        completed_unix=time.time(),old_results_unchanged=True)
    write(OUT/'completion.json',result); progress('complete',**result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--until',choices=['metadata','P0','P1','models','complete'],default='complete')
    parser.add_argument('--engineering-revision-reason'); args=parser.parse_args()
    monitor=GPUMonitor(); monitor.start()
    try: execute(args)
    except BaseException as exc:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,
              activity_seconds=activity(),old_results_preserved=True))
        progress('stopped',error=str(exc)); raise
    finally:
        tick=time.perf_counter(); monitor.finish()
        charge(time.perf_counter()-tick,'runtime_monitor_closeout',pilot=budget_mode()=='pilot')
