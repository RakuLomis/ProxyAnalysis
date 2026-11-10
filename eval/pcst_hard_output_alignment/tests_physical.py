"""Synthetic checks for the PCST2 training loss and its physical forward path."""

import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.pcst_connection_crps_audit.tests_diagnostics import _frozen_codec
from . import physical


class PhysicalTests(unittest.TestCase):
    def test_weighted_log_scale_and_constant_axis(self):
        atoms = torch.zeros(2, 12, dtype=torch.float64)
        atoms[:, 0] = torch.tensor([0., 3.])
        atoms[:, 5] = torch.tensor([1., 7.])
        mass = torch.tensor([.25, .75], dtype=torch.float64)
        result, scale = physical.target_log_scale(atoms, mass)
        variable_scale = torch.log(atoms.new_tensor(4.)) * (3. ** .5 / 4.)
        expected = torch.stack((variable_scale, atoms.new_tensor(1.), variable_scale))
        torch.testing.assert_close(scale, expected)
        torch.testing.assert_close(result * scale, torch.log1p(atoms[:, [0, 1, 5]]))

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_exact_forward_and_declared_hard_branch_gradient(self):
        codec = _frozen_codec()
        generator = torch.Generator(device='cuda').manual_seed(301)
        latent = torch.randn((2, 3, 3, 4, 12), device='cuda', dtype=torch.float64, generator=generator)
        hard, _ = codec.decode(latent.reshape(-1, 12))
        expected = hard.reshape_as(latent)[..., [0, 1, 5]]
        self.assertTrue(torch.equal(physical.decode_with_shadow(latent, codec), expected))

        # This draw has a unique zero up direction and an active packet up
        # direction. On down, both the packet and wire max operations tie.
        latent = torch.zeros(1, 12, device='cuda', dtype=torch.float64, requires_grad=True)
        physical.decode_with_shadow(latent, codec).sum().backward()
        expected_grad = latent.new_tensor([[0., 0., 0., 1.75, 0., 1.5, 0., 0., 1., .5, 1., 1.]])
        torch.testing.assert_close(latent.grad, expected_grad, rtol=0., atol=0.)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_finite_differences_of_fixed_branch_smooth_continuation(self):
        codec = _frozen_codec()
        latent = torch.zeros(12, device='cuda', dtype=torch.float64)
        latent[[3, 5, 9]] = latent.new_tensor([1.5, 4.5, 3.5]).log()
        latent.requires_grad_()
        hard, _ = codec.decode(latent.detach()[None])
        weights = latent.new_tensor([.2, .3, .5])

        def continuation(value):
            # At this fixed draw, the hard wire maximum selects packet-up
            # and unique-down. Evaluate the continuous local extension
            # independently of the straight-through implementation.
            d = value.exp() - latent.detach().exp()
            atoms = torch.stack((hard[0, 0] + d[8] + d[10], hard[0, 1] + d[3] + d[5] + d[11],
                                 hard[0, 5] + d[3] + d[5]))
            return weights @ torch.log1p(atoms)

        output = physical.decode_with_shadow(latent, codec)
        score = weights @ torch.log1p(output)
        score.backward()
        torch.testing.assert_close(score, continuation(latent.detach()), atol=0., rtol=0.)
        directions = torch.eye(12, dtype=latent.dtype, device=latent.device)
        for h in (1e-5, 1e-6):
            estimated = torch.stack([(continuation(latent.detach() + h * e)
                                      - continuation(latent.detach() - h * e)) / (2. * h) for e in directions])
            torch.testing.assert_close(latent.grad, estimated, atol=1e-8, rtol=1e-7)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_exact_mixture_weighted_crps_with_independent_draws(self):
        codec = _frozen_codec()
        device, dtype = 'cuda', torch.float64
        local = torch.Generator(device=device).manual_seed(481)
        centers = torch.randn((3, 3, 12), device=device, dtype=dtype, generator=local).requires_grad_()
        halfwidths = torch.full_like(centers, .35, requires_grad=True)
        mixture = centers.new_tensor([[.2, .3, .5], [.4, .1, .5]], requires_grad=True)
        parent = torch.tensor([1, 1, 0], device=device)
        atoms, _ = codec.decode(centers.detach()[:, 0])
        connection_mass = centers.new_tensor([.25, .25, .50])
        target, scale = physical.target_log_scale(atoms, connection_mass)
        draws = torch.Generator(device=device).manual_seed(359)
        result = physical.hard_log_crps(centers, halfwidths, mixture, parent, target, scale,
                                        connection_mass, codec, draws)

        noise = 2. * torch.rand((2, 3, 3, 4, 12), device=device, dtype=dtype,
                                generator=draws.manual_seed(359)) - 1.
        self.assertFalse(torch.equal(noise[0], noise[1]))
        latent = centers.detach()[None, :, :, None, :] + halfwidths.detach()[None, :, :, None, :] * noise
        exact, _ = codec.decode(latent.reshape(-1, 12))
        a, b = (torch.log1p(exact.reshape_as(latent)[..., [0, 1, 5]]) / scale).unbind(dim=0)
        weights = mixture.detach()[parent]
        expected = torch.zeros((), device=device, dtype=dtype)
        for n in range(3):
            for state in range(3):
                for j in range(4):
                    weight = connection_mass[n] * weights[n, state] / 8.
                    expected += weight * ((a[n, state, j] - target[n]).abs().mean()
                                          + (b[n, state, j] - target[n]).abs().mean())
                    for other_state in range(3):
                        expected -= weight * weights[n, other_state] * (
                            a[n, state, j] - b[n, other_state, j]
                        ).abs().mean()
        torch.testing.assert_close(result, expected, rtol=1e-14, atol=1e-14)
        result.backward()
        for parameter in (centers, halfwidths, mixture):
            self.assertTrue(torch.isfinite(parameter.grad).all().item())
            self.assertGreater(parameter.grad.abs().max().item(), 0.)


if __name__ == '__main__':
    unittest.main()
