"""Pure finite-run scheduling policy; numerical builders are not interrupted."""
from __future__ import annotations

import math

ACTIVITY_CAP = 900.0
SOFT_STOP = 780.0
FORCE_STOP = 810.0
REPORT_CUTOFF = 890.0
CLOSEOUT_RESERVE = 120.0


def validate_stop_request(request, run_id):
    if not isinstance(request, dict):
        return False
    if not {"run_id", "request_id", "reason"}.issubset(request):
        return False
    if set(request) - {"run_id", "request_id", "reason", "unix", "time", "requested_unix"}:
        return False
    if request["run_id"] != run_id:
        return False
    if not all(isinstance(request[key], str) and 0 < len(request[key]) <= 2000
               for key in ("run_id", "request_id", "reason")):
        return False
    return True


def decision(age, stage, required_scope_seconds=0, stop_requested=False):
    """Return admission and closeout policy without mutating numerical STOP.

    A cooperative request forbids new work but waits for an in-flight sequence
    to reach its durable receipt.  force_worker_stop is only a supervisor-level
    safety action at the registered 810 s bound, never a builder callback.
    """
    age = float(age)
    required = float(required_scope_seconds)
    if not math.isfinite(age) or age < 0 or not math.isfinite(required) or required < 0:
        raise ValueError("finite nonnegative elapsed time and scope bound required")
    cooperative = bool(stop_requested) or age >= SOFT_STOP
    hard = age >= ACTIVITY_CAP
    scope_ok = (not cooperative and age + required + CLOSEOUT_RESERVE < ACTIVITY_CAP)
    sequence_ok = not cooperative and age < SOFT_STOP
    report_ok = age < REPORT_CUTOFF and not hard
    force = cooperative and age >= FORCE_STOP
    if hard:
        action = "hard_budget_stop"
    elif stage in {"scope", "scope_start"} and not scope_ok:
        action = "close_pending"
    elif stage in {"sequence", "sequence_start"} and not sequence_ok:
        action = "cooperative_stop"
    elif stage in {"report", "report_start"} and not report_ok:
        action = "report_pending"
    elif force and stage in {"worker", "inflight", "builder"}:
        action = "terminate_worker_pending"
    elif cooperative:
        action = "cooperative_stop"
    else:
        action = "continue"
    return dict(action=action, age_seconds=age,
                remaining_seconds=max(0.0, ACTIVITY_CAP - age),
                allow_scope=scope_ok, allow_sequence=sequence_ok,
                allow_report=report_ok, stop_requested=cooperative,
                force_worker_stop=force, hard_budget_exhausted=hard,
                report_pending=not report_ok, builder_internal_interrupt=False,
                cap_seconds=ACTIVITY_CAP, closeout_reserve_seconds=CLOSEOUT_RESERVE)
