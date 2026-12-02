"""Single registered NR2 candidate; stop immediately on any original gate."""
import json,traceback
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,POLICY,Clock,bind,read_ref,stop


def main():
    bind();clock=Clock();stage='P0'
    try:
        from .p0 import initialize,assert_sources
        p0ref=initialize(clock);p0=read_ref(p0ref)
        book=read_ref(p0['files']['inventory']);roles=read_ref(p0['files']['roles'])
        torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        from .pooling import synthetic_acceptance
        from . import engineering as e
        marker=OUT/'control/numerical-started.json'
        c.require(not c.fs(marker).exists(),'one candidate run, no automatic restart')
        c.put(marker,dict(contract=p0['files']['contract'],maximum_optimizer_updates=25,activity_seconds=clock.activity()))
        stage='R1-pooling';clock.progress(stage)
        pooling=synthetic_acceptance(clock,OUT/'R1-pooling');c.require(read_ref(pooling)['passed'],'local pooling/adjoint gate')
        stage='R2-synthetic-fusion';clock.progress(stage)
        synthetic=e.synthetic_acceptance(clock,OUT/'R2-synthetic')
        real={}
        for repeat in (1,2,3):
            stage=f'R3-real-{repeat}';clock.progress(stage)
            real[str(repeat)]=e.real_equivalence(clock,book,roles['roles']['2'],OUT/f'R3-real/repeat-{repeat:02d}')
            c.require(read_ref(real[str(repeat)])['passed'],'complete original real A/B gates')
        stage='R4-timing';clock.progress(stage)
        timing=e.time_assets(clock,book,roles['roles']['2'],OUT/'R4-timing')
        assert_sources(p0['files']['source_manifest'],clock.guard)
        rows=read_ref(timing)['buckets'];ar=next(r for r in rows if r['phase']=='A');br=[r for r in rows if r['phase']=='B']
        rateA=max(ar['warm_seconds']);rateB=max(v for r in br for v in r['warm_seconds'])
        forecast=c.put(OUT/'budget.json',dict(passed=True,A_step_seconds=rateA,B_step_seconds=rateB,
            remaining_A_updates=300,remaining_B_updates=1200,
            conservative_remaining_seconds=1.35*(300*rateA+1200*rateB)+900,
            conservative_cumulative_seconds=clock.activity()+1.35*(300*rateA+1200*rateB)+900,
            production_budget_approved=False))
        clock.event('NR2_engineering_completed',production_started=False,disposable_A_updates=11,disposable_B_updates=14)
        clock.seal_events()
        result=c.put(OUT/'complete.json',dict(passed=True,status='engineering_complete_awaiting_full_budget',p0=p0ref,
            pooling=pooling,synthetic=synthetic,real=real,timing=timing,budget=forecast,runtime=runtime,
            physical_disposable_A_updates=11,physical_disposable_B_updates=14,production_started=False,
            activity_seconds=clock.activity(),hard_seconds=6300,validation_reads=0,outer_test_reads=0))
        print(json.dumps(dict(event='NR2_complete',artifact=result)),flush=True)
    except BaseException as error:
        result=stop(clock,error,stage)
        print(json.dumps(dict(event='NR2_stopped',stage=stage,error=str(error),artifact=result)),flush=True)
        traceback.print_exc();raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
