"""Analytic conditional, joint, marginal and cross-connection spectral losses."""
from dataclasses import dataclass

import torch

from . import spectrum


NAMES = ('conditional', 'joint', 'marginal', 'parent')


def squared_abs(value):
    return value.real.square() + value.imag.square()


def group_sum(values, membership):
    # Dense, fixed 48-by-N assignment avoids unordered CUDA floating scatters.
    shape = values.shape[1:]
    return (membership @ values.flatten(1)).reshape(len(membership), *shape)


def parent_moment(values, membership, counts):
    """Real same-frequency moment over ordered distinct connection pairs."""
    sums = torch.complex(group_sum(values.real, membership), group_sum(values.imag, membership))
    sum_squares = group_sum(squared_abs(values), membership)
    count_product = (counts * (counts - 1)).clamp_min(1)
    expand = (-1,) + (1,) * (values.ndim - 1)
    return (squared_abs(sums) - sum_squares) / count_product.reshape(expand)


@dataclass(frozen=True)
class SpectralObjective:
    parent: torch.Tensor
    masses: spectrum.Hierarchy
    frequencies: torch.Tensor
    membership: torch.Tensor
    paired_pre: torch.Tensor
    post_phase: torch.Tensor
    v: torch.Tensor
    joint: torch.Tensor
    marginal: torch.Tensor
    parent_cf: torch.Tensor

    @classmethod
    def build(cls, pre, post, canonical_post, parent, masses, frequencies):
        pre_phase = spectrum.phase(pre, frequencies)
        post_phase = spectrum.phase(post, frequencies)
        marginal_phase = spectrum.phase(canonical_post, frequencies)
        u, v = spectrum.paired_indices(pre.device)
        membership = (torch.arange(len(masses.counts), device=pre.device)[:, None]
                      == parent[None, :]).to(pre.dtype)
        paired_pre = masses.connection_mass[:, None] * pre_phase[:, u]
        joint = (paired_pre * post_phase[:, v]).sum(0)
        marginal = (masses.connection_mass[:, None] * marginal_phase).sum(0)
        parent_cf = parent_moment(marginal_phase, membership, masses.counts)
        return cls(parent, masses, frequencies, membership, paired_pre, post_phase, v,
                   joint, marginal, parent_cf)

    def terms(self, centers, halfwidths, mixture):
        by_state = spectrum.uniform_cf(centers, halfwidths, self.frequencies)
        expected = (mixture[self.parent, :, None] * by_state).sum(1)
        masses = self.masses.connection_mass[:, None]
        conditional = (masses * squared_abs(expected - self.post_phase)).sum(0).mean()
        joint = (self.paired_pre * expected[:, self.v]).sum(0)
        marginal = (masses * expected).sum(0)
        parents = parent_moment(by_state, self.membership, self.masses.counts)
        parent_cf = (mixture[..., None] * parents).sum(1)
        parent_loss = (self.masses.paired_visit_mass[:, None]
                       * (parent_cf - self.parent_cf).square()).sum(0).mean()
        return torch.stack((conditional, squared_abs(joint - self.joint).mean(),
                            squared_abs(marginal - self.marginal).mean(), parent_loss))
