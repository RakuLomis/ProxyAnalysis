"""Real legal-train visit-head acceptance and finite four-bucket timing."""
from pathlib import Path
from datetime import datetime
import gc
from .runtime import activate
from eval.proxytracer_ptt_full import common as c


def main():
    clock=activate()
    try:
        clock.guard_engineering();torch,runtime=c.numeric_runtime()
        from .reader import VisitReader
        from .fit import expected_context,fit_pipeline,verify_endpoint,resolve_q2_asset
        from .run import check_sources,read_ref
        from .model import build_visit_model
        from .test_visit_training import compare_step
        from eval.proxytracer_ptt_full import field_codec,graphs
        from eval.proxytracer_ptt_full.pipeline import RECIPES
        from eval.proxytracer_ptt_full.schedules import stage_b_schedule
        from eval.proxytracer_stage1.splits import weights
        p0=c.read(c.OUT/'p0/complete.json');check_sources(p0,clock);book=read_ref(p0['files']['inventory'],clock.guard)
        # Actual B30, exact original microbatch and class masses; no trained endpoint used.
        reader=VisitReader(book,'S1-DOM-vless-1',2,'Full-SUP',clock);codec=reader.prepare_raw(False)
        cfg,vocab=field_codec.write_model_files(codec,c.OUT/'engineering/real-equivalence/config')
        batch=stage_b_schedule(reader.train,20261112+410000,1)[0]
        view,ci,cv=reader.batch(batch['indices'],'post',codec)
        labels,mass=weights(reader.train,reader.scope['classes'],reader.scope['label'])
        idx=torch.tensor(batch['indices'],device='cuda:0');y=torch.tensor(labels,device='cuda:0')[idx]
        mass=torch.tensor(mass,device='cuda:0',dtype=torch.float32)[idx]*batch['mass_multiplier']
        with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
            torch.manual_seed(2026111407)
            model=build_visit_model(cfg,vocab,graphs.build_graphs(),5)
            torch.cuda.reset_peak_memory_stats()
            equivalent=compare_step(model,view,ci,cv,y,mass,microbatch=2048)
            equivalent['peak_allocated_bytes']=torch.cuda.max_memory_allocated()
        eq_ref=c.put(c.OUT/'engineering/real-equivalence/complete.json',dict(equivalent,
            real_train_visits=30,atol=1e-4,rtol=1e-4,pre_numeric_reads=0,production_initialization=False))
        del model,reader;gc.collect();torch.cuda.empty_cache()
        timing={};receipts=[]
        recipe=RECIPES[1]
        for level,inner in [('inner',2),('final',None)]:
            cells=[]
            for method,arm in [('SV','Full-SUP'),('PV','Full-P')]:
                clock.guard_engineering()
                reader=VisitReader(book,'S1-DOM-vless-1',inner,arm,clock)
                asset=resolve_q2_asset(reader,recipe,20261112 if inner else 20261113,clock.guard) if arm=='Full-P' else None
                seed=20261112 if inner else 20261113
                expected=expected_context(reader,recipe,seed,phase_b_epochs=(2,),engineering_override=True,
                    step_limits={'B':3},init_asset=asset,microbatch=2048,execution='two_pass')
                home=c.OUT/'engineering'/level/method
                request=c.put(home/'request.json',dict(expected=expected,locked_before_fit=True))
                result=fit_pipeline(reader,recipe,seed,phase_b_epochs=(2,),engineering_override=True,
                    step_limits={'B':3},init_asset=asset,microbatch=2048,execution='two_pass',home=home/'fit')
                verification=verify_endpoint(result['complete_ref'],expected,purpose='engineering',
                    closeout_ref=result['closeout_ref'],guard=clock.guard)
                complete=read_ref(result['complete_ref'],clock.guard);stage=complete['stages'][0]
                c.require(stage['completed_steps']==3 and stage['last_step']['gradient_norm_before_clip']>0,
                          'three finite real engineering updates with active gradients')
                seconds=stage['last_step']['seconds'];cells.append(seconds)
                receipt=c.put(home/'receipt.json',dict(passed=True,request=request,complete=result['complete_ref'],
                    closeout=result['closeout_ref'],verification=verification,timed_third_step_seconds=seconds))
                receipts.append(receipt)
                del reader,result;gc.collect();torch.cuda.empty_cache()
            timing[level]=dict(max_step_seconds=max(cells),SV_step_seconds=cells[0],PV_step_seconds=cells[1],
                               policy='third fixed update per training program; includes original step synchronization')
        check_sources(p0,clock)
        rate=max(t['max_step_seconds'] for t in timing.values())
        forecast=clock.activity()+1.35*(9000*rate+100*11.)+900
        c.require(forecast<clock.hard,'complete Q3 forecast fits six-hour activity limit')
        ref=c.put(c.OUT/'engineering/complete.json',dict(passed=True,chosen_execution='two_pass',
            timing_by_layer=timing,real_equivalence=eq_ref,engineering=receipts,runtime=runtime,
            full_forecast_seconds=forecast,maximum_new_B_updates=9000,supplement_A_max_step_seconds=11.,
            diagnostic=c.desc(c.OUT/'diagnostic/complete.json'),source_locked=p0['files']['sources'],
            training_pre_numeric_reads=0,heldout_reads=0,production_initializations=0,activity_seconds=clock.activity()))
        clock.progress('Q3-engineering-passed',engineering=ref,full_forecast_seconds=forecast)
        print(ref,flush=True)
    except BaseException as error:
        import traceback
        clock.closing=True
        c.put(c.OUT/'stops'/('engineering-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
            dict(reason=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),
                 production_started=False,old_results_preserved=True))
        raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
