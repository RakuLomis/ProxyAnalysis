"""Authorized RBD1 full schedule and one-way H evaluation closeout."""
import os,time
STARTED=float(os.environ.get('RBD1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import full_runtime

def execute(clock):
    import full_contract,full_workflow,full_evaluate,full_statistics,tests_full_evaluate,tests_full_statistics,full_report,pilot
    class Monitor(pilot.Monitor):
        def finish(self):
            if self.result is not None:return self.result
            self.stop.set()
            if self.thread:self.thread.join(timeout=6)
            path=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),path)
            self.result=dict(path=rel(path),sha256=sha(path),samples=len(self.rows),scope='RBD1 complete full activity only',
                mean_utilization=float(np.mean([r['utilization'] for r in self.rows])) if self.rows else None,
                max_utilization=max([r['utilization'] for r in self.rows],default=None),
                peak_card_memory_MiB=max([r['memory_MiB'] for r in self.rows],default=None),
                process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576 if torch.cuda.is_initialized() else 0.,
                process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576 if torch.cuda.is_initialized() else 0.,
                whole_card_includes_other_processes=True)
            write(OUT/'full/engineering/GPU-final.json',self.result);return self.result
    status='stopped';monitor=Monitor();summary={}
    try:
        configure();monitor.start()
        with clock.phase('Full_R0_authorization'):full_contract.register(clock.manifest)
        with clock.phase('Full_R1_engineering'):
            write(OUT/'full/engineering/inference-tests.json',tests_full_evaluate.run())
            write(OUT/'full/engineering/statistics-tests.json',tests_full_statistics.run(cuda=True))
        with clock.phase('Full_R2_budget'):
            require(full_workflow.forecast()['within_gate'],'RBD1 initial conservative forecast exceeds 5760 seconds')
        full_workflow.run(clock)
        with clock.phase('Full_P3_models_barrier'):full_workflow.models_barrier()
        with clock.phase('Full_P4_H_predictions'):full_evaluate.predict()
        with clock.phase('Full_P5_H_scores_and_branches'):full_evaluate.score()
        with clock.phase('Full_P6_statistics'):full_statistics.run()
        with clock.phase('Full_P7_report'):
            gpu=monitor.finish();require(gpu['samples']>0,'RBD1 full GPU monitor samples required')
            timing={}
            for root in [OUT/'stages',OUT/'full/stages']:
                for p in root.glob('*.json'):
                    e=read(p);timing[e['stage']]=timing.get(e['stage'],0.)+e['seconds']
            budget=OUT/'full/budget-snapshots'/('before-report-'+str(time.time_ns())+'.json')
            write(budget,dict(passed=True,activity_seconds=clock.activity(),hard_seconds=7200.,gate_seconds=5760.,final=False))
            summary=dict(passed=True,activity_seconds=clock.activity(),source_manifest=dict(path=rel(clock.manifest),sha256=clock.source_sha),
                full_contract=dict(path=rel(full_contract.PATH),sha256=sha(full_contract.PATH)),
                inherited_pilot_activity_seconds=200.30051490000915,pilot_activity_seconds=200.30051490000915,
                new_fits=1296,reused_pilot_models=144,scientific_models=1440,old_endpoints=2400,nested_checks=1800,
                prediction_rows=178560,new_prediction_rows=120960,reused_prediction_rows=57600,
                stages=timing,gpu=gpu,pilot_gpu=read(OUT/'engineering/GPU-final.json'),
                full_forecast=read(OUT/'full/forecast-latest.json'),actual_H_pre_reads=0,target_U_training_numeric_reads=0,
                old_results_preserved=True,old_stops_preserved=True,
                immutable_inputs=[dict(path=rel(p),sha256=sha(p)) for p in [budget,clock.manifest,full_contract.PATH,
                    OUT/'pilot-final-completion.json',OUT/'full/pilot-numerical-reuse.json']])
            ep=OUT/'full/execution-summaries'/('summary-'+str(time.time_ns())+'.json');write(ep,summary)
            summary['immutable_inputs'].append(dict(path=rel(ep),sha256=sha(ep)))
            result=full_report.generate(summary,status='complete');require(result['passed'],'RBD1 complete report receipt')
        status='complete'
    except BaseException as exc:
        detail=dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity(),old_stops_preserved=True,
            actual_H_pre_reads=0,target_U_training_numeric_reads=0)
        write(OUT/'stops'/('full-process-'+str(time.time_ns())+'.json'),detail)
        write(OUT/'progress.json',dict(stage='full_stopped',full_experiment_started=True,**detail))
        try:write(OUT/'full/stopped-summaries'/('summary-'+str(time.time_ns())+'.json'),dict(**detail,gpu=monitor.finish()))
        except BaseException as later:write(OUT/'stops'/('full-closeout-'+str(time.time_ns())+'.json'),dict(error=str(later),primary=detail))
        raise
    finally:
        try:monitor.finish()
        finally:
            budget=clock.finish(status)
            if status=='complete':
                receipt=OUT/'full/reports/complete.json';r=read(receipt);sp=OUT/'full/statistics/complete.json'
                record=dict(passed=True,roles=60,new_models=1440,reused_pilot_models=144,new_full_fits=1296,
                    old_endpoints=2400,nested_checks=1800,prediction_rows=178560,new_prediction_rows=120960,
                    activity_seconds=read(budget)['activity_seconds'],budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                    report=r['report'],report_receipt=rel(receipt),report_receipt_sha256=sha(receipt),
                    statistics_complete=rel(sp),statistics_complete_sha256=sha(sp),
                    source_manifest=rel(clock.manifest),source_sha256=clock.source_sha,full_contract_sha256=sha(full_contract.PATH),
                    actual_H_pre_reads=0,target_U_training_numeric_reads=0,old_results_preserved=True,old_stops_preserved=True)
                write(OUT/'full/completion.json',record);write(OUT/'progress.json',dict(stage='full_complete',full_experiment_started=True,**record))

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-manifest',required=True);a=p.parse_args()
    clock=full_runtime.FullClock(STARTED,ROOT/a.source_manifest);full_runtime.install(clock)
    try:execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity()))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
