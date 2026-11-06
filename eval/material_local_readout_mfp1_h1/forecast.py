"""H1 P2 cost accounting from accepted training metadata; no H/score reader."""
from __future__ import annotations
import math
from collections import Counter
import common as c

ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
ROW_RATIO=2944/1488
UNCERTAINTY=1.2
NONFIT_SECONDS=1800.


def _number(value):
    return float(value) if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) else None


def _source_costs(cfg):
    """Only elapsed optimizer fields from a certified source model registry."""
    d=cfg['source_model_registry']
    c.require(cfg['fixed'].get(d['path'])==d['sha256'],'source timing registry already authenticated by P0')
    value=c.auth_json(c.ROOT/d['path'],d['sha256'],'source optimizer timings only; no query predictions or scores')
    entries=value['endpoints'];c.require(len(entries)==4320,'complete source LOCAL timing registry')
    costs={};counts=Counter()
    for e in entries:
        c.require(e['arm'] in ARMS and e['kappa'] in (1,10,100) and e.get('accepted') is True,
                  'fixed source risk/kappa training endpoint')
        seconds=_number(e.get('optimizer_seconds'))
        c.require(seconds is not None and seconds>=0,'recorded finite source optimization time')
        family=e['arm']+'/k'+str(e['kappa']);costs[family]=max(costs.get(family,0.),seconds);counts[family]+=1
    c.require(len(costs)==12 and all(n==360 for n in counts.values()),'twelve complete360-source-timing families')
    c.event(operation='H1_source_optimizer_timing_metadata',path=d['path'],numerical=False,
            consumed_fields=['arm','kappa','accepted','optimizer_seconds'],query_score_fields_consumed=[],
            model_parameters_loaded=False,H_reads=0)
    return costs,dict(path=d['path'],sha256=d['sha256'],models=4320,query_scores_read=False)


def _expected(cfg):
    local=set();new_off=set();reuse_off=set()
    for s in cfg['scopes']:
        group=str(s['outer'])+'/'+s['target'];sid=s['id']
        for arm in ARMS:
            k=int(cfg['local_choices'][group][arm])
            if k:local.update((sid,arm,seed,k) for seed in SEEDS)
            (new_off if cfg['model_candidates'][sid][arm] is None else reuse_off).add((sid,arm))
    c.require(len(local)==441 and len(new_off)==51 and len(reuse_off)==189,
              'frozen441LOCAL/51newGW-OFF/189reuse-OFF matrix')
    return local,new_off,reuse_off


def _steps(entries):
    rows=[]
    for e in entries:
        name=e['metadata_path'];c.require(name.startswith(c.rel(c.OUT)+'/pilot/scopes/') and name.endswith('.json'),
                                       'only accepted own pilot optimizer metadata')
        md=c.auth_json(c.ROOT/name,e['metadata_sha256'],'accepted pilot optimization-step accounting')
        c.require(md['sha256']==e['sha256'] and md['scope_id']==e['scope_id'] and md['risk_audit']['accepted'],
                  'pilot optimizer metadata binds accepted endpoint')
        o=md['optimizer']
        rows.append(dict(scope_id=e['scope_id'],arm=e['arm'],seed=e['seed'],kappa=e['kappa'],
            new_fit=e.get('new_fit') is True,reused=e.get('reused') is True,
            optimizer_seconds=float(e.get('optimizer_seconds',0)),
            actual_current_optimizer_seconds=float(e.get('optimizer_seconds',0)) if e.get('new_fit') else 0.,
            LBFGS_updates=o.get('lbfgs_updates'),Newton_updates=o.get('newton_updates'),
            function_evaluations=o.get('function_evaluations'),max_gradient=e['risk_audit']['max_gradient']))
    return rows


