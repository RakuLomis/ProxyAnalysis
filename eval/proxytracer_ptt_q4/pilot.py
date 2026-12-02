"""Finite Q4 source/diagnosis/CUDA pilot; production is not auto-started."""
import argparse
from pathlib import Path
from time import perf_counter
import gc
import json
import threading
import subprocess
import traceback

from .runtime import ROOT,OUT,activate,read_ref,stop
from eval.proxytracer_ptt_full import common as c


def diagnosis(clock,book,p0):
    from .diagnostic import run_diagnostic
    from .reader import Q4Reader
    cases=read_ref(p0['files']['diagnostic_cases'])['cases']
    def factory(context):
        return Q4Reader(book,context['scope_id'],context['inner_repeat'],context['arm'],clock).set_phase('diagnostic')
    return run_diagnostic(book,clock,OUT/'diagnostic',cases=cases,reader_factory=factory)


def engineering(clock,book):
    import torch
    from .reader import Q4Reader
    from .fit import fit_b,produce_a
    from eval.proxytracer_ptt_full.pipeline import RECIPES
    from .engineering import real_equivalence
    equivalence=real_equivalence(clock,book)
    gc.collect();torch.cuda.empty_cache()
    receipts=[];buckets={}
    for name,inner in [('inner',2),('final',None)]:
        clock.guard();cells={};seed=20261112 if inner else 20261113
        for method,arm in [('JS','Full-SUP'),('JP','Full-P')]:
            clock.guard();reader=Q4Reader(book,'S1-DOM-vless-1',inner,arm,clock)
            home=OUT/'engineering'/name/method
            init=None
            if arm=='Full-P':
                init=produce_a(reader,RECIPES[1],seed,home=home/'A',engineering=True,steps=3)
                a=read_ref(init['complete'])
                c.require(a['physical_A_updates']==3 and not a['production_complete'],'explicit nonproduction A pilot')
                cells['A']=[r['audit']['seconds'] for r in a['step_audits']]
                del init['model'];gc.collect();torch.cuda.empty_cache()
            result=fit_b(reader,RECIPES[1],seed,home=home/'B',points=(2,),init=init,engineering=True,steps=3)
            value=read_ref(result['complete'])
            c.require(not value['production_complete'] and value['physical_B_updates']==3,'explicit three-step B pilot')
            c.require(value['pre_B_reads']==value['test_reads']==value['validation_reads']==0,'training-only B pilot')
            cells[method]=[r['audit']['seconds'] for r in value['step_audits']]
            receipts.append(result['complete'])
            del result,reader;gc.collect();torch.cuda.empty_cache()
        buckets[name]=cells
    rate_b=max(max(v[key][1:]) for v in buckets.values() for key in ('JS','JP'))
    rate_a=max(max(v['A'][1:]) for v in buckets.values())
    measured=clock.activity()
    # Full figures include raw/source/load, validations, train-eval trajectories,
    # snapshot readbacks and report allowance, not just CUDA update kernels.
    expected_remaining=9000*rate_b+800*rate_a+1200
    conservative_remaining=1.35*(9000*rate_b+800*rate_a)+1800
    forecast=dict(max_B_updates=9000,max_new_A_updates=800,B_step_seconds=rate_b,A_step_seconds=rate_a,
        activity_at_forecast=measured,expected_remaining_seconds=expected_remaining,
        conservative_remaining_seconds=conservative_remaining,expected_cumulative_seconds=measured+expected_remaining,
        conservative_cumulative_seconds=measured+conservative_remaining,
        includes_preparation_validation_trajectory_IO_and_closeout=True,production_budget_approved=False)
    return c.put(OUT/'engineering/real-timing.json',dict(passed=True,real_equivalence=equivalence,receipts=receipts,timing=buckets,forecast=forecast,
        heldout_numeric_reads=0,training_pre_A_only=True,all_endpoints_nonproduction=True))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['diagnostic','synthetic','engineering'],required=True)
    args=parser.parse_args();clock=activate();samples=[];halt=threading.Event()
    def monitor():
        while not halt.is_set():
            try:
                result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                values=[float(x.strip()) for x in result.stdout.strip().split(',')]
                samples.append(dict(activity_seconds=clock.activity(),gpu_percent=values[0],memory_MiB=values[1],power_W=values[2]))
            except Exception as error:samples.append(dict(activity_seconds=clock.activity(),error=str(error)))
            halt.wait(2)
    observer=threading.Thread(target=monitor,daemon=True);observer.start();started=perf_counter()
    try:
        clock.guard();torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        p0=c.read(OUT/'p0/complete.json');book=read_ref(p0['files']['inventory'])
        if args.stage=='diagnostic':result=diagnosis(clock,book,p0)
        elif args.stage=='synthetic':
            from .test_training import run_synthetic
            value=run_synthetic(fixture_directory=OUT/'engineering/synthetic-fixture')
            result=c.put(OUT/'engineering/synthetic-training.json',value)
        else:result=engineering(clock,book)
        clock.progress('Q4-'+args.stage+'-passed',result=result)
        print(json.dumps(dict(passed=True,stage=args.stage,result=result,activity_seconds=clock.activity())),flush=True)
    except BaseException as error:
        failure=stop(clock,error,args.stage)
        print(json.dumps(dict(passed=False,stage=args.stage,stop=failure,error=str(error))),flush=True)
        traceback.print_exc();raise
    finally:
        halt.set();observer.join(timeout=5);clock.closing=True;events=clock.seal_events()
        c.put(OUT/'control'/f'{args.stage}-process-closeout-{int(started*1000)}.json',dict(stage=args.stage,
            elapsed_seconds=perf_counter()-started,activity_seconds=clock.activity(),events=events,
            samples=samples,production_started=False))


if __name__=='__main__':main()
