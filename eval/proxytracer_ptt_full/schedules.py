"""Parent-level donor-closed schedules and independent side-read policies.

No filesystem, tensors, labels or PCAPs are read here. Returned metadata belongs
to provenance, never the encoder input. Call ``require_read`` on cache hits too.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
import random


ARMS = ('Full-SUP', 'Full-PostSSL', 'Full-BothSSL', 'Full-P', 'Full-G', 'FieldMLP-SUP')
PRE_ARMS = frozenset(('Full-BothSSL', 'Full-P', 'Full-G'))


def _require(ok, why):
    if not ok:
        raise ValueError('PTT data contract: ' + why)


def _members(rows, expected_urls=30):
    rows = list(rows)
    _require(rows and len({r['session_id'] for r in rows}) == len(rows), 'unique parent visits')
    groups = defaultdict(dict)
    for i, row in enumerate(rows):
        key = row['content_id'], row['protocol']
        _require(type(row['repetition']) is int and row['repetition'] not in groups[key],
                 'one parent per URL, protocol and repetition')
        groups[key][row['repetition']] = i
    contents = sorted({k[0] for k in groups})
    protocols = sorted({k[1] for k in groups})
    repetitions = sorted({r['repetition'] for r in rows})
    _require(len(contents) == expected_urls and len(protocols) in (1, 4) and len(repetitions) in (2, 3),
             'thirty URLs, one/four deployments, and two/three legal training repetitions')
    _require(set(groups) == {(content, protocol) for content in contents for protocol in protocols} and
             all(sorted(value) == repetitions for value in groups.values()), 'complete training rectangle')
    return rows, groups, contents, protocols, repetitions


def _epochs(epochs):
    _require(type(epochs) is int and epochs > 0, 'positive complete epoch count')


def stage_a_schedule(rows, seed, epochs=1, *, expected_urls=30):
    """Each URL contributes every training repeat of one deployment per batch.

    A pooled epoch has four batches and each URL sees each protocol once. The
    local donor indices are a whole-batch bijection, so P/G encode identical
    ordered inputs and differ only by a gather *after* encoding.
    """
    _epochs(epochs)
    _require(type(seed) is int, 'explicit independent schedule seed')
    rows, groups, contents, protocols, repetitions = _members(rows, expected_urls)
    rng, batches = random.Random(seed), []
    for epoch in range(epochs):
        deployment_order = {}
        for content in contents:
            order = list(protocols)
            rng.shuffle(order)
            deployment_order[content] = order
        epoch_indices = []
        for batch_number in range(len(protocols)):
            indices, donor = [], []
            for content in contents:
                protocol = deployment_order[content][batch_number]
                start = len(indices)
                indices.extend(groups[content, protocol][r] for r in repetitions)
                donor.extend(start+(j+1) % len(repetitions) for j in range(len(repetitions)))
            _require(sorted(donor) == list(range(len(indices))) and all(i != j for i, j in enumerate(donor)),
                     'donor-closed no-self local permutation')
            _require(all((rows[indices[i]]['content_id'], rows[indices[i]]['protocol']) ==
                         (rows[indices[j]]['content_id'], rows[indices[j]]['protocol'])
                         for i, j in enumerate(donor)), 'donor preserves content and deployment')
            batches.append(dict(epoch=epoch, batch=batch_number, indices=indices, donor_index=donor,
                                mass_multiplier=len(protocols)))
            epoch_indices.extend(indices)
        _require(Counter(epoch_indices) == Counter(range(len(rows))), 'complete Stage A parent epoch')
    return batches


def stage_b_schedule(rows, seed, epochs=1, *, expected_urls=30):
    """One visit per URL, with equal whole-epoch visit exposure and no donor."""
    _epochs(epochs)
    _require(type(seed) is int, 'explicit independent schedule seed')
    rows, _, contents, protocols, repetitions = _members(rows, expected_urls)
    by_content = {content: [i for i, r in enumerate(rows) if r['content_id'] == content] for content in contents}
    count = len(protocols)*len(repetitions)
    rng, batches = random.Random(seed), []
    for epoch in range(epochs):
        shuffled = {}
        for content in contents:
            values = list(by_content[content])
            rng.shuffle(values)
            shuffled[content] = values
        epoch_indices = []
        for batch_number in range(count):
            indices = [shuffled[content][batch_number] for content in contents]
            batches.append(dict(epoch=epoch, batch=batch_number, indices=indices,
                                donor_index=list(range(len(indices))), mass_multiplier=count))
            epoch_indices.extend(indices)
        _require(Counter(epoch_indices) == Counter(range(len(rows))), 'complete Stage B parent epoch')
    return batches


@dataclass(frozen=True)
class ReadCapability:
    """A policy object whose member/seal provenance is authenticated by its caller."""

    arm: str
    train_ids: tuple
    validation_ids: tuple = ()
    test_ids: tuple = ()
    models_sealed: bool = False

    def __post_init__(self):
        _require(self.arm in ARMS and type(self.models_sealed) is bool, 'registered arm and seal state')
        sides = [tuple(self.train_ids), tuple(self.validation_ids), tuple(self.test_ids)]
        _require(all(all(isinstance(v, str) and v for v in ids) and len(ids) == len(set(ids)) for ids in sides),
                 'unique canonical parent member lists')
        _require(all(not set(sides[i]) & set(sides[j]) for i in range(3) for j in range(i+1, 3)),
                 'training, validation and test parent disjointness')
        object.__setattr__(self, 'train_ids', sides[0])
        object.__setattr__(self, 'validation_ids', sides[1])
        object.__setattr__(self, 'test_ids', sides[2])


def require_read(capability, *, arm, side, session_id, split):
    """Authorize a numerical side projection, not raw capture/global metadata.

    This does not authenticate a seal by itself. The production reader must
    verify its sealed manifest before constructing a models_sealed capability.
    """
    _require(isinstance(capability, ReadCapability) and arm == capability.arm,
             'same independently registered arm capability')
    _require(side in ('pre', 'post') and split in ('train', 'validation', 'test'), 'explicit side and split')
    members = getattr(capability, {'train': 'train_ids', 'validation': 'validation_ids', 'test': 'test_ids'}[split])
    _require(session_id in members, 'parent is an exact member of requested split')
    if side == 'pre':
        _require(split == 'train' and arm in PRE_ARMS, 'pre is restricted to dual-side training arms')
    if split == 'test':
        _require(side == 'post' and capability.models_sealed, 'test post requires all models sealed')
    return dict(passed=True, arm=arm, side=side, session_id=session_id, split=split)
