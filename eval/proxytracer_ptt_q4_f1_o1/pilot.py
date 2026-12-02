"""One fixed O1 engineering pilot; stops at full-budget confirmation."""
import gc, json, traceback
from time import perf_counter
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, POLICY, Clock, bind, read_ref, stop


def coordinates(clock, book, role):
    from .reader import O1Reader
    from eval.proxytracer_ptt_bn1.normalization import compute_statistics
    from .fit import validate_scale
    started = perf_counter()
    reader = O1Reader(book,'S1-DOM-vless-1',None,'Full-SUP',clock).set_phase('B')
    codec = reader.prepare_raw(False); scale = reader.fit_stat_scale()
    c.require([r['session_id'] for r in reader.train] == role['expected_train_ids'], 'exact final90 coordinate membership')
    validate_scale(scale,role['expected_train_ids'])
    moments = compute_statistics(reader,codec,clock)
    c.require(moments['passed'] and moments['fit_side'] == 'post' and moments['inner_repeat'] is None
        and moments['scope_id'] == role['scope_id'] and moments['train_post_ids'] == sorted(role['expected_train_ids'])
        and moments['codec_sha256'] == c.digest(codec), 'new ninety-post fixed population')
    files = dict(codec=c.put(OUT/'coordinates/codec.json',codec),
        stat_scale=c.put(OUT/'coordinates/stat-scale.json',scale),
        statistics=c.put(OUT/'coordinates/statistics.json',moments))
    value = dict(passed=True,training_role='outer-final90',inner_repeat=None,train_post_ids=sorted(role['expected_train_ids']),
        files=files,codec_sha256=c.digest(codec),stat_scale_sha256=c.digest(scale),
        numerical_fit_sides=['post'],train_parents=90,raw_capture_reads=0,test_numeric_reads=0,
        pre_coordinate_fit_reads=0,seconds=perf_counter()-started)
    reference = c.put(OUT/'coordinates/complete.json',value)
    clock.event('O1_ninety_post_coordinates_sealed',coordinates=reference,training_parents=90,test_numeric_reads=0)
    del reader; gc.collect()
    return reference


def main():
    bind(); clock=Clock(); stage='P0'
    try:
        c.require(c.read(OUT/'control/resource-contract.json') == POLICY,'approved independent hour')
        from .p0 import initialize
        p0ref=initialize(clock);p0=read_ref(p0ref)
        book=read_ref(p0['files']['inventory']);role=read_ref(p0['files']['role'])
        from .test_fit import synthetic_acceptance
        synthetic=c.put(OUT/'synthetic/fit-interface.json',synthetic_acceptance())
        from .test_program import synthetic_acceptance as program_acceptance
        c.put(OUT/'synthetic/program.json',program_acceptance())
        torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        marker=OUT/'control/numerical-started.json'
        c.require(not c.fs(marker).exists(),'one numerical candidate, no automatic restart')
        c.put(marker,dict(contract=p0['files']['contract'],maximum_disposable_updates=21,
            activity_seconds=clock.activity(),production_started=False))
        stage='ninety-post-coordinates';clock.progress(stage)
        coordinate_ref=coordinates(clock,book,role);coord=read_ref(coordinate_ref)
        role={**role,'statistics':coord['files']['statistics'],'codec':coord['files']['codec'],'stat_scale':coord['files']['stat_scale']}
        from . import engineering as e
        real={}
        for repeat in (1,2,3):
            stage=f'real-equivalence-{repeat}';clock.progress(stage)
            real[str(repeat)]=e.real_equivalence(clock,book,role,OUT/f'engineering/repeat-{repeat:02d}')
            c.require(read_ref(real[str(repeat)])['passed'],'all original retained/replay real gates')
        stage='three-bucket-timing';clock.progress(stage)
        timing=e.time_assets(clock,book,role,OUT/'engineering/timing')
        from .freeze import assert_sources
        assert_sources(read_ref(p0['files']['source_manifest']),clock.guard)
        buckets=read_ref(timing)['buckets']; ar=next(r for r in buckets if r['phase']=='A'); br=[r for r in buckets if r['phase']=='B']
        rateA=max(ar['warm_seconds']);rateB=max(v for r in br for v in r['warm_seconds'])
        remaining=1.35*(100*rateA+600*rateB)+900
        budget=c.put(OUT/'budget.json',dict(passed=True,coordinate_seconds=coord['seconds'],A_step_seconds=rateA,B_step_seconds=rateB,
            production_A_assets=1,production_B_models=2,remaining_A_updates=100,remaining_B_updates=600,
            conservative_remaining_seconds=remaining,conservative_cumulative_seconds=clock.activity()+remaining,
            suggested_hard_seconds=10800,suggested_forecast_seconds=8640,
            formal_budget_approved=False,production_started=False))
        clock.event('O1_P1_engineering_complete',physical_disposable_A_updates=9,physical_disposable_B_updates=12,
            production_started=False,test_numeric_reads=0)
        clock.seal_events()
        complete=c.put(OUT/'pilot-complete.json',dict(passed=True,status='pilot_complete_awaiting_formal_budget',
            p0=p0ref,coordinates=coordinate_ref,synthetic=synthetic,real=real,timing=timing,budget=budget,
            runtime=runtime,physical_disposable_A_updates=9,physical_disposable_B_updates=12,
            production_started=False,test_numeric_reads=0,validation_numeric_reads=0,
            activity_seconds=clock.activity(),hard_seconds=3600))
        print(json.dumps(dict(event='pilot_complete',artifact=complete)),flush=True)
    except BaseException as error:
        failure=stop(clock,error,stage)
        print(json.dumps(dict(event='stopped',stage=stage,error=str(error),artifact=failure)),flush=True)
        traceback.print_exc();raise
    finally:clock.closing=True;clock.seal_events()


if __name__ == '__main__':main()
