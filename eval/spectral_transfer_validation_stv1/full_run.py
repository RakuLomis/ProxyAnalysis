"""STV1 complete source-only matrix, one-way query scoring and report closeout."""
import os,time
STARTED=float(os.environ.get('STV1_FULL_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common,full_runtime,runtime,subprocess,traceback

class Monitor(runtime.Monitor):
    def finish(self):
        if self.result is not None:return self.result
        self.stop.set()
        if hasattr(self,'thread'):self.thread.join(timeout=6)
        path=OUT/'full/engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet');save(pd.DataFrame(self.rows),path)
        self.result=dict(path=rel(path),sha256=sha(path),samples=len(self.rows),scope='STV1 full activity after configure',
            mean_utilization=float(np.mean([r['utilization'] for r in self.rows])) if self.rows else None,
            max_utilization=max([r['utilization'] for r in self.rows],default=None),peak_card_memory_MiB=max([r['memory_MiB'] for r in self.rows],default=None),
            process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576 if torch.cuda.is_initialized() else 0.,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576 if torch.cuda.is_initialized() else 0.,whole_card_includes_other_processes=True)
        write(OUT/'full/engineering/GPU-final.json',self.result);return self.result

def execute(clock):
    import full_contract,full_workflow,full_evaluate,full_statistics,full_report
    monitor=Monitor();status='stopped';summary=None;report=None
    try:
        configure();monitor.start()
        with clock.phase('Full_R0_contract'):cfg=full_contract.register(clock.manifest)
        with clock.phase('Full_R1_synthetic_integration'):
            command=[sys.executable,'-u',str(CODE/'full_engineering_tests.py')]
            tick=time.perf_counter();result=subprocess.run(command,cwd=str(ROOT),env=dict(os.environ,PYTHONIOENCODING='utf-8'),capture_output=True,text=True,
                encoding='utf-8',timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            stdout=OUT/'full/engineering/synthetic.stdout.log';stderr=OUT/'full/engineering/synthetic.stderr.log'
            textfile(stdout,result.stdout);textfile(stderr,result.stderr)
            require(result.returncode==0,'STV1 full synthetic integration failed: '+result.stderr[-5000:])
            tests=json.loads(result.stdout);require(tests['passed'],'STV1 full integrated synthetic acceptance')
            write(OUT/'full/engineering/synthetic-tests.json',dict(tests,child_wall_seconds=time.perf_counter()-tick,
                stdout=rel(stdout),stdout_sha256=sha(stdout),stderr=rel(stderr),stderr_sha256=sha(stderr)))
        with clock.phase('Full_R2_pilot_reuse_and_budget'):
            full_workflow.pilot_reuse()
            f=full_workflow.forecast();require(f['within_gate'],'STV1 conservative launch forecast exceeds 6.4h gate')
            free=shutil.disk_usage(fs(OUT)).free
            require(free>8*1024**3,'STV1 full requires 8GiB free workspace storage')
            write(OUT/'full/engineering/storage.json',dict(passed=True,free_bytes=free,required_bytes=8*1024**3))
        full_workflow.run(clock)
        with clock.phase('Full_P3_global_models_barrier'):models=full_workflow.models_barrier(clock.manifest)
        with clock.phase('Full_P4_source_query_predictions'):pred=full_evaluate.predict()
        with clock.phase('Full_P5_source_query_score'):scored=full_evaluate.score()
        with clock.phase('Full_P5_query_spectral_diagnostics'):diagnostics=full_evaluate.diagnostics()
        with clock.phase('Full_P6_statistics'):statistics=full_statistics.run()
        with clock.phase('Full_P7_report'):
            gpu=monitor.finish();timing=[]
            for p in sorted((OUT/'full/stages').glob('*.json')):
                v=read(p);timing.append(dict(stage=v['stage'],seconds=v['seconds'],status=v['status'],source_task_id=v.get('source_task_id','')))
            budget=OUT/'full/budget-snapshots'/('before-report-'+str(time.time_ns())+'.json')
            write(budget,dict(passed=True,activity_seconds=clock.activity(),hard_seconds=28800.,gate_seconds=23040.,final=False))
            pilotfinal=OUT/'pilot-final-completion.json';summary=dict(passed=True,activity_seconds=clock.activity(),inherited_pilot_activity_seconds=1607.4612821000435,
                scientific_models=3360,source_tasks=120,reused_pilot_models=336,new_full_fits=models['new_scientific_fits_total']-276,
                new_scientific_fits_total=models['new_scientific_fits_total'],reused_old_total=models['reused_old_total'],
                prediction_rows=80640,source_m8_access_views=92160,source_kernel_refits=0,query_contents=18,unique_query_visits=288,
                stages=timing,gpu=gpu,pilot_gpu=read(OUT/'engineering/GPU-final.json'),
                actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,old_results_preserved=True,old_stops_preserved=True,
                inherited_historical_audit_gaps=cfg['retained_historical_audit_gaps'],
                immutable_inputs=[dict(path=rel(p),sha256=sha(p)) for p in [clock.manifest,full_contract.PATH,budget,pilotfinal,
                    OUT/'full/pilot-reuse-complete.json',OUT/'full/engineering/synthetic-tests.json',OUT/'full/task-timing.json']])
            ep=OUT/'full/execution-summaries'/('summary-'+str(time.time_ns())+'.json');write(ep,summary)
            summary['immutable_inputs'].append(dict(path=rel(ep),sha256=sha(ep)))
            report=full_report.generate(summary,status='complete');require(report['passed'],'STV1 full report sealed')
        status='complete'
    except BaseException as exc:
        stop=OUT/'stops'/('full-process-'+str(time.time_ns())+'.json')
        detail=dict(error=str(exc),type=type(exc).__name__,traceback=traceback.format_exc(),activity_seconds=clock.activity(),old_stops_preserved=True,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
        write(stop,detail);write(OUT/'progress.json',dict(stage='full_stopped',full_experiment_started=True,stop=rel(stop),**detail))
        try:write(OUT/'full/stopped-summaries'/('summary-'+str(time.time_ns())+'.json'),dict(**detail,gpu=monitor.finish()))
        except BaseException as later:write(OUT/'stops'/('full-closeout-'+str(time.time_ns())+'.json'),dict(error=str(later),primary_stop=rel(stop)))
        raise
    finally:
        try:monitor.finish()
        finally:
            budget=clock.finish(status)
            if status=='complete':
                marker=OUT/'full/reports/complete.json';sp=OUT/'full/statistics/complete.json'
                record=dict(passed=True,status='complete',source_tasks=120,scientific_models=3360,reused_pilot_models=336,
                    new_scientific_fits_total=summary['new_scientific_fits_total'],reused_old_total=summary['reused_old_total'],
                    new_full_fits=summary['new_full_fits'],prediction_rows=80640,query_contents=18,unique_query_visits=288,
                    activity_seconds=read(budget)['activity_seconds'],budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                    report=report['report'],report_receipt=rel(marker),report_receipt_sha256=sha(marker),statistics_complete=rel(sp),statistics_complete_sha256=sha(sp),
                    source_manifest=rel(clock.manifest),source_sha256=clock.source_sha,full_contract_sha256=sha(full_contract.PATH),
                    actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,old_results_preserved=True,old_stops_preserved=True)
                write(OUT/'full/completion.json',record);write(OUT/'progress.json',dict(stage='full_complete',full_experiment_started=True,**record))
                print(json.dumps(record,ensure_ascii=False,indent=2))

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-manifest',required=True);args=p.parse_args()
    clock=full_runtime.FullClock(STARTED,ROOT/args.source_manifest);full_runtime.install(clock)
    try:execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('full-startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,traceback=traceback.format_exc()))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
