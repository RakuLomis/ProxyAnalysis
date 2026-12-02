"""Exact role capabilities for new same-W-scope statistical feature packages."""

from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import PurePosixPath

import numpy as np
import pyarrow.parquet as pq

from eval.proxytracer_stage1 import post_data, splits
from . import common as c, features


EVENT_ROOT = PurePosixPath('outputs/extend-calibration-20260930/run-01/extraction-03/sessions')
PAIR_ARMS = frozenset(('ProxyTracer-P', 'ProxyTracer-G'))
REPRESENTATIONS = {'W6-log': 6, 'STAT178': 178}


def donor_order(rows):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row['protocol'], row['content_id']].append(i)
    donor = list(range(len(rows)))
    for indices in groups.values():
        ordered = sorted(indices, key=lambda i: (rows[i]['repetition'], rows[i]['session_id']))
        c.require(len(ordered) >= 2 and len({rows[i]['repetition'] for i in ordered}) == len(ordered),
                  'donor groups are distinct legal repeated visits')
        for i, index in enumerate(ordered):
            donor[index] = ordered[(i+1) % len(ordered)]
    c.require(sorted(donor) == list(range(len(rows))) and all(i != v for i, v in enumerate(donor)),
              'whole-row donor bijection without self-pairs')
    return donor


