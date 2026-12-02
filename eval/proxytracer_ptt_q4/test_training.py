"""Synthetic-only CUDA acceptance for Q4 fusion and exact PTT VJP replay.

No PCAP, saved dataset, real model checkpoint, or business label is read.  Tiny
BN/dropout and pinned Full fixtures compare gradients, AdamW state, buffers,
RNG, unused A heads, and the one-call statistic/classification paths.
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

from eval.proxytracer_ptt_full.full_model import SingletonSafeBatchNorm1d
from eval.proxytracer_ptt_full.test_training import tiny_batch, fixture_views, _rng, _restore_rng
from . import model as fusion_model
from . import trainer


class TinyFusion(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(4, 24), SingletonSafeBatchNorm1d(24),
            nn.ReLU(), nn.Dropout(.3), nn.Linear(24, 128), nn.ReLU())
        self.stat_encoder = nn.Sequential(nn.Linear(178, 64), nn.LeakyReLU())
        self.aggregator = nn.Sequential(nn.LayerNorm(192), nn.Linear(192, 256),
            nn.LeakyReLU(), nn.Dropout(.3), nn.Linear(256, 5))
        self.stat_direct = nn.Linear(178, 5, bias=False)


def tiny_encode(model, batch):
    value = batch['x']
    if batch['mask'] is not None:
        value = torch.where(batch['mask'], value.new_zeros(()), value)
    return model.encoder(value)


def _close(first, second):
    torch.testing.assert_close(first, second, atol=1e-4, rtol=1e-4)


def add_statistics(views, n_visits=6):
    pre = torch.randn(n_visits, 178, device='cuda:0')
    post = torch.randn(n_visits, 178, device='cuda:0')
    for index, view in enumerate(views):
        # The mask augmentation does not augment STAT178; repeated views of a
        # side receive exactly the same tensor rather than a new random view.
        view['stat178'] = pre if index % 2 == 0 else post
    return views


def compare_step(model, transport, views, connections, parents, arm, phase, *, microbatch=4):
    left, right = deepcopy(model), deepcopy(model)
    lt, rt = deepcopy(transport), deepcopy(transport)
    lp = list(left.parameters())+(list(lt.parameters()) if phase == 'A' else [])
    rp = list(right.parameters())+(list(rt.parameters()) if phase == 'A' else [])
    lo = torch.optim.AdamW(lp, lr=3e-4, weight_decay=1e-4)
    ro = torch.optim.AdamW(rp, lr=3e-4, weight_decay=1e-4)
    original = {k: v.detach().clone() for k, v in model.named_parameters()}
    codes = torch.tensor([0, 0, 1, 1, 2, 2], device='cuda:0')
    labels = torch.tensor([0, 1, 2, 3, 4, 0], device='cuda:0')
    mass = torch.tensor([.05, .05, .15, .15, .3, .3], device='cuda:0')
    donor = torch.tensor([1, 0, 3, 2, 5, 4], device='cuda:0') if arm == 'Full-G' else None
    kwargs = dict(connection_index=connections, connection_to_visit=parents, n_visits=6,
        url_codes=codes, ssl_mass=mass, y=labels, ce_mass=mass, arm=arm,
        phase=phase, microbatch=microbatch, donor_index=donor)
    counts = {'left_stat': 0, 'right_stat': 0, 'left_head': 0, 'right_head': 0}
    handles = []
    for name, module in [('left_stat', left.stat_encoder), ('right_stat', right.stat_encoder),
                         ('left_head', left.aggregator), ('right_head', right.aggregator)]:
        def hook(_module, _inputs, _output, key=name):
            counts[key] += 1
        handles.append(module.register_forward_hook(hook))
    before = _rng()
    try:
        lresult = trainer.train_step_fusion(left, lt, views, optimizer=lo, execution='retain', **kwargs)
        expected_rng = _rng()
        _restore_rng(before)
        rresult = trainer.train_step_fusion(right, rt, views, optimizer=ro, execution='two_pass', **kwargs)
        actual_rng = _rng()
    finally:
        for handle in handles:
            handle.remove()
    assert all(torch.equal(a, b) for a, b in zip(expected_rng, actual_rng)), 'RNG replay'
    assert abs(lresult['loss']-rresult['loss']) <= 1e-5
    assert counts['left_stat'] == counts['right_stat'] == len(views), counts
    assert counts['left_head'] == counts['right_head'] == int(phase == 'B'), counts
    gradient_error = parameter_error = 0.
    for lm, rm in ((left, right), (lt, rt)):
        for (name, a), (other, b) in zip(lm.named_parameters(), rm.named_parameters()):
            assert name == other and (a.grad is None) == (b.grad is None), name
            if a.grad is not None:
                _close(a.grad, b.grad)
                gradient_error = max(gradient_error, float((a.grad-b.grad).abs().max().item()))
            _close(a, b)
            parameter_error = max(parameter_error, float((a-b).abs().max().item()))
        for (name, a), (other, b) in zip(lm.named_buffers(), rm.named_buffers()):
            assert name == other
            if a.is_floating_point():
                _close(a, b)
            else:
                assert torch.equal(a, b), name
    for key in ('visit_representations', 'header_representations', 'visit_logits'):
        for a, b in zip(lresult[key], rresult[key]):
            if a is None:
                assert b is None
            else:
                _close(a, b)
    ls, rs = lo.state_dict()['state'], ro.state_dict()['state']
    assert ls.keys() == rs.keys()
    for index in ls:
        assert ls[index].keys() == rs[index].keys()
        for key in ls[index]:
            _close(ls[index][key], rs[index][key])
    assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in left.stat_encoder.parameters())
    if phase == 'A':
        for name, value in left.named_parameters():
            if name.startswith(('aggregator.', 'stat_direct.')):
                assert value.grad is None and torch.equal(value, original[name]), name
        assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in lt.parameters())
    else:
        assert all(p.grad is not None for p in left.stat_direct.parameters())
    return dict(passed=True, arm=arm, phase=phase, loss=lresult['loss'],
        gradient_max_abs=gradient_error, parameter_max_abs=parameter_error,
        single_stat_and_head_calls=counts, BN_and_RNG_replayed=True,
        optimizer_state_replayed=True, A_classification_parameters_untouched=phase == 'A',
        retained_seconds=lresult['audit']['seconds'], replay_seconds=rresult['audit']['seconds'])


def run_synthetic(*, fixture_directory=None):
    if not torch.cuda.is_available():
        raise RuntimeError('Q4 synthetic acceptance requires CUDA')
    started = perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(2026111504)
    torch.cuda.manual_seed_all(2026111504)
    records = []
    with patch.object(trainer, 'canonical_batch', side_effect=tiny_batch), \
         patch.object(trainer, 'encode_packet_repr', side_effect=tiny_encode):
        for arm in trainer.SSL_ARMS:
            views, connections, parents = fixture_views(arm)
            # The Full-BothSSL order differs; statistics follow that same order.
            add_statistics(views)
            if arm == 'Full-BothSSL':
                views[1]['stat178'] = views[0]['stat178']
                views[2]['stat178'] = views[3]['stat178']
            elif arm == 'Full-PostSSL':
                for view in views[1:]:
                    view['stat178'] = views[0]['stat178']
            records.append(compare_step(TinyFusion().cuda(), fusion_model.build_fusion_transport(),
                views, connections, parents, arm, 'A'))
        views, connections, parents = fixture_views('Full-PostSSL')
        add_statistics(views)
        records.append(compare_step(TinyFusion().cuda(), fusion_model.build_fusion_transport(),
            views[:1], connections[:1], parents[:1], 'Joint-S', 'B'))

    # The real adapter path still uses only generated synthetic scalar graphs.
    from eval.proxytracer_ptt_full.test_model import _factory_inputs
    directory = (Path(fixture_directory) if fixture_directory is not None else
        Path(__file__).resolve().parents[2] / 'outputs/proxytracer-ptt-full/q4/run-01/engineering/synthetic-training-fixture')
    directory.mkdir(parents=True, exist_ok=True)
    cfg, vocab, graph, values, presence, mask = _factory_inputs(directory)
    torch.manual_seed(2026111504)
    torch.cuda.manual_seed_all(2026111504)
    init_rng = _rng()
    model = fusion_model.build_fusion_model(cfg, vocab, graph, 5, dropout=.3)
    assert all(torch.equal(a, b) for a, b in zip(init_rng, _rng())), 'model init RNG isolation'
    model30 = fusion_model.build_fusion_model(cfg, vocab, graph, 30, dropout=.3)
    nonclass = {k: v for k, v in model.state_dict().items()
                if not k.startswith(('aggregator.', 'stat_direct.'))}
    nonclass30 = {k: v for k, v in model30.state_dict().items()
                  if not k.startswith(('aggregator.', 'stat_direct.'))}
    assert nonclass.keys() == nonclass30.keys()
    assert all(torch.equal(v, nonclass30[k]) for k, v in nonclass.items()), 'DOM/URL shared A init'
    del model30
    before_reset = {k: v.detach().clone() for k, v in nonclass.items()}
    fusion_model.reset_fusion_head(model, 2026111505)
    assert all(torch.equal(v, model.state_dict()[k]) for k, v in before_reset.items()), 'B reset retains full A'
    assert all(torch.equal(a, b) for a, b in zip(init_rng, _rng())), 'head reset RNG isolation'
    transport = fusion_model.build_fusion_transport()
    transport2 = fusion_model.build_fusion_transport(seed=int(torch.initial_seed()))
    assert all(torch.equal(v, transport2.state_dict()[k]) for k, v in transport.state_dict().items())
    assert all(torch.equal(a, b) for a, b in zip(init_rng, _rng())), 'transport RNG isolation'
    del transport2
    views = add_statistics([dict(field_values=values, presence=presence, ssl_mask=mask) for _ in range(4)])
    connections = torch.arange(12, device='cuda:0')//2
    parents = torch.arange(6, device='cuda:0')
    records.append(compare_step(model, transport, views, connections, parents, 'Joint-P', 'A', microbatch=6))
    records.append(compare_step(model, transport, views[:1], connections, parents, 'Joint-S', 'B', microbatch=6))

    model.eval()
    with torch.no_grad():
        logits, representation = fusion_model.forward_visits(model, views[0], connections, parents, 6, microbatch=6)
    assert tuple(logits.shape) == (6, 5) and tuple(representation.shape) == (6, 192)
    assert model.stat_encoder[0].in_features == 178 and model.stat_encoder[0].out_features == 64
    assert model.stat_direct.bias is None and model.aggregator[0].normalized_shape == (192,)
    for bad in (torch.zeros(6, 177, device='cuda:0'), torch.zeros(6, 178, device='cuda:0', dtype=torch.float64),
                torch.full((6, 178), torch.nan, device='cuda:0')):
        try:
            fusion_model.validate_stat178(model, bad, 6)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid statistic input was accepted')
    torch.cuda.synchronize()
    return dict(passed=True, synthetic_only=True, cases=records, cases_count=len(records),
        real_data_read=0, business_training_runs=0, captures_read=0,
        architecture='Full128+Linear17864-Leaky; LN192-256-Leaky-Dropout0.3-K + no-bias178K',
        task_independent_A_initialization_exact=True, B_reset_preserves_statistics_encoder=True,
        backend='CUDA FP32; retained graph vs encoder-only VJP; atol=rtol=1e-4',
        seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--fixture-directory', type=Path)
    args = parser.parse_args()
    result = run_synthetic(fixture_directory=args.fixture_directory)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True))
