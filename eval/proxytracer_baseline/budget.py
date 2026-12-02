"""Metadata-only B1-A forecasts; preserve the original global maximum policy."""

from collections import defaultdict
from datetime import datetime, timezone
import math

from . import common as c


def _finite_positive(value, why):
    c.require(math.isfinite(float(value)) and float(value) > 0, why)
    return float(value)


def estimate(*, charged_activity=None):
    """Return a receipt payload without writing files or running any numeric fit.

    Use during the uninterrupted engineering pilot. Future resumed execution
    should inherit the sealed result rather than charge intervening user waits.
    """
    completed_path = c.HOME/'complete.json'
    completed = c.read(completed_path)
    c.require(completed['passed'] and completed['stage'] == 'P2-complete'
              and completed['neural_candidates'] == completed['linear_candidates'] == 40,
              'finished fixed forty-neural/forty-LR pilot')
    p1 = c.read(completed['P1'], 'original engineering completion')
    supplement_path = c.OUT/'engineering/additional-replay-a01/complete.json'
    supplement = c.read(supplement_path)
    c.require(supplement['passed'] and supplement['synthetic_only']
              and supplement['base_P1'] == completed['P1'] and supplement['source'] == completed['source']
              and supplement['total_qualified_cases'] == 40 and supplement['steps_per_phase'] == 1200
              and supplement['execution'] == 'graph' and supplement['concurrency'] == 1,
              'compatible complete production-shape timing supplement')
    expected_profiles = {(n, d, k, arm) for n in (60, 90, 240, 360)
                         for d in (6, 178) for k in (5, 30)
                         for arm in (c.ARMS if d == 178 else ('Post-SUP',))}
    profiles = supplement['profile']
    c.require(len(profiles) == len(expected_profiles) == 40 and
              {(r['rows'], r['dimensions'], r['classes'], r['arm']) for r in profiles} == expected_profiles
              and all(r['passed'] for r in profiles), 'exact full-shape timing grid')
    profile_cost = defaultdict(list)
    for row in profiles:
        profile_cost[row['rows'], row['dimensions'], row['classes']].append(
            _finite_positive(row.get('graph_seconds', row.get('seconds')), 'positive scalar Graph timing'))
    measured_nn, measured_lr = defaultdict(list), defaultdict(list)
    c.require(len(completed['timings']) == 80, 'all and only fixed eighty pilot timings')
    for row in completed['timings']:
        cost = _finite_positive(row['seconds'], 'positive real pilot timing')/row.get('n', 1)
        if row['kind'] == 'neural':
            measured_nn[row['rows'], row['dimensions'], row['classes']].append(cost)
        else:
            c.require(row['kind'] == 'LR' and row['regularization'] in c.LR_LAMBDAS, 'registered LR timing')
            measured_lr[row['rows'], row['dimensions'], row['classes'], row['regularization']].append(cost)
    expected_nn = {(n, d, k) for n in (60, 240) for d in (6, 178) for k in (5, 30)}
    expected_lr = {(*key, reg) for key in expected_nn for reg in c.LR_LAMBDAS}
    c.require(set(measured_nn) == expected_nn and set(measured_lr) == expected_lr,
              'complete actual shape and regularization timing grid')

    neural_rows, linear_rows = [], []
    for d in (6, 178):
        representation = 'W6-log' if d == 6 else 'STAT178'
        arms = 1 if d == 6 else 4
        for k in (5, 30):
            for mode, inner_n, final_n, roles in (('single', 60, 90, 16), ('pooled', 240, 360, 4)):
                real_time = max(measured_nn[inner_n, d, k])
                inner_count = roles*arms*3*6-arms*2
                final_count = roles*arms*3
                profile_time = max(profile_cost[final_n, d, k])
                for phase, count, n, seconds in (
                        ('inner', inner_count, inner_n, real_time),
                        ('final', final_count, final_n, max(real_time, profile_time))):
                    neural_rows.append(dict(representation=representation, dimensions=d, classes=k,
                        protocol_mode=mode, phase=phase, rows=n, remaining=count, seconds_per_fit=seconds,
                        real_inner_max_seconds=real_time,
                        final_full_shape_profile_max_seconds=profile_time if phase == 'final' else None,
                        uninflated_seconds=count*seconds,
                        cost_policy='actual corresponding inner-bucket maximum' if phase == 'inner' else
                                    'max(actual inner bucket, synthetic corresponding final shape at full2400 updates)'))
                for reg in c.LR_LAMBDAS:
                    seconds = max(measured_lr[inner_n, d, k, reg])
                    count = roles*3-1
                    linear_rows.append(dict(representation=representation, dimensions=d, classes=k,
                        protocol_mode=mode, phase='inner', rows=inner_n, lambda_x=reg, remaining=count,
                        seconds_per_fit=seconds, uninflated_seconds=count*seconds,
                        cost_policy='actual matching rows/dimensions/classes/lambda maximum'))
                largest_lambda_cost = max(max(measured_lr[inner_n, d, k, reg]) for reg in c.LR_LAMBDAS)
                # Final fit has 1.5 times the training rows. This is a timing
                # assumption and is additional to the common 1.5 safety factor.
                row_factor = final_n/inner_n
                c.require(row_factor == 1.5, 'registered final/inner row expansion')
                seconds = largest_lambda_cost*row_factor
                linear_rows.append(dict(representation=representation, dimensions=d, classes=k,
                    protocol_mode=mode, phase='final', rows=final_n, lambda_x=None, remaining=roles,
                    seconds_per_fit=seconds, measured_max_over_lambda=largest_lambda_cost,
                    final_row_expansion_factor=row_factor, uninflated_seconds=roles*seconds,
                    cost_policy='max over five observed lambdas in matching inner rows/d/K, times1.5 row assumption'))
    nn_count = sum(row['remaining'] for row in neural_rows)
    lr_inner_count = sum(row['remaining'] for row in linear_rows if row['phase'] == 'inner')
    lr_final_count = sum(row['remaining'] for row in linear_rows if row['phase'] == 'final')
    c.require(nn_count == 4160 and lr_inner_count == 1160 and lr_final_count == 80,
              'exact registered remaining fit counts')
    nn_base = sum(row['uninflated_seconds'] for row in neural_rows)
    lr_base = sum(row['uninflated_seconds'] for row in linear_rows)
    stratified_remaining = 1.5*(nn_base+lr_base)+3600.
    global_nn = max(max(values) for values in measured_nn.values())
    global_lr = max(max(values) for values in measured_lr.values())
    global_remaining = 1.5*(4160*global_nn+1240*global_lr)+3600.
    c.require(abs(global_remaining-completed['estimated_remaining_seconds']) <= 1e-6,
              'original coarse global-max forecast preserved exactly')
    if charged_activity is None:
        if c._clock is not None:
            current_activity = c._clock.activity()
        else:
            current_activity = (datetime.now(timezone.utc)-datetime.fromisoformat(c.START)).total_seconds()
    else:
        current_activity = float(charged_activity)
    activity = max(current_activity, completed['activity_seconds'], supplement['activity_seconds'])
    c.require(math.isfinite(activity) and 0 <= activity < c.CAP, 'latest finite pilot activity inside original cap')
    return dict(passed=True, metadata_only=True, source_P2=c.desc(completed_path), source_P1=completed['P1'],
        source_timing_supplement=c.desc(supplement_path), source_code=c.desc(__file__),
        activity_seconds=activity, pilot_hard_seconds=c.CAP, pilot_closeout_reserve=c.RESERVE,
        scope='B1-A statistics only; sequence B1-B requires its own future budget',
        remaining_neural_fits=nn_count, remaining_LR_inner_fits=lr_inner_count,
        remaining_LR_final_fits=lr_final_count, remaining_total_fits=nn_count+lr_inner_count+lr_final_count,
        original_P2_forecast=dict(remaining_seconds=completed['estimated_remaining_seconds'],
                                 cumulative_seconds=completed['estimated_cumulative_seconds']),
        global_max_forecast=dict(neural_max_seconds=global_nn, LR_max_seconds=global_lr,
                                 remaining_seconds=global_remaining, cumulative_seconds=activity+global_remaining),
        stratified_empirical_forecast=dict(neural_buckets=neural_rows, LR_buckets=linear_rows,
            uninflated_neural_seconds=nn_base, uninflated_LR_seconds=lr_base, global_safety_factor=1.5,
            IO_inference_statistics_closeout_seconds=3600., remaining_seconds=stratified_remaining,
            cumulative_seconds=activity+stratified_remaining,
            assumptions=['Remaining protocols can differ from the fixed SS/pooled pilot.',
                         'Real inner timing uses the maximum observed within each rows/d/K bucket.',
                         'Final neural timing retains the full2400-update upper schedule, irrespective of eventual selection.',
                         'LR final row increase is estimated by multiplying matching inner maximum by1.5.',
                         'No final-LR timing was newly measured; the row rule is an empirical extrapolation, not a bound.',
                         'A common additional factor1.5 plus3600 seconds is applied after all bucket costs.']),
        estimated_remaining_seconds=global_remaining, estimated_cumulative_seconds=activity+global_remaining,
        forecast_gate_policy='Preserved original global-max estimate; stratified estimate is supplementary planning evidence.',
        recommendation=dict(hard_hours=15., conservative_forecast_hours=12.,
            approval_required=True, changes_existing_limit=False,
            basis='Covers the preserved global-max forecast as well as the stratified empirical estimate; actual completion not guaranteed.'),
        new_training=0, new_inference=0, new_real_numeric_reads=0,
        original_receipts_unchanged=True)


if __name__ == '__main__':
    value = estimate()
    print({key: value[key] for key in ('passed', 'activity_seconds', 'remaining_total_fits',
                                     'estimated_remaining_seconds', 'estimated_cumulative_seconds')})
    print('stratified_empirical', {key: value['stratified_empirical_forecast'][key]
                                 for key in ('remaining_seconds', 'cumulative_seconds')})
