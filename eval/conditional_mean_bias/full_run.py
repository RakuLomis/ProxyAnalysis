"""CMB1 authorized full runner: no actual H until the entire model barrier."""
from common import *
import common
import full_runtime

def _execute(clock,source_manifest):
    # Import only after installing the full guard.  The process itself has
    # already been bootstrapped from its verified, immutable source snapshot.
    import full_contract
    import full_workflow
    import full_evaluate
    import full_statistics
    import full_report
    # The report module intentionally has no common/Torch dependency.  Bind
    # its repository roots explicitly when executing the immutable snapshot.
    full_report.ROOT=ROOT;full_report.OUT=OUT;full_report.DOC=DOC
    from run import GPUMonitor
    class FullMonitor(GPUMonitor):
        def snapshot(self):
            if not self.rows:return
            p=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet')
            save(pd.DataFrame(self.rows),p)
            write(OUT/'full/engineering/GPU-latest.json',dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
                mean_utilization=float(np.mean([r['utilization_percent'] for r in self.rows])),
                max_utilization=max(r['utilization_percent'] for r in self.rows),
                peak_memory_MiB=max(r['memory_MiB'] for r in self.rows)))
    monitor=FullMonitor();monitor.start();status='stopped';error=None
    try:
        configure();clock.codecheck()
        with clock.phase('Full_R0_contract'):
            cfg=full_contract.register(source_manifest)
        with clock.phase('Full_R1_compatible_reuse'):
            full_workflow.verify_reuse()
        with clock.phase('Full_R2_engineering'):
            result=dict(passed=True,runtime=full_runtime.synthetic(clock),
                H_capability=full_evaluate.synthetic_test(),statistics=full_statistics.synthetic_test())
            write(OUT/'full/engineering/startup-acceptance.json',result)
        with clock.phase('Full_R3_budget_admission'):
            full_workflow.forecast()
        full_workflow.all_roles(clock)
        with clock.phase('Full_P4_global_model_barrier'):
            full_workflow.models_barrier()
        monitor.snapshot()
        with clock.phase('Full_P5_H_post_prediction'):
            full_evaluate.predict()
        with clock.phase('Full_P6_sealed_H_score_statistics'):
            full_evaluate.score()
        with clock.phase('Full_P7_report_closeout'):
            actual=full_workflow.counts()
            summary=dict(passed=True,counts=actual,forecast=read(OUT/'full/forecast-latest.json'),
                source_handoff_gap_retained=True,old_stops_preserved=True,H_pre_reads=0,
                target_U_training_numeric_reads=0,full_experiment_started=True)
            write(OUT/'full/execution-summary.json',summary)
            result=full_report.generate(summary=summary)
            require(result['full_experiment_complete'],'Complete statistical and diagnostic report seal required')
        status='complete'
    except BaseException as e:
        error=dict(type=type(e).__name__,error=str(e),activity_seconds=clock.activity(),
            full_experiment_started=True,old_stops_preserved=True,source_handoff_gap_retained=True)
        write(OUT/'stops'/('full-process-'+str(time.time_ns())+'.json'),error)
        write(OUT/'progress.json',dict(stage='full_stopped',unix=time.time(),**error))
        try:full_report.generate(status='stopped',summary=error)
        except BaseException as report_error:
            write(OUT/'stops'/('full-report-closeout-'+str(time.time_ns())+'.json'),
                dict(error=str(report_error),primary_error=error,old_stops_preserved=True))
        raise
    finally:
        try:monitor.finish()
        finally:
            clock.finish(status)
            if status=='complete':
                write(OUT/'full/completion.json',dict(passed=True,roles=60,arms=17,logical_endpoints=1020,
                    new_classifiers=600,reused_classifiers=420,prediction_rows=24480,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],
                    H_pre_reads=0,target_U_training_numeric_reads=0,source_handoff_gap_retained=True,
                    old_stops_preserved=True,full_contract_sha256=sha(full_contract.PATH),
                    source_manifest=rel(source_manifest),source_manifest_sha256=sha(source_manifest)))
                write(OUT/'progress.json',dict(stage='full_complete',full_experiment_started=True,
                    activity_seconds=read(OUT/'cost-ledger.json')['activity_seconds'],passed=True))

def main(started,source_manifest):
    clock=full_runtime.FullClock(started,source_manifest);full_runtime.install(clock);clock.start()
    try:
        _execute(clock,source_manifest)
    except BaseException as e:
        # Imports, monitor construction and source validation are also inside
        # the continuous session and have their own safe startup closeout.
        if clock.state=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),
                dict(error=str(e),type=type(e).__name__,activity_seconds=clock.activity(),
                    old_stops_preserved=True,source_handoff_gap_retained=True))
            clock.finish('stopped')
        raise
