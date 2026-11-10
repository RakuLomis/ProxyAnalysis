"""Synthetic checks for weighted physical coverage and tail summaries."""
from types import SimpleNamespace
import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import assessment
from . import full_distribution_details as detail


class DistributionDetailsTests(unittest.TestCase):
    def test_equal_parent_weight_and_forecast_tail(self):
        truth_values = torch.zeros(3, 12, dtype=torch.float64)
        side = SimpleNamespace(values=truth_values, keys=('a', 'b'), parent=torch.tensor([0, 0, 1]),
                               parent_content=torch.tensor([0, 0]))

        def cloud(values):
            draws = torch.tensor(values, dtype=torch.float64).view(1, 3, 1).expand(4, 3, 12)
            return SimpleNamespace(atoms=draws)

        old = cloud((1., 1., 1.))
        restored = SimpleNamespace(truth=side, groups=side, clouds=dict.fromkeys(assessment.FROZEN_ARMS, old),
                                   raw_scale=torch.full((12,), 2., dtype=torch.float64), content_names={0: 'c'},
                                   proof=dict(role_id='r', scope_id='synthetic', split=dict(scheme='LOBO', slot=0)))
        arms = dict(zip(assessment.NEW_ARMS, (cloud((0., 2., 20.)), old)))
        result = detail.detail(restored, arms, synthetic=True)
        arm = next(r for r in result['rows'] if r['arm'] == assessment.NEW_ARMS[0])
        values = arm['axes']['W_up']
        self.assertEqual(values['weighted_median_crps_raw'], 2.)
        self.assertEqual(values['weighted_median_crps_std'], 1.)
        self.assertEqual(values['forecast_p95_raw'], 20.)
        self.assertEqual(values['forecast_p99_raw'], 20.)
        self.assertEqual(values['coverage50'], .25)
        self.assertEqual(values['coverage90'], .25)
        self.assertAlmostEqual(values['top_1pct_crps_share'], .01*20/10.5)
        self.assertAlmostEqual(values['top_5pct_crps_share'], .05*20/10.5)
        self.assertAlmostEqual(values['largest_connection_crps_share'], 10/10.5)
        self.assertEqual(result['contrasts'][0]['axes']['W_up'],
                         dict(better_weight=.25, equal_weight=0., worse_weight=.75))
        self.assertEqual(result['contrasts'][0]['mean_standardized_across_axes']['worse_weight'], .75)
        self.assertEqual(len(detail.summarize([result])), 10)
        with self.assertRaisesRegex(ValueError, 'distinct distribution-summary rows'):
            detail.summarize([result, result])

    def test_central_cover_matches_per_connection_draws(self):
        value = torch.tensor([[0.], [1.], [2.], [100.]], dtype=torch.float64)
        q = detail._weighted_quantiles(value, value.new_full((4,), .25), (.5, .95, .99))
        torch.testing.assert_close(q.flatten(), value.new_tensor((1., 100., 100.)))
        self.assertEqual(detail._tail_shares(value*0, value.new_full((4,), .25), (.01, .05)).sum(), 0.)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA deterministic replay')
    def test_weighted_quantiles_and_tail_with_cuda_determinism(self):
        values = torch.tensor([[7., 1.], [2., 10.], [50., 7.], [4., 2.]], dtype=torch.float64)
        mass = values.new_tensor((.1, .2, .5, .2))
        prior = torch.are_deterministic_algorithms_enabled()
        torch.use_deterministic_algorithms(True)
        try:
            for fn, args in ((detail._weighted_quantiles, (.5, .95, .99)),
                             (detail._tail_shares, (.01, .05))):
                cpu = fn(values, mass, args)
                cuda = fn(values.cuda(), mass.cuda(), args).cpu()
                torch.testing.assert_close(cpu, cuda, atol=1e-14, rtol=1e-14)
        finally:
            torch.use_deterministic_algorithms(prior)


if __name__ == '__main__':
    unittest.main()
