"""Scoped training-side W6 access for the second ProxyTracer experiment."""

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from uuid import UUID

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from eval.proxytracer_stage1 import post_data, splits
from . import common as c


FIRST = c.ROOT/'outputs/proxytracer-stage1/run-01'
EVENT_ROOT = PurePosixPath('outputs/extend-calibration-20260930/run-01/extraction-03/sessions')
AUDIT = c.ROOT/'outputs/extend-calibration-20260930/run-01/extraction-03/evidence-review-01/audit.json'
AUDIT_SHA = 'f61ce13c0021f989d11a93e9cd400b5798d53295ad243b951c82078510857c2e'
PINNED = {
    'p0/complete.json': '18584c993b4da86bc0f8cea2d68e7625799addb0ed6e792246338a4fb7e5218b',
    'p0/identity-complete.json': '17b6377c0f09b5ab3e78c60d800a19f84ed8371453b194dc1dee0bd3c37a4657',
    'closed-set/complete.json': 'f0ece3db0e4e83015f0b3eac9382a5f8c9296106d4c61bcb7789e392900f8e09',
}
PAIR_ARMS = frozenset(('ProxyTracer-P', 'ProxyTracer-G'))


def _desc(path, digest):
    return dict(path=path.relative_to(c.ROOT).as_posix(), sha256=digest)


def _canonical(value):
    path = PurePosixPath(value.replace('\\', '/'))
    c.require(not path.is_absolute() and '..' not in path.parts and ':' not in path.as_posix(),
              'canonical relative event source required')
    return path.as_posix()


