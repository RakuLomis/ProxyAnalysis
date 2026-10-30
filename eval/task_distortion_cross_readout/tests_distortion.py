"""TD1 A synthetic algebra checks. No files, fitted models or query reads."""
import time
import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
import torch
from distortion import (ce_decomposition, inverse_quantile, visit_tail,
                        _method_tables, _weighted_global_tail, FEATURES, LOGITS)
from oracle import block_margins, oracle_eight, BLOCKS, scaled_equal


class DistortionAlgebraTests(unittest.TestCase):
    def setUp(self):
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')

    def tensor(self, value):
        return torch.as_tensor(np.asarray(value), device=self.device, dtype=torch.float64)

    def test_J_is_reverse_output_KL(self):
        generated = self.tensor([[[3., 1., -2., 0., .1, -.3], [-2., 2., 1., .3, -.2, 0.]]])
        real = self.tensor([[.2, .1, .5, -.3, .2, 0.]])
        out = ce_decomposition(real, generated, [2])
        lp = generated.log_softmax(-1)
        bar_lp = generated.mean(1).log_softmax(-1)
        reverse = (bar_lp.exp()[:, None]*(bar_lp[:, None]-lp)).sum(-1).mean(1)
        forward = (lp.exp()*(lp-bar_lp[:, None])).sum(-1).mean(1)
        self.assertLess(float((out['J']-reverse).abs().max()), 1e-12)
        self.assertGreater(float((forward-reverse).abs().max()), 1e-3)

    def test_mean_probability_is_not_mean_logit_probability(self):
        z = self.tensor([[[7., 0., 0., 0., 0., 0.], [-1., 2., 0., 0., 0., 0.]]])
        q = z.mean(1).softmax(-1)
        arithmetic = z.softmax(-1).mean(1)
        self.assertGreater(float((q-arithmetic).abs().max()), .1)

    def test_M1_and_repeated_relative_logits_have_zero_J(self):
        real = self.tensor([[.2, .1, .5, -.3, .2, 0.]])
        one = real[:, None, :]
        self.assertEqual(float(ce_decomposition(real, one, [0])['J']), 0.)
        repeated = one.repeat(1, 64, 1)
        self.assertLess(float(ce_decomposition(real, repeated, [0])['J'].abs().max()), 1e-14)

    def test_label_permutation_and_common_shift_invariances(self):
        rng = np.random.default_rng(11)
        real = self.tensor(rng.normal(size=(3, 6)))
        generated = self.tensor(rng.normal(size=(3, 64, 6)))
        out = ce_decomposition(real, generated, [0, 1, 2])
        other = ce_decomposition(real, generated.flip(1), [3, 4, 5])
        self.assertLess(float((out['J']-other['J']).abs().max()), 1e-13)
        shift = self.tensor(rng.normal(size=(3, 64, 1))*10_000)
        shifted = ce_decomposition(real+3333, generated+shift, [0, 1, 2])
        self.assertLess(float((out['J']-shifted['J']).abs().max()), 1e-10)
        self.assertLess(float((out['B']-shifted['B']).abs().max()), 1e-10)

    def test_negative_B_with_positive_J_is_retained(self):
        real = self.tensor([[0., 0., 0., 0., 0., 0.]])
        generated = self.tensor([[[12., 0., 0., 0., 0., 0.], [-8., 0., 0., 0., 0., 0.]]])
        out = ce_decomposition(real, generated, [0])
        self.assertLess(float(out['B']), 0.)
        self.assertGreater(float(out['J']), 0.)
        self.assertGreater(float(out['signed_CE_gap']), 0.)

    def test_extreme_logits_use_stable_CE_not_clipped_probabilities(self):
        real = self.tensor([[10_000., -10_000., 1., 2., 3., 4.]])
        generated = self.tensor([[[-10_000., 10_000., 1., 2., 3., 4.],
                                 [10_000., -10_000., 1., 2., 3., 4.]]])
        out = ce_decomposition(real, generated, [0])
        self.assertTrue(torch.isfinite(out['draw_CE']).all())
        self.assertGreater(float(out['draw_CE'].max()), 19_000.)
        self.assertEqual(float(out['true_probability'].min()), 0.)
        self.assertTrue(torch.isfinite(out['J_reverse_KL']).all())

    def test_inverse_CDF_P99_is_max_at_M64(self):
        q = inverse_quantile(self.tensor([np.arange(64)]))
        np.testing.assert_array_equal(q.cpu().numpy(), [[31., 57., 63.]])

    def test_tail_fractional_and_integer_masses(self):
        loss = self.tensor([np.arange(1, 65)])
        t1 = visit_tail(loss, alpha=.01)
        t5 = visit_tail(loss, alpha=.05)
        self.assertAlmostEqual(float(t1['numerator']), .64*64, places=12)
        self.assertAlmostEqual(float(t5['numerator']), 64+63+62+.2*61, places=12)
        self.assertEqual(t1['full_draws'], 0)
        self.assertAlmostEqual(t1['fractional_boundary_draw'], .64, places=14)
        self.assertAlmostEqual(visit_tail(loss, count=3)['empirical_mass'], 3/64, places=14)
        zeros = visit_tail(torch.zeros_like(loss), alpha=.01)
        self.assertTrue(bool(zeros['total_loss_zero']))
        self.assertTrue(bool(torch.isnan(zeros['contribution'])))

    def test_block_square_cross_terms_can_cancel_exactly(self):
        real = torch.zeros((2, 167), device=self.device, dtype=torch.float64)
        gen = real[:, None, :].repeat(1, 5, 1)
        gen[:, :, 0], gen[:, :, 96] = 1., -1.
        weight = torch.zeros((6, 167), device=self.device, dtype=torch.float64)
        weight[0, [0, 96]] = 1.
        result = block_margins(real, gen, weight, torch.ones_like(real[0]), [0, 0])
        self.assertTrue((result['cross_moments'][:, :, 0] < 0).all())
        self.assertEqual(float(result['square_error'].max()), 0.)
        self.assertEqual(tuple(result['effects'].shape), (2, 5, 5, 3))

    def test_eight_oracle_masks_and_saved_endpoints(self):
        rng = np.random.default_rng(47)
        real = self.tensor(rng.normal(size=(3, 167)))
        gen = self.tensor(rng.normal(size=(3, 8, 167)))
        weight = self.tensor(rng.normal(size=(6, 167))*.1)
        bias = self.tensor(rng.normal(size=6))
        mu = self.tensor(rng.normal(size=167))
        scale = self.tensor(rng.uniform(.5, 2., size=167))
        rz = (real-mu)/scale@weight.T+bias
        gz = ((gen-mu)/scale).reshape(-1, 167)@weight.T+bias
        gz = gz.reshape(3, 8, 6)
        out = oracle_eight(real, gen, weight, bias, mu, scale, [0, 1, 5], rz, gz)
        self.assertEqual(tuple(out['logits'].shape), (3, 8, 8, 6))
        for mask in range(8):
            mixed = real[:, None].repeat(1, 8, 1)
            for j, ix in enumerate(BLOCKS.values()):
                if mask & (1 << j):
                    mixed[:, :, ix] = gen[:, :, ix]
            expected = (mixed-mu)/scale@weight.T+bias
            scaled_equal(out['logits'][:, :, mask], expected)
        self.assertNotIn('hybrid_features', out)
        self.assertTrue(all(out['flags'].values()))

    def test_invalid_inputs_stop_not_clamp(self):
        with self.assertRaises(ValueError):
            ce_decomposition(self.tensor([[0.]*6]), self.tensor([[[np.nan]*6]]), [0])
        with self.assertRaises(ValueError):
            visit_tail(self.tensor([[0., -1.]]), alpha=.01)
        with self.assertRaises(ValueError):
            ce_decomposition(self.tensor([[0.]*6]), self.tensor([[[0.]*6]]), [.5])

    def test_table_shapes_on_synthetic_cache_without_file_reads(self):
        rng = np.random.default_rng(51)
        real = self.tensor(rng.normal(size=(2, 167)))
        generated = self.tensor(rng.normal(size=(2, 64, 167)))
        model = dict(weight=self.tensor(rng.normal(size=(6, 167))*.05),
                     bias=self.tensor(rng.normal(size=6)), mu=self.tensor(rng.normal(size=167)),
                     scale=self.tensor(rng.uniform(.5, 2., size=167)))
        rz = (real-model['mu'])/model['scale']@model['weight'].T+model['bias']
        gz = ((generated-model['mu'])/model['scale'])@model['weight'].T+model['bias']
        meta = pd.DataFrame(dict(visit_id=['a', 'b'], content_id=['c0', 'c1'], label_id=['y0', 'y2'],
                                 truth=[0, 2], subset=['C', 'U'], task_id=['synthetic']*2,
                                 role_target=['excluded']*2, query_deployment=['pseudo']*2,
                                 outer=[0]*2, group=['G0']*2, inner_index=[0]*2))
        raw = pd.DataFrame(real.cpu().numpy(), columns=FEATURES)
        real_logits = pd.DataFrame(rz.cpu().numpy(), columns=LOGITS)
        for method, m in [('CC-P-V', 64), ('Legacy-P0', 1)]:
            features = pd.DataFrame(generated[:, :m].cpu().numpy().reshape(-1, 167), columns=FEATURES)
            logits = pd.DataFrame(gz[:, :m].cpu().numpy().reshape(-1, 6), columns=LOGITS)
            for frame in [features, logits]:
                frame['visit_id'] = np.repeat(meta.visit_id.to_numpy(), m)
                frame['view'] = np.tile(np.arange(m), 2)
            cache = {'features': features, 'logits': logits}
            context = SimpleNamespace(old_frame=lambda path, purpose: cache[path].copy(),
                                      require=lambda ok, msg: self.assertTrue(bool(ok), msg),
                                      tensor=self.tensor)
            paths = {'features:'+method: 'features', 'logits:'+method: 'logits'}
            tables, audit = _method_tables(context, {'id': 'synthetic'}, method, paths,
                                            meta, raw, real_logits, model)
            self.assertEqual(len(tables['ce-decomposition-visits']), 2)
            self.assertEqual(len(tables['draw-task-scores']), 2*m)
            self.assertEqual(len(tables['block-margin-contributions']), 2*m*5)
            self.assertEqual(len(tables['block-cross-terms']), 10)
            self.assertEqual(len(tables['oracle-eight-combinations']), 16)
            self.assertEqual(len(tables['oracle-eight-draws']), 2*m*8)
            self.assertEqual(len(tables['tail-contributions']), 10 if m == 64 else 2)
            self.assertIn('all_real_logits', audit['oracle'])

    def test_global_tail_is_parent_weighted_not_a_new_sample_count(self):
        f = pd.DataFrame(dict(CE=[1., 3., 5., 7.], M=[2]*4,
                              task_id=['t']*4, visit_id=['a', 'a', 'b', 'b'], view=[0, 1, 0, 1],
                              content_id=['c0', 'c0', 'c1', 'c1'], query_deployment=['p']*4,
                              role_target=['q']*4))
        out = _weighted_global_tail(f, .25)
        self.assertEqual(out['parent_visit_mass'], 2.)
        self.assertAlmostEqual(out['loss_contribution'], 3.5/8, places=14)
        self.assertEqual(out['selected_role_visit_exposures'], 1)
        self.assertEqual(out['selected_unique_contents'], 1)


def run_tests():
    started = time.perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DistortionAlgebraTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError('TD1 A synthetic algebra checks failed')
    return dict(passed=True, tests=result.testsRun, seconds=time.perf_counter()-started,
                device='cuda:0' if torch.cuda.is_available() else 'cpu', dtype='float64',
                actual_data_reads=0, new_fits=0, source_query_reads=0)


if __name__ == '__main__':
    run_tests()
