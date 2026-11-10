"""Synthetic checks of hard Z167 replay, the equivariant gate and energy scoring."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
import pandas as pd
import pyarrow  # noqa: F401
import torch

from eval.paired_conditional_spectral_transport_pcst1 import post_features, spectrum, transport
from eval.pcst_connection_crps_audit.tests_diagnostics import _frozen_codec
from . import material as m


def _runtime():
    codec = _frozen_codec()
    root = Path(__file__).resolve().parents[1] / 'context_conditional_channel'
    features = ['W_up', 'W_down', 'U_up', 'U_down', 'P_up', 'P_down', 'E_up', 'E_down',
                'FR_packet_runs', 'R_unique_zero_runs']
    scope = dict(torch=torch, np=np, pd=pd, ATOMIC=list(post_features.ATOMIC),
                 FEATURES=features, require=spectrum.require, device=lambda: torch.device('cuda'),
                 tensor=lambda a: torch.as_tensor(np.asarray(a), device='cuda', dtype=torch.float64),
                 validate=codec.decode.__globals__['validate'])
    for name in ('representation.py', 'gpu_representation.py'):
        path = root/name
        source = ast.parse(path.read_text(encoding='utf-8-sig'))
        source.body = [node for node in source.body if not isinstance(node, ast.ImportFrom)]
        exec(compile(source, str(path), 'exec'), scope)
    return SimpleNamespace(modules=dict(codec=codec, gpu_representation=SimpleNamespace(
        summarize_views=scope['summarize_views'], replay=scope['replay'])))


class HardMaterialTests(unittest.TestCase):
    def test_zero_gate_is_exact_and_differentiable(self):
        rng = torch.Generator().manual_seed(82)
        base = torch.tensor([[.2, .3, .5], [.1, .6, .3]], dtype=torch.float64)
        features = torch.randn((2, 3, 8), dtype=base.dtype, generator=rng)
        eta = base.new_zeros(8, requires_grad=True)
        got = m.gate_probabilities(base, features, eta)
        self.assertTrue(torch.equal(got, base))
        expected_grad = base[0, 1] * (features[0, 1] - base[0] @ features[0]) * np.log(2.)
        torch.testing.assert_close(torch.autograd.grad(got[0, 1], eta)[0], expected_grad)
        eta = torch.arange(8, dtype=base.dtype) / 8.
        expected = (base.log() + np.log(2.) * (features @ eta).tanh()).softmax(-1)
        torch.testing.assert_close(m.gate_probabilities(base, features, eta), expected, atol=1e-14, rtol=0.)

    def test_equivariance_with_parent_specific_state_order_and_fixed_mass(self):
        rng = torch.Generator().manual_seed(321)
        base = torch.tensor([[.2, .3, .5], [.1, .6, .3]], dtype=torch.float64)
        descriptors = torch.randn((2, 3, 4), dtype=base.dtype, generator=rng)
        prior_log_count = base.new_tensor([-.2, 1.8])
        bank = m.HardBank(('p0', 'p1'), None, descriptors, base, prior_log_count, None, {})
        scale = base.new_tensor([.5, 2., 4., 1.5])
        eta = torch.arange(8, dtype=base.dtype) / 7.
        probabilities = m.gate_probabilities(base, m.gate_features(bank, scale), eta)
        perm = torch.tensor([[2, 0, 1], [1, 2, 0]])
        new_base = base.gather(1, perm)
        new_desc = descriptors.gather(1, perm[..., None].expand(-1, -1, 4))
        new_bank = m.HardBank(bank.keys, None, new_desc, new_base, prior_log_count, None, {})
        got = m.gate_probabilities(new_base, m.gate_features(new_bank, scale), eta)
        torch.testing.assert_close(got, probabilities.gather(1, perm), atol=1e-14, rtol=0.)
        parent_mass = base.new_tensor([.01, 1. / 30. - .01])
        row_mass = m.state_view_masses(probabilities, parent_mass)
        self.assertEqual(row_mass.shape, (2, 3, 8))
        torch.testing.assert_close(row_mass.sum((1, 2)), parent_mass, atol=1e-14, rtol=0.)

    def test_energy_score_against_direct_weighted_pairs(self):
        rng = torch.Generator().manual_seed(514)
        base = torch.tensor([[.2, .3, .5], [.1, .6, .3]], dtype=torch.float64)
        views = torch.randn((2, 3, 8, 167), dtype=base.dtype, generator=rng)
        truth = torch.randn((2, 167), dtype=base.dtype, generator=rng)
        bank = m.HardBank(('p0', 'p1'), views, None, base, None, None, {})
        scale = torch.linspace(.3, 2.7, 167, dtype=base.dtype)
        weights = base.new_tensor([.25, .75])
        terms = m.physical_terms(bank, truth, scale, weights)
        features = torch.randn((2, 3, 8), dtype=base.dtype, generator=rng)
        eta = torch.linspace(-.4, .3, 8, dtype=base.dtype).requires_grad_()
        probabilities = m.gate_probabilities(base, features, eta)
        got = m.physical_score(terms, probabilities)
        expected = base.new_zeros(())
        for idx in range(len(base)):
            flat = views[idx].reshape(24, 167)
            q = probabilities[idx].repeat_interleave(8) / 8.

            def distance(diff):
                normalized = (diff / scale).square().split((96, 11, 60), dim=-1)
                return torch.stack([part.mean(-1) for part in normalized]).mean(0).sqrt()

            absolute = q @ distance(flat - truth[idx])
            spread = (q[:, None] * q * distance(flat[:, None] - flat)).sum()
            expected += weights[idx] * (absolute - .5 * spread)
        torch.testing.assert_close(got, expected, atol=1e-14, rtol=0.)
        g, = torch.autograd.grad(got, eta, retain_graph=True)
        eg, = torch.autograd.grad(expected, eta)
        torch.testing.assert_close(g, eg, atol=1e-14, rtol=0.)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for original hard decoder and Z167')
    def test_exact_hard_bank_and_frozen_sampling_replay(self):
        runtime = _runtime()
        codec = runtime.modules['codec']
        latent = torch.randn((5, 12), device='cuda', dtype=torch.float64,
                             generator=torch.Generator(device='cuda').manual_seed(731))
        atoms, _ = codec.decode(latent)
        pre = pd.DataFrame(atoms.cpu().numpy(), columns=post_features.ATOMIC)
        pre['local_visit'] = ['p1', 'p0', 'p1', 'p0', 'p1']
        pre['content_token'] = ['c1', 'c0', 'c1', 'c0', 'c1']
        parents = post_features.grouped(pre, codec)
        encoded = spectrum.Coordinates(latent.new_zeros(12), latent.new_ones(12))
        context = spectrum.Coordinates(latent.new_zeros(3), latent.new_ones(3))
        model = transport.ConditionalTransport(encoded, context, spectrum.frequency_bank(latent.device), seed=115)
        bank = m.make_bank(model, parents, runtime, 306, keep_atoms=True)
        replay = m.make_bank(model, parents, runtime, 306, keep_atoms=True)
        self.assertEqual(bank.views.shape, (2, 3, 8, 167))
        self.assertTrue(torch.equal(bank.views, replay.views))
        self.assertTrue(torch.equal(bank.atoms, replay.atoms))
        self.assertFalse(bank.views.requires_grad)
        for rows in parents.groups:
            self.assertTrue(runtime.modules['gpu_representation'].replay(bank.atoms.flatten(0, 1)[:, rows])['passed'])
        raw, views, states, audit = m.sample_mixture(model, parents, runtime, bank.base_probabilities, 425, draws=8)
        old_latent, old_states = transport.sample(model, parents.encoded, parents.context, parents.parent, 8, 425)
        old_hard, _ = codec.decode(old_latent.reshape(-1, 12))
        self.assertTrue(torch.equal(raw, old_hard.reshape_as(raw)))
        self.assertTrue(torch.equal(states, old_states))
        self.assertEqual(views.shape, (2, 8, 167))
        self.assertEqual(audit['retry_count'], 0)
        descriptors = m.truth_descriptors(parents)
        spread = (descriptors[0] - descriptors[1]).abs() / 2.
        torch.testing.assert_close(m.fit_descriptor_scale(descriptors), torch.where(spread > 1e-12, spread, 1.))
        z167 = m.truth_views(parents, runtime)
        self.assertEqual(z167.shape, (2, 167))
        score = m.physical_score(m.physical_terms(bank, z167, m.fit_feature_scale(z167)),
                                 bank.base_probabilities)
        self.assertTrue(torch.isfinite(score).item())
        self.assertGreaterEqual(score.item(), 0.)


if __name__ == '__main__':
    unittest.main()
