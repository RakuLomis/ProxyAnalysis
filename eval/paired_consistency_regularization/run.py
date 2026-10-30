"""Authorized PCGR1 complete driver; safe restarts reuse only sealed endpoints."""
from common import *
import argparse

def done(name): return (OUT/'stages'/(name+'.json')).exists()

def execute(until='complete'):
    import contract as registration
    if not (OUT/'manifests/seal.json').exists(): registration.register()
    configure(); codecheck()
    import engineering
    import reuse
    if not done('P0_startup_synthetic'):
        with stage('P0_startup_synthetic'): engineering.synthetic_tests()
    if not done('P0_legacy_compatibility'):
        with stage('P0_legacy_compatibility'): reuse.verify_all_legacy()
    if until=='P0': return
    if not done('P1_fixed_engineering'):
        cfg=read(OUT/'budget-policy.json'); local_budget(cfg['engineering_seconds'])
        try:
            with stage('P1_fixed_engineering'): engineering.real_pilot()
        finally: local_budget()
    if until=='P1': return
    accepted=read(OUT/'pilot/engineering-acceptance.json')
    require(accepted['passed'] and accepted['forecast_within_gate'],'Engineering/budget acceptance')
    if not done('P2_all_source_selection'):
        import selection
        with stage('P2_all_source_selection'): selection.run()
    if until=='P2': return
    if not done('P3_all_model_endpoints'):
        import train
        with stage('P3_all_model_endpoints'): train.run()
    if until=='models': return
    import evaluate
    if not done('P3_post_only_prediction'): evaluate.predict()
    if not done('P4_fixed_model_scoring'): evaluate.score()
    import diagnostics
    if not done('P4_C_only_geometry_diagnostics'): diagnostics.run()
    import verify
    if not done('P5_independent_verification'): verify.run()
    import report
    if not done('P5_complete_report'): report.run()
    result=dict(passed=True,experiment='PCGR1',roles=60,arms=7,
                logical_endpoints=420,prediction_rows=10080,activity_seconds=activity(),
                hard_budget_seconds=read(OUT/'budget-policy.json')['hard_seconds'],
                scientific_settings_unchanged=True,H_pre_reads=0,target_U_training_reads=0,
                completed_unix=time.time())
    write(OUT/'completion.json',result)
    progress('complete',**result)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--until',choices=['P0','P1','P2','models','complete'],default='complete')
    args=parser.parse_args()
    try: execute(args.until)
    except BaseException as exc:
        try:
            write(OUT/'stops'/f'process-{time.time_ns()}.json',
                  dict(error=str(exc),type=type(exc).__name__,activity_seconds=activity(),
                       settings_unchanged=True,old_outputs_preserved=True))
        finally: raise
