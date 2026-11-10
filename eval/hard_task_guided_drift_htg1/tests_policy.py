"""Finite policy scheduling, fallback, and numerical glue on generated inputs."""

import unittest
from unittest.mock import patch

import torch

from eval.kernel_transfer_analysis_kta1 import convex_head
from . import feedback, material, policy
from .tests_feedback import role


def scope(data, *, neutral=True):
    base = data.x.new_full((1, 3), 1./3.)
    features = data.x.new_zeros((1, 3, 8))
    features[0, :, 0] = data.x.new_tensor([-1., 0., 1.])
    target = data.x.new_ones((1, 3)) if neutral else data.x.new_tensor([[.1, 1., 2.]])
    terms = material.EnergyTerms(target, data.x.new_zeros((1, 3, 3)), data.x.new_ones(1))
    return policy.Scope(data, terms, base, features)


@unittest.skipUnless(torch.cuda.is_available(), 'HTG1 policy numerical test requires CUDA')
class PolicyTests(unittest.TestCase):
    def test_real_cuda_inner_solver_for_synthetic_group(self):
        data = role()
        scopes = [scope(data, neutral=False)]*6
        result = policy.fit_policy(scopes, convex_head, synthetic=True)
        physical, task = result.audit['physical'], result.audit['task']
        self.assertTrue(result.audit['passed'])
        self.assertLess(physical['final_score'], physical['initial_score'])
        self.assertLessEqual(task['final_physical_score'], task['physical_ceiling'])
        self.assertLessEqual(task['lr_fits'], 42)
        self.assertEqual(task['lr_points']*6, task['lr_fits'])
        self.assertLessEqual(task['final_task_risk'], task['initial_task_risk'])
        self.assertTrue(all(audit['max_gradient'] <= feedback.FINE_GRADIENT_MAX
                            for endpoint in task['endpoints'] for audit in endpoint['roles']))

    def test_accepted_trial_reused_as_next_center(self):
        data = role()
        scopes = [scope(data)]*6

        def evaluate_group(roles, eta, head, **kwargs):
            value = 1. - .1*float(eta[0])
            result = feedback.Evaluation(value, None, {'tag': eta.clone()}, {'fine': True})
            return value, None, [result]*len(roles)

        def derivative(scopes, eta, points, *args):
            self.assertTrue(all(torch.equal(eta, p.state['tag']) for p in points))
            result = torch.zeros_like(eta)
            result[0] = -.1
            return result, []

        with patch.object(feedback, 'evaluate_group', side_effect=evaluate_group) as fits, \
                patch.object(policy, '_current_derivative', side_effect=derivative):
            result = policy.fit_policy(scopes, None, synthetic=True)
        self.assertEqual(result.audit['task']['accepted_updates'], 3)
        self.assertEqual(fits.call_count, 4)
        self.assertEqual(result.audit['task']['lr_fits'], 24)
        self.assertEqual(result.task_eta[0], 1.5)

    def test_zero_energy_ceiling_rejects_without_refit(self):
        data = role()
        scopes = [scope(data)]*6
        answer = feedback.Evaluation(1., None, {}, {})
        with patch.object(policy, '_physical', side_effect=lambda _, eta: eta.square().sum()), \
                patch.object(policy, '_current_derivative', return_value=(data.x.new_ones(8), [])), \
                patch.object(feedback, 'evaluate_group', return_value=(1., None, [answer]*6)) as fits:
            result = policy.fit_policy(scopes, None, synthetic=True)
        self.assertTrue(result.audit['task']['exact_physical_fallback'])
        self.assertEqual(result.audit['task']['physical_ceiling'], 0.)
        self.assertTrue(torch.equal(result.physical_eta, result.task_eta))
        self.assertEqual(fits.call_count, 1)
        self.assertEqual([r['reason'] for r in result.audit['task']['trace'][0]['proposals']],
                         ['physical_guard', 'physical_guard'])


if __name__ == '__main__':
    unittest.main()
