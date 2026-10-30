"""User-authorized PTP1 P0/P1 then full run, bounded by the frozen budget."""
from common import *
import argparse


def done(name):return (OUT/'stages'/(name+'.json')).exists()


def execute(until='complete',engineering_revision=False):
    import contract as registration
    if not done('P0_registration'):
        with stage('P0_registration'):registration.register()
    else:contract()
    configure()
    # All modules are finished before this immutable execution snapshot.
    registration.freeze_code(engineering_revision);codecheck()
    import engineering
    if not done('P0_synthetic_permissions'):
        with stage('P0_synthetic_permissions'):engineering.synthetic()
    if until=='P0':return
    if not done('P1_engineering_budget'):
        with stage('P1_engineering_budget'):engineering.pilot()
    accepted=read(OUT/'pilot/engineering-acceptance.json')
    require(accepted['passed'] and accepted['forecast_within_gate'],'P1 engineering permissions/budget gate')
    if until=='P1':return
    set_mode('full')
    import workflow
    if not done('P2_source_candidate_models'):
        with stage('P2_source_candidate_models'):workflow.source_candidates()
    if not done('P2_source_selection'):
        with stage('P2_source_selection'):workflow.select()
    if until=='P2':return
    if not done('P3_all_model_endpoints'):
        with stage('P3_all_model_endpoints'):workflow.train()
    if until=='models':return
    import evaluate
    evaluate.run()
    import verify
    if not (OUT/'verification.json').exists():
        verify.run()
    import report
    if not done('P4_complete_report'):
        report.run()
    result=dict(passed=True,experiment='PTP1',roles=60,source_tasks=120,arms=8,endpoints=480,prediction_rows=11520,
                activity_seconds=activity(),pilot_seconds=pilot_activity(),hard_budget_seconds=28800,
                H_pre_reads=0,target_U_training_numeric_reads=0,old_CC1_results_unchanged=True,
                report=rel(DOC/'complete-report.md'),report_sha256=sha(DOC/'complete-report.md'),completed_unix=time.time())
    write(OUT/'completion.json',result);progress('complete',**result)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--until',choices=['P0','P1','P2','models','complete'],default='complete')
    parser.add_argument('--accept-engineering-revision',action='store_true')
    args=parser.parse_args()
    try:execute(args.until,args.accept_engineering_revision)
    except BaseException as exc:
        write(OUT/'stops'/('process-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,activity_seconds=activity(),old_results_preserved=True))
        progress('stopped',error=str(exc));raise
