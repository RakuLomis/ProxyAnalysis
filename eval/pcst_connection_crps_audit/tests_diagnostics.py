"""Synthetic acceptance for the RCA1 diagnostic coordinates and codec trace."""
from pathlib import Path
from types import SimpleNamespace
import ast
import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.paired_conditional_spectral_transport_pcst1 import spectrum
from . import diagnostics as d


def _frozen_codec():
    path = Path(__file__).resolve().parents[1] / 'context_conditional_channel' / 'feasible_connection.py'
    original = ast.parse(path.read_text(encoding='utf-8-sig'))
    original.body = [node for node in original.body if not isinstance(node, ast.ImportFrom)]
    scope = dict(torch=torch, require=d._require)
    exec(compile(original, str(path), 'exec'), scope)
    return SimpleNamespace(encode=scope['encode'], decode=scope['decode'])


class DiagnosticsTests(unittest.TestCase):
    def test_independent_empirical_crps(self):
        x = torch.tensor([[[0., 4.]], [[2., 4.]]], dtype=torch.float64)
        y = torch.tensor([[1., 4.]], dtype=torch.float64)
        values = d.crps_terms(x, y)
        expected = (torch.tensor([[.5, 0.]], dtype=torch.float64),
                    torch.tensor([[1., 0.]], dtype=torch.float64),
                    torch.tensor([[.5, 0.]], dtype=torch.float64))
        for result, truth, pairwise in zip(values, expected, d.direct_crps(x, y)):
            torch.testing.assert_close(result, truth, atol=0., rtol=0.)
            torch.testing.assert_close(result, pairwise, atol=0., rtol=0.)

    @unittest.skipUnless(torch.cuda.is_available(), 'CUDA needed for the frozen codec')
    def test_exact_codec_trace_and_synthetic_full_audit(self):
        codec = _frozen_codec()
        device, dtype = 'cuda', torch.float64
        random = torch.Generator(device=device).manual_seed(117)
        n = 7
        example = torch.randn(n, 12, device=device, dtype=dtype, generator=random)
        pred = torch.randn(64, n, 12, device=device, dtype=dtype, generator=random)
        pred[:, 0, 0] = -4.
        pred[:, 0, 1] = 3.
        pred[:, 0, 6] = -3.
        hard, official_decoder = codec.decode(pred.reshape(-1, 12))
        hard = hard.reshape_as(pred)
        branches, _, _, audit = d._decode_trace(pred, hard)
        self.assertEqual(official_decoder, audit)
        self.assertEqual(int(branches['N_floor'][:, 0].sum()), 64)
        damaged = hard.clone()
        damaged[0, 0, 0] += 1
        with self.assertRaisesRegex(ValueError, 'exactly reproduces'):
            d._decode_trace(pred, damaged)
        parent = torch.tensor([0, 0, 1, 1, 1, 2, 3], device=device)
        parent_content = torch.tensor([0, 0, 1, 1], device=device)
        groups = tuple((parent == p).nonzero().flatten() for p in range(4))
        keys = ('a', 'b', 'c', 'd')

        def shape(encoded):
            raw, _ = codec.decode(encoded)
            return SimpleNamespace(parent=parent, parent_content=parent_content, groups=groups,
                                   keys=keys, values=raw, encoded=codec.encode(raw))

        train_pre = shape(example-.25)
        train_post = shape(example+.25)
        truth = shape(example)
        coords = spectrum.fit_coordinates(train_pre.encoded, train_post.encoded, parent, parent_content)
        mass = spectrum.hierarchy(parent, parent_content)
        scale = spectrum.coordinates(train_post.values, mass.connection_mass).scale
        raw, *_ = d.direct_crps(hard, truth.values)
        names = {0: 'content-1', 1: 'content-2'}
        archived = {}
        for content, name in names.items():
            members = [groups[j] for j in range(4) if int(parent_content[j]) == content]
            archived[name] = dict(physical_crps_raw=sum(float(raw[g].mean()) for g in members)/len(members),
                                  physical_crps_std=sum(float((raw[g]/scale).mean())
                                                        for g in members)/len(members))
        settings = dict(clouds={arm: SimpleNamespace(atoms=hard, latent=pred) for arm in d.ARMS},
                        held=truth, train_pre=train_pre, train_post=train_post,
                        coords=coords, raw_scale=scale, codec=codec,
                        old_scores={arm: archived for arm in d.ARMS},
                        content_names=names, held_pre=train_pre, synthetic=True)
        result = d.analyze(**settings)
        self.assertEqual(len(result['scales']), 24)
        self.assertTrue(all(r['independent_scale_close'] for r in result['scales']))
        self.assertEqual(len(result['replay']), 6)
        self.assertEqual(result['arms']['PCST-P']['raw_crps'].shape, (n, 12))
        self.assertEqual(result['parent_spectra']['K00P']['hard_joint_cf_mse'].shape, (4,))
        self.assertAlmostEqual(float(result['connection_mass'].sum()), 1., places=14)
        for j, name in enumerate(result['branch_joint']['K00P']['names']):
            count = result['branch_joint']['K00P']['counts'][j][j]
            self.assertEqual(count, int(branches[name].sum()))
        bad = {arm: {name: dict(values) for name, values in archived.items()} for arm in d.ARMS}
        bad['PCST-P'][names[0]]['physical_crps_std'] += .1
        with self.assertRaisesRegex(ValueError, 'old role'):
            d.analyze(**dict(settings, old_scores=bad))


if __name__ == '__main__':
    unittest.main()
