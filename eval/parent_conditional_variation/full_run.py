"""Authorized complete PCV1 matrix, evaluated only after global sealing."""
import os,time
STARTED=float(os.environ.get('PCV1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common
import full_runtime

def execute(clock):
    import full_contract,full_workflow,full_evaluate,tests_full,full_report
    from run import Monitor
    class FullMonitor(Monitor):
        def snapshot(self):
            if not self.rows:return
            p=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet')
            save(pd.DataFrame(self.rows),p)
            write(OUT/'full/engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                mean_utilization=float(np.mean([r['utilization'] for r in self.rows])),
                max_utilization=max(r['utilization'] for r in self.rows),
                peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))
    monitor=FullMonitor();monitor.start();status='stopped'
    try:
        configure()
        with clock.phase('Full_R0_contract'):
            full_contract.register(clock.manifest)
        with clock.phase('Full_R1_pilot_reuse'):
            full_workflow.reuse()
        with clock.phase('Full_R2_engineering'):
            result=dict(passed=True,runtime=full_runtime.synthetic(clock),
                full_matrix=tests_full.run(cuda=True),report=full_report.synthetic_test())
            write(OUT/'full/engineering/acceptance.json',result)
        with clock.phase('Full_R3_budget_admission'):
            full_workflow.forecast()
        full_workflow.all_roles(clock)
        with clock.phase('Full_P4_global_model_barrier'):
            full_workflow.models_barrier()
        monitor.snapshot()
        with clock.phase('Full_P5_H_post_prediction'):
            full_evaluate.predict()
        with clock.phase('Full_P6_H_score_statistics'):
            full_evaluate.score()
        with clock.phase('Full_P7_report_closeout'):
            summary=dict(passed=True,counts=full_workflow.counts(),
                forecast=read(OUT/'full/forecast-latest.json'),H_pre_reads=0,
                target_U_training_numeric_reads=0,new_kernel_fits=0,new_head_fits=0,
                new_M8_generation=0,source_handoff_gap_retained=True,old_stops_preserved=True)
            write(OUT/'full/execution-summary.json',summary)
            result=full_report.generate(summary=summary)
            require(result['full_experiment_complete'],'Full report must agree with complete scientific seals')
        status='complete'
    except BaseException as e:
        detail=dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity(),
            full_experiment_started=True,old_stops_preserved=True,source_handoff_gap_retained=True)
        write(OUT/'stops'/('full-process-'+str(time.time_ns())+'.json'),detail)
        write(OUT/'progress.json',dict(stage='full_stopped',**detail))
        try:full_report.generate(summary=detail,status='stopped')
        except BaseException as later:
            write(OUT/'stops'/('full-report-closeout-'+str(time.time_ns())+'.json'),
                dict(error=str(later),primary_error=detail,old_stops_preserved=True))
        raise
    finally:
        try:monitor.finish()
        finally:
            clock.finish(status)
            if status=='complete':
                rp=OUT/'full/reports/complete.json'
                write(OUT/'full/completion.json',dict(passed=True,roles=60,arms=12,
                    trained_classifiers=540,reused_classifiers=180,logical_endpoints=720,
                    prediction_rows=17280,diagnostic_scopes=480,frozen_heads_replayed=2700,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],
                    full_contract_sha256=sha(full_contract.PATH),source_manifest=rel(clock.manifest),
                    source_manifest_sha256=sha(clock.manifest),report=read(rp)['report'],
                    report_receipt=rel(rp),report_receipt_sha256=sha(rp),H_pre_reads=0,
                    target_U_training_numeric_reads=0,new_kernel_fits=0,new_head_fits=0,new_M8_generation=0,
                    old_stops_preserved=True,source_handoff_gap_retained=True))
                write(OUT/'progress.json',dict(stage='full_complete',passed=True,full_experiment_started=True,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds']))

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-manifest',required=True)
    args=parser.parse_args();clock=full_runtime.FullClock(STARTED,ROOT/args.source_manifest)
    full_runtime.install(clock)
    try:execute(clock)
    except BaseException as e:
        if clock.status=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),
                dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity(),old_stops_preserved=True))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
