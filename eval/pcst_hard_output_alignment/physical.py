"""Selected physical loss with the PQ2 hard forward and a declared shadow gradient."""

import torch

from eval.paired_conditional_spectral_transport_pcst1 import spectrum


SELECTED_ATOMS = (0, 1, 5)  # W_up, W_down, U_down
DRAWS_PER_STATE = 4


def target_log_scale(post_atoms, connection_mass):
    """Estimate population scales on the canonical training pairs, before permutations."""
    log_atoms = torch.log1p(post_atoms[..., list(SELECTED_ATOMS)])
    scale = spectrum.coordinates(log_atoms, connection_mass).scale
    # A common coordinate shift cancels in both CRPS distance terms.
    return log_atoms / scale, scale


def decode_with_shadow(latent, codec):
    """Decode exact W_up, W_down, U_down with straight-through slack derivatives.

    Run counts and zero-direction gates are frozen at the realized hard draw.
    Each active floor(exp(z)) slack receives the derivative of exp(z). Max
    derivatives follow their realized hard inputs and split exact ties equally.
    """
    with torch.no_grad():
        hard, _ = codec.decode(latent.detach().reshape(-1, 12))
        hard = hard.reshape_as(latent)
        hard_w, hard_p, hard_u, hard_e, hard_ru, hard_rp = hard.split(2, dim=-1)

    # Keep every shadow node on its exact hard forward value, including at max
    # branch comparisons, while autograd sees the unfloored slack derivative.
    slack = latent[..., [2, 3, 4, 5, 8, 9, 10, 11]].exp()
    delta_e, delta_u, delta_p, delta_w = (slack - slack.detach()).split(2, dim=-1)
    shadow_e = hard_e + torch.where(hard_ru > 0, delta_e, 0.)
    shadow_u = hard_u + torch.where(hard_ru > 0, shadow_e - hard_e + delta_u, 0.)
    shadow_p = hard_p + torch.where(
        hard_rp > 0, torch.maximum(shadow_e, hard_rp) - torch.maximum(hard_e, hard_rp) + delta_p, 0.
    )
    shadow_w = hard_w + torch.where(
        hard_p > 0, torch.maximum(shadow_u, shadow_p) - torch.maximum(hard_u, hard_p) + delta_w, 0.
    )
    shadow = torch.cat((shadow_w, shadow_u[..., 1:2]), dim=-1)
    return hard[..., list(SELECTED_ATOMS)] + (shadow - shadow.detach())


def hard_log_crps(centers, halfwidths, mixture, parent, truth_log_scaled, scale,
                  connection_mass, codec, generator):
    """Mass-weighted CRPS with exact state weights and two independent draw batches.

    Centers and halfwidths have shape [connection, state, 12]. Mixture weights
    are indexed by parent. Draw index j is paired across independent batches for
    the spread term, so even identical states have independent opposing draws.
    """
    noise = torch.rand(
        (2, *centers.shape[:-1], DRAWS_PER_STATE, centers.shape[-1]),
        dtype=centers.dtype, device=centers.device, generator=generator,
    ) * 2. - 1.
    latent = centers[None, :, :, None, :] + halfwidths[None, :, :, None, :] * noise
    first, second = (torch.log1p(decode_with_shadow(latent, codec)) / scale).unbind(dim=0)
    weights = mixture[parent]
    target = truth_log_scaled[:, None, None, :]
    absolute = ((first - target).abs() + (second - target).abs()).mean(dim=2) * .5
    expected_absolute = (absolute * weights[..., None]).sum(dim=1)

    spread = (first[:, :, None, :, :] - second[:, None, :, :, :]).abs().mean(dim=3)
    expected_spread = (spread * weights[:, :, None, None] * weights[:, None, :, None]).sum(dim=(1, 2))
    return connection_mass @ (expected_absolute - .5 * expected_spread).mean(dim=-1)
