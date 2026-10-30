"""Synthetic-only unit checks: no package/query reads and no fitted models."""
import unittest
from unittest import mock
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import learning
import numeric
from probability_scores import (crps, energy_score, empirical_quantiles,
                                score_representation, variance_covariance,
                                task_distortion)


def fake_tensor(x, dtype=torch.float64):
    return torch.as_tensor(np.asarray(x), dtype=dtype)


def fake_cohort(protocols, contents_per_class=3, repeats=4, missing=()):
    rows = []
    for p in protocols:
        for y, label in enumerate(learning.LABELS):
            if y in missing:
                continue
            for c in range(contents_per_class):
                for r in range(repeats):
                    rows.append(dict(protocol=p, content_id=f'{y}-{c}', label_id=label,
                                     visit_token=f'{p}-{y}-{c}-{r}'))
    return pd.DataFrame(rows)


class LearningSyntheticTests(unittest.TestCase):
    def test_equal_class_mass_outer_and_source(self):
        for protocols, contents in [(['s1', 's2', 's3'], 4), (['s1', 's2'], 3)]:
            source = fake_cohort(protocols, contents)
            cp = fake_cohort(['c'], contents, missing=(2, 4))
            with mock.patch.object(learning, 'tensor', fake_tensor):
                mass, y = learning.weights(source, cp, [2, 4])
            self.assertAlmostEqual(float(mass.sum()), 1., places=14)
            self.assertLess(float((F.one_hot(y, 6).to(mass.dtype).T@mass-1/6).abs().max()), 1e-14)
            n = len(source)
            for views in (1, 8):
                new_mass = torch.cat([mass[:n], .9*mass[n:2*n],
                                      (.1*mass[:n]/views).repeat_interleave(views), mass[2*n:]])
                new_y = torch.cat([y[:n], y[n:2*n], y[:n].repeat_interleave(views), y[2*n:]])
                self.assertAlmostEqual(float(new_mass.sum()), 1., places=14)
                self.assertLess(float((F.one_hot(new_y, 6).to(new_mass.dtype).T@new_mass-1/6).abs().max()), 1e-14)

    def test_M_view_objective_is_not_CE_of_mean_input(self):
        x = torch.tensor([[-2.], [2.]], dtype=torch.float64)
        logits = torch.cat([x, torch.zeros((2, 5), dtype=x.dtype)], 1)
        repeated_risk = F.cross_entropy(logits, torch.zeros(2, dtype=torch.long))
        risk_of_mean = F.cross_entropy(logits.mean(0, keepdim=True), torch.zeros(1, dtype=torch.long))
        self.assertGreater(float(repeated_risk), float(risk_of_mean))

    def test_original_objective_gradient_replay_cpu_synthetic(self):
        gen = torch.Generator().manual_seed(123)
        x = torch.randn((24, 7), generator=gen, dtype=torch.float64)
        y = torch.arange(24)%6
        mass = torch.full((24,), 1/24, dtype=torch.float64)
        theta = torch.randn((6, 8), generator=gen, dtype=torch.float64)*.1
        value, grad, log = numeric.audit(theta, x, y, mass, 4.)
        self.assertTrue(torch.isfinite(value))
        self.assertEqual(grad.shape, theta.shape)
        self.assertLess(log['objective_replay_error'], 1e-12)
        self.assertLess(log['gradient_replay_error'], 1e-12)

    def test_NR2_policy_unchanged(self):
        self.assertEqual(numeric.POLICY['max_iter'], 4000)
        self.assertEqual(numeric.POLICY['max_eval'], 20000)
        self.assertEqual(numeric.POLICY['lbfgs_phase_updates'], 1024)
        self.assertEqual(numeric.POLICY['newton_max_updates'], 32)
        self.assertEqual(numeric.POLICY['original_gradient_max'], 1e-5)

    def test_generated_alignment_uses_source_pre_not_source_post_order(self):
        pre = fake_cohort(['s1', 's2'], 1, repeats=1).sample(frac=1., random_state=1).reset_index(drop=True)
        rows = []
        for i, row in pre.iterrows():
            for view in range(8):
                r = row.to_dict()
                r.update(view=view)
                r.update({c: i*10+view for c in learning.columns('Z167-POS')})
                rows.append(r)
        d = pd.DataFrame(rows).sample(frac=1., random_state=7).reset_index(drop=True)
        meta = dict(sha256='synthetic', task_id='synthetic', method='CC-P-V', rows=len(d), M=8)
        with mock.patch.object(learning, 'read', return_value=meta), \
             mock.patch.object(learning, 'checked'), \
             mock.patch.object(learning.pd, 'read_parquet', return_value=d):
            aligned, m = learning._generated({'id': 'synthetic'}, 'CC-P-V', pre, 'Z167-POS')
        self.assertEqual(m, 8)
        np.testing.assert_array_equal(aligned.visit_token, np.repeat(pre.visit_token, 8))
        np.testing.assert_array_equal(aligned.view, np.tile(np.arange(8), len(pre)))
        np.testing.assert_array_equal(aligned[learning.columns('Z167-POS')[0]],
                                      np.repeat(np.arange(len(pre))*10, 8)+np.tile(np.arange(8), len(pre)))


