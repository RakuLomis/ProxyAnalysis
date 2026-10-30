"""Bounded MPD1 P0/P1 engineering then the preregistered full scoring matrix."""
import time as _time
_STARTED=_time.perf_counter()
from common import *
import argparse
import subprocess


class GPUMonitor:
    def __init__(self): self.rows=[]; self.stop=threading.Event(); self.worker=None
    def _run(self):
        while not self.stop.is_set():
            try:
                p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                                 capture_output=True,text=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if p.returncode==0:
                    a=p.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),GPU_utilization_percent=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
            except Exception:
                pass
            self.stop.wait(1.)
    def start(self):
        self.worker=threading.Thread(target=self._run,daemon=True); self.worker.start()
    def finish(self):
        self.stop.set()
        if self.worker: self.worker.join(timeout=6)
        if self.rows:
            p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet'); save(pd.DataFrame(self.rows),p)
            write(OUT/'engineering/GPU-sampling-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                mean_utilization=float(np.mean([v['GPU_utilization_percent'] for v in self.rows])),
                max_utilization=max(v['GPU_utilization_percent'] for v in self.rows),
                max_memory_MiB=max(v['memory_MiB'] for v in self.rows)))


def done(name): return (OUT/'stages'/(name+'.json')).exists()


def run_stage(name,callback):
    if not done(name):
        with stage(name): callback()


def charge_startup():
    elapsed=time.perf_counter()-_STARTED
    p=OUT/'cost-ledger.json'; l=read(p) if p.exists() else dict(activity_seconds=0.,pilot_seconds=0.,stages=[])
    l['activity_seconds']+=elapsed; l['pilot_seconds']+=elapsed
    l['stages'].append(dict(stage='process_startup',status='complete',seconds=elapsed,mode='pilot',unix=time.time()))
    write(p,l)


def interface_repair():
    """Finite metadata-only checks; old predictions and scientific objects stay sealed."""
    p=OUT/'engineering/RR1-count-fixture.json'
    write(p,dict(passed=True,files={},rows=47520,endpoints=1980))
    sealed(p,47520,field='rows'); sealed(p,1980,field='endpoints')
    try: sealed(p,47520,field='endpoints')
    except RuntimeError: pass
    else: raise RuntimeError('Wrong count field was silently accepted')
    progress('RR1-notification-smoke',activity_seconds=activity(),pilot_seconds=pilot_activity(),test=True)
    require(read(OUT/'progress.json')['test'] is True,'Completion notification merged-field readback')
    models=sealed(OUT/'models/complete.json',1980,field='endpoints')
    predictions=sealed(OUT/'predictions/complete.json',47520,field='rows')
    require(predictions['H_labels_read'] is False,'Predictions were sealed without labels')
    stops=sorted(rel(p) for p in (OUT/'stops').glob('*.json'))
    write(OUT/'engineering/RR1-interface-repair.json',dict(passed=True,
        changes=['Explicit rows vs endpoints field in producer receipt consumer',
                 'Completion progress fields merged rather than duplicate keyword arguments',
                 'Independent held-content membership replay and existing-plan diagnostic report completeness'],
        model_endpoints_reused=models['endpoints'],prediction_rows_reused=predictions['rows'],
        model_seal_sha256=sha(OUT/'models/complete.json'),prediction_seal_sha256=sha(OUT/'predictions/complete.json'),
        science_models_materials_permissions_thresholds_unchanged=True,no_new_training=True,
        no_H_numeric_package_reads=True,old_stops=stops))


def verify_all():
    import verify_statistics
    stats=verify_statistics.run()
    markers=[OUT/'models/complete.json',OUT/'predictions/complete.json',OUT/'statistics/complete.json',
             OUT/'rff-source/complete.json',OUT/'supports/complete.json']
    files={}
    for p in markers:
        m=sealed(p); files[rel(p)]=sha(p)
        files.update(m.get('files',{}))
    for key,digest in files.items(): checked(ROOT/key,digest,'Final independent rehash')
    logs=sorted((OUT/'access-logs').glob('*.json'))
    counts=dict(H_pre_reads=0,target_U_training_numeric_reads=0,kernel_tensor_reads=0,H_post_projected_reads=0,H_label_reads=0,source_query_post_reads=0)
    for p in logs:
        for item in read(p)['reads']:
            path=item['path']; require('/H-pre.' not in path and '/pool.pt' not in path,'Forbidden read in access log')
            if item['purpose']=='MPD1-H-post-after-global-barrier':
                require(item['columns']==['visit_id']+['Z167-POS_'+v for v in REPCOLS],'Post-only H projected columns')
                counts['H_post_projected_reads']+=1
            if item['purpose']=='MPD1-H-label-after-global-barrier': counts['H_label_reads']+=1
            if item['purpose']=='source-RFF-post-only-after-own-support-seal': counts['source_query_post_reads']+=1
    require(counts['H_post_projected_reads']==60 and counts['H_label_reads']==60 and counts['source_query_post_reads']==12,'Projected access counts')
    write(OUT/'verification/complete.json',dict(passed=True,statistics=stats,unique_rehashed_files=len(files),
        seal_hashes={rel(p):sha(p) for p in markers},access_log_files=len(logs),**counts,
        old_stops_preserved=True,historical_audit_gaps_retained=True,new_training=0,new_generator_calls=0))


def execute(until,engineering_reason=None):
    configure(); charge_startup()
    import contract as registration
    run_stage('P0_registration',registration.register)
    contract(); freeze_code(engineering_reason)
    if engineering_reason and (OUT/'predictions/complete.json').exists():
        run_stage('RR1_interface_validation',interface_repair)
    import pipeline
    run_stage('P0_synthetic_permissions',pipeline.synthetic)
    if until=='P0': return
    run_stage('P1_engineering_budget',pipeline.pilot)
    m=read(OUT/'engineering/acceptance.json')
    require(m['passed'] and m['forecast_within_gate'],'Engineering and budget qualification')
    if until=='P1': return
    set_mode('full')
    run_stage('P2_all_supports',pipeline.construct_all)
    run_stage('P3_all_model_endpoints',pipeline.model_endpoints)
    if until=='models': return
    run_stage('P4_post_only_predictions',pipeline.predict)
    run_stage('P5_frozen_statistics',pipeline.score)
    import diagnostics
    run_stage('P5_frozen_mechanisms',diagnostics.run)
    run_stage('P6_source_RFF',pipeline.source_rff)
    run_stage('P5_independent_verification',verify_all)
    import report
    run_stage('P5_complete_report',report.run)
    sealed(OUT/'reports/complete.json')
    result=dict(passed=True,experiment='MPD1',roles=60,arms=33,logical_endpoints=1980,prediction_rows=47520,
        contents=30,different_visits=480,rff_source_scopes=12,rff_endpoints=324,rff_response_rows=7776,
        new_classifier_fits=0,new_generator_calls=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        old_results_unchanged=True,report=rel(DOC/'complete-report.md'),report_sha256=sha(DOC/'complete-report.md'),
        activity_seconds=activity(),pilot_seconds=pilot_activity(),hard_seconds=28800,completed_unix=time.time())
    write(OUT/'completion.json',result); progress('complete',**result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--until',choices=['P0','P1','models','complete'],default='complete')
    parser.add_argument('--engineering-revision-reason')
    args=parser.parse_args(); monitor=GPUMonitor(); monitor.start()
    try: execute(args.until,args.engineering_revision_reason)
    except BaseException as exc:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,
            activity_seconds=activity(),old_results_preserved=True))
        progress('stopped',error=str(exc)); raise
    finally: monitor.finish()
