"""Replay W6 from individually sealed post-only event files."""

from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import time
from uuid import UUID

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[2]
EVENT_ROOT = PurePosixPath('outputs/extend-calibration-20260930/run-01/extraction-03/sessions')
EVENT_COLUMNS = ('timestamp_ns', 'raw_packet_ordinal', 'direction', 'payload_bytes')
EVENT_SCHEMA = (*EVENT_COLUMNS, 'entity_id')
FEATURES = ('W_up', 'W_down', 'P_up', 'P_down', 'R_up', 'R_down')
OBSERVATION = 'offline-index-assisted-post-W6-common-ready-to-browser-quiescent'


def require(condition, reason):
    if not condition:
        raise ValueError('ProxyTracer post W6: ' + reason)


def _path(row):
    sid = row['session_id']
    require(isinstance(sid, str) and str(UUID(sid)) == sid, 'expected a canonical visit UUID')
    desc = row['post_events']
    expected = EVENT_ROOT / sid / 'post-W-events.parquet'
    require(desc['path'] == expected.as_posix(), 'only the registered physical post event path is allowed')
    path = ROOT.joinpath(*expected.parts)
    if os.name == 'nt':
        return Path('\\\\?\\' + str(path))
    return path


def replay(table, start_ns, end_ns):
    """Use the original global packet ordering, then count each direction's runs."""
    require(tuple(table.column_names) == EVENT_COLUMNS
            and all(pa.types.is_integer(field.type) for field in table.schema)
            and all(column.null_count == 0 for column in table.columns),
            'exact non-null integer event projection')
    require(type(start_ns) is int and type(end_ns) is int and start_ns < end_ns,
            'registered half-open observation window')
    stamps, ordinals, direction, length = (col.to_numpy() for col in table.columns)
    require(np.all((stamps >= start_ns) & (stamps < end_ns)), 'event outside the registered window')
    require(np.all(ordinals >= 0) and len(np.unique(ordinals)) == len(ordinals),
            'unique physical post packet ordinals')
    require(np.all((direction == 1) | (direction == -1)), 'client-relative direction must be signed')
    require(np.all((length >= 0) & (length <= 65527)), 'invalid transport payload length')
    selected = length > 0
    require(selected.any(), 'empty positive-payload window')
    order = np.lexsort((ordinals[selected], stamps[selected]))
    direction, length = direction[selected][order], length[selected][order]
    run_start = np.r_[True, direction[1:] != direction[:-1]]
    up, down = direction == 1, direction == -1
    w = tuple(int(length[mask].sum(dtype=np.int64)) for mask in (up, down))
    p = tuple(int(mask.sum()) for mask in (up, down))
    r = tuple(int(np.count_nonzero(mask & run_start)) for mask in (up, down))
    require(all(0 <= runs <= packets <= size <= 65527*packets
                and (runs == 0) == (packets == 0) == (size == 0)
                for size, packets, runs in zip(w, p, r))
            and sum(r) >= 1 and abs(r[0]-r[1]) <= 1, 'original W feasibility check')
    return (*w, *p, *r)


def features(rows):
    """Read only the supplied visit roster and return W6 values and read provenance."""
    rows = list(rows)
    visits = [row['session_id'] for row in rows]
    require(bool(visits) and len(visits) == len(set(visits)), 'one record per approved visit')
    values, accesses = {}, []
    totals = dict(read_hash_seconds=0.0, arrow_seconds=0.0, summarize_seconds=0.0)
    for row in rows:
        sid = row['session_id']
        path, descriptor = _path(row), row['post_events']
        start = time.perf_counter()
        payload = path.read_bytes()
        actual = sha256(payload).hexdigest()
        require(actual == descriptor['sha256'], 'post event digest mismatch for ' + sid)
        hashed = time.perf_counter()
        source = pq.ParquetFile(BytesIO(payload))
        require(tuple(source.schema_arrow.names) == EVENT_SCHEMA
                and source.metadata.num_rows == descriptor['rows'],
                'post event schema or count changed for ' + sid)
        table = source.read(columns=list(EVENT_COLUMNS))
        decoded = time.perf_counter()
        values[sid] = replay(table, row['start_ns'], row['end_ns'])
        totals['read_hash_seconds'] += hashed-start
        totals['arrow_seconds'] += decoded-hashed
        totals['summarize_seconds'] += time.perf_counter()-decoded
        accesses.append(dict(session_id=sid, path=descriptor['path'], sha256=actual,
                             rows=len(table), bytes=len(payload)))
    return values, dict(observation=OBSERVATION, feature_names=list(FEATURES),
                        event_columns=list(EVENT_COLUMNS), post_files=len(accesses),
                        post_event_rows=sum(a['rows'] for a in accesses), pre_numeric_reads=0,
                        common_window_and_carrier_index=True, historical_H_packages_read=0,
                        timing=totals, accesses=accesses)
