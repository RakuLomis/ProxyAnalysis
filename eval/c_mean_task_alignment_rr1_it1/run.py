"""Finite target initialization timing only: no full/training/scoring command."""
from common import *
import common as runtime
import argparse
import traceback


def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['execute']);p.parse_args()
    budget_start();success=False
    try:
        import timing
        with stage('IT0_registration'):timing.register()
        with stage('IT1_interface_engineering'):timing.engineering()
        from telemetry import Monitor
        with Monitor(OUT/'gpu-telemetry.parquet'):
            with stage('IT2_matched_timing'):timing.measure()
        with stage('IT3_budget_inputs'):timing.budget_inputs()
        with stage('IT4_preservation_closeout'):timing.preserved_check()
        success=True
    except BaseException as exc:
        traceback.print_exc()
        write(OUT/'manifests/qualification.json',dict(status='target_initialization_timing_stopped_pending',
              target_init_inputs_complete=False,registered_estimate_inputs_complete=False,
              full_restart_allowed=False,reason=str(exc)))
    finally:
        try:
            # The fixed allowance covers only the final metadata transaction.
            # All scientific work and preservation checks happened before it.
            start=reserve_finalization()
            if success:
                timing.estimate()
                write(OUT/'manifests/qualification.json',dict(
                    status='target_initialization_timing_complete_awaiting_budget_confirmation',
                    target_init_inputs_complete=True,registered_estimate_inputs_complete=True,
                    all_runtime_components_measured=False,old_6p4_hour_gate_passed=False,
                    full_restart_allowed=False,new_model_fits=0,query_H_reads=0))
                progress('target_initialization_timing_complete_awaiting_budget_confirmation')
            from report import report
            report()
            tail=time.perf_counter()-start
            require(tail<=5.,'IT1 metadata closeout exceeded declared five-second allowance')
            write(OUT/'finalization.json',dict(passed=True,actual_finalization_seconds=tail,
                  accounted_allowance_seconds=5.,full_experiment_started=False))
        except BaseException as exc:
            traceback.print_exc();success=False
            actual=time.perf_counter()-runtime._START
            runtime._CLOSED=max(timing_elapsed(),actual+2.)
            cost_checkpoint('IT1_failed_closeout',measured_until_error_seconds=actual,
                            failure_metadata_allowance_seconds=2.,accounting_is_conservative=True)
            write(OUT/'manifests/qualification.json',dict(status='target_initialization_timing_stopped_pending',
                  target_init_inputs_complete=False,registered_estimate_inputs_complete=False,
                  full_restart_allowed=False,reason='Finalization failure: '+str(exc)))
            progress('IT1_finalization_stopped',reason=str(exc))
            write(OUT/'failures/finalization.json',dict(reason=str(exc),automatic_retry=False))
            try:
                from report import report
                report()
            except BaseException:traceback.print_exc()
    return 0 if success else 1


if __name__=='__main__':sys.exit(main())
