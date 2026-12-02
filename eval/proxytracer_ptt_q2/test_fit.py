"""Synthetic Q2 A-asset contracts; no traffic, training, or model inference."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from . import fit
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import RECIPES


def context(*, task='DOM', engineering=False):
    return dict(scope_id=f'S1-{task}-vless-1', inner_repeat=2, arm='Full-P',
        train_ids=['a', 'b'], recipe=deepcopy(RECIPES[0]), seed=20261112,
        phase_a_epochs=1 if engineering else 100, phase_b_epochs=[20, 50, 100],
        step_limits={}, engineering_override=engineering, microbatch=2048,
        execution='two_pass', schema_sha256='1'*64, source_sha256='2'*64,
        raw_cache_refs={'a.pre.complete': {'path': 'allowed/pre.json', 'sha256': '3'*64}},
        codec_sha256='4'*64, graph_sha256='5'*64)


def reference(name):
    return dict(path='fixture/'+name, sha256='a'*64)


def asset_fixture(*, engineering=False):
    current = context(engineering=engineering)
    source = dict(passed=True, frozen_before_training=True, semantic={'x': 1})
    source['source_sha256'] = c.digest(source['semantic'])
    current['source_sha256'] = source['source_sha256']
    stage = dict(phase='A', complete=True, planned_epochs=current['phase_a_epochs'],
        complete_epochs=current['phase_a_epochs'], completed_steps=current['phase_a_epochs'],
        planned_steps=current['phase_a_epochs'], partial_epoch=False)
    complete = dict(passed=True, schema='PTT-Q2-stage-A-complete-v1',
        identity_context=current, identity_sha256=c.digest(current), stage_a_context=fit.stage_a_context(current),
        stage_a_key=c.digest(fit.stage_a_context(current)), source_manifest=reference('source.json'),
        stage=stage, reusable_for_production=not engineering,
        pretraining_asset=reference('pretraining.pt'))
    receipt = dict(complete_ref=reference('stage-a-complete.json'),
                   closeout_ref=reference('stage-a-closeout.json'))
    closing = dict(passed=True, complete_ref=receipt['complete_ref'],
                   stage_a_key=complete['stage_a_key'], source_checked=True)
    files = {'fixture/stage-a-complete.json': complete,
             'fixture/stage-a-closeout.json': closing, 'fixture/source.json': source}
    return current, receipt, complete, closing, files


class StageAContractTests(unittest.TestCase):
    def test_task_and_B_schedule_are_only_exclusions(self):
        dom, url = context(), context(task='URL')
        url['phase_b_epochs'] = [50]
        self.assertEqual(fit.stage_a_context(dom), fit.stage_a_context(url))
        url['step_limits'] = {'B': 1}
        self.assertEqual(fit.stage_a_context(dom), fit.stage_a_context(url))

    def test_every_A_identity_change_is_bound(self):
        original = context()
        changes = dict(inner_repeat=3, train_ids=['b', 'a'], recipe=deepcopy(RECIPES[1]),
            seed=20261113, phase_a_epochs=99, engineering_override=True,
            microbatch=1024, execution='retain', schema_sha256='9'*64,
            source_sha256='9'*64, codec_sha256='9'*64, graph_sha256='9'*64,
            raw_cache_refs={'b.pre':reference('other.json')}, scope_id='S1-DOM-trojan-1',
            step_limits={'A': 1})
        for key, value in changes.items():
            changed = deepcopy(original)
            changed[key] = value
            with self.subTest(key=key):
                self.assertNotEqual(fit.stage_a_context(original), fit.stage_a_context(changed))

    def test_nonP_arm_rejected(self):
        current = context()
        current['arm'] = 'Full-G'
        with self.assertRaises(ValueError):
            fit.stage_a_context(current)

    def test_explicit_task_scope_required(self):
        current = context()
        current['scope_id'] = 'unbound-role'
        with self.assertRaises(ValueError):
            fit.stage_a_context(current)

    def verify_fixture(self, current, receipt, files):
        with patch.object(fit, '_checked', side_effect=lambda ref, guard=lambda:None:Path(ref['path'])), \
             patch.object(fit, '_read_ref', side_effect=lambda ref, guard=lambda:None:files[ref['path']]), \
             patch.object(fit, '_assert_sources_unchanged'):
            return fit.verify_stage_a_asset(receipt, current)

    def test_complete_A100_cross_task_accepted(self):
        current, receipt, complete, _, files = asset_fixture()
        current = deepcopy(current)
        current['scope_id'] = 'S1-URL-vless-1'
        current['phase_b_epochs'] = [20]
        self.assertEqual(self.verify_fixture(current, receipt, files), complete)

    def test_partial_or_unqualified_A_rejected(self):
        for field, value in [('complete',False), ('partial_epoch',True), ('complete_epochs',99),
                             ('completed_steps',99)]:
            current, receipt, complete, _, files = asset_fixture()
            complete['stage'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.verify_fixture(current, receipt, files)
        current, receipt, complete, _, files = asset_fixture()
        complete['reusable_for_production'] = False
        with self.assertRaises(ValueError):
            self.verify_fixture(current, receipt, files)

    def test_engineering_cannot_initialize_production(self):
        current, receipt, complete, _, files = asset_fixture(engineering=True)
        current['engineering_override'] = False
        current['phase_a_epochs'] = 100
        with self.assertRaises(ValueError):
            self.verify_fixture(current, receipt, files)

    def test_engineering_keeps_separate_purpose(self):
        current, receipt, complete, _, files = asset_fixture(engineering=True)
        self.assertEqual(self.verify_fixture(current, receipt, files), complete)

    def test_closeout_and_source_hash_required(self):
        current, receipt, _, closing, files = asset_fixture()
        closing['complete_ref'] = reference('wrong.json')
        with self.assertRaises(ValueError):
            self.verify_fixture(current, receipt, files)
        current, receipt, complete, _, files = asset_fixture()
        files['fixture/source.json']['source_sha256'] = '9'*64
        with self.assertRaises(ValueError):
            self.verify_fixture(current, receipt, files)

    def test_scheduler_complete_handoff(self):
        current, direct, _, _, files = asset_fixture()
        wrapper = dict(complete=reference('complete.json'), closeout=reference('closeout.json'))
        files['fixture/complete.json'] = dict(passed=True, identity_sha256='c'*64,
            stage_a_asset_receipt=direct)
        files['fixture/closeout.json'] = dict(passed=True, complete=wrapper['complete'],
            identity_sha256='c'*64, source_checked_after_training=True)
        self.assertTrue(self.verify_fixture(current, wrapper, files)['passed'])
        files['fixture/closeout.json']['identity_sha256'] = 'd'*64
        with self.assertRaises(ValueError):
            self.verify_fixture(current, wrapper, files)

    def test_consumer_link_binds_exact_identity_and_state_digests(self):
        current = context(task='URL')
        own_receipt = dict(complete_ref=reference('own-a.json'),closeout_ref=reference('own-close.json'))
        source_receipt = dict(complete=reference('producer.json'),closeout=reference('producer-close.json'))
        endpoint = dict(identity_context=current, stage_a_asset_receipt=own_receipt,
            pretraining_asset=reference('pretraining.pt'), stage_a_reuse_link=reference('link.json'),
            stage_a_reused=True, physical_stage_a_updates=0)
        own = dict(identity_context=current,identity_sha256=c.digest(current),
            pretraining_asset=endpoint['pretraining_asset'],stage_a_key='k',
            initial_encoder_sha256='ei',initial_transport_sha256='ti',encoder_sha256='ef',transport_sha256='tf')
        producer = deepcopy(own)
        producer['identity_context'] = context()
        producer['identity_sha256'] = c.digest(producer['identity_context'])
        link = dict(passed=True,consumer_identity_sha256=c.digest(current),
            consumer_pretraining_asset=endpoint['pretraining_asset'],producer_receipt=source_receipt,
            stage_a_key='k',initial_encoder_sha256='ei',initial_transport_sha256='ti',
            encoder_sha256='ef',transport_sha256='tf')
        def read(ref, guard=lambda:None):
            return link if ref == endpoint['stage_a_reuse_link'] else endpoint
        def verify(receipt, expected, guard=lambda:None):
            return own if receipt == own_receipt else producer
        with patch.object(fit,'_read_ref',side_effect=read), \
             patch.object(fit,'verify_stage_a_asset',side_effect=verify):
            self.assertTrue(fit.validate_stage_a_link(reference('complete.json'))['reused'])
            link['encoder_sha256'] = 'wrong'
            with self.assertRaises(ValueError):
                fit.validate_stage_a_link(reference('complete.json'))
            link['encoder_sha256'] = 'ef'
            own['identity_context'] = context()
            with self.assertRaises(ValueError):
                fit.validate_stage_a_link(reference('complete.json'))


class StateTests(unittest.TestCase):
    @staticmethod
    def model(classes):
        result = nn.Module()
        result.encoder = nn.Sequential(nn.Linear(3,4), nn.BatchNorm1d(4))
        result.aggregator = nn.Linear(4,classes)
        return result

    def test_class_head_shape_cannot_change_prior_encoder_initialization(self):
        torch.manual_seed(77)
        dom = self.model(5)
        torch.manual_seed(77)
        url = self.model(30)
        self.assertEqual(fit._state_digest(fit._state(dom,exclude_head=True)),
                         fit._state_digest(fit._state(url,exclude_head=True)))
        # This is a synthetic boundary test, not acceptance of the real Full.
        # Every real consumer independently checks its actual initial digest.

    def test_exact_encoder_and_BN_restoration_preserves_own_head(self):
        torch.manual_seed(88)
        producer = self.model(5)
        with torch.no_grad():
            producer.encoder[0].weight.add_(1.)
            producer.encoder[1].running_mean.add_(2.)
            producer.encoder[1].num_batches_tracked.add_(3)
        consumer = self.model(30)
        head = deepcopy(consumer.aggregator.state_dict())
        encoder = fit._state(producer,exclude_head=True)
        fit._restore_nonhead(consumer,encoder)
        self.assertEqual(fit._state_digest(encoder),
                         fit._state_digest(fit._state(consumer,exclude_head=True)))
        self.assertTrue(all(torch.equal(value,consumer.aggregator.state_dict()[name])
                            for name,value in head.items()))
        for bad in ['missing', 'extra_head', 'shape']:
            invalid = deepcopy(encoder)
            if bad == 'missing':invalid.pop('encoder.0.bias')
            elif bad == 'extra_head':invalid['aggregator.bias'] = torch.zeros(30)
            else:invalid['encoder.0.weight'] = torch.zeros(4,8)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fit._restore_nonhead(consumer,invalid)

    def test_digest_binds_BN_integer_scalar_and_values(self):
        original = {'x':torch.ones(3), 'n':torch.tensor(2,dtype=torch.long)}
        altered = {'x':torch.ones(3), 'n':torch.tensor(3,dtype=torch.long)}
        self.assertNotEqual(fit._state_digest(original),fit._state_digest(altered))


if __name__ == '__main__':
    unittest.main()
