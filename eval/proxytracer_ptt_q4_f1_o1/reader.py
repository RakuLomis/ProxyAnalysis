"""Final90 O1 engineering inputs, with every query interface closed.

Only the role and access boundary change here.  The already authenticated
Q4-F1 field/STAT178 loaders and training-post coordinate definitions remain
unchanged.  This pilot cannot authorize validation or test values, even from
a warm cache or after a caller supplies a purported old model seal.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.schedules import ReadCapability, require_read
from eval.proxytracer_ptt_full.visit_data import Reader as FieldReader
from eval.proxytracer_ptt_q4_f1 import reader as historical
from .runtime import ROOT, OUT

SCOPE = 'S1-DOM-vless-1'
TRAINING_ROLE = 'outer-final90'
METHOD_ARMS = {'JS': 'Full-SUP', 'JP': 'Full-P'}

# These functions certify metadata through their already sealed producers.
# Re-exporting does not activate any historical runtime or numerical Reader.
raw_sources = historical.raw_sources
cache_inventory = historical.cache_inventory
event_inventory = historical.event_inventory
_compatibility = historical._compatibility
EVENT_INVENTORY = historical.EVENT_INVENTORY
EVENT_ROOT = historical.EVENT_ROOT


class O1Reader(historical.Q4F1Reader):
    """Only training reps2/3/4; outer repeat1 remains metadata-only."""
    def __init__(self, book, scope_id, inner_repeat, arm, clock):
        c.require(c.OUT == historical.OUT, 'O1 current historical-cache authority is explicitly bound')
        c.require(scope_id == SCOPE and inner_repeat is None and arm in METHOD_ARMS.values(),
            'only final90 DOM5/VLESS engineering role and registered programs')
        # Do not call the old Q4-F1 constructor: its closed contract is inner60.
        FieldReader.__init__(self, book, scope_id, inner_repeat, arm, clock)
        self.byid = {row['session_id']: row for row in book['visits']}
        self.test = [self.byid[sid] for sid in self.scope['test']]  # metadata only
        c.require(len(self.byid) == len(book['visits']), 'unique canonical parent metadata')
        c.require(self.scope['deployment'] == 'vless' and self.scope['fold'] == 1
            and self.scope['label'] == 'domain' and len(self.scope['classes']) == 5
            and len(set(self.scope['classes'])) == 5,
            'fixed outer repetition one and five-domain coordinates')
        train_ids = [row['session_id'] for row in self.train]
        test_ids = [row['session_id'] for row in self.test]
        c.require(len(self.train) == len(set(train_ids)) == 90 and len(self.validation) == 0
            and len(self.test) == len(set(test_ids)) == 30 and not set(train_ids) & set(test_ids),
            'ninety distinct train parents and thirty disjoint metadata-only outer parents')
        c.require(all(row['protocol'] == 'vless' and row['domain'] in self.scope['classes']
            for row in (*self.train, *self.test)), 'same deployment and declared domain for every parent')
        train_groups = defaultdict(list)
        for row in self.train:
            train_groups[row['content_id']].append(row['repetition'])
        test_groups = Counter(row['content_id'] for row in self.test)
        c.require(len(train_groups) == 30 and set(train_groups) == set(test_groups)
            and all(sorted(value) == [2, 3, 4] for value in train_groups.values())
            and all(value == 1 for value in test_groups.values())
            and all(row['repetition'] == 1 for row in self.test),
            'complete thirty-content reps2/3/4 training rectangle and one outer repetition each')
        # The pilot capability intentionally carries no query/test IDs.  Merely
        # changing a seal flag cannot turn it into a production test capability.
        self.capability = ReadCapability(arm, tuple(train_ids), (), ())
        self.training_role = TRAINING_ROLE
        self.phase = 'A' if arm == 'Full-P' else 'B'
        self.certificates = {}; self.raw_cache_refs = {}
        self.stat_cache = {}; self.stat_refs = {}; self.stat_encoded = {}
        self._compat = _compatibility(); self._stat_scale = None; self._codec = None
        self._validation_ref = None; self._validation_record = None

    def _authorize(self, row, side, split):
        sid = row.get('session_id')
        c.require(sid in self.byid and row == self.byid[sid], 'canonical unchanged O1 parent metadata')
        c.require(side in ('pre', 'post') and split == 'train',
            'O1 engineering has no validation/test numerical projection')
        require_read(self.capability, arm=self.arm, side=side, session_id=sid, split='train')
        c.require(side == 'post' or (self.arm == 'Full-P' and self.phase == 'A'),
            'O1 pre is restricted to the paired A training phase')
        self.clock.guard()
        return sid

    def batch_rows(self, rows, side, codec, *, split, pipeline_state=None):
        rows = list(rows)
        c.require(pipeline_state is None and split == 'train',
            'O1 pilot cannot open a test pipeline or relabel it as validation')
        for row in rows: self._authorize(row, side, split)
        return super().batch_rows(rows, side, codec, split=split, pipeline_state=None)

    def stats_rows(self, rows, side, scale=None, *, split, device='cuda:0', dtype=None):
        rows = list(rows)
        # Reject forbidden inputs before a CUDA import, scale fit, or warm
        # encoded-cache lookup, as well as inside inherited stats_raw().
        c.require(split == 'train', 'O1 statistics are training-only during engineering')
        for row in rows: self._authorize(row, side, split)
        return super().stats_rows(rows, side, scale, split=split, device=device, dtype=dtype)

    def _validation_authorized(self):
        raise RuntimeError('O1 engineering never authorizes validation numerical values')

    def set_validation_seal(self, reference):
        raise RuntimeError('O1 engineering cannot accept a validation or historical model seal')

    def authorize_test(self, pipeline_state):
        raise RuntimeError('O1 engineering never authorizes outer test numerical values')

    def set_test_seal(self, reference):
        raise RuntimeError('O1 engineering cannot open a test seal; complete-run contract required')


VisitReader = O1Reader
Q4F1Reader = O1Reader
