"""TD1 phase entry points. Full execution is gated by frozen engineering promotion."""
from common import *
import argparse
import traceback

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['p0','diagnostic-a','pilot','full','execute','report','status'])
    args=parser.parse_args()
    if args.command=='status':
        for name in ['progress.json','cost-ledger.json','pilot/promotion.json','completion.json']:
            p=OUT/name
            if p.exists(): print(name,json.dumps(read(p),ensure_ascii=False,default=scalar))
        return
    configure(); budget_start()
    try:
        if args.command=='p0':
            from contract import register
            with stage('P0_registration'): register()
        elif args.command=='diagnostic-a':
            from distortion import run_a
            with stage('A_distortion'): run_a()
        elif args.command=='pilot':
            from workflow import run_pilot
            from telemetry import Monitor
            with Monitor(OUT/'pilot/gpu-utilization.parquet'): run_pilot()
        elif args.command=='full':
            from workflow import run_full
            from telemetry import Monitor
            with Monitor(OUT/'gpu-utilization-full.parquet'): run_full()
        elif args.command=='execute':
            from workflow import run_pilot,run_full
            from telemetry import Monitor
            require((OUT/'manifests/seal.json').exists() and (OUT/'A/complete.json').exists(),
                    'Execute requires completed P0 and A')
            if not (OUT/'pilot/promotion.json').exists():
                with Monitor(OUT/'pilot/gpu-utilization.parquet'): run_pilot()
            with Monitor(OUT/'gpu-utilization-full.parquet'): run_full()
        elif args.command=='report':
            from report import report
            with stage('report'): report()
    except BaseException:
        traceback.print_exc()
        if (OUT/'manifests/seal.json').exists():
            try:
                from report import report
                report()
            except BaseException as report_error:
                print('Stop report failed:',str(report_error),flush=True)
        raise
    finally: cost_checkpoint('process_exit')

if __name__=='__main__': main()
