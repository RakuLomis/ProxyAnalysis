"""PSD1 SR1: reuse frozen predictions; no training or inference imports."""
import os,time
STARTED=float(os.environ.get('PSD1_SR1_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common,full_runtime,full_contract,subprocess

REC=OUT/'full/statistics-recovery/SR1-01'
OLD_MANIFEST=OUT/'full/source-manifests/full-code-1793075447514270700.json'
PLAN_SR1=ROOT/'plan/PSD1-statistics-only-recovery-contract-20261027.md'
ANCHORS={
    'full/models-complete.json':'c0f52a342f531291ebc4efe40aa8e62854af32c4bbe06f6413096046c1713731',
    'full/predictions-complete.json':'13414580ca8eb0389361eda16d0e9f5ce85ce3c94d9d1f9cc170d03428bd14d8',
    'full/scoring-input-complete.json':'18806fa760dbef4c3758739b45fd67df2889221561d8993f75232e133d84b205',
    'full/diagnostics-complete.json':'769e5272b5f79476150f0de713c8d76f12a42b88142aacfc386b448dd85e3ad6',
    'budget-snapshots/closed-1793080634853832900.json':'2429a3ab2e99f452cbe2ca1b5e19e18d41583f0e16d56689e12e884cf7961246'}

def forbid_tensors(*args,**kwargs):raise RuntimeError('SR1 cannot decode models or kernel tensors')

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        text=True,capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if r.returncode==0:
                        a=r.stdout.strip().splitlines()[0].split(',')
                        self.rows.append(dict(unix=time.time(),utilization=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=6)
        p=REC/'GPU-sampling.parquet';save(pd.DataFrame(self.rows,columns=['unix','utilization','memory_MiB','power_W']),p)
        values=dict(passed=True,path=rel(p),sha256=sha(p),samples=len(self.rows),scope='SR1 statistics and report only',
            mean_utilization=float(np.mean([v['utilization'] for v in self.rows])) if self.rows else None,
            max_utilization=max([v['utilization'] for v in self.rows],default=None),
            process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576)
        write(REC/'GPU-summary.json',values);return values

def reuse(clock):
    cfg=full_contract.contract();models=None;files=[]
    for key,d in ANCHORS.items():
        p=OUT/key;checked(p,d,'SR1 pre-existing sealed authority');value=sealed(p);files.append(p)
        if key=='full/models-complete.json':models=value
    require(models['endpoints']==2460 and models['trained_classifiers']==2040 and models['reused']==420,
        'SR1 complete frozen model registry')
    registry=models['endpoint_registry']
    require(len({(e['role_id'],e['arm'],e['seed']) for e in registry})==2460,'SR1 unique frozen model identities')
    for r in cfg['roles']:
        p=OUT/'selection'/r['id']/'complete.json';m=sealed(p)
        require(m['models']==36 and m['rows']==864,'SR1 complete source selections');files.append(p)
    for p in sorted((OUT/'stops').glob('*.json')):
        if not p.name.startswith('SR1-'):files.append(p)
    frozen_gpu=OUT/'full/engineering/GPU-final.json';gpu=read(frozen_gpu)
    checked(ROOT/gpu['path'],gpu['sha256'],'SR1 unchanged original GPU samples');files.extend([frozen_gpu,ROOT/gpu['path']])
    contract=REC/'contract.json'
    write(contract,dict(passed=True,authorization='User authorized statistics-only repair and closeout',
        original_closed_activity_seconds=5830.267501699971,hard_seconds=48600.,gate_seconds=38880.,reserve_seconds=180.,
        inherited_full_contract=rel(full_contract.PATH),inherited_full_contract_sha256=sha(full_contract.PATH),
        training_source_manifest=rel(OLD_MANIFEST),training_source_sha256=sha(OLD_MANIFEST),
        statistics_source_manifest=rel(clock.manifest),statistics_source_sha256=clock.digest,
        repair_plan=rel(PLAN_SR1),repair_plan_sha256=sha(PLAN_SR1),new_training=0,new_inference=0,
        decoded_model_or_kernel_tensors=0,actual_H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        old_P6_empty_read_log_preserved=True,old_stops_preserved=True))
    files.extend([contract,PLAN_SR1,OLD_MANIFEST,clock.manifest,full_contract.PATH])
    seal(REC/'reuse-complete.json',files,roles=60,physical_endpoints=2460,source_candidates=2160,
        prediction_rows=59040,new_training=0,new_inference=0,models_decoded=0,old_stops_preserved=True)
    return gpu

def summary(clock,oldgpu,newgpu):
    timing={}
    for p in (OUT/'full/stages').glob('*.json'):
        e=read(p);timing[e['stage']]=timing.get(e['stage'],0.)+float(e['seconds'])
    gpu=dict(oldgpu,recovery_samples=newgpu['samples'],recovery_mean_utilization=newgpu['mean_utilization'],
        recovery_max_utilization=newgpu['max_utilization'],recovery_scope='SR1 only; original GPU fields describe prior full execution')
    p=REC/'before-report-budget.json'
    write(p,dict(passed=True,activity_seconds=clock.activity(),hard_seconds=48600.,gate_seconds=38880.,
        status='before-report',source_manifest=rel(clock.manifest),source_sha256=clock.digest,final=False))
    return dict(passed=True,source_new_fits=2160,formal_new_fits=2040,reused_old_endpoints=420,
        reused_compatible_endpoints=2460,recovery_new_training=0,recovery_new_inference=0,
        source_selection_seconds=timing['full_source_selection'],formal_fit_seconds=timing['full_formal_role'],
        inference_seconds=timing['Full_P4_H_post_prediction'],
        statistics_seconds=timing.get('Full_P6_statistics',0.)+timing.get('SR1_R2_statistics',0.),
        activity_seconds=clock.activity(),full_conservative_seconds=read(OUT/'full/forecast-latest.json')['full_conservative_seconds'],
        forecast_scope='Last original pre-final-role forecast; not a fresh forecast of remaining work',
        full_stage_seconds=timing,gpu=gpu,old_stops_preserved=True,
        immutable_inputs=[dict(path=rel(q),sha256=sha(q)) for q in [
            REC/'contract.json',REC/'reuse-complete.json',REC/'synthetic-acceptance.json',
            REC/'GPU-summary.json',ROOT/newgpu['path'],p,clock.manifest,OLD_MANIFEST,
            OUT/'budget-snapshots/closed-1793080634853832900.json']])

def execute(clock):
    import full_statistics,tests_full_statistics,full_report
    status='stopped';monitor=Monitor();newgpu=None;oldgpu=None
    try:
        configure();torch.load=forbid_tensors;monitor.start()
        with clock.phase('SR1_R0_seal_reuse'):oldgpu=reuse(clock)
        with clock.phase('SR1_R1_synthetic'):
            result=tests_full_statistics.run(cuda=True);write(REC/'synthetic-acceptance.json',result)
        with clock.phase('SR1_R2_statistics'):
            scored=OUT/'full/scored/visits.parquet'
            READS.append(dict(path=rel(scored),purpose='Only existing sealed scored derivative; no original H reread',
                sha256=read(OUT/'full/scoring-input-complete.json')['files'][rel(scored)]))
            full_statistics.run()
        newgpu=monitor.finish()
        with clock.phase('SR1_R3_report'):
            s=summary(clock,oldgpu,newgpu);write(REC/'execution-summary.json',s)
            s['immutable_inputs'].append(dict(path=rel(REC/'execution-summary.json'),sha256=sha(REC/'execution-summary.json')))
            receipt=full_report.generate(s,status='complete');require(receipt['passed'],'SR1 complete report acceptance')
        # Original provenance must remain unchanged after new result creation.
        for key,d in ANCHORS.items():require(sha(OUT/key)==d,'SR1 original seal must remain immutable')
        require(not any(name in sys.modules for name in ['numeric','workflow','full_workflow','full_evaluate']),
            'SR1 cannot import fitting or inference runners')
        status='complete'
    except BaseException as exc:
        write(OUT/'stops'/('SR1-process-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,
            activity_seconds=clock.activity(),old_stops_preserved=True,new_training=0,new_inference=0))
        write(OUT/'progress.json',dict(stage='statistics_recovery_stopped',error=str(exc),old_stops_preserved=True))
        raise
    finally:
        try:
            if newgpu is None:monitor.finish()
        finally:
            budget=clock.finish(status)
            if status=='complete':
                rp=OUT/'full/reports/complete.json';r=read(rp);sp=OUT/'full/statistics/complete.json'
                record=dict(passed=True,roles=60,logical_rules=21,physical_variants=41,source_selection_classifiers=2160,
                    trained_classifiers=2040,reused_classifiers=420,physical_endpoints=2460,prediction_rows=59040,
                    activity_seconds=read(budget)['activity_seconds'],budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                    report=r['report'],report_receipt=rel(rp),report_receipt_sha256=sha(rp),
                    statistics_complete=rel(sp),statistics_complete_sha256=sha(sp),
                    source_manifest=rel(clock.manifest),source_manifest_sha256=clock.digest,
                    training_source_manifest=rel(OLD_MANIFEST),training_source_manifest_sha256=sha(OLD_MANIFEST),
                    full_contract_sha256=sha(full_contract.PATH),recovery_contract=rel(REC/'contract.json'),
                    recovery_new_training=0,recovery_new_inference=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
                    old_results_preserved=True,old_stops_preserved=True,historical_audit_gaps_retained=True)
                write(REC/'completion.json',record);write(OUT/'full/completion.json',record)
                write(OUT/'progress.json',dict(stage='full_complete',passed=True,full_experiment_started=True,
                    activity_seconds=record['activity_seconds'],statistics_only_recovery=True))

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-manifest',required=True);a=parser.parse_args()
    clock=full_runtime.FullClock(STARTED,ROOT/a.source_manifest);full_runtime.install(clock)
    try:execute(clock)
    except BaseException:
        if clock.status=='running':clock.finish('stopped')
        raise
if __name__=='__main__':main()
