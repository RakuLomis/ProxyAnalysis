"""GBD1 authorized finite engineering pilot then complete global evaluation."""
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
                    parts=p.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),utilization_percent=float(parts[0]),memory_MiB=float(parts[1]),power_W=float(parts[2])))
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
                max_utilization=max(r['utilization_percent'] for r in self.rows),peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))


def done(name): return (OUT/'stages'/(name+'.json')).exists()
def run_stage(name,fn):
    if not done(name):
        with stage(name): fn()


def charge_startup():
    elapsed=time.perf_counter()-_STARTED; p=OUT/'cost-ledger.json'
    log=read(p) if p.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
    log['activity_seconds']+=elapsed; log['pilot_seconds']+=elapsed
    log['stages'].append(dict(stage='process_startup',mode='pilot',status='complete',seconds=elapsed,unix=time.time()))
    write(p,log)


def verify_all():
    import verify_statistics
    result=verify_statistics.run()
    markers=[OUT/'models/complete.json',OUT/'predictions/complete.json',OUT/'statistics/complete.json',OUT/'materials/complete.json']
    files={}
    for p in markers:
        m=sealed(p); files[rel(p)]=sha(p); files.update(m.get('files',{}))
    # Rehash nested role receipts as well as their optimizer logs/parameters.
    for r in contract()['roles']:
        for p in [OUT/'models'/r['id']/'complete.json',OUT/'materials'/r['id']/'complete.json']:
            m=sealed(p); files.update(m['files'])
    for key,digest in files.items(): require(sha(ROOT/key)==digest,'Final fresh seal replay')
    counts=dict(H_pre_reads=0,target_U_training_numeric_reads=0,H_post_reads=0,H_label_reads=0)
    for p in (OUT/'access-logs').glob('*.json'):
        for row in read(p)['reads']:
            require('/H-pre.' not in row['path'] and '/pool.pt' not in row['path'],'Forbidden access in GBD1 log')
            if row['purpose']=='GBD1-H-post-after-global-barrier':
                require(row['columns']==['visit_id']+['Z167-POS_'+v for v in REPCOLS],'Post-only H schema')
                counts['H_post_reads']+=1
            if row['purpose']=='GBD1-H-label-after-global-barrier': counts['H_label_reads']+=1
    require(counts['H_post_reads']==60 and counts['H_label_reads']==60,'Full projected read counts')
    write(OUT/'verification/complete.json',dict(passed=True,statistics=result,unique_rehashed_files=len(files),
        **counts,new_generation=0,old_stops_preserved=True,historical_audit_gaps_retained=True))


def execute(until,reason=None):
    configure(); charge_startup()
    import contract as registration
    run_stage('P0_registration',registration.register); contract(); freeze_code(reason)
    import pipeline
    run_stage('P0_synthetic_permissions',pipeline.synthetic)
    run_stage('P0_material_and_P_FULL_reuse',pipeline.certify_all_material)
    if until=='P0': return
    run_stage('P1_engineering_budget',pipeline.pilot)
    acceptance=read(OUT/'engineering/acceptance.json')
    require(acceptance['passed'] and acceptance['forecast_within_gate'],'GBD1 engineering/budget qualification')
    if until=='P1': return
    set_mode('full'); run_stage('P2_full_readout_models',pipeline.train_all)
    if until=='models': return
    run_stage('P3_post_only_predictions',pipeline.predict)
    run_stage('P4_frozen_statistics',pipeline.score)
    run_stage('P4_independent_verification',verify_all)
    import report
    run_stage('P4_complete_report',report.run)
    sealed(OUT/'reports/complete.json')
    result=dict(passed=True,experiment='GBD1',roles=60,arms=32,logical_endpoints=1920,prediction_rows=46080,
        new_classifier_fits=1020,reused_P_FULL=60,new_generator_calls=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        activity_seconds=activity(),pilot_seconds=pilot_activity(),hard_seconds=28800,completed_unix=time.time(),
        old_results_unchanged=True,report=rel(DOC/'complete-report.md'),report_sha256=sha(DOC/'complete-report.md'))
    write(OUT/'completion.json',result); progress('complete',**result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--until',choices=['P0','P1','models','complete'],default='complete')
    parser.add_argument('--engineering-revision-reason'); args=parser.parse_args()
    monitor=GPUMonitor(); monitor.start()
    try: execute(args.until,args.engineering_revision_reason)
    except BaseException as exc:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,activity_seconds=activity(),old_results_preserved=True))
        progress('stopped',error=str(exc)); raise
    finally: monitor.finish()
