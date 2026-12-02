"""Finite legal-train A/B CUDA check; never a production initialization."""
from pathlib import Path
from datetime import datetime
import gc
import math
from unittest.mock import patch
from .runtime import activate
from eval.proxytracer_ptt_full import common as c


def main():
    clock=activate()
    try:
        clock.guard_engineering()
        torch,runtime=c.numeric_runtime()
        from .reader import PairedReader
        from .fit import fit_pipeline,expected_context
        from . import fit as fitting
        from .run import check_sources,read_ref
        from eval.proxytracer_ptt_full import field_codec,graphs
        from eval.proxytracer_ptt_full.full_model import build_model
        from eval.proxytracer_ptt_full.endpoint import verify_endpoint
        from eval.proxytracer_ptt_full.pipeline import RECIPES
        p0=c.read(c.OUT/'p0/complete.json');check_sources(p0,clock)
        book=read_ref(p0['files']['inventory'],clock.guard)
        results=[];timing={}
        for level,inner in [('inner',2),('final',None)]:
            clock.guard_engineering()
            reader=PairedReader(book,'S1-DOM-vless-1',inner,'Full-P',clock)
            expected=expected_context(reader,RECIPES[0],20261112,
                phase_a_epochs=3,phase_b_epochs=(2,),engineering_override=True,
                step_limits={'A':3,'B':2},microbatch=2048,execution='two_pass')
            request=c.put(c.OUT/'engineering'/level/'request.json',dict(expected=expected,locked_before_fit=True))
            original_step=fitting.train_step
            def observed_step(*args,**kwargs):
                if kwargs.get('phase')!='A':return original_step(*args,**kwargs)
                norms=[];tensor_hooks=[]
                def observe(_module,inputs):
                    for value in inputs:
                        c.require(value.requires_grad,'both cross-side representation leaves receive gradients')
                        tensor_hooks.append(value.register_hook(lambda grad: norms.append(float(grad.norm().item()))))
                handle=args[1].register_forward_pre_hook(observe)
                try:
                    result=original_step(*args,**kwargs)
                    c.require(len(norms)==4 and all(math.isfinite(x) and x>0 for x in norms),
                              'both pre and post in both masked pairs contribute finite nonzero gradients')
                    result['audit']['representation_gradient_norms']=norms
                    return result
                finally:
                    handle.remove()
                    for handle in tensor_hooks:handle.remove()
            with patch.object(fitting,'train_step',observed_step):
                result=fit_pipeline(reader,RECIPES[0],20261112,
                    phase_a_epochs=3,phase_b_epochs=(2,),engineering_override=True,
                    step_limits={'A':3,'B':2},microbatch=2048,execution='two_pass',
                    home=c.OUT/'engineering'/level/'fit')
            verification=verify_endpoint(result['complete_ref'],expected,purpose='engineering',
                closeout_ref=result['closeout_ref'],guard=clock.guard)
            complete=read_ref(result['complete_ref'],clock.guard)
            stages=complete['stages'];a,b=stages
            c.require(a['completed_steps']==3 and b['completed_steps']==2,
                      'complete finite engineering A/B update counts')
            c.require(a['last_step']['gradient_norm_before_clip']>0 and b['last_step']['gradient_norm_before_clip']>0,
                      'nonzero finite pretraining and supervised gradients')
            timing[level]=dict(A_max_step_seconds=a['last_step']['seconds'],
                max_step_seconds=b['last_step']['seconds'],A_timing='third fixed engineering update',
                B_timing='second fixed engineering update',full_lifecycle_seconds=result['seconds'])
            receipt=c.put(c.OUT/'engineering'/level/'receipt.json',dict(passed=True,request=request,
                complete=result['complete_ref'],closeout=result['closeout_ref'],verification=verification))
            results.append(receipt)
            # Stage A cannot depend on the task class-head initialization.
            codec=read_ref(complete['codec'],clock.guard)
            cfg,vocab=field_codec.write_model_files(codec,c.OUT/'engineering'/level/'initialization')
            with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
                torch.manual_seed(20261112);m5=build_model(cfg,vocab,graphs.build_graphs(),5)
                torch.manual_seed(20261112);m30=build_model(cfg,vocab,graphs.build_graphs(),30)
                enc=lambda m:{n:t for n,t in m.state_dict().items() if not n.startswith('aggregator.')}
                left,right=enc(m5),enc(m30)
                c.require(left.keys()==right.keys() and all(torch.equal(left[n],right[n]) for n in left),
                          '5/30-class task heads leave exact Stage A encoder initialization unchanged')
                c.put(c.OUT/'engineering'/level/'initialization-equality.json',dict(passed=True,
                    exact_all_encoder_tensors=True,tensors=len(left),head_classes=[5,30],seed=20261112))
                del m5,m30
            del reader,result;gc.collect();torch.cuda.empty_cache()
        check_sources(p0,clock)
        # All eight possible A assets, both tasks' twelve inner B and two final B.
        a=max(v['A_max_step_seconds'] for v in timing.values())
        b=max(v['max_step_seconds'] for v in timing.values())
        forecast=clock.activity()+1.5*(800*a+3000*b)+900
        c.require(forecast<clock.hard,'fixed full-scope forecast fits six-hour bound')
        ref=c.put(c.OUT/'engineering/complete.json',dict(passed=True,chosen_execution='two_pass',
            timing_by_layer=timing,engineering=results,runtime=runtime,
            full_forecast_seconds=forecast,maximum_physical_A_updates=800,maximum_B_updates=3000,
            source_locked=p0['files']['sources'],training_pre_allowed=True,test_pre_reads=0,
            heldout_reads=0,production_initializations=0,activity_seconds=clock.activity()))
        clock.progress('Q2-engineering-passed',engineering=ref,full_forecast_seconds=forecast)
        print(ref,flush=True)
    except BaseException as error:
        import traceback
        clock.closing=True
        c.put(c.OUT/'stops'/('engineering-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
            dict(reason=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),
                 old_results_preserved=True,production_started=False))
        raise
    finally:
        clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
