"""MFP1 metadata-only stratified P2 closeout forecast.

This pure function accepts already authenticated registry/timing dictionaries.
It opens no files, imports no numerical runtime, loads no tensors, and grants no
execution authority.  The original frozen P2 forecast is never overwritten.
"""
from __future__ import annotations

import math

VERSION = 'MFP1-P2-stratified-metadata-closeout-forecast-v1'
ARMS = ('S', 'P0', 'PW', 'GW')
KAPPAS = (1, 10, 100)
SEEDS = (2026110101, 2026110102, 2026110103)
ROLES = ('shadowsocks', 'trojan', 'vless', 'vmess')
FULL_PER_STRATUM = 30
OTHER_SECONDS = 1200.
UNCERTAINTY_MULTIPLIER = 1.2


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 metadata forecast: ' + message)


def _positive(value, name, *, zero=False):
    result = float(value)
    require(math.isfinite(result) and (result >= 0 if zero else result > 0),
            'finite '+('nonnegative ' if zero else 'positive ')+name)
    return result


def _describe(values):
    require(bool(values), 'nonempty observed stratum family')
    ordered = sorted(values)
    n = len(ordered)
    median = ordered[n//2] if n % 2 else (ordered[n//2-1]+ordered[n//2])/2
    return dict(count=n, sum_seconds=sum(values), mean_seconds=sum(values)/n,
                minimum_seconds=min(values), maximum_seconds=max(values), median_seconds=median)


def build(entries, timings, activity_seconds):
    """Return corrected 144-stratum forecast, including CSV-ready ``rows``.

    ``entries`` is the sealed 72-candidate registry; ``timings`` contains the
    four sealed scope timing records.  Source/query identities below are only
    metadata.  Optimizer durations were observed under concurrent execution;
    their overlap ratio is therefore an empirical throughput conversion, not
    an assertion that these are independently measured serial runtimes.
    """
    activity = _positive(activity_seconds, 'charged cumulative activity', zero=True)
    require(isinstance(entries, list) and len(entries) == 72,
            'exact independently verified72 pilot candidate metadata entries')
    require(isinstance(timings, list) and len(timings) == 4,
            'exact four completed pilot scope timing records')
    scope_timings = {}
    for timing in timings:
        sid = timing['scope_id']
        require(sid not in scope_timings, 'unique timing scope identity')
        role = timing['excluded_deployment']
        require(role in ROLES, 'registered role_target/excluded_deployment')
        seeds = tuple(sorted(int(s) for s in timing['seeds']))
        require(seeds == (SEEDS if role == 'shadowsocks' else SEEDS[:1]),
                'fixed first-SS-three-seed/other-one-seed pilot coverage')
        scope_timings[sid] = dict(timing, role_target=role,
            fit_wall_seconds=_positive(timing['fit_wall_seconds'], 'observed fit window'),
            prepare_seconds=_positive(timing['prepare_seconds'], 'scope prepare', zero=True),
            basis_seconds=_positive(timing['basis_seconds'], 'scope basis prepare', zero=True),
            checked_seeds=seeds)
    require(set(t['role_target'] for t in scope_timings.values()) == set(ROLES),
            'all four distinct pilot role groups')
    observed = {}
    family_costs = {(arm, kappa): [] for arm in ARMS for kappa in KAPPAS}
    scope_costs = {sid: [] for sid in scope_timings}
    new_fits = 0
    for entry in entries:
        require(entry.get('accepted') is True and entry.get('level') == 'source',
                'only accepted source candidate metadata')
        sid = entry['scope_id']
        require(sid in scope_timings, 'candidate belongs to completed scope')
        arm, kappa, seed = entry['arm'], int(entry['kappa']), int(entry['seed'])
        require(arm in ARMS and kappa in KAPPAS and seed in scope_timings[sid]['checked_seeds'],
                'registered arm/kappa/seed and observed scope coverage')
        role = scope_timings[sid]['role_target']
        key = (arm, kappa, role, seed)
        require(key not in observed, 'at most one pilot observation per full stratum')
        seconds = _positive(entry['optimizer_seconds'], 'observed candidate optimizer duration')
        observed[key] = dict(scope_id=sid, seconds=seconds,
                             new_fit=bool(entry.get('new_fit', False)))
        family_costs[(arm, kappa)].append(seconds)
        scope_costs[sid].append(seconds)
        new_fits += int(bool(entry.get('new_fit', False)))
    require(len(observed) == 72 and all(len(v) == 6 for v in family_costs.values()),
            'each arm/kappa has six pilot observations across fixed coverage')
    for sid, t in scope_timings.items():
        require(len(scope_costs[sid]) == 12*len(t['checked_seeds']) == int(t['endpoints']),
                'scope timing and accepted registry counts agree')
    families = {f'{arm}/k{kappa}': _describe(costs)
                for (arm, kappa), costs in family_costs.items()}
    scope_rows = []
    for sid, timing in scope_timings.items():
        total_optimizer = sum(scope_costs[sid])
        raw = total_optimizer/timing['fit_wall_seconds']
        scope_rows.append(dict(scope_id=sid, role_target=timing['role_target'],
            query_deployment=timing.get('query_deployment'),
            observed_candidates=len(scope_costs[sid]),
            sum_optimizer_seconds=total_optimizer,
            fit_wall_seconds=timing['fit_wall_seconds'], raw_overlap_ratio=raw,
            capped_overlap_ratio=min(4., raw),
            scope_prepare_seconds=timing['prepare_seconds'],
            basis_prepare_seconds=timing['basis_seconds'],
            observed_basis_count=len(timing['checked_seeds']),
            seconds_per_observed_basis=timing['basis_seconds']/len(timing['checked_seeds'])))
    total_optimizer = sum(r['sum_optimizer_seconds'] for r in scope_rows)
    total_window = sum(r['fit_wall_seconds'] for r in scope_rows)
    raw_pooled = total_optimizer/total_window
    pooled_overlap = min(4., raw_pooled)
    min_scope_overlap = min(r['capped_overlap_ratio'] for r in scope_rows)
    require(pooled_overlap > 0 and min_scope_overlap > 0, 'usable observed overlap factors')
    rows = []
    for arm in ARMS:
        for kappa in KAPPAS:
            stats = families[f'{arm}/k{kappa}']
            for role in ROLES:
                for seed in SEEDS:
                    item = observed.get((arm, kappa, role, seed))
                    n = int(item is not None)
                    remaining = FULL_PER_STRATUM-n
                    rows.append(dict(arm=arm, kappa=kappa, role_target=role, seed=seed,
                        full_candidate_count=FULL_PER_STRATUM, pilot_accepted_count=n,
                        remaining_candidate_count=remaining,
                        observed_scope_id=None if item is None else item['scope_id'],
                        observed_optimizer_seconds=None if item is None else item['seconds'],
                        cost_estimation_pool='same-arm-same-kappa six pilot observations',
                        estimated_typical_optimizer_seconds=stats['mean_seconds'],
                        estimated_conservative_optimizer_seconds=stats['maximum_seconds'],
                        remaining_typical_optimizer_seconds=remaining*stats['mean_seconds'],
                        remaining_conservative_optimizer_seconds=remaining*stats['maximum_seconds']))
    require(len(rows) == 144 and sum(r['full_candidate_count'] for r in rows) == 4320
            and sum(r['pilot_accepted_count'] for r in rows) == 72
            and sum(r['remaining_candidate_count'] for r in rows) == 4248,
            '144 strata reconcile4320 full,72 accepted,4248 remaining candidates')
    remaining_loads = 116+3
    remaining_basis = 120*3-sum(len(t['checked_seeds']) for t in scope_timings.values())
    require(remaining_basis == 354, '360 full basis states minus six completed')
    prepare_values = [r['scope_prepare_seconds'] for r in scope_rows]
    basis_values = [r['seconds_per_observed_basis'] for r in scope_rows]
    typical_prepare = remaining_loads*sum(prepare_values)/len(prepare_values)
    conservative_prepare = remaining_loads*max(prepare_values)
    typical_basis = remaining_basis*sum(basis_values)/len(basis_values)
    conservative_basis = remaining_basis*max(basis_values)
    typical_optimizer = sum(r['remaining_typical_optimizer_seconds'] for r in rows)
    conservative_optimizer = sum(r['remaining_conservative_optimizer_seconds'] for r in rows)
    def projection(optimizer, overlap, prepare, basis, allowance):
        fit_seconds = optimizer/overlap
        raw_remaining = fit_seconds+prepare+basis+OTHER_SECONDS
        remaining_seconds = raw_remaining*allowance
        return dict(remaining_fit_seconds=fit_seconds, remaining_scope_prepare_seconds=prepare,
                    remaining_basis_prepare_seconds=basis,
                    explicit_nonfit_allowance_seconds=OTHER_SECONDS,
                    raw_remaining_seconds=raw_remaining, uncertainty_multiplier=allowance,
                    remaining_seconds=remaining_seconds,
                    cumulative_activity_seconds=activity+remaining_seconds)
    typical = projection(typical_optimizer, pooled_overlap, typical_prepare, typical_basis, 1.)
    conservative = projection(conservative_optimizer, pooled_overlap,
                              conservative_prepare, conservative_basis, UNCERTAINTY_MULTIPLIER)
    stress = projection(conservative_optimizer, min_scope_overlap,
                        conservative_prepare, conservative_basis, UNCERTAINTY_MULTIPLIER)
    suggested_hard = int(math.ceil(stress['cumulative_activity_seconds']/.8/1800)*1800)
    return dict(passed=True, version=VERSION, metadata_only=True,
        rows=rows, family_optimizer_costs=families, observed_scope_overlap=scope_rows,
        pilot_unique_accepted_candidates=72, pilot_session_new_fit_flags=new_fits,
        pilot_reused_candidate_flags=72-new_fits, full_unique_candidate_count=4320,
        remaining_unique_candidate_count=4248,
        completed_scope_count=4, full_new_scopes_remaining=116,
        partially_completed_scopes_requiring_reload=3,
        remaining_scope_loads=remaining_loads, completed_basis_states=6,
        remaining_basis_states=remaining_basis,
        total_observed_optimizer_seconds=total_optimizer,
        total_observed_fit_window_seconds=total_window,
        observed_pooled_overlap_raw=raw_pooled, observed_pooled_overlap_capped=pooled_overlap,
        observed_min_scope_overlap=min_scope_overlap, overlap_cap=4.,
        remaining_typical_optimizer_work_seconds=typical_optimizer,
        remaining_conservative_optimizer_work_seconds=conservative_optimizer,
        typical=typical, conservative=conservative, min_scope_overlap_stress=stress,
        charged_activity_seconds=activity, confirmation_wait_counts_as_activity=False,
        suggested_cumulative_hard_seconds=suggested_hard,
        suggested_conservative_forecast_gate_seconds=.8*suggested_hard,
        hard_budget_rounding='min-scope-overlap cumulative stress /0.8, round up to half hour',
        nonfit_allowance_scope='future scheduler, readback, prediction, policy selection, scoring, statistics and reporting',
        preparation_accounting='119 scope loads;354 basis states; original72 candidates are compatibility-reused',
        limitations=[
            'Only f0/G0/i1 is measured; other folds/masks may have unobserved solver tails.',
            'Seeds2/3 were measured only for the shadowsocks role group.',
            'Same-arm/kappa pooled maxima are empirical conservative inputs, not worst-case mathematical bounds.',
            'Overlap estimates apply to observed four-stream execution; serial was not assumed to have unit cost.',
            'Full-source implementation and compatibility audit remain to be completed inside any authorized budget.',
        ],
        full_source_authorized=False, actual_H_authorized=False,
        tensor_reads=0, query_reads=0, H_reads=0, new_training=0,
        original_P2_forecast_overwritten=False)
