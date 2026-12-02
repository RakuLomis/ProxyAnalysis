"""Post-only feature production after the complete B1-A model barrier."""

from hashlib import sha256
from io import BytesIO

import numpy as np
import pyarrow.parquet as pq

from eval.proxytracer_stage1 import post_data
from . import common as c, features
from .data import EVENT_ROOT, REPRESENTATIONS


def _expected(book):
    result = set()
    for rid in book['scopes']:
        for rep, arms in (('STAT178', c.ARMS), ('W6-log', ('Post-SUP',))):
            result.update((rid, rep, arm, seed) for arm in arms for seed in c.FINAL_SEEDS)
        result.update((rid, rep, 'Post-LR', None) for rep in REPRESENTATIONS)
    return result


def read_post(book, role_id, representation, barrier):
    """Return CUDA64 semantically transformed rows, with no labels or pre access."""
    import torch
    mark = c.read(barrier, 'all B1-A models before post input')
    endpoints = mark['endpoints']
    c.require(mark['passed'] and mark['stage'] == 'B1-A-all-models-complete'
              and len(endpoints) == 680 and mark['all_test_post_reads'] == mark['all_test_label_reads'] == 0
              and {(e['role_id'], e['representation'], e['arm'], e['seed']) for e in endpoints} == _expected(book),
              'all 680 registered models before any test post')
    c.require(role_id in book['scopes'] and representation in REPRESENTATIONS, 'scoped outer post representation')
    scope = book['scopes'][role_id]
    c.require(len(scope['test']) == len(set(scope['test'])) and not set(scope['test']) & set(scope['train']),
              'whole-parent test/train separation')
    values = []
    for sid in scope['test']:
        c.guard()
        row = book['by_id'][sid]
        source = book['event_refs'][sid]['post']
        c.require(source['path'] == (EVENT_ROOT/sid/'post-W-events.parquet').as_posix(),
                  'post-only canonical event source')
        payload = (c.ROOT/source['path']).read_bytes()
        c.require(sha256(payload).hexdigest() == source['sha256'], 'unchanged outer post source')
        stream = pq.ParquetFile(BytesIO(payload))
        c.require(stream.schema_arrow.names == list(post_data.EVENT_SCHEMA)
                  and stream.metadata.num_rows == source['rows'], 'original outer W header')
        table = stream.read(columns=list(post_data.EVENT_COLUMNS))
        c.require(all(col.null_count == 0 for col in table.columns), 'non-null outer post events')
        arrays = tuple(col.to_numpy() for col in table.columns)
        c.require(np.all((arrays[0] >= row['start_ns']) & (arrays[0] < row['end_ns'])),
                  'same registered observation window')
        raw = features.from_arrays(*arrays) if representation == 'STAT178' else features.w6_from_arrays(*arrays)
        values.append(features.transforms(raw) if representation == 'STAT178' else np.log1p(raw))
    result = torch.as_tensor(np.asarray(values), device='cuda:0', dtype=torch.float64)
    c.require(result.shape == (len(scope['test']), REPRESENTATIONS[representation])
              and torch.isfinite(result).all(), 'typed outer post-only projection')
    c.event('B1_outer_post', role_id=role_id, representation=representation, side='post',
            rows=len(values), barrier=barrier, test_pre_reads=0)
    return result
