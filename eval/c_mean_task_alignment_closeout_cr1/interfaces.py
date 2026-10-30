"""Pure CR1 metadata serializers; no scientific/runtime module is imported."""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import json
import math


def _mapping(value, name):
    if not isinstance(value, Mapping):
        raise TypeError(name+' must be a mapping')
    return deepcopy(dict(value))


def _strict(value):
    # Validate what the durable JSON writer will accept. Never sanitize a
    # nonfinite number, coerce a marker, or silently discard a source field.
    json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return value


def progress_record(fields, **canonical_header):
    """Keep header meanings and preserve every original reported field.

    Noncolliding fields retain their old top-level form. Canonical timing and
    identity headers take precedence; the exact supplied fields remain under
    ``reported_fields`` even when their names collide with those headers.
    """
    reported = _mapping(fields, 'fields')
    canonical = _mapping(canonical_header, 'canonical_header')
    if 'reported_fields' in canonical:
        raise ValueError('reported_fields is reserved for the supplied fields')
    result = deepcopy(reported)
    result.update(canonical)
    result['reported_fields'] = reported
    return _strict(result)


def coordinator_record(message, *, activity_seconds):
    """Preserve the wire event while assigning the authoritative parent time."""
    reported = _mapping(message, 'message')
    snapshot = reported.get('cumulative_snapshot', False)
    if type(snapshot) is not bool:
        raise TypeError('cumulative_snapshot must be bool, not a truthiness coercion')
    if (isinstance(activity_seconds, bool) or
            not isinstance(activity_seconds, (int, float)) or
            not math.isfinite(activity_seconds) or activity_seconds < 0):
        raise ValueError('parent activity_seconds must be a finite nonnegative number')
    result = deepcopy(reported)
    result['activity_seconds'] = activity_seconds
    result['cumulative_snapshot'] = snapshot
    result['reported_worker_message'] = reported
    return _strict(result)
