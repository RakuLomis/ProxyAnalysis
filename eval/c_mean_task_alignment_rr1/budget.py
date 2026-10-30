"""RR1 metadata-only recovery estimate; never a full-run promotion.

The original ledger is already included in common.elapsed().  In particular,
the remaining 108/48 scopes are not charged for the old 24 scopes a second time.
"""
from common import *
import math
import statistics
import pandas as pd


ARMS = ('P-Align', 'P-GroupAlign', 'G-Align')
ACCEPTED = {'reused_exact', 'replay_verified', 'recomputed'}
REPAIR_CAP, PILOT_CAP, FULL_CAP, CONSERVATIVE_GATE = 1200., 3600., 28800., 23040.


def _finite(value, name):
    x = float(value)
    if not math.isfinite(x) or x < 0:
        raise ValueError('Invalid nonnegative timing: '+name)
    return x


def _readiness(readiness):
    if not isinstance(readiness, dict) or not readiness:
        return False
    return all((value.get('passed') is True if isinstance(value, dict) else value is True)
               for value in readiness.values())


def estimate(readiness=None, compat_pending_seconds=None):
    """Write the finite R4 estimate, returning not_ready for missing evidence.

    readiness is an explicit dictionary of engineering/compatibility/material
    booleans from the runner.  Unknown pending compatibility cost is not zero.
    Even a passed estimate only authorizes asking for full-resume confirmation.
    """
    errors, details, inputs = [], [], {}
    pending_count, pending_seconds = None, None
    cold_rows, endpoint_count = 0, 0
    cold_fit_counts = {}
    predicted = reserve = estimated = None
    try:
        c = contract()
        tasks = [r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]+[
                 r for r in c['roles'] if r['id'] in c['pilot_role_ids']]
        if len(tasks) != 24 or len({r['id'] for r in tasks}) != 24:
            raise ValueError('Original pilot must retain exactly 24 distinct scopes')
        task_map = {r['id']: r for r in tasks}
        path = OUT/'timings/cold-path.parquet'
        if not path.exists():
            raise ValueError('Cold-path timing table is incomplete or missing')
        d = pd.read_parquet(path)
        required = {'role_id', 'kind', 'material_seconds', 'extra_overhead_seconds',
                    'passed', 'bit_exact', 'physical_LR_fits'}
        if not required <= set(d):
            raise ValueError('Cold-path timing schema missing '+','.join(sorted(required-set(d))))
        cold_rows = len(d)
        if len(d) != 24 or d.role_id.duplicated().any() or set(d.role_id) != set(task_map):
            raise ValueError('Cold timing requires all original 24 scopes, without replacements')
        if not d.passed.eq(True).all() or not d.bit_exact.eq(True).all():
            raise ValueError('Cold material replay or bit-exact qualification failed')
        fit_counts = pd.to_numeric(d.physical_LR_fits, errors='raise').astype(float)
        if not all(math.isfinite(v) and v == int(v) and 0 <= v <= 3 for v in fit_counts):
            raise ValueError('Physical LR fit count must be an integer from zero to three per role')
        cold_fit_counts = dict(zip(d.role_id, map(int, fit_counts)))
        if 'cache_hit' in d and d.cache_hit.eq(True).any():
            raise ValueError('Derived-cache hit time cannot represent an unrun cold scope')
        costs = {'source': [], 'outer': []}
        for row in d.itertuples(index=False):
            r = task_map[row.role_id]
            if row.kind != r['kind'] or row.kind not in costs:
                raise ValueError('Cold timing role kind changed: '+row.role_id)
            old_path = LEGACY/'timings'/row.kind/row.role_id/'training.json'
            old = read(old_path)
            if old.get('role_id') != row.role_id or old.get('kind') != row.kind:
                raise ValueError('Old cold timing identity changed: '+row.role_id)
            oof = _finite(old['pool_seconds'], 'old OOF')
            alignment = _finite(old['align_seconds'], 'old alignment')
            material = _finite(row.material_seconds, 'new cold material')
            overhead = _finite(row.extra_overhead_seconds, 'new explicit overhead')
            costs[row.kind].append(oof+alignment+material+overhead)
        predicted = 0.
        for kind, total, remaining in [('source', 120, 108), ('outer', 60, 48)]:
            values = costs[kind]
            if len(values) != 12:
                raise ValueError('Both timing strata require twelve fixed pilot scopes')
            maximum = max(values)
            conservative = 1.5*maximum
            contribution = remaining*conservative
            predicted += contribution
            details.append(dict(kind=kind, pilot_scopes=12, total_scopes=total,
                remaining_scopes=remaining, median_seconds=statistics.median(values),
                maximum_seconds=maximum, conservative_per_scope_seconds=conservative,
                remaining_seconds=contribution,
                formula='old OOF cold + old align cold + new material cold + explicit new overhead'))
        inputs['cold_path'] = str(path)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        predicted, details = None, []
        errors.append(str(exc))

    # Endpoint qualification is a separate gate from the arithmetic estimate.
    try:
        path = OUT/'compatibility/endpoint-decisions.parquet'
        if not path.exists():
            raise ValueError('Endpoint compatibility decisions are missing')
        endpoint = pd.read_parquet(path)
        required = {'role_id', 'kind', 'arm', 'status'}
        if not required <= set(endpoint):
            raise ValueError('Endpoint decisions schema incomplete')
        endpoint_count = len(endpoint)
        if endpoint_count != 72 or endpoint.duplicated(['role_id', 'arm']).any():
            raise ValueError('All 72 distinct role/arm decisions are required')
        if 'task_map' not in locals() or set(endpoint.role_id) != set(task_map):
            raise ValueError('Endpoint decisions do not match the fixed 24 scopes')
        for rid, rows in endpoint.groupby('role_id'):
            if set(rows.arm) != set(ARMS) or set(rows.kind) != {task_map[rid]['kind']}:
                raise ValueError('Role endpoint arm/kind coverage changed: '+rid)
            # RR1 permits only necessary affected-arm fits.  Classification
            # reuse is independent of trajectory repair, so explicit per-model
            # fit flags take precedence when a recomputed trajectory retains a
            # compatible old classification endpoint.
            field = next((name for name in ('physical_LR_fits', 'physical_model_fit', 'model_refitted')
                          if name in rows), None)
            if field is None:
                physical = rows.status.eq('recomputed').astype(int)
            else:
                physical = pd.to_numeric(rows[field], errors='raise').astype(float)
                if not all(math.isfinite(v) and v in (0., 1.) for v in physical):
                    raise ValueError('Endpoint physical model fit flag must be zero or one: '+rid)
                if ((physical > 0) & ~rows.status.eq('recomputed')).any():
                    raise ValueError('A compatible or unqualified endpoint was unnecessarily fitted: '+rid)
            if rid not in cold_fit_counts or cold_fit_counts[rid] != int(physical.sum()):
                raise ValueError('Role physical LR count does not match recomputed model endpoints: '+rid)
        if not set(endpoint.status) <= ACCEPTED | {'pending', 'integrity_stop'}:
            raise ValueError('Unregistered endpoint compatibility status')
        pending_count = int(endpoint.status.eq('pending').sum())
        if endpoint.status.eq('integrity_stop').any():
            errors.append('Endpoint integrity_stop is not an ordinary pending or budget condition')
        marker = OUT/'compatibility/complete.json'
        if not marker.exists():
            errors.append('Compatibility completion seal is missing')
        else:
            m = read(marker)
            if not (m.get('passed') is True and m.get('endpoint_count') == 72 and
                    m.get('pending') == 0 and pending_count == 0 and
                    endpoint.status.isin(ACCEPTED).all()):
                errors.append('Compatibility seal does not certify 72 qualified endpoints and zero pending')
            else:
                pending_seconds = 0.
        if pending_count:
            errors.append('Unfinished compatibility endpoints remain; recovery cannot pass')
        inputs['endpoint_decisions'] = str(path)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        errors.append(str(exc))

    if compat_pending_seconds is not None:
        try:
            supplied = _finite(compat_pending_seconds, 'explicit compatibility pending seconds')
            if pending_seconds == 0. and supplied != 0.:
                errors.append('Explicit pending estimate conflicts with completed zero-pending evidence')
            pending_seconds = supplied
        except (ValueError, TypeError) as exc:
            errors.append(str(exc))
    if pending_seconds is None:
        errors.append('T_compat,pending is unknown; it cannot silently be treated as zero')
    if not _readiness(readiness):
        errors.append('Runner engineering/compatibility/material readiness is missing or not all passed')

    current = _finite(elapsed(), 'inherited cumulative activity')
    repair = _finite(repair_elapsed(), 'RR1 activity')
    pilot = _finite(pilot_elapsed(), 'inherited cumulative pilot activity')
    if predicted is not None and pending_seconds is not None:
        reserve = 1800.+.25*predicted
        # elapsed() ALREADY contains T_old + T_repair,actual.
        estimated = current+pending_seconds+predicted+reserve
    gates = dict(RR1_activity_within_20_minutes=repair <= REPAIR_CAP,
        cumulative_pilot_within_1_hour=pilot < PILOT_CAP,
        cumulative_full_within_8_hours=current < FULL_CAP,
        conservative_total_within_6p4_hours=estimated is not None and estimated <= CONSERVATIVE_GATE)
    ready = not errors
    passed = ready and all(gates.values())
    state = ('awaiting_confirmation_full_resume' if passed else
             'not_ready' if not ready else 'stop_recovery_budget_not_met')
    result = dict(version='CMA1-RR1-budget-v1', passed=passed, ready_for_resume=passed,
        state=state, not_ready=not ready, reasons=errors, readiness=readiness,
        gates=gates, activity_seconds=current, repair_activity_seconds=repair,
        inherited_activity_component_seconds=current-repair,
        pilot_activity_seconds=pilot, compatibility_pending_endpoints=pending_count,
        compatibility_pending_seconds=pending_seconds, remaining_task_estimate=predicted,
        scoring_IO_and_LR_reserve=reserve, conservative_total_seconds=estimated,
        details=details, cold_path_scopes=cold_rows, endpoint_count=endpoint_count,
        physical_LR_fits_by_role=cold_fit_counts,
        pilot_cap=PILOT_CAP, full_cap=FULL_CAP, conservative_gate=CONSERVATIVE_GATE,
        repair_cap=REPAIR_CAP, inputs=inputs,
        estimate_formula='elapsed(old+repair) + explicit compatibility pending + D + (1800 + 0.25 D)',
        requires_confirmation_full_resume=True, full_experiment_started=False,
        promotion_created=False, query_reads=0, H_reads=0,
        old_stop_overwritten=False)
    write(OUT/'budget/recovery-estimate.json', result)
    return result


recovery_estimate = estimate
