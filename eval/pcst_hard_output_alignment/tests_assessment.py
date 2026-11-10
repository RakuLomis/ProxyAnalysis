"""Synthetic checks for the matched HOA1 panel and archived score replay."""
from types import SimpleNamespace
import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.paired_conditional_spectral_transport_pcst1 import common, spectrum, upstream
from eval.pcst_connection_crps_audit.tests_diagnostics import _frozen_codec
from . import assessment


@unittest.skipUnless(torch.cuda.is_available(), 'the frozen codec uses CUDA')
class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.codec = _frozen_codec()
        parent = torch.tensor([0, 0, 0, 1, 2, 2, 3], device='cuda')
        content = torch.tensor([0, 0, 1, 1], device='cuda')
        groups = tuple((parent == j).nonzero().flatten() for j in range(len(content)))
        keys = ('p0', 'p1', 'p2', 'p3')
        truth = torch.zeros(7, 12, dtype=torch.float64, device='cuda')
        truth[:, ::2] = 1.
        # Give one C3 connection a real positive-direction wire-byte outlier.
        truth[0, 0] = 17.
        train_post = truth.clone()
        train_post[0, 0] = 3.

        def side(x):
            return SimpleNamespace(values=x, encoded=self.codec.encode(x), parent=parent,
                                   parent_content=content, groups=groups, keys=keys)

        def cloud(x):
            atoms = x.unsqueeze(0).repeat(64, 1, 1)
            return SimpleNamespace(atoms=atoms, latent=self.codec.encode(atoms))

        scale = spectrum.coordinates(train_post, spectrum.hierarchy(parent, content).connection_mass).scale
        pre, held, train = side(train_post), side(truth), side(train_post)
        coords = spectrum.fit_coordinates(pre.encoded, train.encoded, parent, content)
        old_prediction = cloud(train_post)
        self.restored = SimpleNamespace(truth=held, groups=pre, train_post=train, train_pre=pre,
                                        raw_scale=scale, coords=coords, content_names={0: 'c1', 1: 'c2'},
                                        clouds=dict.fromkeys(assessment.FROZEN_ARMS, old_prediction), old_T=[],
                                        proof=dict(role_id='r1', split=dict(scheme='LOBO', slot=0)))
        self.candidates = {assessment.NEW_ARMS[0]: cloud(truth), assessment.NEW_ARMS[1]: old_prediction}

    def score(self):
        return assessment.compare(self.restored, self.candidates, self.codec, synthetic=True)

    def test_content_parent_weights_zero_support_and_exact_contrast(self):
        result = self.score()
        rows = {(r['arm'], r['content']): r for r in result['rows']}
        token = common.digest(['RCA1-content', 'c1'])[:16]
        old = rows['PCST-P', token]
        new = rows['PCST2-P', token]
        self.assertAlmostEqual(old['axes']['W_up']['physical_crps_raw'], 14./6)
        self.assertEqual(old['axes']['W_up']['largest_connection_crps_share'], 1.)
        self.assertEqual(old['axes']['W_down']['truth_zero_rate'], 1.)
        self.assertAlmostEqual(new['axes']['W_up']['predicted_above_C9_max'], 1./6)
        self.assertEqual(new['axes']['W_up']['physical_crps_raw'], 0.)
        summary = assessment.summarize([result])[0]
        contrast = summary['contrasts'][0]['axes']['W_up']['physical_crps_raw']
        self.assertAlmostEqual(contrast['mean'], -14./12)
        self.assertEqual(contrast['lower_fraction'], .5)
        with self.assertRaisesRegex(ValueError, 'duplicate paired cell'):
            assessment.summarize([result, result])

    def test_replay_and_pair_roster_guards(self):
        frozen = self.restored
        freqs = spectrum.frequency_bank(frozen.truth.values.device, evaluation=True)
        phase = lambda x: spectrum.phase(frozen.coords.transform(x), freqs)
        u, v = spectrum.paired_indices(freqs.device)
        frozen.old_T = []
        for arm, cloud in frozen.clouds.items():
            for name, members in zip(frozen.content_names.values(), ((0, 1), (2, 3))):
                visits = []
                for j in members:
                    index = frozen.truth.groups[j]
                    hard = cloud.atoms[:, index]
                    physical = upstream._crps(hard, frozen.truth.values[index].unsqueeze(0))
                    residual = phase(self.codec.encode(hard)).mean(0)-phase(frozen.truth.encoded[index])
                    joint = phase(frozen.groups.encoded[index])[:, u]*residual[:, v]
                    sq = lambda a: a.real.square()+a.imag.square()
                    visits.append(dict(physical_crps_raw=float(physical.mean()),
                                       physical_crps_std=float((physical/frozen.raw_scale).mean()),
                                       conditional_cf_mse=float(sq(residual).mean()),
                                       joint_cf_mse=float(sq(joint.mean(0)).mean())))
                frozen.old_T.append(dict(arm=arm, content=name, metrics=upstream._means(visits, visits[0])))
        replay = self.score()['old_score_replay']
        self.assertEqual(len(replay), 6)
        self.assertTrue(all(all(v < 1e-14 for v in row['absolute_error'].values()) for row in replay))
        self.restored.old_T[0]['metrics']['joint_cf_mse'] += .1
        with self.assertRaisesRegex(ValueError, 'old T score mismatch'):
            self.score()
        self.restored.groups.groups = self.restored.groups.groups[::-1]
        with self.assertRaisesRegex(ValueError, 'same ordered paired members'):
            self.score()


if __name__ == '__main__':
    unittest.main()
