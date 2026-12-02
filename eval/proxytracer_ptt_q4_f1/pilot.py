"""P0/P1 consumer: bounded engineering only; no validation or production."""
import gc
import json
import traceback
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,activate,read_ref,stop


def authenticate_stat_scales(clock,book,roles):
    """Compare current train-post reductions to authenticated historical LR coordinates."""
    import torch
    from .reader import Q4F1Reader
    result={}
    for inner in (2,3,4):
        clock.guard();role=roles['roles'][str(inner)]
        reader=Q4F1Reader(book,'S1-DOM-vless-1',inner,'Full-SUP',clock)
        scale=reader.fit_stat_scale()
        c.require(scale['train_post_ids']==sorted(role['expected_train_ids']),'exact source-only stat scale population')
        endpoint=read_ref(role['linear_reference']);reference=endpoint['model']
        c.require(c.file_hash(ROOT/reference['path'],clock.guard)==reference['sha256'],'old LR binary identity')
        payload=torch.load(c.fs(ROOT/reference['path']),map_location='cpu',weights_only=True)
        mu=torch.as_tensor(scale['mu'],dtype=torch.float64)
        std=torch.as_tensor(scale['scale'],dtype=torch.float64)
        old_mu=payload['mu'].detach().cpu();old_std=payload['scale'].detach().cpu()
        c.require(mu.shape==std.shape==old_mu.shape==old_std.shape==(178,), 'same STAT178 coordinate shapes')
        exact=torch.equal(mu,old_mu) and torch.equal(std,old_std)
        # Metadata compatibility alone does not certify arbitrary numeric coordinates.
        c.require(exact,'original LR and fusion must share exact authenticated train-post scaler')
        scale_ref=c.put(OUT/'coordinates'/f'inner{inner}-STAT178.json',scale)
        result[str(inner)]=dict(passed=True,scale=scale_ref,linear_reference=role['linear_reference'],
            linear_model=reference,mu_max_abs=float((mu-old_mu).abs().max()),
            scale_max_abs=float((std-old_std).abs().max()),bitwise_equal=exact,
            model_inference_performed=False,training_pre_reads=0,heldout_reads=0)
        del payload,reader;gc.collect();torch.cuda.empty_cache()
    return c.put(OUT/'coordinates/complete.json',dict(passed=True,roles=result,
        selection='historical fixed lambda=0.01; no new search',new_LR_fits=0,
        old_predictions_not_rescored=True,outer_test_reads=0))


def budget(engineering,clock):
    rows=engineering['buckets']
    ar=[r for r in rows if r['phase']=='A'];br=[r for r in rows if r['phase']=='B']
    c.require(len(ar)==1 and len(br)==2,'three fixed empirical timing buckets')
    a_max=max(ar[0]['warm_seconds']);b_max=max(max(r['warm_seconds']) for r in br)
    a_mean=sum(ar[0]['warm_seconds'])/2
    b_mean=sum(sum(r['warm_seconds']) for r in br)/4
    setup=max(0.,max(float(r['endpoint_total_seconds'])-float(r['train_seconds']) for r in rows))
    expected_setup=9*setup
    work=300*a_max+1200*b_max
    # Include reference audit, source/endpoint preparation, trajectory eval,
    # six predictions, scoring, I/O/report and the five-minute closeout reserve.
    miscellaneous=max(900.,1.5*expected_setup+600.)
    return dict(passed=True,method='measured fixed buckets; no performance extrapolation',
        production_A_assets=3,production_B_models=6,remaining_A_updates=300,remaining_B_updates=1200,
        A_warm_max_seconds=a_max,B_warm_max_seconds=b_max,A_warm_mean_seconds=a_mean,B_warm_mean_seconds=b_mean,
        measured_max_endpoint_setup_seconds=setup,expected_nine_endpoint_setup_seconds=expected_setup,
        conservative_miscellaneous_seconds=miscellaneous,conservative_training_proxy_seconds=work,
        empirical_remaining_seconds=300*a_mean+1200*b_mean+expected_setup+600.,
        conservative_remaining_seconds=1.35*work+miscellaneous,
        empirical_cumulative_seconds=clock.activity()+300*a_mean+1200*b_mean+expected_setup+600.,
        conservative_cumulative_seconds=clock.activity()+1.35*work+miscellaneous,
        proposal_hard_seconds=18000,proposal_forecast_seconds=14400,
        production_budget_approved=False,includes_prior_current_pilot_activity=True)


def main():
    clock=activate();stage='startup'
    try:
        clock.guard();torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        from .freeze import source_manifest,assert_sources
        from .engineering import run
        from .scheduler import synthetic_replay
        p0=c.read(OUT/'p0/complete.json');book=read_ref(p0['files']['inventory']);roles=read_ref(p0['files']['roles'])
        source,source_ref=source_manifest(OUT/'p1-source',clock.guard)
        stage='synthetic-scheduler'
        replay=synthetic_replay();replay_ref=c.put(OUT/'engineering/scheduler-synthetic.json',replay)
        c.require(c.read(ROOT/replay_ref['path'],replay_ref['sha256'])==replay,'synthetic closeout readback')
        stage='train-post-coordinate-certification'
        coordinates=authenticate_stat_scales(clock,book,roles)
        stage='new-combination-engineering'
        print(json.dumps(dict(event='engineering_start',activity_seconds=clock.activity())),flush=True)
        engineering_ref=run(clock,book,roles,OUT/'engineering/run-01')
        engineering=read_ref(engineering_ref)
        stage='pilot-closeout'
        assert_sources(source,clock.guard);forecast=budget(engineering,clock)
        forecast_ref=c.put(OUT/'engineering/budget.json',forecast)
        clock.event('q4_f1_pilot_ready_for_budget_confirmation',engineering=engineering_ref,
            coordinates=coordinates,production_started=False,validation_reads=0,outer_test_reads=0)
        clock.seal_events()
        complete=c.put(OUT/'pilot-complete.json',dict(passed=True,status='pilot_complete_awaiting_full_budget',
            p0=c.desc(OUT/'p0/complete.json'),engineering=engineering_ref,coordinates=coordinates,
            scheduler_synthetic=replay_ref,source_manifest=source_ref,budget=forecast_ref,runtime=runtime,
            activity_seconds=clock.activity(),hard_seconds=3600,reserve_seconds=300,
            source_checked_after_engineering=True,all_short_assets_nonproduction=True,
            production_started=False,production_budget_approved=False,validation_reads=0,
            validation_pre_reads=0,outer_test_reads=0,old_results_preserved=True))
        print(json.dumps(dict(event='pilot_complete',artifact=complete,forecast=forecast)),flush=True)
    except BaseException as error:
        failure=stop(clock,error,stage)
        print(json.dumps(dict(event='pilot_stopped',stage=stage,error=str(error),artifact=failure)),flush=True)
        traceback.print_exc();raise
    finally:
        clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
