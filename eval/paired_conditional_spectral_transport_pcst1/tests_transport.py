"""Independent synthetic checks for the continuous transport and fixed priors."""
import unittest

# Preserve the runtime's established native import order on Windows.
import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import losses, spectrum, transport


def tensor(values):
    return torch.tensor(values, dtype=torch.float64)


class TransportTests(unittest.TestCase):
    def test_uniform_characteristic_function(self):
        generator = torch.Generator().manual_seed(33)
        frequency = tensor([[0., 0.], [.8, -.5], [-.8, .5]])
        centers = tensor([[1.4, -.7], [-1.4, .7]])
        widths = tensor([[.4, .9], [.4, .9]])
        analytic = spectrum.uniform_cf(centers, widths, frequency)
        r = torch.rand(70000, 2, 2, dtype=torch.float64, generator=generator)
        simulated = spectrum.phase(centers + widths * (2. * r - 1.), frequency).mean(0)
        torch.testing.assert_close(analytic, simulated, rtol=0., atol=.004)
        torch.testing.assert_close(analytic[:, 0], torch.ones(2, dtype=torch.complex128))
        torch.testing.assert_close(analytic[:, 1], analytic[:, 2].conj())
        self.assertLessEqual(float(analytic.abs().max()), 1.)
        # A two-state mixture is different from the phase of its mean.
        self.assertGreater(float((analytic.mean(0) - spectrum.phase(centers.mean(0), frequency)).abs()[1]), .5)

    def test_parent_shared_state(self):
        # Both connections have identical marginal phases 0. Sharing a state
        # yields product 1, while independent state draws yield product 0.
        values = tensor([[[1.], [-1.]], [[1.], [-1.]]]).to(torch.complex128)
        membership = tensor([[1., 1.]])
        counts = torch.tensor([2])
        shared = losses.parent_moment(values, membership, counts).mean()
        independent = losses.parent_moment(values.mean(1), membership, counts).mean()
        self.assertEqual(float(shared), 1.)
        self.assertEqual(float(independent), 0.)

    def test_phase_joint_target_and_finite_difference(self):
        generator = torch.Generator().manual_seed(90)
        pre = torch.randn(5, 12, generator=generator, dtype=torch.float64)
        post = torch.randn(5, 12, generator=generator, dtype=torch.float64)
        parent = torch.tensor([0, 0, 1, 2, 2])
        content = torch.tensor([0, 0, 1])
        mass = spectrum.hierarchy(parent, content)
        torch.testing.assert_close(mass.connection_mass, tensor([.125, .125, .25, .25, .25]))
        torch.testing.assert_close(mass.paired_visit_mass, tensor([.5, 0., .5]))
        frequency = spectrum.frequency_bank(pre.device)
        target = losses.SpectralObjective.build(pre, post, post, parent, mass, frequency)
        perm = torch.tensor([1, 0, 2, 4, 3])
        changed = losses.SpectralObjective.build(pre, post[perm], post, parent, mass, frequency)
        self.assertTrue(torch.equal(target.parent_cf, changed.parent_cf))
        self.assertTrue(torch.equal(target.marginal, changed.marginal))
        self.assertGreater(float((target.joint - changed.joint).abs().max()), .1)
        centers = pre[:, None, :].expand(-1, 3, -1).clone()
        widths = torch.full_like(centers, .2)
        mix = torch.full((3, 3), 1. / 3., dtype=torch.float64)
        direction = torch.randn(centers.shape, generator=generator, dtype=torch.float64)

        def objective(step):
            return target.terms(centers + step * direction, widths, mix)

        point = tensor(0.).requires_grad_()
        autodiff = torch.autograd.functional.jacobian(objective, point)
        for epsilon in (1e-5, 1e-6):
            difference = (objective(epsilon) - objective(-epsilon)) / (2. * epsilon)
            torch.testing.assert_close(autodiff, difference, rtol=1e-7, atol=1e-8)
        if torch.cuda.is_available():
            device = 'cuda'
            gpu_mass = spectrum.hierarchy(parent.to(device), content.to(device))
            gpu = losses.SpectralObjective.build(pre.to(device), post.to(device), post.to(device),
                                                 parent.to(device), gpu_mass, frequency.to(device))
            torch.testing.assert_close(gpu.terms(centers.to(device), widths.to(device), mix.to(device)).cpu(),
                                       objective(0.), rtol=1e-11, atol=1e-13)

    def test_fit_permutation_and_checkpoint(self):
        generator = torch.Generator().manual_seed(20261106)
        pre = .3 * torch.randn(12, 12, generator=generator, dtype=torch.float64)
        post = pre + .25
        parent = torch.tensor([0, 1, 0, 0, 1, 1, 2, 2, 3, 3, 3, 4])
        content = torch.tensor([0, 0, 1, 1, 2])
        context = torch.arange(15, dtype=torch.float64).reshape(5, 3)
        model, report = transport.fit(pre, post, context, parent, content, steps=3, synthetic=True)
        shuffled, other = transport.fit(pre, post, context, parent, content, arm='Perm', steps=3, synthetic=True)
        self.assertEqual(report['reassigned_connections'], 0)
        self.assertEqual(other['reassigned_connections'], 11)
        self.assertEqual(other['singleton_visits'], 1)
        self.assertTrue(torch.equal(model.encoded_mean, shuffled.encoded_mean))
        self.assertTrue(torch.equal(model.encoded_scale, shuffled.encoded_scale))
        for name in ('marginal', 'parent'):
            self.assertEqual(report['initial']['terms'][name], other['initial']['terms'][name])
        views, state = transport.sample(model, pre, context, parent, 8, 7)
        loaded = transport.restore(model.state_dict(), synthetic=True)
        replay, replay_state = transport.sample(loaded, pre, context, parent, 8, 7)
        self.assertTrue(torch.equal(views, replay) and torch.equal(state, replay_state))
        self.assertEqual(views.shape, (8, 12, 12))
        self.assertEqual(state.shape, (8, 5))
        self.assertEqual(spectrum.visit_spectrum(views, model.coordinates, model.frequencies).shape, (8, 48))
        with self.assertRaisesRegex(ValueError, 'outside open safe support'):
            transport.sample(loaded, pre + 100., context, parent, 8, 7)


if __name__ == '__main__':
    unittest.main()
