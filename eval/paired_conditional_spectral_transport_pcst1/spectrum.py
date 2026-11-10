"""Frozen frequency banks and content-balanced encoded connection coordinates."""
from dataclasses import dataclass
from math import sqrt

import torch


ENCODED_DIM = 12
FREQUENCIES = 24
TRAIN_SEED = 20261106
EVALUATION_SEED = 20261107
SCALE_FLOOR = 1e-12


def require(condition, message):
    if not bool(condition):
        raise ValueError(f'PCST1: {message}')


@dataclass(frozen=True)
class Coordinates:
    mean: torch.Tensor
    scale: torch.Tensor

    def transform(self, encoded):
        return (encoded - self.mean) / self.scale

    def inverse(self, standardized):
        return standardized * self.scale + self.mean


@dataclass(frozen=True)
class Hierarchy:
    counts: torch.Tensor
    visit_mass: torch.Tensor
    connection_mass: torch.Tensor
    paired_visit_mass: torch.Tensor


def float64(x, *, synthetic=False):
    require(torch.is_tensor(x) and x.dtype == torch.float64, 'expected float64 tensor')
    require(synthetic or x.is_cuda, 'production math requires CUDA float64')
    require(torch.isfinite(x).all(), 'non-finite value')


def visit_counts(parent, visits):
    require(torch.is_tensor(parent) and parent.dtype == torch.long and parent.ndim == 1
            and parent.numel() > 0 and visits > 0, 'connection-to-visit membership')
    require((parent >= 0).all() and (parent < visits).all(), 'parent indices out of range')
    counts = torch.bincount(parent, minlength=visits)
    require((counts > 0).all(), 'empty registered visit')
    return counts


def hierarchy(parent, parent_content):
    require(parent_content.dtype == torch.long and parent_content.ndim == 1
            and parent_content.device == parent.device, 'visit-to-content membership')
    counts = visit_counts(parent, len(parent_content))
    contents, group, content_counts = torch.unique(
        parent_content, sorted=True, return_inverse=True, return_counts=True)
    visit_mass = 1. / (len(contents) * content_counts[group].to(torch.float64))
    connection_mass = visit_mass[parent] / counts[parent]
    eligible = counts > 1
    eligible_per_content = torch.bincount(group[eligible], minlength=len(contents))
    eligible_contents = (eligible_per_content > 0).sum().clamp_min(1)
    pair_mass = eligible.to(torch.float64) / (
        eligible_contents * eligible_per_content[group].clamp_min(1))
    return Hierarchy(counts, visit_mass, connection_mass, pair_mass)


def coordinates(values, mass):
    mean = mass @ values
    sd = (mass @ (values - mean).square()).sqrt()
    return Coordinates(mean, torch.where(sd <= SCALE_FLOOR, 1., sd))


def fit_coordinates(pre_z, post_z, parent, parent_content, *, synthetic=False):
    float64(pre_z, synthetic=synthetic)
    float64(post_z, synthetic=synthetic)
    require(pre_z.shape == post_z.shape == (len(parent), ENCODED_DIM)
            and pre_z.device == post_z.device == parent.device, 'paired encoded coordinates')
    masses = hierarchy(parent, parent_content).connection_mass
    return coordinates(torch.cat((pre_z, post_z)), torch.cat((masses, masses)) * .5)


def frequency_bank(device, *, evaluation=False):
    seed = EVALUATION_SEED if evaluation else TRAIN_SEED
    generator = torch.Generator(device='cpu').manual_seed(seed)
    normal = torch.randn(3, 8, ENCODED_DIM, generator=generator, dtype=torch.float64)
    bandwidth = sqrt(ENCODED_DIM) * torch.tensor((.5, 1., 2.), dtype=torch.float64)
    return (normal / bandwidth[:, None, None]).flatten(0, 1).to(device)


def paired_indices(device):
    indices = torch.arange(FREQUENCIES, device=device)
    return indices.repeat(2), torch.cat((indices, (indices + 1) % FREQUENCIES))


def phase(standardized, frequencies):
    angle = standardized @ frequencies.T
    return torch.complex(angle.cos(), angle.sin())


def visit_spectrum(encoded, coordinates, frequencies):
    """Pool the second-last (connection) dimension and interleave real/imaginary."""
    require(encoded.ndim >= 2 and encoded.shape[-2] > 0 and encoded.shape[-1] == ENCODED_DIM,
            'nonempty connection bag for spectrum')
    mean_phase = phase(coordinates.transform(encoded), frequencies).mean(-2)
    return torch.view_as_real(mean_phase).flatten(-2, -1)


def uniform_cf(center, halfwidth, frequencies):
    """Complex CF of independent uniform coordinates, with angular frequencies."""
    angle = center @ frequencies.T
    argument = halfwidth.unsqueeze(-2) * frequencies
    small = argument.abs() <= 1e-3
    # The native sinc CUDA entry point needs an NVRTC DLL absent in the
    # qualified Windows runtime. A sixth-order origin expansion also avoids
    # cancellation in the derivative of sin(t)/t near zero.
    safe = torch.where(small, 1., argument)
    small_argument = torch.where(small, argument, 0.)
    square = small_argument.square()
    origin = 1. + square * (-1. / 6. + square * (1. / 120. - square / 5040.))
    amplitude = torch.where(small, origin, argument.sin() / safe).prod(-1)
    return torch.complex(amplitude * angle.cos(), amplitude * angle.sin())
