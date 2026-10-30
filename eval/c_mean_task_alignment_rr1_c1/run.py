"""Single finite C0-C4 command. No training, scoring, or full command exists."""
from common import *
import argparse
import traceback


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('command',choices=['execute'])
    parser.parse_args(); budget_start()
    try:
        import continuation as c
        with stage('C0_resume_evidence'):c.freeze()
        with stage('C1_resume_interface'):c.interface_tests()
        configure()
        from telemetry import Monitor
        with Monitor(OUT/'gpu-telemetry.parquet'):
            with stage('C2_remaining_materials'):c.materials_only()
        with stage('C3_merge_qualification'):c.merge()
        with stage('C4_budget_closeout'):c.closeout()
        progress('material_qualification_complete_full_budget_not_approved')
    except BaseException as exc:
        traceback.print_exc()
        write(OUT/'manifests/recovery-qualification.json',dict(passed=False,
              endpoint_qualification_complete=False,ready_for_full_resume=False,
              full_restart_allowed=False,status='continuation_stopped_pending',reason=str(exc)))
    finally:
        try:
            import continuation as c
            c.check_preserved()
            cost_checkpoint('pre_report')
            from report import report
            report()
        except BaseException: traceback.print_exc()
        shutdown()
    return 0 if (OUT/'compatibility/complete.json').exists() else 1


if __name__=='__main__':sys.exit(main())
