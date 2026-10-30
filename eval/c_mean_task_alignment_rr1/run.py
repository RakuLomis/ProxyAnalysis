"""Only RR1 R0-R4 is executable; no full experiment command exists."""
from common import *
import argparse
import traceback

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['execute','status','report'])
    args=parser.parse_args()
    if args.command=='status':
        for name in ['progress.json','cost-ledger.json','budget/recovery-estimate.json']:
            p=OUT/name
            if p.exists():print(name,json.dumps(read(p),ensure_ascii=False))
        return
    if args.command=='report':
        require(False,'Use execution closeout reporting; no unmetered report rerun')
    configure();budget_start()
    try:
        import recovery
        from telemetry import Monitor
        with Monitor(OUT/'gpu-telemetry.parquet'):
            with stage('R0_inventory'):recovery.register()
            with stage('R1_engineering'):recovery.engineering()
            with stage('R2_compatibility'):recovery.compatibility()
            with stage('R3_material_replay'):recovery.material_replay()
        with stage('R4_qualification'):
            recovery.check_legacy_preserved()
            from budget import estimate
            b=estimate(readiness=dict(engineering=True,compatibility=True,materials=True),compat_pending_seconds=0)
            write(OUT/'manifests/recovery-qualification.json',dict(passed=b['passed'],
                  ready_for_resume=b['passed'],full_restart_allowed=False,
                  status='awaiting_confirmation_full_resume' if b['passed'] else 'stop_recovery_budget_not_met'))
        progress('awaiting_confirmation_full_resume' if b['passed'] else 'stop_recovery_budget_not_met')
    except BaseException as exc:
        traceback.print_exc()
        write(OUT/'manifests/recovery-qualification.json',dict(passed=False,ready_for_resume=False,
              full_restart_allowed=False,status='repair_stopped',reason=str(exc)))
    finally:
        # Bounded closeout after a hard stop: only existing metadata, no new
        # CUDA/target computation or prediction. The cost remains included.
        try:
            from report import report
            report()
        except BaseException:
            traceback.print_exc()
        shutdown()

if __name__=='__main__':main()
