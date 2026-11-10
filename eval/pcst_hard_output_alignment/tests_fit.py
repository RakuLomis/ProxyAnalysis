"""Check the original optimizer replay and the added fit gradient on synthetic atoms."""

import unittest
from unittest.mock import patch

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.paired_conditional_spectral_transport_pcst1 import transport
from eval.pcst_connection_crps_audit.tests_diagnostics import _frozen_codec

from . import fit


@unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
class FitTests(unittest.TestCase):
    def setUp(self):
        self.codec = _frozen_codec()
        generator = torch.Generator().manual_seed(20261106)
        self.parent = torch.tensor([0, 1, 0, 0, 1, 1, 2, 2, 3, 3, 3, 4], device='cuda')
        self.content = torch.tensor([0, 0, 1, 1, 2], device='cuda')
        latent = .3 * torch.randn(12, 12, generator=generator, dtype=torch.float64).cuda() + 1.
        latent[:, (1, 6)] = 0.
        pre_atoms = self.codec.decode(latent)[0]
        self.pre = self.codec.encode(pre_atoms)
        self.post_atoms = self.codec.decode(latent + .42)[0]
        self.post = self.codec.encode(self.post_atoms)
        self.context = transport.context_from_atoms(pre_atoms, self.parent)

    def _candidate(self, arm):
        return fit.fit(self.pre, self.post, self.post_atoms, self.context, self.parent,
                       self.content, self.codec, steps=3, synthetic=True, arm=arm)

    def test_zero_weight_replays_both_original_fits_bitwise(self):
        for arm in ('P', 'Perm'):
            with self.subTest(arm=arm):
                base, original = transport.fit(self.pre, self.post, self.context, self.parent,
                                               self.content, steps=3, synthetic=True, arm=arm)
                with patch.object(fit, 'PHYSICAL_WEIGHT', 0.):
                    replay, audit = self._candidate(arm)
                self.assertEqual(set(base.state_dict()), set(replay.state_dict()))
                for key, value in base.state_dict().items():
                    self.assertTrue(torch.equal(value, replay.state_dict()[key]), key)
                for point in ('initial', 'final'):
                    self.assertEqual(original[point]['objective'], audit[point]['objective'])
                    self.assertEqual(original[point]['terms'], audit[point]['terms'])

    def test_fixed_positive_weight_uses_both_gradients_and_shared_c9_scale(self):
        model, paired = self._candidate('P')
        other, permuted = self._candidate('Perm')
        self.assertEqual(paired['physical_weight'], .25)
        self.assertEqual(paired['physical_scales'], permuted['physical_scales'])
        self.assertEqual(paired['training_draw_seed'], permuted['training_draw_seed'])
        self.assertEqual(paired['reassigned_connections'], 0)
        self.assertEqual(permuted['reassigned_connections'], 11)
        self.assertFalse(torch.equal(model.output.weight, other.output.weight))
        for audit in (paired, permuted):
            for point in ('initial', 'final'):
                gradient = audit[point]['gradients']
                self.assertGreater(gradient['spectral_with_l2_norm'], 0.)
                self.assertGreater(gradient['physical_surrogate_norm'], 0.)
                self.assertLessEqual(gradient['gradient_additivity_max_abs'], 1e-10)


if __name__ == '__main__':
    unittest.main()
