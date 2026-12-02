"""Mock-only epoch runner acceptance; no real reader or optimizer step runs."""
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from . import common as c, fit
from .contract import FIELDS
from .pipeline import RECIPES
from .schedules import ARMS, PRE_ARMS
from .test_data_contract import fixture


class FakeClock:
    def __init__(self):
        self.progress_rows = []
        self.guards = 0

    def guard(self):
        self.guards += 1

    def progress(self, stage, **fields):
        self.progress_rows.append(dict(stage=stage, **fields))


class FakeReader:
    def __init__(self, arm):
        self.arm, self.clock = arm, FakeClock()
        self.train = fixture(1, 2)
        self.scope = dict(id='synthetic-S1-DOM-p0-1', label='domain', classes=[f'd{i}' for i in range(5)])
        self.inner_repeat, self.reads = 2, []

    def prepare_raw(self, require_pre=False):
        assert require_pre == (self.arm in PRE_ARMS)
        return dict(schema='synthetic-input-v2', train_post_ids=[r['session_id'] for r in self.train],
                    config={name: dict(type='numerical', embedding_dim=8) for name in FIELDS},
                    vocab={}, numerical={name: dict(mean=0., scale=1.) for name in FIELDS})

    def batch(self, indices, side, codec):
        assert side == 'post' or self.arm in PRE_ARMS
        self.reads.append((tuple(indices), side))
        n = len(indices)
        # Synthetic UDP-like packet: IP observation only, other experts absent.
        values = {name: torch.zeros(n, device='cuda:0') for name in FIELDS}
        observed = torch.zeros(n, len(FIELDS), dtype=torch.bool, device='cuda:0')
        observed[:, FIELDS.index('ip.len')] = True
        presence = torch.zeros(n, 5, device='cuda:0')
        presence[:, 0] = 1
        return dict(field_values=values, presence=presence, observed=observed), \
            torch.arange(n, device='cuda:0'), torch.arange(n, device='cuda:0')


class FakeModel(nn.Module):
    def __init__(self, classes):
        super().__init__()
        self.encoder = nn.Linear(1, 128)
        self.aggregator = nn.Sequential(nn.LayerNorm(128), nn.Linear(128, 256),
                                       nn.LeakyReLU(), nn.Dropout(.3), nn.Linear(256, classes))
        self.cuda()


def run_mock():
    if not torch.cuda.is_available():
        raise RuntimeError('Mock interface tensors require CUDA')
    started = perf_counter()
    root = c.OUT/'engineering/synthetic-fit-mock'/uuid4().hex
    cases, calls = [], []

    def fake_step(model, transport, views, ci, cv, n_visits, codes, smass, labels, cmass,
                  arm, optimizer, *, phase, donor_index, **kwargs):
        assert len(views) == (4 if phase == 'A' else 1)
        assert all(view['presence'].is_cuda for view in views)
        assert all('ssl_mask' in view for view in views) == (phase == 'A')
        assert abs(float((smass if phase == 'A' else cmass).sum())-1.) < 1e-5
        optimized = {id(p) for group in optimizer.param_groups for p in group['params']}
        if phase == 'A':
            assert all(not p.requires_grad and id(p) not in optimized for p in model.aggregator.parameters())
            assert donor_index is not None if arm == 'Full-G' else donor_index is None
            if donor_index is not None:
                assert (donor_index != torch.arange(n_visits, device='cuda:0')).all()
                assert torch.equal(codes, codes[donor_index])
            assert all(any(mask.any() for mask in [view['ssl_mask']['ip.len']]) is False for view in views)
        else:
            assert all(p.requires_grad for p in model.parameters())
        kwargs['guard']()
        calls.append(dict(phase=phase, arm=arm, parents=n_visits))
        return dict(loss=1., audit=dict(passed=True, synthetic_mock=True, optimizer_steps=0))

    def build(cfg, vocab, graph, classes, **kwargs):
        return FakeModel(classes)

    with patch.object(fit, 'build_model', side_effect=build), patch.object(fit, 'train_step', side_effect=fake_step), \
         patch.object(fit, '_lock_raw_caches', return_value={}):
        for arm in ARMS:
            reader = FakeReader(arm)
            result = fit.fit_pipeline(reader, RECIPES[0], 31,
                phase_a_epochs=1, phase_b_epochs=(1,), engineering_override=True,
                step_limits={'A': 1, 'B': 1}, home=root/arm)
            assert not result['production_complete'] and result['engineering_override']
            assert result['validation_reads'] == result['outer_test_reads'] == 0
            assert result['snapshots'] and result['head_reset']['all_encoder_parameters_unfrozen']
            assert result['stages'][-1]['partial_epoch']
            assert len(reader.clock.progress_rows) == (2 if arm in fit.SSL_ARMS else 1)
            assert ('pre' in {side for _, side in reader.reads}) == (arm in PRE_ARMS)
            c.read(c.ROOT/result['complete_ref']['path'], result['complete_ref']['sha256'])
            reference = next(iter(result['snapshots'].values()))
            payload = torch.load(c.fs(c.ROOT/reference['path']), map_location='cpu', weights_only=True)
            assert payload['pure_post_inference'] and not payload['contains_pre_values'] and not payload['contains_transport']
            assert payload['identity_context'] == result['identity_context']
            assert payload['identity_sha256'] == result['identity_sha256'] == c.digest(result['identity_context'])
            assert payload['tensor_schema_sha256'] == c.digest(fit._tensor_schema(payload))
            assert result['tensor_readbacks']
            cases.append(dict(arm=arm, passed=True, stages=len(result['stages']), snapshots=len(result['snapshots'])))
        try:
            fit.fit_pipeline(FakeReader('Full-P'), RECIPES[0], 1, phase_a_epochs=1, phase_b_epochs=1,
                             home=root/'must-not-start')
        except ValueError:
            pass
        else:
            raise AssertionError('Unregistered short production trajectory was not rejected')
    return dict(passed=True, cases=cases, source='fake reader + fake numerical step only',
                actual_optimizer_updates=0, real_data_read=0, captures_read=0,
                mock_phase_calls=calls, seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run_mock()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True))
