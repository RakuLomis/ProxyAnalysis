"""Synthetic CUDA single-step and exact two-pass trainer acceptance.

No PCAP, real dataset, model endpoint, external labels, or business score is
read. Optimizer steps below compare equivalent synthetic numerical programs.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from . import trainer
from .full_model import LatentTransport, SingletonSafeBatchNorm1d, build_model


class TinyPacketModel(nn.Module):
    """Fast replay oracle with trainable BN, dropout and unused class head."""

    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(4, 24), SingletonSafeBatchNorm1d(24),
                                     nn.ReLU(), nn.Dropout(.3), nn.Linear(24, 128), nn.ReLU())
        self.classifier = nn.Sequential(nn.Dropout(.3), nn.Linear(128, 5))

    def forward(self, batch, return_packet_repr=False):
        value = batch['x']
        if batch['mask'] is not None:
            value = torch.where(batch['mask'], value.new_zeros(()), value)
        representation = self.encoder(value)
        return self.classifier(representation), None, representation


def tiny_batch(model, field_values, presence, *, ssl_mask=None):
    fields = sorted(field_values)
    value = torch.stack([field_values[name].reshape(-1) for name in fields], 1)
    mask = None if ssl_mask is None else torch.stack([ssl_mask[name] for name in fields], 1)
    return dict(x=value, mask=mask)


def _rng():
    return torch.get_rng_state().clone(), torch.cuda.get_rng_state().clone()


def _restore_rng(state):
    torch.set_rng_state(state[0])
    torch.cuda.set_rng_state(state[1])


def _close(a, b):
    torch.testing.assert_close(a, b, atol=1e-4, rtol=1e-4)


def fixture_views(arm):
    sides = (['pre', 'pre', 'post', 'post'] if arm == 'Full-BothSSL' else
             ['post']*4 if arm == 'Full-PostSSL' else ['pre', 'post', 'pre', 'post'])
    views, ownership, parents = [], [], []
    for j, side in enumerate(sides):
        n = 17 if side == 'pre' else 13
        values = {f'field{k}': torch.randn(n, device='cuda:0') for k in range(4)}
        mask = {name: (torch.arange(n, device='cuda:0')+k+j) % 7 == 0 for k, name in enumerate(values)}
        views.append(dict(field_values=values, presence=torch.ones(n, 5, device='cuda:0'), ssl_mask=mask))
        ownership.append(torch.arange(n, device='cuda:0')*6//n)
        parents.append(torch.arange(6, device='cuda:0'))
    return views, ownership, parents


def compare_step(model, transport, views, connections, parents, arm, phase, *, microbatch=4):
    left_model, right_model = deepcopy(model), deepcopy(model)
    left_transport, right_transport = deepcopy(transport), deepcopy(transport)
    left_parameters = list(left_model.parameters()) + (list(left_transport.parameters()) if phase == 'A' else [])
    right_parameters = list(right_model.parameters()) + (list(right_transport.parameters()) if phase == 'A' else [])
    # Nonzero AdamW decay specifically tests that a replay does not apply it
    # twice or manufacture a zero gradient for an unused classification head.
    left_opt = torch.optim.AdamW(left_parameters, lr=3e-4, weight_decay=1e-4)
    right_opt = torch.optim.AdamW(right_parameters, lr=3e-4, weight_decay=1e-4)
    original = {name: value.detach().clone() for name, value in model.named_parameters()}
    codes = torch.tensor([0, 0, 1, 1, 2, 2], device='cuda:0')
    labels = torch.tensor([0, 1, 2, 3, 4, 0], device='cuda:0')
    mass = torch.full((6,), 1/6, device='cuda:0')
    donor = torch.tensor([1, 0, 3, 2, 5, 4], device='cuda:0') if arm == 'Full-G' else None
    kwargs = dict(connection_index=connections, connection_to_visit=parents, n_visits=6,
                  url_codes=codes, ssl_mass=mass, y=labels, ce_mass=mass,
                  arm=arm, phase=phase, microbatch=microbatch, donor_index=donor)
    state = _rng()
    left = trainer.train_step(left_model, left_transport, views, optimizer=left_opt, execution='retain', **kwargs)
    expected_rng = _rng()
    _restore_rng(state)
    right = trainer.train_step(right_model, right_transport, views, optimizer=right_opt, execution='two_pass', **kwargs)
    actual_rng = _rng()
    assert all(torch.equal(a, b) for a, b in zip(expected_rng, actual_rng))
    assert abs(left['loss']-right['loss']) < 1e-5
    gradient_error = parameter_error = 0.
    unused = 0
    for left_module, right_module in ((left_model, right_model), (left_transport, right_transport)):
        for (name, a), (other, b) in zip(left_module.named_parameters(), right_module.named_parameters()):
            assert name == other and (a.grad is None) == (b.grad is None), name
            if a.grad is None:
                unused += 1
            else:
                _close(a.grad, b.grad)
                gradient_error = max(gradient_error, float((a.grad-b.grad).abs().max().item()))
            _close(a, b)
            parameter_error = max(parameter_error, float((a-b).abs().max().item()))
        for (name, a), (other, b) in zip(left_module.named_buffers(), right_module.named_buffers()):
            assert name == other
            if a.is_floating_point():
                _close(a, b)
            else:
                assert torch.equal(a, b), name
    for a, b in zip(left['visit_logits'], right['visit_logits']):
        _close(a, b)
    for a, b in zip(left['visit_representations'], right['visit_representations']):
        _close(a, b)
    left_state, right_state = left_opt.state_dict()['state'], right_opt.state_dict()['state']
    assert left_state.keys() == right_state.keys()
    for i in left_state:
        for key in left_state[i]:
            _close(left_state[i][key], right_state[i][key])
    if phase == 'A':
        for name, value in left_model.named_parameters():
            if 'classifier' in name:
                assert value.grad is None and torch.equal(value, original[name]), name
        assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in left_transport.parameters())
    return dict(passed=True, arm=arm, phase=phase, loss=left['loss'],
                gradient_max_abs=gradient_error, parameter_max_abs=parameter_error,
                unused_parameters_preserved=unused, BN_and_RNG_replayed=True,
                optimizer_state_replayed=True, optimizer_steps=1,
                retained_seconds=left['audit']['seconds'], replay_seconds=right['audit']['seconds'])


def run_synthetic():
    if not torch.cuda.is_available():
        raise RuntimeError('PTT training acceptance requires CUDA')
    started = perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(2026111203)
    torch.cuda.manual_seed_all(2026111203)
    records = []
    with patch.object(trainer, 'canonical_batch', side_effect=tiny_batch):
        for arm in trainer.SSL_ARMS:
            model, transport = TinyPacketModel().cuda(), LatentTransport().cuda()
            views, connections, parents = fixture_views(arm)
            records.append(compare_step(model, transport, views, connections, parents, arm, 'A'))
        for arm in trainer.SUPERVISED_ARMS:
            model, transport = TinyPacketModel().cuda(), LatentTransport().cuda()
            views, connections, parents = fixture_views('Full-PostSSL')
            records.append(compare_step(model, transport, views[:1], connections[:1], parents[:1], arm, 'B'))

    # Exercise the real adapter, GAT experts, grouped presence and mask ABI.
    from .test_model import _factory_inputs
    directory = Path(__file__).resolve().parents[2] / 'outputs/proxytracer-ptt-full/run-01/engineering/synthetic-training-fixture'
    directory.mkdir(parents=True, exist_ok=True)
    cfg, vocab, graph, values, presence, mask = _factory_inputs(directory)
    full = build_model(cfg, vocab, graph, 5, dropout=.3)
    transport = LatentTransport().cuda()
    views = [dict(field_values=values, presence=presence, ssl_mask=mask) for _ in range(4)]
    connections = torch.arange(12, device='cuda:0')//2
    parents = torch.arange(6, device='cuda:0')
    records.append(compare_step(full, transport, views, connections, parents, 'Full-G', 'A', microbatch=6))
    records.append(compare_step(full, transport, views[:1], connections, parents, 'Full-SUP', 'B', microbatch=6))
    torch.cuda.synchronize()
    return dict(passed=True, cases=records, synthetic_only=True, captures_read=0, real_data_read=0,
                business_training_runs=0, synthetic_optimizer_replay_cases=len(records),
                backend='CUDA float32, retained graph vs same-partition exact visit VJP',
                seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run_synthetic()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True))