class Reader:
    """Each requested numerical projection rechecks role membership, including cache hits."""

    def __init__(self, book, arm, cache=None):
        c.require(book['passed'] and arm in c.ARMS, 'registered B1 reader capability')
        self.book, self.arm = book, arm
        self.cache = {} if cache is None else cache
        self.events = []

    def _rows(self, scope_id, inner_repeat):
        c.require(scope_id in self.book['scopes'], 'only current forty closed-set scopes')
        scope = self.book['scopes'][scope_id]
        rows = [self.book['by_id'][sid] for sid in scope['train']]
        if inner_repeat is None:
            return scope, rows, []
        c.require(inner_repeat in scope['inner_repeats'], 'inner repeat from outer training only')
        train = [r for r in rows if r['repetition'] != inner_repeat]
        val = [r for r in rows if r['repetition'] == inner_repeat]
        c.require(len(train)*3 == len(rows)*2 and len(val)*3 == len(rows), 'complete inner repeat blocks')
        return scope, train, val

    def _read_side(self, rows, side, scope, inner_repeat, purpose, representation):
        _, train, validation = self._rows(scope['id'], inner_repeat)
        expected = train if purpose == 'train' else validation
        c.require(purpose in ('train', 'validation') and side in ('pre', 'post')
                  and representation in REPRESENTATIONS
                  and [r['session_id'] for r in rows] == [r['session_id'] for r in expected]
                  and rows and not {r['session_id'] for r in rows}.intersection(scope['test']),
                  'only exact legal train or validation members')
        if side == 'pre':
            c.require(self.arm in PAIR_ARMS and purpose == 'train', 'pre only for P/G training')
        values = []
        for row in rows:
            c.guard()
            sid = row['session_id']
            source = self.book['event_refs'][sid][side]
            c.require(source['path'] == (EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix(),
                      'canonical side-local authenticated event file')
            key = sid, side, source['sha256'], features.SCHEMA_SHA256
            reused = key in self.cache
            if not reused:
                payload = (c.ROOT/source['path']).read_bytes()
                c.require(sha256(payload).hexdigest() == source['sha256'], 'same original event bytes')
                stream = pq.ParquetFile(BytesIO(payload))
                c.require(stream.schema_arrow.names == list(post_data.EVENT_SCHEMA)
                          and stream.metadata.num_rows == source['rows'], 'exact original W schema/count')
                table = stream.read(columns=list(post_data.EVENT_COLUMNS))
                c.require(all(col.null_count == 0 for col in table.columns), 'no missing event values')
                arrays = tuple(col.to_numpy() for col in table.columns)
                t = arrays[0]
                c.require(np.all((t >= row['start_ns']) & (t < row['end_ns'])), 'original half-open visit window')
                raw = features.from_arrays(*arrays)
                w6 = features.w6_from_arrays(*arrays)
                old = np.asarray(post_data.replay(table, row['start_ns'], row['end_ns']), dtype=np.float64)
                c.require(np.array_equal(w6, old), 'same-W-scope exact original W6 replay')
                self.cache[key] = {'STAT178': features.transforms(raw), 'W6-log': np.log1p(w6)}
            projected = self.cache[key][representation]
            c.require(projected.shape == (REPRESENTATIONS[representation],)
                      and np.isfinite(projected).all(), 'finite typed B1 feature projection')
            entry = c.event('B1_numeric_projection', scope_id=scope['id'], inner_repeat=inner_repeat,
                            arm=self.arm, representation=representation, purpose=purpose,
                            side=side, session_id=sid, path=source['path'], sha256=source['sha256'],
                            numeric_rows=source['rows'], cache_hit=reused,
                            outer_test_pre_reads=0, inner_validation_pre_reads=0)
            self.events.append(entry)
            values.append(projected)
        return values

    def prepare(self, scope_id, inner_repeat=None, representation='STAT178', require_pre=False, *, arm=None):
        import torch
        arm = self.arm if arm is None else arm
        c.require(arm == self.arm and (not require_pre or arm in PAIR_ARMS), 'same reader side capability')
        scope, rows, val = self._rows(scope_id, inner_repeat)
        post = self._read_side(rows, 'post', scope, inner_repeat, 'train', representation)
        y, mass = splits.weights(rows, scope['classes'], scope['label'])
        contents = sorted({r['content_id'] for r in rows})
        content_index = {name: i for i, name in enumerate(contents)}
        _, pretrain_mass = splits.weights(rows, contents, 'url')

        def tensor(x, dtype=torch.float64):
            return torch.as_tensor(np.asarray(x), device='cuda:0', dtype=dtype)

        result = dict(x_post=tensor(post), y=tensor(y, torch.long), mass=tensor(mass),
                      pretrain_mass=tensor(pretrain_mass),
                      content_codes=tensor([content_index[r['content_id']] for r in rows], torch.long),
                      donor_index=tensor(donor_order(rows), torch.long),
                      train_ids=[r['session_id'] for r in rows], classes=list(scope['classes']),
                      class_count=len(scope['classes']), scope_id=scope_id, inner_repeat=inner_repeat,
                      representation=representation, arm=arm, val_post=None, val_y=None,
                      val_mass=None, val_ids=[])
        if require_pre:
            result['pre'] = tensor(self._read_side(rows, 'pre', scope, inner_repeat, 'train', representation))
        if val:
            vy, vm = splits.weights(val, scope['classes'], scope['label'])
            result.update(val_post=tensor(self._read_side(val, 'post', scope, inner_repeat, 'validation', representation)),
                          val_y=tensor(vy, torch.long), val_mass=tensor(vm), val_ids=[r['session_id'] for r in val])
        c.require(result['x_post'].shape == (len(rows), REPRESENTATIONS[representation])
                  and not set(result['train_ids']).intersection(result['val_ids'])
                  and not set(result['train_ids']).intersection(scope['test']), 'prepared exact B1 membership')
        result['meta'] = dict(scope=deepcopy(scope), train_protocols=[r['protocol'] for r in rows],
                              train_contents=[r['content_id'] for r in rows],
                              train_repetitions=[r['repetition'] for r in rows],
                              schema_sha256=features.SCHEMA_SHA256)
        result['audit'] = dict(passed=True, train_visits=len(rows), validation_visits=len(val),
                               training_pre_visits=len(rows) if require_pre else 0, post_only=not require_pre,
                               scope_id=scope_id, inner_repeat=inner_repeat, representation=representation,
                               outer_test_pre_reads=0, inner_validation_pre_reads=0)
        return result
