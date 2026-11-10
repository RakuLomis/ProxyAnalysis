"""Synthetic equivalence tests for the 167-only HOA1 risk adapter."""
import unittest

import numpy as np
import pandas as pd
import pyarrow  # noqa: F401
import torch

from eval.paired_conditional_spectral_transport_pcst1 import risk_adapter
from eval.pseudo_target_rotation_ptv1 import risk_math as ptv

from .full_training import make_augmented


def _synthetic_materials():
    rng = np.random.default_rng(20261108)
    labels = {f'c{label}-{j}': name for label, name in enumerate(ptv.LABELS) for j in range(3)}
    missing = [0, 3]
    contents = list(labels)
    covered = [key for key, value in labels.items() if ptv.LABELS.index(value) not in missing]
    role = dict(id='source/synthetic/hoa1', kind='source', level='source',
                target='pt', query_deployment='pt', excluded_deployment='excluded',
                sources=['s0', 's1'], missing=missing, train_contents=contents,
                C_contents=covered, U_contents=[key for key in contents if key not in covered],
                validation_contents=[f'q{y}' for y in range(6)])

    def frame(protocols, keys, side):
        rows = []
        for protocol in protocols:
            for key in keys:
                for repetition in range(4):
                    values = rng.normal(size=167)
                    values[-1] = 7.
                    rows.append(dict(visit_token=f'{side}/{protocol}/{key}/{repetition}',
                                     protocol=protocol, content_id=key, label_id=labels[key],
                                     **dict(zip(ptv.POS, values))))
        return pd.DataFrame(rows)

    source = frame(role['sources'], contents, 'post')
    pre = frame(role['sources'], contents, 'pre').iloc[::-1].reset_index(drop=True)
    C = frame([role['target']], covered, 'post')
    return role, source, pre, C, rng


class FullTrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def test_167_risk_matches_old_adapter_under_both_row_policies(self):
        role, source, pre, C, rng = _synthetic_materials()
        fake_spectral = lambda frame: {key: torch.from_numpy(rng.uniform(-1., 1., 48))
                                       for key in frame.visit_token.astype(str)}
        source_cf, C_cf = fake_spectral(source), fake_spectral(C)
        views = {name: {key: torch.from_numpy(np.column_stack((rng.normal(size=(8, 167)),
                                                               rng.uniform(-1., 1., (8, 48)))))
                        for key in pre.visit_token.astype(str)} for name in risk_adapter.MATERIALS}
        for historical in (True, False):
            with self.subTest(historical=historical):
                role = dict(role, is_historical_direction=historical)
                base = ptv.baseline(role, source, C, source_pre=pre, device='cpu',
                                    canonical_order=not historical, synthetic=True, guard=lambda: None)
                if historical:
                    old_native = ptv.native_from_views(role, base, pre,
                                                        {key: arr[:, :167] for key, arr in views['K00P'].items()},
                                                        synthetic=True, guard=lambda: None)
                    frozen = base['canonical_S'], old_native, base['mu'], base['scale']
                    legacy_base, _ = risk_adapter._historical(role, source, C, pre, frozen, True)
                    base = legacy_base
                else:
                    frozen = None
                old = risk_adapter.build_risks(role, source, C, pre, source_cf, C_cf, views,
                                               baseline167=frozen, canonical_order=not historical,
                                               synthetic=True, guard=lambda: None)
                for material, arm in zip(risk_adapter.MATERIALS, risk_adapter.ARMS[1:]):
                    now = make_augmented(role, base, pre, {key: arr[:, :167] for key, arr in views[material].items()},
                                         synthetic=True, guard=lambda: None)
                    then = old[f'{arm}-167']
                    for key in ('x', 'y', 'mass', 'mu', 'scale', 'features'):
                        self.assertTrue(torch.equal(now[key], then[key]), key)
                    for key in ('risk_fingerprint', 'training_fingerprint', 'identity_fingerprint', 'members'):
                        self.assertEqual(now[key], then[key], key)
                    self.assertEqual(now['features'].shape, (1488, 0))
                    self.assertAlmostEqual(float(now['mass'][288:1440].sum()), 1/30, places=14)

    def test_missing_generated_parent_is_rejected(self):
        role, source, pre, C, _ = _synthetic_materials()
        base = ptv.baseline(role, source, C, source_pre=pre, device='cpu', synthetic=True, guard=lambda: None)
        one = torch.zeros((8, 167), dtype=torch.float64)
        views = {key: one for key in pre.visit_token.astype(str).tolist()[1:]}
        with self.assertRaisesRegex(RuntimeError, 'exact independent source-pre parent keys'):
            make_augmented(role, base, pre, views, synthetic=True, guard=lambda: None)
