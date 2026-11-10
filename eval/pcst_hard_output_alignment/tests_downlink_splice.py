"""Synthetic contracts for the feasible downlink splice."""

import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.pcst_connection_crps_audit.tests_diagnostics import _frozen_codec
from .downlink_splice import splice_downlink


def _validated_codec():
    codec = _frozen_codec()
    # The existing fixture executes the production source, but its namespace
    # exports only encode and decode. Expose the same validator for this test.
    codec.validate = codec.encode.__globals__['validate']
    return codec


class DownlinkSpliceTests(unittest.TestCase):
    def test_rejects_mismatched_or_empty_panels_before_validation(self):
        with self.assertRaisesRegex(ValueError, 'aligned'):
            splice_downlink(torch.zeros(2, 12), torch.zeros(1, 12), None)
        with self.assertRaisesRegex(ValueError, 'nonempty'):
            splice_downlink(torch.zeros(2, 0, 12), torch.zeros(2, 0, 12), None)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_transfer_zero_gates_floors_and_exact_donor(self):
        codec = _validated_codec()
        base = torch.tensor([
            # W up/down, P, U, E, R_unique, R_packet.
            [90, 0, 4, 0, 60, 0, 2, 0, 1, 0, 1, 0],
            [90, 12, 4, 4, 60, 0, 2, 0, 1, 0, 1, 1],
            [90, 12, 4, 4, 60, 11, 2, 3, 1, 1, 1, 1],
            [90, 12, 4, 4, 60, 11, 2, 3, 1, 1, 1, 1],
            [90, 12, 4, 4, 60, 11, 2, 3, 1, 1, 1, 1],
        ], device='cuda', dtype=torch.float64)[None]
        donor = base.new_tensor([
            [93, 100, 3, 2, 61, 70, 2, 1, 1, 1, 1, 1],
            [93, 100, 3, 2, 61, 70, 2, 1, 1, 1, 1, 1],
            [93, 1, 3, 1, 61, 1, 2, 1, 1, 1, 1, 1],
            [93, 105, 3, 2, 61, 80, 2, 1, 1, 1, 1, 1],
            [93, 0, 3, 0, 61, 0, 2, 0, 1, 0, 1, 0],
        ])[None]
        baseline = base.clone()
        expected = base.clone()
        expected[0, :, [1, 5]] = base.new_tensor([[0, 0], [100, 0], [4, 3], [105, 80], [4, 3]])
        output, audit = splice_downlink(base, donor, codec)
        self.assertTrue(torch.equal(output, expected))
        self.assertTrue(torch.equal(base, baseline))
        self.assertEqual(audit, {
            'unique_forced_zero': 2, 'wire_forced_zero': 1,
            'unique_raised_to_event_floor': 2, 'wire_raised_to_byte_packet_floor': 2,
            'unique_changed_from_base': 3, 'wire_changed_from_base': 4,
            'joint_donor_exact': 1, 'draws': 5, 'frozen_coordinates_exact': True,
        })

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_identity_and_rejects_an_invalid_donor(self):
        codec = _validated_codec()
        generator = torch.Generator(device='cuda').manual_seed(20261109)
        latent = torch.randn((3, 5, 12), device='cuda', dtype=torch.float64, generator=generator)
        decoded, _ = codec.decode(latent.reshape(-1, 12))
        base = decoded.reshape_as(latent)
        output, audit = splice_downlink(base, base, codec)
        self.assertTrue(torch.equal(output, base))
        self.assertEqual(audit['joint_donor_exact'], 15)
        for key, value in audit.items():
            if key not in ('draws', 'joint_donor_exact', 'frozen_coordinates_exact'):
                self.assertEqual(value, 0, key)
        donor = base.clone()
        donor[0, 0, 5] = float('nan')
        with self.assertRaisesRegex(ValueError, 'Atomic integer/range'):
            splice_downlink(base, donor, codec)


if __name__ == '__main__':
    unittest.main()
