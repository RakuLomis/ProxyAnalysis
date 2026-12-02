"""Synthetic finite-selection, head reset and immutable pipeline acceptance."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import unittest
from uuid import uuid4

from . import common as c
from .pipeline import (PipelineState, candidate_library, choose_oof, epoch_schedule,
                       reset_classification_head, stage_a_reuse_key, stage_b_reuse_key)
from .schedules import ARMS
from .test_data_contract import fixture


def context():
    digest = sha256(b'synthetic immutable source').hexdigest()
    return dict(arm='Full-P', train_ids=['a', 'b'], training_sides=['pre', 'post'],
                schema_sha256=digest, codec_sha256=digest, source_sha256=digest,
                upstream_revision=c.REVISION, seed=20261112,
                recipe=dict(id='U1-rate', lr_a=.001, lr_b=.0005, weight_decay=.0001),
                augmentation_sha256=digest, sampling_sha256=digest,
                url_groups_sha256=digest, execution_sha256=digest)


class CandidateAndReuseTest(unittest.TestCase):
    def test_six_candidates_each_arm_and_exact_epoch_schedules(self):
        for arm in ARMS:
            library = candidate_library(arm)
            self.assertEqual(len(library), 6)
            self.assertEqual(len({row['id'] for row in library}), 6)
            points = {row['stage_b_epochs'] for row in library}
            self.assertEqual(points, {40, 100, 200} if arm.endswith('SUP') else {20, 50, 100})
        for phase in ('A', 'B'):
            batches = epoch_schedule(fixture(4, 2), phase=phase, seed=3, epochs=2)
            self.assertEqual(len(batches), 8 if phase == 'A' else 16)

    def test_stage_a_identity_changes_and_label_fields_rejected(self):
        original = context()
        expected = stage_a_reuse_key(original)
        self.assertEqual(expected, stage_a_reuse_key(deepcopy(original)))
        for key in ('schema_sha256', 'codec_sha256', 'source_sha256', 'augmentation_sha256',
                    'sampling_sha256', 'url_groups_sha256', 'execution_sha256'):
            changed = deepcopy(original)
            changed[key] = sha256(key.encode()).hexdigest()
            self.assertNotEqual(expected, stage_a_reuse_key(changed))
        for value in (dict(original, seed=1), dict(original, train_ids=['b', 'a']), dict(original, arm='Full-G')):
            self.assertNotEqual(expected, stage_a_reuse_key(value))
        for bad in (dict(original, task='DOM'), dict(original, labels=[1, 2]),
                    dict(original, training_sides=['post']), dict(original, source_sha256='unknown')):
            with self.assertRaises(ValueError):
                stage_a_reuse_key(bad)

    def test_stage_b_cannot_share_different_class_head(self):
        a = context()
        kwargs = dict(pretraining_key=stage_a_reuse_key(a), train_ids=a['train_ids'], seed=4,
                      candidate=candidate_library('Full-P')[0], schema_sha256=a['schema_sha256'],
                      codec_sha256=a['codec_sha256'], source_sha256=a['source_sha256'],
                      execution_sha256=a['execution_sha256'])
        dom = stage_b_reuse_key(task='DOM', classes=list('abcde'), **kwargs)
        url = stage_b_reuse_key(task='URL', classes=[f'u{i}' for i in range(30)], **kwargs)
        self.assertNotEqual(dom, url)
        with self.assertRaises(ValueError):
            stage_b_reuse_key(task='DOM', classes=list('abcde'), **dict(kwargs, pretraining_key=None))

    def test_all_three_oof_folds_and_finite_choice(self):
        ids = [f'p{p}-y{y}-r{r}' for p in range(4) for y in range(5) for r in (1, 2, 3)]
        labels = {sid: int(sid[4]) for sid in ids}
        protocols = {sid: sid[:2] for sid in ids}
        repeats = {sid: int(sid[-1]) for sid in ids}
        rows = [dict(session_id=sid, inner_repeat=repeats[sid],
                     logits=[3. if j == labels[sid] else 0. for j in range(5)]) for sid in ids]
        candidates = [dict(spec, rows=deepcopy(rows)) for spec in candidate_library('Full-P')]
        kwargs = dict(expected_ids=ids, expected_inner_repeat=repeats,
                      deployment_by_id=protocols, labels_by_id=labels, classes=list('abcde'))
        result = choose_oof(candidates, **kwargs)
        self.assertEqual(result['chosen']['candidate']['id'], 'Conservative-rate-E20')
        self.assertEqual(result['chosen']['macro_F1'], 1.)
        with self.assertRaises(ValueError):
            choose_oof(candidates[:-1], **kwargs)
        broken = deepcopy(candidates)
        broken[0]['rows'][0]['inner_repeat'] = 99
        with self.assertRaises(ValueError):
            choose_oof(broken, **kwargs)


class PipelineBarrierTest(unittest.TestCase):
    def setUp(self):
        self.home = c.ROOT/'outputs/proxytracer-ptt-full/run-01/input-v2/engineering/synthetic-pipeline'/uuid4().hex
        self.configuration = dict(schema='PTT-Full-IDFree-v2', upstream=c.REVISION,
                                  tcp_and_udp=True, sources=context()['source_sha256'])
        self.identities = {'model-a': sha256(b'model-a').hexdigest(), 'model-b': sha256(b'model-b').hexdigest()}
        self.pipeline = PipelineState.create(self.home, self.configuration, self.identities, ['pred-a', 'pred-b'])

    def artifact(self, name, data):
        path = self.home/'opaque-synthetic-artifacts'/name
        c.fs(path.parent).mkdir(parents=True, exist_ok=True)
        c.fs(path).write_bytes(data)
        return c.desc(path)

    def models(self):
        refs = []
        for key, identity in self.identities.items():
            refs.append(self.pipeline.register_model(key, identity, self.artifact(key+'.bin', key.encode())))
        return refs, self.pipeline.seal_models()

    def test_complete_start_exit_readback_and_resume(self):
        self.assertEqual(self.pipeline.state(), 'models_pending')
        for observation in ('test_post', 'test_labels'):
            with self.assertRaises(ValueError):
                self.pipeline.authorize(observation)
        with self.assertRaises(ValueError):
            self.pipeline.seal_models()
        records, models = self.models()
        self.assertTrue(self.pipeline.authorize('test_post')['passed'])
        with self.assertRaises(ValueError):
            self.pipeline.authorize('test_labels')
        for key, model_key in (('pred-a', 'model-a'), ('pred-b', 'model-b')):
            self.pipeline.register_prediction(key, model_key, self.artifact(key+'.json', b'{"synthetic":true}'))
        predictions = self.pipeline.seal_predictions()
        self.assertTrue(self.pipeline.authorize('test_labels')['passed'])
        score = self.pipeline.seal_score(self.artifact('score.json', b'{"not_a_business_result":true}'))
        self.assertEqual(self.pipeline.state(), 'scored')
        # Deliberately reverse barriers: verification cannot rely on dict order.
        resumed = PipelineState.resume(self.home, self.pipeline.contract_ref, self.configuration,
                                       barrier_refs={'score': score, 'predictions': predictions, 'models': models})
        self.assertEqual(resumed.state(), 'scored')
        self.assertEqual(resumed.seal_models(), models)

    def test_partial_endpoint_compatibility_and_unknown_files(self):
        key = 'model-a'
        reference = self.pipeline.register_model(key, self.identities[key], self.artifact('a.bin', b'unchanged'))
        resumed = PipelineState.resume(self.home, self.pipeline.contract_ref, self.configuration, endpoint_refs=[reference])
        self.assertEqual(resumed.state(), 'models_pending')
        self.assertEqual(resumed.register_model(key, self.identities[key], self.artifact('a.bin', b'unchanged')), reference)
        with self.assertRaises(ValueError):
            resumed.register_model(key, '0'*64, self.artifact('wrong.bin', b'wrong'))
        with self.assertRaises(ValueError):
            PipelineState.resume(self.home, self.pipeline.contract_ref, dict(self.configuration, tcp_and_udp=False),
                                 endpoint_refs=[reference])
        with self.assertRaises(ValueError):
            PipelineState.resume(self.home, self.pipeline.contract_ref, self.configuration)

    def test_changed_opaque_model_and_seal_rejected(self):
        records, models = self.models()
        c.fs(self.home/'opaque-synthetic-artifacts/model-a.bin').write_bytes(b'changed bytes')
        with self.assertRaises(ValueError):
            self.pipeline.authorize('test_post')
        with self.assertRaises(ValueError):
            PipelineState.resume(self.home, self.pipeline.contract_ref, self.configuration,
                                 endpoint_refs=records, barrier_refs={'models': models})


class HeadResetTest(unittest.TestCase):
    def test_encoder_unchanged_and_nonzero_head_with_isolated_rng(self):
        import pandas  # noqa: F401
        import pyarrow  # noqa: F401
        import torch
        from torch import nn
        class SyntheticModel(nn.Module):
            def __init__(self):
                super().__init__()
                self.encoder = nn.Linear(4, 8)
                self.aggregator = nn.Sequential(nn.LayerNorm(8), nn.Linear(8, 16), nn.LeakyReLU(),
                                                nn.Dropout(.3), nn.Linear(16, 5))
        device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
        model = SyntheticModel().to(device)
        for p in model.parameters():
            p.requires_grad_(False)
        encoder = {name: value.clone() for name, value in model.encoder.state_dict().items()}
        old_head = model.aggregator[-1].weight.detach().clone()
        cpu = torch.get_rng_state().clone()
        cuda = torch.cuda.get_rng_state().clone() if device != 'cpu' else None
        reset_classification_head(model, 9384)
        self.assertTrue(all(p.requires_grad for p in model.parameters()))
        self.assertTrue(torch.equal(cpu, torch.get_rng_state()))
        if cuda is not None:
            self.assertTrue(torch.equal(cuda, torch.cuda.get_rng_state()))
        for name, value in model.encoder.state_dict().items():
            self.assertTrue(torch.equal(value, encoder[name]))
        self.assertFalse(torch.equal(old_head, model.aggregator[-1].weight))
        self.assertTrue(bool((model.aggregator[-1].weight != 0).any()))


def run():
    started = perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__, fromlist=['*']))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError('PTT pipeline synthetic checks failed')
    return dict(passed=True, tests=result.testsRun, synthetic_only=True, real_data_read=0,
                captures_read=0, training_runs=0, seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True))
