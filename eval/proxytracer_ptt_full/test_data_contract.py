"""Synthetic invariants only: no capture, numerical dataset or model is read."""

from collections import Counter
import random
from types import SimpleNamespace
import unittest

from .packet_sampler import select_parent_packets
from .schedules import ARMS, PRE_ARMS, ReadCapability, require_read, stage_a_schedule, stage_b_schedule
from .ssl_views import make_ssl_masks, attach_expert_mask


def fixture(protocols=4, repetitions=2):
    return [dict(session_id=f'u{u:02d}-p{p}-r{r}', content_id=f'u{u:02d}',
                 protocol=f'p{p}', repetition=r, domain=f'd{min(u//5, 4)}')
            for u in range(30) for p in range(protocols) for r in range(1, repetitions+1)]


class PacketSamplerTest(unittest.TestCase):
    def test_endpoint_override_and_exact_small_visit(self):
        groups = {f'c{i:04d}': [2*i, 2*i+1] for i in range(300)}
        chosen = select_parent_packets(groups)
        self.assertEqual(chosen['indices'], list(range(600)))
        self.assertEqual(chosen['audit']['extra_budget_for_endpoints'], 88)
        self.assertEqual(select_parent_packets({'b': [3], 'a': [0, 1, 2]})['indices'], [0, 1, 2, 3])

    def test_sqrt_allocation_uniform_and_reordering(self):
        groups = {'a': list(range(102)), 'b': list(range(102, 129)), 'empty': []}
        chosen = select_parent_packets(groups, budget=19)
        # Interior capacities 100/25 -> weights 10/5 -> exactly 10/5 extras.
        self.assertEqual(chosen['audit']['interior_allocation'], {'a': 10, 'b': 5, 'empty': 0})
        self.assertEqual(len(chosen['indices']), 19)
        self.assertEqual(chosen, select_parent_packets(dict(reversed(list(groups.items()))), budget=19))
        self.assertEqual(chosen['by_connection']['a'][0], 0)
        self.assertEqual(chosen['by_connection']['a'][-1], 101)
        self.assertTrue(all(a < b for a, b in zip(chosen['indices'], chosen['indices'][1:])))

    def test_random_capacity_conservation(self):
        rng = random.Random(1317)
        for _ in range(250):
            count, groups, position = rng.randint(1, 25), {}, 0
            for i in range(count):
                size = rng.randint(0, 80)
                groups[str(i)] = list(range(position, position+size))
                position += size
            if not position:
                continue
            budget = rng.randint(1, position+30)
            result = select_parent_packets(groups, budget)
            expected = min(position, max(budget, sum(min(2, len(v)) for v in groups.values())))
            self.assertEqual(len(result['indices']), expected)
            for key, values in groups.items():
                actual = result['by_connection'][key]
                self.assertTrue(set(actual) <= set(values))
                if values:
                    self.assertTrue({values[0], values[-1]} <= set(actual))

    def test_invalid_owners_rejected(self):
        for groups in ({'a': [0, 1], 'b': [1, 2]}, {'a': [2, 1]}, {'a': [True]}, {'a': []}):
            with self.assertRaises(ValueError):
                select_parent_packets(groups)


class SchedulesTest(unittest.TestCase):
    def test_all_registered_training_shapes(self):
        for protocols in (1, 4):
            for repetitions in (2, 3):
                rows = fixture(protocols, repetitions)
                for scheduler, batch_size, batches_per_epoch in (
                    (stage_a_schedule, 30*repetitions, protocols),
                    (stage_b_schedule, 30, protocols*repetitions),
                ):
                    batches = scheduler(rows, 943, epochs=3)
                    self.assertEqual(len(batches), 3*batches_per_epoch)
                    self.assertEqual(batches, scheduler(rows, 943, epochs=3))
                    for epoch in range(3):
                        selected = [i for batch in batches if batch['epoch'] == epoch for i in batch['indices']]
                        self.assertEqual(Counter(selected), Counter(range(len(rows))))
                    for batch in batches:
                        self.assertEqual(len(batch['indices']), batch_size)
                        self.assertEqual(batch['mass_multiplier'], batches_per_epoch)
                        if scheduler == stage_a_schedule:
                            for i, j in enumerate(batch['donor_index']):
                                a, b = (rows[batch['indices'][k]] for k in (i, j))
                                self.assertNotEqual(a['session_id'], b['session_id'])
                                self.assertEqual((a['content_id'], a['protocol']), (b['content_id'], b['protocol']))

    def test_epoch_risk_and_mass_conservation(self):
        from eval.proxytracer_stage1.splits import weights
        rows = fixture(4, 3)
        for label, classes in (('url', sorted({r['content_id'] for r in rows})),
                               ('domain', sorted({r['domain'] for r in rows}))):
            _, mass = weights(rows, classes, label)
            objective = sum(w*(i+1)**2 for i, w in enumerate(mass))
            for scheduler in (stage_a_schedule, stage_b_schedule):
                batches = scheduler(rows, 876)
                values = []
                for batch in batches:
                    bmass = [mass[i]*batch['mass_multiplier'] for i in batch['indices']]
                    self.assertAlmostEqual(sum(bmass), 1., places=12)
                    values.append(sum(w*(i+1)**2 for i, w in zip(batch['indices'], bmass)))
                self.assertAlmostEqual(sum(values)/len(values), objective, places=8)

    def test_no_global_random_changes_and_incomplete_roster_refused(self):
        before = random.getstate()
        stage_a_schedule(fixture(), 7)
        stage_b_schedule(fixture(), 8)
        self.assertEqual(before, random.getstate())
        with self.assertRaises(ValueError):
            stage_a_schedule(fixture()[:-1], 1)


