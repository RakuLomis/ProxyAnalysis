"""Synthetic-only independent CPU/CUDA checks for the frozen STAT178 rules."""

from unittest.mock import patch
from time import perf_counter

import numpy as np

from . import common as c, features as f
from .data import Reader, donor_order


def _refused(fn):
    try:
        fn()
    except (RuntimeError, ValueError, TypeError, IndexError):
        return True
    return False


def run():
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    torch, runtime = numeric_runtime()
    started = perf_counter()
    names = {r['name']: r['index'] for r in f.schema()}
    c.require(len(names) == 178 and sum(f.LOG_MASK) == 108, 'field count and semantic transform partition')
    epoch = 1790000000000000000
    cases = []

    def case(name, offsets, direction, lengths, ordinals=None):
        offsets = np.asarray(offsets, dtype=np.int64)
        arrays = (offsets+epoch,
                  np.arange(len(offsets), dtype=np.int64) if ordinals is None else np.asarray(ordinals, dtype=np.int64),
                  np.asarray(direction, dtype=np.int64), np.asarray(lengths, dtype=np.int64))
        cases.append((name, arrays))
        return arrays

    singleton = case('one_positive_up', [0], [1], [64])
    tied = case('same_timestamp_ordinal_direction', [0, 0], [-1, 1], [128, 64], [4, 1])
    tiny = case('one_nanosecond_precision', [0, 1, 2], [1, 1, -1], [1, 3, 7])
    boundaries = case('all_histogram_edges', [0, 100000, 1100000, 11100000, 111100000,
        1111100000, 6111100000, 36111100000, 96111100000],
        [1, -1, 1, -1, 1, -1, 1, -1, 1], [63, 64, 128, 256, 512, 1024, 1500, 4096, 65527])
    case('all_down', [9, 10, 11, 12], [-1]*4, [1]*4)
    case('zero_payload_filtered', [0, 1, 2, 3], [1, -1, -1, 1], [0, 8, 0, 9])
    case('constant_length_and_gap', np.arange(64)*1000000, [1]*32+[-1]*32, [512]*64)
    case('zero_duration_many_events', [0]*16, [1, -1]*8, [64, 512]*8)
    rng = np.random.default_rng(20261112)
    for size in (2, 31, 32, 33, 257, 2049):
        offsets = np.cumsum(rng.integers(0, 10000000, size, dtype=np.int64))
        perm = rng.permutation(size)
        case('random_unsorted_'+str(size), offsets[perm], rng.choice([-1, 1], size),
             rng.integers(1, 65528, size), perm)

    raw = f.from_arrays(*singleton)
    expected = {'packets.all': 1., 'packets.up': 1., 'packets.down': 0.,
        'bytes.all': 64., 'runs.all': 1., 'runs.up': 1., 'runs.down': 0.,
        'duration.all': 0., 'up_packet_ratio': 1., 'direction_entropy': 0.,
        'length_hist.all.bin1': 1., 'IAT_hist.all.bin0': 0.,
        'run_packets.all.mean': 1., 'run_bytes.up.p90': 64.,
        'cumulative.20.up_packets': 1., 'cumulative.80.up_bytes': 1.}
    for name, value in expected.items():
        c.require(raw[names[name]] == value, 'manual singleton '+name)
    raw_tied = f.from_arrays(*tied)
    c.require(raw_tied[names['direction_entropy']] == 1.
              and raw_tied[names['zero_IAT_ratio.all']] == 1.
              and raw_tied[names['IAT_hist.all.bin0']] == 1.
              and np.isclose(raw_tied[names['cumulative.40.up_bytes']], 1/3), 'tied time manual rules')
    raw_tiny = f.from_arrays(*tiny)
    c.require(raw_tiny[names['duration.all']] == 2e-6
              and raw_tiny[names['IAT.all.mean']] == 1e-6
              and raw_tiny[names['run_packets.all.mean']] == 1.5
              and raw_tiny[names['run_packets.all.std']] == .5,
              'subtract integer absolute timestamps before conversion')
    raw_edges = f.from_arrays(*boundaries)
    c.require(np.allclose(raw_edges[[names[f'length_hist.all.bin{i}'] for i in range(8)]],
                          np.asarray([1, 1, 1, 1, 1, 1, 1, 2])/9, atol=0., rtol=0.)
              and np.allclose(raw_edges[[names[f'IAT_hist.all.bin{i}'] for i in range(8)]],
                              np.asarray([0, 1, 1, 1, 1, 1, 1, 2])/8, atol=0., rtol=0.),
              'manual exact left-closed payload and integer-nanosecond histogram boundaries')
    malformed = [
        (np.asarray([epoch], dtype=float), np.asarray([0]), np.asarray([1]), np.asarray([1])),
        (np.asarray([epoch, epoch]), np.asarray([0, 0]), np.asarray([1, 1]), np.asarray([1, 1])),
        (np.asarray([epoch]), np.asarray([0]), np.asarray([0]), np.asarray([1])),
        (np.asarray([epoch]), np.asarray([0]), np.asarray([1]), np.asarray([-1])),
        (np.asarray([epoch]), np.asarray([0]), np.asarray([1]), np.asarray([65528])),
        (np.asarray([epoch]), np.asarray([0]), np.asarray([1]), np.asarray([0])),
    ]
    c.require(all(_refused(lambda a=a: f.from_arrays(*a)) for a in malformed),
              'malformed physical event arrays are rejected')
    c.require(_refused(lambda: f.transforms(np.full(178, np.nan)))
              and _refused(lambda: f.transforms(-np.ones(178))), 'invalid semantic transforms rejected')
    max_absolute, max_relative = 0., 0.
    integer_indices = [names[a+'.'+g] for a in ('packets', 'bytes', 'runs') for g in f.GROUPS]
    for name, arrays in cases:
        raw_cpu = f.from_arrays(*arrays)
        raw_gpu = f.from_arrays_gpu(*arrays)
        gpu_np = raw_gpu.cpu().numpy()
        err = np.abs(raw_cpu-gpu_np)
        max_absolute = max(max_absolute, float(err.max()))
        max_relative = max(max_relative, float((err/np.maximum(np.abs(raw_cpu), 1e-12)).max()))
        c.require(np.array_equal(raw_cpu[integer_indices], gpu_np[integer_indices]), 'exact integer totals '+name)
        c.require(np.allclose(raw_cpu, gpu_np, atol=1e-10, rtol=1e-9), 'independent CPU/CUDA raw parity '+name)
        transformed = f.transforms(raw_cpu)
        gpu_transformed = f.transforms_tensor(raw_gpu).cpu().numpy()
        c.require(np.allclose(transformed, gpu_transformed, atol=1e-10, rtol=1e-9), 'once-only transforms '+name)
        for group in f.GROUPS:
            indices = [names[f'length_hist.{group}.bin{i}'] for i in range(8)]
            expected_sum = float(raw_cpu[names['packets.'+group]] > 0)
            c.require(abs(raw_cpu[indices].sum()-expected_sum) < 1e-12, 'per-direction histogram support')
        c.require(np.array_equal(transformed[~f.LOG_MASK], raw_cpu[~f.LOG_MASK]), 'ratio fields not relogged')
        p = rng.permutation(len(arrays[0]))
        c.require(np.array_equal(f.from_arrays(*(a[p] for a in arrays)), raw_cpu), 'ordering independent of storage '+name)
        ts, ords, dirs, lengths = arrays
        w6 = f.w6_from_arrays(*arrays)
        c.require(np.array_equal(w6, raw_cpu[[names['bytes.up'], names['bytes.down'], names['packets.up'],
                  names['packets.down'], names['runs.up'], names['runs.down']]]), 'W6 same scope '+name)

    source = dict(path='no-real-event-file', sha256='not-used', rows=1)
    rows = [dict(session_id=f's{i}', protocol='p', content_id='u', repetition=i,
                 start_ns=epoch, end_ns=epoch+10) for i in (1, 2, 3, 4)]
    scope = dict(id='r', train=['s1', 's2', 's3'], test=['s4'], inner_repeats=[1, 2, 3])
    book = dict(passed=True, scopes={'r': scope}, by_id={r['session_id']: r for r in rows},
                event_refs={r['session_id']: dict(pre=source, post=source) for r in rows})
    reader = Reader(book, 'Post-SUP')
    c.require(_refused(lambda: reader.prepare('r', 1, require_pre=True)), 'pure post cannot request pre')
    c.require(_refused(lambda: reader._read_side([rows[3]], 'post', scope, 1, 'train', 'STAT178')),
              'held-out parent denied before file access')
    c.require(_refused(lambda: reader._read_side([rows[0]], 'pre', scope, 1, 'validation', 'STAT178')),
              'validation pre denied before file access')
    paired = Reader(book, 'ProxyTracer-P')
    c.require(_refused(lambda: paired._read_side([rows[3]], 'pre', scope, 1, 'train', 'STAT178')),
              'test pre denied even for paired arm')
    c.require(donor_order(rows[:3]) == [1, 2, 0] and donor_order(rows[1:3]) == [1, 0], 'same-group donor exact cycle')
    c.require(_refused(lambda: donor_order(rows[:1])), 'singleton donor cannot self-pair')
    return dict(passed=True, synthetic_only=True, cases=len(cases), dimensions=178,
                field_schema_sha256=f.SCHEMA_SHA256, CPU_GPU_absolute_error=max_absolute,
                CPU_GPU_relative_error=max_relative, integer_totals_exact=True,
                manual_quantities_verified=True, histogram_boundaries_verified=True,
                integer_time_precision_verified=True, empty_direction_verified=True,
                transformations_once=True, storage_order_invariance=True, W6_scope_replay=True,
                capability_rejections=4, no_real_numeric_reads=True,
                malformed_rejections=8,
                runtime=runtime, seconds=perf_counter()-started)


if __name__ == '__main__':
    print(run())
