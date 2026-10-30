"""CMA1 guarded phase runner; no automatic scientific or budget revisions."""
from common import *
import argparse
import traceback


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['p0','engineering','pilot','full','execute','report','status'])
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
        elif args.command=='engineering':
            from workflow import run_engineering
            with stage('P1_engineering'): run_engineering()
        elif args.command=='pilot':
            from workflow import run_pilot
            run_pilot()
        elif args.command=='full':
            from workflow import run_full
            run_full()
        elif args.command=='execute':
            from workflow import run_engineering,run_pilot,run_full
            require((OUT/'manifests/seal.json').exists(),'P0 registration must complete first')
            if not (OUT/'engineering/complete.json').exists():
                with stage('P1_engineering'): run_engineering()
            if not (OUT/'pilot/promotion.json').exists(): run_pilot()
            run_full()
        elif args.command=='report':
            from report import report
            with stage('report'): report()
    except BaseException:
        traceback.print_exc()
        if (OUT/'manifests/seal.json').exists():
            try:
                from report import report
                report()
            except BaseException as exc:
                print('Stop report unavailable:',str(exc),flush=True)
        raise
    finally:
        cost_checkpoint('process_exit')


if __name__=='__main__':
    main()
