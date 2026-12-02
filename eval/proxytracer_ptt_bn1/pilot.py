"""BN1 P0--P2 coordinator; no source-inner A100/B100 or outer test launch."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import threading,subprocess,traceback,os
from .runtime import ROOT,OUT,activate,read_ref,stop
from eval.proxytracer_ptt_full import common as c


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=('normalization','engineering','diagnostic'),required=True)
    args=parser.parse_args();clock=activate();samples=[];halt=threading.Event();start=perf_counter()
    c.put(OUT/'control'/f'{args.stage}-process-start-{os.getpid()}.json',dict(pid=os.getpid(),stage=args.stage,
        activity_seconds=clock.activity(),source_P3_started=False))
    def monitor():
        while not halt.is_set():
            try:
                output=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                values=[float(x.strip()) for x in output.stdout.strip().split(',')]
                samples.append(dict(activity_seconds=clock.activity(),gpu_percent=values[0],memory_MiB=values[1],power_W=values[2]))
            except Exception as error:samples.append(dict(activity_seconds=clock.activity(),error=str(error)))
            halt.wait(2)
    watcher=threading.Thread(target=monitor,daemon=True);watcher.start();code=1
    try:
        clock.guard();torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        from .freeze import lock,check
        source=lock(clock)
        p0=c.read(OUT/'p0/complete.json');book=read_ref(p0['files']['inventory'])
        if args.stage=='normalization':
            from .test_normalization import run_synthetic
            result=c.put(OUT/'engineering/normalization-synthetic.json',run_synthetic())
        elif args.stage=='engineering':
            from .engineering import run_engineering
            result=run_engineering(book,clock,OUT/'engineering/actual')
        else:
            c.require(c.read(OUT/'engineering/normalization-synthetic.json')['passed'] and
                      c.read(OUT/'engineering/actual/complete.json')['passed'],'engineering before frozen diagnostic')
            from .reader import BN1Reader
            from .diagnostic import run_diagnostic
            cases=read_ref(p0['files']['cases'])['cases']
            def factory(context):return BN1Reader(book,context['scope_id'],context['inner_repeat'],context['arm'],clock)
            result=run_diagnostic(book,clock,OUT/'diagnostic',cases=cases,reader_factory=factory)
        check(source,clock.guard);clock.progress('BN1-'+args.stage+'-passed',result=result)
        code=0
        print(json.dumps(dict(passed=True,stage=args.stage,result=result,activity_seconds=clock.activity())),flush=True)
    except BaseException as error:
        ref=stop(clock,error,args.stage)
        print(json.dumps(dict(passed=False,stage=args.stage,stop=ref,error=str(error))),flush=True)
        traceback.print_exc();raise
    finally:
        halt.set();watcher.join(timeout=5);clock.closing=True;events=clock.seal_events()
        c.put(OUT/'control'/f'{args.stage}-process-closeout-{os.getpid()}.json',dict(stage=args.stage,returncode=code,
            elapsed_seconds=perf_counter()-start,activity_seconds=clock.activity(),events=events,samples=samples,
            source_P3_started=False,outer_test_read=False))


if __name__=='__main__':main()