class ReadCapabilityTest(unittest.TestCase):
    def test_every_arm_side_split_and_seal(self):
        for arm in ARMS:
            for sealed in (False, True):
                cap = ReadCapability(arm, ('train',), ('val',), ('test',), sealed)
                for split, member in (('train', 'train'), ('validation', 'val'), ('test', 'test')):
                    for side in ('pre', 'post'):
                        allowed = (side == 'post' and (split != 'test' or sealed)) or (
                            side == 'pre' and split == 'train' and arm in PRE_ARMS)
                        if allowed:
                            self.assertTrue(require_read(cap, arm=arm, side=side, session_id=member, split=split)['passed'])
                        else:
                            with self.assertRaises(ValueError):
                                require_read(cap, arm=arm, side=side, session_id=member, split=split)

    def test_forged_arm_parent_split_and_overlap(self):
        cap = ReadCapability('Full-SUP', ('train',), ('val',), ('test',), True)
        for kwargs in (dict(arm='Full-P', side='pre', session_id='train', split='train'),
                       dict(arm='Full-SUP', side='post', session_id='test', split='train'),
                       dict(arm='Full-SUP', side='post', session_id='unknown', split='test')):
            with self.assertRaises(ValueError):
                require_read(cap, **kwargs)
        with self.assertRaises(ValueError):
            ReadCapability('Full-P', ('same',), ('same',))


class ObservedMaskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Preserve the project's native-library import ordering in fresh workers.
        import pandas  # noqa: F401
        import pyarrow  # noqa: F401
        import torch
        cls.torch = torch

    def _check(self, device):
        torch = self.torch
        names = ('ip.len', 'tcp.flags', 'tls.record.length', 'tls.handshake.type')
        fields = {'ip': ('ip.len',), 'tcp_core': ('tcp.flags',),
                  'tls_record': ('tls.record.length',), 'tls_handshake': ('tls.handshake.type',)}
        observed = torch.tensor([[1, 1, 0, 0], [1, 0, 1, 1], [0, 1, 0, 0]], device=device, dtype=torch.bool)
        original = observed.clone()
        rng_before = torch.random.get_rng_state().clone()
        cuda_before = torch.cuda.get_rng_state(device).clone() if device != 'cpu' else None
        result = make_ssl_masks(observed, names, fields, seed=731, view_id=0, probability=1.)
        mask = result['field_mask']
        self.assertTrue(torch.equal(observed, original))
        self.assertFalse(bool((mask & ~observed).any()))
        self.assertTrue(bool((observed[:, :2] & ~mask[:, :2]).any(1).all()))
        self.assertTrue(torch.equal(mask, make_ssl_masks(observed, names, fields, seed=731, view_id=0, probability=1.)['field_mask']))
        self.assertTrue(torch.equal(rng_before, torch.random.get_rng_state()))
        if cuda_before is not None:
            self.assertTrue(torch.equal(cuda_before, torch.cuda.get_rng_state(device)))
        for expert, columns in fields.items():
            data = attach_expert_mask(SimpleNamespace(), result['expert_masks'][expert])
            self.assertEqual(data.ssl_field_mask_names, list(columns))
            self.assertEqual(tuple(data.ssl_field_mask.shape), (3, 1))
            subset = attach_expert_mask(SimpleNamespace(), result['expert_masks'][expert],
                                        torch.tensor([2, 0], device=device))
            self.assertTrue(torch.equal(subset.ssl_field_mask, data.ssl_field_mask[[2, 0]]))
        # Distinct views remain independently reproducible at the registered 15%.
        large = torch.ones((512, 4), device=device, dtype=torch.bool)
        a = make_ssl_masks(large, names, fields, seed=731, view_id=1)['field_mask']
        b = make_ssl_masks(large, names, fields, seed=731, view_id=2)['field_mask']
        self.assertFalse(torch.equal(a, b))
        self.assertTrue(torch.equal(a, make_ssl_masks(large, names, fields, seed=731, view_id=1)['field_mask']))
        self.assertGreater(float(a.float().mean()), .10)
        self.assertLess(float(a.float().mean()), .20)

    def test_cpu_and_cuda_mask_contract(self):
        self._check('cpu')
        if self.torch.cuda.is_available():
            self._check('cuda:0')

    def test_no_observed_base_field_refused(self):
        torch = self.torch
        with self.assertRaises(ValueError):
            make_ssl_masks(torch.tensor([[False, True]]), ('ip.len', 'tls.record.length'),
                           {'ip': ('ip.len',), 'tls_record': ('tls.record.length',)}, seed=1, view_id=0)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__, fromlist=['*']))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError('PTT synthetic data contract failed')
    return dict(passed=True, tests=result.testsRun, synthetic_only=True, captures_read=0,
                real_data_read=0, training_runs=0,
                cuda_masks_checked=ObservedMaskTest.torch.cuda.is_available())


if __name__ == '__main__':
    import json
    print(json.dumps(run(), sort_keys=True))