class ProbabilitySyntheticTests(unittest.TestCase):
    def test_CRPS_is_M_squared_not_fair_U_statistic(self):
        x = torch.tensor([[0.], [2.]], dtype=torch.float64)
        y = torch.tensor([1.], dtype=torch.float64)
        self.assertAlmostEqual(float(crps(x, y)[0]), .5, places=14)
        self.assertAlmostEqual(float(energy_score(x, y)), .5, places=14)

    def test_crps_sorted_formula_matches_explicit_pairs(self):
        gen = torch.Generator().manual_seed(111)
        x = torch.randn((8, 17), generator=gen, dtype=torch.float64)
        y = torch.randn((17,), generator=gen, dtype=torch.float64)
        direct = (x-y).abs().mean(0)-.5*(x[:, None]-x[None]).abs().mean((0, 1))
        self.assertLess(float((crps(x, y)-direct).abs().max()), 1e-14)

    def test_degenerate_distribution_and_blocks(self):
        x = np.zeros((8, 167))
        y = np.ones(167)
        result = score_representation(x, y, np.ones(167))
        for b in ('ALL167', 'H96', 'T11', 'Q60'):
            self.assertAlmostEqual(result[b]['energy'], 1., places=14)
            self.assertAlmostEqual(result[b]['crps_mean_standardized'], 1., places=14)
            self.assertEqual(result[b]['coverage']['90']['coverage'], 0.)

    def test_generalized_inverse_and_covariance(self):
        x = np.array([[0., 4.], [0., 2.], [3., 3.], [6., 1.]])
        q = empirical_quantiles(x, [.25, .5, 1.]).numpy()
        np.testing.assert_array_equal(q, [[0., 1.], [0., 2.], [6., 4.]])
        c = variance_covariance(x)
        np.testing.assert_allclose(c['covariance'], np.cov(x.T, bias=True), atol=1e-14)

    def test_probe_no_label_and_exact_repeated_truth(self):
        real = np.array([1., -.2, .1, .5, -.3, .4])
        draws = np.tile(real, (8, 1))
        raw = task_distortion(real, draws)
        self.assertNotIn('expected_CE', raw)
        result = task_distortion(real, draws, 0)
        self.assertAlmostEqual(result['signed_CE_gap'], 0., places=14)
        self.assertAlmostEqual(result['margin_MSE'], 0., places=14)

    def test_invalid_scale_and_nonfinite_fail(self):
        with self.assertRaises(ValueError):
            energy_score([[1., 2.]], [1., 2.], [1., 0.])
        with self.assertRaises(ValueError):
            crps([[np.nan]], [0.])


if __name__ == '__main__':
    unittest.main()
