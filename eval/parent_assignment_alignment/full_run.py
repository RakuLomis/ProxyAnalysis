"""Fixed PAD1 full matrix: one-way global sealing then post-only evaluation."""
import os,time
STARTED=float(os.environ.get('PAD1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import full_runtime

def execute(clock):
    import full_contract,full_workflow,full_evaluate,full_statistics,tests_full_statistics,full_report
    from run import Monitor
    class FullMonitor(Monitor):
        def finish(self):
            self.stop.set()
            if self.thread:self.thread.join(timeout=6)
            if self.rows:
                p=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),p)
                write(OUT/'full/engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                    mean_utilization=float(np.mean([r['utilization'] for r in self.rows])),max_utilization=max(r['utilization'] for r in self.rows),
                    peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))
    monitor=FullMonitor();status='stopped'
    try:
        configure();monitor.start()
        with clock.phase('Full_R0_authorization'):full_contract.register(clock.manifest)
        with clock.phase('Full_R1_compatible_reuse'):full_workflow.reuse()
        with clock.phase('Full_R2_engineering'):
            result=dict(passed=True,runtime=full_runtime.synthetic(clock),barriers=full_evaluate.synthetic_test(),
                inference=full_evaluate.synthetic_prediction_test(),statistics=tests_full_statistics.run(cuda=True),report=full_report.synthetic_test())
            write(OUT/'full/engineering/acceptance.json',result)
        with clock.phase('Full_R3_budget_admission'):full_workflow.forecast()
        full_workflow.all_roles(clock)
        with clock.phase('Full_P3_global_models'):full_workflow.models_barrier()
        with clock.phase('Full_P4_H_post_predict'):full_evaluate.predict()
        with clock.phase('Full_P5_score_statistics'):full_evaluate.score()
        with clock.phase('Full_P6_report'):
            summary=dict(passed=True,counts=full_workflow.counts(),forecast=read(OUT/'full/forecast-latest.json'),
                H_pre_reads=0,target_U_training_numeric_reads=0,new_heads=0,new_kernel=0,new_M8_generation=0,
                old_results_preserved=True,old_stops_preserved=True)
            write(OUT/'full/execution-summary.json',summary);result=full_report.generate(summary)
            require(result['full_experiment_complete'],'Complete report agrees with all scientific seals')
        status='complete'
    except BaseException as e:
        detail=dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity(),full_experiment_started=True,old_stops_preserved=True)
        write(OUT/'stops'/('full-process-'+str(time.time_ns())+'.json'),detail);write(OUT/'progress.json',dict(stage='full_stopped',**detail))
        try:full_report.generate(detail,status='stopped')
        except BaseException as later:write(OUT/'stops'/('full-report-'+str(time.time_ns())+'.json'),dict(error=str(later),primary_error=detail))
        raise
    finally:
        try:monitor.finish()
        finally:
            clock.finish(status)
            if status=='complete':
                p=OUT/'full/reports/complete.json';r=read(p)
                write(OUT/'full/completion.json',dict(passed=True,roles=60,arms=43,trained_classifiers=2160,reused_classifiers=420,
                    logical_endpoints=2580,prediction_rows=61920,diagnostic_scopes=480,probe_scopes=240,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],report=r['report'],
                    report_receipt=rel(p),report_receipt_sha256=sha(p),source_manifest=rel(clock.manifest),source_manifest_sha256=sha(clock.manifest),
                    full_contract_sha256=sha(full_contract.PATH),H_pre_reads=0,target_U_training_numeric_reads=0,
                    new_heads=0,new_kernel=0,new_M8_generation=0,old_results_preserved=True,old_stops_preserved=True))
                write(OUT/'progress.json',dict(stage='full_complete',passed=True,activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],full_experiment_started=True))

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source-manifest',required=True);args=ap.parse_args()
    clock=full_runtime.FullClock(STARTED,ROOT/args.source_manifest);full_runtime.install(clock)
    try:execute(clock)
    except BaseException as e:
        if clock.status=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity()))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
