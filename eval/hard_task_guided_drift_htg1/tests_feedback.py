"""Synthetic-only CUDA tests for the exact HTG1 solution derivative."""

import unittest

import torch

from eval.kernel_transfer_analysis_kta1 import convex_head as head
from .feedback import RoleRisk, evaluate, evaluate_group, finite_difference, FINE_GRADIENT_MAX


def role():
    generator = torch.Generator().manual_seed(1147)
    dtype, device = torch.float64, 'cuda'

    def normal(shape):
        return torch.randn(shape, generator=generator, dtype=dtype).to(device)*.2

    x, qx = normal((30, 167)), normal((18, 167))
    y = torch.arange(6, device=device).repeat_interleave(5)
    qy = torch.arange(6, device=device).repeat_interleave(3)
    qm = torch.where(qy < 2, 1./12, 1./24).to(dtype)
    qm = qm / qm.sum()
    context = normal((6, 3, 8))*2
    base = x.new_full((6, 2), .075)

    def mass(eta):
        state = ((context @ eta).tanh()*.6).softmax(1)/60
        return torch.cat((base, state), 1).flatten()

    return RoleRisk(x, y, mass, qx, qy, qm)


@unittest.skipUnless(torch.cuda.is_available(), 'HTG1 engineering requires CUDA')
class FeedbackTests(unittest.TestCase):
    def test_true_central_differences_at_two_points(self):
        data = role()
        direction = torch.arange(1, 9, device='cuda', dtype=torch.float64)
        for eta in (direction*0., direction*.04-.12):
            center = evaluate(data, eta, head, synthetic=True)
            result = finite_difference(data, eta, direction, head, center=center, synthetic=True)
            self.assertTrue(result['passed'], result)
            self.assertTrue(result['informative'], result)
            self.assertLessEqual(center.audit['max_gradient'], FINE_GRADIENT_MAX)
            self.assertLessEqual(center.audit['derivative']['mixed_replay_error'], 1e-10)
            self.assertEqual(center.audit['derivative']['hessian_size'], 6*167+5)

    def test_group_risk_and_score_only_path(self):
        data = role()
        eta = data.x.new_zeros(8)
        value, derivative, rows = evaluate_group([data], eta, head, synthetic=True)
        self.assertEqual(value, rows[0].value)
        self.assertTrue(torch.equal(derivative, rows[0].gradient))
        score_only = evaluate(data, eta, head, gradient=False, synthetic=True)
        self.assertEqual(value, score_only.value)
        self.assertIsNone(score_only.gradient)

    def test_differentiable_path_required(self):
        data = role()
        eta = data.x.new_zeros(8)
        fixed = data.mass_fn(eta)
        disconnected = RoleRisk(data.x, data.y, lambda _: fixed, data.query_x, data.query_y,
                                data.query_mass)
        with self.assertRaisesRegex(RuntimeError, 'no differentiable mass path'):
            evaluate(disconnected, eta, head, synthetic=True)


if __name__ == '__main__':
    unittest.main()
