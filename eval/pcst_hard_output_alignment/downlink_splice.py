"""Two-coordinate replacement on aligned PQ2 hard connection draws."""

import torch


WIRE_DOWN = 1
PACKET_DOWN = 3
UNIQUE_DOWN = 5
EVENT_DOWN = 7
UNCHANGED = (0, 2, 3, 4, 6, 7, 8, 9, 10, 11)


@torch.no_grad()
def splice_downlink(base, donor, codec):
    """Keep base counts and directions and take the two aligned donor byte values.

    The caller authenticates a shared connection order and fixes the draw-index
    coupling. The leading dimensions are preserved and represent any such panel
    of hard draws. Recomposition enforces the existing integer and zero gates.
    """
    if (base.ndim < 2 or base.shape != donor.shape or base.shape[-1] != 12
            or base.numel() == 0 or base.device != donor.device or base.dtype != donor.dtype):
        raise ValueError('Expected aligned, nonempty hard atomic panels with 12 coordinates')
    codec.validate(base)
    codec.validate(donor)

    event = base[..., EVENT_DOWN]
    packet = base[..., PACKET_DOWN]
    donor_unique = donor[..., UNIQUE_DOWN]
    donor_wire = donor[..., WIRE_DOWN]
    unique_active = event > 0
    packet_active = packet > 0
    unique = torch.where(unique_active, torch.maximum(event, donor_unique), 0.)
    wire_floor = torch.maximum(unique, packet)
    wire = torch.where(packet_active, torch.maximum(wire_floor, donor_wire), 0.)

    atoms = base.clone()
    atoms[..., UNIQUE_DOWN] = unique
    atoms[..., WIRE_DOWN] = wire
    codec.validate(atoms)
    if not torch.equal(base[..., list(UNCHANGED)], atoms[..., list(UNCHANGED)]):
        raise RuntimeError('Downlink splice changed a frozen atomic coordinate')

    unique_adjusted = unique != donor_unique
    wire_adjusted = wire != donor_wire
    masks = {
        'unique_forced_zero': ~unique_active & unique_adjusted,
        'wire_forced_zero': ~packet_active & wire_adjusted,
        'unique_raised_to_event_floor': unique_active & unique_adjusted,
        'wire_raised_to_byte_packet_floor': packet_active & wire_adjusted,
        'unique_changed_from_base': unique != base[..., UNIQUE_DOWN],
        'wire_changed_from_base': wire != base[..., WIRE_DOWN],
        'joint_donor_exact': ~unique_adjusted & ~wire_adjusted,
    }
    counts = torch.stack(tuple(masks.values())).flatten(start_dim=1).sum(dim=1).tolist()
    return atoms, dict(zip(masks, counts), draws=unique.numel(), frozen_coordinates_exact=True)
