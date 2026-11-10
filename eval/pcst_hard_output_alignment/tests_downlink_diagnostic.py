"""Synthetic, CPU-only tests for margin decomposition and T/S comparison."""
import unittest
from unittest.mock import patch

import torch

from .downlink_diagnostic import Witness, _margin_metrics, _witnesses


class MarginTest(unittest.TestCase):
    def test_exact_paired_scores_and_three_block_margin_delta(self):
        scale = torch.ones(167, dtype=torch.float64)
        weight = torch.zeros((6, 167), dtype=torch.float64)
        weight[0, [0, 96, 107]] = 1
        bias = torch.tensor([0., 2., 1., -1., -1., -1.], dtype=torch.float64)
        witness = Witness(scale * 0, scale, weight, bias, {})
        truth = torch.zeros((2, 167), dtype=torch.float64)
        draws = truth[:, None].expand(-1, 4, -1).clone()
        draws[..., [0, 96, 107]] = torch.tensor([1., 2., 3.], dtype=torch.float64)
        score = _margin_metrics(witness, draws, truth, 0, [1, 2], True)
        self.assertEqual(score['fixed_rival_margin_delta'], 6.)
        for block, expected in [('H96', 1.), ('T11', 2.), ('Q60', 3.)]:
            self.assertEqual(score['blocks'][block], expected)
        for comparison in ['six_class', 'vs_calibrated']:
            self.assertEqual(score[comparison]['generated_mean'], 4.)
            self.assertEqual(score[comparison]['truth_mean'], -2.)
            self.assertEqual(score[comparison]['generated_nonpositive'], 0.)
            self.assertEqual(score[comparison]['truth_nonpositive'], 1.)
            self.assertEqual(score[comparison]['margin_crps'], 6.)

    def test_s_is_distributional_and_invariant_to_different_parent_order(self):
        scale = torch.ones(167, dtype=torch.float64)
        weight = torch.zeros((6, 167), dtype=torch.float64)
        weight[0, 0] = 1.
        witness = Witness(scale * 0, scale, weight, scale[:6] * 0, {})
        truth = torch.zeros((2, 167), dtype=torch.float64)
        truth[:, 0] = torch.tensor([-1., 1.], dtype=torch.float64)
        draws = truth.flip(0)[:, None].expand(-1, 4, -1).clone()
        t = _margin_metrics(witness, draws, truth, 0, [1, 2], True)
        s = _margin_metrics(witness, draws.repeat(2, 1, 1), truth, 0, [1, 2], False)
        self.assertEqual(t['vs_calibrated']['margin_crps'], 2.)
        self.assertEqual(s['vs_calibrated']['margin_crps'], .5)
        self.assertEqual(s['vs_calibrated']['mean_abs_center_error'], 0.)

    def test_witness_contents_are_decided_before_score_and_exclude_scored_content(self):
        all_contents = [str(i) for i in range(18)]
        role = dict(train_contents=all_contents)
        held = ['0', '1', '2']
        target = 'eval.pcst_hard_output_alignment.downlink_diagnostic._fit_witness'
        with patch(target, side_effect=lambda _role, train, *_: train) as fit:
            models, count = _witnesses(role, dict(scheme='MIX', held=held), None, None)
            self.assertEqual(count, 1)
            self.assertEqual(fit.call_count, 1)
            self.assertTrue(all(set(model) == set(all_contents) - set(held) for model in models.values()))
        with patch(target, side_effect=lambda _role, train, *_: train) as fit:
            models, count = _witnesses(role, dict(scheme='LOBO', held=held), None, None)
            self.assertEqual(count, 3)
            self.assertEqual(fit.call_count, 3)
            self.assertTrue(all(set(model) == set(all_contents) - {scored} for scored, model in models.items()))


if __name__ == '__main__':
    unittest.main()
