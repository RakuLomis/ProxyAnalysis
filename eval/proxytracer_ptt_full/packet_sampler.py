"""Deterministic, label-free parent packet selection for PTT-Full-IDFree-v1.

Indices refer to a side-local, canonically ordered packet table. Connection keys
are provenance only; neither keys nor indices are model inputs.
"""

from math import floor, sqrt


def _require(ok, why):
    if not ok:
        raise ValueError('PTT packet sampler: ' + why)


def _allocate(capacities, amount):
    """Capped sqrt-weighted largest remainders, with stable key-order ties."""
    allocation = [0] * len(capacities)
    weights = [sqrt(value) for value in capacities]
    remaining = amount
    while remaining:
        active = [i for i, cap in enumerate(capacities) if allocation[i] < cap]
        _require(active, 'requested allocation exceeds available packets')
        total = sum(weights[i] for i in active)
        quotas = {i: remaining * weights[i] / total for i in active}
        increments = {i: min(capacities[i]-allocation[i], floor(quotas[i])) for i in active}
        for i, value in increments.items():
            allocation[i] += value
            remaining -= value
        if not remaining:
            break
        ranked = sorted((i for i in active if allocation[i] < capacities[i]),
                        key=lambda i: (-(quotas[i]-floor(quotas[i])), i))
        for i in ranked:
            if not remaining:
                break
            allocation[i] += 1
            remaining -= 1
    _require(sum(allocation) == amount and
             all(0 <= n <= cap for n, cap in zip(allocation, capacities)), 'allocation conservation')
    return allocation


def _uniform(values, count):
    """Integer stratified midpoints; preserves order, without floating rounding."""
    _require(0 <= count <= len(values), 'interior selection capacity')
    if not count:
        return []
    positions = sorted({((2*j+1)*len(values))//(2*count) for j in range(count)})
    # Explicit deterministic completion also protects later sampling revisions.
    if len(positions) < count:
        positions = sorted(positions + [i for i in range(len(values)) if i not in positions][:count-len(positions)])
    return [values[i] for i in positions]


def select_parent_packets(connections, budget=512):
    """Return selected indices and provenance; consumes no labels or features.

    Empty connections are allowed but receive no mass or endpoint reservation.
    ``budget`` is a base budget, not a hard cap: connection endpoints take
    priority when their count exceeds it, exactly as the registered formula.
    """
    _require(type(budget) is int and budget > 0, 'positive integer base budget')
    _require(isinstance(connections, dict) and connections and
             all(isinstance(key, str) and key for key in connections), 'nonempty named connection mapping')
    keys = sorted(connections)
    rows = [list(connections[key]) for key in keys]
    _require(all(all(type(i) is int and i >= 0 for i in row) and row == sorted(set(row)) for row in rows),
             'each connection has unique increasing integer packet indices')
    flattened = [i for row in rows for i in row]
    _require(flattened and len(flattened) == len(set(flattened)), 'one connection owner per selected packet table')
    endpoints = [[row[0]] if len(row) == 1 else [row[0], row[-1]] if row else [] for row in rows]
    reserved = sum(map(len, endpoints))
    effective = min(len(flattened), max(budget, reserved))
    interiors = [row[1:-1] if len(row) >= 2 else [] for row in rows]
    allocation = _allocate(list(map(len, interiors)), effective-reserved)
    selected = {key: sorted(ends+_uniform(middle, count))
                for key, ends, middle, count in zip(keys, endpoints, interiors, allocation)}
    indices = sorted(i for values in selected.values() for i in values)
    _require(len(indices) == len(set(indices)) == effective and
             all(set(ends) <= set(selected[key]) for key, ends in zip(keys, endpoints)),
             'unique selected packets and all connection endpoints')
    return dict(indices=indices, by_connection=selected,
                audit=dict(passed=True, policy='endpoint-sqrt-largest-remainder-uniform-v1',
                           original_packets=len(flattened), selected_packets=effective,
                           base_budget=budget, effective_budget=effective, reserved_endpoints=reserved,
                           nonempty_connections=sum(bool(row) for row in rows),
                           extra_budget_for_endpoints=max(0, effective-budget),
                           interior_allocation=dict(zip(keys, allocation))))