def build(cfg,local_entries,off_entries,timings,replay,activity_seconds):
    """Return an estimate, not authorization or a business-performance gate."""
    c.guard();local_entries=list(local_entries);off_entries=list(off_entries);timings=list(timings)
    c.require(all(e.get('accepted') and e.get('risk_audit',{}).get('accepted') for e in local_entries+off_entries),
              'forecast consumes accepted metadata only')
    expected,new_off,reuse_off=_expected(cfg)
    completed={(e['scope_id'],e['arm'],int(e['seed']),int(e['kappa'])) for e in local_entries}
    scientific_done=expected&completed;engineering_only=completed-expected
    off_done={(e['scope_id'],e['arm']) for e in off_entries}
    source_max,source_desc=_source_costs(cfg)
    observed={};arm_max={};current_new=[]
    for e in local_entries:
        if e.get('new_fit'):
            t=float(e['optimizer_seconds']);f=e['arm']+'/k'+str(e['kappa'])
            observed[f]=max(observed.get(f,0.),t);arm_max[e['arm']]=max(arm_max.get(e['arm'],0.),t);current_new.append(e)
    remaining=expected-completed;family_remaining=Counter(arm+'/k'+str(k) for _,arm,_,k in remaining)
    families=[];serial_work=0.
    for arm in ARMS:
        for k in (1,10,100):
            f=arm+'/k'+str(k);scaled=source_max[f]*ROW_RATIO
            outer_same=observed.get(f);outer_arm=arm_max.get(arm,0.)
            seconds=max(scaled,outer_arm,outer_same or 0.)
            serial_work+=family_remaining[f]*seconds
            families.append(dict(family=f,remaining_heads=family_remaining[f],source_max_seconds=source_max[f],
                source_row_ratio=ROW_RATIO,source_row_scaled_max_seconds=scaled,
                measured_outer_same_family_max_seconds=outer_same,measured_outer_same_arm_max_seconds=outer_arm,
                forecasting_seconds_per_head=seconds,
                same_family_measured=outer_same is not None,
                coverage='measured-family plus conservative references' if outer_same is not None else 'unmeasured outer family; source/arm reference only'))
    fit_windows=sum(float(t.get('fit_wall_seconds',0)) for t in timings)
    optimizer_sum=sum(float(e['optimizer_seconds']) for e in current_new)
    empirical=optimizer_sum/fit_windows if fit_windows>0 and optimizer_sum>0 else None
    overlap=max(1.,min(4.,empirical)) if empirical is not None else 1.
    remaining_new_off=new_off-off_done;remaining_reuse_off=reuse_off-off_done
    gw_samples=[float(e['optimizer_seconds']) for e in off_entries if e.get('new_fit') and e['arm']=='GW']
    # A hard GW LR is no larger than the corresponding local design, but this
    # reference remains descriptive. Never claim missing OFF tasks were timed.
    gw_cost=max(gw_samples+[source_max['GW/k100']*ROW_RATIO,source_max['GW/k10']*ROW_RATIO,
                            source_max['GW/k1']*ROW_RATIO])
    off_work=len(remaining_new_off)*gw_cost
    prepare_max=max((float(t.get('prepare_seconds',0)) for t in timings),default=0.)
    done_scopes={t['scope_id'] for t in timings};remaining_scope_count=60-len(done_scopes)
    basis_done={(e['scope_id'],int(e['seed'])) for e in local_entries if e.get('basis_descriptor')}
    expected_bases={(sid,seed) for sid,_,seed,_ in expected};needed_bases=expected_bases-basis_done
    basis_total=sum(float(t.get('basis_seconds',0)) for t in timings)
    basis_per=basis_total/len(basis_done) if basis_done else 0.
    pure_off_scopes=[t for t in timings if not any(e.get('new_fit') and e['scope_id']==t['scope_id'] for e in off_entries)]
    if pure_off_scopes:
        admin=sum(float(t.get('off_seconds',0)) for t in pure_off_scopes)/(4*len(pure_off_scopes))
        admin_policy='measured reuse-only scope OFF windows / four references'
    else:
        off_wall=sum(float(t.get('off_seconds',0)) for t in timings)
        admin=max(0.,off_wall-sum(gw_samples))/max(1,len(off_entries))
        admin_policy='mixed OFF windows less actual new-GW optimizer time; bounded below at zero'
    prepare_work=remaining_scope_count*prepare_max
    basis_work=len(needed_bases)*basis_per
    off_admin=(len(remaining_reuse_off)+len(remaining_new_off))*admin
    fixed_work=prepare_work+basis_work+off_admin+NONFIT_SECONDS
    def estimate(rate):
        # New hard-LR baselines are fitted sequentially in the current policy.
        remain=UNCERTAINTY*(serial_work/rate+off_work+fixed_work)
        return dict(overlap=rate,remaining_seconds=remain,cumulative_seconds=float(activity_seconds)+remain)
    primary=estimate(overlap);sensitivity2=estimate(2.);sensitivity4=estimate(4.)
    pressure=estimate(min(overlap,2.))
    suggested=math.ceil(primary['cumulative_seconds']/.8/1800)*1800
    step_rows=_steps(local_entries+off_entries)
    return dict(passed=True,scope='H1-engineering-budget-only',full_round_authorized=False,
        no_H_payload_read=True,no_new_model_fit=True,activity_seconds=float(activity_seconds),
        source_timing_authority=source_desc,source_reference_is_not_measured_outer_timing=True,
        row_ratio_reference_is_not_a_proven_complexity_bound=True,
        selected_LOCAL_total=441,selected_LOCAL_done=len(scientific_done),selected_LOCAL_remaining=len(remaining),
        extra_pilot_LOCAL_definitions_not_selected=len(engineering_only),
        new_GW_OFF_total=51,new_GW_OFF_remaining=len(remaining_new_off),
        existing_OFF_total=189,existing_OFF_remaining=len(remaining_reuse_off),
        maximum_new_full_fits=492,remaining_max_new_fits=len(remaining)+len(remaining_new_off),
        logical_model_endpoints=1440,logical_predictions=34560,
        families=families,remaining_local_serial_optimizer_seconds=serial_work,
        remaining_new_GW_OFF_serial_seconds=off_work,new_GW_OFF_cost_reference_seconds=gw_cost,
        measured_GW_OFF_fit_seconds=gw_samples,observed_local_fit_window_seconds=fit_windows,
        observed_local_optimizer_seconds=optimizer_sum,observed_pooled_overlap=empirical,
        primary_overlap=overlap,pilot_parallel_active_count_is_sparse=True,
        fourfold_speedup_not_assumed=True,remaining_prepare_seconds=prepare_work,
        remaining_basis_count=len(needed_bases),basis_count_total=len(expected_bases),
        remaining_basis_seconds=basis_work,OFF_administration_seconds_per_endpoint=admin,
        OFF_administration_estimation_policy=admin_policy,remaining_OFF_audit_and_seal_seconds=off_admin,
        nonfit_H_io_bootstrap_diagnostics_verification_report_allowance_seconds=NONFIT_SECONDS,
        uncertainty_multiplier=UNCERTAINTY,primary=primary,pressure=pressure,
        fixed_two_stream_overlap_sensitivity=sensitivity2,fixed_four_stream_overlap_sensitivity=sensitivity4,
        conservative_remaining_seconds=primary['remaining_seconds'],
        conservative_cumulative_seconds=primary['cumulative_seconds'],
        suggested_cumulative_hard_seconds=suggested,suggested_forecast_gate_seconds=.8*suggested,
        suggested_budget_is_not_authorization=True,previous_MFP1_15h_budget_not_inherited=True,
        warning_only_would_require_new_user_confirmation=True,waiting_for_confirmation_counted=False,
        optimizer_step_rows=step_rows,replay=replay,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
