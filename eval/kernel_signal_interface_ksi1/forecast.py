"""Budget suggestion from completed pilot units; never schedule a full run."""
import statistics

def estimate(rows,activity_seconds):
    training=[float(r['metadata']['training']['seconds']) for r in rows]
    loading=[float(r['metadata'].get('load_seconds',0.)) for r in rows]
    query=[float(r['query_seconds']) for r in rows if 'query_seconds' in r]
    reference=[float(r['metadata']['references']['seconds']) for r in rows]
    if len(rows)!=12 or len(query)!=12:
        return dict(passed=False,status='insufficient_complete_pilot_timing',remaining_roles=120-len(rows),
            full_round_authorized=False,no_projection_from_partial_or_failed_units=True)
    mean=lambda v:statistics.mean(v)
    # Ignore any hoped-for overlap: source loading/query are serial, training
    # is conservatively projected serial as well. All84 reference jobs are
    # already complete and are not multiplied by the remaining108 roles.
    remaining=108;raw=remaining*(mean(training)+mean(loading)+mean(query))
    measured_bound=remaining*(max(training)+max(loading)+max(query))
    additional=1.5*max(raw,measured_bound)+300.+120.
    return dict(passed=True,status='budget_suggestion_only',pilot_roles=12,remaining_roles=108,
        activity_seconds=activity_seconds,completed_reference_tasks=84,additional_reference_tasks=0,
        mean_training_response_seconds=mean(training),max_training_response_seconds=max(training),
        mean_material_load_seconds=mean(loading),max_material_load_seconds=max(loading),
        mean_query_seconds=mean(query),max_query_seconds=max(query),
        reference_seconds_observed=sum(reference),reference_work_not_repeated_for_remaining108=True,
        assumed_training_overlap=1.,safety_factor=1.5,metadata_and_report_allowance_seconds=120.,
        closeout_reserve_seconds=300.,remaining_raw_seconds=raw,remaining_max_unit_seconds=measured_bound,
        conservative_additional_seconds=additional,conservative_cumulative_seconds=activity_seconds+additional,
        full_round_authorized=False,not_a_runtime_guarantee=True)