def inventory():
    """Verify the finished Stage1 and old per-side event authority, without rows."""
    sources = {}

    def metadata(desc, why):
        value = c.read(desc, why)
        sources[desc['path']] = desc['sha256']
        return value

    old = {name: metadata(_desc(FIRST/name, digest), 'Stage1 '+name) for name, digest in PINNED.items()}
    p0, identity, complete = (old[name] for name in PINNED)
    c.require(p0['passed'] and p0['experiment'] == 'ProxyTracer-Stage1'
              and p0['stage'] == 'P0-metadata-complete' and p0['visits'] == 480
              and p0['numeric_pre_reads'] == 0 and identity['passed'] and complete['passed']
              and complete['stages'] == ['S1', 'S2'] and complete['endpoints'] == 40
              and complete['prediction_rows'] == 1920 and complete['test_pre_reads'] == 0,
              'exact accepted Stage1 roster, identity and completed baseline')
    identity_detail = metadata(identity['raw_identity'], 'Stage1 repeat identity')
    metadata(identity['origin_review'], 'Stage1 independent TCP origin review')
    c.require(identity_detail['passed'] and not any(identity_detail['conflicts'].values())
              and identity_detail['pre_raw_captures_opened'] == 0,
              'accepted prior collision audit')
    original = metadata(p0['inventory'], 'Stage1 inventory')
    full_scopes = metadata(p0['scopes'], 'Stage1 frozen scopes')
    scopes = {s['id']: s for s in full_scopes if s['stage'] in ('S1', 'S2')}
    visits = original['visits']
    by_id = {r['session_id']: r for r in visits}
    c.require(len(scopes) == 40 and len(by_id) == len(visits) == 480
              and {s['id']: s for s in splits.build(visits) if s['stage'] in ('S1', 'S2')} == scopes,
              'identical closed-set visits, labels and repeat folds')

    models = metadata(complete['models'], 'Stage1 accepted LR models')
    old_contract = metadata(models['contract'], 'Stage1 model training contract')
    metadata(models['packages'], 'Stage1 packages roster')
    c.require(old_contract['p0'] == _desc(FIRST/'p0/complete.json', PINNED['p0/complete.json'])
              and old_contract['test_pre_allowed'] is False
              and set(old_contract['full_scope_ids']) == set(scopes),
              'same completed Stage1 train policy')
    for member in old_contract['code']:
        if member['path'] in {post_data_path(), splits_path()}:
            c.checked(member, 'reused Stage1 post replay and split implementation')
            sources[member['path']] = member['sha256']
    c.require({post_data_path(), splits_path()} <= set(sources), 'bound replay and split source hashes')
    lr = {}
    for row in models['rows']:
        scope = scopes[row['id']]
        c.require(row['classes'] == scope['classes'] and row['audit']['accepted']
                  and row['train_rows'] == len(scope['train']) and row['audit']['classes'] == len(scope['classes']),
                  'same-scope Stage1 LR')
        train = metadata(row['train_package'], 'Stage1 exact training package')
        c.require(train['ids'] == scope['train'], 'LR training membership equals current outer scope')
        c.checked(row['model'], 'reusable Stage1 LR opaque bytes')
        lr[row['id']] = row
    c.require(set(lr) == set(scopes), 'forty compatible baseline references')

    authority = metadata(_desc(AUDIT, AUDIT_SHA), 'historical independent W event hashes')
    c.require(authority['passed'] and authority['checks']['all_reviewed_inputs_unchanged'],
              'accepted historical independent event audit')
    digests = {_canonical(path): digest for path, digest in authority['inputs'].items()}
    event_refs = {}
    for sid, row in by_id.items():
        c.require(str(UUID(sid)) == sid, 'canonical visit UUID')
        refs = {}
        for side in ('pre', 'post'):
            name = (EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix()
            c.require(name in digests, 'old independent audit must authenticate both event sides')
            path = c.ROOT/name
            footer = pq.ParquetFile(path)
            c.require(footer.schema_arrow.names == list(post_data.EVENT_SCHEMA)
                      and footer.metadata.num_rows > 0
                      and all(pa.types.is_integer(footer.schema_arrow.field(key).type)
                              for key in post_data.EVENT_COLUMNS), 'original per-side event header')
            refs[side] = dict(path=name, sha256=digests[name], rows=footer.metadata.num_rows)
        c.require(all(row['post_events'][key] == refs['post'][key] for key in ('path', 'sha256', 'rows')),
                  'Stage1 post event producer matches the new dual capability authority')
        event_refs[sid] = refs
    c.require(len({value['pre']['path'] for value in event_refs.values()}) ==
              len({value['post']['path'] for value in event_refs.values()}) == 480,
              'independent pre and post physical source files')
    for scope in scopes.values():
        train = [by_id[sid] for sid in scope['train']]
        repeats = sorted({r['repetition'] for r in train})
        c.require(len(repeats) == 3 and scope['fold'] not in repeats, 'three legal inner repetition splits')
        scope['inner_repeats'] = repeats
    c.event('Stage2_inventory_authenticated', scopes=40, visits=480, pre_numeric_reads=0,
            outer_test_pre_reads=0, inner_validation_pre_reads=0)
    return dict(passed=True, visits=visits, by_id=by_id, scopes=scopes, pre_events={
        sid: refs['pre'] for sid, refs in event_refs.items()}, event_refs=event_refs,
        stage1_models=lr, sources=sources, observation=original['observation'],
        certificates=dict(stage1_complete=_desc(FIRST/'closed-set/complete.json',
                          PINNED['closed-set/complete.json']), event_authority=_desc(AUDIT, AUDIT_SHA)))


def post_data_path():
    return Path(post_data.__file__).resolve().relative_to(c.ROOT).as_posix()


def splits_path():
    return Path(splits.__file__).resolve().relative_to(c.ROOT).as_posix()


def donor_order(rows):
    """pi[i] supplies the next repetition's post within protocol and URL."""
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row['protocol'], row['content_id']].append(i)
    order = list(range(len(rows)))
    for indices in groups.values():
        c.require(len(indices) >= 2, 'each donor group needs independent training visits')
        ordered = sorted(indices, key=lambda i: (rows[i]['repetition'], rows[i]['session_id']))
        c.require(len({rows[i]['repetition'] for i in ordered}) == len(ordered),
                  'one visit per training URL, protocol and repetition')
        for j, index in enumerate(ordered):
            order[index] = ordered[(j+1) % len(ordered)]
    c.require(sorted(order) == list(range(len(rows))) and all(i != j for i, j in enumerate(order)),
              'same-member donor mapping is a no-self permutation')
    return order


