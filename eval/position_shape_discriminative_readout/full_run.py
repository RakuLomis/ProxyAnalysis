"""PSD1 full fixed matrix, one-way post-only H evaluation and closeout."""
import os,time
STARTED=float(os.environ.get('PSD1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import full_runtime,subprocess

class Monitor:
    def __init__(self,clock):self.clock=clock;self.rows=[];self.stop=threading.Event();self.thread=None;self.result=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        text=True,capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if result.returncode==0:
                        a=result.stdout.strip().splitlines()[0].split(',')
                        self.rows.append(dict(unix=time.time(),phase=self.clock.name,utilization=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        if self.result is not None:return self.result
        self.stop.set()
        if self.thread:self.thread.join(timeout=6)
        if not self.rows:
            path=OUT/'full/engineering'/('GPU-unavailable-'+str(time.time_ns())+'.json')
            write(path,dict(available=False,samples=0,reason='No successful GPU monitor samples; original failure retained'))
            self.result=dict(available=False,path=rel(path),sha256=sha(path),samples=0)
            return self.result
        frame=pd.DataFrame(self.rows);path=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(frame,path)
        phases=frame.groupby('phase').agg(samples=('utilization','size'),mean_utilization=('utilization','mean'),
            max_utilization=('utilization','max'),peak_card_memory_MiB=('memory_MiB','max')).reset_index()
        phasepath=OUT/'full/engineering/GPU-by-phase.parquet';save(phases,phasepath)
        self.result=dict(available=True,path=rel(path),sha256=sha(path),phase_path=rel(phasepath),phase_sha256=sha(phasepath),
            samples=len(frame),mean_utilization=float(frame.utilization.mean()),max_utilization=float(frame.utilization.max()),
            peak_card_memory_MiB=float(frame.memory_MiB.max()),process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576,whole_card_includes_other_processes=True)
        write(OUT/'full/engineering/GPU-final.json',self.result);return self.result

def execute(clock):
    import full_contract,full_workflow,full_evaluate,full_statistics,tests_full_statistics,full_report
    monitor=Monitor(clock);status='stopped';summary={}
    try:
        configure();monitor.start()
        with clock.phase('Full_R0_authorization'):full_contract.register(clock.manifest)
        with clock.phase('Full_R1_compatible_reuse'):full_workflow.reuse()
        with clock.phase('Full_R2_engineering'):
            result=dict(passed=True,runtime=full_runtime.synthetic(clock),barriers=full_evaluate.synthetic_test(),
                inference=full_evaluate.synthetic_prediction_test(),statistics=tests_full_statistics.run(cuda=True))
            write(OUT/'full/engineering/acceptance.json',result)
        with clock.phase('Full_R3_budget_admission'):
            require(full_workflow.forecast()['within_gate'],'PSD1 conservative initial forecast exceeds 10.8-hour gate')
        full_workflow.all_roles(clock)
        with clock.phase('Full_P3_global_models'):full_workflow.models_barrier()
        with clock.phase('Full_P4_H_post_prediction'):full_evaluate.predict()
        with clock.phase('Full_P5_H_label_scoring'):full_evaluate.score()
        with clock.phase('Full_P6_statistics'):full_statistics.run()
        with clock.phase('Full_P7_report'):
            gpu=monitor.finish();require(gpu['available'],'PSD1 complete execution requires actual GPU monitoring');clock.checkpoint()
            budgetpath=OUT/'full/budget-snapshots'/('before-report-'+str(time.time_ns())+'.json')
            write(budgetpath,dict(passed=True,activity_seconds=clock.activity(),hard_seconds=48600.,gate_seconds=38880.,
                stage='before-report',final=False,source_manifest=rel(clock.manifest),source_sha256=clock.digest))
            summary=dict(passed=True,counts=full_workflow.counts(),forecast=read(OUT/'full/forecast-latest.json'),
                gpu=gpu,budget_snapshot=dict(path=rel(budgetpath),sha256=sha(budgetpath)),
                source_manifest=dict(path=rel(clock.manifest),sha256=clock.digest),
                recovery_contract=dict(path=rel(full_contract.PATH),sha256=sha(full_contract.PATH)),
                actual_H_pre_reads=0,target_U_training_numeric_reads=0,new_heads=0,new_kernel=0,new_M8_generation=0,
                old_results_preserved=True,old_stops_preserved=True)
            timing={}
            for path in (OUT/'full/stages').glob('*.json'):
                entry=read(path);key=entry['stage'];timing[key]=timing.get(key,0.)+float(entry['seconds'])
            summary.update(source_new_fits=summary['counts']['source_candidate_fits'],
                formal_new_fits=summary['counts']['formal_new_fits'],reused_old_endpoints=summary['counts']['reused_LR'],
                source_selection_seconds=timing.get('full_source_selection',0.),
                formal_fit_seconds=timing.get('full_formal_role',0.),
                reused_compatible_endpoints=dict(pilot_source_candidates=216,pilot_formal_new=204,pilot_old_LR=42,total=462),
                inference_seconds=timing.get('Full_P4_H_post_prediction',0.),
                statistics_seconds=timing.get('Full_P6_statistics',0.),
                full_conservative_seconds=summary['forecast']['full_conservative_seconds'],full_stage_seconds=timing,
                activity_seconds=clock.activity(),timing_scope='full continuation; inherited pilot costs separately retained in ledger')
            execution_path=OUT/'full/execution-summaries'/('summary-'+str(time.time_ns())+'.json')
            write(execution_path,summary);write(OUT/'full/execution-summary.json',summary)
            summary['activity_seconds']=clock.activity()
            summary['immutable_inputs']=[dict(path=rel(path),sha256=sha(path)) for path in
                [execution_path,budgetpath,clock.manifest,full_contract.PATH]]
            result=full_report.generate(summary,status='complete')
            require(result.get('passed') is True or result.get('full_experiment_complete') is True,'PSD1 full report acceptance')
        status='complete'
    except BaseException as exc:
        detail=dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity(),full_experiment_started=True,
                    actual_H_pre_reads=0,target_U_training_numeric_reads=0,old_stops_preserved=True)
        write(OUT/'stops'/('full-process-'+str(time.time_ns())+'.json'),detail)
        write(OUT/'progress.json',dict(stage='full_stopped',**detail))
        try:
            summary.update(detail);summary['gpu']=monitor.finish()
            write(OUT/'full/stopped-summaries'/('summary-'+str(time.time_ns())+'.json'),dict(
                status='stopped',full_experiment_complete=False,**summary))
        except BaseException as later:write(OUT/'stops'/('full-report-'+str(time.time_ns())+'.json'),dict(error=str(later),primary_error=detail))
        raise
    finally:
        try:monitor.finish()
        finally:
            budget=clock.finish(status)
            if status=='complete':
                receipt=OUT/'full/reports/complete.json';record=read(receipt)
                write(OUT/'full/completion.json',dict(passed=True,roles=60,logical_rules=21,physical_variants=41,
                    source_selection_classifiers=2160,trained_classifiers=2040,reused_classifiers=420,
                    physical_endpoints=2460,prediction_rows=59040,
                    activity_seconds=read(budget)['activity_seconds'],budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                    report=record['report'],report_receipt=rel(receipt),report_receipt_sha256=sha(receipt),
                    source_manifest=rel(clock.manifest),source_manifest_sha256=clock.digest,
                    full_contract_sha256=sha(full_contract.PATH),actual_H_pre_reads=0,target_U_training_numeric_reads=0,
                    new_heads=0,new_kernel=0,new_M8_generation=0,old_results_preserved=True,old_stops_preserved=True))
                write(OUT/'progress.json',dict(stage='full_complete',passed=True,full_experiment_started=True,
                    activity_seconds=read(budget)['activity_seconds']))

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-manifest',required=True);args=parser.parse_args()
    clock=full_runtime.FullClock(STARTED,ROOT/args.source_manifest);full_runtime.install(clock)
    try:execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity()))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