class Reader:
    """Each pre read is bound to an exact active training capability."""

    def __init__(self, book, arm=None):
        c.require(book['passed'] and arm in (None, *c.ARMS), 'registered Stage2 reader')
        self.book = book
        self.arm = arm
        self.events = []
        self.cache = {}

    def _rows(self, scope_id, inner_repeat):
        c.require(scope_id in self.book['scopes'], 'only closed-set outer roles')
        scope = self.book['scopes'][scope_id]
        rows = [self.book['by_id'][sid] for sid in scope['train']]
        if inner_repeat is None:
            return scope, rows, []
        c.require(inner_repeat in scope['inner_repeats'], 'inner validation must come from outer train')
        train = [row for row in rows if row['repetition'] != inner_repeat]
        val = [row for row in rows if row['repetition'] == inner_repeat]
        c.require(len(train)*3 == len(rows)*2 and len(val)*3 == len(rows), 'complete inner repetition blocks')
        return scope, train, val

    def _read_side(self, rows, side, scope, inner_repeat, purpose, arm):
        allowed_train = {r['session_id'] for r in self._rows(scope['id'], inner_repeat)[1]}
        ids = [r['session_id'] for r in rows]
        c.require(side in ('pre', 'post') and ids and len(ids) == len(set(ids))
                  and not set(ids).intersection(scope['test']), 'closed outer test capability')
        if side == 'pre':
            c.require(arm in PAIR_ARMS and set(ids) == allowed_train and purpose == 'train',
                      'pre capability is restricted to P/G exact training members')
        else:
            permitted = self._rows(scope['id'], inner_repeat)[2] if purpose == 'validation' else (
                self._rows(scope['id'], inner_repeat)[1])
            c.require(ids == [r['session_id'] for r in permitted], 'exact legal post projection')
        values = []
        for row in rows:
            c.guard()
            sid = row['session_id']
            desc = self.book['event_refs'][sid][side]
            expected = (EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix()
            c.require(desc['path'] == expected, 'side-local event path capability')
            key = (scope['id'], inner_repeat, side, purpose, sid, desc['sha256'])
            if key not in self.cache:
                path = c.ROOT/desc['path']
                payload = path.read_bytes()
                c.require(sha256(payload).hexdigest() == desc['sha256'], 'changed authenticated per-side event bytes')
                source = pq.ParquetFile(BytesIO(payload))
                c.require(source.schema_arrow.names == list(post_data.EVENT_SCHEMA)
                          and source.metadata.num_rows == desc['rows'], 'same per-side schema and count')
                table = source.read(columns=list(post_data.EVENT_COLUMNS))
                self.cache[key] = post_data.replay(table, row['start_ns'], row['end_ns'])
                entry = dict(scope_id=scope['id'], inner_repeat=inner_repeat, arm=arm,
                             purpose=purpose, side=side, session_id=sid, path=desc['path'],
                             sha256=desc['sha256'], numeric_rows=len(table), outer_test_pre_reads=0,
                             inner_validation_pre_reads=0)
                self.events.append(entry)
                c.event('Stage2_numeric_training_projection', **entry)
            values.append(self.cache[key])
        return values

    def prepare(self, scope_id, inner_repeat=None, require_pre=False, *, arm=None):
        import torch

        arm = self.arm if arm is None else arm
        c.require(arm in (None, *c.ARMS) and (not require_pre or arm in PAIR_ARMS),
                  'post-only arm has no pre access capability')
        scope, rows, val = self._rows(scope_id, inner_repeat)
        c.require(not self.arm or self.arm == arm, 'reader cannot switch arm authority')
        post = self._read_side(rows, 'post', scope, inner_repeat, 'train', arm)
        y, mass = splits.weights(rows, scope['classes'], scope['label'])
        contents = sorted({r['content_id'] for r in rows})
        labels = {name: i for i, name in enumerate(contents)}
        _, pretrain_mass = splits.weights(rows, contents, 'url')
        options = dict(device='cuda:0')
        data = dict(x_post=torch.tensor(post, dtype=torch.float64, **options),
                    y=torch.tensor(y, dtype=torch.long, **options),
                    mass=torch.tensor(mass, dtype=torch.float64, **options),
                    pretrain_mass=torch.tensor(pretrain_mass, dtype=torch.float64, **options),
                    content_codes=torch.tensor([labels[r['content_id']] for r in rows],
                                               dtype=torch.long, **options),
                    donor_index=torch.tensor(donor_order(rows), dtype=torch.long, **options),
                    train_ids=[r['session_id'] for r in rows], classes=list(scope['classes']),
                    class_count=len(scope['classes']), scope_id=scope_id, inner_repeat=inner_repeat,
                    arm=arm, pre=None, val_post=None, val_y=None, val_mass=None, val_ids=[])
        if require_pre:
            pre = self._read_side(rows, 'pre', scope, inner_repeat, 'train', arm)
            data['pre'] = torch.tensor(pre, dtype=torch.float64, **options)
        if val:
            observed = self._read_side(val, 'post', scope, inner_repeat, 'validation', arm)
            vy, vm = splits.weights(val, scope['classes'], scope['label'])
            data.update(val_post=torch.tensor(observed, dtype=torch.float64, **options),
                        val_y=torch.tensor(vy, dtype=torch.long, **options),
                        val_mass=torch.tensor(vm, dtype=torch.float64, **options),
                        val_ids=[r['session_id'] for r in val])
        c.require(data['x_post'].shape == (len(rows), 6) and
                  set(data['train_ids']).isdisjoint(scope['test']) and
                  set(data['val_ids']).isdisjoint(data['train_ids']), 'prepared fit and validation identity')
        data['meta'] = dict(scope=deepcopy(scope), train_protocols=[r['protocol'] for r in rows],
                            train_contents=[r['content_id'] for r in rows],
                            train_repetitions=[r['repetition'] for r in rows])
        data['audit'] = dict(passed=True, train_visits=len(rows), validation_visits=len(val),
                             training_pre_visits=len(rows) if require_pre else 0,
                             outer_test_pre_reads=0, inner_validation_pre_reads=0,
                             post_only=not require_pre, scope_id=scope_id, inner_repeat=inner_repeat)
        return data
